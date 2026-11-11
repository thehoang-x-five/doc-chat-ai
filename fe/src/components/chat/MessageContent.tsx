import React, { useCallback, useEffect, useMemo, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { PrismLight as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneLight, vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import bash from 'react-syntax-highlighter/dist/esm/languages/prism/bash';
import csharp from 'react-syntax-highlighter/dist/esm/languages/prism/csharp';
import css from 'react-syntax-highlighter/dist/esm/languages/prism/css';
import java from 'react-syntax-highlighter/dist/esm/languages/prism/java';
import javascript from 'react-syntax-highlighter/dist/esm/languages/prism/javascript';
import json from 'react-syntax-highlighter/dist/esm/languages/prism/json';
import jsx from 'react-syntax-highlighter/dist/esm/languages/prism/jsx';
import markdown from 'react-syntax-highlighter/dist/esm/languages/prism/markdown';
import python from 'react-syntax-highlighter/dist/esm/languages/prism/python';
import sql from 'react-syntax-highlighter/dist/esm/languages/prism/sql';
import tsx from 'react-syntax-highlighter/dist/esm/languages/prism/tsx';
import typescript from 'react-syntax-highlighter/dist/esm/languages/prism/typescript';
import { InlineCitation } from '@/components/chat/InlineCitation';
import type { Citation, ParsedCitation } from '@/utils/citationParser';
import { parseCitations } from '@/utils/citationParser';
import { usePersonalPreferences, type PersonalPreferences } from '@/lib/personalPreferences';

SyntaxHighlighter.registerLanguage('bash', bash);
SyntaxHighlighter.registerLanguage('csharp', csharp);
SyntaxHighlighter.registerLanguage('css', css);
SyntaxHighlighter.registerLanguage('java', java);
SyntaxHighlighter.registerLanguage('javascript', javascript);
SyntaxHighlighter.registerLanguage('js', javascript);
SyntaxHighlighter.registerLanguage('json', json);
SyntaxHighlighter.registerLanguage('jsx', jsx);
SyntaxHighlighter.registerLanguage('markdown', markdown);
SyntaxHighlighter.registerLanguage('md', markdown);
SyntaxHighlighter.registerLanguage('python', python);
SyntaxHighlighter.registerLanguage('py', python);
SyntaxHighlighter.registerLanguage('sql', sql);
SyntaxHighlighter.registerLanguage('tsx', tsx);
SyntaxHighlighter.registerLanguage('typescript', typescript);
SyntaxHighlighter.registerLanguage('ts', typescript);

const INLINE_BREAK_TOKEN = '\uE000';

interface MessageContentProps {
  displayPreferences?: PersonalPreferences['display'];
  content: string;
  citations?: Citation[];
  paragraphCitations?: Record<string, number[]>;
  onCitationClick?: (citation: ParsedCitation) => void;
}

interface CitationGroupProps {
  citations: ParsedCitation[];
  onCitationClick?: (citation: ParsedCitation) => void;
}

function CitationGroup({ citations, onCitationClick }: CitationGroupProps) {
  const [expanded, setExpanded] = useState(false);
  const [firstCitation, ...remainingCitations] = citations;

  return (
    <span className="inline-flex items-center whitespace-nowrap align-baseline">
      <InlineCitation
        citation={firstCitation}
        onClick={() => onCitationClick?.(firstCitation)}
      />
      {expanded ? (
        remainingCitations.map((citation, index) => (
          <InlineCitation
            key={`${citation.index}-${index}`}
            citation={citation}
            onClick={() => onCitationClick?.(citation)}
          />
        ))
      ) : (
        <button
          type="button"
          className="mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded px-1 text-xs font-semibold leading-none text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          aria-label={`Hiện ${remainingCitations.length} nguồn còn lại`}
          title={`Hiện ${remainingCitations.length} nguồn còn lại`}
          onClick={() => setExpanded(true)}
        >
          ...
        </button>
      )}
    </span>
  );
}

function normalizeLatex(text: string): string {
  return text
    .replace(/\n?\s*💡\s*\*?Một số thông tin có thể cần kiểm chứng thêm\.\*?/g, '')
    .replace(/(?:<br\s*\/?>|&lt;br\s*\/?&gt;)/gi, INLINE_BREAK_TOKEN)
    .replace(/\\\((.+?)\\\)/g, (_, expr) => `$${expr}$`)
    .replace(/\\\[(.+?)\\\]/gs, (_, expr) => `$$${expr}$$`);
}

export function MessageContent({ content, citations = [], paragraphCitations, onCitationClick, displayPreferences }: MessageContentProps) {
  const preferences = usePersonalPreferences();
  const display = displayPreferences || preferences.data?.display;
  const [isDark, setIsDark] = useState(() =>
    typeof document !== 'undefined' && document.documentElement.classList.contains('dark')
  );

  useEffect(() => {
    const root = document.documentElement;
    const updateTheme = () => setIsDark(root.classList.contains('dark'));
    const observer = new MutationObserver(updateTheme);
    observer.observe(root, { attributes: true, attributeFilter: ['class'] });
    updateTheme();
    return () => observer.disconnect();
  }, []);

  const { parsedContent, citationMap } = useMemo(
    () => parseCitations(content, citations),
    [content, citations]
  );
  const contentWithInlineCitations = useMemo(
    () => addParagraphCitationMarkers(parsedContent, paragraphCitations, citationMap),
    [parsedContent, paragraphCitations, citationMap]
  );
  const normalizedContent = useMemo(() => normalizeLatex(contentWithInlineCitations), [contentWithInlineCitations]);

  const renderWithCitations = useCallback((Tag: string, defaultClass = '') => ({ children, className, node: _node, ...props }: any) => (
    <Tag className={`${defaultClass} ${className || ''}`.trim()} {...props}>
      {processTextWithCitations(children, citationMap, onCitationClick)}
    </Tag>
  ), [citationMap, onCitationClick]);

  const components = useMemo(() => ({
    p: renderWithCitations('p', 'mb-2 last:mb-0 leading-relaxed'),
    li: renderWithCitations('li'),
    h1: renderWithCitations('h1', 'text-xl font-bold mt-4 mb-2'),
    h2: renderWithCitations('h2', 'text-lg font-bold mt-3 mb-2'),
    h3: renderWithCitations('h3', 'text-base font-semibold mt-3 mb-1'),
    h4: renderWithCitations('h4', 'text-sm font-semibold mt-2 mb-1'),
    h5: renderWithCitations('h5', 'text-sm font-semibold mt-2 mb-1'),
    h6: renderWithCitations('h6', 'text-xs font-semibold mt-2 mb-1'),
    strong: renderWithCitations('strong'),
    em: renderWithCitations('em'),
    blockquote: renderWithCitations('blockquote', 'my-3 rounded-r-lg border-l-4 border-primary/40 bg-muted/40 py-2 pl-3 pr-3 text-muted-foreground'),
    table: ({ children, node: _node, ...props }: any) => (
      <div className="my-3 max-w-full overflow-x-auto rounded-lg border border-border bg-card shadow-sm">
        <table className="m-0 w-full min-w-[520px] border-collapse text-left text-sm" {...props}>{children}</table>
      </div>
    ),
    thead: ({ children, node: _node, ...props }: any) => (
      <thead className="bg-muted/70 text-foreground" {...props}>{children}</thead>
    ),
    tbody: ({ children, node: _node, ...props }: any) => (
      <tbody className="divide-y divide-border bg-card" {...props}>{children}</tbody>
    ),
    tr: ({ children, node: _node, ...props }: any) => (
      <tr className="transition-colors even:bg-muted/20 hover:bg-muted/35" {...props}>{children}</tr>
    ),
    td: renderWithCitations('td', 'border-r border-border px-3 py-2.5 align-top last:border-r-0'),
    th: renderWithCitations('th', 'border-b border-r border-border px-3 py-2.5 align-middle font-semibold last:border-r-0'),
    pre: ({ children, node: _node, ...props }: any) => (
      <pre className="chat-code-surface pre-scrollbar my-3 max-w-full overflow-x-auto rounded-lg border border-slate-200 bg-slate-50 p-1 text-xs text-slate-900 shadow-sm dark:border-slate-700/80 dark:bg-slate-950 dark:text-slate-100" {...props}>
        {children}
      </pre>
    ),
    code: ({ node, className, children, ...props }: any) => {
      const match = /language-(\w+)/.exec(className || '');
      const rawCode = String(children);
      const isCodeBlock = Boolean(match) || rawCode.includes('\n');
      return isCodeBlock ? (
        <SyntaxHighlighter
          style={isDark ? vscDarkPlus : oneLight}
          language={match?.[1] || 'text'}
          PreTag="div"
          showLineNumbers={display?.code_line_numbers || false}
          wrapLongLines={display?.code_wrap || false}
          customStyle={{
            margin: 0,
            padding: '0.875rem 1rem',
            background: 'transparent',
            fontSize: 'inherit',
            lineHeight: 1.65,
          }}
          codeTagProps={{ className: 'font-mono' }}
          {...props}
        >
          {rawCode.replace(/\n$/, '')}
        </SyntaxHighlighter>
      ) : (
        <code className={`rounded border border-border/70 bg-muted/70 px-1.5 py-0.5 font-mono text-xs text-foreground ${className || ''}`} {...props}>
          {children}
        </code>
      );
    }
  }), [isDark, renderWithCitations, display?.code_line_numbers, display?.code_wrap]);

  return (
    <div className="chat-markdown prose prose-sm max-w-none break-words text-sm leading-relaxed text-foreground dark:prose-invert prose-headings:text-foreground prose-p:my-1 prose-p:text-foreground prose-ul:my-2 prose-ol:my-2 prose-li:text-foreground prose-pre:m-0 prose-pre:max-w-none prose-pre:overflow-visible prose-pre:bg-transparent prose-pre:p-0 prose-pre:text-inherit">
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

      const uniqueNumbers = Array.from(new Set(citationNumbers));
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
      <React.Fragment key={index}>
        {processTextWithCitations(child, citationMap, onCitationClick)}
      </React.Fragment>
    ));
  }

  if (React.isValidElement(children)) {
    // KaTeX relies on its exact nested span structure to position superscripts,
    // subscripts and limits, so rendered elements must remain untouched here.
    return children;
  }

  if (typeof children !== 'string') return children;

  const parts: any[] = [];
  const inlineTokenPattern = /\uE000|\[\s*\d+\s*\](?:[ \t]*\[\s*\d+\s*\])*/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = inlineTokenPattern.exec(children)) !== null) {
    if (match.index > lastIndex) parts.push(children.substring(lastIndex, match.index));

    if (match[0] === INLINE_BREAK_TOKEN) {
      parts.push(<br key={`line-break-${match.index}`} />);
      lastIndex = match.index + match[0].length;
      continue;
    }

    const citationNumbers = Array.from(
      match[0].matchAll(/\[\s*(\d+)\s*\]/g),
      (item) => parseInt(item[1], 10)
    );
    const groupedCitations = citationNumbers
      .map((citationNumber) => citationMap.get(citationNumber))
      .filter((citation): citation is ParsedCitation => Boolean(citation));

    if (groupedCitations.length >= 3) {
      parts.push(
        <CitationGroup
          key={`citation-group-${match.index}`}
          citations={groupedCitations}
          onCitationClick={onCitationClick}
        />
      );
    } else {
      citationNumbers.forEach((citationNumber, index) => {
        const citation = citationMap.get(citationNumber);
        if (citation) {
          parts.push(
            <InlineCitation
              key={`citation-${citationNumber}-${match.index}-${index}`}
              citation={citation}
              onClick={() => onCitationClick?.(citation)}
            />
          );
        } else {
          parts.push(`[${citationNumber}]`);
        }
      });
    }
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < children.length) parts.push(children.substring(lastIndex));
  return parts.length > 0 ? parts : children;
}
