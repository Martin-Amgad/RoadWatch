import { describe, expect, it } from 'vitest';
import {
  NO_CATEGORY,
  categoriesIn,
  categoryDisplayName,
  computeStats,
  filterReports,
  groupByCluster,
  needsAttention,
  nextTransition,
  shortReportId,
  sortReports,
} from './reports';
import { KNOWN_DAMAGE_CATEGORIES, REPORT_STATUSES, type Report } from './types';

let sequence = 0;

/** A contract-shaped report item; every field can be overridden. */
function report(overrides: Partial<Report> = {}): Report {
  sequence += 1;
  const id = `${String(sequence).padStart(8, '0')}-0000-4000-8000-000000000000`;
  return {
    report_id: id,
    created_at: '2026-11-20T10:00:00Z',
    updated_at: '2026-11-20T10:00:00Z',
    image_url: null,
    latitude: 30.0444,
    longitude: 31.2357,
    description: null,
    damage_category: 'pothole',
    confidence: 0.8,
    detections: [],
    severity_label: 'Medium',
    severity_score: 0.5,
    status: 'Submitted',
    cluster_id: null,
    ...overrides,
  };
}

describe('sortReports', () => {
  it('orders by severity_score desc, then created_at desc (same as GET /reports)', () => {
    const lowOld = report({ severity_score: 0.2, created_at: '2026-11-01T00:00:00Z' });
    const highOld = report({ severity_score: 0.9, created_at: '2026-11-01T00:00:00Z' });
    const highNew = report({ severity_score: 0.9, created_at: '2026-11-05T00:00:00Z' });
    const none = report({ severity_score: 0, severity_label: 'None', damage_category: null });

    expect(sortReports([lowOld, none, highOld, highNew]).map((r) => r.report_id)).toEqual([
      highNew.report_id,
      highOld.report_id,
      lowOld.report_id,
      none.report_id,
    ]);
  });

  it('can sort newest first', () => {
    const a = report({ created_at: '2026-11-01T00:00:00Z', severity_score: 0.9 });
    const b = report({ created_at: '2026-11-02T00:00:00Z', severity_score: 0.1 });
    expect(sortReports([a, b], 'newest')[0]).toBe(b);
  });
});

describe('filterReports', () => {
  const pothole = report({ damage_category: 'pothole', severity_label: 'High', status: 'Submitted' });
  const crack = report({
    damage_category: 'alligator_crack',
    status: 'Under Review',
    description: 'Near the school gate',
  });
  const nothing = report({ damage_category: null, severity_label: 'None', status: 'Resolved' });
  const all = [pothole, crack, nothing];

  it('treats Open as every status except Resolved', () => {
    expect(filterReports(all, { status: 'Open' })).toEqual([pothole, crack]);
  });

  it('filters reports without a detection by the none category', () => {
    expect(filterReports(all, { category: NO_CATEGORY })).toEqual([nothing]);
  });

  it('matches the search against report ID and description', () => {
    expect(filterReports(all, { query: 'school' })).toEqual([crack]);
    expect(filterReports(all, { query: shortReportId(pothole.report_id) })).toEqual([pothole]);
  });

  it('combines category, severity and status', () => {
    expect(filterReports(all, { category: 'pothole', severity: 'High', status: 'Submitted' })).toEqual([pothole]);
    expect(filterReports(all, { category: 'pothole', status: 'Resolved' })).toEqual([]);
  });
});

describe('workflow', () => {
  it('only moves forward, one step at a time', () => {
    expect(nextTransition('Submitted')?.to).toBe('Under Review');
    expect(nextTransition('Under Review')?.to).toBe('Resolved');
  });

  it('has no transition after Resolved', () => {
    expect(nextTransition('Resolved')).toBeNull();
  });

  it('covers every contract status', () => {
    expect(REPORT_STATUSES).toEqual(['Submitted', 'Under Review', 'Resolved']);
  });
});

describe('groupByCluster', () => {
  it('groups by the backend cluster_id and drops singletons and unclustered reports', () => {
    const a = report({ cluster_id: 3, severity_score: 0.4 });
    const b = report({ cluster_id: 3, severity_score: 0.9, latitude: 30.0445 });
    const lone = report({ cluster_id: 7 });
    const free = report({ cluster_id: null });

    const groups = groupByCluster([a, b, lone, free]);
    expect(groups).toHaveLength(1);
    expect(groups[0].clusterId).toBe(3);
    expect(groups[0].reports).toEqual([b, a]);
    expect(groups[0].spreadM).toBeGreaterThan(5);
    expect(groups[0].spreadM).toBeLessThan(20);
  });

  it('lists the group with the most severe report first', () => {
    const low = [report({ cluster_id: 1, severity_score: 0.2 }), report({ cluster_id: 1, severity_score: 0.1 })];
    const high = [report({ cluster_id: 2, severity_score: 0.95 }), report({ cluster_id: 2, severity_score: 0.1 })];
    expect(groupByCluster([...low, ...high]).map((g) => g.clusterId)).toEqual([2, 1]);
  });
});

describe('display helpers', () => {
  it('builds category display names from the API strings', () => {
    expect(categoryDisplayName('pothole')).toBe('Pothole');
    expect(categoryDisplayName('alligator_crack')).toBe('Alligator crack');
    expect(categoryDisplayName('drainage_issues')).toBe('Drainage issues');
    expect(categoryDisplayName(null)).toBe('No AI detection');
  });

  it('lists known categories first and keeps unknown ones from the data', () => {
    const categories = categoriesIn([report({ damage_category: 'trash_pile' })], KNOWN_DAMAGE_CATEGORIES);
    expect(categories.slice(0, KNOWN_DAMAGE_CATEGORIES.length)).toEqual([...KNOWN_DAMAGE_CATEGORIES]);
    expect(categories).toContain('trash_pile');
  });

  it('shortens the UUID to its first block', () => {
    expect(shortReportId('b2c1d4a0-1234-4000-8000-000000000000')).toBe('b2c1d4a0');
  });
});

describe('overview', () => {
  it('counts statuses and unresolved High reports', () => {
    const stats = computeStats([
      report({ severity_label: 'High', status: 'Submitted' }),
      report({ severity_label: 'High', status: 'Resolved' }),
      report({ status: 'Under Review' }),
    ]);
    expect(stats).toMatchObject({ total: 3, awaitingReview: 1, underReview: 1, resolved: 1, highUnresolved: 1 });
  });

  it('puts the longest-waiting High report first', () => {
    const older = report({ severity_label: 'High', created_at: '2026-11-01T00:00:00Z' });
    const newer = report({ severity_label: 'High', created_at: '2026-11-10T00:00:00Z' });
    expect(needsAttention([newer, older])).toEqual([older, newer]);
  });
});
