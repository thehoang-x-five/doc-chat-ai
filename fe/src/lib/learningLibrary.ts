export const learningSurfaces = ['practice'] as const;
export type LearningSurface = typeof learningSurfaces[number];

export function learningSurface(_kind: string): 'practice' {
  return 'practice';
}

export function learningPage(pathname: string): LearningSurface | 'home' {
  const segment = pathname.split('/')[2];
  return learningSurfaces.includes(segment as LearningSurface) ? segment as LearningSurface : 'home';
}
