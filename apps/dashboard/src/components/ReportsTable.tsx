import { Link, useNavigate } from 'react-router-dom';
import { ArrowDown, ArrowUpRight } from 'lucide-react';
import type { Report } from '../lib/types';
import { categoryDisplayName, shortReportId, type SortMode } from '../lib/reports';
import { formatCoordinates, formatShortDate, formatTime } from '../lib/format';
import { SeverityBadge, StatusBadge } from './Badges';
import { ReportPhoto } from './ReportPhoto';
import './reports-table.css';

interface Props {
  reports: Report[];
  caption: string;
  density?: 'compact' | 'regular';
  sort?: SortMode;
  onSortChange?: (mode: SortMode) => void;
}

/** Municipal table rows: preliminary AI severity and municipal status always sit in separate columns. */
export function ReportsTable({ reports, caption, density = 'regular', sort = 'severity', onSortChange }: Props) {
  const navigate = useNavigate();

  const sortHeader = (mode: SortMode, label: string) => {
    const active = sort === mode;
    const content = (
      <>
        {label}
        {active && <ArrowDown size={11} strokeWidth={2.5} aria-hidden />}
      </>
    );
    if (!onSortChange) {
      return (
        <th scope="col" aria-sort={active ? 'descending' : undefined}>
          <span className="rt__th-inner">{content}</span>
        </th>
      );
    }
    return (
      <th scope="col" aria-sort={active ? 'descending' : 'none'}>
        <button type="button" className={`rt__sort ${active ? 'is-active' : ''}`} onClick={() => onSortChange(mode)}>
          {content}
        </button>
      </th>
    );
  };

  return (
    <div className="rt-scroll">
      <table className={`rt rt--${density}`}>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Report ID</th>
            <th scope="col">Photo</th>
            <th scope="col">Category</th>
            {sortHeader('severity', 'Prelim. severity')}
            <th scope="col">Location</th>
            {sortHeader('newest', 'Submitted')}
            <th scope="col">Status</th>
            <th scope="col">
              <span className="sr-only">Open</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {reports.map((report) => {
            const href = `/reports/${report.report_id}`;
            return (
              <tr
                key={report.report_id}
                className="rt__row"
                onClick={(event) => {
                  if ((event.target as HTMLElement).closest('a, button')) return;
                  navigate(href);
                }}
              >
                <td>
                  <Link className="id-link" to={href} title={report.report_id}>
                    {shortReportId(report.report_id)}
                  </Link>
                </td>
                <td>
                  <span className="thumb rt__thumb">
                    <ReportPhoto report={report} decorative />
                  </span>
                </td>
                <td>
                  {report.damage_category ? (
                    categoryDisplayName(report.damage_category)
                  ) : (
                    <span className="muted">—</span>
                  )}
                </td>
                <td>
                  <SeverityBadge severity={report.severity_label} />
                </td>
                <td className="rt__location tabular">{formatCoordinates(report.latitude, report.longitude)}</td>
                <td className="rt__date tabular">
                  <time dateTime={report.created_at}>
                    {formatShortDate(report.created_at)}
                    <br />
                    {formatTime(report.created_at)}
                  </time>
                </td>
                <td>
                  <StatusBadge status={report.status} />
                </td>
                <td className="rt__open">
                  <Link
                    to={href}
                    className="icon-button rt__open-link"
                    aria-label={`Open report ${shortReportId(report.report_id)}`}
                  >
                    <ArrowUpRight size={16} aria-hidden />
                  </Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
