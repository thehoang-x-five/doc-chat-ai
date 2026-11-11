import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Bot, Download, FileCode2, MessageSquare, Plus, RefreshCw, Save, Sparkles, Upload, Users, X, Trash2 } from 'lucide-react';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { apiClient } from '@/lib/api';
import { agentsApi, type AgentGroupConfig, type AgentGroupEntry, type AgentSkill } from '@/lib/agentsApi';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { AgentManager } from '@/components/agents/AgentManager';
import { AgentGroupPanel } from '@/components/agents/AgentGroupPanel';
import { AgentResources } from '@/components/agents/AgentResources';
import { AgentAppearanceEditor } from '@/components/agents/AgentAppearanceEditor';
import { AgentAvatar } from '@/components/agents/AgentAvatar';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import './agents.css';

const field = 'w-full min-w-0 rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus:border-primary';
const emptyGroup = (): AgentGroupConfig => ({ name: '', description: '', enabled: true, coordinator_id: null, max_rounds: 2, document_ids: [], skill_ids: [], memory: [] });
const sampleSkill = '---\nname: new-skill\ndescription: Describe when this skill is useful\nmetadata:\n  tags: learning\n---\n# Instructions\n\n';

export default function Agents() {
  const { workspaceId } = useWorkspace();
  const { user } = useAuth();
  const { language } = useI18n();
  return workspaceId && user ? <AgentsWorkspace key={`${user.id}:${workspaceId}`} workspaceId={workspaceId} userId={user.id} />
    : <p className="p-4 text-sm text-muted-foreground">{language === 'vi' ? 'Chọn workspace để mở Agent và nhóm.' : 'Select a workspace to open Agents and groups.'}</p>;
}

function AgentsWorkspace({ workspaceId, userId }: { workspaceId: string; userId: string }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [params] = useSearchParams();
  const requested = params.get('view');
  const view = requested === 'groups' || requested === 'skills' ? requested : 'personal';
  const pageTitle = view === 'skills' ? 'Skills' : view === 'groups' ? (vi ? 'Nhóm' : 'Groups') : (vi ? 'Cá nhân' : 'Personal');
  const [actionsHost, setActionsHost] = useState<HTMLDivElement | null>(null);
  const roleQuery = useQuery({ queryKey: ['agent-write-access', userId, workspaceId], queryFn: () => apiClient.getWorkspaceMembers(workspaceId) });
  const role = roleQuery.data?.find(member => member.userId === userId)?.role;
  const canWrite = role === 'OWNER' || role === 'EDITOR';
  useEffect(() => { document.title = `Agent / ${pageTitle} · TheDocAI`; }, [pageTitle]);
  return <div className="agents-workspace" data-agents-workspace>
    <header className="agents-page-header">
      <nav className="agents-page-breadcrumb" data-agents-breadcrumb aria-label={vi ? 'Đường dẫn trang' : 'Breadcrumb'}><Link to="/agents"><Bot size={17} /><span>Agent</span></Link><span aria-hidden="true">/</span><h1 aria-current="page" title={pageTitle}>{pageTitle}</h1></nav>
      <div className="agents-header-actions" data-agent-header-actions ref={setActionsHost} />
    </header>
    {roleQuery.isError && <p role="alert" className="p-3 text-sm text-destructive">{roleQuery.error.message}<button className="ml-2 underline" onClick={() => void roleQuery.refetch()}>{vi ? 'Thử lại' : 'Retry'}</button></p>}
    <main className="agents-page-content">
      {view === 'personal' ? <AgentManager directory actionsHost={actionsHost} /> : view === 'groups' ? <Groups key="groups" workspaceId={workspaceId} userId={userId} canWrite={canWrite} actionsHost={actionsHost} /> : <Skills key="skills" workspaceId={workspaceId} userId={userId} canWrite={canWrite} actionsHost={actionsHost} />}
    </main>
  </div>;
}

function Groups({ workspaceId, userId, canWrite, actionsHost }: { workspaceId: string; userId: string; canWrite: boolean; actionsHost: HTMLElement | null }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const client = useQueryClient();
  const key = ['agent-group-directory', userId, workspaceId];
  const [offset, setOffset] = useState(0);
  const list = useQuery({ queryKey: [...key, offset], queryFn: () => agentsApi.groups(workspaceId, offset) });
  const catalog = useQuery({ queryKey: ['agent-directory-catalog', userId, workspaceId], queryFn: () => agentsApi.catalog(workspaceId) });
  const definitions = useQuery({ queryKey: ['agent-directory-definitions', userId, workspaceId], queryFn: async () => {
    const all = []; for (let start = 0; ; start += 50) { const page = await agentsApi.list(workspaceId, start); all.push(...page.items); if (!page.items.length || all.length >= page.total) return all; }
  } });
  const [creating, setCreating] = useState(params.get('new') === '1');
  const [selected, setSelected] = useState<AgentGroupEntry | null>(null);
  const [config, setConfig] = useState(emptyGroup);
  const [memberIds, setMemberIds] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [confirmation, setConfirmation] = useState<{ run: () => void } | null>(null);
  const creationIntent = useRef(params.get('new') === '1' ? location.key : '');
  const requestId = useRef(crypto.randomUUID());
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const dirty = creating && Boolean(config.name?.trim() || config.description?.trim() || memberIds.length || config.skill_ids.length || config.document_ids.length || config.memory.length || config.appearance?.image || config.appearance?.color);
  const beginGroup = () => { requestId.current = crypto.randomUUID(); setConfig(emptyGroup()); setMemberIds([]); setSelected(null); setCreating(true); setError(''); };
  useEffect(() => {
    if (params.get('new') !== '1' || creationIntent.current === location.key) return;
    creationIntent.current = location.key;
    const begin = () => { requestId.current = crypto.randomUUID(); setConfig(emptyGroup()); setMemberIds([]); setSelected(null); setCreating(true); setError(''); };
    if (dirty) setConfirmation({ run: begin }); else begin();
  }, [params, location.key, dirty]);
  useEffect(() => {
    if (!dirty) return;
    const guard = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ''; };
    window.addEventListener('beforeunload', guard);
    return () => window.removeEventListener('beforeunload', guard);
  }, [dirty]);
  const replaceDraft = (run: () => void) => dirty ? setConfirmation({ run }) : run();
  const chat = (id: string) => navigate(`/chat?workspace_id=${encodeURIComponent(workspaceId)}&conversation_id=${encodeURIComponent(id)}&agent_group=1`);
  async function create(event: React.FormEvent) {
    event.preventDefault(); if (busy || !canWrite) return;
    setBusy(true); setError('');
    try {
      const saved = await agentsApi.createGroup(workspaceId, requestId.current, config, memberIds);
      if (alive.current) { setCreating(false); await client.invalidateQueries({ queryKey: key }); chat(saved.conversation_id); }
    } catch (cause) { if (alive.current) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { if (alive.current) setBusy(false); }
  }
  if (selected) return <div className="agent-group-detail">
    <div className="agents-toolbar"><Button size="icon" variant="ghost" aria-label={vi ? 'Trở lại danh sách nhóm' : 'Back to groups'} title={vi ? 'Trở lại danh sách nhóm' : 'Back to groups'} onClick={() => { setSelected(null); void client.invalidateQueries({ queryKey: key }); }}><ArrowLeft size={16} /></Button><span className="min-w-0 flex-1 truncate text-sm">{selected.name}</span><Button size="sm" variant="outline" onClick={() => chat(selected.conversation_id)}><MessageSquare size={14} className="mr-2" />{vi ? 'Trò chuyện' : 'Chat'}</Button></div>
    <AgentGroupPanel workspaceId={workspaceId} conversationId={selected.conversation_id} disabled={!canWrite} onClose={() => { setSelected(null); void client.invalidateQueries({ queryKey: key }); }} onSaved={() => void client.invalidateQueries({ queryKey: key })} />
  </div>;
  return <section data-group-directory>
    {actionsHost && createPortal(<><Button size="icon" variant="ghost" disabled={busy} aria-label={vi ? 'Tải lại nhóm' : 'Reload groups'} title={vi ? 'Tải lại nhóm' : 'Reload groups'} onClick={() => void list.refetch()}><RefreshCw size={16} /></Button><Button data-create-group size="icon" aria-label={vi ? 'Tạo nhóm' : 'New group'} title={vi ? 'Tạo nhóm' : 'New group'} disabled={!canWrite || busy || !catalog.data || !definitions.data} onClick={() => replaceDraft(beginGroup)}><Plus size={16} /></Button></>, actionsHost)}
    {(error || list.isError || catalog.isError || definitions.isError) && <p role="alert" className="my-3 text-sm text-destructive">{error || list.error?.message || catalog.error?.message || definitions.error?.message}</p>}
    {creating ? <form data-group-create-form onSubmit={event => void create(event)} className="mx-auto max-w-3xl space-y-4 py-4">
      <div className="flex items-center justify-between"><h3 className="text-sm font-normal">{vi ? 'Nhóm mới' : 'New group'}</h3><Button variant="ghost" size="icon" type="button" disabled={busy} aria-label={vi ? 'Đóng tạo nhóm' : 'Close new group'} onClick={() => replaceDraft(() => setCreating(false))}><X size={16} /></Button></div>
      <fieldset disabled={busy || !canWrite} className="min-w-0 space-y-4">
        <div data-group-preview className="flex min-w-0 items-center gap-3 rounded-md border border-border p-3"><AgentAvatar agent={{ id: requestId.current, name: config.name || (vi ? 'Nhóm mới' : 'New group'), appearance: config.appearance }} size={40} /><div className="min-w-0 flex-1"><h4 className="break-words text-sm font-normal">{config.name || (vi ? 'Nhóm mới' : 'New group')}</h4><p className="break-words text-xs text-muted-foreground">{config.description}</p><div className="mt-2 flex flex-wrap items-center gap-1">{definitions.data?.filter(agent => memberIds.includes(agent.id)).map(agent => <AgentAvatar key={agent.id} agent={agent} size={22} />)}<span className="ml-1 text-xs text-muted-foreground">{memberIds.length}/8</span></div></div></div>
        <AgentAppearanceEditor key={requestId.current} agent={{ id: requestId.current, name: config.name || (vi ? 'Nhóm mới' : 'New group'), appearance: config.appearance }} vi={vi} disabled={busy || !canWrite} onChange={appearance => setConfig({ ...config, appearance })} />
        <label className="block space-y-1 text-xs">{vi ? 'Tên nhóm' : 'Group name'}<input data-group-name required maxLength={100} value={config.name} onChange={e => setConfig({ ...config, name: e.target.value })} className={field} /></label>
        <label className="block space-y-1 text-xs">{vi ? 'Mục đích nhóm' : 'Group purpose'}<textarea rows={2} maxLength={1000} value={config.description} onChange={e => setConfig({ ...config, description: e.target.value })} className={field} /></label>
        <fieldset className="space-y-2"><legend className="mb-2 text-xs text-muted-foreground">{vi ? 'Thành viên' : 'Members'} · {memberIds.length}/8</legend><div className="grid min-w-0 gap-2 sm:grid-cols-2">{definitions.data?.filter(agent => agent.status === 'enabled').map(agent => <label key={agent.id} className="flex min-w-0 items-start gap-2 rounded-md border border-border p-3 text-sm"><input data-group-member={agent.id} type="checkbox" checked={memberIds.includes(agent.id)} disabled={!memberIds.includes(agent.id) && memberIds.length >= 8} onChange={e => { setMemberIds(old => e.target.checked ? [...old, agent.id] : old.filter(id => id !== agent.id)); if (!e.target.checked && config.coordinator_id === agent.id) setConfig({ ...config, coordinator_id: null }); }} /><span className="min-w-0 break-words">{agent.name}<span className="block text-xs text-muted-foreground">{agent.config.capability === 'CoordinatorAgent' ? (vi ? 'Có thể điều phối' : 'Can coordinate') : agent.description}</span></span></label>)}</div></fieldset>
        <div className="space-y-1"><label id="new-group-leader" className="text-xs">{vi ? 'Điều phối' : 'Coordinator'}</label><Select value={config.coordinator_id || ''} onValueChange={value => setConfig({ ...config, coordinator_id: value })}><SelectTrigger data-new-group-coordinator aria-labelledby="new-group-leader"><SelectValue placeholder={vi ? 'Chọn Agent điều phối' : 'Choose coordinator'} /></SelectTrigger><SelectContent>{definitions.data?.filter(agent => memberIds.includes(agent.id) && ['CoordinatorAgent', 'AssistantAgent'].includes(agent.config.capability)).map(agent => <SelectItem value={agent.id} key={agent.id}>{agent.name}</SelectItem>)}</SelectContent></Select></div>
        <details className="text-xs text-muted-foreground"><summary className="cursor-pointer py-2">{vi ? 'Nâng cao' : 'Advanced'}</summary><label className="block space-y-1" title={vi ? 'Giới hạn số lần gọi Agent khác để chống lặp, không ép tất cả Agent trả lời.' : 'Caps peer calls to prevent loops; does not require every Agent to answer.'}>{vi ? 'Số lần gọi Agent tối đa / yêu cầu' : 'Maximum peer calls / request'}<input type="number" required min={1} max={4} value={config.max_rounds} onChange={e => setConfig({ ...config, max_rounds: Number(e.target.value) })} className={field} /></label></details>
        <AgentResources catalog={catalog.data || null} value={config} onChange={patch => setConfig({ ...config, ...patch })} disabled={busy || !canWrite} />
        <Button data-group-create-submit type="submit" size="sm" disabled={memberIds.length < 2 || !config.coordinator_id || !config.name?.trim()}><Users size={15} className="mr-2" />{vi ? 'Tạo nhóm và mở hội thoại' : 'Create group and open chat'}</Button>
      </fieldset>
    </form> : <>
      {list.isPending && <p role="status" className="py-4 text-sm text-muted-foreground">{vi ? 'Đang tải…' : 'Loading…'}</p>}
      {list.data?.total === 0 && <div className="py-8 text-sm text-muted-foreground"><Users size={24} className="mb-3" /><p>{vi ? 'Chưa có nhóm.' : 'No groups yet.'}</p><Link to="/agents" className="mt-2 inline-block text-primary">{vi ? 'Agent cá nhân' : 'Personal agents'}</Link></div>}
      <div className="agents-card-grid">{list.data?.items.map(group => <article key={group.conversation_id} data-group-card={group.conversation_id} className="agent-directory-card"><AgentAvatar agent={{ id: group.conversation_id, name: group.name, appearance: group.config.appearance }} size={32} /><button className="min-w-0 text-left" onClick={() => setSelected(group)}><h3 className="truncate text-sm font-normal">{group.name}</h3><p className="mt-2 line-clamp-2 min-h-8 break-words text-xs text-muted-foreground">{group.config.description}</p></button><div className="flex flex-wrap gap-2 text-xs text-muted-foreground"><span>{group.config.enabled ? (vi ? 'Đang bật' : 'Enabled') : (vi ? 'Đã tắt' : 'Disabled')}</span><span>{group.config.document_ids.length} {vi ? 'học liệu' : 'sources'}</span><span>{group.config.skill_ids.length} skills</span></div><div className="flex gap-2"><Button variant="outline" size="sm" onClick={() => setSelected(group)}>{vi ? 'Cấu hình' : 'Configure'}</Button><Button variant="ghost" size="sm" disabled={!group.config.enabled} onClick={() => chat(group.conversation_id)}><MessageSquare size={14} className="mr-2" />{vi ? 'Trò chuyện' : 'Chat'}</Button></div></article>)}</div>
      {list.data && list.data.total > 50 && <div className="agents-toolbar"><Button size="sm" variant="ghost" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 50))}>{vi ? 'Trước' : 'Previous'}</Button><span className="text-xs text-muted-foreground">{offset + 1}–{Math.min(offset + 50, list.data.total)} / {list.data.total}</span><Button size="sm" variant="ghost" disabled={offset + 50 >= list.data.total} onClick={() => setOffset(offset + 50)}>{vi ? 'Sau' : 'Next'}</Button></div>}
    </>}
    <AlertDialog open={Boolean(confirmation)} onOpenChange={open => { if (!open) setConfirmation(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Bỏ bản nháp nhóm?' : 'Discard group draft?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Những thay đổi chưa lưu sẽ bị mất.' : 'Unsaved changes will be lost.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction data-group-discard onClick={() => { const run = confirmation?.run; setConfirmation(null); run?.(); }}>{vi ? 'Bỏ bản nháp' : 'Discard draft'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </section>;
}

function Skills({ workspaceId, userId, canWrite, actionsHost }: { workspaceId: string; userId: string; canWrite: boolean; actionsHost: HTMLElement | null }) {
  const { language } = useI18n(); const vi = language === 'vi';
  const client = useQueryClient();
  const key = ['agent-skills', userId, workspaceId];
  const list = useQuery({ queryKey: key, queryFn: async () => { const items = []; for (let offset = 0; ; offset += 100) { const page = await agentsApi.skills(workspaceId, offset); items.push(...page.items); if (!page.items.length || items.length >= page.total) return items; } } });
  const [draft, setDraft] = useState<{ id: string; revision?: number; markdown: string; original: string; builtin: boolean } | null>(null);
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const [confirm, setConfirm] = useState<{ text: string; run: () => void } | null>(null);
  const alive = useRef(true); const input = useRef<HTMLInputElement>(null);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const dirty = Boolean(draft && draft.markdown !== draft.original);
  useEffect(() => { if (!dirty) return; const guard = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = ''; }; window.addEventListener('beforeunload', guard); return () => window.removeEventListener('beforeunload', guard); }, [dirty]);
  const replace = (run: () => void) => dirty ? setConfirm({ text: vi ? 'Bỏ thay đổi skill chưa lưu?' : 'Discard unsaved skill changes?', run }) : run();
  async function perform(run: () => Promise<void>) { if (busy) return; setBusy(true); setError(''); try { await run(); } catch (cause) { if (alive.current) setError(cause instanceof Error ? cause.message : String(cause)); } finally { if (alive.current) setBusy(false); } }
  async function refresh() { await client.invalidateQueries({ queryKey: key }); await client.invalidateQueries({ queryKey: ['agent-directory-catalog', userId, workspaceId] }); }
  const open = (skill: AgentSkill) => replace(() => { void perform(async () => { const full = await agentsApi.skill(workspaceId, skill.id); if (alive.current) setDraft({ id: full.id, revision: full.revision, markdown: full.markdown || '', original: full.markdown || '', builtin: full.builtin }); }); });
  return <section data-skill-directory>
    {actionsHost && createPortal(<><Button size="icon" variant="ghost" disabled={busy} aria-label={vi ? 'Tải lại skills' : 'Reload skills'} title={vi ? 'Tải lại skills' : 'Reload skills'} onClick={() => void list.refetch()}><RefreshCw size={16} /></Button><Button data-skill-import size="icon" variant="ghost" disabled={busy || !canWrite} aria-label={vi ? 'Nhập SKILL.md' : 'Import SKILL.md'} title={vi ? 'Nhập SKILL.md' : 'Import SKILL.md'} onClick={() => replace(() => input.current?.click())}><Upload size={16} /></Button><Button data-skill-new size="icon" aria-label={vi ? 'Tạo skill' : 'New skill'} title={vi ? 'Tạo skill' : 'New skill'} disabled={busy || !canWrite} onClick={() => replace(() => setDraft({ id: crypto.randomUUID(), markdown: sampleSkill, original: '', builtin: false }))}><Plus size={16} /></Button></>, actionsHost)}
    <input ref={input} type="file" accept=".md,text/markdown" hidden onChange={event => { const file = event.target.files?.[0]; event.target.value = ''; if (!file) return; void perform(async () => { if (file.size > 32768) throw new Error(vi ? 'SKILL.md tối đa 32 KiB.' : 'SKILL.md must be at most 32 KiB.'); const markdown = await file.text(); if (alive.current) setDraft({ id: crypto.randomUUID(), markdown, original: '', builtin: false }); }); }} />
    {(error || list.isError) && <p role="alert" className="my-3 break-words text-sm text-destructive">{error || list.error?.message}</p>}
    {draft ? <div className="mx-auto max-w-4xl space-y-3 py-4" data-skill-editor>
      <div className="flex items-center gap-2"><FileCode2 size={16} /><span className="mr-auto text-sm">SKILL.md{draft.revision ? ` · v${draft.revision}` : ''}{draft.builtin ? (vi ? ' · Có sẵn' : ' · Built-in') : ''}</span><Button size="icon" variant="ghost" disabled={busy} aria-label={vi ? 'Tải SKILL.md' : 'Download SKILL.md'} title={vi ? 'Tải SKILL.md' : 'Download SKILL.md'} onClick={() => { const url = URL.createObjectURL(new Blob([draft.markdown], { type: 'text/markdown;charset=utf-8' })); const a = document.createElement('a'); a.href = url; a.download = 'SKILL.md'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }}><Download size={16} /></Button><Button size="icon" variant="ghost" disabled={busy} aria-label={vi ? 'Đóng skill' : 'Close skill'} onClick={() => replace(() => setDraft(null))}><X size={16} /></Button></div>
      <textarea aria-label="SKILL.md" data-skill-markdown className={`${field} min-h-[360px] font-mono leading-relaxed`} readOnly={draft.builtin || !canWrite || busy} value={draft.markdown} maxLength={32768} onChange={e => setDraft({ ...draft, markdown: e.target.value })} />
      <div className="flex gap-2">{!draft.builtin && <Button size="sm" data-skill-save disabled={busy || !canWrite || !dirty} onClick={() => void perform(async () => { const saved = await agentsApi.saveSkill(workspaceId, draft.id, draft.markdown, draft.revision); if (alive.current) { setDraft({ id: saved.id, revision: saved.revision, markdown: saved.markdown || '', original: saved.markdown || '', builtin: false }); await refresh(); } })}><Save size={15} className="mr-2" />{vi ? 'Lưu skill' : 'Save skill'}</Button>}{draft.builtin && <Button size="sm" disabled={!canWrite || busy} onClick={() => setDraft({ ...draft, id: crypto.randomUUID(), revision: undefined, builtin: false, original: '' })}>{vi ? 'Tạo bản sao riêng' : 'Create personal copy'}</Button>}</div>
    </div> : <div className="agents-card-grid">{list.data?.map(skill => <article className="agent-directory-card" data-skill-card={skill.id} key={skill.id}><Sparkles size={20} className="text-primary" /><button className="min-w-0 text-left" onClick={() => open(skill)} disabled={busy}><h3 className="truncate text-sm font-normal">{skill.name}</h3><p className="mt-2 line-clamp-3 break-words text-xs text-muted-foreground">{skill.description}</p></button><div className="mt-auto flex items-center gap-2"><span className="mr-auto text-xs text-muted-foreground">{skill.builtin ? (vi ? 'Có sẵn' : 'Built-in') : `v${skill.revision}`} · SKILL.md</span>{!skill.builtin && <Button size="icon" variant="ghost" disabled={busy || !canWrite} aria-label={`${vi ? 'Xóa skill' : 'Delete skill'} ${skill.name}`} title={vi ? 'Xóa skill' : 'Delete skill'} onClick={() => setConfirm({ text: vi ? `Xóa skill “${skill.name}”? Agent đang dùng skill này sẽ cần bỏ liên kết hoặc chọn skill khác.` : `Delete “${skill.name}”? Bound Agents will need to remove or replace this skill.`, run: () => { void perform(async () => { await agentsApi.removeSkill(workspaceId, skill); if (alive.current) await refresh(); }); } })}><Trash2 size={14} /></Button>}</div></article>)}</div>}
    <AlertDialog open={Boolean(confirm)} onOpenChange={open => { if (!open) setConfirm(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogTitle><AlertDialogDescription>{confirm?.text}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction onClick={() => { const run = confirm?.run; setConfirm(null); run?.(); }}>{vi ? 'Tiếp tục' : 'Continue'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </section>;
}
