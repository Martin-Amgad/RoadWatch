# Municipal staff dashboard

React dashboard for municipal staff. It gets all its data from the RoadWatch API (`/api/v1`, see
`docs/api/contract.md`). Severity and duplicate groups come from the backend, the dashboard only shows them.

**Stack:** React, TypeScript, Vite, React Router, Vitest, ESLint, Prettier.

## Setup

You need Node.js 20+ and the API running (`services/api`).

```bash
cd apps/dashboard
npm ci
cp .env.example .env.local   # set VITE_API_BASE_URL, e.g. http://localhost:8000
npm run dev                  # http://localhost:5173
```

On the API side, `DASHBOARD_ORIGIN` must be `http://localhost:5173`, otherwise CORS blocks the requests.

Staff sign in with the staff API key (`STAFF_API_KEY` on the API). The key is sent in the `X-API-Key` header and
only kept in memory, so refreshing the page logs you out.

## Scripts

- `npm run dev` - dev server
- `npm test` - unit tests
- `npm run lint` - ESLint
- `npm run format` / `npm run format:check` - Prettier
- `npm run build` - type check and production build

## Screens

| Screen               | Route          | API used                                      |
| -------------------- | -------------- | --------------------------------------------- |
| Sign in              | -              | `GET /reports?limit=1` to check the key       |
| Overview             | `/overview`    | `GET /reports`                                |
| All reports          | `/reports`     | `GET /reports` (filters and paging in the UI) |
| Report details       | `/reports/:id` | `GET /reports/{report_id}`                    |
| Potential duplicates | `/duplicates`  | `cluster_id` from `GET /reports`              |
| Status management    | `/status`      | `PATCH /reports/{report_id}/status`           |

Reports are sorted like the API (highest severity first, then newest). Status only moves forward:
Submitted, Under Review, Resolved. If someone else already changed a status, the API returns 409 and the
dashboard reloads that report.

## Manual test checklist

Use an API with reports in all three statuses, one report with no detection, and at least two reports close
enough to be grouped.

- [ ] Wrong key is rejected, correct key opens the Overview
- [ ] The key is not saved in local storage or session storage
- [ ] Overview numbers match the API
- [ ] All reports is in the same order as the API
- [ ] Category, severity and status filters and the search work, and "Clear filters" resets them
- [ ] A report with no detection shows "No AI detection" and is last
- [ ] Report details show photo, category, confidence, severity, description, coordinates and status
- [ ] A grouped report shows its nearby reports and links to its group
- [ ] Potential duplicates shows the same groups as the API's `cluster_id`
- [ ] "Start review" and "Mark resolved" update the status in the API
- [ ] Changing a status that was already changed shows the conflict message
- [ ] With the API stopped, an error is shown and "Try again" works
- [ ] Sign out goes back to the sign-in screen
- [ ] Usable on a phone-size screen (375 px)
