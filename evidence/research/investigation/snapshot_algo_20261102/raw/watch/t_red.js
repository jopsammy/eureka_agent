const L = require("./lib");
const path = require("path");
const crypto = require("crypto");

const ROOT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/red";
const CRASH = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/crash";
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_red.json";

function sha256File(p) {
  const h = crypto.createHash("sha256");
  h.update(L.fs.readFileSync(p));
  return h.digest("hex");
}
function isAssertionError(e) {
  return /AssertionError/.test(String((e && e.message) || e));
}
function twoRun(name, counterfactual, positive, note) {
  let threw = false;
  let cfErr = null;
  try {
    counterfactual();
  } catch (e) {
    threw = isAssertionError(e);
    cfErr = String((e && e.message) || e);
  }
  let posOk = false;
  let posErr = null;
  try {
    positive();
    posOk = true;
  } catch (e) {
    posErr = String((e && e.message) || e);
  }
  return { name, note, counterfactualThrewAssertionError: threw, counterfactualError: cfErr, positivePassed: posOk, positiveError: posErr, valid: threw && posOk };
}

async function main() {
  L.fs.rmSync(ROOT, { recursive: true, force: true });
  L.fs.mkdirSync(ROOT, { recursive: true });
  const rec = new L.Recorder();
  const sub = await L.subscribe(ROOT, rec);
  const cases = [];

  // J1: native event type on file creation is "create" (core maps create->add)
  const p1 = path.join(ROOT, "j1.txt");
  L.fs.writeFileSync(p1, L.fileBody("j1", 200));
  await rec.waitFor((r) => r.events.some((e) => L.normPath(e.path) === L.normPath(p1)), 3000);
  await L.sleep(120);
  const ev1 = rec.events.filter((e) => L.normPath(e.path) === L.normPath(p1));
  cases.push(twoRun(
    "J1_native_type_create",
    () => L.assert(ev1.every((e) => e.type === "add"), "counterfactual: parcel emits 'add'"),
    () => L.assert(ev1.some((e) => e.type === "create"), "parcel emits 'create'"),
    "opencode core maps create->add; native type is create"
  ));

  // J2: no loss for a controlled 100-file burst
  {
    const before = rec.events.length;
    const paths = [];
    for (let i = 0; i < 100; i++) {
      const p = path.join(ROOT, `j2_${i}.txt`);
      paths.push(p);
      L.fs.writeFileSync(p, L.fileBody("j2", 180));
    }
    const expected = new Set(paths.map((p) => L.normPath(p)));
    await rec.waitFor((r) => {
      const seen = new Set(r.events.slice(before).map((e) => L.normPath(e.path)));
      for (const p of expected) if (!seen.has(p)) return false;
      return true;
    }, 5000);
    await L.sleep(150);
    const seen = new Set(rec.events.slice(before).map((e) => L.normPath(e.path)));
    let missing = 0;
    for (const p of expected) if (!seen.has(p)) missing++;
    cases.push(twoRun(
      "J2_burst_100_no_loss",
      () => L.assert(missing > 0, "counterfactual: some of 100 events lost"),
      () => L.assert(missing === 0, "all 100 create events observed"),
      "loss judgment must be able to red"
    ));
  }

  // J3: batching floor ~50ms
  {
    const p = path.join(ROOT, "j3.txt");
    L.fs.writeFileSync(p, L.fileBody("j3a", 200));
    await L.sleep(300);
    const lats = [];
    for (let i = 0; i < 5; i++) {
      const before = rec.events.length;
      const w0 = L.now();
      L.fs.writeFileSync(p, L.fileBody("j3b" + i, 220));
      const w1 = L.now();
      await rec.waitFor((r) => r.events.slice(before).some((e) => L.normPath(e.path) === L.normPath(p)), 3000);
      const hit = rec.events.slice(before).filter((e) => L.normPath(e.path) === L.normPath(p));
      if (hit.length) lats.push(L.ms(w1, hit[0].t));
      await L.sleep(150);
    }
    lats.sort((a, b) => a - b);
    const med = lats[Math.floor(lats.length / 2)];
    cases.push(twoRun(
      "J3_latency_floor_ge_40ms",
      () => L.assert(med < 5, "counterfactual: delivery under 5ms"),
      () => L.assert(med >= 40 && med <= 500, `median latency in [40,500]ms (got ${med && med.toFixed(1)})`),
      "parcel windows backend aggregates ~50ms"
    ));
    cases.push({ name: "J3_observed_median_ms", value: med ? +med.toFixed(2) : null, samples: lats.length });
  }

  // J4: sha256 distinguishes half-written file from full content
  {
    const half = path.join(CRASH, "inplace.bin");
    const exists = L.fs.existsSync(half);
    if (exists) {
      const size = L.fs.statSync(half).size;
      const hHalf = sha256File(half);
      const full = crypto.createHash("sha256");
      const CH = 64 * 1024;
      const buf = Buffer.alloc(CH);
      for (let i = 0; i < CH; i++) buf[i] = (i * 31 + 7) & 0xff;
      let left = 5 * 1024 * 1024;
      while (left > 0) {
        const n = Math.min(CH, left);
        full.update(buf.subarray(0, n));
        left -= n;
      }
      const hFull = full.digest("hex");
      cases.push(twoRun(
        "J4_hash_distinguishes_half",
        () => L.assert(hHalf === hFull, "counterfactual: half-size hash equals full hash"),
        () => L.assert(hHalf !== hFull && size < 5 * 1024 * 1024, `half(${size}B) hash differs from full`),
        "sha256 of truncated file cannot equal full-content sha256"
      ));
    }
  }

  // J5: CPU instrument
  {
    const c0 = process.cpuUsage();
    const t0 = L.now();
    await L.sleep(2000);
    const wall = L.ms(t0, L.now());
    const c1 = process.cpuUsage();
    const idleCpuMs = (c1.user + c1.system - c0.user - c0.system) / 1000;
    cases.push(twoRun(
      "J5_cpu_instrument_floor",
      () => L.assert(idleCpuMs > 500, "counterfactual: idle consumes >500ms/2s"),
      () => L.assert(idleCpuMs < 300, `idle cpu ${idleCpuMs.toFixed(1)}ms over ${wall.toFixed(0)}ms`),
      "idle CPU measurement floor"
    ));
  }

  await L.close(sub);
  const out = { cases, allValid: cases.filter((c) => c.name.startsWith("J") && c.name.includes("_") && c.counterfactualThrewAssertionError !== undefined).every((c) => c.valid), selfCheck: { subscriptions: rec.subs, events: rec.events.length, targetUnderTempTree: L.normPath(ROOT).includes("/_bench/watch/red") } };
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.subscriptions === 1 && out.selfCheck.events > 0, "self-check events/subs");
  L.assert(out.allValid, "all red-first cases valid");
  console.log(JSON.stringify({ ok: true, allValid: out.allValid, cases: cases.map((c) => ({ name: c.name, cf: c.counterfactualThrewAssertionError, pos: c.positivePassed, valid: c.valid, value: c.value, med: c.name === "J3_observed_median_ms" ? c.value : undefined })) }));
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
