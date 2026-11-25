export type NoteEditOperation = 'insert' | 'replace' | 'delete' | 'comment';
export interface NoteThread {
  id: string; title: string; is_default: boolean; revision: number; created_at: string; updated_at: string;
}
export interface NoteProposal {
  id: string; thread_id?: string; message_id?: string; operation?: NoteEditOperation;
  base_hash?: string; start?: number; end?: number; original?: string; replacement?: string;
  status: 'pending' | 'accepted' | 'rejected' | 'unavailable'; result_hash?: string | null;
  created_at?: string; resolved_at?: string | null; anchor_version?: 'page-codepoint:v1';
}

// Python offsets count Unicode codepoints, not JavaScript's UTF-16 code units.
export function exactNoteAnchor(markdown: string, selection: string, operation: NoteEditOperation) {
  if (operation === 'insert') {
    const end = Array.from(markdown).length;
    return { start: end, end };
  }
  if (!selection || !markdown.includes(selection)) throw new Error('NOTE_SELECTION_MISSING');
  const at = markdown.indexOf(selection);
  if (markdown.indexOf(selection, at + 1) !== -1) throw new Error('NOTE_SELECTION_AMBIGUOUS');
  const start = Array.from(markdown.slice(0, at)).length;
  return { start, end: start + Array.from(selection).length };
}

export function previewNoteProposal(markdown: string, proposal: NoteProposal) {
  if (proposal.anchor_version !== 'page-codepoint:v1' || proposal.start === undefined || proposal.end === undefined
    || !Number.isInteger(proposal.start) || !Number.isInteger(proposal.end) || proposal.start < 0 || proposal.end < proposal.start
    || proposal.original === undefined || proposal.replacement === undefined) throw new Error('NOTE_EDIT_ANCHOR');
  const chars = Array.from(markdown);
  if (proposal.end > chars.length || chars.slice(proposal.start, proposal.end).join('') !== proposal.original) throw new Error('NOTE_EDIT_ANCHOR_CHANGED');
  if (proposal.operation === 'comment') return markdown;
  if (!['insert', 'replace', 'delete'].includes(proposal.operation || '')) throw new Error('NOTE_EDIT_OPERATION');
  if ((proposal.operation === 'insert') !== (proposal.start === proposal.end)) throw new Error('NOTE_EDIT_ANCHOR');
  const result = chars.slice(0, proposal.start).join('') + (proposal.operation === 'delete' ? '' : proposal.replacement) + chars.slice(proposal.end).join('');
  if (!result.trim() || Array.from(result).length > 60000) throw new Error('NOTE_EDIT_SIZE');
  return result;
}
