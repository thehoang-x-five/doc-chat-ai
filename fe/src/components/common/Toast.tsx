// Adapted from DeepTutor ToastViewport.tsx (Apache-2.0), retaining TheDocAI queue.
import { X } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import type { ToastMessage } from '@/types';

export default function Toast({ toasts, removeToast }: {
  toasts: ToastMessage[]; removeToast: (id: string) => void;
}) {
  const { language } = useI18n();
  if (!toasts.length) return null;
  return <div data-toast-viewport role="status" aria-live="polite" aria-atomic="false"
    className="pointer-events-none fixed bottom-6 right-6 z-[200] flex max-w-[calc(100vw-32px)] flex-col gap-2">
    {toasts.map(toast => <div key={toast.id}
      className={`pointer-events-none flex max-w-sm items-start gap-3 rounded-lg border bg-card px-4 py-3 text-foreground shadow-lg ${toast.type === 'error' ? 'border-destructive/30 text-destructive' : toast.type === 'success' ? 'border-emerald-500/30' : 'border-border'}`}>
      <div className="min-w-0 flex-1 text-[13px] leading-relaxed">
        {toast.title && <p className="font-semibold">{toast.title}</p>}
        <p className="break-words">{toast.message}</p>
      </div>
      <button type="button" onClick={() => removeToast(toast.id)} className="pointer-events-auto shrink-0 rounded p-0.5 opacity-60 hover:opacity-100"
        aria-label={language === 'vi' ? 'Đóng thông báo' : 'Dismiss notification'}><X size={14} strokeWidth={1.8} /></button>
    </div>)}
  </div>;
}
