import { unzipSync } from 'fflate';

export const NOTE_TEXT_LIMIT = 120000;
export const NOTE_WORD_LIMIT = 5 * 1024 * 1024;

export function validateNoteDocx(bytes: Uint8Array) {
  if (!bytes.length || bytes.length > NOTE_WORD_LIMIT) throw new Error('word-size');
  let count = 0;
  let total = 0;
  const names = new Set<string>();
  try {
    // Inspect ZIP directory sizes without inflating attachments or embedded objects.
    unzipSync(bytes, { filter: file => {
      count++;
      total += file.originalSize;
      if (count > 200 || total > 20 * 1024 * 1024 || file.originalSize > 4 * 1024 * 1024 ||
          file.originalSize > Math.max(100000, file.size * 200) || names.has(file.name) ||
          /(?:^|\/)(?:\.\.|vbaProject\.bin)(?:\/|$)/i.test(file.name) || /word\/(?:embeddings|activeX)\//i.test(file.name)) throw new Error('invalid-word');
      names.add(file.name);
      return false;
    } });
  } catch { throw new Error('invalid-word'); }
  if (!names.has('[Content_Types].xml') || !names.has('word/document.xml')) throw new Error('invalid-word');
}

export function wordTextToNote(text: string, filename: string) {
  const body = text.replace(/\r\n?/g, '\n').trim();
  if (!body || body.includes('\u0000')) throw new Error('empty-word');
  // Word text is data, not executable HTML or Markdown links/images.
  const escape = (value: string) => value.replace(/[\\`*_{}[\]()<>#!|~+.-]/g, '\\$&');
  const title = filename.replace(/\.docx$/i, '').replace(/[\r\n]/g, ' ').trim();
  const markdown = `# ${escape(title || 'Word')}\n\n${escape(body)}\n`;
  if (new TextEncoder().encode(markdown).length > NOTE_TEXT_LIMIT) throw new Error('text-size');
  return markdown;
}

