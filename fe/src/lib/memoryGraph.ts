import type { MemoriTriple } from '../types/memori.ts';

export interface MemoryNode { id: string; label: string; type: string; x: number; y: number; degree: number }
export interface MemoryEdge { id: string; source: string; target: string; predicate: string }

// Typed entity identity is retained: a person and a concept with the same name are not one node.
export function buildMemoryGraph(triples: MemoriTriple[]) {
  const nodes = new Map<string, MemoryNode>();
  const edges = new Map<string, MemoryEdge>();
  const entity = (label: string, type?: string) => {
    const clean = label.trim();
    const kind = type?.trim().toLowerCase() || 'entity';
    const id = JSON.stringify([kind, clean.toLocaleLowerCase()]);
    if (!nodes.has(id)) nodes.set(id, { id, label: clean, type: kind, x: 0, y: 0, degree: 0 });
    return id;
  };
  for (const triple of triples) {
    if (!triple.subjectName.trim() || !triple.objectName.trim() || !triple.predicate.trim()) continue;
    const source = entity(triple.subjectName, triple.subjectType);
    const target = entity(triple.objectName, triple.objectType);
    const predicate = triple.predicate.trim();
    const id = JSON.stringify([source, predicate, target]);
    if (edges.has(id)) continue;
    edges.set(id, { id, source, target, predicate });
    nodes.get(source)!.degree++;
    if (source !== target) nodes.get(target)!.degree++;
  }
  const ordered = [...nodes.values()].sort((a, b) => b.degree - a.degree || a.id.localeCompare(b.id));
  // Concentric, deterministic placement; no simulated or inferred relationships.
  ordered.forEach((node, index) => {
    if (!index) return;
    const ring = Math.floor((index - 1) / 12) + 1;
    const position = (index - 1) % 12;
    const count = Math.min(12, ordered.length - 1 - (ring - 1) * 12);
    const angle = position * Math.PI * 2 / count - Math.PI / 2 + ring * 0.17;
    node.x = Math.cos(angle) * ring * 92;
    node.y = Math.sin(angle) * ring * 92;
  });
  return { nodes: ordered, edges: [...edges.values()], radius: Math.max(120, Math.ceil((ordered.length - 1) / 12) * 92 + 40) };
}

export function memoryNeighbours(edges: MemoryEdge[], selected: string | null): Set<string> | null {
  if (!selected) return null;
  const result = new Set([selected]);
  for (const edge of edges) {
    if (edge.source === selected) result.add(edge.target);
    if (edge.target === selected) result.add(edge.source);
  }
  return result;
}

export function remainingMemorySelection(selected: number[], deleted: number[]): number[] {
  const removed = new Set(deleted);
  return selected.filter(id => !removed.has(id));
}
