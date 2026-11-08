export type SpeechLanguage = 'vi-VN' | 'en-US';

export type SpeechSegment = {
  text: string;
  start: number;
  end: number;
  language: SpeechLanguage;
};

const VIETNAMESE_MARKS = /[ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]/i;

const VIETNAMESE_WORDS = new Set([
  'ai', 'anh', 'bài', 'bạn', 'bằng', 'bị', 'biết', 'bộ', 'các', 'cần', 'chỉ', 'cho',
  'chúng', 'có', 'của', 'cũng', 'đã', 'đang', 'đây', 'để', 'đến', 'đi', 'đó', 'được',
  'gì', 'giữa', 'giúp', 'học', 'hơn', 'khi', 'không', 'kiến', 'là', 'lại', 'làm', 'mà',
  'một', 'mỗi', 'mới', 'này', 'nên', 'nếu', 'người', 'như', 'những', 'nội', 'ở', 'phần',
  'qua', 'sau', 'sẽ', 'ta', 'tại', 'theo', 'thể', 'thức', 'thì', 'trên', 'trong', 'trước',
  'từ', 'và', 'vào', 'về', 'việc', 'với', 'tôi', 'em', 'phải', 'dưới', 'ví', 'dụ',
]);

const ENGLISH_WORDS = new Set([
  'a', 'about', 'after', 'agent', 'algorithm', 'an', 'and', 'api', 'architecture', 'array',
  'as', 'at', 'attention', 'backend', 'backpropagation', 'before', 'between', 'browser',
  'but', 'by', 'cache', 'chatbot', 'class', 'classification', 'cloud', 'code', 'component',
  'content', 'css', 'data', 'database', 'deep', 'docker', 'document', 'embedding', 'endpoint',
  'example', 'fastapi', 'for', 'framework', 'frontend', 'from', 'function', 'generation',
  'github', 'google', 'graph', 'has', 'have', 'html', 'how', 'index', 'information',
  'intelligence', 'interface', 'is', 'it', 'java', 'javascript', 'knowledge', 'language',
  'learn', 'learning', 'library', 'linux', 'llm', 'machine', 'memory', 'model', 'network',
  'neural', 'next', 'nextjs', 'node', 'nodejs', 'not', 'object', 'of', 'on', 'openai',
  'or', 'pipeline', 'postgresql', 'prompt', 'python', 'rag', 'react', 'redis', 'rest',
  'restful', 'retrieval', 'router', 'search', 'semantic', 'server', 'sql', 'system',
  'tensorflow', 'that', 'the', 'their', 'this', 'time', 'to', 'token', 'training', 'transformer',
  'typescript', 'vector', 'video', 'vite', 'what', 'when', 'which', 'with', 'workflow',
  'autoencoder', 'cnn', 'compression', 'diffusion', 'features', 'generative', 'gru', 'lstm',
  'parallel', 'patterns', 'range', 'representation', 'rnn', 'sequential', 'series', 'spatial', 'vision',
  'activation', 'adam', 'analytics', 'batch', 'client', 'convolution', 'dashboard', 'deployment',
  'feature', 'gradient', 'inference', 'kernel', 'layer', 'microservice', 'momentum', 'optimization',
  'optimizer', 'product', 'proxy', 'random', 'request', 'response', 'script', 'software', 'source',
  'state', 'storage', 'stream', 'summary', 'task', 'tool', 'validation', 'variable', 'web', 'websocket',
  'angular', 'aws', 'azure', 'bootstrap', 'csharp', 'django', 'dotnet', 'express', 'firebase',
  'flutter', 'kotlin', 'kubernetes', 'mongodb', 'mysql', 'nestjs', 'numpy', 'pandas', 'pytorch',
  'spring', 'tailwind', 'ubuntu', 'vue', 'webpack',
]);

const TECH_TERM_PATTERN = /^(?:ai|api|aws|ci|cli|cpu|css|csv|db|devops|dl|docx|gpu|html|http|https|ide|iot|js|json|jsx|llm|mcp|ml|nlp|ocr|pdf|rag|rest|sdk|sql|sse|tcp|tsx|ui|url|ux|xml|xlsx)$/i;
const ENGLISH_SUFFIX_PATTERN = /(?:tion|sion|ment|ness|ity|ics|ical|ive|ous|able|ible|ware|ship|less|ful|ing|ed|er|ism|ist|ize|ise|ly|al)$/i;
const ENGLISH_IDENTIFIER_PATTERN = /(?:[a-z][A-Z]|[A-Z]{2,}[A-Z0-9.-]*|\.(?:c|cpp|cs|go|java|js|jsx|net|php|py|rs|ts|tsx))$/;
const MULTILINGUAL_VOICE_PATTERN = /multilingual|multi[- ]?lingual|đa ngôn ngữ/i;
const segmentCache = new Map<string, SpeechSegment[]>();

export type SpeechLanguageAnalysis = {
  dominantLanguage: SpeechLanguage;
  englishWords: number;
  vietnameseWords: number;
  mixed: boolean;
};

export function stripSpeechMarkdown(markdown: string): string {
  return (markdown || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/!\[.*?\]\(.*?\)/g, ' ')
    .replace(/\[([^\]]+)\]\(.*?\)/g, '$1')
    .replace(/<[^>]+>/g, ' ')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/^>\s+/gm, '')
    .replace(/^[\s]*[-*+]\s+/gm, '')
    .replace(/^[\s]*\d+[.)]\s+/gm, '')
    .replace(/[|*_~]/g, ' ')
    .replace(/[\u2700-\u27BF]|[\uE000-\uF8FF]|\uD83C[\uDC00-\uDFFF]|\uD83D[\uDC00-\uDFFF]|\uD83E[\uDD00-\uDFFF]|[\u2B50-\u2B55]/g, ' ')
    .replace(/\uFE0F/g, '')
    .replace(/[ \t]+/g, ' ')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

export function analyzeSpeechLanguages(text: string): SpeechLanguageAnalysis {
  const words = text.match(/[\p{L}]+(?:[.'’/-][\p{L}]+)*|[A-Za-z][A-Za-z0-9.+#-]*/gu) || [];
  let vietnameseScore = (text.match(new RegExp(VIETNAMESE_MARKS.source, 'gi')) || []).length * 2;
  let englishScore = 0;
  let englishWords = 0;
  let vietnameseWords = 0;

  words.forEach((word) => {
    const language = classifyWord(word, VIETNAMESE_MARKS.test(word) ? 'vi-VN' : 'vi-VN');
    const normalized = word.toLowerCase();
    if (language === 'vi-VN' && (VIETNAMESE_MARKS.test(word) || VIETNAMESE_WORDS.has(normalized))) {
      vietnameseScore += 2;
      vietnameseWords += 1;
    }
    if (language === 'en-US') {
      englishScore += 2;
      englishWords += 1;
    }
  });

  return {
    dominantLanguage: englishScore > vietnameseScore ? 'en-US' : 'vi-VN',
    englishWords,
    vietnameseWords,
    mixed: englishWords > 0 && (vietnameseWords > 0 || VIETNAMESE_MARKS.test(text)),
  };
}

export function detectSpeechLanguage(text: string): SpeechLanguage {
  return analyzeSpeechLanguages(text).dominantLanguage;
}

function classifyWord(word: string, fallback: SpeechLanguage): SpeechLanguage {
  const normalized = word.toLowerCase().replace(/^[.'’/-]+|[.'’/-]+$/g, '');
  if (!normalized) return fallback;
  if (VIETNAMESE_MARKS.test(word) || VIETNAMESE_WORDS.has(normalized)) return 'vi-VN';
  if (
    ENGLISH_WORDS.has(normalized) ||
    TECH_TERM_PATTERN.test(normalized) ||
    (/^[a-z]{4,}$/i.test(normalized) && ENGLISH_SUFFIX_PATTERN.test(normalized)) ||
    ENGLISH_IDENTIFIER_PATTERN.test(word) ||
    /^(?:c\+\+|c#|node\.js|next\.js|vue\.js|react\.js)$/i.test(word)
  ) {
    return 'en-US';
  }
  return fallback;
}

export function buildSpeechSegments(script: string, fallbackLanguage?: SpeechLanguage): SpeechSegment[] {
  const text = stripSpeechMarkdown(script);
  if (!text) return [];
  const cacheKey = `${fallbackLanguage || 'auto'}:${text}`;
  const cached = segmentCache.get(cacheKey);
  if (cached) return cached.map((segment) => ({ ...segment }));

  const fallback = fallbackLanguage || detectSpeechLanguage(text);
  const tokens = text.match(/[\p{L}]+(?:[.'’/-][\p{L}]+)*|\d+(?:[.,]\d+)*|[^\p{L}\d]+/gu) || [];
  const segments: SpeechSegment[] = [];
  let cursor = 0;

  tokens.forEach((token) => {
    const start = cursor;
    cursor += token.length;
    const isWord = /[\p{L}\d]/u.test(token);
    const language = isWord ? classifyWord(token, fallback) : segments.at(-1)?.language || fallback;
    const previous = segments.at(-1);
    if (previous && previous.language === language) {
      previous.text += token;
      previous.end = cursor;
    } else {
      segments.push({ text: token, start, end: cursor, language });
    }
  });

  const cleaned = segments
    .map((segment) => ({ ...segment, text: segment.text.replace(/\s+/g, ' ').trim() }))
    .filter((segment) => segment.text);

  segmentCache.set(cacheKey, cleaned);
  if (segmentCache.size > 100) segmentCache.delete(segmentCache.keys().next().value as string);
  return cleaned.map((segment) => ({ ...segment }));
}

export async function loadSpeechVoices(): Promise<SpeechSynthesisVoice[]> {
  const synthesis = window.speechSynthesis;
  const immediate = synthesis.getVoices();
  if (immediate.length) return immediate;

  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timeoutId);
      synthesis.removeEventListener('voiceschanged', finish);
      resolve(synthesis.getVoices());
    };
    const timeoutId = window.setTimeout(finish, 600);
    synthesis.addEventListener('voiceschanged', finish);
  });
}

export function selectSpeechVoice(
  voices: SpeechSynthesisVoice[],
  language: SpeechLanguage,
  preferredIndex = 0
) {
  const baseLanguage = language.slice(0, 2).toLowerCase();
  const matching = voices
    .filter((voice) => voice.lang.toLowerCase().startsWith(baseLanguage))
    .sort((left, right) => {
      const score = (voice: SpeechSynthesisVoice) =>
        (voice.lang.toLowerCase() === language.toLowerCase() ? 8 : 0) +
        (voice.localService ? 4 : 0) +
        (voice.default ? 2 : 0) +
        (/microsoft|google|natural|neural/i.test(voice.name) ? 1 : 0);
      return score(right) - score(left);
    });
  return matching.length ? matching[preferredIndex % matching.length] : undefined;
}

/**
 * Pick one stable persona for an entire playback queue. Multilingual voices are
 * preferred when the browser exposes one; otherwise use the best voice for the
 * dominant language and keep it for every segment.
 */
export function selectSpeechPersona(
  voices: SpeechSynthesisVoice[],
  dominantLanguage: SpeechLanguage,
  preferredIndex = 0,
  mixedLanguage = false
) {
  if (!voices.length) return undefined;
  const baseLanguage = dominantLanguage.slice(0, 2).toLowerCase();
  const ranked = [...voices].sort((left, right) => {
    const score = (voice: SpeechSynthesisVoice) => {
      const name = voice.name.toLowerCase();
      const language = voice.lang.toLowerCase();
      return (MULTILINGUAL_VOICE_PATTERN.test(name) ? (mixedLanguage ? 240 : 100) : 0) +
        (language === dominantLanguage.toLowerCase() ? 30 : 0) +
        (language.startsWith(baseLanguage) ? 20 : 0) +
        (/natural|neural|online/i.test(name) ? 8 : 0) +
        (voice.localService ? 4 : 0) +
        (voice.default ? 2 : 0);
    };
    return score(right) - score(left);
  });
  return ranked[preferredIndex % ranked.length];
}

/**
 * Pick stable, distinct personas for multi-speaker playback. Prefer voices that
 * can keep the dominant locale (or explicitly advertise multilingual support)
 * so switching speakers does not also switch language/accent unexpectedly.
 */
export function selectSpeechPersonas(
  voices: SpeechSynthesisVoice[],
  dominantLanguage: SpeechLanguage,
  count = 2,
  mixedLanguage = false
) {
  if (!voices.length || count <= 0) return [];
  const baseLanguage = dominantLanguage.slice(0, 2).toLowerCase();
  const preferred = voices.filter((voice) => {
    const name = voice.name.toLowerCase();
    const language = voice.lang.toLowerCase();
    return language.startsWith(baseLanguage) || MULTILINGUAL_VOICE_PATTERN.test(name);
  });
  const pool = preferred.length >= count ? preferred : voices;
  const selected: SpeechSynthesisVoice[] = [];

  for (let index = 0; index < pool.length && selected.length < count; index += 1) {
    const voice = selectSpeechPersona(pool, dominantLanguage, index, mixedLanguage);
    if (voice && !selected.some((item) => item.voiceURI === voice.voiceURI)) selected.push(voice);
  }

  const fallback = selectSpeechPersona(voices, dominantLanguage, 0, mixedLanguage);
  while (selected.length < count && fallback) selected.push(fallback);
  return selected;
}
