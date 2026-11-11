import { useEffect } from 'react';
import { usePersonalPreferences } from '@/lib/personalPreferences';

export default function PersonalDisplay() {
  const { data } = usePersonalPreferences();
  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty('--learning-text-size', `${data?.display.text_size || 14}px`);
    root.style.setProperty('--learning-line-height', data?.display.line_spacing === 'compact' ? '1.45' : data?.display.line_spacing === 'relaxed' ? '1.9' : '1.65');
    return () => { root.style.removeProperty('--learning-text-size'); root.style.removeProperty('--learning-line-height'); };
  }, [data?.display.text_size, data?.display.line_spacing]);
  return null;
}
