// Crash test writer. argv: <target> <mode:inplace|atomic> <totalBytes> <chunkBytes> <delayMs> <tmpPath>
const fs = require("fs");
const [target, mode, totalArg, chunkArg, delayArg, tmpArg] = process.argv.slice(2);
const total = parseInt(totalArg, 10);
const chunk = parseInt(chunkArg || "65536", 10);
const delay = parseInt(delayArg || "15", 10);
const writePath = mode === "atomic" ? tmpArg : target;
const fd = fs.openSync(writePath, "w");
process.stdout.write(JSON.stringify({ event: "ready", pid: process.pid, writePath, size: 0 }) + "\n");
let written = 0;
// deterministic non-repeating-ish content
const buf = Buffer.alloc(chunk);
for (let i = 0; i < chunk; i++) buf[i] = (i * 31 + 7) & 0xff;
function tick() {
  if (written >= total) {
    fs.fsyncSync(fd);
    fs.closeSync(fd);
    if (mode === "atomic") fs.renameSync(tmpArg, target);
    process.stdout.write(JSON.stringify({ event: "done", pid: process.pid, size: written }) + "\n");
    return;
  }
  const n = Math.min(chunk, total - written);
  fs.writeSync(fd, buf, 0, n);
  written += n;
  try {
    fs.fsyncSync(fd);
  } catch (e) {}
  process.stdout.write(JSON.stringify({ event: "progress", pid: process.pid, size: written }) + "\n");
  setTimeout(tick, delay);
}
tick();
