import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  Bell,
  BookOpen,
  BriefcaseBusiness,
  CalendarDays,
  Clock3,
  FileQuestion,
  Layers3,
  Mail,
  RefreshCw,
  ShieldCheck,
  UserCircle2,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { apiClient, type AppNotification, type StudyFlashcardDeck, type StudyQuizSet, type Workspace } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { cn } from '@/lib/utils';

type ActivityItem = {
  id: string;
  title: string;
  description: string;
  time?: string;
  type: 'account' | 'notification' | 'workspace' | 'quiz' | 'flashcards';
};

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

export default function Account() {
  const { user, reloadUser } = useAuth();
  const { language, t } = useI18n();
  const labels = t.account;
  const [workspaceId, setWorkspaceId] = useState(() => localStorage.getItem('currentWorkspaceId') || 'default');
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [quizzes, setQuizzes] = useState<StudyQuizSet[]>([]);
  const [decks, setDecks] = useState<StudyFlashcardDeck[]>([]);
  const [loading, setLoading] = useState(false);

  const formatDate = useCallback((value?: string, withTime = false) => {
    if (!value) return language === 'vi' ? 'Chưa có' : 'Not available';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return language === 'vi' ? 'Chưa có' : 'Not available';
    return withTime
      ? date.toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')
      : date.toLocaleDateString(language === 'vi' ? 'vi-VN' : 'en-US');
  }, [language]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [workspaceItems, notificationData, quizItems, deckItems] = await Promise.all([
        apiClient.getWorkspaces(),
        apiClient.getNotifications({ limit: 8 }),
        apiClient.listStudyQuizzes(workspaceId),
        apiClient.listStudyFlashcards(workspaceId),
        reloadUser().catch(() => null),
      ]);
      setWorkspaces(workspaceItems);
      setNotifications(notificationData.items);
      setQuizzes(quizItems);
      setDecks(deckItems);
    } finally {
      setLoading(false);
    }
  }, [reloadUser, workspaceId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const detail = (event as CustomEvent<{ workspaceId?: string }>).detail;
      setWorkspaceId(detail?.workspaceId || localStorage.getItem('currentWorkspaceId') || 'default');
    };
    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, []);

  const initials = useMemo(() => {
    const name = user?.name || user?.email || 'User';
    const parts = name.trim().split(/\s+/);
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }, [user]);

  const currentWorkspace = useMemo(
    () => workspaces.find((workspace) => workspace.id === workspaceId) || workspaces[0],
    [workspaceId, workspaces]
  );

  const activities = useMemo<ActivityItem[]>(() => {
    const items: ActivityItem[] = [];
    if (user?.lastLogin) {
      items.push({
        id: 'last-login',
        type: 'account',
        title: labels.lastLogin || 'Last login',
        description: user.email,
        time: user.lastLogin,
      });
    }
    notifications.forEach((item) => {
      items.push({
        id: `notification-${item.id}`,
        type: 'notification',
        title: item.title,
        description: item.message,
        time: item.createdAt,
      });
    });
    quizzes.slice(0, 5).forEach((quiz) => {
      items.push({
        id: `quiz-${quiz.id}`,
        type: 'quiz',
        title: quiz.title,
        description: `${quiz.questions.length} ${labels.questions || 'questions'}`,
        time: quiz.createdAt,
      });
    });
    decks.slice(0, 5).forEach((deck) => {
      items.push({
        id: `deck-${deck.id}`,
        type: 'flashcards',
        title: deck.title,
        description: `${deck.cards.length} ${labels.cards || 'cards'}`,
        time: deck.createdAt,
      });
    });
    workspaces.slice(0, 4).forEach((workspace) => {
      items.push({
        id: `workspace-${workspace.id}`,
        type: 'workspace',
        title: workspace.name,
        description: labels.workspaceJoined || 'Workspace access',
        time: workspace.createdAt,
      });
    });
    return items
      .filter((item) => item.time)
      .sort((a, b) => new Date(b.time || 0).getTime() - new Date(a.time || 0).getTime())
      .slice(0, 14);
  }, [decks, labels, notifications, quizzes, user, workspaces]);

  const typeIcon = (type: ActivityItem['type']) => {
    switch (type) {
      case 'notification':
        return Bell;
      case 'workspace':
        return BriefcaseBusiness;
      case 'quiz':
        return FileQuestion;
      case 'flashcards':
        return Layers3;
      default:
        return Activity;
    }
  };

  const roleLabel = user?.role === 'admin'
    ? (language === 'vi' ? 'Quản trị viên' : 'Administrator')
    : (language === 'vi' ? 'Người dùng' : 'User');

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-4">
      <div className="rounded-xl border border-border bg-card/80 p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-4">
            {user?.avatarUrl ? (
              <img src={user.avatarUrl} alt={user.name || user.email} className="h-16 w-16 rounded-2xl border border-border object-cover" />
            ) : (
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-xl font-bold text-primary">
                {initials}
              </div>
            )}
            <div className="min-w-0">
              <h1 className="truncate text-2xl font-bold">{labels.title || 'Account'}</h1>
              <p className="mt-1 truncate text-sm text-muted-foreground">{user?.name || user?.email}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <Badge variant="secondary" className="gap-1.5">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  {roleLabel}
                </Badge>
                {currentWorkspace && (
                  <Badge variant="outline" className="gap-1.5">
                    <BriefcaseBusiness className="h-3.5 w-3.5" />
                    {currentWorkspace.name}
                  </Badge>
                )}
              </div>
            </div>
          </div>
          <Button variant="outline" onClick={loadData} disabled={loading} className="gap-2">
            <RefreshCw className={cn('h-4 w-4', loading && 'animate-spin')} />
            {labels.refresh || 'Refresh'}
          </Button>
        </div>
      </div>

      <Tabs defaultValue="profile" className="space-y-4">
        <TabsList className="grid w-full max-w-md grid-cols-2">
          <TabsTrigger value="profile" className="gap-2">
            <UserCircle2 className="h-4 w-4" />
            {labels.profile || 'Profile'}
          </TabsTrigger>
          <TabsTrigger value="activity" className="gap-2">
            <Activity className="h-4 w-4" />
            {labels.activityLog || 'Activity log'}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="profile" className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">{labels.profileInfo || 'Profile information'}</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-3 sm:grid-cols-2">
                <InfoRow icon={UserCircle2} label={labels.fullName || 'Full name'} value={user?.name || '-'} />
                <InfoRow icon={Mail} label="Email" value={user?.email || '-'} />
                <InfoRow icon={ShieldCheck} label={labels.role || 'Role'} value={roleLabel} />
                <InfoRow icon={CalendarDays} label={labels.memberSince || 'Member since'} value={formatDate(user?.createdAt)} />
                <InfoRow icon={Clock3} label={labels.lastLogin || 'Last login'} value={formatDate(user?.lastLogin, true)} />
                <InfoRow icon={ShieldCheck} label={labels.emailVerified || 'Email verified'} value={formatDate(user?.emailVerifiedAt)} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">{labels.studySnapshot || 'Study snapshot'}</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-3">
                <Metric label={labels.workspaces || 'Workspaces'} value={workspaces.length} />
                <Metric label={labels.unreadNotifications || 'Unread'} value={notifications.filter((item) => !item.isRead).length} />
                <Metric label={labels.quizSets || 'Quiz sets'} value={quizzes.length} />
                <Metric label={labels.flashcardDecks || 'Flashcards'} value={decks.length} />
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="activity">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">{labels.activityLog || 'Activity log'}</CardTitle>
            </CardHeader>
            <CardContent>
              {activities.length === 0 ? (
                <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
                  {labels.noActivity || 'No activity yet.'}
                </div>
              ) : (
                <div className="space-y-3">
                  {activities.map((item) => {
                    const Icon = typeIcon(item.type);
                    return (
                      <div key={item.id} className="flex gap-3 rounded-xl border border-border bg-background/70 p-3">
                        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary">
                          <Icon className="h-4 w-4" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <p className="truncate text-sm font-semibold">{item.title}</p>
                            <span className="text-xs text-muted-foreground">{formatDate(item.time, true)}</span>
                          </div>
                          <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">{item.description}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function InfoRow({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof UserCircle2;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl border border-border bg-background/70 p-3">
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <Icon className="h-3.5 w-3.5" />
        {label}
      </div>
      <p className="mt-2 truncate text-sm font-semibold">{value}</p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-border bg-background/70 p-4 text-center">
      <p className="text-2xl font-bold text-primary">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{label}</p>
    </div>
  );
}
