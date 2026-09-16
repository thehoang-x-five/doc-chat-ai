/**
 * Custom hook for Memori (Memory Management) operations
 */
import { useState, useCallback, useEffect, useRef } from 'react';
import { apiClient } from '@/lib/api';
import { QUERY_KEYS, queryClient } from '@/lib/queryClient';
import type { MemoriFact, MemoriTriple, MemoriStats, MemoryType, MemorySourceType } from '@/types/memori';

export function useMemori(workspaceId?: string, entityId?: string) {
  const [facts, setFacts] = useState<MemoriFact[]>([]);
  const [triples, setTriples] = useState<MemoriTriple[]>([]);
  const [stats, setStats] = useState<MemoriStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statsLoading, setStatsLoading] = useState(false);
  const [statsError, setStatsError] = useState<string | null>(null);
  const factsRequestIdRef = useRef(0);
  const graphRequestIdRef = useRef(0);
  const statsRequestIdRef = useRef(0);
  const factsScopeRef = useRef('');
  const graphScopeRef = useRef('');
  const statsScopeRef = useRef('');

  useEffect(() => {
    factsRequestIdRef.current += 1;
    graphRequestIdRef.current += 1;
    statsRequestIdRef.current += 1;
    setFacts([]);
    setTriples([]);
    setStats(null);
    setError(null);
    setStatsError(null);
    setStatsLoading(false);
    factsScopeRef.current = '';
    graphScopeRef.current = '';
    statsScopeRef.current = '';
  }, [workspaceId, entityId]);

  // Load memory statistics
  const loadStats = useCallback(async (
    memoryType?: MemoryType,
    timezoneOffsetMinutes: number = new Date().getTimezoneOffset(),
  ) => {
    if (!workspaceId || !entityId) {
      return;
    }

    const requestId = ++statsRequestIdRef.current;
    const scopeKey = `${memoryType ?? 'all'}:${timezoneOffsetMinutes}`;
    const cacheKey = QUERY_KEYS.memoryStats(
      workspaceId,
      entityId,
      memoryType ?? 'all',
      timezoneOffsetMinutes,
    );
    const cachedStats = queryClient.getQueryData<MemoriStats>(cacheKey);
    setStatsLoading(!cachedStats);
    setStatsError(null);
    if (statsScopeRef.current !== scopeKey) {
      setStats(cachedStats ?? null);
      statsScopeRef.current = scopeKey;
    }

    try {
      const memoryStats = await apiClient.getMemoryStats({
        entityId,
        workspaceId,
        memoryType,
        timezoneOffsetMinutes,
      });

      if (requestId === statsRequestIdRef.current) {
        setStats(memoryStats);
        queryClient.setQueryData(cacheKey, memoryStats);
      }
    } catch (err) {
      console.error('Failed to load memory stats:', err);
      if (requestId === statsRequestIdRef.current) {
        setStatsError(err instanceof Error ? err.message : 'Failed to load memory statistics');
      }
    } finally {
      if (requestId === statsRequestIdRef.current) {
        setStatsLoading(false);
      }
    }
  }, [workspaceId, entityId]);

  // List all facts (no search)
  const listFacts = useCallback(async (limit: number = 100, offset: number = 0, memoryType?: MemoryType) => {
    if (!workspaceId || !entityId) {
      setError('Workspace ID and Entity ID are required');
      return [];
    }

    const requestId = ++factsRequestIdRef.current;
    const scopeKey = `list:${memoryType ?? 'all'}:${offset}:${limit}`;
    const cacheKey = QUERY_KEYS.memoryFacts(workspaceId, entityId, memoryType ?? 'all');
    const cachedFacts = offset === 0
      ? queryClient.getQueryData<MemoriFact[]>(cacheKey)
      : undefined;
    if (factsScopeRef.current !== scopeKey) {
      setFacts(cachedFacts ?? []);
      factsScopeRef.current = scopeKey;
    }
    setLoading(!cachedFacts);
    setError(null);

    try {
      const allFacts = await apiClient.listFacts({
        entityId,
        workspaceId,
        limit,
        offset,
        memoryType,
      });

      if (requestId !== factsRequestIdRef.current) return [];
      setFacts(allFacts);
      if (offset === 0) queryClient.setQueryData(cacheKey, allFacts);
      return allFacts;
    } catch (err) {
      if (requestId !== factsRequestIdRef.current) return [];
      const message = err instanceof Error ? err.message : 'Failed to list facts';
      setError(message);
      return [];
    } finally {
      if (requestId === factsRequestIdRef.current) {
        setLoading(false);
      }
    }
  }, [workspaceId, entityId]);

  // Recall facts for a query
  const recallFacts = useCallback(async (query: string, limit: number = 5, memoryType?: MemoryType) => {
    if (!workspaceId) {
      setError('Workspace ID is required');
      return [];
    }

    const requestId = ++factsRequestIdRef.current;
    const scopeKey = `recall:${memoryType ?? 'all'}:${query.trim().toLowerCase()}:${limit}`;
    if (factsScopeRef.current !== scopeKey) {
      setFacts([]);
      factsScopeRef.current = scopeKey;
    }
    setLoading(true);
    setError(null);

    try {
      const response = await apiClient.recallFacts({
        query,
        workspaceId,
        entityId,
        limit,
        memoryType,
      });

      if (requestId !== factsRequestIdRef.current) return [];
      setFacts(response.facts);
      return response.facts;
    } catch (err) {
      if (requestId !== factsRequestIdRef.current) return [];
      const message = err instanceof Error ? err.message : 'Failed to recall facts';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    } finally {
      if (requestId === factsRequestIdRef.current) {
        setLoading(false);
      }
    }
  }, [workspaceId, entityId]);

  // Add new facts
  const addFacts = useCallback(async (newFacts: Array<{ content: string; importanceScore?: number; memoryType?: MemoryType; sourceType?: MemorySourceType }>) => {
    if (!workspaceId || !entityId) {
      setError('Workspace ID and Entity ID are required');
      return [];
    }

    setError(null);

    try {
      const factIds = await apiClient.addFacts({
        entityId,
        workspaceId,
        facts: newFacts,
      });

      const createdAt = new Date().toISOString();
      const optimisticFacts: MemoriFact[] = factIds.map((id, index) => ({
        id,
        content: newFacts[index]?.content ?? '',
        importanceScore: newFacts[index]?.importanceScore ?? 1,
        isPinned: false,
        createdAt,
        memoryType: newFacts[index]?.memoryType ?? 'memory',
        sourceType: newFacts[index]?.sourceType ?? 'manual',
        similarity: 0,
        lexicalScore: 0,
        rankScore: 0,
      }));
      setFacts((current) => [
        ...optimisticFacts,
        ...current.filter((item) => !factIds.includes(item.id)),
      ]);
      queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId] });
      queryClient.invalidateQueries({ queryKey: ['memory', 'graph', workspaceId, entityId] });
      queryClient.invalidateQueries({ queryKey: ['memory', 'stats', workspaceId, entityId] });

      // The API persists immediately and queues embedding/graph enrichment.
      // Refreshing stats must not block the add-note interaction.
      void loadStats();

      return factIds;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to add facts';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    }
  }, [workspaceId, entityId, loadStats]);

  // Load knowledge graph
  const loadKnowledgeGraph = useCallback(async (limit: number = 100, memoryType?: MemoryType) => {
    if (!workspaceId || !entityId) {
      setError('Workspace ID and Entity ID are required');
      return;
    }

    const requestId = ++graphRequestIdRef.current;
    const scopeKey = `${memoryType ?? 'all'}:${limit}`;
    const cacheKey = QUERY_KEYS.memoryGraph(workspaceId, entityId, memoryType ?? 'all');
    const cachedTriples = queryClient.getQueryData<MemoriTriple[]>(cacheKey);
    if (graphScopeRef.current !== scopeKey) {
      setTriples(cachedTriples ?? []);
      graphScopeRef.current = scopeKey;
    }
    setLoading(!cachedTriples);
    setError(null);

    try {
      const graphTriples = await apiClient.getKnowledgeGraph({
        entityId,
        workspaceId,
        limit,
        memoryType,
      });

      if (requestId === graphRequestIdRef.current) {
        setTriples(graphTriples);
        queryClient.setQueryData(cacheKey, graphTriples);
      }
    } catch (err) {
      if (requestId !== graphRequestIdRef.current) return;
      const message = err instanceof Error ? err.message : 'Failed to load knowledge graph';
      setError(message);
    } finally {
      if (requestId === graphRequestIdRef.current) {
        setLoading(false);
      }
    }
  }, [workspaceId, entityId]);

  // Update fact importance (NEW - Memory Intelligence)
  const updateFactImportance = useCallback(async (factId: number, importanceScore: number) => {
    if (!workspaceId) {
      setError('Workspace ID is required');
      return false;
    }

    setLoading(true);
    setError(null);

    try {
      await apiClient.updateFactImportance(factId, importanceScore, workspaceId);

      // Update local state
      setFacts(prev => prev.map(f =>
        f.id === factId ? { ...f, importanceScore } : f
      ));
      queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId] });

      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to update importance';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, entityId]);

  const updateFactContent = useCallback(async (factId: number, content: string) => {
    if (!workspaceId) {
      throw new Error('Workspace ID is required');
    }

    setError(null);
    try {
      const result = await apiClient.updateFactContent(factId, content, workspaceId);
      setFacts(prev => prev.map(f =>
        f.id === factId ? { ...f, content: result.content } : f
      ));
      queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId] });
      return result;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to update study note';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    }
  }, [workspaceId, entityId]);

  // Delete fact
  const deleteFact = useCallback(async (factId: number) => {
    if (!workspaceId) {
      setError('Workspace ID is required');
      return false;
    }

    setLoading(true);
    setError(null);

    try {
      await apiClient.deleteFact(factId, workspaceId);
      setFacts(prev => prev.filter(f => f.id !== factId));
      queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId] });
      queryClient.invalidateQueries({ queryKey: ['memory', 'graph', workspaceId, entityId] });
      await loadStats();
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to delete fact';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, entityId, loadStats]);

  const deleteFacts = useCallback(async (factIds: number[]) => {
    if (!workspaceId) {
      setError('Workspace ID is required');
      return false;
    }

    const uniqueIds = Array.from(new Set(factIds));
    if (uniqueIds.length === 0) return false;
    setLoading(true);
    setError(null);
    try {
      await apiClient.deleteFacts(uniqueIds, workspaceId);
      const deletedSet = new Set(uniqueIds);
      setFacts(prev => prev.filter(fact => !deletedSet.has(fact.id)));
      queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId] });
      queryClient.invalidateQueries({ queryKey: ['memory', 'graph', workspaceId, entityId] });
      await loadStats();
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to delete facts';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, entityId, loadStats]);

  // Pin/unpin fact (NEW - Memory Intelligence)
  const pinFact = useCallback(async (factId: number, pinned: boolean) => {
    if (!workspaceId) {
      setError('Workspace ID is required');
      return false;
    }

    setLoading(true);
    setError(null);

    try {
      const result = await apiClient.pinFact(factId, pinned, workspaceId);

      setFacts(prev => prev.map(f =>
        f.id === factId
          ? {
              ...f,
              importanceScore: result.importanceScore,
              isPinned: result.pinned,
            }
          : f
      ));
      queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId] });

      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to pin fact';
      setError(message);
      throw err instanceof Error ? err : new Error(message);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, entityId]);

  return {
    facts,
    triples,
    stats,
    statsLoading,
    statsError,
    loading,
    error,
    listFacts,
    recallFacts,
    addFacts,
    updateFactContent,
    updateFactImportance,  // NEW
    pinFact,               // NEW
    deleteFact,
    deleteFacts,
    loadKnowledgeGraph,
    loadStats,
  };
}
