const path = require("path");
const candidates = [
  "D:/eureka_agent/cherry-studio-v1.9/node_modules/@parcel/watcher",
  "D:/eureka_agent/cherry-studio-v1.9/node_modules/.pnpm/node_modules/@parcel/watcher",
];
const out = { node: process.version, attempts: [] };
for (const c of candidates) {
  try {
    const m = require(c);
    out.attempts.push({ path: c, ok: true, exports: Object.keys(m) });
    try {
      const b = require("D:/eureka_agent/cherry-studio-v1.9/node_modules/.pnpm/node_modules/@parcel/watcher-win32-x64");
      out.bindingDirect = { ok: true, exports: Object.keys(b) };
    } catch (e) {
      out.bindingDirect = { ok: false, error: String(e && e.message) };
    }
    out.chosen = c;
    break;
  } catch (e) {
    out.attempts.push({ path: c, ok: false, error: String(e && e.message) });
  }
}
let fsWatch = null;
try {
  fsWatch = typeof require("fs").watch === "function";
} catch (e) {}
out.fsWatchRecursiveAvailable = fsWatch;
console.log(JSON.stringify(out, null, 2));
