import { useEffect, useMemo, useRef, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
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
  RefreshCw,
  Search,
  Server,
  Star,
  Trash2,
  XCircle,
  Zap,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { apiClient, type AIModel } from '@/lib/api';
import { QUERY_KEYS, queryClient } from '@/lib/queryClient';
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

type ModelFilter = 'all' | 'text' | 'image' | 'thinking';
type ApiKeyCategory = 'all' | 'text' | 'image';
type AccountAction = 'refresh' | 'default' | 'delete';

interface SavedApiKey {
  provider: string;
  hasKey: boolean;
  lastUpdated?: string;
  isValid?: boolean | null;
  status?: string;
  checkedAt?: string;
}

interface CloudCodeAccount {
  id: string;
  email: string;
  name?: string;
  isDefault?: boolean;
  isOwn?: boolean;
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
    | 'providerDeepSeekDesc'
    | 'providerHuggingFaceDesc'
    | 'providerStabilityDesc';
  placeholder: string;
  docsUrl?: string;
  category: 'text' | 'image';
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
    provider: 'deepseek',
    name: 'DeepSeek',
    descriptionKey: 'providerDeepSeekDesc',
    placeholder: 'sk-...',
    docsUrl: 'https://platform.deepseek.com/api_keys',
    category: 'text',
  },
  {
    provider: 'huggingface',
    name: 'Hugging Face',
    descriptionKey: 'providerHuggingFaceDesc',
    placeholder: 'hf_...',
    docsUrl: 'https://huggingface.co/settings/tokens',
    category: 'image',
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
  totalRequests: account.totalRequests ?? account.total_requests ?? 0,
  totalFailures: account.totalFailures ?? account.total_failures ?? 0,
  lastUsed: account.lastUsed ?? account.last_used,
  createdAt: account.createdAt ?? account.created_at,
});

export default function AIConfig() {
  const { t } = useI18n();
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

  const loadData = async (showLoader = false, refreshModels = false) => {
    const requestId = ++loadRequestIdRef.current;
    if (refreshModels) {
      await Promise.all([
        queryClient.cancelQueries({ queryKey: QUERY_KEYS.models() }),
        queryClient.cancelQueries({ queryKey: QUERY_KEYS.apiKeys() }),
      ]);
      if (requestId !== loadRequestIdRef.current) return false;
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
      }),
    ]);

    if (requestId !== loadRequestIdRef.current) return false;

    const [modelResult, , keyResult] = results;
    if (modelResult.status === 'fulfilled') setModels(modelResult.value);
    if (keyResult.status === 'fulfilled') setApiKeys(keyResult.value);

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

  const refreshAll = async () => {
    if (isRefreshing) return;
    setIsRefreshing(true);
    try {
      const result = await apiClient.refreshAllCloudCodeAccounts();
      const loaded = await loadData(false, true);
      if (result.failed > 0) {
        pushToast({
          type: result.success > 0 ? 'info' : 'error',
          message: labels.refreshPartial
            .replace('{success}', String(result.success))
            .replace('{failed}', String(result.failed)),
        });
      } else if (loaded) {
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
    return models
      .filter((model) => modelFilter === 'all' || model.type === modelFilter)
      .filter((model) => {
        if (!keyword) return true;
        return `${model.name} ${model.id} ${model.provider}`.toLowerCase().includes(keyword);
      })
      .sort((a, b) => {
        const aVerified = a.availabilityStatus ? a.availabilityStatus === 'available' : a.available;
        const bVerified = b.availabilityStatus ? b.availabilityStatus === 'available' : b.available;
        if (aVerified !== bVerified) return aVerified ? -1 : 1;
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
    ).filter((config) => apiKeyFilter === 'all' || config.category === apiKeyFilter);
  }, [apiKeyFilter, apiKeys, editingProvider]);

  const availableApiConfigs = useMemo(() => {
    const configuredProviders = new Set(
      apiKeys.filter((key) => key.hasKey).map((key) => key.provider),
    );
    return API_KEY_CONFIGS.filter((config) => !configuredProviders.has(config.provider));
  }, [apiKeys]);

  const stats = useMemo(() => {
    const availableModels = models.filter((model) => model.available).length;
    const configuredKeys = apiKeys.filter((key) => key.hasKey).length;
    const validKeys = apiKeys.filter((key) => key.isValid === true).length;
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

    setProviderBusy(provider, true);
    try {
      await apiClient.saveApiKey(provider, values.join(','));
      const result = await apiClient.testApiKey(provider);
      await loadData(false, true);
      setEditingProvider(null);
      setKeyInputs(['']);
      pushToast({
        type: result.status === 'no_quota' || result.status === 'check_failed' ? 'info' : result.valid ? 'success' : 'error',
        message: result.status === 'no_quota' || result.status === 'check_failed'
          ? labels[`modelStatus_${result.status}`]
          : result.valid
          ? labels.keysAdded.replace('{count}', String(values.length))
          : result.error || labels.keySavedButInvalid,
      });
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
      await loadData(false, true);
      pushToast({
        type: result.status === 'no_quota' || result.status === 'check_failed' ? 'info' : result.valid ? 'success' : 'error',
        message: result.status === 'no_quota' || result.status === 'check_failed'
          ? labels[`modelStatus_${result.status}`] : result.valid ? labels.keyValid : result.error || labels.keyInvalid,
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
          void loadData(false, true);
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
      await loadData(false);
      pushToast({ type: 'success', message: labels.accountRefreshed });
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
      await loadData(false);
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
      if (selectedAccount?.id === accountId) {
        accountDetailsRequestIdRef.current += 1;
        setSelectedAccount(null);
        setAccountDetails(null);
      }
      await loadData(false);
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

  const handleOpenAccountDetails = async (account: CloudCodeAccount) => {
    const requestId = ++accountDetailsRequestIdRef.current;
    setSelectedAccount(account);
    setAccountDetails(null);
    setIsLoadingAccountDetails(true);
    try {
      const details = await apiClient.getCloudCodeAccountDetails(account.id);
      if (requestId !== accountDetailsRequestIdRef.current) return;
      setAccountDetails({
        ...normalizeAccount(details),
        models: Array.isArray(details.models) ? details.models : [],
        quotas: details.quotas,
        successRate: details.successRate ?? details.success_rate,
        avgLatencyMs: details.avgLatencyMs ?? details.avg_latency_ms,
        dailyRequests: details.dailyRequests ?? details.daily_requests,
        weeklyRequests: details.weeklyRequests ?? details.weekly_requests,
      });
    } catch (error) {
      if (requestId !== accountDetailsRequestIdRef.current) return;
      pushToast({
        type: 'error',
        message: `${labels.quotaLoadFailed}: ${getErrorMessage(error)}`,
      });
      setSelectedAccount(null);
    } finally {
      if (requestId === accountDetailsRequestIdRef.current) {
        setIsLoadingAccountDetails(false);
      }
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-[calc(100vh-88px)] items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="flex min-h-0 min-w-0 flex-col gap-2 overflow-hidden xl:h-[calc(100vh-88px)]">
      <header className="flex flex-none items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="truncate text-xl font-bold">{labels.title}</h1>
          <p className="truncate text-xs text-muted-foreground">{labels.subtitle}</p>
        </div>
        <button
          type="button"
          onClick={refreshAll}
          disabled={isRefreshing}
          className="inline-flex h-9 shrink-0 items-center gap-2 rounded-lg border border-primary/25 bg-primary/10 px-3 text-sm font-semibold text-primary transition hover:bg-primary/15 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
          {labels.refresh}
        </button>
      </header>

      <main className="grid min-h-0 min-w-0 flex-1 grid-cols-[minmax(0,1fr)] gap-2 overflow-hidden xl:grid-cols-[minmax(0,1.25fr)_minmax(320px,0.8fr)_minmax(360px,0.95fr)]">
        <Panel
          icon={<LayersIcon />}
          title={labels.modelsSection}
          subtitle={`${stats.availableModels}/${models.length} ${labels.availableModels}`}
          action={
            <div className="flex w-full min-w-0 items-center gap-2 sm:w-auto">
              <div className="relative min-w-0 flex-1 sm:w-40 sm:flex-none xl:w-36 2xl:w-44">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <input
                  aria-label={labels.searchModels}
                  value={modelSearch}
                  onChange={(event) => setModelSearch(event.target.value)}
                  placeholder={labels.searchModels}
                  className="h-9 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm outline-none transition focus:border-primary/40 focus:ring-2 focus:ring-primary/10"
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
          <div className="space-y-2">
            {visibleModels.map((model) => (
              <ModelRow key={model.id} model={model} labels={labels} />
            ))}
            {visibleModels.length === 0 && <EmptyState text={labels.noModels} />}
          </div>
        </Panel>

        <Panel
          icon={<Server className="h-4 w-4" />}
          title={labels.cloudCodeSection}
          subtitle={`${accounts.length} ${labels.cloudCodeAccounts}`}
          action={
            <button
              type="button"
              onClick={handleStartOAuth}
              disabled={isStartingOAuth}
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
              />
            ))}
            {accounts.length === 0 && <EmptyState text={labels.noAccounts} />}
          </div>
        </Panel>

        <Panel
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
          <div className="space-y-2">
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
                  isBusy={busyProviders.has(config.provider)}
                  onEdit={() => {
                    setEditingProvider(config.provider);
                    setKeyInputs(['']);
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
          </div>
        </Panel>
      </main>

      {selectedAccount && (
        <AccountQuotaDialog
          account={selectedAccount}
          details={accountDetails}
          labels={labels}
          isLoading={isLoadingAccountDetails}
          onClose={() => {
            accountDetailsRequestIdRef.current += 1;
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

function Panel({
  icon,
  title,
  subtitle,
  action,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-border bg-card">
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

function ModelRow({ model, labels }: { model: AIModel; labels: Record<string, string> }) {
  const status = model.availabilityStatus || (model.available ? 'available' : 'check_failed');
  const statusLabel = labels[`modelStatus_${status}`] || labels.modelStatus_check_failed;
  const typeIcon =
    model.type === 'image' ? <Image className="h-3.5 w-3.5" /> : model.type === 'thinking' ? <Zap className="h-3.5 w-3.5" /> : <MessageSquare className="h-3.5 w-3.5" />;
  const typeLabel =
    model.type === 'image'
      ? labels.filterImage
      : model.type === 'thinking'
        ? labels.filterThinking
        : labels.filterText;

  return (
    <article className="rounded-xl border border-border bg-background/60 p-3 transition hover:border-primary/30">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <h3 className="truncate text-sm font-semibold">{model.name}</h3>
            <span
              className={`inline-flex flex-none items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                status === 'available' || status === 'key_verified'
                  ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-500'
                  : status === 'check_failed' || status === 'configured_unverified'
                    ? 'border-amber-500/20 bg-amber-500/10 text-amber-500'
                    : 'border-rose-500/20 bg-rose-500/10 text-rose-500'
              }`}
            >
              {status === 'available' || status === 'key_verified'
                ? <CheckCircle2 className="h-3 w-3" />
                : status === 'check_failed' || status === 'configured_unverified'
                  ? <CircleHelp className="h-3 w-3" />
                  : <XCircle className="h-3 w-3" />}
              {model.provider === 'cloudcode' && status === 'available' ? labels.cloudcodeQuotaAvailable : statusLabel}
            </span>
          </div>
          <p className="mt-1 truncate text-xs text-muted-foreground">{model.id}</p>
          {model.isAlias && (
            <p className="mt-1 break-all text-xs text-muted-foreground">
              {labels.modelAliasTarget}: {model.upstreamId}
            </p>
          )}
        </div>
        <span className="inline-flex flex-none items-center gap-1 rounded-lg border border-border bg-muted px-2 py-1 text-xs text-muted-foreground">
          {typeIcon}
          {typeLabel}
        </span>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <span className="rounded-full bg-muted px-2 py-1">{model.provider}</span>
        <span title={labels.modelCatalogSourceHint}>{labels[`modelSource_${model.catalogSource || 'supported_catalog'}`]}</span>
        {model.quota !== undefined && <span>{labels.quota} {model.quota}%</span>}
        {model.provider === 'cloudcode' && <span>{model.accessStatus === 'temporarily_denied' ? labels.cloudcodeAccessDenied : model.accessStatus === 'verified_recently' ? labels.cloudcodeAccessVerified : labels.cloudcodeAccessUnverified}</span>}
      </div>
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
}: {
  account: CloudCodeAccount;
  labels: Record<string, string>;
  busyAction?: AccountAction;
  onViewQuota: () => void;
  onRefresh: () => void;
  onSetDefault: () => void;
  onRemove: () => void;
}) {
  const [isDeleteConfirmOpen, setIsDeleteConfirmOpen] = useState(false);
  const busy = Boolean(busyAction);

  return (
    <article
      role="button"
      tabIndex={0}
      aria-busy={busy}
      onClick={() => {
        if (!busy && !isDeleteConfirmOpen) onViewQuota();
      }}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          if (!busy && !isDeleteConfirmOpen) onViewQuota();
        }
      }}
      className={`relative cursor-pointer overflow-hidden rounded-xl border bg-background/60 p-3 transition focus:outline-none focus:ring-2 focus:ring-primary/20 ${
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
            disabled={busy}
            className="rounded-lg p-2 text-muted-foreground transition hover:bg-rose-500/10 hover:text-rose-500 disabled:opacity-60"
            title={labels.deleteAccount}
            aria-label={labels.deleteAccount}
          >
            {busyAction === 'delete' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
          </button>
        </div>
      </div>
      <DeleteConfirmPopover
        open={isDeleteConfirmOpen}
        title={labels.deleteAccountConfirmTitle}
        description={labels.deleteAccountConfirmDescription}
        confirmLabel={labels.deleteAccountConfirmAction}
        cancelLabel={labels.cancel}
        busy={busy}
        onCancel={() => setIsDeleteConfirmOpen(false)}
        onConfirm={() => {
          setIsDeleteConfirmOpen(false);
          onRemove();
        }}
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
  const probeStatus = saved?.status;
  const status = !saved?.hasKey
    ? labels.notConfigured
    : probeStatus === 'no_quota' || probeStatus === 'check_failed' || probeStatus === 'invalid_key'
      ? labels[`modelStatus_${probeStatus}`]
    : saved.isValid === true
      ? labels.modelStatus_key_verified
      : saved.isValid === false
        ? labels.error
        : labels.saved;
  const statusClass = !saved?.hasKey
    ? 'border-border bg-muted text-muted-foreground'
    : probeStatus === 'no_quota' || probeStatus === 'check_failed'
      ? 'border-amber-500/20 bg-amber-500/10 text-amber-500'
    : saved.isValid === true
      ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-500'
      : saved.isValid === false
        ? 'border-rose-500/20 bg-rose-500/10 text-rose-500'
        : 'border-amber-500/20 bg-amber-500/10 text-amber-500';

  return (
    <article className="relative overflow-hidden rounded-xl border border-border bg-background/60 p-3 transition hover:border-primary/30">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate text-sm font-semibold">{config.name}</h3>
          <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{description}</p>
          {saved?.isValid === true && probeStatus === 'no_quota' && (
            <p className="mt-1 text-xs text-muted-foreground">{labels.modelStatus_key_verified}</p>
          )}
        </div>
        <span className={`max-w-[55%] rounded-full border px-2 py-1 text-[11px] font-medium ${statusClass}`}>{status}</span>
      </div>

      {isEditing ? (
        <div className="mt-3 space-y-2">
          {keyInputs.map((keyInput, index) => (
            <div key={`${config.provider}-${index}`} className="flex items-center gap-2">
              <input
                value={keyInput}
                onChange={(event) => onKeyInput(index, event.target.value)}
                type="password"
                placeholder={`${config.placeholder}${keyInputs.length > 1 ? ` · Key ${index + 1}` : ''}`}
                autoComplete="new-password"
                className="h-9 min-w-0 flex-1 rounded-lg border border-border bg-card px-3 text-sm font-mono outline-none transition focus:border-primary/40 focus:ring-2 focus:ring-primary/10"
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
              disabled={isBusy || !keyInputs.some((value) => value.trim())}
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
            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:opacity-60"
          >
            <Plus className="h-4 w-4" />
            {saved?.hasKey ? labels.update : labels.addKey}
          </button>
          {saved?.hasKey && (
            <>
              <button
                type="button"
                onClick={onTest}
                disabled={isBusy}
                className="rounded-lg border border-border px-3 py-1.5 text-sm font-medium transition hover:bg-muted disabled:opacity-60"
              >
                {isBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : labels.test}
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
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.currentTarget === event.target) onClose();
      }}
    >
      <section className="flex max-h-[82vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-border bg-card shadow-2xl">
        <header className="flex flex-none items-start justify-between gap-4 border-b border-border px-5 py-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <Server className="h-4 w-4 text-primary" />
              <h2 className="truncate text-base font-semibold">{labels.accountQuota}</h2>
            </div>
            <p className="mt-1 truncate text-sm text-muted-foreground">{account.email}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-muted-foreground transition hover:bg-muted hover:text-foreground"
            aria-label={labels.close}
          >
            <XCircle className="h-5 w-5" />
          </button>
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
                  value={`${Math.round(details.successRate ?? 100)}%`}
                  positive={(details.successRate ?? 100) >= 90}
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
      </section>
    </div>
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
