import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuth } from './auth';
import { apiClient } from './api';

export type PersonalPreferences = {
  revision: number;
  display: { text_size: 13 | 14 | 15 | 16 | 18; line_spacing: 'compact' | 'normal' | 'relaxed'; code_wrap: boolean; code_line_numbers: boolean };
  reminders: { enabled: boolean; hour: number; timezone: string; reviews: boolean; goals: boolean; unfinished: boolean; tasks: boolean; calendar: boolean };
};
export const preferenceKey = (userId: string) => ['personal-preferences', userId] as const;
export function usePersonalPreferences() {
  const { user } = useAuth();
  const cache = useQueryClient();
  const key = preferenceKey(user?.id || '');
  const query = useQuery({ queryKey: key, queryFn: () => apiClient.request<PersonalPreferences>('/api/v1/preferences', {}, true), enabled: !!user?.id, retry: false });
  const mutation = useMutation({
    mutationFn: (value: PersonalPreferences) => apiClient.request<PersonalPreferences>('/api/v1/preferences', { method: 'PUT', body: JSON.stringify(value) }, true),
    onSuccess: value => { cache.setQueryData(key, value); },
  });
  return { ...query, save: mutation.mutateAsync, saving: mutation.isPending, saveError: mutation.error };
}
