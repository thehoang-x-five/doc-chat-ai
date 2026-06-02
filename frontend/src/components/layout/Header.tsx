import { useCallback, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Bell, BriefcaseBusiness, Check, ChevronsUpDown, Plus, Search } from 'lucide-react';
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
} from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { cn } from '@/lib/utils';

interface HeaderProps {
  searchQuery: string;
  onSearchChange: (value: string) => void;
  onToggleTheme?: () => void;
}

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

const Header = ({ searchQuery, onSearchChange, onToggleTheme }: HeaderProps) => {
  useLocation();
  const navigate = useNavigate();
  const { language, setLanguage, t } = useI18n();
  const { user } = useAuth();
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [currentWorkspace, setCurrentWorkspace] = useState<Workspace | null>(null);
  const [workspacePopoverOpen, setWorkspacePopoverOpen] = useState(false);

  const loadWorkspaces = useCallback(() => {
    apiClient.getWorkspaces().then((ws) => {
      setWorkspaces(ws);
      if (ws.length === 0) {
        setCurrentWorkspace(null);
        localStorage.removeItem('currentWorkspaceId');
        return;
      }

      const savedId = localStorage.getItem('currentWorkspaceId');
      const found = ws.find((workspace) => workspace.id === savedId) || ws[0];
      setCurrentWorkspace(found);
      localStorage.setItem('currentWorkspaceId', found.id);
    }).catch(() => { });
  }, []);

  useEffect(() => {
    loadWorkspaces();
  }, [loadWorkspaces]);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const workspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');

      if (!workspaceId) {
        setCurrentWorkspace(null);
        loadWorkspaces();
        return;
      }

      const found = workspaces.find((workspace) => workspace.id === workspaceId);
      if (found) {
        setCurrentWorkspace(found);
      } else {
        loadWorkspaces();
      }
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [loadWorkspaces, workspaces]);

  const toggleLanguage = () => {
    const newLang: Language = language === 'en' ? 'vi' : 'en';
    setLanguage(newLang);
  };

  const handleSelectWorkspace = (workspace: Workspace) => {
    setCurrentWorkspace(workspace);
    localStorage.setItem('currentWorkspaceId', workspace.id);
    window.dispatchEvent(new CustomEvent(WORKSPACE_CHANGED_EVENT, {
      detail: { workspaceId: workspace.id },
    }));
    setWorkspacePopoverOpen(false);
  };

  const getInitials = (name: string) => {
    if (!name) return 'U';
    const parts = name.trim().split(' ');
    if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
    return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
  };

  const getRoleDisplay = (role: string) => {
    const roleMap: Record<string, { en: string; vi: string }> = {
      admin: { en: 'Administrator', vi: 'Quản trị viên' },
      user: { en: 'User', vi: 'Người dùng' },
      owner: { en: 'Owner', vi: 'Chủ sở hữu' },
      member: { en: 'Member', vi: 'Thành viên' },
      viewer: { en: 'Viewer', vi: 'Người xem' },
    };
    return roleMap[role]?.[language] || role;
  };

  const userName = user?.name || t.header?.guest || 'Guest';
  const userRole = user?.role || 'user';

  return (
    <header className="sticky top-0 z-30 border-b border-border/70 bg-background/80 backdrop-blur dark:bg-slate-950/70">
      <div className="flex w-full flex-wrap items-center gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/15 text-sm font-semibold text-primary">
            {getInitials(userName)}
          </div>
          <div className="min-w-0 leading-tight">
            <p className="truncate text-sm font-semibold text-foreground">{userName}</p>
            <p className="truncate text-xs text-muted-foreground">{getRoleDisplay(userRole)}</p>
          </div>

          <div className="hidden border-l border-border/50 pl-3 sm:block">
            <Popover open={workspacePopoverOpen} onOpenChange={setWorkspacePopoverOpen}>
              <PopoverTrigger asChild>
                <Button
                  type="button"
                  variant="outline"
                  role="combobox"
                  aria-expanded={workspacePopoverOpen}
                  className="h-9 max-w-[220px] justify-between rounded-lg bg-card/80 px-3 text-sm font-normal hover:border-primary/30 hover:bg-muted/80"
                >
                  <span className="flex min-w-0 items-center gap-2">
                    <BriefcaseBusiness className="h-4 w-4 shrink-0 text-primary" />
                    <span className="truncate font-medium">
                      {currentWorkspace?.name || (language === 'vi' ? 'Chọn không gian' : 'Select workspace')}
                    </span>
                  </span>
                  <ChevronsUpDown className="h-4 w-4 shrink-0 opacity-50" />
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-[280px] p-0" align="start">
                <Command>
                  <CommandInput placeholder={language === 'vi' ? 'Tìm không gian...' : 'Search workspaces...'} />
                  <CommandList>
                    <CommandEmpty>
                      {language === 'vi' ? 'Không có không gian phù hợp' : 'No matching workspaces'}
                    </CommandEmpty>
                    <CommandGroup heading={language === 'vi' ? 'Không gian làm việc' : 'Workspaces'}>
                      {workspaces.map((workspace) => (
                        <CommandItem
                          key={workspace.id}
                          value={`${workspace.name} ${workspace.memberCount || ''}`}
                          onSelect={() => handleSelectWorkspace(workspace)}
                        >
                          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-primary/15 text-xs font-medium text-primary">
                            {workspace.name.charAt(0).toUpperCase()}
                          </span>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-sm font-medium">{workspace.name}</p>
                            <p className="text-xs text-muted-foreground">
                              {workspace.memberCount || 1} {language === 'vi' ? 'thành viên' : 'members'}
                            </p>
                          </div>
                          <Check className={cn('h-4 w-4 text-primary', currentWorkspace?.id === workspace.id ? 'opacity-100' : 'opacity-0')} />
                        </CommandItem>
                      ))}
                    </CommandGroup>
                  </CommandList>
                </Command>
                <div className="border-t border-border p-2">
                  <Button
                    type="button"
                    variant="outline"
                    className="h-9 w-full justify-center rounded-lg border-dashed border-primary/30 bg-primary/5 text-primary hover:bg-primary/10"
                    onClick={() => {
                      setWorkspacePopoverOpen(false);
                      navigate('/workspaces');
                    }}
                  >
                    <Plus className="h-4 w-4" />
                    {language === 'vi' ? 'Quản lý không gian' : 'Manage Workspaces'}
                  </Button>
                </div>
              </PopoverContent>
            </Popover>
          </div>
        </div>

        <div className="ml-auto min-w-[220px] max-w-sm flex-1 sm:max-w-md">
          <div className="flex items-center gap-2 rounded-lg border border-border bg-card/90 px-3 py-2 shadow-sm dark:bg-slate-900/70">
            <Search className="h-4 w-4 text-muted-foreground" />
            <input
              value={searchQuery}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder={t.header.searchPlaceholder}
              className="w-full bg-transparent text-sm text-foreground outline-none placeholder:text-muted-foreground"
            />
          </div>
        </div>

        <div className="flex flex-shrink-0 items-center gap-2 pl-2 text-sm">
          <button
            className="relative flex h-10 w-10 items-center justify-center rounded-full border border-border transition hover:bg-muted"
            aria-label={t.header.notifications}
          >
            <Bell className="h-[18px] w-[18px]" />
            <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-primary" />
          </button>
          {onToggleTheme && (
            <button
              onClick={onToggleTheme}
              className="hidden h-10 w-10 items-center justify-center rounded-full border border-border text-lg transition hover:bg-muted sm:flex"
              aria-label={t.header.toggleTheme}
            >
              ☼
            </button>
          )}
          <button
            onClick={toggleLanguage}
            className="relative flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 text-primary transition hover:bg-primary/20"
            title={language === 'en' ? 'Switch to Vietnamese' : 'Chuyển sang Tiếng Anh'}
          >
            <span className="text-sm font-semibold">{language === 'en' ? 'EN' : 'VI'}</span>
          </button>
        </div>
      </div>
    </header>
  );
};

export default Header;
