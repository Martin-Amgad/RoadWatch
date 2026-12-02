import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Copy } from 'lucide-react';
import { useReports } from '../state/ReportsContext';
import {
  categoryDisplayName,
  computeStats,
  groupByCluster,
  needsAttention,
  shortReportId,
  sortNewestFirst,
  sortReports,
} from '../lib/reports';
import { formatCoordinates, formatDistance, formatLongDate, formatRelativeDay, pluralize } from '../lib/format';
import { SeverityBadge } from '../components/Badges';
import { ReportPhoto } from '../components/ReportPhoto';
import { ReportsTable } from '../components/ReportsTable';
import { EmptyState } from '../components/EmptyState';
import './pages.css';

const RECENT_COUNT = 3;
const ATTENTION_COUNT = 2;

export function OverviewPage() {
  const { reports, loading } = useReports();
  const today = new Date();

  const stats = useMemo(() => computeStats(reports), [reports]);
  const attention = useMemo(() => needsAttention(reports).slice(0, ATTENTION_COUNT), [reports]);
  // Latest submissions, shown severity-first like every municipal list.
  const recent = useMemo(() => sortReports(sortNewestFirst(reports).slice(0, RECENT_COUNT), 'severity'), [reports]);
  const groups = useMemo(() => groupByCluster(reports), [reports]);
  const firstGroup = groups[0];

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">Overview</h1>
        <p className="page-subtitle">Review incoming road damage and keep municipal work moving.</p>
      </header>

      <section className="stat-grid" aria-label="Summary">
        <StatCard
          label="Total reports"
          value={stats.total}
          caption="All citizen reports"
          to="/reports"
          loading={loading}
        />
        <StatCard
          label="Awaiting review"
          value={stats.awaitingReview}
          caption="Submitted · not yet reviewed"
          to="/reports?status=Submitted"
          loading={loading}
        />
        <StatCard
          label="High preliminary severity"
          value={stats.highUnresolved}
          caption="AI suggestion · staff review needed"
          to="/reports?severity=High&status=Open"
          loading={loading}
        />
        <StatCard
          label="Resolved"
          value={stats.resolved}
          caption="Municipal workflow complete"
          to="/reports?status=Resolved"
          loading={loading}
        />
      </section>

      <div className="overview-row">
        <section className="card" aria-labelledby="attention-title">
          <div className="card__header">
            <h2 id="attention-title" className="card__title">
              Needs attention
            </h2>
            <Link className="text-link" to="/reports?status=Open">
              Open review queue →
            </Link>
          </div>
          <p className="card__subtitle">High preliminary severity · oldest first</p>

          {attention.length === 0 && !loading ? (
            <p className="overview-empty">No high-severity reports are waiting. New ones will appear here.</p>
          ) : (
            <ul className="attention-list">
              {attention.map((report) => (
                <li key={report.report_id} className="attention-item">
                  <span className="thumb attention-item__thumb">
                    <ReportPhoto report={report} decorative />
                  </span>
                  <div className="attention-item__text">
                    <Link to={`/reports/${report.report_id}`} className="attention-item__title">
                      {categoryDisplayName(report.damage_category)} ·{' '}
                      {formatCoordinates(report.latitude, report.longitude)}
                    </Link>
                    <span className="attention-item__meta">
                      {shortReportId(report.report_id)} · {formatRelativeDay(report.created_at, today)}
                    </span>
                  </div>
                  <SeverityBadge severity={report.severity_label} />
                  <Link
                    to={`/reports/${report.report_id}`}
                    className="icon-button rt__open-link"
                    aria-label={`Open report ${shortReportId(report.report_id)}`}
                  >
                    <ArrowUpRight size={16} aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card" aria-labelledby="dupes-title">
          <div className="card__header">
            <h2 id="dupes-title" className="card__title">
              Potential duplicates
            </h2>
            <Link className="text-link" to="/duplicates">
              View groups →
            </Link>
          </div>

          {firstGroup ? (
            <>
              <div className="dupe-summary">
                <Copy size={15} className="dupe-summary__icon" aria-hidden />
                <div>
                  <p className="dupe-summary__title">
                    {pluralize(firstGroup.reports.length, 'report')} within {formatDistance(firstGroup.spreadM)}
                  </p>
                  <p className="dupe-summary__meta">
                    Group {firstGroup.clusterId} · near{' '}
                    {formatCoordinates(firstGroup.reports[0].latitude, firstGroup.reports[0].longitude)}
                  </p>
                </div>
              </div>
              <p className="dupe-summary__body">
                Proximity does not prove the same damage. Review each original before deciding.
              </p>
              <Link className="text-link" to={`/duplicates#group-${firstGroup.clusterId}`}>
                Compare original reports →
              </Link>
              {groups.length > 1 && (
                <p className="dupe-summary__more">+ {pluralize(groups.length - 1, 'more group')}</p>
              )}
            </>
          ) : (
            !loading && <p className="overview-empty">No nearby reports have been grouped yet.</p>
          )}
        </section>
      </div>

      <section className="card" aria-labelledby="recent-title">
        <div className="card__header recent-header">
          <h2 id="recent-title" className="card__title">
            Recent reports
          </h2>
          <Link className="text-link" to="/reports">
            View all reports →
          </Link>
        </div>
        {recent.length > 0 ? (
          <ReportsTable reports={recent} caption="Most recent reports" density="compact" />
        ) : (
          !loading && (
            <EmptyState title="No reports yet">
              Citizen reports will appear here as soon as they are submitted.
            </EmptyState>
          )
        )}
        <div className="card__footer">
          <span>
            Latest {Math.min(RECENT_COUNT, reports.length)} of {pluralize(reports.length, 'report')} ·{' '}
            {formatLongDate(today)}
          </span>
          <span>Severity is preliminary; status is staff-managed.</span>
        </div>
      </section>
    </>
  );
}

function StatCard({
  label,
  value,
  caption,
  to,
  loading,
}: {
  label: string;
  value: number;
  caption: string;
  to: string;
  loading: boolean;
}) {
  return (
    <Link to={to} className="card stat-card">
      <span className="stat-card__label">{label}</span>
      {loading ? (
        <span className="skeleton stat-card__skeleton" aria-hidden />
      ) : (
        <span className="stat-card__value tabular">{value}</span>
      )}
      <span className="stat-card__caption">{caption}</span>
    </Link>
  );
}
