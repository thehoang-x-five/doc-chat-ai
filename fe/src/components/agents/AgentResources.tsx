import { Plus, Trash2 } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import type { AgentCatalog } from '@/lib/agentsApi';
import { AgentMultiSelect } from './AgentMultiSelect';
import type { ReactNode } from 'react';

export function AgentResources({ value, catalog, onChange, disabled = false, afterDocuments }: {
  value: { skill_ids?: string[]; document_ids?: string[]; memory?: string[] };
  catalog: AgentCatalog | null;
  onChange: (patch: { skill_ids?: string[]; document_ids?: string[]; memory?: string[] }) => void;
  disabled?: boolean;
  afterDocuments?: ReactNode;
}) {
  const { language } = useI18n();
  const { documents, documentsLoading } = useWorkspace();
  const vi = language === 'vi';
  const labels: Record<string, string> = { explain: 'Giải thích', research: 'Phân tích bằng chứng', plan: 'Lập kế hoạch học', review: 'Kiểm tra và phản biện' };
  const skills = [...(catalog?.skills ?? []).map(skill => ({ id: skill.id, label: vi ? labels[skill.id] || skill.name : skill.name, description: skill.description || 'SKILL.md' })),
    ...(value.skill_ids ?? []).filter(id => !catalog?.skills?.some(skill => skill.id === id)).map(id => ({ id, label: id, description: vi ? 'Skill không còn trong danh mục' : 'Skill is no longer listed' }))];
  const sources = [...documents.map(doc => ({ id: doc.id, label: doc.title })),
    ...(value.document_ids ?? []).filter(id => !documents.some(doc => doc.id === id)).map(id => ({ id, label: id, description: vi ? 'Học liệu không còn trong danh mục' : 'Source is no longer listed' }))];
  return <div className="space-y-4" data-agent-resources>
    <AgentMultiSelect label={vi ? 'Kỹ năng' : 'Skills'} options={skills} value={value.skill_ids ?? []} max={16} disabled={disabled}
      emptyLabel={vi ? 'Chưa chọn kỹ năng' : 'No skills selected'} onChange={skill_ids => onChange({ skill_ids })} />
    <AgentMultiSelect label={vi ? 'Học liệu được gắn' : 'Bound documents'} options={sources} value={value.document_ids ?? []} disabled={disabled || documentsLoading}
      emptyLabel={documentsLoading ? (vi ? 'Đang tải học liệu…' : 'Loading documents…') : (vi ? 'Chưa chọn học liệu' : 'No documents selected')} onChange={document_ids => onChange({ document_ids })} />
    {afterDocuments}
    <section className="space-y-2"><div className="flex items-center justify-between"><h4 className="text-xs font-normal text-muted-foreground">{vi ? 'Bộ nhớ đã lưu' : 'Saved memory'}</h4><button type="button" className="workspace-icon-button" disabled={disabled || (value.memory?.length ?? 0) >= 20} title={vi ? 'Thêm bộ nhớ' : 'Add memory'} aria-label={vi ? 'Thêm bộ nhớ' : 'Add memory'} onClick={() => onChange({ memory: [...value.memory ?? [], ''] })}><Plus size={14} /></button></div>
      {(value.memory ?? []).map((text, index) => <div key={index} className="flex items-start gap-1"><textarea aria-label={`${vi ? 'Bộ nhớ' : 'Memory'} ${index + 1}`} rows={2} maxLength={2000} disabled={disabled} className="min-w-0 flex-1 rounded-md border border-border bg-background p-2 text-xs" value={text} onChange={event => onChange({ memory: value.memory?.map((old, n) => n === index ? event.target.value : old) })} /><button type="button" className="workspace-icon-button" disabled={disabled} aria-label={`${vi ? 'Xóa bộ nhớ' : 'Delete memory'} ${index + 1}`} title={vi ? 'Xóa bộ nhớ' : 'Delete memory'} onClick={() => onChange({ memory: value.memory?.filter((_, n) => n !== index) })}><Trash2 size={14} /></button></div>)}
    </section>
  </div>;
}
