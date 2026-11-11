// Adapted from DeepTutor ChatComposer.tsx / ChatComposer.module.css (Apache-2.0).
// Business actions are supplied by TheDocAI; no upstream transport/store is used.
import { useLayoutEffect, useRef, type ReactNode, type KeyboardEventHandler } from 'react';
import { ArrowUp, Loader2, Square } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import styles from './workspace.module.css';

export function ChatComposer({ value, onChange, onSend, onStop, disabled, streaming, sendDisabled, placeholder, label, contextHost, children, onKeyDown }: {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  onStop: () => void;
  disabled: boolean;
  streaming: boolean;
  sendDisabled: boolean;
  placeholder: string;
  label: string;
  contextHost: (node: HTMLDivElement | null) => void;
  children: ReactNode;
  onKeyDown?: KeyboardEventHandler<HTMLTextAreaElement>;
}) {
  const { language } = useI18n();
  const input = useRef<HTMLTextAreaElement>(null);
  useLayoutEffect(() => {
    if (!input.current) return;
    input.current.style.height = '0px';
    input.current.style.height = `${Math.min(200, Math.max(64, input.current.scrollHeight))}px`;
  }, [value]);
  const action = streaming ? (language === 'vi' ? 'Dừng tạo' : 'Stop generation') : (language === 'vi' ? 'Gửi tin nhắn' : 'Send message');
  return <div className={styles.composerStack}>
    <div className={styles.composerSurface} data-chat-composer>
    <textarea ref={input} data-chat-input rows={2} value={value} aria-label={label}
      placeholder={placeholder} disabled={disabled} className={styles.composerInput}
      onChange={event => onChange(event.target.value)}
      onKeyDown={event => {
        onKeyDown?.(event);
        if (event.defaultPrevented) return;
        if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
          event.preventDefault();
          onSend();
        }
      }} />
    <div className={styles.composerToolbar}>
      <div className={styles.composerTools}>{children}</div>
      <div className={styles.composerActions}>
        <button type="button" data-chat-send className={styles.send} aria-label={action} title={action}
          disabled={sendDisabled} onClick={streaming ? onStop : onSend}>
          {streaming ? <Square size={15} /> : disabled ? <Loader2 size={17} className="animate-spin" /> : <ArrowUp size={18} />}
        </button>
      </div>
    </div>
    </div>
    <div ref={contextHost} className={`chat-composer-options-host ${styles.composerContext} ${styles.composerTray}`} />
  </div>;
}
