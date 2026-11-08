import test from 'node:test';
import assert from 'node:assert/strict';
import { artifactLearningState, learningArtifactTypes, cardNeedsReview, learningActivityDays, learningAttempts, localLearningDate } from './learningProgress.ts';
import { learningSurface, learningSurfaces, learningPage } from './learningLibrary.ts';
import { closeLearningTab, learningTab, learningTabParams, requestedLearningTab } from './learningTabs.ts';
import { notebookStudySource, notebookStudyTypes, studyRunLearningUrl } from './notebookStudy.ts';
import { conceptAssessment, learnerProfileAnalysis } from './learnerProfileAnalysis.ts';

test('profile analysis separates limited evidence from review and positive signals', () => {
  const base = { concept_key: 'topic', title: 'Topic', attempts: 3, source_ids: ['source'], confidence: .6, mastery: .4 };
  const profile = { user_id: 'user', workspace_id: 'ws', goals: [], profile_confidence: .6, generated_at: '', concepts: [
    { ...base, concept_key: 'uncertain', confidence: .2, mastery: .95 },
    { ...base, concept_key: 'review' },
    { ...base, concept_key: 'positive', mastery: .8 },
  ] };
  const analysis = learnerProfileAnalysis(profile);
  assert.equal(analysis.observedCount, 3);
  for (const [key, concept] of [['needsEvidence', 'uncertain'], ['reviewTopic', 'review'], ['positiveEvidence', 'positive']] as const) {
    assert.deepEqual(analysis[key].map(item => item.concept_key), [concept]);
    assert.equal(conceptAssessment(analysis[key][0]), key);
  }
});

test('profile assessment requires repeated practice and traceable sources', () => {
  const base = { concept_key: 'topic', title: 'Topic', attempts: 3, source_ids: ['source'], confidence: .9, mastery: .95 };
  assert.equal(conceptAssessment({ ...base, attempts: 1 }), 'needsEvidence');
  assert.equal(conceptAssessment({ ...base, source_ids: [] }), 'needsEvidence');
  assert.equal(conceptAssessment(base), 'positiveEvidence');
});

test('profile analysis does not treat goals or invalid and unpracticed scores as evidence', () => {
  const base = { concept_key: 'topic', title: 'Topic', attempts: 3, source_ids: [], confidence: .6, mastery: .4 };
  const profile = { user_id: 'user', workspace_id: 'ws', goals: [{ id: 'goal', title: 'I already know everything', available_minutes_per_day: 60 }], profile_confidence: 1, generated_at: '', concepts: [
    { ...base, attempts: 0 }, { ...base, attempts: 1.5 }, { ...base, mastery: NaN }, { ...base, confidence: 2 }, { ...base, mastery: -1 },
  ] };
  assert.deepEqual(learnerProfileAnalysis(profile), { observedCount: 0, needsEvidence: [], reviewTopic: [], positiveEvidence: [] });
  assert.equal(profile.concepts.length, 5);
  assert.equal(learnerProfileAnalysis({ ...profile, concepts: [] }).observedCount, 0);
});

test('notebook tasks cover all study types and never truncate page source', () => {
  assert.equal(new Set(notebookStudyTypes).size, 16);
  assert.equal(notebookStudySource(' # Page\n\nBody '), '# Page\n\nBody');
  assert.equal(notebookStudySource('a'.repeat(60000)).length, 60000);
  assert.throws(() => notebookStudySource(' '), /empty/);
  assert.throws(() => notebookStudySource('a'.repeat(60001)), /source-size/);
});

test('notebook run links resolve quiz, deck and artifact only after server completion', () => {
  for (const [kind, parameter] of [['quiz', 'quiz'], ['flashcards', 'deck'], ['artifact', 'artifact']]) {
    const run = { id: 'run', workspaceId: 'workspace', artifactType: kind, status: 'DONE' as const, result: { kind, output_id: 'output' } };
    const params = new URL(studyRunLearningUrl(run), 'http://local').searchParams;
    assert.equal(params.get(parameter), 'output'); assert.equal(params.get('workspace_id'), 'workspace'); assert.equal(params.has('study'), false);
    assert.equal(new URL(studyRunLearningUrl({ ...run, status: 'ERROR' }), 'http://local').searchParams.get('run'), 'run');
  }
});

test('learning tabs separate result types and preserve unrelated query context', () => {
  const quiz = learningTab({ id: 'same', kind: 'quiz' });
  const artifact = learningTab({ id: 'same', kind: 'summary' });
  assert.notEqual(quiz.key, artifact.key);
  const params = learningTabParams(new URLSearchParams('artifact=old&study=1&workspace_id=ws&run=done'), quiz);
  assert.equal(params.get('study'), '1'); assert.equal(params.get('workspace_id'), 'ws');
  assert.equal(params.has('artifact'), false); assert.equal(params.has('run'), false);
  assert.deepEqual(requestedLearningTab(params), quiz);
  assert.equal(requestedLearningTab(learningTabParams(params, null)), null);
});

test('closing learning tabs preserves inactive selection and chooses adjacent active tab', () => {
  const tabs = ['one', 'two', 'three'].map(id => learningTab({ id, kind: 'summary' }));
  assert.equal(closeLearningTab(tabs, tabs[0].key, tabs[1].key).active?.id, 'two');
  assert.equal(closeLearningTab(tabs, tabs[1].key, tabs[1].key).active?.id, 'three');
  assert.equal(closeLearningTab(tabs, tabs[2].key, tabs[2].key).active?.id, 'two');
  assert.deepEqual(closeLearningTab([tabs[0]], tabs[0].key, tabs[0].key), { tabs: [], active: null });
});

test('compact learning keeps all saved activities in practice and retires books and reading surfaces', () => {
  const counts = { practice: 0 };
  for (const kind of ['quiz', 'flashcards', ...learningArtifactTypes]) counts[learningSurface(kind)]++;
  assert.deepEqual(counts, { practice: 16 });
  assert.deepEqual(learningSurfaces, ['practice']);
  assert.equal(learningPage('/learning'), 'home');
  assert.equal(learningPage('/learning/new'), 'home');
  assert.equal(learningPage('/learning/mastery'), 'home');
  assert.equal(learningPage('/learning/books'), 'home');
  assert.equal(learningPage('/learning/reading'), 'home');
  assert.equal(learningPage('/learning/not-an-api'), 'home');
});

test('learning catalogue covers fourteen artifacts plus quiz and cards', () => {
  assert.equal(new Set(learningArtifactTypes).size + 2, 16);
  for (const type of ['mock_exam', 'case_study', 'faq', 'study_plan', 'exam_outline', 'audio_script', 'five_min_lesson']) assert.ok(learningArtifactTypes.includes(type as typeof learningArtifactTypes[number]));
});

test('generation and empty or false checkboxes never claim completion', () => {
  assert.equal(artifactLearningState({}).state, 'not_started');
  assert.equal(artifactLearningState({ learningProgress: { completed_tasks: { first: false } } }).state, 'not_started');
  assert.equal(artifactLearningState({ progressUpdatedAt: '2026-01-01' }).state, 'in_progress');
});

test('saved responses, plans, outlines and criteria count only actual work', () => {
  const state = artifactLearningState({ learningProgress: { answers: { one: 'Answer', two: ' ', three: false }, completed_tasks: { one: true, two: false }, checked_criteria: { one: true }, mastered_topics: { two: true }, response: 'Case response' } });
  assert.equal(state.state, 'in_progress'); assert.equal(state.checked, 3); assert.equal(state.answered, 2);
});

test('submission or explicit study confirmation is not an assessed score', () => {
  const submitted = artifactLearningState({ learningProgress: { submitted: true } });
  assert.equal(submitted.state, 'completed'); assert.equal(submitted.selfReported, false);
  const studied = artifactLearningState({ studyStatus: { status: 'completed', updated_at: '2026-01-03' }, progressUpdatedAt: '2026-01-01' });
  assert.equal(studied.state, 'completed'); assert.equal(studied.observedAt, '2026-01-03');
  assert.equal('score' in studied, false);
});

test('future and malformed timestamps do not become learning activity', () => {
  assert.equal(artifactLearningState({ progressUpdatedAt: 'invalid', studyStatus: { updated_at: '2999-01-01' } }).observedAt, undefined);
});

test('no attempts means no observed score, not a zero mastery estimate', () => {
  assert.deepEqual(learningAttempts(), []);
  assert.deepEqual(learningAttempts({ attempts: null }), []);
});
test('attempts use recorded marks and support both timestamp spellings', () => {
  const rows = learningAttempts({ attempts: [
    { score: 3, total: 4, percentage: 100, completed_at: '2026-11-02T09:00:00Z' },
    { score: 0, total: 4, completedAt: '2026-11-01T09:00:00Z' },
  ] });
  assert.deepEqual(rows.map(row => row.percentage), [75, 0]);
});
test('invalid, impossible and corrupt attempts are excluded', () => {
  assert.deepEqual(learningAttempts({ attempts: [null, 'bad', {},
    { score: 1, total: 0, completed_at: '2026-11-02' },
    { score: 5, total: 4, completed_at: '2026-11-02' },
    { score: -1, total: 4, completed_at: '2026-11-02' },
    { score: 'bad', total: 4, completed_at: '2026-11-02' },
    { score: 2, total: 4, completed_at: 'invalid' },
  ] }), []);
});
test('ninety-day activity retains every day, including former decimated days', () => {
  const now = new Date(2026, 10, 2, 12);
  const dates = Array.from({ length: 90 }, (_, index) => {
    const date = new Date(now);
    date.setDate(date.getDate() - index);
    return date.toISOString();
  });
  const result = learningActivityDays(dates, 90, now);
  assert.equal(result.length, 90);
  assert.equal(result.reduce((sum, day) => sum + day.activity, 0), 90);
  assert.ok(result.every(day => day.activity === 1));
});
test('activity window ignores invalid, future and out-of-window records', () => {
  const now = new Date(2026, 10, 2, 12);
  const result = learningActivityDays(['invalid', new Date(2026, 10, 2, 13).toISOString(), new Date(2026, 9, 1).toISOString(), now.toISOString()], 7, now);
  assert.equal(result.reduce((sum, day) => sum + day.activity, 0), 1);
  assert.equal(localLearningDate('invalid'), '');
});
test('review due respects actual schedule, including undated review cards', () => {
  const now = new Date('2026-11-02T12:00:00Z').getTime();
  assert.equal(cardNeedsReview({ status: 'review' }, now), true);
  assert.equal(cardNeedsReview({ status: 'known' }, now), false);
  assert.equal(cardNeedsReview({ nextReviewAt: 'invalid' }, now), false);
  assert.equal(cardNeedsReview({ nextReviewAt: '2026-11-03' }, now), false);
  assert.equal(cardNeedsReview({ nextReviewAt: '2026-11-01' }, now), true);
});
