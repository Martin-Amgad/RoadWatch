# RoadWatch VLM Workflows Guide

This guide covers the VLM tools under `ml/vlm/`: offline severity pre-labeling,
human review, the HTTP severity-assessment service, and the separate VLM
benchmark. Run commands from the repository root unless noted otherwise.

## 1. What the VLM tools do

| Workflow | Purpose | Entry point |
| --- | --- | --- |
| Offline pre-labeling | Draft severity labels for a manifest or folder of already-cropped images; checkpoint results and separate labels for automatic acceptance or human review. | [`prelabel_dataset.py`](prelabel_dataset.py) |
| Human review | Review a pre-labeling queue, accept or correct severity, and save verification notes. | [`review_queue_cli.py`](review_queue_cli.py) |
| Severity service | Assess one or more already-cropped detector outputs through a FastAPI app backed by Gemini. It does not run object detection. | [`roadwatch_vlm_service.py`](roadwatch_vlm_service.py) |
| Model benchmark | Compare configured hosted VLMs on a prepared crop sample and report agreement, errors, repeatability, and operational metrics. | [`benchmark/README.md`](benchmark/README.md) |

These are related but separate workflows. Pre-labeling creates candidate
training labels; the service assesses crops on request; the benchmark evaluates
models. They do not automatically feed results into one another or replace the
YOLO detector. VLM severity is an image-based estimate and should be treated as
preliminary, with human review where indicated.

```text
ml/vlm/
├── prelabel_dataset.py
├── review_queue_cli.py
├── roadwatch_vlm_service.py
├── VLM Pre-Labeling Sprint Guide.md
└── benchmark/
    ├── config.yaml
    ├── README.md
    ├── data/
    ├── prompts/
    ├── results/
    └── src/
```

## 2. Environment, API keys, and data handling

Use the repository's `.venv` and run commands from the repository root so
`ml/data/...` paths resolve consistently. The pre-labeler and service do not
have a separate `requirements.txt`; the benchmark has its own dependency file.
Install only the dependencies needed for the workflow:

```powershell
# Offline pre-labeling and review
python -m pip install google-genai pandas Pillow pydantic python-dotenv

# FastAPI severity service (in addition to the pre-labeling dependencies)
python -m pip install fastapi uvicorn python-multipart

# Benchmark
python -m pip install -r .\ml\vlm\benchmark\requirements.txt
```

Create a repository-root `.env` for provider credentials. Use only keys for
providers you are authorized to call:

```dotenv
GEMINI_API_KEY=your_Gemini_key
GEMINI_API_KEYS=optional_comma_separated_keys_for_offline_prelabeling
GROQ_API_KEY=your_Groq_key
```

Create a Gemini key in [Google AI Studio](https://aistudio.google.com/apikey);
use a key and project authorized for this dataset and provider usage.

- The offline pre-labeler prefers `GEMINI_API_KEYS` when set and otherwise
  falls back to `GEMINI_API_KEY`. The list is comma-separated; duplicate keys
  are removed.
- The severity service reads `GEMINI_API_KEY`.
- The benchmark reads the environment variables configured for each model in
  `ml/vlm/benchmark/config.yaml` (currently Gemini and Groq keys).
- The scripts load the repository-root `.env`. Never put credentials in
  source, YAML configuration, reports, or commits. Do not print or share keys.
- Image crops are sent to external model providers. Confirm dataset permissions
  and privacy approval before sending them. See
  [`../../data/README.md`](../../data/README.md) for repository data-handling
  rules. Provider quotas and pricing change; check the provider account rather
  than relying on a fixed quota estimate.

## 3. Offline severity pre-labeling

[`prelabel_dataset.py`](prelabel_dataset.py) uses
`gemini-3.5-flash-lite` to assess crops. The output schema has severity
`low`, `medium`, `high`, or `ungradable`, confidence, a human-review flag,
visual evidence, and a short rationale. The pre-labeling workflow supports
these seven classes:

`longitudinal_crack`, `transverse_crack`, `alligator_crack`, `pothole`,
`trash_pile`, `drainage_issues`, `damaged_infrastructure`.

### Input formats

`--input` is required and can be either:

1. A CSV manifest with `object_id`, `class_name`, and `crop_path` columns.
2. A directory of `.jpg`, `.jpeg`, `.png`, `.webp`, or `.bmp` crops. The class
   defaults to each image's parent-folder name; use `--default-class` for a
   flat folder.

Image paths in the manifest are interpreted by the running process; run from
the repository root when using repository-relative paths.

### Run a three-shard campaign

The original sprint split a 10,500-crop pool into three disjoint 3,500-crop
shards. Download and extract only the assigned shard bundle under `ml/data/`.
Shard 1 uses the shared `shards/` manifest and `unlabeled_pool/crops/`; shards
2 and 3 use their bundle's manifest and crops.

Expected input layout:

```text
ml/data/
├── shards/manifest_shard_1_of_3.csv
├── unlabeled_pool/crops/                 # Shard 1 images
├── shard_2_bundle/
│   ├── manifest_shard_2_of_3.csv
│   └── crops/
└── shard_3_bundle/
    ├── manifest_shard_3_of_3.csv
    └── crops/
```

Use concurrency `1` for the shared, quota-sensitive sprint. Follow the
provider's current rate and daily limits; do not assume a fixed reset time or
request allowance.

```powershell
# Shard 1
python ml/vlm/prelabel_dataset.py --input ml/data/shards/manifest_shard_1_of_3.csv --output-dir ml/data/shard_1_out --concurrency 1

# Shard 2
python ml/vlm/prelabel_dataset.py --input ml/data/shard_2_bundle/manifest_shard_2_of_3.csv --output-dir ml/data/shard_2_out --concurrency 1

# Shard 3
python ml/vlm/prelabel_dataset.py --input ml/data/shard_3_bundle/manifest_shard_3_of_3.csv --output-dir ml/data/shard_3_out --concurrency 1
```

Do not run a teammate's shard unless assigned. For a different manifest or
folder, use a unique output directory.

### Options and outputs

| Option | Default | Meaning |
| --- | --- | --- |
| `--input` | Required | Manifest CSV or crop directory. |
| `--output-dir` | `ml/data/prelabeled_severity` | Destination for checkpoint and CSV outputs. |
| `--default-class` | None | Class for a flat image folder without class subfolders. |
| `--confidence-threshold` | `0.75` | Minimum confidence for automatic acceptance. |
| `--concurrency` | `4` | Maximum concurrent Gemini workers; lower it to respect quotas. |
| `--no-resume` | Off | Reprocess input rather than skipping successful IDs. Use a fresh output directory for a full rerun; this flag does not delete an existing JSONL checkpoint. |

Each output folder contains:

- `raw_teacher_predictions.jsonl` — per-crop checkpoint records, written as
  processing completes.
- `all_teacher_predictions.csv` — flattened predictions in manifest order.
- `auto_accepted_labels.csv` — successful, gradable predictions above the
  confidence threshold that are not flagged for review.
- `review_queue.csv` — errors, ungradable predictions, low-confidence results,
  or predictions flagged for review. It includes blank human-verification and
  notes columns.

On resume, only JSONL rows with `status == "ok"` are skipped; failed rows are
retried. If all configured API keys become rate-limited/exhausted, progress is
checkpointed and the command can be rerun after resolving quota. Check the
provider dashboard for current quota status. Keys rotate between requests;
rate-limited keys cool down for 60 seconds and a key is retired after five
consecutive rate limits. Transient 5xx responses use exponential-backoff
retries.

To inspect a run's status counts (replace the path with the assigned output):

```powershell
python -c "import collections,json; p='ml/data/shard_2_out/raw_teacher_predictions.jsonl'; counts=collections.Counter(json.loads(line)['status'] for line in open(p, encoding='utf-8') if line.strip()); print(dict(counts))"
```

## 4. Human review of pre-labels

Use [`review_queue_cli.py`](review_queue_cli.py) to review rows from
`review_queue.csv`. For example:

```powershell
python ml/vlm/review_queue_cli.py --queue ml/data/shard_2_out/review_queue.csv
```

Options:

- `--queue`: queue CSV; default is
  `ml/data/prelabeled_severity/review_queue.csv`.
- `--class-name`: optional exact class filter, such as `pothole`.

On Windows, the CLI opens each crop in the default image viewer. Decisions are
`l`/`low`, `m`/`medium`, `h`/`high`, or `u`/`ungradable`; `a` accepts a valid
VLM severity, `s` skips, and `q` quits. It saves each decision immediately to
`human_verified_severity` and optional `human_notes`. Missing crops are marked
ungradable with a `missing_crop_file` note.

Keep the original output files. Share only the assigned output folder with the
project owner when a shard is complete; do not include crop images unless
specifically requested.

## 5. Gemini severity-assessment service

[`roadwatch_vlm_service.py`](roadwatch_vlm_service.py) defines a standalone
FastAPI app. It accepts crops that have already been detected and cropped; it
does not accept a full scene for YOLO detection. It uses
`gemini-3.5-flash-lite` by default and requires `GEMINI_API_KEY`.

Start it locally from the repository root:

```powershell
python -m uvicorn ml.vlm.roadwatch_vlm_service:app --host 127.0.0.1 --port 8000
```

The app initializes the Gemini client at startup. Its routes are:

| Route | Request | Result |
| --- | --- | --- |
| `GET /health` | None | Readiness status and active model ID (`uninitialized` before startup). |
| `POST /assess-severity` | Multipart `file` and `class_name` | Assessment and telemetry for one crop. |
| `POST /assess-severity/batch` | Repeated multipart `files` and matching `class_names`; optional `max_concurrency` | Per-file status/results plus batch totals. |

FastAPI's interactive endpoint page is available at
`http://127.0.0.1:8000/docs` while the local service is running. A single-crop
request can be sent from PowerShell with:

```powershell
curl.exe -X POST http://127.0.0.1:8000/assess-severity -F "file=@.\path\to\crop.jpg" -F "class_name=pothole"
```

The service accepts these `class_name` values:
`alligator_crack`, `damaged_infrastructure`, `longitudinal_crack`, `pothole`,
and `transverse_crack`. These are the service's current typed classes; they are
not the seven-class list used by the offline pre-labeler.

Assessment output includes severity (`low`, `medium`, `high`, or `ungradable`),
confidence, `needs_review`, visual evidence, and a reason. Telemetry includes
model ID, latency, token counts, retries, and whether the API call was skipped.
For crops smaller than 32x32 pixels, the service returns `ungradable` and skips
the provider call. Low-confidence and ungradable predictions are flagged for
review.

Batch requests allow at most 25 files; supply one class name per file.
`max_concurrency` is limited to 1-10 and defaults to 4. Single requests reject
empty or invalid uploads. Batch requests reject an empty file list, mismatched
field counts, or more than 25 files; empty or invalid individual files are
reported as per-file errors. Transient provider responses (429, 500, 502, 503,
or 504) are retried up to four times with exponential backoff; a persistent
single-request failure may return HTTP 503.

The service has no authentication middleware. Keep it bound to localhost for
development; do not expose it to an untrusted network without adding an
approved authentication and deployment layer. It forwards crop images to
Gemini. The focused service tests are in
[`../tests/test_roadwatch_vlm_service.py`](../tests/test_roadwatch_vlm_service.py).

## 6. VLM model benchmark

The benchmark under [`benchmark/`](benchmark/) evaluates providers on
preselected crops; it is not the online service and does not run YOLO. Its
configuration is [`benchmark/config.yaml`](benchmark/config.yaml), and its
full operating guide is [`benchmark/README.md`](benchmark/README.md). Consult
that guide for the exact source-dataset layout and licensing notes, class
mappings, every configuration option, metrics, current implementation gaps,
and troubleshooting.

The checked-in configuration currently names these models:

| Config name | Provider/model | Key |
| --- | --- | --- |
| `gemini_flash` | Gemini `gemini-3.5-flash-lite` | `GEMINI_API_KEY` |

The benchmark code supports additional providers, but they are not configured
for the current run. Use `config.yaml` as the source of truth if model IDs or
key names change. It currently lists seven target classes, while the checked-in
validation report and parts of the detailed benchmark guide describe an older
five-class, 150-object sample. Regenerate and validate the sample before using
those historical counts to estimate requests or report current results.

The benchmark workflow is:

1. `prepare_sample.py` selects annotated objects and writes a manifest.
2. `crop_objects.py` creates padded crops.
3. `validate_sample.py` checks the sample and writes a report/contact sheet.
4. `prepare_reference_set.py` creates independent human-label sheets.
5. Annotators label the reference crops; `adjudicate_reference.py` resolves
   agreement/disagreement into reference labels.
6. `test_connections.py` sends a smoke request to configured providers.
7. `run_benchmark.py` runs model predictions; `repeatability_test.py` is an
   optional repeat-call experiment.
8. `evaluate_benchmark.py` computes comparisons; `generate_report.py` writes
   the final decision report.

For example, the benchmark is run from the repository root using its own
configuration:

```powershell
python ml/vlm/benchmark/src/prepare_sample.py --config ml/vlm/benchmark/config.yaml
python ml/vlm/benchmark/src/crop_objects.py --config ml/vlm/benchmark/config.yaml
python ml/vlm/benchmark/src/validate_sample.py --config ml/vlm/benchmark/config.yaml
python ml/vlm/benchmark/src/prepare_reference_set.py --config ml/vlm/benchmark/config.yaml --per-class 10 --annotators annotator_1 annotator_2
python ml/vlm/benchmark/src/test_connections.py --config ml/vlm/benchmark/config.yaml
python ml/vlm/benchmark/src/run_benchmark.py --config ml/vlm/benchmark/config.yaml --model gemini_flash --sleep 2
python ml/vlm/benchmark/src/repeatability_test.py --config ml/vlm/benchmark/config.yaml --sleep 2
python ml/vlm/benchmark/src/adjudicate_reference.py --config ml/vlm/benchmark/config.yaml
python ml/vlm/benchmark/src/evaluate_benchmark.py --config ml/vlm/benchmark/config.yaml
python ml/vlm/benchmark/src/generate_report.py --config ml/vlm/benchmark/config.yaml
```

Human annotations must be complete and disagreements adjudicated before
interpreting reference-set scores. The benchmark can still report incomplete
prediction runs, so check completion and error counts. Use a copied config with
separate output paths for a new prompt, model, or dataset; successful object
IDs are resumed by default. `--retry-errors` reruns failed records only.

The configured output paths place the selected sample under
`benchmark/data/benchmark_sample/`, human labels under `benchmark/data/reference/`,
predictions under `benchmark/results/predictions/`, metrics under
`benchmark/results/evaluation/`, and the final report under
`benchmark/results/final/`.

Generated crops and benchmark results are local outputs. Raw provider responses
and reference labels may be sensitive; review the benchmark guide and Git ignore
rules before sharing or staging any files.

## 7. General operating rules

- Keep VLM output preliminary. It is not a professional engineering
  assessment and should not silently replace human review.
- Do not send images to a hosted provider unless dataset terms and privacy
  approvals permit it.
- Keep each run's input manifest, config, model/provider, and output directory
  together. Do not mix outputs from changed prompts or datasets.
- Keep credentials, raw datasets, crops, local labels, and generated results
  out of commits unless the data owner has approved the specific files.
- For shard pre-labeling, follow the assignment and share the output folder
  only; retain checkpoints for resume.
- For benchmark-specific data preparation, results, metrics, safe reruns, and
  known limitations, use [`benchmark/README.md`](benchmark/README.md).
