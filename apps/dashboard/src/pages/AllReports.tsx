import { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { ArrowDownWideNarrow, SearchX } from 'lucide-react';
import { useReports } from '../state/ReportsContext';
import {
  NO_CATEGORY,
  categoriesIn,
  categoryDisplayName,
  filterReports,
  sortReports,
  type SortMode,
  type StatusFilter,
} from '../lib/reports';
import { KNOWN_DAMAGE_CATEGORIES, REPORT_STATUSES, SEVERITY_LABELS, type SeverityLabel } from '../lib/types';
import { pluralize } from '../lib/format';
import { FilterSelect, Pagination, SearchField } from '../components/Controls';
import { ReportsTable } from '../components/ReportsTable';
import { EmptyState } from '../components/EmptyState';
import { NO_DETECTION_BADGE } from '../components/Badges';
import { Notice } from '../components/Notice';
import './pages.css';

const PAGE_SIZE = 10;

const SEVERITY_OPTIONS = [
  { value: 'All' as const, label: 'All' },
  ...SEVERITY_LABELS.map((s) => ({ value: s, label: s === 'None' ? NO_DETECTION_BADGE : s })),
];
const STATUS_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: 'All', label: 'All' },
  { value: 'Open', label: 'Open (not resolved)' },
  ...REPORT_STATUSES.map((s) => ({ value: s, label: s })),
];

const oneOf = <T extends string>(options: readonly { value: T }[], value: string | null, fallback: T): T =>
  options.some((o) => o.value === value) ? (value as T) : fallback;

export function AllReportsPage() {
  const { reports, loading } = useReports();
  const [params, setParams] = useSearchParams();

  const categoryOptions = useMemo(
    () => [
      { value: 'All', label: 'All' },
      ...categoriesIn(reports, KNOWN_DAMAGE_CATEGORIES).map((c) => ({ value: c, label: categoryDisplayName(c) })),
      { value: NO_CATEGORY, label: NO_DETECTION_BADGE },
    ],
    [reports],
  );

  const query = params.get('q') ?? '';
  const category = oneOf<string>(categoryOptions, params.get('category'), 'All');
  const severity = oneOf<SeverityLabel | 'All'>(SEVERITY_OPTIONS, params.get('severity'), 'All');
  const status = oneOf<StatusFilter>(STATUS_OPTIONS, params.get('status'), 'All');
  const sort: SortMode = params.get('sort') === 'newest' ? 'newest' : 'severity';

  const filtered = useMemo(
    () => sortReports(filterReports(reports, { query, category, severity, status }), sort),
    [reports, query, category, severity, status, sort],
  );

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const page = Math.min(pageCount, Math.max(1, Number(params.get('page')) || 1));
  const start = (page - 1) * PAGE_SIZE;
  const visible = filtered.slice(start, start + PAGE_SIZE);
  const hasFilters = Boolean(query) || category !== 'All' || severity !== 'All' || status !== 'All';

  /** Update URL params; anything other than paging resets to page 1. */
  function update(changes: Record<string, string | null>) {
    // Start from the live URL: React Router's functional setter can see stale params when
    // two changes land before a re-render, which would drop the first change.
    const next = new URLSearchParams(window.location.search);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null || value === '' || value === 'All' || (key === 'sort' && value === 'severity'))
        next.delete(key);
      else next.set(key, value);
    }
    if (!('page' in changes)) next.delete('page');
    if (next.get('page') === '1') next.delete('page');
    setParams(next, { replace: 'q' in changes });
  }

  const clearFilters = () => update({ q: null, category: null, severity: null, status: null });

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">All reports</h1>
        <p className="page-subtitle">Find, compare and open individual road-damage reports.</p>
      </header>

      <div className="toolbar" role="search">
        <SearchField
          label="Search reports"
          placeholder="Search report ID or description"
          value={query}
          onChange={(value) => update({ q: value })}
        />
        <FilterSelect
          label="Category"
          value={category}
          options={categoryOptions}
          onChange={(v) => update({ category: v })}
        />
        <FilterSelect
          label="Severity"
          value={severity}
          options={SEVERITY_OPTIONS}
          onChange={(v) => update({ severity: v })}
        />
        <FilterSelect label="Status" value={status} options={STATUS_OPTIONS} onChange={(v) => update({ status: v })} />
      </div>

      <div className="list-meta">
        <p className="list-meta__count" aria-live="polite">
          {pluralize(filtered.length, 'report')}
          {filtered.length > 0 && (
            <>
              {' '}
              · showing {start + 1}-{start + visible.length}
            </>
          )}
          {hasFilters && (
            <>
              {' · '}
              <button type="button" className="text-link" onClick={clearFilters}>
                Clear filters
              </button>
            </>
          )}
        </p>
        <button
          type="button"
          className="sort-toggle"
          onClick={() => update({ sort: sort === 'severity' ? 'newest' : 'severity' })}
          aria-label={`Sorted ${sort === 'severity' ? 'by severity, then newest' : 'by newest'}. Change sort order.`}
        >
          <ArrowDownWideNarrow size={14} aria-hidden />
          {sort === 'severity' ? (
            <>
              <strong>Severity first: High → Medium → Low</strong>
              <span>Then newest</span>
            </>
          ) : (
            <strong>Newest first</strong>
          )}
        </button>
      </div>

      <section className="card card--flush" aria-label="Reports">
        {visible.length > 0 ? (
          <ReportsTable
            reports={visible}
            caption={`Reports ${start + 1} to ${start + visible.length} of ${filtered.length}`}
            sort={sort}
            onSortChange={(mode) => update({ sort: mode })}
          />
        ) : loading ? (
          <div className="table-skeleton" aria-hidden>
            {Array.from({ length: 6 }, (_, i) => (
              <span key={i} className="skeleton" />
            ))}
          </div>
        ) : (
          <EmptyState
            icon={SearchX}
            title={reports.length === 0 ? 'No reports yet' : 'No matching reports'}
            action={
              hasFilters && (
                <button type="button" className="btn btn--primary" onClick={clearFilters}>
                  Clear filters
                </button>
              )
            }
          >
            {reports.length === 0
              ? 'Citizen reports will appear here as soon as they are submitted.'
              : 'Try another report ID or description, or clear the filters.'}
          </EmptyState>
        )}

        <div className="table-footer">
          <span className="muted tabular">
            {filtered.length > 0
              ? `${start + 1}-${start + visible.length} of ${pluralize(filtered.length, 'report')}`
              : '0 reports'}
          </span>
          <Pagination page={page} pageCount={pageCount} onChange={(p) => update({ page: String(p) })} />
        </div>
      </section>

      <Notice tone="info" title="Two different signals" className="page-notice">
        Preliminary severity is an AI suggestion about visible damage. Submitted, Under Review and Resolved describe the
        municipal workflow, not engineering risk.
      </Notice>
    </>
  );
}
