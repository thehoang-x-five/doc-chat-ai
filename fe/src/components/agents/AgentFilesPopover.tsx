import { useState } from 'react';
import { ChevronDown, FolderOpen } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { GeneratedFilesPanel } from '@/components/chat/GeneratedFilesPanel';

export function AgentFilesPopover({ workspaceId, agentId, conversationId, vi }: {
  workspaceId: string; agentId?: string; conversationId?: string; vi: boolean;
}) {
  const [open, setOpen] = useState(false);
  if (!agentId && !conversationId) return null;
  return <section className="space-y-1" data-agent-files-section>
    <h4 className="text-xs font-normal text-muted-foreground">{vi ? 'Tệp đã tạo' : 'Generated files'}</h4>
    <Popover open={open} onOpenChange={setOpen}>
    <PopoverTrigger asChild><button type="button" data-agent-files-trigger className="flex h-8 w-full min-w-0 items-center gap-2 rounded-md border border-input bg-background px-2.5 text-xs hover:bg-muted" aria-label={vi ? 'Xem tệp đã tạo' : 'View generated files'}><FolderOpen size={14} className="shrink-0 text-muted-foreground" /><span className="min-w-0 flex-1 truncate text-left">{vi ? 'Xem tệp' : 'View files'}</span><ChevronDown size={13} className="shrink-0 text-muted-foreground" /></button></PopoverTrigger>
    <PopoverContent data-agent-files-popover className="agent-files-popover rounded-none border-0 p-0" aria-label={agentId ? (vi ? 'Tệp của Agent' : 'Agent files') : (vi ? 'Tệp của nhóm' : 'Group files')} align="end" sideOffset={8} collisionPadding={10}>
      <GeneratedFilesPanel key={`${workspaceId}:${agentId || conversationId}`} workspaceId={workspaceId} agentId={agentId} conversationId={conversationId} embedded vi={vi} onClose={() => setOpen(false)} />
    </PopoverContent>
    </Popover>
  </section>;
}
