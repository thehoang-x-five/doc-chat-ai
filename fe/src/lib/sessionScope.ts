let generation = 0;

export function sessionGeneration() { return generation; }
export function advanceSession() { generation += 1; }
export function isCurrentSession(value: number) { return generation === value; }
export function assertCurrentSession(value: number) {
  if (!isCurrentSession(value)) throw new DOMException('Session changed', 'AbortError');
}
