import { useEffect, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useOutletContext } from 'react-router-dom';
import { BriefcaseBusiness, Check, ChevronDown, Loader2, Pencil, Plus, RefreshCw, Trash2, X } from 'lucide-react';
import type { AppOutletContext } from '@/App';
import { apiClient, type Workspace } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS } from '@/lib/queryClient';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';

export default function WorkspaceSettings() {
  const { user } = useAuth();
  const { t, language } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { workspaceId } = useWorkspace();
  const cache = useQueryClient();
  const query = useQuery({ queryKey: QUERY_KEYS.workspaces(), queryFn: () => apiClient.getWorkspaces() });
  const [editing, setEditing] = useState<Workspace | 'new' | null>(null);
  const [name, setName] = useState('');
  const [deleting, setDeleting] = useState<Workspace | null>(null);
  const [busy, setBusy] = useState(false);
  const [inspected, setInspected] = useState<string | null>(null);
  const overview = useQuery({ queryKey: QUERY_KEYS.workspaceOverview(inspected || ''), queryFn: () => apiClient.getWorkspaceOverview(inspected!), enabled: !!inspected });
  const pending = useRef(false);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const text = (vi: string, en: string) => language === 'vi' ? vi : en;
  const select = (id: string) => {
    localStorage.setItem('currentWorkspaceId', id);
    window.dispatchEvent(new CustomEvent('workspace-changed', { detail: { workspaceId: id } }));
  };
  const perform = async (operation: () => Promise<void>) => {
    if (pending.current) return;
    pending.current = true; setBusy(true);
    try { await operation(); }
    catch (error) { if (alive.current) pushToast({ type: 'error', message: error instanceof Error ? error.message : t.common.error }); }
    finally { pending.current = false; if (alive.current) setBusy(false); }
  };
  const save = () => {
    const target = editing;
    const value = name.trim();
    if (!target || !value || (target !== 'new' && target.ownerId !== user?.id)) return;
    void perform(async () => {
      const saved = target === 'new' ? await apiClient.createWorkspace({ name: value }) : await apiClient.updateWorkspace(target.id, { name: value });
      if (!alive.current) return;
      cache.setQueryData<Workspace[]>(QUERY_KEYS.workspaces(), rows => target === 'new' ? [...(rows || []), saved] : rows?.map(row => row.id === saved.id ? saved : row));
      setEditing(null); setName('');
      pushToast({ type: 'success', message: target === 'new' ? t.workspace.createSuccess : t.workspace.updateSuccess });
      await cache.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() });
    });
  };
  const remove = () => {
    const target = deleting;
    if (!target || target.ownerId !== user?.id) return;
    void perform(async () => {
      await apiClient.deleteWorkspace(target.id);
      if (!alive.current) return;
      cache.setQueryData<Workspace[]>(QUERY_KEYS.workspaces(), rows => rows?.filter(row => row.id !== target.id));
      cache.removeQueries({ queryKey: QUERY_KEYS.workspaceMembers(target.id) });
      cache.removeQueries({ queryKey: QUERY_KEYS.workspaceOverview(target.id) });
      setDeleting(null);
      if (editing !== 'new' && editing?.id === target.id) setEditing(null);
      pushToast({ type: 'success', message: t.workspace.deleteSuccess });
      await cache.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() });
    });
  };
  return <div className="settings-workspaces">
    <div className="settings-section-toolbar"><span>{query.isSuccess ? `${query.data.length} workspace` : 'Workspace'}</span><div>
      <button className="workspace-icon-button" disabled={busy || query.isFetching} onClick={() => void query.refetch()} title={t.account.refresh} aria-label={t.account.refresh}><RefreshCw size={15} className={query.isFetching ? 'animate-spin' : ''} /></button>
      <button className="workspace-icon-button" disabled={busy} data-create-workspace onClick={() => { setEditing('new'); setName(''); }} title={t.workspace.createNew} aria-label={t.workspace.createNew}><Plus size={16} /></button>
    </div></div>
    {query.isPending && <p role="status" className="settings-empty"><Loader2 size={18} className="animate-spin" /></p>}
    {query.isError && <p role="alert" className="settings-error">{text('Không tải được workspace.', 'Could not load workspaces.')} <button onClick={() => void query.refetch()}>{t.account.refresh}</button></p>}
    {editing && <form className="settings-workspace-editor" onSubmit={event => { event.preventDefault(); save(); }}>
      <label htmlFor="workspace-name">{editing === 'new' ? t.workspace.createNew : t.workspace.name}</label>
      <div><input id="workspace-name" autoFocus maxLength={200} value={name} disabled={busy} onChange={event => setName(event.target.value)} /><button className="workspace-icon-button" type="submit" disabled={busy || !name.trim()} aria-label={t.workspace.saveName} title={t.workspace.saveName}>{busy ? <Loader2 size={15} className="animate-spin" /> : <Check size={16} />}</button><button className="workspace-icon-button" type="button" disabled={busy} onClick={() => setEditing(null)} aria-label={t.common.cancel} title={t.common.cancel}><X size={16} /></button></div>
    </form>}
    {query.data?.map(row => <div key={row.id}>
    <div className="settings-workspace-row" data-workspace-row={row.id}>
      <BriefcaseBusiness size={17} /><button className="settings-workspace-select" disabled={busy} onClick={() => select(row.id)} aria-pressed={workspaceId === row.id} title={row.name}><span>{row.name}</span>{workspaceId === row.id && <Check size={15} />}</button>
      {row.ownerId === user?.id && <><button className="workspace-icon-button" disabled={busy} onClick={() => { setEditing(row); setName(row.name); }} aria-label={`${text('Đổi tên', 'Rename')}: ${row.name}`} title={text('Đổi tên', 'Rename')}><Pencil size={15} /></button><button className="workspace-icon-button settings-danger" disabled={busy} onClick={() => setDeleting(row)} aria-label={`${text('Xóa', 'Delete')}: ${row.name}`} title={text('Xóa', 'Delete')}><Trash2 size={15} /></button></>}
      <button className="workspace-icon-button" data-workspace-details={row.id} aria-expanded={inspected === row.id} aria-label={text('Thông tin workspace', 'Workspace details')} title={text('Thông tin workspace', 'Workspace details')} onClick={() => setInspected(inspected === row.id ? null : row.id)}><ChevronDown size={15} /></button>
    </div>
    {inspected === row.id && <section className="settings-workspace-details" aria-label={row.name}>
      <dl><div><dt>{text('Ngày tạo', 'Created')}</dt><dd>{new Date(row.createdAt).toLocaleDateString(language === 'vi' ? 'vi-VN' : 'en-US')}</dd></div><div><dt>{text('Chính sách trả lời', 'Answer policy')}</dt><dd>{row.answerPolicy}</dd></div></dl>
      {overview.isPending ? <Loader2 className="animate-spin" size={16} /> : overview.isError ? <p className="settings-error" role="alert">{text('Không tải được dữ liệu kho.', 'Could not load workspace data.')} <button onClick={() => void overview.refetch()}>{t.common.retry}</button></p> : overview.data && <dl className="settings-overview-grid">{[[text('Học liệu', 'Sources'), overview.data.documentCount], [text('Sẵn sàng', 'Ready'), overview.data.readyDocumentCount], [text('Đang xử lý', 'Processing'), overview.data.processingDocumentCount], [text('Hội thoại', 'Conversations'), overview.data.conversationCount], [text('Kết quả học tập', 'Study outputs'), overview.data.artifactCount]].map(([label, count]) => <div key={label}><dt>{label}</dt><dd>{count}</dd></div>)}</dl>}
    </section>}
    </div>)}
    {query.isSuccess && !query.data.length && !editing && <p className="settings-empty">{t.workspace.selectWorkspace}</p>}
    <AlertDialog open={!!deleting} onOpenChange={open => { if (!open && !pending.current) setDeleting(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{text('Xóa workspace?', 'Delete workspace?')}</AlertDialogTitle><AlertDialogDescription>{text('Xóa vĩnh viễn workspace và dữ liệu bên trong:', 'Permanently delete this workspace and its contents:')} <strong>{deleting?.name}</strong></AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel disabled={busy}>{t.common.cancel}</AlertDialogCancel><AlertDialogAction disabled={busy} onClick={event => { event.preventDefault(); remove(); }} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">{busy && <Loader2 size={15} className="animate-spin" />}{text('Xóa', 'Delete')}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </div>;
}
