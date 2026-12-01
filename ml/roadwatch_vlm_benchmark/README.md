# RoadWatch VLM Road-Damage Severity Benchmark

A reproducible, read-only evaluation pipeline for benchmarking Vision-Language Models (VLMs) on single-object road-damage severity classification across multi-country datasets.

---

## 1. Project Overview

* **Task:** Classify the visible physical severity (`low`, `medium`, `high`, or `ungradable`) of one pre-localized road-damage object per padded crop.
* **Target Classes (5):** `pothole`, `alligator_crack`, `longitudinal_crack`, `transverse_crack`, `damaged_infrastructure`.
* **Benchmark Dataset:** 150 deterministically sampled objects (`seed: 42`, 30 per class, max 1 object per image per class) drawn from `Attain_SMP_WS_V1.0` and 6 labeled country subsets of `N-RDD2024` (`china-motorbike`, `Czech Republic`, `india`, `japan`, `norway`, `USA`).
* **Human Reference Standard:** 50 stratified objects (10 per class) independently graded by two annotators and resolved into adjudicated ground truth.
* **Evaluated Models (Free Tier):**
  * `gemini_flash` (`gemini-3.5-flash-lite` via Google AI Studio)
  * `qwen_vision_groq` (`qwen/qwen3.8-27b` via GroqCloud)
  * `gemma4_vision_openrouter` (`google/gemma-4-31b-it:free` via OpenRouter)

---

## 2. Folder Structure

All commands assume the repository root (`RoadWatch/`) as the current working directory. Raw datasets under `data/datasets/raw/` are strictly read-only.

```text
ml/roadwatch_vlm_benchmark/
├── config.yaml                          # Central configuration (seeds, paths, datasets, models)
├── requirements.txt                     # Python dependencies
├── README.md                            # Pipeline documentation
├── prompts/
│   └── severity_prompt.txt              # Externalized prompt template ({CLASS_NAME} placeholder)
├── src/
│   ├── utils.py                         # Config loader, .env loader, UTC logging
│   ├── prepare_sample.py                # Milestone 1: Stratified 150-object manifest builder
│   ├── crop_objects.py                  # Milestone 1: 25%-padded crop generator
│   ├── validate_sample.py               # Milestone 1: Crop integrity check & contact sheet
│   ├── prepare_reference_set.py         # Reference: 50-object dual-annotator template generator
│   ├── response_schema.py               # Milestone 2: Strict Pydantic JSON validator
│   ├── vlm_providers.py                 # Milestone 2: Unified Gemini / Groq / OpenRouter adapters
│   ├── test_connections.py              # Milestone 2: Single-crop API & schema smoke test
│   ├── run_benchmark.py                 # Milestone 3: Resumable 150-object benchmark runner
│   ├── repeatability_test.py            # Milestone 3: 20-object x 2-run stability test
│   ├── adjudicate_reference.py          # Reference: IAA check & unanimous label merger
│   ├── evaluate_benchmark.py            # Milestone 4: Metrics, QWK, confusion matrices, cost/latency
│   └── generate_report.py               # Milestone 4: Executive decision report generator
├── data/
│   ├── benchmark_sample/
│   │   ├── sample_manifest.csv          # Master metadata for all 150 benchmark objects
│   │   ├── crops/                       # 150 generated JPEG object crops
│   │   ├── contact_sheet.jpg            # Visual grid of all 150 crops
│   │   └── validation_report.md         # Automated Milestone 1 verification summary
│   └── reference/
│       ├── ANNOTATION_GUIDE.md          # Blinded grading rules for human annotators
│       ├── human_labels.csv             # 100 rows (50 objects x 2 independent annotators)
│       ├── adjudicated_labels.csv       # Final 50-object resolved ground-truth labels
│       └── reference_contact_sheet.jpg  # Visual grid of the 50 reference objects
└── results/
    ├── predictions/
    │   ├── <model_name>_predictions.jsonl  # Atomic per-object inference logs
    │   ├── all_predictions.csv             # Consolidated flat predictions across models
    │   ├── repeatability_subset.csv        # Stratified 20-object repeatability manifest
    │   └── repeatability_runs.jsonl        # Raw Run 1 & Run 2 outputs at temperature=0.0
    ├── evaluation/
    │   ├── inter_annotator_agreement.json  # Human-vs-human exact agreement & Kappa
    │   ├── model_comparison_summary.csv    # Core VLM accuracy, QWK, latency, token & cost table
    │   ├── per_class_agreement.csv         # Reference accuracy broken down by damage class
    │   ├── confusion_matrices.md           # 4x4 confusion matrices per model
    │   ├── cross_model_consensus.json      # 3-way consensus breakdown on all 150 objects
    │   ├── repeatability_summary.csv       # Exact repeat match rate & confidence drift
    │   └── repeatability_report.md         # Detailed run-to-run label flip analysis
    └── final/
        └── benchmark_decision_report.md    # Final primary/fallback model & rollout decision
```

---

## 3. Environment & API Key Setup

1. **Activate your virtual environment and install dependencies:**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r ml/roadwatch_vlm_benchmark/requirements.txt
   pip install python-dotenv tabulate
   ```

2. **Configure API keys in `.env` at the repository root (`RoadWatch/.env`):**
   ```env
   GEMINI_API_KEY=your_google_ai_studio_key
   GROQ_API_KEY=your_groq_cloud_key
   OPENROUTER_API_KEY=your_openrouter_key
   ```
   *(Ensure `.env` is excluded in `.gitignore`.)*

---

## 4. Execution Commands (Milestones 1–4)

Run all commands from the `RoadWatch/` repository root.

### Milestone 1 — Dataset Sampling & Crop Generation
```powershell
python ml/roadwatch_vlm_benchmark/src/prepare_sample.py --config ml/roadwatch_vlm_benchmark/config.yaml
python ml/roadwatch_vlm_benchmark/src/crop_objects.py --config ml/roadwatch_vlm_benchmark/config.yaml
python ml/roadwatch_vlm_benchmark/src/validate_sample.py --config ml/roadwatch_vlm_benchmark/config.yaml
```

### Human Reference Set Preparation
```powershell
python ml/roadwatch_vlm_benchmark/src/prepare_reference_set.py --config ml/roadwatch_vlm_benchmark/config.yaml --annotators annotator_1 annotator_2
```
Both annotators independently fill `severity` (`low`, `medium`, `high`, `ungradable`) in `data/reference/human_labels.csv` following `data/reference/ANNOTATION_GUIDE.md`.

### Milestone 2 — API Connectivity & Schema Smoke Test
```powershell
python ml/roadwatch_vlm_benchmark/src/test_connections.py --config ml/roadwatch_vlm_benchmark/config.yaml
```

### Milestone 3 — Resumable Benchmark & Repeatability Runs
`run_benchmark.py` writes atomically after every object and skips already-completed `object_id`s on restart. Use `--limit` and `--sleep` to stay within free-tier rate limits, and `--retry-errors` to re-run failed items:

```powershell
# Full 150-object runs per model
python ml/roadwatch_vlm_benchmark/src/run_benchmark.py --config ml/roadwatch_vlm_benchmark/config.yaml --model gemini_flash --sleep 2.0
python ml/roadwatch_vlm_benchmark/src/run_benchmark.py --config ml/roadwatch_vlm_benchmark/config.yaml --model qwen_vision_groq --sleep 2.5
python ml/roadwatch_vlm_benchmark/src/run_benchmark.py --config ml/roadwatch_vlm_benchmark/config.yaml --model gemma4_vision_openrouter --limit 45 --sleep 4.0

# 20-object stratified repeatability test (2 runs per model at temperature=0.0)
python ml/roadwatch_vlm_benchmark/src/repeatability_test.py --config ml/roadwatch_vlm_benchmark/config.yaml --sleep 2.5
```

### Milestone 4 — Adjudication, Evaluation & Final Decision Report
```powershell
# 1. Merge unanimous human labels and list disagreements for manual resolution
python ml/roadwatch_vlm_benchmark/src/adjudicate_reference.py --config ml/roadwatch_vlm_benchmark/config.yaml

# 2. (Resolve any printed disagreements in data/reference/adjudicated_labels.csv)

# 3. Compute quantitative metrics, QWK, confusion matrices, latency, and cost
python ml/roadwatch_vlm_benchmark/src/evaluate_benchmark.py --config ml/roadwatch_vlm_benchmark/config.yaml

# 4. Generate the final decision report
python ml/roadwatch_vlm_benchmark/src/generate_report.py --config ml/roadwatch_vlm_benchmark/config.yaml
```

---

## 5. Key Artifact Schemas

### `sample_manifest.csv`
| Column | Type | Description |
| :--- | :--- | :--- |
| `object_id` | `str` | Unique deterministic ID (e.g., `pothole_0001`) |
| `class_name` | `str` | Canonical target class (`pothole`, `alligator_crack`, etc.) |
| `dataset_name` | `str` | Source dataset identifier from `config.yaml` |
| `source_image_path` | `str` | Relative path to read-only source image |
| `source_label_path` | `str` | Relative path to read-only YOLO `.txt` file |
| `bbox_x1..y2` | `int` | Unpadded pixel bounding box coordinates |
| `crop_x1..y2` | `int` | 25%-padded, image-clamped crop coordinates |
| `crop_path` | `str` | Path to saved JPEG crop in `data/benchmark_sample/crops/` |

### VLM Structured JSON Output (`SeverityAssessment`)
Every model response is strictly validated against this schema without type coercion:
```json
{
  "severity": "low | medium | high | ungradable",
  "confidence": 0.85,
  "visual_evidence": [
    "Multiple interconnected cracks forming polygonal blocks"
  ],
  "reason": "Visible alligator cracking with moderate surface breakup",
  "needs_review": false
}
```