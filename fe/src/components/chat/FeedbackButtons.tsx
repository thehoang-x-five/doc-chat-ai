import { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { AlertTriangle, Check, Copy, ThumbsDown, ThumbsUp } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import type { AppOutletContext } from '@/App';
import { apiClient } from '@/lib/api';

interface FeedbackButtonsProps {
  messageId: string;
  exchangeId?: string;
  sourceRunId?: string;
  conversationId: string;
  content: string;
  onFeedback?: (type: 'like' | 'dislike' | 'report' | 'copy') => void;
  isStreaming?: boolean;
  hideCopy?: boolean;
}

export function FeedbackButtons({ messageId, exchangeId, sourceRunId, conversationId, content, onFeedback, isStreaming, hideCopy = false }: FeedbackButtonsProps) {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const [feedback, setFeedback] = useState<'like' | 'dislike' | null>(null);
  const [copied, setCopied] = useState(false);
  const [showReportModal, setShowReportModal] = useState(false);
  const [selectedIssue, setSelectedIssue] = useState('hallucination');
  const [description, setDescription] = useState('');
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const ISSUE_OPTIONS = [
    { value: 'hallucination', label: t.chat.issueHallucination },
    { value: 'irrelevant', label: t.chat.issueIrrelevant },
    { value: 'incomplete', label: t.chat.issueIncomplete },
    { value: 'inappropriate', label: t.chat.issueInappropriate },
    { value: 'other', label: t.chat.issueOther },
  ];

  const submitFeedback = async (type: 'like' | 'dislike') => {
    if (feedback === type || isStreaming || busy) return;
    setBusy(true);
    try {
      await apiClient.request(`/api/v1/feedback/${type}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...(sourceRunId ? { source_run_id: sourceRunId } : { message_id: messageId }),
          conversation_id: conversationId,
          ...(exchangeId ? { source_exchange_id: exchangeId } : {}),
          issue_type: type === 'dislike' ? selectedIssue : undefined,
        }),
      }, true);
      setFeedback(type);
      onFeedback?.(type);
    } catch (error) {
      console.error('Feedback error:', error);
      pushToast({ type: 'error', message: t.chat.feedbackReportFailed || 'Failed to submit feedback' });
    } finally { setBusy(false); }
  };

  const submitReport = async () => {
    if (isStreaming || busy) return;
    setBusy(true);
    const reportDescription = description.trim() || ISSUE_OPTIONS.find((item) => item.value === selectedIssue)?.label || t.chat.feedbackNoDesc;
    try {
      await apiClient.request('/api/v1/feedback/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...(sourceRunId ? { source_run_id: sourceRunId } : { message_id: messageId }),
          conversation_id: conversationId,
          ...(exchangeId ? { source_exchange_id: exchangeId } : {}),
          issue_type: selectedIssue,
          description: reportDescription,
        }),
      }, true);
      setShowReportModal(false);
      setIsDropdownOpen(false);
      setDescription('');
      onFeedback?.('report');
      pushToast({
        type: 'success',
        message: t.chat.feedbackReportSuccess || 'Report submitted',
      });
    } catch (error) {
      console.error('Report error:', error);
      pushToast({
        type: 'error',
        message: t.chat.feedbackReportFailed || 'Failed to submit report',
      });
    } finally { setBusy(false); }
  };

  const copyContent = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      onFeedback?.('copy');
      setTimeout(() => setCopied(false), 1600);
    } catch (error) {
      console.error('Failed to copy:', error);
    }
  };

  return (
    <div className="flex items-center gap-1">
      <button
        type="button"
        disabled={isStreaming || busy}
        onClick={() => submitFeedback('like')}
        className={`rounded-lg p-1.5 transition ${isStreaming ? 'opacity-40 cursor-not-allowed' : ''} ${feedback === 'like' ? 'bg-green-500/15 text-green-600' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}
        title={t.chat.feedbackLike}
      >
        <ThumbsUp className="h-3.5 w-3.5" />
      </button>
      <button
        type="button"
        disabled={isStreaming || busy}
        onClick={() => submitFeedback('dislike')}
        className={`rounded-lg p-1.5 transition ${isStreaming ? 'opacity-40 cursor-not-allowed' : ''} ${feedback === 'dislike' ? 'bg-red-500/15 text-red-600' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}
        title={t.chat.feedbackDislike}
      >
        <ThumbsDown className="h-3.5 w-3.5" />
      </button>
      <button
        type="button"
        disabled={isStreaming || busy}
        onClick={() => setShowReportModal(true)}
        className={`rounded-lg p-1.5 transition ${isStreaming ? 'opacity-40 cursor-not-allowed text-muted-foreground' : 'text-muted-foreground hover:bg-muted hover:text-yellow-600'}`}
        title={t.chat.feedbackReport}
      >
        <AlertTriangle className="h-3.5 w-3.5" />
      </button>
      {!hideCopy && <button
        type="button"
        onClick={copyContent}
        className={`rounded-lg p-1.5 transition ${copied ? 'bg-green-500/15 text-green-600' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}
        title={t.chat.feedbackCopy}
      >
        {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      </button>}

      {showReportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm">
          <div className="w-full max-w-sm rounded-xl border border-border bg-background p-4 shadow-2xl overflow-visible">
            <h3 className="mb-3 flex items-center gap-2 text-base font-bold">
              <AlertTriangle className="h-4 w-4 text-yellow-500" />
              {t.chat.feedbackReport}
            </h3>

            <div className="space-y-3">
              <div className="space-y-1.5 relative">
                <span className="block text-sm font-medium text-foreground">
                  {t.chat.feedbackIssueType}
                </span>
                <button
                  type="button"
                  onClick={() => setIsDropdownOpen(!isDropdownOpen)}
                  className="w-full flex items-center justify-between rounded-lg border border-border bg-background px-3 py-1.5 text-sm text-foreground outline-none focus:ring-1 focus:ring-primary transition-all hover:bg-muted/30"
                >
                  <span className="font-semibold">
                    {ISSUE_OPTIONS.find(o => o.value === selectedIssue)?.label || selectedIssue}
                  </span>
                  <svg className={`w-4 h-4 text-muted-foreground transition-transform duration-200 ${isDropdownOpen ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {isDropdownOpen && (
                  <>
                    <div className="fixed inset-0 z-30" onClick={() => setIsDropdownOpen(false)} />
                    <div className="absolute top-full left-0 right-0 z-40 mt-1 rounded-lg border border-border bg-popover text-popover-foreground shadow-lg max-h-48 overflow-y-auto p-1 animate-in fade-in duration-100">
                      {ISSUE_OPTIONS.map((option) => {
                        const isSelected = selectedIssue === option.value;
                        return (
                          <button
                            key={option.value}
                            type="button"
                            onClick={() => {
                              setSelectedIssue(option.value);
                              setIsDropdownOpen(false);
                            }}
                            className={`w-full text-left px-2.5 py-2 text-sm rounded-md transition-colors flex items-center justify-between ${
                              isSelected
                                ? 'bg-primary/10 text-primary font-bold'
                                : 'hover:bg-muted text-foreground'
                            }`}
                          >
                            <span>{option.label}</span>
                            {isSelected && (
                              <svg className="w-3.5 h-3.5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                              </svg>
                            )}
                          </button>
                        );
                      })}
                    </div>
                  </>
                )}
              </div>

              <label className="block text-sm font-medium text-foreground">
                {t.chat.feedbackIssueDesc}
                <textarea
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  placeholder={t.chat.feedbackIssuePlaceholder}
                  className="mt-1.5 h-20 w-full resize-none rounded-lg border border-border bg-background px-2.5 py-1.5 text-sm text-foreground outline-none placeholder:text-muted-foreground/50 focus:ring-1 focus:ring-primary"
                />
              </label>

              <div className="flex gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => {
                    setShowReportModal(false);
                    setIsDropdownOpen(false);
                  }}
                  className="flex-1 rounded-lg border border-border py-1.5 text-sm font-semibold text-muted-foreground transition hover:bg-muted hover:text-foreground"
                >
                  {t.common?.cancel || 'Hủy'}
                </button>
                <button
                  type="button"
                  onClick={submitReport}
                  className="flex-1 rounded-lg bg-primary py-1.5 text-sm font-semibold text-primary-foreground shadow-sm transition hover:bg-primary/90"
                >
                  {t.chat.feedbackSubmitReport}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
