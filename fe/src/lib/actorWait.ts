export interface ActorWait {
  version: 'actor-wait:v1';
  id: string;
  revision: number;
  status: 'pending' | 'queued' | 'running' | 'answered' | 'cancelled' | 'failed' | 'expired' | 'superseded';
  run_id: string;
  actor_id: string;
  actor_run_id: string;
  question_message_id: string;
  reply_message_id?: string | null;
  result_message_id?: string | null;
  expires_at: string;
  automatic_retry: false;
  kind?: 'clarification' | 'approval' | 'recovery';
  recovery?: { version: 'actor-recovery:v1'; automatic_replay: false;
    unknown_actions: { actor_id: string; tool: string; risk: string; outcome: 'unknown'; automatic_retry: false }[] };
  decision?: 'approve' | 'reject' | null;
  proposed_action?: {
    version: 'actor-action-approval:v1';
    tool: 'create_study_artifact:v1' | 'create_text_file:v1' | 'create_document_file:v1';
    payload_hash: string;
    model: string | null;
    arguments: { artifact_type?: string; title?: string; instruction?: string; count?: number; filename?: string; content?: string };
    sources: { id: string; title: string; version_id: string | null }[];
  };
}

const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
export function parseActorWait(value: unknown): ActorWait | null {
  if (!value || typeof value !== 'object') return null;
  const row = value as Record<string, unknown>;
  if (row.kind != null && !['clarification', 'approval', 'recovery'].includes(String(row.kind))) return null;
  if (row.kind === 'recovery') {
    const recovery = row.recovery as ActorWait['recovery'];
    if (!recovery || recovery.version !== 'actor-recovery:v1' || recovery.automatic_replay !== false ||
      !Array.isArray(recovery.unknown_actions) || recovery.unknown_actions.length > 64 ||
      !recovery.unknown_actions.every(action => action && uuid.test(action.actor_id) &&
        typeof action.tool === 'string' && action.tool.length <= 100 && ['write', 'external', 'expensive'].includes(action.risk) &&
        action.outcome === 'unknown' && action.automatic_retry === false)) return null;
  }
  if (row.kind === 'approval') {
    const action = row.proposed_action as ActorWait['proposed_action'];
    if (!action || action.version !== 'actor-action-approval:v1' || !['create_study_artifact:v1', 'create_text_file:v1', 'create_document_file:v1'].includes(action.tool) ||
      typeof action.payload_hash !== 'string' || !/^[a-f0-9]{64}$/.test(action.payload_hash) ||
      (action.model !== null && typeof action.model !== 'string') || !action.arguments ||
      (action.tool === 'create_study_artifact:v1' ? (
        typeof action.arguments.artifact_type !== 'string' || typeof action.arguments.title !== 'string' ||
        (action.arguments.instruction != null && typeof action.arguments.instruction !== 'string') ||
        (action.arguments.count != null && (!Number.isInteger(action.arguments.count) || action.arguments.count < 1 || action.arguments.count > 40))
      ) : (typeof action.arguments.filename !== 'string' || action.arguments.filename.length < 4 || action.arguments.filename.length > 100 ||
        /[\\/]/.test(action.arguments.filename) || [...action.arguments.filename].some(character => character.charCodeAt(0) < 32) ||
        typeof action.arguments.content !== 'string' || action.arguments.content.length < 1 ||
        new TextEncoder().encode(action.arguments.content).length > 65536)) ||
      !Array.isArray(action.sources) || (action.tool === 'create_study_artifact:v1' && action.sources.length < 1) || action.sources.length > 50 ||
      !action.sources.every(source => source && typeof source.id === 'string' && uuid.test(source.id) &&
        typeof source.title === 'string' && (source.version_id === null || typeof source.version_id === 'string' && uuid.test(source.version_id))) ||
      (row.decision != null && !['approve', 'reject'].includes(String(row.decision)))) return null;
  }
  if (row.version !== 'actor-wait:v1' || row.automatic_retry !== false ||
    !Number.isInteger(row.revision) || Number(row.revision) < 1 || Number(row.revision) > 3 ||
    !['pending', 'queued', 'running', 'answered', 'cancelled', 'failed', 'expired', 'superseded'].includes(String(row.status)) ||
    !['id', 'run_id', 'actor_id', 'actor_run_id', 'question_message_id'].every(key => typeof row[key] === 'string' && uuid.test(row[key] as string)) ||
    typeof row.expires_at !== 'string' || !Number.isFinite(Date.parse(row.expires_at)) ||
    ['reply_message_id', 'result_message_id'].some(key => row[key] != null && (typeof row[key] !== 'string' || !uuid.test(row[key] as string)))) return null;
  return row as unknown as ActorWait;
}
