# Municipal staff dashboard

React web app for municipal staff. It reads and updates reports only through the RoadWatch API
(`docs/api/contract.md`, base path `/api/v1`). It never computes severity or duplicate groups itself;
both come from the backend.

**Stack:** React 19, TypeScript, Vite, React Router, Vitest. ESLint and Prettier for style.

## Setup

Requirements: Node.js 20 or newer, and a running RoadWatch API (`services/api`).

```bash
cd apps/dashboard
npm ci
cp .env.example .env.local   # then set VITE_API_BASE_URL
npm run dev                  # http://localhost:5173
```

| Variable            | Meaning                                                                   |
| ------------------- | ------------------------------------------------------------------------- |
| `VITE_API_BASE_URL` | Origin of the API without `/api/v1`, for example `http://localhost:8000`. |

The API's `DASHBOARD_ORIGIN` must equal the dashboard's own origin (`http://localhost:5173` in
development). Otherwise the browser's CORS check blocks every request. The dev server uses that port
strictly and will not move to another one.

Staff sign in with the shared staff API key (`STAFF_API_KEY` on the API). The key is sent in the
`X-API-Key` header and kept in memory only. Nothing is written to local or session storage, so
reloading the page signs the staff member out. A key that stops working (401) returns them to the
sign-in screen.

## Scripts

| Command                | What it does                                |
| ---------------------- | ------------------------------------------- |
| `npm run dev`          | Development server with hot reload          |
| `npm test`             | Unit tests (Vitest)                         |
| `npm run lint`         | ESLint                                      |
| `npm run format:check` | Prettier check (`npm run format` to fix)    |
| `npm run typecheck`    | TypeScript                                  |
| `npm run build`        | Typecheck, then production build in `dist/` |

## Screens and API use

| Screen               | Route          | API                                                                   |
| -------------------- | -------------- | --------------------------------------------------------------------- |
| Sign in              | any            | `GET /reports?limit=1` to check the key                               |
| Overview             | `/overview`    | `GET /reports` (all pages, 200 per page)                              |
| All reports          | `/reports`     | Same list, filtered and paged in the browser                          |
| Report details       | `/reports/:id` | `GET /reports/{report_id}` for `cluster_mates` and a fresh image URL  |
| Potential duplicates | `/duplicates`  | Reports grouped by the backend's `cluster_id` (two or more per group) |
| Status management    | `/status`      | `PATCH /reports/{report_id}/status`                                   |

- Lists keep the API order: `severity_score` descending, then newest. "Newest first" is an extra
  view-only sort.
- Filters: category (including **No AI detection** for a null category), preliminary severity, and
  status (with **Open** for Submitted plus Under Review). Search matches the report ID and the
  citizen's description. Severity and search filtering run in the browser, so no contract change is
  needed.
- Status moves forward one step at a time (Submitted, then Under Review, then Resolved). A 409
  `invalid_status_transition` reloads the report and explains that someone else changed it.
- AI output is always labelled preliminary, using the exact sentence from
  `docs/architecture/vocabulary.md`.
- Category names come from the API strings (`alligator_crack` is shown as "Alligator crack"). Unknown
  categories still display and filter.

## Manual test checklist

Run against an API seeded with reports in all three statuses, at least one report with no detection,
and at least two reports within the clustering distance of each other.

- [ ] A wrong key shows "That staff key was not accepted"; the right key opens the Overview.
- [ ] No staff key appears in local storage or session storage (DevTools > Application).
- [ ] Overview counts match `GET /reports` (total, Submitted, unresolved High, Resolved).
- [ ] All reports lists the reports in the same order as the API.
- [ ] Each filter and the search narrow the list. "Clear filters" resets them. The URL keeps the
      filters, so the back button works.
- [ ] A report with no detection shows "No AI detection", severity "None", and sorts last.
- [ ] Report details show the photo, category, confidence, severity score and label, description,
      coordinates, status, and the preliminary notice.
- [ ] A report in a cluster lists its cluster mates with distances and links to its group.
- [ ] Potential duplicates shows one card per backend cluster. Every original opens on its own.
- [ ] "Start review" and "Mark resolved" change the status, and the API returns the new status.
      Resolved reports offer no further change.
- [ ] Change a status from another tab, then try the same change here: the dashboard shows the
      conflict message and the current status.
- [ ] With the API stopped, the dashboard shows a clear connection error and Refresh retries.
- [ ] Sign out returns to the sign-in screen. Reloading the page also signs out.
- [ ] At 375 px width every screen stays usable without page-level horizontal scrolling.
