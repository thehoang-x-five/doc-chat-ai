import { useEffect, useState } from 'react';
import { Globe, RefreshCw } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';

type Capabilities = { available: boolean; max_queries: number; max_pages: number; expires_in: number };

export function WebResearchStatus({ vi }: { vi: boolean }) {
  const [value, setValue] = useState<Capabilities>();
  const [failed, setFailed] = useState(false);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let alive = true;
    const session = sessionGeneration();
    setLoading(true); setFailed(false); setValue(undefined);
    void apiClient.request<Capabilities>('/api/v1/chat/research/capabilities', {}, true).then(result => {
      if (alive && isCurrentSession(session)) setValue(result);
    }).catch(() => { if (alive && isCurrentSession(session)) setFailed(true); })
      .finally(() => { if (alive && isCurrentSession(session)) setLoading(false); });
    return () => { alive = false; };
  }, [revision]);
  const status = loading ? (vi ? 'Đang kiểm tra' : 'Checking') : failed ? (vi ? 'Chưa đọc được trạng thái' : 'Status unavailable')
    : value?.available ? (vi ? 'Sẵn sàng' : 'Available') : (vi ? 'Chưa cấu hình' : 'Not configured');
  return <section className="flex min-w-0 flex-wrap items-center gap-3 px-3 py-2 text-sm" data-web-research-status>
    <Globe size={16} className="shrink-0 text-muted-foreground" />
    <span>{vi ? 'Tìm kiếm web' : 'Web research'}</span>
    <span role="status" className="text-xs text-muted-foreground">{status}</span>
    {value?.available && <span className="text-xs text-muted-foreground">Brave Search · {value.max_queries} {vi ? 'truy vấn' : 'queries'} · {value.max_pages} {vi ? 'trang' : 'pages'}</span>}
    <button type="button" onClick={() => setRevision(current => current + 1)} disabled={loading}
      title={vi ? 'Kiểm tra dịch vụ web' : 'Check web service'} aria-label={vi ? 'Kiểm tra dịch vụ web' : 'Check web service'}
      className="workspace-icon-button ml-auto"><RefreshCw size={14} className={loading ? 'animate-spin' : ''} /></button>
  </section>;
}
