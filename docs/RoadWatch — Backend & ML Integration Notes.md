# RoadWatch — Backend & ML Integration Notes

**Purpose of this document:** This is the single reference for anyone (teammate, reviewer, future-you) who needs to understand **how the backend and the ML modules are wired together, what was fixed, and what still needs doing**. Read this before touching `services/api`, `ml/`, or the `.env`.

Last updated: 2026-12-09
Scope: `services/api` (M2/M3) + `ml/damage_detection`, `ml/clustering` (M4/M5)

---

## 1. Current state (verified working)

The full `/api/v1/analyze` path works end-to-end against real Supabase and the real YOLO model.

**Verified `/health`:**
```
status: ok
model_version: 0.1.0-smoke
```

**Verified `/api/v1/analyze` (real image, real inference, real DB write):**
```json
{
  "analysis_id": "59c37716-5b76-44df-8afa-c803c5a79ae3",
  "damage_category": "longitudinal_crack",
  "confidence": 0.4196,
  "detections": [
    {
      "class_name": "longitudinal_crack",
      "confidence": 0.4196,
      "bbox": [501.83, 51.61, 573.78, 225.15]
    }
  ],
  "severity_label": "Low",
  "severity_score": 0.1049
}
```

What this proves:
- M4 detector (`ml/damage_detection/detect.py`) loads and runs for real.
- Backend adapter `MlDetector` resolves the ML module correctly.
- The analysis row is inserted into Supabase (the `analysis_id` UUID is returned).
- The response matches the contract §4.2 shape.

What is **not** yet real:
- **Severity is a stub.** `severity_label` / `severity_score` come from the placeholder adapter. The real rule-based `severity()` for all 7 classes is an M5 deliverable and does not exist yet.
- **Clustering (DBSCAN)** is not yet verified end-to-end via the API.

---

## 2. How to start the backend (the exact working command)

There is **no `app` object** in `app/main.py`. It exposes a factory (`create_production_app`). The `.env` file is **not** auto-loaded by the code (`config.py` reads `os.environ` only). And the `ml` package lives at the repo root, not inside `services/api`.

Therefore the startup command **must** include all three flags:

```powershell
cd D:\projects\RoadWatch\services\api
$env:PYTHONPATH = "D:\projects\RoadWatch"
uvicorn app.main:create_production_app --reload --factory --env-file .env
```

| Flag                    | Why it is required                                                                                                                          |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `create_production_app` | `main.py` defines a factory, not a module-level `app`.                                                                                      |
| `--factory`             | Tells uvicorn the target is a factory function.                                                                                             |
| `--env-file .env`       | The code never calls `load_dotenv()`. Without this, `ConfigError: Missing environment variables` at startup.                                |
| `$env:PYTHONPATH`       | `ml` lives at the repo root; the API imports it as `ml.damage_detection.detect`. Without this, `ModuleNotFoundError: No module named 'ml'`. |

Wait for `Application startup complete.` before sending requests.

---

## 3. Environment variables (`.env` in `services/api`)

All of the following must be set and non-empty. The app fails fast at startup if any required key is missing.

**Required (`config.py → REQUIRED_VARIABLES`):**
- `DATABASE_URL`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`
- `SUPABASE_BUCKET`
- `STAFF_API_KEY`
- `DASHBOARD_ORIGIN`

**Also used:**
- `DETECTOR_WEIGHTS` — path to the YOLO weights (e.g. `D:\models\roadwatch_v0.1.0_smoke.pt`). Not committed to Git.
- `MODEL_VERSION` — reported by `/health` (currently `0.1.0-smoke`).

`STAFF_API_KEY` may be any local test value; it is the value sent in the `X-Staff-API-Key` header.

**Never commit real values.** Keep secrets out of Git. If a full URL or key was ever pasted anywhere outside the local machine, rotate it.

### Masked check (safe to run, hides password)
```powershell
cd D:\projects\RoadWatch\services\api
Select-String -Path .env -Pattern "^SUPABASE_URL|^DATABASE_URL" | ForEach-Object { $_.Line -replace ':[^:@/]+@', ':****@' }
```
The project ref in `SUPABASE_URL` (`https://<ref>.supabase.co`) must appear in the `DATABASE_URL` username as `postgres.<ref>`.

---

## 4. The Supabase "Tenant not found" issue (root cause + fix)

**Symptom:** `/analyze` failed with `tenant/user postgres.<ref> not found`. The pooler accepted the connection but did not know the project. This points at `DATABASE_URL`, not at code or the model.

**Root cause:** The Supabase **project was paused** (free-tier inactivity). A paused project produces exactly this error.

**Fix applied:** The project was resumed from the Supabase dashboard. After resuming, the connection test returned `(1,)`.

**Connection test (isolated, run before starting the API):**
```powershell
cd D:\projects\RoadWatch\services\api
python -c "from dotenv import load_dotenv; import os, psycopg; load_dotenv('.env'); c=psycopg.connect(os.environ['DATABASE_URL'], connect_timeout=10); print(c.execute('select 1').fetchone()); c.close()"
```
Expected: `(1,)`.

**Note on host:** The `DATABASE_URL` uses `aws-0-eu-central-1.pooler.supabase.com` on port `5432` (session pooler). This works. Keep in mind that newer Supabase projects often use `aws-1-<region>` instead of `aws-0-...`, so if the connection ever breaks again, re-copy the exact string from **Dashboard → Connect → Session pooler** rather than editing by hand. Use port `5432`, not `6543` (the transaction pooler can break `psycopg` prepared statements).

---

## 5. Installing Python dependencies

`pip freeze` was used to generate `requirements.txt` at the repo root. **Do not trim it** — most entries are transitive dependencies of `ultralytics` (torch, opencv, matplotlib, pandas, polars), `supabase`, and `psycopg`. Removing lines will break installs.

Packages that had to be installed explicitly during this fix (beyond the original set):
- `pyyaml` (imported by `detect.py`)
- `ultralytics==8.4.228` (the pinned detector)
- `scikit-learn`, `pillow`, `numpy`

Install everything at once:
```powershell
cd D:\projects\RoadWatch
pip install -r requirements.txt
```

The `ml` code requires the repo root on `PYTHONPATH` regardless of how dependencies are installed.

---

## 6. Calling the API (test recipes)

Base URL: `http://127.0.0.1:8000/api/v1`

### Health
```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

### Analyze (multipart form upload)
The form field is **`image`** (not `file`). The auth header is **`X-Staff-API-Key`**.
```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/analyze" `
  -H "X-Staff-API-Key: any-local-test-value" `
  -F "image=@D:\projects\RoadWatch\test.jpg"
```
Windows PowerShell 5.1's `Invoke-RestMethod` does not support `-Form`; use `curl.exe`.

If the response is `invalid_request: Field required`, the field name is wrong — check `app/routes/analyze.py`. If it is `401`/`403`, the header name in `app/constants.py` (`STAFF_API_KEY_HEADER`) differs.

---

## 7. Open issues (per handoff doc, Steps A/C/E)

These are **not yet resolved** and are the next work items. Read them before extending the pipeline.

1. **No-detection case is untested.** The contract (§4.2) expects `null` category, `confidence 0.0`, `detections []`, severity `"None"`, `severity_score 0.0`. Verify with a blank/solid image.
2. **Class mismatch (blocks contract-change).** The model has **7 classes**:
   `0 longitudinal_crack, 1 transverse_crack, 2 alligator_crack, 3 pothole, 4 trash_pile, 5 drainage_issues, 6 damaged_infrastructure`.
   Contract §6, `docs/architecture/vocabulary.md §3`, and `DAMAGE_CATEGORY_PRIORITY` in `constants.py` only cover the first **4**. This requires a `contract-change` issue (CONTRIBUTING §11) and a single PR updating: contract §6 priority, vocabulary §3, `constants.py`, DB schema/migrations if `damage_category` is constrained, category-filter validation in `GET /reports`, and the dashboard filter list.
3. **`ml/damage_detection/classes.yaml`** — verify it exists and matches `model_info.yaml`.
4. **RGB/BGR + EXIF orientation** — open question for M4. Ultralytics treats numpy arrays as BGR; confirm what `detect.py` does and whether API image dims agree with what `detect()` decodes.
5. **Severity is a stub.** The real rule-based `severity()` with weights/thresholds for all 7 classes is not delivered (M5). The `severity(detections, image_width, image_height) -> {label, score}` interface may change if severity moves to the ConvNeXt predictor — that would be a contract-change.
6. **Startup command is undocumented in the repo.** Add the `PYTHONPATH` / `--factory` / `--env-file` command to `services/api/README.md` (handoff Step F).

---

## 8. Quick reference

| Thing         | Value                                                                                                                 |
| ------------- | --------------------------------------------------------------------------------------------------------------------- |
| Start command | `uvicorn app.main:create_production_app --reload --factory --env-file .env` (with `PYTHONPATH=D:\projects\RoadWatch`) |
| Health        | `GET /api/v1/health`                                                                                                  |
| Analyze       | `POST /api/v1/analyze`, field `image`, header `X-Staff-API-Key`                                                       |
| DB test       | `psycopg.connect(...); select 1` → `(1,)`                                                                             |
| Model version | `0.1.0-smoke` (from `MODEL_VERSION`)                                                                                  |
| Weights       | `D:\models\roadwatch_v0.1.0_smoke.pt` (not in Git)                                                                    |
| DB host       | `aws-0-eu-central-1.pooler.supabase.com:5432` (session pooler)                                                        |
| Class count   | model = 7, contract/vocabulary = 4 (mismatch → contract-change)                                                       |
| Severity      | **stub** (not real yet)                                                                                               |

---

## 9. Safety rules

- Never commit `.env`, `DATABASE_URL`, `SUPABASE_SERVICE_KEY`, or weights.
- Never paste real secrets into chat or issues. Mask with `:****@`.
- If a secret was exposed, rotate the database password in **Project Settings → Database**, then notify the team so their `.env` files are updated.
- Staff-only endpoints must reject unauthenticated requests; do not hardcode predictions in the real pipeline.
- Treat DBSCAN clusters as suggestions; never delete or merge reports.
- Label all AI output as preliminary.