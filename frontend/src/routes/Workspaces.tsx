import { useEffect, useMemo, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
  BriefcaseBusiness,
  CalendarDays,
  Check,
  ChevronsUpDown,
  Gauge,
  Loader2,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Trash2,
  UserPlus,
  Users,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { apiClient, type Workspace, type WorkspaceMember } from '@/lib/api';
import type { AppOutletContext } from '@/App';
import { Button } from '@/components/ui/button';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { cn } from '@/lib/utils';

type WorkspacePolicy = 'strict' | 'balanced' | 'open';
type EditableMemberRole = 'EDITOR' | 'VIEWER';
type BusyAction = 'create' | 'update' | 'delete' | 'add-member' | 'remove-member' | null;

const POLICY_COLORS: Record<WorkspacePolicy, string> = {
  strict: 'border-red-200 bg-red-50 text-red-700 dark:border-red-900/60 dark:bg-red-950/30 dark:text-red-300',
  balanced: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-300',
  open: 'border-green-200 bg-green-50 text-green-700 dark:border-green-900/60 dark:bg-green-950/30 dark:text-green-300',
};

const ROLE_COLORS: Record<string, string> = {
  OWNER: 'border-purple-200 bg-purple-50 text-purple-700 dark:border-purple-900/60 dark:bg-purple-950/30 dark:text-purple-300',
  EDITOR: 'border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-900/60 dark:bg-blue-950/30 dark:text-blue-300',
  VIEWER: 'border-slate-200 bg-slate-50 text-slate-700 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300',
};

const normalizeRole = (role?: string) => (role || 'VIEWER').trim().toUpperCase();
const WORKSPACE_CHANGED_EVENT = 'workspace-changed';

const Workspaces = () => {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspace, setSelectedWorkspace] = useState<Workspace | null>(null);
  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [membersLoading, setMembersLoading] = useState(false);
  const [busyAction, setBusyAction] = useState<BusyAction>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showMemberDialog, setShowMemberDialog] = useState(false);
  const [showSettingsDialog, setShowSettingsDialog] = useState(false);
  const [workspaceToDelete, setWorkspaceToDelete] = useState<Workspace | null>(null);
  const [memberToRemove, setMemberToRemove] = useState<WorkspaceMember | null>(null);

  const [newName, setNewName] = useState('');
  const [newPolicy, setNewPolicy] = useState<WorkspacePolicy>('balanced');
  const [newThreshold, setNewThreshold] = useState(0.7);
  const [memberEmail, setMemberEmail] = useState('');
  const [memberRole, setMemberRole] = useState<EditableMemberRole>('VIEWER');
  const [policyPopoverOpen, setPolicyPopoverOpen] = useState(false);
  const [settingsPolicyPopoverOpen, setSettingsPolicyPopoverOpen] = useState(false);
  const [memberRolePopoverOpen, setMemberRolePopoverOpen] = useState(false);

  const getErrorMessage = (error: unknown) => {
    if (error instanceof Error && error.message) return error.message;
    if (typeof error === 'string') return error;
    return t.toast?.error || t.common?.error || 'An error occurred';
  };

  const getPolicyLabel = (policy: WorkspacePolicy) => {
    if (policy === 'strict') return t.workspace?.policyStrictShort || 'Strict';
    if (policy === 'open') return t.workspace?.policyOpenShort || 'Open';
    return t.workspace?.policyBalancedShort || 'Balanced';
  };

  const getRoleLabel = (role: string) => {
    const normalized = normalizeRole(role);
    if (normalized === 'OWNER') return t.workspace?.roleOwner || 'Owner';
    if (normalized === 'EDITOR') return t.workspace?.roleEditor || 'Editor';
    return t.workspace?.roleViewerLabel || 'Viewer';
  };

  const selectWorkspace = (workspace: Workspace | null, broadcast = true) => {
    setSelectedWorkspace(workspace);
    if (workspace) {
      localStorage.setItem('currentWorkspaceId', workspace.id);
    } else {
      localStorage.removeItem('currentWorkspaceId');
    }
    if (broadcast) {
      window.dispatchEvent(new CustomEvent(WORKSPACE_CHANGED_EVENT, {
        detail: { workspaceId: workspace?.id || null },
      }));
    }
  };

  const loadWorkspaces = async () => {
    try {
      setLoading(true);
      const data = await apiClient.getWorkspaces();
      setWorkspaces(data);

      const savedId = localStorage.getItem('currentWorkspaceId');
      const nextSelected = data.find((workspace) => workspace.id === savedId) || data[0] || null;
      selectWorkspace(nextSelected, false);
    } catch (error) {
      console.error('Failed to load workspaces:', error);
      pushToast({
        type: 'error',
        message: `${t.workspace?.loadFailed || 'Failed to load workspaces'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setLoading(false);
    }
  };

  const loadMembers = async (workspaceId: string) => {
    try {
      setMembersLoading(true);
      const data = await apiClient.getWorkspaceMembers(workspaceId);
      setMembers(data);
    } catch (error) {
      console.error('Failed to load members:', error);
      setMembers([]);
      pushToast({
        type: 'error',
        message: `${t.workspace?.loadMembersFailed || 'Failed to load members'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setMembersLoading(false);
    }
  };

  useEffect(() => {
    void loadWorkspaces();
  }, []);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const nextWorkspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');

      if (!nextWorkspaceId || nextWorkspaceId === selectedWorkspace?.id) return;

      const nextWorkspace = workspaces.find((workspace) => workspace.id === nextWorkspaceId);
      if (nextWorkspace) {
        setSearchQuery('');
        selectWorkspace(nextWorkspace, false);
      } else {
        void loadWorkspaces();
      }
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [selectedWorkspace?.id, workspaces]);

  useEffect(() => {
    if (selectedWorkspace) {
      void loadMembers(selectedWorkspace.id);
    } else {
      setMembers([]);
    }
  }, [selectedWorkspace?.id]);

  const filteredWorkspaces = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return workspaces;

    return workspaces.filter((workspace) =>
      [workspace.name, workspace.answerPolicy]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
        .includes(query)
    );
  }, [searchQuery, workspaces]);

  const totalMembers = members.length || selectedWorkspace?.memberCount || 0;
  const selectedPolicy = (selectedWorkspace?.answerPolicy || 'balanced') as WorkspacePolicy;

  const openCreateDialog = () => {
    setNewName('');
    setNewPolicy('balanced');
    setNewThreshold(0.7);
    setShowCreateDialog(true);
  };

  const openSettingsDialog = () => {
    if (!selectedWorkspace) return;
    setNewName(selectedWorkspace.name);
    setNewPolicy((selectedWorkspace.answerPolicy || 'balanced') as WorkspacePolicy);
    setNewThreshold(selectedWorkspace.confidenceThreshold ?? 0.7);
    setShowSettingsDialog(true);
  };

  const handleCreateWorkspace = async () => {
    if (!newName.trim() || busyAction) return;

    setBusyAction('create');
    try {
      const workspace = await apiClient.createWorkspace({
        name: newName.trim(),
        answerPolicy: newPolicy,
        confidenceThreshold: newThreshold,
      });
      setWorkspaces((current) => [workspace, ...current]);
      selectWorkspace(workspace);
      setShowCreateDialog(false);
      setNewName('');
      pushToast({ type: 'success', message: t.workspace?.createSuccess || 'Workspace created' });
    } catch (error) {
      console.error('Failed to create workspace:', error);
      pushToast({
        type: 'error',
        message: `${t.workspace?.createFailed || 'Failed to create workspace'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setBusyAction(null);
    }
  };

  const handleUpdateWorkspace = async () => {
    if (!selectedWorkspace || !newName.trim() || busyAction) return;

    setBusyAction('update');
    try {
      const updated = await apiClient.updateWorkspace(selectedWorkspace.id, {
        name: newName.trim(),
        answerPolicy: newPolicy,
        confidenceThreshold: newThreshold,
      });
      setWorkspaces((current) => current.map((workspace) => (workspace.id === updated.id ? updated : workspace)));
      selectWorkspace(updated);
      setShowSettingsDialog(false);
      pushToast({ type: 'success', message: t.workspace?.updateSuccess || 'Workspace updated' });
    } catch (error) {
      console.error('Failed to update workspace:', error);
      pushToast({
        type: 'error',
        message: `${t.workspace?.updateFailed || 'Failed to update workspace'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setBusyAction(null);
    }
  };

  const handleDeleteWorkspace = async () => {
    if (!workspaceToDelete || busyAction) return;

    setBusyAction('delete');
    try {
      await apiClient.deleteWorkspace(workspaceToDelete.id);
      const remaining = workspaces.filter((workspace) => workspace.id !== workspaceToDelete.id);
      setWorkspaces(remaining);
      if (selectedWorkspace?.id === workspaceToDelete.id) {
        selectWorkspace(remaining[0] || null);
      }
      setWorkspaceToDelete(null);
      pushToast({ type: 'success', message: t.workspace?.deleteSuccess || 'Workspace deleted' });
    } catch (error) {
      console.error('Failed to delete workspace:', error);
      pushToast({
        type: 'error',
        message: `${t.workspace?.deleteFailed || 'Failed to delete workspace'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setBusyAction(null);
    }
  };

  const handleAddMember = async () => {
    if (!selectedWorkspace || !memberEmail.trim() || busyAction) return;

    setBusyAction('add-member');
    try {
      const member = await apiClient.addWorkspaceMember(selectedWorkspace.id, memberEmail.trim(), memberRole);
      setMembers((current) => [...current, member]);
      setWorkspaces((current) =>
        current.map((workspace) =>
          workspace.id === selectedWorkspace.id
            ? { ...workspace, memberCount: (workspace.memberCount || totalMembers) + 1 }
            : workspace
        )
      );
      setShowMemberDialog(false);
      setMemberEmail('');
      setMemberRole('VIEWER');
      pushToast({ type: 'success', message: t.workspace?.memberAdded || 'Member added' });
    } catch (error) {
      console.error('Failed to add member:', error);
      pushToast({
        type: 'error',
        message: `${t.workspace?.addMemberFailed || 'Failed to add member'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setBusyAction(null);
    }
  };

  const handleRemoveMember = async () => {
    if (!selectedWorkspace || !memberToRemove || busyAction) return;

    setBusyAction('remove-member');
    try {
      await apiClient.removeWorkspaceMember(selectedWorkspace.id, memberToRemove.userId);
      setMembers((current) => current.filter((member) => member.userId !== memberToRemove.userId));
      setWorkspaces((current) =>
        current.map((workspace) =>
          workspace.id === selectedWorkspace.id
            ? { ...workspace, memberCount: Math.max((workspace.memberCount || totalMembers) - 1, 0) }
            : workspace
        )
      );
      setMemberToRemove(null);
      pushToast({ type: 'success', message: t.workspace?.memberRemoved || 'Member removed' });
    } catch (error) {
      console.error('Failed to remove member:', error);
      pushToast({
        type: 'error',
        message: `${t.workspace?.removeMemberFailed || 'Failed to remove member'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setBusyAction(null);
    }
  };

  const policyOptions: Array<{ value: WorkspacePolicy; label: string; description: string }> = [
    { value: 'strict', label: getPolicyLabel('strict'), description: t.workspace?.policyStrict || 'Refuse if low confidence' },
    { value: 'balanced', label: getPolicyLabel('balanced'), description: t.workspace?.policyBalanced || 'Fallback with disclaimer' },
    { value: 'open', label: getPolicyLabel('open'), description: t.workspace?.policyOpen || 'Always answer' },
  ];

  const roleOptions: Array<{ value: EditableMemberRole; label: string; description: string }> = [
    { value: 'EDITOR', label: t.workspace?.roleEditor || 'Editor', description: t.workspace?.roleEditorDesc || 'Can edit documents' },
    { value: 'VIEWER', label: t.workspace?.roleViewerLabel || 'Viewer', description: t.workspace?.roleViewer || 'Read only' },
  ];

  const PolicyPopover = ({
    value,
    onChange,
    open,
    onOpenChange,
  }: {
    value: WorkspacePolicy;
    onChange: (value: WorkspacePolicy) => void;
    open: boolean;
    onOpenChange: (open: boolean) => void;
  }) => (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="outline"
          role="combobox"
          aria-expanded={open}
          className="mt-1 h-10 w-full justify-between rounded-lg px-3 font-normal"
        >
          <span className="truncate">{policyOptions.find((option) => option.value === value)?.label}</span>
          <ChevronsUpDown className="h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[var(--radix-popover-trigger-width)] p-0" align="start">
        <Command>
          <CommandInput placeholder={t.workspace?.searchPolicy || 'Search policies...'} />
          <CommandList>
            <CommandEmpty>{t.search?.noResults || 'No results found'}</CommandEmpty>
            <CommandGroup>
              {policyOptions.map((option) => (
                <CommandItem
                  key={option.value}
                  value={`${option.label} ${option.description}`}
                  onSelect={() => {
                    onChange(option.value);
                    onOpenChange(false);
                  }}
                >
                  <Check className={cn('mr-2 h-4 w-4', value === option.value ? 'opacity-100' : 'opacity-0')} />
                  <div className="min-w-0">
                    <div className="text-sm font-medium">{option.label}</div>
                    <div className="truncate text-xs text-muted-foreground">{option.description}</div>
                  </div>
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );

  const RolePopover = () => (
    <Popover open={memberRolePopoverOpen} onOpenChange={setMemberRolePopoverOpen}>
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="outline"
          role="combobox"
          aria-expanded={memberRolePopoverOpen}
          className="mt-1 h-10 w-full justify-between rounded-lg px-3 font-normal"
        >
          <span className="truncate">{roleOptions.find((option) => option.value === memberRole)?.label}</span>
          <ChevronsUpDown className="h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[var(--radix-popover-trigger-width)] p-0" align="start">
        <Command>
          <CommandInput placeholder={t.workspace?.searchRole || 'Search roles...'} />
          <CommandList>
            <CommandEmpty>{t.search?.noResults || 'No results found'}</CommandEmpty>
            <CommandGroup>
              {roleOptions.map((option) => (
                <CommandItem
                  key={option.value}
                  value={`${option.label} ${option.description}`}
                  onSelect={() => {
                    setMemberRole(option.value);
                    setMemberRolePopoverOpen(false);
                  }}
                >
                  <Check className={cn('mr-2 h-4 w-4', memberRole === option.value ? 'opacity-100' : 'opacity-0')} />
                  <div className="min-w-0">
                    <div className="text-sm font-medium">{option.label}</div>
                    <div className="truncate text-xs text-muted-foreground">{option.description}</div>
                  </div>
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );

  return (
    <div className="flex h-[calc(100vh-96px)] min-h-0 flex-col space-y-2">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">{t.workspace?.title || 'Workspaces'}</h1>
          <p className="text-xs text-muted-foreground">
            {t.workspace?.subtitle || 'Manage your workspaces and team members'}
          </p>
        </div>
        <Button onClick={openCreateDialog} size="sm" className="rounded-lg">
          <Plus className="h-4 w-4" />
          {t.workspace?.create || 'Create Workspace'}
        </Button>
      </div>

      <div className="grid min-h-0 flex-1 gap-3 xl:grid-cols-[360px_minmax(0,1fr)]">
        <aside className="flex min-h-0 flex-col rounded-xl border border-border bg-card">
          <div className="border-b border-border p-3">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-[15px] font-semibold">{t.workspace?.yourWorkspaces || 'Your Workspaces'}</h2>
              <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
                {workspaces.length}
              </span>
            </div>
            <label className="relative block">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="search"
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder={t.workspace?.searchPlaceholder || 'Search workspaces...'}
                className="w-full rounded-lg border border-border bg-background py-2 pl-9 pr-3 text-sm outline-none transition-colors focus:border-primary"
              />
            </label>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto p-2">
            {loading ? (
              <div className="flex h-40 items-center justify-center">
                <Loader2 className="h-6 w-6 animate-spin text-primary" />
              </div>
            ) : workspaces.length === 0 ? (
              <div className="flex h-40 flex-col items-center justify-center rounded-lg border border-dashed border-border p-4 text-center">
                <BriefcaseBusiness className="mb-2 h-8 w-8 text-muted-foreground/60" />
                <p className="text-sm font-medium">{t.workspace?.noWorkspaces || 'No workspaces yet'}</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  {t.workspace?.noWorkspacesHint || 'Create one to organize documents and memory.'}
                </p>
              </div>
            ) : filteredWorkspaces.length === 0 ? (
              <div className="flex h-32 items-center justify-center rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">
                {t.workspace?.noWorkspaceMatches || 'No matching workspaces'}
              </div>
            ) : (
              <div className="space-y-2">
                {filteredWorkspaces.map((workspace) => {
                  const isSelected = selectedWorkspace?.id === workspace.id;
                  const policy = (workspace.answerPolicy || 'balanced') as WorkspacePolicy;

                  return (
                    <button
                      key={workspace.id}
                      type="button"
                      onClick={() => selectWorkspace(workspace)}
                      className={cn(
                        'w-full rounded-lg border p-3 text-left transition-colors',
                        isSelected
                          ? 'border-primary bg-primary/10'
                          : 'border-border bg-background hover:border-primary/30 hover:bg-primary/5'
                      )}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <h3 className="truncate text-sm font-semibold">{workspace.name}</h3>
                          <div className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
                            <Users className="h-3.5 w-3.5" />
                            <span>{workspace.memberCount || 1}</span>
                            <span>·</span>
                            <span>{new Date(workspace.createdAt).toLocaleDateString()}</span>
                          </div>
                        </div>
                        <span className={cn('rounded-full border px-2 py-0.5 text-[11px] font-medium', POLICY_COLORS[policy])}>
                          {getPolicyLabel(policy)}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </aside>

        <main className="min-h-0 min-w-0">
          {selectedWorkspace ? (
            <div className="flex h-full min-h-0 flex-col space-y-3">
              <section className="shrink-0 rounded-xl border border-border bg-card p-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="mb-2 flex items-center gap-2">
                      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
                        <BriefcaseBusiness className="h-4 w-4" />
                      </div>
                      <div>
                        <h2 className="truncate text-base font-semibold">{selectedWorkspace.name}</h2>
                        <p className="text-xs text-muted-foreground">
                          {t.workspace?.selectedWorkspace || 'Selected workspace'}
                        </p>
                      </div>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={openSettingsDialog} className="rounded-lg">
                      <Settings className="h-4 w-4" />
                      {t.workspace?.settingsShort || t.common?.edit || 'Edit'}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setWorkspaceToDelete(selectedWorkspace)}
                      className="rounded-lg border-destructive/30 text-destructive hover:bg-destructive/10 hover:text-destructive"
                    >
                      <Trash2 className="h-4 w-4" />
                      {t.common?.delete || 'Delete'}
                    </Button>
                  </div>
                </div>

                <div className="mt-3 grid gap-2 md:grid-cols-4">
                  <div className="rounded-lg border border-border bg-background p-3">
                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span>{t.workspace?.members || 'Members'}</span>
                      <Users className="h-4 w-4" />
                    </div>
                    <div className="mt-2 text-xl font-semibold">{totalMembers}</div>
                  </div>
                  <div className="rounded-lg border border-border bg-background p-3">
                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span>{t.workspace?.answerPolicy || 'Answer Policy'}</span>
                      <ShieldCheck className="h-4 w-4" />
                    </div>
                    <div className="mt-2">
                      <span className={cn('rounded-full border px-2 py-0.5 text-xs font-medium', POLICY_COLORS[selectedPolicy])}>
                        {getPolicyLabel(selectedPolicy)}
                      </span>
                    </div>
                  </div>
                  <div className="rounded-lg border border-border bg-background p-3">
                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span>{t.workspace?.confidenceThreshold || 'Confidence Threshold'}</span>
                      <Gauge className="h-4 w-4" />
                    </div>
                    <div className="mt-2 text-xl font-semibold">
                      {((selectedWorkspace.confidenceThreshold ?? 0.7) * 100).toFixed(0)}%
                    </div>
                  </div>
                  <div className="rounded-lg border border-border bg-background p-3">
                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span>{t.workspace?.createdAt || 'Created'}</span>
                      <CalendarDays className="h-4 w-4" />
                    </div>
                    <div className="mt-2 text-sm font-medium">
                      {new Date(selectedWorkspace.createdAt).toLocaleDateString()}
                    </div>
                  </div>
                </div>
              </section>

              <section className="flex min-h-0 flex-1 flex-col rounded-xl border border-border bg-card">
                <div className="flex items-center justify-between border-b border-border p-3">
                  <div>
                    <h3 className="text-sm font-semibold">{t.workspace?.members || 'Members'}</h3>
                    <p className="text-xs text-muted-foreground">
                      {t.workspace?.membersDesc || 'People who can access this workspace'}
                    </p>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => setShowMemberDialog(true)} className="rounded-lg">
                    <UserPlus className="h-4 w-4" />
                    {t.workspace?.addMember || 'Add Member'}
                  </Button>
                </div>

                <div className="min-h-0 flex-1 overflow-y-auto p-3">
                  {membersLoading ? (
                    <div className="flex h-32 items-center justify-center">
                      <Loader2 className="h-6 w-6 animate-spin text-primary" />
                    </div>
                  ) : members.length === 0 ? (
                    <div className="flex h-40 flex-col items-center justify-center rounded-lg border border-dashed border-border text-center">
                      <Users className="mb-2 h-8 w-8 text-muted-foreground/60" />
                      <p className="text-sm text-muted-foreground">{t.workspace?.noMembers || 'No members yet'}</p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {members.map((member) => {
                        const role = normalizeRole(member.role);
                        const displayName = member.name || member.email;

                        return (
                          <div
                            key={member.userId}
                            className="flex items-center justify-between gap-3 rounded-lg border border-border bg-background p-3 transition-colors hover:bg-muted/40"
                          >
                            <div className="flex min-w-0 items-center gap-3">
                              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-sm font-semibold text-primary">
                                {(displayName || '?').charAt(0).toUpperCase()}
                              </div>
                              <div className="min-w-0">
                                <div className="truncate text-sm font-medium">{displayName}</div>
                                <div className="truncate text-xs text-muted-foreground">{member.email}</div>
                              </div>
                            </div>
                            <div className="flex shrink-0 items-center gap-2">
                              <span className={cn('rounded-full border px-2 py-0.5 text-xs font-medium', ROLE_COLORS[role] || ROLE_COLORS.VIEWER)}>
                                {getRoleLabel(role)}
                              </span>
                              {role !== 'OWNER' && (
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  onClick={() => setMemberToRemove(member)}
                                  className="h-8 w-8 rounded-lg text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                                  title={t.workspace?.removeMember || 'Remove member'}
                                >
                                  <Trash2 className="h-4 w-4" />
                                </Button>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </section>
            </div>
          ) : (
            <div className="flex h-[calc(100vh-150px)] items-center justify-center rounded-xl border border-dashed border-border bg-card">
              <div className="text-center">
                <BriefcaseBusiness className="mx-auto mb-3 h-10 w-10 text-muted-foreground/60" />
                <p className="text-sm text-muted-foreground">
                  {t.workspace?.selectWorkspace || 'Select a workspace to view details'}
                </p>
              </div>
            </div>
          )}
        </main>
      </div>

      <Dialog open={showCreateDialog} onOpenChange={(open) => !busyAction && setShowCreateDialog(open)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t.workspace?.create || 'Create Workspace'}</DialogTitle>
            <DialogDescription>{t.workspace?.createDesc || 'Create a new workspace for your team'}</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">{t.workspace?.name || 'Name'}</label>
              <input
                type="text"
                value={newName}
                onChange={(event) => setNewName(event.target.value)}
                className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary"
                placeholder={t.workspace?.namePlaceholder || 'My Workspace'}
              />
            </div>
            <div>
              <label className="text-sm font-medium">{t.workspace?.answerPolicy || 'Answer Policy'}</label>
              <PolicyPopover
                value={newPolicy}
                onChange={setNewPolicy}
                open={policyPopoverOpen}
                onOpenChange={setPolicyPopoverOpen}
              />
            </div>
            <div>
              <label className="text-sm font-medium">
                {t.workspace?.confidenceThreshold || 'Confidence Threshold'}: {(newThreshold * 100).toFixed(0)}%
              </label>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={newThreshold}
                onChange={(event) => setNewThreshold(parseFloat(event.target.value))}
                className="mt-2 w-full"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCreateDialog(false)} disabled={!!busyAction}>
              {t.common?.cancel || 'Cancel'}
            </Button>
            <Button onClick={handleCreateWorkspace} disabled={!newName.trim() || busyAction === 'create'}>
              {busyAction === 'create' && <Loader2 className="h-4 w-4 animate-spin" />}
              {t.workspace?.create || 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={showSettingsDialog} onOpenChange={(open) => !busyAction && setShowSettingsDialog(open)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t.workspace?.settings || 'Workspace Settings'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">{t.workspace?.name || 'Name'}</label>
              <input
                type="text"
                value={newName}
                onChange={(event) => setNewName(event.target.value)}
                className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary"
              />
            </div>
            <div>
              <label className="text-sm font-medium">{t.workspace?.answerPolicy || 'Answer Policy'}</label>
              <PolicyPopover
                value={newPolicy}
                onChange={setNewPolicy}
                open={settingsPolicyPopoverOpen}
                onOpenChange={setSettingsPolicyPopoverOpen}
              />
            </div>
            <div>
              <label className="text-sm font-medium">
                {t.workspace?.confidenceThreshold || 'Confidence Threshold'}: {(newThreshold * 100).toFixed(0)}%
              </label>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={newThreshold}
                onChange={(event) => setNewThreshold(parseFloat(event.target.value))}
                className="mt-2 w-full"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowSettingsDialog(false)} disabled={!!busyAction}>
              {t.common?.cancel || 'Cancel'}
            </Button>
            <Button onClick={handleUpdateWorkspace} disabled={!newName.trim() || busyAction === 'update'}>
              {busyAction === 'update' && <Loader2 className="h-4 w-4 animate-spin" />}
              {t.common?.save || 'Save'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={showMemberDialog} onOpenChange={(open) => !busyAction && setShowMemberDialog(open)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t.workspace?.addMember || 'Add Member'}</DialogTitle>
            <DialogDescription>{t.workspace?.addMemberDesc || 'Invite a team member to this workspace'}</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">{t.auth?.email || 'Email'}</label>
              <input
                type="email"
                value={memberEmail}
                onChange={(event) => setMemberEmail(event.target.value)}
                className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary"
                placeholder="member@example.com"
              />
            </div>
            <div>
              <label className="text-sm font-medium">{t.workspace?.role || 'Role'}</label>
              <RolePopover />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowMemberDialog(false)} disabled={!!busyAction}>
              {t.common?.cancel || 'Cancel'}
            </Button>
            <Button onClick={handleAddMember} disabled={!memberEmail.trim() || busyAction === 'add-member'}>
              {busyAction === 'add-member' && <Loader2 className="h-4 w-4 animate-spin" />}
              {t.workspace?.addMember || 'Add Member'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={!!workspaceToDelete} onOpenChange={(open) => !busyAction && !open && setWorkspaceToDelete(null)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t.workspace?.deleteWorkspace || 'Delete workspace?'}</DialogTitle>
            <DialogDescription>
              {t.workspace?.confirmDelete || 'Are you sure you want to delete this workspace?'}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setWorkspaceToDelete(null)} disabled={!!busyAction}>
              {t.common?.cancel || 'Cancel'}
            </Button>
            <Button variant="destructive" onClick={handleDeleteWorkspace} disabled={busyAction === 'delete'}>
              {busyAction === 'delete' && <Loader2 className="h-4 w-4 animate-spin" />}
              {t.common?.delete || 'Delete'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={!!memberToRemove} onOpenChange={(open) => !busyAction && !open && setMemberToRemove(null)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t.workspace?.removeMember || 'Remove member?'}</DialogTitle>
            <DialogDescription>
              {t.workspace?.confirmRemoveMember || 'Remove this member?'}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setMemberToRemove(null)} disabled={!!busyAction}>
              {t.common?.cancel || 'Cancel'}
            </Button>
            <Button variant="destructive" onClick={handleRemoveMember} disabled={busyAction === 'remove-member'}>
              {busyAction === 'remove-member' && <Loader2 className="h-4 w-4 animate-spin" />}
              {t.workspace?.removeMember || 'Remove member'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default Workspaces;
