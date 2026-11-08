import { lazy, Suspense, useCallback, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { X, Layers3 } from 'lucide-react';
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet';
import { useIsMobile } from '@/hooks/use-mobile';
import { useI18n } from '@/lib/i18n';
import type { StudyActivity, StudyLaunch, StudyViewState } from '@/lib/workspaceStudy';

const Study = lazy(() => import('@/routes/Transformations'));

export function StudyDock({ viewerHost, onViewChange, inline = false, onClose, onOpenActivity }: {
  viewerHost: HTMLElement | null;
  onViewChange: (view: StudyViewState) => void;
  inline?: boolean;
  onClose?: () => void;
  onOpenActivity?: (activity: StudyActivity) => void;
}) {
  const location = useLocation();
  const navigate = useNavigate();
  const mobile = useIsMobile(1100);
  const { language } = useI18n();
  const [dockHost, setDockHost] = useState<HTMLDivElement | null>(null);
  const [mobileOpen, setMobileOpen] = useState(true);
  const [hasTabs, setHasTabs] = useState(false);
  const viewChanged = useCallback((view: StudyViewState) => {
    setHasTabs(view.hasTabs);
    if (view.active) setMobileOpen(false);
    onViewChange(view);
  }, [onViewChange]);
  const title = language === 'vi' ? 'Studio học tập' : 'Learning studio';
  const close = () => {
    if (onClose) { onClose(); return; }
    const next = new URLSearchParams(location.search);
    next.delete('study');
    next.delete('tab');
    next.delete('run');
    navigate({ pathname: '/chat', search: next.toString() }, { replace: true, state: null });
  };
  const launch = (location.state as { studyLaunch?: StudyLaunch } | null)?.studyLaunch;
  const changeMobileOpen = (open: boolean) => {
    setMobileOpen(open);
    if (!open && !hasTabs) close();
  };
  // Keep the controller outside the Sheet so closing it never destroys result tabs.
  const controller = <Suspense fallback={null}><Study surface="chat" launch={launch}
    dockHost={dockHost} viewerHost={viewerHost} onViewChange={viewChanged} onOpenActivity={onOpenActivity}
    homeLabel={inline ? (language === 'vi' ? 'Học tập' : 'Learning') : undefined}
    homePanelId={inline ? 'learning-study-panel' : undefined}
    onShowStudio={() => setMobileOpen(true)} /></Suspense>;
  if (inline) return <>{controller}<aside className="study-dock learning-studio-dock" aria-label={title} data-study-dock hidden={mobile && !mobileOpen}>
    <header className="reader-toolbar"><Layers3 size={17} /><h2 className="min-w-0 flex-1 truncate">{title}</h2><button type="button" onClick={close} className="workspace-icon-button" title={language === 'vi' ? 'Đóng tác vụ' : 'Close tasks'} aria-label={language === 'vi' ? 'Đóng tác vụ' : 'Close tasks'}><X size={17} /></button></header><div ref={setDockHost} className="studio-dock-body" />
  </aside></>;
  if (mobile) return <>{controller}<Sheet open={mobileOpen} onOpenChange={changeMobileOpen}>
    <SheetContent side="right" className="study-mobile-dock w-full max-w-full p-0 [&>button]:hidden" aria-describedby={undefined}>
      <header className="reader-toolbar"><Layers3 size={17} /><SheetTitle className="min-w-0 flex-1 truncate text-sm font-normal">{title}</SheetTitle><button type="button" onClick={() => changeMobileOpen(false)} className="workspace-icon-button" title={language === 'vi' ? 'Đóng tác vụ' : 'Close tasks'} aria-label={language === 'vi' ? 'Đóng tác vụ' : 'Close tasks'}><X size={17} /></button></header><div ref={setDockHost} className="studio-dock-body" />
    </SheetContent>
  </Sheet></>;
  return <>{controller}<aside className="study-dock" aria-label={title} data-study-dock>
    <header className="reader-toolbar"><Layers3 size={17} /><h2 className="min-w-0 flex-1 truncate">{title}</h2><button type="button" onClick={close} className="workspace-icon-button" title={language === 'vi' ? 'Đóng tác vụ' : 'Close tasks'} aria-label={language === 'vi' ? 'Đóng tác vụ' : 'Close tasks'}><X size={17} /></button></header>
    <div ref={setDockHost} className="studio-dock-body" />
  </aside></>;
}
