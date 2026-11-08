import mammoth from 'mammoth';
import { validateNoteDocx, wordTextToNote } from './notebookImport';

self.onmessage = async (event: MessageEvent<{ arrayBuffer: ArrayBuffer; name: string }>) => {
  try {
    validateNoteDocx(new Uint8Array(event.data.arrayBuffer));
    const result = await mammoth.extractRawText({ arrayBuffer: event.data.arrayBuffer });
    if (result.messages.some(message => message.type === 'error')) throw new Error('invalid-word');
    self.postMessage({ markdown: wordTextToNote(result.value, event.data.name) });
  } catch (error) {
    const code = error instanceof Error && ['word-size', 'text-size', 'empty-word'].includes(error.message) ? error.message : 'invalid-word';
    self.postMessage({ error: code });
  }
};
self.postMessage({ ready: true });
