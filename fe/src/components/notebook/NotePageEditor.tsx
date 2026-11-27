// Adapted from DeepTutor's NoteEditor.tsx (Apache-2.0).
// BlockNote visual editor; restricted Markdown schema and TheDocAI persistence.
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import { BlockNoteSchema, defaultBlockSpecs, defaultStyleSpecs } from '@blocknote/core';
import { SideMenuExtension, SuggestionMenu, getDefaultSlashMenuItems } from '@blocknote/core/extensions';
import { en } from '@blocknote/core/locales';
import { BlockNoteViewRaw, useCreateBlockNote, SideMenuController, SuggestionMenuController, useExtensionState, type DefaultReactSuggestionItem, type SuggestionMenuProps } from '@blocknote/react';
import { Bold, Italic, Strikethrough, Code, Undo2, Redo2, Plus, GripVertical, ArrowUp, ArrowDown, Copy, Trash2, Type, Heading1, Heading2, Heading3, List, ListOrdered, ListChecks, Quote } from 'lucide-react';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu';
import NoteInsertMenu from './NoteInsertMenu';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useI18n } from '@/lib/i18n';
import { NoteDocument } from '@/components/deeptutor/NoteDocument';
import { joinNoteMarkdown, splitNoteMarkdown } from '@/lib/notebookMarkdown';
import { notebookLearningLink } from '@/lib/notebookEdits';
import '@blocknote/core/style.css';

const schema = BlockNoteSchema.create({
  blockSpecs: {
    paragraph: defaultBlockSpecs.paragraph, heading: defaultBlockSpecs.heading,
    bulletListItem: defaultBlockSpecs.bulletListItem,
    numberedListItem: defaultBlockSpecs.numberedListItem,
    checkListItem: defaultBlockSpecs.checkListItem,
    codeBlock: defaultBlockSpecs.codeBlock, quote: defaultBlockSpecs.quote,
  },
  styleSpecs: { bold: defaultStyleSpecs.bold, italic: defaultStyleSpecs.italic, strike: defaultStyleSpecs.strike, code: defaultStyleSpecs.code },
});

type NotesEditor = typeof schema.BlockNoteEditor;

// Adapted from DeepTutor Handles; use BlockNote's native drag lifecycle.
function BlockHandles({ editor }: { editor: NotesEditor }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const side = editor.getExtension(SideMenuExtension)!;
  const blockId = useExtensionState(SideMenuExtension, { selector: state => state?.block?.id });
  const block = blockId ? editor.getBlock(blockId) : undefined;
  const root = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (!blockId || !root.current) return;
    const content = editor.domElement.querySelector<HTMLElement>(`[data-id="${CSS.escape(blockId)}"] .bn-block-content`);
    if (!content) return;
    const height = parseFloat(getComputedStyle(content).lineHeight) || 28;
    root.current.style.transform = `translateY(${Math.max(0, (height - 28) / 2)}px)`;
  }, [blockId, editor]);
  useEffect(() => () => side.unfreezeMenu(), [side]);
  useEffect(() => { if (!block) side.unfreezeMenu(); }, [block, side]);
  if (!block || !editor.isEditable) return null;
  const insert = (above: boolean) => {
    const empty = Array.isArray(block.content) && block.content.length === 0;
    const next = empty ? block : editor.insertBlocks([{ type: 'paragraph' }], block, above ? 'before' : 'after')[0];
    editor.setTextCursorPosition(next, 'start');
    editor.focus();
    editor.getExtension(SuggestionMenu)?.openSuggestionMenu('/');
  };
  return <div ref={root} className="note-block-handles" data-note-block-handles>
    <button type="button" data-note-add-block title={vi ? 'Thêm khối · Alt: thêm phía trên' : 'Add block · Alt: insert above'} aria-label={vi ? 'Thêm khối' : 'Add block'} onMouseDown={event => event.preventDefault()} onClick={event => insert(event.altKey)}><Plus size={17} /></button>
    <DropdownMenu modal={false} onOpenChange={open => { if (open) { editor.setTextCursorPosition(block); side.freezeMenu(); } else side.unfreezeMenu(); }}>
      <DropdownMenuTrigger asChild><button type="button" data-note-block-menu draggable title={vi ? 'Kéo hoặc mở menu khối' : 'Drag or open block menu'} aria-label={vi ? 'Kéo hoặc mở menu khối' : 'Drag or open block menu'} onDragStart={event => side.blockDragStart(event, block)} onDragEnd={() => side.blockDragEnd()}><GripVertical size={17} /></button></DropdownMenuTrigger>
      <DropdownMenuContent align="start" side="bottom" collisionPadding={12} className="note-block-menu" onCloseAutoFocus={event => { event.preventDefault(); editor.focus(); }}>
        <DropdownMenuItem onSelect={() => editor.moveBlocksUp(block.id)}><ArrowUp size={15} />{vi ? 'Di chuyển lên' : 'Move up'}</DropdownMenuItem>
        <DropdownMenuItem onSelect={() => editor.moveBlocksDown(block.id)}><ArrowDown size={15} />{vi ? 'Di chuyển xuống' : 'Move down'}</DropdownMenuItem>
        <DropdownMenuItem onSelect={() => {
          const duplicate = structuredClone(block);
          const rekey = (item: typeof duplicate) => { item.id = crypto.randomUUID(); item.children.forEach(rekey); };
          rekey(duplicate);
          editor.insertBlocks([duplicate], block, 'after');
        }}><Copy size={15} />{vi ? 'Nhân bản' : 'Duplicate'}</DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem className="text-destructive" onSelect={() => { side.unfreezeMenu(); editor.removeBlocks([block]); }}><Trash2 size={15} />{vi ? 'Xóa khối' : 'Delete block'}</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  </div>;
}

const blockLabels = {
  paragraph: { vi: 'Đoạn văn', en: 'Paragraph', icon: Type, hint: 'Văn bản thông thường', example: 'Ghi lại ý chính và kiến thức cần nhớ.', shortcut: '' },
  heading: { vi: 'Tiêu đề 1', en: 'Heading 1', icon: Heading1, hint: 'Tiêu đề chính của trang', example: 'Chủ đề học tập', shortcut: '#' },
  heading_2: { vi: 'Tiêu đề 2', en: 'Heading 2', icon: Heading2, hint: 'Tiêu đề một phần', example: 'Các khái niệm chính', shortcut: '##' },
  heading_3: { vi: 'Tiêu đề 3', en: 'Heading 3', icon: Heading3, hint: 'Tiêu đề mục nhỏ', example: 'Ví dụ minh họa', shortcut: '###' },
  bullet_list: { vi: 'Danh sách dấu đầu dòng', en: 'Bullet list', icon: List, hint: 'Sắp xếp các ý không theo thứ tự', example: '• Khái niệm\n• Ví dụ\n• Kết luận', shortcut: '-' },
  numbered_list: { vi: 'Danh sách đánh số', en: 'Numbered list', icon: ListOrdered, hint: 'Trình bày các bước theo thứ tự', example: '1. Đọc học liệu\n2. Ghi chú\n3. Ôn tập', shortcut: '1.' },
  check_list: { vi: 'Danh sách kiểm tra', en: 'Checklist', icon: ListChecks, hint: 'Đánh dấu việc đã hoàn thành', example: '☑ Đọc tài liệu\n☐ Ôn lại kiến thức', shortcut: '[]' },
  quote: { vi: 'Trích dẫn', en: 'Quote', icon: Quote, hint: 'Làm nổi bật một đoạn trích', example: '“Học đi đôi với hành.”', shortcut: '>' },
  code_block: { vi: 'Khối mã', en: 'Code block', icon: Code, hint: 'Lưu đoạn mã nguồn', example: 'def learn():\n    return "knowledge"', shortcut: '```' },
};

export default function NotePageEditor({ initialMarkdown, onChange, disabled, decorations, onSelection, insertion, onInserted, compact = false, pageKey, workspaceId, onOpenLearning }: { initialMarkdown: string; onChange: (markdown: string) => void; disabled: boolean; decorations?: ReactNode; onSelection?: (text: string) => void; insertion?: { id: number; text: string }; onInserted?: () => void; compact?: boolean; pageKey?: string; workspaceId?: string; onOpenLearning?: (target: string) => void }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const original = useRef(splitNoteMarkdown(initialMarkdown));
  const [title, setTitle] = useState(original.current.title);
  const titleRef = useRef(title);
  const bodyRef = useRef(original.current.body);
  const latest = useRef(onChange);
  latest.current = onChange;
  const ready = useRef(false);
  const [error, setError] = useState('');
  const [activeStyles, setActiveStyles] = useState<Record<string, boolean>>({});
  const [blockType, setBlockType] = useState('paragraph');
  const inserted = useRef<number | null>(null);
  const linkState = useRef({ workspaceId, onOpenLearning, disabled });
  linkState.current = { workspaceId, onOpenLearning, disabled };
  const editor = useCreateBlockNote({ schema, dictionary: { ...en, placeholders: { ...en.placeholders, default: vi ? 'Bắt đầu viết…' : 'Start writing…' } },
    links: { onClick: event => {
      const href = (event.target as HTMLElement).closest('a')?.getAttribute('href') || '';
      event.preventDefault();
      const target = notebookLearningLink(href, linkState.current.workspaceId);
      if (!linkState.current.disabled) {
        if (target) linkState.current.onOpenLearning?.(target);
        else if (/^(https?:\/\/|mailto:)/i.test(href)) window.open(href, '_blank', 'noopener,noreferrer');
      }
      return true;
    } } });
  const renderHandles = useCallback(() => <BlockHandles editor={editor} />, [editor]);
  useEffect(() => {
    const reopen = (event: Event) => {
      const value = (event as CustomEvent<{ pageKey?: string; text?: string }>).detail;
      if (!pageKey || value?.pageKey !== pageKey || !value.text || !ready.current) return;
      const candidates = [...editor.domElement.querySelectorAll<HTMLElement>('.bn-block-content')]
        .filter(node => node.innerText.includes(value.text!));
      if (candidates.length === 1) { candidates[0].scrollIntoView({ behavior: 'smooth', block: 'center' }); candidates[0].focus(); }
    };
    window.addEventListener('notebook-open-anchor', reopen);
    return () => window.removeEventListener('notebook-open-anchor', reopen);
  }, [editor, pageKey]);
  const renderInsertMenu = useCallback((props: SuggestionMenuProps<DefaultReactSuggestionItem>) => <NoteInsertMenu {...props} compact={compact} />, [compact]);
  useLayoutEffect(() => {
    ready.current = false;
    try {
      if (original.current.body.trim()) editor.replaceBlocks(editor.document, editor.tryParseMarkdownToBlocks(original.current.body));
      ready.current = true;
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : String(failure));
    }
    return () => { ready.current = false; };
  }, [editor]);
  useEffect(() => {
    if (!insertion || inserted.current === insertion.id || !ready.current || disabled) return;
    try {
      const blocks = editor.tryParseMarkdownToBlocks(insertion.text);
      if (!blocks.length) return;
      editor.insertBlocks(blocks, editor.getTextCursorPosition().block, 'after');
      inserted.current = insertion.id;
      editor.focus();
      onInserted?.();
    } catch (failure) { setError(failure instanceof Error ? failure.message : String(failure)); }
  }, [disabled, editor, insertion, onInserted]);
  const tools = [
    { key: 'bold' as const, icon: Bold, label: vi ? 'Đậm' : 'Bold' },
    { key: 'italic' as const, icon: Italic, label: vi ? 'Nghiêng' : 'Italic' },
    { key: 'strike' as const, icon: Strikethrough, label: vi ? 'Gạch ngang' : 'Strikethrough' },
    { key: 'code' as const, icon: Code, label: vi ? 'Mã nội tuyến' : 'Inline code' },
  ];
  const getItems = async (query: string) => {
    const normalize = (value: string) => value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
    return getDefaultSlashMenuItems(editor).flatMap(item => {
      if (!(item.key in blockLabels)) return [];
      const label = blockLabels[item.key as keyof typeof blockLabels];
      const Icon = label.icon;
      const title = vi ? label.vi : label.en;
      if (!normalize([title, label.en, ...(item.aliases || [])].join(' ')).includes(normalize(query))) return [];
      return [{ ...item, title, subtext: vi ? label.hint : item.subtext, group: vi ? 'Khối cơ bản' : 'Basic blocks', icon: <Icon size={18} />, shortcut: label.shortcut, example: vi ? label.example : label.en } satisfies DefaultReactSuggestionItem & { shortcut: string; example: string }];
    });
  };
  const toolsMenu = <div className="note-format-menu"><Popover><PopoverTrigger asChild><button type="button" data-note-format-toggle className="workspace-icon-button" title={vi ? 'Định dạng văn bản' : 'Text formatting'} aria-label={vi ? 'Định dạng văn bản' : 'Text formatting'} disabled={disabled} onMouseDown={event => event.preventDefault()}><Type size={17} /></button></PopoverTrigger>
    <PopoverContent align="end" side="bottom" className="note-format-popover w-[min(390px,calc(100vw-24px))] p-2" onOpenAutoFocus={event => event.preventDefault()} onCloseAutoFocus={event => event.preventDefault()}>
    <div className="note-format-toolbar" role="toolbar" aria-label={vi ? 'Định dạng văn bản' : 'Text formatting'}>
      <Select disabled={disabled} value={blockType} onValueChange={value => {
        const block = editor.getTextCursorPosition().block;
        if (value.startsWith('h')) editor.updateBlock(block, { type: 'heading', props: { level: Number(value[1]) as 1 | 2 | 3 } });
        else editor.updateBlock(block, { type: value as 'paragraph' | 'bulletListItem' | 'numberedListItem' | 'checkListItem' | 'quote' | 'codeBlock' });
        setBlockType(value);
      }}><SelectTrigger className="note-block-select" aria-label={vi ? 'Kiểu đoạn' : 'Block type'}><SelectValue /></SelectTrigger><SelectContent onCloseAutoFocus={event => { event.preventDefault(); editor.focus(); }}>
        <SelectItem value="paragraph">{vi ? 'Văn bản' : 'Text'}</SelectItem><SelectItem value="h1">{vi ? 'Tiêu đề 1' : 'Heading 1'}</SelectItem><SelectItem value="h2">{vi ? 'Tiêu đề 2' : 'Heading 2'}</SelectItem><SelectItem value="h3">{vi ? 'Tiêu đề 3' : 'Heading 3'}</SelectItem><SelectItem value="bulletListItem">{vi ? 'Danh sách' : 'Bullet list'}</SelectItem><SelectItem value="numberedListItem">{vi ? 'Đánh số' : 'Numbered list'}</SelectItem><SelectItem value="checkListItem">Checklist</SelectItem><SelectItem value="quote">{vi ? 'Trích dẫn' : 'Quote'}</SelectItem><SelectItem value="codeBlock">{vi ? 'Khối mã' : 'Code block'}</SelectItem>
      </SelectContent></Select>
      {tools.map(tool => { const Icon = tool.icon; return <button type="button" key={tool.key} disabled={disabled} title={tool.label} aria-label={tool.label} aria-pressed={Boolean(activeStyles[tool.key])} onMouseDown={event => event.preventDefault()} onClick={() => { editor.toggleStyles({ [tool.key]: true }); editor.focus(); setActiveStyles(editor.getActiveStyles()); }}><Icon size={16} /></button>; })}
      <span className="mx-1 h-4 border-l border-border" />
      <button type="button" disabled={disabled} onMouseDown={event => event.preventDefault()} onClick={() => editor.undo()} title={vi ? 'Hoàn tác' : 'Undo'} aria-label={vi ? 'Hoàn tác' : 'Undo'}><Undo2 size={16} /></button>
      <button type="button" disabled={disabled} onMouseDown={event => event.preventDefault()} onClick={() => editor.redo()} title={vi ? 'Làm lại' : 'Redo'} aria-label={vi ? 'Làm lại' : 'Redo'}><Redo2 size={16} /></button>
    </div>
    </PopoverContent></Popover></div>;
  return <div className="note-page-editor" data-note-editor onClickCapture={event => {
    const anchor = (event.target as HTMLElement).closest('a');
    if (!anchor) return;
    const href = anchor.getAttribute('href') || '';
    const target = notebookLearningLink(href, workspaceId);
    if (disabled || !target && !/^(https?:\/\/|mailto:)/i.test(href)) { event.preventDefault(); event.stopPropagation(); }
  }}>
    {error ? <p role="alert" className="p-5 text-sm text-destructive">{error}</p> : <NoteDocument title={title} disabled={disabled} tools={toolsMenu} decorations={decorations} onTitle={value => {
      setTitle(value); titleRef.current = value;
      latest.current(joinNoteMarkdown(original.current, value, bodyRef.current));
    }}>
      <BlockNoteViewRaw editor={editor} theme={document.documentElement.classList.contains('dark') ? 'dark' : 'light'} editable={!disabled} formattingToolbar={false} linkToolbar={false} slashMenu={false} sideMenu={false} filePanel={false} tableHandles={false} emojiPicker={false} comments={false} onChange={() => {
        if (!ready.current) return;
        bodyRef.current = editor.blocksToMarkdownLossy(editor.document);
        latest.current(joinNoteMarkdown(original.current, titleRef.current, bodyRef.current));
      }} onSelectionChange={() => { setActiveStyles(editor.getActiveStyles()); const block = editor.getTextCursorPosition().block; setBlockType(block.type === 'heading' ? `h${block.props.level}` : block.type); onSelection?.(editor.getSelectedText() || editor.blocksToMarkdownLossy([block])); }}>
        <SideMenuController sideMenu={renderHandles} floatingUIOptions={{ useFloatingOptions: { middleware: [] } }} />
        <SuggestionMenuController triggerCharacter="/" getItems={getItems} suggestionMenuComponent={renderInsertMenu} portalElement={document.body} floatingUIOptions={{ useFloatingOptions: { strategy: 'fixed' }, elementProps: { style: { zIndex: 80, maxWidth: 'calc(100vw - 24px)', overflowY: 'auto' } } }} shouldOpen={transaction => !transaction.selection.$from.parent.type.spec.code} />
      </BlockNoteViewRaw>
    </NoteDocument>}
  </div>;
}
