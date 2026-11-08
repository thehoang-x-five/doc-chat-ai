import { Navigate, useSearchParams } from 'react-router-dom';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { EmptyWorkspace } from '@/components/workspace/EmptyWorkspace';
import { NotebookNotes } from '@/components/notebook/NotebookNotes';
import { studyChatUrl } from '@/lib/workspaceModel';
import { useAuth } from '@/lib/auth';

export default function Notebook() {
  const { workspaceId } = useWorkspace();
  const { user } = useAuth();
  const [params] = useSearchParams();
  if (!workspaceId) return <EmptyWorkspace />;
  if (params.get('section') === 'products') return <Navigate to={studyChatUrl(params.toString())} replace />;
  return <div className="notebook-page" data-notebook>
    <NotebookNotes key={`${workspaceId}:${user?.id}`} workspaceId={workspaceId} />
  </div>;
}
