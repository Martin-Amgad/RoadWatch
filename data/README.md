# Data directory

Do not commit datasets, citizen-submitted photos, or private information to this repository.

Before using a dataset:
1. Record its source URL, license, version/date, and intended use.
2. Confirm the class labels and annotation format.
3. Document how train/validation/test splits were created.
4. Keep large files in an approved storage location and provide setup/download instructions here.

Use fabricated or approved public examples for demos. Blur faces and license plates in locally collected photos used in documentation or demonstrations.

## Local photo collection plan (draft, T5.4)
Used only for validation and the demo, never for training or model selection.

| Item | Proposal |
| --- | --- |
| Count | 30 photos (default target in decision D-10; 15 if scope is cut) |
| Where | Demo city to be agreed by the team (D-10) |
| Who | All six members, about 5 photos each |
| Mix | The four candidate damage categories, plus a few undamaged road photos |
| Record per photo | File name, latitude, longitude, GPS accuracy if shown, expected category, expected duplicate group |
| Duplicates | Photograph some defects twice or more to test `eps` |
| Privacy | Blur faces and license plates before sharing; keep photos and coordinates in approved storage, not in Git |
| Safety | Photograph only from a safe place, never from moving traffic |

**Leakage check between dataset subsets and splits:** pending M4's splits (T4.2).
