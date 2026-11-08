import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Layers3,
  Loader2,
  RefreshCw,
  RotateCcw,
  Target,
} from 'lucide-react';
import {
  apiClient,
  type StudyFlashcard,
  type StudyFlashcardDeck,
  type StudyQuizSet,
} from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

type ReviewMode = 'flashcards' | 'quiz';

interface LearningReviewPanelProps {
  panelId?: string;
  quizzes: StudyQuizSet[];
  decks: StudyFlashcardDeck[];
  initialMode?: ReviewMode;
  initialDeckId?: string | null;
  initialQuizId?: string | null;
  onQuizUpdated: (quiz: StudyQuizSet) => void;
  onDeckUpdated: (deck: StudyFlashcardDeck) => void;
}

const isCardDue = (card: StudyFlashcard) => {
  if (card.status === 'review' && !card.nextReviewAt) return true;
  if (!card.nextReviewAt) return false;
  const dueAt = new Date(card.nextReviewAt).getTime();
  return Number.isFinite(dueAt) && dueAt <= Date.now();
};

function ReviewItemPopover({
  label,
  value,
  items,
  onChange,
  disabled = false,
}: {
  label: string;
  value: string;
  items: Array<{ value: string; label: string }>;
  onChange: (value: string) => void;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const selectedLabel = items.find((item) => item.value === value)?.label || label;

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          aria-label={label}
          disabled={disabled}
          className="inline-flex h-9 w-full min-w-0 items-center justify-between gap-2 rounded-md border border-border bg-background px-2.5 text-sm transition hover:bg-muted focus:outline-none focus:ring-1 focus:ring-primary/20"
        >
          <span className="truncate">{selectedLabel}</span>
          <ChevronDown className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
        </button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        sideOffset={6}
        className="max-h-72 w-[var(--radix-popover-trigger-width)] overflow-y-auto p-1.5"
      >
        {items.map((item) => (
          <button
            key={item.value}
            type="button"
            onClick={() => {
              onChange(item.value);
              setOpen(false);
            }}
            className={`flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-2 text-left text-sm transition ${
              value === item.value
                ? 'bg-primary/10 font-medium text-primary'
                : 'text-foreground hover:bg-muted'
            }`}
          >
            <span className="min-w-0 flex-1 truncate">{item.label}</span>
            {value === item.value && <Check className="h-3.5 w-3.5 shrink-0" />}
          </button>
        ))}
      </PopoverContent>
    </Popover>
  );
}

export function LearningReviewPanel({
  panelId = 'learning-review',
  quizzes,
  decks,
  initialMode = 'flashcards',
  initialDeckId,
  initialQuizId,
  onQuizUpdated,
  onDeckUpdated,
}: LearningReviewPanelProps) {
  const { t } = useI18n();
  const a = t.analytics;
  const [mode, setMode] = useState<ReviewMode>(initialMode);
  const [selectedDeckId, setSelectedDeckId] = useState<string>('');
  const [selectedQuizId, setSelectedQuizId] = useState<string>('');
  const [activeCardIndex, setActiveCardIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [activeQuestionIndex, setActiveQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [submittedScore, setSubmittedScore] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const quizStartedAt = useRef(Date.now());
  const quizAttempt = useRef<{ fingerprint: string; key: string }>();
  const quizSubmitting = useRef(false);

  const sortedDecks = useMemo(() => [...decks].sort((left, right) => {
    const leftDue = left.cards.filter(isCardDue).length;
    const rightDue = right.cards.filter(isCardDue).length;
    return rightDue - leftDue || new Date(right.updatedAt || right.createdAt).getTime() - new Date(left.updatedAt || left.createdAt).getTime();
  }), [decks]);

  useEffect(() => {
    setMode(initialMode);
  }, [initialMode]);

  useEffect(() => {
    const requested = initialDeckId && decks.some((deck) => deck.id === initialDeckId) ? initialDeckId : null;
    setSelectedDeckId((current) => (
      requested || (current && decks.some((deck) => deck.id === current) ? current : sortedDecks[0]?.id || '')
    ));
  }, [decks, initialDeckId, sortedDecks]);

  useEffect(() => {
    const requested = initialQuizId && quizzes.some((quiz) => quiz.id === initialQuizId) ? initialQuizId : null;
    setSelectedQuizId((current) => (
      requested || (current && quizzes.some((quiz) => quiz.id === current) ? current : quizzes[0]?.id || '')
    ));
  }, [initialQuizId, quizzes]);

  const selectedDeck = decks.find((deck) => deck.id === selectedDeckId);
  const selectedQuiz = quizzes.find((quiz) => quiz.id === selectedQuizId);
  const orderedCards = useMemo(() => {
    if (!selectedDeck) return [];
    return [...selectedDeck.cards].sort((left, right) => Number(isCardDue(right)) - Number(isCardDue(left)));
  }, [selectedDeck]);
  const activeCard = orderedCards[Math.min(activeCardIndex, Math.max(0, orderedCards.length - 1))];
  const activeQuestion = selectedQuiz?.questions[activeQuestionIndex];
  const knownCount = selectedDeck?.cards.filter((card) => card.status === 'known').length || 0;
  const dueCount = selectedDeck?.cards.filter(isCardDue).length || 0;

  const changeMode = (nextMode: ReviewMode) => {
    if (saving || quizSubmitting.current) return;
    setMode(nextMode);
    setError('');
  };

  const changeDeck = (deckId: string) => {
    if (saving || quizSubmitting.current) return;
    setSelectedDeckId(deckId);
    setActiveCardIndex(0);
    setRevealed(false);
    setError('');
  };

  const changeQuiz = (quizId: string) => {
    if (saving || quizSubmitting.current) return;
    quizAttempt.current = undefined;
    setSelectedQuizId(quizId);
    setActiveQuestionIndex(0);
    setAnswers({});
    setSubmittedScore(null);
    setError('');
    quizStartedAt.current = Date.now();
  };

  const markCard = async (status: 'known' | 'review') => {
    if (!selectedDeck || !activeCard || saving) return;
    setSaving(true);
    setError('');
    try {
      const updated = await apiClient.updateStudyFlashcardStatus(selectedDeck.id, activeCard.id, status);
      onDeckUpdated(updated);
      setRevealed(false);
      setActiveCardIndex((current) => Math.min(current + 1, Math.max(0, orderedCards.length - 1)));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : a.reviewUpdateFailed);
    } finally {
      setSaving(false);
    }
  };

  const submitQuiz = async () => {
    if (!selectedQuiz || saving || quizSubmitting.current || submittedScore !== null || Object.keys(answers).length !== selectedQuiz.questions.length) return;
    const selectedAnswers = selectedQuiz.questions.map((_, index) => answers[index] ?? null);
    const fingerprint = JSON.stringify([selectedQuiz.id, selectedAnswers]);
    if (quizAttempt.current?.fingerprint !== fingerprint) {
      quizAttempt.current = { fingerprint, key: crypto.randomUUID() };
    }
    quizSubmitting.current = true;
    setSaving(true);
    setError('');
    try {
      const durationSeconds = Math.max(1, Math.round((Date.now() - quizStartedAt.current) / 1000));
      const updated = await apiClient.recordStudyQuizAttempt(
        selectedQuiz.id,
        selectedAnswers,
        durationSeconds,
        quizAttempt.current.key,
      );
      onQuizUpdated(updated);
      setSubmittedScore(updated.lastScore ?? 0);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : a.reviewUpdateFailed);
    } finally {
      quizSubmitting.current = false;
      setSaving(false);
    }
  };

  const retryQuiz = () => {
    quizAttempt.current = undefined;
    setAnswers({});
    setSubmittedScore(null);
    setActiveQuestionIndex(0);
    setError('');
    quizStartedAt.current = Date.now();
  };

  return (
    <section id={panelId} data-learning-review className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card">
      <div className="flex shrink-0 items-center justify-between gap-3 border-b border-border px-3 py-2.5">
        <div className="min-w-0">
          <h2 className="truncate text-sm font-semibold">{a.continuePractice}</h2>
          <p className="truncate text-xs text-muted-foreground">{a.continuePracticeDesc}</p>
        </div>
        <div className="flex shrink-0 rounded-md border border-border bg-background p-0.5">
          <button
            type="button"
            onClick={() => changeMode('flashcards')}
            className={`inline-flex h-8 items-center gap-1.5 rounded px-2 text-sm font-medium ${mode === 'flashcards' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'}`}
          >
            <Layers3 className="h-3.5 w-3.5" />
            {a.flashcards}
          </button>
          <button
            type="button"
            onClick={() => changeMode('quiz')}
            className={`inline-flex h-8 items-center gap-1.5 rounded px-2 text-sm font-medium ${mode === 'quiz' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'}`}
          >
            <Target className="h-3.5 w-3.5" />
            {a.quizzes}
          </button>
        </div>
      </div>

      {error && <p className="shrink-0 border-b border-destructive/30 bg-destructive/5 px-3 py-2 text-xs text-destructive">{error}</p>}

      {mode === 'flashcards' ? (
        <div className="flex min-h-0 flex-1 flex-col p-3">
          {decks.length ? (
            <>
              <div className="shrink-0">
                <ReviewItemPopover
                  label={a.chooseDeck}
                  value={selectedDeckId}
                  onChange={changeDeck}
                  items={sortedDecks.map((deck) => ({
                    value: deck.id,
                    label: `${deck.title} (${deck.cards.filter(isCardDue).length} ${a.due})`,
                  }))}
                />
              </div>

              <div className="mt-2 flex shrink-0 items-center justify-between gap-3 text-xs text-muted-foreground">
                <span>{knownCount}/{selectedDeck?.cards.length || 0} {a.mastered}</span>
                <span className={dueCount ? 'font-semibold text-amber-500' : ''}>{dueCount} {a.dueNow}</span>
              </div>
              <div className="mt-1.5 h-1.5 shrink-0 overflow-hidden rounded-full bg-muted">
                <div className="h-full bg-emerald-500" style={{ width: `${(knownCount / Math.max(1, selectedDeck?.cards.length || 0)) * 100}%` }} />
              </div>

              {activeCard ? (
                <>
                  <button
                    type="button"
                    onClick={() => setRevealed((current) => !current)}
                    className="mt-3 flex min-h-0 flex-1 flex-col items-center justify-center overflow-y-auto rounded-md border border-border bg-background px-5 py-5 text-center hover:bg-muted/30"
                  >
                    <span className="text-xs font-semibold text-primary">{revealed ? a.answer : a.question}</span>
                    <p className="mt-3 whitespace-pre-line text-base font-semibold leading-relaxed">{revealed ? activeCard.back : activeCard.front}</p>
                    <p className="mt-4 text-xs text-muted-foreground">{revealed ? a.clickForQuestion : a.clickToReveal}</p>
                  </button>

                  <div className="mt-2 grid shrink-0 grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => void markCard('review')}
                      disabled={saving}
                      className="inline-flex h-9 items-center justify-center gap-2 rounded-md border border-border text-sm font-medium hover:bg-muted disabled:opacity-50"
                    >
                      {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
                      {a.reviewAgain}
                    </button>
                    <button
                      type="button"
                      onClick={() => void markCard('known')}
                      disabled={saving}
                      className="inline-flex h-9 items-center justify-center gap-2 rounded-md bg-emerald-600 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <Check className="h-4 w-4" />
                      {a.remembered}
                    </button>
                  </div>
                  <div className="mt-2 flex shrink-0 items-center justify-between">
                    <button
                      type="button"
                      onClick={() => { setActiveCardIndex((current) => Math.max(0, current - 1)); setRevealed(false); }}
                      disabled={activeCardIndex === 0}
                      className="flex h-8 w-8 items-center justify-center rounded-md border border-border hover:bg-muted disabled:opacity-40"
                      title={a.previous}
                    >
                      <ChevronLeft className="h-4 w-4" />
                    </button>
                    <span className="text-xs text-muted-foreground">{activeCardIndex + 1}/{orderedCards.length}</span>
                    <button
                      type="button"
                      onClick={() => { setActiveCardIndex((current) => Math.min(orderedCards.length - 1, current + 1)); setRevealed(false); }}
                      disabled={activeCardIndex >= orderedCards.length - 1}
                      className="flex h-8 w-8 items-center justify-center rounded-md border border-border hover:bg-muted disabled:opacity-40"
                      title={a.next}
                    >
                      <ChevronRight className="h-4 w-4" />
                    </button>
                  </div>
                </>
              ) : <p className="m-auto text-sm text-muted-foreground">{a.noFlashcards}</p>}
            </>
          ) : <p className="m-auto text-sm text-muted-foreground">{a.noFlashcards}</p>}
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col p-3">
          {quizzes.length && selectedQuiz ? (
            <>
              <div className="shrink-0">
                <ReviewItemPopover
                  label={a.chooseQuiz}
                  value={selectedQuizId}
                  onChange={changeQuiz}
                  disabled={saving}
                  items={quizzes.map((quiz) => ({ value: quiz.id, label: quiz.title }))}
                />
              </div>

              <div className="mt-2 flex shrink-0 items-center justify-between text-xs text-muted-foreground">
                <span>{a.question} {activeQuestionIndex + 1}/{selectedQuiz.questions.length}</span>
                <span>{Object.keys(answers).length}/{selectedQuiz.questions.length} {a.answered}</span>
              </div>

              {submittedScore !== null ? (
                <div className="flex min-h-0 flex-1 flex-col items-center justify-center text-center">
                  <span className="flex h-11 w-11 items-center justify-center rounded-full bg-primary/10 text-primary"><Check className="h-5 w-5" /></span>
                  <p className="mt-3 text-sm font-semibold">{a.quizResult}</p>
                  <p className="mt-1 text-3xl font-bold text-primary">{submittedScore}/{selectedQuiz.questions.length}</p>
                  <p className="mt-1 text-sm text-muted-foreground">{Math.round((submittedScore / Math.max(1, selectedQuiz.questions.length)) * 100)}%</p>
                  <button
                    type="button"
                    onClick={retryQuiz}
                    className="mt-4 inline-flex h-9 items-center gap-2 rounded-md border border-border px-3 text-sm font-medium hover:bg-muted"
                  >
                    <RotateCcw className="h-4 w-4" />{a.retryQuiz}
                  </button>
                </div>
              ) : activeQuestion ? (
                <>
                  <div className="scrollbar-thin mt-3 min-h-0 flex-1 overflow-y-auto">
                    <p className="text-sm font-semibold leading-relaxed">{activeQuestion.question}</p>
                    <div className="mt-3 space-y-2">
                      {activeQuestion.options.map((option, optionIndex) => (
                        <button
                          key={optionIndex}
                          type="button"
                          disabled={saving}
                          onClick={() => setAnswers((current) => ({ ...current, [activeQuestionIndex]: optionIndex }))}
                          className={`flex w-full items-start gap-2 rounded-md border px-3 py-2.5 text-left text-sm ${answers[activeQuestionIndex] === optionIndex ? 'border-primary bg-primary/10' : 'border-border bg-background hover:bg-muted'}`}
                        >
                          <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-current text-xs font-semibold">{String.fromCharCode(65 + optionIndex)}</span>
                          <span className="min-w-0 flex-1">{option}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="mt-2 flex shrink-0 items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setActiveQuestionIndex((current) => Math.max(0, current - 1))}
                      disabled={saving || activeQuestionIndex === 0}
                      className="flex h-9 items-center gap-1 rounded-md border border-border px-2.5 text-sm font-medium hover:bg-muted disabled:opacity-40"
                    >
                      <ChevronLeft className="h-4 w-4" />{a.previous}
                    </button>
                    {activeQuestionIndex < selectedQuiz.questions.length - 1 ? (
                      <button
                        type="button"
                        onClick={() => setActiveQuestionIndex((current) => Math.min(selectedQuiz.questions.length - 1, current + 1))}
                        disabled={saving}
                        className="flex h-9 items-center gap-1 rounded-md bg-primary px-2.5 text-sm font-medium text-primary-foreground"
                      >
                        {a.next}<ChevronRight className="h-4 w-4" />
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => void submitQuiz()}
                        disabled={saving || Object.keys(answers).length !== selectedQuiz.questions.length}
                        className="flex h-9 items-center gap-2 rounded-md bg-primary px-3 text-sm font-semibold text-primary-foreground disabled:opacity-50"
                      >
                        {saving && <Loader2 className="h-4 w-4 animate-spin" />}{a.submitQuiz}
                      </button>
                    )}
                  </div>
                </>
              ) : <p className="m-auto text-sm text-muted-foreground">{a.noQuizzes}</p>}
            </>
          ) : <p className="m-auto text-sm text-muted-foreground">{a.noQuizzes}</p>}
        </div>
      )}
    </section>
  );
}
