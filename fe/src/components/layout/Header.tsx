import { useCallback, useEffect, useMemo, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router-dom';
import { BookOpen, BriefcaseBusiness, Check, ChevronsUpDown, LogOut, Moon, Search, Settings, Settings2, Sun } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useAuth } from '@/lib/auth';
import { apiClient, type Workspace } from '@/lib/api';
import type { Language } from '@/lib/i18n';
import { Button } from '@/components/ui/button';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { QUERY_KEYS } from '@/lib/queryClient';
import { cn } from '@/lib/utils';
import type { ToastMessage } from '@/types';
import NotificationBell from '@/components/settings/NotificationBell';
import '@/components/settings/settings.css';

interface HeaderProps {
  compact?: boolean;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  onToggleTheme?: () => void;
  theme?: 'light' | 'dark';
  pushToast: (toast: Omit<ToastMessage, 'id'>) => void;
}

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

const Header = ({ compact = false, searchQuery, onSearchChange, onToggleTheme, theme, pushToast }: HeaderProps) => {
  useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { language, setLanguage, t } = useI18n();
  const { user, logout } = useAuth();
  const userId = user?.id;
  const [currentWorkspaceId, setCurrentWorkspaceId] = useState<string | null>(
    () => localStorage.getItem('currentWorkspaceId')
  );
  const [workspacePopoverOpen, setWorkspacePopoverOpen] = useState(false);
  const [logoutPopoverOpen, setLogoutPopoverOpen] = useState(false);

  const workspacesQuery = useQuery({
    queryKey: QUERY_KEYS.workspaces(),
    queryFn: () => apiClient.getWorkspaces(),
  });
  const workspaces = useMemo(() => workspacesQuery.data || [], [workspacesQuery.data]);
  const currentWorkspace = useMemo(
    () => workspaces.find((workspace) => workspace.id === currentWorkspaceId) || null,
    [currentWorkspaceId, workspaces]
  );

  const broadcastWorkspace = useCallback((workspaceId: string | null) => {
    setCurrentWorkspaceId(workspaceId);
    if (workspaceId) localStorage.setItem('currentWorkspaceId', workspaceId);
    else localStorage.removeItem('currentWorkspaceId');
    window.dispatchEvent(new CustomEvent(WORKSPACE_CHANGED_EVENT, { detail: { workspaceId } }));
  }, []);

  useEffect(() => {
    if (!workspacesQuery.isSuccess) return;
    if (workspaces.length === 0) {
      if (currentWorkspaceId) broadcastWorkspace(null);
      return;
    }
    if (!currentWorkspace) {
      const savedId = localStorage.getItem('currentWorkspaceId');
      broadcastWorkspace(workspaces.find((workspace) => workspace.id === savedId)?.id || workspaces[0].id);
    }
  }, [broadcastWorkspace, currentWorkspace, currentWorkspaceId, workspaces, workspacesQuery.isSuccess]);


  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const workspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');

      if (!workspaceId) {
        setCurrentWorkspaceId(null);
        void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() });
        return;
      }

      const found = workspaces.find((workspace) => workspace.id === workspaceId);
      if (found) {
        setCurrentWorkspaceId(found.id);
      } else {
        void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() });
      }
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [queryClient, workspaces]);

  const toggleLanguage = () => {
    const newLang: Language = language === 'en' ? 'vi' : 'en';
    setLanguage(newLang);
  };

  const handleSelectWorkspace = (workspace: Workspace) => {
    broadcastWorkspace(workspace.id);
    setWorkspacePopoverOpen(false);
  };


  const getInitials = (name: string) => {
    if (!name) return 'U';
    const parts = name.trim().split(' ');
    if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
    return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
  };



  const userName = user?.name || t.header?.guest || 'Guest';

  return (
    <>
    <div className={compact ? 'workspace-sidebar-controls' : 'sticky top-0 z-30 border-b border-border/70 bg-background/80 backdrop-blur dark:bg-slate-950/70'} data-workspace-controls={compact ? '' : undefined}>
      <div className="workspace-control-row flex w-full flex-wrap items-center gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <div className="workspace-selector-group flex min-w-0 items-center gap-3">
          {!compact && <button
            type="button"
            onClick={() => navigate('/settings')}
            className="group flex min-w-0 items-center gap-3 rounded-xl border border-transparent px-1.5 py-1 transition hover:border-border hover:bg-muted/60"
            title={t.settings.profileAndSettings}
          >
            {user?.avatarUrl ? (
              <img
                src={user.avatarUrl}
                alt={userName}
                className="h-10 w-10 rounded-full border border-border object-cover"
              />
            ) : (
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/15 text-sm font-semibold text-primary">
                {getInitials(userName)}
              </div>
            )}
            <div className="min-w-0 text-left leading-tight">
              <p className="truncate text-sm font-semibold text-foreground group-hover:text-primary">{userName}</p>
              <p className="truncate text-xs text-muted-foreground">{user?.email}</p>
            </div>
          </button>}

          <div className={compact ? 'workspace-select' : 'hidden border-l border-border/50 pl-3 sm:block'}>
            <Popover
              open={workspacePopoverOpen}
              onOpenChange={(open) => {
                setWorkspacePopoverOpen(open);
                if (open) void workspacesQuery.refetch();
              }}
            >
              <PopoverTrigger asChild>
                <Button
                  type="button"
                  variant="outline"
                  role="combobox"
                  aria-label={currentWorkspace?.name || t.workspace.selectWorkspace}
                  title={currentWorkspace?.name || t.workspace.selectWorkspace}
                  aria-expanded={workspacePopoverOpen}
                  className="h-9 max-w-[220px] justify-between rounded-lg bg-card/80 px-3 text-sm font-normal text-foreground hover:border-primary/30 hover:bg-muted/80"
                >
                  <span className="flex min-w-0 items-center gap-2">
                    {compact ? <BookOpen data-project-logo role="img" aria-label="TheDocAI" className="h-5 w-5 shrink-0 text-primary" strokeWidth={1.6} /> : <BriefcaseBusiness className="h-4 w-4 shrink-0 text-primary" />}
                    <span data-workspace-name className="truncate font-medium">
                      {currentWorkspace?.name || t.workspace.selectWorkspace}
                    </span>
                  </span>
                  <ChevronsUpDown className="h-4 w-4 shrink-0 opacity-50" />
                </Button>
              </PopoverTrigger>
              <PopoverContent data-workspace-popover className="w-[280px] max-w-[calc(100vw-24px)] p-0" align="start">
                <Command>
                  <CommandInput placeholder={t.workspace.searchPlaceholder} />
                  <CommandList className="max-h-none overflow-visible">
                    <CommandEmpty>
                      {t.workspace.noWorkspaceMatches}
                    </CommandEmpty>
                    <CommandGroup data-workspace-options heading={t.workspace.yourWorkspaces} className="max-h-[min(260px,calc(100dvh-240px))] overflow-y-auto overscroll-contain">
                      {workspaces.map((workspace) => (
                        <CommandItem
                          key={workspace.id}
                          value={`${workspace.id} ${workspace.name}`}
                          data-workspace-choice={workspace.id}
                          onSelect={() => handleSelectWorkspace(workspace)}
                          className={cn(
                            'gap-2 data-[selected=true]:bg-muted data-[selected=true]:text-foreground',
                            currentWorkspace?.id === workspace.id && 'bg-muted/70'
                          )}
                        >
                          <BookOpen className="h-4 w-4 shrink-0 text-primary" strokeWidth={1.6} />
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-[13px] font-normal">{workspace.name}</p>
                          </div>
                          <Check className={cn('h-4 w-4 text-primary', currentWorkspace?.id === workspace.id ? 'opacity-100' : 'opacity-0')} />
                        </CommandItem>
                      ))}
                    </CommandGroup>
                    <CommandGroup>
                      <CommandItem data-workspace-manage value={language === 'vi' ? 'Quản lý workspace' : 'Manage workspaces'} onSelect={() => { setWorkspacePopoverOpen(false); navigate('/settings?section=workspaces'); }} className="gap-2 text-[13px] text-muted-foreground">
                        <Settings2 className="h-4 w-4" /><span>{language === 'vi' ? 'Quản lý workspace' : 'Manage workspaces'}</span>
                      </CommandItem>
                    </CommandGroup>
                    <CommandSeparator />
                    <CommandGroup>
                      <CommandItem data-workspace-settings value={t.settings.title} onSelect={() => { setWorkspacePopoverOpen(false); navigate('/settings'); }} className="gap-2 text-[13px]">
                        <Settings className="h-4 w-4" /><span>{t.settings.title}</span>
                      </CommandItem>
                    </CommandGroup>
                  </CommandList>
                </Command>
              </PopoverContent>
            </Popover>
          </div>
        </div>

        {!compact && <div className="ml-auto min-w-[220px] max-w-sm flex-1 sm:max-w-md">
          <div className="flex items-center gap-2 rounded-lg border border-border bg-card/90 px-3 py-2 shadow-sm dark:bg-slate-900/70">
            <Search className="h-4 w-4 text-muted-foreground" />
            <input
              value={searchQuery}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder={t.header.searchPlaceholder}
              className="w-full bg-transparent text-sm text-foreground outline-none placeholder:text-muted-foreground"
            />
          </div>
        </div>}

        <div className="workspace-notification-group flex flex-shrink-0 items-center gap-2 pl-2 text-sm">
          <NotificationBell key={userId} />
          {!compact && onToggleTheme && (
            <button
              onClick={onToggleTheme}
              className="hidden h-10 w-10 items-center justify-center rounded-full border border-border text-lg transition hover:bg-muted sm:flex"
              aria-label={t.header.toggleTheme}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          )}
          {!compact && <button
            onClick={toggleLanguage}
            className="relative flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 text-primary transition hover:bg-primary/20"
            title={language === 'en' ? 'Switch to Vietnamese' : 'Chuyển sang Tiếng Anh'}
          >
            <span className="text-sm font-semibold">{language === 'en' ? 'EN' : 'VI'}</span>
          </button>}
          {!compact && <Popover open={logoutPopoverOpen} onOpenChange={setLogoutPopoverOpen}>
            <PopoverTrigger asChild>
              <button
                className="relative flex h-10 w-10 items-center justify-center rounded-full bg-red-500/10 text-red-500 transition hover:bg-red-500/20"
                title={language === 'vi' ? 'Đăng xuất' : 'Log out'}
              >
                <LogOut className="h-4 w-4" />
              </button>
            </PopoverTrigger>
            <PopoverContent className="w-[280px] p-4" align="end">
              <div className="space-y-3">
                <p className="text-sm font-medium text-foreground">
                  {language === 'vi' ? 'Bạn có chắc chắn muốn đăng xuất?' : 'Are you sure you want to log out?'}
                </p>
                <div className="flex justify-end gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="h-8 rounded-lg text-xs"
                    onClick={() => setLogoutPopoverOpen(false)}
                  >
                    {language === 'vi' ? 'Hủy' : 'Cancel'}
                  </Button>
                  <Button
                    type="button"
                    variant="destructive"
                    size="sm"
                    className="h-8 rounded-lg text-xs"
                    onClick={async () => {
                      setLogoutPopoverOpen(false);
                      try {
                        await logout(true);
                        navigate('/login');
                      } catch (error) {
                        pushToast({
                          type: 'error',
                          message: error instanceof Error ? error.message : t.common.error,
                        });
                      }
                    }}
                  >
                    {language === 'vi' ? 'Đăng xuất' : 'Log out'}
                  </Button>
                </div>
              </div>
            </PopoverContent>
          </Popover>}
        </div>
      </div>
    </div>
    </>
  );
};

export default Header;
