/**
 * SpeakerButton — Reads assistant message content aloud using browser SpeechSynthesis.
 *
 * Features:
 * - Toggle play/stop
 * - Strips markdown formatting before reading
 * - Auto-detects Vietnamese/English
 * - Animated icon when speaking
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import { useTranslation } from '@/lib/i18n';

interface SpeakerButtonProps {
  content: string;
  /** Optional: 'vi' | 'en' — auto-detects if not provided */
  language?: string;
  className?: string;
  iconSize?: string;
  disabled?: boolean;
}

/** Strip markdown syntax to get plain text for TTS */
function stripMarkdown(md: string): string {
  const cleanMd = md
    // Remove code blocks
    .replace(/```[\s\S]*?```/g, '')
    // Remove inline code
    .replace(/`([^`]+)`/g, '$1')
    // Remove images
    .replace(/!\[.*?\]\(.*?\)/g, '')
    // Remove links, keep text
    .replace(/\[([^\]]+)\]\(.*?\)/g, '$1')
    // Remove bold/italic
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/\*(.+?)\*/g, '$1')
    .replace(/__(.+?)__/g, '$1')
    .replace(/_(.+?)_/g, '$1')
    // Remove headers
    .replace(/^#{1,6}\s+/gm, '')
    // Remove blockquotes
    .replace(/^>\s+/gm, '')
    // Remove horizontal rules
    .replace(/^[-*_]{3,}$/gm, '')
    // Remove list markers
    .replace(/^[\s]*[-*+]\s+/gm, '')
    .replace(/^[\s]*\d+\.\s+/gm, '')
    // Remove HTML tags
    .replace(/<[^>]+>/g, '')
    // Collapse whitespace
    .replace(/\n{3,}/g, '\n\n');

  // Strip emojis, variation selectors, and miscellaneous special symbols that crash SpeechSynthesis
  return cleanMd
    .replace(/[\u2700-\u27BF]|[\uE000-\uF8FF]|\uD83C[\uDC00-\uDFFF]|\uD83D[\uDC00-\uDFFF]|[\u2011-\u26FF]|\uD83E[\uDD00-\uDFFF]|[\u2B50-\u2B55]/g, '')
    .replace(/\uFE0F/g, '')
    .trim();
}

/** Simple Vietnamese detection */
function detectLanguage(text: string): string {
  // Vietnamese-specific characters
  const viChars = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
  return viChars.test(text) ? 'vi-VN' : 'en-US';
}

export function SpeakerButton({
  content,
  language,
  className = '',
  iconSize = 'h-3.5 w-3.5',
  disabled = false,
}: SpeakerButtonProps) {
  const t = useTranslation();
  const [isSpeaking, setIsSpeaking] = useState(false);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  // Check if SpeechSynthesis is available
  const isSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  // Sync state with speechSynthesis
  useEffect(() => {
    if (!isSupported) return;

    const check = () => {
      if (!window.speechSynthesis.speaking) {
        setIsSpeaking(false);
      }
    };
    const interval = setInterval(check, 500);
    return () => clearInterval(interval);
  }, [isSupported]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (isSupported) {
        window.speechSynthesis.cancel();
      }
    };
  }, [isSupported]);

  const toggleSpeak = useCallback(() => {
    if (!isSupported || disabled) return;

    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    // Prepare text
    const plainText = stripMarkdown(content);
    if (!plainText) return;

    // Truncate very long text (SpeechSynthesis has limits)
    const maxLen = 5000;
    const textToRead = plainText.length > maxLen
      ? plainText.slice(0, maxLen) + '...'
      : plainText;

    const utterance = new SpeechSynthesisUtterance(textToRead);
    const lang = language
      ? (language === 'vi' ? 'vi-VN' : language === 'en' ? 'en-US' : language)
      : detectLanguage(textToRead);

    utterance.lang = lang;
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Try to find a matching voice
    const voices = window.speechSynthesis.getVoices();
    const matchedVoice = voices.find(v => v.lang.startsWith(lang.split('-')[0]));
    if (matchedVoice) {
      utterance.voice = matchedVoice;
    }

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    utteranceRef.current = utterance;

    // Chrome fix: cancel any existing before speaking
    window.speechSynthesis.cancel();
    setTimeout(() => {
      window.speechSynthesis.speak(utterance);
    }, 50);
  }, [content, language, isSpeaking, isSupported, disabled]);

  if (!isSupported) return null;

  return (
    <button
      type="button"
      onClick={toggleSpeak}
      disabled={disabled || !content}
      className={`rounded-lg p-1.5 transition ${
        isSpeaking
          ? 'bg-primary/15 text-primary animate-pulse'
          : 'text-muted-foreground hover:bg-muted hover:text-foreground'
      } ${disabled ? 'opacity-40 cursor-not-allowed' : ''} ${className}`}
      title={isSpeaking ? (t.chat?.ttsStop || 'Dừng đọc') : (t.chat?.ttsSpeak || 'Đọc phản hồi')}
    >
      {isSpeaking ? (
        <VolumeX className={iconSize} />
      ) : (
        <Volume2 className={iconSize} />
      )}
    </button>
  );
}
