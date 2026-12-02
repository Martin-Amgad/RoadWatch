import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { ApiError, type ApiClient } from '../api/client';
import type { Report, ReportDetail, ReportStatus } from '../lib/types';

interface ReportsState {
  reports: Report[];
  byId: ReadonlyMap<string, Report>;
  loading: boolean;
  error: string | null;
  /** When the list was last loaded from the API. */
  loadedAt: Date | null;
  reload: () => void;
  getReport: (reportId: string) => Promise<ReportDetail>;
  changeStatus: (reportId: string, to: ReportStatus) => Promise<Report>;
}

const ReportsContext = createContext<ReportsState | null>(null);

/**
 * Loads every report once (the API pages at 200) so the overview counts, filters and
 * potential-duplicate groups all work from the same list. `onUnauthorized` signs the
 * staff member out when the key stops being accepted.
 */
export function ReportsProvider({
  client,
  onUnauthorized,
  children,
}: {
  client: ApiClient;
  onUnauthorized: () => void;
  children: ReactNode;
}) {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [loadedAt, setLoadedAt] = useState<Date | null>(null);
  const [attempt, setAttempt] = useState(0);

  const handleError = useCallback(
    (err: unknown) => {
      if (err instanceof ApiError && err.isUnauthorized) onUnauthorized();
      return err instanceof Error ? err.message : 'Something went wrong.';
    },
    [onUnauthorized],
  );

  // `loading` starts true and `reload` sets it again, so the effect only syncs with the API.
  useEffect(() => {
    let cancelled = false;
    client
      .listAllReports()
      .then((items) => {
        if (cancelled) return;
        setReports(items);
        setLoadedAt(new Date());
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(handleError(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [client, attempt, handleError]);

  const replace = useCallback((updated: Report) => {
    setReports((current) => current.map((r) => (r.report_id === updated.report_id ? { ...r, ...updated } : r)));
  }, []);

  const getReport = useCallback(
    async (reportId: string) => {
      try {
        const detail = await client.getReport(reportId);
        replace(detail);
        return detail;
      } catch (err) {
        handleError(err);
        throw err;
      }
    },
    [client, replace, handleError],
  );

  const changeStatus = useCallback(
    async (reportId: string, to: ReportStatus) => {
      try {
        const updated = await client.updateStatus(reportId, to);
        replace(updated);
        return updated;
      } catch (err) {
        handleError(err);
        throw err;
      }
    },
    [client, replace, handleError],
  );

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    setAttempt((n) => n + 1);
  }, []);

  const value = useMemo<ReportsState>(
    () => ({
      reports,
      byId: new Map(reports.map((r) => [r.report_id, r])),
      loading,
      error,
      loadedAt,
      reload,
      getReport,
      changeStatus,
    }),
    [reports, loading, error, loadedAt, reload, getReport, changeStatus],
  );

  return <ReportsContext.Provider value={value}>{children}</ReportsContext.Provider>;
}

export function useReports(): ReportsState {
  const ctx = useContext(ReportsContext);
  if (!ctx) throw new Error('useReports must be used inside <ReportsProvider>.');
  return ctx;
}
