# RoadWatch Mobile Architecture

## 1. Overview

RoadWatch Mobile is a Flutter application for citizens to submit road-damage reports. It captures a photo, asks the RoadWatch API to analyze it, gets the device's location, shows the preliminary AI result, and submits a report using the server-issued analysis ID.

The mobile app now has a real HTTP repository, `ApiReportRepository`, and a configurable mock repository. The default configuration still uses the mock (`USE_MOCK=true`), currently with a scenario that exercises the expired-analysis recovery path. With `USE_MOCK=false`, the app uses the API repository. The backend routes, API schemas, database migrations, and cleanup script are also present in the repository. The API's PostgreSQL and Supabase adapters are implemented, but the backend README says these production adapters have not been verified against live services.

The intended ownership boundary is:

- The **mobile app** gathers citizen input, keeps the current draft in memory, and presents backend results.
- The **FastAPI backend** validates requests, runs detection/severity, coordinates image storage and database writes, and manages clustering.
- **PostgreSQL/PostGIS** stores report and temporary analysis metadata. **Supabase Storage** holds image files.
- The **dashboard** consumes staff-only report endpoints. It is not part of the citizen mobile flow.

Status labels used below:

| Label                                      | Meaning                                                           |
| ------------------------------------------ | ----------------------------------------------------------------- |
| **Implemented**                            | Present in source and connected to its local caller.              |
| **Mocked**                                 | Deliberately simulated; does not call the real service.           |
| **Implemented, live verification pending** | Code exists, but external service behavior has not been verified. |
| **Incomplete / gap**                       | Some code exists, but behavior or integration remains incomplete. |
| **Planned / inferred**                     | Project-level expectation not demonstrated by current source.     |

Primary shared references are the [API contract](../../docs/api/contract.md), [generated OpenAPI document](../../docs/api/openapi.json), [database schema](../../docs/architecture/database-schema.md), [shared vocabulary](../../docs/architecture/vocabulary.md), and [API service README](../../services/api/README.md).

## 2. Technology Stack

| Technology                           | Responsibility                                                                                    |
| ------------------------------------ | ------------------------------------------------------------------------------------------------- |
| Flutter / Dart                       | Mobile UI and application code. Android is the configured/demo platform.                          |
| `material_ui`                        | Material-style UI components.                                                                     |
| `flutter_riverpod`                   | Dependency injection and report draft state management.                                           |
| `go_router`                          | App navigation and route guards.                                                                  |
| Dio                                  | HTTP requests to the versioned API, multipart upload, JSON requests and error handling.           |
| `image_picker`                       | Camera/gallery image selection and client-side resize/compression.                                |
| `geolocator`                         | Device location permissions, current location, and settings links.                                |
| `shared_preferences`                 | Persists whether the privacy notice was accepted.                                                 |
| FastAPI / Pydantic                   | Backend routes, request validation, and response schemas.                                         |
| PostgreSQL / PostGIS                 | Durable report and analysis metadata, coordinates, and spatial indexing.                          |
| Supabase Storage                     | Private object storage for pending and submitted photos.                                          |
| YOLO / severity / clustering modules | Backend-owned detection, severity scoring, and geographic clustering, bound through API adapters. |

The mobile package manifest is [pubspec.yaml](pubspec.yaml), with a Dart SDK constraint of `^3.13.4`. It declares `PlusJakartaSans` and `Inter` font files under `assets/fonts`; no `assets` directory was found during this inspection, so verify those assets are available in a clean checkout/build.

## 3. Project Structure

Relevant source files and their responsibilities:

```text
apps/mobile/
├── lib/
│   ├── main.dart                         # Entry point and SharedPreferences setup
│   ├── providers.dart                    # API/mock repository and device service wiring
│   ├── core/
│   │   ├── errors/                       # AppException types and UI messages
│   │   ├── network/                      # Dio construction and API error mapping
│   │   ├── services/                     # Camera/gallery and location abstractions
│   │   ├── theme/
│   │   │   └── app_tokens.dart           # Design tokens (AppColors/AppSpacing/etc.)
│   │   ├── storage/                      # Privacy acceptance preference
│   │   ├── strings/                      # Fixed copy and description length constant
│   │   └── widgets/                      # Shared presentation widgets
│   │       #   app_header, language_toggle, primary_button, secondary_button,
│   │       #   severity_chip, ai_disclaimer, photo_preview, location_row,
│   │       #   ai_result_card, inline_error_banner, sticky_action_bar,
│   │       #   copyable_id_chip
│   └── features/
│       ├── onboarding/privacy_screen.dart
│       └── report/
│           ├── data/
│           │   ├── api_report_repository.dart
│           │   └── mock_report_repository.dart
│           ├── domain/
│           │   ├── report_models.dart
│           │   └── report_repository.dart
│           └── presentation/
│               ├── home_screen.dart
│               ├── review_screen.dart
│               ├── confirmation_screen.dart
│               └── report_draft_controller.dart
└── android/                              # Native Android host and permissions

services/api/app/
├── routes/                               # Health, analyze, and report HTTP endpoints
├── services/                             # Analysis, report, status and cluster workflow
├── adapters/                             # ML, PostgreSQL, and Supabase Storage adapters
├── schemas.py, errors.py                 # API input/output types and error mapping
└── wiring.py                             # Production dependency composition

infra/db/migrations/                      # PostgreSQL/PostGIS schema and indexes
scripts/                                  # Migration, storage and pending cleanup utilities
```

Mobile navigation, UI and state are under `apps/mobile/lib`; the mobile code does not access the database directly. Backend source is under `services/api/app`; SQL migrations are under `infra/db/migrations`.

## 4. Architecture and Internal Communication

The app has four practical layers:

1. **Presentation:** `HomeScreen`, `ReviewScreen`, `ConfirmationScreen`, and `PrivacyScreen` render UI and call controller methods.
2. **Draft state / workflow:** `ReportDraftController` owns the temporary report and coordinates photo selection, location, analysis, submission, and errors.
3. **Domain:** `ReportRepository` abstracts `analyze(File)` and `submit(ReportSubmission)`; domain models represent decoded API results and report submission data.
4. **Adapters:** `ApiReportRepository` uses Dio; `MockReportRepository` simulates responses; `ImagePickerService` and `GeolocatorLocationService` wrap device plugins.

```mermaid
flowchart TD
  UI["Flutter screens"] --> Router["GoRouter"]
  UI --> Draft["ReportDraftController<br/>Riverpod Notifier"]
  Draft --> Repo["ReportRepository"]
  Repo --> APIRepo["ApiReportRepository"]
  APIRepo --> Dio["Dio client"]
  Dio --> API["FastAPI /api/v1"]
  Repo --> Mock["MockReportRepository<br/>selected by USE_MOCK"]
  Draft --> Image["ImagePickerService"]
  Draft --> GPS["GeolocatorLocationService"]
  Router --> Prefs["SharedPreferences<br/>privacyAccepted"]
```

**State management:** `reportDraftProvider` is a `NotifierProvider`. `ReportDraftState` stores the selected image, location state, analysis/submission `AsyncValue`s, notes, and picker status. This draft is in process memory; only privacy acceptance is persisted locally.

**Navigation:** `GoRouter` uses `/privacy`, `/`, `/review`, and `/confirmation`. It redirects first-launch users to privacy until `privacy_accepted` is true, prevents review without a selected image, and prevents confirmation without a successful submission result.

**HTTP setup:** `dioProvider` builds one Dio instance through `createDio()`. The client uses `AppConfig.apiUrl`, JSON `Accept`, configured connection/send/receive timeouts, and a debug-only interceptor that does not log request or response bodies.

## 5. Application Startup and User Workflows

### Startup

1. `main()` in [lib/main.dart](lib/main.dart) initializes Flutter bindings and obtains `SharedPreferences`.
2. It overrides `sharedPreferencesProvider` inside `ProviderScope`.
3. `RoadWatchApp` creates the themed `MaterialApp.router`.
4. `routerProvider` checks the privacy preference and redirects to the notice if it has not been accepted.
5. `providers.dart` chooses a report repository based on the compile-time `USE_MOCK` flag.

### Citizen reporting workflow

1. **Home:** `HomeScreen` offers camera and gallery choices and explains the citizen reporting process.
2. **Pick photo:** `ImagePickerService` requests a maximum dimension of 1280 pixels and image quality 85. The selected file remains local to the app.
3. **Start analysis and GPS lookup:** `ReportDraftController.pickPhoto()` resets most of the draft while keeping notes and last location, then starts analysis and location lookup in parallel. The screen navigates to review as soon as the photo is selected.
4. **Analyze:** `ApiReportRepository.analyze()` uploads multipart field `image` to `/analyze`. The app decodes `analysis_id`, detections, severity label, and score.
5. **Review:** `ReviewScreen` displays the image, detections/confidence, severity, location state, and optional notes. The notes field is capped at 500 characters. A no-detection response allows retaking or submitting anyway.
6. **Submit:** the controller submits the analysis ID, coordinates, and trimmed optional notes. `ApiReportRepository` maps `notes` to the contract field `description`. The API returns a report ID and result.
7. **Expired analysis recovery:** if submission receives `analysis_not_found` or `analysis_expired`, the controller analyzes the same photo again and automatically retries submission once. A second expiry is surfaced as an error rather than retried indefinitely.
8. **Confirmation:** on success, the app displays the returned report ID and severity. “Report another problem” resets the in-memory draft.

```mermaid
sequenceDiagram
  actor Citizen
  participant App as Flutter app
  participant GPS as Device location
  participant API as FastAPI API
  participant DB as PostgreSQL/PostGIS
  participant Store as Supabase Storage
  participant ML as Detection and severity

  Citizen->>App: Choose/take a photo
  par Analyze photo
    App->>API: POST /api/v1/analyze (multipart image)
    API->>ML: Detect and score image
    API->>Store: Upload pending/<analysis_id>.<ext>
    API->>DB: Save analysis metadata
    API-->>App: analysis_id, detections, severity
  and Get location
    App->>GPS: Request permission and current coordinates
    GPS-->>App: latitude, longitude or explicit failure state
  end
  App-->>Citizen: Show result and request description
  Citizen->>App: Submit
  App->>API: POST /api/v1/reports (analysis_id, coordinates, description)
  API->>Store: Move pending image to reports/<report_id>.<ext>
  API->>DB: Insert report and consume analysis
  API-->>App: 201 report_id and report summary
  App-->>Citizen: Confirmation
```

### Feature implementation status

| Feature                                            | Status                                                                                                                                                                       |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Privacy notice and remembered acceptance           | **Implemented** using one SharedPreferences boolean.                                                                                                                         |
| Camera/gallery and resize request                  | **Implemented** through `image_picker`. File type and actual size are validated by the backend, not guaranteed by the client.                                                |
| Device GPS, permission states and settings actions | **Implemented** through `geolocator`; location is required to submit.                                                                                                        |
| Real API analysis and report submission            | **Implemented in client source** through Dio and `ApiReportRepository`; default runtime is still mock unless `USE_MOCK=false`.                                               |
| Mock API scenarios                                 | **Implemented** for success, no detections, timeout, no connection, bad image, server error and one-time expired analysis. Provider currently chooses `analysisExpiredOnce`. |
| Local report history/offline queue                 | **Not implemented.** The current report draft is ephemeral.                                                                                                                  |
| Citizen login / “my reports”                       | **Not implemented and not in the MVP scope.**                                                                                                                                |
| Mobile-specific end-to-end/widget tests            | **Incomplete.** `test/widget_test.dart` remains the starter counter test. Backend tests exist separately.                                                                    |

## 6. Data Models and Data Flow

### Mobile domain models

Defined in [report_models.dart](lib/features/report/domain/report_models.dart):

| Model              | Contents and role                                                                                                                        |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `Severity`         | Enum `none`, `low`, `medium`, `high`; `fromApi` accepts case-insensitive API labels.                                                     |
| `Detection`        | `classId` from API `class_name`, `confidence`, optional `bbox`; `category` converts snake_case to a basic title-case display string.     |
| `AnalysisResult`   | `analysisId`, detection list, severity, optional `severityScore`; derives `hasDetections`.                                               |
| `ReportSubmission` | `analysisId`, latitude, longitude, optional `notes`. It no longer carries the image because the image was uploaded in the analysis step. |
| `SubmittedReport`  | `reportId` and optional severity decoded from the response.                                                                              |

`ReportDraftState` also includes the local `File`, `LocationResult`, analysis/submission async state, current notes, and picker-failure state. `Coordinates` is a pair of decimal-degree latitude and longitude values. The location abstraction enumerates found, services-disabled, permission-denied, permanently-blocked, and unavailable states.

### API-to-mobile field mapping

| API field                                | Mobile representation                                                                                              |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `analysis_id`                            | `AnalysisResult.analysisId`, then `ReportSubmission.analysisId`                                                    |
| `class_name`                             | `Detection.classId`                                                                                                |
| `confidence`                             | `Detection.confidence`                                                                                             |
| `bbox`                                   | Optional `Detection.bbox` as numeric list                                                                          |
| `severity_label`                         | `Severity` enum                                                                                                    |
| `severity_score`                         | Optional `AnalysisResult.severityScore`; not shown in the current screen                                           |
| `description`                            | `ReportSubmission.notes` (trimmed, blank becomes `null`)                                                           |
| `report_id`                              | `SubmittedReport.reportId`                                                                                         |
| `damage_category`, analysis `confidence` | Present in API response but currently not retained by `AnalysisResult`; current UI displays each detection instead |
| `status`, `cluster_id`, `created_at`     | Returned by report create but not currently retained or displayed by the mobile model                              |

Parsing is performed in model `fromJson` factories. Unknown severity labels throw `FormatException`; the API repository translates JSON `FormatException` and `TypeError` into `InvalidResponseException`. The client does not calculate detection, severity, or cluster values.

```mermaid
flowchart LR
  File["Picked File"] -->|"multipart image"| Analyze["POST /analyze"]
  Analyze -->|"JSON: analysis_id, detections, severity"| DecodeA["AnalysisResult.fromJson"]
  DecodeA --> Draft["Riverpod report draft"]
  GPS["LocationResult"] --> Draft
  Notes["Optional notes"] --> Draft
  Draft -->|"analysis_id, coordinates, description"| Submit["POST /reports"]
  Submit -->|"JSON: report_id and summary"| DecodeR["SubmittedReport.fromJson"]
  DecodeR --> Confirm["Confirmation screen"]
```

### Validation and persistence

- The app requests resizing/compression (1280 px maximum dimension, quality 85), but the API independently checks file content, accepts JPEG/PNG only, and enforces 10 MiB maximum size.
- Notes are limited in the review field to 500 characters. Submission trims whitespace and sends blank values as `null`.
- The API validates latitude in `[-90, 90]` and longitude in `[-180, 180]`; report JSON uses named coordinates.
- Only `privacy_accepted` is persisted locally. Selected image path, analysis ID/result, location, and notes are in-memory draft state. The server persists report data and image storage references.

## 7. Backend Integration Expectations

### Implemented API endpoints used by mobile

All mobile endpoints are under `/api/v1`, with `API_VERSION_PATH` configurable in the app.

| Endpoint               | Authentication                         | Mobile request and response                                                                                                                                                                                 |
| ---------------------- | -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /api/v1/analyze` | Public                                 | Multipart form field `image`; response includes `analysis_id`, nullable `damage_category`, primary `confidence`, `detections` (`class_name`, `confidence`, `bbox`), `severity_label`, and `severity_score`. |
| `POST /api/v1/reports` | Public                                 | JSON `{analysis_id, latitude, longitude, description}`; returns `201` with `report_id`, `created_at`, damage summary, severity label/score, status, and nullable `cluster_id`.                              |
| `GET /api/v1/health`   | Public, not currently called by mobile | Returns `status` and `model_version`. Useful for deployment checks.                                                                                                                                         |

Staff-only routes (`GET /reports`, `GET /reports/{report_id}`, `PATCH /reports/{report_id}/status`) are for the dashboard. The mobile app must not contain the staff `X-API-Key`.

### Backend request path and ownership

- `routes/analyze.py` reads and validates the upload, then calls `AnalysisService`.
- `AnalysisService` calls the detector and severity scorer, chooses a primary detection, writes the pending image to storage, and saves an analysis row.
- `routes/reports.py` validates report JSON and calls `ReportService`.
- `ReportService` loads a usable analysis, moves its image to the reports prefix, creates the report while consuming the analysis row, and then attempts clustering.
- `adapters/postgres.py` persists metadata and constructs PostGIS points in `(longitude, latitude)` order.
- `adapters/storage.py` integrates with Supabase Storage. Staff image URLs are signed for one hour.
- ML adapters call `ml.damage_detection.detect`, `ml.severity.severity`, and `ml.clustering.cluster`; the model is warmed at API startup.

The API error body is `{ "error": { "code": "...", "message": "..." } }`. The mobile error mapper recognizes image validation, coordinate, description length, analysis-not-found/expired, and general invalid/internal request codes. Timeouts and connection failures are mapped separately. Other codes fall back to `ServerException`.

### Contract alignment and known gaps

- The current mobile request field `image` and JSON fields `analysis_id`, `latitude`, `longitude`, and `description` match the API contract.
- `ApiReportRepository` comments still mark `image`, `class_name`, `analysis_id`, and `report_id` as assumptions, but those names are specified in the current API contract and OpenAPI schema.
- The mobile data model currently drops API primary `damage_category` and primary detection `confidence` from analysis, and drops `status`, `cluster_id`, and `created_at` from the create-report response. These are not needed for current UI behavior but may be worth retaining if future mobile screens need them.
- `FixedStrings` and `kMaxDescriptionLength` are declared in `core/strings/fixed_strings.dart`; source search did not find their use in screens. The review UI has its own 500-character limit, but the fixed shared no-detection, retry, location, and disclaimer strings are not wired into the visible widgets.
- `ReviewScreen` currently displays its own “No road damage detected” and retry text rather than the fixed shared copy. The user can submit anyway because the submit action remains available after successful zero-detection analysis.
- The Dio mapper supports contract error codes used in the public submission flow, but does not have dedicated mobile cases for all staff-only codes. This does not block the current public citizen flow.
- A `400` status is not explicitly treated as a validation error in the mapper; the API currently uses its documented 413/415/422/404/410 codes for the corresponding public validations.

### Configuration and authentication

Mobile compile-time configuration in [config.dart](lib/app/config.dart):

| Dart define        | Default                | Purpose                                                                                                                 |
| ------------------ | ---------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `API_BASE_URL`     | `http://10.0.2.2:8000` | API origin; `10.0.2.2` reaches the host machine from the Android emulator. A physical device requires a reachable host. |
| `API_VERSION_PATH` | `/api/v1`              | API path prefix.                                                                                                        |
| `USE_MOCK`         | `true`                 | Chooses mock or real report repository.                                                                                 |
| `AUTHORITY_NAME`   | `Municipal Services`   | Home-screen authority label.                                                                                            |

Timeouts are 35 seconds to connect, 35 seconds to send, and 65 seconds to receive. Run with e.g. `flutter run --dart-define=USE_MOCK=false --dart-define=API_BASE_URL=https://<api-host>`. The app manifest declares Android Internet and location permissions; the debug manifest enables cleartext for local development. Use HTTPS for deployed environments.

Backend configuration is separate and comes from environment variables: `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET`, `STAFF_API_KEY`, `DASHBOARD_ORIGIN`, and optional `MODEL_VERSION`. The backend `.env.example` contains placeholders. These secrets belong only on the backend, never in the mobile binary. Citizens use public endpoints without authentication; staff requests require `X-API-Key`.

## 8. Database Requirements

The schema is implemented in [001_initial_schema.sql](../../infra/db/migrations/001_initial_schema.sql) and [002_indexes.sql](../../infra/db/migrations/002_indexes.sql), and described in the [database schema document](../../docs/architecture/database-schema.md). The mobile app does not open database connections.

### Tables and data lifecycle

| Table      | Purpose and key fields                                                                                                                                                                                                       |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `analyses` | Temporary analysis keyed by UUID `id`; includes creation time, pending `image_path`, image dimensions, detections JSONB, nullable damage category, confidence, severity label and score.                                     |
| `reports`  | Durable report keyed by UUID `id`; includes timestamps, final `image_path`, required PostGIS location, nullable description/category, confidence, detections JSONB, severity label/score, status, and nullable `cluster_id`. |

The `analysis_id` in the API maps to `analyses.id`; `report_id` maps to `reports.id`. Analysis is single-use: report creation inserts the report and deletes its analysis row in one database transaction. The pending image is moved to `reports/<report_id>.<ext>` before the DB operation and restored if report insertion fails. Clustering runs after creation; the backend logs clustering failure and leaves the report persisted.

Images are never stored as database bytes. Storage paths follow `pending/<analysis_id>.<ext>` and `reports/<report_id>.<ext>`. The storage bucket is expected to be private; database rows keep paths, not signed URLs. The staff API creates temporary signed URLs for viewing.

The schema uses PostGIS `geography(Point, 4326)` with a GiST spatial index, plus indexes for analysis creation time, report severity/order, status, category, and cluster. Row-level security is enabled; backend access uses the configured database connection, not a public mobile database credential.

### Required database and storage operations

1. `POST /analyze`: upload pending image and insert analysis metadata.
2. `POST /reports`: read a non-expired analysis; move pending object; insert report and delete analysis atomically; attempt cluster recompute.
3. Staff report endpoints: query/filter/paginate, read report detail and cluster mates, update status and timestamp.
4. Cleanup: `scripts/cleanup_pending.py` can list pending objects and delete objects and database rows older than 24 hours. It is dry-run by default; `--apply` performs deletion. The repository contains the script, but no scheduler configuration was found, so periodic execution must be configured operationally.

The current MVP does not require `reporter_ref`, a `staff_users` table, or a mobile-side report-history table.

## 9. Integration Gaps and Dependencies

### What is connected

- The mobile API repository and API contract agree on the two-step analysis then submission flow.
- The FastAPI route/service/schema layers and PostgreSQL/Supabase adapters are implemented.
- Migrations describe the `analyses` and `reports` tables and indexes.
- API tests and mobile mock scenarios cover important application behaviors; the Flutter widget test itself is still a starter counter test.

### Remaining work / caveats

1. **Default execution remains mocked:** `USE_MOCK` defaults to true, and `providers.dart` currently selects `MockScenario.analysisExpiredOnce`. A production-like integration run must explicitly set `USE_MOCK=false` and a reachable API base URL.
2. **External service verification:** backend README notes that Postgres and Supabase adapters have not been fully verified against live services. Apply migrations, create the private bucket, configure environment variables, and run the documented upload/create/list checks.
3. **Cleanup scheduling:** cleanup logic exists, but automation/scheduling is not shown in the repository. Configure a scheduled task or equivalent for the 24-hour retention rule.
4. **Mobile UI strings:** shared fixed strings exist but are not consumed by widgets; visible no-detection and location wording can diverge from vocabulary requirements.
5. **Incomplete response retention:** mobile models ignore some valid response fields (primary detection fields, report timestamps/status/cluster). Add them only if mobile behavior requires them.
6. **Mobile tests:** replace or supplement the generated counter test with tests for route guards, analysis/submission, no detections, location blocking, and expired-analysis recovery.
7. **Asset check:** `pubspec.yaml` refers to local font assets, but no `apps/mobile/assets` directory appeared in the source listing. Confirm these assets exist or remove/update declarations to ensure reproducible builds.
8. **Deployment settings:** use a production HTTPS URL and verify timeout values against the chosen host's cold starts and inference latency. Never ship service-role database or Supabase keys in the app.

## 10. Recommended Integration Steps

1. Configure and run the app with `USE_MOCK=false` and the correct `API_BASE_URL`; confirm the Android emulator/device can reach `GET /api/v1/health`.
2. Apply the SQL migrations and create the private Supabase bucket using backend configuration. Verify storage upload, move, signed URL, and deletion against the live project.
3. Exercise the end-to-end citizen flow: multipart analysis, display detections, collect GPS and description, create report, and verify persisted report and image path.
4. Test failure and recovery cases: 10 MiB limit, unsupported/corrupt image, invalid coordinates, description over 500 characters, unavailable location, network timeout, expired/unknown analysis, and one-time re-analysis/retry.
5. Schedule `scripts/cleanup_pending.py --apply` at a controlled cadence after validating its dry-run output and credentials.
6. Align screen text to the shared vocabulary and either wire `FixedStrings` into widgets or remove the unused constants. Add focused Flutter tests for the actual report behavior.
7. Verify deployment uses HTTPS, backend-only secrets, correct staff/dashboard CORS origin, and operational latency compatible with the mobile timeouts.

The mobile app is now wired for the intended API contract: it uploads the image once for analysis, carries the returned `analysis_id` through submission, and never writes directly to the database. Remaining integration risk is primarily live infrastructure verification, operational cleanup scheduling, and final UI/test polish.
