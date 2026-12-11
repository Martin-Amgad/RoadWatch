# 1. Project Planning & Management

This document consolidates the Project Proposal, Project Plan (Timeline/Roadmap), Task Assignment & Roles, Risk Assessment, and KPIs for the RoadWatch project.

## 1.1 Project Proposal & Overview
RoadWatch is an end-to-end civic technology platform that connects citizens with municipal authorities to make reporting and managing road infrastructure problems easier. Instead of being just an AI image detection system, it combines smartphone photo capture, deep learning for issue detection, severity assessment, location tracking, duplicate report grouping, and issue management into one complete workflow.

**The Workflow:**
Photo Capture → AI Detection → Initial Severity Assessment → Location-Tagged Report → Duplicate Report Grouping → Prioritized Staff Review → Issue Resolution

The project is executed over a **4-week timeline** by a 6-member team following an iterative, milestone-driven Agile methodology.

## 1.2 Project Plan: Milestones & Deliverables
*(Full Week-by-Week task breakdown is available in the Weekly Agendas)*

| Milestone | Week   | Target Date | Deliverable                                                                               |
| :-------- | :----- | :---------- | :---------------------------------------------------------------------------------------- |
| **M1**    | Week 1 | Day 7       | Signed API contract, stub endpoints reachable, dataset ready, hosting decided.            |
| **M2**    | Week 2 | Day 14      | Vertical slice working: mobile photo + GPS persists in Supabase and renders in dashboard. |
| **M3**    | Week 3 | Day 21      | Core Freeze: Real YOLOv8n and ConvNeXt inference visible on dashboard.                    |
| **M4**    | Week 4 | Day 28      | Full feature set: DBSCAN clustering, filters, duplicate views, and staff auth.            |
| **M5**    | Week 5 | Day 35      | Publicly deployed system passing core integration tests; metrics recorded.                |
| **M6**    | Week 6 | Day 42      | Production-verified, documented system ready for final presentation.                      |

### 1.2.1 Timeline (Gantt Chart)
*(GitHub renders this code block as a visual Gantt chart).*

```mermaid
gantt
    title RoadWatch 4-Week Development Roadmap
    dateFormat  YYYY-MM-DD
    axisFormat  Week %W
    
    section Foundations (Week 1)
    Requirements & API Contracts :active, w1, 2026-10-02, 7d
    Setup Supabase & DB Schema   :w1, 2026-10-02, 7d
    Baseline Model Training      :w1, 2026-10-02, 7d
    
    section Integration (Week 2)
    Mobile & Dashboard Scaffold  :w2, after w1, 7d
    Image Upload & DB Persistence:w2, after w1, 7d
    Severity & Clustering Modules:w2, after w1, 7d
    
    section AI Pipeline (Week 3)
    YOLO Integration             :w3, after w2, 7d
    ConvNeXt Severity Integration:w3, after w2, 7d
    Dashboard Real Data Rendering:w3, after w2, 7d
    
    section Features & Clustering (Week 4)
    DBSCAN Duplicate Logic       :w4, after w3, 7d
    Status Updates & Filters     :w4, after w3, 7d
    Staff Authentication         :w4, after w3, 7d
    
    section Eval & Deploy (Week 5-6)
    Detector Evaluation          :w5, after w4, 7d
    Production Deployment        :w5, after w4, 14d
    Final Documentation & Demo   :w6, after w5, 7d
```

## 1.3 Task Assignment & Roles (Resource Allocation)
Each member owns one primary workstream and is accountable for its deliverables. Backup pairings ensure continuity.

| Member | Role                   | Primary Responsibilities                                   | Backup For |
| :----- | :--------------------- | :--------------------------------------------------------- | :--------- |
| **M1** | Mobile Application     | Flutter UI, camera/GPS, API client, error handling.        | M6         |
| **M2** | Backend & Security     | FastAPI, request validation, orchestration, staff auth.    | M3         |
| **M3** | Database & Geospatial  | PostgreSQL/PostGIS schema, Supabase setup, data access.    | M2         |
| **M4** | Computer Vision        | Dataset prep, YOLOv8n training, inference module.          | M5         |
| **M5** | Severity & Duplicates  | ConvNeXt severity model, DBSCAN clustering, unit tests.    | M4         |
| **M6** | Dashboard & Deployment | React UI, hosting, environment configuration, E2E testing. | M1         |

### 1.3.1 Resource Constraints & Infrastructure
*   **Compute (M4/M5):** Google Colab (Free Tier) for YOLO & ConvNeXt training.
*   **Backend Hosting (M2/M6):** Hugging Face Spaces (Docker) or Render (Free Tier).
*   **Database & Storage (M3):** Supabase (Free Tier).
*   **Dashboard Hosting (M6):** Vercel (Free Tier).

## 1.4 Key Performance Indicators (KPIs)
To measure the success of the RoadWatch MVP, we track the following technical and operational metrics:

*   **API Latency:** The `/api/v1/analyze` endpoint must respond in **< 5.0 seconds** (including YOLO and ConvNeXt inference).
*   **Uptime:** The deployed backend must maintain **> 99% uptime** during the evaluation period.
*   **Model Inference Time:** YOLOv8n detection must run in **< 200ms** per image, and ConvNeXt severity in **< 300ms**.
*   **Error Rate:** The backend must reject invalid inputs with clear 4xx errors, keeping unhandled 5xx errors to **< 1%** of total requests.

## 1.5 Risk Assessment & Mitigation Plan

| Risk                                 | Likelihood / Impact | Mitigation Strategy                                                                 |
| :----------------------------------- | :------------------ | :---------------------------------------------------------------------------------- |
| Free-Tier Compute / Memory Limits    | Medium / High       | Use lightweight YOLOv8n; benchmark memory in Week 1; fall back to ONNX if required. |
| Detector Accuracy & Domain Shift     | Medium / Medium     | Cap hyperparameter tuning time; report limitations transparently.                   |
| Integration Bottlenecks              | Medium / High       | Lock API contracts in Week 1; build against mock endpoints immediately.             |
| GPS Drift & False Duplicate Clusters | High / Low          | Treat DBSCAN clusters strictly as suggestions; never auto-delete reports.           |
| Privacy Exposure (Faces/plates)      | Medium / Medium     | Display an in-app privacy notice; manually blur faces/plates in test photos.        |
| Team member unavailability           | Medium / High       | Backup pairings (Section 1.3) and clear interface contracts.                        |
