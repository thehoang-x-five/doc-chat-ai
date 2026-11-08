/**
 * Fact Management Panel - View, add, edit, and delete facts
 */
import { useState, useEffect, useRef } from 'react';
import {
  Clock3,
  Loader2,
  ListChecks,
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
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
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
  memoryTypeFilter: MemoryType;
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
    deleteFacts,
  } = useMemori(workspaceId, entityId);
  const [searchQuery, setSearchQuery] = useState('');
  const [newFactContent, setNewFactContent] = useState('');
  const [newFactImportance, setNewFactImportance] = useState(1.0);
  const [isAdding, setIsAdding] = useState(false);
  const [isSearchMode, setIsSearchMode] = useState(false);
  const [deleteConfirmFactId, setDeleteConfirmFactId] = useState<number | null>(null);
  const [factSelectionMode, setFactSelectionMode] = useState(false);
  const [selectedFactIds, setSelectedFactIds] = useState<Set<number>>(new Set());
  const [bulkFactDeleteOpen, setBulkFactDeleteOpen] = useState(false);
  const [editingFact, setEditingFact] = useState<MemoriFact | null>(null);
  const [editContent, setEditContent] = useState('');
  const [isSavingNote, setIsSavingNote] = useState(false);
  const noteEditorRef = useRef<HTMLTextAreaElement>(null);
  const noteTriggerRef = useRef<HTMLButtonElement | null>(null);
  const [importanceDrafts, setImportanceDrafts] = useState<Record<number, number>>({});
  const [savingImportanceIds, setSavingImportanceIds] = useState<Set<number>>(new Set());
  const savingImportanceRef = useRef<Set<number>>(new Set());
  const activeFactType = memoryTypeFilter;
  const isStudyMode = activeFactType === 'study';
  const isStudyFilter = memoryTypeFilter === 'study';
  const activeListType = activeFactType;
  const panelTone = {
    shell: '',
    soft: 'bg-transparent',
    border: 'border-primary/15',
    button: 'bg-primary hover:bg-primary/90',
    focus: 'focus:border-primary/55 focus:ring-2 focus:ring-primary/10',
    emptyIcon: 'text-primary',
  };

  useEffect(() => {
    setSearchQuery('');
    setNewFactContent('');
    setNewFactImportance(1.0);
    setIsSearchMode(false);
    setDeleteConfirmFactId(null);
    setFactSelectionMode(false);
    setSelectedFactIds(new Set());
    setBulkFactDeleteOpen(false);
    setEditingFact(null);
    setEditContent('');
    setIsSavingNote(false);
    setImportanceDrafts({});
    savingImportanceRef.current.clear();
    setSavingImportanceIds(new Set());
  }, [workspaceId, entityId]);

  useEffect(() => {
    setFactSelectionMode(false);
    setSelectedFactIds(new Set());
    setBulkFactDeleteOpen(false);
  }, [activeListType]);

  useEffect(() => {
    const visibleIds = new Set(facts.map((fact) => fact.id));
    setSelectedFactIds((current) => {
      const next = new Set(Array.from(current).filter((id) => visibleIds.has(id)));
      return next.size === current.size ? current : next;
    });
  }, [facts]);

  useEffect(() => {
    if (!workspaceId || !entityId) return;
    setSearchQuery('');
    setIsSearchMode(false);
  }, [activeListType, entityId, workspaceId]);

  useEffect(() => {
    if (!workspaceId || !entityId) return;

    const query = searchQuery.trim();
    const timeoutId = window.setTimeout(() => {
      if (query) {
        setIsSearchMode(true);
        void recallFacts(query, 50, activeListType).catch(() => undefined);
      } else {
        setIsSearchMode(false);
        void listFacts(100, 0, activeListType);
      }
    }, query ? 300 : 0);

    return () => window.clearTimeout(timeoutId);
  }, [activeListType, entityId, listFacts, recallFacts, searchQuery, workspaceId]);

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

  const toggleFactSelection = (factId: number) => {
    setSelectedFactIds((current) => {
      const next = new Set(current);
      if (next.has(factId)) next.delete(factId);
      else next.add(factId);
      return next;
    });
  };

  const toggleAllFacts = () => {
    setSelectedFactIds((current) => (
      current.size === facts.length ? new Set() : new Set(facts.map((fact) => fact.id))
    ));
  };

  const handleBulkDeleteFacts = async () => {
    const ids = Array.from(selectedFactIds);
    if (ids.length === 0 || loading) return;
    try {
      const success = await deleteFacts(ids);
      if (!success) return;
      if (isSearchMode && searchQuery) {
        await recallFacts(searchQuery, 50, activeListType).catch(() => []);
      } else {
        await listFacts(100, 0, activeListType);
      }
      onMemoryChanged?.();
      onStatsChanged?.();
      setSelectedFactIds(new Set());
      setFactSelectionMode(false);
      setBulkFactDeleteOpen(false);
      pushToast({ type: 'success', message: t.memory?.bulkDeleteSuccess || 'Selected facts deleted.' });
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : (t.memory?.bulkDeleteFailed || 'Could not delete selected facts.'),
      });
    }
  };

  const openStudyNote = (fact: MemoriFact, trigger: HTMLButtonElement) => {
    noteTriggerRef.current = trigger;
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
        message: t.memory?.studyNoteSavedDescription || 'The content is saved. The search index is being updated.',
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
      {/* Add New Fact */}
      <div className={`border-b p-3 ${panelTone.border} ${panelTone.soft}`}>
        <div className="mb-2 flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <h3 className="text-sm font-semibold">
              {isStudyMode
                ? (t.memory?.addStudyNote || t.notes?.newNote || 'Thêm ghi chú học tập')
                : (t.memory?.addNewFact || 'Add New Fact')}
            </h3>
            <p className="mt-0.5 text-xs text-muted-foreground">
              {isStudyMode
                ? (t.memory?.studyModeDescription || 'Lưu kiến thức, insight và ý cần ôn tập.')
                : (t.memory?.memoryModeDescription || 'Giúp trợ lý hiểu bạn qua các phiên chat.')}
            </p>
          </div>
          <label className="relative block w-full shrink-0 sm:w-[46%] sm:min-w-[150px] sm:max-w-[210px]">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
            <input
              type="search"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder={isStudyFilter
                ? (t.memory?.studySearchPlaceholder || 'Tìm trong sổ tay...')
                : (t.memory?.searchPlaceholder || 'Tìm sự kiện...')}
              className={`h-8 w-full rounded-lg border border-border bg-background py-1.5 pl-8 pr-2.5 text-sm outline-none transition ${panelTone.focus}`}
            />
          </label>
        </div>
        <div className="space-y-2">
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

      <div className="flex min-h-10 items-center justify-between gap-2 border-b border-border px-3 py-1.5">
        {factSelectionMode ? (
          <>
            <span className="min-w-0 flex-1 truncate text-xs font-semibold">
              {selectedFactIds.size} {t.common?.selectedItems || 'items selected'}
            </span>
            <button
              type="button"
              onClick={toggleAllFacts}
              disabled={facts.length === 0 || loading}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border px-2 text-xs font-medium text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
              title={selectedFactIds.size === facts.length ? t.common?.deselectAll : t.common?.selectAll}
            >
              <ListChecks className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">
                {selectedFactIds.size === facts.length ? t.common?.deselectAll : t.common?.selectAll}
              </span>
            </button>
            <button
              type="button"
              onClick={() => setBulkFactDeleteOpen(true)}
              disabled={selectedFactIds.size === 0 || loading}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-destructive/30 px-2 text-xs font-semibold text-destructive transition hover:bg-destructive/10 disabled:opacity-40"
              title={t.common?.deleteSelected || 'Delete selected'}
            >
              {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
              <span className="hidden sm:inline">{t.common?.deleteSelected || 'Delete selected'}</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setFactSelectionMode(false);
                setSelectedFactIds(new Set());
              }}
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground"
              title={t.common?.cancelSelection || 'Cancel selection'}
              aria-label={t.common?.cancelSelection || 'Cancel selection'}
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </>
        ) : (
          <>
            <span className="text-xs text-muted-foreground">{facts.length} {t.memory?.facts || 'facts'}</span>
            <button
              type="button"
              onClick={() => setFactSelectionMode(true)}
              disabled={facts.length === 0 || loading}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border px-2 text-xs font-medium text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
            >
              <ListChecks className="h-3.5 w-3.5" />
              {t.common?.selectItems || 'Select multiple'}
            </button>
          </>
        )}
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
          <div className="space-y-2 px-2 py-2">
            {facts.map((fact) => {
              const displayImportance = getDisplayImportance(fact.id, fact.importanceScore);
              const localizedContent = (
                language === 'vi' ? fact.contentVi : fact.contentEn
              ) || fact.content;
              const isPinned = fact.isPinned ?? false;
              const isSavingImportance = savingImportanceIds.has(fact.id);
              const createdAtLabel = formatFactDateTime(fact.createdAt);
              return (
                <div
                  key={fact.id}
                  className={`rounded-lg border px-3 py-2.5 transition-all ${isPinned
                    ? 'border-blue-300 bg-blue-50/75 shadow-sm ring-1 ring-blue-200/70 dark:border-blue-700/65 dark:bg-blue-950/20 dark:ring-blue-950/60'
                    : 'border-border bg-background/40 hover:border-primary/20 hover:bg-primary/[0.03]'
                    } ${selectedFactIds.has(fact.id) ? 'ring-1 ring-primary/60' : ''}`}
                >
                  <div className="space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      {factSelectionMode && (
                        <input
                          type="checkbox"
                          checked={selectedFactIds.has(fact.id)}
                          onChange={() => toggleFactSelection(fact.id)}
                          className="mt-0.5 h-4 w-4 shrink-0 accent-primary"
                          aria-label={`${t.common?.selected || 'Selected'}: ${localizedContent}`}
                        />
                      )}
                      <div className="flex min-w-0 flex-wrap items-center gap-2">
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
                      {!factSelectionMode && <div className="flex shrink-0 items-center gap-1">
                        {fact.memoryType === 'study' && (
                          <button
                            type="button"
                            onClick={(event) => openStudyNote(fact, event.currentTarget)}
                            disabled={loading || isSavingImportance}
                            className="rounded-md p-1.5 text-primary transition-colors hover:bg-primary/10 disabled:cursor-not-allowed disabled:opacity-40"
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
                      </div>}
                    </div>

                    {/* Fact Content */}
                    <p className="text-sm leading-relaxed">{localizedContent}</p>

                    {/* Importance Score Display & Control */}
                    <div className="flex items-center gap-3">
                      <div className="flex-1">
                        <div className="mb-1 flex items-center gap-2">
                          <Star className="h-3 w-3 text-yellow-600" />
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
                          disabled={factSelectionMode || isPinned || isSavingImportance}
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
                          className="h-2 w-full cursor-pointer appearance-none rounded-lg bg-muted accent-primary disabled:cursor-wait disabled:opacity-60"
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
                        disabled={factSelectionMode || loading || isSavingImportance}
                        className={`rounded p-2 transition-colors ${isPinned
                          ? 'bg-blue-600 text-white shadow-sm ring-1 ring-blue-300/70 hover:bg-blue-700 dark:bg-blue-800/85 dark:ring-blue-950/60 dark:hover:bg-blue-800'
                          : 'bg-muted text-muted-foreground hover:bg-muted/80'
                          } disabled:cursor-wait disabled:opacity-50`}
                        title={isPinned ? (t.memory?.unpinned || 'Unpin') : (t.memory?.pinned || 'Pin (always include)')}
                      >
                        <Pin className="h-4 w-4" />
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
                </div>
              );
            })}
          </div>
        )}
      </div>

      {editingFact && (
        <Dialog open onOpenChange={(open) => { if (!open) closeStudyNote(); }}>
          <DialogContent
            onOpenAutoFocus={(event) => {
              event.preventDefault();
              noteEditorRef.current?.focus();
            }}
            onCloseAutoFocus={(event) => {
              event.preventDefault();
              noteTriggerRef.current?.focus();
            }}
            onEscapeKeyDown={(event) => { if (isSavingNote) event.preventDefault(); }}
            onPointerDownOutside={(event) => { if (isSavingNote) event.preventDefault(); }}
            className="flex max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-3xl flex-col gap-0 overflow-hidden rounded-lg border-border bg-card p-0 shadow-2xl [&>button:last-child]:hidden"
          >
            <header className="flex shrink-0 items-start justify-between gap-4 border-b border-border bg-primary/[0.04] px-5 py-3">
              <div className="flex min-w-0 items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <NotebookPen className="h-5 w-5" />
                </span>
                <div className="min-w-0">
                  <DialogTitle className="text-base font-semibold leading-6 tracking-normal text-foreground">
                    {t.memory?.editStudyNote || 'Edit study note'}
                  </DialogTitle>
                  <DialogDescription className="mt-0.5 text-sm text-muted-foreground">
                    {t.memory?.editStudyNoteDescription || 'Add, remove, or reorganize the note content.'}
                  </DialogDescription>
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

            <div className="flex h-[min(60dvh,520px)] min-h-0 flex-col p-4">
              <textarea
                ref={noteEditorRef}
                value={editContent}
                onChange={(event) => setEditContent(event.target.value)}
                placeholder={t.memory?.editStudyNotePlaceholder || 'Enter study note content...'}
                disabled={isSavingNote}
                className="min-h-0 flex-1 resize-none overflow-y-auto rounded-lg border border-border bg-background px-4 py-3 text-sm leading-6 text-foreground outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/10 disabled:cursor-wait disabled:opacity-60"
              />
              <div className="mt-2 shrink-0 text-right text-xs text-muted-foreground">
                {editContent.length.toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')}{' '}
                {t.memory?.characterCount || 'characters'}
              </div>
            </div>

            <footer className="flex shrink-0 items-center justify-end gap-2 border-t border-border bg-muted/20 px-5 py-3">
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
                className="inline-flex min-w-[130px] items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isSavingNote ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                {t.memory?.saveStudyNote || 'Save note'}
              </button>
            </footer>
          </DialogContent>
        </Dialog>
      )}

      <AlertDialog open={bulkFactDeleteOpen} onOpenChange={setBulkFactDeleteOpen}>
        <AlertDialogContent className="max-w-sm">
          <AlertDialogHeader>
            <AlertDialogTitle>{t.common?.bulkDeleteTitle || 'Delete selected items?'}</AlertDialogTitle>
            <AlertDialogDescription>
              {t.memory?.bulkDeleteDescription || 'The selected facts and unsupported graph relationships will be deleted.'}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={loading}>{t.common?.cancel || 'Cancel'}</AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault();
                void handleBulkDeleteFacts();
              }}
              disabled={selectedFactIds.size === 0 || loading}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {loading ? (t.common?.deleting || 'Deleting...') : `${t.common?.delete || 'Delete'} ${selectedFactIds.size}`}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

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
