/**
 * Knowledge Graph View - interactive memory relationship graph
 */
import { useEffect, useMemo, useState, type CSSProperties } from 'react';
import { Check, ChevronsUpDown, Filter, Network, RefreshCw, Search, ZoomIn, ZoomOut } from 'lucide-react';
import { useMemori } from '@/hooks/useMemori';
import { useI18n } from '@/lib/i18n';
import { Button } from '@/components/ui/button';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { cn } from '@/lib/utils';
import type { MemoriTriple, MemoryType } from '@/types/memori';

interface KnowledgeGraphViewProps {
  workspaceId: string;
  entityId: string;
  limit?: number;
  graphType?: MemoryType | 'all';
}

interface GraphNode {
  id: string;
  label: string;
  type?: string;
  value: number;
  x: number;
  y: number;
}

interface GraphEdge {
  id: string;
  source: string;
  target: string;
  predicate: string;
  triple: MemoriTriple;
}

interface TypeVisual {
  fill: string;
  stroke: string;
  text: string;
  badgeClass?: string;
  badgeStyle?: CSSProperties;
}

const GRAPH_WIDTH = 920;
const GRAPH_HEIGHT = 520;
const CENTER_X = GRAPH_WIDTH / 2;
const CENTER_Y = GRAPH_HEIGHT / 2;

const KNOWN_TYPE_VISUALS: Record<string, TypeVisual> = {
  person: {
    fill: '#dbeafe',
    stroke: '#3b82f6',
    text: '#1d4ed8',
    badgeClass: 'bg-blue-100 text-blue-800 border-blue-200 dark:bg-blue-900/30 dark:text-blue-300 dark:border-blue-800',
  },
  organization: {
    fill: '#f3e8ff',
    stroke: '#a855f7',
    text: '#7e22ce',
    badgeClass: 'bg-purple-100 text-purple-800 border-purple-200 dark:bg-purple-900/30 dark:text-purple-300 dark:border-purple-800',
  },
  concept: {
    fill: '#dcfce7',
    stroke: '#22c55e',
    text: '#15803d',
    badgeClass: 'bg-green-100 text-green-800 border-green-200 dark:bg-green-900/30 dark:text-green-300 dark:border-green-800',
  },
  preference: {
    fill: '#fce7f3',
    stroke: '#ec4899',
    text: '#be185d',
    badgeClass: 'bg-pink-100 text-pink-800 border-pink-200 dark:bg-pink-900/30 dark:text-pink-300 dark:border-pink-800',
  },
  programming_language: {
    fill: '#ffedd5',
    stroke: '#f97316',
    text: '#c2410c',
    badgeClass: 'bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-900/30 dark:text-orange-300 dark:border-orange-800',
  },
  country: {
    fill: '#fee2e2',
    stroke: '#ef4444',
    text: '#b91c1c',
    badgeClass: 'bg-red-100 text-red-800 border-red-200 dark:bg-red-900/30 dark:text-red-300 dark:border-red-800',
  },
  other: {
    fill: '#f1f5f9',
    stroke: '#94a3b8',
    text: '#334155',
    badgeClass: 'bg-muted text-muted-foreground border-border',
  },
};

const FALLBACK_TYPE_PALETTE = [
  { fill: '#ccfbf1', stroke: '#14b8a6', text: '#0f766e' },
  { fill: '#e0e7ff', stroke: '#6366f1', text: '#4338ca' },
  { fill: '#fef3c7', stroke: '#f59e0b', text: '#b45309' },
  { fill: '#cffafe', stroke: '#06b6d4', text: '#0e7490' },
  { fill: '#fae8ff', stroke: '#d946ef', text: '#a21caf' },
  { fill: '#ecfccb', stroke: '#84cc16', text: '#4d7c0f' },
];

const normalizeId = (label: string, type?: string) =>
  `${(type || 'entity').trim().toLowerCase()}:${label}`.trim().toLowerCase();

const formatPredicate = (predicate: string) =>
  predicate.replace(/_/g, ' ');

const formatTypeLabel = (type: string) =>
  formatPredicate(type)
    .split(' ')
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');

const PREDICATE_ALIASES: Record<string, string> = {
  resides_in: 'lives_in',
  living_in: 'lives_in',
  staying_in: 'lives_in',
  employed_at: 'works_at',
  working_at: 'works_at',
  works_for: 'works_at',
  loves: 'likes',
  enjoys: 'likes',
  familiar_with: 'knows',
  understands: 'knows',
  is_learning: 'learning',
  studying: 'learning',
  friend_with: 'friend_of',
  friends_with: 'friend_of',
  acquainted_with: 'knows',
  'bi\u1ebft': 'knows',
  's\u1ed1ng_t\u1ea1i': 'lives_in',
  's\u1ed1ng_\u1edf': 'lives_in',
  'l\u00e0m_vi\u1ec7c_t\u1ea1i': 'works_at',
  'l\u00e0m_vi\u1ec7c_cho': 'works_at',
  'h\u1ecdc_t\u1ea1i': 'studies_at',
  'th\u00edch': 'likes',
  'kh\u00f4ng_th\u00edch': 'dislikes',
  '\u01b0u_ti\u00ean': 'prefers',
  'quan_t\u00e2m_\u0111\u1ebfn': 'interested_in',
  '\u0111ang_h\u1ecdc': 'learning',
};

const getPredicateLabel = (
  predicate: string,
  t: ReturnType<typeof useI18n>['t'],
) => {
  const normalizedPredicate = predicate.trim().toLowerCase().replace(/[\s-]+/g, '_');
  const canonicalPredicate = PREDICATE_ALIASES[normalizedPredicate] || normalizedPredicate;
  const relationTypes = t.memory?.relationTypes as Record<string, string> | undefined;
  return relationTypes?.[canonicalPredicate] || relationTypes?.related_to || formatTypeLabel(canonicalPredicate);
};

const truncateLabel = (label: string, maxLength = 18) =>
  label.length > maxLength ? `${label.slice(0, maxLength - 1)}...` : label;

const hashType = (type: string) =>
  Array.from(type).reduce((hash, char) => hash + char.charCodeAt(0), 0);

const getTypeVisual = (type?: string): TypeVisual => {
  const normalizedType = (type || 'other').trim().toLowerCase();
  const known = KNOWN_TYPE_VISUALS[normalizedType];
  if (known) {
    return known;
  }

  const palette = FALLBACK_TYPE_PALETTE[hashType(normalizedType) % FALLBACK_TYPE_PALETTE.length];
  return {
    ...palette,
    badgeStyle: {
      backgroundColor: palette.fill,
      borderColor: palette.stroke,
      color: palette.text,
    },
  };
};

const getTypeBadgeClass = (type?: string) =>
  getTypeVisual(type).badgeClass || '';

const getTypeBadgeStyle = (type?: string) =>
  getTypeVisual(type).badgeStyle;

const getTypeLabel = (type: string, t: ReturnType<typeof useI18n>['t']) => {
  const normalizedType = type.trim().toLowerCase();

  switch (normalizedType) {
    case 'person':
      return t.memory?.person || 'Person';
    case 'organization':
      return t.memory?.organization || 'Organization';
    case 'concept':
      return t.memory?.concept || 'Concept';
    case 'preference':
      return t.memory?.preference || 'Preference';
    case 'programming_language':
      return t.memory?.programmingLanguage || 'Programming Language';
    case 'country':
      return t.memory?.country || 'Country';
    case 'location':
      return t.memory?.location || 'Location';
    case 'city':
      return t.memory?.city || 'City';
    case 'food':
      return t.memory?.food || 'Food';
    case 'trait':
      return t.memory?.trait || 'Trait';
    case 'attribute':
      return t.memory?.attribute || 'Attribute';
    case 'skill':
      return t.memory?.skill || 'Skill';
    case 'technology':
      return t.memory?.technology || 'Technology';
    case 'project':
      return t.memory?.project || 'Project';
    case 'document':
      return t.memory?.document || 'Document';
    case 'topic':
      return t.memory?.topic || 'Topic';
    case 'language':
      return t.memory?.entityLanguage || 'Language';
    case 'role':
      return t.memory?.role || 'Role';
    case 'profession':
      return t.memory?.profession || 'Profession';
    case 'occupation':
      return t.memory?.occupation || 'Occupation';
    case 'job':
      return t.memory?.job || 'Job';
    case 'job_title':
    case 'job title':
      return t.memory?.jobTitle || 'Job Title';
    case 'career':
      return t.memory?.career || 'Career';
    case 'position':
      return t.memory?.position || 'Position';
    case 'industry':
      return t.memory?.industry || 'Industry';
    case 'expertise':
      return t.memory?.expertise || 'Expertise';
    case 'education':
      return t.memory?.education || 'Education';
    case 'degree':
      return t.memory?.degree || 'Degree';
    case 'school':
      return t.memory?.school || 'School';
    case 'university':
      return t.memory?.university || 'University';
    case 'company':
      return t.memory?.company || 'Company';
    case 'activity':
      return t.memory?.activity || 'Activity';
    case 'action':
      return t.memory?.action || 'Action';
    case 'event':
      return t.memory?.event || 'Event';
    case 'habit':
      return t.memory?.habit || 'Habit';
    case 'routine':
      return t.memory?.routine || 'Routine';
    case 'other':
      return t.memory?.other || 'Other';
    default:
      return formatTypeLabel(type);
  }
};

export function KnowledgeGraphView({
  workspaceId,
  entityId,
  limit = 50,
  graphType = 'all',
}: KnowledgeGraphViewProps) {
  const { t, language } = useI18n();
  const { triples, loading, error, loadKnowledgeGraph } = useMemori(workspaceId, entityId);
  const [zoom, setZoom] = useState(1);
  const [searchQuery, setSearchQuery] = useState('');
  const [predicateFilter, setPredicateFilter] = useState('');
  const [relationPopoverOpen, setRelationPopoverOpen] = useState(false);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const graphQueryType = graphType === 'all' ? undefined : graphType;

  useEffect(() => {
    loadKnowledgeGraph(limit, graphQueryType);
  }, [graphQueryType, loadKnowledgeGraph, limit]);

  useEffect(() => {
    setSelectedNode(null);
    setPredicateFilter('');
  }, [graphType]);

  const predicateOptions = useMemo(
    () => Array.from(new Set(triples.map((triple) => triple.predicate).filter(Boolean))).sort(
      (left, right) => getPredicateLabel(left, t).localeCompare(
        getPredicateLabel(right, t),
        language === 'vi' ? 'vi' : 'en',
      ),
    ),
    [language, t, triples]
  );

  const selectedPredicateLabel = predicateFilter
    ? getPredicateLabel(predicateFilter, t)
    : t.memory?.allRelations || 'All relations';

  const filteredTriples = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return triples.filter((triple) => {
      const matchesPredicate = !predicateFilter || triple.predicate === predicateFilter;
      if (!matchesPredicate) {
        return false;
      }

      if (!query) {
        return true;
      }

      const searchable = [
        triple.subjectName,
        triple.subjectType,
        triple.predicate,
        getPredicateLabel(triple.predicate, t),
        triple.objectName,
        triple.objectType,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();

      return searchable.includes(query);
    });
  }, [predicateFilter, searchQuery, t, triples]);

  const graphData = useMemo(() => {
    const nodeMap = new Map<string, Omit<GraphNode, 'x' | 'y'>>();
    const edges: GraphEdge[] = [];

    const ensureNode = (label: string, type?: string) => {
      const id = normalizeId(label, type);
      const existing = nodeMap.get(id);

      if (existing) {
        nodeMap.set(id, { ...existing, value: existing.value + 1 });
        return id;
      }

      nodeMap.set(id, {
        id,
        label,
        type,
        value: 1,
      });
      return id;
    };

    filteredTriples.forEach((triple, index) => {
      const source = ensureNode(triple.subjectName, triple.subjectType);
      const target = ensureNode(triple.objectName, triple.objectType);

      edges.push({
        id: `${source}-${target}-${triple.predicate}-${index}`,
        source,
        target,
        predicate: triple.predicate,
        triple,
      });
    });

    const baseNodes = Array.from(nodeMap.values()).sort((a, b) => {
      if (b.value !== a.value) {
        return b.value - a.value;
      }
      return a.label.localeCompare(b.label);
    });

    const radius = Math.min(210, 85 + baseNodes.length * 10);
    const nodes: GraphNode[] = baseNodes.map((node, index) => {
      if (baseNodes.length === 1) {
        return { ...node, x: CENTER_X, y: CENTER_Y };
      }

      const angle = (index / baseNodes.length) * Math.PI * 2 - Math.PI / 2;
      return {
        ...node,
        x: CENTER_X + Math.cos(angle) * radius,
        y: CENTER_Y + Math.sin(angle) * radius,
      };
    });

    return {
      nodes,
      edges,
      nodeById: new Map(nodes.map((node) => [node.id, node])),
    };
  }, [filteredTriples]);

  const selectedRelations = useMemo(
    () =>
      selectedNode
        ? graphData.edges.filter((edge) => edge.source === selectedNode || edge.target === selectedNode)
        : graphData.edges,
    [graphData.edges, selectedNode]
  );

  const handleRefresh = () => {
    setSelectedNode(null);
    loadKnowledgeGraph(limit, graphQueryType);
  };

  const handleNodeToggle = (nodeId: string) => {
    setSelectedNode((current) => (current === nodeId ? null : nodeId));
  };

  const renderGraphContent = () => {
    if (error) {
      return (
        <div className="flex h-full items-center justify-center p-6 text-center text-destructive">
          {error}
        </div>
      );
    }

    if (loading && triples.length === 0) {
      return (
        <div className="flex h-full items-center justify-center">
          <div className="flex items-center gap-2 text-muted-foreground">
            <RefreshCw className="h-5 w-5 animate-spin" />
            {t.memory?.loading || 'Loading...'}
          </div>
        </div>
      );
    }

    if (triples.length === 0) {
      return (
        <div className="flex h-full flex-col items-center justify-center p-6 text-center text-muted-foreground">
          <Network className="mb-3 h-12 w-12 opacity-50" />
          <p>{t.memory?.noRelationships || 'No relationships found'}</p>
        </div>
      );
    }

    if (filteredTriples.length === 0) {
      return (
        <div className="flex h-full flex-col items-center justify-center p-6 text-center text-muted-foreground">
          <Filter className="mb-3 h-12 w-12 opacity-50" />
          <p>{t.memory?.graphNoMatches || 'No matching relationships'}</p>
        </div>
      );
    }

    return (
      <svg
        className="h-full min-h-[420px] w-full"
        viewBox={`0 0 ${GRAPH_WIDTH} ${GRAPH_HEIGHT}`}
        role="img"
        aria-label={t.memory?.knowledgeGraph || 'Knowledge Graph'}
      >
        <defs>
          <marker
            id="kg-arrow"
            markerWidth="10"
            markerHeight="10"
            refX="9"
            refY="3"
            orient="auto"
            markerUnits="strokeWidth"
          >
            <path d="M0,0 L0,6 L9,3 z" fill="currentColor" />
          </marker>
        </defs>

        <g transform={`translate(${CENTER_X} ${CENTER_Y}) scale(${zoom}) translate(${-CENTER_X} ${-CENTER_Y})`}>
          {graphData.edges.map((edge) => {
            const source = graphData.nodeById.get(edge.source);
            const target = graphData.nodeById.get(edge.target);
            if (!source || !target) {
              return null;
            }

            const isHighlighted = !selectedNode || edge.source === selectedNode || edge.target === selectedNode;
            const midX = (source.x + target.x) / 2;
            const midY = (source.y + target.y) / 2;

            return (
              <g key={edge.id} className={isHighlighted ? 'opacity-100' : 'opacity-20'}>
                <line
                  x1={source.x}
                  y1={source.y}
                  x2={target.x}
                  y2={target.y}
                  stroke={isHighlighted ? '#64748b' : '#cbd5e1'}
                  strokeWidth={isHighlighted ? 2 : 1.4}
                  markerEnd="url(#kg-arrow)"
                />
                <text
                  x={midX}
                  y={midY - 8}
                  textAnchor="middle"
                  className="fill-muted-foreground text-[11px] capitalize"
                  pointerEvents="none"
                >
                  {truncateLabel(getPredicateLabel(edge.predicate, t), 22)}
                </text>
              </g>
            );
          })}

          {graphData.nodes.map((node) => {
            const colors = getTypeVisual(node.type);
            const radius = Math.min(34, 20 + node.value * 2);
            const isSelected = selectedNode === node.id;
            const isDimmed =
              Boolean(selectedNode) &&
              !selectedRelations.some((edge) => edge.source === node.id || edge.target === node.id);

            return (
              <g
                key={node.id}
                role="button"
                tabIndex={0}
                aria-label={node.label}
                className={`cursor-pointer transition-opacity ${isDimmed ? 'opacity-25' : 'opacity-100'}`}
                transform={`translate(${node.x} ${node.y})`}
                onClick={() => handleNodeToggle(node.id)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    handleNodeToggle(node.id);
                  }
                }}
              >
                <circle
                  r={radius + (isSelected ? 5 : 0)}
                  fill={isSelected ? '#ffffff' : colors.fill}
                  stroke={colors.stroke}
                  strokeWidth={isSelected ? 4 : 2}
                />
                <circle r={radius} fill={colors.fill} stroke={colors.stroke} strokeWidth={1.5} />
                <text
                  y="4"
                  textAnchor="middle"
                  className="text-[12px] font-semibold"
                  fill={colors.text}
                  pointerEvents="none"
                >
                  {truncateLabel(node.label)}
                </text>
                <text
                  y={radius + 16}
                  textAnchor="middle"
                  className="fill-muted-foreground text-[10px]"
                  pointerEvents="none"
                >
                  {node.value}
                </text>
              </g>
            );
          })}
        </g>
      </svg>
    );
  };

  return (
    <div className="flex h-full flex-col bg-card">
      <div className="border-b border-border p-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="mr-auto flex min-w-[150px] items-center gap-2">
            <Network className="h-5 w-5 text-primary" />
            <div>
              <h2 className="text-sm font-semibold leading-tight">{t.memory?.knowledgeGraph || 'Knowledge Graph'}</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                {filteredTriples.length} / {triples.length} {t.memory?.relationships || 'relationships'}
              </p>
            </div>
          </div>

          <label className="relative min-w-[180px] flex-1 xl:max-w-[260px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="search"
              value={searchQuery}
              onChange={(event) => {
                setSearchQuery(event.target.value);
                setSelectedNode(null);
              }}
              placeholder={t.memory?.graphSearchPlaceholder || 'Search graph...'}
              className="h-9 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm outline-none transition-colors focus:border-primary"
            />
          </label>

          <Popover open={relationPopoverOpen} onOpenChange={setRelationPopoverOpen}>
            <PopoverTrigger asChild>
              <Button
                type="button"
                variant="outline"
                role="combobox"
                aria-expanded={relationPopoverOpen}
                className="h-9 w-[190px] justify-between rounded-lg px-3 text-sm font-normal hover:border-primary/20 hover:bg-primary/5 hover:text-foreground"
              >
                <span className="flex min-w-0 items-center gap-2">
                  <Filter className="h-4 w-4 shrink-0 text-muted-foreground" />
                  <span className="truncate capitalize">{selectedPredicateLabel}</span>
                </span>
                <ChevronsUpDown className="h-4 w-4 shrink-0 opacity-50" />
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[260px] p-0" align="end">
              <Command>
                <CommandInput placeholder={t.memory?.relationSearchPlaceholder || 'Search relations...'} />
                <CommandList>
                  <CommandEmpty>{t.memory?.graphNoMatches || 'No matching relationships'}</CommandEmpty>
                  <CommandGroup>
                    <CommandItem
                      className="aria-selected:bg-primary/5 aria-selected:text-foreground"
                      value={t.memory?.allRelations || 'All relations'}
                      onSelect={() => {
                        setPredicateFilter('');
                        setSelectedNode(null);
                        setRelationPopoverOpen(false);
                      }}
                    >
                      <Check className={cn('mr-2 h-4 w-4', !predicateFilter ? 'opacity-100' : 'opacity-0')} />
                      {t.memory?.allRelations || 'All relations'}
                    </CommandItem>
                    {predicateOptions.map((predicate) => (
                      <CommandItem
                        key={predicate}
                        className="aria-selected:bg-primary/5 aria-selected:text-foreground"
                        value={`${predicate} ${getPredicateLabel(predicate, t)}`}
                        onSelect={() => {
                          setPredicateFilter(predicate);
                          setSelectedNode(null);
                          setRelationPopoverOpen(false);
                        }}
                      >
                        <Check className={cn('mr-2 h-4 w-4', predicateFilter === predicate ? 'opacity-100' : 'opacity-0')} />
                        <span>{getPredicateLabel(predicate, t)}</span>
                      </CommandItem>
                    ))}
                  </CommandGroup>
                </CommandList>
              </Command>
            </PopoverContent>
          </Popover>

          <div className="flex h-9 items-center overflow-hidden rounded-lg border border-border bg-background">
            <button
              type="button"
              onClick={() => setZoom((value) => Math.max(0.6, value - 0.1))}
              disabled={zoom <= 0.6}
              className="h-9 px-2.5 transition-colors hover:bg-accent disabled:cursor-not-allowed disabled:opacity-40"
              title={t.memory?.zoomOut || 'Zoom out'}
            >
              <ZoomOut className="h-4 w-4" />
            </button>
            <span className="min-w-[46px] border-x border-border text-center text-xs tabular-nums text-muted-foreground">
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={() => setZoom((value) => Math.min(2, value + 0.1))}
              disabled={zoom >= 2}
              className="h-9 px-2.5 transition-colors hover:bg-accent disabled:cursor-not-allowed disabled:opacity-40"
              title={t.memory?.zoomIn || 'Zoom in'}
            >
              <ZoomIn className="h-4 w-4" />
            </button>
          </div>
          <button
            type="button"
            onClick={handleRefresh}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border transition-colors hover:bg-accent"
            title={t.memory?.refresh || 'Refresh'}
            disabled={loading}
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-1 xl:grid-cols-[minmax(0,1fr)_280px]">
        <div className="min-h-[480px] overflow-hidden border-b border-border bg-muted/20 xl:border-b-0 xl:border-r">
          {renderGraphContent()}
        </div>

        <aside className="flex min-h-0 flex-col">
          <div className="flex items-center justify-around p-3 border-b border-border bg-card/30">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary shrink-0">
                <Network className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <div className="text-base font-bold leading-none text-foreground">{graphData.nodes.length}</div>
                <div className="text-[10px] uppercase font-semibold tracking-wider text-muted-foreground mt-1">{t.memory?.nodes || 'Nodes'}</div>
              </div>
            </div>
            <div className="h-8 w-px bg-border shrink-0" />
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-500/10 text-blue-500 shrink-0">
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
                </svg>
              </div>
              <div className="min-w-0">
                <div className="text-base font-bold leading-none text-foreground">{graphData.edges.length}</div>
                <div className="text-[10px] uppercase font-semibold tracking-wider text-muted-foreground mt-1">{t.memory?.edges || 'Edges'}</div>
              </div>
            </div>
          </div>

          <div className="border-b border-border p-4">
            <h4 className="text-sm font-semibold">{t.memory?.relationList || 'Relationships'}</h4>
            {selectedNode && (
              <button
                type="button"
                onClick={() => setSelectedNode(null)}
                className="mt-2 text-xs text-primary hover:underline"
              >
                {t.memory?.resetView || 'Reset view'}
              </button>
            )}
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto p-3">
            <div className="space-y-2">
              {selectedRelations.map((edge) => {
                const subjectType = edge.triple.subjectType || 'other';
                const objectType = edge.triple.objectType || 'other';

                return (
                  <button
                    type="button"
                    key={edge.id}
                    onClick={() => setSelectedNode(edge.source)}
                    className="w-full rounded-lg border border-border bg-background p-3 text-left text-sm transition-colors hover:border-primary/20 hover:bg-primary/5"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-xs ${getTypeBadgeClass(subjectType)}`}
                        style={getTypeBadgeStyle(subjectType)}
                      >
                        {truncateLabel(edge.triple.subjectName, 24)}
                      </span>
                      <span className="text-xs capitalize text-muted-foreground">
                        {getPredicateLabel(edge.triple.predicate, t)}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-xs ${getTypeBadgeClass(objectType)}`}
                        style={getTypeBadgeStyle(objectType)}
                      >
                        {truncateLabel(edge.triple.objectName, 24)}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </aside>
      </div>

    </div>
  );
}
