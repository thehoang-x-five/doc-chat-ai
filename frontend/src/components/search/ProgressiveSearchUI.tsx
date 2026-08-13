import React, { useState, useCallback, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../../lib/api';
import { useI18n } from '../../lib/i18n';
import { Search, Clock, FileText, ChevronDown, ChevronUp, ExternalLink, Calendar, MessageSquare, MessageCircle, ArrowRight } from 'lucide-react';
import { format } from 'date-fns';

// Debounce utility
function useDebounce<T>(value: T, delay: number): T {
    const [debouncedValue, setDebouncedValue] = useState<T>(value);

    useEffect(() => {
        const handler = setTimeout(() => {
            setDebouncedValue(value);
        }, delay);

        return () => {
            clearTimeout(handler);
        };
    }, [value, delay]);

    return debouncedValue;
}

interface SearchResult {
    id: string;
    document_id: string;
    document_title: string;
    snippet: string;
    score?: number;
    rerank_score?: number;
    page_start?: number;
    created_at: string;
}

interface TimelineItem {
    chunk_id: string;
    document_title: string;
    snippet: string;
    page_start?: number;
    created_at: string;
    is_anchor: boolean;
}

interface ChunkDetail {
    id: string;
    document_id: string;
    document_title: string;
    content: string;
    page_start?: number;
    page_end?: number;
    section_title?: string;
    created_at: string;
}

interface ProgressiveSearchUIProps {
    workspaceId: string;
    onClose?: () => void;
    onSelectConversation?: (conversationId: string) => void;
    currentConversationId?: string | null;
}

export const ProgressiveSearchUI: React.FC<ProgressiveSearchUIProps> = ({
    workspaceId,
    onClose,
    onSelectConversation,
    currentConversationId
}) => {
    const { t } = useI18n();
    const navigate = useNavigate();
    const [searchMode, setSearchMode] = useState<'docs' | 'chats'>('docs');
    const [query, setQuery] = useState('');
    const [activeSearch, setActiveSearch] = useState('');
    const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());
    const [timelineAnchor, setTimelineAnchor] = useState<string | null>(null);
    const [viewingDetails, setViewingDetails] = useState<string | null>(null);

    // Debounce search query - only search after 300ms of no typing
    const debouncedQuery = useDebounce(query, 300);

    // Update activeSearch when debounced query changes
    useEffect(() => {
        if (debouncedQuery && debouncedQuery.trim().length > 1) {
            setActiveSearch(debouncedQuery.trim());
        } else {
            setActiveSearch('');
        }
    }, [debouncedQuery]);

    // Layer 1: Search Index (Documents search)
    const { data: searchResults, isLoading: isSearchingDocs, error: searchDocsError } = useQuery({
        queryKey: ['search', 'index', activeSearch, workspaceId],
        queryFn: () => apiClient.searchIndex({ query: activeSearch, workspaceId }),
        enabled: searchMode === 'docs' && !!activeSearch && activeSearch.length > 1,
        retry: 1,
        staleTime: 60000,
    });

    // Chat History Search
    const { data: chatResults, isLoading: isSearchingChats, error: searchChatsError } = useQuery({
        queryKey: ['search', 'chats', activeSearch, workspaceId],
        queryFn: () => apiClient.searchChatHistory({ query: activeSearch, workspaceId }),
        enabled: searchMode === 'chats' && !!activeSearch && activeSearch.length > 1,
        retry: 1,
        staleTime: 30000,
    });

    const isSearching = searchMode === 'docs' ? isSearchingDocs : isSearchingChats;
    const searchError = searchMode === 'docs' ? searchDocsError : searchChatsError;

    // Layer 2: Timeline
    const { data: timelineData, isLoading: isLoadingTimeline } = useQuery({
        queryKey: ['search', 'timeline', timelineAnchor],
        queryFn: () => apiClient.getTimeline({ anchorId: timelineAnchor! }),
        enabled: !!timelineAnchor,
    });

    // Layer 3: Details
    const { data: detailData, isLoading: isLoadingDetails } = useQuery({
        queryKey: ['search', 'details', viewingDetails],
        queryFn: async () => {
            const details = await apiClient.getChunkDetails([viewingDetails!]);
            return details[0];
        },
        enabled: !!viewingDetails,
    });

    const handleSearch = (e: React.FormEvent) => {
        e.preventDefault();
        // No need to manually trigger - debounce handles it
    };

    const toggleExpand = (id: string) => {
        const newExpanded = new Set(expandedIds);
        if (newExpanded.has(id)) {
            newExpanded.delete(id);
        } else {
            newExpanded.add(id);
        }
        setExpandedIds(newExpanded);
    };

    return (
        <div className="flex flex-col h-full bg-background border-r">
            {/* Header & Search */}
            <div className="p-3 border-b sticky top-0 bg-background/95 backdrop-blur z-10 space-y-2">
                <div className="flex items-center justify-between">
                    <h2 className="text-sm font-bold flex items-center gap-2 select-none">
                        <Search className="w-4 h-4 text-primary" />
                        {t.search?.title || 'Progressive Search'}
                    </h2>

                    {/* Compact 2-Icon Toggle Switch */}
                    <div className="flex items-center gap-1 bg-muted/65 p-0.5 rounded-lg border border-border/40 text-[10px] relative shrink-0 select-none">
                        <button
                            type="button"
                            onClick={() => {
                                setSearchMode('docs');
                                setQuery('');
                                setActiveSearch('');
                            }}
                            className={`px-1.5 py-1 rounded-md transition-all duration-200 z-10 ${searchMode === 'docs'
                                ? 'bg-background text-primary shadow-sm scale-105'
                                : 'text-muted-foreground hover:text-foreground'}`}
                            title={t.search?.searchModeDocs || 'Tìm kiếm tài liệu'}
                        >
                            <FileText className="w-3.5 h-3.5" />
                        </button>
                        <button
                            type="button"
                            onClick={() => {
                                setSearchMode('chats');
                                setQuery('');
                                setActiveSearch('');
                            }}
                            className={`px-1.5 py-1 rounded-md transition-all duration-200 z-10 ${searchMode === 'chats'
                                ? 'bg-background text-primary shadow-sm scale-105'
                                : 'text-muted-foreground hover:text-foreground'}`}
                            title={t.search?.searchModeChats || 'Tìm kiếm lịch sử chat'}
                        >
                            <MessageSquare className="w-3.5 h-3.5" />
                        </button>
                    </div>
                </div>
                <form onSubmit={handleSearch} className="relative">
                    <input
                        type="text"
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder={searchMode === 'docs'
                            ? (t.search?.placeholder || 'Search documents...')
                            : (t.search?.placeholderChats || 'Tìm trong tin nhắn chat...')}
                        className="w-full pl-8 pr-3 py-1.5 text-sm rounded-lg border bg-muted/50 focus:bg-background focus:ring-2 focus:ring-primary/20 outline-none transition-all"
                        minLength={2}
                        maxLength={200}
                    />
                    <Search className="absolute left-2.5 top-2.5 w-3.5 h-3.5 text-muted-foreground" />
                    {isSearching && (
                        <div className="absolute right-2.5 top-2.5">
                            <div className="animate-spin rounded-full h-3.5 w-3.5 border-b-2 border-primary"></div>
                        </div>
                    )}
                </form>
                {query.length > 0 && query.length < 2 && (
                    <p className="text-xs text-muted-foreground mt-1">
                        {t.search?.minChars || 'Nhập ít nhất 2 ký tự để tìm kiếm'}
                    </p>
                )}
            </div>

            {/* Content Area */}
            <div className="flex-1 overflow-y-auto p-2 pr-1.5 space-y-2 chat-scrollbar">
                {searchError ? (
                    <div className="text-center py-8 text-sm text-red-500">
                        <p>{t.search?.failed || 'Tìm kiếm thất bại. Vui lòng thử lại.'}</p>
                    </div>
                ) : isSearching ? (
                    <div className="flex justify-center py-8">
                        <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-primary"></div>
                    </div>
                ) : (searchMode === 'docs' ? searchResults : chatResults)?.length === 0 ? (
                    <div className="text-center py-8 text-sm text-muted-foreground select-none">
                        {t.search?.noResults || 'Không tìm thấy kết quả'}
                    </div>
                ) : searchMode === 'chats' ? (
                    <div className="space-y-2">
                        {chatResults?.map((result) => (
                            <div
                                key={result.id}
                                onClick={() => {
                                    if (currentConversationId === result.conversation_id) {
                                        const el = document.getElementById(`message-${result.id}`);
                                        if (el) {
                                            el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                                            el.classList.add('animate-pulse', 'bg-primary/10', 'rounded-2xl', 'p-2', 'border', 'border-primary/20');
                                            setTimeout(() => {
                                                el.classList.remove('animate-pulse', 'bg-primary/10', 'p-2', 'border', 'border-primary/20');
                                            }, 3000);
                                        }
                                    } else {
                                        localStorage.setItem('scrollToMessageId', result.id);
                                        onSelectConversation?.(result.conversation_id);
                                    }
                                }}
                                className="p-3 border rounded-lg bg-card hover:bg-muted/40 hover:shadow-sm cursor-pointer transition-all duration-200 group border-border/60"
                            >
                                <div className="flex justify-between items-start gap-2 mb-1.5">
                                    <div className="flex items-center gap-1.5 min-w-0">
                                        <MessageSquare className="w-4 h-4 text-primary shrink-0" />
                                        <h3 className="text-sm font-bold text-foreground/90 group-hover:text-primary transition-colors truncate" title={result.conversation_title}>
                                            {result.conversation_title}
                                        </h3>
                                    </div>
                                    <span className="text-xs px-1.5 py-0.5 rounded-full bg-muted text-muted-foreground font-semibold uppercase shrink-0">
                                        {result.role === 'user' ? (t.search?.roleMe || 'Tôi') : (t.search?.roleAi || 'AI')}
                                    </span>
                                </div>

                                <div className="text-xs text-foreground/80 leading-relaxed bg-muted/20 p-2 rounded-lg border border-border/40 mb-1.5 break-words max-h-24 overflow-y-auto chat-scrollbar">
                                    {result.content}
                                </div>

                                <div className="flex items-center justify-between text-xs text-muted-foreground select-none mt-1">
                                    <span className="flex items-center gap-1 whitespace-nowrap shrink-0">
                                        <Calendar className="w-3.5 h-3.5 text-muted-foreground/75" />
                                        {(() => {
                                            const d = result.created_at ? new Date(result.created_at) : null;
                                            const isValid = d && !isNaN(d.getTime());
                                            return format(isValid ? d : new Date(), 'dd/MM/yyyy HH:mm');
                                        })()}
                                    </span>
                                    <ArrowRight className="w-4 h-4 text-primary opacity-0 group-hover:opacity-100 transition-all duration-200 shrink-0 transform translate-x-1 group-hover:translate-x-0" />
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="space-y-2">
                        {searchResults?.map((result) => (
                            <div
                                key={result.id}
                                className="group border rounded-lg overflow-hidden bg-card hover:shadow-sm transition-all duration-200"
                            >
                                {/* Result Card Header (Layer 1) */}
                                <div className="p-2.5 cursor-pointer" onClick={() => toggleExpand(result.id)}>
                                    <div className="flex justify-between items-start mb-1">
                                        <h3 className="text-sm font-bold text-primary group-hover:text-primary/80 transition-colors line-clamp-1" title={result.document_title}>
                                            {result.document_title}
                                        </h3>
                                        {result.score && (
                                            <span className={`text-xs px-1.5 py-0.5 rounded-full ${(result.rerank_score || result.score) > 0.7
                                                ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                                                : 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400'
                                                }`}>
                                                {Math.round((result.rerank_score || result.score) * 100)}% {t.search?.match || 'Match'}
                                            </span>
                                        )}
                                    </div>

                                    <p
                                        className="text-sm text-muted-foreground/90 line-clamp-2 mb-2 leading-relaxed"
                                        dangerouslySetInnerHTML={{ __html: result.snippet }}
                                    />

                                    <div className="flex items-center gap-3 text-xs text-muted-foreground">
                                        {result.page_start && (
                                            <span className="flex items-center gap-1">
                                                <FileText className="w-2.5 h-2.5" /> {t.search?.page || 'Pg'} {result.page_start}
                                            </span>
                                        )}
                                        <span className="flex items-center gap-1">
                                            <Calendar className="w-2.5 h-2.5" />
                                            {(() => {
                                                const d = result.created_at ? new Date(result.created_at) : null;
                                                const isValid = d && !isNaN(d.getTime());
                                                return format(isValid ? d : new Date(), 'dd/MM/yyyy');
                                            })()}
                                        </span>
                                    </div>
                                </div>

                                {/* Expanded Actions (Progressive Disclosure) */}
                                {expandedIds.has(result.id) && (
                                    <div className="px-2 pb-2 pt-1 bg-muted/30 border-t flex gap-1.5 animate-in slide-in-from-top-1 duration-200">
                                        <button
                                            onClick={(e) => {
                                                e.stopPropagation();
                                                setViewingDetails(result.id);
                                            }}
                                            className="flex-1 flex items-center justify-center gap-1.5 px-2 py-1.5 text-xs font-semibold rounded bg-primary text-primary-foreground hover:opacity-90 transition-opacity"
                                        >
                                            <FileText className="w-3 h-3" />
                                            {t.search?.read || 'Read'}
                                        </button>
                                        <button
                                            onClick={(e) => {
                                                e.stopPropagation();
                                                setTimelineAnchor(timelineAnchor === result.id ? null : result.id);
                                            }}
                                            className={`flex-1 flex items-center justify-center gap-1.5 px-2 py-1.5 text-xs font-semibold rounded border transition-colors ${timelineAnchor === result.id
                                                ? 'bg-secondary text-secondary-foreground border-primary/50'
                                                : 'bg-background hover:bg-muted'
                                                }`}
                                        >
                                            <Clock className="w-3 h-3" />
                                            {t.search?.context || 'Context'}
                                        </button>
                                    </div>
                                )}

                                {/* Layer 2: Timeline Visualization */}
                                {timelineAnchor === result.id && (
                                    <div className="border-t bg-muted/10 p-2 animate-in fade-in duration-300">
                                        <h4 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2">
                                            {t.search?.timeline || 'Timeline'}
                                        </h4>
                                        {isLoadingTimeline ? (
                                            <div className="flex justify-center py-2">
                                                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary"></div>
                                            </div>
                                        ) : (
                                            <div className="relative pl-3 space-y-4 before:absolute before:left-[14px] before:top-1.5 before:bottom-1.5 before:w-px before:bg-border">
                                                {timelineData?.map((item) => (
                                                    <div key={item.chunk_id} className={`relative pl-6 ${item.is_anchor ? 'opacity-100' : 'opacity-70 group-hover/timeline:opacity-100'}`}>
                                                        {/* Timeline Node */}
                                                        <div className={`absolute left-0 top-1 w-2 h-2 rounded-full border bg-background z-10 ${item.is_anchor ? 'border-primary bg-primary' : 'border-muted-foreground'
                                                            }`} />

                                                        <div
                                                            className={`text-sm leading-relaxed ${item.is_anchor ? 'font-medium text-foreground' : 'text-muted-foreground/90'}`}
                                                            dangerouslySetInnerHTML={{ __html: item.snippet }}
                                                        />
                                                        <div className="text-xs text-muted-foreground mt-0.5">
                                                            {t.search?.page || 'Pg'} {item.page_start}
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                )}

                                {/* Layer 3: Full Details Modal/Inline */}
                                {viewingDetails === result.id && (
                                    <div className="border-t bg-background p-3 animate-in zoom-in-95 duration-200">
                                        <div className="flex justify-between items-start mb-2">
                                            <h4 className="font-bold text-sm line-clamp-1" title={result.document_title}>{result.document_title}</h4>
                                            <button
                                                onClick={() => setViewingDetails(null)}
                                                className="p-0.5 hover:bg-muted rounded-full"
                                            >
                                                <ChevronUp className="w-4 h-4" />
                                            </button>
                                        </div>

                                        {isLoadingDetails ? (
                                            <div className="space-y-1.5 animate-pulse">
                                                <div className="h-3 bg-muted rounded w-3/4"></div>
                                                <div className="h-3 bg-muted rounded w-full"></div>
                                                <div className="h-3 bg-muted rounded w-5/6"></div>
                                            </div>
                                        ) : (
                                            <div className="prose dark:prose-invert max-w-none">
                                                <div className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-foreground bg-muted/40 p-2.5 rounded-lg border border-border/40 max-h-[300px] overflow-y-auto pr-1 chat-scrollbar">
                                                    {detailData?.content}
                                                </div>
                                                <div className="mt-3 pt-2 border-t flex justify-between text-xs text-muted-foreground">
                                                    <span>{t.search?.page || 'Pg'} {detailData?.page_start}-{detailData?.page_end}</span>
                                                    <span
                                                        onClick={() => navigate(`/knowledge?docId=${detailData?.document_id || result.document_id}`)}
                                                        className="flex items-center gap-1 text-primary hover:underline cursor-pointer select-none font-semibold"
                                                    >
                                                        {t.search?.pdf || 'PDF'} <ExternalLink className="w-2.5 h-2.5" />
                                                    </span>
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};
