import { useEffect, useMemo } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowUpRight, Copy } from 'lucide-react';
import { useReports } from '../state/ReportsContext';
import { categoryDisplayName, groupByCluster, shortReportId, type DuplicateGroup } from '../lib/reports';
import { formatCoordinates, formatDateTime, formatDistance, pluralize } from '../lib/format';
import { SeverityBadge, StatusBadge } from '../components/Badges';
import { ReportPhoto } from '../components/ReportPhoto';
import { Notice } from '../components/Notice';
import { EmptyState } from '../components/EmptyState';
import './pages.css';

const GROUP_ANCHOR_PREFIX = 'group-';

export function DuplicatesPage() {
  const { reports, loading } = useReports();
  const { hash } = useLocation();
  const linkedAnchor = decodeURIComponent(hash.replace('#', ''));

  const groups = useMemo(() => groupByCluster(reports), [reports]);
  const reportCount = groups.reduce((sum, g) => sum + g.reports.length, 0);

  useEffect(() => {
    if (!linkedAnchor || loading) return;
    document.getElementById(linkedAnchor)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, [linkedAnchor, loading]);

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">Potential duplicates</h1>
        <p className="page-subtitle">Compare nearby submissions without losing access to any original report.</p>
      </header>

      <Notice
        tone="warning"
        title="Nearby reports are not confirmed duplicates"
        className="page-notice page-notice--top"
      >
        Geographic proximity does not establish that reports show the same physical damage. These are potential matches
        grouped by the backend, not AI-confirmed duplicates.
      </Notice>

      <div className="list-meta">
        <p className="list-meta__count" aria-live="polite">
          {pluralize(groups.length, 'proximity group')} · {pluralize(reportCount, 'original report')}
        </p>
      </div>

      {groups.length === 0 && !loading ? (
        <div className="card">
          <EmptyState icon={Copy} title="No proximity groups">
            Groups appear when the backend’s clustering step finds reports close to each other.
          </EmptyState>
        </div>
      ) : (
        <div className="cluster-list">
          {groups.map((group) => (
            <GroupCard
              key={group.clusterId}
              group={group}
              highlighted={`${GROUP_ANCHOR_PREFIX}${group.clusterId}` === linkedAnchor}
            />
          ))}
        </div>
      )}

      <p className="page-footnote">
        Original IDs, photographs and municipal statuses are retained. No reports have been combined or removed.
      </p>
    </>
  );
}

function GroupCard({ group, highlighted }: { group: DuplicateGroup; highlighted: boolean }) {
  const { clusterId, reports, spreadM } = group;
  const anchor = `${GROUP_ANCHOR_PREFIX}${clusterId}`;
  const titleId = `${anchor}-title`;
  const centre = reports[0];

  return (
    <section id={anchor} className={`card cluster ${highlighted ? 'is-highlighted' : ''}`} aria-labelledby={titleId}>
      <div className="card__header">
        <h2 id={titleId} className="cluster__title">
          Potential duplicate · Group {clusterId}
        </h2>
        <span className="cluster__spread tabular">
          {pluralize(reports.length, 'report')} · within {formatDistance(spreadM)}
        </span>
      </div>
      <p className="card__subtitle tabular">Near {formatCoordinates(centre.latitude, centre.longitude)}</p>

      <ul className="cluster__grid">
        {reports.map((report) => (
          <li key={report.report_id} className="cluster-report">
            <span className="thumb cluster-report__thumb">
              <ReportPhoto report={report} decorative />
            </span>
            <div className="cluster-report__body">
              <div className="cluster-report__top">
                <p className="cluster-report__title">
                  {shortReportId(report.report_id)} · {categoryDisplayName(report.damage_category)}
                </p>
                <SeverityBadge severity={report.severity_label} />
              </div>
              <p className="cluster-report__meta tabular">
                {formatCoordinates(report.latitude, report.longitude)} · {formatDateTime(report.created_at)}
              </p>
              <div className="cluster-report__bottom">
                <StatusBadge status={report.status} />
                <Link to={`/reports/${report.report_id}`} className="btn btn--secondary btn--sm">
                  Open original <ArrowUpRight size={13} aria-hidden />
                </Link>
              </div>
            </div>
          </li>
        ))}
      </ul>

      <div className="cluster__footer">
        <span className="muted">Open each original to compare. Every report keeps its own status.</span>
      </div>
    </section>
  );
}
