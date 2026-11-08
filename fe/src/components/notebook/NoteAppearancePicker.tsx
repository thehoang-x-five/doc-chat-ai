// Presentation inspired by DeepTutor NotePageHead.tsx (Apache-2.0).
import { FileText, Image, SmilePlus, X } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { NOTE_COVERS, NOTE_ICONS, type NoteAppearance } from '@/lib/noteAppearance';
import { useI18n } from '@/lib/i18n';

export function NoteAppearancePicker({ value, onChange, disabled }: { value: NoteAppearance; onChange: (value: NoteAppearance) => void; disabled: boolean }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  return <div className={`note-decoration${value.cover ? ' has-cover' : ''}`}>
    {value.cover && <div className="note-cover" data-note-cover style={{ backgroundColor: value.cover }} />}
    <div className="note-decoration-tools">
      <Popover><PopoverTrigger asChild><button type="button" disabled={disabled} data-note-icon-picker className={value.icon ? 'note-page-icon' : 'note-decoration-button'} title={vi ? 'Biểu tượng trang' : 'Page icon'} aria-label={vi ? 'Biểu tượng trang' : 'Page icon'}>{value.icon || <><SmilePlus size={14} />{vi ? 'Thêm biểu tượng' : 'Add icon'}</>}</button></PopoverTrigger><PopoverContent align="start" className="note-appearance-popover">
        <div className="note-icon-options">{NOTE_ICONS.map(icon => <button type="button" key={icon} data-note-icon-option={icon} aria-label={icon} aria-pressed={value.icon === icon} onClick={() => onChange({ ...value, icon })}>{icon}</button>)}</div>
        {value.icon && <button type="button" className="note-decoration-button" onClick={() => onChange({ ...value, icon: undefined })}><X size={14} />{vi ? 'Bỏ biểu tượng' : 'Remove icon'}</button>}
      </PopoverContent></Popover>
      <Popover><PopoverTrigger asChild><button type="button" disabled={disabled} data-note-cover-picker className="note-decoration-button"><Image size={14} />{value.cover ? (vi ? 'Đổi ảnh bìa' : 'Change cover') : (vi ? 'Thêm ảnh bìa' : 'Add cover')}</button></PopoverTrigger><PopoverContent align="start" className="note-appearance-popover">
        <div className="note-cover-options">{NOTE_COVERS.map((cover, index) => <button type="button" key={cover} data-note-cover-option={index} style={{ backgroundColor: cover }} aria-label={`${vi ? 'Màu bìa' : 'Cover color'} ${index + 1}`} aria-pressed={value.cover === cover} onClick={() => onChange({ ...value, cover })} />)}</div>
        {value.cover && <button type="button" className="note-decoration-button" onClick={() => onChange({ ...value, cover: undefined })}><X size={14} />{vi ? 'Bỏ ảnh bìa' : 'Remove cover'}</button>}
      </PopoverContent></Popover>
    </div>
  </div>;
}

export function NoteCardIcon({ icon }: { icon?: string }) {
  return <span className="note-card-icon" aria-hidden="true">{icon || <FileText size={20} strokeWidth={1.5} />}</span>;
}
