export const NOTE_ICONS = ['📘', '📝', '☕', '🧠', '💡', '🔬', '🎯', '🌱', '🎨', '🎵', '📊', '⭐'] as const;
export const NOTE_COVERS = ['#dce9df', '#dbe6f1', '#f0dedc', '#e4dcf0', '#e8eacb', '#cce7e5'] as const;
export type NoteAppearance = { icon?: string; cover?: string };

export function normalizeNoteAppearance(value: unknown): NoteAppearance {
  if (!value || typeof value !== 'object') return {};
  const item = value as NoteAppearance;
  return {
    ...(NOTE_ICONS.some(icon => icon === item.icon) ? { icon: item.icon } : {}),
    ...(NOTE_COVERS.some(cover => cover === item.cover) ? { cover: item.cover } : {}),
  };
}

export function noteAppearanceKey(userId: string, workspaceId: string): string {
  return `thedocai:note-appearance:v1:${encodeURIComponent(userId)}:${encodeURIComponent(workspaceId)}`;
}

export function readNoteAppearances(storage: Pick<Storage, 'getItem'>, key: string): Record<string, NoteAppearance> {
  try {
    const data: unknown = JSON.parse(storage.getItem(key) || '{}');
    if (!data || typeof data !== 'object' || Array.isArray(data)) return {};
    return Object.fromEntries(Object.entries(data).filter(([id]) => /^\d+$/.test(id)).map(([id, appearance]) => [id, normalizeNoteAppearance(appearance)]));
  } catch { return {}; }
}

export function noteDisplay(markdown: string, untitled: string): { title: string; preview: string } {
  const lines = markdown.trim().split(/\r?\n/);
  const heading = /^#\s+(.+)$/.exec(lines[0] || '');
  const plain = (text: string) => text.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[#*_`>]/g, '').trim();
  return { title: plain(heading?.[1] || lines[0] || '') || untitled, preview: plain(lines.slice(1).join(' ')) };
}
