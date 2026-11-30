/** Delegations are delivered only after their settlement fact is achieved or
 * partial; a failed request must not reach the target as an order. */
export interface DelegationFact {
  text: string;
  targetId: string;
}

/** Micro results emit English outcomes: completed/partial/failed/blocked. */
const SETTLED = new Set(['达到目的', '只完成一部分', 'achieved', 'completed', 'partial']);

export function readDelegationFact(
  text: string,
  outcome: string | undefined,
  resolve: (name: string) => string | null,
): DelegationFact | null {
  if (!outcome || !SETTLED.has(outcome)) return null;
  const match = /让(.+?)去(.+?)(?:查看|侦察|确认)/u.exec(text);
  if (!match) return null;
  const targetId = resolve(match[1].trim());
  return targetId ? { text, targetId } : null;
}
