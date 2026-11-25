import { useEffect, useRef, useState } from 'react';
import { Download, Loader2 } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { agentsApi, type AgentFile } from '@/lib/agentsApi';
import { useI18n } from '@/lib/i18n';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';

export function AgentFiles({ workspaceId, conversationId }: { workspaceId: string; conversationId: string }) {
  const { language } = useI18n();
  const [files, setFiles] = useState<AgentFile[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const generation = useRef(0);
  useEffect(() => {
    const ticket = ++generation.current;
    setFiles([]); setTotal(0); setError(''); setBusy(true);
    agentsApi.files(workspaceId, conversationId).then(page => {
      if (ticket === generation.current) { setFiles(page.items); setTotal(page.total); }
    }).catch(cause => { if (ticket === generation.current) setError(cause instanceof Error ? cause.message : String(cause)); })
      .finally(() => { if (ticket === generation.current) setBusy(false); });
    return () => { generation.current = ticket + 1; };
  }, [workspaceId, conversationId]);
  async function more() {
    const ticket = generation.current;
    setBusy(true); setError('');
    try {
      const page = await agentsApi.files(workspaceId, conversationId, files.length);
      if (ticket === generation.current) { setFiles(old => [...old, ...page.items]); setTotal(page.total); }
    } catch (cause) { if (ticket === generation.current) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { if (ticket === generation.current) setBusy(false); }
  }
  return <section className="space-y-2" data-agent-files><h4 className="text-xs font-normal text-muted-foreground">{language === 'vi' ? 'Tệp Agent đã tạo' : 'Agent files'} · {total}</h4>{files.map(file => <AgentFileDownload key={file.id} id={file.id} filename={file.filename} />)}{busy && <Loader2 size={14} className="animate-spin" />}{error && <p role="alert" className="break-words text-xs text-destructive">{error}</p>}{files.length < total && <button className="text-xs text-muted-foreground" disabled={busy} onClick={() => void more()}>{language === 'vi' ? 'Xem thêm' : 'Load more'}</button>}</section>;
}

export function AgentFileDownload({ id, filename, iconOnly = false }: { id: string; filename: string; iconOnly?: boolean }) {
  const { language } = useI18n();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const alive = useRef(true);
  const generation = useRef(sessionGeneration()).current;
  const scope = useRef(id); scope.current = id;
  const pending = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  async function download() {
    if (pending.current) return;
    const valid = () => alive.current && isCurrentSession(generation) && scope.current === id;
    if (!valid()) return;
    pending.current = true;
    setBusy(true); setError('');
    try {
      const result = await apiClient.downloadStudyArtifact(id);
      if (!valid()) return;
      const url = URL.createObjectURL(result.blob);
      const link = document.createElement('a');
      link.href = url; link.download = result.filename || filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (cause) { if (valid()) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { pending.current = false; if (valid()) setBusy(false); }
  }
  return <div className="min-w-0"><button type="button" data-agent-file={id} data-file-icon-only={iconOnly || undefined} className={`flex max-w-full items-center gap-2 rounded-md border border-border text-xs hover:bg-muted ${iconOnly ? 'h-7 w-7 justify-center p-0' : 'px-2 py-1.5'}`} disabled={busy} onClick={() => void download()} title={`${language === 'vi' ? 'Tải xuống' : 'Download'} ${filename}`} aria-label={`${language === 'vi' ? 'Tải xuống' : 'Download'} ${filename}`}>{busy ? <Loader2 size={14} className="shrink-0 animate-spin" /> : <Download size={14} className="shrink-0" />}<span className={iconOnly ? 'sr-only' : 'truncate'}>{filename}</span></button>{error && <p role="alert" className="mt-1 break-words text-xs text-destructive">{error}</p>}</div>;
}
