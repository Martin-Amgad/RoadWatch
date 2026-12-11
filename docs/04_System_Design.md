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

### 4.2.1 Mobile App Component Architecture
The Flutter app separates screens, workflow state, domain data, and service adapters using Riverpod and GoRouter:
*   **Draft Controller:** Owns the in-memory report draft, coordinates parallel photo analysis and GPS lookup.
*   **Repositories:** `ApiReportRepository` uses Dio to communicate with the backend. `MockReportRepository` allows local UI testing via a `USE_MOCK` environment flag.
*   **Local Storage:** Uses `shared_preferences` to remember privacy acceptance and language choice (English/Arabic RTL). 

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
This diagram shows the exact flow of data, including parallel analysis and GPS lookup on the mobile client.

```mermaid
sequenceDiagram
    autonumber
    actor Citizen
    participant App as Mobile app
    participant GPS as Device Location
    participant API as FastAPI Backend
    participant AI as Backend AI (YOLO/ConvNeXt)
    participant Store as Backend Persistence

    Citizen->>App: Take photo or choose from gallery
    par Analyze selected photo
        App->>API: POST /api/v1/analyze (multipart image)
        API->>AI: Detect damage and score severity
        API->>Store: Store pending analysis and image
        API-->>App: analysis_id and preliminary result
    and Locate device
        App->>GPS: Request permission and coordinates
        GPS-->>App: Coordinates or location state
    end
    App-->>Citizen: Review image, result, location, note
    Citizen->>App: Submit report
    App->>API: POST /api/v1/reports (analysis_id, coordinates, note)
    API->>Store: Persist report and move image reference
    API-->>App: report_id and report summary
    App-->>Citizen: Show confirmation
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

### 4.4.3 Mobile Error Handling Flow
*   **No Detection:** The app displays "No supported road damage detected" but allows the user to "Submit anyway" for manual review.
*   **Expired Analysis:** If submission returns `analysis_expired`, the controller automatically re-analyzes the same photo and retries submission once.
*   **Location Denied:** The app blocks submission, shows a retry button, and offers a link to device settings.

## 4.5 UI/UX Design
*(Wireframes and Mockups are stored in the `docs/ui_ux/` directory and `apps/mobile/lib/UI_Mockups/`).*

*   **Design Principles:** 
    *   Simple, task-focused flow (Take photo → Review → Submit).
    *   Prominent "Preliminary AI" disclaimers on all AI outputs.
    *   Severity color-coding (Red = High, Yellow = Medium, Green = Low).
    *   Full English/Arabic localization with RTL support.
