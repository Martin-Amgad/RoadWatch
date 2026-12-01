# Preliminary severity estimation

**User-facing limitation:** severity is a preliminary, image-based indicator, not a professional engineering assessment. Weights and thresholds are initial team judgments with no ground truth behind them.

## Interface
```python
from ml.severity.severity import severity

severity(detections, image_width, image_height)  # -> {"label": "High", "score": 0.72}
```
`detections` follows `docs/architecture/vocabulary.md` section 5.

## Rules (values in `rules.yaml`)
Per detection: `score = category_weight * area_factor * confidence`, from 0.0 to 1.0.

| Category | Weight |
| --- | --- |
| `pothole` | 1.0 |
| `alligator_crack` | 0.9 |
| `transverse_crack` | 0.6 |
| `longitudinal_crack` | 0.5 |

| Box area / image area | Factor |
| --- | --- |
| below 5% | 0.5 |
| 5% to below 15% | 0.75 |
| 15% or more | 1.0 |

| Score | Label |
| --- | --- |
| 0.55 or more | `High` |
| 0.30 to below 0.55 | `Medium` |
| below 0.30 | `Low` |

- **Multiple detections:** the highest score wins. Scores are not added, so overlapping boxes cannot inflate the result.
- **No detection:** `{"label": "None", "score": 0.0}`.
- **Sorting:** label comes from the score, so sorting by score never puts a lower label above a higher one.
- **Consequence of these values:** `longitudinal_crack` scores at most 0.5, so it is never `High`.
- Boxes are clipped to the image. Unknown categories, confidence outside 0-1, inverted boxes, and non-positive image sizes raise `ValueError`.

## Open points
- Category names are provisional until M4 completes T4.1. They must match `detect()` output exactly.
- The backend picks `damage_category` by class priority, while severity uses the highest score. With several detections, the two can come from different boxes (M2, M4).
- Area in the image depends on camera distance; it is not physical size.

## Dependencies and tests
Needs `PyYAML` (tested with 6.0.3).
From the repository root: `python -m pytest tests/unit/test_severity.py`
