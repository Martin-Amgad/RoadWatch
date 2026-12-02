import type { ReactNode } from 'react';
import { ClipboardList, type LucideIcon } from 'lucide-react';
import './empty-state.css';

/** Explain the state and offer a clear next action. */
export function EmptyState({
  title,
  children,
  action,
  icon: Icon = ClipboardList,
}: {
  title: string;
  children?: ReactNode;
  action?: ReactNode;
  icon?: LucideIcon;
}) {
  return (
    <div className="empty-state">
      <Icon className="empty-state__icon" size={28} strokeWidth={1.6} aria-hidden />
      <h3 className="empty-state__title">{title}</h3>
      {children && <p className="empty-state__body">{children}</p>}
      {action && <div className="empty-state__action">{action}</div>}
    </div>
  );
}
