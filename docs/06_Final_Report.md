# 6. Final Presentation, Testing & Reports

This document consolidates the Test Plan, Bug Reports, and the User Manual for the RoadWatch MVP.

## 6.1 Testing Strategy & Quality Assurance

### 6.1.1 Test Levels

| Level           | Scope                                                 | Owner  | Method                                                          |
| :-------------- | :---------------------------------------------------- | :----- | :-------------------------------------------------------------- |
| **Unit**        | Severity rules, DBSCAN clustering, image validation   | M5, M2 | Automated `pytest` suite with fixed inputs.                     |
| **Model**       | YOLO detection accuracy, ConvNeXt severity confidence | M4, M5 | Evaluated on a held-out test set of local photos.               |
| **Integration** | API endpoints, DB inserts, Storage uploads            | M2, M3 | `curl` scripts testing the `/analyze` and `/reports` flow.      |
| **End-to-End**  | Full citizen-to-staff workflow                        | M1, M6 | Manual testing on Android device and deployed Vercel dashboard. |

### 6.1.2 Automated Testing
The repository contains a suite of automated tests. To run them:
```bash
pytest tests/unit/ -v
```

*   **Severity & Clustering:** Tests verify that zero detections return `None`, unknown classes do not crash the server, and DBSCAN correctly groups points within 15 meters while marking isolated points as noise.
*   **API Integration:** Tests verify that requests without `X-API-Key` return `401 Unauthorized` and that re-using an `analysis_id` returns `404 Analysis Not Found`.

## 6.2 Bug Reports & Resolutions

During development, the following critical bugs were identified and resolved:

| ID         | Bug Description                                                           | Root Cause                                                                                                                | Resolution                                                                                                                   | Status  |
| :--------- | :------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------------------------------------ | :--------------------------------------------------------------------------------------------------------------------------- | :------ |
| **BUG-01** | YOLO detected nothing (`[]`) for valid crack images.                      | The backend passed a `numpy` array in RGB format, but Ultralytics expects BGR format.                                     | Updated `_decode_image` in `detect.py` to flip the channels: `rgb[:, :, ::-1].copy()`.                                       | ✅ Fixed |
| **BUG-02** | `/analyze` crashed with `500 Internal Error` when predicting new classes. | The rule-based severity engine only had weights for 4 classes. Predicting `damaged_infrastructure` caused a `ValueError`. | Integrated ConvNeXt Stage-2 model to handle all 7 classes, and added a fallback to return `None` for unknown future classes. | ✅ Fixed |
| **BUG-03** | Dashboard showed "API not configured" and timed out on Vercel.            | `VITE_API_BASE_URL` was missing `/api/v1` or the CORS `DASHBOARD_ORIGIN` was misconfigured.                               | Updated `.env.local` on Vercel and set `DASHBOARD_ORIGIN` in the backend to the Vercel URL.                                  | ✅ Fixed |
| **BUG-04** | Images uploaded by YOLO looked "filtered" (blue/green tint).              | `result.plot()` returns a BGR array. `PIL.Image.fromarray()` treated it as RGB.                                           | Added `cv2.cvtColor(plotted_array, cv2.COLOR_BGR2RGB)` before saving the image.                                              | ✅ Fixed |
| **BUG-05** | Server crashed on startup with `lru_cache` because paths were relative.   | The model weights path (`best.pt`) was relative.                                                                          | Changed the path to `Path(__file__).resolve().parent` in `predict_severity.py`.                                              | ✅ Fixed |

## 6.3 User Manual

### 6.3.1 For Citizens (Flutter App)
1.  **Report Damage:** Open the app and tap the camera icon to take a photo (or select from the gallery).
2.  **Review AI Results:** Wait a few seconds. The app will draw bounding boxes around the damage and show the category (e.g., "Pothole") and severity (e.g., "Medium"). *Note: This is a preliminary AI estimate.*
3.  **Submit:** Ensure your GPS is enabled. Add an optional description (e.g., "Deep hole near the bus stop") and tap Submit. You will receive a Report ID.

### 6.3.2 For Municipal Staff (React Dashboard)
1.  **Sign In:** Open the dashboard URL and enter the shared `STAFF_API_KEY`.
2.  **Review Reports:** The main list shows all reports sorted by severity (High → Medium → Low). Use the filters to find specific categories or statuses.
3.  **Check for Duplicates:** Click a report to view its details. If other users reported the same spot, you will see them listed under **"Potential Duplicates"**.
4.  **Update Status:** Click "Start Review" to mark a report as *Under Review*, and "Mark Resolved" once the repair crew fixes it.

## 6.4 Final Deliverables Checklist
- [x] Deployed FastAPI Backend & Database
- [x] Deployed React Dashboard
- [x] Working Flutter APK
- [x] Final Markdown Documentation
- [ ] Final Presentation (PDF)
- [ ] Project Infographic (PNG)
