import hashlib, json, os, shutil, subprocess, sys

REPO = r"D:\eureka_agent\cherry-studio-v1.9"
OUT = r"D:\eureka_agent\test_reports\packaging_run_20261218\git_tmp_fix"
SRC_GIT = os.path.join(REPO, "resources", "runtime", "git")
FAKE = os.path.join(OUT, "fake_git")
if os.path.exists(FAKE):
    shutil.rmtree(FAKE)
shutil.copytree(SRC_GIT, FAKE, ignore=shutil.ignore_patterns("tmp"))

node_js = r"""
const fs = require('fs');
const path = require('path');
const Module = require('module');
const repo = process.argv[1];
const fakeDir = process.argv[2];
const file = path.resolve(repo, 'scripts', 'before-pack.js');
const src = fs.readFileSync(file, 'utf-8') + "\nmodule.exports.__ensureRuntimeGitBash = ensureRuntimeGitBash;\n";
const m = new Module(file);
m.filename = file;
m.paths = Module._nodeModulePaths(path.dirname(file));
m._compile(src, file);
const fn = m.exports.__ensureRuntimeGitBash;
const r1 = fn(fakeDir);
const r2 = fn(fakeDir);
console.log(JSON.stringify({ r1, r2 }));
"""

r = subprocess.run(["node", "-e", node_js, REPO, FAKE], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
keep = os.path.join(FAKE, "tmp", "KEEP.txt")
res = {
    "node_rc": r.returncode,
    "node_stdout": r.stdout.strip(),
    "node_stderr": r.stderr.strip(),
    "tmp_is_dir": os.path.isdir(os.path.join(FAKE, "tmp")),
    "keep_exists": os.path.isfile(keep),
}
if os.path.isfile(keep):
    data = open(keep, "rb").read()
    res["keep_path"] = keep
    res["keep_bytes"] = len(data)
    res["keep_sha256"] = hashlib.sha256(data).hexdigest()
    res["keep_text"] = data.decode("utf-8").strip()
print(json.dumps(res, ensure_ascii=False, indent=2))
open(os.path.join(OUT, "verify_result.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
sys.exit(0 if (r.returncode == 0 and res["keep_exists"]) else 1)


