import { QueryClient } from '@tanstack/react-query';

// Query keys factory for type-safe cache key management
export const QUERY_KEYS = {
    conversations: (workspaceId: string, includeArchived: boolean = false) => ['conversations', workspaceId, includeArchived] as const,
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

// Create query client with optimized caching settings
export const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            // Data is considered fresh for 5 minutes - no refetch during this time
            staleTime: 5 * 60 * 1000,
            // Keep cached data for 30 minutes even if component unmounts
            gcTime: 30 * 60 * 1000,
            // Show cached data while revalidating in background
            refetchOnWindowFocus: false,
            // Don't retry failed queries aggressively
            retry: 1,
        },
    },
});
