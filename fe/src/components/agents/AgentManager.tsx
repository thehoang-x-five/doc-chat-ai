import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { BookOpen, Bot, Copy, GraduationCap, History, Plus, RefreshCw, Search, ShieldCheck, Trash2, X } from 'lucide-react';
import { agentsApi, type AgentCatalog, type AgentDefinition, type AgentRevision, type AgentWrite } from '@/lib/agentsApi';
import { apiClient, ApiRequestError } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';

const icons = { bot: Bot, book: BookOpen, search: Search, 'graduation-cap': GraduationCap, shield: ShieldCheck };
const inputClass = 'w-full min-w-0 rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus:border-primary focus:ring-1 focus:ring-primary/20';
const writeValue = (agent: AgentWrite): AgentWrite => ({ name: agent.name, description: agent.description, icon: agent.icon, status: agent.status, config: { ...agent.config, tool_ids: [...agent.config.tool_ids] } });
type Draft = { id: string; revision?: number; value: AgentWrite; original: string };

export function AgentManager() {
  const { workspaceId } = useWorkspace();
  const { user } = useAuth();
  const { language } = useI18n();
  if (!workspaceId || !user) return <p className="p-3 text-sm text-muted-foreground">{language === 'vi' ? 'Chọn một kho để quản lý Agent.' : 'Select a workspace to manage Agents.'}</p>;
  return <ScopedAgentManager key={`${user.id}:${workspaceId}`} workspaceId={workspaceId} userId={user.id} />;
}

function ScopedAgentManager({ workspaceId, userId }: { workspaceId: string; userId: string }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [catalog, setCatalog] = useState<AgentCatalog | null>(null);
  const [items, setItems] = useState<AgentDefinition[]>([]);
  const [total, setTotal] = useState(0);
  const [canWrite, setCanWrite] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [conflict, setConflict] = useState(false);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [history, setHistory] = useState<{ id: string; items: AgentRevision[]; total: number } | null>(null);
  const [confirmation, setConfirmation] = useState<{ message: string; run: () => void } | null>(null);
  const mounted = useRef(true);
  const requestSequence = useRef(0);
  const dirty = Boolean(draft && JSON.stringify(draft.value) !== draft.original);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; requestSequence.current += 1; }; }, []);

  const reportError = useCallback((cause: unknown) => {
    if (!mounted.current) return;
    const stale = cause instanceof ApiRequestError && cause.status === 409;
    setConflict(stale);
    setError(stale
      ? (vi ? 'Agent đã thay đổi ở phiên khác. Bản nháp được giữ lại; tải lại để xem phiên bản mới.' : 'This Agent changed in another session. Your draft is retained; reload to view the latest version.')
      : cause instanceof Error ? cause.message : (vi ? 'Không tải được Agent.' : 'Could not load Agents.'));
  }, [vi]);

  const load = useCallback(async (offset = 0) => {
    const sequence = ++requestSequence.current;
    setLoading(true);
    setError('');
    try {
      const [page, definitions, members] = await Promise.all([
        agentsApi.list(workspaceId, offset),
        agentsApi.catalog(workspaceId),
        apiClient.getWorkspaceMembers(workspaceId),
      ]);
      if (!mounted.current || sequence !== requestSequence.current) return;
      setItems(previous => offset > 0 ? [...previous, ...page.items.filter(item => !previous.some(existing => existing.id === item.id))] : page.items);
      setTotal(page.total);
      setCatalog(definitions);
      const role = members.find(member => member.userId === userId)?.role;
      setCanWrite(role === 'OWNER' || role === 'EDITOR');
    } catch (cause) { if (sequence === requestSequence.current) reportError(cause); }
    finally { if (mounted.current && sequence === requestSequence.current) setLoading(false); }
  }, [workspaceId, userId, reportError]);

  useEffect(() => { void load(); }, [load]);
  useEffect(() => {
    if (!dirty) return;
    const guard = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ''; };
    window.addEventListener('beforeunload', guard);
    return () => window.removeEventListener('beforeunload', guard);
  }, [dirty]);

  const replaceDraft = (action: () => void) => {
    if (dirty) setConfirmation({ message: vi ? 'Bỏ thay đổi chưa lưu của Agent này?' : 'Discard unsaved changes to this Agent?', run: action });
    else action();
  };
  const open = (agent: AgentDefinition) => replaceDraft(() => {
    const value = writeValue(agent);
    setDraft({ id: agent.id, revision: agent.current_revision, value, original: JSON.stringify(value) });
    setHistory(null); setError(''); setConflict(false);
  });
  const create = (template = catalog?.templates[0]) => {
    if (!template) return;
    replaceDraft(() => {
      const value = writeValue({ name: template.name, description: template.description, icon: template.icon, status: 'enabled', config: template.config });
      setDraft({ id: crypto.randomUUID(), value, original: '' });
      setHistory(null); setError(''); setConflict(false);
    });
  };
  const updateDraft = (value: Partial<AgentWrite>) => setDraft(previous => previous ? { ...previous, value: { ...previous.value, ...value } } : previous);
  const upsert = (agent: AgentDefinition) => {
    const existed = items.some(item => item.id === agent.id);
    setItems(previous => existed ? previous.map(item => item.id === agent.id ? agent : item) : [agent, ...previous]);
    if (!existed) setTotal(previous => previous + 1);
    const value = writeValue(agent);
    setDraft({ id: agent.id, revision: agent.current_revision, value, original: JSON.stringify(value) });
    setHistory(null);
  };
  const mutate = async (action: () => Promise<void>) => {
    if (busy || !canWrite) return;
    setBusy(true); setError(''); setConflict(false);
    try { await action(); } catch (cause) { reportError(cause); }
    finally { if (mounted.current) setBusy(false); }
  };
  const save = (event: FormEvent) => {
    event.preventDefault();
    if (!draft) return;
    void mutate(async () => {
      const result = draft.revision
        ? await agentsApi.update(workspaceId, draft.id, draft.revision, draft.value)
        : await agentsApi.create(workspaceId, draft.id, draft.value);
      if (mounted.current) upsert(result);
    });
  };
  const remove = (agent: AgentDefinition) => setConfirmation({
    message: vi ? `Xóa Agent “${agent.name}”? Lịch sử cấu hình vẫn được giữ.` : `Delete “${agent.name}”? Configuration history will be retained.`,
    run: () => { void mutate(async () => {
      await agentsApi.remove(workspaceId, agent);
      if (!mounted.current) return;
      setItems(previous => previous.filter(item => item.id !== agent.id));
      setTotal(previous => Math.max(0, previous - 1));
      if (draft?.id === agent.id) { setDraft(null); setHistory(null); }
    }); },
  });
  const showHistory = async (id: string, more = false) => {
    if (busy) return;
    setBusy(true); setError('');
    try {
      const page = await agentsApi.revisions(workspaceId, id, more && history?.id === id ? history.items.length : 0);
      if (mounted.current) setHistory(previous => ({ id, total: page.total, items: more && previous?.id === id ? [...previous.items, ...page.items] : page.items }));
    } catch (cause) { reportError(cause); }
    finally { if (mounted.current) setBusy(false); }
  };
  const current = items.find(item => item.id === draft?.id);
  const label = (capability: string) => ({ CoordinatorAgent: vi ? 'Điều phối' : 'Coordinator', MultimodalEvidenceAgent: vi ? 'Bằng chứng' : 'Evidence', CriticVerificationAgent: vi ? 'Kiểm chứng' : 'Critic', LearningDecisionAgent: vi ? 'Học tập' : 'Learning' }[capability] || capability);

  return <section data-agent-manager className="min-w-0 border-t border-border">
    <div className="flex min-h-[52px] flex-wrap items-center gap-2 border-b border-border py-2">
      <h2 className="mr-auto text-sm font-normal">{vi ? 'Agent của bạn trong kho này' : 'Your Agents in this workspace'}</h2>
      <Button variant="ghost" size="sm" data-agent-refresh disabled={loading || busy} onClick={() => replaceDraft(() => { setDraft(null); setHistory(null); void load(); })} aria-label={vi ? 'Tải lại Agent' : 'Reload Agents'}><RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} /></Button>
      <Button size="sm" data-agent-new disabled={!catalog || !canWrite || loading || busy} onClick={() => create()}><Plus className="mr-1.5 h-4 w-4" />{vi ? 'Tạo Agent' : 'Create Agent'}</Button>
    </div>
    {error && <div role="alert" data-agent-error className="my-2 rounded-md border border-destructive/30 p-3 text-sm"><p>{error}</p>{conflict && <Button variant="outline" size="sm" className="mt-2" onClick={() => replaceDraft(() => { setDraft(null); setHistory(null); void load(); })}>{vi ? 'Tải phiên bản mới' : 'Reload latest version'}</Button>}</div>}
    {!loading && !canWrite && catalog && <p className="py-2 text-xs text-muted-foreground">{vi ? 'Cần quyền Chủ kho hoặc Biên tập để thay đổi Agent.' : 'Workspace Owner or Editor access is required to change Agents.'}</p>}
    {catalog && !catalog.features.direct_dispatch && <p className="py-2 text-xs text-muted-foreground">{vi ? 'Bạn có thể lưu cấu hình Agent. Giao việc cho Agent trong Chat chưa khả dụng.' : 'You can save Agent configurations. Assigning Chat requests to Agents is not available yet.'}</p>}
    <div className="grid min-w-0 gap-4 py-3 lg:grid-cols-[minmax(220px,1fr)_minmax(0,2fr)]">
      <div className="min-w-0">
        <div data-agent-list className="divide-y divide-border">
          {items.map(agent => {
            const Icon = icons[agent.icon] || Bot;
            return <button key={agent.id} type="button" data-agent-row={agent.id} disabled={busy} onClick={() => open(agent)} aria-pressed={draft?.id === agent.id} className={`flex w-full min-w-0 items-start gap-2 rounded-md px-2 py-3 text-left hover:bg-muted/50 focus-visible:outline focus-visible:outline-1 focus-visible:outline-primary ${draft?.id === agent.id ? 'bg-muted/50' : ''}`}>
              <Icon className="mt-0.5 h-4 w-4 shrink-0" /><span className="min-w-0 flex-1"><span className="block truncate text-sm">{agent.name}</span><span className="mt-1 block line-clamp-2 break-words text-xs text-muted-foreground">{agent.description}</span><span className="mt-1 block text-xs text-muted-foreground">{label(agent.config.capability)} · v{agent.current_revision}{agent.status === 'disabled' && (vi ? ' · Đã tắt' : ' · Disabled')}</span></span>
            </button>;
          })}
        </div>
        {!loading && !items.length && <p className="p-2 text-sm text-muted-foreground">{vi ? 'Chưa có Agent. Tạo từ một cấu hình mẫu để bắt đầu.' : 'No Agents yet. Start with a template.'}</p>}
        <div className="mt-2 flex items-center justify-between gap-2 text-xs text-muted-foreground"><span data-agent-count>{items.length} / {total}</span>{items.length < total && <Button size="sm" variant="ghost" disabled={loading || busy} onClick={() => void load(items.length)}>{vi ? 'Xem thêm' : 'Show more'}</Button>}</div>
      </div>
      <div className="min-w-0">
        {draft ? <form data-agent-form onSubmit={save} className="space-y-3">
          <div className="flex flex-wrap items-center gap-2"><h3 className="mr-auto text-sm font-normal">{draft.revision ? `${vi ? 'Cấu hình' : 'Configuration'} · v${draft.revision}` : (vi ? 'Agent mới' : 'New Agent')}</h3><Button variant="ghost" size="sm" type="button" aria-label={vi ? 'Đóng cấu hình' : 'Close configuration'} disabled={busy} onClick={() => replaceDraft(() => { setDraft(null); setHistory(null); })}><X className="h-4 w-4" /></Button></div>
          <fieldset disabled={busy || !canWrite} className="min-w-0 space-y-3">
            <label className="block space-y-1 text-xs">{vi ? 'Tên Agent' : 'Agent name'}<input data-agent-name required maxLength={100} value={draft.value.name} onChange={event => updateDraft({ name: event.target.value })} className={inputClass} /></label>
            <label className="block space-y-1 text-xs">{vi ? 'Mô tả' : 'Description'}<textarea data-agent-description maxLength={1000} rows={2} value={draft.value.description} onChange={event => updateDraft({ description: event.target.value })} className={inputClass} /></label>
            <div className="grid min-w-0 gap-3 sm:grid-cols-2">
              <div className="min-w-0 space-y-1"><label id="agent-capability-label" className="text-xs">{vi ? 'Năng lực nền' : 'Capability'}</label><Select value={draft.value.config.capability} onValueChange={value => updateDraft({ config: { ...draft.value.config, capability: value, tool_ids: draft.value.config.tool_ids.filter(id => catalog?.capabilities.find(item => item.id === value)?.tool_ids.includes(id)) } })}><SelectTrigger data-agent-capability aria-labelledby="agent-capability-label"><SelectValue /></SelectTrigger><SelectContent>{catalog?.capabilities.map(item => <SelectItem key={item.id} value={item.id}>{label(item.id)}</SelectItem>)}</SelectContent></Select></div>
              <div className="min-w-0 space-y-1"><label id="agent-model-label" className="text-xs">{vi ? 'Model AI' : 'AI model'}</label><Select value={draft.value.config.model || '__auto'} onValueChange={value => updateDraft({ config: { ...draft.value.config, model: value === '__auto' ? null : value } })}><SelectTrigger data-agent-model aria-labelledby="agent-model-label"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="__auto">Auto</SelectItem>{draft.value.config.model && !catalog?.models.some(model => model.id === draft.value.config.model) && <SelectItem disabled value={draft.value.config.model}>{draft.value.config.model}</SelectItem>}{catalog?.models.map(model => <SelectItem key={model.id} value={model.id} disabled={model.available === false}>{model.name}</SelectItem>)}</SelectContent></Select></div>
            </div>
            <div className="space-y-1"><span id="agent-icon-label" className="text-xs">{vi ? 'Biểu tượng' : 'Icon'}</span><div role="group" aria-labelledby="agent-icon-label" className="flex gap-1">{catalog?.icons.map(icon => { const Icon = icons[icon]; return <Button key={icon} type="button" size="sm" variant={draft.value.icon === icon ? 'secondary' : 'ghost'} aria-pressed={draft.value.icon === icon} aria-label={icon} onClick={() => updateDraft({ icon })}><Icon className="h-4 w-4" /></Button>; })}</div></div>
            <label className="block space-y-1 text-xs">{vi ? 'Hướng dẫn cho Agent' : 'Agent instructions'}<textarea data-agent-instructions maxLength={12000} rows={6} value={draft.value.config.instructions} onChange={event => updateDraft({ config: { ...draft.value.config, instructions: event.target.value } })} className={inputClass} /></label>
            <div className="grid min-w-0 gap-3 sm:grid-cols-2"><label className="block min-w-0 space-y-1 text-xs">{vi ? 'Độ biến thiên' : 'Temperature'}<input data-agent-temperature type="number" min={0} max={2} step={0.1} required value={draft.value.config.temperature} onChange={event => updateDraft({ config: { ...draft.value.config, temperature: Number(event.target.value) } })} className={inputClass} /></label><label className="block min-w-0 space-y-1 text-xs">{vi ? 'Giới hạn token đầu ra' : 'Output token limit'}<input data-agent-tokens type="number" min={128} max={8000} required value={draft.value.config.max_output_tokens} onChange={event => updateDraft({ config: { ...draft.value.config, max_output_tokens: Number(event.target.value) } })} className={inputClass} /></label></div>
            <fieldset className="space-y-1"><legend className="mb-1 text-xs">{vi ? 'Công cụ được cấp' : 'Granted tools'}</legend>{catalog?.capabilities.find(item => item.id === draft.value.config.capability)?.tool_ids.map(id => <label key={id} className="flex min-w-0 items-start gap-2 py-1 text-xs"><input data-agent-tool={id} type="checkbox" checked={draft.value.config.tool_ids.includes(id)} onChange={event => updateDraft({ config: { ...draft.value.config, tool_ids: event.target.checked ? [...draft.value.config.tool_ids, id] : draft.value.config.tool_ids.filter(tool => tool !== id) } })} /><span className="break-all">{id}</span></label>)}</fieldset>
            <label className="flex items-center gap-2 text-xs"><input data-agent-enabled type="checkbox" checked={draft.value.status === 'enabled'} onChange={event => updateDraft({ status: event.target.checked ? 'enabled' : 'disabled' })} />{vi ? 'Bật Agent' : 'Enable Agent'}</label>
          </fieldset>
          <div className="flex flex-wrap items-center gap-2">
            <Button data-agent-save type="submit" size="sm" disabled={busy || !canWrite || !dirty || !draft.value.name.trim()}>{busy ? (vi ? 'Đang xử lý…' : 'Working…') : (vi ? 'Lưu Agent' : 'Save Agent')}</Button>
            {current && <><Button data-agent-history type="button" variant="ghost" size="sm" disabled={busy} onClick={() => void showHistory(current.id)}><History className="mr-1 h-4 w-4" />{vi ? 'Lịch sử' : 'History'}</Button><Button data-agent-clone type="button" variant="ghost" size="sm" disabled={busy || !canWrite} onClick={() => replaceDraft(() => { const cloneId = crypto.randomUUID(); void mutate(async () => { const agent = await agentsApi.clone(workspaceId, current, cloneId, `${current.name.slice(0, 85)} (${vi ? 'bản sao' : 'copy'})`); if (mounted.current) upsert(agent); }); })}><Copy className="mr-1 h-4 w-4" />{vi ? 'Nhân bản' : 'Clone'}</Button><Button data-agent-delete type="button" variant="ghost" size="sm" disabled={busy || !canWrite} onClick={() => remove(current)} aria-label={vi ? 'Xóa Agent' : 'Delete Agent'}><Trash2 className="h-4 w-4" /></Button></>}
          </div>
          {history?.id === draft.id && <div data-agent-revisions className="space-y-2 border-t border-border pt-3"><h4 className="text-sm font-normal">{vi ? 'Phiên bản đã lưu' : 'Saved revisions'}</h4>{history.items.map(item => <details key={item.id} className="rounded-md border border-border p-2 text-xs"><summary className="cursor-pointer">v{item.revision} · {new Date(item.created_at).toLocaleString(vi ? 'vi-VN' : 'en-US')}</summary><div className="mt-2 space-y-1 break-words"><p>{item.snapshot.name} · {item.snapshot.config.model || 'Auto'} · {label(item.snapshot.config.capability)}</p><p className="whitespace-pre-wrap">{item.snapshot.config.instructions}</p><p>{item.snapshot.config.tool_ids.join(', ')}</p></div></details>)}{history.items.length < history.total && <Button type="button" size="sm" variant="ghost" disabled={busy} onClick={() => void showHistory(draft.id, true)}>{vi ? 'Xem thêm' : 'Show more'}</Button>}</div>}
        </form> : <div className="space-y-3"><p className="text-sm text-muted-foreground">{vi ? 'Chọn một Agent hoặc bắt đầu từ cấu hình mẫu.' : 'Select an Agent or start from a template.'}</p><div className="grid min-w-0 gap-2 sm:grid-cols-2">{catalog?.templates.map(template => <button key={template.id} data-agent-template={template.id} type="button" disabled={!canWrite || busy} onClick={() => create(template)} className="min-w-0 rounded-lg border border-border p-3 text-left hover:border-primary/40 disabled:opacity-50"><span className="block text-sm">{template.name}</span><span className="mt-1 block break-words text-xs text-muted-foreground">{template.description}</span></button>)}</div></div>}
      </div>
    </div>
    <AlertDialog open={Boolean(confirmation)} onOpenChange={open => { if (!open) setConfirmation(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogTitle><AlertDialogDescription>{confirmation?.message}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction data-agent-confirm onClick={() => { const action = confirmation?.run; setConfirmation(null); action?.(); }}>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </section>;
}
