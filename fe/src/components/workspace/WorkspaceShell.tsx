import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import { BookOpen, NotebookPen, MessageSquare, ChevronsLeft, PanelLeftOpen, Settings, ShieldCheck, SlidersHorizontal, Search, House, Folder, SquarePen, X } from 'lucide-react';
import { AppFrame } from '@/components/deeptutor/AppFrame';
import { ConversationTimeline } from '@/components/deeptutor/ConversationTimeline';
import styles from '@/components/deeptutor/workspace.module.css';
import { Popover, PopoverTrigger, PopoverContent } from '@/components/ui/popover';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet';
import { workspaceNavigation } from '@/lib/workspaceModel';
import { SourceLibrary } from './SourceLibrary';
import { ReaderPane } from './ReaderPane';
import { useWorkspace } from './WorkspaceContext';
import { useIsMobile } from '@/hooks/use-mobile';
import { Avatar, AvatarImage, AvatarFallback } from '@/components/ui/avatar';
import { JumpToDialog } from './JumpToDialog';

const icons = { chat: MessageSquare, sources: Folder, notebook: NotebookPen, learning: BookOpen };
type SidebarSection = 'home' | 'resources';

function SidebarAccount({ compact = false, onNavigate }: { compact?: boolean; onNavigate?: () => void }) {
  const { user } = useAuth();
  const { language } = useI18n();
  if (!user) return null;
  const name = user.name?.trim() || user.email;
  const role = user.role === 'admin' ? (language === 'vi' ? 'Quản trị viên' : 'Administrator') : (language === 'vi' ? 'Người dùng' : 'User');
  const initials = name.split(/\s+/).slice(0, 2).map(part => part[0]).join('').toLocaleUpperCase();
  return <NavLink to="/settings" onClick={onNavigate} data-sidebar-account className={compact ? styles.accountCompact : styles.account}
    title={`${name} · ${role}`} aria-label={`${language === 'vi' ? 'Tài khoản' : 'Account'}: ${name}, ${role}`}>
    <Avatar key={user.id} className={styles.accountAvatar}><AvatarImage src={user.avatarUrl} alt="" referrerPolicy="no-referrer" /><AvatarFallback>{initials}</AvatarFallback></Avatar>
    {!compact && <span className={styles.accountIdentity}><span data-account-name>{name}</span><span data-account-role>{role}</span></span>}
  </NavLink>;
}

function WorkspaceNavigation({ close, controls, onCollapse, onSearch }: { close?: () => void; controls: ReactNode; onCollapse?: () => void; onSearch: () => void }) {
  const { language } = useI18n();
  const { user } = useAuth();
  const { workspaceId } = useWorkspace();
  const navigate = useNavigate();
  const { pathname, search: routeSearch } = useLocation();
  const [selection, setSelection] = useState<{ pathname: string; section: SidebarSection } | null>(null);
  const previousSourcesIntent = useRef('');
  useEffect(() => {
    const params = new URLSearchParams(routeSearch);
    const intent = `${params.get('materials') || ''}:${params.get('sourceAction') || ''}:${params.get('docId') || ''}`;
    if (intent !== previousSourcesIntent.current && params.get('materials') === '1') setSelection({ pathname, section: 'resources' });
    previousSourcesIntent.current = intent;
  }, [pathname, routeSearch]);
  const routeSection = pathname === '/knowledge' || new URLSearchParams(routeSearch).get('materials') === '1' ? 'resources' : 'home';
  const section = selection?.pathname === pathname ? selection.section : routeSection;
  const setSection = (next: SidebarSection) => setSelection({ pathname, section: next });
  const [utilitiesOpen, setUtilitiesOpen] = useState(false);
  const closeUtilities = () => { setUtilitiesOpen(false); close?.(); };
  const vi = language === 'vi';
  const freshChat = () => {
    if (!workspaceId) return;
    setSelection({ pathname: '/chat', section: 'home' });
    navigate(`/chat?workspace_id=${encodeURIComponent(workspaceId)}&draft=${crypto.randomUUID()}`);
    close?.();
  };
  return <div className={`workspace-navigation ${styles.sidebar}`} data-tutor-sidebar>
    <div className={styles.sidebarHeader}>
      {controls}
      <button type="button" className="workspace-icon-button" data-sidebar-search onClick={() => { close?.(); onSearch(); }} title={vi ? 'Chuyển nhanh' : 'Jump to'} aria-label={vi ? 'Chuyển nhanh' : 'Jump to'} aria-haspopup="dialog"><Search size={17} strokeWidth={1.6} /></button>
      {onCollapse && <button type="button" className="workspace-icon-button" onClick={onCollapse} aria-label={vi ? 'Thu gọn điều hướng' : 'Collapse navigation'} title={vi ? 'Thu gọn điều hướng' : 'Collapse navigation'}><ChevronsLeft size={17} strokeWidth={1.6} /></button>}
      {close && <button type="button" className="workspace-icon-button" onClick={close} aria-label={vi ? 'Đóng điều hướng' : 'Close navigation'} title={vi ? 'Đóng điều hướng' : 'Close navigation'}><X size={17} strokeWidth={1.6} /></button>}
    </div>
    <div className={styles.categoryTabs} role="group" aria-label={vi ? 'Không gian làm việc' : 'Workspace navigation'}>
      <button type="button" data-sidebar-home aria-pressed={section === 'home'} onClick={() => setSection('home')} title={vi ? 'Trang chính' : 'Home'} aria-label={vi ? 'Trang chính' : 'Home'}><House size={18} strokeWidth={1.6} />{section === 'home' && <span>{vi ? 'Trang chính' : 'Home'}</span>}</button>
      <button type="button" data-sidebar-resources data-sidebar-sources aria-pressed={section === 'resources'} onClick={() => setSection('resources')} title={vi ? 'Học liệu' : 'Resources'} aria-label={vi ? 'Học liệu' : 'Resources'}><Folder size={18} strokeWidth={1.6} />{section === 'resources' && <span>{vi ? 'Học liệu' : 'Resources'}</span>}</button>
      <Popover open={utilitiesOpen} onOpenChange={setUtilitiesOpen}><PopoverTrigger asChild><button type="button" data-workspace-menu className={styles.utilityTrigger} title={vi ? 'Cấu hình' : 'Utilities'} aria-label={vi ? 'Cấu hình' : 'Utilities'}><Settings size={17} strokeWidth={1.6} /></button></PopoverTrigger><PopoverContent align="end" className="w-64 p-2">
      <nav className="workspace-utilities" aria-label={vi ? 'Cấu hình' : 'Utilities'}>
      <NavLink to="/ai-config" onClick={closeUtilities} className={({ isActive }) => `workspace-nav-link ${isActive ? 'is-active' : ''}`}><SlidersHorizontal size={17} /><span>{vi ? 'Mô hình & kết nối' : 'Models & connections'}</span></NavLink>
      {user?.role === 'admin' && <NavLink to="/users" onClick={closeUtilities} className={({ isActive }) => `workspace-nav-link ${isActive ? 'is-active' : ''}`}><ShieldCheck size={17} /><span>{vi ? 'Quản trị' : 'Administration'}</span></NavLink>}
      <NavLink to="/settings" onClick={closeUtilities} className={({ isActive }) => `workspace-nav-link ${isActive ? 'is-active' : ''}`}><Settings size={17} /><span>{vi ? 'Cài đặt tài khoản' : 'Account settings'}</span></NavLink>
      </nav></PopoverContent></Popover>
    </div>
    <div className={styles.sidebarScroll}>
      <div hidden={section !== 'resources'} className="source-library-host"><SourceLibrary key={`${user?.id}:${workspaceId}`} onOpen={close} /></div>
      {section !== 'resources' && <>
        <nav className="workspace-nav" aria-label={vi ? 'Điều hướng chính' : 'Main navigation'}>
          <NavLink to="/chat" onClick={close} className={({ isActive }) => `workspace-nav-link ${isActive ? 'is-active' : ''}`}><MessageSquare size={18} strokeWidth={1.6} /><span>{vi ? 'Hội thoại' : 'Chat'}</span></NavLink>
          <h2 className={styles.workspaceHeading}>{vi ? 'Không gian học tập' : 'Workspace'}</h2>
          <NavLink to="/learning" onClick={close} className={({ isActive }) => `workspace-nav-link ${isActive ? 'is-active' : ''}`}><BookOpen size={18} strokeWidth={1.6} /><span>{vi ? 'Học tập' : 'Learning'}</span></NavLink>
          <NavLink to="/notebook" onClick={close} className={({ isActive }) => `workspace-nav-link ${isActive ? 'is-active' : ''}`}><NotebookPen size={18} strokeWidth={1.6} /><span>{vi ? 'Sổ tay' : 'Notebook'}</span></NavLink>
        </nav>
        <ConversationTimeline onSelect={close} />
      </>}
    </div>
    <footer className={styles.sidebarFooter}><SidebarAccount onNavigate={close} /><button type="button" data-new-conversation disabled={!workspaceId} onClick={freshChat} title={vi ? 'Hội thoại mới' : 'New conversation'} aria-label={vi ? 'Hội thoại mới' : 'New conversation'}><SquarePen size={16} strokeWidth={1.6} /></button></footer>
  </div>;
}

export function WorkspaceShell({ children, workspaceControls }: { children: ReactNode; workspaceControls: ReactNode }) {
  const { language } = useI18n();
  const { user } = useAuth();
  const { reader, closeReader, workspaceId } = useWorkspace();
  const location = useLocation();
  const [searchScope, setSearchScope] = useState<string | null>(null);
  const scope = `${user?.id}:${workspaceId}:${location.key}`;
  const returnFocus = useRef<HTMLElement | null>(null);
  const openSearch = useCallback(() => {
    returnFocus.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    setSearchScope(scope);
  }, [scope]);
  useEffect(() => {
    const keydown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k' && !event.altKey && !event.isComposing) {
        if (document.querySelector('[role="dialog"]') && searchScope !== scope) return;
        event.preventDefault();
        if (searchScope === scope) setSearchScope(null); else openSearch();
      }
    };
    window.addEventListener('keydown', keydown);
    return () => window.removeEventListener('keydown', keydown);
  }, [openSearch, scope, searchScope]);
  const mobile = useIsMobile();
  return <><AppFrame sidebar={({ collapsed, toggle, close }) => collapsed ? <>
        <button type="button" className="workspace-icon-button" onClick={toggle} aria-label={language === 'vi' ? 'Mở điều hướng' : 'Expand navigation'} title={language === 'vi' ? 'Mở điều hướng' : 'Expand navigation'}><PanelLeftOpen size={19} /></button>
        <button type="button" data-sidebar-search className="workspace-icon-button" onClick={openSearch} title={language === 'vi' ? 'Chuyển nhanh' : 'Jump to'} aria-label={language === 'vi' ? 'Chuyển nhanh' : 'Jump to'} aria-haspopup="dialog"><Search size={18} /></button>
        {workspaceNavigation.map(item => { const Icon = icons[item.icon]; return <NavLink key={item.path} to={item.path} className="workspace-icon-button" title={language === 'vi' ? item.vi : item.en} aria-label={language === 'vi' ? item.vi : item.en}><Icon size={18} /></NavLink>; })}
        <SidebarAccount compact />
        <div hidden>{workspaceControls}</div>
      </> : <WorkspaceNavigation controls={workspaceControls} onCollapse={close ? undefined : toggle} close={close} onSearch={openSearch} />}
      reader={<>
        {reader && !mobile && <ReaderPane key={reader.workspaceId} />}
        {mobile && <Sheet open={Boolean(reader)} onOpenChange={open => { if (!open) closeReader(); }}><SheetContent side="right" className="workspace-mobile-reader p-0 [&>button]:hidden" aria-describedby={undefined}><SheetTitle className="sr-only">{reader?.title || (language === 'vi' ? 'Xem nguồn' : 'Source reader')}</SheetTitle>{reader && <ReaderPane key={reader.workspaceId} />}</SheetContent></Sheet>}
      </>}>
      {children}
  </AppFrame>{searchScope === scope && <JumpToDialog key={scope} onClose={() => setSearchScope(null)} returnFocus={returnFocus.current} />}</>;
}
