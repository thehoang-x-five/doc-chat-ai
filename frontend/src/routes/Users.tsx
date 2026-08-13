import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
  CheckCircle2,
  KeyRound,
  Loader2,
  RefreshCw,
  Search,
  Shield,
  ShieldCheck,
  UserPlus,
  UsersRound,
  XCircle,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { apiClient, type AdminUser } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import type { AppOutletContext } from '@/App';

type RoleFilter = 'all' | 'ADMIN' | 'USER';
type ConfirmAction =
  | { type: 'toggle-active'; user: AdminUser }
  | { type: 'revoke'; user: AdminUser }
  | null;

const emptyCreateForm = {
  email: '',
  fullName: '',
  password: '',
  role: 'USER' as 'ADMIN' | 'USER',
  isActive: true,
};

const formatDateTime = (value?: string) => {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString();
};

export default function Users() {
  const { language } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { user: currentUser, reloadUser } = useAuth();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState<RoleFilter>('all');
  const [includeInactive, setIncludeInactive] = useState(true);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState(emptyCreateForm);
  const [createLoading, setCreateLoading] = useState(false);
  const [busyUserId, setBusyUserId] = useState<string | null>(null);
  const [passwordResetUser, setPasswordResetUser] = useState<AdminUser | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [confirmAction, setConfirmAction] = useState<ConfirmAction>(null);

  const labels = useMemo(() => {
    if (language === 'vi') {
      return {
        title: 'Quản lý người dùng',
        subtitle: 'Tạo tài khoản, phân quyền admin/user, khóa tài khoản và thu hồi phiên đăng nhập.',
        refresh: 'Làm mới',
        addUser: 'Thêm người dùng',
        create: 'Tạo',
        creating: 'Đang tạo',
        search: 'Tìm theo email hoặc tên...',
        apply: 'Áp dụng',
        allRoles: 'Tất cả vai trò',
        admin: 'Admin',
        user: 'User',
        includeInactive: 'Gồm tài khoản khóa',
        totalUsers: 'Người dùng',
        activeUsers: 'Đang hoạt động',
        admins: 'Admin',
        inactive: 'Đã khóa',
        userCol: 'Người dùng',
        roleCol: 'Vai trò',
        statusCol: 'Trạng thái',
        usageCol: 'Dữ liệu',
        lastLoginCol: 'Đăng nhập gần nhất',
        actionsCol: 'Thao tác',
        active: 'Hoạt động',
        disabled: 'Đã khóa',
        disable: 'Khóa',
        enable: 'Mở khóa',
        reset: 'Đổi mật khẩu',
        revoke: 'Thu hồi phiên',
        cancel: 'Hủy',
        confirm: 'Xác nhận',
        resetTitle: 'Đặt lại mật khẩu',
        resetDesc: 'Mật khẩu mới phải có ít nhất 8 ký tự. Các phiên đăng nhập hiện tại sẽ bị thu hồi.',
        newPassword: 'Mật khẩu mới',
        confirmDisable: 'Khóa tài khoản này?',
        confirmEnable: 'Mở khóa tài khoản này?',
        confirmRevoke: 'Thu hồi toàn bộ phiên đăng nhập?',
        emailRequired: 'Email và mật khẩu là bắt buộc',
        passwordShort: 'Mật khẩu phải có ít nhất 8 ký tự',
        created: 'Đã tạo người dùng',
        createFailed: 'Tạo người dùng thất bại',
        loadedFailed: 'Tải danh sách người dùng thất bại',
        roleUpdated: 'Đã cập nhật vai trò',
        roleFailed: 'Cập nhật vai trò thất bại',
        userUpdated: 'Đã cập nhật người dùng',
        userUpdateFailed: 'Cập nhật người dùng thất bại',
        sessionsRevoked: 'Đã thu hồi phiên đăng nhập',
        revokeFailed: 'Thu hồi phiên thất bại',
        passwordReset: 'Đã đặt lại mật khẩu và thu hồi phiên',
        resetFailed: 'Đặt lại mật khẩu thất bại',
        noUsers: 'Không có người dùng phù hợp.',
        workspaces: 'không gian',
        conversations: 'cuộc trò chuyện',
        temporaryPassword: 'Mật khẩu tạm thời',
        fullName: 'Họ tên',
      };
    }
    return {
      title: 'User Management',
      subtitle: 'Create accounts, assign admin/user roles, disable accounts, and revoke sessions.',
      refresh: 'Refresh',
      addUser: 'Add user',
      create: 'Create',
      creating: 'Creating',
      search: 'Search by email or name...',
      apply: 'Apply',
      allRoles: 'All roles',
      admin: 'Admin',
      user: 'User',
      includeInactive: 'Include inactive',
      totalUsers: 'Users',
      activeUsers: 'Active',
      admins: 'Admins',
      inactive: 'Disabled',
      userCol: 'User',
      roleCol: 'Role',
      statusCol: 'Status',
      usageCol: 'Usage',
      lastLoginCol: 'Last login',
      actionsCol: 'Actions',
      active: 'Active',
      disabled: 'Disabled',
      disable: 'Disable',
      enable: 'Enable',
      reset: 'Reset',
      revoke: 'Revoke',
      cancel: 'Cancel',
      confirm: 'Confirm',
      resetTitle: 'Reset password',
      resetDesc: 'The new password must be at least 8 characters. Existing sessions will be revoked.',
      newPassword: 'New password',
      confirmDisable: 'Disable this account?',
      confirmEnable: 'Enable this account?',
      confirmRevoke: 'Revoke all active sessions?',
      emailRequired: 'Email and password are required',
      passwordShort: 'Password must be at least 8 characters',
      created: 'User created',
      createFailed: 'Failed to create user',
      loadedFailed: 'Failed to load users',
      roleUpdated: 'Role updated',
      roleFailed: 'Failed to update role',
      userUpdated: 'User updated',
      userUpdateFailed: 'Failed to update user',
      sessionsRevoked: 'Sessions revoked',
      revokeFailed: 'Failed to revoke sessions',
      passwordReset: 'Password reset and sessions revoked',
      resetFailed: 'Failed to reset password',
      noUsers: 'No matching users.',
      workspaces: 'workspaces',
      conversations: 'conversations',
      temporaryPassword: 'Temporary password',
      fullName: 'Full name',
    };
  }, [language]);

  const stats = useMemo(() => {
    const active = users.filter((item) => item.isActive).length;
    const admins = users.filter((item) => item.role === 'admin').length;
    return {
      active,
      admins,
      inactive: users.length - active,
    };
  }, [users]);

  const loadUsers = async (initial = false) => {
    try {
      if (initial) setIsLoading(true);
      else setIsRefreshing(true);

      const data = await apiClient.getAdminUsers({
        q: query.trim() || undefined,
        role: roleFilter === 'all' ? undefined : roleFilter,
        includeInactive,
        limit: 100,
        offset: 0,
      });
      setUsers(data.users);
      setTotal(data.total);
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : labels.loadedFailed,
      });
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    void loadUsers(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const refreshAfterAction = async (targetUserId?: string) => {
    await loadUsers(false);
    if (targetUserId && targetUserId === currentUser?.id) {
      await reloadUser();
    }
  };

  const handleCreateUser = async () => {
    if (!createForm.email.trim() || !createForm.password.trim()) {
      pushToast({ type: 'error', message: labels.emailRequired });
      return;
    }
    if (createForm.password.length < 8) {
      pushToast({ type: 'error', message: labels.passwordShort });
      return;
    }

    setCreateLoading(true);
    try {
      await apiClient.createAdminUser({
        email: createForm.email.trim(),
        fullName: createForm.fullName.trim() || undefined,
        password: createForm.password,
        role: createForm.role,
        isActive: createForm.isActive,
      });
      pushToast({ type: 'success', message: labels.created });
      setCreateForm(emptyCreateForm);
      setCreateOpen(false);
      await loadUsers(false);
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : labels.createFailed,
      });
    } finally {
      setCreateLoading(false);
    }
  };

  const handleRoleChange = async (target: AdminUser, nextRole: 'ADMIN' | 'USER') => {
    setBusyUserId(target.id);
    try {
      await apiClient.updateAdminUserRole(target.id, nextRole);
      pushToast({ type: 'success', message: labels.roleUpdated });
      await refreshAfterAction(target.id);
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : labels.roleFailed,
      });
    } finally {
      setBusyUserId(null);
    }
  };

  const handleActiveToggle = async (target: AdminUser) => {
    setBusyUserId(target.id);
    try {
      await apiClient.updateAdminUser(target.id, { isActive: !target.isActive });
      pushToast({ type: 'success', message: labels.userUpdated });
      setConfirmAction(null);
      await refreshAfterAction(target.id);
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : labels.userUpdateFailed,
      });
    } finally {
      setBusyUserId(null);
    }
  };

  const handleRevokeSessions = async (target: AdminUser) => {
    setBusyUserId(target.id);
    try {
      await apiClient.revokeAdminUserSessions(target.id);
      pushToast({ type: 'success', message: labels.sessionsRevoked });
      setConfirmAction(null);
      if (target.id === currentUser?.id) await reloadUser();
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : labels.revokeFailed,
      });
    } finally {
      setBusyUserId(null);
    }
  };

  const handleResetPassword = async () => {
    if (!passwordResetUser) return;
    if (newPassword.length < 8) {
      pushToast({ type: 'error', message: labels.passwordShort });
      return;
    }

    setBusyUserId(passwordResetUser.id);
    try {
      await apiClient.resetAdminUserPassword(passwordResetUser.id, newPassword);
      pushToast({ type: 'success', message: labels.passwordReset });
      setPasswordResetUser(null);
      setNewPassword('');
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : labels.resetFailed,
      });
    } finally {
      setBusyUserId(null);
    }
  };

  const runConfirmAction = () => {
    if (!confirmAction) return;
    if (confirmAction.type === 'toggle-active') void handleActiveToggle(confirmAction.user);
    if (confirmAction.type === 'revoke') void handleRevokeSessions(confirmAction.user);
  };

  return (
    <div className="flex h-[calc(100vh-96px)] flex-col gap-3">
      <div className="rounded-xl border border-border bg-card/80 p-4 shadow-sm">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              <ShieldCheck className="h-3.5 w-3.5" />
              Admin
            </div>
            <h1 className="mt-2 text-xl font-semibold tracking-tight">{labels.title}</h1>
            <p className="text-sm text-muted-foreground">{labels.subtitle}</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void loadUsers(false)}
              disabled={isRefreshing || isLoading}
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-border bg-background px-3 text-sm font-medium hover:bg-muted disabled:opacity-60"
            >
              <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
              {labels.refresh}
            </button>
            <button
              type="button"
              onClick={() => setCreateOpen((value) => !value)}
              className="inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-3 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
            >
              <UserPlus className="h-4 w-4" />
              {labels.addUser}
            </button>
          </div>
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        <StatCard icon={UsersRound} label={labels.totalUsers} value={total} />
        <StatCard icon={CheckCircle2} label={labels.activeUsers} value={stats.active} tone="emerald" />
        <StatCard icon={ShieldCheck} label={labels.admins} value={stats.admins} tone="primary" />
        <StatCard icon={XCircle} label={labels.inactive} value={stats.inactive} tone="rose" />
      </div>

      {createOpen && (
        <div className="rounded-xl border border-border bg-card/90 p-4 shadow-sm">
          <div className="grid gap-3 lg:grid-cols-[1.4fr_1.1fr_1.1fr_160px_120px]">
            <input
              value={createForm.email}
              onChange={(event) => setCreateForm((form) => ({ ...form, email: event.target.value }))}
              placeholder="email@example.com"
              className="h-10 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary"
            />
            <input
              value={createForm.fullName}
              onChange={(event) => setCreateForm((form) => ({ ...form, fullName: event.target.value }))}
              placeholder={labels.fullName}
              className="h-10 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary"
            />
            <input
              type="password"
              value={createForm.password}
              onChange={(event) => setCreateForm((form) => ({ ...form, password: event.target.value }))}
              placeholder={labels.temporaryPassword}
              className="h-10 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary"
            />
            <select
              value={createForm.role}
              onChange={(event) => setCreateForm((form) => ({ ...form, role: event.target.value as 'ADMIN' | 'USER' }))}
              className="h-10 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary"
            >
              <option value="USER">{labels.user}</option>
              <option value="ADMIN">{labels.admin}</option>
            </select>
            <button
              type="button"
              onClick={handleCreateUser}
              disabled={createLoading}
              className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-emerald-600 px-3 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              {createLoading && <Loader2 className="h-4 w-4 animate-spin" />}
              {createLoading ? labels.creating : labels.create}
            </button>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-border bg-card/80 p-3 shadow-sm">
        <div className="relative min-w-[260px] flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') void loadUsers(false);
            }}
            placeholder={labels.search}
            className="h-10 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm outline-none focus:border-primary"
          />
        </div>
        <select
          value={roleFilter}
          onChange={(event) => setRoleFilter(event.target.value as RoleFilter)}
          className="h-10 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary"
        >
          <option value="all">{labels.allRoles}</option>
          <option value="ADMIN">{labels.admin}</option>
          <option value="USER">{labels.user}</option>
        </select>
        <label className="inline-flex h-10 items-center gap-2 rounded-lg border border-border bg-background px-3 text-sm">
          <input
            type="checkbox"
            checked={includeInactive}
            onChange={(event) => setIncludeInactive(event.target.checked)}
          />
          {labels.includeInactive}
        </label>
        <button
          type="button"
          onClick={() => void loadUsers(false)}
          className="h-10 rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
        >
          {labels.apply}
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-hidden rounded-xl border border-border bg-card shadow-sm">
        {isLoading ? (
          <div className="flex h-full items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
          </div>
        ) : users.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            {labels.noUsers}
          </div>
        ) : (
          <div className="h-full overflow-auto">
            <table className="w-full min-w-[980px] text-sm">
              <thead className="sticky top-0 bg-muted/90 text-xs uppercase text-muted-foreground backdrop-blur">
                <tr>
                  <th className="px-4 py-3 text-left font-semibold">{labels.userCol}</th>
                  <th className="px-4 py-3 text-left font-semibold">{labels.roleCol}</th>
                  <th className="px-4 py-3 text-left font-semibold">{labels.statusCol}</th>
                  <th className="px-4 py-3 text-left font-semibold">{labels.usageCol}</th>
                  <th className="px-4 py-3 text-left font-semibold">{labels.lastLoginCol}</th>
                  <th className="px-4 py-3 text-right font-semibold">{labels.actionsCol}</th>
                </tr>
              </thead>
              <tbody>
                {users.map((item) => {
                  const isBusy = busyUserId === item.id;
                  return (
                    <tr key={item.id} className="border-t border-border/70 hover:bg-muted/40">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">
                            {(item.name || item.email || 'U').slice(0, 2).toUpperCase()}
                          </div>
                          <div className="min-w-0">
                            <div className="truncate font-medium">{item.name || item.email}</div>
                            <div className="truncate text-xs text-muted-foreground">{item.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <select
                          value={item.role === 'admin' ? 'ADMIN' : 'USER'}
                          disabled={isBusy}
                          onChange={(event) => void handleRoleChange(item, event.target.value as 'ADMIN' | 'USER')}
                          className="h-8 rounded-lg border border-border bg-background px-2 text-xs font-medium outline-none focus:border-primary disabled:opacity-60"
                        >
                          <option value="USER">{labels.user}</option>
                          <option value="ADMIN">{labels.admin}</option>
                        </select>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs font-medium ${
                          item.isActive ? 'bg-emerald-500/10 text-emerald-600' : 'bg-rose-500/10 text-rose-600'
                        }`}>
                          {item.isActive ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                          {item.isActive ? labels.active : labels.disabled}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">
                        <div>{item.workspaceCount} {labels.workspaces}</div>
                        <div>{item.conversationCount} {labels.conversations}</div>
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">
                        {formatDateTime(item.lastLogin)}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-2">
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => setConfirmAction({ type: 'toggle-active', user: item })}
                            className="inline-flex h-8 items-center gap-1 rounded-lg border border-border bg-background px-2 text-xs font-medium hover:bg-muted disabled:opacity-60"
                          >
                            {item.isActive ? <Shield className="h-3.5 w-3.5" /> : <ShieldCheck className="h-3.5 w-3.5" />}
                            {item.isActive ? labels.disable : labels.enable}
                          </button>
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => setPasswordResetUser(item)}
                            className="inline-flex h-8 items-center gap-1 rounded-lg border border-border bg-background px-2 text-xs font-medium hover:bg-muted disabled:opacity-60"
                          >
                            <KeyRound className="h-3.5 w-3.5" />
                            {labels.reset}
                          </button>
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => setConfirmAction({ type: 'revoke', user: item })}
                            className="inline-flex h-8 items-center gap-1 rounded-lg border border-amber-300/60 bg-amber-500/10 px-2 text-xs font-medium text-amber-700 hover:bg-amber-500/20 disabled:opacity-60"
                          >
                            {isBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                            {labels.revoke}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {passwordResetUser && (
        <ConfirmShell
          title={labels.resetTitle}
          description={`${labels.resetDesc} (${passwordResetUser.email})`}
          confirmLabel={labels.reset}
          cancelLabel={labels.cancel}
          busy={busyUserId === passwordResetUser.id}
          onCancel={() => {
            setPasswordResetUser(null);
            setNewPassword('');
          }}
          onConfirm={() => void handleResetPassword()}
        >
          <input
            type="password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            placeholder={labels.newPassword}
            className="mt-4 h-10 w-full rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary"
          />
        </ConfirmShell>
      )}

      {confirmAction && (
        <ConfirmShell
          title={
            confirmAction.type === 'revoke'
              ? labels.confirmRevoke
              : confirmAction.user.isActive
                ? labels.confirmDisable
                : labels.confirmEnable
          }
          description={confirmAction.user.email}
          confirmLabel={labels.confirm}
          cancelLabel={labels.cancel}
          busy={busyUserId === confirmAction.user.id}
          onCancel={() => setConfirmAction(null)}
          onConfirm={runConfirmAction}
        />
      )}
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  tone = 'muted',
}: {
  icon: LucideIcon;
  label: string;
  value: number;
  tone?: 'muted' | 'emerald' | 'primary' | 'rose';
}) {
  const toneClass = {
    muted: 'bg-muted text-muted-foreground',
    emerald: 'bg-emerald-500/10 text-emerald-600',
    primary: 'bg-primary/10 text-primary',
    rose: 'bg-rose-500/10 text-rose-600',
  }[tone];

  return (
    <div className="rounded-xl border border-border bg-card/80 p-4 shadow-sm">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="mt-1 text-2xl font-semibold tracking-tight">{value}</p>
        </div>
        <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${toneClass}`}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </div>
  );
}

function ConfirmShell({
  title,
  description,
  confirmLabel,
  cancelLabel,
  busy,
  children,
  onCancel,
  onConfirm,
}: {
  title: string;
  description: string;
  confirmLabel: string;
  cancelLabel: string;
  busy?: boolean;
  children?: ReactNode;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
      <div className="w-full max-w-sm rounded-xl border border-border bg-card p-4 shadow-xl">
        <h3 className="text-base font-semibold">{title}</h3>
        <p className="mt-1 text-sm text-muted-foreground">{description}</p>
        {children}
        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm font-medium hover:bg-muted"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={busy}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground hover:bg-primary/90 disabled:opacity-60"
          >
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
