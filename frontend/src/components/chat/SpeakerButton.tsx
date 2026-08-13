import { useCallback, useEffect, useRef, useState } from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import { useTranslation } from '@/lib/i18n';
import {
  analyzeSpeechLanguages,
  detectSpeechLanguage,
  loadSpeechVoices,
  selectSpeechPersona,
  stripSpeechMarkdown,
  type SpeechLanguage,
} from '@/lib/multilingualSpeech';

interface SpeakerButtonProps {
  content: string;
  /** Optional language hint used only when the content has no reliable language signal. */
  language?: string;
  className?: string;
  iconSize?: string;
  disabled?: boolean;
}

const normalizeLanguage = (language?: string): SpeechLanguage | undefined => {
  if (!language) return undefined;
  return language.toLowerCase().startsWith('en') ? 'en-US' : 'vi-VN';
};

export function SpeakerButton({
  content,
  language,
  className = '',
  iconSize = 'h-3.5 w-3.5',
  disabled = false,
}: SpeakerButtonProps) {
  const t = useTranslation();
  const [isSpeaking, setIsSpeaking] = useState(false);
  const playbackTokenRef = useRef(0);
  const isSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  const stop = useCallback(() => {
    playbackTokenRef.current += 1;
    if (isSupported) window.speechSynthesis.cancel();
    setIsSpeaking(false);
  }, [isSupported]);

  useEffect(() => stop, [stop]);

  const toggleSpeak = useCallback(async () => {
    if (!isSupported || disabled) return;
    if (isSpeaking) {
      stop();
      return;
    }

    const speechText = stripSpeechMarkdown(content.slice(0, 12000));
    if (!speechText) return;

    const token = ++playbackTokenRef.current;
    window.speechSynthesis.cancel();
    const voices = await loadSpeechVoices();
    if (token !== playbackTokenRef.current) return;
    const languageAnalysis = analyzeSpeechLanguages(speechText);
    const dominantLanguage = languageAnalysis.dominantLanguage
      || normalizeLanguage(language)
      || 'vi-VN';
    const personaVoice = selectSpeechPersona(voices, dominantLanguage, 0, languageAnalysis.mixed);
    setIsSpeaking(true);

    const utterance = new SpeechSynthesisUtterance(speechText);
    utterance.lang = personaVoice?.lang || dominantLanguage;
    utterance.rate = 1.08;
    utterance.pitch = 1;
    if (personaVoice) utterance.voice = personaVoice;
    utterance.onend = () => {
      if (token === playbackTokenRef.current) setIsSpeaking(false);
    };
    utterance.onerror = (event) => {
      if (event.error === 'canceled' || event.error === 'interrupted') return;
      if (token === playbackTokenRef.current) setIsSpeaking(false);
    };
    window.speechSynthesis.speak(utterance);
  }, [content, disabled, isSpeaking, isSupported, language, stop]);

  if (!isSupported) return null;

  return (
    <button
      type="button"
      onClick={() => void toggleSpeak()}
      disabled={disabled || !content}
      className={`rounded-lg p-1.5 transition ${
        isSpeaking
          ? 'animate-pulse bg-primary/15 text-primary'
          : 'text-muted-foreground hover:bg-muted hover:text-foreground'
      } ${disabled ? 'cursor-not-allowed opacity-40' : ''} ${className}`}
      title={isSpeaking ? (t.chat?.ttsStop || 'Dừng đọc') : (t.chat?.ttsSpeak || 'Đọc phản hồi')}
      aria-label={isSpeaking ? (t.chat?.ttsStop || 'Dừng đọc') : (t.chat?.ttsSpeak || 'Đọc phản hồi')}
    >
      {isSpeaking ? <VolumeX className={iconSize} /> : <Volume2 className={iconSize} />}
    </button>
  );
}
