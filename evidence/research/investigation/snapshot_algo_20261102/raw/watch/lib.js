const fs = require("fs");
const path = require("path");

const PARCEL = "D:/eureka_agent/cherry-studio-v1.9/node_modules/@parcel/watcher";
const watcher = require(PARCEL);

function now() {
  return process.hrtime.bigint();
}
function ms(a, b) {
  return Number(b - a) / 1e6;
}
function rssMB() {
  return Math.round((process.memoryUsage().rss / 1048576) * 10) / 10;
}
function writeJson(file, obj) {
  fs.writeFileSync(file, JSON.stringify(obj, null, 2));
}
function assert(cond, msg) {
  if (!cond) throw new Error("AssertionError: " + msg);
}
// delayed assertion helper: cond is fn returning bool
function assertLater(name, fn, msg) {
  if (!fn()) throw new Error("AssertionError[" + name + "]: " + msg);
}
function sleep(msVal) {
  return new Promise((r) => setTimeout(r, msVal));
}
function quantile(arr, q) {
  if (!arr.length) return null;
  const s = [...arr].sort((a, b) => a - b);
  const pos = (s.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return lo === hi ? s[lo] : s[lo] + (s[hi] - s[lo]) * (pos - lo);
}
function stats(arr) {
  if (!arr.length) return { n: 0 };
  return {
    n: arr.length,
    p50: +quantile(arr, 0.5).toFixed(3),
    p95: +quantile(arr, 0.95).toFixed(3),
    p99: +quantile(arr, 0.99).toFixed(3),
    max: +Math.max(...arr).toFixed(3),
    min: +Math.min(...arr).toFixed(3),
    mean: +(arr.reduce((a, b) => a + b, 0) / arr.length).toFixed(3),
  };
}

class Recorder {
  constructor() {
    this.events = [];
    this.errors = [];
    this.subs = 0;
    this.startedAt = null;
    this.readyAt = null;
    this.batches = [];
    this._listeners = [];
  }
  onBatch(fn) {
    this._listeners.push(fn);
  }
  record(evs) {
    const t = now();
    const batch = { t, n: evs.length, types: {} };
    for (const e of evs) {
      const rec = { t, type: e.type, path: e.path };
      this.events.push(rec);
      batch.types[e.type] = (batch.types[e.type] || 0) + 1;
    }
    this.batches.push(batch);
    for (const fn of this._listeners) fn(evs, t);
  }
  byPath() {
    const m = new Map();
    for (const e of this.events) {
      const k = normPath(e.path);
      if (!m.has(k)) m.set(k, []);
      m.get(k).push(e);
    }
    return m;
  }
  counts() {
    const m = {};
    for (const e of this.events) m[e.type] = (m[e.type] || 0) + 1;
    return m;
  }
  async waitFor(pred, timeoutMs) {
    const t0 = now();
    while (ms(t0, now()) < timeoutMs) {
      if (pred(this)) return true;
      await sleep(10);
    }
    return pred(this);
  }
}

function normPath(p) {
  return String(p).replace(/\\/g, "/").toLowerCase();
}

async function subscribe(dir, rec) {
  rec.startedAt = now();
  let readyResolve;
  const ready = new Promise((r) => (readyResolve = r));
  const sub = await watcher.subscribe(
    dir,
    (err, events) => {
      if (err) {
        rec.errors.push({ t: now(), message: String(err && err.message), code: err && err.code });
        return;
      }
      rec.record(events || []);
    },
    { ignore: [] }
  );
  rec.readyAt = now();
  rec.subs += 1;
  return sub;
}

async function close(sub) {
  try {
    await sub.unsubscribe();
  } catch (e) {}
}

function fileBody(tag, size) {
  const base = Buffer.from(tag + "|");
  const n = Math.max(1, Math.ceil(size / base.length));
  return Buffer.from(base.toString().repeat(n)).subarray(0, size);
}

module.exports = {
  fs,
  path,
  watcher,
  PARCEL,
  now,
  ms,
  rssMB,
  writeJson,
  assert,
  assertLater,
  sleep,
  quantile,
  stats,
  Recorder,
  normPath,
  subscribe,
  close,
  fileBody,
};
