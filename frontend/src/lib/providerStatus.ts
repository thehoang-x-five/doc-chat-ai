export type ProviderDisplayStatus = 'ready' | 'unconfigured' | 'limited' | 'unavailable' | 'unverified';

export interface ProviderStatusInput {
  status?: string;
  available?: boolean;
  isValid?: boolean | null;
  configured?: boolean;
  accessStatus?: string;
}

export function getProviderDisplayStatus(input: ProviderStatusInput): ProviderDisplayStatus {
  if (input.configured === false || ['missing_key', 'missing_configuration', 'no_account'].includes(input.status || '')) {
    return 'unconfigured';
  }
  if (input.accessStatus === 'temporarily_denied') return 'unavailable';
  if (['no_quota', 'rate_limited', 'payment_required'].includes(input.status || '')) return 'limited';
  if (['invalid_key', 'account_disabled', 'model_access_denied', 'model_not_listed', 'upstream_unavailable', 'unsupported_provider'].includes(input.status || '')) {
    return 'unavailable';
  }
  if (['check_failed', 'configured_unverified', 'listed_unverified'].includes(input.status || '')) return 'unverified';
  if (['available', 'listed', 'key_verified'].includes(input.status || '')) return 'ready';
  if (input.status) return 'unverified';
  if (input.isValid === false) return 'unavailable';
  if (input.available === true || input.isValid === true) return 'ready';
  return 'unverified';
}
