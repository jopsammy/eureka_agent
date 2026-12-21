const L = require("./lib");

const BASE = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch";
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_cost.json";

function cpuNow() {
  return process.cpuUsage();
}
function cpuMicros(c) {
  return c.user + c.system;
}

async function measure(label, dir, idleMs) {
  const rec = new L.Recorder();
  const c0 = cpuNow();
  const wall0 = L.now();
  let sub = null;
  if (dir) sub = await L.subscribe(dir, rec);
  const initDone = L.now();
  const rssAfterInit = L.rssMB();
  const cInit = cpuNow();
  const eventsAtInit = rec.events.length;
  await L.sleep(idleMs);
  const c1 = cpuNow();
  const wall1 = L.now();
  const rssEnd = L.rssMB();
  const wallMs = L.ms(wall0, wall1);
  const idleWallMs = L.ms(initDone, wall1);
  const idleCpuUs = cpuMicros(c1) - cpuMicros(cInit);
  const initCpuUs = cpuMicros(cInit) - cpuMicros(c0);
  if (sub) await L.close(sub);
  return {
    label,
    dir,
    subscribed: !!dir,
    initMs: +L.ms(wall0, initDone).toFixed(2),
    initCpuMs: +(initCpuUs / 1000).toFixed(1),
    idleWallMs: +idleWallMs.toFixed(0),
    idleCpuMs: +(idleCpuUs / 1000).toFixed(1),
    idleCpuPercent: +((idleCpuUs / 1000 / idleWallMs) * 100).toFixed(3),
    rssAfterInitMB: rssAfterInit,
    rssEndMB: rssEnd,
    eventsDuringIdle: rec.events.length - eventsAtInit,
    errors: rec.errors.length,
    selfCheck: {
      subscriptions: rec.subs,
      targetUnderTempTree: dir ? L.normPath(dir).includes("/_bench/watch/") : true,
      idleObserved: idleWallMs >= idleMs - 100,
    },
  };
}

async function main() {
  const out = { cases: [] };
  out.cases.push(await measure("baseline_no_watcher", null, 30000));
  out.cases.push(await measure("tree1k_1210files", BASE + "/tree1k", 60000));
  out.cases.push(await measure("tree70k_70000files", BASE + "/tree70k", 60000));
  out.selfCheck = {
    allIdleObserved: out.cases.every((c) => c.selfCheck.idleObserved),
    tempTreeOnly: out.cases.every((c) => c.selfCheck.targetUnderTempTree),
  };
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.allIdleObserved, "idle windows observed");
  L.assert(out.selfCheck.tempTreeOnly, "temp tree only");
  console.log(JSON.stringify({ ok: true, cases: out.cases.map((c) => ({ label: c.label, initMs: c.initMs, idleCpuPercent: c.idleCpuPercent, idleCpuMs: c.idleCpuMs, rssAfterInitMB: c.rssAfterInitMB, rssEndMB: c.rssEndMB, eventsDuringIdle: c.eventsDuringIdle })) }));
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
