/**
 * Memori (Memory Management) Types
 */

export type MemoryType = 'memory' | 'study';
export type MemorySourceType = 'manual' | 'conversation' | 'study_note';

export interface MemoriFact {
  id: number;
  content: string;
  similarity: number;
  lexicalScore: number;
  rankScore: number;
  createdAt?: string;
  importanceScore?: number;
  isPinned?: boolean;
  memoryType?: MemoryType;
  sourceType?: MemorySourceType;
  contentVi?: string;
  contentEn?: string;
  sourceLanguage?: 'vi' | 'en';
}

export interface PendingMemoryFact {
  id: number;
  content: string;
  importanceScore: number;
  conversationId?: string;
  createdAt?: string;
  contentVi?: string;
  contentEn?: string;
  sourceLanguage?: 'vi' | 'en';
}

export interface MemoriTriple {
  subjectName: string;
  subjectType?: string;
  predicate: string;
  objectName: string;
  objectType?: string;
  memoryType?: MemoryType;
  sourceType?: MemorySourceType;
}

export interface MemoriStats {
  entityId: string;
  totalFacts: number;
  totalTriples: number;
  avgImportance: number;
  memoryFacts: number;
  studyFacts: number;
  memoryTriples: number;
  studyTriples: number;
  manualMemoryFacts: number;
  conversationMemoryFacts: number;
  factsToday: number;
  dailyActivity: Array<{ key: string; count: number }>;
  hourlyActivity: Array<{ key: string; count: number }>;
}

export interface RecallRequest {
  query: string;
  workspaceId: string;
  entityId?: string;
  conversationId?: string;
  limit?: number;
  memoryType?: MemoryType;
}

export interface RecallResponse {
  facts: MemoriFact[];
  query: string;
  totalFound: number;
}
