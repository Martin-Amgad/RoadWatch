# 4. System Analysis & Design

This document outlines the problem statement, system architecture, data flow, database schema, and behavioral diagrams for the RoadWatch MVP.

## 4.1 Problem Statement & Objectives

**Problem:** Municipal road maintenance is frequently reactive, slow, and hindered by unstructured citizen reporting channels. Authorities struggle to classify structural damage, triage urgency, link duplicate reports, and track the repair lifecycle. 

**Objective:** RoadWatch solves this by providing a three-tier system where citizens capture geotagged photos, a FastAPI backend runs AI inference (YOLO + ConvNeXt) and DBSCAN clustering, and municipal staff use a dashboard to manage the workflow.

## 4.2 High-Level System Architecture

RoadWatch follows a three-tier client-server architecture where the FastAPI backend acts as the single authoritative orchestrator. Neither the mobile app nor the web dashboard communicates directly with the database or executes ML logic.

```text
┌──────────────┐         ┌──────────────────────────────────────────┐
│ Flutter      │──HTTPS─▶│ FastAPI Backend                          │
│ App          │         │ • request validation                     │
└──────────────┘         │ • YOLOv8n inference                      │
                         │ • ConvNeXt severity scoring              │
┌──────────────┐         │ • DBSCAN clustering                      │
│ Web Dashboard│──HTTPS─▶│ • staff auth, status updates             │
└──────────────┘         └───────────┬───────────────┬──────────────┘
                                     │               │
                         ┌───────────▼──────┐  ┌─────▼────────────┐
                         │ PostgreSQL +     │  │ Object storage   │
                         │ PostGIS          │  │ (report photos)  │
                         └──────────────────┘  └──────────────────┘
```

## 4.3 Database Design & Schema

The database uses PostgreSQL with the PostGIS extension for spatial queries. 

### `reports` Table
| Column            | Type                   | Notes                                            |
| :---------------- | :--------------------- | :----------------------------------------------- |
| `id`              | UUID (PK)              | Report identifier                                |
| `created_at`      | timestamptz            | Submission time                                  |
| `updated_at`      | timestamptz            | Last status change                               |
| `image_path`      | text                   | Reference to Supabase Storage                    |
| `location`        | geography(Point, 4326) | PostGIS point for spatial clustering             |
| `description`     | text, nullable         | Optional citizen text                            |
| `damage_category` | text                   | Primary detected class                           |
| `confidence`      | float                  | Confidence of the primary detection              |
| `detections`      | jsonb                  | Full list of detected objects and bounding boxes |
| `severity_label`  | text                   | Low / Medium / High / None                       |
| `severity_score`  | float                  | Used for sorting                                 |
| `status`          | text                   | Submitted / Under Review / Resolved              |
| `cluster_id`      | integer, nullable      | DBSCAN label (null = unclustered)                |

**Indexes:** Spatial index on `location`; B-tree indexes on `severity_score`, `status`, and `damage_category`.

## 4.4 Data Flow & System Behavior

### 4.4.1 Sequence Diagram: Report Submission
This diagram shows the exact flow of data between the Flutter app, the FastAPI backend, the ML models, and the Database/Storage.

```mermaid
sequenceDiagram
    autonumber
    actor Citizen
    participant App as Flutter App
    participant API as FastAPI Backend
    participant YOLO as YOLOv8n Detector
    participant ConvNeXt as ConvNeXt Severity
    participant DB as Supabase (Postgres)
    participant Storage as Supabase (Storage)

    Citizen->>App: Takes photo & gets GPS
    App->>API: POST /api/v1/analyze (Image)
    API->>API: Validate image size & format
    API->>YOLO: detect(image_bytes)
    YOLO-->>API: Returns bounding boxes & classes
    API->>ConvNeXt: severity(image, detections)
    ConvNeXt-->>API: Returns severity label & score
    API->>Storage: Upload image to pending/
    API-->>App: Returns analysis_id, boxes, severity
    App->>Citizen: Displays preview with boxes
    
    Citizen->>App: Clicks "Submit Report"
    App->>API: POST /api/v1/reports (analysis_id, lat, lon)
    API->>Storage: Move image pending/ to reports/
    API->>DB: INSERT INTO reports
    API->>DB: DELETE FROM analyses
    API->>API: Recompute DBSCAN clusters
    API-->>App: Returns report_id & status
    App->>Citizen: Shows Success Screen
```

### 4.4.2 State Diagram: Report Lifecycle
This diagram shows the strict forward-only transition of a report's status. If staff try to go backward, the API rejects the request with a `409 Conflict` error.

```mermaid
stateDiagram-v2
    [*] --> Submitted: Citizen submits report
    Submitted --> UnderReview: Staff clicks "Start Review"
    UnderReview --> Resolved: Staff clicks "Mark Resolved"
    Resolved --> [*]: Final state
    
    note right of Submitted
        API validates the state transition.
        Backward transitions are rejected.
    end note
```

## 4.5 UI/UX Design
*(Wireframes and Mockups are stored in the `docs/ui_ux/` directory. This includes screenshots of the Flutter mobile app and the React dashboard).*

*   **Design Principles:** 
    *   Clean, high-contrast interface for outdoor visibility.
    *   Prominent "Preliminary AI" disclaimers on all AI outputs.
    *   Severity color-coding (Red = High, Yellow = Medium, Green = Low).
