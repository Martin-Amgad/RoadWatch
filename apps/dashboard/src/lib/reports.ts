import { groupSpreadMeters, haversineMeters } from './geo';
import type { Report, ReportStatus, SeverityLabel } from './types';

/* ------------------------------------------------------------------ */
/* Display helpers                                                     */
/* ------------------------------------------------------------------ */

const SHORT_ID_LENGTH = 8;

/** First block of the UUID, e.g. "b2c1d4a0". The full ID is always available on the details page. */
export const shortReportId = (reportId: string) => reportId.slice(0, SHORT_ID_LENGTH);

/** API category string → display name (vocabulary §3: clients build display names). */
export function categoryDisplayName(category: string | null): string {
  if (!category) return 'No AI detection';
  const words = category.replace(/_/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/* ------------------------------------------------------------------ */
/* Sorting — vocabulary §2: severity_score desc, then created_at desc   */
/* ------------------------------------------------------------------ */

export type SortMode = 'severity' | 'newest';

const newestFirst = (a: Report, b: Report) => Date.parse(b.created_at) - Date.parse(a.created_at);

/** Same order as `GET /reports`. Label `None` has score 0.0, so it sorts last. */
export const severityFirst = (a: Report, b: Report) => b.severity_score - a.severity_score || newestFirst(a, b);

export function sortReports(reports: readonly Report[], mode: SortMode = 'severity'): Report[] {
  return [...reports].sort(mode === 'severity' ? severityFirst : newestFirst);
}

export const sortNewestFirst = (reports: readonly Report[]) => sortReports(reports, 'newest');

export const sortOldestFirst = (reports: readonly Report[]) => [...reports].sort((a, b) => -newestFirst(a, b));

/* ------------------------------------------------------------------ */
/* Filtering                                                           */
/* ------------------------------------------------------------------ */

/** 'Open' = every report that is not Resolved (Submitted + Under Review). */
export type StatusFilter = ReportStatus | 'All' | 'Open';
/** A damage_category string, 'none' for reports without a detection, or 'All'. */
export type CategoryFilter = string;
export const NO_CATEGORY = 'none';

export interface ReportFilters {
  query?: string;
  category?: CategoryFilter;
  severity?: SeverityLabel | 'All';
  status?: StatusFilter;
}

function matchesStatus(status: ReportStatus, filter: StatusFilter | undefined) {
  if (!filter || filter === 'All') return true;
  if (filter === 'Open') return status !== 'Resolved';
  return status === filter;
}

function matchesCategory(category: string | null, filter: CategoryFilter | undefined) {
  if (!filter || filter === 'All') return true;
  if (filter === NO_CATEGORY) return category === null;
  return category === filter;
}

export function filterReports(reports: readonly Report[], filters: ReportFilters): Report[] {
  const query = filters.query?.trim().toLowerCase() ?? '';
  return reports.filter((report) => {
    if (!matchesCategory(report.damage_category, filters.category)) return false;
    if (filters.severity && filters.severity !== 'All' && report.severity_label !== filters.severity) return false;
    if (!matchesStatus(report.status, filters.status)) return false;
    if (query) {
      const haystack = `${report.report_id} ${report.description ?? ''}`.toLowerCase();
      if (!haystack.includes(query)) return false;
    }
    return true;
  });
}

/** Category strings present in the data, known vocabulary first. */
export function categoriesIn(reports: readonly Report[], known: readonly string[]): string[] {
  const seen = new Set(known);
  for (const report of reports) if (report.damage_category) seen.add(report.damage_category);
  return [...seen];
}

/* ------------------------------------------------------------------ */
/* Workflow — forward only, one step at a time (vocabulary §1)         */
/* ------------------------------------------------------------------ */

export interface Transition {
  from: ReportStatus;
  to: ReportStatus;
  /** Button label, e.g. "Start review". */
  action: string;
  /** What the change means, shown under the button. */
  hint: string;
}

const TRANSITIONS: Partial<Record<ReportStatus, Transition>> = {
  Submitted: {
    from: 'Submitted',
    to: 'Under Review',
    action: 'Start review',
    hint: 'Moves this report to Under Review. Severity remains unchanged.',
  },
  'Under Review': {
    from: 'Under Review',
    to: 'Resolved',
    action: 'Mark resolved',
    hint: 'Marks municipal work as complete. The report stays accessible.',
  },
};

/** The next allowed status, or null when the report is already Resolved. */
export const nextTransition = (status: ReportStatus): Transition | null => TRANSITIONS[status] ?? null;

export const STATUS_DESCRIPTIONS: Record<ReportStatus, string> = {
  Submitted: 'Received from a citizen. Awaiting a municipal reviewer.',
  'Under Review': 'A reviewer is assessing the report and next steps.',
  Resolved: 'Municipal work is complete; the report remains accessible.',
};

/* ------------------------------------------------------------------ */
/* Overview numbers                                                    */
/* ------------------------------------------------------------------ */

export interface OverviewStats {
  total: number;
  awaitingReview: number;
  highUnresolved: number;
  underReview: number;
  resolved: number;
}

export function computeStats(reports: readonly Report[]): OverviewStats {
  const stats: OverviewStats = {
    total: reports.length,
    awaitingReview: 0,
    highUnresolved: 0,
    underReview: 0,
    resolved: 0,
  };
  for (const r of reports) {
    if (r.status === 'Submitted') stats.awaitingReview++;
    if (r.status === 'Under Review') stats.underReview++;
    if (r.status === 'Resolved') stats.resolved++;
    if (r.severity_label === 'High' && r.status !== 'Resolved') stats.highUnresolved++;
  }
  return stats;
}

/** High preliminary severity, not yet resolved, longest-waiting first. */
export const needsAttention = (reports: readonly Report[]) =>
  sortOldestFirst(reports.filter((r) => r.severity_label === 'High' && r.status !== 'Resolved'));

/* ------------------------------------------------------------------ */
/* Potential duplicate groups — built from the backend's cluster_id    */
/* ------------------------------------------------------------------ */

export interface DuplicateGroup {
  clusterId: number;
  reports: Report[];
  /** Largest distance between any two reports in the group, metres. */
  spreadM: number;
}

/**
 * Groups reports that share a backend `cluster_id`. The client never clusters on its own
 * (AGENTS.md rule 1); it only collects what the backend labelled. Highest severity first.
 */
export function groupByCluster(reports: readonly Report[]): DuplicateGroup[] {
  const byCluster = new Map<number, Report[]>();
  for (const report of reports) {
    if (report.cluster_id === null) continue;
    const members = byCluster.get(report.cluster_id) ?? [];
    members.push(report);
    byCluster.set(report.cluster_id, members);
  }
  return [...byCluster.entries()]
    .filter(([, members]) => members.length > 1)
    .map(([clusterId, members]) => ({
      clusterId,
      reports: sortReports(members),
      spreadM: groupSpreadMeters(members.map(toPoint)),
    }))
    .sort((a, b) => severityFirst(a.reports[0], b.reports[0]));
}

const toPoint = (report: Report) => ({ lat: report.latitude, lon: report.longitude });

/** Distance in metres between two reports. */
export const distanceBetween = (a: Report, b: Report) => haversineMeters(toPoint(a), toPoint(b));
