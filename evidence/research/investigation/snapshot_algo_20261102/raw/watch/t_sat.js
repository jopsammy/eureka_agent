const L = require("./lib");
const path = require("path");
const { spawn } = require("child_process");

const BASE = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch";
const ROOT = path.join(BASE, "sat");
const RAW = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch";
const OUT = path.join(RAW, "res_sat.json");
const WRITER = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/burst_writer.js";

async function quiesce(rec, quietMs, maxMs) {
  const t0 = L.now();
  let lastCount = rec.events.length;
  let lastChange = L.now();
  while (L.ms(t0, L.now()) < maxMs) {
    await L.sleep(100);
    if (rec.events.length !== lastCount) {
      lastCount = rec.events.length;
      lastChange = L.now();
    } else if (L.ms(lastChange, L.now()) >= quietMs) {
      return { settled: true, waitMs: +L.ms(t0, L.now()).toFixed(0) };
    }
  }
  return { settled: false, waitMs: +L.ms(t0, L.now()).toFixed(0) };
}

function child(count, tag, conc) {
  return new Promise((resolve) => {
    const outFile = path.join(RAW, `sat_child_${tag}.json`);
    const c = spawn(process.execPath, [WRITER, ROOT, String(count), "create", tag, String(conc), outFile], {
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let so = "";
    let se = "";
    c.stdout.on("data", (d) => (so += d));
    c.stderr.on("data", (d) => (se += d));
    const t = setTimeout(() => {
      try {
        c.kill();
      } catch (e) {}
    }, 200000);
    c.on("exit", (code) => {
      clearTimeout(t);
      let p = null;
      try {
        p = JSON.parse(L.fs.readFileSync(outFile, "utf8"));
        L.fs.unlinkSync(outFile);
      } catch (e) {}
      resolve({ code, payload: p, stderr: se.slice(-200) });
    });
  });
}

async function main() {
  L.fs.rmSync(ROOT, { recursive: true, force: true });
  L.fs.mkdirSync(ROOT, { recursive: true });
  const rec = new L.Recorder();
  const sub = await L.subscribe(ROOT, rec);
  const out = { root: ROOT, cases: [] };
  const cases = [
    { name: "single_50k_conc256", writers: [{ count: 50000, tag: "s1", conc: 256 }] },
    { name: "dual_25k_conc128", writers: [{ count: 25000, tag: "s2", conc: 128 }, { count: 25000, tag: "s3", conc: 128 }] },
  ];
  for (const cs of cases) {
    const before = rec.events.length;
    const t0 = L.now();
    const rs = await Promise.all(cs.writers.map((w) => child(w.count, w.tag, w.conc)));
    const wallMs = L.ms(t0, L.now());
    const q = await quiesce(rec, 1500, 180000);
    const evs = rec.events.slice(before);
    const planned = [];
    for (const r of rs) if (r.payload) planned.push(...r.payload.paths);
    const expected = new Set(planned.map((p) => L.normPath(p)));
    const seen = new Set(evs.map((e) => L.normPath(e.path)));
    let missing = 0;
    for (const p of expected) if (!seen.has(p)) missing++;
    out.cases.push({
      name: cs.name,
      writers: rs.map((r) => ({ exitCode: r.code, pid: r.payload && r.payload.pid, written: r.payload && r.payload.written, elapsedMs: r.payload && r.payload.elapsedMs, ratePerS: r.payload && r.payload.ratePerS })),
      wallMs: +wallMs.toFixed(0),
      aggregateRatePerS: +(planned.length / (wallMs / 1000)).toFixed(0),
      quiesce: q,
      eventsReceived: evs.length,
      uniquePaths: seen.size,
      planned: expected.size,
      missingPaths: missing,
      lossRate: expected.size ? +(missing / expected.size).toFixed(5) : null,
      errorCallbacks: rec.errors.length,
      maxObservedBatch: Math.max(0, ...rec.batches.slice(-20000).map((b) => b.n)),
    });
    // cleanup case files before next case
    for (const f of L.fs.readdirSync(ROOT)) {
      try {
        L.fs.unlinkSync(path.join(ROOT, f));
      } catch (e) {}
    }
    await L.sleep(500);
  }
  await L.close(sub);
  out.selfCheck = {
    subscriptions: rec.subs,
    events: rec.events.length,
    targetUnderTempTree: L.normPath(ROOT).includes("/_bench/watch/sat"),
    allCasesEvents: out.cases.every((c) => c.eventsReceived > 0),
    errorCallbacks: rec.errors.length,
  };
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.subscriptions === 1 && out.selfCheck.events > 0, "self-check");
  console.log(JSON.stringify({ ok: true, cases: out.cases, selfCheck: out.selfCheck }));
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
