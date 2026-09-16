import type { Citation as ApiCitation } from '@/lib/api';

export interface Citation {
  id?: string;
  evidence_id?: string;
  chunk_id?: string;
  document_id?: string;
  document_title: string;
  page_number?: number;
  page_end?: number;
  provenance?: Array<{
    page_idx?: number;
    bbox?: Record<string, unknown>;
    timestamp_start?: number;
    timestamp_end?: number;
  }>;
  relevance_score?: number;
  raw_score?: number;
  score_source?: string;
  quote?: string;
  display_index?: number;
  modality?: string;
  locator?: Record<string, unknown>;
}

export interface ParsedCitation {
  index: number;
  originalText: string;
  documentTitle: string;
  pageNumber: number | null;
  pageNumbers?: number[];
  citationData: Citation | null;
}

export interface ParseResult {
  parsedContent: string;
  citationMap: Map<number, ParsedCitation>;
}

function canonicalizeCitationOrder(
  content: string,
  citationMap: Map<number, ParsedCitation>
): ParseResult {
  if (!content || citationMap.size === 0) return { parsedContent: content, citationMap };

  const oldToNew = new Map<number, number>();
  const canonicalMap = new Map<number, ParsedCitation>();
  const parsedContent = content.replace(/\[\s*(\d+)\s*\]/g, (match, rawIndex: string) => {
    const oldIndex = Number.parseInt(rawIndex, 10);
    const citation = citationMap.get(oldIndex);
    if (!citation) return match;

    let newIndex = oldToNew.get(oldIndex);
    if (!newIndex) {
      newIndex = oldToNew.size + 1;
      oldToNew.set(oldIndex, newIndex);
      canonicalMap.set(newIndex, {
        ...citation,
        index: newIndex,
        originalText: `[${newIndex}]`,
      });
    }
    return `[${newIndex}]`;
  });

  return oldToNew.size > 0
    ? { parsedContent, citationMap: canonicalMap }
    : { parsedContent: content, citationMap };
}

export function normalizeCitation(citation: ApiCitation | Citation): Citation {
  const item = citation as unknown as Record<string, unknown>;
  return {
    id: item.id as string | undefined,
    evidence_id: (item.evidenceId ?? item.evidence_id) as string | undefined,
    chunk_id: (item.chunkId ?? item.chunk_id) as string | undefined,
    document_id: (item.documentId ?? item.document_id) as string | undefined,
    document_title: (item.documentTitle ?? item.document_title ?? 'Tài liệu không xác định') as string,
    page_number: (item.page ?? item.pageNumber ?? item.page_number) as number | undefined,
    page_end: (item.pageEnd ?? item.page_end) as number | undefined,
    provenance: (item.provenance as Citation['provenance']) || [],
    relevance_score: (item.relevanceScore ?? item.relevance_score ?? item.score) as number | undefined,
    raw_score: (item.rawScore ?? item.raw_score) as number | undefined,
    score_source: (item.scoreSource ?? item.score_source) as string | undefined,
    quote: (item.quote ?? item.content) as string | undefined,
    display_index: (item.displayIndex ?? item.display_index) as number | undefined,
    modality: item.modality as string | undefined,
    locator: (item.locator as Record<string, unknown>) || {},
  };
}

export function normalizeCitations(citations?: (ApiCitation | Citation)[]): Citation[] {
  return (citations || [])
    .map(normalizeCitation)
    .sort((left, right) => {
      const leftIndex = left.display_index ?? Number.MAX_SAFE_INTEGER;
      const rightIndex = right.display_index ?? Number.MAX_SAFE_INTEGER;
      return leftIndex - rightIndex;
    });
}

export function getCitationPages(citation: Citation): number[] {
  const provenancePages = (citation.provenance || [])
    .map((item) => typeof item.page_idx === 'number' ? item.page_idx + 1 : null)
    .filter((page): page is number => page !== null && page > 0);

  return Array.from(new Set(provenancePages)).sort((left, right) => left - right);
}

export function formatCitationPages(citation: Citation): string | null {
  const pages = getCitationPages(citation);
  if (pages.length > 1) return pages.join(', ');
  if (pages.length === 1) return String(pages[0]);
  if (citation.page_number && citation.page_end && citation.page_end !== citation.page_number) {
    return `${citation.page_number}-${citation.page_end}`;
  }
  return citation.page_number ? String(citation.page_number) : null;
}

function normalizeRelevanceScore(score: number): number {
  if (score > 1.0 || score < 0.0) {
    return 1 / (1 + Math.exp(-score));
  }
  return score;
}

function normalizeVietnamese(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

function normalizeTitleForMatch(title: string): string {
  return normalizeVietnamese(title)
    .replace(/\.(pdf|docx?|xlsx?|pptx?|txt|csv|md|png|jpe?g|gif)$/i, '')
    .replace(/[^a-z0-9]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function isValidPageNumber(pageNumber?: number | null): pageNumber is number {
  return typeof pageNumber === 'number' && pageNumber > 0;
}

function isPlaceholderSourceTitle(title: string): boolean {
  const normalized = normalizeVietnamese(title).trim();
  return /^(image|img|figure|fig|hinh|anh|bang|table)\s*\d+$/i.test(normalized);
}

function titleMatchScore(left?: string | null, right?: string | null): number {
  if (!left || !right) return 0;
  const a = normalizeTitleForMatch(left);
  const b = normalizeTitleForMatch(right);
  if (!a || !b) return 0;
  if (a === b) return 100;
  if (a.includes(b) || b.includes(a)) return 80;

  const aTokens = new Set(a.split(' '));
  const bTokens = new Set(b.split(' '));
  let overlap = 0;
  aTokens.forEach((token) => {
    if (bTokens.has(token)) overlap += 1;
  });
  return overlap;
}

function pickBestCitationMatch(
  title: string,
  pageNumbers: number[],
  citations: Citation[],
  fallbackIndex = 0
): Citation | null {
  const ranked = citations
    .map((citation) => {
      if (isPlaceholderSourceTitle(citation.document_title)) return { citation, titleScore: 0, pageScore: 0, score: 0 };
      const titleScore = titleMatchScore(title, citation.document_title);
      const pageScore = pageNumbers.length > 0 && isValidPageNumber(citation.page_number) && pageNumbers.includes(citation.page_number) ? 20 : 0;
      const relevanceScore = citation.relevance_score ?? 0;
      return { citation, titleScore, pageScore, score: titleScore * 100 + pageScore + relevanceScore };
    })
    .filter((item) => item.titleScore > 0 || item.pageScore > 0)
    .sort((a, b) => b.score - a.score);

  return ranked[0]?.citation || citations[fallbackIndex] || citations[0] || null;
}

function citationBySourceNumber(citations: Citation[], sourceNumber: number): Citation | null {
  return citations.find((citation) => citation.display_index === sourceNumber)
    || citations[sourceNumber - 1]
    || null;
}

export function stripGeneratedReferenceSection(content: string): string {
  if (!content) return content;
  const lines = content.split(/\r?\n/);
  const minStartIndex = Math.floor(lines.length * 0.4);

  for (let index = minStartIndex; index < lines.length; index += 1) {
    const line = normalizeVietnamese(lines[index] || '')
      .replace(/^[#>*\-\s]+/, '')
      .trim();

    const isReferenceHeader = /^(tai lieu tham khao|tham khao|nguon tham khao|nguon)(?:\s*\(\d+\)|\s*:)?$/.test(line);
    const isLineInlineReference = /^(nguon|tai lieu tham khao|source|references|bibliography)\s*:/i.test(line) && (lines.length - index <= 2);

    if (isReferenceHeader || isLineInlineReference) {
      const trailing = lines.slice(index + 1).filter((item) => item.trim() !== '');
      const looksLikeReferenceList = isLineInlineReference || trailing.length === 0 || trailing.slice(0, 8).every((item) => {
        const normalized = normalizeVietnamese(item).trim();
        return (
          /^[-\d[*•(]/.test(item.trim()) ||
          /\.(pdf|docx?|xlsx?|pptx?|txt|csv|md|png|jpe?g|gif)\b/i.test(item) ||
          /\b(trang|page)\b/.test(normalized) ||
          /^\[[^\]]+\]$/.test(item.trim())
        );
      });

      if (looksLikeReferenceList) {
        return lines.slice(0, index).join('\n').trimEnd();
      }
    }
  }

  return content;
}

export function parseCitations(content: string, rawCitations: Citation[]): ParseResult {
  const citations = normalizeCitations(rawCitations);
  const cleanedContent = stripGeneratedReferenceSection(content)
    .replace(/\[\.\.\.\]/g, '')
    .replace(/\[(nguồn|tài liệu|xem thêm|tham khảo|chi tiết|thông tin)\]/gi, '');

  const citationMap = new Map<number, ParsedCitation>();
  let citationIndex = 0;

  const citationPattern = /\[([^\]]+?)(?:,\s*|\s*-\s*)(?:trang|page)\s+([\d,\-\s]+)\]/gi;
  let parsedContent = cleanedContent.replace(citationPattern, (match, title, pageStr) => {
    citationIndex += 1;
    const pageNumbers = parsePageNumbers(pageStr);
    const matchingCitation = pickBestCitationMatch(title, pageNumbers, citations, citationIndex - 1);
    citationMap.set(citationIndex, {
      index: citationIndex,
      originalText: match,
      documentTitle: title.trim(),
      pageNumber: pageNumbers[0] ?? null,
      pageNumbers,
      citationData: matchingCitation,
    });
    return `[${citationIndex}]`;
  });

  const fileExt = '(?:png|jpg|jpeg|gif|pdf|docx?|xlsx?|pptx?|txt|csv|md)';
  const bracketWithFiles = new RegExp(`\\[([^\\]\\[]*?\\.${fileExt}(?:\\s*,\\s*[^\\]\\[]*?)*)\\]`, 'gi');
  parsedContent = parsedContent.replace(bracketWithFiles, (match, inner) => {
    if (/^\[\d+\]$/.test(match)) return match;
    const parts = inner.split(',').map((part: string) => part.trim());
    const fileExtRegex = new RegExp(`\\.${fileExt}$`, 'i');
    const files = parts.filter((part: string) => fileExtRegex.test(part));
    const pages = parsePageNumbers(inner);
    if (files.length === 0) return match;

    return files.map((file: string) => {
      citationIndex += 1;
      const matchingCitation = pickBestCitationMatch(file, pages, citations, citationIndex - 1);
      citationMap.set(citationIndex, {
        index: citationIndex,
        originalText: match,
        documentTitle: file,
        pageNumber: isValidPageNumber(matchingCitation?.page_number) ? matchingCitation.page_number : (pages[0] ?? null),
        pageNumbers: pages.length > 0 ? pages : undefined,
        citationData: matchingCitation,
      });
      return `[${citationIndex}]`;
    }).join(' ');
  });

  // 3. Canonicalize explicit numeric citations. Invalid source numbers are
  // removed instead of being wrapped back to another source.
  const numericBracketRegex = /\[\s*(\d+(?:\s*[\s,-]\s*\d+)*)\s*\]/g;
  if (citations.length > 0) {
    parsedContent = parsedContent.replace(numericBracketRegex, (_match, rawGroup: string) => {
    const parsedNums: number[] = [];
    rawGroup.split(',').forEach((part) => {
      const trimmed = part.trim();
      if (trimmed.includes('-')) {
        const [start, end] = trimmed.split('-').map((n) => parseInt(n.trim(), 10));
        if (!Number.isNaN(start) && !Number.isNaN(end) && start <= end) {
          for (let i = start; i <= end; i += 1) parsedNums.push(i);
        }
      } else {
        const n = parseInt(trimmed, 10);
        if (!Number.isNaN(n) && n > 0) parsedNums.push(n);
      }
    });

      const validNumbers = Array.from(new Set(parsedNums)).filter(
        (num) => citationMap.has(num) || Boolean(citationBySourceNumber(citations, num))
      );

      validNumbers.forEach((num) => {
      if (!citationMap.has(num)) {
        const citationData = citationBySourceNumber(citations, num);
        citationMap.set(num, {
          index: num,
          originalText: `[${num}]`,
          documentTitle: citationData?.document_title || `Tài liệu ${num}`,
          pageNumber: citationData?.page_number ?? null,
          citationData,
        });
      }
      });

      return validNumbers.map((num) => `[${num}]`).join(' ');
    });
  }

  if (citationMap.size === 0 && citations.length > 0) {
    return addHeuristicInlineCitations(parsedContent, citations);
  }

  // Keep internal retrieval ranks out of the user-facing numbering. Only
  // sources actually cited are numbered, in first-appearance order, while
  // each marker keeps pointing to the same source object.
  return canonicalizeCitationOrder(parsedContent, citationMap);
}

function addHeuristicInlineCitations(content: string, citations: Citation[]): ParseResult {
  const citationMap = new Map<number, ParsedCitation>();
  const usedCitationKeys = new Set<string>();

  const parsedContent = content
    .split(/(\n+)/)
    .map((part) => {
      if (/^\n+$/.test(part) || !part.trim()) return part;

      const best = pickBestParagraphCitation(part, citations, usedCitationKeys);
      if (!best || best.score < 1) return part;

      const displayIndex = citationMap.size + 1;
      usedCitationKeys.add(getCitationKey(best.citation));
      citationMap.set(displayIndex, {
        index: displayIndex,
        originalText: `[${displayIndex}]`,
        documentTitle: best.citation.document_title,
        pageNumber: best.citation.page_number ?? null,
        citationData: best.citation,
      });

      return `${part.trimEnd()} [${displayIndex}]`;
    })
    .join('');

  // Return whatever we matched — no aggressive fallback to citations[0]
  return { parsedContent, citationMap };
}

function pickBestParagraphCitation(
  paragraph: string,
  citations: Citation[],
  usedCitationKeys: Set<string>
): { citation: Citation; score: number } | null {
  const scored = citations
    .filter((citation) => !usedCitationKeys.has(getCitationKey(citation)))
    .map((citation) => ({ citation, score: citationOverlapScore(paragraph, citation) }))
    .sort((a, b) => b.score - a.score || (b.citation.relevance_score || 0) - (a.citation.relevance_score || 0));

  return scored[0] || null;
}

function citationOverlapScore(paragraph: string, citation: Citation): number {
  const paragraphTokens = new Set(tokenizeForCitationMatch(paragraph));
  if (paragraphTokens.size === 0) return 0;

  const sourceTokens = tokenizeForCitationMatch([
    citation.document_title,
    citation.quote,
  ].filter(Boolean).join(' '));

  let overlap = 0;
  sourceTokens.forEach((token) => {
    if (paragraphTokens.has(token)) overlap += 1;
  });

  const titleBoost = tokenizeForCitationMatch(citation.document_title)
    .some((token) => paragraphTokens.has(token)) ? 2 : 0;

  return overlap + titleBoost;
}

function tokenizeForCitationMatch(text: string): string[] {
  const stopWords = new Set([
    'cua', 'cho', 'voi', 'cac', 'mot', 'nhung', 'trong', 'duoc', 'nay',
    'the', 'and', 'for', 'that', 'this', 'from', 'with',
  ]);
  return normalizeVietnamese(text)
    .replace(/[^a-z0-9\s]/g, ' ')
    .split(/\s+/)
    .filter((token) => token.length >= 3 && !stopWords.has(token));
}

function getCitationKey(citation: Citation): string {
  return citation.chunk_id || citation.evidence_id || citation.id || [
    citation.document_id,
    citation.document_title,
    citation.page_number,
    citation.quote?.slice(0, 80),
  ].filter(Boolean).join(':');
}

function appendCitationToFirstParagraph(content: string, citationIndex: number): string {
  let inserted = false;
  return content
    .split(/(\n+)/)
    .map((part) => {
      if (inserted || /^\n+$/.test(part) || !part.trim()) return part;
      inserted = true;
      return `${part.trimEnd()} [${citationIndex}]`;
    })
    .join('');
}

function parsePageNumbers(value: string): number[] {
  const pageNumbers: number[] = [];
  const normalized = value.replace(/(?:trang|page)/gi, '');
  for (const part of normalized.split(',')) {
    const trimmed = part.trim();
    if (trimmed.includes('-')) {
      const [start, end] = trimmed.split('-').map((item) => parseInt(item.trim(), 10));
      if (!Number.isNaN(start) && !Number.isNaN(end) && start > 0 && end > 0) {
        for (let page = start; page <= end; page += 1) pageNumbers.push(page);
      }
    } else {
      const page = parseInt(trimmed, 10);
      if (!Number.isNaN(page) && page > 0) pageNumbers.push(page);
    }
  }
  return Array.from(new Set(pageNumbers));
}

export function groupCitationsByDocument(citations: Citation[]): Map<string, Citation[]> {
  const grouped = new Map<string, Citation[]>();
  citations.forEach((citation) => {
    const title = citation.document_title || 'Tài liệu không xác định';
    if (!grouped.has(title)) grouped.set(title, []);
    grouped.get(title)!.push(citation);
  });
  grouped.forEach((items) => {
    items.sort((a, b) => (b.relevance_score || 0) - (a.relevance_score || 0));
  });
  return grouped;
}

export function formatRelevance(score?: number | null): string {
  if (score === undefined || score === null) return '-';
  const numericScore = Number(score);
  if (!Number.isFinite(numericScore)) return '-';
  
  const normalizedScore = normalizeRelevanceScore(numericScore);
  
  return `${Math.round(normalizedScore * 100)}%`;
}

export function getRelevanceColor(score?: number | null): string {
  if (score === undefined || score === null) return 'text-muted-foreground';
  const numericScore = Number(score);
  if (!Number.isFinite(numericScore)) return 'text-muted-foreground';
  
  const normalizedScore = normalizeRelevanceScore(numericScore);
  
  if (normalizedScore >= 0.8) return 'text-green-600 dark:text-green-400';
  if (normalizedScore >= 0.4) return 'text-yellow-600 dark:text-yellow-400';
  return 'text-muted-foreground';
}

export function truncateText(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return `${text.substring(0, maxLength)}...`;
}
