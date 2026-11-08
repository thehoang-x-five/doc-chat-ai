// Adapted from DeepTutor web/components/learning/LearningCard.tsx (Apache-2.0).
// Modified: React Router/callback navigation, HSL tokens and compact TheDocAI scale.
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

export function LearningCard({ title, subtitle, icon, trailing, href, onClick, kind, active, actions }: {
  title: string; subtitle?: ReactNode; icon: ReactNode; trailing?: ReactNode;
  href?: string; onClick?: () => void; kind?: string;
  active?: boolean;
  actions?: ReactNode;
}) {
  const content = <><span className="learning-card-icon">{icon}</span><span className="learning-card-content"><span className="learning-card-title">{title}</span>{subtitle && <span className="learning-card-subtitle">{subtitle}</span>}</span>{trailing && <span className="learning-card-trailing">{trailing}</span>}</>;
  if (actions) return <div className="learning-card learning-card-with-actions" data-learning-record={kind} aria-current={active ? 'true' : undefined}>
    <button type="button" className="learning-card-open" onClick={onClick} aria-label={title}>{content}</button>
    {actions}
  </div>;
  return href ? <Link className="learning-card" to={href} data-learning-record={kind}>{content}</Link>
    : <button type="button" className="learning-card" onClick={onClick} data-learning-record={kind} aria-current={active ? 'true' : undefined}>{content}</button>;
}
