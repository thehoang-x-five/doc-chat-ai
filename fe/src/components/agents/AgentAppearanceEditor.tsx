import { useEffect, useRef, useState } from 'react';
import { ImagePlus, X } from 'lucide-react';
import type { AgentIdentity, AgentAppearance } from '@/lib/agentIdentity';
import { AgentAvatar } from './AgentAvatar';

export function AgentAppearanceEditor({ agent, vi, disabled, onChange }: { agent: AgentIdentity; vi: boolean; disabled: boolean; onChange: (appearance: AgentAppearance) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const sequence = useRef(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => () => { sequence.current += 1; }, []);
  const upload = async (file?: File) => {
    if (!file) return;
    const request = ++sequence.current;
    setError(''); setBusy(true);
    let bitmap: ImageBitmap | null = null;
    try {
      if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 5 * 1024 * 1024) throw new Error(vi ? 'Chọn PNG, JPEG hoặc WebP tối đa 5 MB.' : 'Choose PNG, JPEG or WebP up to 5 MB.');
      bitmap = await createImageBitmap(file);
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 128;
      const context = canvas.getContext('2d');
      if (!context) throw new Error(vi ? 'Không đọc được ảnh.' : 'Could not read image.');
      const side = Math.min(bitmap.width, bitmap.height);
      context.drawImage(bitmap, (bitmap.width - side) / 2, (bitmap.height - side) / 2, side, side, 0, 0, 128, 128);
      if (request === sequence.current) onChange({ ...agent.appearance, image: canvas.toDataURL('image/png') });
    } catch (cause) { if (request === sequence.current) setError(cause instanceof Error ? cause.message : 'Invalid image'); }
    finally { bitmap?.close(); if (request === sequence.current) setBusy(false); }
  };
  return <div className="space-y-2" data-agent-appearance>
    <span className="text-xs">{vi ? 'Ảnh đại diện' : 'Avatar'}</span>
    <div className="flex flex-wrap items-center gap-2">
      <AgentAvatar agent={agent} size={40} />
      <input ref={input} hidden type="file" accept="image/png,image/jpeg,image/webp" data-agent-avatar-upload disabled={disabled || busy} onChange={event => { void upload(event.target.files?.[0]); event.target.value = ''; }} />
      <button type="button" className="workspace-icon-button" disabled={disabled || busy} title={vi ? 'Tải ảnh đại diện' : 'Upload avatar'} aria-label={vi ? 'Tải ảnh đại diện' : 'Upload avatar'} onClick={() => input.current?.click()}><ImagePlus size={16} /></button>
      {agent.appearance?.image && <button type="button" className="workspace-icon-button" disabled={disabled || busy} aria-label={vi ? 'Bỏ ảnh đại diện' : 'Remove avatar'} title={vi ? 'Bỏ ảnh đại diện' : 'Remove avatar'} onClick={() => onChange({ ...agent.appearance, image: null })}><X size={16} /></button>}
      <input type="color" aria-label={vi ? 'Màu đại diện' : 'Avatar color'} value={agent.appearance?.color || '#0f766e'} disabled={disabled || busy} className="h-7 w-7 cursor-pointer rounded border border-border bg-transparent p-0.5" onChange={event => onChange({ ...agent.appearance, color: event.target.value })} />
    </div>
    {error && <p role="alert" className="text-xs text-destructive">{error}</p>}
  </div>;
}
