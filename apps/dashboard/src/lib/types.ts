// Types from docs/api/contract.md. Field names stay snake_case like the API.
// severity_label is the AI estimate, status is set by staff. Keep them separate.

export const SEVERITY_LABELS = ['High', 'Medium', 'Low', 'None'] as const;
export type SeverityLabel = (typeof SEVERITY_LABELS)[number];

export const REPORT_STATUSES = ['Submitted', 'Under Review', 'Resolved'] as const;
export type ReportStatus = (typeof REPORT_STATUSES)[number];

// Provisional list. The API can send other categories too.
export const KNOWN_DAMAGE_CATEGORIES = [
  'pothole',
  'alligator_crack',
  'transverse_crack',
  'longitudinal_crack',
] as const;

export interface Detection {
  class_name: string;
  confidence: number;
  /** [x_min, y_min, x_max, y_max] in original-image pixels. */
  bbox: [number, number, number, number];
}

// One item from GET /reports
export interface Report {
  report_id: string;
  created_at: string;
  updated_at: string;
  /** Signed URL valid for one hour, or null when the image cannot be resolved. */
  image_url: string | null;
  latitude: number;
  longitude: number;
  description: string | null;
  /** Primary detected class, or null when nothing was detected. */
  damage_category: string | null;
  confidence: number;
  detections: Detection[];
  severity_label: SeverityLabel;
  severity_score: number;
  status: ReportStatus;
  /** Potential duplicate group. Changes every time clustering runs, so don't store it. */
  cluster_id: number | null;
}

// GET /reports/{report_id}
export interface ReportDetail extends Report {
  cluster_mates: Report[];
}

export interface ReportPage {
  items: Report[];
  total: number;
  limit: number;
  offset: number;
}

// Error body returned by the API
export interface ErrorBody {
  error: { code: string; message: string };
}
