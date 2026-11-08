export type LearningAttempt = { score: number; total: number; percentage: number; completedAt: string };

export const learningArtifactTypes = ['summary', 'study_guide', 'key_concepts', 'faq', 'mock_exam', 'case_study', 'mind_map', 'canvas_board', 'compare_sources', 'annotated_reading', 'study_plan', 'audio_script', 'exam_outline', 'five_min_lesson'] as const;
export type LearningArtifactType = typeof learningArtifactTypes[number];

export function artifactLearningState(item: {
  learningProgress?: Record<string, unknown>;
  progressUpdatedAt?: string;
  studyStatus?: { status?: string; updated_at?: string };
}) {
  const progress = item.learningProgress || {};
  const values = (value: unknown) => value && typeof value === 'object' && !Array.isArray(value) ? Object.values(value) : [];
  const checked = ['completed_tasks', 'mastered_topics', 'checked_criteria'].reduce((count, key) => count + values(progress[key]).filter(value => value === true).length, 0);
  const answered = values(progress.answers).filter(value => typeof value === 'string' && value.trim()).length + (typeof progress.response === 'string' && progress.response.trim() ? 1 : 0);
  const validTime = (value: unknown) => typeof value === 'string' && Number.isFinite(Date.parse(value)) && Date.parse(value) <= Date.now() ? value : undefined;
  const timestamps = [validTime(item.studyStatus?.updated_at), validTime(item.progressUpdatedAt)].filter((value): value is string => Boolean(value));
  const observedAt = timestamps.sort((a, b) => Date.parse(b) - Date.parse(a))[0];
  const completed = item.studyStatus?.status === 'completed' || progress.submitted === true;
  const started = completed || Boolean(observedAt) || checked > 0 || answered > 0 || item.studyStatus?.status === 'in_progress';
  return { state: completed ? 'completed' : started ? 'in_progress' : 'not_started', checked, answered, observedAt, submitted: progress.submitted === true, selfReported: item.studyStatus?.status === 'completed' } as const;
}

export function learningAttempts(meta?: Record<string, unknown> | null): LearningAttempt[] {
  if (!Array.isArray(meta?.attempts)) return [];
  return meta.attempts.flatMap((value: unknown) => {
    if (!value || typeof value !== 'object') return [];
    const item = value as Record<string, unknown>;
    const completedAt = String(item.completed_at || item.completedAt || '');
    const score = Number(item.score);
    const total = Number(item.total);
    if (!Number.isFinite(score) || !Number.isFinite(total) || total <= 0 || score < 0 || score > total
      || !completedAt || !Number.isFinite(new Date(completedAt).getTime())) return [];
    // Use the recorded earned/possible marks, not an unvalidated cached percentage.
    return [{ score, total, percentage: score / total * 100, completedAt }];
  });
}

export function localLearningDate(value: string | Date): string {
  const date = value instanceof Date ? value : new Date(value);
  if (!Number.isFinite(date.getTime())) return '';
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
}

export function learningActivityDays(timestamps: string[], days: number, now = new Date()) {
  const start = new Date(now);
  start.setHours(0, 0, 0, 0);
  start.setDate(start.getDate() - days + 1);
  const result = Array.from({ length: days }, (_, index) => {
    const date = new Date(start);
    date.setDate(date.getDate() + index);
    return { date, key: localLearningDate(date), activity: 0 };
  });
  const byDay = new Map(result.map(day => [day.key, day]));
  for (const timestamp of timestamps) {
    const time = new Date(timestamp).getTime();
    if (!Number.isFinite(time) || time > now.getTime()) continue;
    const day = byDay.get(localLearningDate(timestamp));
    if (day) day.activity++;
  }
  return result;
}

export function cardNeedsReview(card: { status?: string; nextReviewAt?: string | null }, now = Date.now()) {
  if (!card.nextReviewAt) return card.status === 'review';
  const due = new Date(card.nextReviewAt).getTime();
  return Number.isFinite(due) && due <= now;
}
