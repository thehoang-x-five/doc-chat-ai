import { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { InlineCitation } from '@/components/chat/InlineCitation';
import type { Citation, ParsedCitation } from '@/utils/citationParser';
import { parseCitations } from '@/utils/citationParser';

interface MessageContentProps {
  content: string;
  citations?: Citation[];
  paragraphCitations?: Record<string, number[]>;
  onCitationClick?: (citation: ParsedCitation) => void;
}

function normalizeLatex(text: string): string {
  return text
    .replace(/\n?\s*💡\s*\*?Một số thông tin có thể cần kiểm chứng thêm\.\*?/g, '')
    .replace(/\\\((.+?)\\\)/g, (_, expr) => `$${expr}$`)
    .replace(/\\\[(.+?)\\\]/gs, (_, expr) => `$$${expr}$$`);
}

export function MessageContent({ content, citations = [], paragraphCitations, onCitationClick }: MessageContentProps) {
  const { parsedContent, citationMap } = useMemo(
    () => parseCitations(content, citations),
    [content, citations]
  );
  const contentWithInlineCitations = useMemo(
    () => addParagraphCitationMarkers(parsedContent, paragraphCitations, citationMap),
    [parsedContent, paragraphCitations, citationMap]
  );
  const normalizedContent = useMemo(() => normalizeLatex(contentWithInlineCitations), [contentWithInlineCitations]);

  const components = useMemo(() => ({
    p: ({ children, ...props }: any) => (
      <p className="mb-2 last:mb-0 leading-relaxed" {...props}>
        {processTextWithCitations(children, citationMap, onCitationClick)}
      </p>
    ),
    li: ({ children, ...props }: any) => (
      <li {...props}>
        {processTextWithCitations(children, citationMap, onCitationClick)}
      </li>
    ),
    pre: ({ children, ...props }: any) => (
      <pre className="p-0 my-2 bg-slate-950 dark:bg-slate-900 rounded-lg overflow-x-auto max-w-full text-xs font-mono border border-border/40 pre-scrollbar" {...props}>
        {children}
      </pre>
    ),
    code: ({ node, className, children, ...props }: any) => {
      const match = /language-(\w+)/.exec(className || '');
      const hasLang = Boolean(match);
      return hasLang ? (
        <SyntaxHighlighter
          style={vscDarkPlus}
          language={match![1]}
          PreTag="div"
          customStyle={{
            margin: 0,
            padding: '0.75rem',
            background: 'transparent',
            fontSize: 'inherit',
          }}
          {...props}
        >
          {String(children).replace(/\n$/, '')}
        </SyntaxHighlighter>
      ) : (
        <code className={`px-1.5 py-0.5 rounded bg-muted text-foreground text-xs font-mono ${className || ''}`} {...props}>
          {children}
        </code>
      );
    }
  }), [citationMap, onCitationClick]);

  return (
    <div className="prose prose-sm max-w-none break-words dark:prose-invert prose-p:my-1 prose-ul:my-2 prose-ol:my-2 prose-pre:overflow-x-auto text-sm leading-relaxed">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={components}
      >
        {normalizedContent}
      </ReactMarkdown>
    </div>
  );
}

function addParagraphCitationMarkers(
  content: string,
  paragraphCitations: Record<string, number[]> | undefined,
  citationMap: Map<number, ParsedCitation>
): string {
  if (/\[\d+\]/.test(content)) return content;

  const hasParagraphMap = paragraphCitations && Object.keys(paragraphCitations).length > 0;
  if (!hasParagraphMap) {
    return content;
  }

  let paragraphIndex = -1;
  return content
    .split(/(\n{2,})/)
    .map((part) => {
      if (/^\n{2,}$/.test(part)) return part;
      if (!part.trim()) return part;

      paragraphIndex += 1;
      const citationNumbers = (paragraphCitations?.[String(paragraphIndex)] || [])
        .map((index) => index + 1)
        .filter((index) => citationMap.has(index));
      if (citationNumbers.length === 0) return part;

      const uniqueNumbers = Array.from(new Set(citationNumbers)).slice(0, 1);
      return `${part.trimEnd()} ${uniqueNumbers.map((index) => `[${index}]`).join(' ')}`;
    })
    .join('');
}

function processTextWithCitations(
  children: any,
  citationMap: Map<number, ParsedCitation>,
  onCitationClick?: (citation: ParsedCitation) => void
): any {
  if (!children) return children;
  if (Array.isArray(children)) {
    return children.map((child, index) => (
      <span key={index}>
        {processTextWithCitations(child, citationMap, onCitationClick)}
      </span>
    ));
  }
  if (typeof children !== 'string') return children;

  const parts: any[] = [];
  const citationPattern = /\[(\d+)\]/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = citationPattern.exec(children)) !== null) {
    const citationNum = parseInt(match[1], 10);
    const citation = citationMap.get(citationNum);

    if (match.index > lastIndex) parts.push(children.substring(lastIndex, match.index));
    if (citation) {
      parts.push(
        <InlineCitation
          key={`citation-${citationNum}-${match.index}`}
          citation={citation}
          onClick={() => onCitationClick?.(citation)}
        />
      );
    } else {
      parts.push(match[0]);
    }
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < children.length) parts.push(children.substring(lastIndex));
  return parts.length > 0 ? parts : children;
}
