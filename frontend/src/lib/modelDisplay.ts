import type { AIModel } from '@/lib/api';

const providerSuffixes: Record<string, string> = {
  cloudcode: 'CloudCode',
  cloudflare: 'Cloudflare',
  stability: 'Stability AI',
  openrouter: 'OpenRouter',
  groq: 'Groq',
};

const cloudflareFreeTierModels = new Set([
  '@cf/qwen/qwen3-30b-a3b-fp8',
  '@cf/openai/gpt-oss-20b',
  '@cf/zai-org/glm-4.7-flash',
  '@cf/meta/llama-3.1-8b-instruct',
  '@cf/black-forest-labs/flux-1-schnell',
  '@cf/black-forest-labs/flux-2-klein-4b',
]);

export function getModelDisplayName(model: AIModel): string {
  const suffix = providerSuffixes[model.provider];
  return suffix && model.name.endsWith(` (${suffix})`)
    ? model.name.slice(0, -suffix.length - 3)
    : model.name;
}

export function getDisplayModels(models: AIModel[]): AIModel[] {
  return models.filter((model) =>
    !model.isAlias || !models.some((candidate) =>
      candidate.provider === model.provider && candidate.id === model.upstreamId
    )
  );
}

export function getSelectedModel(modelId: string, models: AIModel[]): AIModel | undefined {
  const selected = models.find((model) => model.id === modelId);
  return selected && (
    models.find((candidate) =>
      candidate.provider === selected.provider && candidate.id === selected.upstreamId
    ) ?? selected
  );
}

export function getSelectedModelName(modelId: string, models: AIModel[]): string {
  const selected = getSelectedModel(modelId, models);
  return selected ? getModelDisplayName(selected) : modelId;
}

export function getCapacityNotice(model: AIModel): 'quotaExhausted' | 'freeAllowanceExhausted' | 'freeTierAvailable' | 'accountLimit' | undefined {
  if (model.availabilityStatus === 'no_quota' || (model.quota === 0 && model.quotaKind === 'daily_requests')) return 'quotaExhausted';
  if (model.quota === 0 && model.quotaKind === 'free_allowance') return 'freeAllowanceExhausted';
  if (model.quota !== undefined || model.remainingCredits !== undefined) return undefined;
  if (model.available && (
    (model.provider === 'cloudflare' && cloudflareFreeTierModels.has(model.upstreamId))
    || model.provider === 'groq'
    || (model.provider === 'openrouter' && model.upstreamId === 'openrouter/free')
    || (model.provider === 'gemini' && model.upstreamId === 'gemini-3.6-flash')
  )) return 'freeTierAvailable';
  return 'accountLimit';
}
