// Adapted from DeepTutor AppShell.tsx (Apache-2.0), with React Router + Radix.
import { useEffect, useState, type ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { BookOpen, Menu } from 'lucide-react';
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet';
import { useIsMobile } from '@/hooks/use-mobile';
import { useI18n } from '@/lib/i18n';
import styles from './workspace.module.css';

export function AppFrame({ sidebar, reader, children }: {
  sidebar: (state: { collapsed: boolean; toggle: () => void; close?: () => void }) => ReactNode;
  reader: ReactNode;
  children: ReactNode;
}) {
  const { pathname, search } = useLocation();
  const { language } = useI18n();
  const mobile = useIsMobile();
  const [drawer, setDrawer] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  useEffect(() => { setDrawer(false); }, [pathname, search]);
  useEffect(() => {
    if (new URLSearchParams(search).get('materials') === '1') { setCollapsed(false); if (mobile) setDrawer(true); }
  }, [search, mobile]);
  const navigation = language === 'vi' ? 'Điều hướng' : 'Navigation';
  return <div className={`${styles.frame} learning-shell ${collapsed ? 'navigation-collapsed' : ''}`} data-workspace-shell data-tutor-frame>
    <a className="workspace-skip" href="#workspace-main">{language === 'vi' ? 'Đến nội dung chính' : 'Skip to content'}</a>
    {!mobile && <aside className={collapsed ? 'workspace-navigation-rail' : 'workspace-desktop-navigation'}>
      {sidebar({ collapsed, toggle: () => setCollapsed(value => !value) })}
    </aside>}
    {mobile && <Sheet open={drawer} onOpenChange={setDrawer}>
      <SheetContent side="left" className="workspace-mobile-navigation p-0 [&>button]:hidden" aria-describedby={undefined}>
        <SheetTitle className="sr-only">{navigation}</SheetTitle>
        {sidebar({ collapsed: false, toggle: () => setCollapsed(false), close: () => setDrawer(false) })}
      </SheetContent>
    </Sheet>}
    <div className={styles.column}>
      {mobile && <div className="workspace-mobile-bar">
        <button type="button" className="workspace-icon-button workspace-mobile-menu" aria-expanded={drawer} onClick={() => setDrawer(true)} aria-label={language === 'vi' ? 'Mở điều hướng' : 'Open navigation'}><Menu size={18} strokeWidth={1.7} /></button>
        <Link to="/chat" className={styles.mobileBrand}><BookOpen size={18} />TheDocAI</Link>
      </div>}
      <div className="workspace-content-row">
        <main id="workspace-main" tabIndex={-1} className="workspace-main" data-route={pathname}>{children}</main>
        {reader}
      </div>
    </div>
  </div>;
}
