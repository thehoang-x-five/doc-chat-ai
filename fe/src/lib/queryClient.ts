import { QueryClient } from '@tanstack/react-query';

// Query keys factory for type-safe cache key management
export const QUERY_KEYS = {
    workspaces: () => ['workspaces'] as const,
    workspaceMembers: (workspaceId: string) => ['workspaces', workspaceId, 'members'] as const,
    workspaceOverview: (workspaceId: string) => ['workspaces', workspaceId, 'overview'] as const,
    dashboard: (workspaceId: string) => ['dashboard', workspaceId] as const,
    learningAnalytics: (workspaceId: string) => ['learning-analytics', workspaceId] as const,
    adminUsers: (query: string, role: string, includeInactive: boolean, offset: number) =>
        ['admin', 'users', query, role, includeInactive, offset] as const,
    adminUserWorkspaces: (userId: string) => ['admin', 'users', userId, 'workspaces'] as const,
    conversations: (workspaceId: string, includeArchived: boolean = false) =>
        ['conversations', workspaceId, includeArchived, 'bounded-v1'] as const,
    messages: (conversationId: string) => ['messages', conversationId] as const,
    conversation: (conversationId: string) => ['conversation', conversationId] as const,
    transformations: (workspaceId: string) => ['transformations', workspaceId] as const,
    documents: (workspaceId: string, includeArchived: boolean = false) => ['documents', workspaceId, includeArchived] as const,
    models: () => ['ai-models'] as const,
    cloudCodeAccounts: () => ['ai-config', 'cloudcode-accounts'] as const,
    apiKeys: () => ['ai-config', 'api-keys'] as const,
    memoryFacts: (workspaceId: string, entityId: string, memoryType: string = 'all') =>
        ['memory', 'facts', workspaceId, entityId, memoryType] as const,
    memoryGraph: (workspaceId: string, entityId: string, memoryType: string = 'all') =>
        ['memory', 'graph', workspaceId, entityId, memoryType] as const,
    memoryStats: (workspaceId: string, entityId: string, memoryType: string = 'all', timezoneOffset = 0) =>
        ['memory', 'stats', workspaceId, entityId, memoryType, timezoneOffset] as const,
};

type ToolOutcome = { tool?: string; outcome?: string; result?: { error_code?: string } };
export const WORKSPACE_DATA_CHANGED_EVENT = 'workspace-data-changed';

/** Invalidate cross-page data created by a successful chat tool call. */
export function invalidateToolSideEffects(workspaceId: string, toolCalls?: ToolOutcome[]) {
    if (!workspaceId || !toolCalls?.length) return;
    const createdStudyRun = toolCalls.some((call) =>
        call.tool === 'create_study_artifact'
        && call.outcome !== 'error'
        && !call.result?.error_code
    );
    if (createdStudyRun) {
        void queryClient.invalidateQueries({
            queryKey: QUERY_KEYS.transformations(workspaceId),
            exact: true,
        });
        if (typeof window !== 'undefined') {
            window.dispatchEvent(new CustomEvent(WORKSPACE_DATA_CHANGED_EVENT, {
                detail: { workspaceId, domains: ['transformations'] },
            }));
        }
    }
}

// Create query client with optimized caching settings
export const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            // Cached data paints immediately; route mounts still revalidate below.
            staleTime: 5 * 60 * 1000,
            // Keep cached data for 30 minutes even if component unmounts
            gcTime: 30 * 60 * 1000,
            // Show cached data while revalidating in background
            refetchOnWindowFocus: false,
            // Paint cached data immediately, then reconcile it with the backend
            // whenever a route mounts again. Navigation never requires F5.
            refetchOnMount: 'always',
            refetchOnReconnect: true,
            // Don't retry failed queries aggressively
            retry: 1,
        },
    },
});
