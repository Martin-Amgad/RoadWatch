import type { ReactNode } from 'react';
import { CircleAlert, CircleCheck, Info } from 'lucide-react';

/** Vocabulary §9: AI result label, identical in the app and the dashboard. */
export const AI_RESULT_LABEL = 'Preliminary, image-based indicator. Not a professional engineering assessment.';

type Tone = 'warning' | 'danger' | 'success' | 'info';

const ICONS = { warning: Info, danger: CircleAlert, success: CircleCheck, info: Info } as const;

export function Notice({
  tone,
  title,
  children,
  className = '',
}: {
  tone: Tone;
  title: string;
  children?: ReactNode;
  className?: string;
}) {
  const Icon = ICONS[tone];
  return (
    <div className={`notice notice--${tone} ${className}`} role={tone === 'danger' ? 'alert' : undefined}>
      <Icon className="notice__icon" size={15} aria-hidden />
      <div>
        <strong className="notice__title">{title}</strong>
        {children && <p>{children}</p>}
      </div>
    </div>
  );
}
