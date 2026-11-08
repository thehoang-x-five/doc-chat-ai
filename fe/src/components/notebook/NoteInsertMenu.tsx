// Adapted from DeepTutor NoteInsertMenu.tsx (Apache-2.0); Markdown blocks only.
import { useEffect, useRef, useState } from 'react';
import { SuggestionMenu } from '@blocknote/core/extensions';
import { useExtension, type DefaultReactSuggestionItem, type SuggestionMenuProps } from '@blocknote/react';
import { CornerDownLeft, Search } from 'lucide-react';
import { useI18n } from '@/lib/i18n';

type NoteMenuItem = DefaultReactSuggestionItem & { shortcut?: string; example?: string };

export default function NoteInsertMenu({ items, selectedIndex, onItemClick, compact = false }: SuggestionMenuProps<NoteMenuItem> & { compact?: boolean }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const suggestion = useExtension(SuggestionMenu);
  const list = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<{ index: number; signature: string } | null>(null);
  const signature = items.map(item => item.title).join('\n');
  const hoverIndex = hover?.signature === signature ? hover.index : undefined;
  const activeIndex = Math.min(hoverIndex ?? selectedIndex ?? 0, items.length - 1);
  const selected = items[activeIndex];
  useEffect(() => { list.current?.querySelector(`#bn-suggestion-menu-item-${selectedIndex ?? 0}`)?.scrollIntoView({ block: 'nearest' }); }, [selectedIndex]);
  useEffect(() => {
    const keyboard = (event: KeyboardEvent) => {
      if (event.isComposing || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey
        || !(event.target instanceof Element) || !event.target.closest('.bn-editor,[data-note-insert-menu]')) return;
      // BlockNote owns arrow navigation; Enter must insert the visible hovered item.
      if (event.key === 'Enter' && hoverIndex !== undefined && items[hoverIndex]) {
        event.preventDefault(); event.stopPropagation(); onItemClick?.(items[hoverIndex]);
      }
      if (['ArrowUp', 'ArrowDown', 'Home', 'End', 'Enter'].includes(event.key)) setHover(null);
    };
    document.addEventListener('keydown', keyboard, true);
    return () => document.removeEventListener('keydown', keyboard, true);
  }, [hoverIndex, items, onItemClick]);
  return <div className="note-insert-menu" data-note-insert-menu data-compact={compact} onMouseLeave={() => setHover(null)}>
    <div className="note-insert-list">
      <header><Search size={14} /><span>{vi ? 'Tìm loại khối' : 'Find a block'}</span></header>
      <div ref={list} id="bn-suggestion-menu" role="listbox" aria-label={vi ? 'Chèn khối' : 'Insert block'}>
        {items.length ? items.map((item, index) => <div key={item.title}>
          {(!index || item.group !== items[index - 1].group) && <p className="note-insert-group">{item.group}</p>}
          <button type="button" role="option" id={`bn-suggestion-menu-item-${index}`} aria-selected={index === activeIndex} onMouseEnter={() => setHover({ index, signature })} onFocus={() => setHover({ index, signature })} onMouseDown={event => event.preventDefault()} onClick={() => onItemClick?.(item)} title={item.subtext}>
            {item.icon}<span>{item.title}</span>{item.shortcut && <kbd>{item.shortcut}</kbd>}
          </button>
        </div>) : <p className="note-insert-empty">{vi ? 'Không tìm thấy loại khối' : 'No matching blocks'}</p>}
      </div>
      <footer><button type="button" onMouseDown={event => event.preventDefault()} onClick={() => suggestion.closeMenu()}>{vi ? 'Đóng' : 'Close'} <kbd>Esc</kbd></button><span><CornerDownLeft size={13} />{vi ? 'Chọn' : 'Select'}</span></footer>
    </div>
    {!compact && selected && <aside className="note-insert-preview" aria-hidden="true"><div>{selected.example}</div><strong>{selected.title}</strong><p>{selected.subtext}</p></aside>}
  </div>;
}
