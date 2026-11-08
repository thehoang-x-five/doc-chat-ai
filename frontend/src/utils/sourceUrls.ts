export function isYoutubeUrl(value: string): boolean {
  try {
    const parsed = new URL(value);
    if (!['http:', 'https:'].includes(parsed.protocol)) return false;
    const host = parsed.hostname.toLowerCase();
    return ['youtube.com', 'youtu.be'].some(domain => host === domain || host.endsWith(`.${domain}`));
  } catch {
    return false;
  }
}
