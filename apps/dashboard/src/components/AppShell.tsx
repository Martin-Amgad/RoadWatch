import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { ClipboardList, Copy, Info, LayoutGrid, ListChecks, LogOut, RefreshCw } from 'lucide-react';
import { useReports } from '../state/ReportsContext';
import { useStaffSession } from '../state/StaffSession';
import { formatLongDate, formatTime } from '../lib/format';
import { AI_RESULT_LABEL } from './Notice';
import './app-shell.css';

const NAV = [
  { to: '/overview', label: 'Overview', icon: LayoutGrid },
  { to: '/reports', label: 'All reports', icon: ClipboardList },
  { to: '/duplicates', label: 'Potential duplicates', icon: Copy },
  { to: '/status', label: 'Status management', icon: ListChecks },
] as const;

function sectionFor(pathname: string) {
  return NAV.find((item) => pathname.startsWith(item.to))?.label ?? 'Overview';
}

function hostOf(url: string) {
  try {
    return new URL(url).host;
  } catch {
    return url;
  }
}

export function AppShell() {
  const { pathname } = useLocation();
  const { loading, error, reload, loadedAt } = useReports();
  const { apiBaseUrl, signOut } = useStaffSession();

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>

      <aside className="sidebar" aria-label="Primary">
        <div className="sidebar__brand">
          <span className="sidebar__logo" aria-hidden>
           <img 
  src="/logo.jpeg" 
  alt="RoadWatch Logo" 
  style={{ 
    width: '100%', 
    height: '100%', 
    objectFit: 'contain', // Ensures it doesn't stretch
    mixBlendMode: 'multiply' // (Optional) helps remove white backgrounds if it's a JPEG
  }} 
/>
          </span>
          <span className="sidebar__name">RoadWatch</span>
        </div>

        <div className="sidebar__workspace">
          <span className="sidebar__eyebrow">Municipal operations</span>
          <span className="sidebar__org" title={apiBaseUrl}>
            API · {hostOf(apiBaseUrl)}
          </span>
        </div>

        <nav className="sidebar__nav">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className="nav-item">
              <Icon size={16} strokeWidth={1.8} aria-hidden />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar__note">
          <Info size={15} className="sidebar__note-icon" aria-hidden />
          <strong>AI results are preliminary</strong>
          <span>{AI_RESULT_LABEL}</span>
        </div>
      </aside>

      <div className="shell__main">
        <header className="topbar">
          <p className="topbar__crumbs">
            <span>Road maintenance</span>
            <span aria-hidden>/</span>
            <span aria-current="page">{sectionFor(pathname)}</span>
          </p>
          <div className="topbar__meta">
            <span className="topbar__date">{formatLongDate(new Date())}</span>
            <span className="topbar__divider" aria-hidden />
            <button
              type="button"
              className="topbar__action"
              onClick={reload}
              disabled={loading}
              title={loadedAt ? `Last loaded at ${formatTime(loadedAt)}` : undefined}
            >
              <RefreshCw size={14} className={loading ? 'is-spinning' : undefined} aria-hidden />
              <span>{loading ? 'Loading...' : 'Refresh'}</span>
            </button>
            <span className="topbar__divider" aria-hidden />
            <span className="topbar__user">
              <span className="avatar" aria-hidden>
                ST
              </span>
              <span>Staff</span>
            </span>
            <button type="button" className="topbar__action" onClick={signOut}>
              <LogOut size={14} aria-hidden />
              <span>Sign out</span>
            </button>
          </div>
        </header>

        <main id="main" className="content" tabIndex={-1}>
          {error ? (
            <div className="load-error card" role="alert">
              <strong>Reports could not be loaded.</strong>
              <span className="muted">{error}</span>
              <button type="button" className="btn btn--secondary btn--sm" onClick={reload}>
                <RefreshCw size={14} aria-hidden /> Try again
              </button>
            </div>
          ) : (
            <div className={loading ? 'content__inner is-loading' : 'content__inner'} aria-busy={loading}>
              <Outlet />
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
