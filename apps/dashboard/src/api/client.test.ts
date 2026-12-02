import { describe, expect, it, vi } from 'vitest';
import { ApiError, MAX_PAGE_SIZE, STAFF_KEY_HEADER, createApiClient } from './client';
import type { Report } from '../lib/types';

const BASE_URL = 'http://api.test/';
const STAFF_KEY = 'test-staff-key';

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

const item = (n: number) => ({ report_id: `id-${n}` }) as Report;

describe('createApiClient', () => {
  it('calls /api/v1 with the staff key header', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json({ items: [], total: 0, limit: 1, offset: 0 }));
    await createApiClient(BASE_URL, STAFF_KEY, fetchMock).listReports({ status: 'Under Review', limit: 1 });

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/reports?status=Under+Review&limit=1');
    expect(init.headers[STAFF_KEY_HEADER]).toBe(STAFF_KEY);
  });

  it('sends a PATCH with only the new status', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json(item(1)));
    await createApiClient(BASE_URL, STAFF_KEY, fetchMock).updateStatus('id-1', 'Resolved');

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/reports/id-1/status');
    expect(init.method).toBe('PATCH');
    expect(JSON.parse(init.body)).toEqual({ status: 'Resolved' });
  });

  it('turns the contract error body into an ApiError', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(json({ error: { code: 'invalid_status_transition', message: 'Cannot move back.' } }, 409));

    const error = await createApiClient(BASE_URL, STAFF_KEY, fetchMock)
      .updateStatus('id-1', 'Submitted')
      .catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 409, code: 'invalid_status_transition', message: 'Cannot move back.' });
  });

  it('flags a wrong key as unauthorized', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json({ error: { code: 'unauthorized', message: 'Bad key.' } }, 401));
    const error = (await createApiClient(BASE_URL, 'wrong', fetchMock)
      .listReports()
      .catch((e: unknown) => e)) as ApiError;
    expect(error.isUnauthorized).toBe(true);
  });

  it('reports a network failure without leaking the key', async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError('Failed to fetch'));
    const error = (await createApiClient(BASE_URL, STAFF_KEY, fetchMock)
      .listReports()
      .catch((e: unknown) => e)) as ApiError;
    expect(error.code).toBe('network_error');
    expect(error.message).not.toContain(STAFF_KEY);
  });

  it('pages through every report at the maximum page size', async () => {
    const total = MAX_PAGE_SIZE + 3;
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      const offset = Number(new URL(url).searchParams.get('offset'));
      const count = Math.min(MAX_PAGE_SIZE, total - offset);
      return Promise.resolve(
        json({ items: Array.from({ length: count }, (_, i) => item(offset + i)), total, limit: MAX_PAGE_SIZE, offset }),
      );
    });

    const all = await createApiClient(BASE_URL, STAFF_KEY, fetchMock).listAllReports();
    expect(all).toHaveLength(total);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(new URL(fetchMock.mock.calls[1][0]).searchParams.get('offset')).toBe(String(MAX_PAGE_SIZE));
  });
});
