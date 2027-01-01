// make webplay  - the self-playing build as WebAssembly, New Game to the last step, in node
const fs = require('fs'), path = require('path'), at = f => path.resolve(__dirname, '../build', f);
(async () => {
  let X, park, samples = 0;
  const env = {
    yield() { if (X.asyncify_get_state() === 2) X.asyncify_stop_rewind(); else X.asyncify_start_unwind(park); },
    audio(p, n) { samples += n; },
  };
  X = (await WebAssembly.instantiate(fs.readFileSync(at('play.wasm')), { env })).instance.exports;
  const mem = X.memory.buffer;
  new Uint8Array(mem).set(fs.readFileSync(at('assets.bin')), X.assets_at());
  park = X.parked_at();
  const stack = new Int32Array(mem, park, 2), report = new Uint32Array(mem, X.report_at(), 16);
  stack.set([park + 8, park + X.parked_size()]);
  X.game_main(); X.asyncify_stop_unwind();
  let n = 1, deep = 0;
  while (!report[3] && !report[6] && n < 400000) {
    deep = Math.max(deep, stack[0] - park);
    X.asyncify_start_rewind(park); X.game_main(); X.asyncify_stop_unwind(); n++;
    if (n % 30 === 0) X.draw(); // the picture code too, twice a second
  }
  const ok = report[6] && samples === 304 * n && deep < X.parked_size() / 2;
  console.log(`${ok ? 'FINISHED' : report[3] ? 'STUCK' : 'FAILED'} at step ${report[1]} after ${n} pictures, ${report[5]} wins, ${samples / n} samples a picture, paused stack ${deep} of ${X.parked_size()} bytes`);
  process.exit(ok ? 0 : 1);
})();
