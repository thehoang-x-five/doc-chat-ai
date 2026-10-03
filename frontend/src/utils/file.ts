import { ALLOWED_EXTENSIONS, HighlightMatch, MAX_FILE_SIZE } from '@/types';

const VIDEO_EXTENSIONS = new Set([
  'mp4', 'webm', 'mov', 'mkv', 'avi', 'mpeg', 'mpg', '3gp', '3g2',
]);

export type FileValidationErrorCode = 'video_not_supported' | 'type_not_supported' | 'file_too_large';

export type FileValidationResult =
  | { valid: true }
  | { valid: false; code: FileValidationErrorCode; extension: string; maxSize?: string };

export function formatBytes(bytes: number): string {
  if (!bytes) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
}

export function getFileExtension(filename: string): string {
  return filename.split('.').pop()?.toLowerCase() || '';
}

export function validateFile(file: File): FileValidationResult {
  const ext = getFileExtension(file.name);
  const mimeType = (file.type || '').toLowerCase();
  if (VIDEO_EXTENSIONS.has(ext) || mimeType.startsWith('video/')) {
    return { valid: false, code: 'video_not_supported', extension: ext };
  }
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return { valid: false, code: 'type_not_supported', extension: ext };
  }
  if (file.size > MAX_FILE_SIZE) {
    return {
      valid: false,
      code: 'file_too_large',
      extension: ext,
      maxSize: formatBytes(MAX_FILE_SIZE),
    };
  }
  return { valid: true };
}

export function isImageFile(file: File) {
  return file.type.startsWith('image/');
}

export function isPdfFile(file: File) {
  return file.type === 'application/pdf';
}

export function createObjectUrl(file: File) {
  return URL.createObjectURL(file);
}

export function revokeObjectUrl(url?: string) {
  if (url) URL.revokeObjectURL(url);
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function generateId(prefix = 'id') {
  return `${prefix}-${Math.random().toString(36).slice(2, 9)}`;
}

export function readFileAsText(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ''));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(file);
  });
}

export function findMatches(text: string, query: string): HighlightMatch[] {
  if (!query.trim()) return [];
  const regex = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
  const matches: HighlightMatch[] = [];
  let match;
  while ((match = regex.exec(text)) !== null) {
    matches.push({ start: match.index, end: match.index + match[0].length });
  }
  return matches;
}
