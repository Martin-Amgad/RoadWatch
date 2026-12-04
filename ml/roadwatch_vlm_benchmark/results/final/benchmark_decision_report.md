# RoadWatch VLM Road-Damage Severity Benchmark — Decision Report

**Generated:** 2026-12-04 12:42 UTC | **Prompt Version:** `v1` | **Sample Size:** 150 objects (50 human-adjudicated reference objects)

## 1. Executive Decision

- **Recommended Primary Model:** `gemini_flash` (`gemini-3.5-flash-lite`) — QWK: `0.2051`, Macro F1: `0.3026`, Exact Agreement: `0.4`, Median Latency: `1484.0 ms`.
- **Recommended Fallback Model:** `gemini_flash` (`gemini-3.5-flash-lite`) — QWK: `0.2051`, Macro F1: `0.3026`, Exact Agreement: `0.4`, Median Latency: `1484.0 ms`.
- **Operational Rollout Policy:** **Human-in-the-Loop Pre-Labeling Only (Do Not Fully Automate):** Human-vs-VLM agreement or severe underestimation rate does not yet justify autonomous severity scoring. Use the primary model to draft initial labels and explanations for human reviewers.

## 2. Human Reference Set Quality (Inter-Annotator Agreement)

- **Annotators:** `annotator_1` vs `annotator_2` across **50** stratified objects (10 per class).
- **Raw Exact Agreement:** `28/50` (`56.0%`).
- **Cohen's Kappa (4 classes):** `0.2857`.
- **Quadratic Weighted Kappa (`low` / `medium` / `high`):** `0.4075` (on 34 gradable pairs).

## 3. Model Comparison Summary

| model_name   | model_id              |   ref_evaluated_n |   ref_errors_or_missing |   ref_exact_agreement |   ref_macro_f1 |   ref_cohen_kappa |   ref_quadratic_weighted_kappa | ref_high_predicted_as_low   |   ref_severe_underestimation_rate | full_completed_n   |   full_valid_json_rate |   full_api_errors |   full_schema_errors |   full_needs_review_rate |   full_ungradable_rate |   median_latency_ms |   mean_latency_ms |   total_prompt_tokens |   total_completion_tokens |   total_estimated_cost_usd |
|:-------------|:----------------------|------------------:|------------------------:|----------------------:|---------------:|------------------:|-------------------------------:|:----------------------------|----------------------------------:|:-------------------|-----------------------:|------------------:|---------------------:|-------------------------:|-----------------------:|--------------------:|------------------:|----------------------:|--------------------------:|---------------------------:|
| gemini_flash | gemini-3.5-flash-lite |                50 |                       0 |                   0.4 |         0.3026 |            0.1394 |                         0.2051 | 0/2                         |                                 0 | 150/150            |                      1 |                 0 |                    0 |                   0.1667 |                    0.3 |                1484 |            1542.6 |                213695 |                     14288 | $0.00 (Free Tier) |

## 4. Per-Class Exact Agreement (50-Object Reference Set)

| class_name             |   gemini_flash |
|:-----------------------|---------------:|
| alligator_crack        |            0.2 |
| damaged_infrastructure |            0.1 |
| longitudinal_crack     |            0.4 |
| pothole                |            0.6 |
| transverse_crack       |            0.7 |

## 5. Repeatability & Determinism (20-Object Stratified Subset, Temperature = 0.0)

| model_name   | model_id              |   evaluated_objects |   both_runs_valid |   exact_severity_matches |   severity_repeatability_rate |   needs_review_repeatability_rate |   mean_abs_confidence_drift |
|:-------------|:----------------------|--------------------:|------------------:|-------------------------:|------------------------------:|----------------------------------:|----------------------------:|
| gemini_flash | gemini-3.5-flash-lite |                  20 |                20 |                       16 |                           0.8 |                               0.9 |                       0.035 |

## 6. Cross-Model Consensus Across All 150 Objects

- **Evaluation Scope:** Single-model benchmark (`gemini_flash` / `gemini-3.5-flash-lite` completed `150/150` objects with `100%` schema validity; secondary preview/free-tier candidates were excluded due to API rate-limit and availability constraints).

## 7. Confusion Matrices

# RoadWatch Confusion Matrices (50-Object Reference Set)

## gemini_flash (`gemini-3.5-flash-lite`)
- Evaluated on **50/50** valid reference predictions.

| Reference \ Predicted | low | medium | high | ungradable |
|---|---|---|---|---|
| **low** | 10 | 14 | 0 | 5 |
| **medium** | 1 | 4 | 0 | 3 |
| **high** | 0 | 2 | 0 | 0 |
| **ungradable** | 4 | 1 | 0 | 6 |

## 8. Qualitative Error & Failure Analysis

- **[gemini_flash] `alligator_crack_0001` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The image shows a moderately developed alligator cracking pattern with visible fragmentation and edge wear, which could cause discomfort or minor loss of control if encountered.* | Human note: *DISAGREEMENT: annotator_1=medium (nan) | annotator_2=low (nan) -> Resolved: low*
- **[gemini_flash] `alligator_crack_0003` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The image shows noticeable alligator cracking with intersecting fractures and some initial surface breakup, representing moderate deterioration that could cause discomfort or loss of control if traversed.* | Human note: *Unanimous (annotator_1=low, annotator_2=low)*
- **[gemini_flash] `alligator_crack_0004` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The image shows a distinct pattern of alligator cracking with interconnected cracks and block formation, indicating moderate pavement deterioration that warrants attention.* | Human note: *DISAGREEMENT: annotator_1=low (nan) | annotator_2=medium (nan) -> Resolved: low*
- **[gemini_flash] `alligator_crack_0006` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The asphalt pavement shows noticeable alligator cracking with intersecting cracks forming a pattern of pieces, indicating moderate surface deterioration that could cause discomfort or wheel deflection if encountered.* | Human note: *Unanimous (annotator_1=low, annotator_2=low)*
- **[gemini_flash] `alligator_crack_0007` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The pavement exhibits widespread alligator cracking with multiple intersecting fractures and initial block formation, indicating noticeable surface deterioration that could affect driving comfort and safety.* | Human note: *DISAGREEMENT: annotator_1=medium (nan) | annotator_2=low (nan) -> Resolved: low*
- **[gemini_flash] `alligator_crack_0009` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The pavement exhibits extensive interconnected alligator cracking with notable surface wear, indicating moderate deterioration that could cause discomfort or affect vehicle handling.* | Human note: *DISAGREEMENT: annotator_1=ungradable (nan) | annotator_2=low (nan) -> Resolved: low*
- **[gemini_flash] `alligator_crack_0021` (alligator_crack)**: Reference=`low` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The image shows noticeable alligator cracking with intersecting cracks forming a pattern on the asphalt surface, representing moderate physical deterioration that could progress if unaddressed.* | Human note: *DISAGREEMENT: annotator_1=low (nan) | annotator_2=medium (nan) -> Resolved: low*
- **[gemini_flash] `alligator_crack_0025` (alligator_crack)**: Reference=`high` vs Predicted=`medium` (conf=0.85, review=False) — Reason: *The image shows noticeable alligator cracking with surface breakup near the road line, indicating physical deterioration that warrants a medium severity classification.* | Human note: *DISAGREEMENT: annotator_1=high (nan) | annotator_2=medium (nan) -> Resolved: high*

## 9. Prompt & Pipeline Recommendations for Next Iteration

1. **Enforce Minimum Crop Resolution / Context Padding:** Very small crops (< 32x32 px) consistently trigger `ungradable` assessments; flag bounding boxes below a minimum pixel area before VLM inference.
2. **Anchor `medium` vs `high` Thresholds with Visual Examples:** Review the confusion matrix off-diagonal cells above to refine class-specific cues (e.g., crack width/spalling vs. surface hairline cracks) in `prompts/severity_prompt.txt` (`v2`).
3. **Use `needs_review` + Cross-Model Disagreement for Active Learning:** Prioritize items where the primary VLM sets `needs_review: true` or disagrees with the fallback model for human labeling.
