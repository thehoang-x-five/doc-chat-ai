export const generatedFileFormats = ['docx', 'pdf', 'xlsx', 'pptx', 'csv', 'json', 'txt', 'md'] as const;
export type GeneratedFileFormat = typeof generatedFileFormats[number];
export interface GeneratedFile {
  id: string; filename: string; format: GeneratedFileFormat; created_at: string; size_bytes?: number;
  draft: boolean; conversation_id?: string; page_key?: string; source_id?: string;
  source_kind?: 'chat' | 'notebook' | 'internal_research'; source_title?: string;
}

export function fileAnswerAvailable(metadata: Record<string, unknown> | undefined | null): boolean {
  const object = (value: unknown): Record<string, unknown> => value && typeof value === 'object' ? value as Record<string, unknown> : {};
  const meta = metadata || {};
  const quality = object(meta.quality);
  const policy = object(meta.source_policy || quality.source_policy);
  return !(meta.status === 'error' || meta.input_blocked || quality.input_blocked || quality.source_unavailable ||
    object(quality.generation).failed || ['error', 'unavailable'].includes(String(policy.state)));
}
