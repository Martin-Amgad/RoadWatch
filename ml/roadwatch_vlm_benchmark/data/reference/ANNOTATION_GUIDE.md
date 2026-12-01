# RoadWatch — Human Reference Set Annotation Guide

## 1. Objective
We are manually labeling **50 road-damage objects** (10 per damage category) to serve as our ground-truth reference standard for evaluating Vision-Language Models (VLMs).

* **Two annotators** independently label all 50 objects without discussing their choices.
* After both finish, we compare labels and resolve any disagreements to produce the final `adjudicated_labels.csv`.

---

## 2. Where Your Files Are
All files are located inside `ml/roadwatch_vlm_benchmark/data/reference/`:

* **`human_labels.csv`** — Your grading spreadsheet (100 rows total: 50 rows per annotator, shuffled in independent random order).
* **`reference_contact_sheet.jpg`** — Visual overview of all 50 crops with their `object_id` labels.
* **Individual crop images** — Stored in `ml/roadwatch_vlm_benchmark/data/benchmark_sample/crops/` (exact path listed in the `crop_path` column of `human_labels.csv`).

---

## 3. Step-by-Step Workflow

1. Open `ml/roadwatch_vlm_benchmark/data/reference/human_labels.csv` (in Excel, VS Code, or LibreOffice Calc).
2. Filter the `annotator_id` column so you **only see your assigned rows** (50 rows). **Do not look at the other annotator's rows.**
3. For each row:
   * Open the image listed in `crop_path` (inspect the full-resolution crop, not just the small contact-sheet thumbnail).
   * Check the `class_name` column so you know which specific damage category is being evaluated.
   * Enter one of the four allowed labels in the `severity` column (lowercase):
     * `low`
     * `medium`
     * `high`
     * `ungradable`
   * Add a short explanation in the `notes` column—especially for `high`, `ungradable`, or borderline cases.
4. Save `human_labels.csv` as a UTF-8 CSV without altering `object_id`, `class_name`, `crop_path`, or `annotator_id`.

---

## 4. Severity Definitions

| Label | Definition |
| :--- | :--- |
| **`low`** | Minor physical deterioration with limited visible damage and little apparent immediate physical danger. |
| **`medium`** | Noticeable physical deterioration that could cause physical damage, discomfort, or loss of control if encountered. |
| **`high`** | Severe visible deterioration indicating considerable physical danger, substantial surface breakup, major visible structural damage, or significant physical obstruction. |
| **`ungradable`** | The crop is too blurry, dark, occluded, cut off, or ambiguous to determine physical severity reliably. |

---

## 5. Mandatory Grading Rules
Follow these rules strictly so our human labels align with the exact criteria given to the VLMs:

1. **Assess only visible physical characteristics.** Judge strictly what is visible in the pixels.
2. **Ignore surrounding context outside the road surface.** Do not consider traffic volume, nearby pedestrians, road importance, urban vs. rural location, or municipal urgency.
3. **Do not guess hidden depth or underground structural damage.** If you cannot see deep structural failure, do not assume it exists.
4. **Do not judge by bounding-box size alone.** A large crop or close-up photo of a shallow hairline crack is still `low`; a smaller crop showing severe pavement breakup or a sharp drop-off can be `medium` or `high`.
5. **Evaluate relative to the given `class_name`.** Compare a `longitudinal_crack` against other longitudinal cracks, and a `pothole` against other potholes.
6. **Be conservative between `medium` and `high`.** Only assign `high` when severe breakup, major structural failure, or clear physical hazard is unmistakable.
7. **Grade only the primary target object.** If secondary cracks or background defects appear near the edges of the padded crop, ignore them and grade only the main centered object matching `class_name`.
8. **Use `ungradable` instead of guessing.** If image quality or framing prevents a confident judgment, mark `ungradable` and note why (e.g., `"motion blur"`, `"heavy shadow"`).

---

## 6. Disagreement Resolution (Adjudication)
Once both annotators complete their 50 rows:
1. Any object where both annotators assigned the **same label** is automatically accepted into `adjudicated_labels.csv`.
2. Any object where the two annotators **disagree** (e.g., `low` vs. `medium`, or `medium` vs. `high`) is reviewed together against the rules above to agree on one final label and record the rationale in `adjudication_notes`.