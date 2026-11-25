import { useEffect, useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Download, Loader2 } from 'lucide-react';
import { apiClient, type DocumentFileLink } from '@/lib/api';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { downloadBlob } from '@/utils/file';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { AgentFileDownload } from '@/components/agents/AgentFileDownload';

const formats = ['docx', 'pdf', 'xlsx', 'pptx', 'csv', 'txt', 'md'] as const;

export function DocumentFileLinks({ files, error, vi }: { files?: DocumentFileLink[]; error?: string | null; vi: boolean }) {
  return <>{files?.length ? <div data-document-files className="my-2 flex min-w-0 flex-wrap gap-2">{files.map(file => <AgentFileDownload key={file.artifact_id} id={file.artifact_id} filename={file.filename} />)}</div> : null}{error && <p data-document-file-error role="alert" className="my-2 text-xs text-destructive">{vi ? 'Không thể tạo tệp.' : 'Could not create the file.'}</p>}</>;
}

export function DocumentExportMenu({ workspaceId, conversationId, messageId, pageKey, exchangeId, sourceRunId, vi }: {
  workspaceId: string; conversationId?: string | null; messageId: string; pageKey?: string;
  exchangeId?: string; sourceRunId?: string; vi: boolean;
}) {
  const client = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const alive = useRef(true);
  const generation = useRef(sessionGeneration()).current;
  const scope = JSON.stringify([workspaceId, conversationId, messageId, pageKey, exchangeId, sourceRunId]);
  const currentScope = useRef(scope); currentScope.current = scope;
  const pending = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const valid = () => alive.current && isCurrentSession(generation) && currentScope.current === scope;
  async function exportFile(format: typeof formats[number]) {
    if (pending.current) return;
    pending.current = true; setBusy(true); setError(false);
    try {
      const file = await apiClient.request<DocumentFileLink>('/api/v1/study/files', { method: 'POST', body: JSON.stringify({
        workspace_id: workspaceId, format, source_kind: pageKey ? 'notebook' : 'chat',
        source_id: exchangeId && sourceRunId ? undefined : messageId, conversation_id: pageKey ? undefined : conversationId,
        page_key: pageKey, source_exchange_id: exchangeId, source_run_id: exchangeId ? sourceRunId : undefined,
      }) }, true);
      if (!valid()) return;
      void client.invalidateQueries({ queryKey: ['generated-files'] });
      const result = await apiClient.downloadStudyArtifact(file.artifact_id);
      if (valid()) downloadBlob(result.blob, result.filename || file.filename);
    } catch { if (valid()) setError(true); }
    finally { pending.current = false; if (valid()) setBusy(false); }
  }
  return <><DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" data-document-export className="workspace-icon-button" disabled={busy} aria-label={vi ? 'Xuất tệp' : 'Export file'} title={vi ? 'Xuất tệp' : 'Export file'}>{busy ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}</button></DropdownMenuTrigger><DropdownMenuContent align="end" collisionPadding={10}>{formats.map(format => <DropdownMenuItem key={format} data-document-format={format} disabled={busy} onSelect={() => void exportFile(format)}><Download size={14} className="mr-2" />{format.toUpperCase()}</DropdownMenuItem>)}</DropdownMenuContent></DropdownMenu>{error && <span role="alert" className="basis-full text-xs text-destructive">{vi ? 'Không thể xuất tệp.' : 'Could not export the file.'}</span>}</>;
}
