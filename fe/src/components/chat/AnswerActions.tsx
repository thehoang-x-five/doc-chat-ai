import { useState, type ReactNode } from 'react';
import { Check, Copy, FilePenLine } from 'lucide-react';
import { SpeakerButton } from './SpeakerButton';

export function AnswerActions({ content, vi, disabled = false, onNotebook, children }: {
  content: string; vi: boolean; disabled?: boolean; onNotebook?: (content: string) => void; children?: ReactNode;
}) {
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState(false);
  if (disabled || !content.trim()) return null;
  return <><div data-answer-actions className="mt-1 flex min-h-8 flex-wrap items-center gap-1">
    <button type="button" className="workspace-icon-button" disabled={disabled || !content.trim()} aria-label={vi ? 'Sao chép trả lời' : 'Copy reply'} title={vi ? 'Sao chép trả lời' : 'Copy reply'} onClick={() => {
      void navigator.clipboard.writeText(content).then(() => { setCopied(true); setError(false); }).catch(() => setError(true));
    }}>{copied ? <Check size={14} /> : <Copy size={14} />}</button>
    <SpeakerButton content={content} disabled={disabled} />
    {onNotebook && <button type="button" data-answer-to-notebook className="workspace-icon-button" disabled={disabled || !content.trim()} onClick={() => onNotebook(content)} title={vi ? 'Viết vào Sổ tay' : 'Write to notebook'} aria-label={vi ? 'Viết vào Sổ tay' : 'Write to notebook'}><FilePenLine size={15} strokeWidth={1.6} /></button>}
    {children}
  </div>{error && <p role="alert" className="text-xs text-destructive">{vi ? 'Không thể sao chép.' : 'Could not copy.'}</p>}</>;
}
