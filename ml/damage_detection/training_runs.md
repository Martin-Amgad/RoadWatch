# Training Runs Log

| Run | Date | Dataset | Model | Epochs | imgsz | Batch | mAP50 | Notes |
|-----|------|---------|-------|--------|-------|-------|-------|-------|
| mini_test | (today) | mini (1385 train / 346 val) | yolov8n.pt | 3 | 640 | 16 | 0.0718 | Pipeline test only, labels render OK |

| full_smoke | 2026-12-09 | full v1 (23732/2972/3016) | yolov8n.pt | 5 | 640 | 16 | 0.350 | Pipeline check on full data; drainage_issues recall 0.08 |