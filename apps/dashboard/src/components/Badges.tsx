import { ChevronDown, Circle, Minus, TriangleAlert } from 'lucide-react';
import type { ReportStatus, SeverityLabel } from '../lib/types';

const SEVERITY_CLASS: Record<SeverityLabel, string> = {
  High: 'badge--high',
  Medium: 'badge--medium',
  Low: 'badge--low',
  None: 'badge--none',
};

const SEVERITY_ICON = {
  High: TriangleAlert,
  Medium: Minus,
  Low: ChevronDown,
  None: Circle,
} as const;

/** Vocabulary §9: the no-detection badge reads "No AI detection". */
export const NO_DETECTION_BADGE = 'No AI detection';

/** Preliminary AI severity. Colour + icon + text: the label is always shown. */
export function SeverityBadge({ severity }: { severity: SeverityLabel }) {
  const Icon = SEVERITY_ICON[severity];
  return (
    <span className={`badge ${SEVERITY_CLASS[severity]}`}>
      <Icon size={12} strokeWidth={2.25} aria-hidden />
      <span>
        <span className="sr-only">Preliminary severity: </span>
        {severity === 'None' ? NO_DETECTION_BADGE : severity}
      </span>
    </span>
  );
}

const STATUS_CLASS: Record<ReportStatus, string> = {
  Submitted: 'badge--submitted',
  'Under Review': 'badge--review',
  Resolved: 'badge--resolved',
};

/** Municipal workflow status — human-managed progress, never a statement of engineering safety. */
export function StatusBadge({ status }: { status: ReportStatus }) {
  return (
    <span className={`badge ${STATUS_CLASS[status]}`}>
      <span className="badge__dot" aria-hidden />
      <span>
        <span className="sr-only">Status: </span>
        {status}
      </span>
    </span>
  );
}
