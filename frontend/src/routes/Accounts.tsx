import { useState, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { useOutletContext } from 'react-router-dom';
import {
  BarChart3,
  Check,
  Clock,
  Loader2,
  Plus,
  RefreshCw,
  Server,
  Star,
  Trash2,
  X,
  Zap,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { apiClient } from '@/lib/api';
import type { AppOutletContext } from '@/App';

// Defined local interface to match API response
// Adjusted based on actual API response structure observation
interface CloudCodeAccount {
  id: string;
  email: string;
  name: string;
  quotas: {
    claude: number;
    gemini: number;
    geminiImage: number;
  };
  models?: Array<{
    name: string;
    percentage: number;
    resetTime?: string;
  }>;
  lastUsed?: string;
  totalRequests: number;
  totalFailures: number;
  isDefault: boolean;
  isOwn?: boolean;
  createdAt?: string;
  successRate?: number;
  avgLatencyMs?: number;
  lastError?: string;
}

interface AccountStats {
  totalAccounts: number;
  activeAccounts: number;
  totalRequests: number;
  avgSuccessRate: number;
}

type AddTab = 'oauth' | 'token';
type AddStatus = 'idle' | 'loading' | 'success' | 'error';

const getErrorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error));

export default function Accounts() {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();

  // State
  const [accounts, setAccounts] = useState<CloudCodeAccount[]>([]);
  const [stats, setStats] = useState<AccountStats>({ totalAccounts: 0, activeAccounts: 0, totalRequests: 0, avgSuccessRate: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [addTab, setAddTab] = useState<AddTab>('oauth');
  const [addStatus, setAddStatus] = useState<AddStatus>('idle');
  const [addMessage, setAddMessage] = useState('');
  const [newToken, setNewToken] = useState('');
  const [oauthUrl, setOauthUrl] = useState('');
  const [refreshingIds, setRefreshingIds] = useState<string[]>([]);
  const [refreshingAll, setRefreshingAll] = useState(false);
  const [defaultingId, setDefaultingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [selectedAccount, setSelectedAccount] = useState<CloudCodeAccount | null>(null);
  const [pendingDeleteAccount, setPendingDeleteAccount] = useState<CloudCodeAccount | null>(null);
  const oauthCleanupRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    void loadAccounts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    return () => {
      oauthCleanupRef.current?.();
      oauthCleanupRef.current = null;
    };
  }, []);

  const loadAccounts = async (reportError = true, showLoader = true) => {
    try {
      if (showLoader) setIsLoading(true);
      const data = await apiClient.getCloudCodeAccounts();

      // Try to handle different response structures
      let accountList: any[] = [];
      if (Array.isArray(data)) accountList = data;
      else if (data && typeof data === 'object') {
        // @ts-ignore
        if (Array.isArray(data.accounts)) accountList = data.accounts;
        // @ts-ignore
        else if (Array.isArray(data.items)) accountList = data.items;
      }

      // Normalize data if needed
      const normalizedAccounts = accountList.map(acc => ({
        ...acc,
        // Ensure quotas object exists
        quotas: acc.quotas || { claude: 0, gemini: 0, geminiImage: 0 },
        // Ensure Stats exist
        totalRequests: acc.totalRequests || acc.total_requests || 0,
        totalFailures: acc.totalFailures || acc.total_failures || 0,
        isDefault: acc.isDefault || acc.is_default || false,
        isOwn: acc.isOwn || acc.is_own || false,
        name: acc.name || acc.full_name || acc.email?.split('@')[0] || 'Unknown',
      }));

      setAccounts(normalizedAccounts);

      // Calculate stats
      const totalReq = normalizedAccounts.reduce((sum, acc) => sum + (acc.totalRequests || 0), 0);
      const activeAccs = normalizedAccounts.filter(acc => (acc.quotas?.claude > 0 || acc.quotas?.gemini > 0)).length;

      setStats({
        totalAccounts: normalizedAccounts.length,
        activeAccounts: activeAccs,
        totalRequests: totalReq,
        avgSuccessRate: normalizedAccounts.length > 0 ?
          Math.round(normalizedAccounts.reduce((sum, acc) => sum + (acc.successRate || acc.success_rate || 99), 0) / normalizedAccounts.length) : 0
      });
      return true;

    } catch (error) {
      console.error('Failed to load accounts:', error);
      setAccounts([]);
      if (reportError) {
        pushToast({
          type: 'error',
          message: `${t.accounts?.loadFailed || 'Failed to load Cloud Code accounts'}: ${getErrorMessage(error)}`,
        });
      }
      return false;
    } finally {
      if (showLoader) setIsLoading(false);
    }
  };

  const refreshAddedAccountQuota = async (accountId?: string) => {
    if (!accountId) return;
    setRefreshingIds(prev => prev.includes(accountId) ? prev : [...prev, accountId]);
    try {
      await apiClient.refreshCloudCodeAccount(accountId);
    } catch (error) {
      console.error('Failed to refresh newly added account:', error);
      pushToast({
        type: 'error',
        message: `${t.accounts?.refreshFailed || 'Failed to refresh account'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setRefreshingIds(prev => prev.filter(id => id !== accountId));
    }
  };

  const handleRefresh = async (accountId: string, syncDetails = false) => {
    if (refreshingAll || refreshingIds.includes(accountId)) return;
    setRefreshingIds(prev => prev.includes(accountId) ? prev : [...prev, accountId]);
    try {
      await apiClient.refreshCloudCodeAccount(accountId);
      const loaded = await loadAccounts(false, false);
      if (!loaded) throw new Error(t.accounts?.loadFailed || 'Failed to load Cloud Code accounts');
      if (syncDetails && selectedAccount && selectedAccount.id === accountId) {
        const details = await apiClient.getCloudCodeAccountDetails(accountId);
        setSelectedAccount(prev => ({ ...prev!, ...details }));
      }
      pushToast({
        type: 'success',
        message: t.accounts?.refreshSuccess || 'Account quota refreshed',
      });
    } catch (error) {
      console.error('Failed to refresh account:', error);
      pushToast({
        type: 'error',
        message: `${t.accounts?.refreshFailed || 'Failed to refresh account'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setRefreshingIds(prev => prev.filter(id => id !== accountId));
    }
  };

  const handleRefreshFromDetails = async (accountId: string) => {
    setSelectedAccount(null);
    await handleRefresh(accountId, false);
  };

  const handleRefreshAll = async () => {
    if (refreshingAll || refreshingIds.length > 0) return;
    setRefreshingAll(true);
    try {
      await apiClient.refreshAllCloudCodeAccounts();
      const loaded = await loadAccounts(false, false);
      if (!loaded) throw new Error(t.accounts?.loadFailed || 'Failed to load Cloud Code accounts');
      pushToast({
        type: 'success',
        message: t.accounts?.refreshAllSuccess || 'All account quotas refreshed',
      });
    } catch (error) {
      console.error('Failed to refresh all accounts:', error);
      pushToast({
        type: 'error',
        message: `${t.accounts?.refreshAllFailed || 'Failed to refresh all accounts'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setRefreshingAll(false);
    }
  };

  const handleRemoveAccount = async (accountId: string) => {
    if (deletingId === accountId) return;
    setDeletingId(accountId);
    try {
      await apiClient.removeCloudCodeAccount(accountId);
      if (selectedAccount?.id === accountId) setSelectedAccount(null);
      setPendingDeleteAccount(null);
      const loaded = await loadAccounts(false, false);
      if (!loaded) throw new Error(t.accounts?.loadFailed || 'Failed to load Cloud Code accounts');
      pushToast({
        type: 'success',
        message: t.accounts?.removeSuccess || 'Account removed',
      });
    } catch (error) {
      console.error('Failed to remove account:', error);
      pushToast({
        type: 'error',
        message: `${t.accounts?.removeFailed || 'Failed to remove account'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setDeletingId(null);
    }
  };

  const handleSetDefault = async (accountId: string) => {
    if (defaultingId === accountId || refreshingAll) return;
    setDefaultingId(accountId);
    try {
      await apiClient.setDefaultCloudCodeAccount(accountId);
      const loaded = await loadAccounts(false, false);
      if (!loaded) throw new Error(t.accounts?.loadFailed || 'Failed to load Cloud Code accounts');
      setAccounts(prev => prev.map(acc => ({ ...acc, isDefault: acc.id === accountId })));
      setSelectedAccount(prev => prev ? { ...prev, isDefault: prev.id === accountId } : prev);
      pushToast({
        type: 'success',
        message: t.accounts?.setDefaultSuccess || 'Default account updated',
      });
    } catch (error) {
      console.error('Failed to set default account:', error);
      pushToast({
        type: 'error',
        message: `${t.accounts?.setDefaultFailed || 'Failed to set default account'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setDefaultingId(null);
    }
  };

  const handleStartOAuth = async () => {
    if (addStatus === 'loading') return;
    oauthCleanupRef.current?.();
    oauthCleanupRef.current = null;
    setAddStatus('loading');
    setAddMessage(t.accounts?.oauthStarting || 'Starting OAuth...');

    try {
      const response = await apiClient.startCloudCodeOAuth();
      setOauthUrl(response.authUrl);
      setAddMessage(t.accounts?.oauthOpenBrowser || 'Opening browser...');
      let oauthCompleted = false;

      const authWindow = window.open(response.authUrl, '_blank', 'width=500,height=600');
      let pollInterval: ReturnType<typeof setInterval> | null = null;
      let timeoutId: ReturnType<typeof setTimeout> | null = null;
      let messageHandler: ((event: MessageEvent) => void) | null = null;

      const cleanup = (closeWindow = false) => {
        if (messageHandler) window.removeEventListener('message', messageHandler);
        if (pollInterval) clearInterval(pollInterval);
        if (timeoutId) clearTimeout(timeoutId);
        if (closeWindow) authWindow?.close();
        oauthCleanupRef.current = null;
      };

      oauthCleanupRef.current = () => cleanup(true);

      messageHandler = (event: MessageEvent) => {
        if (event.origin !== window.location.origin && !event.origin.includes('localhost:8000')) return;

        if (event.data?.type === 'oauth-success' && event.data?.sessionId === response.sessionId) {
          oauthCompleted = true;
          cleanup(true);
          void (async () => {
            setAddMessage(t.accounts?.refreshingAddedAccount || 'Refreshing account quota...');
            await refreshAddedAccountQuota(event.data?.account?.id);
            await loadAccounts(false, false);
            setAddStatus('success');
            setAddMessage(t.accounts?.oauthSuccess || 'Success!');
            pushToast({ type: 'success', message: t.accounts?.oauthSuccess || 'Account added successfully!' });
            setTimeout(closeAddDialog, 1500);
          })();
        } else if (event.data?.type === 'oauth-error' && event.data?.sessionId === response.sessionId) {
          oauthCompleted = true;
          cleanup(true);
          setAddStatus('error');
          setAddMessage(event.data.error || 'OAuth failed');
        }
      };

      window.addEventListener('message', messageHandler);

      pollInterval = setInterval(async () => {
        try {
          const status = await apiClient.checkCloudCodeOAuthStatus(response.sessionId);
          if (status.completed) {
            oauthCompleted = true;
            cleanup(true);
            if (status.success) {
              setAddMessage(t.accounts?.refreshingAddedAccount || 'Refreshing account quota...');
              await refreshAddedAccountQuota(status.account?.id);
              await loadAccounts(false, false);
              setAddStatus('success');
              setAddMessage(t.accounts?.oauthSuccess || 'Success!');
              pushToast({ type: 'success', message: t.accounts?.oauthSuccess || 'Account added successfully!' });
              setTimeout(closeAddDialog, 1500);
            } else {
              setAddStatus('error');
              setAddMessage(status.error || 'OAuth failed');
            }
          }
        } catch { }
      }, 2000);

      timeoutId = setTimeout(() => {
        if (!oauthCompleted) {
          oauthCompleted = true;
          cleanup(true);
          setAddStatus('error');
          setAddMessage(t.accounts?.oauthTimeout || 'Timeout');
        }
      }, 300000);

    } catch (error: any) {
      setAddStatus('error');
      setAddMessage(error.message || t.accounts?.oauthStartFailed || 'Failed to start OAuth');
    }
  };

  const handleAddByToken = async () => {
    if (!newToken.trim()) return;
    setAddStatus('loading');

    try {
      const tokens: string[] = [];
      const input = newToken.trim();

      if (input.startsWith('[')) {
        try {
          const parsed = JSON.parse(input);
          if (Array.isArray(parsed)) {
            parsed.forEach((item: any) => {
              if (item.refresh_token?.startsWith('1//')) tokens.push(item.refresh_token);
            });
          }
        } catch { }
      }

      if (tokens.length === 0 && input.includes('1//')) {
        const matches = input.match(/1\/\/[a-zA-Z0-9_\-]+/g);
        if (matches) tokens.push(...matches);
      }

      const uniqueTokens = [...new Set(tokens)];
      if (uniqueTokens.length === 0) throw new Error(t.accounts?.invalidToken || 'Invalid token');

      let successCount = 0;
      const addedAccounts: CloudCodeAccount[] = [];
      for (const token of uniqueTokens) {
        try {
          const account = await apiClient.addCloudCodeAccount('', token);
          if (account) addedAccounts.push(account as CloudCodeAccount);
          successCount++;
        } catch { }
      }

      if (successCount > 0) {
        setAddMessage(t.accounts?.refreshingAddedAccount || 'Refreshing account quota...');
        for (const account of addedAccounts) {
          await refreshAddedAccountQuota(account.id);
        }
        await loadAccounts(false, false);
        setAddStatus('success');
        const message = (t.accounts?.addedAccounts || 'Added {count} account(s)').replace('{count}', String(successCount));
        setAddMessage(message);
        pushToast({ type: 'success', message });
        setTimeout(() => { setShowAddDialog(false); resetAddDialog(); }, 1500);
      } else {
        throw new Error(t.accounts?.addFailed || 'Failed to add accounts');
      }
    } catch (error: any) {
      setAddStatus('error');
      setAddMessage(error.message || t.accounts?.addFailed || 'Failed to add accounts');
      pushToast({
        type: 'error',
        message: error.message || t.accounts?.addFailed || 'Failed to add accounts',
      });
    }
  };

  const resetAddDialog = () => {
    setAddTab('oauth');
    setAddStatus('idle');
    setAddMessage('');
    setNewToken('');
    setOauthUrl('');
  };

  const closeAddDialog = () => {
    oauthCleanupRef.current?.();
    oauthCleanupRef.current = null;
    setShowAddDialog(false);
    resetAddDialog();
  };

  // UI Helpers
  const getQuotaColor = (quota: number) => {
    if (quota >= 70) return 'bg-emerald-500';
    if (quota >= 30) return 'bg-amber-500';
    return 'bg-rose-500';
  };

  const QuotaBar = ({ label, value }: { label: string; value: number }) => (
    <div className="space-y-1.5">
      <div className="flex justify-between text-xs items-center">
        <span className="text-muted-foreground font-medium">{label}</span>
        <span className={`font-mono font-medium ${value < 20 ? 'text-rose-500' : 'text-foreground'}`}>{value}%</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-secondary">
        <div className={`h-full transition-all duration-500 ${getQuotaColor(value)}`} style={{ width: `${value}%` }} />
      </div>
    </div>
  );

  const StatCard = ({ title, value, icon, trend }: { title: string; value: string | number; icon: any; trend?: string }) => (
    <div className="rounded-xl border border-border/60 bg-card p-3 shadow-sm flex items-center justify-between">
      <div>
        <p className="text-[10px] text-muted-foreground font-medium uppercase tracking-wider">{title}</p>
        <p className="text-lg font-bold mt-0.5">{value}</p>
        {trend && <p className="text-[10px] text-emerald-500 font-medium">{trend}</p>}
      </div>
      <div className="h-8 w-8 rounded-lg bg-primary/10 flex items-center justify-center text-primary">
        {icon}
      </div>
    </div>
  );

  return (
    // Fixed height container - same as KnowledgeBase (h-[calc(100vh-88px)])
    <div className="flex h-[calc(100vh-88px)] flex-col gap-2.5 overflow-hidden">

      {/* Header & Stats Area */}
      <div className="flex-none space-y-1.5">
        <div className="flex items-center justify-between px-1">
          <div>
          <h1 className="text-lg font-semibold tracking-tight">{t.accounts?.title || 'Cloud Code'}</h1>
            <p className="text-xs text-muted-foreground">{t.accounts?.subtitle || 'Manage API accounts'}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleRefreshAll}
              disabled={refreshingAll || isLoading || refreshingIds.length > 0}
              className="group flex items-center gap-2 rounded-lg border border-primary/25 bg-primary/10 px-3 py-2 text-sm font-semibold text-primary transition hover:bg-primary/15 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <RefreshCw className={`h-4 w-4 ${refreshingAll ? 'animate-spin' : ''}`} />
              {refreshingAll ? (t.common?.processing || 'Refreshing') : (t.accounts?.refreshAll || 'Refresh All')}
            </button>
            <button
              onClick={() => setShowAddDialog(true)}
              className="flex items-center gap-2 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground shadow-sm transition hover:bg-primary/90"
            >
              <Plus className="h-4 w-4" />
              {t.accounts?.addAccount || 'Add Account'}
            </button>
          </div>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 px-1">
          <StatCard
            title={t.accounts?.totalAccounts || "Total Accounts"}
            value={stats.totalAccounts}
            icon={<Server className="h-4 w-4" />}
          />
          <StatCard
            title={t.accounts?.activeAccounts || "Active"}
            value={stats.activeAccounts}
            icon={<Check className="h-4 w-4" />}
          />
          <StatCard
            title={t.accounts?.totalRequests || "Requests"}
            value={stats.totalRequests.toLocaleString()}
            icon={<Zap className="h-4 w-4" />}
          />
          <StatCard
            title={t.accounts?.successRate || "Success Rate"}
            value={`${stats.avgSuccessRate}%`}
            icon={<BarChart3 className="h-4 w-4" />}
          />
        </div>
      </div>

      {/* Main List - Scrollable */}
      <div className="flex-1 overflow-hidden rounded-xl border border-border bg-card/50 p-2">
        {isLoading ? (
          <div className="flex h-40 items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-primary/60" />
          </div>
        ) : accounts.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-border/60 bg-muted/10 text-center">
            <div className="rounded-full bg-muted p-4 mb-3">
              <Server className="h-8 w-8 text-muted-foreground/50" />
            </div>
            <p className="text-sm font-medium text-foreground">{t.accounts?.noAccounts || 'No accounts found'}</p>
            <p className="max-w-xs text-xs text-muted-foreground mt-1">{t.accounts?.noAccountsDesc || 'Add a Cloud Code account to start using AI models.'}</p>
            <button onClick={() => setShowAddDialog(true)} className="mt-4 text-xs bg-primary/10 text-primary px-3 py-1.5 rounded-md hover:bg-primary/20 font-medium transition">
              {t.accounts?.addFirstAccount || 'Connect Account'}
            </button>
          </div>
        ) : (
          <div className="grid h-full gap-3 overflow-y-auto pr-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {accounts.map((acc) => (
              <div
                key={acc.id}
                onClick={() => {
                  setSelectedAccount(acc);
                  apiClient.getCloudCodeAccountDetails(acc.id)
                    .then(details => setSelectedAccount(prev => ({ ...prev!, ...details })))
                    .catch((error) => {
                      console.error('Failed to load account details:', error);
                      pushToast({
                        type: 'error',
                        message: `${t.accounts?.loadDetailsFailed || 'Failed to load account details'}: ${getErrorMessage(error)}`,
                      });
                    });
                }}
                className={`group relative flex flex-col justify-between rounded-xl border bg-card p-4 transition-all hover:border-primary/50 hover:shadow-md cursor-pointer dark:bg-card/50 ${acc.isDefault ? 'border-foreground/30 ring-1 ring-foreground/10' : refreshingIds.includes(acc.id) ? 'border-primary/40' : 'border-border'}`}
              >
                {/* Header */}
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-xs font-bold uppercase ${acc.isDefault ? 'bg-foreground text-background' : 'bg-muted text-muted-foreground'}`}>
                        {acc.email.substring(0, 2)}
                      </div>
                      <div>
                        <h3 className="truncate text-sm font-semibold text-foreground">{acc.name || acc.email}</h3>
                        <p className="truncate text-xs text-muted-foreground">{acc.email}</p>
                      </div>
                    </div>
                  </div>
                  {acc.isDefault && (
                    <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md border border-foreground/20 bg-foreground text-background shadow-sm">
                      <Star className="h-3 w-3 fill-current" />
                    </span>
                  )}
                </div>

                {/* Stats */}
                <div className="mt-4 space-y-3">
                  <QuotaBar label="Claude" value={acc.quotas?.claude || 0} />
                  <QuotaBar label="Gemini" value={acc.quotas?.gemini || 0} />
                  {refreshingIds.includes(acc.id) && (
                    <div className="flex items-center gap-2 rounded-lg border border-primary/20 bg-primary/10 px-2.5 py-1.5 text-xs font-medium text-primary">
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      {t.accounts?.refreshingAccount || 'Refreshing account...'}
                    </div>
                  )}
                </div>

                {/* Footer */}
                <div className="mt-4 flex items-center justify-between border-t border-border/40 pt-3">
                  <span className="text-xs text-muted-foreground font-mono flex items-center gap-1">
                    <Zap className="h-3 w-3" />
                    {acc.totalRequests}
                  </span>

                  <div className={`flex gap-1 transition-opacity ${refreshingIds.includes(acc.id) || defaultingId === acc.id ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`}>
                    {acc.isDefault ? (
                      <span
                        className="inline-flex items-center gap-1 rounded-md bg-foreground px-2 py-1.5 text-xs font-semibold text-background"
                        title={t.accounts?.defaultAccount || 'Default'}
                      >
                        <Star className="h-3.5 w-3.5 fill-current" />
                        <span className="hidden 2xl:inline">{t.accounts?.defaultAccount || 'Default'}</span>
                      </span>
                    ) : (
                      <button
                        onClick={(e) => { e.stopPropagation(); void handleSetDefault(acc.id); }}
                        disabled={refreshingAll || defaultingId === acc.id}
                        className="inline-flex items-center gap-1 rounded-md px-2 py-1.5 text-xs font-medium text-muted-foreground transition hover:bg-primary/10 hover:text-primary disabled:cursor-not-allowed disabled:opacity-60"
                        title={t.accounts?.setDefault || 'Set Default'}
                      >
                        <Star className="h-3.5 w-3.5" />
                        <span className="hidden 2xl:inline">{t.accounts?.setDefault || 'Set Default'}</span>
                      </button>
                    )}
                    <button
                      onClick={(e) => { e.stopPropagation(); void handleRefresh(acc.id); }}
                      disabled={refreshingIds.includes(acc.id) || refreshingAll}
                      className={`rounded-md p-1.5 transition disabled:cursor-not-allowed disabled:opacity-70 ${refreshingIds.includes(acc.id) ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}
                      title={t.accounts?.refresh || 'Refresh'}
                    >
                      <RefreshCw className={`h-3.5 w-3.5 ${refreshingIds.includes(acc.id) ? 'animate-spin' : ''}`} />
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); setPendingDeleteAccount(acc); }}
                      disabled={refreshingAll || deletingId === acc.id}
                      className="rounded-md p-1.5 text-muted-foreground hover:bg-rose-100 hover:text-rose-600 dark:hover:bg-rose-900/30 transition disabled:cursor-not-allowed disabled:opacity-60"
                      title={t.accounts?.remove || 'Remove'}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add Dialog */}
      {showAddDialog && createPortal(
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4" onClick={closeAddDialog}>
          <div className="w-full max-w-sm rounded-xl border border-border bg-background shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200" onClick={e => e.stopPropagation()}>
            <div className="border-b border-border p-4 bg-muted/20 flex justify-between items-center">
              <h3 className="text-sm font-semibold">{t.accounts?.addAccount || 'Add Account'}</h3>
              <button onClick={closeAddDialog} className="text-muted-foreground hover:text-foreground">
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="p-4 space-y-4">
              <div className="flex rounded-lg bg-muted p-1">
                <button onClick={() => setAddTab('oauth')} className={`flex-1 rounded-md py-1.5 text-xs font-medium transition ${addTab === 'oauth' ? 'bg-background shadow text-primary' : 'text-muted-foreground hover:text-foreground'}`}>{t.accounts?.oauthTab || 'Google OAuth'}</button>
                <button onClick={() => setAddTab('token')} className={`flex-1 rounded-md py-1.5 text-xs font-medium transition ${addTab === 'token' ? 'bg-background shadow text-primary' : 'text-muted-foreground hover:text-foreground'}`}>{t.accounts?.tokenTab || 'Refresh Token'}</button>
              </div>

              {addMessage && (
                <div className={`p-3 rounded-lg text-xs flex items-start gap-2 ${addStatus === 'error' ? 'bg-rose-50 text-rose-700 dark:bg-rose-900/20 dark:text-rose-300' : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-900/20 dark:text-emerald-300'}`}>
                  <span className="font-bold mt-0.5">{addStatus === 'error' ? '!' : <Check className="h-3.5 w-3.5" />}</span> <span className="leading-snug">{addMessage}</span>
                </div>
              )}

              {addTab === 'oauth' ? (
                <div className="text-center py-4">
                  <div className="mx-auto w-12 h-12 bg-primary/10 rounded-full flex items-center justify-center mb-3">
                    <svg className="h-6 w-6 text-primary" viewBox="0 0 24 24" fill="currentColor"><path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" /><path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" /><path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" /><path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" /></svg>
                  </div>
                  <button
                    onClick={handleStartOAuth}
                    disabled={addStatus === 'loading'}
                    className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary py-2.5 text-xs font-semibold text-primary-foreground shadow-sm transition-all hover:bg-primary/90 disabled:opacity-50"
                  >
                    {addStatus === 'loading' && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                    {addStatus === 'loading' ? (t.accounts?.oauthWaiting || 'Waiting for authorization...') : (t.accounts?.oauthStart || 'Sign in with Google')}
                  </button>
                  <p className="text-[10px] text-muted-foreground mt-3 px-4">
                    {t.accounts?.oauthDesc || 'Securely connect your Google account to access Claude and Gemini models via Cloud Code.'}
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="relative">
                    <textarea
                      value={newToken}
                      onChange={e => setNewToken(e.target.value)}
                      placeholder={t.accounts?.tokenPlaceholder || 'Paste refresh token starting with "1//..."'}
                      className="w-full h-32 rounded-lg border border-border bg-background p-3 text-xs font-mono focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none resize-none"
                    />
                    {newToken && (
                      <button onClick={() => setNewToken('')} className="absolute right-2 top-2 text-muted-foreground hover:text-foreground text-[10px] bg-muted px-1.5 py-0.5 rounded">{t.common?.clear || 'Clear'}</button>
                    )}
                  </div>
                  <div className="rounded-lg border border-border/70 bg-muted/20 p-3 text-xs text-muted-foreground">
                    <p className="font-semibold text-foreground">{t.accounts?.tokenGuideTitle || 'Where to get a refresh token'}</p>
                    <p className="mt-1 leading-relaxed">{t.accounts?.tokenGuideDesc || 'Use a Cloud Code exported account JSON, then copy the refresh_token value.'}</p>
                  </div>
                  <button
                    onClick={handleAddByToken}
                    disabled={!newToken.trim() || addStatus === 'loading'}
                    className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary py-2.5 text-xs font-semibold text-primary-foreground shadow-sm transition-all hover:bg-primary/90 disabled:opacity-50"
                  >
                    {addStatus === 'loading' && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                    {addStatus === 'loading' ? (t.accounts?.addingAccount || 'Adding...') : (t.accounts?.add || 'Add Token')}
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>,
        document.body
      )}

      {/* Detail Dialog */}
      {selectedAccount && createPortal(
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4" onClick={() => setSelectedAccount(null)}>
          <div className="w-full max-w-2xl max-h-[80vh] flex flex-col rounded-xl border border-border bg-background shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between border-b border-border p-4 bg-muted/20">
              <div className="flex items-center gap-3">
                <div className="h-8 w-8 rounded-lg bg-primary/10 flex items-center justify-center text-xs font-bold text-primary uppercase">
                  {selectedAccount.email.substring(0, 2)}
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-foreground">{selectedAccount.email}</h3>
                  <p className="text-xs text-muted-foreground">{t.accounts?.accountDetails || 'Account Details'}</p>
                </div>
              </div>
              <button onClick={() => setSelectedAccount(null)} className="rounded p-1.5 hover:bg-muted text-muted-foreground">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-6 bg-muted/5">
              <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">{t.accounts?.modelQuotas || 'Model Quotas'}</h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {selectedAccount.models?.length ? selectedAccount.models.map(m => (
                  <div key={m.name} className="rounded-xl border border-border bg-card p-4 shadow-sm hover:border-primary/30 transition-all">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-medium">{m.name}</span>
                      <span className={`text-xs font-bold px-2 py-0.5 rounded ${m.percentage >= 50 ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-400' : m.percentage >= 20 ? 'bg-amber-100 text-amber-700' : 'bg-rose-100 text-rose-700'}`}>
                        {m.percentage}%
                      </span>
                    </div>
                    <div className="h-2 w-full rounded-full bg-secondary overflow-hidden">
                      <div className={`h-full transition-all duration-700 ${getQuotaColor(m.percentage)}`} style={{ width: `${m.percentage}%` }} />
                    </div>
                    {m.resetTime && (
                      <p className="mt-2 text-[10px] text-muted-foreground flex items-center gap-1 font-mono">
                        <Clock className="h-3 w-3" />
                        {t.accounts?.reset || 'Reset'}: {new Date(m.resetTime).toLocaleString()}
                      </p>
                    )}
                  </div>
                )) : (
                  <div className="col-span-full rounded-xl border border-dashed border-border bg-background/60 p-6 text-center text-sm text-muted-foreground">
                    {t.accounts?.noModels || 'No quota data available'}
                  </div>
                )}
              </div>
            </div>
            <div className="p-4 border-t border-border bg-background flex justify-end gap-2">
              <button onClick={() => setSelectedAccount(null)} className="px-4 py-2 border border-border rounded-lg text-xs font-medium hover:bg-muted transition">{t.common?.close || 'Close'}</button>
              <button
                onClick={() => { void handleRefreshFromDetails(selectedAccount.id); }}
                disabled={refreshingIds.includes(selectedAccount.id) || refreshingAll || defaultingId === selectedAccount.id}
                className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-xs font-medium hover:bg-primary/90 transition shadow-sm disabled:cursor-not-allowed disabled:opacity-60"
              >
                {refreshingIds.includes(selectedAccount.id) && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                {t.accounts?.refreshData || 'Refresh Data'}
              </button>
            </div>
          </div>
        </div>,
        document.body
      )}

      {pendingDeleteAccount && createPortal(
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4" onClick={() => setPendingDeleteAccount(null)}>
          <div className="w-full max-w-sm rounded-xl border border-border bg-card p-4 shadow-xl" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-base font-semibold">{t.accounts?.removeAccountTitle || 'Remove account?'}</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              {(t.accounts?.removeAccountDesc || 'This Cloud Code account will be removed from this workspace.').replace(
                '{email}',
                pendingDeleteAccount.email
              )}
            </p>
            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={() => setPendingDeleteAccount(null)}
                className="px-3 py-2 rounded-lg text-sm font-medium border border-border bg-background hover:bg-muted transition"
              >
                {t.common?.cancel || 'Cancel'}
              </button>
              <button
                onClick={() => { void handleRemoveAccount(pendingDeleteAccount.id); }}
                disabled={Boolean(deletingId)}
                className="px-3 py-2 rounded-lg text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 disabled:opacity-60 disabled:cursor-wait transition"
              >
                {t.accounts?.remove || 'Remove'}
              </button>
            </div>
          </div>
        </div>,
        document.body
      )}
    </div>
  );
}
