import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, Loader2, RotateCcw } from 'lucide-react';
import { apiClient, type StudyArtifact } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS } from '@/lib/queryClient';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import type { ArtifactProgress, ArtifactRenderPayload } from './ArtifactViewer';
import './artifactViewer.css';

const ArtifactViewer = lazy(() => import('./ArtifactViewer').then(module => ({ default: module.ArtifactViewer })));

export function LearningArtifactPractice({ artifactId, workspaceId, userId, onSaved, actionsHost, onTitle }: {
  artifactId: string; workspaceId: string; userId: string; onSaved: () => void;
  actionsHost?: HTMLElement | null;
  onTitle?: (id: string, title: string) => void;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const client = useQueryClient();
  const key = ['learning-artifact', workspaceId, userId, artifactId];
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const alive = useRef(false);
  const busy = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const query = useQuery({ queryKey: key, queryFn: async () => {
    const result = await apiClient.getStudyArtifact(artifactId);
    if (result.workspaceId !== workspaceId) throw new Error('Workspace mismatch');
    return result;
  } });
  const artifact = query.data;
  useEffect(() => { if (artifact) onTitle?.(artifact.id, artifact.title); }, [artifact, onTitle]);
  const persist = async (request: () => Promise<StudyArtifact>) => {
    if (busy.current) throw new Error('Save already in progress');
    busy.current = true; setSaving(true); setError('');
    const generation = sessionGeneration();
    try {
      const updated = await request();
      if (!alive.current || !isCurrentSession(generation) || localStorage.getItem('currentWorkspaceId') !== workspaceId) return;
      if (updated.workspaceId !== workspaceId) throw new Error('Workspace mismatch');
      client.setQueryData(key, updated);
      void client.invalidateQueries({ queryKey: QUERY_KEYS.transformations(workspaceId), exact: true });
      onSaved();
    } catch (failure) {
      if (alive.current && isCurrentSession(generation)) setError(vi ? 'Chưa lưu được tiến độ. Hãy thử lại.' : 'Progress not saved. Please retry.');
      throw failure;
    } finally { busy.current = false; if (alive.current) setSaving(false); }
  };
  if (query.isPending) return <p role="status" className="learning-empty-inline"><Loader2 size={16} className="animate-spin" /></p>;
  if (query.isError || !artifact) return <div role="alert" className="learning-empty"><p>{vi ? 'Không mở được bài học.' : 'Could not open this activity.'}</p><button className="learning-secondary" onClick={() => void query.refetch()}>{vi ? 'Thử lại' : 'Retry'}</button></div>;
  const completed = artifact.meta?.study_status?.status === 'completed';
  const completionAction = <button type="button" className="learning-secondary" data-learning-mark-complete disabled={saving} aria-pressed={completed} onClick={() => void persist(() => apiClient.markStudyArtifact(artifactId, completed ? 'in_progress' : 'completed')).catch(() => {})}>
      {saving ? <Loader2 size={14} className="animate-spin" /> : completed ? <RotateCcw size={14} /> : <Check size={14} />}{completed ? (vi ? 'Học lại' : 'Study again') : (vi ? 'Đánh dấu đã học' : 'Mark studied')}
    </button>;
  return <section className="learning-artifact" data-learning-artifact={artifactId}>
    {actionsHost === undefined ? <header><h2 title={artifact.title}>{artifact.title}</h2>{completionAction}</header> : actionsHost && createPortal(completionAction, actionsHost)}
    {error && <p role="alert" className="learning-data-alert">{error}</p>}
    <Suspense fallback={<p className="learning-empty-inline" role="status">{vi ? 'Đang mở…' : 'Opening…'}</p>}><ArtifactViewer artifactId={artifact.id} artifactType={artifact.artifactType} title={artifact.title} content={artifact.contentMarkdown}
      payload={artifact.meta?.render_payload as ArtifactRenderPayload | undefined} outputLanguage={artifact.meta?.output_language}
      sourceChunks={artifact.sourceChunks} showSources={false} initialProgress={artifact.meta?.learning_progress as ArtifactProgress | undefined}
      onProgress={progress => persist(() => apiClient.updateStudyArtifactProgress(artifactId, progress))} /></Suspense>
  </section>;
}
