# RoadWatch — Exposing the Local Backend via Cloudflare Tunnel (Working Setup)

**Purpose:** This is the exact procedure we used to get the Flutter app (on a teammate's phone, different router) talking to the FastAPI backend running on **your laptop**. Use it whenever you need to demo or debug the app against your local server.

**Last verified:** 2026-12-10
**Result:** `/health`, `/analyze`, `/reports` all worked from the teammate's phone through the tunnel.

---

## 1. Architecture

```
Flutter app (teammate's phone, any network)
        │  HTTPS
        ▼
https://<random-words>.trycloudflare.com   ← Cloudflare edge
        │  tunnel (outbound from your laptop, no port forwarding)
        ▼
cloudflared.exe  (your laptop)
        │  http://localhost:8000
        ▼
uvicorn + FastAPI  (your laptop)
        │
        ├── Supabase (Postgres + Storage)
        └── YOLO model (local weights)
```

Your laptop makes an **outbound** connection to Cloudflare, so no router port forwarding and no firewall rule are needed for the teammate to reach you.

---

## 2. Prerequisites

- Backend deps installed in `D:\projects\RoadWatch\.venv` (see `requirements.txt` at repo root).
- `.env` in `services/api/` with all required keys: `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET`, `STAFF_API_KEY`, `DASHBOARD_ORIGIN`, `DETECTOR_WEIGHTS`, `MODEL_VERSION`.
- `cloudflared-windows-amd64.exe` downloaded to `D:\cloudflared-windows-amd64.exe`.
- `test.jpg` at `D:\projects\RoadWatch\test.jpg` for smoke tests.

---

## 3. Terminal 1 — Start the backend

```powershell
cd D:\projects\RoadWatch\services\api
$env:PYTHONPATH = "D:\projects\RoadWatch"
uvicorn app.main:create_production_app --reload --factory --env-file .env --host 0.0.0.0 --port 8000
```

Wait for:

```
INFO:     Application startup complete.
```

**Why each flag:**
| Flag                             | Reason                                                                                               |
| -------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `app.main:create_production_app` | `main.py` defines a factory, not a module-level `app`                                                |
| `--factory`                      | tells uvicorn the target is a factory                                                                |
| `--env-file .env`                | code does not call `load_dotenv()`; without this, startup fails with `Missing environment variables` |
| `$env:PYTHONPATH`                | `ml/` lives at repo root and is imported as `ml.damage_detection.detect`                             |
| `--host 0.0.0.0`                 | makes the server reachable from other interfaces (needed if you also test over LAN)                  |

**Verify locally before tunnelling:**

```powershell
curl.exe -s --max-time 10 http://127.0.0.1:8000/api/v1/health
```

Expected: `{"status":"ok","model_version":"0.1.0-smoke"}`

---

## 4. Terminal 2 — Start the Cloudflare Quick Tunnel

```powershell
D:\cloudflared-windows-amd64.exe tunnel --url http://localhost:8000
```

Wait for:

```
Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):
https://<random-words>.trycloudflare.com
```

**Copy the URL.** This is the public base URL for the session.

**Verify the tunnel from your own PC:**

```powershell
curl.exe -s --max-time 15 https://<random-words>.trycloudflare.com/api/v1/health
```

Expected: `{"status":"ok","model_version":"0.1.0-smoke"}`

If it returns `530` / `Error 1033`, the tunnel is not connected — see §8.

---

## 5. Give the URL to the Flutter teammate

**Base URL:**

```
https://<random-words>.trycloudflare.com
```

**Final request URL must be** (note the `/api/v1` prefix):

```
https://<random-words>.trycloudflare.com/api/v1/analyze
```

**Checklist for the teammate:**
1. Set the app base URL to the tunnel URL (no trailing comma, no `/api/v1` if the code already appends it — check how the code builds the path).
2. Test in the **phone browser first**: `https://<random-words>.trycloudflare.com/api/v1/health` → must show `{"status":"ok",...}`.
3. No VPN on the phone.
4. Retry the app.

---

## 6. Smoke test the full pipeline through the tunnel

**Analyze:**

```powershell
cd D:\projects\RoadWatch
curl.exe -sS --max-time 60 -w "HTTP %{http_code}  time %{time_total}s`n" -o tunnel_analyze.json -X POST "https://<random-words>.trycloudflare.com/api/v1/analyze" -F "image=@D:\projects\RoadWatch\test.jpg"
Get-Content tunnel_analyze.json
```

Expected: `HTTP 200` with an `analysis_id`.

**Submit a report (using the fresh id):**

```powershell
$id = (Get-Content tunnel_analyze.json -Raw | ConvertFrom-Json).analysis_id
"{`"analysis_id`":`"$id`",`"latitude`":30.0555,`"longitude`":31.2500,`"description`":`"tunnel test`"}" | Set-Content -Encoding ascii body_tunnel.json
curl.exe -sS --max-time 60 -w "HTTP %{http_code}  time %{time_total}s`n" -o tunnel_report.json -X POST "https://<random-words>.trycloudflare.com/api/v1/reports" -H "Content-Type: application/json" --data "@body_tunnel.json"
Get-Content tunnel_report.json
```

Expected: `HTTP 201` with a `report_id`, `status: "Submitted"`.

---

## 7. What to watch in Terminal 1

When a teammate's request arrives, uvicorn must print:

```
INFO:     <ip> - "POST /api/v1/analyze HTTP/1.1" 200 OK
INFO:     <ip> - "POST /api/v1/reports HTTP/1.1" 201 Created
```

**If the teammate gets an error but Terminal 1 shows nothing, the request never reached your backend — it died at Cloudflare.** See §8.

---

## 8. Troubleshooting

| Symptom                                                                            | Meaning                       | Fix                                                                                                                    |
| ---------------------------------------------------------------------------------- | ----------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Teammate gets **530 / Error 1033** ("Cloudflare Tunnel error"), **no uvicorn log** | Tunnel is down or URL changed | Check Terminal 2 is alive. If dead, restart it (§4) and send the **new** URL.                                          |
| Teammate gets **connectionTimeout** (100 s)                                        | Wrong host for the device     | Phone cannot reach the URL. Physical phone must use the tunnel URL, **not** `10.0.2.2` (emulator-only) or `127.0.0.1`. |
| Teammate gets **404**                                                              | Missing `/api/v1` in the path | Final URL must be `.../api/v1/analyze`.                                                                                |
| Teammate gets **500**                                                              | Backend crashed               | Read the traceback in Terminal 1. Paste the **last error line only** with secrets masked.                              |
| `Missing environment variables` at startup                                         | `--env-file .env` missing     | Add the flag.                                                                                                          |
| `No module named 'ml'`                                                             | `PYTHONPATH` missing          | Set `$env:PYTHONPATH = "D:\projects\RoadWatch"`.                                                                       |
| `No module named 'sklearn'` (or other)                                             | dep missing in venv           | `python -m pip install <pkg>` in `D:\projects\RoadWatch\.venv`.                                                        |
| `Attribute "app" not found`                                                        | `--factory` missing           | Add the flag.                                                                                                          |
| `/health` works but `/analyze` times out                                           | inference slow / server busy  | `--analyze` takes ~3 s locally; cold YOLO first call can be slower. Retry once.                                        |

**Diagnostic rule:** if a request errors **and** uvicorn logs nothing → Cloudflare/network. If uvicorn **does** log it → backend bug; read the traceback.

---

## 9. Limitations of this setup (read before relying on it)

- **The URL changes every time `cloudflared` restarts.** The old URL is dead permanently. You must resend the new URL to the teammate.
- **Your laptop must stay on**, awake, and online. Sleep / network drop kills the tunnel.
- **`cloudflared` window must stay open** for the whole session.
- **Quick Tunnels are for development/demo only** — not stable enough for production or repeated team work.
- **You cannot close Terminal 1 or Terminal 2** during a demo.

**Long-term fix:** deploy the backend to Render (fixed URL, no laptop required). See the Render handoff document. This tunnel setup is the interim solution until then.

---

## 10. Cleanup

Stop everything when done:

```powershell
# In Terminal 2 (cloudflared): Ctrl+C
# In Terminal 1 (uvicorn):     Ctrl+C

# Remove temp files (never commit these)
Remove-Item D:\projects\RoadWatch\body_tunnel.json, D:\projects\RoadWatch\tunnel_analyze.json, D:\projects\RoadWatch\tunnel_report.json -ErrorAction SilentlyContinue
```

---

## 11. Quick reference

| Thing                 | Value                                                                                                                                            |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Backend start         | `uvicorn app.main:create_production_app --reload --factory --env-file .env --host 0.0.0.0 --port 8000` (with `PYTHONPATH=D:\projects\RoadWatch`) |
| Tunnel start          | `D:\cloudflared-windows-amd64.exe tunnel --url http://localhost:8000`                                                                            |
| Health (local)        | `http://127.0.0.1:8000/api/v1/health`                                                                                                            |
| Health (public)       | `https://<random-words>.trycloudflare.com/api/v1/health`                                                                                         |
| Analyze               | `POST /api/v1/analyze`, multipart field `image`                                                                                                  |
| Submit report         | `POST /api/v1/reports`, JSON `{analysis_id, latitude, longitude, description}`                                                                   |
| Staff header          | `X-API-Key: <STAFF_API_KEY>` (and `X-Staff-API-Key` on some routes)                                                                              |
| Analyze time (tunnel) | ~5.6 s                                                                                                                                           |
| Reports time (tunnel) | ~3.8 s                                                                                                                                           |
| Model version         | `0.1.0-smoke`                                                                                                                                    |

---

## 12. Security notes

- Never paste the real `DATABASE_URL`, `SUPABASE_SERVICE_KEY`, or `STAFF_API_KEY` into chat, issues, or commits. Mask passwords as `:****@`.
- The tunnel exposes your backend to the internet while it runs. Keep `STAFF_API_KEY` set; do not disable auth for convenience.
- If a secret leaked, rotate the database password in **Supabase → Project Settings → Database**, then update the team's `.env` files.
- Never commit `.env`, weights, or `body_tunnel.json` / `tunnel_*.json`.