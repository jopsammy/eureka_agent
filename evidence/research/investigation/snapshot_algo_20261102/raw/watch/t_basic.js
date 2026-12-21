const L = require("./lib");
const path = require("path");

const ROOT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/basic";
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_basic.json";
const MAP = { create: "add", update: "change", delete: "unlink" };

async function main() {
  L.fs.rmSync(ROOT, { recursive: true, force: true });
  L.fs.mkdirSync(path.join(ROOT, "sub"), { recursive: true });

  const rec = new L.Recorder();
  const t0 = L.now();
  const sub = await L.subscribe(ROOT, rec);
  const initMs = L.ms(t0, L.now());
  L.assert(rec.subs === 1, "subscription count must be 1");
  L.assert(rec.errors.length === 0, "no errors during init");

  const results = {};
  const target = (p) => L.normPath(p);
  const ops = [
    ["add", path.join(ROOT, "a.txt"), () => L.fs.writeFileSync(path.join(ROOT, "a.txt"), L.fileBody("a", 200))],
    ["change_direct", path.join(ROOT, "a.txt"), () => L.fs.writeFileSync(path.join(ROOT, "a.txt"), L.fileBody("a2", 300))],
    ["change_atomic", path.join(ROOT, "a.txt"), () => {
      const tmp = path.join(ROOT, ".a.txt.tmp");
      L.fs.writeFileSync(tmp, L.fileBody("a3", 300));
      L.fs.renameSync(tmp, path.join(ROOT, "a.txt"));
    }],
    ["add_sub", path.join(ROOT, "sub", "b.txt"), () => L.fs.writeFileSync(path.join(ROOT, "sub", "b.txt"), L.fileBody("b", 150))],
    ["unlink", path.join(ROOT, "a.txt"), () => L.fs.unlinkSync(path.join(ROOT, "a.txt"))],
    ["mkdir", path.join(ROOT, "newdir"), () => L.fs.mkdirSync(path.join(ROOT, "newdir"))],
    ["unlink_dir_file", path.join(ROOT, "sub", "b.txt"), () => L.fs.unlinkSync(path.join(ROOT, "sub", "b.txt"))],
  ];
  const lat = [];
  for (const [name, p, act] of ops) {
    const before = rec.events.length;
    const w0 = L.now();
    act();
    const w1 = L.now();
    const ok = await rec.waitFor((r) => r.events.slice(before).some((e) => target(e.path) === target(p)), 5000);
    await L.sleep(120); // collect trailing duplicates
    const hit = rec.events.slice(before).filter((e) => target(e.path) === target(p));
    results[name] = {
      writeMs: +L.ms(w0, w1).toFixed(3),
      arrived: ok,
      nativeTypes: hit.map((e) => e.type),
      mappedTypes: hit.map((e) => MAP[e.type] || e.type),
      eventCountForPath: hit.length,
      latencyMs: hit.length ? +L.ms(w1, hit[0].t).toFixed(3) : null,
    };
    if (ok) lat.push(L.ms(w1, hit[0].t));
  }

  const all = rec.counts();
  await L.close(sub);
  const rss = L.rssMB();
  const errs = rec.errors;

  const selfCheck = {
    subscriptions: rec.subs,
    events: rec.events.length,
    targetUnderTempTree: L.normPath(ROOT).includes("/_bench/watch/"),
    expectedRootOwner: ROOT,
    errors: errs.length,
  };
  const payload = {
    root: ROOT,
    parcelVersion: require(L.PARCEL + "/package.json").version,
    nativeEventTypesObserved: Object.keys(all),
    mappingUsed: MAP,
    initMs: +initMs.toFixed(3),
    rssMB: rss,
    ops: results,
    eventCounts: all,
    totalEvents: rec.events.length,
    errors: errs,
    latencyStats: L.stats(lat),
    selfCheck,
  };
  L.writeJson(OUT, payload);

  L.assert(selfCheck.events > 0 && selfCheck.subscriptions === 1, "self-check: events>0 and subs==1");
  L.assert(results.add.nativeTypes.includes("create"), "add -> create");
  L.assert(results.change_direct.nativeTypes.includes("update"), "change -> update");
  L.assert(results.unlink.nativeTypes.includes("delete"), "unlink -> delete");
  L.assert(errs.length === 0, "no callback errors");

  console.log(JSON.stringify({ ok: true, initMs: payload.initMs, rssMB: rss, counts: all, ops: results }));
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
