/**
 * useVoiceRecorder — Records audio via MediaRecorder and/or built-in browser SpeechRecognition.
 *
 * Flow:
 * - If supported, uses Chrome/Edge/Safari SpeechRecognition for real-time word-by-word transcription.
 * - In parallel, records audio via MediaRecorder.
 * - On stop: if native SpeechRecognition has results, uses them instantly (Zero Server Load!).
 * - Fallback: if native SpeechRecognition fails/empty/unsupported, uploads audio blob to backend Whisper.
 */
import { useState, useRef, useCallback, useEffect } from 'react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

interface TranscriptionResult {
  text: string;
  language: string;
  confidence: number;
  duration_ms: number;
}

interface UseVoiceRecorderReturn {
  /** Whether currently recording */
  isRecording: boolean;
  /** Whether transcription is in progress */
  isTranscribing: boolean;
  /** Recording duration in seconds */
  recordingDuration: number;
  /** Last error message */
  error: string | null;
  /** Start recording */
  startRecording: () => Promise<void>;
  /** Stop recording and transcribe */
  stopRecording: () => Promise<string | null>;
  /** Cancel recording without transcribing */
  cancelRecording: () => void;
  /** Clear error message */
  clearError: () => void;
}

// Shared global ref to track the currently active voice recorder cancellation callback in the tab.
// Ensures main page and floating chat bubble voice recordings cleanly yield to each other without conflicts.
let activeRecorderCancelFn: (() => void) | null = null;

export function useVoiceRecorder(
  languageHint: string = 'vi',
  onInterimResult?: ((text: string) => void) | undefined,
): UseVoiceRecorderReturn {
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [error, setError] = useState<string | null>(null);

  // Auto-clear error after 5 seconds
  useEffect(() => {
    if (error) {
      const timer = setTimeout(() => {
        setError(null);
      }, 5000);
      return () => clearTimeout(timer);
    }
  }, [error]);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const resolveStopRef = useRef<((blob: Blob | null) => void) | null>(null);

  // Lock refs to block race conditions from rapid double-clicks
  const isStartingRef = useRef<boolean>(false);
  const isStoppingRef = useRef<boolean>(false);

  // Web Speech API refs
  const recognitionRef = useRef<any>(null);
  const recognitionStateRef = useRef<'idle' | 'starting' | 'active' | 'stopping'>('idle');
  const onEndResolveRef = useRef<(() => void) | null>(null);
  const nativeTranscriptRef = useRef<string>('');
  const didGetNativeResultRef = useRef<boolean>(false);

  const cleanup = useCallback(() => {
    // Stop duration timer
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    // Stop mic stream tracks
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }
    mediaRecorderRef.current = null;
    chunksRef.current = [];
    setRecordingDuration(0);
  }, []);

  /**
   * Safely aborts the active speech recognition session, awaiting its clean teardown.
   */
  const abortNativeRecognition = useCallback(async () => {
    if (!recognitionRef.current) {
      recognitionStateRef.current = 'idle';
      return;
    }

    if (recognitionStateRef.current === 'idle') {
      recognitionRef.current = null;
      return;
    }

    return new Promise<void>((resolve) => {
      onEndResolveRef.current = () => {
        resolve();
      };

      try {
        recognitionStateRef.current = 'stopping';
        recognitionRef.current.abort();
      } catch (e) {
        console.warn('Error aborting native recognition:', e);
        recognitionStateRef.current = 'idle';
        resolve();
      }

      // Safety timeout in case onend never fires
      setTimeout(() => {
        if (recognitionStateRef.current === 'stopping') {
          recognitionStateRef.current = 'idle';
          resolve();
        }
      }, 500);
    });
  }, []);

  /**
   * Safely stops the speech recognition session and awaits the final processed text events.
   */
  const stopNativeRecognition = useCallback(async () => {
    if (!recognitionRef.current) {
      recognitionStateRef.current = 'idle';
      return;
    }

    if (recognitionStateRef.current === 'idle') {
      recognitionRef.current = null;
      return;
    }

    return new Promise<void>((resolve) => {
      onEndResolveRef.current = () => {
        resolve();
      };

      try {
        recognitionStateRef.current = 'stopping';
        recognitionRef.current.stop();
      } catch (e) {
        console.warn('Error stopping native recognition:', e);
        recognitionStateRef.current = 'idle';
        resolve();
      }

      // Safety timeout in case onend never fires
      setTimeout(() => {
        if (recognitionStateRef.current === 'stopping') {
          recognitionStateRef.current = 'idle';
          resolve();
        }
      }, 1000);
    });
  }, []);

  const cancelRecording = useCallback(() => {
    // Abort native SpeechRecognition immediately (async in background)
    void abortNativeRecognition().then(() => {
      recognitionRef.current = null;
    });

    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== 'inactive') {
      recorder.stop();
    }
    setIsRecording(false);
    cleanup();
    resolveStopRef.current?.(null);
    resolveStopRef.current = null;

    // Clear global pointer if it is pointing to our instance's cancel function
    if (activeRecorderCancelFn === cancelRecording) {
      activeRecorderCancelFn = null;
    }
  }, [cleanup, abortNativeRecognition]);

  const startRecording = useCallback(async () => {
    // Prevent parallel starts/stops caused by double clicks or rapid interactions
    if (isStartingRef.current || isStoppingRef.current) {
      console.warn('VoiceRecorder: startRecording call blocked due to active transition lock');
      return;
    }
    isStartingRef.current = true;

    try {
      setError(null);
      nativeTranscriptRef.current = '';
      didGetNativeResultRef.current = false;

      // IMMEDIATELY clear any existing timer to prevent orphaned background timers from running and causing counter jumps
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
      setRecordingDuration(0);

      // Check browser support for microphone access
      if (!navigator.mediaDevices?.getUserMedia) {
        setError('Không hỗ trợ ghi âm');
        return;
      }

      // Auto-cancel any other active recording instance in the tab (e.g. Chat page vs Floating bubble)
      if (activeRecorderCancelFn && activeRecorderCancelFn !== cancelRecording) {
        try {
          activeRecorderCancelFn();
        } catch (e) {
          console.warn('Error cancelling previous recorder instance:', e);
        }
      }
      activeRecorderCancelFn = cancelRecording;

      // Ensure any previously lingering recognition session is fully torn down first
      await abortNativeRecognition();

      // 1. Initialize native browser SpeechRecognition if supported
      const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SpeechRecognition) {
        try {
          const recognition = new SpeechRecognition();
          recognition.continuous = true;
          recognition.interimResults = true;
          recognition.lang = languageHint === 'vi' ? 'vi-VN' : 'en-US';

          recognition.onstart = () => {
            recognitionStateRef.current = 'active';
          };

          recognition.onresult = (event: any) => {
            let interimTranscript = '';
            let accumulatedFinal = '';

            for (let i = event.resultIndex; i < event.results.length; ++i) {
              const transcript = event.results[i][0].transcript;
              if (event.results[i].isFinal) {
                accumulatedFinal += transcript;
              } else {
                interimTranscript += transcript;
              }
            }

            if (accumulatedFinal) {
              nativeTranscriptRef.current = (nativeTranscriptRef.current + ' ' + accumulatedFinal)
                .replace(/\s+/g, ' ')
                .trim();
            }

            const currentText = (nativeTranscriptRef.current + ' ' + interimTranscript)
              .replace(/\s+/g, ' ')
              .trim();

            if (currentText) {
              didGetNativeResultRef.current = true;
              if (onInterimResult) {
                onInterimResult(currentText);
              }
            }
          };

          recognition.onerror = (event: any) => {
            console.warn('Native SpeechRecognition error:', event.error);
            if (event.error === 'not-allowed') {
              setError('Chưa cấp quyền Mic');
            }
          };

          recognition.onend = () => {
            recognitionStateRef.current = 'idle';
            if (onEndResolveRef.current) {
              onEndResolveRef.current();
              onEndResolveRef.current = null;
            }
          };

          recognitionRef.current = recognition;
          recognitionStateRef.current = 'starting';
          recognition.start();
        } catch (e) {
          console.warn('Failed to start native SpeechRecognition:', e);
          recognitionStateRef.current = 'idle';
          recognitionRef.current = null;
        }
      }

      // 2. Start parallel MediaRecorder (serves as solid fallback)
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            channelCount: 1,
            sampleRate: 16000,
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });
        streamRef.current = stream;

        const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
          ? 'audio/webm;codecs=opus'
          : MediaRecorder.isTypeSupported('audio/webm')
            ? 'audio/webm'
            : 'audio/wav';

        const recorder = new MediaRecorder(stream, {
          mimeType,
          audioBitsPerSecond: 64000,
        });
        mediaRecorderRef.current = recorder;
        chunksRef.current = [];

        recorder.ondataavailable = (e) => {
          if (e.data.size > 0) {
            chunksRef.current.push(e.data);
          }
        };

        recorder.onstop = () => {
          const blob = new Blob(chunksRef.current, { type: mimeType });
          resolveStopRef.current?.(blob);
          resolveStopRef.current = null;
        };

        recorder.onerror = () => {
          setError('Lỗi ghi âm');
          resolveStopRef.current?.(null);
          resolveStopRef.current = null;
          cleanup();
        };

        recorder.start(); // Record as a single, fully-formed, standard WebM file to prevent PyAV decoding errors on backend
        setIsRecording(true);

        // Duration timer
        const startTime = Date.now();
        timerRef.current = setInterval(() => {
          setRecordingDuration(Math.floor((Date.now() - startTime) / 1000));
        }, 500);
      } catch (err: any) {
        // Cleanup SpeechRecognition if getUserMedia fails
        await abortNativeRecognition();

        if (err.name === 'NotAllowedError') {
          setError('Chưa cấp quyền Mic');
        } else if (err.name === 'NotFoundError') {
          setError('Không có Mic');
        } else {
          setError(`Lỗi: ${err.message}`);
        }
      }
    } finally {
      isStartingRef.current = false;
    }
  }, [languageHint, onInterimResult, cleanup, abortNativeRecognition, cancelRecording]);

  const transcribeAudio = useCallback(async (blob: Blob): Promise<string | null> => {
    setIsTranscribing(true);
    setError(null);

    try {
      const formData = new FormData();
      const ext = blob.type.includes('webm') ? 'webm' : 'wav';
      formData.append('audio', blob, `recording.${ext}`);
      if (languageHint) {
        formData.append('language', languageHint);
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/voice/transcribe`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'Transcription failed' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const result: TranscriptionResult = await response.json();

      if (!result.text || result.text.trim().length === 0) {
        setError('Lỗi nhận diện');
        return null;
      }

      return result.text.trim();
    } catch (err: any) {
      setError(err.message || 'Lỗi nhận diện');
      return null;
    } finally {
      setIsTranscribing(false);
    }
  }, [languageHint]);

  const stopRecording = useCallback(async (): Promise<string | null> => {
    // Prevent parallel starts/stops caused by double clicks or rapid interactions
    if (isStoppingRef.current || isStartingRef.current) {
      console.warn('VoiceRecorder: stopRecording call blocked due to active transition lock');
      return null;
    }
    isStoppingRef.current = true;

    try {
      // Immediately stop the duration timer so the UI counter freezes instantly
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }

      // 1. Stop native SpeechRecognition session and wait for its completion
      await stopNativeRecognition();
      recognitionRef.current = null;

      // 2. Stop parallel MediaRecorder
      const recorder = mediaRecorderRef.current;
      if (!recorder || recorder.state === 'inactive') {
        cleanup();
        setIsRecording(false);
        return null;
      }

      const blobPromise = new Promise<Blob | null>((resolve) => {
        resolveStopRef.current = resolve;
      });

      recorder.stop();
      setIsRecording(false);

      const blob = await blobPromise;
      cleanup();

      // Clear global pointer
      if (activeRecorderCancelFn === cancelRecording) {
        activeRecorderCancelFn = null;
      }

      // 3. Hybrid Result Processing:
      // If native speech recognition was successful, return it immediately (saves backend CPU entirely!).
      const nativeText = nativeTranscriptRef.current.trim();
      if (didGetNativeResultRef.current && nativeText) {
        console.log('Hybrid STT: Using native SpeechRecognition transcript:', nativeText);
        return nativeText;
      }

      // 4. Fallback to self-hosted faster-whisper API on backend
      if (!blob || blob.size < 100) {
        setError('Ghi âm quá ngắn');
        return null;
      }

      console.log('Hybrid STT: Falling back to backend Whisper transcription...');
      return await transcribeAudio(blob);
    } catch (e: any) {
      setError(e.message || 'Lỗi nhận diện');
      return null;
    } finally {
      isStoppingRef.current = false;
    }
  }, [cleanup, transcribeAudio, stopNativeRecognition, cancelRecording]);

  return {
    isRecording,
    isTranscribing,
    recordingDuration,
    error,
    startRecording,
    stopRecording,
    cancelRecording,
    clearError,
  };
}
