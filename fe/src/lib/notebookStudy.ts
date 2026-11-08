import type { StudyTransformationRun } from './api';

export const notebookStudyTypes = ['summary', 'study_guide', 'key_concepts', 'faq', 'quiz', 'flashcards', 'mock_exam', 'case_study', 'mind_map', 'canvas_board', 'compare_sources', 'annotated_reading', 'study_plan', 'audio_script', 'exam_outline', 'five_min_lesson'] as const;
export type NotebookStudyType = typeof notebookStudyTypes[number];

export function notebookStudySource(markdown: string): string {
  const source = markdown.trim();
  if (!source) throw new Error('empty');
  if (source.length > 60000) throw new Error('source-size');
  return source;
}

export function studyRunLearningUrl(run: Pick<StudyTransformationRun, 'id' | 'workspaceId' | 'artifactType' | 'status' | 'result'>) {
  const params = new URLSearchParams({ workspace_id: run.workspaceId });
  if (run.status === 'DONE' && typeof run.result?.output_id === 'string' && run.result.output_id) {
    const parameter = run.result.kind === 'quiz' ? 'quiz' : run.result.kind === 'flashcards' ? 'deck' : 'artifact';
    params.set(parameter, run.result.output_id); params.set('type', run.artifactType);
  } else { params.set('study', '1'); params.set('run', run.id); params.set('tab', run.artifactType); }
  return `/learning?${params}`;
}
