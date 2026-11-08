import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient, type Document } from '@/lib/api';
import { QUERY_KEYS, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import { useAuth } from '@/lib/auth';
import type { ParsedCitation } from '@/utils/citationParser';
import type { SourceSelection } from '@/lib/workspaceModel';
import { sourceBusy } from '@/lib/sourceLibrary';

export type ReaderTarget = { documentId?: string; title: string; citation?: ParsedCitation; workspaceId: string };
export const readerKey = (target: ReaderTarget) => target.documentId || `citation:${target.title}:${target.citation?.index || ''}`;

interface WorkspaceContextValue {
  workspaceId: string | null;
  documents: Document[];
  documentsLoading: boolean;
  documentsError: boolean;
  refreshDocuments: () => void;
  selection: SourceSelection;
  setSelection: (selection: SourceSelection) => void;
  reader: ReaderTarget | null;
  readers: ReaderTarget[];
  selectReader: (key: string) => void;
  closeReaderTab: (key: string) => void;
  openDocument: (document: Document) => void;
  openCitation: (citation: ParsedCitation) => void;
  closeReader: () => void;
  activeConversationId: string | null;
  setActiveConversationId: (id: string | null) => void;
}

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [workspaceId, setWorkspaceId] = useState<string | null>(() => localStorage.getItem('currentWorkspaceId'));
  const [selectionState, setSelectionState] = useState<{ workspaceId: string | null; value: SourceSelection }>({ workspaceId, value: { kind: 'all' } });
  const [readerState, setReaderState] = useState<{ workspaceId: string | null; items: ReaderTarget[]; active: string | null }>({ workspaceId: null, items: [], active: null });
  const [activeConversation, setActiveConversation] = useState<{ workspaceId: string | null; id: string | null }>({ workspaceId: null, id: null });
  const workspaces = useQuery({ queryKey: QUERY_KEYS.workspaces(), queryFn: () => apiClient.getWorkspaces(), enabled: Boolean(user) });
  const validWorkspaceId = workspaces.data?.some(item => item.id === workspaceId) ? workspaceId : null;
  useEffect(() => {
    if (!workspaces.isSuccess || workspaces.data.some(item => item.id === workspaceId)) return;
    const next = workspaces.data[0]?.id || null;
    if (next) localStorage.setItem('currentWorkspaceId', next);
    else localStorage.removeItem('currentWorkspaceId');
    setWorkspaceId(next);
    window.dispatchEvent(new CustomEvent('workspace-changed', { detail: { workspaceId: next } }));
  }, [workspaceId, workspaces.data, workspaces.isSuccess]);
  const documents = useQuery({
    queryKey: QUERY_KEYS.documents(validWorkspaceId || '', false),
    queryFn: () => apiClient.getDocuments(validWorkspaceId!, { includeArchived: false }),
    enabled: Boolean(validWorkspaceId),
    refetchInterval: query => query.state.data?.some(sourceBusy) ? 2000 : false,
  });
  const { refetch, data, isLoading, isError } = documents;

  useEffect(() => {
    const changed = () => {
      setWorkspaceId(localStorage.getItem('currentWorkspaceId'));
      setReaderState({ workspaceId: null, items: [], active: null });
    };
    window.addEventListener('workspace-changed', changed);
    window.addEventListener('storage', changed);
    return () => {
      window.removeEventListener('workspace-changed', changed);
      window.removeEventListener('storage', changed);
    };
  }, []);

  useEffect(() => {
    const changed = (event: Event) => {
      const detail = (event as CustomEvent<{ workspaceId?: string; domains?: string[] }>).detail;
      if (detail?.workspaceId && detail.workspaceId !== validWorkspaceId) return;
      if (!detail?.domains || detail.domains.includes('documents') || detail.domains.includes('categories')) void refetch();
    };
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
    return () => window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
  }, [refetch, validWorkspaceId]);

  const setSelection = useCallback((value: SourceSelection) => setSelectionState({ workspaceId: validWorkspaceId, value }), [validWorkspaceId]);
  const openReader = useCallback((target: ReaderTarget) => {
    const key = readerKey(target);
    setReaderState(previous => {
      const items = previous.workspaceId === target.workspaceId ? previous.items : [];
      const existing = items.find(item => readerKey(item) === key);
      return { workspaceId: target.workspaceId, active: key, items: existing
        ? items.map(item => readerKey(item) === key ? { ...item, ...target, citation: target.citation || item.citation } : item)
        : [...items, target] };
    });
  }, []);
  const openDocument = useCallback((document: Document) => {
    if (document.workspaceId !== validWorkspaceId) return;
    openReader({ documentId: document.id, title: document.name, workspaceId: document.workspaceId });
  }, [validWorkspaceId, openReader]);
  const openCitation = useCallback((citation: ParsedCitation) => {
    if (!validWorkspaceId) return;
    openReader({ documentId: citation.citationData?.document_id, title: citation.documentTitle, citation, workspaceId: validWorkspaceId });
  }, [validWorkspaceId, openReader]);
  const closeReader = useCallback(() => setReaderState({ workspaceId: null, items: [], active: null }), []);
  const selectReader = useCallback((key: string) => setReaderState(previous => previous.workspaceId === validWorkspaceId && previous.items.some(item => readerKey(item) === key) ? { ...previous, active: key } : previous), [validWorkspaceId]);
  const closeReaderTab = useCallback((key: string) => setReaderState(previous => {
    if (previous.workspaceId !== validWorkspaceId) return previous;
    const index = previous.items.findIndex(item => readerKey(item) === key);
    const items = previous.items.filter(item => readerKey(item) !== key);
    return { ...previous, items, active: previous.active !== key ? previous.active : items[Math.min(index, items.length - 1)] ? readerKey(items[Math.min(index, items.length - 1)]) : null };
  }), [validWorkspaceId]);
  const readers = useMemo(() => readerState.workspaceId === validWorkspaceId ? readerState.items.map(item => {
    const document = data?.find(doc => doc.id === item.documentId);
    return document && document.name !== item.title ? { ...item, title: document.name } : item;
  }) : [], [readerState, validWorkspaceId, data]);
  const reader = readers.find(item => readerKey(item) === readerState.active) || null;
  const setActiveConversationId = useCallback((id: string | null) => setActiveConversation({ workspaceId: validWorkspaceId, id }), [validWorkspaceId]);
  const selection = useMemo<SourceSelection>(() => selectionState.workspaceId === validWorkspaceId ? selectionState.value : { kind: 'all' }, [selectionState, validWorkspaceId]);
  const value = useMemo(() => ({
    workspaceId: validWorkspaceId, documents: data || [], documentsLoading: isLoading,
    documentsError: isError, refreshDocuments: () => { void refetch(); },
    selection, setSelection, reader, readers, selectReader, closeReaderTab, openDocument, openCitation, closeReader,
    activeConversationId: activeConversation.workspaceId === validWorkspaceId ? activeConversation.id : null, setActiveConversationId,
  }), [validWorkspaceId, data, isLoading, isError, refetch, selection, setSelection, reader, readers, selectReader, closeReaderTab, openDocument, openCitation, closeReader, activeConversation, setActiveConversationId]);
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace() {
  const context = useContext(WorkspaceContext);
  if (!context) throw new Error('WorkspaceProvider is required');
  return context;
}

export function useOptionalWorkspace() {
  return useContext(WorkspaceContext);
}
