import type { SourcePolicy } from './api';

export function sourcePolicyLabel(policy: SourcePolicy, vi: boolean): string {
  if (policy.state === 'error' || policy.state === 'unavailable') return vi ? 'Chưa đọc được nguồn' : 'Sources unavailable';
  if (policy.state === 'conflict') return vi ? 'Cần đối chiếu nguồn mâu thuẫn' : 'Conflicting evidence';
  if (policy.basis === 'background') return vi ? 'Kiến thức AI · Chưa đối chiếu nguồn' : 'AI knowledge · Not source verified';
  if (policy.state === 'supported') return vi ? 'Đã đối chiếu các nhận định với nguồn' : 'Catalogued claims checked against sources';
  return vi ? 'Nguồn chưa đủ cho toàn bộ yêu cầu' : 'Incomplete source support';
}

export function publicSourceUrl(value?: string | null): string | undefined {
  if (!value) return;
  try {
    const url = new URL(value);
    if (url.protocol === 'https:' && !url.username && !url.password) return url.href;
  } catch { /* A malformed URL is not an external link. */ }
}
