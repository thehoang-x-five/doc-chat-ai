/**
 * VoiceMicButton — Microphone button for voice input.
 *
 * Uses MediaRecorder to capture audio, sends to backend for STT via faster-whisper.
 * Displays recording state with visual feedback.
 */
import { useCallback } from 'react';
import { Mic, Loader2, MicOff } from 'lucide-react';
import { useVoiceRecorder } from '@/hooks/useVoiceRecorder';
import { useTranslation } from '@/lib/i18n';

interface VoiceMicButtonProps {
  /** Callback with transcribed text */
  onTranscript: (text: string) => void;
  /** Optional callback for real-time word-by-word text while speaking */
  onInterimTranscript?: (text: string) => void;
  disabled?: boolean;
  language?: string;
  className?: string;
}

export function VoiceMicButton({
  onTranscript,
  onInterimTranscript,
  disabled = false,
  language = 'vi',
  className = '',
}: VoiceMicButtonProps) {
  const t = useTranslation();
  const {
    isRecording,
    isTranscribing,
    recordingDuration,
    error,
    startRecording,
    stopRecording,
    cancelRecording,
    clearError,
  } = useVoiceRecorder(language, onInterimTranscript);

  const handleClick = useCallback(async () => {
    if (disabled) return;

    if (isRecording) {
      // Stop and transcribe
      const text = await stopRecording();
      if (text) {
        onTranscript(text);
      }
    } else {
      // Start recording
      await startRecording();
    }
  }, [disabled, isRecording, stopRecording, startRecording, onTranscript]);

  const handleRightClick = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    if (isRecording) {
      cancelRecording();
    }
  }, [isRecording, cancelRecording]);

  const formatDuration = (seconds: number) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  return (
    <div className={`relative ${className}`}>
      <button
        type="button"
        onClick={handleClick}
        onContextMenu={handleRightClick}
        disabled={disabled || isTranscribing}
        className={`rounded-xl border px-3 py-2 text-xs transition ${
          isRecording
            ? 'border-red-500/50 bg-red-500/10 text-red-500 animate-pulse hover:bg-red-500/20'
            : isTranscribing
              ? 'border-primary/50 bg-primary/10 text-primary cursor-wait'
              : 'border-border bg-background text-muted-foreground hover:bg-muted hover:text-foreground'
        } disabled:opacity-50`}
        title={
          isRecording
            ? `${t.chat?.voiceRecording || 'Đang ghi âm'} ${formatDuration(recordingDuration)} — ${t.chat?.voiceRecordingDesc || 'Bấm để dừng, chuột phải để hủy'}`
            : isTranscribing
              ? (t.chat?.voiceTranscribing || 'Đang nhận diện giọng nói...')
              : (t.chat?.voiceInput || 'Nhập bằng giọng nói')
        }
      >
        {isTranscribing ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : isRecording ? (
          <MicOff className="h-4 w-4" />
        ) : (
          <Mic className="h-4 w-4" />
        )}
      </button>

      {/* Recording duration badge */}
      {isRecording && (
        <span className="absolute -top-1.5 -right-1.5 flex items-center justify-center min-w-[20px] h-[18px] rounded-full bg-red-500 text-[9px] text-white font-bold px-1 animate-pulse">
          {formatDuration(recordingDuration)}
        </span>
      )}

      {/* Error tooltip */}
      {error && !isRecording && !isTranscribing && (
        <div
          onClick={clearError}
          className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2.5 py-1 rounded-lg bg-destructive/90 hover:bg-destructive text-destructive-foreground text-xs font-medium whitespace-nowrap shadow-lg z-[9999] cursor-pointer transition-colors duration-200 select-none"
          title="Bấm để đóng"
        >
          {error}
          <div className="absolute top-full left-1/2 -translate-x-1/2 w-0 h-0 border-x-4 border-x-transparent border-t-4 border-t-destructive/90" />
        </div>
      )}
    </div>
  );
}
