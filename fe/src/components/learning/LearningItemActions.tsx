import { useEffect, useRef, useState } from 'react';
import { Check, Download, Loader2, NotebookPen, RotateCcw, Trash2 } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { apiClient } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import type { StudyActivity } from '@/lib/workspaceStudy';

export function LearningItemActions({ activity, workspaceId, studied, onChanged, onDeleted }: {
  activity: StudyActivity; workspaceId: string; studied: boolean;
  onChanged: () => void; onDeleted: () => void;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const client = useQueryClient();
  const [busy, setBusy] = useState<'download' | 'delete' | 'mark' | 'notebook' | null>(null);
  const [notebookSaved, setNotebookSaved] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [error, setError] = useState('');
  const [progress, setProgress] = useState<number | null>(null);
  const mounted = useRef(false), running = useRef(false);
  const callbacks = useRef({ onChanged, onDeleted }); callbacks.current = { onChanged, onDeleted };
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const artifact = activity.kind !== 'quiz' && activity.kind !== 'flashcards';
  const execute = async (operation: 'download' | 'delete' | 'mark' | 'notebook') => {
    if (running.current) return;
    running.current = true; setBusy(operation); setError(''); setProgress(null);
    const generation = sessionGeneration();
    const valid = () => mounted.current && isCurrentSession(generation) && localStorage.getItem('currentWorkspaceId') === workspaceId;
    try {
      if (operation === 'download') {
        const output = artifact ? await apiClient.downloadStudyArtifact(activity.id, status => { if (valid()) setProgress(status.progress); })
          : await (activity.kind === 'quiz' ? apiClient.getStudyQuiz(activity.id) : apiClient.getStudyFlashcards(activity.id)).then(item => {
            if (item.workspaceId !== workspaceId) throw new Error('Workspace mismatch');
            return { blob: new Blob([JSON.stringify(item, null, 2)], { type: 'application/json;charset=utf-8' }), filename: `${activity.title || activity.kind}.json` };
          });
        if (!valid()) return;
        const url = URL.createObjectURL(output.blob), link = document.createElement('a');
        link.href = url; link.download = output.filename.replace(/[\\/:*?"<>|]+/g, '-');
        document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url);
      } else if (operation === 'notebook') {
        const item = artifact ? await apiClient.getStudyArtifact(activity.id) : activity.kind === 'quiz' ? await apiClient.getStudyQuiz(activity.id) : await apiClient.getStudyFlashcards(activity.id);
        if (item.workspaceId !== workspaceId) throw new Error('Workspace mismatch');
        if (!valid()) return;
        const content = 'questions' in item ? item.questions.map((question, index) => `## ${index + 1}. ${question.question}\n\n${question.options[question.correctIndex] || ''}\n\n${question.explanation || ''}`).join('\n\n')
          : 'cards' in item ? item.cards.map((card, index) => `## ${index + 1}. ${card.front}\n\n${card.back}`).join('\n\n') : item.contentMarkdown;
        await apiClient.saveStudyOutputToNotebook({ workspaceId, outputKind: artifact ? 'artifact' : activity.kind === 'quiz' ? 'quiz' : 'flashcards', outputId: activity.id, title: item.title, content });
        if (valid()) { setNotebookSaved(true); void client.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId] }); }
      } else if (operation === 'delete') {
        await (artifact ? apiClient.deleteStudyArtifact(activity.id) : activity.kind === 'quiz' ? apiClient.deleteStudyQuiz(activity.id) : apiClient.deleteStudyFlashcards(activity.id));
        if (valid()) { setConfirm(false); callbacks.current.onDeleted(); }
      } else {
        if (!artifact) return;
        await apiClient.markStudyArtifact(activity.id, studied ? 'in_progress' : 'completed');
        if (valid()) callbacks.current.onChanged();
      }
    } catch {
      if (valid()) setError(vi ? 'Chưa thực hiện được. Vui lòng thử lại.' : 'Action failed. Please retry.');
    } finally {
      running.current = false;
      if (valid()) { setBusy(null); setProgress(null); }
    }
  };
  const downloadLabel = vi ? 'Tải xuống' : 'Download';
  const deleteLabel = vi ? 'Xóa bài' : 'Delete activity';
  const markLabel = studied ? (vi ? 'Học lại' : 'Study again') : (vi ? 'Đánh dấu đã học' : 'Mark studied');
  const notebookLabel = notebookSaved ? (vi ? 'Đã lưu vào Sổ tay' : 'Saved to Notebook') : (vi ? 'Lưu vào Sổ tay' : 'Save to Notebook');
  return <div className="learning-item-tools">
    <div className="learning-item-actions" data-learning-item-actions>
      <button type="button" className="workspace-icon-button" data-learning-item-notebook aria-label={notebookLabel} title={notebookLabel} disabled={Boolean(busy) || notebookSaved} onClick={() => void execute('notebook')}>{busy === 'notebook' ? <Loader2 size={14} className="animate-spin" /> : <NotebookPen size={14} />}</button>
      {artifact && <button type="button" className="workspace-icon-button" data-learning-item-mark aria-label={markLabel} title={markLabel} aria-pressed={studied} disabled={Boolean(busy)} onClick={() => void execute('mark')}>{busy === 'mark' ? <Loader2 size={14} className="animate-spin" /> : studied ? <RotateCcw size={14} /> : <Check size={14} />}</button>}
      <button type="button" className="workspace-icon-button" data-learning-item-download aria-label={downloadLabel} title={downloadLabel} disabled={Boolean(busy)} onClick={() => void execute('download')}>{busy === 'download' ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}</button>
      <Popover open={confirm} onOpenChange={value => { if (!busy) setConfirm(value); }}><PopoverTrigger asChild><button type="button" className="workspace-icon-button" data-learning-item-delete aria-label={deleteLabel} title={deleteLabel} disabled={Boolean(busy)}><Trash2 size={14} /></button></PopoverTrigger>
        <PopoverContent align="end" collisionPadding={12} className="learning-delete-confirm" data-learning-delete-confirm>
          <h3>{vi ? 'Xóa bài này?' : 'Delete this activity?'}</h3><p>{activity.title}</p><p>{vi ? 'Xóa kết quả và bài làm đã lưu, không xóa học liệu gốc. Không thể hoàn tác.' : 'Deletes this output and its saved work, not the original sources. This cannot be undone.'}</p>
          <div><button type="button" disabled={Boolean(busy)} onClick={() => setConfirm(false)}>{vi ? 'Hủy' : 'Cancel'}</button><button type="button" data-learning-confirm-delete disabled={Boolean(busy)} onClick={() => void execute('delete')}>{busy === 'delete' ? <Loader2 size={14} className="animate-spin" /> : <Trash2 size={14} />}{vi ? 'Xóa' : 'Delete'}</button></div>
        </PopoverContent></Popover>
    </div>
    {busy === 'download' && <span role="status">{vi ? 'Đang tải' : 'Downloading'}{progress !== null ? ` ${Math.round(progress)}%` : '…'}</span>}
    {error && <p role="alert">{error}</p>}
  </div>;
}
