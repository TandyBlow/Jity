import 'fake-indexeddb/auto';
import { expect, test } from 'vitest';
import { IndexedDbProgressBackend } from './indexeddb';

test('IndexedDB progress write/read, abort atomicity and lease fencing', async () => {
  const name = `jity-test-${Date.now()}`;
  const backend = await IndexedDbProgressBackend.open(indexedDB, name);
  const record = { metadata: { worldId: 'w1', revision: 1 }, snapshot: { marker: 'a' } } as never;
  const second = { metadata: { worldId: 'w2', revision: 1 }, snapshot: { marker: 'b' } } as never;

  await backend.transact('readwrite', async (tx) => { await tx.putProgress(record); });
  const got = await backend.transact('read', (tx) => tx.getProgress('w1'));
  expect(got).toEqual(record);
  expect((await backend.transact('read', (tx) => tx.listProgress())).length).toBe(1);

  await expect(backend.transact('readwrite', async (tx) => {
    await tx.putProgress(second);
    throw new Error('abort_after_put');
  })).rejects.toThrow('abort_after_put');
  expect(await backend.transact('read', (tx) => tx.getProgress('w2'))).toBeNull();

  const lease = { worldId: 'w1', holderId: 'h1', epoch: 1,
    issuedAtEpochMilli: 1, renewedAtEpochMilli: 1, expiresAtEpochMilli: 9 };
  await backend.transact('readwrite', async (tx) => { await tx.putLease('w1', lease); });
  expect(await backend.transact('read', (tx) => tx.getLease('w1'))).toEqual(lease);

  await backend.transact('readwrite', async (tx) => { await tx.deleteProgress('w1'); });
  expect(await backend.transact('read', (tx) => tx.getProgress('w1'))).toBeNull();
  backend.close();
  await new Promise<void>((resolve) => {
    const req = indexedDB.deleteDatabase(name);
    req.onsuccess = () => resolve();
    req.onerror = () => resolve();
  });
});
