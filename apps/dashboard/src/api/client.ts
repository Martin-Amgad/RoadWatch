/**
 * Client for the RoadWatch FastAPI backend (docs/api/contract.md, base path /api/v1).
 *
 * Staff endpoints need the shared key in the `X-API-Key` header. The key is passed in
 * by the caller and never written to storage (AGENTS.md rule 11: session memory only).
 */
import type { ErrorBody, Report, ReportDetail, ReportPage, ReportStatus } from '../lib/types';

export const API_PREFIX = '/api/v1';
export const STAFF_KEY_HEADER = 'X-API-Key';
/** Contract §2: list page size maximum. */
export const MAX_PAGE_SIZE = 200;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }

  get isUnauthorized() {
    return this.code === 'unauthorized' || this.status === 401;
  }
}

export interface ReportListQuery {
  category?: string;
  status?: ReportStatus;
  limit?: number;
  offset?: number;
}

export interface ApiClient {
  health(): Promise<{ status: string; model_version: string }>;
  listReports(query?: ReportListQuery): Promise<ReportPage>;
  listAllReports(): Promise<Report[]>;
  getReport(reportId: string): Promise<ReportDetail>;
  updateStatus(reportId: string, status: ReportStatus): Promise<Report>;
}

type Fetch = typeof fetch;

async function toApiError(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as Partial<ErrorBody>;
    if (body?.error?.code) return new ApiError(response.status, body.error.code, body.error.message);
  } catch {
    /* body was not JSON — fall through */
  }
  return new ApiError(response.status, 'internal_error', response.statusText || 'Unexpected server response.');
}

export function createApiClient(baseUrl: string, staffKey: string, fetchImpl: Fetch = fetch): ApiClient {
  const root = `${baseUrl.replace(/\/+$/, '')}${API_PREFIX}`;

  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    let response: Response;
    try {
      response = await fetchImpl(`${root}${path}`, {
        ...init,
        headers: {
          Accept: 'application/json',
          ...(init.body ? { 'Content-Type': 'application/json' } : {}),
          [STAFF_KEY_HEADER]: staffKey,
          ...init.headers,
        },
      });
    } catch {
      throw new ApiError(0, 'network_error', `Cannot reach the RoadWatch API at ${baseUrl}.`);
    }
    if (!response.ok) throw await toApiError(response);
    return (await response.json()) as T;
  }

  async function listReports(query: ReportListQuery = {}): Promise<ReportPage> {
    const params = new URLSearchParams();
    if (query.category) params.set('category', query.category);
    if (query.status) params.set('status', query.status);
    if (query.limit !== undefined) params.set('limit', String(query.limit));
    if (query.offset !== undefined) params.set('offset', String(query.offset));
    const search = params.toString();
    return request<ReportPage>(`/reports${search ? `?${search}` : ''}`);
  }

  return {
    health: () => request('/health'),
    listReports,
    /** Pages through `GET /reports` at the maximum page size until `total` is reached. */
    async listAllReports() {
      const all: Report[] = [];
      for (let offset = 0; ; offset += MAX_PAGE_SIZE) {
        const page = await listReports({ limit: MAX_PAGE_SIZE, offset });
        all.push(...page.items);
        if (page.items.length === 0 || all.length >= page.total) return all;
      }
    },
    getReport: (reportId) => request<ReportDetail>(`/reports/${encodeURIComponent(reportId)}`),
    updateStatus: (reportId, status) =>
      request<Report>(`/reports/${encodeURIComponent(reportId)}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
  };
}

/** Configured backend origin, e.g. http://localhost:8000. */
export const configuredApiBaseUrl = (): string => import.meta.env.VITE_API_BASE_URL?.trim() ?? '';
