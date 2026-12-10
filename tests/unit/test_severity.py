from pathlib import Path

import pytest
import torch
from PIL import Image

from ml.severity.predict_severity import (
    DEFAULT_CHECKPOINT,
    DEFAULT_PAD_FRACTION,
    SeverityPredictor,
    crop_with_padding,
)
from ml.severity.train_severity_classifier import (
    CANONICAL_CLASSES,
    SEVERITY_NAMES,
    SeverityClassifier,
)


@pytest.fixture()
def dummy_v2_checkpoint(tmp_path: Path) -> Path:
    model = SeverityClassifier(
        backbone_name="convnext_tiny",
        num_severities=len(SEVERITY_NAMES),
        num_damage_classes=len(CANONICAL_CLASSES),
        use_class_conditioning=True,
        pretrained=False,
    )
    ckpt_path = tmp_path / "best_severity_model.pt"
    torch.save(
        {
            "backbone": "convnext_tiny",
            "use_class_conditioning": True,
            "img_size": 224,
            "model_state_dict": model.state_dict(),
        },
        ckpt_path,
    )
    return ckpt_path


def test_default_config_points_to_v2_and_quarter_padding() -> None:
    assert DEFAULT_CHECKPOINT == Path(
        "ml/severity/runs/severity_convnext_tiny_v2/best_severity_model.pt"
    )
    assert DEFAULT_PAD_FRACTION == pytest.approx(0.25)


def test_crop_with_padding_expands_by_25_percent_and_clips() -> None:
    img = Image.new("RGB", (200, 200), color=(120, 120, 120))
    cropped = crop_with_padding(img, [80, 80, 120, 120], pad_fraction=0.25)
    assert cropped.size == (60, 60)

    clipped = crop_with_padding(img, [0, 0, 40, 40], pad_fraction=0.25)
    assert clipped.size == (50, 50)


def test_predict_detections_enriches_yolo_dicts(dummy_v2_checkpoint: Path) -> None:
    predictor = SeverityPredictor(checkpoint_path=dummy_v2_checkpoint, device="cpu")
    scene = Image.new("RGB", (640, 480), color=(90, 90, 90))
    detections = [
        {"class_name": "pothole", "confidence": 0.92, "bbox": [100.0, 120.0, 220.0, 240.0]},
        {"class_name": "drainage_issues", "confidence": 0.85, "bbox": [300.0, 200.0, 420.0, 320.0]},
    ]

    enriched = predictor.predict_detections(scene, detections)

    assert len(enriched) == 2
    for orig, out in zip(detections, enriched):
        assert "severity" not in orig
        assert out["severity"] in SEVERITY_NAMES
        assert out["severity_id"] in {0, 1, 2}
        assert 0.0 <= out["severity_confidence"] <= 1.0
        assert set(out["severity_probabilities"].keys()) == {"low", "medium", "high"}
        assert sum(out["severity_probabilities"].values()) == pytest.approx(1.0, abs=1e-2)


def test_empty_detections_returns_empty_list(dummy_v2_checkpoint: Path) -> None:
    predictor = SeverityPredictor(checkpoint_path=dummy_v2_checkpoint, device="cpu")
    scene = Image.new("RGB", (320, 240))
    assert predictor.predict_detections(scene, []) == []


def test_unknown_damage_class_raises_value_error(dummy_v2_checkpoint: Path) -> None:
    predictor = SeverityPredictor(checkpoint_path=dummy_v2_checkpoint, device="cpu")
    crop = Image.new("RGB", (64, 64))
    with pytest.raises(ValueError, match="Unknown damage class"):
        predictor.predict_crops([crop], class_names=["D40"])


def test_medium_threshold_override_demotes_borderline_medium(
    dummy_v2_checkpoint: Path,
) -> None:
    predictor = SeverityPredictor(
        checkpoint_path=dummy_v2_checkpoint,
        device="cpu",
        medium_threshold=0.60,
    )
    pred = predictor._decode_probs([0.42, 0.50, 0.08])
    assert pred.severity == "low"
    assert pred.severity_id == 0
