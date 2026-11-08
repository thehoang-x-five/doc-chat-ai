export type SourceSelection = { kind: 'all' } | { kind: 'selected'; ids: string[] };

export function toggleSource(selection: SourceSelection, id: string, readyIds: string[]): SourceSelection {
  const next = new Set(selection.kind === 'all' ? readyIds : selection.ids);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  return { kind: 'selected', ids: [...next] };
}

export function sourceIds(selection: SourceSelection): string[] | undefined {
  return selection.kind === 'all' ? undefined : [...selection.ids];
}

export function sameWorkspace(documentWorkspace: string, activeWorkspace: string | null): boolean {
  return Boolean(activeWorkspace && documentWorkspace === activeWorkspace);
}

export const workspaceNavigation = [
  { path: '/chat', key: 'chat', vi: 'Hội thoại', en: 'Conversations', icon: 'chat' },
  { path: '/knowledge', key: 'sources', vi: 'Kho học liệu', en: 'Study materials', icon: 'sources' },
  { path: '/notebook', key: 'notebook', vi: 'Sổ tay', en: 'Notebook', icon: 'notebook' },
  { path: '/learning', key: 'learning', vi: 'Học tập', en: 'Learning', icon: 'learning' },
] as const;

export function studyChatUrl(search = ''): string {
  const params = new URLSearchParams(search);
  params.delete('section');
  params.set('study', '1');
  return `/chat?${params}`;
}

export function memorySettingsUrl(studyNotes: boolean): string {
  return studyNotes ? '/notebook' : '/chat?memory=1';
}
