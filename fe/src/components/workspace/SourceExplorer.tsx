import { useState } from 'react';
import { AudioLines, CheckCheck, FileImage, FileSpreadsheet, FileText, FolderOpen, Loader2, Plus, RefreshCw, Search } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import { useWorkspace } from './WorkspaceContext';
import { useI18n } from '@/lib/i18n';
import { toggleSource } from '@/lib/workspaceModel';

const ready = new Set(['READY', 'READY_BASIC', 'READY_ENRICHED']);

export function SourceExplorer({ onOpen }: { onOpen?: () => void }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const { pathname } = useLocation();
  const { documents, documentsLoading, documentsError, refreshDocuments, selection, setSelection, openDocument } = useWorkspace();
  const [search, setSearch] = useState('');
  const readyIds = documents.filter(item => ready.has(item.status)).map(item => item.id);
  const filtered = documents.filter(item => (item.name || item.title || '').toLocaleLowerCase().includes(search.toLocaleLowerCase()));
  const selecting = pathname === '/chat';

  return <section className="source-explorer" aria-label={vi ? 'Học liệu trong workspace' : 'Workspace study materials'}>
    <div className="source-section-heading">
      <h2>{vi ? 'HỌC LIỆU' : 'MATERIALS'} <span>{documents.length}</span></h2>
      <div className="flex items-center gap-1">
        <button type="button" onClick={refreshDocuments} className="workspace-icon-button" aria-label={vi ? 'Làm mới học liệu' : 'Refresh materials'} title={vi ? 'Làm mới' : 'Refresh'}><RefreshCw size={14} /></button>
        <Link to="/knowledge?sourceAction=add" onClick={onOpen} className="workspace-icon-button" aria-label={vi ? 'Thêm học liệu' : 'Add materials'} title={vi ? 'Thêm học liệu' : 'Add materials'}><Plus size={16} /></Link>
      </div>
    </div>
    <label className="source-search"><Search size={14} /><input aria-label={vi ? 'Tìm học liệu' : 'Find materials'} placeholder={vi ? 'Tìm học liệu...' : 'Find materials...'} value={search} onChange={event => setSearch(event.target.value)} /></label>
    {selecting && <button type="button" className="source-all" aria-pressed={selection.kind === 'all'} onClick={() => setSelection(selection.kind === 'all' ? { kind: 'selected', ids: [] } : { kind: 'all' })}>
      <CheckCheck size={15} /><span>{vi ? 'Tất cả nguồn' : 'All sources'}</span><span>{selection.kind === 'all' ? readyIds.length : selection.ids.length}</span>
    </button>}
    <div className="source-list">
      {documentsLoading && <div className="source-empty"><Loader2 size={18} className="animate-spin" /><span>{vi ? 'Đang tải...' : 'Loading...'}</span></div>}
      {documentsError && <div className="source-empty"><span>{vi ? 'Không tải được học liệu.' : 'Could not load materials.'}</span><button type="button" onClick={refreshDocuments}>{vi ? 'Thử lại' : 'Retry'}</button></div>}
      {!documentsLoading && !documentsError && filtered.length === 0 && <div className="source-empty"><FolderOpen size={24} /><span>{search ? (vi ? 'Không có kết quả' : 'No results') : (vi ? 'Chưa có học liệu' : 'No study materials')}</span><Link to="/knowledge" onClick={onOpen}>{vi ? 'Mở kho học liệu' : 'Open materials'}</Link></div>}
      {filtered.map(document => {
        const available = ready.has(document.status);
        const checked = selection.kind === 'all' ? available : selection.ids.includes(document.id);
        const Icon = document.mimeType?.startsWith('image/') ? FileImage : document.mimeType?.startsWith('audio/') ? AudioLines : /xlsx|csv/i.test(document.name) ? FileSpreadsheet : FileText;
        return <div className="source-row" key={document.id} data-source-id={document.id}>
          {selecting && <input type="checkbox" aria-label={`${vi ? 'Chọn nguồn' : 'Select source'} ${document.name}`} checked={checked} disabled={!available} onChange={() => setSelection(toggleSource(selection, document.id, readyIds))} />}
          <button type="button" className="source-document" onClick={() => { openDocument(document); onOpen?.(); }} title={document.name}>
            <Icon size={16} className={available ? 'source-file-icon' : 'text-muted-foreground'} />
            <span><span className="source-name">{document.name}</span><span className="source-state"><i data-ready={available} />{available ? (vi ? 'Sẵn sàng' : 'Ready') : document.status}</span></span>
          </button>
        </div>;
      })}
    </div>
    <Link to="/knowledge" onClick={onOpen} className="source-manage"><FolderOpen size={15} />{vi ? 'Quản lý học liệu' : 'Manage materials'}</Link>
  </section>;
}
