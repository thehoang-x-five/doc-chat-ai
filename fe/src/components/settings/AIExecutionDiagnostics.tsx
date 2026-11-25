import { useState } from 'react';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, ChevronDown, ChevronRight, Loader2, RefreshCw } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { sessionGeneration } from '@/lib/sessionScope';
import { executionCounts, executionDuration, type ExecutionSurface, type ExecutionStatus } from '@/lib/executionDiagnostics';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import './execution-diagnostics.css';

export default function AIExecutionDiagnostics() {
  const { user } = useAuth();
  const { language } = useI18n();
  const vi = language === 'vi';
  const [minutes, setMinutes] = useState(60);
  const [surface, setSurface] = useState<ExecutionSurface | 'all'>('all');
  const [trace, setTrace] = useState<string | null>(null);
  const [acknowledging, setAcknowledging] = useState('');
  const [mutationError, setMutationError] = useState(false);
  const client = useQueryClient();
  const generation = sessionGeneration();
  const scope = ['execution-diagnostics', user?.id, generation, minutes, surface];
  const active = user?.role === 'admin';
  const parameters = { minutes, surface: surface === 'all' ? undefined : surface };
  const summary = useQuery({
    queryKey: [...scope, 'summary'], enabled: active, retry: false,
    queryFn: ({ signal }) => apiClient.getExecutionSummary(parameters, signal),
  });
  const spans = useInfiniteQuery({
    queryKey: [...scope, 'spans'], enabled: active, retry: false, initialPageParam: 0,
    queryFn: ({ signal, pageParam }) => apiClient.getExecutionSpans({ ...parameters, offset: pageParam }, signal),
    getNextPageParam: page => page.next_offset ?? undefined,
  });
  const detail = useInfiniteQuery({
    queryKey: [...scope, 'trace', trace], enabled: active && Boolean(trace), retry: false, initialPageParam: 0,
    queryFn: ({ signal, pageParam }) => apiClient.getExecutionTrace(trace!, pageParam, signal),
    getNextPageParam: page => page.next_offset ?? undefined,
  });
  const labels: Record<ExecutionStatus, string> = vi
    ? { running: 'Chưa đóng', succeeded: 'Thành công', failed: 'Lỗi', cancelled: 'Đã dừng' }
    : { running: 'Unclosed', succeeded: 'Succeeded', failed: 'Failed', cancelled: 'Cancelled' };
  const refresh = () => {
    setMutationError(false);
    void summary.refetch(); void spans.refetch();
    if (trace) void detail.refetch();
  };
  const acknowledge = async (key: string) => {
    if (acknowledging) return;
    setAcknowledging(key); setMutationError(false);
    try {
      await apiClient.acknowledgeExecutionAlert(key);
      if (sessionGeneration() === generation) await client.invalidateQueries({ queryKey: ['execution-diagnostics', user?.id, generation] });
    } catch { if (sessionGeneration() === generation) setMutationError(true); }
    finally { if (sessionGeneration() === generation) setAcknowledging(''); }
  };
  if (!active) return null;
  const data = summary.isError ? undefined : summary.data;
  const rows = spans.isError ? [] : [...new Map((spans.data?.pages.flatMap(page => page.items) || []).map(row => [row.span_id, row])).values()];
  const traceRows = detail.isError ? [] : detail.data?.pages.flatMap(page => page.items) || [];
  const counts = data && executionCounts(data);
  return <section className="execution-diagnostics" data-execution-diagnostics>
    <header className="execution-toolbar">
      <h2>{vi ? 'Giám sát AI' : 'AI Diagnostics'}</h2>
      <Select value={String(minutes)} onValueChange={value => { setMinutes(Number(value)); setTrace(null); }}>
        <SelectTrigger aria-label={vi ? 'Khoảng thời gian' : 'Time window'}><SelectValue /></SelectTrigger>
        <SelectContent>{[[15, vi ? '15 phút' : '15 minutes'], [60, vi ? '1 giờ' : '1 hour'], [1440, vi ? '24 giờ' : '24 hours']].map(([value, label]) => <SelectItem key={value} value={String(value)}>{label}</SelectItem>)}</SelectContent>
      </Select>
      <Select value={surface} onValueChange={value => { setSurface(value as typeof surface); setTrace(null); }}>
        <SelectTrigger aria-label={vi ? 'Phạm vi' : 'Surface'}><SelectValue /></SelectTrigger>
        <SelectContent>{['all', 'chat', 'agent', 'group', 'notebook', 'study'].map(value => <SelectItem key={value} value={value}>{({ all: vi ? 'Tất cả' : 'All', chat: 'Chat', agent: 'Agent', group: vi ? 'Nhóm' : 'Team', notebook: vi ? 'Sổ tay' : 'Notebook', study: 'Study' })[value]}</SelectItem>)}</SelectContent>
      </Select>
      <Button size="icon" variant="ghost" onClick={refresh} disabled={summary.isFetching || spans.isFetching} title={vi ? 'Tải lại' : 'Refresh'} aria-label={vi ? 'Tải lại' : 'Refresh'}><RefreshCw size={15} /></Button>
    </header>
    {(summary.isPending || spans.isPending) && <div className="execution-state" role="status"><Loader2 size={16} className="animate-spin" /></div>}
    {(summary.isError || spans.isError || mutationError) && <p role="alert">{vi ? 'Không tải được dữ liệu giám sát.' : 'Diagnostics could not be loaded.'}</p>}
    {data && <>
      <div className="execution-totals">
        {counts && (Object.keys(counts) as ExecutionStatus[]).map(status => <div key={status}><span>{labels[status]}</span><strong data-execution-count={status}>{counts[status]}</strong></div>)}
        <div><span>{vi ? 'Tiến trình' : 'Processes'}</span><strong>{data.instances.filter(row => !row.stale).length}</strong></div>
        <div><span>{vi ? 'Lưu giữ' : 'Retention'}</span><strong>{data.retention_days} {vi ? 'ngày' : 'days'}</strong></div>
      </div>
      {(!data.enabled || data.unclosed_spans > 0 || data.instances.some(row => row.stale || row.dropped || row.write_failures)) &&
        <p className="execution-warning" role="status">{vi ? 'Telemetry có thể thiếu' : 'Telemetry may be incomplete'} · {data.unclosed_spans} {vi ? 'span chưa đóng' : 'unclosed spans'} · {data.instances.reduce((sum, row) => sum + row.dropped, 0)} {vi ? 'sự kiện bị bỏ' : 'dropped events'}</p>}
      <section className="execution-section"><h3>{vi ? 'Cảnh báo' : 'Alerts'}</h3>
        {data.alerts.length === 0 ? <p className="execution-muted">{vi ? 'Không có cảnh báo' : 'No alerts'}</p> : data.alerts.map(alert => <div className="execution-alert" key={alert.alert_key}>
          <div><strong>{alert.surface} / {alert.operation}</strong><span>{alert.kind === 'error_rate' ? `${(alert.observed * 100).toFixed(0)}% / ${(alert.threshold * 100).toFixed(0)}%` : `${executionDuration(alert.observed)} / ${executionDuration(alert.threshold)}`}</span><small>{new Date(alert.window_start).toLocaleString(language)} · n={alert.sample_count} · {alert.kind === 'error_rate' ? vi ? 'Tỷ lệ lỗi' : 'Error rate' : 'p95'}</small></div>
          <Button size="icon" variant="outline" title={alert.acknowledged_at ? vi ? 'Đã xác nhận' : 'Acknowledged' : vi ? 'Xác nhận cảnh báo' : 'Acknowledge alert'} aria-label={vi ? 'Xác nhận cảnh báo' : 'Acknowledge alert'} disabled={Boolean(alert.acknowledged_at) || Boolean(acknowledging)} onClick={() => void acknowledge(alert.alert_key)}><Check size={14} /></Button>
        </div>)}
      </section>
      <section className="execution-section"><h3>{vi ? 'Tiến trình' : 'Processes'}</h3><div className="execution-table-scroll"><table><thead><tr><th>ID</th><th>{vi ? 'Ghi nhận cuối' : 'Last seen'}</th><th>{vi ? 'Chờ ghi' : 'Queued'}</th><th>{vi ? 'Bị bỏ' : 'Dropped'}</th><th>{vi ? 'Lỗi ghi' : 'Write failures'}</th></tr></thead><tbody>
        {data.instances.map(row => <tr key={row.instance_id}><td title={row.instance_id}><code>{row.instance_id.slice(0, 10)}</code>{row.stale ? ' !' : ''}</td><td>{new Date(row.last_seen_at).toLocaleTimeString(language)}</td><td>{row.queued}</td><td>{row.dropped}</td><td>{row.write_failures}</td></tr>)}
      </tbody></table></div></section>
    </>}
    <section className="execution-section"><h3>Trace</h3>
      {!spans.isPending && !spans.isError && rows.length === 0 && <p className="execution-muted">{vi ? 'Chưa có dữ liệu' : 'No data'}</p>}
      <div className="execution-table-scroll"><table><thead><tr><th>Trace</th><th>{vi ? 'Phạm vi' : 'Surface'}</th><th>{vi ? 'Trạng thái' : 'Status'}</th><th>{vi ? 'Thời gian' : 'Duration'}</th></tr></thead><tbody>
        {rows.map(row => <tr key={row.span_id}><td><button className="execution-trace-button" title={row.trace_id} onClick={() => setTrace(trace === row.trace_id ? null : row.trace_id)} aria-expanded={trace === row.trace_id}><ChevronRight size={13} /><code>{row.trace_id.slice(0, 12)}</code></button></td><td>{row.surface}<small>{row.operation}</small></td><td data-status={row.status}>{labels[row.status]}<small>{row.error_code === 'none' ? '' : row.error_code}</small></td><td>{executionDuration(row.duration_ms)}</td></tr>)}
      </tbody></table></div>
      {spans.hasNextPage && <Button variant="ghost" size="sm" onClick={() => void spans.fetchNextPage()} disabled={spans.isFetchingNextPage}><ChevronDown size={14} />{vi ? 'Xem thêm' : 'Load more'}</Button>}
    </section>
    {trace && <section className="execution-section" data-execution-trace><h3>Trace <code>{trace}</code></h3>
      {detail.isPending && <Loader2 size={16} className="animate-spin" />}
      {detail.isError && <p role="alert">{vi ? 'Không tải được trace.' : 'Trace could not be loaded.'}</p>}
      <ol className="execution-trace-list">{traceRows.map(row => <li key={row.span_id}><div><code title={row.span_id}>{row.span_id.slice(0, 10)}</code><strong>{row.surface} / {row.operation}</strong><span>{labels[row.status]} · {executionDuration(row.duration_ms)}</span></div><small>{row.parent_span_id ? `↳ ${row.parent_span_id.slice(0, 10)}` : vi ? 'Gốc' : 'Root'} · {new Date(row.started_at).toLocaleString(language)}{row.error_code !== 'none' ? ` · ${row.error_code}` : ''}</small></li>)}</ol>
      {detail.hasNextPage && <Button variant="ghost" size="sm" onClick={() => void detail.fetchNextPage()} disabled={detail.isFetchingNextPage}><ChevronDown size={14} />{vi ? 'Xem thêm' : 'Load more'}</Button>}
    </section>}
  </section>;
}
