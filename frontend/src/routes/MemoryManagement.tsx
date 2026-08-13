/**
 * Memory Management Page - unified memory and knowledge graph workspace.
 */
import { useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  BookOpen,
  Brain,
  Clock3,
  Database,
  Filter,
  Loader2,
  Network,
  Sparkles,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useAuthStore } from '@/lib/authStore';
import { apiClient } from '@/lib/api';
import { FactManagementPanel } from '@/components/memori/FactManagementPanel';
import { KnowledgeGraphView } from '@/components/memori/KnowledgeGraphView';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { useMemori } from '@/hooks/useMemori';
import type { MemoryType } from '@/types/memori';

type MemoryFilter = MemoryType | 'all';

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

export default function MemoryManagement() {
  const { t, language } = useI18n();
  const { user } = useAuthStore();
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [memoryVersion, setMemoryVersion] = useState(0);
  const [memoryFilter, setMemoryFilter] = useState<MemoryFilter>('all');

  useEffect(() => {
    apiClient.getWorkspaces().then((workspaces) => {
      if (workspaces.length === 0) return;

      const savedId = localStorage.getItem('currentWorkspaceId');
      const selectedWorkspace = workspaces.find((workspace) => workspace.id === savedId) || workspaces[0];
      setWorkspaceId(selectedWorkspace.id);
      localStorage.setItem('currentWorkspaceId', selectedWorkspace.id);
    }).catch(console.error);
  }, []);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const nextWorkspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');
      if (!nextWorkspaceId || nextWorkspaceId === workspaceId) return;

      setWorkspaceId(nextWorkspaceId);
      setMemoryVersion((version) => version + 1);
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [workspaceId]);

  const entityId = user?.id || '';
  const {
    stats,
    statsLoading,
    statsError,
    loadStats,
  } = useMemori(workspaceId || undefined, entityId || undefined);
  const activeMemoryType = memoryFilter === 'all' ? undefined : memoryFilter;

  useEffect(() => {
    if (!workspaceId || !entityId) return;

    void loadStats(activeMemoryType);
  }, [activeMemoryType, entityId, loadStats, memoryVersion, workspaceId]);

  const factsTotal = stats?.totalFacts || 0;
  const triplesTotal = stats?.totalTriples || 0;
  const avgImportance = stats?.avgImportance || 0;
  const factsToday = stats?.factsToday || 0;
  const memoryFacts = stats?.memoryFacts || 0;
  const studyFacts = stats?.studyFacts || 0;
  const manualMemoryFacts = stats?.manualMemoryFacts || 0;
  const chatMemoryFacts = stats?.conversationMemoryFacts || 0;

  const dayFormatter = new Intl.DateTimeFormat(language === 'vi' ? 'vi-VN' : 'en-US', {
    weekday: 'short',
  });
  const activityByDay = (stats?.dailyActivity || []).map((item) => ({
    ...item,
    label: dayFormatter.format(new Date(`${item.key}T00:00:00`)),
  }));
  const maxDayActivity = Math.max(...activityByDay.map((item) => item.count), 1);
  const activityByHour = (stats?.hourlyActivity || []).map((item) => ({
    label: item.key,
    count: item.count,
  }));
  const maxHourActivity = Math.max(...activityByHour.map((item) => item.count), 1);

  const filters: Array<{
    value: MemoryFilter;
    label: string;
    icon: typeof Filter;
  }> = [
    { value: 'all', label: t.memory?.all || 'Tất cả', icon: Filter },
    { value: 'memory', label: t.memory?.longTermMemory || 'Bộ nhớ dài hạn', icon: Brain },
    { value: 'study', label: t.memory?.studyNote || 'Sổ tay học tập', icon: BookOpen },
  ];
  const activeFilterLabel = filters.find((option) => option.value === memoryFilter)?.label
    || t.memory?.all
    || 'Tất cả';

  const metricChips = [
    {
      label: t.memory?.totalFacts || 'Tổng sự kiện',
      value: factsTotal,
      icon: Database,
      tone: 'text-primary',
      background: 'bg-primary/10',
    },
    {
      label: t.memory?.relations || 'Quan hệ',
      value: triplesTotal,
      icon: Network,
      tone: 'text-blue-500',
      background: 'bg-blue-500/10',
    },
    {
      label: t.memory?.avgImportance || 'Độ quan trọng TB',
      value: avgImportance.toFixed(1),
      icon: Sparkles,
      tone: 'text-emerald-500',
      background: 'bg-emerald-500/10',
    },
    {
      label: t.memory?.factsToday || 'Sự kiện hôm nay',
      value: factsToday,
      icon: Activity,
      tone: 'text-cyan-500',
      background: 'bg-cyan-500/10',
    },
    {
      label: t.memory?.longTermMemory || 'Bộ nhớ dài hạn',
      value: memoryFacts,
      detail: `${manualMemoryFacts} ${t.memory?.manualFacts || 'thủ công'} · ${chatMemoryFacts} ${t.memory?.fromConversation || 'từ hội thoại'}`,
      icon: Brain,
      tone: 'text-teal-500',
      background: 'bg-teal-500/10',
    },
    {
      label: t.memory?.studyNote || 'Sổ tay học tập',
      value: studyFacts,
      icon: BookOpen,
      tone: 'text-sky-500',
      background: 'bg-sky-500/10',
    },
  ];

  const handleMemoryChanged = () => {
    setMemoryVersion((version) => version + 1);
  };

  const handleStatsChanged = () => {
    void loadStats(activeMemoryType);
  };

  return (
    <div className="flex h-[calc(100vh-88px)] min-h-0 flex-col gap-2 overflow-y-auto lg:overflow-hidden">
      <header className="flex shrink-0 flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-xl font-bold">{t.memory?.management || 'Quản lý Bộ nhớ'}</h1>
          <p className="text-xs text-muted-foreground">
            {t.memory?.subtitle || 'Quản lý sự kiện và đồ thị tri thức'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1 rounded-lg border border-border bg-card p-1">
            {filters.map((option) => {
              const Icon = option.icon;
              const selected = memoryFilter === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setMemoryFilter(option.value)}
                  aria-pressed={selected}
                  className={`inline-flex h-8 items-center gap-1.5 rounded-md px-2.5 text-sm transition-colors ${
                    selected
                      ? 'bg-primary/10 font-medium text-primary'
                      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {option.label}
                </button>
              );
            })}
          </div>

          <Popover>
            <PopoverTrigger asChild>
              <button
                type="button"
                className="inline-flex h-10 items-center gap-2 rounded-lg border border-border bg-card px-3 text-sm font-medium transition-colors hover:border-primary/25 hover:bg-muted"
              >
                {statsLoading
                  ? <Loader2 className="h-4 w-4 animate-spin text-primary" />
                  : <BarChart3 className="h-4 w-4 text-primary" />}
                {t.memory?.statistics || 'Thống kê'}
              </button>
            </PopoverTrigger>
            <PopoverContent
              align="end"
              sideOffset={8}
              className="w-[min(520px,calc(100vw-24px))] overflow-hidden p-0"
            >
              <div className="flex items-start justify-between gap-3 border-b border-border bg-muted/35 px-4 py-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                      <BarChart3 className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-sm font-semibold">
                        {t.memory?.statsOverview || 'Tổng quan số liệu'}
                      </h3>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {t.memory?.statsDescription || 'Số liệu theo bộ lọc hiện tại'}
                      </p>
                    </div>
                  </div>
                </div>
                <span className="max-w-[180px] truncate rounded-full border border-primary/20 bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                  {t.memory?.statsScope || 'Phạm vi'}: {activeFilterLabel}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2 p-3 sm:grid-cols-3">
                {metricChips.map((item) => {
                  const Icon = item.icon;
                  return (
                    <div
                      key={item.label}
                      className="min-w-0 rounded-lg border border-border bg-background p-3 transition-colors hover:border-primary/20 hover:bg-muted/25"
                    >
                      <div className="mb-3 flex items-center justify-between gap-2">
                        <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${item.background}`}>
                          <Icon className={`h-4 w-4 ${item.tone}`} />
                        </div>
                        <span className={`text-xl font-normal leading-none ${item.tone}`}>
                          {item.value}
                        </span>
                      </div>
                      <p className="truncate text-sm font-normal">{item.label}</p>
                      {'detail' in item && item.detail ? (
                        <p className="mt-1 line-clamp-2 text-xs leading-4 text-muted-foreground">
                          {item.detail}
                        </p>
                      ) : (
                        <div className="mt-1 h-4" aria-hidden="true" />
                      )}
                    </div>
                  );
                })}
              </div>
              {statsError && (
                <div className="mx-3 mb-3 rounded-lg border border-destructive/25 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                  {t.memory?.statsLoadError || 'Could not load memory statistics'}: {statsError}
                </div>
              )}
            </PopoverContent>
          </Popover>

          <Popover>
            <PopoverTrigger asChild>
              <button
                type="button"
                className="inline-flex h-10 items-center gap-2 rounded-lg border border-border bg-card px-3 text-sm font-medium transition-colors hover:bg-muted"
              >
                {statsLoading
                  ? <Loader2 className="h-4 w-4 animate-spin text-primary" />
                  : <Activity className="h-4 w-4 text-primary" />}
                {t.memory?.activity || 'Hoạt động'}
                {factsToday > 0 && (
                  <span className="rounded-full bg-primary/10 px-1.5 py-0.5 text-xs text-primary">
                    {factsToday}
                  </span>
                )}
              </button>
            </PopoverTrigger>
            <PopoverContent
              align="end"
              className="w-[min(430px,calc(100vw-2rem))] p-3"
            >
              <div className="mb-3 flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold">{t.memory?.activity || 'Hoạt động'}</h3>
                  <p className="text-xs text-muted-foreground">
                    {t.memory?.last7Days || 'Last 7 days'}
                  </p>
                </div>
                <Activity className="h-4 w-4 text-primary" />
              </div>

              <div className="grid h-28 grid-cols-7 items-end gap-2">
                {activityByDay.map((item) => (
                  <div key={item.key} className="flex h-full min-w-0 flex-col items-center gap-1">
                    <span className="text-xs font-medium">{item.count}</span>
                    <div className="flex min-h-0 w-full flex-1 items-end rounded bg-muted/50 px-1">
                      <div
                        className="w-full rounded-t bg-primary/65"
                        style={{
                          height: `${item.count > 0
                            ? Math.max((item.count / maxDayActivity) * 100, 12)
                            : 2}%`,
                        }}
                      />
                    </div>
                    <span className="max-w-full truncate text-[11px] text-muted-foreground">
                      {item.label}
                    </span>
                  </div>
                ))}
              </div>

              <div className="mt-3 border-t border-border pt-3">
                <div className="mb-2 flex items-center gap-2 text-sm font-medium">
                  <Clock3 className="h-3.5 w-3.5 text-cyan-500" />
                  {t.memory?.hourlyActivity || 'Theo giờ hôm nay'}
                </div>
                <div className="space-y-2">
                  {activityByHour.map((item) => (
                    <div
                      key={item.label}
                      className="grid grid-cols-[42px_1fr_24px] items-center gap-2 text-xs"
                    >
                      <span className="text-muted-foreground">{item.label}</span>
                      <div className="h-1.5 rounded-full bg-muted">
                        <div
                          className="h-1.5 rounded-full bg-cyan-500/70"
                          style={{
                            width: `${item.count > 0
                              ? Math.max((item.count / maxHourActivity) * 100, 8)
                              : 0}%`,
                          }}
                        />
                      </div>
                      <span className="text-right font-medium">{item.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            </PopoverContent>
          </Popover>
        </div>
      </header>

      <main className="grid min-h-[960px] flex-1 grid-cols-1 gap-2 lg:min-h-0 lg:grid-cols-[minmax(360px,0.85fr)_minmax(0,1.35fr)]">
        <section className="min-h-0 overflow-hidden rounded-lg border border-border bg-card">
          <FactManagementPanel
            key={`facts-${workspaceId}-${memoryVersion}`}
            workspaceId={workspaceId || ''}
            entityId={entityId || ''}
            memoryTypeFilter={memoryFilter}
            onMemoryChanged={handleMemoryChanged}
            onStatsChanged={handleStatsChanged}
          />
        </section>

        <section className="min-h-0 overflow-hidden rounded-lg border border-border bg-card">
          <KnowledgeGraphView
            key={`graph-${workspaceId}-${memoryVersion}-${memoryFilter}`}
            workspaceId={workspaceId || ''}
            entityId={entityId || ''}
            graphType={memoryFilter}
            limit={1000}
          />
        </section>
      </main>
    </div>
  );
}
