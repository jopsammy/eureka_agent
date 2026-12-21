const L = require("./lib");
const path = require("path");

const ROOT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/tree70k";
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_quiescence.json";
const DIR = path.join(ROOT, "n1_0");

function collectFiles(n) {
  const out = [];
  const stack = [ROOT];
  while (stack.length && out.length < n) {
    const d = stack.pop();
    let ents;
    try {
      ents = L.fs.readdirSync(d, { withFileTypes: true });
    } catch (e) {
      continue;
    }
    for (const e of ents) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) stack.push(p);
      else if (e.isFile() && out.length < n) out.push(p);
    }
  }
  return out;
}

async function round(rec, files, n, intervalMs, tag) {
  const picked = [];
  for (let i = 0; i < n; i++) picked.push(files[(tag * 37 + i * 7) % files.length]);
  const before = rec.events.length;
  const send = [];
  for (let i = 0; i < n; i++) {
    const p = picked[i];
    const w0 = L.now();
    L.fs.writeFileSync(p, L.fileBody(`q${tag}_${i}`, 120 + i));
    const w1 = L.now();
    send.push({ path: L.normPath(p), t: w1 });
    if (intervalMs) await L.sleep(intervalMs);
  }
  const lastWrite = send[send.length - 1].t;
  const expected = new Set(send.map((s) => s.path));
  const deadline = 8000;
  const t0 = L.now();
  while (L.ms(t0, L.now()) < deadline) {
    const seen = new Set(rec.events.slice(before).map((e) => L.normPath(e.path)));
    let all = true;
    for (const p of expected) if (!seen.has(p)) { all = false; break; }
    if (all) break;
    await L.sleep(5);
  }
  await L.sleep(80);
  const evs = rec.events.slice(before);
  const seen = new Set(evs.map((e) => L.normPath(e.path)));
  const missing = [...expected].filter((p) => !seen.has(p)).length;
  let lastEventT = lastWrite;
  for (const e of evs) if (e.t > lastEventT) lastEventT = e.t;
  const perPath = new Map();
  for (const e of evs) {
    const k = L.normPath(e.path);
    perPath.set(k, (perPath.get(k) || 0) + 1);
  }
  const dups = [...perPath.entries()].filter(([k, c]) => expected.has(k) && c > 1).length;
  return {
    n,
    intervalMs,
    lastWriteToLastEventMs: +L.ms(lastWrite, lastEventT).toFixed(2),
    writeSpanMs: +L.ms(send[0].t, lastWrite).toFixed(1),
    events: evs.length,
    missing,
    duplicatedPaths: dups,
  };
}

async function main() {
  const files = collectFiles(3000);
  L.assert(files.length > 200, "self-check: file pool");
  const rec = new L.Recorder();
  const t0 = L.now();
  const sub = await L.subscribe(ROOT, rec);
  const initMs = L.ms(t0, L.now());
  const configs = [];
  for (const n of [1, 10, 100]) {
    for (const intervalMs of [0, 5, 50]) {
      const rounds = [];
      for (let r = 0; r < 20; r++) rounds.push(await round(rec, files, n, intervalMs, r + n * 100 + intervalMs * 10000));
      const tails = rounds.map((r) => r.lastWriteToLastEventMs);
      const derive = tails.slice(0, 10);
      const hold = tails.slice(10);
      const Tderive = +(2 * Math.max(...derive)).toFixed(1);
      const holdMiss = hold.filter((x) => x > Tderive).length;
      configs.push({
        n,
        intervalMs,
        samples: rounds.length,
        tailStats: L.stats(tails),
        missingEvents: rounds.reduce((a, r) => a + r.missing, 0),
        duplicatedPathsPerRound: rounds.reduce((a, r) => a + r.duplicatedPaths, 0),
        proposedThresholdMs: Tderive,
        holdoutRounds: hold.length,
        holdoutMisses: holdMiss,
        holdoutMissRate: +(holdMiss / hold.length).toFixed(3),
        writeSpanStats: L.stats(rounds.map((r) => r.writeSpanMs)),
        rawTails: tails,
      });
    }
  }
  const rss = L.rssMB();
  await L.close(sub);
  const out = {
    root: ROOT,
    initMs: +initMs.toFixed(2),
    rssMB: rss,
    configs,
    method:
      "tail = last write completion -> last event for any written path; threshold derived as 2*max(tail of first 10 rounds), validated on last 10 rounds",
    selfCheck: {
      subscriptions: rec.subs,
      events: rec.events.length,
      targetUnderTempTree: L.normPath(ROOT).includes("/_bench/watch/"),
      errors: rec.errors.length,
    },
    errors: rec.errors,
  };
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.subscriptions === 1 && out.selfCheck.events > 0, "self-check");
  console.log(
    JSON.stringify({
      ok: true,
      initMs: out.initMs,
      rssMB: rss,
      configs: configs.map((c) => ({
        n: c.n,
        iv: c.intervalMs,
        p50: c.tailStats.p50,
        p95: c.tailStats.p95,
        max: c.tailStats.max,
        miss: c.missingEvents,
        dup: c.duplicatedPathsPerRound,
        T: c.proposedThresholdMs,
        holdMiss: `${c.holdoutMisses}/${c.holdoutRounds}`,
      })),
    })
  );
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
