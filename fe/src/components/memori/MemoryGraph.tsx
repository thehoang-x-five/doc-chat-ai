import { useMemo, useRef, useState } from 'react';
import { Expand, Minus, Network, Plus, RotateCcw, X } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { buildMemoryGraph, memoryNeighbours } from '@/lib/memoryGraph';
import type { MemoriStats, MemoriTriple } from '@/types/memori';

// Visual reference: DeepTutor/web/components/memory/MemoryGraph.tsx (Apache-2.0).
// TheDocAI uses its own typed triples, not DeepTutor's L1/L2/L3 memory files.
export function MemoryGraph({ triples, stats, loading, failed, retry }: {
  triples: MemoriTriple[]; stats?: MemoriStats; loading: boolean; failed: boolean; retry: () => void;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [selected, setSelected] = useState<string | null>(null);
  const [expanded, setExpanded] = useState(false);
  const [view, setView] = useState({ scale: 1, x: 0, y: 0 });
  const [search, setSearch] = useState('');
  const drag = useRef<{ pointer: number; x: number; y: number; originX: number; originY: number; moved: boolean } | null>(null);
  const graph = useMemo(() => buildMemoryGraph(triples), [triples]);
  const active = graph.nodes.find(node => node.id === selected);
  const neighbours = memoryNeighbours(graph.edges, active?.id ?? null);
  const byId = new Map(graph.nodes.map(node => [node.id, node]));
  const size = graph.radius * 2;
  const zoom = (factor: number) => setView(old => ({ ...old, scale: Math.max(0.4, Math.min(6, old.scale * factor)) }));
  const reset = () => { setView({ scale: 1, x: 0, y: 0 }); setSelected(null); setSearch(''); };
  return <section className={`memory-graph ${expanded ? 'is-expanded' : ''}`} data-memory-graph>
    <div className="memory-section-heading">
      <Network size={14} /><h4>{vi ? 'Đồ thị bộ nhớ' : 'Memory graph'}</h4>
      <button className="workspace-icon-button" onClick={() => setExpanded(!expanded)} title={vi ? 'Mở rộng đồ thị' : 'Expand graph'} aria-label={vi ? 'Mở rộng đồ thị' : 'Expand graph'} aria-expanded={expanded}>{expanded ? <X size={14} /> : <Expand size={14} />}</button>
    </div>
    <div className="memory-graph-stats">
      <span>{stats?.totalFacts ?? '—'} {vi ? 'sự kiện' : 'facts'}</span>
      <span>{stats?.totalTriples ?? '—'} {vi ? 'quan hệ' : 'relations'}</span>
    </div>
    {failed ? <div className="memory-empty" role="alert">{vi ? 'Không tải được đồ thị hoặc thống kê.' : 'Graph or statistics unavailable.'}<button onClick={retry}>{vi ? 'Thử lại' : 'Retry'}</button></div>
      : loading && !graph.nodes.length ? <div className="memory-empty" role="status">{vi ? 'Đang tải đồ thị…' : 'Loading graph…'}</div>
        : !graph.nodes.length ? <div className="memory-empty">{vi ? 'Chưa có quan hệ đã làm giàu.' : 'No enriched relations yet.'}</div>
          : <>
            <input className="memory-input memory-graph-search" aria-label={vi ? 'Tìm thực thể' : 'Find entity'} placeholder={vi ? 'Tìm thực thể…' : 'Find entity…'} value={search} onChange={event => setSearch(event.target.value)} />
            <svg className="memory-graph-canvas" viewBox={`${-graph.radius} ${-graph.radius} ${size} ${size}`} role="group" aria-label={vi ? 'Mạng quan hệ bộ nhớ' : 'Memory relation network'}
              onWheel={event => { event.stopPropagation(); zoom(event.deltaY < 0 ? 1.12 : 1 / 1.12); }}
              onPointerDown={event => {
                if (event.button !== 0) return;
                if ((event.target as Element).closest('.memory-node')) return;
                const x = event.clientX, y = event.clientY;
                drag.current = { pointer: event.pointerId, x, y, originX: view.x, originY: view.y, moved: false };
                event.currentTarget.setPointerCapture(event.pointerId);
              }}
              onPointerMove={event => {
                const state = drag.current;
                if (!state || state.pointer !== event.pointerId) return;
                const dx = event.clientX - state.x, dy = event.clientY - state.y;
                if (Math.abs(dx) + Math.abs(dy) < 5 && !state.moved) return;
                state.moved = true;
                const rect = event.currentTarget.getBoundingClientRect();
                const units = size / Math.min(rect.width, rect.height);
                setView(old => ({ ...old, x: state.originX + dx * units, y: state.originY + dy * units }));
              }}
              onPointerUp={event => { if (drag.current?.moved) event.preventDefault(); }}
              onClick={event => { if (drag.current?.moved) { drag.current = null; return; } if (event.target === event.currentTarget) setSelected(null); drag.current = null; }}
              onPointerCancel={() => { drag.current = null; }}>
              <g transform={`translate(${view.x},${view.y}) scale(${view.scale})`}>
                {[1, 2, 3].filter(ring => ring * 92 < graph.radius).map(ring => <circle key={ring} r={ring * 92} className="memory-orbit" />)}
                {graph.edges.map(edge => {
                  const a = byId.get(edge.source)!, b = byId.get(edge.target)!;
                  const highlighted = !active || edge.source === active.id || edge.target === active.id;
                  return <path key={edge.id} d={a.id === b.id ? `M${a.x},${a.y} c-42,-45 42,-45 0,0` : `M${a.x},${a.y} L${b.x},${b.y}`} className="memory-edge" opacity={highlighted ? 0.65 : 0.12}><title>{a.label} → {edge.predicate} → {b.label}</title></path>;
                })}
                {graph.nodes.map(node => {
                  const match = !search || node.label.toLocaleLowerCase().includes(search.toLocaleLowerCase());
                  const lit = match && (!neighbours || neighbours.has(node.id));
                  return <g key={node.id} role="button" tabIndex={0} aria-label={`${node.label} (${node.type})`} aria-pressed={selected === node.id}
                    className={`memory-node ${selected === node.id ? 'is-selected' : ''}`} opacity={lit ? 1 : 0.2}
                    onClick={event => { event.stopPropagation(); if (!drag.current?.moved) setSelected(selected === node.id ? null : node.id); drag.current = null; }}
                    onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); setSelected(selected === node.id ? null : node.id); } }}>
                    <circle cx={node.x} cy={node.y} r={Math.min(15, 5 + Math.sqrt(node.degree) * 2)} className={`memory-node-dot memory-kind-${['person', 'concept', 'organization'].includes(node.type) ? node.type : 'other'}`} />
                    <text x={node.x} y={node.y + 27} textAnchor="middle">{node.label.length > 20 ? `${node.label.slice(0, 18)}…` : node.label}</text>
                    <title>{node.label} · {node.type}</title>
                  </g>;
                })}
              </g>
            </svg>
            <div className="memory-graph-controls">
              <span>{graph.nodes.length} {vi ? 'nút' : 'nodes'} · {graph.edges.length} {vi ? 'cạnh đã tải' : 'loaded edges'}</span>
              <button className="workspace-icon-button" onClick={() => zoom(1 / 1.3)} title={vi ? 'Thu nhỏ' : 'Zoom out'} aria-label={vi ? 'Thu nhỏ' : 'Zoom out'}><Minus size={14} /></button>
              <button className="workspace-icon-button" onClick={reset} title={vi ? 'Căn lại đồ thị' : 'Reset graph'} aria-label={vi ? 'Căn lại đồ thị' : 'Reset graph'}><RotateCcw size={14} /></button>
              <button className="workspace-icon-button" onClick={() => zoom(1.3)} title={vi ? 'Phóng to' : 'Zoom in'} aria-label={vi ? 'Phóng to' : 'Zoom in'}><Plus size={14} /></button>
            </div>
            {active && <div className="memory-node-detail" data-memory-node-detail>
              <div>{active.label}<span className="memory-muted"> · {active.type}</span></div>
              {graph.edges.filter(edge => edge.source === active.id || edge.target === active.id).map(edge => <p key={edge.id}>{byId.get(edge.source)!.label} → {edge.predicate} → {byId.get(edge.target)!.label}</p>)}
            </div>}
          </>}
  </section>;
}
