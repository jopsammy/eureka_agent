const L = require("./lib");
const path = require("path");
const { spawn } = require("child_process");

const ROOT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/tree70k";
const RAW = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch";
const OUT = path.join(RAW, "res_burst.json");
const WRITER = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/burst_writer.js";

function norm(p) {
  return L.normPath(p);
}

async function quiesce(rec, quietMs, maxMs) {
  const t0 = L.now();
  let lastCount = rec.events.length;
  let lastChange = L.now();
  while (L.ms(t0, L.now()) < maxMs) {
    await L.sleep(50);
    if (rec.events.length !== lastCount) {
      lastCount = rec.events.length;
      lastChange = L.now();
    } else if (L.ms(lastChange, L.now()) >= quietMs) {
      return { settled: true, waitMs: +L.ms(t0, L.now()).toFixed(0) };
    }
  }
  return { settled: false, waitMs: +L.ms(t0, L.now()).toFixed(0) };
}

async function runInProc(rec, count, mode, tag) {
  const before = rec.events.length;
  const t0 = L.now();
  let done = 0;
  const body = Buffer.from("y".repeat(256));
  let targets;
  if (mode === "modify") {
    targets = [];
    const stack = [ROOT];
    while (stack.length && targets.length < count) {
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
        else if (e.isFile() && targets.length < count) targets.push(p);
      }
    }
  } else {
    targets = Array.from({ length: count }, (_, i) => path.join(ROOT, `ip_${tag}_${i}.bin`));
  }
  let idx = 0;
  async function worker() {
    while (true) {
      const i = idx++;
      if (i >= targets.length) return;
      try {
        await L.fs.promises.writeFile(targets[i], body);
        done++;
      } catch (e) {}
    }
  }
  await Promise.all(Array.from({ length: 64 }, () => worker()));
  const writeMs = L.ms(t0, L.now());
  const q = await quiesce(rec, 1200, 60000);
  const evs = rec.events.slice(before);
  const expected = new Set(targets.map(norm));
  const seen = new Set(evs.map((e) => norm(e.path)));
  let missing = 0;
  for (const p of expected) if (!seen.has(p)) missing++;
  const extra = [...seen].filter((p) => !expected.has(p)).length;
  return {
    runner: "inproc",
    mode,
    requested: count,
    written: done,
    writeElapsedMs: +writeMs.toFixed(0),
    writeRatePerS: +(done / (writeMs / 1000)).toFixed(0),
    quiesce: q,
    eventsReceived: evs.length,
    uniquePathsWithEvents: seen.size,
    missingPaths: missing,
    extraPaths: extra,
    errorCallbacks: rec.errors.length,
    errorSamples: rec.errors.slice(0, 5).map((e) => ({ code: e.code, message: e.message })),
    maxBatch: Math.max(0, ...rec.batches.slice(-5000).map((b) => b.n)),
  };
}

function runChild(rec, count, mode, tag) {
  return new Promise((resolve, reject) => {
    const outFile = path.join(RAW, `burst_child_${mode}_${tag}.json`);
    const before = rec.events.length;
    const t0 = L.now();
    const child = spawn(
      process.execPath,
      [WRITER, ROOT, String(count), mode, tag, "64", outFile],
      { windowsHide: true, stdio: ["ignore", "pipe", "pipe"] }
    );
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (d) => (stdout += d));
    child.stderr.on("data", (d) => (stderr += d));
    const killTimer = setTimeout(() => {
      try {
        child.kill();
      } catch (e) {}
    }, 180000);
    child.on("exit", async (code) => {
      clearTimeout(killTimer);
      const writeElapsedMs = L.ms(t0, L.now());
      let payload = null;
      try {
        payload = JSON.parse(L.fs.readFileSync(outFile, "utf8"));
        L.fs.unlinkSync(outFile);
      } catch (e) {}
      const q = await quiesce(rec, 1200, 60000);
      const evs = rec.events.slice(before);
      const planned = payload ? payload.paths : [];
      const expected = new Set(planned.map(norm));
      const seen = new Set(evs.map((e) => norm(e.path)));
      let missing = 0;
      for (const p of expected) if (!seen.has(p)) missing++;
      resolve({
        runner: "childproc",
        mode,
        requested: count,
        written: payload ? payload.written : null,
        childWriteElapsedMs: payload ? payload.elapsedMs : null,
        wallElapsedMs: +writeElapsedMs.toFixed(0),
        childRatePerS: payload ? payload.ratePerS : null,
        childPid: payload ? payload.pid : null,
        childExitCode: code,
        quiesce: q,
        eventsReceived: evs.length,
        uniquePathsWithEvents: seen.size,
        missingPaths: missing,
        errorCallbacks: rec.errors.length,
        errorSamples: rec.errors.slice(0, 5).map((e) => ({ code: e.code, message: e.message })),
        stderrTail: stderr.slice(-300),
      });
    });
    child.on("error", (e) => reject(e));
  });
}

async function main() {
  const rec = new L.Recorder();
  const t0 = L.now();
  const sub = await L.subscribe(ROOT, rec);
  const initMs = L.ms(t0, L.now());
  const rssStart = L.rssMB();
  const cases = [];
  const dirs = {};

  cases.push(await runInProc(rec, 5000, "create", "a"));
  cases.push(await runInProc(rec, 5000, "modify", "b"));
  cases.push(await runInProc(rec, 20000, "create", "c"));
  cases.push(await runChild(rec, 5000, "create", "d"));
  cases.push(await runChild(rec, 20000, "create", "e"));

  // long-silence then burst (simulate watcher suspension recovery)
  const idleStart = L.now();
  let idle = { requestedIdleMs: 10000, actualIdleMs: 0 };
  const waitUntil = L.ms(idleStart, L.now()) + 10000;
  while (L.ms(idleStart, L.now()) < 10000) await L.sleep(100);
  idle.actualIdleMs = +L.ms(idleStart, L.now()).toFixed(0);
  idle.eventsDuringIdle = rec.events.filter((e) => e.t >= idleStart).length;
  cases.push(await runChild(rec, 2000, "create", "f"));
  // cleanup burst files to keep tree consistent (measure before delete)
  let cleaned = 0;
  for (const f of L.fs.readdirSync(ROOT)) {
    if (f.startsWith("burst_") || f.startsWith("ip_")) {
      try {
        L.fs.unlinkSync(path.join(ROOT, f));
        cleaned++;
      } catch (e) {}
    }
  }

  const rssEnd = L.rssMB();
  await L.close(sub);
  const out = {
    root: ROOT,
    initMs: +initMs.toFixed(2),
    rssStartMB: rssStart,
    rssEndMB: rssEnd,
    burstDefinitionNote:
      "per-file metadata latency on this NTFS volume prevents a literal <=1s burst at these counts; achieved wall time and rate are reported per case",
    cases,
    afterBurstCleanup: cleaned,
    totalEvents: rec.events.length,
    eventCounts: rec.counts(),
    errors: rec.errors.length,
    selfCheck: {
      subscriptions: rec.subs,
      events: rec.events.length,
      targetUnderTempTree: norm(ROOT).includes("/_bench/watch/"),
      allCasesProducedEvents: cases.every((c) => c.eventsReceived > 0),
      errorCallbacks: rec.errors.length,
    },
  };
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.subscriptions === 1, "self-check subs==1");
  L.assert(out.selfCheck.events > 0, "self-check events>0");
  console.log(
    JSON.stringify({
      ok: true,
      initMs: out.initMs,
      rssStartMB: rssStart,
      rssEndMB: rssEnd,
      cases: cases.map((c) => ({
        runner: c.runner,
        mode: c.mode,
        requested: c.requested,
        written: c.written,
        writeElapsedMs: c.writeElapsedMs ?? c.childWriteElapsedMs,
        rate: c.writeRatePerS ?? c.childRatePerS,
        events: c.eventsReceived,
        unique: c.uniquePathsWithEvents,
        missing: c.missingPaths,
        errs: c.errorCallbacks,
      })),
      idle,
      totalEvents: out.totalEvents,
    })
  );
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
