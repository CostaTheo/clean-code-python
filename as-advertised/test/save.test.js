import test from 'node:test';
import assert from 'node:assert/strict';

const shelf = new Map();
globalThis.window = {};
globalThis.localStorage = { getItem: k => shelf.get(k) ?? null, setItem: (k, v) => shelf.set(k, String(v)) };
const { Save } = await import('../src/save.js');
const settle = () => new Promise(r => setTimeout(r, 5));

test('progress survives a reload and only ever improves', () => {
  shelf.clear();
  const save = new Save();
  save.record(1, 2, 40);
  save.record(1, 1, 55);
  save.recordEndless(900);
  save.recordEndless(300);
  const again = new Save();
  assert.deepEqual(again.data.levels[1], { stars: 2, left: 55 });
  assert.equal(again.data.endless, 900);
  assert.equal(again.reached(50), 2);
});

test('a skipped level opens the next one without giving stars', () => {
  shelf.clear();
  const save = new Save();
  save.record(1, 3, 60);
  save.skip(2);
  assert.equal(save.reached(50), 3);
  assert.equal(save.stars(), 3);
});

test('a broken or missing save starts fresh', () => {
  for (const junk of ['{nope', 'null', '"text"', '{"levels":null}']) {
    shelf.set('as-advertised:v1', junk);
    assert.equal(new Save().reached(50), 1, junk);
  }
});

// Stands in for the artifact's private store. `answer` delivers what is in it.
function store(content) {
  const it = { content, writes: 0, busy: 0, overlap: false, listeners: [] };
  const snap = (data, fromCache) => ({ exists: !!data, data: () => data && Object.freeze(structuredClone(data)), metadata: { fromCache, hasPendingWrites: false } });
  it.answer = (data = it.content, fromCache = false) => it.listeners.forEach(f => f(snap(data, fromCache)));
  it.doc = {
    onSnapshot(next) { it.listeners.push(next); return () => {}; },
    async set(data) {
      if (it.busy++) it.overlap = true;
      await settle();
      it.busy--;
      it.writes++;
      it.content = structuredClone(data);
    },
  };
  it.open = async () => {
    globalThis.window.claude = { use: async kind => (kind === 'db' ? { doc: () => it.doc } : { id: async () => 'u1' }) };
    const save = new Save();
    await settle();
    delete globalThis.window.claude;
    return save;
  };
  return it;
}

test('two devices end up with the best of both', async () => {
  shelf.clear();
  new Save().record(1, 3, 30);
  const shared = store({ levels: { 1: { stars: 1, left: 80 }, 2: { stars: 3, left: 20 } }, endless: 1500, seen: { charge: true }, skipped: {} });
  const save = await shared.open();
  let synced = 0;
  save.onSync = () => { synced++; };
  shared.answer();
  await settle(); await settle();
  assert.equal(synced, 1);
  assert.deepEqual(save.data.levels, { 1: { stars: 3, left: 80 }, 2: { stars: 3, left: 20 } });
  assert.deepEqual(shared.content.levels, save.data.levels, 'and the shared copy is updated too');
  assert.equal(shared.content.endless, 1500);
});

test('nothing is sent until the shared copy has really been read', async () => {
  shelf.clear();
  const shared = store({ levels: { 7: { stars: 3, left: 90 } } });
  const save = await shared.open();
  save.record(1, 2, 40);
  await settle();
  shared.answer({ levels: { 6: { stars: 2, left: 50 } } }, true);
  await settle();
  assert.equal(shared.writes, 0, 'a remembered copy may be out of date');
  shared.answer();
  await settle(); await settle();
  assert.equal(shared.writes, 1);
  assert.deepEqual(Object.keys(shared.content.levels), ['1', '6', '7']);
});

test('opening the game or changing a setting sends nothing', async () => {
  shelf.clear();
  const shared = store(null), save = await shared.open();
  shared.answer();
  for (let i = 0; i < 5; i++) { save.data.settings.reach = 1 + i / 10; save.write(); }
  await settle();
  assert.equal(shared.writes, 0);
});

test('writes never overlap and the last state wins', async () => {
  shelf.clear();
  const shared = store(null), save = await shared.open();
  shared.answer();
  for (let n = 1; n <= 6; n++) save.record(n, 1, n * 10);
  for (let i = 0; i < 6; i++) await settle();
  assert.equal(shared.overlap, false);
  assert.ok(shared.writes <= 2, `${shared.writes} writes`);
  assert.equal(Object.keys(shared.content.levels).length, 6);
});

test('erased progress stays erased when an old copy turns up', async () => {
  shelf.clear();
  const shared = store({ levels: { 1: { stars: 3, left: 60 } }, endless: 700 });
  const phone = await shared.open();
  shared.answer();
  const phoneShelf = new Map(shelf);
  shelf.clear();
  const laptop = await shared.open();
  shared.answer();
  laptop.clear();
  await settle(); await settle();
  assert.equal(shared.content.era, 1);
  shelf.clear();
  for (const [k, v] of phoneShelf) shelf.set(k, v);
  const later = await shared.open();
  assert.equal(later.reached(50), 2, 'the phone still has its old copy');
  shared.answer();
  await settle(); await settle();
  assert.equal(later.reached(50), 1);
  assert.deepEqual(shared.content.levels, {});
  assert.equal(phone.data.endless, 0);
});

test('erasing progress keeps the settings', () => {
  shelf.clear();
  const save = new Save();
  save.data.settings.music = false;
  save.record(1, 3, 60);
  save.clear();
  assert.equal(new Save().reached(50), 1);
  assert.equal(new Save().data.settings.music, false);
});
