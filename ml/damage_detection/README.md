# Road-damage detection

YOLOv8 training, evaluation, dataset validation, and image inference for RoadWatch's road-damage and municipal-damage classes.

## Contents

| File | Role |
|---|---|
| `detect.py` | Loads YOLO weights from `DETECTOR_WEIGHTS`, validates model class names against `classes.yaml`, and exposes `detect(image_bytes)` for inference. |
| `train.py` | Training entry point that resolves `train_config.yaml`, creates `runs/resolved_data.yaml`, and starts Ultralytics training. |
| `evaluate.py` | Evaluates a weights file on an untouched test split and writes `test_metrics.json` under the selected Ultralytics run directory. |
| `check_dataset.py` | Validates YOLO label files for each split and reports image/label mismatches, empty label files, class counts, and malformed lines. |
| `classes.yaml` | Locked seven-class taxonomy and zero-based YOLO class IDs. |
| `train_config.yaml` | Baseline training parameters for the `baseline_v2` run. |
| `model_info.yaml` | Handoff record for the preview smoke model. |
| `model_info_baseline_v1.yaml` | Handoff record for the baseline v1 model. |
| `model_info_baseline_v2.yaml` | Handoff record for the production baseline v2 model. |
| `training_runs.md` | Summary log of completed training runs and test metrics. |
| `README.md` | This folder overview. |

## Usage

Run repository commands from the repository root.

```powershell
python ml/damage_detection/train.py
python ml/damage_detection/evaluate.py --weights <weights-path> --data <data-yaml-path> --name <run-name>
python ml/damage_detection/check_dataset.py <dataset-root>
```

The inference function is imported through `ml.damage_detection.detect`:

```python
from ml.damage_detection.detect import detect

detections = detect(image_bytes)
```

Set `DETECTOR_WEIGHTS` to a local `.pt` file before calling `detect()`. The weights file is not included in this folder.

`detect()` returns mappings containing `class_name`, `confidence`, and `bbox`; bounding boxes use `[x1, y1, x2, y2]` in original-image pixels.

## Dependencies

- `numpy`
- `Pillow`
- `PyYAML`
- `Ultralytics`

## Notes / conventions

- The locked class order is `longitudinal_crack`, `transverse_crack`, `alligator_crack`, `pothole`, `trash_pile`, `drainage_issues`, and `damaged_infrastructure`.
- `detect.py` verifies that the loaded YOLO model's class names exactly match `classes.yaml`.
- `detect.py` uses a 640 px inference size and a `0.175` confidence threshold. The baselines document a recommended `0.267` threshold in their handoff metadata, but the runtime threshold in `detect.py` is currently `0.175`; this mismatch is `TODO: verify`.
- `train.py` reads paths relative to the repository root and writes resolved data configuration to `runs/resolved_data.yaml`.
- `evaluate.py` resolves data and run paths from the current working directory, uses split `test`, and writes `test_metrics.json`.
- `check_dataset.py` validates normalized YOLO coordinates and class IDs without validating image dimensions or file formats.
- Datasets and model weights are not committed. The baseline handoff files list weights names and external-run locations but the actual weights are absent here.
