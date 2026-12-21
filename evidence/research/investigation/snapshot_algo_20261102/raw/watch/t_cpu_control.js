const L = require("./lib");
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_cpu_control.json";

function cpuMs() {
  const c = process.cpuUsage();
  return (c.user + c.system) / 1000;
}

async function main() {
  const idle0 = cpuMs();
  const t0 = L.now();
  await L.sleep(2000);
  const idleMs = L.ms(t0, L.now());
  const idleCpu = cpuMs() - idle0;

  const busy0 = cpuMs();
  const t1 = L.now();
  const end = Date.now() + 2000;
  let x = 0;
  while (Date.now() < end) {
    for (let i = 0; i < 100000; i++) x = (x + i * 1.000001) % 1e9;
  }
  const busyMs = L.ms(t1, L.now());
  const busyCpu = cpuMs() - busy0;

  const out = {
    idle: { wallMs: +idleMs.toFixed(0), cpuMs: +idleCpu.toFixed(1) },
    busy: { wallMs: +busyMs.toFixed(0), cpuMs: +busyCpu.toFixed(1), x },
    instrumentDetectsCpu: busyCpu > 1000 && idleCpu < 100,
  };
  L.writeJson(OUT, out);
  // red-first: counterfactual "instrument cannot detect CPU" must fail
  let redOk = false;
  try {
    L.assert(busyCpu < 10, "counterfactual: busy loop consumes <10ms CPU");
  } catch (e) {
    redOk = /AssertionError/.test(String(e));
  }
  out.redProofCounterfactualThrew = redOk;
  L.writeJson(OUT, out);
  L.assert(out.instrumentDetectsCpu, "instrument must detect CPU");
  L.assert(redOk, "counterfactual must throw AssertionError");
  console.log(JSON.stringify({ ok: true, ...out }));
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
