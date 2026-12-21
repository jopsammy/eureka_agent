const L = require("./lib");
const path = require("path");

const ROOT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/tree70k";
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_scale.json";
const MAP = { create: "add", update: "change", delete: "unlink" };
const LAT_DIR = path.join(ROOT, "n0_0");

function collectFiles(n) {
  const out = [];
  const stack = [ROOT];
  while (stack.length && out.length < n) {
    const d = stack.pop();
    let entries;
    try {
      entries = L.fs.readdirSync(d, { withFileTypes: true });
    } catch (e) {
      continue;
    }
    for (const e of entries) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) stack.push(p);
      else if (e.isFile() && out.length < n) out.push(p);
    }
  }
  return out;
}

async function measureRound(rec, paths, tag, intervalMs) {
  const send = [];
  const before = rec.events.length;
  for (const p of paths) {
    const w0 = L.now();
    L.fs.writeFileSync(p, L.fileBody(tag + path.basename(p), 120 + (p.length % 300)));
    send.push({ p: L.normPath(p), t: L.now() });
    if (intervalMs) await L.sleep(intervalMs);
  }
  const deadline = 5000;
  const t0 = L.now();
  while (L.ms(t0, L.now()) < deadline) {
    const have = new Set(rec.events.slice(before).map((e) => L.normPath(e.path)));
    if (send.every((s) => have.has(s.p))) break;
    await L.sleep(5);
  }
  await L.sleep(60);
  const evs = rec.events.slice(before);
  const perPath = new Map();
  for (const e of evs) {
    const k = L.normPath(e.path);
    if (!perPath.has(k)) perPath.set(k, []);
    perPath.get(k).push(e);
  }
  const lats = [];
  const perPathCounts = [];
  const missing = [];
  for (const s of send) {
    const hits = perPath.get(s.p) || [];
    perPathCounts.push(hits.length);
    if (!hits.length) {
      missing.push(s.p);
      continue;
    }
    lats.push(L.ms(s.t, hits[0].t));
  }
  return {
    n: paths.length,
    latencies: lats,
    missing: missing.length,
    perPathEventCounts: perPathCounts,
    duplicates: perPathCounts.filter((c) => c > 1).length,
    batchSizes: null,
  };
}

function orderCheck(rec, before, send) {
  const idx = new Map(send.map((s, i) => [s.p, i]));
  const seq = [];
  for (const e of rec.events.slice(before)) {
    const k = L.normPath(e.path);
    if (idx.has(k) && !seq.includes(idx.get(k))) seq.push(idx.get(k));
  }
  let inversions = 0;
  for (let i = 1; i < seq.length; i++) if (seq[i] < seq[i - 1]) inversions++;
  return { writtenOrder: seq, inversions };
}

async function main() {
  const allFiles = collectFiles(2000);
  L.assert(allFiles.length >= 500, "self-check: enough source files");
  const rec = new L.Recorder();
  const t0 = L.now();
  const sub = await L.subscribe(ROOT, rec);
  const initMs = L.ms(t0, L.now());
  const rssAfterInit = L.rssMB();

  const out = { root: ROOT, initMs: +initMs.toFixed(3), rssAfterInitMB: rssAfterInit, rounds: {}, modes: {} };
  let fi = 0;
  const pick = (n) => {
    const arr = [];
    for (let i = 0; i < n; i++) arr.push(allFiles[(fi++) % allFiles.length]);
    return arr;
  };

  let lastBefore = rec.events.length;
  for (const [n, rounds] of [[1, 30], [3, 30], [10, 30]]) {
    const lats = [];
    const perRound = [];
    let missing = 0;
    let duplicates = 0;
    for (let r = 0; r < rounds; r++) {
      const paths = pick(n);
      const before = rec.events.length;
      const res = await measureRound(rec, paths, `m${n}_r${r}`, 0);
      lats.push(...res.latencies);
      missing += res.missing;
      duplicates += res.duplicates;
      perRound.push({ n: res.n, missing: res.missing, dups: res.duplicates, lat: res.latencies.map((x) => +x.toFixed(1)) });
      lastBefore = before;
    }
    out.modes[`modify_${n}_x${rounds}`] = {
      samples: lats.length,
      writes: n * rounds,
      missingEvents: missing,
      duplicatedPaths: duplicates,
      stats: L.stats(lats),
      perRound,
    };
  }

  // add / delete with latency
  const addLats = [];
  const delLats = [];
  const addDups = [];
  const delDups = [];
  const addedPaths = [];
  for (let r = 0; r < 30; r++) {
    const p = path.join(LAT_DIR, `new_${r}_${Date.now()}.txt`);
    const before = rec.events.length;
    const w0 = L.now();
    L.fs.writeFileSync(p, L.fileBody("new" + r, 200));
    const w1 = L.now();
    const ok = await rec.waitFor((rr) => rr.events.slice(before).some((e) => L.normPath(e.path) === L.normPath(p)), 3000);
    await L.sleep(50);
    const hits = rec.events.slice(before).filter((e) => L.normPath(e.path) === L.normPath(p));
    if (ok) {
      addLats.push(L.ms(w1, hits[0].t));
      addDups.push(hits.length);
      addedPaths.push(p);
    }
  }
  for (let r = 0; r < 30; r++) {
    const p = addedPaths[r % addedPaths.length];
    if (!p) continue;
    const before = rec.events.length;
    const w0 = L.now();
    L.fs.unlinkSync(p);
    const w1 = L.now();
    const ok = await rec.waitFor((rr) => rr.events.slice(before).some((e) => L.normPath(e.path) === L.normPath(p)), 3000);
    await L.sleep(50);
    const hits = rec.events.slice(before).filter((e) => L.normPath(e.path) === L.normPath(p));
    if (ok) {
      delLats.push(L.ms(w1, hits[0].t));
      delDups.push(hits.length);
    }
  }
  out.modes.add_1_x30 = {
    samples: addLats.length,
    missingEvents: 30 - addLats.length,
    eventCountsPerPath: addDups,
    stats: L.stats(addLats),
  };
  out.modes.delete_1_x30 = {
    samples: delLats.length,
    missingEvents: 30 - delLats.length,
    eventCountsPerPath: delDups,
    stats: L.stats(delLats),
  };

  // ordering + merge on one 10-file round
  {
    const paths = pick(10);
    const before = rec.events.length;
    await measureRound(rec, paths, "order", 0);
    out.order = orderCheck(rec, before, paths.map((p, i) => ({ p: L.normPath(p), t: i })));
    out.batchSizesSample = rec.batches.slice(-5).map((b) => b.n);
  }

  const rssEnd = L.rssMB();
  await L.close(sub);
  out.rssEndMB = rssEnd;
  out.totalEvents = rec.events.length;
  out.eventCounts = rec.counts();
  out.errors = rec.errors;
  out.selfCheck = {
    subscriptions: rec.subs,
    events: rec.events.length,
    sourceFilesAvailable: allFiles.length,
    targetUnderTempTree: L.normPath(ROOT).includes("/_bench/watch/"),
    errors: rec.errors.length,
  };
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.events > 0 && out.selfCheck.subscriptions === 1, "self-check events/subs");
  L.assert(!out.modes.modify_1_x30.stats.n || out.modes.modify_1_x30.stats.n >= 25, "1-file samples >=25");
  console.log(
    JSON.stringify({
      ok: true,
      initMs: out.initMs,
      rssAfterInitMB: rssAfterInit,
      rssEndMB: rssEnd,
      modify1: out.modes.modify_1_x30.stats,
      modify3: out.modes.modify_3_x30.stats,
      modify10: out.modes.modify_10_x30.stats,
      add: out.modes.add_1_x30,
      del: out.modes.delete_1_x30,
      order: out.order,
    })
  );
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
