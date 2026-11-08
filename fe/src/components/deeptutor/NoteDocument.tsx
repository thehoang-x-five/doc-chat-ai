// Adapted from DeepTutor NoteWorkspace.tsx / NotePageHead.tsx (Apache-2.0).
import { useCallback, useLayoutEffect, useRef, type ReactNode } from 'react';
import { useI18n } from '@/lib/i18n';
import styles from './workspace.module.css';

export function NoteDocument({ title, onTitle, disabled, tools, decorations, children }: {
  title: string; onTitle: (title: string) => void; disabled: boolean; tools: ReactNode; decorations?: ReactNode; children: ReactNode;
}) {
  const { language } = useI18n();
  const heading = useRef<HTMLTextAreaElement>(null);
  const resizeTitle = useCallback(() => {
    if (!heading.current) return;
    heading.current.style.height = '0px';
    heading.current.style.height = `${heading.current.scrollHeight}px`;
  }, []);
  useLayoutEffect(() => resizeTitle(), [title, resizeTitle]);
  useLayoutEffect(() => {
    const element = heading.current;
    if (!element) return;
    let width = element.getBoundingClientRect().width;
    let mounted = true;
    const observer = new ResizeObserver(entries => {
      const nextWidth = entries[0]?.contentRect.width;
      if (nextWidth !== undefined && nextWidth !== width) {
        width = nextWidth;
        resizeTitle();
      }
    });
    observer.observe(element);
    void document.fonts.ready.then(() => { if (mounted) resizeTitle(); });
    return () => { mounted = false; observer.disconnect(); };
  }, [resizeTitle]);
  return <div className={styles.noteDocument} data-tutor-note>
    <div className={styles.noteTools}>{tools}</div>
    {decorations}
    <div className={styles.noteHead}>
      <textarea ref={heading} data-note-title value={title} rows={1} disabled={disabled}
        aria-label={language === 'vi' ? 'Tiêu đề ghi chú' : 'Note title'} placeholder={language === 'vi' ? 'Không có tiêu đề' : 'Untitled'}
        className={styles.noteTitle} onChange={event => onTitle(event.target.value.replace(/[\r\n]+/g, ' '))}
        onKeyDown={event => { if (event.key === 'Enter') { event.preventDefault(); heading.current?.closest('[data-tutor-note]')?.querySelector<HTMLElement>('[contenteditable=true]')?.focus(); } }} />
    </div>
    <div className={`${styles.noteBody} note-paper`}>{children}</div>
  </div>;
}
