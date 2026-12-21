const L = require("./lib");
const path = require("path");
const crypto = require("crypto");
const { spawn } = require("child_process");

const ROOT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/_bench/watch/crash";
const OUT = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/res_crash.json";
const WRITER = "D:/eureka_agent/test_reports/investigation/snapshot_algo_20261102/raw/watch/crash_writer.js";
const FULL = 5 * 1024 * 1024;
const CHUNK = 64 * 1024;

function sha256File(p) {
  const h = crypto.createHash("sha256");
  const fd = L.fs.openSync(p, "r");
  const buf = Buffer.alloc(1 << 20);
  let n;
  while ((n = L.fs.readSync(fd, buf, 0, buf.length, null)) > 0) h.update(buf.subarray(0, n));
  L.fs.closeSync(fd);
  return h.digest("hex");
}

function prefixHash(nBytes) {
  const h = crypto.createHash("sha256");
  const buf = Buffer.alloc(CHUNK);
  for (let i = 0; i < CHUNK; i++) buf[i] = (i * 31 + 7) & 0xff;
  let left = nBytes;
  while (left > 0) {
    const n = Math.min(CHUNK, left);
    h.update(buf.subarray(0, n));
    left -= n;
  }
  return h.digest("hex");
}

function runChild(mode, target, tmp, killAtBytes) {
  return new Promise((resolve, reject) => {
    const before = MODE_REC.events.length;
    const child = spawn(process.execPath, [WRITER, target, mode, String(FULL), String(CHUNK), "15", tmp], {
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let buf = "";
    let pid = null;
    let lastSize = 0;
    let killedAt = null;
    child.stdout.on("data", (d) => {
      buf += d;
      let idx;
      while ((idx = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, idx);
        buf = buf.slice(idx + 1);
        let msg;
        try {
          msg = JSON.parse(line);
        } catch (e) {
          continue;
        }
        if (msg.pid) pid = msg.pid;
        if (msg.size) lastSize = msg.size;
        if (msg.event === "progress" && msg.size >= killAtBytes && killedAt === null) {
          killedAt = msg.size;
          try {
            child.kill();
          } catch (e) {}
        }
      }
    });
    let stderr = "";
    child.stderr.on("data", (d) => (stderr += d));
    child.on("exit", async (code, signal) => {
      await L.sleep(1500); // allow trailing watcher events
      const evs = MODE_REC.events.slice(before);
      resolve({ mode, pid, killedAt, lastReportedSize: lastSize, exitCode: code, signal, stderr: stderr.slice(-200), events: evs });
    });
    child.on("error", reject);
  });
}

let MODE_REC = null;

async function main() {
  L.fs.rmSync(ROOT, { recursive: true, force: true });
  L.fs.mkdirSync(ROOT, { recursive: true });
  const rec = new L.Recorder();
  MODE_REC = rec;
  const sub = await L.subscribe(ROOT, rec);

  const pre = Buffer.alloc(1024 * 1024, 0x41);
  const targetA = path.join(ROOT, "inplace.bin");
  const targetB = path.join(ROOT, "atomic.bin");
  const tmpB = path.join(ROOT, "atomic.bin.tmp");
  L.fs.writeFileSync(targetA, pre);
  L.fs.writeFileSync(targetB, pre);
  const h0 = sha256File(targetA);
  const hFull = prefixHash(FULL);
  await L.sleep(200);

  const a = await runChild("inplace", targetA, null, 2 * 1024 * 1024);
  const sizeA = L.fs.statSync(targetA).size;
  const hA = sha256File(targetA);
  const prefixMatchA = hA === prefixHash(sizeA);
  const aEvents = a.events.filter((e) => L.normPath(e.path) === L.normPath(targetA));
  const aCreate = aEvents.filter((e) => e.type === "create").length;
  const aUpdate = aEvents.filter((e) => e.type === "update").length;
  const aDelete = aEvents.filter((e) => e.type === "delete").length;

  const b = await runChild("atomic", targetB, tmpB, 2 * 1024 * 1024);
  const sizeB = L.fs.statSync(targetB).size;
  const hB = sha256File(targetB);
  const tmpExists = L.fs.existsSync(tmpB);
  const sizeTmp = tmpExists ? L.fs.statSync(tmpB).size : null;
  const bTargetEvents = b.events.filter((e) => L.normPath(e.path) === L.normPath(targetB));
  const bTmpEvents = b.events.filter((e) => L.normPath(e.path) === L.normPath(tmpB));

  const out = {
    root: ROOT,
    fullBytes: FULL,
    chunkBytes: CHUNK,
    hashFullExpected: hFull,
    caseInplace: {
      pid: a.pid,
      killAtReportedBytes: a.killedAt,
      exitCode: a.exitCode,
      signal: a.signal,
      finalSize: sizeA,
      sizeEqualsChunkMultiple: sizeA % CHUNK === 0,
      finalSizeLessThanFull: sizeA < FULL,
      hashBefore: h0,
      hashAfterHalf: hA,
      hashChanged: hA !== h0,
      hashEqualsFull: hA === hFull,
      contentIsCleanPrefix: prefixMatchA,
      hashIdentifiesChange: hA !== h0,
      hashIdentifiesHalfVsFull: hA !== hFull,
      watcherEventsForTarget: { total: aEvents.length, create: aCreate, update: aUpdate, delete: aDelete },
    },
    caseAtomic: {
      pid: b.pid,
      killAtReportedBytes: b.killedAt,
      exitCode: b.exitCode,
      signal: b.signal,
      targetFinalSize: sizeB,
      targetHashUnchangedFromBefore: hB === h0,
      targetHashBefore: h0,
      targetHashAfter: hB,
      tmpExists,
      tmpSize: sizeTmp,
      tmpIsCleanPrefix: sizeTmp !== null ? sha256File(tmpB) === prefixHash(sizeTmp) : null,
      targetEvents: { total: bTargetEvents.length, types: bTargetEvents.map((e) => e.type) },
      tmpEvents: { total: bTmpEvents.length, types: bTmpEvents.map((e) => e.type) },
    },
    selfCheck: {
      subscriptions: rec.subs,
      events: rec.events.length,
      childPidRecorded: !!(a.pid && b.pid),
      targetUnderTempTree: L.normPath(ROOT).includes("/_bench/watch/crash"),
      writePathOwnerMatchesSpawn: a.pid > 0 && b.pid > 0,
      errors: rec.errors.length,
    },
    errors: rec.errors,
  };
  await L.close(sub);
  L.writeJson(OUT, out);
  L.assert(out.selfCheck.subscriptions === 1, "self-check subs==1");
  L.assert(out.selfCheck.events > 0, "self-check events>0");
  L.assert(out.selfCheck.childPidRecorded, "self-check child pids");
  console.log(JSON.stringify({ ok: true, ...out.caseInplace, atomic: out.caseAtomic, selfCheck: out.selfCheck }));
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, error: String((e && e.stack) || e) }));
  process.exit(1);
});
