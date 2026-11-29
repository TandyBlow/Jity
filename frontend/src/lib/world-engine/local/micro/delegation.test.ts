import { describe, expect, it } from 'vitest';
import { readDelegationFact } from './delegation';

const resolve = (name: string) => ({ 顾岚: 'doctor', 林亦舟: 'lin' } as Record<string, string>)[name] ?? null;

describe('delegation facts', () => {
  it('delivers an achieved delegation to the named target', () => {
    expect(readDelegationFact('曼施坦因让顾岚去西回廊查看情况（达到目的）。', '达到目的', resolve))
      .toEqual({ text: '曼施坦因让顾岚去西回廊查看情况（达到目的）。', targetId: 'doctor' });
  });
  it('does not deliver a failed or blocked delegation', () => {
    expect(readDelegationFact('曼施坦因让顾岚去西回廊查看情况（没有成功）。', '没有成功', resolve)).toBeNull();
    expect(readDelegationFact('曼施坦因让顾岚去西回廊查看情况（被阻止）。', '被阻止', resolve)).toBeNull();
  });
  it('does not deliver when the target name is not registered', () => {
    expect(readDelegationFact('曼施坦因让陌生人去西回廊查看情况（达到目的）。', '达到目的', resolve)).toBeNull();
  });
});
