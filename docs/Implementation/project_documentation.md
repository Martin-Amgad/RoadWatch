# RoadWatch
## AI-Powered Road Damage Reporting System
### Comprehensive Project Documentation

**Project Team**
- Andrew Ehab Tharwat Tawfik
- Amr Mounir Esmail Ahmed
- Seifeldin hatem abdelwahb
- Martin Amgad Zakaria Greis
- Youssef Awad Sadek Magoda
- Maria Karam Albert

---

## Table of Contents

1. **Project Planning**
   - 1.1 Project Overview & Methodology
   - 1.2 Resource & Infrastructure Plan
   - 1.3 Risk Management & Mitigation Matrix
2. **Problem Statement**
   - 2.1 Target User Personas
3. **Objectives**
4. **System Analysis & Design**
   - 4.1 High-Level System Architecture
5. **Scope**
   - 5.1 In Scope
   - 5.2 Out of Scope (and Deferred Optional Extensions)
6. **Task Distribution**
   - 6.1 Inter-Module Interface Contracts
7. **Timeline (4-Week Roadmap)**
8. **Literature Review**
   - 8.1 Road Damage Detection
   - 8.2 Severity Estimation
   - 8.3 Duplicate Detection
   - 8.4 Gap and Contribution
9. **Requirements Gathering**
   - 9.1 Functional Requirements — Citizen Mobile Application (Flutter)
   - 9.2 Functional Requirements — Web Administrative Dashboard
   - 9.3 Non-Functional Requirements

---

## 1. Project Planning

### 1.1 Project Overview & Methodology

RoadWatch is an end-to-end civic technology platform that connects citizens with municipal authorities to make reporting and managing road infrastructure problems easier. Instead of being just an AI image detection system, it combines smartphone photo capture, deep learning for issue detection, rule-based severity assessment, location tracking, duplicate report grouping, and issue management into one complete workflow.

The workflow is:
**Photo Capture → AI Detection → Initial Severity Assessment → Location-Tagged Report → Duplicate Report Grouping → Prioritized Staff Review → Issue Resolution**

The project is executed over a 4-week timeline by a 6-member team following an iterative, milestone-driven Agile methodology.

### 1.2 Resource & Infrastructure Plan

To operate within realistic constraints while maintaining production-grade architectural patterns, the project relies on managed free-tier cloud services and lightweight open-source frameworks:

| Layer              | Technology / Service                             | Role & Constraints                                                                    |
| :----------------- | :----------------------------------------------- | :------------------------------------------------------------------------------------ |
| Mobile Client      | Flutter (Android target)                         | Cross-platform UI, camera/gallery integration, GPS location services.                 |
| Backend API        | Python + FastAPI                                 | Synchronous request validation, model inference orchestration, OpenAPI documentation. |
| Computer Vision    | Ultralytics YOLOv8 (YOLOv8n)                     | Transfer-learned object detector optimized for low-memory CPU/cloud inference.        |
| Spatial Clustering | scikit-learn (DBSCAN)                            | Haversine-metric geospatial grouping of duplicate reports.                            |
| Database & Storage | Supabase (PostgreSQL + PostGIS + Object Storage) | Relational/spatial metadata persistence and decoupled binary image storage.           |
| Web Dashboard      | Lightweight HTML/JS (or team-selected framework) | Administrative triage interface served alongside or via the backend.                  |
| Training Compute   | Google Colab / Kaggle                            | Cloud GPU environments for YOLOv8n fine-tuning.                                       |
| Hosting            | Render (or verified equivalent)                  | Containerized/managed deployment of FastAPI backend and dashboard.                    |

### 1.3 Risk Management & Mitigation Matrix

| Risk                                                                     | Likelihood / Impact | Mitigation Strategy                                                                                                                                             |
| :----------------------------------------------------------------------- | :------------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Free-Tier Compute / Memory Limits (Render sleep, RAM limits for PyTorch) | Medium / High       | Use lightweight YOLOv8n loaded once at startup; benchmark memory/latency in Weeks 1–2; fall back to ONNX runtime or local Docker Compose backup for live demos. |
| Detector Accuracy & Domain Shift (Public datasets vs. local roads)       | Medium / Medium     | Cap hyperparameter tuning time; maintain clean decoupling between pipeline stability and model MAP; report limitations transparently.                           |
| Integration Bottlenecks                                                  | Medium / High       | Lock API contracts and database schemas in Week 1; build against mock/stub endpoints immediately.                                                               |
| GPS Drift & False Duplicate Clusters                                     | High / Low          | Treat DBSCAN clusters strictly as suggestions; never auto-delete or merge reports; preserve all original records for staff review.                              |
| Subjectivity of Severity Scoring                                         | High / Medium       | Implement transparent, version-controlled rule weights; prominently label all AI outputs as preliminary indicators.                                             |
| Privacy Exposure (Faces/license plates in photos)                        | Medium / Medium     | Display an in-app privacy notice; manually blur faces/plates in all locally collected test/demo photography.                                                    |

---

## 2. Problem Statement

Municipal road maintenance is frequently reactive, slow, and hindered by unstructured citizen reporting channels (such as phone hotlines or generic web forms). When reports arrive without standardized categorization, visual evidence, or exact coordinates, public works departments face four operational bottlenecks:

1. **Lack of Structural Classification:** Authorities cannot easily distinguish between minor surface wear (e.g., longitudinal cracks) and severe structural hazards (e.g., deep potholes or alligator cracking) prior to dispatching field inspectors.
2. **Ineffective Triage & Prioritization:** Without an objective mechanism to gauge urgency, high-risk hazards sit in chronological queues alongside low-priority defects.
3. **Report Redundancy:** Multiple citizens passing the same damaged intersection submit separate, unlinked complaints, inflating backlogs and wasting administrative review time.
4. **Opaque Lifecycle Tracking:** Municipalities lack a streamlined mechanism to transition reports from initial submission through active review to verified resolution.

### 2.1 Target User Personas

| User            | Operational Context                                                          | Needs                                                                                                                                            |
| :-------------- | :--------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------- |
| Citizen         | Drivers, cyclists, and pedestrians encountering road hazards via smartphone. | A fast, zero-registration way to report damage with a photo and location, immediate AI feedback, and confirmation that the report was received.  |
| Municipal Staff | Public works coordinators and road maintenance triage officers.              | A clear, severity-ordered list of reports with photos, locations, and statuses; visibility into likely duplicates; the ability to update status. |

---

## 3. Objectives

The RoadWatch project aims to achieve six measurable engineering and academic objectives:

1. **End-to-End Deployed System:** Deliver a publicly accessible, working full-stack application (Flutter mobile app, FastAPI backend, PostGIS database, object storage, and web admin dashboard) powered by real model inference and real data persistence.
2. **Automated Visual Defect Detection:** Fine-tune and evaluate a YOLOv8n object detection model on public road damage imagery (RDD2022) to classify and localize defects.
3. **Transparent Preliminary Severity Scoring:** Implement a documented, deterministic rule-based scoring engine that translates bounding-box geometry, damage class, and model confidence into actionable triage levels (Low, Medium, High).
4. **Non-Destructive Duplicate Grouping:** Apply density-based spatial clustering (DBSCAN with Haversine distance) to flag geographically proximate reports as potential duplicates without altering or deleting original submissions.
5. **Report Lifecycle Management:** Support full status transitions (Submitted → Under Review → Resolved) via an authenticated administrative interface.
6. **Rigorous Empirical Evaluation:** Validate the object detector, clustering parameters, API contracts, and end-to-end user workflows using held-out test sets and locally collected street photographs.

---

## 4. System Analysis & Design

### 4.1 High-Level System Architecture

RoadWatch follows a three-tier client-server architecture where the FastAPI backend acts as the single authoritative orchestrator. Neither the mobile app nor the web dashboard communicates directly with the database or executes ML logic.

```text
┌─────────────────────┐         HTTPS (REST/JSON + Multipart)         ┌────────────────────────────────────────┐ 
│  Flutter Mobile App │ ────────────────────────────────────────────▶ │            FastAPI Backend             │ 
│  (Citizen Client)   │ ◀──────────────────────────────────────────── │  • Input & Image Validation            │ 
└─────────────────────┘                                               │  • YOLOv8n Inference (Loaded at Boot)  │ 
                                                                      │  • Rule-Based Severity Engine          │ 
┌─────────────────────┐         HTTPS (REST/JSON + Auth Token)        │  • DBSCAN Haversine Clustering         │ 
│ Web Admin Dashboard │ ────────────────────────────────────────────▶ │  • Staff Auth & Status Orchestration   │ 
│   (Staff Client)    │ ◀──────────────────────────────────────────── └───────────┬────────────────┬───────────┘ 
└─────────────────────┘                                                           │                │ 
                                                                    SQL / PostGIS │                │ S3-Compatible API 
                                                                                  ▼                ▼ 
                                                                      ┌───────────────────┐ ┌──────────────────┐ 
                                                                      │    PostgreSQL +   │ │ Supabase Storage │ 
                                                                      │ PostGIS (Supabase)│ │ (Report Photos)  │ 
                                                                      └───────────────────┘ └──────────────────┘ 
```

---

## 5. Scope

### 5.1 In Scope

- **Citizen Mobile App (Flutter):** Camera capture, gallery selection, GPS coordinate acquisition with permission handling, AI detection & preliminary severity preview, optional text description, submission confirmation, and mandatory Responsible AI disclaimers.
- **Backend API (FastAPI):** Input validation (file format, size, coordinate bounds), synchronous YOLOv8n inference, rule-based severity calculation, Supabase Storage image upload, PostGIS persistence, full DBSCAN cluster recomputation on insert, and staff-authenticated endpoints.
- **Database & Storage (Supabase):** PostgreSQL with PostGIS spatial indexing for report metadata and cloud object storage buckets for raw imagery.
- **Web Admin Dashboard:** Severity-sorted report feed, filtering by damage category and status, detailed inspection view, visual grouping of potential duplicate clusters, and status update controls.
- **Quality Assurance & Deployment:** Unit tests, API integration tests, held-out ML evaluation metrics, and live cloud deployment.

### 5.2 Out of Scope (and Deferred Optional Extensions)

To protect the 4-week delivery schedule, the following features are explicitly excluded:

- **Explicitly Excluded:** Visual/embedding-based image similarity clustering, video-frame analysis, automated repair-cost estimation, push notifications, asynchronous task queues (Celery/Redis), complex role-based access control (RBAC) UIs, and attention-based NLP text models.
- **Optional Stretch Goals (Only permitted after Week 4 Milestone 4 is stable):** Interactive Leaflet + OpenStreetMap view (D-7), citizen local report history (M-8), and heuristic image blur/darkness filtering.

---

## 6. Task Distribution

Each of the 6 team members owns a primary technical domain while sharing responsibility for Week 1 architectural alignment, code reviews, local data collection, and Week 3–4 end-to-end testing:

| Member   | Role                           | Primary Ownership & Deliverables                                                                                                                                                                  |
| :------- | :----------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Member 1 | Mobile Application             | Flutter UI/UX, camera/gallery pickers, runtime GPS permission handling, REST API client integration, error/no-detection state handling, and preliminary AI notices (M-1 to M-9).                  |
| Member 2 | Backend & Security             | FastAPI service architecture, endpoint routing, payload validation, staff authentication, Supabase Storage upload logic, inference/clustering orchestration, and OpenAPI contract maintenance.    |
| Member 3 | Database & Geospatial Data     | PostgreSQL + PostGIS schema design, spatial and sorting indexes, Supabase environment setup, data-access repository functions, and seed/test data scripts.                                        |
| Member 4 | Computer Vision                | RDD2022 dataset inspection, YOLO annotation conversion, train/val/test splitting, YOLOv8n transfer learning, latency benchmarking, held-out mAP evaluation, and the detect(image) Python module.  |
| Member 5 | Severity & Duplicate Detection | Severity rule formulation (rules.yaml/config), deterministic scoring module, scikit-learn DBSCAN Haversine clustering module, eps parameter tuning, and pytest unit test suites.                  |
| Member 6 | Admin Dashboard & Deployment   | Web dashboard UI (severity sorting, category/status filters, cluster grouping badges, status updates), Render deployment pipeline, environment variable configuration, and E2E test coordination. |

### 6.1 Inter-Module Interface Contracts

- **M4 → M2 (CV Module):** `detect(image_bytes) -> List[Detection(class_name, confidence, bbox)]`
- **M5 → M2 (Analytics Module):** `compute_severity(detections, img_dims) -> SeverityResult(label, score)` and `cluster_reports(coords_list) -> List[cluster_id]`
- **M3 → M2 (Data Layer):** CRUD and spatial query functions (`insert_report`, `get_reports`, `update_status`, `bulk_update_clusters`)
- **M2 → M1 & M6 (REST API):** Versioned `/api/v1` OpenAPI JSON specification

---

## 7. Timeline (4-Week Roadmap)

| Week   | Phase                        | Focus                                                                                                                                                                                                                                                   | Key Activities                                                                                                                | Measurable Milestone |
| :----- | :--------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :---------------------------------------------------------------------------------------------------------------------------- | :------------------- |
| Week 1 | Foundations & Contracts      | Finalize API contract, DB schema, shared vocabulary, and Week 1 decisions (D-1 to D-10). Set up Supabase & Render hello-world check. Download/clean RDD2022 and build train/val/test splits. Scaffold Flutter, FastAPI (stub endpoints), and Dashboard. | M1: Signed-off API_key & DB schema committed; dataset split verified; stub API reachable from mobile and web clients.         |
| Week 1 | Vertical Slice & Baseline AI | Train baseline YOLOv8n model and benchmark inference time. Implement real image upload to Supabase Storage and DB persistence. Connect Flutter camera/GPS form to real backend. Build unit-tested severity and DBSCAN modules offline.                  | M2: End-to-end vertical slice working: mobile photo + GPS persists in Supabase and renders in dashboard (stubbed AI allowed). |
| Week 2 | Full AI Pipeline Integration | Integrate real YOLOv8n inference and severity scoring into FastAPI. Update Flutter UI to display real predictions and preliminary disclaimers. Display real categories, severities, and photos on dashboard.                                            | M3 (Core Freeze): Citizen submissions trigger real YOLOv8n inference and severity scoring visible on dashboard.               |
| Week 3 | Clustering, Triage & Auth    | Integrate DBSCAN clustering and tune eps/min_samples. Add severity sorting, category/status filters, duplicate cluster views, and status updates to dashboard. Secure staff endpoints with auth. Harden error handling.                                 | M4: Full feature set functional; staff can sort, filter, view duplicate clusters, and update statuses.                        |
| Week 3 | Evaluation & Deployment      | Run final YOLOv8n evaluation on held-out test set. Deploy FastAPI and dashboard to Render; build release/debug Android APK pointing to production API. Execute full integration checklist using locally collected street photos.                        | M5: Publicly deployed system passing all core integration tests; model and clustering metrics recorded.                       |
| Week 4 | Hardening & Demonstration    | Fix remaining bugs (zero new features). Conduct usability checks and rehearse live demo at least twice on production infrastructure. Prepare pre-validated fallback assets and complete final technical documentation.                                  | M6: Production-verified, documented system ready for final presentation and live demonstration.                               |

---

## 8. Literature Review

RoadWatch builds on research in three areas: detecting road damage, rating its severity, and grouping duplicate reports.

### 8.1 Road Damage Detection

Roads are traditionally inspected by hand or with costly specialised vehicles. Maeda et al. [1] showed that deep learning models trained on smartphone photos can detect and classify road damage, which makes a low-cost alternative realistic. Arya et al. found that models trained in one country do not transfer perfectly to another, so RoadWatch tests on local photos.

The RDD2022 dataset provides over 47,000 road images from several countries, labeled with four main damage types:
- Longitudinal cracks (D00)
- Transverse cracks (D10)
- Alligator cracks (D20)
- Potholes (D40)

YOLO models detect objects in a single pass, so they are fast. RoadWatch uses YOLOv8n, the smallest version, with transfer learning. It is small enough for free-tier hosting.

### 8.2 Severity Estimation

Engineering standards such as ASTM D6433 rate severity by depth, crack width and area. A phone camera has no depth sensor or scale reference, so these cannot be measured. RoadWatch therefore uses documented rules based on damage type, relative size in the image, and detection confidence. The score is a preliminary estimate to help staff prioritize, not an engineering measurement.

### 8.3 Duplicate Detection

Many citizens report the same defect, creating duplicate reports. K-Means is unsuitable because it needs the number of clusters in advance, and that number is unknown here. DBSCAN needs no preset cluster count. It groups reports that lie close together and labels isolated reports as noise. RoadWatch uses it with the Haversine distance, so the radius (ε) can be set in meters. Because GPS accuracy varies, ε is tuned on test coordinates, and groups are shown as suggestions.

### 8.4 Gap and Contribution

Existing work covers detection, severity and clustering separately. RoadWatch combines them in one workflow: a citizen submits a photo, and staff receive a classified, severity-ranked, de-duplicated report.

---

## 9. Requirements Gathering

### 9.1 Functional Requirements — Citizen Mobile Application (Flutter)

| ID   | Requirement Description                                                                                                                                               | Priority |
| :--- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------- |
| M-1  | Capture a new road photograph using the device camera.                                                                                                                |          |
| M-2  | Select an existing road photograph from the device gallery.                                                                                                           |          |
| M-3  | Request runtime location permissions, handle denial/disabled GPS gracefully, and attach latitude/longitude coordinates.                                               |          |
| M-4  | Transmit the image to the backend and display predicted damage category(ies), confidence score, and preliminary severity.                                             |          |
| M-5  | Provide an optional text input field for citizen notes/descriptions.                                                                                                  |          |
| M-6  | Submit the complete report and display a clear confirmation screen with the generated Report ID.                                                                      |          |
| M-7  | Handle edge cases gracefully without crashing: network timeouts, corrupt/unsupported images, and zero-detection responses (offering retake or submit-anyway options). |          |
| M-8  | View history and live status of reports submitted from the local device (via anonymous reporter_ref).                                                                 | Optional |
| M-9  | Display a prominent disclaimer stating that AI detections and severity ratings are preliminary estimates.                                                             |          |

### 9.2 Functional Requirements — Web Administrative Dashboard

| ID   | Requirement Description                                                                                                                                 | Priority |
| :--- | :------------------------------------------------------------------------------------------------------------------------------------------------------ | :------- |
| D-1  | Fetch and render the list of submitted reports from the FastAPI backend.                                                                                |          |
| D-2  | Sort reports by default in descending order of severity (High → Medium → Low → None), breaking ties by newest submission timestamp.                     |          |
| D-3  | Display full report details: photo, primary damage category, severity label/score, GPS coordinates, citizen description, timestamp, and current status. |          |
| D-4  | Filter the report list by damage category and workflow status.                                                                                          |          |
| D-5  | Update report lifecycle status across three states: Submitted, Under Review, and Resolved.                                                              |          |
| D-6  | Visually group or badge reports sharing a DBSCAN cluster_id as potential duplicates while keeping all individual reports accessible.                    |          |
| D-7  | Render an interactive Leaflet + OpenStreetMap view showing color-coded report pins and cluster boundaries.                                              | Optional |

### 9.3 Non-Functional Requirements

| Category                          | Requirement & Verification Criteria                                                                                                                                                                                                 |
| :-------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Reliability & Atomicity           | Report submission must be transactional—either the image is uploaded to object storage and the database row is committed, or the request fails cleanly with an HTTP error and leaves no orphaned records.                           |
| Performance                       | YOLOv8n weights must load once into memory at FastAPI startup rather than per request. End-to-end synchronous latency will be benchmarked in Week 2 to establish an empirical target.                                               |
| Usability                         | Citizen submission must require minimal steps (Capture → Review AI Result → Submit); the staff dashboard must be immediately intuitive without formal training.                                                                     |
| Security                          | Enforce strict server-side validation on MIME types, maximum file size, coordinate bounds (lat ∈ [−90, 90], lon ∈ [−180, 180]), and string lengths. Protect all dashboard read/write endpoints via staff authentication over HTTPS. |
| Privacy                           | Display an in-app privacy notice; blur faces and license plates in all locally collected photographs used in documentation or demonstrations.                                                                                       |
| Maintainability & Reproducibility | Maintain a versioned /api/v1 OpenAPI specification, pinned requirements.txt, and logged training configurations (data.yaml, hyperparameters, dataset split hashes).                                                                 |
| Responsible AI                    | Human staff retain sole authority over repair dispatch and duplicate confirmation; AI outputs are always labeled preliminary.                                                                                                       |