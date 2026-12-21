// Child writer: creates N files (mode=create) or rewrites N existing files (mode=modify).
// argv: <root> <count> <mode> <tag> <concurrency> <outFile>
const fs = require("fs");
const path = require("path");

const [root, countArg, mode = "create", tag = "c", concArg = "64", outFile] = process.argv.slice(2);
const count = parseInt(countArg, 10);
const conc = parseInt(concArg, 10);

function listExisting(limit) {
  const out = [];
  const stack = [root];
  while (stack.length && out.length < limit) {
    const d = stack.pop();
    let ents;
    try {
      ents = fs.readdirSync(d, { withFileTypes: true });
    } catch (e) {
      continue;
    }
    for (const e of ents) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) stack.push(p);
      else if (e.isFile()) out.push(p);
    }
  }
  return out;
}

async function main() {
  const t0 = process.hrtime.bigint();
  const targets = mode === "modify" ? listExisting(count) : Array.from({ length: count }, (_, i) => path.join(root, `burst_${tag}_${i}.bin`));
  let idx = 0;
  let done = 0;
  const body = Buffer.from("x".repeat(256));
  async function worker() {
    while (true) {
      const i = idx++;
      if (i >= targets.length) return;
      try {
        await fs.promises.writeFile(targets[i], body);
        done++;
      } catch (e) {}
    }
  }
  await Promise.all(Array.from({ length: Math.min(conc, targets.length) }, () => worker()));
  const elapsedMs = Number(process.hrtime.bigint() - t0) / 1e6;
  const payload = {
    pid: process.pid,
    mode,
    requested: count,
    planned: targets.length,
    written: done,
    elapsedMs: +elapsedMs.toFixed(1),
    ratePerS: +(done / (elapsedMs / 1000)).toFixed(1),
    rssMB: Math.round(process.memoryUsage().rss / 1048576),
    paths: targets,
  };
  if (outFile) fs.writeFileSync(outFile, JSON.stringify(payload));
  process.stdout.write(JSON.stringify({ ...payload, paths: undefined }));
}

main().catch((e) => {
  process.stdout.write(JSON.stringify({ error: String(e && e.stack) }));
  process.exit(1);
});
