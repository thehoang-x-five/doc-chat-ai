import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router-dom';
import { Bell, BookOpen, BriefcaseBusiness, CalendarDays, Check, CheckCheck, ChevronsUpDown, Info, LogOut, Moon, Plus, Search, Settings2, Sun, Clock3, Target, CirclePlay } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useAuth } from '@/lib/auth';
import { apiClient, type AppNotification, type Workspace } from '@/lib/api';
import type { Language } from '@/lib/i18n';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { CreateWorkspaceDialog, ManageWorkspaceDialog } from '@/components/layout/WorkspaceDialogs';
import { QUERY_KEYS } from '@/lib/queryClient';
import { cn } from '@/lib/utils';
import type { ToastMessage } from '@/types';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { plannerApi } from '@/lib/learningPlanner';

interface HeaderProps {
  compact?: boolean;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  onToggleTheme?: () => void;
  theme?: 'light' | 'dark';
  pushToast: (toast: Omit<ToastMessage, 'id'>) => void;
}

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const reviewPreferenceKey = (userId: string) => `thedocai:study-reminders:${userId}`;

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
  const [createWorkspaceOpen, setCreateWorkspaceOpen] = useState(false);
  const [manageWorkspaceOpen, setManageWorkspaceOpen] = useState(false);
  const [notificationPopoverOpen, setNotificationPopoverOpen] = useState(false);
  const [logoutPopoverOpen, setLogoutPopoverOpen] = useState(false);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notificationsLoading, setNotificationsLoading] = useState(false);
  const [reviewRemindersEnabled, setReviewRemindersEnabled] = useState(false);
  const lastReviewCheckRef = useRef('');
  const notificationRequest = useRef(0);

  useEffect(() => {
    setReviewRemindersEnabled(Boolean(userId && localStorage.getItem(reviewPreferenceKey(userId)) === '1'));
    lastReviewCheckRef.current = '';
    notificationRequest.current += 1;
    setNotifications([]); setUnreadCount(0); setNotificationPopoverOpen(false); setNotificationsLoading(false);
  }, [userId]);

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

  const loadNotifications = useCallback(async (showLoading = false) => {
    if (!userId) return;
    const generation = sessionGeneration();
    const requestId = ++notificationRequest.current;
    const current = () => isCurrentSession(generation) && requestId === notificationRequest.current;
    if (showLoading) setNotificationsLoading(true);
    try {
      const now = new Date();
      const today = `${now.getFullYear()}-${now.getMonth() + 1}-${now.getDate()}`;
      const checkKey = `${userId}:${today}:${now.getHours()}`;
      if (currentWorkspace && document.visibilityState === 'visible') {
        try { await plannerApi.reminders(currentWorkspace.id); } catch { /* Retry configured calendar reminders on the next inbox poll. */ }
        if (!current()) return;
      }
      if (userId && reviewRemindersEnabled && now.getHours() >= 18 && lastReviewCheckRef.current !== checkKey) {
        try {
          await apiClient.createReviewReminder(Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC');
          lastReviewCheckRef.current = checkKey;
        } catch {
          // The inbox remains available while the reminder check retries later.
        }
      }
      const res = await apiClient.getNotifications({ limit: 10 });
      if (!current()) return;
      setNotifications(res.items);
      setUnreadCount(res.unreadCount);
    } catch {
      // Keep the last successfully loaded inbox during a network outage.
    } finally {
      if (showLoading && current()) setNotificationsLoading(false);
    }
  }, [reviewRemindersEnabled, userId, currentWorkspace]);

  useEffect(() => {
    if (!user) return;
    void loadNotifications();
    const timer = window.setInterval(() => { void loadNotifications(); }, 60000);
    return () => window.clearInterval(timer);
  }, [loadNotifications, user]);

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

  const handleWorkspaceRemoved = (workspaceId: string) => {
    const next = workspaces.find((item) => item.id !== workspaceId);
    broadcastWorkspace(next?.id || null);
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

  const formatNotificationTime = (value?: string) => {
    if (!value) return '';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return '';
    const diffMs = Date.now() - date.getTime();
    const minutes = Math.max(0, Math.floor(diffMs / 60000));
    if (minutes < 1) return language === 'vi' ? 'Vừa xong' : 'Just now';
    if (minutes < 60) return language === 'vi' ? `${minutes} phút trước` : `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return language === 'vi' ? `${hours} giờ trước` : `${hours}h ago`;
    return date.toLocaleDateString(language === 'vi' ? 'vi-VN' : 'en-US');
  };

  const notificationTone = (severity: AppNotification['severity']) => {
    switch (severity) {
      case 'success':
        return 'bg-emerald-500/15 text-emerald-500';
      case 'warning':
        return 'bg-amber-500/15 text-amber-500';
      case 'error':
        return 'bg-destructive/15 text-destructive';
      default:
        return 'bg-primary/15 text-primary';
    }
  };

  const handleNotificationClick = async (notification: AppNotification) => {
    const generation = sessionGeneration();
    if (!notification.isRead) {
      try {
        const updated = await apiClient.markNotificationRead(notification.id);
        if (!isCurrentSession(generation)) return;
        setNotifications((items) => items.map((item) => item.id === updated.id ? updated : item));
        setUnreadCount((count) => Math.max(0, count - 1));
      } catch {
        // Keep the inbox usable even if mark-read fails.
      }
    }
    if (notification.actionUrl) {
      if (!isCurrentSession(generation)) return;
      const url = new URL(notification.actionUrl, window.location.origin);
      if (url.origin !== window.location.origin || !notification.actionUrl.startsWith('/') || notification.actionUrl.startsWith('//')) return;
      const targetWorkspace = url.searchParams.get('workspace_id');
      if (targetWorkspace && !workspaces.some(workspace => workspace.id === targetWorkspace)) {
        pushToast({ type: 'error', message: language === 'vi' ? 'Bạn không còn quyền mở kho học liệu này.' : 'You no longer have access to this workspace.' });
        return;
      }
      if (targetWorkspace) broadcastWorkspace(targetWorkspace);
      setNotificationPopoverOpen(false);
      navigate(url.pathname + url.search + url.hash);
    }
  };

  const handleMarkAllRead = async () => {
    const generation = sessionGeneration();
    try {
      await apiClient.markAllNotificationsRead();
      if (!isCurrentSession(generation)) return;
      setNotifications((items) => items.map((item) => ({ ...item, isRead: true })));
      setUnreadCount(0);
    } catch {
      if (isCurrentSession(generation)) pushToast({ type: 'error', message: language === 'vi' ? 'Chưa cập nhật được thông báo. Hãy thử lại.' : 'Could not update notifications. Please retry.' });
    }
  };

  const userName = user?.name || t.header?.guest || 'Guest';
  const userRole = user?.role || 'user';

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
              <p className="truncate text-xs text-muted-foreground">{getRoleDisplay(userRole)}</p>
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
              <PopoverContent className="w-[280px] p-0" align="start">
                <Command>
                  <CommandInput placeholder={t.workspace.searchPlaceholder} />
                  <CommandList>
                    <CommandEmpty>
                      {t.workspace.noWorkspaceMatches}
                    </CommandEmpty>
                    <CommandGroup heading={t.workspace.yourWorkspaces}>
                      {workspaces.map((workspace) => (
                        <CommandItem
                          key={workspace.id}
                          value={`${workspace.name} ${workspace.memberCount ?? ''}`}
                          onSelect={() => handleSelectWorkspace(workspace)}
                          className={cn(
                            'gap-2 data-[selected=true]:bg-muted data-[selected=true]:text-foreground',
                            currentWorkspace?.id === workspace.id && 'bg-muted/70'
                          )}
                        >
                          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-muted text-xs font-medium text-foreground">
                            {workspace.name.charAt(0).toUpperCase()}
                          </span>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-sm font-medium">{workspace.name}</p>
                            <p className="text-xs text-muted-foreground">
                              {workspace.memberCount ?? 0} {t.workspace.memberUnit}
                            </p>
                          </div>
                          <Check className={cn('h-4 w-4 text-primary', currentWorkspace?.id === workspace.id ? 'opacity-100' : 'opacity-0')} />
                        </CommandItem>
                      ))}
                    </CommandGroup>
                  </CommandList>
                </Command>
                <div className="grid grid-cols-2 gap-2 border-t border-border p-2">
                  <Button
                    type="button"
                    variant="default"
                    size="sm"
                    className="h-9 justify-center rounded-lg"
                    onClick={() => {
                      setWorkspacePopoverOpen(false);
                      setCreateWorkspaceOpen(true);
                    }}
                  >
                    <Plus className="h-4 w-4" />
                    {t.workspace.createShort}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="h-9 justify-center rounded-lg"
                    disabled={!currentWorkspace}
                    onClick={() => {
                      setWorkspacePopoverOpen(false);
                      setManageWorkspaceOpen(true);
                    }}
                  >
                    <Settings2 className="h-4 w-4" />
                    {t.workspace.settingsShort}
                  </Button>
                </div>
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
          <Popover
            open={notificationPopoverOpen}
            onOpenChange={(open) => {
              setNotificationPopoverOpen(open);
              if (open) void loadNotifications(true);
            }}
          >
            <PopoverTrigger asChild>
              <button
                className="workspace-notification-trigger relative flex h-10 w-10 items-center justify-center rounded-full border border-border transition hover:bg-muted"
                aria-label={t.header.notifications}
              >
                <Bell className="h-[18px] w-[18px]" />
                {unreadCount > 0 && (
                  <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1 text-[10px] font-semibold text-primary-foreground">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </button>
            </PopoverTrigger>
            <PopoverContent className="w-[min(360px,calc(100vw-24px))] p-0" align="end">
              <div className="flex items-center justify-between border-b border-border px-4 py-3">
                <div>
                  <p className="text-sm font-semibold">{language === 'vi' ? 'Thông báo' : 'Notifications'}</p>
                  <p className="text-xs text-muted-foreground">
                    {unreadCount > 0
                      ? (language === 'vi' ? `${unreadCount} chưa đọc` : `${unreadCount} unread`)
                      : (language === 'vi' ? 'Không có thông báo chưa đọc' : 'No unread notifications')}
                  </p>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="h-8 gap-1 rounded-lg px-2 text-xs"
                  disabled={unreadCount === 0}
                  onClick={handleMarkAllRead}
                >
                  <CheckCheck className="h-4 w-4" />
                  {language === 'vi' ? 'Đã đọc' : 'Read all'}
                </Button>
              </div>
              <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-2">
                <div className="min-w-0">
                  <p className="text-xs font-medium">{t.header.studyReminders}</p>
                  <p className="text-[11px] text-muted-foreground">{t.header.studyRemindersTime}</p>
                </div>
                <Switch
                  checked={reviewRemindersEnabled}
                  onCheckedChange={(checked) => {
                    setReviewRemindersEnabled(checked);
                    if (checked) lastReviewCheckRef.current = '';
                    if (user) localStorage.setItem(reviewPreferenceKey(user.id), checked ? '1' : '0');
                  }}
                  aria-label={t.header.studyReminders}
                />
              </div>
              <div className="max-h-[380px] overflow-y-auto p-2">
                {notificationsLoading ? (
                  <div className="px-3 py-8 text-center text-sm text-muted-foreground">
                    {language === 'vi' ? 'Đang tải thông báo...' : 'Loading notifications...'}
                  </div>
                ) : notifications.length === 0 ? (
                  <div className="px-3 py-8 text-center text-sm text-muted-foreground">
                    {language === 'vi' ? 'Chưa có thông báo nào.' : 'No notifications yet.'}
                  </div>
                ) : (
                  notifications.map((notification) => (
                    <button
                      key={notification.id}
                      data-notification-type={notification.type}
                      type="button"
                      onClick={() => handleNotificationClick(notification)}
                      className="flex w-full gap-3 rounded-lg px-3 py-3 text-left transition hover:bg-muted/80"
                    >
                      <span className={cn('mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full', notificationTone(notification.severity))}>
                        {notification.type === 'learning_schedule' ? <CalendarDays className="h-4 w-4" /> : notification.type === 'study_review' ? <Clock3 className="h-4 w-4" /> : notification.type === 'learning_goal' ? <Target className="h-4 w-4" /> : notification.type === 'learning_continue' ? <CirclePlay className="h-4 w-4" /> : <Info className="h-4 w-4" />}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="flex items-start justify-between gap-2">
                          <span className={cn('line-clamp-1 text-sm', notification.isRead ? 'font-medium text-foreground' : 'font-semibold text-foreground')}>
                            {notification.title}
                          </span>
                          {!notification.isRead && <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-primary" />}
                        </span>
                        <span className="mt-1 line-clamp-2 text-xs leading-5 text-muted-foreground">
                          {notification.message}
                        </span>
                        <span className="mt-1 block text-[11px] text-muted-foreground/80">
                          {formatNotificationTime(notification.createdAt)}
                        </span>
                      </span>
                    </button>
                  ))
                )}
              </div>
            </PopoverContent>
          </Popover>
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
    <CreateWorkspaceDialog
      open={createWorkspaceOpen}
      onOpenChange={setCreateWorkspaceOpen}
      pushToast={pushToast}
      onCreated={(workspace) => broadcastWorkspace(workspace.id)}
    />
    <ManageWorkspaceDialog
      open={manageWorkspaceOpen}
      onOpenChange={setManageWorkspaceOpen}
      workspace={currentWorkspace}
      currentUserId={user?.id}
      pushToast={pushToast}
      onUpdated={(workspace) => {
        queryClient.setQueryData<Workspace[]>(QUERY_KEYS.workspaces(), (items = []) =>
          items.map((item) => item.id === workspace.id ? workspace : item)
        );
      }}
      onRemoved={handleWorkspaceRemoved}
    />
    </>
  );
};

export default Header;
