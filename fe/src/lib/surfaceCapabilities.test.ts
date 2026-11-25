import assert from 'node:assert/strict';
import test from 'node:test';
import { composerMediaAllowed, composerMediaConnected, editableImageAttachment, type SurfaceCapabilityCatalog } from './surfaceCapabilities.ts';

const catalog: SurfaceCapabilityCatalog = {
  version: 'surface-capabilities:v1', scope: 'adapter_readiness', authorization_evaluated: false,
  surfaces: {
    chat: { vision: 'connected', image_generation: 'connected' },
    agent: { vision: 'not_connected', image_generation: 'not_connected' },
    group: { vision: 'not_connected', image_generation: 'not_connected' },
    notebook: { vision: 'not_connected', image_generation: 'not_connected' },
  },
};

test('editing retains only a bounded stored raster data URL, never a remote fetch or generated image list', () => {
  assert.deepEqual(editableImageAttachment('data:image/png;base64,YQ=='),
    { data: 'YQ==', mimeType: 'image/png', preview: 'data:image/png;base64,YQ==' });
  for (const value of [undefined, 'https://example.test/private.png', '["data:image/png;base64,YQ=="]',
    'data:image/svg+xml;base64,YQ==', 'data:image/png;base64,invalid!', 'a'.repeat(14 * 1024 * 1024 + 1)]) {
    assert.equal(editableImageAttachment(value), null);
  }
});

test('composer media follows actual adapter readiness, not matching menu labels', () => {
  assert.equal(composerMediaConnected(catalog, 'chat', 'vision'), true);
  for (const surface of ['agent', 'group', 'notebook'] as const) assert.equal(composerMediaConnected(catalog, surface, 'vision'), false);
});

test('unknown surface, missing catalog and incompatible contract fail closed', () => {
  assert.equal(composerMediaConnected(undefined, 'chat', 'vision'), false);
  assert.equal(composerMediaConnected(catalog, null, 'vision'), false);
  assert.equal(composerMediaConnected({ ...catalog, version: 'future' }, 'chat', 'vision'), false);
  assert.equal(composerMediaConnected({ ...catalog, authorization_evaluated: true } as unknown as SurfaceCapabilityCatalog, 'chat', 'vision'), false);
});

test('separate or bounded execution is not a connected composer media adapter', () => {
  for (const readiness of ['bounded', 'separate_workflow', 'not_connected'] as const) {
    assert.equal(composerMediaConnected({ ...catalog, surfaces: { ...catalog.surfaces,
      chat: { vision: 'connected', image_generation: readiness },
    } }, 'chat', 'image_generation'), false);
    assert.equal(composerMediaConnected({ ...catalog, surfaces: { ...catalog.surfaces,
      chat: { vision: 'connected', image_generation: readiness },
    } }, 'chat', 'vision'), true);
  }
});

test('actor media requires the actual recipient grant, not a connected adapter or peer rights', () => {
  const connected: SurfaceCapabilityCatalog = { ...catalog, surfaces: { ...catalog.surfaces,
    agent: { vision: 'connected', image_generation: 'connected' },
    group: { vision: 'connected', image_generation: 'connected' },
  } };
  for (const surface of ['agent', 'group'] as const) {
    assert.equal(composerMediaAllowed(connected, surface, 'vision'), false);
    assert.equal(composerMediaAllowed(connected, surface, 'vision', []), false);
    assert.equal(composerMediaAllowed(connected, surface, 'vision', ['generate_image:v1']), false);
    assert.equal(composerMediaAllowed(connected, surface, 'vision', ['analyze_attached_image:v1']), true);
    assert.equal(composerMediaAllowed(connected, surface, 'image_generation', ['analyze_attached_image:v1']), false);
    assert.equal(composerMediaAllowed(connected, surface, 'image_generation', ['generate_image:v1']), true);
  }
  assert.equal(composerMediaAllowed(catalog, 'chat', 'image_generation'), true);
  assert.equal(composerMediaAllowed(catalog, 'notebook', 'vision', ['analyze_attached_image:v1']), false);
});
