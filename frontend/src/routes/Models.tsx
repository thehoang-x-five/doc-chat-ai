import { useEffect, useMemo, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  Image,
  KeyRound,
  Loader2,
  RefreshCw,
  Server,
  Sparkles,
  Type,
  XCircle,
  Zap,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { apiClient, type AIModel, type ProviderHealth } from '@/lib/api';
import type { AppOutletContext } from '@/App';

interface CloudCodeStats {
  totalAccounts: number;
  avgClaudeQuota: number;
  avgGeminiQuota: number;
  avgGeminiImageQuota: number;
  lowQuotaAccounts: number;
}

type ModelFilter = 'all' | 'text' | 'image' | 'thinking';

const getErrorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error));

export default function Models() {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const [models, setModels] = useState<AIModel[]>([]);
  const [providers, setProviders] = useState<ProviderHealth[]>([]);
  const [cloudCodeStats, setCloudCodeStats] = useState<CloudCodeStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [filter, setFilter] = useState<ModelFilter>('all');

  const filterLabels: Record<ModelFilter, string> = useMemo(
    () => ({
      all: t.models?.filterAll || 'All',
      text: t.models?.filterText || 'Text',
      image: t.models?.filterImage || 'Image',
      thinking: t.models?.filterThinking || 'Thinking',
    }),
    [t.models]
  );

  const loadData = async (showLoader = false, reportError = true) => {
    if (showLoader) setIsLoading(true);
    try {
      const [modelsData, providersData, statsData] = await Promise.all([
        apiClient.getModels(),
        apiClient.getProviderHealth(),
        apiClient.getCloudCodeStatistics(),
      ]);
      setModels(modelsData);
      setProviders(providersData);
      setCloudCodeStats(statsData);
      return true;
    } catch (error) {
      console.error('Failed to load AI model data:', error);
      if (reportError) {
        pushToast({
          type: 'error',
          message: `${t.models?.loadFailed || 'Failed to load AI model data'}: ${getErrorMessage(error)}`,
        });
      }
      return false;
    } finally {
      if (showLoader) setIsLoading(false);
    }
  };

  useEffect(() => {
    void loadData(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    try {
      await apiClient.refreshAllCloudCodeAccounts();
      const loaded = await loadData(false, false);
      if (!loaded) {
        throw new Error(t.models?.loadFailed || 'Failed to load AI model data');
      }
      pushToast({
        type: 'success',
        message: t.models?.refreshSuccess || 'AI model quotas refreshed',
      });
    } catch (error) {
      console.error('Refresh failed:', error);
      pushToast({
        type: 'error',
        message: `${t.models?.refreshFailed || 'Failed to refresh quotas'}: ${getErrorMessage(error)}`,
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  const filteredModels = useMemo(
    () => models.filter((model) => filter === 'all' || model.type === filter),
    [filter, models]
  );

  const onlineProviders = providers.filter((provider) => provider.available).length;

  const getQuotaColor = (quota: number) => {
    if (quota >= 70) return { text: 'text-emerald-500', bg: 'bg-emerald-500' };
    if (quota >= 30) return { text: 'text-amber-500', bg: 'bg-amber-500' };
    return { text: 'text-rose-500', bg: 'bg-rose-500' };
  };

  const getModelTypeStyle = (type: AIModel['type']) => {
    if (type === 'image') return 'bg-violet-500/10 text-violet-400 border-violet-500/20';
    if (type === 'thinking') return 'bg-sky-500/10 text-sky-400 border-sky-500/20';
    return 'bg-muted text-muted-foreground border-border';
  };

  const getModelTypeIcon = (type: AIModel['type']) => {
    if (type === 'image') return <Image className="h-3.5 w-3.5" />;
    if (type === 'thinking') return <Brain className="h-3.5 w-3.5" />;
    return <Type className="h-3.5 w-3.5" />;
  };

  const getAccessLabel = (model: AIModel) => {
    if (!model.available) {
      return model.provider === 'cloudcode'
        ? t.models?.noAccount || 'No Account'
        : t.models?.needKey || 'Need Key';
    }
    if (model.provider === 'pollinations') return t.models?.free || 'Free';
    if (model.provider === 'cloudcode') return t.models?.viaAccount || 'Via Account';
    if (model.provider === 'ollama') return t.models?.unlimitedLocal || 'Local';
    return t.models?.freeTier || 'Free Tier';
  };

  const getAccessTitle = (model: AIModel) => {
    if (!model.available) {
      return model.provider === 'cloudcode'
        ? t.models?.noCloudCode || 'No Cloud Code accounts configured'
        : t.models?.apiKeyRequired || 'API key or local provider is not available';
    }
    if (model.provider === 'ollama') return t.models?.localProviderHint || 'Runs locally on your machine';
    if (model.provider === 'cloudcode') return t.models?.cloudCodeHint || 'Uses available Cloud Code accounts';
    return t.models?.freeTierHint || 'Uses the provider free tier or configured API key';
  };

  const imageProviders = [
    {
      name: 'Together.ai',
      model: 'FLUX.1',
      rank: '#1',
      available: models.some((model) => model.id === 'flux-schnell' && model.available),
      desc: '60 req/min',
    },
    {
      name: 'Pollinations',
      model: 'FLUX',
      rank: '#2',
      available: true,
      desc: t.models?.free || 'Free',
    },
    {
      name: 'Hugging Face',
      model: 'SDXL',
      rank: '#3',
      available: models.some((model) => model.id === 'sdxl' && model.available),
      desc: t.models?.freeTier || 'Free Tier',
    },
    {
      name: 'Cloud Code',
      model: 'Imagen-3',
      rank: '#4',
      available: models.some((model) => model.id === 'imagen-3' && model.available),
      desc: t.models?.viaAccount || 'Via Account',
    },
    {
      name: 'Stability',
      model: 'SD v1.6',
      rank: '#5',
      available: models.some((model) => model.id === 'stable-diffusion' && model.available),
      desc: '25 credits',
    },
    {
      name: 'Gemini',
      model: 'Gemini 2.0',
      rank: '#6',
      available: models.some((model) => model.id === 'gemini-2.0-flash-img' && model.available),
      desc: '50 img/day',
    },
  ];

  if (isLoading) {
    return (
      <div className="flex min-h-[420px] items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight">{t.models?.title || 'AI Models'}</h1>
          <p className="text-xs text-muted-foreground">
            {t.models?.subtitle || 'Monitor available AI models and providers'}
          </p>
        </div>
        <button
          onClick={handleRefresh}
          disabled={isRefreshing}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-primary/25 bg-primary/10 px-3 py-2 text-sm font-semibold text-primary transition hover:bg-primary/15 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
          {isRefreshing ? t.common?.processing || 'Refreshing...' : t.models?.refresh || 'Refresh Quota'}
        </button>
      </div>

      <div className="grid items-stretch gap-3 xl:grid-cols-[1fr_1fr]">
        <div className="flex h-[238px] flex-col rounded-xl border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <div className="flex items-center gap-2">
              <Server className="h-4 w-4 text-primary" />
              <h2 className="text-sm font-semibold">{t.models?.providerHealth || 'Provider Status'}</h2>
            </div>
            <span className="text-xs text-muted-foreground">
              {onlineProviders}/{providers.length} {t.models?.providers || 'providers'} {t.models?.online || 'online'}
            </span>
          </div>
          <div className="grid min-h-0 flex-1 gap-2 overflow-y-auto p-3 sm:grid-cols-2">
            {providers.length === 0 ? (
              <div className="col-span-full rounded-lg border border-dashed border-border bg-background/60 p-6 text-center text-sm text-muted-foreground">
                {t.models?.noProviders || 'No provider health data available'}
              </div>
            ) : (
              providers.map((provider, index) => (
                <div
                  key={`${provider.name}-${index}`}
                  className="flex items-center gap-2.5 rounded-lg border border-border bg-background p-2.5 transition hover:border-primary/30 hover:bg-primary/5"
                >
                  {provider.available ? (
                    <CheckCircle2 className="h-4 w-4 flex-shrink-0 text-emerald-500" />
                  ) : (
                    <XCircle className="h-4 w-4 flex-shrink-0 text-rose-500" />
                  )}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{provider.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {provider.available
                        ? `${provider.responseTimeMs ?? 0}ms`
                        : t.models?.unavailable || 'Unavailable'}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="flex h-[238px] flex-col rounded-xl border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" />
              <h2 className="text-sm font-semibold">{t.models?.cloudCodeStats || 'Cloud Code Statistics'}</h2>
            </div>
            <span className="text-xs text-muted-foreground">
              {cloudCodeStats ? `${cloudCodeStats.totalAccounts} ${t.models?.accounts || 'accounts'}` : '-'}
            </span>
          </div>
          {cloudCodeStats ? (
            <div className="grid min-h-0 flex-1 gap-2 overflow-y-auto p-3 sm:grid-cols-2">
              {[
                { label: t.models?.avgClaude || 'Avg Claude Quota', value: cloudCodeStats.avgClaudeQuota },
                { label: t.models?.avgGemini || 'Avg Gemini Quota', value: cloudCodeStats.avgGeminiQuota },
                { label: t.models?.avgGeminiImage || 'Avg Gemini Image', value: cloudCodeStats.avgGeminiImageQuota },
              ].map((item) => {
                const color = getQuotaColor(item.value);
                return (
                  <div key={item.label} className="rounded-lg border border-border bg-background p-3">
                    <div className="mb-2 flex items-center justify-between gap-3">
                      <p className="text-xs text-muted-foreground">{item.label}</p>
                      <p className={`text-sm font-semibold ${color.text}`}>{item.value.toFixed(0)}%</p>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                      <div className={`h-full rounded-full ${color.bg}`} style={{ width: `${item.value}%` }} />
                    </div>
                  </div>
                );
              })}
              <div className="rounded-lg border border-border bg-background p-3">
                <div className="mb-2 flex items-center justify-between gap-3">
                  <p className="text-xs text-muted-foreground">{t.models?.lowQuota || 'Low Quota'} (&lt;20%)</p>
                  <p
                    className={`text-sm font-semibold ${
                      cloudCodeStats.lowQuotaAccounts > 0 ? 'text-rose-500' : 'text-emerald-500'
                    }`}
                  >
                    {cloudCodeStats.lowQuotaAccounts}
                  </p>
                </div>
                <p className="text-xs text-muted-foreground">{t.models?.quotaLowNote || 'Accounts that need attention'}</p>
              </div>
            </div>
          ) : (
            <div className="p-6 text-center text-muted-foreground">
              <p className="text-sm">{t.models?.noCloudCode || 'No Cloud Code accounts configured'}</p>
              <p className="mt-1 text-xs">{t.models?.addCloudCode || 'Add accounts in Settings -> Cloud Code'}</p>
            </div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <div className="flex items-center gap-2">
            <Image className="h-4 w-4 text-primary" />
            <h2 className="text-sm font-semibold">{t.models?.imageGenProviders || 'Image Generation'}</h2>
          </div>
          <span className="text-xs text-muted-foreground">{t.models?.rankedByQuality || 'Ranked by quality'}</span>
        </div>
        <div className="grid gap-2 p-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {imageProviders.map((provider) => (
            <div
              key={provider.name}
              className="flex items-center gap-2 rounded-lg border border-border bg-background p-2.5 transition hover:border-primary/30 hover:bg-primary/5"
            >
              <span className="flex h-6 w-7 flex-shrink-0 items-center justify-center rounded-md bg-primary/10 text-[11px] font-semibold text-primary">
                {provider.rank}
              </span>
              <span
                className={`h-2 w-2 flex-shrink-0 rounded-full ${provider.available ? 'bg-emerald-500' : 'bg-rose-500'}`}
              />
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold">{provider.name}</p>
                <p className="truncate text-[11px] text-muted-foreground">
                  {provider.model} - {provider.desc}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card">
        <div className="flex flex-col gap-3 border-b border-border px-4 py-3 md:flex-row md:items-center md:justify-between">
          <h2 className="text-sm font-semibold">{t.models?.allModels || 'All Models'}</h2>
          <div className="flex flex-wrap gap-1.5">
            {(['all', 'text', 'image', 'thinking'] as const).map((item) => (
              <button
                key={item}
                onClick={() => setFilter(item)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                  filter === item
                    ? 'border-primary/25 bg-primary/10 text-primary'
                    : 'border-border bg-background text-muted-foreground hover:border-primary/20 hover:bg-primary/5 hover:text-foreground'
                }`}
              >
                {filterLabels[item]}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-muted/30 text-left text-xs text-muted-foreground">
                <th className="px-4 py-3 font-medium">{t.models?.model || 'Model'}</th>
                <th className="px-4 py-3 font-medium">{t.models?.provider || 'Provider'}</th>
                <th className="px-4 py-3 font-medium">{t.models?.type || 'Type'}</th>
                <th className="px-4 py-3 font-medium">{t.models?.status || 'Status'}</th>
                <th className="px-4 py-3 font-medium">{t.models?.quota || 'Quota'}</th>
              </tr>
            </thead>
            <tbody className="text-sm">
              {filteredModels.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-sm text-muted-foreground">
                    {t.models?.noModelsFound || 'No models found for this filter'}
                  </td>
                </tr>
              ) : (
                filteredModels.map((model) => (
                  <tr key={model.id} className="border-b border-border transition last:border-0 hover:bg-primary/5">
                    <td className="px-4 py-3">
                      <p className="font-medium">{model.name}</p>
                      <p className="text-xs text-muted-foreground">{model.id}</p>
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-background px-2 py-1 text-xs text-muted-foreground">
                        <Zap className="h-3 w-3" />
                        {model.provider}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-1 text-xs ${getModelTypeStyle(
                          model.type
                        )}`}
                      >
                        {getModelTypeIcon(model.type)}
                        {filterLabels[model.type]}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-1 text-xs ${
                          model.available
                            ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-500'
                            : 'border-rose-500/20 bg-rose-500/10 text-rose-500'
                        }`}
                      >
                        {model.available ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                        {model.available ? t.models?.available || 'Available' : t.models?.unavailable || 'Unavailable'}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {model.quota !== undefined && model.quota !== null ? (
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 w-20 overflow-hidden rounded-full bg-muted">
                            <div className={`h-full ${getQuotaColor(model.quota).bg}`} style={{ width: `${model.quota}%` }} />
                          </div>
                          <span className="text-xs font-medium">{model.quota}%</span>
                        </div>
                      ) : (
                        <span
                          className={`inline-flex cursor-help items-center gap-1.5 rounded-full border px-2 py-1 text-xs ${
                            model.available
                              ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-500'
                              : 'border-border bg-muted text-muted-foreground'
                          }`}
                          title={getAccessTitle(model)}
                        >
                          {model.available ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
                          {model.provider === 'cloudcode' && model.available ? <KeyRound className="h-3.5 w-3.5" /> : null}
                          {getAccessLabel(model)}
                        </span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
