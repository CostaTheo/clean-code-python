// Progress and settings. Kept in the browser, and also in the artifact's private
// per-person store when the game runs on claude.ai, so a phone and a laptop agree.
// Records only ever improve, which makes merging two copies trivial.

const KEY = 'as-advertised:v1';

const DEFAULTS = {
  era: 0,                                      // goes up when progress is erased, so an old copy cannot bring it back
  levels: {},                                  // level -> { stars, left }
  skipped: {},                                 // levels stepped over after five losses
  endless: 0,                                  // best distance in metres
  seen: {},                                    // warning signs already shown
  settings: { music: true, sound: true, buzz: true, shake: true, reach: 1.25 },
};
if (globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches) DEFAULTS.settings.shake = false;

// Everything but the settings, in a fixed order, so two copies can be compared.
const gist = d => JSON.stringify([
  d.era | 0, d.endless | 0,
  Object.entries(d.levels || {}).map(([n, r]) => [Number(n), r?.stars | 0, r?.left | 0]).sort((a, b) => a[0] - b[0]),
  Object.keys(d.skipped || {}).sort(), Object.keys(d.seen || {}).sort(),
]);

export class Save {
  constructor() {
    this.data = structuredClone(DEFAULTS);
    this.doc = null;                           // the shared copy, once it has been read
    this.stored = '';                          // gist of what is in it
    this.onSync = () => {};
    try {
      const local = JSON.parse(localStorage.getItem(KEY)) || {};
      this.absorb(local);
      Object.assign(this.data.settings, local.settings);
    } catch { /* private mode, or not ours */ }
    this.connect();
  }

  async connect() {
    if (!window.claude?.use) return;
    try {
      const [db, user] = await Promise.all([window.claude.use('db'), window.claude.use('user')]);
      const id = db && user && await user.id();
      if (!id) return;
      const doc = db.doc(`data/users/${id}/progress`);
      doc.onSnapshot(snap => {
        const other = (snap.exists && snap.data()) || {};
        this.absorb(other);
        this.keep();
        this.onSync();
        if (snap.metadata?.fromCache) return;  // may be older than what another device saved
        this.stored = gist(other);
        if (this.doc) return;
        this.doc = doc;                        // read at last, so it is safe to add to it
        this.send();
      }, () => { this.doc = null; });
    } catch { /* the browser copy carries on alone */ }
  }

  absorb(other) {
    const era = other.era | 0;
    if (era < this.data.era) return;
    if (era > this.data.era) this.data = { ...structuredClone(DEFAULTS), era, settings: this.data.settings };
    for (const [n, r] of Object.entries(other.levels || {})) this.best(n, r?.stars | 0, r?.left | 0);
    this.data.endless = Math.max(this.data.endless, other.endless | 0);
    Object.assign(this.data.seen, other.seen);
    Object.assign(this.data.skipped, other.skipped);
  }

  best(n, stars, left) {
    const old = this.data.levels[n] || { stars: 0, left: 0 };
    this.data.levels[n] = { stars: Math.max(old.stars, stars), left: Math.max(old.left, left) };
  }

  record(n, stars, left) { this.best(n, stars, left); this.write(); }
  recordEndless(metres) { this.data.endless = Math.max(this.data.endless, metres); this.write(); }
  skip(n) { this.data.skipped[n] = true; this.write(); }
  markSeen(id) { this.data.seen[id] = true; this.write(); }

  // The furthest level open to play: one past the last one cleared.
  reached(count) {
    let n = 1;
    while (n < count && (this.data.levels[n]?.stars || this.data.skipped[n])) n++;
    return n;
  }
  stars() { return Object.values(this.data.levels).reduce((sum, r) => sum + r.stars, 0); }

  clear() {
    const { era, settings } = this.data;
    this.data = { ...structuredClone(DEFAULTS), era: era + 1, settings };
    this.write();
  }

  write() { this.keep(); this.send(); }

  keep() { try { localStorage.setItem(KEY, JSON.stringify(this.data)); } catch { /* private mode */ } }

  // One write at a time, only when something changed. If one fails, the next
  // change tries again; until then the browser copy has it.
  async send() {
    if (this.sending) return;
    this.sending = true;
    try {
      while (this.doc && gist(this.data) !== this.stored) {
        const { era, levels, skipped, endless, seen } = structuredClone(this.data);
        await this.doc.set({ era, levels, skipped, endless, seen });
        this.stored = gist({ era, levels, skipped, endless, seen });
      }
    } catch { /* offline or refused */ }
    this.sending = false;
  }
}
