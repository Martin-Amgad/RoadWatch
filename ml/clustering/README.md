# Potential duplicate grouping

DBSCAN (scikit-learn, haversine metric, coordinates in radians) over report locations.

Clusters indicate reports that are geographically close, **not confirmed duplicates**. Original reports stay individually accessible; nothing is deleted or merged.

## Interface
```python
from ml.clustering.cluster import cluster

cluster([(latitude, longitude), ...])  # -> [0, 0, -1]
```
- One integer per input pair, in input order. `-1` means unclustered (the API converts it to `null`).
- Labels are regenerated on every run and must not be relied on.
- Out-of-range or NaN coordinates raise `ValueError`.

## Parameters (provisional, decision D-6)
Set in `config.yaml`; both can also be passed to `cluster()`.

| Name | Value | Reason |
| --- | --- | --- |
| `eps_meters` | 15 | Top of the 5-15 m smartphone GPS drift quoted in the project documentation |
| `min_samples` | 2 | A pair of reports can form a group (the point itself is counted) |

### Synthetic comparison
Whether two isolated reports at a given distance are grouped:

| eps (m) | 4 m | 9 m | 14 m | 22 m | 35 m |
| --- | --- | --- | --- | --- | --- |
| 5 | yes | no | no | no | no |
| 10 | yes | yes | no | no | no |
| 15 | yes | yes | yes | no | no |
| 20 | yes | yes | yes | no | no |
| 25 | yes | yes | yes | yes | no |
| 40 | yes | yes | yes | yes | yes |

This only shows how the distance limit behaves. It is not evidence that 15 m is right: final tuning needs hand-labeled coordinates collected in the demo area.

## Limitations
- With `min_samples = 2`, a chain of close reports joins one group, so its two ends can be farther apart than `eps` (covered by a test).
- Only location is used: different damage types close together are grouped.
- All coordinates passed in are clustered; any filtering (for example by status) is the caller's choice.

## Dependencies and tests
Needs `numpy`, `scikit-learn`, `PyYAML`. Tested with Python 3.13, numpy 2.5.3, scikit-learn 1.9.1, PyYAML 6.0.3.
From the repository root: `python -m pytest tests/unit/test_cluster.py`
