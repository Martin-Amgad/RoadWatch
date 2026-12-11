# 2. Literature Review

RoadWatch builds on research in three areas: detecting road damage, rating its severity, and grouping duplicate reports. This document provides the background context and establishes the research gap that this project addresses.

## 2.1 Road Damage Detection
Roads are traditionally inspected by hand or with costly specialised vehicles. Maeda et al. [1] showed that deep learning models trained on smartphone photos can detect and classify road damage, which makes a low-cost alternative realistic. Arya et al. found that models trained in one country do not transfer perfectly to another, so RoadWatch tests on local photos.

The **RDD2022 dataset** provides over 47,000 road images from several countries, historically labeled with four main structural damage types:
- Longitudinal cracks (D00)
- Transverse cracks (D10)
- Alligator cracks (D20)
- Potholes (D40)

YOLO models detect objects in a single pass, so they are fast. RoadWatch uses **YOLOv8n**, the smallest version, with transfer learning. It is small enough for free-tier hosting.

## 2.2 Expanding the Taxonomy (7 Classes)
While traditional datasets focus solely on road structural wear, municipal maintenance encompasses broader civic issues. RoadWatch extends the standard 4-class taxonomy to **7 distinct classes** to capture a wider range of municipal hazards:

1. `longitudinal_crack`
2. `transverse_crack`
3. `alligator_crack`
4. `pothole`
5. `trash_pile` (sanitation hazard)
6. `drainage_issues` (flooding/sewer risk)
7. `damaged_infrastructure` (broken barriers, exposed wiring, etc.)

This expanded taxonomy allows the AI to assist municipal staff with a more comprehensive view of public works issues.

## 2.3 Severity Estimation
Engineering standards such as **ASTM D6433** rate severity by depth, crack width, and area. A phone camera has no depth sensor or scale reference, so these cannot be measured directly. 

RoadWatch addresses this by using a **Stage-2 ConvNeXt neural network** to evaluate the cropped image of the damage. This allows the system to evaluate the visual defect and surrounding pavement context directly, providing a preliminary estimate to help staff prioritize, rather than an authoritative engineering measurement.

## 2.4 Duplicate Detection
Many citizens report the same defect, creating duplicate reports. **K-Means** is unsuitable because it needs the number of clusters in advance, and that number is unknown here. **DBSCAN** needs no preset cluster count. It groups reports that lie close together and labels isolated reports as noise. 

RoadWatch uses DBSCAN with the **Haversine distance**, so the radius (ε) can be set in meters. Because GPS accuracy varies, ε is tuned on test coordinates, and groups are shown as suggestions rather than definitive merges.

## 2.5 Gap and Contribution
Existing work covers detection, severity, and clustering separately. RoadWatch combines them in one workflow: a citizen submits a photo, and staff receive a classified, severity-ranked, de-duplicated report. 

The contribution of this project is the **end-to-end integration** of these components into a usable citizen-to-authority workflow, using an extended 7-class taxonomy, built within realistic constraints and with honest communication of the AI's limitations.