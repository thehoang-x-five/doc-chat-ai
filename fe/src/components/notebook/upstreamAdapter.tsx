import type { ReactElement } from 'react';
import { useI18n } from '@/lib/i18n';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';

const labels: Record<string, string> = {
  'Record actions': 'Thao tác ghi chú', 'Edit favorite details': 'Sửa ghi chú',
  'Move to': 'Chuyển đến', 'Copy to': 'Sao chép đến', Delete: 'Xóa',
};
export function useNotebookTranslation() {
  const { language } = useI18n();
  return { t: (label: string) => language === 'vi' ? labels[label] || label : label };
}
export function NotebookTooltip({ label, side, suppressed, children }: { label: string; side: 'top' | 'bottom'; suppressed?: boolean; children: ReactElement }) {
  return <TooltipProvider delayDuration={250}><Tooltip open={suppressed ? false : undefined}><TooltipTrigger asChild>{children}</TooltipTrigger><TooltipContent side={side}>{label}</TooltipContent></Tooltip></TooltipProvider>;
}
