import { useEffect, useMemo, useRef, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import {
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  Eye,
  ExternalLink,
  Image,
  KeyRound,
  Loader2,
  MessageSquare,
  Plus,
  Pencil,
  PlugZap,
  RefreshCw,
  Search,
  Server,
  Star,
  Trash2,
  Unlink,
  XCircle,
  Zap,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { apiClient, type AIModel } from '@/lib/api';
import { QUERY_KEYS, queryClient } from '@/lib/queryClient';
import { getProviderDisplayStatus, type ProviderDisplayStatus } from '@/lib/providerStatus';
import { getCapacityNotice, getDisplayModels, getModelDisplayName } from '@/lib/modelDisplay';
import type { AppOutletContext } from '@/App';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { WebResearchStatus } from '@/components/settings/WebResearchStatus';

type ModelFilter = 'all' | 'text' | 'image' | 'thinking';
type ApiKeyCategory = 'all' | 'text' | 'image';
type AccountAction = 'refresh' | 'default' | 'delete' | 'revoke';

interface SavedApiKey {
  provider: string;
  hasKey: boolean;
  lastUpdated?: string;
  isValid?: boolean | null;
  status?: string;
  checkedAt?: string;
  accountId?: string;
}

interface CloudCodeAccount {
  id: string;
  email: string;
  name?: string;
  isDefault?: boolean;
  isOwn?: boolean;
  canRevokeSharing?: boolean;
  disconnectScope?: 'account' | 'link';
  requiresReconnect?: boolean;
  totalRequests?: number;
  totalFailures?: number;
  lastUsed?: string;
  createdAt?: string;
}

interface CloudCodeModelQuota {
  name: string;
  percentage: number;
  resetTime?: string | null;
}

interface CloudCodeAccountDetails extends CloudCodeAccount {
  models: CloudCodeModelQuota[];
  quotas?: {
    claude?: number;
    gemini?: number;
    geminiImage?: number;
  };
  successRate?: number;
  avgLatencyMs?: number | null;
  dailyRequests?: number;
  weeklyRequests?: number;
}

interface RawCloudCodeAccount {
  id: string | number;
  email?: string;
  name?: string;
  full_name?: string;
  isDefault?: boolean;
  is_default?: boolean;
  isOwn?: boolean;
  is_own?: boolean;
  canRevokeSharing?: boolean;
  disconnectScope?: 'account' | 'link';
  requiresReconnect?: boolean;
  totalRequests?: number;
  total_requests?: number;
  totalFailures?: number;
  total_failures?: number;
  lastUsed?: string;
  last_used?: string;
  createdAt?: string;
  created_at?: string;
}

interface ApiKeyConfig {
  provider: string;
  name: string;
  descriptionKey:
    | 'providerGroqDesc'
    | 'providerGeminiDesc'
    | 'providerCloudflareDesc'
    | 'providerOpenRouterDesc'
    | 'providerStabilityDesc';
  placeholder: string;
  docsUrl?: string;
  category: 'text' | 'image' | 'both';
}

const API_KEY_CONFIGS: ApiKeyConfig[] = [
  {
    provider: 'groq',
    name: 'Groq',
    descriptionKey: 'providerGroqDesc',
    placeholder: 'gsk_...',
    docsUrl: 'https://console.groq.com/keys',
    category: 'text',
  },
  {
    provider: 'gemini',
    name: 'Google Gemini',
    descriptionKey: 'providerGeminiDesc',
    placeholder: 'AIza...',
    docsUrl: 'https://aistudio.google.com/app/apikey',
    category: 'text',
  },
  {
    provider: 'cloudflare',
    name: 'Cloudflare Workers AI',
    descriptionKey: 'providerCloudflareDesc',
    placeholder: 'API token',
    docsUrl: 'https://dash.cloudflare.com/profile/api-tokens',
    category: 'both',
  },
  {
    provider: 'openrouter',
    name: 'OpenRouter',
    descriptionKey: 'providerOpenRouterDesc',
    placeholder: 'sk-or-v1-...',
    docsUrl: 'https://openrouter.ai/settings/keys',
    category: 'text',
  },
  {
    provider: 'stability',
    name: 'Stability AI',
    descriptionKey: 'providerStabilityDesc',
    placeholder: 'sk-...',
    docsUrl: 'https://platform.stability.ai/',
    category: 'image',
  },
];

const getErrorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error));
const wait = (durationMs: number) => new Promise((resolve) => window.setTimeout(resolve, durationMs));

const normalizeAccount = (account: RawCloudCodeAccount): CloudCodeAccount => ({
  id: String(account.id),
  email: account.email || '',
  name: account.name || account.full_name || account.email?.split('@')[0] || 'Cloud Code',
  isDefault: Boolean(account.isDefault ?? account.is_default),
  isOwn: Boolean(account.isOwn ?? account.is_own),
  canRevokeSharing: account.canRevokeSharing,
  disconnectScope: account.disconnectScope,
  requiresReconnect: account.requiresReconnect,
  totalRequests: account.totalRequests ?? account.total_requests ?? 0,
  totalFailures: account.totalFailures ?? account.total_failures ?? 0,
  lastUsed: account.lastUsed ?? account.last_used,
  createdAt: account.createdAt ?? account.created_at,
});

export default function AIConfig({ section = 'models' }: { section?: 'models' | 'accounts' | 'keys' }) {
  const { t, language } = useI18n();
  const labels = t.aiConfig;
  const { pushToast } = useOutletContext<AppOutletContext>();

  const [models, setModels] = useState<AIModel[]>(() => (
    queryClient.getQueryData<AIModel[]>(QUERY_KEYS.models()) || []
  ));
  const [accounts, setAccounts] = useState<CloudCodeAccount[]>(() => (
    queryClient.getQueryData<RawCloudCodeAccount[]>(QUERY_KEYS.cloudCodeAccounts()) || []
  ).map(normalizeAccount));
  const [apiKeys, setApiKeys] = useState<SavedApiKey[]>(() => (
    queryClient.getQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys()) || []
  ));
  const [isLoading, setIsLoading] = useState(() => (
    !queryClient.getQueryData<AIModel[]>(QUERY_KEYS.models())
    && !queryClient.getQueryData<RawCloudCodeAccount[]>(QUERY_KEYS.cloudCodeAccounts())
    && !queryClient.getQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys())
  ));
  const [isRefreshing, setIsRefreshing] = useState(false);

  const [modelSearch, setModelSearch] = useState(() => sessionStorage.getItem('ai-config-model-search') || '');
  const [modelFilter, setModelFilter] = useState<ModelFilter>(() => {
    const saved = sessionStorage.getItem('ai-config-model-filter');
    return saved === 'text' || saved === 'image' || saved === 'thinking' ? saved : 'all';
  });
  const [apiKeyFilter, setApiKeyFilter] = useState<ApiKeyCategory>(() => {
    const saved = sessionStorage.getItem('ai-config-key-filter');
    return saved === 'text' || saved === 'image' ? saved : 'all';
  });
  const [isAddingApiConfig, setIsAddingApiConfig] = useState(false);
  const [editingProvider, setEditingProvider] = useState<string | null>(null);
  const [keyInputs, setKeyInputs] = useState<string[]>(['']);
  const [cloudflareAccountId, setCloudflareAccountId] = useState('');
  const [busyProviders, setBusyProviders] = useState<Set<string>>(() => new Set());
  const [busyAccountActions, setBusyAccountActions] = useState<Map<string, AccountAction>>(() => new Map());
  const [isStartingOAuth, setIsStartingOAuth] = useState(false);
  const [selectedAccount, setSelectedAccount] = useState<CloudCodeAccount | null>(null);
  const [accountDetails, setAccountDetails] = useState<CloudCodeAccountDetails | null>(null);
  const [isLoadingAccountDetails, setIsLoadingAccountDetails] = useState(false);
  const busyProvidersRef = useRef(new Set<string>());
  const busyAccountActionsRef = useRef(new Map<string, AccountAction>());
  const loadRequestIdRef = useRef(0);
  const accountDetailsRequestIdRef = useRef(0);
  const selectedAccountRef = useRef<CloudCodeAccount | null>(null);

  useEffect(() => {
    sessionStorage.setItem('ai-config-model-search', modelSearch);
    sessionStorage.setItem('ai-config-model-filter', modelFilter);
    sessionStorage.setItem('ai-config-key-filter', apiKeyFilter);
  }, [apiKeyFilter, modelFilter, modelSearch]);

  const setProviderBusy = (provider: string, busy: boolean) => {
    if (busy) busyProvidersRef.current.add(provider);
    else busyProvidersRef.current.delete(provider);
    setBusyProviders(new Set(busyProvidersRef.current));
  };

  const setAccountBusy = (accountId: string, action: AccountAction | null) => {
    if (action) busyAccountActionsRef.current.set(accountId, action);
    else busyAccountActionsRef.current.delete(accountId);
    setBusyAccountActions(new Map(busyAccountActionsRef.current));
  };

  const loadData = async (showLoader = false, refreshModels = false, refreshAccounts = false) => {
    const requestId = ++loadRequestIdRef.current;
    if (refreshModels || refreshAccounts) {
      await Promise.all([
        queryClient.cancelQueries({ queryKey: QUERY_KEYS.models() }),
        queryClient.cancelQueries({ queryKey: QUERY_KEYS.apiKeys() }),
        queryClient.cancelQueries({ queryKey: QUERY_KEYS.cloudCodeAccounts() }),
      ]);
      if (requestId !== loadRequestIdRef.current) return false;
      queryClient.removeQueries({ queryKey: QUERY_KEYS.models(), exact: true });
      queryClient.removeQueries({ queryKey: QUERY_KEYS.apiKeys(), exact: true });
      queryClient.removeQueries({ queryKey: QUERY_KEYS.cloudCodeAccounts(), exact: true });
    }
    const hasCachedData = Boolean(
      queryClient.getQueryData<AIModel[]>(QUERY_KEYS.models())
      || queryClient.getQueryData<RawCloudCodeAccount[]>(QUERY_KEYS.cloudCodeAccounts())
      || queryClient.getQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys())
    );
    if (showLoader && !hasCachedData) setIsLoading(true);
    const results = await Promise.allSettled([
      queryClient.fetchQuery({
        queryKey: QUERY_KEYS.models(),
        queryFn: () => apiClient.getModels(refreshModels),
        staleTime: 0,
      }).then((freshModels) => {
        if (requestId === loadRequestIdRef.current) setModels(freshModels);
        return freshModels;
      }),
      queryClient.fetchQuery({
        queryKey: QUERY_KEYS.cloudCodeAccounts(),
        queryFn: () => apiClient.getCloudCodeAccounts(),
        staleTime: 0,
      }).then((freshAccounts) => {
        if (requestId === loadRequestIdRef.current) {
          setAccounts(freshAccounts.map(normalizeAccount));
        }
        return freshAccounts;
      }),
      queryClient.fetchQuery({
        queryKey: QUERY_KEYS.apiKeys(),
        queryFn: () => apiClient.getApiKeys(refreshModels),
        staleTime: 0,
      }).then((freshKeys) => {
        if (requestId === loadRequestIdRef.current) setApiKeys(freshKeys);
        return freshKeys;
      }),
    ]);

    if (requestId !== loadRequestIdRef.current) return false;

    const failures = results
      .filter((result): result is PromiseRejectedResult => result.status === 'rejected')
      .map((result) => getErrorMessage(result.reason));
    if (failures.length > 0) {
      pushToast({
        type: 'error',
        message: `${labels.loadFailed}: ${failures.join(' · ')}`,
      });
    }

    if (showLoader) setIsLoading(false);
    return failures.length === 0;
  };

  useEffect(() => {
    void loadData(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const reloadSelectedAccountDetails = async () => {
    const account = selectedAccountRef.current;
    if (!account) return true;
    const requestId = ++accountDetailsRequestIdRef.current;
    setAccountDetails(null);
    setIsLoadingAccountDetails(true);
    try {
      const details = await apiClient.getCloudCodeAccountDetails(account.id);
      if (requestId !== accountDetailsRequestIdRef.current) return false;
      setAccountDetails({
        ...normalizeAccount(details),
        models: Array.isArray(details.models) ? details.models : [],
        quotas: details.quotas,
        successRate: details.successRate ?? details.success_rate,
        avgLatencyMs: details.avgLatencyMs ?? details.avg_latency_ms,
        dailyRequests: details.dailyRequests ?? details.daily_requests,
        weeklyRequests: details.weeklyRequests ?? details.weekly_requests,
      });
      return true;
    } catch (error) {
      if (requestId !== accountDetailsRequestIdRef.current) return false;
      pushToast({ type: 'error', message: `${labels.quotaLoadFailed}: ${getErrorMessage(error)}` });
      selectedAccountRef.current = null;
      setSelectedAccount(null);
      return false;
    } finally {
      if (requestId === accountDetailsRequestIdRef.current) setIsLoadingAccountDetails(false);
    }
  };

  const refreshAll = async () => {
    if (isRefreshing) return;
    setIsRefreshing(true);
    try {
      let result: Awaited<ReturnType<typeof apiClient.refreshAllCloudCodeAccounts>> | null = null;
      let quotaError: unknown = null;
      try {
        result = await apiClient.refreshAllCloudCodeAccounts();
      } catch (error) {
        quotaError = error;
      }
      const [loaded, detailsLoaded] = await Promise.all([
        loadData(false, true, true),
        reloadSelectedAccountDetails(),
      ]);
      if (quotaError) {
        pushToast({ type: 'error', message: `${labels.refreshFailed}: ${getErrorMessage(quotaError)}` });
      } else if (result && result.failed > 0) {
        pushToast({
          type: result.success > 0 ? 'info' : 'error',
          message: labels.refreshPartial
            .replace('{success}', String(result.success))
            .replace('{failed}', String(result.failed)),
        });
      } else if (loaded && detailsLoaded) {
        pushToast({ type: 'success', message: labels.refreshSuccess });
      }
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.refreshFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  const visibleModels = useMemo(() => {
    const keyword = modelSearch.trim().toLowerCase();
    return getDisplayModels(models)
      .filter((model) => modelFilter === 'all' || model.type === modelFilter)
      .filter((model) => {
        if (!keyword) return true;
        return `${model.name} ${model.id} ${model.upstreamId} ${model.provider}`.toLowerCase().includes(keyword);
      })
      .sort((a, b) => {
        if (a.available !== b.available) return a.available ? -1 : 1;
        return a.name.localeCompare(b.name) || a.id.localeCompare(b.id);
      });
  }, [modelFilter, modelSearch, models]);

  const visibleApiConfigs = useMemo(() => {
    const configuredProviders = new Set(
      apiKeys.filter((key) => key.hasKey).map((key) => key.provider),
    );
    return API_KEY_CONFIGS.filter(
      (config) => configuredProviders.has(config.provider) || editingProvider === config.provider,
    ).filter((config) => apiKeyFilter === 'all' || config.category === 'both' || config.category === apiKeyFilter);
  }, [apiKeyFilter, apiKeys, editingProvider]);

  const availableApiConfigs = useMemo(() => {
    const configuredProviders = new Set(
      apiKeys.filter((key) => key.hasKey).map((key) => key.provider),
    );
    return API_KEY_CONFIGS.filter((config) => !configuredProviders.has(config.provider));
  }, [apiKeys]);

  const stats = useMemo(() => {
    const availableModels = getDisplayModels(models).filter((model) => model.available).length;
    const configuredKeys = apiKeys.filter((key) => key.hasKey).length;
    const validKeys = apiKeys.filter((key) => key.hasKey && key.isValid === true).length;
    return { availableModels, configuredKeys, validKeys };
  }, [apiKeys, models]);

  const getSavedKey = (provider: string) => apiKeys.find((key) => key.provider === provider);

  const handleSaveKey = async (provider: string) => {
    if (busyProvidersRef.current.has(provider)) return;
    const values = keyInputs.map((value) => value.trim()).filter(Boolean);
    if (values.length === 0) {
      pushToast({ type: 'error', message: labels.enterApiKey });
      return;
    }
    if (provider === 'cloudflare' && !/^[a-fA-F0-9]{32}$/.test(cloudflareAccountId.trim())) {
      pushToast({ type: 'error', message: labels.cloudflareAccountIdInvalid });
      return;
    }

    setProviderBusy(provider, true);
    try {
      await apiClient.saveApiKey(provider, values.join(','), provider === 'cloudflare' ? cloudflareAccountId.trim() : undefined);
      loadRequestIdRef.current += 1;
      await queryClient.cancelQueries({ queryKey: QUERY_KEYS.apiKeys() });
      const savedKey: SavedApiKey = {
        provider,
        hasKey: true,
        isValid: null,
        status: 'check_failed',
        accountId: provider === 'cloudflare' ? cloudflareAccountId.trim() : undefined,
      };
      setApiKeys((current) => [
        ...current.filter((key) => key.provider !== provider),
        savedKey,
      ]);
      queryClient.setQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys(), (current = []) => [
        ...current.filter((key) => key.provider !== provider),
        savedKey,
      ]);
      setEditingProvider(null);
      setKeyInputs(['']);
      try {
        const result = await apiClient.testApiKey(provider);
        const verifiedKey = { ...savedKey, isValid: result.valid, status: result.status };
        setApiKeys((current) => current.map((key) => key.provider === provider ? verifiedKey : key));
        queryClient.setQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys(), (current = []) =>
          current.map((key) => key.provider === provider ? verifiedKey : key),
        );
        const status = getProviderDisplayStatus({ status: result.status, isValid: result.valid });
        pushToast({
          type: status === 'ready' ? 'success' : status === 'unavailable' ? 'error' : 'info',
          message: status === 'ready' ? labels.keyConnectionValid : labels[`providerStatus_${status}`],
        });
      } catch (error) {
        pushToast({ type: 'info', message: `${labels.keySavedButInvalid} ${getErrorMessage(error)}` });
      } finally {
        await loadData(false, true);
      }
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.keySaveFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setProviderBusy(provider, false);
    }
  };

  const handleTestKey = async (provider: string) => {
    if (busyProvidersRef.current.has(provider)) return;
    setProviderBusy(provider, true);
    try {
      const result = await apiClient.testApiKey(provider);
      loadRequestIdRef.current += 1;
      await queryClient.cancelQueries({ queryKey: QUERY_KEYS.apiKeys() });
      setApiKeys((current) => current.map((key) =>
        key.provider === provider ? { ...key, isValid: result.valid, status: result.status } : key,
      ));
      queryClient.setQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys(), (current = []) =>
        current.map((key) =>
          key.provider === provider ? { ...key, isValid: result.valid, status: result.status } : key,
        ),
      );
      await loadData(false, true);
      const status = getProviderDisplayStatus({ status: result.status, isValid: result.valid });
      pushToast({
        type: status === 'ready' ? 'success' : status === 'unavailable' ? 'error' : 'info',
        message: status === 'ready' ? labels.keyConnectionValid : labels[`providerStatus_${status}`],
      });
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.keyTestFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setProviderBusy(provider, false);
    }
  };

  const handleDeleteKey = async (provider: string) => {
    if (busyProvidersRef.current.has(provider)) return;
    setProviderBusy(provider, true);
    try {
      await apiClient.deleteApiKey(provider);
      loadRequestIdRef.current += 1;
      await queryClient.cancelQueries({ queryKey: QUERY_KEYS.apiKeys() });
      setApiKeys((current) => current.filter((key) => key.provider !== provider));
      queryClient.setQueryData<SavedApiKey[]>(QUERY_KEYS.apiKeys(), (current = []) =>
        current.filter((key) => key.provider !== provider),
      );
      await loadData(false, true);
      pushToast({ type: 'success', message: labels.keyDeleted });
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.keyDeleteFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setProviderBusy(provider, false);
    }
  };

  const handleStartOAuth = async () => {
    if (isStartingOAuth) return;
    const popup = window.open('about:blank', '_blank', 'width=520,height=720');
    if (!popup) {
      pushToast({ type: 'error', message: labels.oauthPopupBlocked });
      return;
    }

    setIsStartingOAuth(true);
    try {
      const response = await apiClient.startCloudCodeOAuth();
      popup.location.href = response.authUrl;
      pushToast({
        type: 'info',
        message: labels.oauthOpened,
      });

      for (let attempt = 0; attempt < 120; attempt += 1) {
        await wait(1500);
        const status = await apiClient.checkCloudCodeOAuthStatus(response.sessionId);
        if (!status.completed) {
          if (popup.closed) {
            pushToast({ type: 'info', message: labels.oauthCancelled });
            return;
          }
          continue;
        }

        if (status.success) {
          loadRequestIdRef.current += 1;
          await queryClient.cancelQueries({ queryKey: QUERY_KEYS.cloudCodeAccounts() });
          if (status.account?.id) {
            const addedAccount = status.account as RawCloudCodeAccount;
            queryClient.setQueryData<RawCloudCodeAccount[]>(
              QUERY_KEYS.cloudCodeAccounts(),
              (current = []) => [
                ...current.filter((account) => String(account.id) !== String(addedAccount.id)),
                addedAccount,
              ],
            );
            setAccounts((current) => [
              ...current.filter((account) => account.id !== String(addedAccount.id)),
              normalizeAccount(addedAccount),
            ]);
            setIsLoading(false);
          }
          await loadData(false, true, true);
          pushToast({ type: 'success', message: labels.oauthSuccess });
        } else {
          pushToast({
            type: 'error',
            message: `${labels.oauthFailed}: ${status.error || labels.oauthUnknownError}`,
          });
        }
        return;
      }

      pushToast({ type: 'info', message: labels.oauthTimeout });
    } catch (error) {
      popup.close();
      pushToast({
        type: 'error',
        message: `${labels.oauthFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setIsStartingOAuth(false);
    }
  };

  const handleRefreshAccount = async (accountId: string) => {
    if (busyAccountActionsRef.current.has(accountId)) return;
    setAccountBusy(accountId, 'refresh');
    try {
      await apiClient.refreshCloudCodeAccount(accountId);
      const [loaded, detailsLoaded] = await Promise.all([
        loadData(false, true, true),
        selectedAccountRef.current?.id === accountId ? reloadSelectedAccountDetails() : Promise.resolve(true),
      ]);
      if (loaded && detailsLoaded) pushToast({ type: 'success', message: labels.accountRefreshed });
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.accountRefreshFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setAccountBusy(accountId, null);
    }
  };

  const handleSetDefault = async (accountId: string) => {
    if (busyAccountActionsRef.current.has(accountId)) return;
    setAccountBusy(accountId, 'default');
    try {
      await apiClient.setDefaultCloudCodeAccount(accountId);
      loadRequestIdRef.current += 1;
      await queryClient.cancelQueries({ queryKey: QUERY_KEYS.cloudCodeAccounts() });
      setAccounts((current) => current.map((account) => ({ ...account, isDefault: account.id === accountId })));
      queryClient.setQueryData<RawCloudCodeAccount[]>(QUERY_KEYS.cloudCodeAccounts(), (current = []) =>
        current.map((account) => ({ ...account, isDefault: String(account.id) === accountId })),
      );
      await loadData(false, true, true);
      pushToast({ type: 'success', message: labels.defaultAccountSet });
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.defaultAccountFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setAccountBusy(accountId, null);
    }
  };

  const handleRemoveAccount = async (accountId: string) => {
    if (busyAccountActionsRef.current.has(accountId)) return;
    setAccountBusy(accountId, 'delete');
    try {
      await apiClient.removeCloudCodeAccount(accountId);
      loadRequestIdRef.current += 1;
      await queryClient.cancelQueries({ queryKey: QUERY_KEYS.cloudCodeAccounts() });
      setAccounts((current) => current.filter((account) => account.id !== accountId));
      queryClient.setQueryData<RawCloudCodeAccount[]>(QUERY_KEYS.cloudCodeAccounts(), (current = []) =>
        current.filter((account) => String(account.id) !== accountId),
      );
      if (selectedAccount?.id === accountId) {
        accountDetailsRequestIdRef.current += 1;
        selectedAccountRef.current = null;
        setSelectedAccount(null);
        setAccountDetails(null);
      }
      await loadData(false, true, true);
      pushToast({ type: 'success', message: labels.accountDeleted });
    } catch (error) {
      pushToast({
        type: 'error',
        message: `${labels.accountDeleteFailed}: ${getErrorMessage(error)}`,
      });
    } finally {
      setAccountBusy(accountId, null);
    }
  };

  const handleRevokeSharing = async (accountId: string) => {
    if (busyAccountActionsRef.current.has(accountId)) return;
    setAccountBusy(accountId, 'revoke');
    try {
      await apiClient.revokeCloudCodeSharing(accountId);
      await loadData(false, true, true);
      pushToast({ type: 'success', message: labels.sharingRevoked });
    } catch (error) {
      pushToast({ type: 'error', message: `${labels.sharingRevokeFailed}: ${getErrorMessage(error)}` });
    } finally {
      setAccountBusy(accountId, null);
    }
  };

  const handleOpenAccountDetails = async (account: CloudCodeAccount) => {
    selectedAccountRef.current = account;
    setSelectedAccount(account);
    await reloadSelectedAccountDetails();
  };

  if (isLoading) {
    return (
      <div className="settings-empty" role="status" aria-label={labels.title}>
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="settings-ai" data-ai-section={section}>
      <header className="settings-section-toolbar">
        <span>{section === 'models' ? `${stats.availableModels}/${getDisplayModels(models).length} ${labels.availableModels}` : section === 'accounts' ? `${accounts.length} ${labels.cloudCodeAccounts}` : `${stats.validKeys}/${stats.configuredKeys} ${labels.validApiKeys}`}</span>
        <button
          type="button"
          onClick={refreshAll}
          disabled={isRefreshing}
          title={labels.refresh}
          aria-label={labels.refresh}
          className="workspace-icon-button"
        >
          <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
        </button>
      </header>

      <div className="settings-ai-content">
        {section === 'keys' && <WebResearchStatus vi={language === 'vi'} />}
        <Panel
          active={section === 'models'}
          icon={<LayersIcon />}
          title={labels.modelsSection}
          subtitle={`${stats.availableModels}/${getDisplayModels(models).length} ${labels.availableModels}`}
          action={
            <div className="flex w-full min-w-0 items-center gap-2 sm:w-auto">
              <div className="relative min-w-0 flex-1 sm:w-40 sm:flex-none xl:w-36 2xl:w-44">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <input
                  aria-label={labels.searchModels}
                  value={modelSearch}
                  onChange={(event) => setModelSearch(event.target.value)}
                  placeholder={labels.searchModels}
                  className="h-9 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm outline-none transition focus:border-primary/40 focus:ring-1 focus:ring-primary/10"
                />
              </div>
              <FilterCombobox
                value={modelFilter}
                onChange={(value) => setModelFilter(value as ModelFilter)}
                label={labels.filterModels}
                items={[
                  { value: 'all', label: labels.filterAll },
                  { value: 'text', label: labels.filterText },
                  { value: 'image', label: labels.filterImage },
                  { value: 'thinking', label: labels.filterThinking },
                ]}
              />
            </div>
          }
        >
          <SettingsRegistry items={visibleModels.map(model => ({ id: model.id, name: getModelDisplayName(model), detail: model.provider }))}>
            {visibleModels.map((model) => (
              <ModelRow key={model.id} model={model} labels={labels} />
            ))}
            {visibleModels.length === 0 && <EmptyState text={labels.noModels} />}
          </SettingsRegistry>
        </Panel>

        <Panel
          active={section === 'accounts'}
          icon={<Server className="h-4 w-4" />}
          title={labels.cloudCodeSection}
          subtitle={`${accounts.length} ${labels.cloudCodeAccounts}`}
          action={
            <button
              type="button"
              onClick={handleStartOAuth}
              disabled={isStartingOAuth}
              aria-label={labels.connectAccount}
              title={labels.connectAccount}
              className="inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isStartingOAuth ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4 " />}

            </button>
          }
        >
          <div className="space-y-2">
            {accounts.map((account) => (
              <AccountRow
                key={account.id}
                account={account}
                labels={labels}
                busyAction={busyAccountActions.get(account.id)}
                onViewQuota={() => void handleOpenAccountDetails(account)}
                onRefresh={() => handleRefreshAccount(account.id)}
                onSetDefault={() => handleSetDefault(account.id)}
                onRemove={() => handleRemoveAccount(account.id)}
                onRevokeSharing={() => handleRevokeSharing(account.id)}
              />
            ))}
            {accounts.length === 0 && <EmptyState text={labels.noAccounts} />}
          </div>
        </Panel>

        <Panel
          active={section === 'keys'}
          icon={<KeyRound className="h-4 w-4" />}
          title={labels.apiKeysSection}
          subtitle={`${stats.validKeys}/${stats.configuredKeys} ${labels.validApiKeys}`}
          action={
            <div className="flex w-full min-w-0 items-center justify-end gap-2 sm:w-auto">
              <FilterCombobox
                value={apiKeyFilter}
                onChange={(value) => setApiKeyFilter(value as ApiKeyCategory)}
                label={labels.filterApiKeys}
                items={[
                  { value: 'all', label: labels.filterAll },
                  { value: 'text', label: labels.filterText },
                  { value: 'image', label: labels.filterImage },
                ]}
              />
              <Popover open={isAddingApiConfig} onOpenChange={setIsAddingApiConfig}>
                <PopoverTrigger asChild>
                  <button
                    type="button"
                    aria-label={labels.chooseProvider}
                    title={labels.chooseProvider}
                    className="inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    <Plus className="h-4 w-4 " />
                  </button>
                </PopoverTrigger>
                <PopoverContent align="end" sideOffset={8} className="w-72 p-2">
                  <p className="px-2 pb-2 pt-1 text-xs font-medium text-muted-foreground">
                    {labels.chooseProvider}
                  </p>
                  <div className="max-h-72 space-y-1 overflow-y-auto">
                    {availableApiConfigs.map((config) => (
                      <button
                        key={config.provider}
                        type="button"
                        onClick={() => {
                          setApiKeyFilter('all');
                          setEditingProvider(config.provider);
                          setKeyInputs(['']);
                          setCloudflareAccountId('');
                          setIsAddingApiConfig(false);
                        }}
                        className="flex w-full items-center justify-between gap-3 rounded-lg px-2.5 py-2 text-left transition hover:bg-muted"
                      >
                        <span className="min-w-0">
                          <span className="block truncate text-sm font-medium">{config.name}</span>
                          <span className="block truncate text-xs text-muted-foreground">
                            {labels[config.descriptionKey]}
                          </span>
                        </span>
                        <Plus className="h-4 w-4 shrink-0 text-primary" />
                      </button>
                    ))}
                    {availableApiConfigs.length === 0 && (
                      <p className="px-2.5 py-4 text-center text-sm text-muted-foreground">
                        {labels.allProvidersConfigured}
                      </p>
                    )}
                  </div>
                </PopoverContent>
              </Popover>
            </div>
          }
        >
          <SettingsRegistry activeKey={editingProvider} items={visibleApiConfigs.map(config => ({ id: config.provider, name: config.name, detail: getSavedKey(config.provider)?.hasKey ? labels.saved : labels.notConfigured }))}>
            {visibleApiConfigs.map((config) => {
              const saved = getSavedKey(config.provider);
              const isEditing = editingProvider === config.provider;
              return (
                <ApiKeyRow
                  key={config.provider}
                  config={config}
                  description={labels[config.descriptionKey]}
                  labels={labels}
                  saved={saved}
                  isEditing={isEditing}
                  keyInputs={keyInputs}
                  accountId={cloudflareAccountId}
                  onAccountId={setCloudflareAccountId}
                  isBusy={busyProviders.has(config.provider)}
                  onEdit={() => {
                    setEditingProvider(config.provider);
                    setKeyInputs(['']);
                    setCloudflareAccountId(saved?.accountId || '');
                  }}
                  onCancel={() => {
                    setEditingProvider(null);
                    setKeyInputs(['']);
                  }}
                  onKeyInput={(index, value) =>
                    setKeyInputs((current) =>
                      current.map((item, itemIndex) => (itemIndex === index ? value : item)),
                    )
                  }
                  onAddKey={() => setKeyInputs((current) => [...current, ''])}
                  onRemoveKey={(index) =>
                    setKeyInputs((current) =>
                      current.length === 1 ? [''] : current.filter((_, itemIndex) => itemIndex !== index),
                    )
                  }
                  onSave={() => handleSaveKey(config.provider)}
                  onTest={() => handleTestKey(config.provider)}
                  onDelete={() => handleDeleteKey(config.provider)}
                />
              );
            })}
            {visibleApiConfigs.length === 0 && <EmptyState text={labels.noApiKeyConfigs} />}
          </SettingsRegistry>
        </Panel>
      </div>

      {selectedAccount && (
        <AccountQuotaDialog
          account={selectedAccount}
          details={accountDetails}
          labels={labels}
          isLoading={isLoadingAccountDetails}
          onClose={() => {
            accountDetailsRequestIdRef.current += 1;
            selectedAccountRef.current = null;
            setSelectedAccount(null);
            setAccountDetails(null);
            setIsLoadingAccountDetails(false);
          }}
        />
      )}
    </div>
  );
}

function LayersIcon() {
  return <Zap className="h-4 w-4" />;
}

function SettingsRegistry({ items, activeKey, children }: { items: Array<{ id: string; name: string; detail: string }>; activeKey?: string | null; children: React.ReactNode }) {
  const [selected, setSelected] = useState('');
  useEffect(() => { if (activeKey) setSelected(activeKey); }, [activeKey]);
  const id = items.some(item => item.id === selected) ? selected : items[0]?.id;
  const entries = Array.isArray(children) ? children.flat().filter(Boolean) : [children];
  return <div className="settings-registry">
    <div className="settings-registry-list" aria-label="Registry">{items.map(item => <button key={item.id} type="button" aria-pressed={id === item.id} onClick={() => setSelected(item.id)} title={item.name}><span>{item.name}</span><small>{item.detail}</small></button>)}</div>
    <div className="settings-registry-detail">{entries.map((child, index) => <div key={items[index]?.id || index} hidden={!!items.length && items[index]?.id !== id}>{child}</div>)}</div>
  </div>;
}

function Panel({
  active,
  icon,
  title,
  subtitle,
  action,
  children,
}: {
  active: boolean;
  icon: React.ReactNode;
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section hidden={!active} className="settings-ai-panel">
      <div className="flex flex-none flex-wrap items-center gap-3 border-b border-border p-3">
        <div className="flex min-w-0 items-start gap-3">
          <div className="flex h-9 w-9 flex-none items-center justify-center rounded-lg bg-primary/10 text-primary">{icon}</div>
          <div className="min-w-0">
            <h2 className="truncate text-sm font-semibold">{title}</h2>
            {subtitle && <p className="mt-0.5 line-clamp-2 text-xs leading-relaxed text-muted-foreground">{subtitle}</p>}
          </div>
        </div>
        {action && <div className="ml-auto min-w-0 max-w-full">{action}</div>}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-3">{children}</div>
    </section>
  );
}

function FilterCombobox({
  value,
  onChange,
  label,
  items,
}: {
  value: string;
  onChange: (value: string) => void;
  label: string;
  items: Array<{ value: string; label: string }>;
}) {
  const [open, setOpen] = useState(false);
  const selectedLabel = items.find((item) => item.value === value)?.label || items[0]?.label || label;

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          aria-label={label}
          className="inline-flex h-9 min-w-0 max-w-32 items-center justify-between gap-2 rounded-lg border border-border bg-background px-2.5 text-sm font-medium transition hover:border-primary/25 hover:bg-muted"
        >
          <span className="truncate">{selectedLabel}</span>
          <ChevronDown className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" sideOffset={8} className="w-44 p-1.5">
        {items.map((item) => (
          <button
            type="button"
            key={item.value}
            onClick={() => {
              onChange(item.value);
              setOpen(false);
            }}
            className={`flex w-full items-center justify-between rounded-md px-2.5 py-2 text-left text-sm transition ${
              value === item.value
                ? 'bg-primary/10 font-medium text-primary'
                : 'text-muted-foreground hover:bg-muted hover:text-foreground'
            }`}
          >
            <span>{item.label}</span>
            {value === item.value && <CheckCircle2 className="h-3.5 w-3.5" />}
          </button>
        ))}
      </PopoverContent>
    </Popover>
  );
}

function ProviderStatusBadge({ status, labels, text, hint }: { status: ProviderDisplayStatus; labels: Record<string, string>; text?: string; hint?: string }) {
  const styles = {
    ready: 'border-emerald-500/20 bg-emerald-500/10 text-emerald-500',
    unconfigured: 'border-border bg-muted text-muted-foreground',
    limited: 'border-amber-500/20 bg-amber-500/10 text-amber-500',
    unavailable: 'border-rose-500/20 bg-rose-500/10 text-rose-500',
    unverified: 'border-amber-500/20 bg-amber-500/10 text-amber-500',
  };
  const Icon = status === 'ready' ? CheckCircle2 : status === 'limited' ? Clock3 : status === 'unavailable' ? XCircle : CircleHelp;
  return (
    <span className={`inline-flex max-w-full items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${styles[status]}`} title={hint ?? (status === 'ready' ? labels.providerReadyHint : undefined)}>
      <Icon className="h-3 w-3 shrink-0" />
      <span className="min-w-0 break-words">{text ?? labels[`providerStatus_${status}`]}</span>
    </span>
  );
}

function ModelRow({ model, labels }: { model: AIModel; labels: Record<string, string> }) {
  const capacityNotice = getCapacityNotice(model);
  const status = capacityNotice === 'quotaExhausted' && model.quotaKind === 'daily_requests'
    ? 'limited'
    : getProviderDisplayStatus({ status: model.availabilityStatus, available: model.available, accessStatus: model.accessStatus });
  const typeIcon =
    model.type === 'image' ? <Image className="h-3.5 w-3.5" /> : model.type === 'thinking' ? <Zap className="h-3.5 w-3.5" /> : <MessageSquare className="h-3.5 w-3.5" />;
  const typeLabel =
    model.type === 'image'
      ? labels.filterImage
      : model.type === 'thinking'
        ? labels.filterThinking
        : labels.filterText;

  return (
    <article data-ai-model={model.id} className="rounded-md border border-border p-3 transition hover:border-primary/30">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <h3 className="truncate text-sm font-semibold" title={getModelDisplayName(model)}>{getModelDisplayName(model)}</h3>
            <ProviderStatusBadge status={status} labels={labels} text={labels[`modelStatus_${model.availabilityStatus}`]} />
          </div>
          <p className="mt-1 break-all text-xs text-muted-foreground">{model.upstreamId}</p>
        </div>
        <span className="inline-flex flex-none items-center gap-1 rounded-lg border border-border bg-muted px-2 py-1 text-xs text-muted-foreground">
          {typeIcon}
          {typeLabel}
        </span>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <span className="rounded-full bg-muted px-2 py-1">{model.provider}</span>
        <span title={labels.modelCatalogSourceHint}>{labels[`modelSource_${model.catalogSource || 'supported_catalog'}`]}</span>
        {capacityNotice === 'quotaExhausted' || capacityNotice === 'freeAllowanceExhausted' ? (
          <span title={capacityNotice === 'freeAllowanceExhausted' ? labels.quotaFreeAllowanceHint : undefined}>{labels[capacityNotice]}</span>
        ) : model.quota !== undefined ? (
          <span title={model.quotaKind === 'free_allowance' ? labels.quotaFreeAllowanceHint : undefined}>
            {model.quotaKind === 'free_allowance' ? labels.quotaFreeAllowance : model.quotaKind === 'daily_requests' ? labels.quotaDailyRequests : labels.quota} {Number(model.quota.toFixed(1))}%
          </span>
        ) : model.remainingCredits !== undefined ? (
          <span>{labels.creditsRemaining} {model.remainingCredits}</span>
        ) : (
          <span title={capacityNotice === 'freeTierAvailable' ? labels.freeTierAvailableHint : undefined}>
            {labels[capacityNotice || 'accountLimit']}
          </span>
        )}
      </div>
      {model.description && <p className="settings-caption">{model.description}</p>}
      {!!model.recommendedFor?.length && <p className="settings-caption">{model.recommendedFor.join(' · ')}</p>}
      <dl className="settings-model-details"><div><dt>ID</dt><dd>{model.id}</dd></div><div><dt>Provider</dt><dd>{model.provider}</dd></div><div><dt>{labels.filterModels}</dt><dd>{typeLabel}</dd></div><div><dt>{labels.available}</dt><dd>{labels[`providerStatus_${status}`]}</dd></div></dl>
    </article>
  );
}

function AccountRow({
  account,
  labels,
  busyAction,
  onViewQuota,
  onRefresh,
  onSetDefault,
  onRemove,
  onRevokeSharing,
}: {
  account: CloudCodeAccount;
  labels: Record<string, string>;
  busyAction?: AccountAction;
  onViewQuota: () => void;
  onRefresh: () => void;
  onSetDefault: () => void;
  onRemove: () => void;
  onRevokeSharing: () => void;
}) {
  const [isDeleteConfirmOpen, setIsDeleteConfirmOpen] = useState(false);
  const [isRevokeConfirmOpen, setIsRevokeConfirmOpen] = useState(false);
  const busy = Boolean(busyAction);
  const permissionsReady = account.disconnectScope !== undefined;
  const unlinkOnly = account.disconnectScope === 'link';

  return (
    <article
      data-ai-account={account.id}
      role="button"
      tabIndex={0}
      aria-busy={busy}
      onClick={() => {
        if (!busy && !isDeleteConfirmOpen && !isRevokeConfirmOpen) onViewQuota();
      }}
      onKeyDown={(event) => {
        if (event.target !== event.currentTarget) return;
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          if (!busy && !isDeleteConfirmOpen && !isRevokeConfirmOpen) onViewQuota();
        }
      }}
      className={`relative cursor-pointer overflow-hidden rounded-xl border bg-background/60 p-3 transition focus:outline-none focus:ring-1 focus:ring-primary/20 ${
        account.isDefault ? 'border-primary/40' : 'border-border hover:border-primary/30'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <div className={`flex h-9 w-9 flex-none items-center justify-center rounded-lg text-xs font-bold uppercase ${account.isDefault ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'}`}>
            {(account.email || account.name || 'CC').slice(0, 2)}
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-semibold">{account.name || account.email}</h3>
            <p className="truncate text-xs text-muted-foreground">{account.email}</p>
            {account.requiresReconnect && <p className="text-xs text-amber-600">{labels.googleIdentityUnverified}</p>}
          </div>
        </div>
        <div className="flex flex-none items-center gap-1">
          {!account.isDefault ? (
            <button
              type="button"
              onClick={(event) => {
                event.stopPropagation();
                onSetDefault();
              }}
              disabled={busy}
              className="rounded-lg p-2 text-muted-foreground transition hover:bg-primary/10 hover:text-primary disabled:opacity-60"
              title={labels.setDefault}
              aria-label={labels.setDefault}
            >
              {busyAction === 'default' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Star className="h-4 w-4" />}
            </button>
          ) : (
            <span className="rounded-lg p-2" title={labels.defaultAccount}>
              <Star className="h-4 w-4 fill-primary text-primary" />
            </span>
          )}
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              onViewQuota();
            }}
            disabled={busy}
            className="rounded-lg p-2 text-muted-foreground transition hover:bg-primary/10 hover:text-primary"
            title={labels.viewQuota}
            aria-label={labels.viewQuota}
          >
            <Eye className="h-4 w-4" />
          </button>
        </div>
      </div>
      <div className="mt-3 flex items-center justify-between gap-2">
        <span className="text-xs text-muted-foreground" title={labels.requestCountHint}>
          {account.totalRequests || 0} {labels.requests}
        </span>
        <div className="flex items-center gap-1">
          {account.canRevokeSharing && (
            <button
              type="button"
              onClick={(event) => { event.stopPropagation(); setIsRevokeConfirmOpen(true); }}
              disabled={busy}
              className="rounded-lg p-2 text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-60"
              title={labels.revokeSharing}
              aria-label={labels.revokeSharing}
            >
              {busyAction === 'revoke' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Unlink className="h-4 w-4" />}
            </button>
          )}
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              onRefresh();
            }}
            disabled={busy}
            className="rounded-lg p-2 text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-60"
            title={labels.refreshAccount}
            aria-label={labels.refreshAccount}
          >
            <RefreshCw className={`h-4 w-4 ${busyAction === 'refresh' ? 'animate-spin' : ''}`} />
          </button>
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              setIsDeleteConfirmOpen(true);
            }}
            disabled={busy || !permissionsReady}
            className="rounded-lg p-2 text-muted-foreground transition hover:bg-rose-500/10 hover:text-rose-500 disabled:opacity-60"
            title={unlinkOnly ? labels.unlinkAccount : labels.deleteAccount}
            aria-label={unlinkOnly ? labels.unlinkAccount : labels.deleteAccount}
          >
            {busyAction === 'delete' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
          </button>
        </div>
      </div>
      <DeleteConfirmPopover
        open={isDeleteConfirmOpen}
        title={unlinkOnly ? labels.unlinkAccount : labels.deleteAccountConfirmTitle}
        description={unlinkOnly ? labels.unlinkAccountDescription : labels.deleteAccountConfirmDescription}
        confirmLabel={unlinkOnly ? labels.unlinkAccount : labels.deleteAccountConfirmAction}
        cancelLabel={labels.cancel}
        busy={busy}
        onCancel={() => setIsDeleteConfirmOpen(false)}
        onConfirm={() => {
          setIsDeleteConfirmOpen(false);
          onRemove();
        }}
      />
      <DeleteConfirmPopover
        open={isRevokeConfirmOpen}
        title={labels.revokeSharing}
        description={labels.revokeSharingDescription}
        confirmLabel={labels.revokeSharing}
        cancelLabel={labels.cancel}
        busy={busy}
        onCancel={() => setIsRevokeConfirmOpen(false)}
        onConfirm={() => { setIsRevokeConfirmOpen(false); onRevokeSharing(); }}
      />
    </article>
  );
}

function ApiKeyRow({
  config,
  description,
  labels,
  saved,
  isEditing,
  keyInputs,
  accountId,
  onAccountId,
  isBusy,
  onEdit,
  onCancel,
  onKeyInput,
  onAddKey,
  onRemoveKey,
  onSave,
  onTest,
  onDelete,
}: {
  config: ApiKeyConfig;
  description: string;
  labels: Record<string, string>;
  saved?: SavedApiKey;
  isEditing: boolean;
  keyInputs: string[];
  accountId: string;
  onAccountId: (value: string) => void;
  isBusy: boolean;
  onEdit: () => void;
  onCancel: () => void;
  onKeyInput: (index: number, value: string) => void;
  onAddKey: () => void;
  onRemoveKey: (index: number) => void;
  onSave: () => void;
  onTest: () => void;
  onDelete: () => void;
}) {
  const [isDeleteConfirmOpen, setIsDeleteConfirmOpen] = useState(false);
  const [pendingRemoveKeyIndex, setPendingRemoveKeyIndex] = useState<number | null>(null);
  const status = getProviderDisplayStatus({ status: saved?.status, configured: Boolean(saved?.hasKey), isValid: saved?.isValid });

  return (
    <article data-api-provider={config.provider} className="relative rounded-md border border-border p-3 transition hover:border-primary/30">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate text-sm" title={description}>{config.name}</h3>
        </div>
        <div className="max-w-[55%] shrink-0"><ProviderStatusBadge status={status} labels={labels} text={status === 'ready' ? labels.keyConnectionValid : undefined} hint={status === 'ready' ? labels.keyConnectionValidHint : undefined} /></div>
      </div>

      {isEditing ? (
        <div className="mt-3 space-y-2">
          {config.provider === 'cloudflare' && (
            <label className="block text-xs text-muted-foreground">
              {labels.cloudflareAccountId}
              <input
                value={accountId}
                onChange={(event) => onAccountId(event.target.value)}
                placeholder={labels.cloudflareAccountId}
                autoComplete="off"
                spellCheck={false}
                maxLength={32}
                className="mt-1 h-9 w-full min-w-0 rounded-lg border border-border bg-card px-3 font-mono text-sm outline-none focus:ring-1 focus:ring-primary/10"
              />
            </label>
          )}
          {keyInputs.map((keyInput, index) => (
            <div key={`${config.provider}-${index}`} className="flex items-center gap-2">
              <input
                value={keyInput}
                onChange={(event) => onKeyInput(index, event.target.value)}
                type="password"
                aria-label={`${config.name} API key ${index + 1}`}
                placeholder={`${config.placeholder}${keyInputs.length > 1 ? ` · Key ${index + 1}` : ''}`}
                autoComplete="new-password"
                className="h-9 min-w-0 flex-1 rounded-lg border border-border bg-card px-3 text-sm font-mono outline-none transition focus:border-primary/40 focus:ring-1 focus:ring-primary/10"
                autoFocus={index === 0}
              />
              {keyInputs.length > 1 && (
                <button
                  type="button"
                  onClick={() => setPendingRemoveKeyIndex(index)}
                  className="flex h-9 w-9 flex-none items-center justify-center rounded-lg border border-rose-500/20 text-rose-500 transition hover:bg-rose-500/10"
                  title={labels.removeKey}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          ))}
          <button
            type="button"
            onClick={onAddKey}
            className="inline-flex h-9 w-full items-center justify-center gap-2 rounded-lg border border-dashed border-primary/35 bg-primary/5 text-sm font-semibold text-primary transition hover:bg-primary/10"
          >
            <Plus className="h-4 w-4" />
            {labels.addAnotherKey}
          </button>
          <div className="flex gap-2">
            <button type="button" onClick={onCancel} className="flex-1 rounded-lg border border-border px-3 py-1.5 text-sm font-medium transition hover:bg-muted">
              {labels.cancel}
            </button>
            <button
              type="button"
              onClick={onSave}
              disabled={isBusy || !keyInputs.some((value) => value.trim()) || (config.provider === 'cloudflare' && !/^[a-fA-F0-9]{32}$/.test(accountId.trim()))}
              className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isBusy && <Loader2 className="h-4 w-4 animate-spin" />}
              {labels.save}
            </button>
          </div>
        </div>
      ) : (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onEdit}
            disabled={isBusy}
            className="workspace-icon-button border border-border"
            title={saved?.hasKey ? labels.update : labels.addKey}
            aria-label={saved?.hasKey ? labels.update : labels.addKey}
          >
            <Pencil className="h-3.5 w-3.5" />
          </button>
          {saved?.hasKey && (
            <>
              <button
                type="button"
                onClick={onTest}
                disabled={isBusy}
                className="workspace-icon-button border border-border"
                title={labels.test}
                aria-label={labels.test}
              >
                {isBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <PlugZap className="h-3.5 w-3.5" />}
              </button>
              <button
                type="button"
                onClick={() => setIsDeleteConfirmOpen(true)}
                disabled={isBusy}
                className="rounded-lg border border-rose-500/20 px-3 py-1.5 text-rose-500 transition hover:bg-rose-500/10 disabled:opacity-60"
                title={labels.deleteKeyConfirmAction}
                aria-label={labels.deleteKeyConfirmAction}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </>
          )}
          {config.docsUrl && (
            <a
              href={config.docsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="rounded-lg border border-border px-3 py-1.5 text-muted-foreground transition hover:bg-muted hover:text-foreground"
              title={labels.openKeyDocs}
              aria-label={labels.openKeyDocs}
            >
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
        </div>
      )}
      <DeleteConfirmPopover
        open={isDeleteConfirmOpen}
        title={labels.deleteKeyConfirmTitle}
        description={labels.deleteKeyConfirmDescription}
        confirmLabel={labels.deleteKeyConfirmAction}
        cancelLabel={labels.cancel}
        busy={isBusy}
        onCancel={() => setIsDeleteConfirmOpen(false)}
        onConfirm={() => {
          setIsDeleteConfirmOpen(false);
          onDelete();
        }}
      />
      <DeleteConfirmPopover
        open={pendingRemoveKeyIndex !== null}
        title={labels.removeKeyInputConfirmTitle}
        description={labels.removeKeyInputConfirmDescription}
        confirmLabel={labels.removeKeyInputConfirmAction}
        cancelLabel={labels.cancel}
        busy={false}
        onCancel={() => setPendingRemoveKeyIndex(null)}
        onConfirm={() => {
          if (pendingRemoveKeyIndex !== null) onRemoveKey(pendingRemoveKeyIndex);
          setPendingRemoveKeyIndex(null);
        }}
      />
    </article>
  );
}

function DeleteConfirmPopover({
  open,
  title,
  description,
  confirmLabel,
  cancelLabel,
  busy,
  onCancel,
  onConfirm,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  cancelLabel: string;
  busy: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  if (!open) return null;

  return (
    <AlertDialog open={open} onOpenChange={(nextOpen) => !nextOpen && onCancel()}>
      <AlertDialogContent
        className="w-[calc(100vw-2rem)] max-w-sm rounded-xl p-5"
        onClick={(event) => event.stopPropagation()}
      >
        <AlertDialogHeader className="items-center text-center sm:text-center">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-destructive/10 text-destructive">
            <Trash2 className="h-4 w-4" />
          </div>
          <AlertDialogTitle className="text-base">{title}</AlertDialogTitle>
          <AlertDialogDescription className="max-w-xs text-center text-sm leading-relaxed">
            {description}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter className="mt-1 grid grid-cols-2 gap-2 sm:grid-cols-2">
          <AlertDialogCancel
            disabled={busy}
            onClick={onCancel}
            className="mt-0 h-9 w-full text-sm"
          >
            {cancelLabel}
          </AlertDialogCancel>
          <AlertDialogAction
            disabled={busy}
            onClick={onConfirm}
            className="h-9 w-full bg-destructive text-sm text-destructive-foreground hover:bg-destructive/90"
          >
            {busy && <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />}
            {confirmLabel}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

function AccountQuotaDialog({
  account,
  details,
  labels,
  isLoading,
  onClose,
}: {
  account: CloudCodeAccount;
  details: CloudCodeAccountDetails | null;
  labels: Record<string, string>;
  isLoading: boolean;
  onClose: () => void;
}) {
  return (
    <Dialog open onOpenChange={(open) => { if (!open) onClose(); }}>
      <DialogContent className="flex max-h-[82dvh] w-[calc(100%-24px)] max-w-2xl flex-col gap-0 overflow-hidden rounded-lg p-0">
        <header className="flex h-[52px] flex-none items-center gap-4 border-b border-border px-4 pr-12">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <Server className="h-4 w-4 text-primary" />
              <DialogTitle className="truncate text-sm font-normal">{labels.accountQuota}</DialogTitle>
            </div>
            <DialogDescription className="truncate text-xs text-muted-foreground">{account.email}</DialogDescription>
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto p-5">
          {isLoading ? (
            <div className="flex min-h-64 items-center justify-center">
              <Loader2 className="h-7 w-7 animate-spin text-primary" />
            </div>
          ) : details ? (
            <div className="space-y-5">
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <QuotaStat label={labels.totalRequests} value={details.totalRequests || 0} />
                <QuotaStat label={labels.today} value={details.dailyRequests || 0} />
                <QuotaStat label={labels.thisWeek} value={details.weeklyRequests || 0} />
                <QuotaStat
                  label={labels.successRate}
                  value={details.successRate == null ? labels.noRequestData : `${Math.round(details.successRate)}%`}
                  positive={details.successRate != null && details.successRate >= 90}
                />
              </div>

              <div>
                <h3 className="text-sm font-semibold">{labels.quotaByModel}</h3>
                <div className="mt-3 space-y-2">
                  {details.models.map((model) => {
                    const percentage = Math.max(0, Math.min(100, Number(model.percentage) || 0));
                    return (
                      <article key={model.name} className="rounded-xl border border-border bg-background/60 p-3">
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-semibold">{model.name}</p>
                            {model.resetTime && (
                              <p className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                                <Clock3 className="h-3.5 w-3.5" />
                                {labels.resetAt} {new Date(model.resetTime).toLocaleString()}
                              </p>
                            )}
                          </div>
                          <span className="text-sm font-bold text-primary">{percentage.toFixed(0)}%</span>
                        </div>
                        <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
                          <div
                            className={`h-full rounded-full transition-all ${
                              percentage <= 20
                                ? 'bg-rose-500'
                                : percentage <= 50
                                  ? 'bg-amber-500'
                                  : 'bg-emerald-500'
                            }`}
                            style={{ width: `${percentage}%` }}
                          />
                        </div>
                      </article>
                    );
                  })}
                  {details.models.length === 0 && (
                    <EmptyState text={labels.noQuotaData} />
                  )}
                </div>
              </div>

            </div>
          ) : null}
        </div>
      </DialogContent>
    </Dialog>
  );
}

function QuotaStat({
  label,
  value,
  positive,
}: {
  label: string;
  value: string | number;
  positive?: boolean;
}) {
  return (
    <div className="rounded-xl border border-border bg-background/60 p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className={`mt-1 text-lg font-bold ${positive ? 'text-emerald-500' : ''}`}>{value}</p>
    </div>
  );
}

function EmptyState({ text }: { text: string }) {
  return (
    <div className="rounded-xl border border-dashed border-border bg-background/50 p-6 text-center text-sm text-muted-foreground">
      {text}
    </div>
  );
}
