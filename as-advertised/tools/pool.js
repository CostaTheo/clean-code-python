// Spreads jobs over every CPU core. A tool calls runAll() in the main thread and
// serve() in its workers, both from the same file.

import { Worker, parentPort } from 'node:worker_threads';
import { availableParallelism } from 'node:os';

export const serve = work => parentPort.on('message', job => parentPort.postMessage(work(job)));

export function runAll(url, jobs, onResult = () => {}) {
  const results = new Array(jobs.length);
  let next = 0;
  const lane = () => new Promise((resolve, reject) => {
    const worker = new Worker(url);
    let current;
    const feed = () => {
      if (next >= jobs.length) { worker.terminate(); resolve(); return; }
      current = next++;
      worker.postMessage(jobs[current]);
    };
    worker.on('message', result => { results[current] = result; onResult(result); feed(); });
    worker.on('error', reject);
    feed();
  });
  return Promise.all(Array.from({ length: Math.min(jobs.length, availableParallelism()) }, lane)).then(() => results);
}
