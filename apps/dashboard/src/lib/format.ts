const LOCALE = 'en-GB';

const longDate = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'long', year: 'numeric' });
const time = new Intl.DateTimeFormat(LOCALE, { hour: '2-digit', minute: '2-digit', hour12: false });
// Fixed three-letter months: newer ICU data renders en-GB September as "Sept".
const SHORT_MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const toDate = (value: string | Date) => (value instanceof Date ? value : new Date(value));

/** "25 October 2026" */
export const formatLongDate = (value: string | Date) => longDate.format(toDate(value));

/** "25 Oct 2026" */
export function formatShortDate(value: string | Date) {
  const date = toDate(value);
  return `${date.getDate()} ${SHORT_MONTHS[date.getMonth()]} ${date.getFullYear()}`;
}

/** "09:42" */
export const formatTime = (value: string | Date) => time.format(toDate(value));

/** "25 Oct 2026, 09:42" */
export const formatDateTime = (value: string | Date) => `${formatShortDate(value)}, ${formatTime(value)}`;

/** "25 October 2026 at 09:42" */
export const formatLongDateTime = (value: string | Date) => `${formatLongDate(value)} at ${formatTime(value)}`;

const sameDay = (a: Date, b: Date) =>
  a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();

/** "Today, 09:28", "Yesterday, 16:10" or "22 Oct 2026, 11:07" relative to `now`. */
export function formatRelativeDay(value: string | Date, now: Date): string {
  const date = toDate(value);
  if (sameDay(date, now)) return `Today, ${formatTime(date)}`;
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  if (sameDay(date, yesterday)) return `Yesterday, ${formatTime(date)}`;
  return formatDateTime(date);
}

export const formatPercent = (fraction: number) => `${Math.round(fraction * 100)}%`;

const COORDINATE_DECIMALS = 5;

export const formatCoord = (value: number) => value.toFixed(COORDINATE_DECIMALS);

/** "30.04440, 31.23570" — latitude first, matching the JSON field order. */
export const formatCoordinates = (latitude: number, longitude: number) =>
  `${formatCoord(latitude)}, ${formatCoord(longitude)}`;

/** Rounded distance for UI copy: "18 m", "65 m", "1.2 km". */
export function formatDistance(meters: number): string {
  if (meters >= 1000) return `${(meters / 1000).toFixed(1)} km`;
  return `${Math.max(1, Math.round(meters))} m`;
}

export const pluralize = (count: number, singular: string, plural = `${singular}s`) =>
  `${count} ${count === 1 ? singular : plural}`;
