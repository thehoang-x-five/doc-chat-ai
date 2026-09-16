import { useEffect, useMemo, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, ChevronsUpDown, Loader2, LogOut, Trash2, UserPlus } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { apiClient, type Workspace, type WorkspaceMember } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS } from '@/lib/queryClient';
import { cn } from '@/lib/utils';
import type { ToastMessage } from '@/types';

type PushToast = (toast: Omit<ToastMessage, 'id'>) => void;
type EditableRole = 'EDITOR' | 'VIEWER';

interface CreateWorkspaceDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreated: (workspace: Workspace) => void;
  pushToast: PushToast;
}

export function CreateWorkspaceDialog({
  open,
  onOpenChange,
  onCreated,
  pushToast,
}: CreateWorkspaceDialogProps) {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (open) setName('');
  }, [open]);

  const handleCreate = async () => {
    if (!name.trim()) return;
    setSaving(true);
    try {
      const workspace = await apiClient.createWorkspace({ name: name.trim() });
      await queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() });
      pushToast({ type: 'success', message: t.workspace.createSuccess });
      onCreated(workspace);
      onOpenChange(false);
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : t.workspace.createFailed,
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(next) => !saving && onOpenChange(next)}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t.workspace.createNew}</DialogTitle>
          <DialogDescription>{t.workspace.createPersonalDesc}</DialogDescription>
        </DialogHeader>
        <label className="space-y-1.5 text-sm font-medium">
          <span>{t.workspace.name}</span>
          <input
            autoFocus
            value={name}
            onChange={(event) => setName(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') void handleCreate();
            }}
            placeholder={t.workspace.namePlaceholder}
            className="h-10 w-full rounded-lg border border-border bg-background px-3 text-sm outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/10"
          />
        </label>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={saving}>
            {t.common.cancel}
          </Button>
          <Button onClick={() => void handleCreate()} disabled={!name.trim() || saving}>
            {saving && <Loader2 className="h-4 w-4 animate-spin" />}
            {t.workspace.createNew}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

interface ManageWorkspaceDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  workspace: Workspace | null;
  currentUserId?: string;
  onUpdated: (workspace: Workspace) => void;
  onRemoved: (workspaceId: string) => void;
  pushToast: PushToast;
}

export function ManageWorkspaceDialog({
  open,
  onOpenChange,
  workspace,
  currentUserId,
  onUpdated,
  onRemoved,
  pushToast,
}: ManageWorkspaceDialogProps) {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<EditableRole>('VIEWER');
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<'delete' | 'leave' | null>(null);
  const [memberToRemove, setMemberToRemove] = useState<WorkspaceMember | null>(null);
  const [inviteRoleOpen, setInviteRoleOpen] = useState(false);

  const membersQuery = useQuery({
    queryKey: QUERY_KEYS.workspaceMembers(workspace?.id || ''),
    queryFn: () => apiClient.getWorkspaceMembers(workspace?.id || ''),
    enabled: open && !!workspace?.id,
  });
  const members = useMemo(() => membersQuery.data || [], [membersQuery.data]);
  const isOwner = !!workspace && workspace.ownerId === currentUserId;

  useEffect(() => {
    setName(workspace?.name || '');
    setEmail('');
    setConfirmAction(null);
    setMemberToRemove(null);
  }, [open, workspace]);

  const refreshWorkspace = async () => {
    if (!workspace) return;
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() }),
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaceMembers(workspace.id) }),
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaceOverview(workspace.id) }),
    ]);
  };

  const notifyError = (error: unknown, fallback: string) => {
    pushToast({ type: 'error', message: error instanceof Error ? error.message : fallback });
  };

  const handleRename = async () => {
    if (!workspace || !isOwner || !name.trim() || name.trim() === workspace.name) return;
    setBusyAction('rename');
    try {
      const updated = await apiClient.updateWorkspace(workspace.id, { name: name.trim() });
      await refreshWorkspace();
      onUpdated(updated);
      pushToast({ type: 'success', message: t.workspace.updateSuccess });
    } catch (error) {
      notifyError(error, t.workspace.updateFailed);
    } finally {
      setBusyAction(null);
    }
  };

  const handleInvite = async () => {
    if (!workspace || !isOwner || !email.trim()) return;
    setBusyAction('invite');
    try {
      await apiClient.addWorkspaceMember(workspace.id, email.trim(), inviteRole);
      setEmail('');
      await refreshWorkspace();
      pushToast({ type: 'success', message: t.workspace.memberAdded });
    } catch (error) {
      notifyError(error, t.workspace.addMemberFailed);
    } finally {
      setBusyAction(null);
    }
  };

  const handleRoleChange = async (member: WorkspaceMember, role: EditableRole) => {
    if (!workspace || !isOwner) return;
    setBusyAction(member.userId);
    try {
      await apiClient.updateWorkspaceMemberRole(workspace.id, member.userId, role);
      await refreshWorkspace();
      pushToast({ type: 'success', message: t.workspace.memberRoleUpdated });
    } catch (error) {
      notifyError(error, t.workspace.updateMemberRoleFailed);
    } finally {
      setBusyAction(null);
    }
  };

  const handleRemoveMember = async () => {
    if (!workspace || !memberToRemove || !isOwner) return;
    setBusyAction('remove-member');
    try {
      await apiClient.removeWorkspaceMember(workspace.id, memberToRemove.userId);
      setMemberToRemove(null);
      await refreshWorkspace();
      pushToast({ type: 'success', message: t.workspace.memberRemoved });
    } catch (error) {
      notifyError(error, t.workspace.removeMemberFailed);
    } finally {
      setBusyAction(null);
    }
  };

  const handleDeleteOrLeave = async () => {
    if (!workspace || !confirmAction) return;
    setBusyAction(confirmAction);
    try {
      if (confirmAction === 'delete') {
        await apiClient.deleteWorkspace(workspace.id);
        pushToast({ type: 'success', message: t.workspace.deleteSuccess });
      } else {
        await apiClient.leaveWorkspace(workspace.id);
        pushToast({ type: 'success', message: t.workspace.leaveSuccess });
      }
      queryClient.removeQueries({ queryKey: QUERY_KEYS.workspaceMembers(workspace.id) });
      queryClient.removeQueries({ queryKey: QUERY_KEYS.workspaceOverview(workspace.id) });
      await queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() });
      setConfirmAction(null);
      onRemoved(workspace.id);
      onOpenChange(false);
    } catch (error) {
      notifyError(
        error,
        confirmAction === 'delete' ? t.workspace.deleteFailed : t.workspace.leaveFailed
      );
    } finally {
      setBusyAction(null);
    }
  };

  const roleOptions: Array<{ value: EditableRole; label: string }> = [
    { value: 'EDITOR', label: t.workspace.roleEditor },
    { value: 'VIEWER', label: t.workspace.roleViewerLabel },
  ];

  return (
    <>
      <Dialog open={open} onOpenChange={(next) => !busyAction && onOpenChange(next)}>
        <DialogContent className="flex max-h-[86vh] flex-col sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>{t.workspace.manageTitle}</DialogTitle>
            <DialogDescription>{t.workspace.manageDesc}</DialogDescription>
          </DialogHeader>

          {!workspace ? (
            <div className="rounded-lg border border-dashed border-border py-10 text-center text-sm text-muted-foreground">
              {t.workspace.selectWorkspace}
            </div>
          ) : (
            <div className="min-h-0 space-y-4 overflow-y-auto pr-1">
              <section className="rounded-lg border border-border bg-muted/20 p-3">
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-xs font-medium uppercase text-muted-foreground">{t.workspace.activeWorkspace}</p>
                    <p className="truncate text-sm font-semibold">{workspace.name}</p>
                  </div>
                  <span className="rounded-full border border-primary/20 bg-primary/10 px-2 py-1 text-xs font-medium text-primary">
                    {isOwner ? t.workspace.roleOwner : t.workspace.roleMemberShort}
                  </span>
                </div>
                {isOwner && (
                  <div className="mt-3 flex gap-2">
                    <input
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                      className="h-9 min-w-0 flex-1 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary/60"
                    />
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => void handleRename()}
                      disabled={!name.trim() || name.trim() === workspace.name || !!busyAction}
                    >
                      {busyAction === 'rename' && <Loader2 className="h-4 w-4 animate-spin" />}
                      {t.workspace.saveName}
                    </Button>
                  </div>
                )}
              </section>

              {isOwner && (
                <section className="rounded-lg border border-border p-3">
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="text-sm font-semibold">{t.workspace.addMember}</h3>
                    <span className="text-xs text-muted-foreground">{members.length} {t.workspace.memberUnit}</span>
                  </div>
                  <div className="grid gap-2 sm:grid-cols-[1fr_160px_auto]">
                    <input
                      type="email"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      placeholder="name@example.com"
                      className="h-9 min-w-0 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary/60"
                    />
                    <RolePopover
                      value={inviteRole}
                      options={roleOptions}
                      open={inviteRoleOpen}
                      onOpenChange={setInviteRoleOpen}
                      onChange={(role) => {
                        setInviteRole(role);
                        setInviteRoleOpen(false);
                      }}
                    />
                    <Button size="sm" onClick={() => void handleInvite()} disabled={!email.trim() || !!busyAction}>
                      {busyAction === 'invite' ? <Loader2 className="h-4 w-4 animate-spin" /> : <UserPlus className="h-4 w-4" />}
                      {t.workspace.addMember}
                    </Button>
                  </div>
                </section>
              )}

              <section className="rounded-lg border border-border">
                <div className="flex items-center justify-between border-b border-border px-3 py-2.5">
                  <h3 className="text-sm font-semibold">{t.workspace.members}</h3>
                  {membersQuery.isFetching && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
                </div>
                <div className="max-h-56 overflow-y-auto p-1.5">
                  {members.map((member) => {
                    const role = member.role.toUpperCase();
                    return (
                      <div key={member.userId} className="flex items-center gap-3 rounded-md px-2 py-2 hover:bg-muted/50">
                        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
                          {(member.name || member.email).slice(0, 2).toUpperCase()}
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium">{member.name || member.email}</p>
                          <p className="truncate text-xs text-muted-foreground">{member.email}</p>
                        </div>
                        {isOwner && role !== 'OWNER' ? (
                          <div className="flex items-center gap-1">
                            <RolePopover
                              value={role as EditableRole}
                              options={roleOptions}
                              onChange={(nextRole) => void handleRoleChange(member, nextRole)}
                              disabled={!!busyAction}
                            />
                            <Button
                              size="icon"
                              variant="ghost"
                              className="h-8 w-8 text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                              onClick={() => setMemberToRemove(member)}
                              title={t.workspace.removeMemberAction}
                            >
                              {busyAction === member.userId ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
                            </Button>
                          </div>
                        ) : (
                          <span className="rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">
                            {role === 'OWNER' ? t.workspace.roleOwner : role}
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>

              <section className="flex items-center justify-between gap-4 rounded-lg border border-destructive/20 bg-destructive/5 p-3">
                <p className="text-xs leading-5 text-muted-foreground">
                  {isOwner ? t.workspace.deleteWarning : t.workspace.confirmLeave}
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  className="shrink-0 border-destructive/30 text-destructive hover:bg-destructive/10"
                  onClick={() => setConfirmAction(isOwner ? 'delete' : 'leave')}
                >
                  {isOwner ? <Trash2 className="h-4 w-4" /> : <LogOut className="h-4 w-4" />}
                  {isOwner ? t.workspace.deleteWorkspace : t.workspace.leave}
                </Button>
              </section>
            </div>
          )}
        </DialogContent>
      </Dialog>

      <ConfirmDialog
        open={!!confirmAction}
        title={confirmAction === 'delete' ? t.workspace.deleteWorkspace : t.workspace.leaveWorkspace}
        description={confirmAction === 'delete' ? t.workspace.deleteWarning : t.workspace.confirmLeave}
        actionLabel={confirmAction === 'delete' ? t.common.delete : t.workspace.leave}
        busy={busyAction === confirmAction}
        destructive
        onCancel={() => setConfirmAction(null)}
        onConfirm={() => void handleDeleteOrLeave()}
      />
      <ConfirmDialog
        open={!!memberToRemove}
        title={t.workspace.removeMember}
        description={memberToRemove?.email || ''}
        actionLabel={t.workspace.removeMemberAction}
        busy={busyAction === 'remove-member'}
        destructive
        onCancel={() => setMemberToRemove(null)}
        onConfirm={() => void handleRemoveMember()}
      />
    </>
  );
}

function RolePopover({
  value,
  options,
  onChange,
  open,
  onOpenChange,
  disabled,
}: {
  value: EditableRole;
  options: Array<{ value: EditableRole; label: string }>;
  onChange: (role: EditableRole) => void;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  disabled?: boolean;
}) {
  return (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger asChild>
        <Button type="button" size="sm" variant="outline" disabled={disabled} className="h-9 justify-between px-3 font-normal">
          {options.find((option) => option.value === value)?.label}
          <ChevronsUpDown className="h-3.5 w-3.5 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-44 p-1" align="end">
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            className="flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-muted"
            onClick={() => onChange(option.value)}
          >
            <Check className={cn('h-4 w-4 text-primary', option.value === value ? 'opacity-100' : 'opacity-0')} />
            {option.label}
          </button>
        ))}
      </PopoverContent>
    </Popover>
  );
}

function ConfirmDialog({
  open,
  title,
  description,
  actionLabel,
  busy,
  destructive,
  onCancel,
  onConfirm,
}: {
  open: boolean;
  title: string;
  description: string;
  actionLabel: string;
  busy: boolean;
  destructive?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  const { t } = useI18n();
  return (
    <Dialog open={open} onOpenChange={(next) => !next && !busy && onCancel()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onCancel} disabled={busy}>{t.common.cancel}</Button>
          <Button variant={destructive ? 'destructive' : 'default'} onClick={onConfirm} disabled={busy}>
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            {actionLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
