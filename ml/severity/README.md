# Stage-2 Road-Damage Severity Classification (`v2`)

Classifies each Stage-1 YOLO detection crop into `low`, `medium`, or `high` severity with calibrated probabilities using a class-conditioned `convnext_tiny` neural network.

Unlike heuristic rules based on bounding-box area or detector confidence, the Stage-2 model evaluates the visual defect and surrounding pavement context directly (`0.8154` leak-free Macro-F1, `80.76%` validation accuracy across `2,791` crops).

---

## 1. Model Architecture & Training (`v2`)

- **Backbone:** `convnext_tiny` (`timm`, `num_classes=0` global pooled feature vector)
- **Class Conditioning (`use_class_conditioning=True`):** Embeds the Stage-1 canonical damage class ID (`nn.Embedding(7, 32)`) and concatenates it with the visual feature vector before a `LayerNorm -> Dropout -> Linear` classification head. Conditioning allows the network to apply defect-specific severity criteria (for example, distinguishing an open manhole under `drainage_issues` from a hairline `longitudinal_crack`).
- **Input Framing:** RGB crop extracted from the full scene with `pad_fraction=0.25` (25% of box width/height added on each side, clipped to image bounds) and resized to `224x224` with ImageNet normalization (`mean=(0.485, 0.456, 0.406)`, `std=(0.229, 0.224, 0.225)`).
- **Dataset (`v2`):** `13,948` deduplicated crops split by parent source image (`11,157` train / `2,791` validation, zero parent-image leakage), labeled via a VLM-teacher + human-verified hybrid pipeline across all 7 canonical classes:
  1. `longitudinal_crack`
  2. `transverse_crack`
  3. `alligator_crack`
  4. `pothole`
  5. `damaged_infrastructure`
  6. `drainage_issues`
  7. `trash_pile`
- **Production Checkpoint:** `ml/severity/runs/severity_convnext_tiny_v2/best_severity_model.pt`

---

## 2. Python Inference Interface (`ml/severity/predict_severity.py`)

`SeverityPredictor` loads the checkpoint once on GPU (`cuda` with `torch.amp.autocast`) or CPU and runs batched inference on either Stage-1 YOLO detection dicts or pre-cropped PIL images.

### Enriching Stage-1 YOLO Detections (`predict_detections`)

    from ml.damage_detection.detect import detect
    from ml.severity.predict_severity import SeverityPredictor

    # Initialize once at startup (defaults to v2 checkpoint and pad_fraction=0.25)
    predictor = SeverityPredictor()

    with open("street.jpg", "rb") as f:
        image_bytes = f.read()

    # Stage 1: [{"class_name": "pothole", "confidence": 0.91, "bbox": [x1, y1, x2, y2]}, ...]
    detections = detect(image_bytes)

    # Stage 2: returns shallow copies enriched with severity fields (does not mutate input dicts)
    enriched = predictor.predict_detections("street.jpg", detections)

Each returned dictionary contains:

    {
        "class_name": "pothole",
        "confidence": 0.91,
        "bbox": [120.0, 340.0, 290.0, 460.0],
        "severity": "high",               # "low" | "medium" | "high"
        "severity_id": 2,                 # 0 | 1 | 2
        "severity_confidence": 0.8842,
        "severity_probabilities": {
            "low": 0.0215,
            "medium": 0.0943,
            "high": 0.8842
        }
    }

### Running on Pre-Cropped Images (`predict_crops`)

    from PIL import Image
    from ml.severity.predict_severity import SeverityPredictor

    predictor = SeverityPredictor()
    crop = Image.open("crop.jpg").convert("RGB")
    preds = predictor.predict_crops([crop], class_names=["drainage_issues"])
    print(preds[0].to_dict())

### Optional Calibration Override (`medium_threshold`)
`SeverityPredictor(..., medium_threshold=0.60)` optionally demotes borderline `medium` predictions (`p_med < 0.60` when `high` is not the top class) to `low` if a downstream deployment requires stricter `medium` precision. By default (`medium_threshold=None`), standard `argmax` over softmax probabilities is used.

---

## 3. Command-Line Interface

    # Full scene image + pixel bounding box [x1 y1 x2 y2]
    python ml/severity/predict_severity.py --image street.jpg --class-name pothole --bbox 120 340 290 460

    # Already-cropped defect image
    python ml/severity/predict_severity.py --image crop.jpg --class-name drainage_issues

    # Force CPU or test an alternate checkpoint
    python ml/severity/predict_severity.py --image crop.jpg --class-name pothole --cpu

---

## 4. Module Layout & Testing

- `ml/severity/predict_severity.py`: Production inference service (`SeverityPredictor`, `SeverityPrediction`, `crop_with_padding`).
- `ml/severity/train_severity_classifier.py`: Model definition (`SeverityClassifier`), training loop, class-weighted focal/CE loss, and validation evaluation.
- `ml/severity/eval_severity_gold.py`: Evaluates checkpoints against the human-annotated gold benchmark set.
- `ml/severity/prepare_attain_potholes.py` & `ml/severity/rules.yaml`: Retained solely for external dataset label mapping during offline dataset preparation (`Attain_SMP_WS_V2.0`). Runtime inference does not use `rules.yaml`.

Run unit tests from the repository root:

    python -m pytest tests/unit/test_severity.py -v
