/**
 * Shapes and fixed strings from docs/api/contract.md and docs/architecture/vocabulary.md.
 * JSON field names stay snake_case exactly as the contract writes them.
 *
 * Two signals are kept apart on purpose:
 *  - `severity_label` is a preliminary, image-based AI indicator.
 *  - `status` is the human-managed municipal workflow.
 */

export const SEVERITY_LABELS = ['High', 'Medium', 'Low', 'None'] as const;
export type SeverityLabel = (typeof SEVERITY_LABELS)[number];

export const REPORT_STATUSES = ['Submitted', 'Under Review', 'Resolved'] as const;
export type ReportStatus = (typeof REPORT_STATUSES)[number];

/** Vocabulary §3 (PROVISIONAL). The backend may send other category strings; the UI must cope. */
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

/** One item of `GET /api/v1/reports` (contract §4.4). */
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
  /** Potential-duplicate group. Regenerated on every clustering run — never rely on a value persisting. */
  cluster_id: number | null;
}

/** `GET /api/v1/reports/{report_id}` (contract §4.5). */
export interface ReportDetail extends Report {
  cluster_mates: Report[];
}

export interface ReportPage {
  items: Report[];
  total: number;
  limit: number;
  offset: number;
}

/** Contract §3 error body. */
export interface ErrorBody {
  error: { code: string; message: string };
}
