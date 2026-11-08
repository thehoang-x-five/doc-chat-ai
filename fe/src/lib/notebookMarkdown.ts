export type NoteMarkdown = { original: string; title: string; titleLine: string; body: string };

// The existing API stores one Markdown field; the first H1 is the page title.
export function splitNoteMarkdown(markdown: string): NoteMarkdown {
  const heading = /^(?:\uFEFF)?# ([^\r\n]*)(?:\r?\n|$)/.exec(markdown);
  if (!heading) return { original: markdown, title: '', titleLine: '', body: markdown };
  return { original: markdown, title: heading[1], titleLine: heading[0], body: markdown.slice(heading[0].length) };
}

export function joinNoteMarkdown(initial: NoteMarkdown, title: string, body: string): string {
  if (title === initial.title && body === initial.body) return initial.original;
  if (title === initial.title && initial.titleLine) return initial.titleLine + body;
  const singleLine = title.replace(/[\r\n]+/g, ' ').trim();
  if (!singleLine) return body;
  return `# ${singleLine}\n${body.startsWith('\n') ? '' : '\n'}${body}`;
}
