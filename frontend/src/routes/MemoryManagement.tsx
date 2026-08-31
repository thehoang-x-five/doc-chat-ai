/**
 * Memory Management Page - unified memory and knowledge graph workspace.
 */
import { useEffect, useState } from 'react';
import {
  BookOpen,
  Brain,
  Filter,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useAuthStore } from '@/lib/authStore';
import { apiClient } from '@/lib/api';
import { FactManagementPanel } from '@/components/memori/FactManagementPanel';
import { KnowledgeGraphView } from '@/components/memori/KnowledgeGraphView';
import { useMemori } from '@/hooks/useMemori';
import type { MemoryType } from '@/types/memori';

type MemoryFilter = MemoryType | 'all';

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

export default function MemoryManagement() {
  const { t } = useI18n();
  const { user } = useAuthStore();
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [memoryVersion, setMemoryVersion] = useState(0);
  const [memoryFilter, setMemoryFilter] = useState<MemoryFilter>(() => {
    const saved = sessionStorage.getItem('memory-management-filter');
    return saved === 'memory' || saved === 'study' ? saved : 'all';
  });

  useEffect(() => {
    sessionStorage.setItem('memory-management-filter', memoryFilter);
  }, [memoryFilter]);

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
    loadStats,
  } = useMemori(workspaceId || undefined, entityId || undefined);

  useEffect(() => {
    if (!workspaceId || !entityId) return;

    void loadStats();
  }, [entityId, loadStats, memoryVersion, workspaceId]);

  const memoryFacts = stats?.memoryFacts || 0;
  const studyFacts = stats?.studyFacts || 0;

  const filters: Array<{
    value: MemoryFilter;
    label: string;
    icon: typeof Filter;
  }> = [
    { value: 'all', label: t.memory?.all || 'Tất cả', icon: Filter },
    { value: 'memory', label: t.memory?.longTermMemory || 'Bộ nhớ dài hạn', icon: Brain },
    { value: 'study', label: t.memory?.studyNote || 'Sổ tay học tập', icon: BookOpen },
  ];
  const handleMemoryChanged = () => {
    setMemoryVersion((version) => version + 1);
  };

  const handleStatsChanged = () => {
    void loadStats();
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

        </div>
      </header>

      <main className="grid min-h-[960px] flex-1 grid-cols-1 gap-2 lg:min-h-0 lg:grid-cols-[minmax(360px,0.85fr)_minmax(0,1.35fr)]">
        <section className="flex min-h-0 flex-col overflow-hidden rounded-lg border border-border bg-card">
          <div className="min-h-0 flex-1">
            <FactManagementPanel
              key={`facts-${workspaceId}-${memoryVersion}`}
              workspaceId={workspaceId || ''}
              entityId={entityId || ''}
              memoryTypeFilter={memoryFilter}
              memoryFacts={memoryFacts}
              studyFacts={studyFacts}
              onMemoryChanged={handleMemoryChanged}
              onStatsChanged={handleStatsChanged}
            />
          </div>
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
