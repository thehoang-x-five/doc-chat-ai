import { apiClient } from './api';

export type LearningWork = {
  id: string; workspace_id: string; title: string; notes: string;
  status: 'todo' | 'doing' | 'done'; due_date: string | null; archived: boolean;
  link_kind: 'quiz' | 'flashcards' | 'artifact' | 'conversation' | 'goal' | null;
  link_id: string | null; version: number; created_at: string; updated_at: string;
};
export type WorkInput = Pick<LearningWork, 'title' | 'notes' | 'status' | 'due_date' | 'archived' | 'link_kind' | 'link_id'>;
export type GoalInput = { title: string; target_at: string | null; available_minutes_per_day: number | null };
export type PersonalGoal = GoalInput & { id: string; workspace_id: string; created_at: string; updated_at: string | null };
export type StudyEvent = {
  id: string; event_id: string; workspace_id: string; title: string; notes: string;
  start: string; end: string; tzid: string; all_day: boolean; rrule: string | null;
  task_id: string | null; reminders: number[]; version: number; occurrence_key: string;
  series_start: string; series_end: string;
};
export type EventInput = Pick<StudyEvent, 'title' | 'notes' | 'start' | 'end' | 'tzid' | 'all_day' | 'rrule' | 'task_id' | 'reminders'>;
export type CalendarData = { events: StudyEvent[]; tasks: LearningWork[]; timezone: string;
  goals: Array<{ id: string; title: string; date: string }>; reviews: Array<{ id: string; title: string; date: string }> };
const endpoint = '/api/v1/learning/planner';
const query = (workspace: string, values: Record<string, string> = {}) => new URLSearchParams({ workspace_id: workspace, ...values });
const write = <T,>(path: string, method: string, body?: unknown) => apiClient.request<T>(endpoint + path, { method, ...(body ? { body: JSON.stringify(body) } : {}) }, true);

export const plannerApi = {
  goal: (ws: string, id: string) => apiClient.request<PersonalGoal>(`${endpoint}/goals/${id}?${query(ws)}`, {}, true),
  createGoal: (ws: string, body: GoalInput & { id: string }) => write<PersonalGoal>(`/goals?${query(ws)}`, 'POST', body),
  updateGoal: (ws: string, id: string, body: GoalInput & { revision: string }) => write<PersonalGoal>(`/goals/${id}?${query(ws)}`, 'PUT', body),
  tasks: (ws: string, archived = false, offset = 0) => apiClient.request<{ items: LearningWork[]; total: number }>(`${endpoint}/tasks?${query(ws, { archived: String(archived), offset: String(offset), limit: '100' })}`, {}, true),
  createTask: (ws: string, body: WorkInput & { id: string }) => write<LearningWork>(`/tasks?${query(ws)}`, 'POST', body),
  updateTask: (ws: string, item: WorkInput & { id: string; version: number }) => { const { id, ...body } = item; return write<LearningWork>(`/tasks/${id}?${query(ws)}`, 'PUT', body); },
  deleteTask: (ws: string, item: LearningWork) => write<void>(`/tasks/${item.id}?${query(ws, { version: String(item.version) })}`, 'DELETE'),
  calendar: (ws: string, start: string, end: string, tzid: string) => apiClient.request<CalendarData>(`${endpoint}/calendar?${query(ws, { start, end, tzid })}`, {}, true),
  createEvent: (ws: string, body: EventInput & { id: string }) => write<StudyEvent>(`/events?${query(ws)}`, 'POST', body),
  updateEvent: (ws: string, event: StudyEvent, body: EventInput, scope: 'series' | 'occurrence') => write<StudyEvent>(`/events/${event.event_id}?${query(ws, { scope, occurrence_key: event.occurrence_key })}`, 'PUT', { ...body, version: event.version }),
  deleteEvent: (ws: string, event: StudyEvent, scope: 'series' | 'occurrence') => write<void>(`/events/${event.event_id}?${query(ws, { scope, occurrence_key: event.occurrence_key, version: String(event.version) })}`, 'DELETE'),
  export: (ws: string, start: string, end: string, tzid: string) => apiClient.request<{ filename: string; content: string }>(`${endpoint}/export?${query(ws, { start, end, tzid })}`, {}, true),
  reminders: (ws: string) => write<{ created: number }>(`/reminders?${query(ws)}`, 'POST'),
};

export function localDay(value = new Date()): string {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}-${String(value.getDate()).padStart(2, '0')}`;
}
export function dayDate(value: string): Date {
  const [y, m, d] = value.split('-').map(Number);
  return new Date(y, m - 1, d);
}
export function shiftDay(value: string, days: number): string { const next = dayDate(value); next.setDate(next.getDate() + days); return localDay(next); }
export function workInput(item: LearningWork): WorkInput {
  const { title, notes, status, due_date, archived, link_kind, link_id } = item;
  return { title, notes, status, due_date, archived, link_kind, link_id };
}
export function workLink(item: Pick<LearningWork, 'link_kind' | 'link_id'>): string | null {
  if (!item.link_id) return null;
  const id = encodeURIComponent(item.link_id);
  if (item.link_kind === 'conversation') return `/chat?conversation_id=${id}`;
  if (item.link_kind === 'goal') return `/learning?view=profile&goal=${id}`;
  return `/learning?${item.link_kind === 'quiz' ? 'quiz' : item.link_kind === 'flashcards' ? 'deck' : 'artifact'}=${id}`;
}
