# Raw dataset `data.yaml` guide

This note summarizes the dataset configuration files currently present under
`data/datasets/raw`. It describes the metadata written in each YAML file; it
does not validate the annotation files, dataset licenses, or whether the split
paths resolve in a particular training environment.

## What the fields mean

- `train`, `val`, and `test` identify the image splits used by a training
  pipeline. These files use relative paths and do not declare a `path:` root,
  so verify path resolution before training.
- `nc` is the declared number of classes.
- `names` is the ordered class-name list. Its order is the class-index mapping
  used by the labels and model.
- `roboflow` records the export workspace, project, version, license, and URL
  when the dataset was exported from Roboflow.

## Dataset configurations

### Attain SMP OS v1.0

Configuration: [Attain_SMP_OS_V1.0_data.yaml](./Attain/Attain_SMP_OS_V1.0/Attain_SMP_OS_V1.0_data.yaml)

- Splits: `../train`, `../val`, `../test`
- Classes (`nc: 2`): `Alligator crack`, `Linear crack`
- YAML comments report 637 images at 640 × 640 pixels, RGB, manually polygon-
  annotated, with text-based labels. The comments list 198 Alligator crack and
  720 Linear crack labels.
- Source comments credit Attain Lab, give copyright as 2025 Attain Lab, and link
  to the [Attain dataset site](https://attain.aut.ac.ir/Datasets). The YAML does
  not specify a license.

### Attain SMP WS v1.0

Configuration: [Attain_SMP_WS_V1.0_data.yaml](./Attain/Attain_SMP_WS_V1.0/Attain_SMP_WS_V1.0_data.yaml)

- Splits: `../train`, `../val`, `../test`
- Classes (`nc: 16`), in YAML order:
  1. `Alligator crack - High`
  2. `Alligator crack - Low`
  3. `Alligator crack - low`
  4. `Block crack - Low`
  5. `Faded marking - High`
  6. `Faded marking - Low`
  7. `Linear crack - High`
  8. `Linear crack - Low`
  9. `Manhole - High`
  10. `Manhole - Low`
  11. `Patch - Low`
  12. `Pothole - High`
  13. `Pothole - Low`
  14. `Raveling - Low`
  15. `Weathering - High`
  16. `Weathering - Low`
- YAML comments report 809 images at 640 × 640 pixels, RGB, manually polygon-
  annotated, with text-based labels for distress type and severity. The comments
  list counts per class. `Alligator crack - Low` and `Alligator crack - low`
  differ only by capitalization and are separate class entries in this file.
- Source comments credit Attain Lab, give copyright as 2025 Attain Lab, and link
  to the [Attain dataset site](https://attain.aut.ac.ir/Datasets). The YAML does
  not specify a license.

### Attain SMP WS v2.0

Configuration: [Attain_SMP_WS_V2.0_data.yaml](./Attain/Attain_SMP_WS_V2.0/Attain_SMP_WS_V2.0_data.yaml)

- Splits: `../train`, `../val`, `../test`
- Classes (`nc: 17`), in YAML order:
  1. `Alligator crack - High`
  2. `Alligator crack - Low`
  3. `Block crack - High`
  4. `Block crack - Low`
  5. `Faded marking - High`
  6. `Faded marking - Low`
  7. `Lane shoulder drop-off - High`
  8. `Linear crack - High`
  9. `Linear crack - Low`
  10. `Patch and utility cut- High`
  11. `Patch and utility cut- Low`
  12. `Pothole - High`
  13. `Pothole - Low`
  14. `Raveling - High`
  15. `Raveling - Low`
  16. `Weathering - High`
  17. `Weathering - Low`
- YAML comments report 847 images, dimensions of 640 × 640 and 1479 × 508,
  RGB, manually polygon-annotated, and XML-based labels for distress type and
  severity. The comments also list counts per class.
- Source comments credit Attain Lab, give copyright as 2025 Attain Lab, and link
  to the [Attain dataset site](https://attain.aut.ac.ir/Datasets). The YAML does
  not specify a license.

### Drain-Overflow, Roboflow export v2

Configuration: [data.yaml](./Drain-Overflow/data.yaml)

- Splits: `../train/images`, `../valid/images`, `../test/images`
- Classes (`nc: 6`), in YAML order:
  1. `closed manhole-not overflowing-`
  2. `drainage overflow-repair-`
  3. `fake manhole`
  4. `open drainage-not overflowing-`
  5. `open drainage-overflowing-`
  6. `open manhole-not overflowing-`
- Roboflow metadata: workspace `chaitanya-kharche`, project
  `drain-overflow`, version 2, MIT license.
- Export URL: [Drain-Overflow v2](https://universe.roboflow.com/chaitanya-kharche/drain-overflow/dataset/2)

### Civic Issue Detection, Roboflow export v1

Configuration: [data.yaml](./Civic-issue-detection.v1-civic-detector.yolov8/data.yaml)

- Splits: `../train/images`, `../valid/images`, `../test/images`
- Classes (`nc: 3`), in YAML order: `garbage`, `road_damage`, `waterlogging`
- Roboflow metadata: workspace `chintan-sood`, project
  `civic-issue-detection-q5kr9`, version 1, CC BY 4.0 license.
- Export URL: [Civic Issue Detection v1](https://universe.roboflow.com/chintan-sood/civic-issue-detection-q5kr9/dataset/1)

## Interpretation notes

- Attain image counts and per-class label counts are comments in the YAML files,
  not `nc` or `names` values. Per-class counts describe labels/annotations and
  should not be read as image counts.
- The Attain YAMLs declare `../train`, `../val`, and `../test`; their version
  folders currently list `Images` and `Labels` instead of those split-folder
  names. Confirm the expected layout and label conversion before using these
  configs.
- The Roboflow YAMLs declare paths with `../` and omit a `path:` root. Verify
  the resolved split locations against the local export before training.
- The raw-data directory also contains `N-RDD2024` and `pLitterStreet`, but no
  `data.yaml` was found for either during this inventory.
- Attain files include copyright and attribution comments but no explicit
  license field. Confirm usage rights separately; do not infer a license from
  the copyright or website entry.
