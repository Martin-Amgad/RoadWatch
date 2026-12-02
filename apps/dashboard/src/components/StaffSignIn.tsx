import { useId, useState, type FormEvent } from 'react';
import { KeyRound, Route } from 'lucide-react';
import { ApiError, createApiClient } from '../api/client';
import { Notice } from './Notice';
import './app-shell.css';
import './staff-sign-in.css';

/** Asks for the shared staff API key and checks it against a staff endpoint before accepting it. */
export function StaffSignIn({
  apiBaseUrl,
  expired,
  onSignedIn,
}: {
  apiBaseUrl: string;
  expired: boolean;
  onSignedIn: (staffKey: string) => void;
}) {
  const [staffKey, setStaffKey] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputId = useId();

  async function submit(event: FormEvent) {
    event.preventDefault();
    const key = staffKey.trim();
    if (!key) return;
    setPending(true);
    setError(null);
    try {
      await createApiClient(apiBaseUrl, key).listReports({ limit: 1 });
      onSignedIn(key);
    } catch (err) {
      setError(
        err instanceof ApiError && err.isUnauthorized
          ? 'That staff key was not accepted.'
          : err instanceof Error
            ? err.message
            : 'Sign-in failed.',
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="sign-in">
      <form className="sign-in__card card" onSubmit={submit}>
        <div className="sign-in__brand">
          <span className="sidebar__logo" aria-hidden>
            <Route size={18} strokeWidth={2.2} />
          </span>
          <span className="sidebar__name">RoadWatch</span>
        </div>
        <h1 className="sign-in__title">Municipal staff dashboard</h1>
        <p className="sign-in__copy">Enter the shared staff API key to review road-damage reports.</p>

        {!apiBaseUrl && (
          <Notice tone="danger" title="API address is not configured">
            Set VITE_API_BASE_URL in apps/dashboard/.env.local and restart the dashboard.
          </Notice>
        )}
        {expired && (
          <Notice tone="warning" title="Signed out">
            The API no longer accepts the staff key. Enter it again to continue.
          </Notice>
        )}

        <div>
          <label htmlFor={inputId} className="field-label">
            Staff API key
          </label>
          <div className="sign-in__field">
            <KeyRound size={15} className="sign-in__field-icon" aria-hidden />
            <input
              id={inputId}
              type="password"
              autoComplete="off"
              autoFocus
              value={staffKey}
              onChange={(event) => setStaffKey(event.target.value)}
              disabled={!apiBaseUrl}
            />
          </div>
          <p className="sign-in__hint">Kept in this tab's memory only. Reloading the page signs you out.</p>
        </div>

        {error && (
          <p className="sign-in__error" role="alert">
            {error}
          </p>
        )}

        <button
          type="submit"
          className="btn btn--primary btn--block btn--lg"
          disabled={pending || !apiBaseUrl || !staffKey.trim()}
        >
          {pending ? 'Checking...' : 'Sign in'}
        </button>
      </form>
    </main>
  );
}
