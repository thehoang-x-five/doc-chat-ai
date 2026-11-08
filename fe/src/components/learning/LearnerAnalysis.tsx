import { Brain, ChevronRight, ExternalLink } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { PersonalLearnerProfile } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { learnerProfileAnalysis } from '@/lib/learnerProfileAnalysis';

export function LearnerAnalysis({ profile }: { profile: PersonalLearnerProfile }) {
  const { language, t } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const analysis = learnerProfileAnalysis(profile);
  const context = profile.context;
  const next = profile.suggested_step;
  const nextLabels = { diagnostic_quiz: tr('Kiểm tra ngắn', 'Short assessment'), review_concept: tr('Ôn lại kiến thức', 'Review concepts'), practice_quiz: tr('Luyện Quiz', 'Practice quiz'), review_flashcards: tr('Ôn Flashcard đến hạn', 'Review due flashcards'), create_study_plan: tr('Lập kế hoạch học', 'Plan study') };
  const requestLabels = { examples: tr('Ví dụ minh họa', 'Worked examples'), step_by_step: tr('Từng bước', 'Step by step'), concise: tr('Ngắn gọn', 'Concise answers'), visual: tr('Sơ đồ, hình minh họa', 'Diagrams and visuals'), teach_first: tr('Giải thích trước', 'Explain first'), practice_first: tr('Luyện tập trước', 'Practice first') };
  const date = (value: string) => new Date(value).toLocaleDateString(vi ? 'vi-VN' : 'en-US');
  const scoped = (path: string, id: string) => `${path}${encodeURIComponent(id)}&workspace_id=${encodeURIComponent(profile.workspace_id)}`;
  return <details open className="learning-profile-analysis learning-profile-section" aria-labelledby="learning-analysis-title" data-profile-section="analysis">
    <summary><h3 id="learning-analysis-title"><ChevronRight size={14} className="learning-profile-chevron" /><Brain size={15} />{tr('Phân tích', 'Analysis')}</h3></summary>
    <div className="learning-profile-section-body learner-analysis-content">
      {Boolean(context?.chat_requests.length) && <section className="learner-analysis-row" data-profile-chat-requests><h4>{tr('Yêu cầu gần đây', 'Recent requests')}</h4><ul>{context!.chat_requests.map(request => <li key={request.kind}>
        <span>{!request.preferred && <span className="learner-analysis-muted">{tr('Không ưu tiên: ', 'Avoid: ')}</span>}{requestLabels[request.kind]}</span>
        <Link to={scoped('/chat?conversation_id=', request.conversation_id)} title={`${tr('Xem hội thoại gốc', 'View source conversation')} · ${date(request.observed_at)}`} aria-label={`${tr('Nguồn chat', 'Chat source')}: ${requestLabels[request.kind]}`}><ExternalLink size={12} /></Link>
      </li>)}</ul></section>}
      {(['reviewTopic', 'positiveEvidence', 'needsEvidence'] as const).filter(key => analysis[key].length).map(key => <section className="learner-analysis-row" key={key} data-profile-assessment={key}><h4>{t.learningProgress[key]}</h4><ul>{analysis[key].slice(0, 2).map(item => <li key={item.concept_key}><span>{item.title}</span><small className="learner-analysis-muted">{item.attempts} {tr('lượt', 'attempts')}</small></li>)}</ul>{analysis[key].length > 2 && <span className="learner-analysis-muted">+{analysis[key].length - 2}</span>}</section>)}
      {!analysis.observedCount && <p className="learning-profile-empty" data-profile-analysis-empty>{tr('Chưa đủ kết quả luyện tập để đánh giá năng lực.', 'Not enough practice evidence to assess proficiency.')}</p>}
      {Boolean(profile.quiz_trends?.length) && <section className="learner-analysis-row" data-profile-quiz-trend><h4>{tr('Hai lượt gần nhất cùng Quiz', 'Last two attempts on the same quiz')}</h4>{profile.quiz_trends!.slice(0, 1).map(item => <p key={item.quiz_id}><Link to={scoped('/learning?quiz=', item.quiz_id)}>{item.title}</Link><span className="learner-analysis-score">{item.previous_percent}% → {item.latest_percent}%</span></p>)}</section>}
      {next && <section className="learner-analysis-row learner-analysis-next" data-profile-next-step><h4>{tr('Bước tiếp theo', 'Next step')}</h4><p>{nextLabels[next.action_type]}{next.topic ? ` · ${next.topic}` : ''}<span className="learner-analysis-muted"> · {next.estimated_minutes} {tr('phút', 'min')}</span></p></section>}
      {Boolean(context?.recent_activity.length) && <section className="learner-analysis-row" data-profile-recent-activity><h4>{tr('Đã ghi nhận gần đây', 'Recent activity')}</h4><ul>{context!.recent_activity.slice(0, 2).map(item => <li key={`${item.kind}-${item.source_id}`}><Link className="learner-analysis-activity" to={item.kind === 'artifact' ? scoped('/learning?artifact=', item.source_id) : scoped('/learning?panel=tasks&task=', item.source_id)}>{item.title}</Link><time dateTime={item.observed_at}>{date(item.observed_at)}</time></li>)}</ul></section>}
      <details className="learner-analysis-basis" data-profile-analysis-sources><summary>{tr('Cơ sở nhận định', 'Evidence basis')}<ChevronRight size={12} /></summary><div>
        <p>{tr(`Kết quả luyện tập: ${analysis.observedCount} chủ đề.`, `Practice results: ${analysis.observedCount} topics.`)}</p>
        {next && <p>{next.rationale}</p>}
        {context ? <p>{tr(`Chat: ${context.messages_scanned} tin của bạn trong ${context.window_days} ngày${context.chat_truncated ? ' gần nhất được lấy mẫu' : ''}.`, `Chat: ${context.messages_scanned} of your messages in ${context.window_days} days${context.chat_truncated ? ' (recent sample)' : ''}.`)}</p> : <p>{tr('Chưa tải được ngữ cảnh hoạt động.', 'Activity context is not available.')}</p>}
        <p>{tr('Chat chỉ nhận diện yêu cầu dạy học nói rõ, chưa suy luận toàn văn. Yêu cầu là tự khai; hoạt động không đồng nghĩa đã hiểu bài. Không suy ra năng lực từ số tin nhắn.', 'Chat recognizes explicit teaching requests, not full-text inference. Requests are self-reported; activity is not proof of understanding. Message count is not proficiency.')}</p>
      </div></details>
    </div>
  </details>;
}
