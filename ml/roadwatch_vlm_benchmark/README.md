# RoadWatch VLM Road-Damage Severity Benchmark

This guide explains the benchmark from the beginning: what it measures, how to
prepare the source data and human reference labels, how to configure model
access, how to run each stage, and how to interpret the generated results.
Commands below assume the current working directory is the RoadWatch repository
root.

## 1. Purpose and scope

RoadWatch's production damage detector identifies and localizes road defects.
This benchmark evaluates a different question: **given a crop that already
contains one identified defect, can a vision-language model (VLM) judge its
visible physical severity consistently?**

The pipeline does not train a model, run YOLO inference, or change the RoadWatch
API. It:

1. Reads existing YOLO-format image annotations and maps selected source labels
   to five benchmark categories.
2. Selects 30 objects per category using a fixed seed and creates padded JPEG
   crops.
3. Optionally prepares a 50-object human reference set (10 per category,
   independently labeled by two people).
4. Sends crops and a severity prompt to configured remote VLM APIs.
5. Validates each response against a strict JSON schema.
6. Compares predictions with the human-adjudicated reference set and reports
   accuracy, agreement, safety-related errors, latency, and repeatability.

The five canonical categories are `pothole`, `alligator_crack`,
`longitudinal_crack`, `transverse_crack`, and `damaged_infrastructure`. The
allowed severity answers are `low`, `medium`, `high`, and `ungradable`.

This is an evaluation pipeline, not an automated safety certification. Human
labels, dataset quality, changing hosted models, and incomplete API runs all
affect the conclusions.

## 2. Important current implementation notes

Read these before treating a run as complete:

- **A configured source is currently unusable without conversion.** The
  configuration includes `Attain_SMP_WS_V2.0`, but its current `Labels` folder
  contains XML annotations. `prepare_sample.py` scans only `*.txt` YOLO labels,
  so that source contributes no candidates in the inspected checkout. Convert
  its annotations to the expected YOLO text format, or remove that dataset
  entry from a separate run configuration.
- **India is included by configuration but set aside in the exclusion log.**
  `config.yaml` includes `N-RDD2024_india`, while
  [`data/datasets/EXCLUSION_LOG.md`](../../data/datasets/EXCLUSION_LOG.md)
  records the India subset as provisionally set aside due to annotation quality.
  Decide which policy applies before producing a result intended for sharing.
- **Estimated API costs are not currently populated.** `vlm_providers.py` reads
  `input_price_per_million_tokens` and `output_price_per_million_tokens`, but
  the checked-in model entries use `input_cost_per_1m_tokens_usd` and
  `output_cost_per_1m_tokens_usd`. Those values are not read by the code, so
  cost fields are normally `null`. Use the names expected by the code and
  current provider pricing if you need cost estimates.
- **Some per-model sampling options are currently ignored.** Requests use
  `benchmark.temperature` and `benchmark.max_output_tokens`; the similarly
  named per-model `temperature` and `max_tokens` fields are not used by the
  adapters.
- `prompt_version` is recorded in prediction rows but is not used to determine
  whether an existing row can be resumed. The runner skips existing successful
  rows by `object_id`; use a new output directory for a changed prompt or
  experiment.
- The final report generator can produce a report from partial prediction runs.
  Check completion and error counts before interpreting its recommendations.
- The model names and commands in this guide match the current `config.yaml`.
  Model availability, provider quotas, and pricing can change; confirm access
  with each provider before a full run.

## 3. Pipeline and execution order

```text
Raw images + YOLO .txt labels
        |
        v
prepare_sample.py  -> sample_manifest.csv
        |
        v
crop_objects.py    -> padded JPEG crops + updated manifest
        |
        v
validate_sample.py -> validation report + contact sheet
        |
        +------------------------------+
        |                              |
        v                              v
prepare_reference_set.py          test_connections.py
human_labels.csv                  (one API request/model)
        |                              |
two independent annotators            v
        |                         run_benchmark.py
adjudicate_reference.py           (150 crops/model)
        |                              |
        +--------------+---------------+
                       |
                       v
repeatability_test.py (optional, 20 crops x 2/model)
                       |
                       v
evaluate_benchmark.py -> evaluation tables and metrics
                       |
                       v
generate_report.py    -> benchmark_decision_report.md
```

The human reference process is required for accuracy/agreement metrics and the
final decision report. The API prediction run does not depend on human labels;
however, it must be completed for each configured model to compare full-sample
operational statistics. The repeatability run is a separate optional
experiment, but run it before evaluation if its summary should appear in the
evaluation outputs.

## 4. Folder and file map

```text
ml/roadwatch_vlm_benchmark/
├── README.md
├── config.yaml
├── requirements.txt
├── run_benchmark.py                 # Duplicate runner; use src/run_benchmark.py
├── prompts/
│   └── severity_prompt.txt          # Prompt with the required {CLASS_NAME} placeholder
├── src/
│   ├── utils.py                     # YAML, logging, YOLO class-map and box helpers
│   ├── prepare_sample.py            # Scan annotations and build the sample manifest
│   ├── crop_objects.py              # Create padded JPEG object crops
│   ├── validate_sample.py           # Check manifest, source files and crops
│   ├── prepare_reference_set.py     # Create two annotator sheets and reference sheet
│   ├── label_helper.py              # Windows interactive CSV labeling helper
│   ├── adjudicate_reference.py      # Copy unanimous labels; leave disagreements to resolve
│   ├── response_schema.py           # Prompt loading and strict response validation
│   ├── vlm_providers.py             # Google, OpenAI-compatible and Anthropic adapters
│   ├── test_connections.py          # One-crop request and schema test for every model
│   ├── run_benchmark.py             # Resumable main inference runner
│   ├── repeatability_test.py        # Repeated inference on a stratified subset
│   ├── evaluate_benchmark.py        # Human/model metrics, confusion matrices and consensus
│   ├── generate_report.py           # Final decision report from generated metrics
│   ├── evaluate.py                  # Empty placeholder; not an executable pipeline step
│   └── cost_analysis.py             # Empty placeholder; not an executable pipeline step
├── data/                             # Local generated inputs; mostly Git-ignored
│   ├── benchmark_sample/
│   │   ├── sample_manifest.csv
│   │   ├── crops/
│   │   ├── contact_sheet.jpg
│   │   └── validation_report.md
│   └── reference/
│       ├── ANNOTATION_GUIDE.md
│       ├── human_labels.csv
│       ├── adjudicated_labels.csv
│       └── reference_contact_sheet.jpg
└── results/                          # Generated prediction, evaluation and report files
```

Source datasets live outside this folder under `data/datasets/raw/`. The
benchmark reads them; it does not download, extract, or convert them.

Important files to understand:

- **`config.yaml`** — sampling settings, source dataset paths and class maps,
  output paths, API settings, and model identifiers. Copy it for an experiment
  rather than changing the shared default.
- **`requirements.txt`** — Python packages used by the scripts and provider
  adapters.
- **`prompts/severity_prompt.txt`** — model instructions. It must contain
  `{CLASS_NAME}`, which is replaced with the canonical category for each crop.
- **`sample_manifest.csv`** — generated source/object metadata. The first
  sampling stage creates it; cropping adds crop paths and crop coordinates.
- **`human_labels.csv` / `adjudicated_labels.csv`** — generated and manually
  completed reference labels. The adjudication script rewrites the latter.
- **`results/`** — generated and resumable outputs, not source inputs.

The top-level `run_benchmark.py` is a second copy of the runner. The commands in
this guide use `src/run_benchmark.py`, which is the version imported by the
other `src` pipeline scripts. `src/evaluate.py` and `src/cost_analysis.py` are
empty placeholders; use `src/evaluate_benchmark.py` for evaluation.

## 5. Prerequisites and environment setup

### Required

- A RoadWatch checkout with this folder.
- Python **3.10 or newer** (the source uses modern union type syntax).
- Internet access to send image crops to the configured model providers.
- Provider accounts/API keys with access to the configured model IDs and enough
  quota for the run.
- Local disk space for source datasets, 150 generated crops, and result files.

No GPU is needed: image preparation and evaluation run locally on CPU; VLM
inference is performed by remote APIs.

### Windows PowerShell setup

Run these commands from the repository root:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r .\ml\roadwatch_vlm_benchmark\requirements.txt
python -m pip check
```

If PowerShell blocks activation, allow it for the current terminal only, then
activate the environment:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

The requirements use minimum-version constraints rather than a complete
lockfile, so two installs made at different times can resolve different
versions. Record the installed versions for a published experiment:

```powershell
python -m pip freeze > .\ml\roadwatch_vlm_benchmark\environment-freeze.txt
```

Do not commit a local environment freeze unless it is intentionally part of the
experiment record and has been reviewed.

### API keys

The current configuration makes requests to Google Gemini and Groq:

| Configured model | Provider | Environment variable |
| --- | --- | --- |
| `gemini_flash` (`gemini-3.5-flash-lite`) | Gemini | `GEMINI_API_KEY` |
| `qwen_vision_groq` (`qwen/qwen3.8-27b`) | Groq OpenAI-compatible API | `GROQ_API_KEY` |
| `gemma4_ai_studio` (`gemma-4-31b-it`) | Gemini | `GEMINI_API_KEY` |

Create a repository-root `.env` file and add the keys for the providers you
will run:

```dotenv
GEMINI_API_KEY=replace_with_your_Gemini_key
GROQ_API_KEY=replace_with_your_Groq_key
```

`src/utils.py` loads `.env` with `python-dotenv`. The root `.gitignore` excludes
`.env`; never put real credentials in `config.yaml`, source code, or a committed
file. `OPENROUTER_API_KEY` is not used by the current configuration.

The code also contains an Anthropic adapter, and its package is in
`requirements.txt`, but no Anthropic model is currently configured. Adding a
provider requires a valid provider adapter value, model ID, environment
variable, and (for OpenAI-compatible endpoints) a `base_url`.

**Privacy:** every model request sends the crop and prompt to the selected
provider. Confirm dataset and provider terms allow this use. Do not send private
or citizen-submitted images without authorization.

## 6. Dataset and input preparation

### Sources and permissions

The current configuration points to:

1. Attain SMP road-distress datasets. The YAML metadata links to
   [Attain Lab's dataset page](https://attain.aut.ac.ir/Datasets). The checked-in
   YAML comments credit Attain Lab but do not state a license; verify the terms
   and obtain the permitted release before use.
2. N-RDD2024. The dataset record is available on
   [Mendeley Data](https://data.mendeley.com/datasets/27c8pwsd6v). The current
   configuration expects country-specific YOLO-format extracts, not an
   untouched archive.

There is **no download/extraction/conversion script** in this folder. Obtain
approved copies, review their licenses, and arrange the files in the exact
paths below. Do not commit raw datasets; see the repository's
[`data/README.md`](../../data/README.md) for its data-handling rules.

### Required directory layout

Paths are interpreted from the repository root, not relative to `config.yaml`.
For Attain v1, the active layout is:

```text
data/datasets/raw/Attain/Attain_SMP_WS_V1.0/
├── Attain_SMP_WS_V1.0_data.yaml
├── Images/
│   └── <image-stem>.jpg
└── Labels/
    └── <same-image-stem>.txt
```

For each configured N-RDD country subset:

```text
data/datasets/raw/N-RDD2024/extracted/<subset>/
├── data.yaml
└── train/
    ├── images/
    │   └── <image-stem>.<jpg|jpeg|png|bmp|webp>
    └── labels/
        └── <same-image-stem>.txt
```

The six exact `<subset>` directory names in `config.yaml` are:
`china-motorbike_txt`, `Czech Republic_txt`, `india_txt`, `japan_txt`,
`norway_txt`, and `USA_txt`. The code scans only the configured image/label
directories and only `*.txt` files directly inside the configured label
directory; it does not recursively scan nested subdirectories or use the YAML's
train/validation/test paths to locate files.

The class map is read from each dataset's `data.yaml` `names` field. Class names
must match the keys under that dataset's `class_mapping` in `config.yaml`
exactly. Label rows must be YOLO text: a numeric class ID followed by either
four normalized bounding-box values (`x_center y_center width height`) or an
even number of normalized polygon coordinates. Image and label filenames must
share the same stem. The code searches for `.jpg`, `.jpeg`, `.png`, `.bmp`, and
`.webp` images.

### Active class mappings

| Dataset entry | Source annotation classes used by the config | Canonical benchmark class |
| --- | --- | --- |
| `Attain_SMP_WS_V1.0` | `Alligator crack - High`, `Alligator crack - Low`, `Alligator crack - low` | `alligator_crack` |
| `Attain_SMP_WS_V1.0` | `Pothole - High`, `Pothole - Low` | `pothole` |
| `Attain_SMP_WS_V1.0` | `Manhole - High`, `Manhole - Low` | `damaged_infrastructure` |
| Each configured N-RDD subset | `D00`, `D10`, `D20`, `D40` | `longitudinal_crack`, `transverse_crack`, `alligator_crack`, `pothole`, respectively |

All other classes are ignored by the sample builder. The `Attain_SMP_WS_V2.0`
entry maps classes too, but the current local labels are XML and therefore are
not parsed by this code.

### Validate the source data and sample

First check that the required configured folders exist. The sampling script
also logs how many label files it scans for each dataset:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\prepare_sample.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

If it reports a class shortage, it writes a manifest and then exits with an
error. Check the source paths, class-name spelling, `names` order/class IDs,
YOLO label format, image/label stems, and whether there are at least 30
eligible annotations for every target class.

The sampling script is deterministic for the same ordered inputs and seed. It
selects up to 30 candidates per class, spread across source datasets and
bounding-box area strata, with at most one selected object per image per class.
It only uses data available in the configured folders.

## 7. Configuration

`config.yaml` is loaded as YAML, but most paths are ordinary filesystem paths
resolved from the process's current working directory. Run commands from the
repository root. Make a separate config copy for experiments; update the output
paths in that copy so a run cannot overwrite another experiment.

### Sampling and classes

```yaml
sampling:
  seed: 42
  objects_per_class: 30
  max_objects_per_image_per_class: 1
  crop_padding_fraction: 0.25

target_classes:
  - pothole
  - alligator_crack
  - longitudinal_crack
  - transverse_crack
  - damaged_infrastructure
```

- `seed` controls the deterministic sampling order.
- `objects_per_class` controls the sample size; five classes × 30 objects gives
  150 crops.
- `max_objects_per_image_per_class` limits how many selected objects of one
  class can come from the same source image.
- `crop_padding_fraction` expands each bounding box by that fraction on each
  side, clamped to image boundaries.
- Do not rename canonical target classes unless you also update source mappings,
  prompts, and all downstream label/evaluation expectations.

### Datasets

Each item in `datasets` has:

- `name`: identifier recorded in the manifest and results.
- `root`: dataset root, relative to the repository root.
- `data_yaml`: class-name mapping file, relative to `root` unless absolute.
- `images_dir` and `labels_dir`: directories scanned by the code, relative to
  `root` unless absolute.
- `class_mapping`: exact source `names` value to canonical target class.

The default config includes two Attain entries and six N-RDD country entries.
The `Attain_SMP_WS_V2.0` source currently needs label conversion before it can
contribute candidates. The `N-RDD2024_india` entry is present despite the
provisional exclusion in `data/datasets/EXCLUSION_LOG.md`; decide whether to
keep it for the experiment.

### Paths

The `paths` section selects the sample manifest, crop directory, reference
files, prompt, and results directories. All paths are relative to the
repository root in the checked-in config. Important output entries:

```yaml
paths:
  manifest_file: ml/roadwatch_vlm_benchmark/data/benchmark_sample/sample_manifest.csv
  crops_dir: ml/roadwatch_vlm_benchmark/data/benchmark_sample/crops
  human_labels: ml/roadwatch_vlm_benchmark/data/reference/human_labels.csv
  adjudicated_labels: ml/roadwatch_vlm_benchmark/data/reference/adjudicated_labels.csv
  predictions_dir: ml/roadwatch_vlm_benchmark/results/predictions
  evaluation_dir: ml/roadwatch_vlm_benchmark/results/evaluation
  final_dir: ml/roadwatch_vlm_benchmark/results/final
```

If you change these, keep every pipeline step pointed at the same config.
For a separate experiment, copy the file and give it separate paths:

```powershell
Copy-Item .\ml\roadwatch_vlm_benchmark\config.yaml .\ml\roadwatch_vlm_benchmark\config_experiment.yaml
```

Edit `config_experiment.yaml` before using it. In particular, change the
manifest, crops, reference, predictions, evaluation, and final paths if the
experiment should be isolated from the default run.

### Benchmark and model settings

- `benchmark.prompt_version`: free-form tag written into prediction records.
- `benchmark.max_retries`: retry count for transient API failures.
- `benchmark.timeout_seconds`: request timeout.
- `benchmark.temperature`: actual temperature sent to adapters.
- `benchmark.max_output_tokens`: actual output token limit.
- `benchmark.repeatability_sample_size` and `benchmark.repetitions`: repeat test
  size and number of passes per object (defaults: 20 objects, 2 repetitions).
- Each model's `name`, `provider`, `model_id`, and `api_key_env` select the
  adapter, remote model, and required environment variable.
- `base_url` is used by OpenAI-compatible endpoints, such as Groq.
- Provider price fields are read as `input_price_per_million_tokens` and
  `output_price_per_million_tokens`. Configure these using verified current
  prices if costs should be estimated. The currently checked-in
  `input_cost_per_1m_tokens_usd` / `output_cost_per_1m_tokens_usd` names do not
  match what the adapter reads.

The supported provider values in code are `google`/`gemini`,
`openai`/`openai_compatible`/`openrouter`/`groq`, and `anthropic`. A provider
must have its matching key in the process environment. The current model
entries are the source of truth for the three models run by the commands below.

### Prompt

`prompts/severity_prompt.txt` is sent with each crop. The runner substitutes
`{CLASS_NAME}` with the canonical class name. Keep the output schema compatible
with `src/response_schema.py`:

```json
{
  "severity": "low | medium | high | ungradable",
  "confidence": 0.85,
  "visual_evidence": ["Short visible observation"],
  "reason": "Brief explanation based on visible evidence",
  "needs_review": false
}
```

The response parser accepts raw JSON or JSON inside a Markdown code fence. It
rejects invalid JSON, unsupported severity values, and invalid field types.

## 8. Complete setup and run

### Step 1: Prepare a clean Python environment

Follow [Environment setup](#5-prerequisites-and-environment-setup), create the
root `.env`, and confirm the configured providers allow requests. You do not
need API keys just to build and validate the sample or prepare human labels.

### Step 2: Build the 150-object manifest

```powershell
python .\ml\roadwatch_vlm_benchmark\src\prepare_sample.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

Reads every configured dataset's `data.yaml`, images, and YOLO `.txt` labels;
maps supported classes; and writes `data/benchmark_sample/sample_manifest.csv`
as selected by `config.yaml`. The generated IDs follow
`<canonical_class>_<four-digit-index>`, for example `pothole_0001`.

### Step 3: Generate padded crops

```powershell
python .\ml\roadwatch_vlm_benchmark\src\crop_objects.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

Reads the manifest and source images, creates native-size RGB JPEG crops with
the configured padding, and adds crop paths/coordinates to the manifest. It
overwrites crop files with the same object IDs.

### Step 4: Validate the sample

```powershell
python .\ml\roadwatch_vlm_benchmark\src\validate_sample.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

Checks required manifest columns, duplicate IDs, expected object counts per
class, source-image readability, bounding boxes, crop file names/readability,
and crop dimensions. It creates a validation report and a contact sheet. It
exits non-zero if validation fails. **Do not proceed to model requests unless
the report says `PASSED`.**

### Step 5: Prepare and complete human labels

Create the two independently shuffled annotation sheets and the 50-crop
reference contact sheet:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\prepare_reference_set.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --per-class 10 --annotators annotator_1 annotator_2
```

This creates 100 rows in `human_labels.csv` (50 objects per annotator) and 50
blank rows in `adjudicated_labels.csv`. It refuses to overwrite existing
reference files by default. `--overwrite` regenerates both CSVs and **destroys
any labels already entered**; use it only when intentionally starting over.

On Windows, the interactive helper opens each crop with the system image
viewer, accepts severity keys, and saves after each entry:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\label_helper.py --annotator annotator_1
python .\ml\roadwatch_vlm_benchmark\src\label_helper.py --annotator annotator_2
```

The helper is Windows-specific because it uses `os.startfile`. Alternatively,
edit `human_labels.csv` in a spreadsheet or text editor while preserving the
columns and object IDs. For each annotator, fill `severity` with exactly
`low`, `medium`, `high`, or `ungradable`; `notes` are optional. Keep the
annotators independent: do not show either annotator the other person's labels.

### Step 6: Check model connectivity and response format

This sends one API request to each configured model using the first crop in the
manifest. It does not save prediction output:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\test_connections.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

Optionally select a particular manifest object:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\test_connections.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --object-id pothole_0001
```

This step requires a valid API key for every configured model, a prepared
manifest/crop, provider internet access, and available quota. It makes three
requests with the current configuration.

### Step 7: Run the main benchmark

The runner makes one request per new object per model. The current sample has
150 objects, so the complete three-model run makes up to 450 inference
requests. Follow provider quotas; increase `--sleep` or use `--limit` to pace
or divide a run.

```powershell
python .\ml\roadwatch_vlm_benchmark\src\run_benchmark.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --model gemini_flash --sleep 2
python .\ml\roadwatch_vlm_benchmark\src\run_benchmark.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --model qwen_vision_groq --sleep 2
python .\ml\roadwatch_vlm_benchmark\src\run_benchmark.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --model gemma4_ai_studio --sleep 2
```

To try a small batch first, add `--limit 5` to a command. Later run the command
without `--limit` to process remaining objects. Existing successful object IDs
are skipped. Rows with `api_error` or `schema_error` are also skipped by
default; retry those rows with:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\run_benchmark.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --model gemini_flash --retry-errors --sleep 2
```

Repeat for another model if needed. The runner writes a JSONL record as it
finishes each object, so it can resume after interruption. Changing a prompt,
model version, or dataset while keeping the same output directory can mix
different experiments: existing successful IDs will be skipped.

### Step 8: Run the optional repeatability experiment

The repeatability test selects 20 objects across classes and sends each object
twice to each configured model (up to 120 requests total with three models).
Run after crops have passed validation:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\repeatability_test.py --config .\ml\roadwatch_vlm_benchmark\config.yaml --sleep 2
```

To run only one model, add `--model gemini_flash`. It resumes completed
model/object/repetition keys; use `--retry-errors` to rerun failed requests.

### Step 9: Adjudicate the human reference labels

After both annotators have filled all 50 rows, generate the initial
adjudicated-label file:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\adjudicate_reference.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

The script requires exactly two annotators, identical object-ID sets, no blank
labels, and only the four allowed severity values. It copies unanimous
judgments to `adjudicated_labels.csv` and leaves disagreements blank, with
annotator notes in `adjudication_notes`. Resolve every disagreement manually
in that file. **The script rewrites this file every time it runs**, so back it
up and do not rerun it after manual resolution unless you intend to regenerate
the initial adjudication.

### Step 10: Evaluate and generate the final report

Run evaluation only after the manifest, adjudicated labels, and model
predictions exist:

```powershell
python .\ml\roadwatch_vlm_benchmark\src\evaluate_benchmark.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
python .\ml\roadwatch_vlm_benchmark\src\generate_report.py --config .\ml\roadwatch_vlm_benchmark\config.yaml
```

Evaluation can score the valid predictions that are present; it does not fail
just because some model outputs are incomplete. Check each model's
`full_completed_n`, `full_api_errors`, `full_schema_errors`,
`ref_evaluated_n`, and `ref_errors_or_missing` before trusting the final
comparison or decision report.

## 9. Inputs, outputs, and result interpretation

### Generated sample and human-reference files

- `data/benchmark_sample/sample_manifest.csv` — selected source dataset,
  image/label path, label-line index, source class ID, canonical class,
  original bounding box, image dimensions, and (after cropping) crop path,
  crop box, and padding fraction.
- `data/benchmark_sample/crops/<object_id>.jpg` — one RGB crop per selected
  object.
- `data/benchmark_sample/contact_sheet.jpg` — visual overview of all selected
  crops.
- `data/benchmark_sample/validation_report.md` — pass/fail, per-class counts,
  and validation errors.
- `data/reference/human_labels.csv` — two independent annotations per
  reference object. Columns are `object_id`, `class_name`, `crop_path`,
  `annotator_id`, `severity`, and `notes`.
- `data/reference/adjudicated_labels.csv` — final reference label per object.
  Columns include `severity` and `adjudication_notes`.
- `data/reference/reference_contact_sheet.jpg` — visual overview of the
  50-object reference set.

### Model prediction files

Under `results/predictions/`:

- `<model_name>_predictions.jsonl` — one record per object/model, including
  status (`ok`, `api_error`, or `schema_error`), validated severity and
  confidence, review flag, evidence/reason, raw response, latency, token
  counts, retry count, and timestamp.
- `all_predictions.csv` — a flattened table merged from configured model
  prediction JSONL files.
- `repeatability_subset.csv` — selected objects for the repeatability run.
- `repeatability_runs.jsonl` — per-model, per-object, per-run results.

The JSONL files contain raw provider responses and should be treated as
generated evaluation records, not source code.

### Evaluation and report files

Under `results/evaluation/`:

- `inter_annotator_agreement.json` — exact human agreement, Cohen's kappa over
  four labels, and quadratic weighted kappa for gradable severity pairs.
- `model_comparison_summary.csv` — reference-set metrics and full-sample
  completion/error, review, latency, token, and cost fields.
- `per_class_agreement.csv` — reference exact agreement by canonical class.
- `confusion_matrix_<model_name>.csv` — reference-label rows and model
  prediction columns.
- `confusion_matrices.md` — rendered confusion matrices and valid sample
  counts.
- `cross_model_consensus.json` — unanimous/majority/disagreement counts for
  objects with valid results from all three configured models.
- `repeatability_summary.csv` and `repeatability_report.md` — label and review
  consistency across repeated calls, when the repeatability step was run.

Under `results/final/`:

- `benchmark_decision_report.md` — generated comparison, model ranking,
  operational recommendation, and error examples.

The current code does **not** create older filenames such as
`benchmark_report.md`, `model_comparison.csv`, or
`severity_annotations.jsonl`; do not treat such pre-existing files as output
from the current scripts.

### Metric meanings and limits

- **Exact agreement / accuracy**: fraction of valid predictions matching the
  adjudicated label on the reference set.
- **Macro F1**: unweighted mean F1 over all four labels, so minority labels
  contribute equally to the score.
- **Cohen's kappa**: agreement adjusted for chance over the four severity
  labels.
- **Quadratic weighted kappa (QWK)**: ordinal agreement over `low`, `medium`,
  and `high` only; `ungradable` is excluded from this calculation.
- **High-to-low underestimation**: reference labels `high` predicted as `low`,
  reported separately as a safety-relevant error.
- **Full-sample operational metrics**: completion, valid-response, API/schema
  failures, `needs_review`, `ungradable`, latency, token counts, and
  estimated-cost totals over the available 150-object prediction records.
- **Repeatability rate**: proportion of object pairs with matching severity
  across valid repeat calls; confidence drift is mean absolute confidence
  difference.

The generated decision report recommends a semi-automated triage mode only
when the top-ranked model has reference QWK at least `0.70` and severe
underestimation rate at most `0.10` (or unavailable). This threshold is
hard-coded in `generate_report.py`; it is a report rule, not evidence that
deployment is safe. Review the evaluated sample counts and failures, verify
labels, and require human/domain-owner approval before operational use.

Cost estimates are `null` with the current price-key mismatch described above.
Do not interpret missing costs as free API calls.

## 10. Troubleshooting

| Symptom | Likely cause | What to check/do |
| --- | --- | --- |
| `ModuleNotFoundError` | Wrong Python environment or dependencies not installed | Activate `.venv`; run `python -m pip install -r .\ml\roadwatch_vlm_benchmark\requirements.txt`. |
| `Configuration file not found` or missing `data.yaml` | Command run outside the repository root, or source dataset not in the configured path | `Set-Location` to the repo root; compare `root`, `data_yaml`, `images_dir`, and `labels_dir` in `config.yaml` to disk. |
| Dataset logs show zero label files | Wrong label directory, nested rather than flat labels, non-`.txt` labels, or a source such as Attain WS v2 with XML annotations | Provide the expected YOLO `.txt` format in the configured directory or remove/convert that source for this experiment. |
| `SHORTAGE REPORT` / class has fewer than 30 selected | Too few matching class labels, incorrect source class names/IDs, unrecognized label format, or missing matching images | Check each `data.yaml` `names` list, `class_mapping`, label file class IDs, shared image/label stems, and source counts. |
| `VALIDATION FAILED` | Missing/corrupt source image or crop, wrong manifest columns, duplicate IDs, or incorrect crop dimensions | Read `validation_report.md`; rerun sampling/cropping after correcting inputs. |
| `Missing API key environment variable` | `.env` not at repository root, misspelled key, or commands run with a different working directory | Check `GEMINI_API_KEY` / `GROQ_API_KEY` in root `.env`; do not print or paste the key into logs. |
| HTTP 401/403 or provider setup error | Invalid key, disabled API access, wrong model ID, or provider project permissions | Verify the provider account, key permissions, configured model ID, and `api_key_env`; then rerun the smoke test. |
| HTTP 429 / rate-limit errors | Provider quota or requests-per-minute limit | Increase `--sleep`, use `--limit`, wait for quota reset, then pass `--retry-errors` for failed rows. |
| `api_error` records | Network/provider timeout, server error, key/access issue, or exhausted retries | Inspect the JSONL `error` field without sharing secrets; resolve the provider issue and rerun with `--retry-errors`. |
| `schema_error` records | Model response is not valid JSON or does not match the required response fields/types | Review the stored raw response, prompt, provider structured-output support, and model ID; retry after correction. |
| A rerun immediately says everything is complete | Existing successful records are resumed by `object_id` even if prompt/config changed | Use a separate output directory/config for a new experiment; `--retry-errors` only retries failed records, not successful ones. |
| Reference preparation says files already exist | Reference CSVs are already present | Keep and continue those annotations, or back them up before deliberately using `--overwrite`. |
| Adjudication reports blank/invalid labels or different object sets | One annotator has not completed all rows or CSV structure was altered | Complete all rows with allowed lowercase labels; preserve IDs and required columns for both annotators. |
| Evaluation says adjudicated labels missing/invalid | Adjudication has not been run, or disagreements remain blank | Run adjudication after both annotators finish, then manually resolve every disagreement. |
| Final report fails because an evaluation file is missing | Evaluation did not complete successfully or was not run | Run `evaluate_benchmark.py` after required inputs exist; then run `generate_report.py`. |
| CSV is locked or helper cannot open a crop | Spreadsheet has the CSV open, or Windows file association is unavailable | Close the CSV before the helper saves; confirm the crop path exists and an image viewer is associated with JPEG files. |

## 11. Reproducibility, safe reruns, and Git

### Reproducing an experiment

For a meaningful repeat, preserve:

1. The exact source dataset release, source URL/license, and locally prepared
   directory layout.
2. A copy of the full YAML configuration and the prompt text.
3. The random seed, object manifest, selected crop files, and human reference
   selection/labels.
4. Provider, model ID, prompt version, run date, and installed Python package
   versions.
5. The prediction JSONL records, which include status, raw response, and
   timestamps.

The sample selection is seeded, but it can change if source files, annotation
ordering, mappings, or sampling settings change. Hosted model aliases and
provider behavior may change over time even with the same prompt and
configuration.

### Avoid overwriting or mixing runs

- Use a separate copy of `config.yaml` and distinct output directories for each
  experiment. Do not reuse a model's prediction JSONL after changing its model
  ID, prompt, data, or response settings.
- The main runner resumes successful object IDs and overwrites the consolidated
  `all_predictions.csv` from the available per-model files.
- `prepare_sample.py`, `crop_objects.py`, and `validate_sample.py` reuse their
  configured output locations. Back up or redirect those paths before
  creating a different sample.
- `prepare_reference_set.py --overwrite` replaces both human and adjudicated
  label templates.
- `adjudicate_reference.py` rewrites the adjudicated CSV; manually resolved
  disagreements must be backed up or adjudicated again after rerunning it.

### What should and should not be committed

The current ignore rules are intentional:

- Raw datasets are ignored by the repository-root `.gitignore`; do not force
  add source images, labels, archives, or private/citizen data.
- Benchmark images/crops are ignored by `ml/.gitignore`.
- The entire benchmark `results/` directory and the two reference label CSVs
  (`human_labels.csv`, `adjudicated_labels.csv`) are ignored. They can contain
  generated model responses or ground-truth labels; store them in an
  approved/private location unless explicitly approved for publication.
- Source code, `config.yaml`, `requirements.txt`, prompt templates,
  `ANNOTATION_GUIDE.md`, and non-image manifests/reports are not all ignored by
  these benchmark-specific rules. Check `git status` before staging. A sample
  manifest can reveal source paths and label metadata; review it before
  publishing.
- Never commit `.env` or API credentials. Do not use `git add -f` to bypass
  these safeguards unless the data owner has approved the exact files and
  license/privacy implications.

## 12. Validation status and known gaps

The commands and paths in this guide were cross-checked against the current
scripts, `config.yaml`, and dependency list. A full clean-environment run
requires installing the packages, obtaining/authorizing all datasets, labeling
the human reference set, and making provider API calls; it was not run as part
of this documentation update.

In the inspected workspace, the sample validation report records **150 crops,
30 per class, and `PASSED`**. The configured Attain WS v2 directory had 847
images but XML labels and no YOLO `.txt` label files, so it was not usable by
the current sampler. The current configuration also includes the provisionally
excluded N-RDD India subset. Resolve these data-policy/format issues before
calling a run fully reproducible.

The pipeline has no automated data downloader, annotation converter,
annotation-quality audit, completeness gate for full model predictions, or
working cost-reporting setup with the checked-in cost keys. The final report is
therefore only as reliable as the prepared data, completed annotations, valid
prediction counts, and explicitly reviewed configuration.
