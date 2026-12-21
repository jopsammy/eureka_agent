import difflib
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
EVIDENCE = ROOT / "test_reports" / "release_1_0_0_b"
PACKAGE_JSON = CHERRY / "package.json"
PACKAGE_BEFORE = EVIDENCE / "package.json.before"
OPENAPI_SCRIPT = CHERRY / "scripts" / "generate-openapi-spec.ts"
OPENAPI_SPEC = CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json"
TSX_CLI = CHERRY / "node_modules" / "tsx" / "dist" / "cli.mjs"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def run(cmd, cwd=CHERRY, timeout=120):
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return {
        "cmd": cmd,
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def deep_diff(a, b, path=""):
    changes = []
    if type(a) is not type(b):
        return [{"path": path, "before": a, "after": b}]
    if isinstance(a, dict):
        for key in sorted(set(a) | set(b)):
            p = f"{path}.{key}" if path else key
            if key not in a:
                changes.append({"path": p, "before": "<MISSING>", "after": b[key]})
            elif key not in b:
                changes.append({"path": p, "before": a[key], "after": "<MISSING>"})
            else:
                changes.extend(deep_diff(a[key], b[key], p))
    elif isinstance(a, list):
        if a != b:
            changes.append({"path": path, "before": a, "after": b})
    elif a != b:
        changes.append({"path": path, "before": a, "after": b})
    return changes


report = {}

before_text = PACKAGE_BEFORE.read_text(encoding="utf-8")
after_text = PACKAGE_JSON.read_text(encoding="utf-8")
before_obj = json.loads(before_text)
after_obj = json.loads(after_text)
diff_text = "".join(
    difflib.unified_diff(
        before_text.splitlines(keepends=True),
        after_text.splitlines(keepends=True),
        fromfile="package.json.before",
        tofile="package.json.after",
    )
)
(EVIDENCE / "package_json.diff").write_text(diff_text, encoding="utf-8")
changes = deep_diff(before_obj, after_obj)
report["version_change"] = {
    "before": before_obj.get("version"),
    "after": after_obj.get("version"),
    "json_deep_diff": changes,
    "only_version_field_changed": changes == [
        {"path": "version", "before": "1.0.0-a", "after": "1.0.0-b"}
    ],
    "sha256_before": sha256(PACKAGE_BEFORE),
    "sha256_after": sha256(PACKAGE_JSON),
    "diff": diff_text,
}

node = shutil.which("node")
semver_js = r"""
const semver = require('semver');
const v = '1.0.0-b';
const prev = '1.0.0-a';
const parsed = semver.parse(v);
const result = {
  semver_valid: semver.valid(v),
  parse: parsed ? {
    version: parsed.version,
    major: parsed.major,
    minor: parsed.minor,
    patch: parsed.patch,
    prerelease: parsed.prerelease,
    build: parsed.build
  } : null,
  compare_value: semver.compare(v, prev),
  compare_gt: semver.compare(v, prev) > 0,
  semver_library_version: require('semver/package.json').version
};
console.log(JSON.stringify(result));
"""
semver_run = run([node, "-e", semver_js]) if node else {"cmd": [], "returncode": -1, "stdout": "", "stderr": "node not found"}
try:
    semver_result = json.loads(semver_run["stdout"].strip()) if semver_run["returncode"] == 0 else None
except Exception:
    semver_result = None
report["semver"] = {"run": semver_run, "parsed_output": semver_result}
(EVIDENCE / "semver_check.stdout.txt").write_text(semver_run["stdout"], encoding="utf-8")
(EVIDENCE / "semver_check.stderr.txt").write_text(semver_run["stderr"], encoding="utf-8")

openapi_before = sha256(OPENAPI_SPEC)
openapi_script_before = sha256(OPENAPI_SCRIPT)
openapi_run = run([node, str(TSX_CLI), "scripts/generate-openapi-spec.ts", "--check"], timeout=180)
openapi_after = sha256(OPENAPI_SPEC)
openapi_script_after = sha256(OPENAPI_SCRIPT)
(EVIDENCE / "openapi_check.stdout.txt").write_text(openapi_run["stdout"], encoding="utf-8")
(EVIDENCE / "openapi_check.stderr.txt").write_text(openapi_run["stderr"], encoding="utf-8")
report["openapi_check"] = {
    "run": openapi_run,
    "spec_sha256_before": openapi_before,
    "spec_sha256_after": openapi_after,
    "spec_unchanged": openapi_before == openapi_after,
    "script_sha256_before": openapi_script_before,
    "script_sha256_after": openapi_script_after,
    "script_unchanged": openapi_script_before == openapi_script_after,
}

report["hashes_after"] = {
    "package_json": sha256(PACKAGE_JSON),
    "generate_openapi_spec_ts": sha256(OPENAPI_SCRIPT),
    "openapi_spec_json": sha256(OPENAPI_SPEC),
}
(EVIDENCE / "hashes_after.txt").write_text(
    "\n".join(f"{v}  {k}" for k, v in report["hashes_after"].items()) + "\n",
    encoding="utf-8",
)
(EVIDENCE / "verification.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False, indent=2))
