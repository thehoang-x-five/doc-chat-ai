/**
 * Fact Management Panel - View, add, edit, and delete facts
 */
import { useState, useEffect, useRef } from 'react';
import {
  Clock3,
  Loader2,
  NotebookPen,
  Pin,
  Plus,
  Save,
  Search,
  Star,
  Trash2,
  TrendingUp,
  X,
} from 'lucide-react';
import { useMemori } from '@/hooks/useMemori';
import { useI18n } from '@/lib/i18n';
import { useOutletContext } from 'react-router-dom';
import type { AppOutletContext } from '@/App';
import type { MemoriFact, MemoryType } from '@/types/memori';

interface FactManagementPanelProps {
  workspaceId: string;
  entityId: string;
  onMemoryChanged?: () => void;
  onStatsChanged?: () => void;
  memoryTypeFilter?: MemoryType | 'all';
}

export function FactManagementPanel({
  workspaceId,
  entityId,
  onMemoryChanged,
  onStatsChanged,
  memoryTypeFilter,
}: FactManagementPanelProps) {
  const { t, language } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const {
    facts,
    loading,
    error,
    listFacts,
    recallFacts,
    addFacts,
    updateFactContent,
    updateFactImportance,
    pinFact,
    deleteFact,
  } = useMemori(workspaceId, entityId);
  const [searchQuery, setSearchQuery] = useState('');
  const [newFactContent, setNewFactContent] = useState('');
  const [newFactImportance, setNewFactImportance] = useState(1.0);
  const [newFactType, setNewFactType] = useState<MemoryType>('memory');
  const [isAdding, setIsAdding] = useState(false);
  const [isSearchMode, setIsSearchMode] = useState(false);
  const [deleteConfirmFactId, setDeleteConfirmFactId] = useState<number | null>(null);
  const [editingFact, setEditingFact] = useState<MemoriFact | null>(null);
  const [editContent, setEditContent] = useState('');
  const [isSavingNote, setIsSavingNote] = useState(false);
  const [importanceDrafts, setImportanceDrafts] = useState<Record<number, number>>({});
  const [savingImportanceIds, setSavingImportanceIds] = useState<Set<number>>(new Set());
  const savingImportanceRef = useRef<Set<number>>(new Set());
  const searchRequestIdRef = useRef(0);
  const lockedFactType = memoryTypeFilter && memoryTypeFilter !== 'all'
    ? memoryTypeFilter
    : undefined;
  const activeFactType = lockedFactType ?? newFactType;
  const isStudyMode = activeFactType === 'study';
  const isStudyFilter = memoryTypeFilter === 'study';
  const activeListType = memoryTypeFilter === 'all' ? undefined : activeFactType;
  const panelTone = isStudyMode
    ? {
        shell: 'bg-sky-500/[0.03]',
        soft: 'bg-sky-500/5',
        border: 'border-sky-500/20',
        button: 'bg-sky-600 hover:bg-sky-700 dark:bg-sky-500 dark:hover:bg-sky-600',
        focus: 'focus:border-sky-500/55',
        emptyIcon: 'text-sky-500',
      }
    : {
        shell: 'bg-emerald-500/[0.03]',
        soft: 'bg-emerald-500/5',
        border: 'border-emerald-500/20',
        button: 'bg-emerald-600 hover:bg-emerald-700 dark:bg-emerald-500 dark:hover:bg-emerald-600',
        focus: 'focus:border-emerald-500/55',
        emptyIcon: 'text-emerald-500',
      };

  useEffect(() => {
    setSearchQuery('');
    setNewFactContent('');
    setNewFactImportance(1.0);
    setNewFactType('memory');
    setIsSearchMode(false);
    setDeleteConfirmFactId(null);
    setEditingFact(null);
    setEditContent('');
    setIsSavingNote(false);
    setImportanceDrafts({});
    savingImportanceRef.current.clear();
    setSavingImportanceIds(new Set());
  }, [workspaceId, entityId]);

  useEffect(() => {
    if (!editingFact) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !isSavingNote) {
        setEditingFact(null);
        setEditContent('');
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [editingFact, isSavingNote]);

  useEffect(() => {
    if (!workspaceId || !entityId) return;
    searchRequestIdRef.current += 1;
    setSearchQuery('');
    setIsSearchMode(false);
    void listFacts(100, 0, activeListType);
  }, [activeListType, entityId, listFacts, workspaceId]);

  useEffect(() => {
    if (memoryTypeFilter && memoryTypeFilter !== 'all') {
      setNewFactType(memoryTypeFilter);
    }
  }, [memoryTypeFilter]);

  const handleSearch = async () => {
    if (searchQuery.trim()) {
      const requestId = ++searchRequestIdRef.current;
      setIsSearchMode(true);
      try {
        const results = await recallFacts(searchQuery, 50, activeListType);
        if (requestId !== searchRequestIdRef.current) return;
        pushToast({
          type: 'success',
          title: t.memory?.searchSuccess || "Search completed",
          message: `${t.memory?.found || 'Found'} ${results.length} ${t.memory?.facts || 'facts'}`,
        });
      } catch (err) {
        if (requestId !== searchRequestIdRef.current) return;
        pushToast({
          type: 'error',
          title: t.memory?.searchError || "Search failed",
          message: err instanceof Error ? err.message : String(err),
        });
      }
    } else {
      // If search is cleared, reload all facts
      searchRequestIdRef.current += 1;
      setIsSearchMode(false);
      await listFacts(100, 0, activeListType);
    }
  };

  const handleAddFact = async () => {
    if (!newFactContent.trim()) {
      pushToast({
        type: 'error',
        title: t.memory?.emptyFactError || "Empty fact",
        message: t.memory?.emptyFactDescription || "Please enter fact content",
      });
      return;
    }

    setIsAdding(true);
    try {
      const result = await addFacts([{
        content: newFactContent.trim(),
        importanceScore: newFactImportance,
        memoryType: activeFactType,
        sourceType: activeFactType === 'study' ? 'study_note' : 'manual',
      }]);

      // Check if fact was actually added (result should contain IDs)
      if (result && result.length > 0) {
        pushToast({
          type: 'success',
          title: t.memory?.factAdded || "Fact added successfully",
          message: `${activeFactType === 'study' ? (t.memory?.studyNote || 'Study notebook') : (t.memory?.longTermMemory || 'Long-term memory')} · ${t.memory?.importance || 'Importance'}: ${newFactImportance.toFixed(1)}`,
        });

        setNewFactContent('');
        setNewFactImportance(1.0);

        // Show the newly added fact immediately instead of keeping a stale search result.
        setSearchQuery('');
        setIsSearchMode(false);
        await listFacts(100, 0, activeListType);
        onMemoryChanged?.();
      } else {
        // No IDs returned - might be duplicate or error
        pushToast({
          type: 'error',
          title: t.memory?.duplicateFact || "Duplicate fact",
          message: t.memory?.duplicateFactDescription || "This fact may already exist or couldn't be added",
        });
      }
    } catch (err) {
      console.error('Failed to add fact:', err);
      pushToast({
        type: 'error',
        title: t.memory?.addFactError || "Failed to add fact",
        message: err instanceof Error ? err.message : String(err),
      });
    } finally {
      setIsAdding(false);
    }
  };

  const getFactTypeLabel = (memoryType?: string, sourceType?: string) => {
    if (memoryType === 'study') return t.memory?.studyNote || 'Sổ tay học tập';
    if (sourceType === 'conversation') return t.memory?.fromConversation || 'Từ hội thoại';
    return t.memory?.longTermMemory || 'Bộ nhớ dài hạn';
  };

  const getFactTypeClass = (memoryType?: string, sourceType?: string) => {
    if (memoryType === 'study') return 'border-sky-500/25 bg-sky-500/10 text-sky-600 dark:text-sky-300';
    if (sourceType === 'conversation') return 'border-violet-500/25 bg-violet-500/10 text-violet-600 dark:text-violet-300';
    return 'border-emerald-500/25 bg-emerald-500/10 text-emerald-600 dark:text-emerald-300';
  };

  const formatFactDateTime = (createdAt?: string) => {
    if (!createdAt) return null;
    const date = new Date(createdAt);
    if (Number.isNaN(date.getTime())) return null;
    return new Intl.DateTimeFormat(language === 'vi' ? 'vi-VN' : 'en-US', {
      day: '2-digit',
      month: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    }).format(date);
  };

  const handleDeleteFact = async (factId: number) => {
    try {
      const success = await deleteFact(factId);
      if (success) {
        if (isSearchMode && searchQuery) {
          await recallFacts(searchQuery, 50, activeListType).catch(() => []);
        } else {
          await listFacts(100, 0, activeListType);
        }
        onMemoryChanged?.();
        pushToast({
          type: 'success',
          title: t.memory?.factDeleted || 'Fact deleted',
          message: t.memory?.factDeletedDescription || 'The fact was removed from memory',
        });
      }
    } catch (err) {
      pushToast({
        type: 'error',
        title: t.memory?.deleteFactError || 'Failed to delete fact',
        message: err instanceof Error ? err.message : String(err),
      });
    }
    setDeleteConfirmFactId(null);
  };

  const openStudyNote = (fact: MemoriFact) => {
    setEditingFact(fact);
    setEditContent(fact.content);
  };

  const closeStudyNote = () => {
    if (isSavingNote) return;
    setEditingFact(null);
    setEditContent('');
  };

  const handleSaveStudyNote = async () => {
    if (!editingFact || !editContent.trim() || isSavingNote) return;
    const content = editContent.trim();
    if (content === editingFact.content) {
      closeStudyNote();
      return;
    }

    setIsSavingNote(true);
    try {
      await updateFactContent(editingFact.id, content);
      setEditingFact(prev => prev ? { ...prev, content } : prev);
      onMemoryChanged?.();
      pushToast({
        type: 'success',
        title: t.memory?.studyNoteSaved || 'Study note saved',
        message: t.memory?.studyNoteSavedDescription || 'The content and search index have been updated.',
      });
      setEditingFact(null);
      setEditContent('');
    } catch (err) {
      pushToast({
        type: 'error',
        title: t.memory?.studyNoteSaveError || 'Could not save study note',
        message: err instanceof Error ? err.message : String(err),
      });
    } finally {
      setIsSavingNote(false);
    }
  };

  const getDisplayImportance = (factId: number, currentScore?: number) => (
    importanceDrafts[factId] ?? currentScore ?? 1.0
  );

  const clearImportanceDraft = (factId: number) => {
    setImportanceDrafts(prev => {
      const next = { ...prev };
      delete next[factId];
      return next;
    });
  };

  const commitImportance = async (factId: number, currentScore?: number) => {
    const nextScore = getDisplayImportance(factId, currentScore);
    const savedScore = currentScore ?? 1.0;
    if (Math.abs(nextScore - savedScore) < 0.001) {
      clearImportanceDraft(factId);
      return;
    }

    if (savingImportanceRef.current.has(factId)) return;
    savingImportanceRef.current.add(factId);
    setSavingImportanceIds(prev => new Set(prev).add(factId));

    try {
      const success = await updateFactImportance(factId, nextScore);
      if (success) {
        onStatsChanged?.();
        pushToast({
          type: 'success',
          title: t.memory?.updated || 'Updated',
          message: `${t.memory?.importance || 'Importance'}: ${nextScore.toFixed(1)}`,
        });
      }
    } catch (err) {
      pushToast({
        type: 'error',
        title: t.memory?.updateImportanceError || 'Could not update importance',
        message: err instanceof Error ? err.message : String(err),
      });
    } finally {
      clearImportanceDraft(factId);
      savingImportanceRef.current.delete(factId);
      setSavingImportanceIds(prev => {
        const next = new Set(prev);
        next.delete(factId);
        return next;
      });
    }
  };

  return (
    <div className={`flex h-full flex-col bg-card transition-colors ${panelTone.shell}`}>
      {/* Search */}
      <div className={`border-b border-border p-3 ${panelTone.soft}`}>
        <div className="flex gap-2">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder={isStudyFilter
                ? (t.memory?.studySearchPlaceholder || 'Tìm trong sổ tay học tập...')
                : (t.memory?.searchPlaceholder || 'Search facts by semantic similarity...')}
              className={`w-full rounded-lg border border-border bg-background py-2 pl-9 pr-3 text-sm outline-none ${panelTone.focus}`}
            />
          </div>
          <button
            onClick={handleSearch}
            disabled={loading || (!searchQuery.trim() && !isSearchMode)}
            className={`rounded-lg px-3 py-2 text-sm text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${panelTone.button}`}
          >
            {t.memory?.search || 'Search'}
          </button>
        </div>
      </div>

      {/* Add New Fact */}
      <div className={`border-b p-3 ${panelTone.border} ${panelTone.soft}`}>
        <div className="mb-2">
          <h3 className="text-sm font-semibold">
            {isStudyMode
              ? (t.memory?.addStudyNote || t.notes?.newNote || 'Thêm ghi chú học tập')
              : (t.memory?.addNewFact || 'Add New Fact')}
          </h3>
          <p className="mt-0.5 text-xs text-muted-foreground">
            {isStudyMode
              ? (t.memory?.studyModeDescription || 'Lưu kiến thức, insight và ý cần ôn tập. Chat có thể gợi nhớ khi cần.')
              : (t.memory?.memoryModeDescription || 'Lưu thông tin dài hạn để trợ lý hiểu bạn qua các phiên chat.')}
          </p>
        </div>
        <div className="space-y-2">
          <div className="grid grid-cols-2 gap-2">
            {([
              {
                value: 'memory' as MemoryType,
                title: t.memory?.longTermMemory || 'Bộ nhớ dài hạn',
              },
              {
                value: 'study' as MemoryType,
                title: t.memory?.studyNote || 'Sổ tay học tập',
              },
            ]).map((option) => {
              const disabledByFilter = Boolean(lockedFactType && lockedFactType !== option.value);
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setNewFactType(option.value)}
                  disabled={isAdding || disabledByFilter}
                  className={`rounded-lg border px-2.5 py-2.5 text-left transition ${
                    activeFactType === option.value
                      ? option.value === 'study'
                        ? 'border-sky-500/45 bg-sky-500/10 text-foreground shadow-sm ring-1 ring-sky-500/15'
                        : 'border-emerald-500/45 bg-emerald-500/10 text-foreground shadow-sm ring-1 ring-emerald-500/15'
                      : 'border-border bg-background hover:bg-muted/60'
                  } disabled:cursor-not-allowed disabled:bg-muted/30 disabled:text-muted-foreground disabled:opacity-40`}
                >
                  <div className="text-sm font-normal">{option.title}</div>
                </button>
              );
            })}
          </div>
          <textarea
            value={newFactContent}
            onChange={(e) => setNewFactContent(e.target.value)}
            placeholder={activeFactType === 'study'
              ? (t.memory?.studyNotePlaceholder || 'Nhập ghi chú học tập cần lưu...')
              : (t.memory?.factPlaceholder || 'Enter a new fact to remember...')}
            rows={3}
            disabled={isAdding}
            className={`w-full resize-none rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none disabled:cursor-wait disabled:opacity-60 ${panelTone.focus}`}
          />
          <div className="flex items-center gap-3">
            <div className="flex-1">
              <label className="block text-xs text-muted-foreground mb-1">
                {t.memory?.importance || 'Importance'} (0-10)
              </label>
              <input
                type="range"
                min="0"
                max="10"
                step="0.5"
                value={newFactImportance}
                onChange={(e) => setNewFactImportance(parseFloat(e.target.value))}
                disabled={isAdding}
                className="w-full disabled:opacity-60 disabled:cursor-wait"
              />
              <div className="text-xs text-muted-foreground mt-1">
                {newFactImportance.toFixed(1)}
              </div>
            </div>
            <button
              onClick={handleAddFact}
              disabled={isAdding || !newFactContent.trim()}
              aria-busy={isAdding}
              className={`flex min-w-[118px] items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${panelTone.button}`}
            >
              {isAdding ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Plus className="w-4 h-4" />
              )}
              {isAdding ? (t.memory?.addingFact || 'Adding...') : (t.memory?.addFact || 'Add Fact')}
            </button>
          </div>
        </div>
      </div>

      {/* Facts List */}
      <div className="flex-1 overflow-y-auto">
        {loading && facts.length === 0 && (
          <div className="flex items-center justify-center h-32">
            <div className="text-sm text-muted-foreground">{t.memory?.loading || 'Loading...'}</div>
          </div>
        )}

        {error && (
          <div className="p-3 bg-destructive/10 text-destructive text-sm rounded-lg m-3">
            {error}
          </div>
        )}

        {!loading && facts.length === 0 && (
          <div className="flex flex-col items-center justify-center h-32 text-muted-foreground">
            <TrendingUp className={`mb-2 h-8 w-8 ${panelTone.emptyIcon}`} />
            <p className="text-sm">
              {isStudyFilter
                ? (t.notes?.empty || t.memory?.noStudyNotes || 'Chưa có ghi chú học tập nào.')
                : (t.memory?.noFacts || 'No facts found')}
            </p>
          </div>
        )}

        {facts.length > 0 && (
          <div className="p-3 space-y-2">
            {facts.map((fact) => {
              const displayImportance = getDisplayImportance(fact.id, fact.importanceScore);
              const isPinned = fact.isPinned ?? false;
              const isSavingImportance = savingImportanceIds.has(fact.id);
              const createdAtLabel = formatFactDateTime(fact.createdAt);
              return (
                <div
                  key={fact.id}
                  className={`p-3 border rounded-lg transition-all ${isPinned
                    ? 'border-blue-300 bg-blue-50/75 shadow-sm ring-1 ring-blue-200/70 dark:border-blue-700/65 dark:bg-blue-950/20 dark:ring-blue-950/60'
                    : fact.memoryType === 'study'
                      ? 'border-sky-500/15 bg-sky-500/[0.04] hover:border-sky-500/30 hover:bg-sky-500/[0.07]'
                      : 'border-border hover:bg-muted/30'
                    }`}
                >
                  <div className="flex items-start gap-2">
                    <div className="flex-1 space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`rounded-full border px-2 py-0.5 text-xs font-medium ${getFactTypeClass(fact.memoryType, fact.sourceType)}`}>
                          {getFactTypeLabel(fact.memoryType, fact.sourceType)}
                        </span>
                        {createdAtLabel && (
                          <span className="inline-flex items-center gap-1 rounded-full border border-border bg-background/70 px-2 py-0.5 text-xs text-muted-foreground">
                            <Clock3 className="h-3 w-3" />
                            {createdAtLabel}
                          </span>
                        )}
                      </div>
                      {/* Fact Content */}
                      <p className="text-sm leading-relaxed">{fact.content}</p>

                      {/* Importance Score Display & Control */}
                      <div className="flex items-center gap-3">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <Star className="w-3 h-3 text-yellow-600" />
                            <span className="text-xs font-medium text-muted-foreground">
                              {t.memory?.importance || 'Importance'}: {displayImportance.toFixed(1)}/10
                            </span>
                          </div>
                          <input
                            type="range"
                            min="0"
                            max="10"
                            step="0.5"
                            value={displayImportance}
                            disabled={isPinned || isSavingImportance}
                            onChange={(e) => {
                              const nextScore = parseFloat(e.target.value);
                              setImportanceDrafts(prev => ({ ...prev, [fact.id]: nextScore }));
                            }}
                            onPointerUp={() => commitImportance(fact.id, fact.importanceScore)}
                            onBlur={() => commitImportance(fact.id, fact.importanceScore)}
                            onKeyUp={(e) => {
                              if (['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End', 'PageUp', 'PageDown'].includes(e.key)) {
                                commitImportance(fact.id, fact.importanceScore);
                              }
                            }}
                            className="w-full h-2 bg-muted rounded-lg appearance-none cursor-pointer accent-primary disabled:opacity-60 disabled:cursor-wait"
                            style={{
                              background: `linear-gradient(to right, hsl(var(--primary)) 0%, hsl(var(--primary)) ${(displayImportance / 10) * 100}%, hsl(var(--muted)) ${(displayImportance / 10) * 100}%, hsl(var(--muted)) 100%)`
                            }}
                          />
                        </div>

                        {/* Pin Button */}
                        <button
                          onClick={async () => {
                            try {
                              const success = await pinFact(fact.id, !isPinned);
                              if (!success) return;
                              onStatsChanged?.();
                              pushToast({
                                type: 'success',
                                title: isPinned ? (t.memory?.unpinned || 'Unpinned') : (t.memory?.pinned || 'Pinned'),
                                message: isPinned ? (t.memory?.factImportanceReset || 'Fact importance reset') : (t.memory?.factAlwaysIncluded || 'Fact always included'),
                              });
                            } catch (err) {
                              pushToast({
                                type: 'error',
                                title: t.memory?.pinFactError || 'Could not update pin',
                                message: err instanceof Error ? err.message : String(err),
                              });
                            }
                          }}
                          disabled={loading || isSavingImportance}
                          className={`p-2 rounded transition-colors ${isPinned
                            ? 'bg-blue-600 text-white shadow-sm ring-1 ring-blue-300/70 hover:bg-blue-700 dark:bg-blue-800/85 dark:ring-blue-950/60 dark:hover:bg-blue-800'
                            : 'bg-muted hover:bg-muted/80 text-muted-foreground'
                            } disabled:cursor-wait disabled:opacity-50`}
                          title={isPinned ? (t.memory?.unpinned || 'Unpin') : (t.memory?.pinned || 'Pin (always include)')}
                        >
                          <Pin className="w-4 h-4" />
                        </button>
                      </div>

                      {/* Search Scores */}
                      {isSearchMode && (fact.similarity > 0 || fact.lexicalScore > 0) && (
                        <div className="flex gap-2 text-xs text-muted-foreground">
                          {fact.similarity > 0 && (
                            <span>{t.memory?.similarity || 'Similarity'}: {(fact.similarity * 100).toFixed(0)}%</span>
                          )}
                          {fact.lexicalScore > 0 && (
                            <span>{t.memory?.lexical || 'Lexical'}: {(fact.lexicalScore * 100).toFixed(0)}%</span>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="flex shrink-0 items-center gap-1">
                      {fact.memoryType === 'study' && (
                        <button
                          type="button"
                          onClick={() => openStudyNote(fact)}
                          disabled={loading || isSavingImportance}
                          className="rounded-md p-1.5 text-sky-600 transition-colors hover:bg-sky-500/10 hover:text-sky-700 disabled:cursor-not-allowed disabled:opacity-40 dark:text-sky-300 dark:hover:text-sky-200"
                          title={t.memory?.openStudyNote || 'Open notebook'}
                          aria-label={t.memory?.openStudyNote || 'Open notebook'}
                        >
                          <NotebookPen className="h-4 w-4" />
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => setDeleteConfirmFactId(fact.id)}
                        disabled={loading || isSavingImportance}
                        className="rounded-md p-1.5 text-destructive transition-colors hover:bg-destructive/10 disabled:cursor-not-allowed disabled:opacity-40"
                        title={t.memory?.deleteFact || 'Delete'}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {editingFact && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 px-4 py-6 backdrop-blur-[2px]"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeStudyNote();
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="study-note-editor-title"
            className="flex max-h-[86vh] w-full max-w-3xl flex-col overflow-hidden rounded-xl border border-border bg-card shadow-2xl"
          >
            <header className="flex items-start justify-between gap-4 border-b border-border bg-sky-500/[0.05] px-5 py-4">
              <div className="flex min-w-0 items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-sky-500/12 text-sky-600 dark:text-sky-300">
                  <NotebookPen className="h-5 w-5" />
                </span>
                <div className="min-w-0">
                  <h2 id="study-note-editor-title" className="text-base font-semibold text-foreground">
                    {t.memory?.editStudyNote || 'Edit study note'}
                  </h2>
                  <p className="mt-0.5 text-sm text-muted-foreground">
                    {t.memory?.editStudyNoteDescription || 'Add, remove, or reorganize the note content.'}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={closeStudyNote}
                disabled={isSavingNote}
                className="rounded-md p-2 text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-50"
                aria-label={t.common?.close || 'Close'}
              >
                <X className="h-4 w-4" />
              </button>
            </header>

            <div className="flex min-h-0 flex-1 flex-col p-5">
              <textarea
                autoFocus
                value={editContent}
                onChange={(event) => setEditContent(event.target.value)}
                placeholder={t.memory?.editStudyNotePlaceholder || 'Enter study note content...'}
                disabled={isSavingNote}
                className="min-h-[320px] flex-1 resize-none rounded-lg border border-border bg-background px-4 py-3 text-sm leading-6 text-foreground outline-none transition focus:border-sky-500/60 focus:ring-2 focus:ring-sky-500/10 disabled:cursor-wait disabled:opacity-60"
              />
              <div className="mt-2 text-right text-xs text-muted-foreground">
                {editContent.length.toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')}{' '}
                {t.memory?.characterCount || 'characters'}
              </div>
            </div>

            <footer className="flex items-center justify-end gap-2 border-t border-border bg-muted/20 px-5 py-3">
              <button
                type="button"
                onClick={closeStudyNote}
                disabled={isSavingNote}
                className="rounded-lg border border-border bg-background px-4 py-2 text-sm font-medium transition hover:bg-muted disabled:opacity-50"
              >
                {t.common?.cancel || 'Cancel'}
              </button>
              <button
                type="button"
                onClick={handleSaveStudyNote}
                disabled={isSavingNote || !editContent.trim() || editContent.trim() === editingFact.content}
                className="inline-flex min-w-[130px] items-center justify-center gap-2 rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-sky-700 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-sky-500 dark:hover:bg-sky-600"
              >
                {isSavingNote ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                {t.memory?.saveStudyNote || 'Save note'}
              </button>
            </footer>
          </section>
        </div>
      )}

      {deleteConfirmFactId !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className="w-full max-w-sm rounded-xl border border-border bg-card p-4 shadow-xl">
            <h3 className="text-base font-semibold">{t.memory?.confirmDeleteFact || 'Delete fact?'}</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              {t.memory?.confirmDeleteFactDescription || 'This fact will be removed from memory. This action cannot be undone.'}
            </p>
            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={() => setDeleteConfirmFactId(null)}
                className="px-3 py-2 rounded-lg text-sm font-medium border border-border bg-background hover:bg-muted transition"
              >
                {t.common?.cancel || 'Cancel'}
              </button>
              <button
                onClick={() => handleDeleteFact(deleteConfirmFactId)}
                disabled={loading}
                className="px-3 py-2 rounded-lg text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 disabled:opacity-60 disabled:cursor-wait transition"
              >
                {t.memory?.confirmDeleteFactAction || t.memory?.deleteFact || 'Delete fact'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
