export type AISurface = 'chat' | 'agent' | 'group' | 'notebook';
export type AdapterReadiness = 'connected' | 'bounded' | 'separate_workflow' | 'not_connected';
export interface SurfaceCapabilityCatalog {
  version: string;
  scope: 'adapter_readiness';
  authorization_evaluated: false;
  surfaces: Record<AISurface, { vision: AdapterReadiness; image_generation: AdapterReadiness }>;
}

export function composerMediaConnected(catalog: SurfaceCapabilityCatalog | undefined, surface: AISurface | null,
  capability: 'vision' | 'image_generation'): boolean {
  // Readiness only; request authorization and model suitability stay server-owned.
  return Boolean(surface && catalog?.version === 'surface-capabilities:v1'
    && catalog.scope === 'adapter_readiness' && catalog.authorization_evaluated === false
    && catalog.surfaces?.[surface]?.[capability] === 'connected');
}

export function composerMediaAllowed(catalog: SurfaceCapabilityCatalog | undefined, surface: AISurface | null,
  capability: 'vision' | 'image_generation', recipientGrants?: readonly string[]): boolean {
  if (!composerMediaConnected(catalog, surface, capability)) return false;
  if (surface === 'chat') return true;
  if (surface !== 'agent' && surface !== 'group') return false;
  return Boolean(recipientGrants?.includes(capability === 'vision' ? 'analyze_attached_image:v1' : 'generate_image:v1'));
}

export function editableImageAttachment(value: string | undefined): { data: string; mimeType: string; preview: string } | null {
  if (!value || value.length > 14 * 1024 * 1024) return null;
  const match = /^data:(image\/(?:png|jpeg|webp|gif));base64,([A-Za-z0-9+/]+={0,2})$/.exec(value);
  if (!match) return null;
  return { data: match[2], mimeType: match[1], preview: value };
}
