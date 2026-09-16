import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useOutletContext } from 'react-router-dom';
import {
  BookOpen,
  Camera,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ChevronsUpDown,
  Clock3,
  Database,
  Ellipsis,
  Filter,
  FolderKanban,
  KeyRound,
  Loader2,
  LogOut,
  MessageSquareText,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Shield,
  ShieldCheck,
  Sparkles,
  Trash2,
  UserRound,
  UsersRound,
  XCircle,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import type { AppOutletContext } from '@/App';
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
import { apiClient, type AdminUser, type AdminWorkspace } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS } from '@/lib/queryClient';
import { cn } from '@/lib/utils';

type RoleFilter = 'all' | 'ADMIN' | 'USER';
type ConfirmAction =
  | { type: 'role-change'; user: AdminUser; role: 'ADMIN' | 'USER' }
  | { type: 'toggle-active'; user: AdminUser }
  | { type: 'revoke'; user: AdminUser }
  | { type: 'delete-workspace'; user: AdminUser; workspace: AdminWorkspace }
  | { type: 'remove-membership'; user: AdminUser; workspace: AdminWorkspace }
  | { type: 'transfer-owner'; user: AdminUser; workspace: AdminWorkspace }
  | null;

const PAGE_SIZE = 24;
const MAX_AVATAR_BYTES = 5 * 1024 * 1024;
const ALLOWED_AVATAR_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const USERS_VIEW_STATE_KEY = 'adminUsersViewState';
const emptyCreateForm = {
  email: '',
  fullName: '',
  password: '',
  role: 'USER' as 'ADMIN' | 'USER',
  isActive: true,
};

export default function Users() {
  const { t, language } = useI18n();
  const labels = t.adminUsers;
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { user: currentUser, reloadUser } = useAuth();
  const queryClient = useQueryClient();

  const initialViewState = useMemo(readUsersViewState, []);
  const [query, setQuery] = useState(initialViewState.query);
  const [roleFilter, setRoleFilter] = useState<RoleFilter>(initialViewState.roleFilter);
  const [includeInactive, setIncludeInactive] = useState(initialViewState.includeInactive);
  const [offset, setOffset] = useState(initialViewState.offset);
  const [selectedUserId, setSelectedUserId] = useState<string | null>(initialViewState.selectedUserId);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState(emptyCreateForm);
  const [createAvatarFile, setCreateAvatarFile] = useState<File | null>(null);
  const [editUser, setEditUser] = useState<AdminUser | null>(null);
  const [editName, setEditName] = useState('');
  const [editAvatarFile, setEditAvatarFile] = useState<File | null>(null);
  const [removeEditAvatar, setRemoveEditAvatar] = useState(false);
  const [passwordUser, setPasswordUser] = useState<AdminUser | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [workspaceUser, setWorkspaceUser] = useState<AdminUser | null>(null);
  const [workspaceName, setWorkspaceName] = useState('');
  const [workspaceToRename, setWorkspaceToRename] = useState<AdminWorkspace | null>(null);
  const [confirmAction, setConfirmAction] = useState<ConfirmAction>(null);
  const [roleFilterOpen, setRoleFilterOpen] = useState(false);
  const resetOffsetAfterMount = useRef(false);
  const debouncedQuery = useDebouncedValue(query.trim(), 250);

  const usersQuery = useQuery({
    queryKey: QUERY_KEYS.adminUsers(debouncedQuery, roleFilter, includeInactive, offset),
    queryFn: () => apiClient.getAdminUsers({
      q: debouncedQuery || undefined,
      role: roleFilter === 'all' ? undefined : roleFilter,
      includeInactive,
      limit: PAGE_SIZE,
      offset,
    }),
  });
  const users = useMemo(() => usersQuery.data?.users || [], [usersQuery.data?.users]);
  const selectedUser = users.find((item) => item.id === selectedUserId) || null;

  useEffect(() => {
    if (!usersQuery.isSuccess) return;
    if (users.length === 0) {
      setSelectedUserId(null);
    } else if (!selectedUser) {
      setSelectedUserId(users[0].id);
    }
  }, [selectedUser, users, usersQuery.isSuccess]);

  useEffect(() => {
    if (!resetOffsetAfterMount.current) {
      resetOffsetAfterMount.current = true;
      return;
    }
    setOffset(0);
  }, [debouncedQuery, includeInactive, roleFilter]);

  useEffect(() => {
    sessionStorage.setItem(USERS_VIEW_STATE_KEY, JSON.stringify({
      query,
      roleFilter,
      includeInactive,
      offset,
      selectedUserId,
    }));
  }, [includeInactive, offset, query, roleFilter, selectedUserId]);

  const workspacesQuery = useQuery({
    queryKey: QUERY_KEYS.adminUserWorkspaces(selectedUserId || ''),
    queryFn: () => apiClient.getAdminUserWorkspaces(selectedUserId || ''),
    enabled: !!selectedUserId,
  });
  const userWorkspaces = workspacesQuery.data || [];

  const notifyError = (error: unknown) => {
    pushToast({
      type: 'error',
      message: error instanceof Error ? error.message : labels.actionFailed,
    });
  };

  const invalidateUsers = async () => {
    await queryClient.invalidateQueries({ queryKey: ['admin', 'users'] });
  };

  const invalidateUserWorkspaces = async (userId: string) => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.adminUserWorkspaces(userId) }),
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] }),
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.workspaces() }),
    ]);
  };

  const acceptAvatar = (file: File, onAccept: (avatar: File) => void) => {
    if (!ALLOWED_AVATAR_TYPES.has(file.type)) {
      pushToast({ type: 'error', message: labels.avatarInvalidType });
      return;
    }
    if (file.size > MAX_AVATAR_BYTES) {
      pushToast({ type: 'error', message: labels.avatarTooLarge });
      return;
    }
    onAccept(file);
  };

  const handleCreateUser = async () => {
    if (!createForm.email.trim() || createForm.password.length < 8) return;
    setBusyKey('create-user');
    try {
      let created = await apiClient.createAdminUser({
        email: createForm.email.trim(),
        fullName: createForm.fullName.trim() || undefined,
        password: createForm.password,
        role: createForm.role,
        isActive: createForm.isActive,
      });
      let avatarFailed = false;
      if (createAvatarFile) {
        try {
          created = await apiClient.uploadAdminUserAvatar(created.id, createAvatarFile);
        } catch {
          avatarFailed = true;
        }
      }
      setCreateForm(emptyCreateForm);
      setCreateAvatarFile(null);
      setCreateOpen(false);
      await invalidateUsers();
      setSelectedUserId(created.id);
      pushToast({
        type: avatarFailed ? 'error' : 'success',
        message: avatarFailed ? labels.createdAvatarFailed : labels.created,
      });
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const handleEditUser = async () => {
    if (!editUser) return;
    setBusyKey(`edit-${editUser.id}`);
    try {
      await apiClient.updateAdminUser(editUser.id, { fullName: editName.trim() || undefined });
      if (editAvatarFile) {
        await apiClient.uploadAdminUserAvatar(editUser.id, editAvatarFile);
      } else if (removeEditAvatar && editUser.avatarUrl) {
        await apiClient.deleteAdminUserAvatar(editUser.id);
      }
      await invalidateUsers();
      if (editUser.id === currentUser?.id) await reloadUser();
      setEditUser(null);
      setEditAvatarFile(null);
      setRemoveEditAvatar(false);
      pushToast({ type: 'success', message: labels.updated });
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const handleResetPassword = async () => {
    if (!passwordUser || newPassword.length < 8) return;
    setBusyKey(`password-${passwordUser.id}`);
    try {
      await apiClient.resetAdminUserPassword(passwordUser.id, newPassword);
      setPasswordUser(null);
      setNewPassword('');
      pushToast({ type: 'success', message: labels.passwordUpdated });
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const handleCreateWorkspace = async () => {
    if (!workspaceUser || !workspaceName.trim()) return;
    setBusyKey(`create-workspace-${workspaceUser.id}`);
    try {
      await apiClient.createAdminUserWorkspace(workspaceUser.id, workspaceName.trim());
      await invalidateUserWorkspaces(workspaceUser.id);
      setWorkspaceUser(null);
      setWorkspaceName('');
      pushToast({ type: 'success', message: labels.workspaceCreated });
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const handleRenameWorkspace = async () => {
    if (!selectedUser || !workspaceToRename || !workspaceName.trim()) return;
    setBusyKey(`rename-${workspaceToRename.id}`);
    try {
      await apiClient.updateAdminWorkspace(workspaceToRename.id, workspaceName.trim());
      await invalidateUserWorkspaces(selectedUser.id);
      setWorkspaceToRename(null);
      setWorkspaceName('');
      pushToast({ type: 'success', message: labels.workspaceUpdated });
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const handleMembershipRole = async (workspace: AdminWorkspace, role: 'EDITOR' | 'VIEWER') => {
    if (!selectedUser) return;
    setBusyKey(`membership-${workspace.id}`);
    try {
      await apiClient.updateAdminWorkspaceMembership(selectedUser.id, workspace.id, role);
      await invalidateUserWorkspaces(selectedUser.id);
      pushToast({ type: 'success', message: labels.membershipUpdated });
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const runConfirmAction = async () => {
    if (!confirmAction) return;
    const action = confirmAction;
    setBusyKey(`confirm-${action.type}`);
    try {
      if (action.type === 'role-change') {
        await apiClient.updateAdminUserRole(action.user.id, action.role);
        await invalidateUsers();
        if (action.user.id === currentUser?.id) await reloadUser();
        pushToast({ type: 'success', message: labels.updated });
      } else if (action.type === 'toggle-active') {
        await apiClient.updateAdminUser(action.user.id, { isActive: !action.user.isActive });
        await invalidateUsers();
        if (action.user.id === currentUser?.id) await reloadUser();
        pushToast({ type: 'success', message: labels.updated });
      } else if (action.type === 'revoke') {
        await apiClient.revokeAdminUserSessions(action.user.id);
        pushToast({ type: 'success', message: labels.sessionsRevoked });
      } else if (action.type === 'delete-workspace') {
        await apiClient.deleteAdminWorkspace(action.workspace.id);
        await invalidateUserWorkspaces(action.user.id);
        pushToast({ type: 'success', message: labels.workspaceDeleted });
      } else if (action.type === 'remove-membership') {
        await apiClient.removeAdminWorkspaceMembership(action.user.id, action.workspace.id);
        await invalidateUserWorkspaces(action.user.id);
        pushToast({ type: 'success', message: labels.membershipRemoved });
      } else if (action.type === 'transfer-owner') {
        await apiClient.transferAdminWorkspaceOwner(action.workspace.id, action.user.id);
        await invalidateUserWorkspaces(action.user.id);
        pushToast({ type: 'success', message: labels.ownerTransferred });
      }
      setConfirmAction(null);
    } catch (error) {
      notifyError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const total = usersQuery.data?.total || 0;
  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="flex min-h-[calc(100vh-88px)] flex-col gap-2 xl:h-[calc(100vh-88px)] xl:min-h-[620px] xl:overflow-hidden">
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="truncate text-xl font-bold">{labels.title}</h1>
          <p className="text-xs text-muted-foreground">{labels.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          <Button size="icon" variant="outline" className="h-9 w-9" onClick={() => void usersQuery.refetch()} disabled={usersQuery.isFetching} title={labels.refresh}>
            <RefreshCw className={cn('h-4 w-4', usersQuery.isFetching && 'animate-spin')} />
          </Button>
          <Button size="sm" className="h-9" onClick={() => { setCreateAvatarFile(null); setCreateOpen(true); }}>
            <Plus className="h-4 w-4" />
            {labels.addUser}
          </Button>
        </div>
      </header>

      <div className="grid gap-2 xl:min-h-0 xl:flex-1 xl:grid-cols-[340px_minmax(0,1fr)]">
        <section className="flex min-h-[430px] flex-col overflow-hidden rounded-lg border border-border bg-card xl:min-h-0">
          <div className="border-b border-border p-3">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-sm font-semibold">{labels.users}</h2>
              <span className="text-xs tabular-nums text-muted-foreground">{users.length}/{total}</span>
            </div>
            <div className="flex gap-2">
              <div className="relative min-w-0 flex-1">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <input
                  type="search"
                  name="admin-user-search"
                  autoComplete="off"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder={labels.search}
                  className="h-9 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm outline-none transition focus:border-primary/40 focus:ring-2 focus:ring-primary/10"
                />
              </div>
              <Popover open={roleFilterOpen} onOpenChange={setRoleFilterOpen}>
                <PopoverTrigger asChild>
                  <Button
                    variant={roleFilter !== 'all' || !includeInactive ? 'secondary' : 'outline'}
                    size="icon"
                    className="relative h-9 w-9 shrink-0"
                    title={labels.allRoles}
                  >
                    <Filter className="h-4 w-4" />
                    {(roleFilter !== 'all' || !includeInactive) && <span className="absolute right-1 top-1 h-1.5 w-1.5 rounded-full bg-primary" />}
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-64 p-2" align="end">
                  <p className="px-2 pb-1.5 text-xs font-medium text-muted-foreground">{labels.role}</p>
                  {(['all', 'ADMIN', 'USER'] as RoleFilter[]).map((role) => (
                    <button
                      key={role}
                      type="button"
                      onClick={() => { setRoleFilter(role); setRoleFilterOpen(false); }}
                      className="flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-muted"
                    >
                      <Check className={cn('h-4 w-4 text-primary', role === roleFilter ? 'opacity-100' : 'opacity-0')} />
                      {role === 'all' ? labels.allRoles : role === 'ADMIN' ? labels.adminRole : labels.userRole}
                    </button>
                  ))}
                  <div className="my-1 border-t border-border" />
                  <label className="flex cursor-pointer items-center justify-between gap-3 rounded-md px-2 py-2 text-sm hover:bg-muted">
                    <span>{labels.includeInactive}</span>
                    <input type="checkbox" checked={includeInactive} onChange={(event) => setIncludeInactive(event.target.checked)} className="h-4 w-4 accent-primary" />
                  </label>
                </PopoverContent>
              </Popover>
            </div>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto">
            {usersQuery.isLoading ? (
              <LoadingState />
            ) : usersQuery.isError ? (
              <EmptyState icon={XCircle} text={labels.loadFailed} />
            ) : users.length === 0 ? (
              <EmptyState icon={UsersRound} text={labels.noUsers} />
            ) : users.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelectedUserId(item.id)}
                className={cn(
                  'relative flex w-full items-center gap-3 border-b border-border/70 px-3 py-3 text-left transition last:border-b-0',
                  selectedUserId === item.id ? 'bg-primary/10' : 'hover:bg-muted/45'
                )}
              >
                {selectedUserId === item.id && <span className="absolute inset-y-2 left-0 w-0.5 rounded-r bg-primary" />}
                <Avatar user={item} />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-semibold">{item.name || item.email}</span>
                  <span className="block truncate text-xs text-muted-foreground">{item.email}</span>
                  <span className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
                    <span className={cn('h-1.5 w-1.5 rounded-full', item.isActive !== false ? 'bg-emerald-500' : 'bg-destructive')} />
                    {item.role === 'admin' ? labels.adminRole : labels.userRole}
                    <span>·</span>
                    <FolderKanban className="h-3.5 w-3.5" />
                    {item.workspaceCount}
                  </span>
                </span>
                <ChevronRight className={cn('h-4 w-4 shrink-0 text-muted-foreground/50 transition', selectedUserId === item.id && 'translate-x-0.5 text-primary')} />
              </button>
            ))}
          </div>

          <div className="flex items-center justify-between border-t border-border px-3 py-2 text-xs text-muted-foreground">
            <span>{labels.page} {page}/{totalPages}</span>
            <div className="flex gap-1">
              <Button size="icon" variant="ghost" className="h-8 w-8" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))} title={labels.previous}>
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <Button size="icon" variant="ghost" className="h-8 w-8" disabled={offset + PAGE_SIZE >= total} onClick={() => setOffset(offset + PAGE_SIZE)} title={labels.next}>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </section>

        <section className="min-h-[540px] overflow-hidden rounded-lg border border-border bg-card xl:min-h-0">
          {!selectedUser ? (
            <EmptyState icon={UserRound} text={labels.selectUser} />
          ) : (
            <div className="flex h-full min-h-0 flex-col">
              <div className="shrink-0 border-b border-border">
                <div className="flex flex-wrap items-start gap-3 p-4">
                  <Avatar user={selectedUser} large />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="truncate text-lg font-bold">{selectedUser.name || selectedUser.email}</h2>
                      <StatusBadge active={selectedUser.isActive !== false} labels={labels} />
                    </div>
                    <p className="truncate text-sm text-muted-foreground">{selectedUser.email}</p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Button size="icon" variant="outline" className="h-9 w-9" onClick={() => { setEditUser(selectedUser); setEditName(selectedUser.name || ''); setEditAvatarFile(null); setRemoveEditAvatar(false); }} title={labels.editProfile}>
                      <Pencil className="h-4 w-4" />
                    </Button>
                    <Button size="icon" variant="outline" className="h-9 w-9" onClick={() => { setPasswordUser(selectedUser); setNewPassword(''); }} title={labels.resetPassword}>
                      <KeyRound className="h-4 w-4" />
                    </Button>
                    <UserActionMenu
                      user={selectedUser}
                      labels={labels}
                      onToggle={() => setConfirmAction({ type: 'toggle-active', user: selectedUser })}
                      onRevoke={() => setConfirmAction({ type: 'revoke', user: selectedUser })}
                    />
                  </div>
                </div>
                <div className="grid border-t border-border bg-muted/20 sm:grid-cols-2 xl:grid-cols-4">
                  <ProfileField icon={ShieldCheck} label={labels.role}>
                    <RolePicker
                      value={selectedUser.role === 'admin' ? 'ADMIN' : 'USER'}
                      labels={labels}
                      disabled={!!busyKey}
                      onChange={(role) => setConfirmAction({ type: 'role-change', user: selectedUser, role })}
                      compact
                    />
                  </ProfileField>
                  <ProfileField icon={Clock3} label={labels.lastLogin} value={formatDateTime(selectedUser.lastLogin, language, labels.never)} />
                  <ProfileField icon={UserRound} label={labels.createdAt} value={formatDateTime(selectedUser.createdAt, language, labels.never)} />
                  <ProfileField icon={MessageSquareText} label={labels.conversations} value={String(selectedUser.conversationCount)} />
                </div>
              </div>

              <div className="flex min-h-0 flex-1 flex-col">
                <div className="flex shrink-0 items-center justify-between gap-3 border-b border-border px-4 py-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-semibold">{labels.workspaces}</h3>
                      <span className="rounded-md bg-primary/10 px-1.5 py-0.5 text-xs font-semibold tabular-nums text-primary">{userWorkspaces.length}</span>
                    </div>
                    <p className="truncate text-xs text-muted-foreground">{selectedUser.email}</p>
                  </div>
                  <Button size="sm" className="h-9 shrink-0" onClick={() => { setWorkspaceUser(selectedUser); setWorkspaceName(''); }} disabled={selectedUser.isActive === false}>
                    <Plus className="h-4 w-4" />{labels.createWorkspace}
                  </Button>
                </div>

                <div className="min-h-0 flex-1 overflow-auto">
                  {workspacesQuery.isLoading ? (
                    <LoadingState />
                  ) : workspacesQuery.isError ? (
                    <EmptyState icon={XCircle} text={labels.workspaceLoadFailed} />
                  ) : userWorkspaces.length === 0 ? (
                    <EmptyState icon={BookOpen} text={labels.noWorkspaces} />
                  ) : (
                    <div className="min-w-[820px]">
                      <div className="grid grid-cols-[minmax(220px,1.6fr)_130px_repeat(4,minmax(72px,.5fr))_82px_40px] items-center gap-2 border-b border-border bg-muted/35 px-4 py-2 text-xs font-medium text-muted-foreground">
                        <span>{labels.workspaceName}</span>
                        <span>{labels.role}</span>
                        <span>{labels.documents}</span>
                        <span>{labels.conversations}</span>
                        <span>{labels.memories}</span>
                        <span>{labels.artifacts}</span>
                        <span>{labels.members}</span>
                        <span />
                      </div>
                      {userWorkspaces.map((workspace) => (
                        <WorkspaceRow
                          key={workspace.id}
                          workspace={workspace}
                          user={selectedUser}
                          labels={labels}
                          busy={busyKey === `membership-${workspace.id}`}
                          onRename={() => { setWorkspaceToRename(workspace); setWorkspaceName(workspace.name); }}
                          onRoleChange={(role) => void handleMembershipRole(workspace, role)}
                          onTransfer={() => setConfirmAction({ type: 'transfer-owner', user: selectedUser, workspace })}
                          onRemove={() => setConfirmAction({ type: 'remove-membership', user: selectedUser, workspace })}
                          onDelete={() => setConfirmAction({ type: 'delete-workspace', user: selectedUser, workspace })}
                        />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </section>
      </div>

      <UserFormDialog
        open={createOpen}
        title={labels.addUser}
        description={labels.subtitle}
        confirmLabel={labels.create}
        busy={busyKey === 'create-user'}
        onOpenChange={(open) => { setCreateOpen(open); if (!open) setCreateAvatarFile(null); }}
        onConfirm={() => void handleCreateUser()}
      >
        <div className="grid gap-3">
          <AvatarPicker
            name={createForm.fullName || createForm.email}
            file={createAvatarFile}
            labels={labels}
            onFile={(file) => acceptAvatar(file, setCreateAvatarFile)}
            onRemove={() => setCreateAvatarFile(null)}
          />
          <FormInput label={labels.email} value={createForm.email} type="email" name="admin-create-email" autoComplete="email" onChange={(value) => setCreateForm((form) => ({ ...form, email: value }))} />
          <FormInput label={labels.fullName} value={createForm.fullName} name="admin-create-full-name" autoComplete="name" onChange={(value) => setCreateForm((form) => ({ ...form, fullName: value }))} />
          <FormInput label={labels.temporaryPassword} value={createForm.password} type="password" name="admin-create-password" autoComplete="new-password" onChange={(value) => setCreateForm((form) => ({ ...form, password: value }))} />
          <SegmentedRole value={createForm.role} labels={labels} onChange={(role) => setCreateForm((form) => ({ ...form, role }))} />
        </div>
      </UserFormDialog>

      <UserFormDialog open={!!editUser} title={labels.editProfile} description={editUser?.email || ''} confirmLabel={labels.save} busy={busyKey === `edit-${editUser?.id}`} onOpenChange={(open) => { if (!open) { setEditUser(null); setEditAvatarFile(null); setRemoveEditAvatar(false); } }} onConfirm={() => void handleEditUser()}>
        <div className="grid gap-3">
          <AvatarPicker
            name={editName || editUser?.email || ''}
            currentUrl={removeEditAvatar ? undefined : editUser?.avatarUrl}
            file={editAvatarFile}
            labels={labels}
            onFile={(file) => acceptAvatar(file, (avatar) => { setEditAvatarFile(avatar); setRemoveEditAvatar(false); })}
            onRemove={() => { setEditAvatarFile(null); setRemoveEditAvatar(true); }}
          />
          <FormInput label={labels.fullName} value={editName} name="admin-edit-full-name" autoComplete="name" onChange={setEditName} />
        </div>
      </UserFormDialog>

      <UserFormDialog open={!!passwordUser} title={labels.resetPassword} description={labels.passwordHint} confirmLabel={labels.resetPassword} busy={busyKey === `password-${passwordUser?.id}`} onOpenChange={(open) => !open && setPasswordUser(null)} onConfirm={() => void handleResetPassword()}>
        <div>
          <input type="email" name="username" autoComplete="username" value={passwordUser?.email || ''} readOnly tabIndex={-1} className="sr-only" />
          <FormInput label={labels.newPassword} value={newPassword} type="password" name="admin-reset-password" autoComplete="new-password" onChange={setNewPassword} />
        </div>
      </UserFormDialog>

      <UserFormDialog open={!!workspaceUser} title={labels.createWorkspace} description={workspaceUser?.email || ''} confirmLabel={labels.createWorkspace} busy={busyKey === `create-workspace-${workspaceUser?.id}`} onOpenChange={(open) => !open && setWorkspaceUser(null)} onConfirm={() => void handleCreateWorkspace()}>
        <FormInput label={labels.workspaceName} value={workspaceName} name="admin-create-workspace-name" autoComplete="off" onChange={setWorkspaceName} />
      </UserFormDialog>

      <UserFormDialog open={!!workspaceToRename} title={labels.renameWorkspace} description={workspaceToRename?.ownerEmail || ''} confirmLabel={labels.save} busy={busyKey === `rename-${workspaceToRename?.id}`} onOpenChange={(open) => !open && setWorkspaceToRename(null)} onConfirm={() => void handleRenameWorkspace()}>
        <FormInput label={labels.workspaceName} value={workspaceName} name="admin-rename-workspace-name" autoComplete="off" onChange={setWorkspaceName} />
      </UserFormDialog>

      <ConfirmDialog
        open={!!confirmAction}
        title={getConfirmTitle(confirmAction, labels)}
        description={getConfirmDescription(confirmAction, labels)}
        busy={busyKey === `confirm-${confirmAction?.type}`}
        destructive={confirmAction?.type !== 'role-change'}
        onCancel={() => setConfirmAction(null)}
        onConfirm={() => void runConfirmAction()}
      />
    </div>
  );
}

type AdminLabels = ReturnType<typeof useI18n>['t']['adminUsers'];

function WorkspaceRow({
  workspace,
  user,
  labels,
  busy,
  onRename,
  onRoleChange,
  onTransfer,
  onRemove,
  onDelete,
}: {
  workspace: AdminWorkspace;
  user: AdminUser;
  labels: AdminLabels;
  busy: boolean;
  onRename: () => void;
  onRoleChange: (role: 'EDITOR' | 'VIEWER') => void;
  onTransfer: () => void;
  onRemove: () => void;
  onDelete: () => void;
}) {
  const isOwner = workspace.ownerId === user.id;
  return (
    <div className="grid grid-cols-[minmax(220px,1.6fr)_130px_repeat(4,minmax(72px,.5fr))_82px_40px] items-center gap-2 border-b border-border/70 px-4 py-3 transition last:border-b-0 hover:bg-muted/25">
      <div className="flex min-w-0 items-center gap-2.5">
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-primary/10 text-primary">
          <FolderKanban className="h-4 w-4" />
        </span>
        <div className="min-w-0">
          <h4 className="truncate text-sm font-semibold">{workspace.name}</h4>
          <p className="truncate text-xs text-muted-foreground">
            {workspace.readyDocumentCount} {labels.ready}
            {workspace.processingDocumentCount > 0 ? ` · ${workspace.processingDocumentCount} ${labels.processing}` : ''}
          </p>
        </div>
      </div>

      {isOwner ? (
        <span className="w-fit rounded-md border border-primary/20 bg-primary/10 px-2 py-1 text-xs font-medium text-primary">{labels.owned}</span>
      ) : busy ? (
        <Loader2 className="h-4 w-4 animate-spin text-primary" />
      ) : (
        <MembershipRolePicker value={workspace.memberRole} labels={labels} onChange={onRoleChange} />
      )}

      <TableMetric icon={BookOpen} value={workspace.documentCount} />
      <TableMetric icon={MessageSquareText} value={workspace.conversationCount} />
      <TableMetric icon={Database} value={workspace.memoryCount} />
      <TableMetric icon={Sparkles} value={workspace.artifactCount} />
      <span className="text-sm tabular-nums text-foreground">{workspace.memberCount}</span>
      <WorkspaceActionMenu
        isOwner={isOwner}
        labels={labels}
        onRename={onRename}
        onTransfer={onTransfer}
        onRemove={onRemove}
        onDelete={onDelete}
      />
    </div>
  );
}

function MembershipRolePicker({ value, labels, onChange }: { value: AdminWorkspace['memberRole']; labels: AdminLabels; onChange: (role: 'EDITOR' | 'VIEWER') => void }) {
  const [open, setOpen] = useState(false);
  const role = value === 'EDITOR' ? 'EDITOR' : 'VIEWER';
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button size="sm" variant="ghost" className="h-8 w-[118px] justify-between px-2 text-xs font-normal">
          {role === 'EDITOR' ? labels.editor : labels.viewer}
          <ChevronsUpDown className="h-3.5 w-3.5 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[var(--radix-popover-trigger-width)] p-1" align="start">
        {(['EDITOR', 'VIEWER'] as const).map((option) => (
          <button key={option} type="button" onClick={() => { setOpen(false); onChange(option); }} className="flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-muted">
            <Check className={cn('h-4 w-4 text-primary', option === role ? 'opacity-100' : 'opacity-0')} />
            {option === 'EDITOR' ? labels.editor : labels.viewer}
          </button>
        ))}
      </PopoverContent>
    </Popover>
  );
}

function WorkspaceActionMenu({ isOwner, labels, onRename, onTransfer, onRemove, onDelete }: { isOwner: boolean; labels: AdminLabels; onRename: () => void; onTransfer: () => void; onRemove: () => void; onDelete: () => void }) {
  const [open, setOpen] = useState(false);
  const action = (callback: () => void) => { setOpen(false); callback(); };
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild><Button size="icon" variant="ghost" className="h-8 w-8"><Ellipsis className="h-4 w-4" /></Button></PopoverTrigger>
      <PopoverContent className="w-52 p-1" align="end">
        <MenuButton icon={Pencil} label={labels.renameWorkspace} onClick={() => action(onRename)} />
        {!isOwner && <MenuButton icon={ShieldCheck} label={labels.transferOwner} onClick={() => action(onTransfer)} />}
        {!isOwner && <MenuButton icon={LogOut} label={labels.removeAccess} onClick={() => action(onRemove)} destructive />}
        <MenuButton icon={Trash2} label={labels.deleteWorkspace} onClick={() => action(onDelete)} destructive />
      </PopoverContent>
    </Popover>
  );
}

function UserActionMenu({ user, labels, onToggle, onRevoke }: { user: AdminUser; labels: AdminLabels; onToggle: () => void; onRevoke: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild><Button size="icon" variant="outline" className="h-9 w-9"><Ellipsis className="h-4 w-4" /></Button></PopoverTrigger>
      <PopoverContent className="w-52 p-1" align="end">
        <MenuButton icon={user.isActive ? Shield : ShieldCheck} label={user.isActive ? labels.disable : labels.enable} onClick={() => { setOpen(false); onToggle(); }} destructive={user.isActive} />
        <MenuButton icon={LogOut} label={labels.revoke} onClick={() => { setOpen(false); onRevoke(); }} />
      </PopoverContent>
    </Popover>
  );
}

function MenuButton({ icon: Icon, label, onClick, destructive }: { icon: LucideIcon; label: string; onClick: () => void; destructive?: boolean }) {
  return <button type="button" onClick={onClick} className={cn('flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-muted', destructive && 'text-destructive hover:bg-destructive/10')}><Icon className="h-4 w-4" />{label}</button>;
}

function RolePicker({ value, labels, disabled, onChange, compact = false }: { value: 'ADMIN' | 'USER'; labels: AdminLabels; disabled: boolean; onChange: (role: 'ADMIN' | 'USER') => void; compact?: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild><Button size="sm" variant={compact ? 'ghost' : 'outline'} disabled={disabled} className={cn('h-8 font-normal', compact && '-ml-2 px-2')}><ShieldCheck className="h-4 w-4" />{value === 'ADMIN' ? labels.adminRole : labels.userRole}<ChevronsUpDown className="h-3.5 w-3.5 opacity-50" /></Button></PopoverTrigger>
      <PopoverContent className="w-48 p-1" align="end">
        {(['USER', 'ADMIN'] as const).map((role) => <button key={role} type="button" onClick={() => { setOpen(false); onChange(role); }} className="flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-muted"><Check className={cn('h-4 w-4 text-primary', role === value ? 'opacity-100' : 'opacity-0')} />{role === 'ADMIN' ? labels.adminRole : labels.userRole}</button>)}
      </PopoverContent>
    </Popover>
  );
}

function SegmentedRole({ value, labels, onChange }: { value: 'ADMIN' | 'USER'; labels: AdminLabels; onChange: (role: 'ADMIN' | 'USER') => void }) {
  return <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">{(['USER', 'ADMIN'] as const).map((role) => <button key={role} type="button" onClick={() => onChange(role)} className={cn('h-8 rounded-md text-sm transition', value === role ? 'bg-background font-medium text-foreground shadow-sm' : 'text-muted-foreground')}>{role === 'ADMIN' ? labels.adminRole : labels.userRole}</button>)}</div>;
}

function TableMetric({ icon: Icon, value }: { icon: LucideIcon; value: number }) {
  return <span className="flex items-center gap-1.5 text-sm tabular-nums text-foreground"><Icon className="h-3.5 w-3.5 text-muted-foreground" />{value}</span>;
}

function ProfileField({ icon: Icon, label, value, children }: { icon: LucideIcon; label: string; value?: string; children?: ReactNode }) {
  return (
    <div className="min-w-0 border-b border-border px-4 py-2.5 last:border-b-0 sm:border-b-0 sm:border-r sm:last:border-r-0">
      <span className="flex items-center gap-1.5 text-xs text-muted-foreground"><Icon className="h-3.5 w-3.5" />{label}</span>
      {children || <span className="mt-1 block truncate text-sm font-medium">{value}</span>}
    </div>
  );
}

function AvatarPicker({
  name,
  currentUrl,
  file,
  labels,
  onFile,
  onRemove,
}: {
  name: string;
  currentUrl?: string;
  file: File | null;
  labels: AdminLabels;
  onFile: (file: File) => void;
  onRemove: () => void;
}) {
  const [previewUrl, setPreviewUrl] = useState<string | undefined>(currentUrl);
  const [previewFailed, setPreviewFailed] = useState(false);
  const initials = (name || 'U').split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase();

  useEffect(() => {
    setPreviewFailed(false);
    if (!file) {
      setPreviewUrl(currentUrl);
      return;
    }
    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [currentUrl, file]);

  return (
    <div className="flex items-center gap-3 rounded-lg border border-border bg-muted/20 p-3">
      {previewUrl && !previewFailed ? (
        <img src={previewUrl} alt="" className="h-14 w-14 shrink-0 rounded-full border border-border object-cover" onError={() => setPreviewFailed(true)} />
      ) : (
        <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-primary/10 text-sm font-semibold text-primary">{initials}</span>
      )}
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium">{labels.avatar}</p>
        <p className="mt-0.5 text-xs text-muted-foreground">{labels.avatarHint}</p>
        <div className="mt-2 flex flex-wrap gap-2">
          <label className="inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-md border border-border bg-background px-2.5 text-xs font-medium transition hover:bg-muted">
            <Camera className="h-3.5 w-3.5" />
            {previewUrl ? labels.changeAvatar : labels.chooseAvatar}
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="sr-only"
              onChange={(event) => {
                const selected = event.target.files?.[0];
                if (selected) onFile(selected);
                event.target.value = '';
              }}
            />
          </label>
          {previewUrl && (
            <Button type="button" size="sm" variant="ghost" className="h-8 px-2.5 text-xs text-destructive hover:bg-destructive/10 hover:text-destructive" onClick={onRemove}>
              <Trash2 className="h-3.5 w-3.5" />{labels.removeAvatar}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}

function Avatar({ user, large }: { user: AdminUser; large?: boolean }) {
  const initials = (user.name || user.email || 'U').split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase();
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  if (user.avatarUrl && failedUrl !== user.avatarUrl) return <img src={user.avatarUrl} alt="" className={cn('shrink-0 rounded-full border border-border object-cover', large ? 'h-12 w-12' : 'h-9 w-9')} onError={() => setFailedUrl(user.avatarUrl || null)} />;
  return <span className={cn('flex shrink-0 items-center justify-center rounded-full bg-primary/10 font-semibold text-primary', large ? 'h-12 w-12 text-sm' : 'h-9 w-9 text-xs')}>{initials}</span>;
}

function StatusBadge({ active, labels }: { active: boolean; labels: AdminLabels }) {
  return <span className={cn('inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium', active ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-300' : 'bg-destructive/10 text-destructive')}>{active ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}{active ? labels.active : labels.disabled}</span>;
}

function LoadingState() {
  return <div className="flex h-full min-h-32 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-primary" /></div>;
}

function EmptyState({ icon: Icon, text }: { icon: LucideIcon; text: string }) {
  return <div className="flex h-full min-h-40 flex-col items-center justify-center gap-2 p-6 text-center text-sm text-muted-foreground"><Icon className="h-8 w-8 opacity-50" /><p>{text}</p></div>;
}

function FormInput({ label, value, type = 'text', name, autoComplete = 'off', onChange }: { label: string; value: string; type?: string; name: string; autoComplete?: string; onChange: (value: string) => void }) {
  return <label className="space-y-1.5 text-sm font-medium"><span>{label}</span><input type={type} name={name} autoComplete={autoComplete} value={value} onChange={(event) => onChange(event.target.value)} className="h-10 w-full rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary/60 focus:ring-2 focus:ring-primary/10" /></label>;
}

function UserFormDialog({ open, title, description, confirmLabel, busy, children, onOpenChange, onConfirm }: { open: boolean; title: string; description: string; confirmLabel: string; busy: boolean; children: ReactNode; onOpenChange: (open: boolean) => void; onConfirm: () => void }) {
  const { t } = useI18n();
  return <Dialog open={open} onOpenChange={(next) => !busy && onOpenChange(next)}><DialogContent className="sm:max-w-md"><DialogHeader><DialogTitle>{title}</DialogTitle><DialogDescription>{description}</DialogDescription></DialogHeader>{children}<DialogFooter><Button variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>{t.common.cancel}</Button><Button onClick={onConfirm} disabled={busy}>{busy && <Loader2 className="h-4 w-4 animate-spin" />}{confirmLabel}</Button></DialogFooter></DialogContent></Dialog>;
}

function ConfirmDialog({ open, title, description, busy, destructive, onCancel, onConfirm }: { open: boolean; title: string; description: string; busy: boolean; destructive?: boolean; onCancel: () => void; onConfirm: () => void }) {
  const { t } = useI18n();
  return <Dialog open={open} onOpenChange={(next) => !next && !busy && onCancel()}><DialogContent className="sm:max-w-md"><DialogHeader><DialogTitle>{title}</DialogTitle><DialogDescription>{description}</DialogDescription></DialogHeader><DialogFooter><Button variant="outline" onClick={onCancel} disabled={busy}>{t.common.cancel}</Button><Button variant={destructive ? 'destructive' : 'default'} onClick={onConfirm} disabled={busy}>{busy && <Loader2 className="h-4 w-4 animate-spin" />}{t.common.confirm}</Button></DialogFooter></DialogContent></Dialog>;
}

function getConfirmTitle(action: ConfirmAction, labels: AdminLabels) {
  if (!action) return '';
  if (action.type === 'role-change') return labels.confirmRoleTitle;
  if (action.type === 'toggle-active') return action.user.isActive ? labels.disable : labels.enable;
  if (action.type === 'revoke') return labels.revoke;
  if (action.type === 'delete-workspace') return labels.deleteWorkspace;
  if (action.type === 'remove-membership') return labels.removeAccess;
  return labels.transferOwner;
}

function getConfirmDescription(action: ConfirmAction, labels: AdminLabels) {
  if (!action) return '';
  if (action.type === 'role-change') {
    const role = action.role === 'ADMIN' ? labels.adminRole : labels.userRole;
    return `${labels.confirmRoleChange} ${action.user.email} ${labels.confirmRoleTo} ${role}?`;
  }
  if (action.type === 'toggle-active') return `${labels.confirmDisable} ${action.user.email}`;
  if (action.type === 'revoke') return `${labels.confirmRevoke} ${action.user.email}`;
  if (action.type === 'delete-workspace') return `${labels.confirmDeleteWorkspace} ${action.workspace.name}`;
  if (action.type === 'remove-membership') return `${labels.confirmRemoveAccess} ${action.workspace.name}`;
  return `${labels.confirmTransfer} ${action.workspace.name}`;
}

function formatDateTime(value: string | undefined, language: string, fallback: string) {
  if (!value) return fallback;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return fallback;
  return date.toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US');
}

function useDebouncedValue<T>(value: T, delayMs: number) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(timer);
  }, [delayMs, value]);
  return debounced;
}

function readUsersViewState(): {
  query: string;
  roleFilter: RoleFilter;
  includeInactive: boolean;
  offset: number;
  selectedUserId: string | null;
} {
  const fallback = {
    query: '',
    roleFilter: 'all' as RoleFilter,
    includeInactive: true,
    offset: 0,
    selectedUserId: null,
  };
  try {
    const parsed = JSON.parse(sessionStorage.getItem(USERS_VIEW_STATE_KEY) || '{}');
    return {
      query: typeof parsed.query === 'string' ? parsed.query : fallback.query,
      roleFilter: ['all', 'ADMIN', 'USER'].includes(parsed.roleFilter)
        ? parsed.roleFilter as RoleFilter
        : fallback.roleFilter,
      includeInactive: typeof parsed.includeInactive === 'boolean'
        ? parsed.includeInactive
        : fallback.includeInactive,
      offset: Number.isInteger(parsed.offset) && parsed.offset >= 0 ? parsed.offset : fallback.offset,
      selectedUserId: typeof parsed.selectedUserId === 'string' ? parsed.selectedUserId : null,
    };
  } catch {
    return fallback;
  }
}
