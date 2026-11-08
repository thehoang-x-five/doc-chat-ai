import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { BookOpen, Loader2, Plus, RefreshCw } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import type { AppOutletContext } from '@/App';
import { apiClient } from '@/lib/api';
import { QUERY_KEYS } from '@/lib/queryClient';
import { useI18n } from '@/lib/i18n';
import { CreateWorkspaceDialog } from '@/components/layout/WorkspaceDialogs';

export function EmptyWorkspace() {
  const { language } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const [open, setOpen] = useState(false);
  const workspaces = useQuery({ queryKey: QUERY_KEYS.workspaces(), queryFn: () => apiClient.getWorkspaces() });
  const vi = language === 'vi';
  if (workspaces.isPending) return <div className="source-empty h-full"><Loader2 className="animate-spin" size={24} /><span>{vi ? 'Đang tải không gian học tập...' : 'Loading workspace...'}</span></div>;
  return <div className="source-empty h-full">
    <BookOpen size={36} strokeWidth={1.5} />
    <h1 className="text-foreground">{workspaces.isError ? (vi ? 'Không tải được không gian học tập' : 'Could not load workspaces') : (vi ? 'Không gian học tập của bạn' : 'Your learning workspace')}</h1>
    {workspaces.isError ? <button type="button" className="inline-flex items-center gap-2" onClick={() => void workspaces.refetch()}><RefreshCw size={16} />{vi ? 'Thử lại' : 'Retry'}</button>
      : <button type="button" className="inline-flex items-center gap-2 rounded-md border border-border px-4 py-2.5" onClick={() => setOpen(true)}><Plus size={16} />{vi ? 'Tạo không gian học tập' : 'Create workspace'}</button>}
    <CreateWorkspaceDialog open={open} onOpenChange={setOpen} pushToast={pushToast} onCreated={workspace => {
      localStorage.setItem('currentWorkspaceId', workspace.id);
      window.dispatchEvent(new CustomEvent('workspace-changed', { detail: { workspaceId: workspace.id } }));
    }} />
  </div>;
}
