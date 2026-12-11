# RoadWatch --- Civic Issue Dataset Research Summary

**Research period:** November 29--30, 2026\
**Purpose:** Identify, download, inspect, and evaluate datasets that can
support RoadWatch's municipal-issue detection classes.

## 1. RoadWatch dataset scope

The research has focused on finding data for these seven RoadWatch
detection classes:

  -----------------------------------------------------------------------
  RoadWatch class                     Target
  ----------------------------------- -----------------------------------
  `longitudinal_crack`                Cracks running parallel to the road

  `transverse_crack`                  Cracks running across the road

  `alligator_crack`                   Interconnected fatigue cracking

  `pothole`                           Potholes and significant
                                      road-surface cavities

  `trash_pile`                        Accumulated garbage, dumped debris,
                                      and overflowing waste

  `sewer_overflow` / drainage issues  Open or damaged drains, drainage
                                      problems, and sewage overflow

  `damaged_infrastructure`            Non-drainage municipal
                                      infrastructure damage, such as
                                      broken streetlights, signs, wiring,
                                      and barriers
  -----------------------------------------------------------------------

**Waterlogging scope:** The intended target is localized street-level
water accumulation, not large-scale flooding. Large flood datasets
should not automatically be treated as suitable waterlogging data.

A recurring rule throughout the research: a dataset's class name is not
enough to establish that it fits RoadWatch. The actual images and
annotations must be inspected before mapping them to RoadWatch classes.

------------------------------------------------------------------------

## 2. Datasets downloaded

The following six datasets were confirmed as downloaded and present
under `data/datasets/raw/`:

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Dataset          Source                                                                     Local folder                          Format / known     Current status
                                                                                                                                    size               
  ---------------- -------------------------------------------------------------------------- ------------------------------------- ------------------ ----------------
  Drain-Blockage   [Roboflow                                                                  `data/datasets/raw/Drain-Blockage/`   YOLOv8; 1,426      Needs class-name
                   project](https://universe.roboflow.com/gurupinko/drain-blockage-p666k)                                           images and 1,426   recovery and
                                                                                                                                    label files        visual
                                                                                                                                                       validation

  Drain-Overflow   [Roboflow                                                                  `data/datasets/raw/Drain-Overflow/`   302 images; 6      Needs detailed
                   project](https://universe.roboflow.com/chaitanya-kharche/drain-overflow)                                         classes; MIT       visual and
                                                                                                                                    license reported   annotation
                                                                                                                                                       review

  FloodDET         [Mendeley Data v1](https://data.mendeley.com/datasets/px48m7vwvf/1);       `data/datasets/raw/FloodDET/`         Images were found  Not yet usable
                   [v2](https://data.mendeley.com/datasets/px48m7vwvf/2)                                                            locally;           for object
                                                                                                                                    annotation files   detection until
                                                                                                                                    were not found     annotations are
                                                                                                                                    during inspection  located or
                                                                                                                                                       recovered

  N-RDD2024        [Mendeley Data v5](https://data.mendeley.com/datasets/27c8pwsd6v/5)        `data/datasets/raw/N-RDD2024/`        Country-specific   India subset
                                                                                                                                    COCO, YOLO TXT,    inspected and
                                                                                                                                    and VOC archives   judged
                                                                                                                                                       inaccurate;
                                                                                                                                                       other countries
                                                                                                                                                       require
                                                                                                                                                       independent
                                                                                                                                                       review

  pLitterStreet    [Zenodo record](https://zenodo.org/records/8288500)                        `data/datasets/raw/pLitterStreet/`    More than 13,000   Relevant
                                                                                                                                    images; COCO       candidate for
                                                                                                                                    annotations; CC BY roadside litter;
                                                                                                                                    4.0                needs class
                                                                                                                                                       mapping and
                                                                                                                                                       visual review

  Attain           [Official dataset page](https://attain.aut.ac.ir/Datasets)                 `data/datasets/raw/Attain/`           2,293 images       Pothole severity
                                                                                                                                    across downloaded  labels
                                                                                                                                    versions           investigated;
                                                                                                                                                       useful but
                                                                                                                                                       severity
                                                                                                                                                       interpretation
                                                                                                                                                       needs care
  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

### Other sources investigated

-   **Puddles Detect:** [Roboflow
    project](https://universe.roboflow.com/puddle-v1/puddles-detect).
    The inspected v1 dataset was reported as 1,499 images, one `Puddle`
    class, YOLOv8, CC BY 4.0. Most inspected examples showed small water
    patches, so it was not accepted as a primary source for meaningful
    street waterlogging. It may be selectively useful, but this has not
    been established.
-   **Civic Issue Detection --- Chintan Sood:** [Roboflow dataset
    v1](https://universe.roboflow.com/chintan-sood/civic-issue-detection-q5kr9/dataset/1).
    Downloaded and inspected; details are in Section 5.
-   **RoLID-11K:** Investigated, but the download was empty or
    unavailable. It was not obtained as a usable dataset and was set
    aside.

------------------------------------------------------------------------

## 3. Drainage datasets

### Drain-Blockage

-   Source: [Gurupinko
    Drain-Blockage](https://universe.roboflow.com/gurupinko/drain-blockage-p666k)
-   Local export:
    `data/datasets/raw/Drain-Blockage/drain-blockage.v1i.yolov8`
-   1,426 images and 1,426 label files.
-   YOLOv8 format.
-   Observed annotation counts by numeric class ID:

    Class ID   Annotation count
  ---------- ------------------
           0                200
           1                137
           2                618
           3                330
           4                836

**Problem:** The exported `data.yaml` class names appeared corrupted, so
the numeric IDs could not be confidently mapped to actual drainage
categories from the metadata alone. The README did not resolve the
mapping.

**Conclusion:** Do not train on these class IDs until the class meanings
are recovered and representative images/boxes are checked. The dataset
was downloaded, not rejected.

### Drain-Overflow

-   Source: [Chaitanya Kharche
    Drain-Overflow](https://universe.roboflow.com/chaitanya-kharche/drain-overflow)
-   Local folder: `data/datasets/raw/Drain-Overflow/`
-   302 images, 6 classes.
-   Reported license: MIT.

Class names found in the dataset description:

1.  Closed manhole (not overflowing)
2.  Drainage overflow (repair)
3.  Fake manhole
4.  Open drainage (not overflowing)
5.  Open drainage (overflowing)
6.  Open manhole (not overflowing)

**Conclusion:** Potentially relevant to RoadWatch drainage issues, but
these classes are not interchangeable. An open drain or manhole may be a
reportable hazard even without overflow; fake manholes and ordinary
closed manholes need careful interpretation. The dataset still needs
visual annotation-quality review.

**Annotation rule noted during inspection:** Ordinary cardboard should
not be treated as a drainage issue unless it genuinely blocks or
obstructs drainage.

------------------------------------------------------------------------

## 4. N-RDD2024 investigation

-   Source: [N-RDD2024, Mendeley Data
    v5](https://data.mendeley.com/datasets/27c8pwsd6v/5)
-   Local archive area:
    `data/datasets/raw/N-RDD2024/Training and Validation Dataset`
-   Country subsets found:
    -   China Motorbike
    -   Czech Republic
    -   Georgia
    -   India
    -   Japan
    -   Norway
    -   Türkiye
    -   USA
-   Each country export may include COCO, YOLO TXT, and VOC formats.

### Class meanings

  -----------------------------------------------------------------------
  ID                      Dataset class           RoadWatch relevance
  ----------------------- ----------------------- -----------------------
  D00                     Longitudinal crack      Direct candidate for
                                                  `longitudinal_crack`

  D10                     Transverse crack        Direct candidate for
                                                  `transverse_crack`

  D20                     Alligator crack         Direct candidate for
                                                  `alligator_crack`

  D40                     Pothole                 Direct candidate for
                                                  `pothole`

  D50                     Blurred pedestrian      Excluded from current
                          crossing                RoadWatch targets

  D60                     Blurred lane line       Excluded from current
                                                  RoadWatch targets

  D70                     Manhole cover           Not automatically
                                                  damage; needs
                                                  case-by-case relevance
                                                  review

  D80                     Patchy road             Needs visual inspection
                                                  and a clear mapping
                                                  decision
  -----------------------------------------------------------------------

### India subset findings

The India YOLO export was inspected:

-   976 training images.
-   245 validation images.
-   1,221 images in total.
-   2,800 annotations in the inspected YOLO train/validation data.
-   Eight class IDs were present, corresponding to D00, D10, D20, D40,
    D50, D60, D70, and D80.

The India COCO and YOLO archives contain the same 1,221 image IDs/files;
they are different annotation formats for the same image collection, not
independent image sets.

The India annotations were visually inspected using contact sheets.
**The user judged them to be very inaccurate.** Therefore, the India
subset should not be used for training without substantial correction.

This does **not** prove that all of N-RDD2024 is unsuitable. The other
seven country subsets should be evaluated independently before making a
decision about the entire dataset.

### Inspection tooling

A country-inspection script was prepared to count labels and create
contact sheets for the other country TXT archives:

`data/datasets/inspect_nrdd2024_countries.py`

Descriptive class names were preferred for inspection outputs:

-   `longitudinal_crack`
-   `transverse_crack`
-   `alligator_crack`
-   `pothole`
-   `pedestrian_crossing`
-   `lane_line`
-   `manhole_cover`
-   `patchy_road`

The results of the other country inspections have not yet been
established in the research summary.

------------------------------------------------------------------------

## 5. Civic Issue Detection --- Chintan Sood

-   Source: [Civic Issue Detection
    v1](https://universe.roboflow.com/chintan-sood/civic-issue-detection-q5kr9/dataset/1)
-   Workspace: `chintan-sood`
-   Project: `civic-issue-detection-q5kr9`
-   Version: 1
-   License: CC BY 4.0
-   Local export:
    `data/datasets/raw/Civic-issue-detection.v1-civic-detector.yolov8`
-   Format: YOLOv8
-   `data.yaml` classes: `garbage`, `road_damage`, `waterlogging`

### Export size and annotation counts

The local export contains:

  Split                    Images   Label files   Images with annotations
  ------------------ ------------ ------------- -------------------------
  Train                    41,409        41,409                    38,222
  Validation                1,110         1,110                       874
  Test                      1,576         1,576   Not separately recorded
  **Total images**     **44,095**    **44,095**                       ---

Annotation counts reported by the inspection script:

  Class               Train   Validation    Test   Combined
  ---------------- -------- ------------ ------- ----------
  `garbage`          16,121            0   1,396     17,517
  `road_damage`      69,318        1,744   2,189     73,251
  `waterlogging`          1            0       0          1

The dataset's overview was previously reported as approximately 16,714
images, while the downloaded version contains 44,095 images. The local
split counts were verified by inspecting the downloaded files. The
reason for the discrepancy has **not** been established; augmentation,
project/version changes, or differing counts are possibilities, not
confirmed explanations.

### Visual inspection and decisions

**`road_damage` --- KEEP AS A CANDIDATE**

-   Initial contact sheets were generated with 12 examples per class
    where available.
-   The user found the road-damage examples generally suitable.
-   A more detailed inspection sampled 40 images (30 train, 5
    validation, 5 test) and drew all road-damage boxes.
-   The user concluded that most annotations looked fine and that the
    class contained a variety of road-damage types.

**Important limitation:** `road_damage` is one broad class. It cannot be
mapped directly to one RoadWatch class. Individual annotations must be
classified into potholes, longitudinal cracks, transverse cracks,
alligator cracks, or other relevant damage before merging into the
RoadWatch taxonomy.

**`garbage` --- EXCLUDE**

-   A 40-image visual inspection was prepared.
-   The user reported that the examples were mostly small individual
    items and that the annotations were not particularly accurate.
-   This does not match RoadWatch's `trash_pile` target (accumulated
    garbage, dumped debris, or overflowing waste).
-   Decision: exclude this class from the RoadWatch training data. This
    is a class-level exclusion, not rejection of the entire Civic Issue
    Detection dataset.

**`waterlogging` --- EXCLUDE**

-   Only one annotation was found in the entire downloaded export.
-   It is insufficient for training.
-   Decision: exclude this class from this dataset.

### Inspection scripts and outputs

-   Initial inspection script:
    `data/datasets/inspections/scripts/inspect_civic_issues.py`
-   Detailed road-damage inspection:
    `data/datasets/inspections/scripts/inspect_civic_road_damage.py`
-   Detailed garbage inspection:
    `data/datasets/inspections/scripts/inspect_civic_garbage.py`
-   Initial output folder:
    `data/datasets/inspections/outputs/civic_issues_inspection/`
-   Road-damage output folder:
    `data/datasets/inspections/outputs/civic_road_damage_detailed/`
-   Garbage output folder:
    `data/datasets/inspections/outputs/civic_garbage_detailed/`

------------------------------------------------------------------------

## 6. Attain pothole severity investigation

-   Source: [Attain official dataset
    page](https://attain.aut.ac.ir/Datasets)
-   Local folder: `data/datasets/raw/Attain/`
-   Approximately 2,293 images across the downloaded versions were noted
    during inventory.

The severity investigation focused on `Attain_SMP_WS_V2.0`, using its
XML labels:

-   `Pothole - Low`
-   `Pothole - High`

The preparation script was created at:

`ml/severity/prepare_attain_potholes.py`

Output:

`ml/severity/data/attain_potholes.csv`

The script maps Attain's labels into RoadWatch severity labels. The
intended mapping after visual review was:

-   Attain `Pothole - Low` → RoadWatch `Low`
-   Attain `Pothole - High` → RoadWatch `Medium` (a provisional
    interpretation, because the user felt many of the examples labelled
    High did not look severe enough for RoadWatch High).

There were no Attain `Pothole - Medium` labels in the inspected version.
The 58 examples derived from Attain High were treated as possible
RoadWatch Medium examples for visual inspection, not as native Medium
annotations.

Eleven bounding boxes were found to extend slightly beyond image
boundaries. The proposed correction was to clip coordinates to image
dimensions instead of discarding otherwise usable annotations.

Expected extraction after clipping:

-   315 annotations total.
-   257 Low.
-   58 provisional Medium.
-   0 High.
-   11 clipped boxes.
-   0 remaining invalid boxes.

The user considered many Low examples too trivial and paused this
severity work to investigate civic-issue datasets. The Attain mapping
and final use have not been finalized.

------------------------------------------------------------------------

## 7. pLitterStreet

-   Source: [Zenodo record 8288500](https://zenodo.org/records/8288500)
-   Local folder: `data/datasets/raw/pLitterStreet/`
-   More than 13,000 images were reported.
-   COCO annotations.
-   License: CC BY 4.0.
-   Annotation JSON files are available under:
    -   `annotations/10_class_splits`
    -   `annotations/4_class_splits`
-   Approximately 88,060 annotations were reported during inspection.

**Conclusion:** This remains a relevant candidate for RoadWatch roadside
litter/trash data. Its categories need to be mapped carefully to the
RoadWatch `trash_pile` definition. Individual litter items should not
automatically be relabelled as trash piles.

------------------------------------------------------------------------

## 8. Puddles Detect and FloodDET

### Puddles Detect

-   Source: [Puddles Detect Roboflow
    project](https://universe.roboflow.com/puddle-v1/puddles-detect)
-   The inspected v1 was reported as 1,499 images, one `Puddle` class,
    YOLOv8, CC BY 4.0.
-   Visual inspection found that many examples were small puddles or
    patches of water.

**Conclusion:** Not accepted as a primary waterlogging source. The
user's target is localized street accumulation that represents a
meaningful municipal issue, not every small puddle. Selective use could
be reconsidered only if examples fit that target.

### FloodDET

-   Source: [Mendeley Data
    v1](https://data.mendeley.com/datasets/px48m7vwvf/1);
    [v2](https://data.mendeley.com/datasets/px48m7vwvf/2)
-   Local folder: `data/datasets/raw/FloodDET/`
-   The local extracted folder was inspected, but annotation files were
    not found.

**Conclusion:** The local copy is not currently ready for
object-detection training. Also, flood-level or large-flood imagery may
not match RoadWatch's narrower street-waterlogging target. Verify
annotation availability and target relevance before further work.

------------------------------------------------------------------------

## 9. Exclusion and set-aside register

### Confirmed exclusions

  -----------------------------------------------------------------------
  Dataset                 Excluded item           Reason
  ----------------------- ----------------------- -----------------------
  Civic Issue Detection   `garbage`               Mostly small individual
                                                  litter; annotations
                                                  also judged
                                                  insufficiently
                                                  accurate; does not
                                                  match `trash_pile`

  Civic Issue Detection   `waterlogging`          Only one annotation

  N-RDD2024               D50 --- Blurred         Outside current
                          pedestrian crossings    municipal damage
                                                  targets

  N-RDD2024               D60 --- Blurred lane    Outside current
                          lines                   municipal damage
                                                  targets

  RoLID-11K               Entire source           Download
                                                  empty/unavailable; no
                                                  usable local dataset
  -----------------------------------------------------------------------

### Provisional exclusions / set aside

  -----------------------------------------------------------------------
  Dataset                 Item                    Reason / condition for
                                                  reconsideration
  ----------------------- ----------------------- -----------------------
  N-RDD2024               India subset            Visually inspected
                                                  annotations were judged
                                                  very inaccurate; other
                                                  country subsets remain
                                                  unassessed

  Puddles Detect          Small-puddle examples   Do not match meaningful
                                                  street-waterlogging
                                                  target

  Attain                  Pothole - Low examples  Many appeared too
                                                  trivial for the
                                                  intended severity use;
                                                  final decision pending

  Drainage datasets       Ordinary cardboard      Exclude unless the
                          annotations             object genuinely blocks
                                                  or obstructs drainage
  -----------------------------------------------------------------------

**Important:** Rejecting one class or country subset does not mean
rejecting the entire dataset. Keep original downloads unchanged and
apply exclusions only when producing filtered/merged datasets.

------------------------------------------------------------------------

## 10. Current decisions at a glance

  -----------------------------------------------------------------------
  Source / class          Current status          Next action
  ----------------------- ----------------------- -----------------------
  Civic `road_damage`     **Keep as candidate**   Manually classify
                                                  useful boxes into
                                                  RoadWatch road-damage
                                                  classes

  Civic `garbage`         **Exclude**             Find a better source
                                                  for `trash_pile`

  Civic `waterlogging`    **Exclude**             Find a more substantial
                                                  localized waterlogging
                                                  dataset

  Drain-Blockage          **Unresolved            Recover class names and
                          candidate**             inspect images/boxes

  Drain-Overflow          **Unresolved            Inspect all six classes
                          candidate**             and annotation quality

  FloodDET                **Not ready**           Locate annotations and
                                                  assess target fit

  N-RDD2024 India         **Set aside**           Do not use without
                                                  annotation correction

  N-RDD2024 other         **Unassessed**          Inspect country subsets
  countries                                       independently

  pLitterStreet           **Candidate**           Review category
                                                  mappings and whether
                                                  any classes match
                                                  trash-pile needs

  Attain potholes         **Severity work         Revisit label
                          paused**                interpretation and
                                                  visual severity mapping

  Puddles Detect          **Not a primary         Only selectively retain
                          source**                examples matching
                                                  meaningful waterlogging

  RoLID-11K               **Unavailable**         No action unless a
                                                  usable download is
                                                  found
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 11. Remaining work

1.  Inspect the seven non-India N-RDD2024 country subsets independently.
    Do not assume the India annotation problem applies to all countries.
2.  Recover the true class names for Drain-Blockage and inspect its
    annotations.
3.  Visually inspect Drain-Overflow, keeping its six classes distinct
    until their relevance is clear.
4.  Find or recover FloodDET annotations, then decide whether its images
    fit localized street-waterlogging.
5.  Inspect pLitterStreet categories and select only data consistent
    with RoadWatch's intended litter/trash target.
6.  Classify Civic `road_damage` boxes into RoadWatch's four road-damage
    classes before merging.
7.  Find a better source for `trash_pile` and meaningful street-level
    waterlogging.
8.  Resume Attain severity work only after the detection dataset
    selection is sufficiently stable.
9.  Keep a record of dataset versions, licenses, class mappings,
    exclusions, and inspection results before building a unified
    dataset.

## 12. Data-handling principles established

-   Preserve original downloaded datasets; never edit them in place.
-   Keep a separate filtered/processed copy for RoadWatch.
-   Inspect actual images and bounding boxes instead of trusting dataset
    names or descriptions.
-   Do not map broad classes such as `road_damage` directly into a
    specific RoadWatch class without reviewing the individual examples.
-   Do not treat all litter as `trash_pile`, all puddles as
    waterlogging, or all manholes as damaged infrastructure.
-   Keep detection category, instance severity, and report priority
    conceptually separate.
-   Record uncertain decisions as provisional rather than presenting
    them as final exclusions.
