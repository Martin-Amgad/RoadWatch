# RoadWatch — VLM Pre-Labeling Sprint Guide (3-Way Shard Run)

We are splitting the 7-class municipal damage crop pool (`10,500` crops total; `3,500` per shard) into 3 disjoint shards so we can run `gemini-3.5-flash-lite` in parallel across 3 separate API keys and merge the results.

## 1. Prerequisites & Folder Setup
1. Pull the latest `main` branch so you have `ml/vlm/prelabel_dataset.py`.
2. Download **only your assigned bundle** (`shard_2_bundle.zip` or `shard_3_bundle.zip`) and extract it into `RoadWatch/ml/data/` so your directory structure matches:
   ```text
   RoadWatch/
   └── ml/
       └── data/
           └── shard_2_bundle/                 <-- or shard_3_bundle/
               ├── manifest_shard_2_of_3.csv
               └── crops/                      <-- your 3,500 assigned crop JPGs
   ```
   *(Shard 1 runs directly from `ml/data/shards/manifest_shard_1_of_3.csv` and `ml/data/unlabeled_pool/crops/`.)*
3. Activate your virtual environment and verify dependencies:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install google-genai pydantic pillow pandas python-dotenv
   ```

## 2. Configure Your Personal `GEMINI_API_KEY`
1. Create a free API key in [Google AI Studio](https://aistudio.google.com/apikey) using **your own Google account and a separate Google Cloud project** (quotas are enforced per project).
2. Create or edit `.env` in the `RoadWatch/` repository root (single dot `.env`) and add:
   ```env
   GEMINI_API_KEY=your_personal_api_key_here
   ```
3. Quick check that Python sees your key:
   ```powershell
   python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('Key loaded:', bool(os.getenv('GEMINI_API_KEY')))"
   ```

## 3. Run Your Assigned Shard (`--concurrency 1`)
Use `--concurrency 1` so requests stay smoothly under the free-tier per-minute rate limit (RPM) without triggering `429` retry stalls. Run **only** the command matching your assigned shard from the `RoadWatch/` root:

* **Teammate 1 (Shard 1):**
  ```powershell
  python ml/vlm/prelabel_dataset.py --input ml/data/shards/manifest_shard_1_of_3.csv --output-dir ml/data/shard_1_out --concurrency 1
  ```
* **Teammate 2 (Shard 2):**
  ```powershell
  python ml/vlm/prelabel_dataset.py --input ml/data/shard_2_bundle/manifest_shard_2_of_3.csv --output-dir ml/data/shard_2_out --concurrency 1
  ```
* **Teammate 3 (Shard 3):**
  ```powershell
  python ml/vlm/prelabel_dataset.py --input ml/data/shard_3_bundle/manifest_shard_3_of_3.csv --output-dir ml/data/shard_3_out --concurrency 1
  ```

## 4. Daily Quotas, Auto-Resume & Handoff
* **Daily Free-Tier Cap (~1,500 requests/day):** Each shard has `3,500` crops, so expect to run across **2–3 daily quota cycles** (daily quotas reset at midnight PT / **10:00 AM EET**). If you see repeated `429` failures on `attempt 5/5`, press `Ctrl+C` and resume after the daily reset.
* **Auto-Resume:** Progress is checkpointed after every crop to `raw_teacher_predictions.jsonl` (only `status == "ok"` rows are skipped on resume; any failed `429` rows are retried automatically). Re-running the exact same command picks up where you left off.
* **Check Progress Anytime:**
  ```powershell
  python -c "import json, collections; c = collections.Counter(json.loads(l)['status'] for l in open('ml/data/shard_2_out/raw_teacher_predictions.jsonl', encoding='utf-8')); print(dict(c))"
  ```
  *(Replace `shard_2_out` with your shard folder name.)*
* **What to Send Back:** Once your shard finishes (`=== Pre-Labeling Complete ===`), zip and share **only** your output folder (`ml/data/shard_X_out/`, no need to send images back) containing:
  * `all_teacher_predictions.csv`
  * `auto_accepted_labels.csv`
  * `review_queue.csv`
  * `raw_teacher_predictions.jsonl`