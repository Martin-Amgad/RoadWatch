import { useState } from 'react';
import { ImageOff } from 'lucide-react';
import type { Report } from '../lib/types';
import { categoryDisplayName } from '../lib/reports';

/**
 * Citizen photograph from the backend's signed `image_url`. The URL is null when the
 * image cannot be resolved and expires after one hour, so both cases show a placeholder.
 */
export function ReportPhoto({ report, decorative = false }: { report: Report; decorative?: boolean }) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const url = report.image_url;

  if (!url || failedUrl === url) {
    return (
      <span
        className="photo-missing"
        role={decorative ? undefined : 'img'}
        aria-label={decorative ? undefined : 'Photo unavailable'}
      >
        <ImageOff size={16} aria-hidden />
      </span>
    );
  }

  return (
    <img
      src={url}
      alt={decorative ? '' : `Citizen photograph: ${categoryDisplayName(report.damage_category)}`}
      loading="lazy"
      decoding="async"
      onError={() => setFailedUrl(url)}
    />
  );
}
