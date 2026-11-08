import type { StudyActivity } from './workspaceStudy';

export type LearningTab = StudyActivity & { parameter: 'quiz' | 'deck' | 'artifact'; key: string };

export function learningTab(activity: StudyActivity): LearningTab {
  const parameter = activity.kind === 'quiz' ? 'quiz' : activity.kind === 'flashcards' ? 'deck' : 'artifact';
  return { ...activity, parameter, key: `${parameter}-${activity.id}` };
}

export function requestedLearningTab(params: URLSearchParams): LearningTab | null {
  for (const parameter of ['artifact', 'quiz', 'deck'] as const) {
    const id = params.get(parameter);
    if (id) return learningTab({ id, kind: parameter === 'quiz' ? 'quiz' : parameter === 'deck' ? 'flashcards' : params.get('type') || 'artifact' });
  }
  return null;
}

export function learningTabParams(params: URLSearchParams, tab: LearningTab | null): URLSearchParams {
  const next = new URLSearchParams(params);
  for (const key of ['quiz', 'deck', 'artifact', 'type', 'run', 'tab']) next.delete(key);
  if (tab) { next.set(tab.parameter, tab.id); next.set('type', tab.kind); }
  return next;
}

export function closeLearningTab(tabs: LearningTab[], key: string, activeKey: string | null) {
  const index = tabs.findIndex(tab => tab.key === key);
  const remaining = tabs.filter(tab => tab.key !== key);
  const active = key === activeKey ? remaining[Math.min(Math.max(index, 0), remaining.length - 1)] || null
    : remaining.find(tab => tab.key === activeKey) || null;
  return { tabs: remaining, active };
}
