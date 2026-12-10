"""Stage-2 RoadWatch severity inference service for YOLO detections and crops.

Loads a trained PyTorch/timm checkpoint (default:
`ml/severity/runs/severity_convnext_tiny_v2/best_severity_model.pt`) and predicts
`low` / `medium` / `high` severity with calibrated probabilities.

Can be imported directly into the YOLO detection pipeline (`SeverityPredictor`)
or run from the command line against an image or JSON detections file.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import torch
from PIL import Image
from torchvision import transforms

try:
    from ml.severity.train_severity_classifier import (
        CANONICAL_CLASSES,
        SEVERITY_NAMES,
        SeverityClassifier,
    )
except ImportError:
    from train_severity_classifier import (
        CANONICAL_CLASSES,
        SEVERITY_NAMES,
        SeverityClassifier,
    )

logger = logging.getLogger("roadwatch.severity_predictor")

CLASS_TO_ID = {name: idx for idx, name in enumerate(CANONICAL_CLASSES)}
# Get the absolute path of the current file (predict_severity.py)
_THIS_DIR = Path(__file__).resolve().parent
DEFAULT_CHECKPOINT = _THIS_DIR / "runs" / "severity_convnext_tiny_v2" / "best_severity_model.pt"
DEFAULT_PAD_FRACTION = 0.25


@dataclass(frozen=True)
class SeverityPrediction:
    severity: str
    severity_id: int
    confidence: float
    probabilities: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def crop_with_padding(
    image: Image.Image,
    bbox_xyxy: Sequence[float],
    pad_fraction: float = DEFAULT_PAD_FRACTION,
) -> Image.Image:
    """Crop `[x1, y1, x2, y2]` from an RGB image with fractional context padding."""
    img_w, img_h = image.size
    x1, y1, x2, y2 = [float(v) for v in bbox_xyxy]

    box_w = max(1.0, x2 - x1)
    box_h = max(1.0, y2 - y1)
    pad_x = box_w * pad_fraction
    pad_y = box_h * pad_fraction

    cx1 = max(0, int(round(x1 - pad_x)))
    cy1 = max(0, int(round(y1 - pad_y)))
    cx2 = min(img_w, int(round(x2 + pad_x)))
    cy2 = min(img_h, int(round(y2 + pad_y)))

    if cx2 <= cx1 or cy2 <= cy1:
        return image.copy()
    return image.crop((cx1, cy1, cx2, cy2))


class SeverityPredictor:
    """Batched Stage-2 severity classifier wrapper for RoadWatch."""

    def __init__(
        self,
        checkpoint_path: str | Path = DEFAULT_CHECKPOINT,
        device: str | None = None,
        pad_fraction: float = DEFAULT_PAD_FRACTION,
        medium_threshold: float | None = None,
    ) -> None:
        self.checkpoint_path = Path(checkpoint_path)
        if not self.checkpoint_path.exists():
            raise FileNotFoundError(f"Severity checkpoint not found: {self.checkpoint_path}")

        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        self.pad_fraction = float(pad_fraction)
        self.medium_threshold = medium_threshold

        ckpt = torch.load(self.checkpoint_path, map_location=self.device, weights_only=True)
        self.backbone_name: str = str(ckpt["backbone"])
        self.use_class_conditioning: bool = bool(ckpt.get("use_class_conditioning", False))
        self.img_size: int = int(ckpt.get("img_size", 224))

        self.model = SeverityClassifier(
            backbone_name=self.backbone_name,
            num_severities=len(SEVERITY_NAMES),
            num_damage_classes=len(CANONICAL_CLASSES),
            use_class_conditioning=self.use_class_conditioning,
            pretrained=False,
        ).to(self.device)
        self.model.load_state_dict(ckpt["model_state_dict"])
        self.model.eval()

        self.transform = transforms.Compose(
            [
                transforms.Resize((self.img_size, self.img_size)),
                transforms.ToTensor(),
                transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
            ]
        )

    def _resolve_class_id(self, class_name: str | None) -> int:
        if not class_name:
            if self.use_class_conditioning:
                logger.warning(
                    "Class-conditioned severity model invoked without `class_name`; "
                    "defaulting to class_id=0 (%s).",
                    CANONICAL_CLASSES[0],
                )
            return 0
        norm = class_name.strip().lower()
        if norm not in CLASS_TO_ID:
            raise ValueError(
                f"Unknown damage class '{class_name}'. Expected one of: {CANONICAL_CLASSES}"
            )
        return CLASS_TO_ID[norm]

    def _decode_probs(self, probs_row: list[float]) -> SeverityPrediction:
        p_low, p_med, p_high = probs_row

        # Optional post-hoc threshold override to curb low -> medium upward drift
        if (
            self.medium_threshold is not None
            and p_high < max(p_low, p_med)
            and p_med < self.medium_threshold
        ):
            pred_id = 0
        else:
            pred_id = int(max(range(3), key=lambda i: probs_row[i]))

        return SeverityPrediction(
            severity=SEVERITY_NAMES[pred_id],
            severity_id=pred_id,
            confidence=round(float(probs_row[pred_id]), 4),
            probabilities={
                "low": round(float(p_low), 4),
                "medium": round(float(p_med), 4),
                "high": round(float(p_high), 4),
            },
        )

    @torch.no_grad()
    def predict_crops(
        self,
        crops: Sequence[Image.Image],
        class_names: Sequence[str | None] | None = None,
    ) -> list[SeverityPrediction]:
        """Run batched severity prediction on already-cropped PIL RGB images."""
        if not crops:
            return []

        tensors = torch.stack([self.transform(c.convert("RGB")) for c in crops]).to(self.device)

        if class_names is not None:
            if len(class_names) != len(crops):
                raise ValueError("`class_names` length must match `crops` length.")
            cls_ids = [self._resolve_class_id(c) for c in class_names]
        else:
            cls_ids = [self._resolve_class_id(None) for _ in crops]

        cls_tensor = torch.tensor(cls_ids, dtype=torch.long, device=self.device)

        use_amp = self.device.type == "cuda"
        with torch.amp.autocast(device_type=self.device.type, enabled=use_amp):
            logits = self.model(tensors, cls_tensor)
            probs = torch.softmax(logits, dim=1).cpu().tolist()

        return [self._decode_probs(row) for row in probs]

    def predict_detections(
        self,
        image: str | Path | Image.Image,
        detections: Sequence[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Attach severity predictions to a list of YOLO detection dicts.

        Each detection dict must contain `"bbox": [x1, y1, x2, y2]` (pixel coords)
        and optionally `"class_name"`. Returns shallow copies enriched with
        `severity`, `severity_id`, `severity_confidence`, and `severity_probabilities`.
        """
        if not detections:
            return []

        if isinstance(image, (str, Path)):
            with Image.open(image) as im:
                rgb_image = im.convert("RGB")
        else:
            rgb_image = image.convert("RGB")

        crops: list[Image.Image] = []
        class_names: list[str | None] = []
        for det in detections:
            if "bbox" not in det:
                raise KeyError("Each detection dict must include a 'bbox': [x1, y1, x2, y2] key.")
            crops.append(crop_with_padding(rgb_image, det["bbox"], pad_fraction=self.pad_fraction))
            class_names.append(det.get("class_name"))

        preds = self.predict_crops(crops, class_names=class_names)

        enriched: list[dict[str, Any]] = []
        for det, pred in zip(detections, preds):
            out = dict(det)
            out["severity"] = pred.severity
            out["severity_id"] = pred.severity_id
            out["severity_confidence"] = pred.confidence
            out["severity_probabilities"] = pred.probabilities
            enriched.append(out)
        return enriched


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RoadWatch Stage-2 severity inference.")
    parser.add_argument("--image", type=Path, required=True, help="Path to crop or full scene image.")
    parser.add_argument("--class-name", type=str, default=None, help="Canonical damage class name.")
    parser.add_argument(
        "--bbox",
        type=float,
        nargs=4,
        default=None,
        metavar=("X1", "Y1", "X2", "Y2"),
        help="Optional pixel bounding box [x1 y1 x2 y2] if --image is a full scene.",
    )
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    parser.add_argument("--pad-fraction", type=float, default=DEFAULT_PAD_FRACTION)
    parser.add_argument("--medium-threshold", type=float, default=None)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()

    predictor = SeverityPredictor(
        checkpoint_path=args.checkpoint,
        device="cpu" if args.cpu else None,
        pad_fraction=args.pad_fraction,
        medium_threshold=args.medium_threshold,
    )

    if args.bbox is not None:
        results = predictor.predict_detections(
            args.image,
            [{"class_name": args.class_name, "bbox": args.bbox}],
        )
        print(json.dumps(results[0], indent=2))
    else:
        with Image.open(args.image) as im:
            pred = predictor.predict_crops([im.convert("RGB")], [args.class_name])[0]
        print(json.dumps(pred.to_dict(), indent=2))


if __name__ == "__main__":
    main()