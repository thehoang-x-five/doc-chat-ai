import { useLayoutEffect, useRef, useState } from 'react';
import { Check, ChevronDown, Layers3, X } from 'lucide-react';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { useI18n } from '@/lib/i18n';

type ResultTab = { id: string; title: string };

export function StudyResultTabs({ items, activeId, onSelect, onClose, onChat, onShowStudio, homeLabel, homePanelId = 'study-chat-panel', showHome = true, showStudio = true, idPrefix = '', label }: {
  items: ResultTab[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onClose: (id: string) => void;
  onChat: () => void;
  onShowStudio?: () => void;
  homeLabel?: string;
  homePanelId?: string;
  showHome?: boolean;
  showStudio?: boolean;
  idPrefix?: string;
  label?: string;
}) {
  const { language, t } = useI18n();
  const vi = language === 'vi';
  const homeTabId = homePanelId === 'study-chat-panel' ? 'study-chat-tab' : 'learning-study-tab';
  const toolbar = useRef<HTMLDivElement>(null);
  const pendingFocus = useRef<string | null>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const node = toolbar.current;
    if (!node) return;
    const measure = () => setWidth(node.clientWidth);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  const capacity = Math.max(1, Math.floor((width - (showHome ? 140 : 36)) / 140));
  const visibleIds = new Set(items.slice(0, capacity).map(item => item.id));
  if (activeId && !visibleIds.has(activeId)) {
    visibleIds.delete(items[Math.min(capacity, items.length) - 1]?.id);
    visibleIds.add(activeId);
  }
  const visible = items.filter(item => visibleIds.has(item.id));
  const overflow = items.filter(item => !visibleIds.has(item.id));
  useLayoutEffect(() => {
    if (!pendingFocus.current) return;
    document.getElementById(pendingFocus.current)?.focus({ preventScroll: true });
    pendingFocus.current = null;
  }, [activeId]);

  return <div ref={toolbar} className="study-tabs-toolbar">
    <div className="study-result-tabs" role="tablist" aria-label={label || (vi ? 'Hội thoại và kết quả' : 'Chat and results')} onKeyDown={event => {
      if (!(event.target instanceof HTMLElement) || event.target.getAttribute('role') !== 'tab') return;
      const all = [...(showHome ? [null] : []), ...items.map(item => item.id)];
      if (!all.length) return;
      const index = all.indexOf(activeId);
      const next = event.key === 'ArrowRight' ? (index + 1) % all.length : event.key === 'ArrowLeft' ? (index - 1 + all.length) % all.length : event.key === 'Home' ? 0 : event.key === 'End' ? all.length - 1 : null;
      if (next === null) return;
      event.preventDefault();
      const id = all[next];
      pendingFocus.current = id ? `${idPrefix}tab-${id}` : homeTabId;
      if (id) onSelect(id); else onChat();
      if (id === activeId) { document.getElementById(pendingFocus.current)?.focus({ preventScroll: true }); pendingFocus.current = null; }
    }}>
      {showHome && <button type="button" role="tab" id={homeTabId} aria-controls={homePanelId} aria-selected={!activeId} tabIndex={!activeId ? 0 : -1} onClick={onChat}>{homeLabel || (vi ? 'Hội thoại' : 'Chat')}</button>}
      {visible.map(item => <div className="study-result-tab" key={item.id}>
        <button type="button" role="tab" id={`${idPrefix}tab-${item.id}`} aria-controls={`${idPrefix}panel-${item.id}`} aria-selected={item.id === activeId} tabIndex={item.id === activeId ? 0 : -1} title={item.title} onClick={() => onSelect(item.id)}>{item.title}</button>
        <button type="button" className="workspace-icon-button" data-close-result={item.id} title={`${t.transformations.closeViewer}: ${item.title}`} aria-label={`${t.transformations.closeViewer}: ${item.title}`} onClick={() => onClose(item.id)}><X size={14} /></button>
      </div>)}
    </div>
    {overflow.length > 0 && <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button study-tabs-overflow" data-study-tabs-overflow aria-label={vi ? `Các tab khác (${overflow.length})` : `More tabs (${overflow.length})`} title={vi ? 'Các tab khác' : 'More tabs'}><ChevronDown size={16} /></button></DropdownMenuTrigger><DropdownMenuContent align="end" collisionPadding={12} className="study-tabs-menu" data-study-tabs-menu>
      {items.map(item => <DropdownMenuItem key={item.id} onSelect={() => onSelect(item.id)} title={item.title}><span className="w-4 shrink-0">{item.id === activeId && <Check size={14} />}</span><span className="min-w-0 truncate">{item.title}</span></DropdownMenuItem>)}
    </DropdownMenuContent></DropdownMenu>}
    {showStudio && <button type="button" className="workspace-icon-button study-show-studio" onClick={onShowStudio} aria-label="Studio" title="Studio"><Layers3 size={17} /></button>}
  </div>;
}
