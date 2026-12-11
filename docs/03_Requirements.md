# 3. Requirements Gathering

This document defines the stakeholders, user stories, use cases, and the functional and non-functional requirements for the RoadWatch MVP.

## 3.1 Stakeholder Analysis

| Stakeholder         | Role             | Primary Goal                                                                    |
| :------------------ | :--------------- | :------------------------------------------------------------------------------ |
| **Citizen**         | Mobile App User  | Quickly report road damage with photo and GPS, receiving immediate AI feedback. |
| **Municipal Staff** | Dashboard User   | Triage incoming reports, identify duplicates, and update repair statuses.       |
| **System Admin**    | DevOps / Backend | Ensure the API is running, models are loaded, and database is connected.        |

## 3.2 User Stories

### 3.2.1 Citizen (Flutter App)
*   **US-01:** As a citizen, I want to take a photo of a pothole so that I can provide visual evidence of the issue.
*   **US-02:** As a citizen, I want the app to automatically attach my GPS coordinates so the city knows exactly where the damage is.
*   **US-03:** As a citizen, I want to see the AI's predicted category and severity before submitting, so I know my report was understood.
*   **US-04:** As a citizen, I want a clear disclaimer that the AI result is preliminary, so I don't mistake it for an official engineering assessment.
*   **US-05:** As a citizen, I want to receive a confirmation ID after submitting, so I have proof my report was received.

### 3.2.2 Municipal Staff (React Dashboard)
*   **US-06:** As a staff member, I want to log in with a secure API key so that citizens cannot see or modify reports.
*   **US-07:** As a staff member, I want to see a list of reports sorted by severity (High → Medium → Low), so I can prioritize the most dangerous road damage first.
*   **US-08:** As a staff member, I want to filter reports by status or category, so I can group my work.
*   **US-09:** As a staff member, I want to see if multiple reports share the same GPS cluster (potential duplicates), so I don't waste time dispatching crews to the same spot twice.
*   **US-10:** As a staff member, I want to change a report's status from "Submitted" to "Under Review" to "Resolved", so we can track the repair lifecycle.

## 3.3 Use Cases

### UC-01: Citizen Submits a Road Damage Report
*   **Actor:** Citizen
*   **Preconditions:** App is installed, internet is available, GPS is enabled.
*   **Main Flow:**
    1. Citizen opens the app and taps "Capture".
    2. Citizen takes a photo of the damage.
    3. App sends the image to `POST /api/v1/analyze`.
    4. Backend runs YOLO (detection) and ConvNeXt (severity).
    5. App displays the bounding boxes, category, confidence, and severity.
    6. Citizen taps "Submit".
    7. App sends the `analysis_id` and GPS coordinates to `POST /api/v1/reports`.
    8. Backend saves the image to Supabase Storage and inserts the report into the database.
    9. Backend returns a `report_id`; App shows a success screen.

### UC-02: Staff Reviews and Updates a Report
*   **Actor:** Municipal Staff
*   **Preconditions:** Dashboard is open, staff has entered the correct `X-API-Key`.
*   **Main Flow:**
    1. Staff opens the "All Reports" page.
    2. Dashboard sends `GET /api/v1/reports?sort=severity` to the backend.
    3. Backend returns the list; dashboard renders the table.
    4. Staff clicks on a "High" severity report.
    5. Staff views the photo, location, and any `cluster_mates` (potential duplicates).
    6. Staff clicks "Mark as Under Review".
    7. Dashboard sends `PATCH /api/v1/reports/{id}/status` with `{"status": "Under Review"}`.
    8. Backend validates the transition, updates the DB, and returns 200 OK.

## 3.4 Functional Requirements

### 3.4.1 Citizen Mobile Application (Flutter)
| ID   | Requirement Description                                                                                                                                   | Priority |
| :--- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- | :------- |
| M-1  | Capture a new road photograph using the device camera.                                                                                                    | MVP      |
| M-2  | Select an existing road photograph from the device gallery.                                                                                               | MVP      |
| M-3  | Request runtime location permissions, handle denial/disabled GPS gracefully, and attach latitude/longitude coordinates.                                   | MVP      |
| M-4  | Transmit the image to the backend and display predicted damage category(ies), confidence score, and preliminary severity.                                 | MVP      |
| M-5  | Provide an optional text input field for citizen notes/descriptions.                                                                                      | MVP      |
| M-6  | Submit the complete report and display a clear confirmation screen with the generated Report ID.                                                          | MVP      |
| M-7  | Handle edge cases gracefully without crashing: network timeouts, corrupt images, and zero-detection responses (offering retake or submit-anyway options). | MVP      |
| M-8  | Display a prominent disclaimer stating that AI detections and severity ratings are preliminary estimates.                                                 | MVP      |

### 3.4.2 Web Administrative Dashboard
| ID   | Requirement Description                                                                                                                                 | Priority |
| :--- | :------------------------------------------------------------------------------------------------------------------------------------------------------ | :------- |
| D-1  | Fetch and render the list of submitted reports from the FastAPI backend.                                                                                | MVP      |
| D-2  | Sort reports by default in descending order of severity (High → Medium → Low → None), breaking ties by newest submission timestamp.                     | MVP      |
| D-3  | Display full report details: photo, primary damage category, severity label/score, GPS coordinates, citizen description, timestamp, and current status. | MVP      |
| D-4  | Filter the report list by damage category and workflow status.                                                                                          | MVP      |
| D-5  | Update report lifecycle status across three states: Submitted, Under Review, and Resolved.                                                              | MVP      |
| D-6  | Visually group or badge reports sharing a DBSCAN cluster_id as potential duplicates while keeping all individual reports accessible.                    | MVP      |
| D-7  | Render an interactive Leaflet + OpenStreetMap view showing color-coded report pins and cluster boundaries.                                              | Optional |

## 3.5 Non-Functional Requirements

| Category                    | Requirement & Verification Criteria                                                                                                                                                                       |
| :-------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Reliability & Atomicity** | Report submission must be transactional—either the image is uploaded to object storage and the database row is committed, or the request fails cleanly with an HTTP error and leaves no orphaned records. |
| **Performance**             | YOLOv8n and ConvNeXt weights must load once into memory at FastAPI startup rather than per request.                                                                                                       |
| **Usability**               | Citizen submission must require minimal steps (Capture → Review AI Result → Submit); the staff dashboard must be immediately intuitive without formal training.                                           |
| **Security**                | Enforce strict server-side validation on MIME types, maximum file size, coordinate bounds, and string lengths. Protect all dashboard read/write endpoints via staff authentication over HTTPS.            |
| **Privacy**                 | Display an in-app privacy notice; blur faces and license plates in all locally collected photographs used in documentation.                                                                               |
| **Maintainability**         | Maintain a versioned `/api/v1` OpenAPI specification, pinned `requirements.txt`, and logged training configurations.                                                                                      |
| **Responsible AI**          | Human staff retain sole authority over repair dispatch and duplicate confirmation; AI outputs are always labeled preliminary.                                                                             |