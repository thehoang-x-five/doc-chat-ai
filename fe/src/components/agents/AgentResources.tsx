import { Plus, Trash2 } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import type { AgentCatalog } from '@/lib/agentsApi';

export function AgentResources({ value, catalog, onChange, disabled = false }: {
  value: { skill_ids?: string[]; document_ids?: string[]; memory?: string[] };
  catalog: AgentCatalog | null;
  onChange: (patch: { skill_ids?: string[]; document_ids?: string[]; memory?: string[] }) => void;
  disabled?: boolean;
}) {
  const { language } = useI18n();
  const { documents, documentsLoading } = useWorkspace();
  const vi = language === 'vi';
  const labels: Record<string, string> = { explain: 'Giải thích', research: 'Phân tích bằng chứng', plan: 'Lập kế hoạch học', review: 'Kiểm tra và phản biện' };
  return <div className="space-y-4" data-agent-resources>
    <fieldset disabled={disabled} className="space-y-2"><legend className="mb-2 text-xs text-muted-foreground">{vi ? 'Kỹ năng' : 'Skills'}</legend>
      {catalog?.skills?.map(skill => <label key={skill.id} title={skill.description} className="flex min-w-0 items-start gap-2 text-sm"><input type="checkbox" checked={value.skill_ids?.includes(skill.id) ?? false} disabled={!value.skill_ids?.includes(skill.id) && (value.skill_ids?.length ?? 0) >= 16} onChange={event => onChange({ skill_ids: event.target.checked ? [...value.skill_ids ?? [], skill.id] : value.skill_ids?.filter(id => id !== skill.id) })} /><span className="min-w-0 break-words">{vi ? labels[skill.id] || skill.name : skill.name}<span className="ml-2 text-[10px] text-muted-foreground">SKILL.md</span></span></label>)}
      {(value.skill_ids ?? []).filter(id => !catalog?.skills?.some(skill => skill.id === id)).map(id => <label key={id} className="flex min-w-0 gap-2 text-xs text-muted-foreground"><input type="checkbox" checked onChange={() => onChange({ skill_ids: value.skill_ids?.filter(item => item !== id) })} /><span className="break-all">{vi ? 'Skill không có trong danh sách' : 'Skill not listed'}: {id}</span></label>)}
    </fieldset>
    <fieldset disabled={disabled} className="space-y-2"><legend className="mb-2 text-xs text-muted-foreground">{vi ? 'Học liệu được gắn' : 'Bound documents'}</legend>
      {documentsLoading && <p className="text-xs text-muted-foreground">{vi ? 'Đang tải học liệu…' : 'Loading documents…'}</p>}
      <div className="max-h-48 overflow-y-auto space-y-2">{documents.map(doc => <label key={doc.id} className="flex min-w-0 items-start gap-2 text-xs"><input type="checkbox" checked={value.document_ids?.includes(doc.id) ?? false} onChange={event => onChange({ document_ids: event.target.checked ? [...value.document_ids ?? [], doc.id] : value.document_ids?.filter(id => id !== doc.id) })} /><span className="min-w-0 break-words">{doc.title}</span></label>)}</div>
      {!documentsLoading && documents.length === 0 && <p className="text-xs text-muted-foreground">{vi ? 'Chưa có học liệu.' : 'No documents.'}</p>}
      {(value.document_ids ?? []).filter(id => !documents.some(doc => doc.id === id)).map(id => <label key={id} className="flex gap-2 text-xs text-muted-foreground"><input type="checkbox" checked onChange={() => onChange({ document_ids: value.document_ids?.filter(item => item !== id) })} /><span className="break-all">{id}</span></label>)}
    </fieldset>
    <section className="space-y-2"><div className="flex items-center justify-between"><h4 className="text-xs font-normal text-muted-foreground">{vi ? 'Bộ nhớ đã lưu' : 'Saved memory'}</h4><button type="button" className="workspace-icon-button" disabled={disabled || (value.memory?.length ?? 0) >= 20} title={vi ? 'Thêm bộ nhớ' : 'Add memory'} aria-label={vi ? 'Thêm bộ nhớ' : 'Add memory'} onClick={() => onChange({ memory: [...value.memory ?? [], ''] })}><Plus size={14} /></button></div>
      {(value.memory ?? []).map((text, index) => <div key={index} className="flex items-start gap-1"><textarea aria-label={`${vi ? 'Bộ nhớ' : 'Memory'} ${index + 1}`} rows={2} maxLength={2000} disabled={disabled} className="min-w-0 flex-1 rounded-md border border-border bg-background p-2 text-xs" value={text} onChange={event => onChange({ memory: value.memory?.map((old, n) => n === index ? event.target.value : old) })} /><button type="button" className="workspace-icon-button" disabled={disabled} aria-label={`${vi ? 'Xóa bộ nhớ' : 'Delete memory'} ${index + 1}`} title={vi ? 'Xóa bộ nhớ' : 'Delete memory'} onClick={() => onChange({ memory: value.memory?.filter((_, n) => n !== index) })}><Trash2 size={14} /></button></div>)}
    </section>
  </div>;
}
