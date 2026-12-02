import { useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, ListChecks } from 'lucide-react';
import { useReports } from '../state/ReportsContext';
import { STATUS_DESCRIPTIONS, filterReports, nextTransition, shortReportId, sortReports } from '../lib/reports';
import { REPORT_STATUSES, type Report, type ReportStatus } from '../lib/types';
import { formatCoordinates, pluralize } from '../lib/format';
import { StatusBadge } from '../components/Badges';
import { ReportPhoto } from '../components/ReportPhoto';
import { StatusChangeForm } from '../components/StatusChange';
import { Notice } from '../components/Notice';
import { EmptyState } from '../components/EmptyState';
import './pages.css';

const PAGE = 6;
const NARROW_LAYOUT_QUERY = '(max-width: 1100px)';

interface Done {
  report: Report;
  from: ReportStatus;
}

export function StatusManagementPage() {
  const { reports, byId, loading } = useReports();
  const [filter, setFilter] = useState<ReportStatus | 'All'>('All');
  const [limit, setLimit] = useState(PAGE);
  /** undefined = "nothing chosen yet" → default to the top of the review queue; null = panel closed. */
  const [selectedId, setSelectedId] = useState<string | null | undefined>(undefined);
  const [done, setDone] = useState<Done | null>(null);
  const panelRef = useRef<HTMLElement>(null);

  const queue = (status: ReportStatus) => sortReports(filterReports(reports, { status }), 'severity');
  const counts = useMemo(() => {
    const c: Record<ReportStatus, number> = { Submitted: 0, 'Under Review': 0, Resolved: 0 };
    for (const r of reports) c[r.status]++;
    return c;
  }, [reports]);

  const list = useMemo(
    () =>
      filter === 'All'
        ? sortReports(reports, 'newest')
        : sortReports(filterReports(reports, { status: filter }), 'severity'),
    [reports, filter],
  );

  const effectiveId = selectedId === undefined ? (queue('Submitted')[0]?.report_id ?? null) : selectedId;
  const selected = effectiveId ? byId.get(effectiveId) : undefined;

  function select(id: string) {
    setDone(null);
    setSelectedId(id);
    if (window.matchMedia(NARROW_LAYOUT_QUERY).matches) {
      requestAnimationFrame(() => panelRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }));
    }
  }

  function showState(status: ReportStatus) {
    setFilter(filter === status ? 'All' : status);
    setLimit(PAGE);
  }

  function startFromState(status: ReportStatus) {
    setFilter(status);
    setLimit(PAGE);
    const next = queue(status)[0];
    if (next) select(next.report_id);
  }

  const nextInQueue = done ? queue(done.from).find((r) => r.report_id !== done.report.report_id) : undefined;

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">Status management</h1>
        <p className="page-subtitle">
          Municipal workflow is managed by people. Preliminary AI severity does not change the status.
        </p>
      </header>

      <section className="state-grid" aria-label="Workflow states">
        {REPORT_STATUSES.map((status) => {
          const transition = nextTransition(status);
          return (
            <div key={status} className={`card state-card ${filter === status ? 'is-active' : ''}`}>
              <div className="state-card__top">
                <StatusBadge status={status} />
                <button
                  type="button"
                  className="state-card__count tabular"
                  onClick={() => showState(status)}
                  aria-pressed={filter === status}
                >
                  {pluralize(counts[status], 'report')}
                </button>
              </div>
              <p className="state-card__copy">{STATUS_DESCRIPTIONS[status]}</p>
              {transition ? (
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  onClick={() => startFromState(status)}
                  disabled={!loading && counts[status] === 0}
                >
                  {transition.action}
                </button>
              ) : (
                <button type="button" className="btn btn--secondary btn--sm" onClick={() => showState(status)}>
                  {filter === status ? 'Show all' : 'View resolved'}
                </button>
              )}
            </div>
          );
        })}
      </section>

      <div className="status-layout">
        <div className="status-layout__main">
          <section className="card manage-card" aria-labelledby="manage-title">
            <div className="card__header">
              <h2 id="manage-title" className="card__title">
                Manage report statuses
              </h2>
              <span className="manage-card__meta">
                {filter === 'All' ? (
                  `${pluralize(list.length, 'report')} · newest first`
                ) : (
                  <>
                    {filter} · {pluralize(list.length, 'report')} ·{' '}
                    <button type="button" className="text-link" onClick={() => setFilter('All')}>
                      Show all
                    </button>
                  </>
                )}
              </span>
            </div>

            {list.length === 0 && !loading ? (
              <EmptyState icon={ListChecks} title="No reports in this state">
                Reports move here when their municipal status changes.
              </EmptyState>
            ) : (
              <ul className="manage-list">
                {list.slice(0, limit).map((report) => {
                  const isSelected = report.report_id === selected?.report_id;
                  return (
                    <li key={report.report_id}>
                      <button
                        type="button"
                        className={`manage-row ${isSelected ? 'is-selected' : ''}`}
                        onClick={() => select(report.report_id)}
                        aria-current={isSelected ? 'true' : undefined}
                      >
                        <span className="thumb manage-row__thumb">
                          <ReportPhoto report={report} decorative />
                        </span>
                        <span className="manage-row__text">
                          <span className="manage-row__id">{shortReportId(report.report_id)}</span>
                          <span className="manage-row__loc tabular">
                            {formatCoordinates(report.latitude, report.longitude)}
                          </span>
                        </span>
                        <StatusBadge status={report.status} />
                        <ChevronRight size={16} className="manage-row__chevron" aria-hidden />
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}

            {list.length > limit && (
              <button
                type="button"
                className="btn btn--secondary btn--sm manage-card__more"
                onClick={() => setLimit((n) => n + PAGE)}
              >
                Show {Math.min(PAGE, list.length - limit)} more
              </button>
            )}
          </section>

          <Notice tone="info" title="Status and severity stay separate">
            Changing workflow status does not confirm the AI category or preliminary severity. A Resolved report may
            still retain its original High AI suggestion. Statuses only move forward.
          </Notice>
        </div>

        <aside ref={panelRef} className="card status-panel" aria-label="Status change">
          {done ? (
            <div className="status-done">
              <Notice tone="success" title={`Status updated · ${shortReportId(done.report.report_id)}`}>
                {done.from} → {done.report.status}. Preliminary AI severity is unchanged.
              </Notice>
              <div className="status-done__actions">
                <Link to={`/reports/${done.report.report_id}`} className="btn btn--secondary btn--block">
                  Open report
                </Link>
                {nextInQueue && (
                  <button
                    type="button"
                    className="btn btn--primary btn--block"
                    onClick={() => select(nextInQueue.report_id)}
                  >
                    Next {done.from.toLowerCase()} report · {shortReportId(nextInQueue.report_id)}
                  </button>
                )}
              </div>
            </div>
          ) : selected ? (
            <StatusChangeForm
              report={selected}
              onDone={(updated) => setDone({ report: updated, from: selected.status })}
              onCancel={() => setSelectedId(null)}
            />
          ) : (
            <EmptyState icon={ListChecks} title="No report selected">
              Choose a report from the list to review and change its municipal status.
            </EmptyState>
          )}
        </aside>
      </div>
    </>
  );
}
