import { useEffect, useId, useRef, useState, type FormEvent } from 'react';
import { ArrowRight, X } from 'lucide-react';
import { ApiError } from '../api/client';
import type { Report } from '../lib/types';
import { nextTransition, shortReportId } from '../lib/reports';
import { formatCoordinates } from '../lib/format';
import { useReports } from '../state/ReportsContext';
import { useToast } from '../state/ToastContext';
import { StatusBadge } from './Badges';
import './status-change.css';

interface FormProps {
  report: Report;
  onDone: (updated: Report) => void;
  onCancel: () => void;
  /** Focus the confirm button when the form opens. */
  autoFocus?: boolean;
}

function describeError(err: unknown): string {
  if (err instanceof ApiError && err.code === 'invalid_status_transition') {
    return "Someone else already changed this report's status. The latest status has been loaded.";
  }
  return err instanceof Error ? err.message : 'The status could not be changed.';
}

// Confirm form for PATCH /reports/{id}/status. Only the status changes, never the severity.
export function StatusChangeForm({ report, onDone, onCancel, autoFocus = false }: FormProps) {
  const { changeStatus, getReport } = useReports();
  const { notify } = useToast();
  const transition = nextTransition(report.status);
  const [pending, setPending] = useState(false);
  // Tagged with the report it belongs to, so choosing another report hides it. It stays visible
  // after a 409 refresh, which changes this report's status.
  const [failure, setFailure] = useState<{ reportId: string; message: string } | null>(null);
  const error = failure?.reportId === report.report_id ? failure.message : null;
  const titleId = useId();
  const confirmRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (autoFocus) confirmRef.current?.focus();
  }, [report.report_id, report.status, autoFocus]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!transition) return;
    setPending(true);
    setFailure(null);
    try {
      const updated = await changeStatus(report.report_id, transition.to);
      notify({
        tone: 'success',
        title: `Report ${shortReportId(report.report_id)} is now ${updated.status}`,
        body: 'Preliminary AI severity is unchanged.',
      });
      onDone(updated);
    } catch (err) {
      setFailure({ reportId: report.report_id, message: describeError(err) });
      if (err instanceof ApiError && err.code === 'invalid_status_transition') {
        await getReport(report.report_id).catch(() => undefined);
      }
    } finally {
      setPending(false);
    }
  }

  return (
    <form className="status-form" onSubmit={submit} aria-labelledby={titleId}>
      <div className="status-form__head">
        <h2 id={titleId} className="status-form__title">
          Confirm status change
        </h2>
        <button type="button" className="icon-button" onClick={onCancel} aria-label="Close">
          <X size={16} aria-hidden />
        </button>
      </div>

      <p className="status-form__subject">
        Report {shortReportId(report.report_id)} · {formatCoordinates(report.latitude, report.longitude)}
      </p>

      {transition ? (
        <>
          <div className="status-form__transition" aria-label={`From ${transition.from} to ${transition.to}`}>
            <StatusBadge status={transition.from} />
            <ArrowRight size={14} className="status-form__arrow" aria-hidden />
            <StatusBadge status={transition.to} />
          </div>
          <p className="status-form__copy">
            {transition.hint} Statuses only move forward, so this step cannot be undone from the dashboard.
          </p>
        </>
      ) : (
        <p className="status-form__copy">
          This report is <strong>Resolved</strong>, the final status. It stays accessible and cannot be moved back.
        </p>
      )}

      {error && (
        <p className="status-form__error" role="alert">
          {error}
        </p>
      )}

      <div className="status-form__actions">
        {transition && (
          <button ref={confirmRef} type="submit" className="btn btn--primary btn--block btn--lg" disabled={pending}>
            {pending ? 'Saving...' : `Confirm · ${transition.action}`}
          </button>
        )}
        <button type="button" className="btn btn--secondary btn--block btn--lg" onClick={onCancel} disabled={pending}>
          {transition ? 'Cancel' : 'Close'}
        </button>
      </div>
    </form>
  );
}

/** Modal wrapper around the confirmation form (used from Report details). */
export function StatusDialog({ report, open, onClose }: { report: Report; open: boolean; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="status-dialog"
      onClose={onClose}
      onClick={(event) => {
        if (event.target === ref.current) onClose();
      }}
    >
      {open && <StatusChangeForm report={report} onDone={onClose} onCancel={onClose} autoFocus />}
    </dialog>
  );
}
