import { NOTE_TEXT_LIMIT, NOTE_WORD_LIMIT } from './notebookImport';

export async function importNoteFile(file: File, signal: AbortSignal): Promise<{ markdown: string; word: boolean }> {
  const word = /\.docx$/i.test(file.name);
  if (!word && !/\.(md|markdown|txt)$/i.test(file.name)) throw new Error('extension');
  if (file.size > (word ? NOTE_WORD_LIMIT : NOTE_TEXT_LIMIT)) throw new Error(word ? 'word-size' : 'text-size');
  if (!word) {
    const markdown = await file.text();
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    if (markdown.includes('\u0000')) throw new Error('invalid-text');
    return { markdown, word: false };
  }
  const arrayBuffer = await file.arrayBuffer();
  if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./notebookWord.worker.ts', import.meta.url), { type: 'module' });
    const finish = (error?: Error, markdown?: string) => {
      clearTimeout(timeout); signal.removeEventListener('abort', abort); worker.terminate();
      if (error) reject(error); else resolve({ markdown: markdown!, word: true });
    };
    const abort = () => finish(new DOMException('Aborted', 'AbortError'));
    // Allow the worker module to load before starting the conversion deadline.
    let timeout = setTimeout(() => finish(new Error('word-timeout')), 30000);
    let started = false;
    signal.addEventListener('abort', abort, { once: true });
    worker.onmessage = event => {
      const value = event.data as { ready?: boolean; markdown?: string; error?: string };
      if (value.ready && !started) {
        started = true; clearTimeout(timeout);
        timeout = setTimeout(() => finish(new Error('word-timeout')), 10000);
        worker.postMessage({ arrayBuffer, name: file.name }, [arrayBuffer]);
      } else if (typeof value.markdown === 'string') finish(undefined, value.markdown);
      else finish(new Error(value.error || 'invalid-word'));
    };
    worker.onerror = event => { event.preventDefault(); finish(new Error('invalid-word')); };
  });
}
