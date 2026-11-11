export function isResourceUnavailable(error: unknown): boolean {
  if (!error || typeof error !== 'object' || !('status' in error)) return false;
  return [401, 403, 404, 410].includes(Number(error.status));
}
