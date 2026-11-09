import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import { Link, useNavigate, useOutletContext, useSearchParams } from 'react-router-dom';
import { ConversationTimeline } from '@/components/deeptutor/ConversationTimeline';
import {
  Activity, ArrowUpRight, Bell, BookOpen, Brain, BriefcaseBusiness, CalendarDays,
  Check, CircleHelp, Cloud, FileQuestion, KeyRound, Languages, Layers3, LogOut, Mail, Moon,
  RefreshCw, ShieldCheck, Sun, UserRound,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { apiClient, type RecentAccountActivityItem, type Workspace } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import type { AppOutletContext } from '@/App';
import { AgentManager } from '@/components/agents/AgentManager';

const activityIcons = {
  last_login: Activity,
  workspace_joined: BriefcaseBusiness,
  notification_received: Bell,
  document_added: BookOpen,
  quiz_created: FileQuestion,
  flashcards_created: Layers3,
  message_sent: Mail,
} satisfies Record<RecentAccountActivityItem['type'], typeof Activity>;

const inputClass = 'mt-1.5 h-9 w-full rounded-md border border-border bg-background px-3 text-sm text-foreground outline-none transition focus:border-primary/60 focus:ring-1 focus:ring-primary/15';
const linkClass = 'flex min-w-0 items-center gap-3 px-3 py-2.5 text-left transition-colors hover:bg-muted/40 lg:py-3.5';

const Settings = () => {
  const { pushToast, theme, setTheme } = useOutletContext<AppOutletContext>();
  const { t, language, setLanguage } = useI18n();
  const { user, logout, reloadUser } = useAuth();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const section = ['activity', 'archived', 'agents'].includes(params.get('section') || '') ? params.get('section')! : 'profile';
  useEffect(() => {
    if (params.get('section') === 'memory') navigate('/chat?memory=1', { replace: true });
  }, [params, navigate]);
  const [workspaceId, setWorkspaceId] = useState(() => localStorage.getItem('currentWorkspaceId') || 'default');
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activities, setActivities] = useState<RecentAccountActivityItem[]>([]);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [selectedPasswordMode, setSelectedPasswordMode] = useState<'change' | 'reset' | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [otp, setOtp] = useState('');
  const [requestingOtp, setRequestingOtp] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const [checkingHealth, setCheckingHealth] = useState(true);
  const [health, setHealth] = useState<{ connected: boolean; version?: string } | null>(null);
  const profileRequestId = useRef(0);
  const healthRequestId = useRef(0);

  const formatDate = useCallback((value?: string, withTime = false) => {
    if (!value) return language === 'vi' ? 'Chưa có' : 'Not available';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return language === 'vi' ? 'Chưa có' : 'Not available';
    return withTime
      ? date.toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')
      : date.toLocaleDateString(language === 'vi' ? 'vi-VN' : 'en-US');
  }, [language]);

  const loadProfile = useCallback(async () => {
    if (!user?.id) return;
    const requestId = ++profileRequestId.current;
    setProfileLoading(true);
    try {
      const [workspaceResult, activityResult, userResult] = await Promise.allSettled([
        apiClient.getWorkspaces(),
        apiClient.getRecentAccountActivity(20),
        reloadUser(),
      ]);
      if (requestId !== profileRequestId.current) return;
      setWorkspaces(workspaceResult.status === 'fulfilled' ? workspaceResult.value : []);
      setActivities(activityResult.status === 'fulfilled' ? activityResult.value : []);
      setProfileError([workspaceResult, activityResult, userResult]
        .some((result) => result.status === 'rejected'));
    } finally {
      if (requestId === profileRequestId.current) setProfileLoading(false);
    }
  }, [reloadUser, user?.id]);

  const checkBackendHealth = useCallback(async () => {
    const requestId = ++healthRequestId.current;
    setCheckingHealth(true);
    try {
      const response = await apiClient.checkHealth();
      if (requestId === healthRequestId.current) setHealth({ connected: response.ok, version: response.version });
    } catch {
      if (requestId === healthRequestId.current) setHealth({ connected: false });
    } finally {
      if (requestId === healthRequestId.current) setCheckingHealth(false);
    }
  }, []);

  useEffect(() => {
    setWorkspaces([]);
    setActivities([]);
    setProfileError(false);
    setCurrentPassword('');
    setNewPassword('');
    setConfirmPassword('');
    setOtp('');
    setSelectedPasswordMode(null);
    void loadProfile();
    return () => { profileRequestId.current += 1; };
  }, [loadProfile]);

  useEffect(() => {
    void checkBackendHealth();
    return () => { healthRequestId.current += 1; };
  }, [checkBackendHealth]);

  useEffect(() => {
    const handleWorkspaceChange = (event: Event) => {
      const id = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId;
      setWorkspaceId(id || localStorage.getItem('currentWorkspaceId') || 'default');
    };
    window.addEventListener('workspace-changed', handleWorkspaceChange);
    window.addEventListener('storage', handleWorkspaceChange);
    return () => {
      window.removeEventListener('workspace-changed', handleWorkspaceChange);
      window.removeEventListener('storage', handleWorkspaceChange);
    };
  }, []);

  const activityLabels: Record<RecentAccountActivityItem['type'], string> = {
    last_login: t.settings.activityLastLogin,
    workspace_joined: t.settings.activityWorkspaceJoined,
    notification_received: t.settings.activityNotification,
    document_added: t.settings.activityDocumentAdded,
    quiz_created: t.settings.activityQuizCreated,
    flashcards_created: t.settings.activityFlashcardsCreated,
    message_sent: t.settings.activityMessageSent,
  };

  const initials = useMemo(() => {
    const parts = (user?.name || user?.email || 'User').trim().split(/\s+/);
    return parts.length === 1 ? parts[0].slice(0, 2).toUpperCase() : `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }, [user]);
  const currentWorkspace = workspaces.find((workspace) => workspace.id === workspaceId);
  const passwordMode = selectedPasswordMode ?? (user?.googleId ? 'reset' : 'change');
  const roleLabel = user?.role === 'admin'
    ? (language === 'vi' ? 'Quản trị viên' : 'Administrator')
    : (language === 'vi' ? 'Người dùng' : 'User');

  const requestPasswordOtp = async () => {
    if (!user?.email || requestingOtp) return;
    setRequestingOtp(true);
    try {
      const result = await apiClient.requestOtp(user.email, passwordMode === 'reset' ? 'password_reset' : 'password_change');
      pushToast({ type: 'success', message: result.alreadySent ? t.settings.otpAlreadySent : t.settings.otpSent });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : t.settings.otpFailed });
    } finally {
      setRequestingOtp(false);
    }
  };

  const submitPassword = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if ((passwordMode === 'change' && !currentPassword) || !newPassword || !confirmPassword || !otp) {
      pushToast({ type: 'error', message: t.settings.requiredPasswordFields });
      return;
    }
    if (newPassword !== confirmPassword) {
      pushToast({ type: 'error', message: t.settings.passwordMismatch });
      return;
    }
    if (newPassword.length < 8) {
      pushToast({ type: 'error', message: t.settings.passwordTooShort });
      return;
    }
    setChangingPassword(true);
    try {
      if (passwordMode === 'reset') {
        await apiClient.forgotPassword(user!.email, otp, newPassword);
      } else {
        await apiClient.changePassword(currentPassword, newPassword, otp);
      }
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setOtp('');
      pushToast({ type: 'success', message: passwordMode === 'reset' ? t.settings.passwordReset : t.settings.passwordChanged });
      await logout();
      navigate('/login', { replace: true });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : t.settings.passwordChangeFailed });
    } finally {
      setChangingPassword(false);
    }
  };

  const signOut = async () => {
    try {
      await logout(true);
      navigate('/login');
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : t.common.error });
    }
  };

  return (
    <div className="workspace-settings w-full min-w-0 space-y-2 pb-3">
      <Tabs value={section} onValueChange={value => setParams({ section: value })} className="space-y-2">
        <header className="flex min-w-0 flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-3">
            {user?.avatarUrl ? (
              <img src={user.avatarUrl} alt={user.name || user.email} className="h-10 w-10 shrink-0 rounded-lg border border-border object-cover" />
            ) : (
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-sm font-semibold text-primary">{initials}</span>
            )}
            <div className="min-w-0">
              <h1 className="text-xl font-bold leading-tight">{t.settings.title}</h1>
              <p className="truncate text-xs text-muted-foreground">{user?.name || user?.email || t.settings.subtitle}</p>
            </div>
          </div>
          <div className="ml-auto flex min-w-0 items-center gap-2">
            <TabsList className="inline-flex h-auto min-h-9 min-w-0 max-w-full flex-wrap gap-0.5 rounded-lg border border-border bg-card p-0.5">
              <TabsTrigger value="profile" className="gap-1.5 px-2 text-xs sm:px-3 sm:text-sm"><UserRound className="hidden h-4 w-4 sm:block" /><span className="sm:hidden">{t.account.profile}</span><span className="hidden sm:inline">{t.settings.profileAndSettings}</span></TabsTrigger>
              <TabsTrigger value="activity" className="gap-1.5 px-2 text-xs sm:px-3 sm:text-sm"><Activity className="hidden h-4 w-4 sm:block" /><span className="sm:hidden">{t.settings.activityShort}</span><span className="hidden sm:inline">{t.settings.recentActivity}</span></TabsTrigger>
              <TabsTrigger value="archived" className="px-2 text-xs sm:px-3 sm:text-sm">{t.chat.viewArchive}</TabsTrigger>
              <TabsTrigger value="agents" className="px-2 text-xs sm:px-3 sm:text-sm">Agents</TabsTrigger>
            </TabsList>
            <Button type="button" variant="outline" size="sm" disabled={profileLoading} onClick={() => void loadProfile()} className="shrink-0 gap-2" aria-label={t.account.refresh} title={t.account.refresh}>
              <RefreshCw className={`h-4 w-4 ${profileLoading ? 'animate-spin' : ''}`} /><span className="hidden sm:inline">{t.account.refresh}</span>
            </Button>
          </div>
        </header>

        {profileError && (
          <div role="alert" className="rounded-md border border-amber-500/30 bg-amber-500/5 px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
            {t.dashboard.partialData}
          </div>
        )}

        <TabsContent value="agents" className="mt-0"><AgentManager /></TabsContent>
        <TabsContent value="profile" className="mt-0">
          <div className="grid min-w-0 items-start gap-2 lg:grid-cols-2 lg:items-stretch">
            <div className="flex min-w-0 flex-col gap-2">
              <section aria-labelledby="settings-profile" className="min-w-0 overflow-hidden rounded-lg border border-border bg-card">
                <div className="flex items-center gap-2 border-b border-border px-3 py-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><UserRound className="h-4 w-4" /></span>
                  <h2 id="settings-profile" className="min-w-0 flex-1 truncate text-sm font-semibold">{t.account.profileInfo}</h2>
                  {currentWorkspace && <span className="max-w-[45%] truncate text-xs text-muted-foreground" title={currentWorkspace.name}>{currentWorkspace.name}</span>}
                </div>
                <dl className="grid gap-x-4 px-3 sm:grid-cols-2">
                  {[
                    { icon: UserRound, label: t.account.fullName, value: user?.name || '-' },
                    { icon: Mail, label: 'Email', value: user?.email || '-' },
                    { icon: ShieldCheck, label: t.account.role, value: roleLabel },
                    { icon: CalendarDays, label: t.account.memberSince, value: formatDate(user?.createdAt) },
                    { icon: Activity, label: t.account.lastLogin, value: formatDate(user?.lastLogin, true) },
                    { icon: Check, label: t.account.emailVerified, value: formatDate(user?.emailVerifiedAt) },
                  ].map(({ icon: Icon, label, value }) => (
                    <div key={label} className="min-w-0 border-b border-border/70 py-1.5 last:border-b-0 lg:py-3">
                      <dt className="flex items-center gap-1.5 text-xs text-muted-foreground"><Icon className="h-3.5 w-3.5 shrink-0" />{label}</dt>
                      <dd className="mt-1 break-words text-sm font-medium">{value}</dd>
                    </div>
                  ))}
                </dl>
              </section>

              {user && (
                <section aria-labelledby="settings-security" className="overflow-hidden rounded-lg border border-border bg-card lg:flex lg:flex-1 lg:flex-col">
                  <div className="flex flex-wrap items-center gap-2 border-b border-border px-3 py-2">
                    <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><KeyRound className="h-4 w-4" /></span>
                    <h2 id="settings-security" className="text-sm font-semibold">{t.settings.security}</h2>
                    <div className="ml-auto flex max-w-full flex-wrap items-center justify-end gap-1" role="group" aria-label={t.settings.security}>
                      {(['change', 'reset'] as const).map((mode) => (
                        <button key={mode} type="button" aria-pressed={passwordMode === mode} onClick={() => { setSelectedPasswordMode(mode); setOtp(''); setCurrentPassword(''); }} className={`rounded-md px-2 py-1.5 text-xs font-medium transition-colors sm:px-3 ${passwordMode === mode ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:bg-muted/50 hover:text-foreground'}`}>
                          {mode === 'change' ? t.settings.changePassword : t.settings.resetByEmail}
                        </button>
                      ))}
                    </div>
                  </div>
                  <form onSubmit={submitPassword} className="grid gap-2.5 p-3 sm:grid-cols-2 lg:flex-1 lg:content-between lg:gap-3 lg:p-4">
                    <label className="block text-xs font-medium sm:col-span-2">{t.settings.currentPassword}{passwordMode === 'reset' && <span className="ml-1 text-muted-foreground">({t.settings.optional})</span>}<input type="password" autoComplete="current-password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} className={inputClass} /></label>
                    <label className="block text-xs font-medium">{t.settings.newPassword}<input type="password" autoComplete="new-password" minLength={8} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} className={inputClass} /></label>
                    <label className="block text-xs font-medium">{t.settings.confirmPassword}<input type="password" autoComplete="new-password" minLength={8} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} className={inputClass} /></label>
                    <div className="sm:col-span-2">
                      <label htmlFor="password-otp" className="block text-xs font-medium">{t.settings.otp}</label>
                      <div className="mt-1.5 flex flex-wrap items-center gap-2">
                        <input id="password-otp" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={otp} onChange={(event) => setOtp(event.target.value)} className="h-9 min-w-40 flex-1 rounded-md border border-border bg-background px-3 text-sm outline-none transition focus:border-primary/60 focus:ring-1 focus:ring-primary/15" />
                        <Button type="button" variant="outline" size="sm" disabled={requestingOtp} onClick={requestPasswordOtp} className="shrink-0">{t.settings.sendOtp}</Button>
                        <Button type="submit" size="sm" disabled={changingPassword} className="ml-auto shrink-0 gap-2"><Check className="h-4 w-4" />{changingPassword ? t.settings.saving : passwordMode === 'reset' ? t.settings.resetPassword : t.settings.changePassword}</Button>
                      </div>
                    </div>
                  </form>
                </section>
              )}
            </div>

            <div className="flex min-w-0 flex-col gap-2">
              <section aria-labelledby="settings-system" className="overflow-hidden rounded-lg border border-border bg-card">
                <div className="flex items-center gap-2 border-b border-border px-3 py-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><Cloud className="h-4 w-4" /></span>
                  <h2 id="settings-system" className="text-sm font-semibold">{t.settings.backendStatus}</h2>
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 lg:py-3">
                  <div className="flex min-w-0 items-center gap-2 text-sm">
                    <span className={`h-2 w-2 shrink-0 rounded-full ${checkingHealth ? 'bg-amber-500' : health?.connected ? 'bg-emerald-500' : 'bg-rose-500'}`} />
                    <span>{checkingHealth ? t.settings.checkingStatus : health?.connected ? t.settings.connected : t.settings.disconnected}</span>
                    {health?.connected && health.version && <span className="text-xs text-muted-foreground">v{health.version}</span>}
                  </div>
                  <Button type="button" variant="outline" size="sm" disabled={checkingHealth} onClick={() => void checkBackendHealth()} className="gap-2"><RefreshCw className={`h-4 w-4 ${checkingHealth ? 'animate-spin' : ''}`} />{t.settings.refreshStatus}</Button>
                </div>
              </section>

              <section aria-labelledby="settings-appearance" className="overflow-hidden rounded-lg border border-border bg-card">
                <div className="flex items-center gap-2 border-b border-border px-3 py-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><Sun className="h-4 w-4" /></span>
                  <h2 id="settings-appearance" className="text-sm font-semibold">{t.settings.appearance}</h2>
                </div>
                <div className="divide-y divide-border/70">
                  <div className="flex flex-col gap-2 px-3 py-2 md:flex-row md:items-center md:justify-between lg:py-3">
                    <span className="flex items-center gap-2 text-sm font-medium"><Languages className="h-4 w-4 text-muted-foreground" />{t.settings.uiLanguage}</span>
                    <div className="inline-flex max-w-full self-start rounded-md border border-border bg-muted/40 p-0.5 md:self-auto" role="group" aria-label={t.settings.uiLanguage}>
                      <button type="button" aria-pressed={language === 'vi'} onClick={() => setLanguage('vi')} className={`h-8 min-w-20 rounded px-3 text-sm transition-colors ${language === 'vi' ? 'bg-card font-semibold text-primary shadow-sm' : 'text-muted-foreground hover:text-foreground'}`}>Tiếng Việt</button>
                      <button type="button" aria-pressed={language === 'en'} onClick={() => setLanguage('en')} className={`h-8 min-w-20 rounded px-3 text-sm transition-colors ${language === 'en' ? 'bg-card font-semibold text-primary shadow-sm' : 'text-muted-foreground hover:text-foreground'}`}>English</button>
                    </div>
                  </div>
                  <div className="flex flex-col gap-2 px-3 py-2 md:flex-row md:items-center md:justify-between lg:py-3">
                    <span className="flex items-center gap-2 text-sm font-medium">{theme === 'dark' ? <Moon className="h-4 w-4 text-muted-foreground" /> : <Sun className="h-4 w-4 text-muted-foreground" />}{t.settings.theme}</span>
                    <div className="inline-flex max-w-full self-start rounded-md border border-border bg-muted/40 p-0.5 md:self-auto" role="group" aria-label={t.settings.theme}>
                      <button type="button" aria-pressed={theme === 'light'} onClick={() => setTheme('light')} className={`flex h-8 min-w-20 items-center justify-center gap-1.5 rounded px-3 text-sm transition-colors ${theme === 'light' ? 'bg-card font-semibold text-primary shadow-sm' : 'text-muted-foreground hover:text-foreground'}`}><Sun className="h-4 w-4" />{t.settings.light}</button>
                      <button type="button" aria-pressed={theme === 'dark'} onClick={() => setTheme('dark')} className={`flex h-8 min-w-20 items-center justify-center gap-1.5 rounded px-3 text-sm transition-colors ${theme === 'dark' ? 'bg-card font-semibold text-primary shadow-sm' : 'text-muted-foreground hover:text-foreground'}`}><Moon className="h-4 w-4" />{t.settings.dark}</button>
                    </div>
                  </div>
                </div>
              </section>

              <section aria-labelledby="settings-tools" className="overflow-hidden rounded-lg border border-border bg-card">
                <div className="flex items-center gap-2 border-b border-border px-3 py-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><Cloud className="h-4 w-4" /></span>
                  <h2 id="settings-tools" className="text-sm font-semibold">{t.settings.otherSettings}</h2>
                </div>
                <div className="divide-y divide-border/70">
                  <Link to="/ai-config" className={linkClass}><Cloud className="h-4 w-4 shrink-0 text-muted-foreground" /><span className="min-w-0 flex-1 text-sm font-medium">{t.settings.aiConfiguration}</span><ArrowUpRight className="h-4 w-4 shrink-0 text-muted-foreground" /></Link>
                  <Link to="/knowledge" className={linkClass}><BookOpen className="h-4 w-4 shrink-0 text-muted-foreground" /><span className="min-w-0 flex-1 text-sm font-medium">{t.settings.knowledgeBase}</span><ArrowUpRight className="h-4 w-4 shrink-0 text-muted-foreground" /></Link>
                  <Link to="/chat?memory=1" className={linkClass}><Brain className="h-4 w-4 shrink-0 text-muted-foreground" /><span className="min-w-0 flex-1 text-sm font-medium">{t.settings.memory}</span><ArrowUpRight className="h-4 w-4 shrink-0 text-muted-foreground" /></Link>
                </div>
                <div className="border-t border-border/70 p-2">
                  <button type="button" onClick={() => void signOut()} className="flex w-full items-center justify-center gap-2 rounded-md bg-destructive px-3 py-2 text-sm font-semibold text-destructive-foreground transition-colors hover:bg-destructive/90"><LogOut className="h-4 w-4" />{t.settings.logout}</button>
                </div>
              </section>
            </div>
          </div>

          <section aria-labelledby="settings-troubleshooting" className="mt-2 overflow-hidden rounded-lg border border-border bg-card">
            <div className="flex items-center gap-2 border-b border-border px-3 py-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><CircleHelp className="h-4 w-4" /></span>
              <h2 id="settings-troubleshooting" className="text-sm font-semibold">{t.settings.troubleshooting}</h2>
            </div>
            <div className="grid divide-y divide-border/70 md:grid-cols-3 md:divide-x md:divide-y-0">
              {[
                { icon: Mail, title: t.settings.otpHelpTitle, detail: t.settings.otpHelpDetail },
                { icon: KeyRound, title: t.settings.passwordHelpTitle, detail: t.settings.passwordHelpDetail },
                { icon: Cloud, title: t.settings.connectionHelpTitle, detail: t.settings.connectionHelpDetail },
              ].map(({ icon: Icon, title, detail }) => (
                <div key={title} className="flex min-w-0 gap-2.5 px-3 py-3 lg:py-4">
                  <Icon className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                  <div className="min-w-0">
                    <h3 className="text-sm font-medium">{title}</h3>
                    <p className="mt-1 text-xs leading-5 text-muted-foreground">{detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </TabsContent>

        <TabsContent value="activity" className="mt-0">
          <section aria-labelledby="settings-activity" className="flex max-h-[calc(100dvh-8.5rem)] min-h-0 flex-col overflow-hidden rounded-lg border border-border bg-card">
            <div className="flex items-center gap-2 border-b border-border px-3 py-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10 text-primary"><Activity className="h-4 w-4" /></span>
              <h2 id="settings-activity" className="text-sm font-semibold">{t.settings.recentActivity}</h2>
            </div>
            {activities.length === 0 ? (
              <p className="px-4 py-10 text-center text-sm text-muted-foreground">{t.account.noActivity}</p>
            ) : (
              <div className="chat-scrollbar min-h-0 overflow-y-auto overscroll-contain divide-y divide-border/70">
                {activities.map((item) => {
                  const Icon = activityIcons[item.type] || Activity;
                  const label = activityLabels[item.type] || item.type;
                  return (
                    <div key={item.id} className="flex min-w-0 gap-3 px-4 py-3">
                      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-muted text-muted-foreground"><Icon className="h-4 w-4" /></span>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5">
                          <p className="min-w-0 break-words text-sm font-medium">{label}</p>
                          <time className="shrink-0 text-xs text-muted-foreground" dateTime={item.occurredAt}>{formatDate(item.occurredAt, true)}</time>
                        </div>
                        {(item.title || item.detail || item.type === 'last_login') && (
                          <p className="mt-0.5 line-clamp-2 break-words text-xs text-muted-foreground">
                            {[item.title, item.detail].filter(Boolean).join(' · ') || user?.email}
                          </p>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </TabsContent>
        <TabsContent value="archived" className="max-w-2xl"><ConversationTimeline archived /></TabsContent>
      </Tabs>
    </div>
  );
};

export default Settings;
