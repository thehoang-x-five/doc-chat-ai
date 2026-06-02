/**
 * Memory Management Page - Full page for managing memories
 */
import { useState, useEffect } from 'react';
import { List, Network } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useAuthStore } from '@/lib/authStore';
import { apiClient } from '@/lib/api';
import { FactManagementPanel } from '@/components/memori/FactManagementPanel';
import { KnowledgeGraphView } from '@/components/memori/KnowledgeGraphView';
import { MemoryStatsWidget } from '@/components/memori/MemoryStatsWidget';
import { useMemori } from '@/hooks/useMemori';

type Tab = 'stats' | 'graph';
const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

const toLocalDateKey = (date: Date) => {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

export default function MemoryManagement() {
  const { t } = useI18n();
  const { user } = useAuthStore();
  const [activeTab, setActiveTab] = useState<Tab>('stats');
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [memoryVersion, setMemoryVersion] = useState(0);

  // Get user's workspace on mount
  useEffect(() => {
    apiClient.getWorkspaces().then((ws) => {
      if (ws.length > 0) {
        const savedId = localStorage.getItem('currentWorkspaceId');
        const selectedWorkspace = ws.find((workspace) => workspace.id === savedId) || ws[0];
        setWorkspaceId(selectedWorkspace.id);
        localStorage.setItem('currentWorkspaceId', selectedWorkspace.id);
      }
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

  // Use user.id as entityId (same as Chat.tsx)
  const entityId = user?.id || '';
  const {
    facts,
    triples,
    stats,
    loading,
    listFacts,
    loadKnowledgeGraph,
    loadStats,
  } = useMemori(workspaceId || undefined, entityId || undefined);
  const factsTotal = stats?.totalFacts || 0;
  const triplesTotal = stats?.totalTriples || 0;
  const avgImportance = stats?.avgImportance || 0;

  useEffect(() => {
    if (!workspaceId || !entityId) return;

    void listFacts(1000);
    void loadKnowledgeGraph(1000);
    void loadStats();
  }, [activeTab, entityId, listFacts, loadKnowledgeGraph, loadStats, memoryVersion, workspaceId]);

  const importanceBucketCounts = {
    critical: facts.filter((fact) => (fact.importanceScore || 1) >= 8).length,
    high: facts.filter((fact) => (fact.importanceScore || 1) >= 5 && (fact.importanceScore || 1) < 8).length,
    medium: facts.filter((fact) => (fact.importanceScore || 1) >= 3 && (fact.importanceScore || 1) < 5).length,
    low: facts.filter((fact) => (fact.importanceScore || 1) < 3).length,
  };

  const importanceDistribution = [
    { label: t.memory?.critical || 'Critical (8-10)', count: importanceBucketCounts.critical, color: 'bg-red-500' },
    { label: t.memory?.high || 'High (5-7)', count: importanceBucketCounts.high, color: 'bg-orange-500' },
    { label: t.memory?.medium || 'Medium (3-4)', count: importanceBucketCounts.medium, color: 'bg-yellow-500' },
    { label: t.memory?.low || 'Low (0-2)', count: importanceBucketCounts.low, color: 'bg-green-500' },
  ];
  const maxImportanceCount = Math.max(...importanceDistribution.map((item) => item.count), 1);
  const storagePercent = Math.min((factsTotal / 1000) * 100, 100);
  const qualityPercent = Math.min((avgImportance / 10) * 100, 100);
  const graphCoveragePercent = factsTotal > 0 ? Math.min((triplesTotal / factsTotal) * 100, 100) : 0;
  const todayKey = toLocalDateKey(new Date());
  const factsToday = facts.filter((fact) => fact.createdAt && toLocalDateKey(new Date(fact.createdAt)) === todayKey).length;

  const dayFormatter = new Intl.DateTimeFormat(undefined, { weekday: 'short' });
  const factsGrowthData = Array.from({ length: 7 }, (_, index) => {
    const date = new Date();
    date.setHours(0, 0, 0, 0);
    date.setDate(date.getDate() - (6 - index));
    const key = toLocalDateKey(date);

    return {
      key,
      label: dayFormatter.format(date),
      count: facts.filter((fact) => fact.createdAt && toLocalDateKey(new Date(fact.createdAt)) === key).length,
    };
  });
  const maxFactsPerDay = Math.max(...factsGrowthData.map((item) => item.count), 1);

  const relationDistribution = Array.from(
    triples.reduce((acc, triple) => {
      const predicate = triple.predicate || 'unknown';
      acc.set(predicate, (acc.get(predicate) || 0) + 1);
      return acc;
    }, new Map<string, number>())
  )
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([predicate, count]) => ({ predicate, count }));
  const maxRelationCount = Math.max(...relationDistribution.map((item) => item.count), 1);

  const tabs = [
    { id: 'stats' as Tab, label: t.memory?.factsList || 'Facts', icon: List },
    { id: 'graph' as Tab, label: t.memory?.knowledgeGraph || 'Knowledge Graph', icon: Network },
  ];

  const handleMemoryChanged = () => {
    setMemoryVersion((version) => version + 1);
    void loadStats();
  };

  return (
    <div className="space-y-2">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">{t.memory?.management || 'Memory Management'}</h1>
          <p className="text-xs text-muted-foreground">{t.memory?.subtitle || 'Manage semantic memories'}</p>
        </div>

        {/* Tabs */}
        <div className="rounded-xl border border-border bg-card/50 p-1 inline-flex gap-1">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-3 py-1.5 text-sm rounded-lg transition ${activeTab === tab.id
                  ? 'bg-primary/10 text-primary font-medium'
                  : 'hover:bg-muted'
                  }`}
              >
                <Icon className="w-4 h-4" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Content */}
      <div>
        {activeTab === 'graph' && (
          <div className="rounded-xl border border-border bg-card overflow-hidden" style={{ height: 'calc(100vh - 140px)' }}>
            <KnowledgeGraphView key={`graph-${memoryVersion}`} workspaceId={workspaceId || ''} entityId={entityId || ''} />
          </div>
        )}

        {activeTab === 'stats' && (
          <div style={{ height: 'calc(100vh - 140px)', overflowY: 'hidden' }}>
            <div className="grid h-full grid-cols-1 gap-2 xl:grid-cols-[minmax(0,1fr)_420px]">
              <div className="flex min-h-0 flex-col overflow-y-auto pr-1">
            {/* Summary */}
            <div className="mb-2 shrink-0">
              <MemoryStatsWidget
                stats={stats}
                loading={loading}
                factsToday={factsToday}
                graphCoveragePercent={graphCoveragePercent}
                storagePercent={storagePercent}
                qualityPercent={qualityPercent}
              />
            </div>

            {/* Bottom Row - charts */}
            <div className="grid min-h-[360px] flex-1 grid-cols-1 gap-2 md:grid-cols-3">
              {/* Facts Growth Chart */}
              <div className="rounded-lg border border-border bg-background p-2.5 flex flex-col">
                <h3 className="text-sm font-semibold mb-2">{t.memory?.factsGrowth || 'Facts Growth'}</h3>
                <div className="flex-1 flex items-end justify-between gap-1">
                  {factsGrowthData.map((item) => (
                    <div key={item.key} className="flex-1 flex flex-col items-center gap-1">
                      <span className="text-[10px] font-medium">{item.count}</span>
                      <div
                        className={`w-full rounded-t relative ${item.count > 0 ? 'bg-primary/10' : 'bg-muted'}`}
                        style={{ height: item.count > 0 ? `${Math.max((item.count / maxFactsPerDay) * 100, 14)}%` : '2px' }}
                      >
                        {item.count > 0 && <div className="absolute inset-0 bg-primary/60 rounded-t"></div>}
                      </div>
                      <span className="text-[10px] text-muted-foreground">
                        {item.label}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Relations Distribution */}
              <div className="rounded-lg border border-border bg-background p-2.5 flex flex-col">
                <h3 className="text-sm font-semibold mb-2">{t.memory?.relationsDistribution || 'Relations Distribution'}</h3>
                <div className="flex-1 flex flex-col justify-center space-y-2">
                  {relationDistribution.length === 0 ? (
                    <div className="text-center text-xs text-muted-foreground">
                      {t.memory?.noRelationships || 'No relationships found'}
                    </div>
                  ) : relationDistribution.map((item) => (
                    <div key={item.predicate}>
                      <div className="mb-1 flex justify-between gap-2 text-xs">
                        <span className="truncate capitalize text-muted-foreground">{item.predicate.replace(/_/g, ' ')}</span>
                        <span className="font-medium">{item.count}</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-muted">
                        <div
                          className="h-1.5 rounded-full bg-primary"
                          style={{ width: `${(item.count / maxRelationCount) * 100}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Importance Distribution */}
              <div className="rounded-lg border border-border bg-background p-2.5 flex flex-col">
                <h3 className="text-sm font-semibold mb-2">{t.memory?.importanceDistribution || 'Importance Distribution'}</h3>
                <div className="flex-1 flex flex-col justify-center space-y-1.5">
                  {importanceDistribution.map((item, idx) => (
                    <div key={idx}>
                      <div className="flex justify-between text-xs mb-0.5">
                        <span className="text-muted-foreground">{item.label}</span>
                        <span className="font-medium">{item.count}</span>
                      </div>
                      <div className="w-full bg-muted rounded-full h-1.5">
                        <div
                          className={`${item.color} h-1.5 rounded-full transition-all`}
                          style={{ width: `${(item.count / maxImportanceCount) * 100}%` }}
                        ></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
              </div>

              <div className="min-h-0 overflow-hidden rounded-lg border border-border bg-background">
                <FactManagementPanel
                  key={`facts-${workspaceId}-${memoryVersion}`}
                  workspaceId={workspaceId || ''}
                  entityId={entityId || ''}
                  onMemoryChanged={handleMemoryChanged}
                  showStats={false}
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
