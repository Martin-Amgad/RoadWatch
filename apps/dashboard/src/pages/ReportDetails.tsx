import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowUpRight, ClipboardCheck, ExternalLink, FileQuestion } from 'lucide-react';
import { ApiError } from '../api/client';
import { useReports } from '../state/ReportsContext';
import { categoryDisplayName, distanceBetween, nextTransition, shortReportId } from '../lib/reports';
import type { ReportDetail } from '../lib/types';
import { formatCoordinates, formatDateTime, formatDistance, formatLongDateTime, formatPercent } from '../lib/format';
import { SeverityBadge, StatusBadge } from '../components/Badges';
import { ReportPhoto } from '../components/ReportPhoto';
import { AI_RESULT_LABEL, Notice } from '../components/Notice';
import { EmptyState } from '../components/EmptyState';
import { StatusDialog } from '../components/StatusChange';
import './pages.css';

/** Opens the reported point on OpenStreetMap in a new tab (no map is embedded in the MVP). */
const OPENSTREETMAP_URL = 'https://www.openstreetmap.org/';
const OPENSTREETMAP_ZOOM = 18;

const mapLink = (latitude: number, longitude: number) =>
  `${OPENSTREETMAP_URL}?mlat=${latitude}&mlon=${longitude}#map=${OPENSTREETMAP_ZOOM}/${latitude}/${longitude}`;

/** Result of `GET /reports/{report_id}`, tagged with the ID it belongs to. */
type DetailResult =
  | { reportId: string; kind: 'loaded'; detail: ReportDetail }
  | { reportId: string; kind: 'not_found' }
  | { reportId: string; kind: 'error'; message: string };

const NOT_FOUND_CODES = new Set(['not_found', 'invalid_request']);

export function ReportDetailsPage() {
  const { reportId = '' } = useParams();
  const { byId, getReport } = useReports();
  const listed = byId.get(reportId);
  const [result, setResult] = useState<DetailResult | null>(null);
  const [confirming, setConfirming] = useState(false);

  // Always fetch the detail endpoint: it returns cluster_mates and fresh signed image URLs.
  useEffect(() => {
    let cancelled = false;
    getReport(reportId)
      .then((detail) => !cancelled && setResult({ reportId, kind: 'loaded', detail }))
      .catch((err: unknown) => {
        if (cancelled) return;
        if (err instanceof ApiError && NOT_FOUND_CODES.has(err.code)) setResult({ reportId, kind: 'not_found' });
        else setResult({ reportId, kind: 'error', message: err instanceof Error ? err.message : 'Unknown error.' });
      });
    return () => {
      cancelled = true;
    };
  }, [reportId, getReport]);

  // A result for a previous report ID is ignored until the new one arrives.
  const current = result?.reportId === reportId ? result : null;
  const detail = current?.kind === 'loaded' ? current.detail : null;
  const notFound = current?.kind === 'not_found';
  const loadError = current?.kind === 'error' ? current.message : null;

  // The list copy updates instantly after a status change; the detail adds cluster mates.
  const report = listed && detail ? { ...detail, ...listed } : (detail ?? listed);

  if (notFound) {
    return (
      <div className="card">
        <EmptyState
          icon={FileQuestion}
          title="Report not found"
          action={
            <Link to="/reports" className="btn btn--primary">
              Back to all reports
            </Link>
          }
        >
          There is no report with ID "{reportId}".
        </EmptyState>
      </div>
    );
  }

  if (!report) {
    if (loadError) {
      return (
        <div className="card load-error" role="alert">
          <strong>The report could not be loaded.</strong>
          <span className="muted">{loadError}</span>
        </div>
      );
    }
    return <div className="details-skeleton skeleton" aria-label="Loading report" />;
  }

  const transition = nextTransition(report.status);
  const mates = detail?.cluster_mates ?? [];

  return (
    <>
      <header className="page-header">
        <h1 className="page-title">Report {shortReportId(report.report_id)}</h1>
        <p className="page-subtitle">
          <Link to="/reports">All reports</Link> / Report details · Submitted {formatLongDateTime(report.created_at)}
        </p>
        <p className="page-subtitle page-subtitle--id">
          ID <code>{report.report_id}</code>
        </p>
      </header>

      <div className="details-grid">
        <div className="details-main">
          <figure className="details-photo">
            <div className="details-photo__frame">
  {report.image_url ? (
    <img 
      src={report.image_url} 
      alt="YOLO Detection" 
      style={{ 
        width: '100%', 
        height: '100%', 
        objectFit: 'contain', /* Shows the full image without cropping */
        backgroundColor: '#f3f4f6' 
      }} 
    />
  ) : (
    <span className="photo-missing">No Image</span>
  )}
</div>
            <figcaption>Original citizen photograph · {formatDateTime(report.created_at)}</figcaption>
          </figure>

          <section className="card" aria-labelledby="ai-title">
            <h2 id="ai-title" className="card__title">
              Preliminary AI analysis
            </h2>
            <dl className="ai-grid">
              <div>
                <dt>Suggested category</dt>
                <dd>{categoryDisplayName(report.damage_category)}</dd>
              </div>
              <div>
                <dt>AI confidence</dt>
                <dd className="tabular">{report.damage_category ? formatPercent(report.confidence) : '—'}</dd>
              </div>
              <div>
                <dt>Severity score</dt>
                <dd className="tabular">{report.severity_score.toFixed(2)}</dd>
              </div>
              <div>
                <dt>Preliminary AI severity</dt>
                <dd>
                  <SeverityBadge severity={report.severity_label} />
                </dd>
              </div>
            </dl>
            <Notice tone="warning" title="Requires municipal review">
              {AI_RESULT_LABEL} Municipal staff review every report.
            </Notice>
            {report.detections.length > 1 && (
              <p className="detections-note">
                {report.detections.length} detections in this photo:{' '}
                {report.detections
                  .map((d) => `${categoryDisplayName(d.class_name)} ${formatPercent(d.confidence)}`)
                  .join(', ')}
                .
              </p>
            )}
          </section>

          <section className="card" aria-labelledby="desc-title">
            <h2 id="desc-title" className="card__title">
              Citizen description
            </h2>
            {report.description ? (
              <blockquote className="citizen-quote">"{report.description}"</blockquote>
            ) : (
              <p className="citizen-quote muted">The citizen did not add a description.</p>
            )}
          </section>
        </div>

        <aside className="details-side" aria-label="Report actions and context">
          <section className="card" aria-labelledby="workflow-title">
            <h2 id="workflow-title" className="card__title">
              Municipal workflow
            </h2>
            <div className="workflow-row">
              <span className="muted">Current status</span>
              <StatusBadge status={report.status} />
            </div>
            {transition ? (
              <>
                <button type="button" className="btn btn--primary btn--block" onClick={() => setConfirming(true)}>
                  <ClipboardCheck size={16} aria-hidden />
                  {transition.action}
                </button>
                <p className="workflow-hint">{transition.hint}</p>
              </>
            ) : (
              <p className="workflow-hint">Resolved is the final status. The report stays accessible.</p>
            )}
            <p className="workflow-hint">Last updated {formatDateTime(report.updated_at)}</p>
          </section>

          <section className="card" aria-labelledby="location-title">
            <h2 id="location-title" className="card__title">
              Reported location
            </h2>
            <p className="location-name tabular">{formatCoordinates(report.latitude, report.longitude)}</p>
            <p className="location-meta">GPS coordinates from the citizen's phone (WGS84).</p>
            <a
              className="text-link location-link"
              href={mapLink(report.latitude, report.longitude)}
              target="_blank"
              rel="noreferrer noopener"
            >
              Open in OpenStreetMap <ExternalLink size={12} aria-hidden />
            </a>
          </section>

          {mates.length > 0 && (
            <section className="card" aria-labelledby="dup-title">
              <div className="card__header">
                <h2 id="dup-title" className="card__title">
                  Potential duplicate
                </h2>
                <Link className="text-link" to={`/duplicates#group-${report.cluster_id}`}>
                  View group →
                </Link>
              </div>
              <ul className="nearby-list">
                {mates.map((other) => (
                  <li key={other.report_id} className="nearby-item">
                    <span className="thumb nearby-item__thumb">
                      <ReportPhoto report={other} decorative />
                    </span>
                    <div>
                      <Link to={`/reports/${other.report_id}`} className="id-link nearby-item__id">
                        {shortReportId(other.report_id)} <ArrowUpRight size={12} aria-hidden />
                      </Link>
                      <p className="muted nearby-item__meta">
                        {categoryDisplayName(other.damage_category)} · {formatDistance(distanceBetween(report, other))}{' '}
                        away
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
              <p className="nearby-note">
                Nearby does not mean the same damage. Open and review the original individually.
              </p>
            </section>
          )}
        </aside>
      </div>

      <StatusDialog report={report} open={confirming} onClose={() => setConfirming(false)} />
    </>
  );
}
