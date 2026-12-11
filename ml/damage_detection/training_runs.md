# Training Runs Log

| Run | Date | Dataset | Model | Epochs | imgsz | Batch | mAP50 | Notes |
|-----|------|---------|-------|--------|-------|-------|-------|-------|
| mini_test | (today) | mini (1385 train / 346 val) | yolov8n.pt | 3 | 640 | 16 | 0.0718 | Pipeline test only, labels render OK |

| full_smoke | 2026-12-09 | full v1 (23732/2972/3016) | yolov8n.pt | 5 | 640 | 16 | 0.350 | Pipeline check on full data; drainage_issues recall 0.08 |

| baseline_v1 | 2026-12-11 | clean_v1 (17307/2163/2163) | yolov8n.pt | 40| 640 | 16 | 0.547 | Official v1 baseline. Test set evaluated once. Class 6 (damaged_infrastructure) not evaluated (0 test boxes). Best F1 at conf=0.267. |

| baseline_v2 | 2026-12-11 | clean_v1 (17307/2163/2163) | yolov8s.pt | 70 | 640 | 16 | 0.589 | Official v2 model. Upgraded to Small architecture + 70 epochs. Best test score. No overfitting. |