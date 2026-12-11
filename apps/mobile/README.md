# RoadWatch Mobile — Presentation Guide

This document describes the **implemented citizen-facing Flutter application** and provides source-grounded material for a project presentation. It distinguishes working app behavior from design mockups and broader RoadWatch backend responsibilities.

## 1. Overview

RoadWatch Mobile lets a citizen submit a road-damage report from a phone. The user takes or selects a road photo, reviews the backend's preliminary image-analysis result, adds an optional note, and submits the report with the device's location. The app then shows a confirmation and report ID.

Within RoadWatch, the mobile app is the **citizen input and feedback client**. It does not run the AI model, calculate severity, cluster reports, or connect directly to the database. Those responsibilities belong to the FastAPI backend and its services.

**Presentation takeaway:** A photo and its location become a structured report through a two-step API workflow, while the app keeps the citizen informed and in control.

## 2. Technology stack

| Technology | Use in the mobile app |
| --- | --- |
| Flutter / Dart | Android-oriented mobile UI and application code. The package declares Dart SDK constraint `^3.13.4`; no Flutter SDK version is pinned in the mobile manifest. |
| `material_ui` | UI widgets and Material-style components. |
| `flutter_riverpod` | Dependency injection and state management for language and the active report draft. |
| `go_router` | Screen navigation and guards for privacy acceptance, report review, and confirmation. |
| Dio | Configured HTTP client for JSON requests, multipart photo upload, timeouts, and request errors. |
| `image_picker` | Opens the device camera or gallery; requests a maximum image dimension of 1280 px and image quality 85. |
| `geolocator` | Location permission handling, current coordinates, retries, and device/app settings links. |
| `shared_preferences` | Persists privacy acceptance and language choice on the device. |
| Android manifest | Declares Internet and coarse/fine location permissions. |

Dependency declarations and compile-time app settings are in [`pubspec.yaml`](pubspec.yaml) and [`lib/app/config.dart`](lib/app/config.dart).

## 3. Application structure and architecture

The app separates screens, workflow state, domain data, and service adapters:

```text
apps/mobile/lib/
├── main.dart                         # Flutter startup and SharedPreferences setup
├── providers.dart                    # Riverpod service/repository/language wiring
├── app/
│   ├── app.dart                      # MaterialApp, theme, language direction
│   ├── config.dart                   # Compile-time settings
│   └── router.dart                   # Routes and navigation guards
├── core/
│   ├── errors/                       # App exceptions and user-facing error mapping
│   ├── network/                      # Dio client and API error mapping
│   ├── services/                     # Camera/gallery and location abstractions
│   ├── storage/                      # Local preferences
│   ├── strings/                      # English/Arabic UI copy
│   ├── theme/                        # Color, spacing, sizing, and text tokens
│   └── widgets/                      # Shared UI components
└── features/
    ├── onboarding/privacy_screen.dart
    └── report/
        ├── data/                     # API and mock repository adapters
        ├── domain/                   # Models and repository interface
        └── presentation/             # Home, review, confirmation, draft controller
```

### Main component interaction

```mermaid
flowchart LR
  Citizen --> Screens["Flutter screens"]
  Screens --> Draft["ReportDraftController<br/>Riverpod Notifier"]
  Draft --> Image["ImagePickerService"]
  Draft --> GPS["GeolocatorLocationService"]
  Draft --> Repository["ReportRepository"]
  Repository --> APIRepo["ApiReportRepository"]
  APIRepo --> Dio["Dio"]
  Dio --> API["FastAPI /api/v1"]
  Repository -. "USE_MOCK=true" .-> Mock["MockReportRepository"]
  API --> AI["Backend detection and severity"]
  API --> Persistence["Backend database and image storage"]
```

- `ReportDraftController` owns the current in-memory report draft and coordinates photo selection, analysis, location lookup, submission, and retry state.
- `ReportRepository` defines the analysis and submission operations. `ApiReportRepository` implements them with Dio; `MockReportRepository` supplies a local mock path.
- `providers.dart` selects API and device-location services by default. `USE_MOCK=true` switches both the report repository and location service to mocks.
- `GoRouter` uses `/privacy`, `/`, `/review`, and `/confirmation`. A user must accept the privacy notice before continuing; review requires a selected photo, and confirmation requires a successful submission.
- The app has no mobile-side database layer. The backend owns persistence.

## 4. Screens and main features

| Screen / workflow stage | Implemented behavior | Main source |
| --- | --- | --- |
| Privacy notice (first use) | Explains that photo and location are sent to the municipal authority and that AI results are preliminary. Acceptance is remembered locally. | [`lib/features/onboarding/privacy_screen.dart`](lib/features/onboarding/privacy_screen.dart) |
| Home | Offers **Take photo** and **Choose from gallery**. The header includes the configurable authority name and language control. | [`lib/features/report/presentation/home_screen.dart`](lib/features/report/presentation/home_screen.dart) |
| Review report | Shows the chosen image, analysis progress/result/error, location state, and optional note. Users can retake/select another photo, retry analysis or location, and submit. | [`lib/features/report/presentation/review_screen.dart`](lib/features/report/presentation/review_screen.dart) |
| Confirmation | Shows “Report submitted,” a copyable report ID, category, severity, the AI disclaimer, and **Report another problem**. | [`lib/features/report/presentation/confirmation_screen.dart`](lib/features/report/presentation/confirmation_screen.dart) |

The review screen supports multiple states: analyzing, detected damage, no supported detection, analysis error, location blocked, and submitting. Submission is enabled only when analysis has succeeded and a usable location is available. If no damage is detected, the user can still submit for manual review using **Submit anyway**.

**Not implemented:** account creation/login, citizen report history, offline queue, and browsing or tracking reports after confirmation. The report draft is temporary app state; starting another report resets it.

## 5. UI and user experience

- **Simple, task-focused flow:** the home screen presents two photo actions; the review screen brings image, AI result, location, and note together before the final action.
- **Visible AI limitation:** AI results carry the exact disclaimer: “Preliminary, image-based indicator. Not a professional engineering assessment.”
- **Reviewable detections:** when returned detections include bounding boxes, [`DetectionImage`](lib/core/widgets/detection_image.dart) draws boxes over the photo. The AI result card presents the category, confidence, and severity label.
- **No-detection support:** the app says “No supported road damage detected.” and offers a route to submit the report for manual review.
- **Location is required:** location status and retry/settings actions are shown in the review. The report cannot be submitted without coordinates.
- **Optional notes:** the note field is capped at 500 characters; whitespace is trimmed and a blank note is omitted from the request.
- **English and Arabic:** the language toggle persists the choice. Arabic changes the app text direction to RTL.
- **Visual system:** shared tokens in [`lib/core/theme/app_tokens.dart`](lib/core/theme/app_tokens.dart) define a dark/forest-green and pale-surface palette, spacing, rounded corners, button sizes, and text styles. Reusable widgets include the severity chip, AI disclaimer, location row, photo preview, sticky action bar, and copyable ID chip.

The app supports an Android-oriented demo; the current package does not document a tested iOS release workflow.

## 6. Backend and AI integration

The mobile app uses the public endpoints below. It does **not** call staff endpoints or send the staff API key.

| Request | What the app sends | What the app uses |
| --- | --- | --- |
| `POST /api/v1/analyze` | Multipart image field named `image` | `analysis_id`, detections, primary category/confidence, severity label and score |
| `POST /api/v1/reports` | JSON `analysis_id`, `latitude`, `longitude`, and optional `description` | `report_id`, category, and severity for confirmation |

### AI boundary and presentation

1. The phone uploads the selected image to the backend for analysis.
2. The backend runs damage detection and severity scoring; these calculations are not implemented in the mobile client.
3. The app decodes and displays the returned preliminary result. It can overlay returned bounding boxes on the photo; it does not infer detections from the image itself.
4. The app submits the server-issued `analysis_id` together with location and optional description. It does **not** resubmit predictions.
5. On a no-detection response, the app represents the category as absent and severity as `None`, and still allows report submission.

The backend contract describes temporary analysis/image storage followed by report persistence. PostgreSQL/PostGIS metadata and Supabase image storage are backend concerns; the mobile app sees only the API responses. See the [API contract](../../docs/api/contract.md), [database schema](../../docs/architecture/database-schema.md), and [mobile architecture notes](ARCHITECTURE.md) for cross-component details.

### Error and expired-analysis behavior

The app maps network and known API failures to user-facing messages and offers retry actions. If submission returns `analysis_expired`, the controller analyzes the same photo again and retries submission once. Other submission errors are surfaced to the user rather than automatically retried.

## 7. Data flow: photo to submitted report

1. **Select input:** the user takes a photo or chooses one from the gallery. The image picker requests resizing/compression (1280 px maximum dimension, quality 85).
2. **Start parallel work:** after a photo is selected, the app opens review and starts image analysis and location lookup independently.
3. **Analyze on the server:** `ApiReportRepository.analyze()` sends multipart `image` to `/analyze`; the response is decoded into an `AnalysisResult`.
4. **Review and add context:** the user sees the result, location state, and optional note. `ReportDraftState` holds these inputs in memory.
5. **Submit the reference and context:** the controller sends the analysis ID, latitude, longitude, and trimmed note (if non-empty) to `/reports`. The image and predictions are not included again.
6. **Confirm:** the app decodes the returned report ID/category/severity into `SubmittedReport`, then shows confirmation. The app does not retain returned status, cluster ID, or creation timestamp.

```mermaid
sequenceDiagram
  actor Citizen
  participant App as Mobile app
  participant GPS as Device location
  participant API as FastAPI API
  participant AI as Backend AI
  participant Store as Backend persistence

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
  App-->>Citizen: Review image, result, location, and note
  Citizen->>App: Submit report
  App->>API: POST /api/v1/reports (analysis_id, coordinates, note)
  API->>Store: Persist report and image reference
  API-->>App: report_id and report summary
  App-->>Citizen: Show confirmation
```

## 8. Implementation details and presentation notes

- **Two-step API rather than a single upload-and-submit call:** `/analyze` returns an `analysis_id`; `/reports` reuses it with location and description. This keeps inference and report submission separate and avoids trusting client-generated predictions.
- **Parallel analysis and location lookup:** image analysis and GPS lookup begin after photo selection, so one does not have to wait for the other before the review screen appears.
- **Location and permission states are explicit:** the service distinguishes disabled location services, denied/permanently denied permission, unavailable location, and success. Device settings can be opened when necessary.
- **Draft scope is intentionally local and temporary:** only privacy acceptance and language choice are persisted by the app. A draft or past report is not an offline record.
- **Compile-time configuration:** `API_BASE_URL`, `API_VERSION_PATH`, `USE_MOCK`, and `AUTHORITY_NAME` are read with Dart environment defines in [`lib/app/config.dart`](lib/app/config.dart). The current default API origin is a hosted tunnel and may not be a stable presentation endpoint; verify it or provide a reachable API URL before a live demo. Dio timeouts are 35 seconds to connect, 35 seconds to send, and 65 seconds to receive.
- **Mock path:** `USE_MOCK=true` uses mocked analysis/submission and mock location. The repository source defines other scenarios, but the app's compile-time configuration currently selects the mock repository's default success scenario; do not assume there is a presentation control for switching mock error cases.
- **Known visual asset gap:** `pubspec.yaml` refers to Plus Jakarta Sans and Inter font assets, but the referenced font files are absent from this workspace. Verify the app's actual font rendering before presenting the typography as a confirmed custom font setup.
- **Verification boundary:** mobile source demonstrates the API client and UI behavior, not availability of a live API or external database/storage services. Check the target service before the presentation.

## 9. Screenshots and visual references

No captured PNG/JPEG screenshots of the running mobile application are present in the mobile project. The Android launcher icons are not application-screen screenshots.

The project does include **HTML design mockups**, which are useful as visual references but should not be presented as captures of the running Flutter app:

- [`lib/UI_Mockups/Screen 1 Privacy (first launch).html`](lib/UI_Mockups/Screen%201%20Privacy%20(first%20launch).html)
- [`lib/UI_Mockups/Screen 2 Home.html`](lib/UI_Mockups/Screen%202%20Home.html)
- [`lib/UI_Mockups/Screen 3 Review - State A, analyzing.html`](lib/UI_Mockups/Screen%203%20Review%20-%20State%20A,%20analyzing.html)
- [`lib/UI_Mockups/Screen 3 Review - State B, detected.html`](lib/UI_Mockups/Screen%203%20Review%20-%20State%20B,%20detected.html)
- [`lib/UI_Mockups/Screen 3 Review - State C, no detection.html`](lib/UI_Mockups/Screen%203%20Review%20-%20State%20C,%20no%20detection.html)
- [`lib/UI_Mockups/Screen 3 Review - State D, analysis error.html`](lib/UI_Mockups/Screen%203%20Review%20-%20State%20D,%20analysis%20error.html)
- [`lib/UI_Mockups/Screen 3 Review - State E, location blocked.html`](lib/UI_Mockups/Screen%203%20Review%20-%20State%20E,%20location%20blocked.html)
- [`lib/UI_Mockups/Screen 3 Review - State F, submitting.html`](lib/UI_Mockups/Screen%203%20Review%20-%20State%20F,%20submitting.html)
- [`lib/UI_Mockups/Screen 4 Confirmation.html`](lib/UI_Mockups/Screen%204%20Confirmation.html)
- [`lib/UI_Mockups/Design.md`](lib/UI_Mockups/Design.md) and [`lib/UI_Mockups/Screen_prompt.md`](lib/UI_Mockups/Screen_prompt.md) provide design context.

For slides showing what was actually implemented, capture the running Flutter app. Label the HTML files as mockups if you use them.

## 10. Suggested live demo workflow

1. **Prepare:** run on an Android emulator or device with camera/gallery access and location enabled. Confirm the API URL is reachable, or deliberately enable `USE_MOCK=true`.
2. **First launch:** show the privacy notice, continue, and optionally demonstrate the English/Arabic toggle.
3. **Choose a road photo:** use the camera or gallery and explain that analysis and GPS lookup start in parallel.
4. **Review:** point out the detected category/confidence/severity, any bounding boxes, the preliminary disclaimer, location status, and optional note.
5. **Submit:** show that the submit action depends on both completed analysis and available location. If using a no-detection path, explain that the user can still submit for manual review.
6. **Confirm:** show the report ID and category/severity summary. Use **Report another problem** to return to a clean home flow.

**Optional resilience branch:** demonstrate the location retry/settings prompt if location access is blocked. Do not rely on a simulated no-detection or error state unless a corresponding scenario has been configured in the app.

## 11. Slide-ready highlights and known gaps

### Best points to include on slides

- Citizen-facing Flutter app provides the photo-to-report mobile workflow.
- Backend owns AI inference, severity, clustering, and persistence; mobile handles input, presentation, and API orchestration.
- A two-step API flow separates image analysis from report submission using `analysis_id`.
- GPS is required, notes are optional, and no-detection reports remain possible for human review.
- English/Arabic UI, RTL support, privacy notice, and clear preliminary-AI wording are implemented.

### Do not imply

- There is a mobile “My Reports” page, login, offline queue, or report-status tracking; these are not implemented.
- The mobile app runs the AI model or calculates severity; it only displays server results.
- The HTML mockups are screenshots of the Flutter app.
- A live backend/database/storage deployment is guaranteed to be available; verify the demo environment.

The mobile package currently contains no `*_test.dart` files. For project-wide API fields, severity wording, and status vocabulary, use the shared [API contract](../../docs/api/contract.md) and [vocabulary](../../docs/architecture/vocabulary.md).
