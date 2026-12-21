"""F40 test entry adapter.

Single entry for channel A / MDLT / RT test runs. The adapter owns the code-level
time wall (Popen + watchdog thread using time.monotonic), the resource gate, the
PID-tree cleanup and the evidence contract. It is not an oracle: it only executes
walls / resources / evidence and never replaces the test script's own判据.
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    import psutil  # type: ignore

    _HAS_PSUTIL = True
except Exception:
    psutil = None
    _HAS_PSUTIL = False

_YAML_MODULE = None
_YAML_PROBED = False


def _get_yaml():
    """Lazy PyYAML import (only needed by --mdlt-gate with yaml/markdown manifests).

    Keeping it lazy saves ~0.3s per adapter spawn, which matters for --self-test
    under CPU contention; JSON manifests and gate=off never touch it.
    """
    global _YAML_MODULE, _YAML_PROBED
    if not _YAML_PROBED:
        _YAML_PROBED = True
        try:
            import yaml as _yaml  # type: ignore

            _YAML_MODULE = _yaml
        except Exception:
            _YAML_MODULE = None
    return _YAML_MODULE

IS_WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
DEVNULL = subprocess.DEVNULL

STATUSES = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "STALL", "TIMEOUT")
FALSE_TRIGGER_ONLY_PASS = ("TIMEOUT", "STALL")
OS_HELPER_NAMES = {"conhost.exe", "conhost"}

# F41 WP-0.1: metering contract. Stage names are frozen (P0=preflight / P1=drive /
# P2=judge / P3=closeout); do not rename or add stages here.
PHASE_IDS = {"preflight": "P0", "drive": "P1", "judge": "P2", "closeout": "P3"}
PHASE_STAGES = ("preflight", "drive", "judge", "closeout")
FOUR_VALUES = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")
CORE_EVIDENCE_NAMES = ("preflight.json", "time_wall.json", "result.json")
CASE_RESULT_ENV = "TEST_WALL_CASE_RESULT_FILE"
CASE_RESULT_DEFAULT_NAME = "case_result.json"
ADAPTER_RUNBOOK_VERSION = "1.0.0"
RUNBOOK_REL_PATH = Path(".opencode") / "skills" / "mdlt-machinery" / "references" / "runbook.md"
RUNBOOK_HEAD_RE = re.compile(r"^#\s*MDLT\s+Runbook\s+v([0-9]+\.[0-9]+\.[0-9]+)\s*$")
RUNBOOK_VERSION_SOURCES = ("runbook_head", "fallback_const", "cli")

# F41 WP-2.1 / FC7: structural MDLT manifest gate. Default `off` keeps every
# pre-F41 invocation byte-for-byte behaviourally identical.
MDLT_GATE_MODES = ("off", "warn", "hard")
MDLT_PHASES = ("P0", "P1", "P2", "P3")
MDLT_RECIPE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
MDLT_SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
MDLT_GATE_REASONS = ("manifest_missing", "recipe_unknown", "manifest_invalid")
RECIPES_REL_PATH = Path(".opencode") / "skills" / "mdlt-machinery" / "references" / "recipes.yaml"

REPO_ROOT = Path(__file__).resolve().parents[2]
ADAPTER_PATH = Path(__file__).resolve()
DEFAULT_SELF_TEST_ROOT = Path("evidence") / "runs" / "f40_test_adapter" / "self_test"
DEFAULT_RUN_ROOT = Path("evidence") / "runs" / "f40_test_adapter" / "runs"


def utc_now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def utc_stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def ensure_dir(path):
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _create_empty_file(path):
    """Touch a file WITHOUT truncating existing content (F41 HARD-4 / J4).

    Replaces the old `write_bytes(b"")` pre-touch, which could silently erase an
    existing log if an evidence root was reused.
    """
    p = Path(path)
    ensure_dir(p.parent)
    with open(p, "a", encoding="utf-8"):
        pass


def write_json(path, obj):
    p = Path(path)
    ensure_dir(p.parent)
    tmp = p.with_name(p.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_jsonl(path, rows):
    p = Path(path)
    ensure_dir(p.parent)
    with open(p, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def phase_record(stage, status, detail=None):
    """One `phases.jsonl` line: {"stage","ts","status","detail"} (F41 FC1).

    `stage` is one of the frozen names (preflight / drive / judge / closeout);
    `stage_id` / `stage_label` carry the frozen P0..P3 notation so consumers can
    match either form without renaming anything.
    """
    if stage not in PHASE_IDS:
        raise ValueError("unknown MDLT phase stage: %s" % stage)
    if detail is None:
        detail_obj = {}
    elif isinstance(detail, dict):
        detail_obj = dict(detail)
    else:
        detail_obj = {"value": detail}
    return {
        "stage": stage,
        "stage_id": PHASE_IDS[stage],
        "stage_label": "%s=%s" % (PHASE_IDS[stage], stage),
        "ts": utc_now_iso(),
        "status": str(status),
        "detail": detail_obj,
    }


def read_case_verdict(path):
    """Read the script-produced four-value verdict from `path` (never raises).

    Only the semantic verdict is read: `status` / `case_verdict` / `verdict` keys,
    restricted to FOUR_VALUES. Absent or malformed input returns ``None`` so the
    adapter keeps its pre-F41 behaviour (backward compatible with legacy cases).
    """
    p = Path(path)
    info = {"path": str(p), "exists": False, "verdict": None, "source": None, "problems": []}
    try:
        info["exists"] = bool(p.is_file())
    except Exception:
        info["exists"] = False
    if not info["exists"]:
        return None, info
    try:
        data = read_json(p)
    except Exception as exc:
        info["problems"].append("unreadable:%s" % type(exc).__name__)
        return None, info
    if not isinstance(data, dict):
        info["problems"].append("not_object")
        return None, info
    raw = data.get("status")
    if raw is None:
        raw = data.get("case_verdict")
    if raw is None:
        raw = data.get("verdict")
    if raw not in FOUR_VALUES:
        info["problems"].append("not_four_value:%s" % (raw,))
        return None, info
    info["verdict"] = raw
    info["source"] = "script_result_json"
    return raw, info


def resolve_verdict(adapter_status, case_verdict):
    """F41 WP-0.2 / B-106: keep the process status and the semantic verdict separate.

    Returns ``(final_status, verdict_conflict, reason_suffix)``.

    - No script verdict -> legacy behaviour, final == adapter_status.
    - Adapter wall/resource outcomes (TIMEOUT / STALL / BLOCKED(runtime) /
      UNDECIDABLE(internal)) stay the final status; the verdict is recorded only.
    - rc==0 but the script verdict is not PASS -> conflict -> UNDECIDABLE
      (never report PASS on a contradictory verdict).
    - rc!=0 but the script verdict is PASS -> conflict -> UNDECIDABLE.
    - rc!=0 plus BLOCKED / UNDECIDABLE -> final is the verdict, never product FAIL.
    """
    if case_verdict is None:
        return adapter_status, False, ""
    if adapter_status not in ("PASS", "FAIL"):
        return adapter_status, False, ""
    if adapter_status == "PASS" and case_verdict != "PASS":
        return (
            "UNDECIDABLE",
            True,
            "verdict_conflict:adapter_status=PASS case_verdict=%s" % case_verdict,
        )
    if adapter_status == "FAIL" and case_verdict == "PASS":
        return (
            "UNDECIDABLE",
            True,
            "verdict_conflict:adapter_status=FAIL case_verdict=PASS",
        )
    return case_verdict, False, ""


def check_evidence_dir_policy(evidence_dir, allow_existing=False):
    """F41 HARD-4 / J4: an evidence root is run-scoped and must be unique.

    Returns a policy dict. Missing or empty -> allowed (first use). Existing
    non-empty -> refused with `evidence_dir_not_unique` unless the explicit
    self-test escape hatch (`--allow-existing-evidence-dir`) is set. The decision
    is made BEFORE any file write, summary write or spawn.
    """
    p = Path(evidence_dir)
    info = {
        "path": str(p),
        "exists": False,
        "is_dir": False,
        "empty": None,
        "entries": [],
        "entry_count": None,
        "allow_existing_evidence_dir": bool(allow_existing),
        "first_use": True,
        "allowed": True,
        "reason": None,
    }
    try:
        info["exists"] = bool(p.exists())
        info["is_dir"] = bool(p.is_dir())
    except Exception:
        info["exists"] = False
        info["is_dir"] = False
    if not info["exists"]:
        return info
    if not info["is_dir"]:
        info["empty"] = False
        info["entries"] = ["<not_a_directory>"]
        info["first_use"] = False
        if not allow_existing:
            info["allowed"] = False
            info["reason"] = "evidence_dir_not_unique"
        return info
    try:
        entries = sorted(entry.name for entry in p.iterdir())
    except Exception as exc:
        info["entries"] = ["<unreadable:%s>" % type(exc).__name__]
        info["empty"] = False
        info["first_use"] = False
        info["allowed"] = False
        info["reason"] = "evidence_dir_not_unique"
        return info
    info["entries"] = entries[:50]
    info["entry_count"] = len(entries)
    info["empty"] = not entries
    info["first_use"] = info["empty"]
    if not info["empty"] and not allow_existing:
        info["allowed"] = False
        info["reason"] = "evidence_dir_not_unique"
    return info


def evidence_write_overlay(status, failed_core, reason=""):
    """F41 WP-0.1 / U7: a failed CORE evidence write makes the case UNDECIDABLE.

    U7 ruling (aligned with harness README §6.4, the stricter reading): failing to
    write any of result.json / time_wall.json / preflight.json means the observation
    cannot be evidenced, so the case is UNDECIDABLE -- never PASS and never FAIL.
    Log-type evidence stays best effort.
    """
    failed = sorted({str(name) for name in (failed_core or [])})
    if not failed:
        return status, reason
    suffix = "evidence_write_failed:%s" % ",".join(failed)
    if reason:
        suffix = suffix + "; prior_reason=" + str(reason)
    return "UNDECIDABLE", suffix


def default_recipes_path():
    return REPO_ROOT / RECIPES_REL_PATH


def default_runbook_path():
    return REPO_ROOT / RUNBOOK_REL_PATH


def read_runbook_version(runbook_path=None):
    """Read the version single point from the runbook's first line.

    Contract (G-B manifest_contract §三): `# MDLT Runbook vX.Y.Z` is the only
    version source. Returns ``{"version","source","path","head","problem"}``.
    On any read / parse failure it falls back to ``ADAPTER_RUNBOOK_VERSION`` with
    ``source="fallback_const"`` and a non-null ``problem`` (never silent).
    """
    p = Path(runbook_path) if runbook_path else default_runbook_path()
    info = {
        "version": ADAPTER_RUNBOOK_VERSION,
        "source": "fallback_const",
        "path": str(p),
        "head": None,
        "problem": None,
    }
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            head = fh.readline().strip()
    except Exception as exc:
        info["problem"] = "%s:%s" % (type(exc).__name__, exc)
        return info
    info["head"] = head
    match = RUNBOOK_HEAD_RE.match(head)
    if not match:
        info["problem"] = "head_no_match"
        return info
    info["version"] = match.group(1)
    info["source"] = "runbook_head"
    return info


def resolve_runbook_version(explicit=None, runbook_path=None):
    """Resolution order: explicit CLI > runbook head > constant fallback."""
    if explicit:
        p = Path(runbook_path) if runbook_path else default_runbook_path()
        return {"version": str(explicit), "source": "cli", "path": str(p), "head": None, "problem": None}
    return read_runbook_version(runbook_path)


def load_recipes_index(path=None):
    """Load the frozen recipes registry into {recipe_id: entry}. Never raises.

    Returns ``(index, problems)``. `recipes.yaml` is the single frozen registry
    (G-B manifest_contract §一 / §三).
    """
    p = Path(path) if path else default_recipes_path()
    if not p.is_file():
        return {}, ["recipes_missing:%s" % p]
    try:
        text = p.read_text(encoding="utf-8")
    except Exception as exc:
        return {}, ["recipes_unreadable:%s" % type(exc).__name__]
    data = None
    yaml_module = _get_yaml()
    if yaml_module is not None:
        try:
            data = yaml_module.safe_load(text)
        except Exception as exc:
            return {}, ["recipes_unparseable:yaml:%s" % type(exc).__name__]
    else:
        try:
            data = json.loads(text)
        except Exception:
            return {}, ["recipes_unparseable:yaml_unavailable"]
    if isinstance(data, dict):
        data = data.get("recipes")
    if not isinstance(data, list):
        return {}, ["recipes_invalid"]
    index = {}
    for entry in data:
        if isinstance(entry, dict) and isinstance(entry.get("recipe_id"), str) and entry["recipe_id"]:
            index[entry["recipe_id"]] = entry
    if not index:
        return {}, ["recipes_invalid:empty"]
    return index, []


def _nonempty_str_list(value):
    return (
        isinstance(value, list)
        and len(value) >= 1
        and all(isinstance(item, str) and item.strip() for item in value)
    )


def _load_manifest_payload(path):
    """Load a manifest document from JSON / YAML / a markdown fenced yaml block."""
    info = {"path": None if path is None else str(path), "exists": False, "format": None, "problems": []}
    if path in (None, ""):
        info["problems"].append("manifest_missing")
        return None, info
    p = Path(path)
    try:
        info["exists"] = bool(p.is_file())
    except Exception:
        info["exists"] = False
    if not info["exists"]:
        info["problems"].append("manifest_missing")
        return None, info
    try:
        text = p.read_text(encoding="utf-8")
    except Exception as exc:
        info["problems"].append("manifest_invalid:unreadable:%s" % type(exc).__name__)
        return None, info
    suffix = p.suffix.lower()
    payload = None
    if suffix == ".json":
        info["format"] = "json"
        try:
            payload = json.loads(text)
        except Exception as exc:
            info["problems"].append("manifest_invalid:json:%s" % type(exc).__name__)
    elif suffix in (".md", ".markdown"):
        info["format"] = "markdown_yaml_block"
        match = re.search(r"```ya?ml\s*\n(.*?)```", text, re.S)
        yaml_module = _get_yaml()
        if not match:
            info["problems"].append("manifest_invalid:no_yaml_block")
        elif yaml_module is None:
            info["problems"].append("manifest_invalid:yaml_unavailable")
        else:
            try:
                payload = yaml_module.safe_load(match.group(1))
            except Exception as exc:
                info["problems"].append("manifest_invalid:yaml:%s" % type(exc).__name__)
    else:
        info["format"] = "yaml"
        yaml_module = _get_yaml()
        if yaml_module is None:
            info["problems"].append("manifest_invalid:yaml_unavailable")
        else:
            try:
                payload = yaml_module.safe_load(text)
            except Exception as exc:
                info["problems"].append("manifest_invalid:yaml:%s" % type(exc).__name__)
    if payload is None and not info["problems"]:
        info["problems"].append("manifest_invalid:empty")
    return payload, info


def _manifest_shape_problems(manifest, report):
    """Structural checks only (J1: never judges semantics or criteria content)."""
    problems = []
    recipe_id = manifest.get("recipe_id")
    report["recipe_id"] = recipe_id if isinstance(recipe_id, str) else None
    if not isinstance(recipe_id, str) or not MDLT_RECIPE_ID_RE.fullmatch(recipe_id):
        problems.append("manifest_invalid:recipe_id")
    version = manifest.get("version")
    report["recipe_version"] = version if isinstance(version, str) else None
    if not isinstance(version, str) or not MDLT_SEMVER_RE.fullmatch(version):
        problems.append("manifest_invalid:version")
    applies_to = manifest.get("applies_to")
    if not (isinstance(applies_to, str) and applies_to.strip()):
        problems.append("manifest_invalid:applies_to")
    phases = manifest.get("phases")
    if not isinstance(phases, dict):
        problems.append("manifest_invalid:phases")
        phases = {}
    else:
        keys = set(phases.keys())
        if keys != set(MDLT_PHASES):
            problems.append("manifest_invalid:phase_keys:%s" % ",".join(sorted(str(k) for k in keys)))
    report["phases"] = [name for name in MDLT_PHASES if isinstance(phases.get(name), dict)]
    for name in MDLT_PHASES:
        phase = phases.get(name)
        if not isinstance(phase, dict):
            problems.append("manifest_invalid:phase_missing:%s" % name)
            continue
        for field in ("steps", "evidence", "pass_criteria"):
            if not _nonempty_str_list(phase.get(field)):
                problems.append("manifest_invalid:%s.%s" % (name, field))
    evidence = manifest.get("evidence")
    if not isinstance(evidence, dict) or not evidence:
        problems.append("manifest_invalid:evidence")
        evidence = {}
    else:
        report["evidence_files"] = sorted(str(key) for key in evidence.keys())
    for name in MDLT_PHASES:
        phase = phases.get(name)
        if not isinstance(phase, dict):
            continue
        referenced = phase.get("evidence")
        if not isinstance(referenced, list):
            continue
        for item in referenced:
            if not isinstance(item, str) or item not in evidence:
                problems.append("manifest_invalid:evidence_undefined:%s:%s" % (name, item))
    return problems


def _gate_reason(problems):
    codes = [str(problem).split(":", 1)[0] for problem in (problems or [])]
    for name in MDLT_GATE_REASONS:
        if name in codes:
            return name
    return None


def validate_mdlt_manifest(manifest_path, recipes_path=None):
    """F41 WP-2.1 / FC7: structural-only MDLT manifest gate. Never raises.

    Checks (frozen): manifest exists + parses; `recipe_id` matches
    ``^[a-z][a-z0-9_]{2,63}$`` and resolves in `recipes.yaml`; `version` equals the
    registered version; `applies_to` non-empty; `phases` is exactly P0/P1/P2/P3 with
    non-empty `steps` / `evidence` / `pass_criteria`; `evidence` non-empty and every
    `phases.*.evidence[]` filename is defined there.

    It deliberately does NOT judge criteria content, phase truth, or a product
    verdict (that stays with the script + independent review).
    """
    report = {
        "generated_at": utc_now_iso(),
        "gate_mode": None,
        "manifest_path": None if manifest_path is None else str(manifest_path),
        "recipes_path": str(Path(recipes_path) if recipes_path else default_recipes_path()),
        "manifest_exists": False,
        "manifest_format": None,
        "manifest_parsed": False,
        "recipe_hit": False,
        "recipe_id": None,
        "recipe_version": None,
        "registered_version": None,
        "phases": [],
        "evidence_files": [],
        "problems": [],
        "reason": None,
        "ok": False,
    }
    payload, load_info = _load_manifest_payload(manifest_path)
    report["manifest_exists"] = load_info.get("exists", False)
    report["manifest_format"] = load_info.get("format")
    problems = list(load_info.get("problems") or [])
    manifest = None
    if payload is not None:
        if isinstance(payload, dict) and "manifest" in payload:
            manifest = payload.get("manifest")
            if not isinstance(manifest, dict):
                problems.append("manifest_invalid:manifest_not_object")
                manifest = None
        elif isinstance(payload, dict):
            manifest = payload
        else:
            problems.append("manifest_invalid:not_object")
    if manifest is not None:
        report["manifest_parsed"] = True
        problems.extend(_manifest_shape_problems(manifest, report))
    if report["manifest_parsed"] and report["recipe_id"]:
        index, registry_problems = load_recipes_index(recipes_path)
        if registry_problems:
            problems.append("manifest_invalid:" + registry_problems[0])
        else:
            entry = index.get(report["recipe_id"])
            if entry is None:
                problems.append("recipe_unknown:%s" % report["recipe_id"])
            else:
                report["recipe_hit"] = True
                registered = entry.get("version")
                report["registered_version"] = registered
                if report["recipe_version"] != registered:
                    problems.append(
                        "manifest_invalid:version_mismatch:%s!=%s" % (report["recipe_version"], registered)
                    )
    report["problems"] = list(dict.fromkeys(problems))
    report["reason"] = _gate_reason(report["problems"])
    report["ok"] = not report["problems"]
    return report


def sanitize_id(text):
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", str(text)).strip("._-")
    return s or "case"


class Logger:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self._lock = threading.Lock()

    def log(self, msg):
        line = "%s %s" % (utc_now_iso(), msg)
        with self._lock:
            try:
                sys.stdout.write(line + "\n")
                sys.stdout.flush()
            except Exception:
                pass
            if self.path is not None:
                try:
                    ensure_dir(self.path.parent)
                    with open(self.path, "a", encoding="utf-8") as f:
                        f.write(line + "\n")
                except Exception:
                    pass


class ArgError(Exception):
    pass


def _file_size(path):
    try:
        return int(os.path.getsize(path))
    except Exception:
        return 0


def _progress_signature(path):
    try:
        st = os.stat(path)
        return (int(st.st_size), int(st.st_mtime_ns))
    except Exception:
        return None


def _process_create_time(pid):
    if not _HAS_PSUTIL or pid is None:
        return None
    try:
        return float(psutil.Process(pid).create_time())
    except Exception:
        return None


def _safe_children(proc):
    try:
        return proc.children(recursive=True)
    except Exception:
        return []


MEM_LOAD_TRIGGER_PCT = 80.0
MEM_CLEAN_TIMEOUT_S = 30.0


def _memory_status_ctypes():
    if not IS_WINDOWS:
        return None
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return None
        return {
            "avail_mb": float(stat.ullAvailPhys) / (1024.0 * 1024.0),
            "total_mb": float(stat.ullTotalPhys) / (1024.0 * 1024.0),
            "load_pct": float(stat.dwMemoryLoad),
        }
    except Exception:
        return None


def _avail_mb_ctypes():
    status = _memory_status_ctypes()
    return None if status is None else status["avail_mb"]


def read_avail_mb():
    if _HAS_PSUTIL:
        try:
            return float(psutil.virtual_memory().available) / (1024.0 * 1024.0)
        except Exception:
            pass
    return _avail_mb_ctypes()


def read_avail_mb_stable(samples=3, interval_s=0.02):
    """Median of a short burst to reject a single-instant transient (preflight use)."""
    vals = []
    for i in range(max(1, int(samples))):
        v = read_avail_mb()
        if v is not None:
            vals.append(v)
        if i + 1 < int(samples) and interval_s > 0:
            time.sleep(interval_s)
    if not vals:
        return None
    vals.sort()
    return vals[len(vals) // 2]


# R17-RERUN-3 resource-gate fix (2026-11-20): the runtime watchdog used to BLOCK on a
# SINGLE tick reading avail<floor, so one transient dip (observed 6138.8MB) killed a case.
# Confirm low availability over AVAIL_CONFIRM_TICKS consecutive ticks before blocking.
# Hard floor (--avail-floor-mb, default 6144) is UNCHANGED.
# Calibration: watchdog tick = max(0.05, min(0.5, step_timeout_s/10)) = 0.5s for step=30s;
# 3 ticks => 1.5s confirm window -> rejects sub-1.5s transient dips, blocks sustained low.
AVAIL_CONFIRM_TICKS = 3


def confirm_avail_gate(raw_avail_mb, floor_mb, low_streak, confirm_ticks=AVAIL_CONFIRM_TICKS):
    """Return (gate_avail_mb, new_streak, confirmed_low).

    While low is not yet confirmed we lift the value used by evaluate_resources to the
    floor (no block); once confirmed we pass the raw sub-floor value so the existing hard
    gate fires. None reading => unknown, reset streak, no block.
    """
    if raw_avail_mb is None:
        return None, 0, False
    floor = float(floor_mb)
    streak = (int(low_streak) + 1) if float(raw_avail_mb) < floor else 0
    confirmed = streak >= int(confirm_ticks)
    gate_value = float(raw_avail_mb) if (confirmed or float(raw_avail_mb) >= floor) else floor
    return gate_value, streak, confirmed


def read_mem_load_pct():
    """System memory load percent (0-100, Task-Manager style). None when unknown."""
    if _HAS_PSUTIL:
        try:
            return float(psutil.virtual_memory().percent)
        except Exception:
            pass
    status = _memory_status_ctypes()
    return None if status is None else status["load_pct"]


def is_admin():
    if not IS_WINDOWS:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _run_mem_cleaner_command(exe, command, timeout_s=MEM_CLEAN_TIMEOUT_S):
    """Fire one WinMemoryCleaner CLI command. Never raises; the exit code is meaningless (always 0)."""
    argv = [str(exe), command]
    started = time.monotonic()
    record = {"command": command, "argv": argv, "exit_code": None, "error": None, "timed_out": False}
    try:
        proc = subprocess.run(
            argv,
            stdin=DEVNULL,
            stdout=DEVNULL,
            stderr=DEVNULL,
            creationflags=CREATE_NO_WINDOW,
            timeout=float(timeout_s),
        )
        record["exit_code"] = proc.returncode
    except subprocess.TimeoutExpired:
        record["timed_out"] = True
        record["error"] = "timeout_%ss" % timeout_s
    except BaseException as exc:
        record["error"] = "%s: %s" % (type(exc).__name__, exc)
    record["elapsed_s"] = round(time.monotonic() - started, 3)
    return record


def _finish_mem_clean(report, evidence_dir):
    try:
        write_json(Path(evidence_dir) / "mem_cleaner.json", report)
    except Exception:
        pass
    return report


def maybe_clean_memory(opts, evidence_dir, logger=None, avail_reader=None, load_reader=None,
                       admin_checker=None, command_runner=None, deadline_mono=None):
    """Optional pre-spawn memory relief (WinMemoryCleaner CLI). Never blocks a case.

    Triggered when enabled and (avail < --mem-clean-threshold-mb or load >= 80%). Fires
    /StandbyListLowPriority first, then /StandbyList when still below --mem-clean-target-mb.
    Non-admin / missing exe / errors / timeouts are recorded as skipped or error and the run
    continues unchanged. ``deadline_mono`` (the caller's whole-run deadline) bounds the total
    cleaning wall so relief never escapes the run-level time wall.
    Evidence: <evidence-dir>/mem_cleaner.json.
    """
    exe = getattr(opts, "mem_cleaner", None)
    if not exe:
        return None
    avail_reader = avail_reader or read_avail_mb
    load_reader = load_reader or read_mem_load_pct
    admin_checker = admin_checker or is_admin
    command_runner = command_runner or _run_mem_cleaner_command
    threshold = float(getattr(opts, "mem_clean_threshold_mb", 6144.0) or 0.0)
    target = float(getattr(opts, "mem_clean_target_mb", 0.0) or 0.0)
    if target <= 0:
        target = threshold
    exe_path = Path(str(exe))
    report = {
        "enabled": True,
        "generated_at": utc_now_iso(),
        "exe": str(exe_path),
        "exists": False,
        "threshold_mb": threshold,
        "target_mb": target,
        "target_basis": "avail_and_load",
        "load_trigger_pct": MEM_LOAD_TRIGGER_PCT,
        "avail_mb_before": None,
        "load_pct_before": None,
        "avail_mb_after": None,
        "load_pct_after": None,
        "readings_available": False,
        "triggered": False,
        "attempted": False,
        "skipped": None,
        "is_admin": None,
        "steps": [],
        "reached_target": None,
        "relieved": None,
        "exit_code_always_zero": True,
        "verification": {
            "exit_code_trusted": False,
            "measured_fields": ["avail_mb_before", "avail_mb_after", "load_pct_before", "load_pct_after", "steps[].elapsed_s"],
            "not_measured": ["actual bytes cleaned", "per-region event log entries"],
            "how_to_verify": "Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Windows Memory Cleaner'}",
        },
        "result_source": "windows_event_log:Windows Memory Cleaner",
        "note": "",
    }
    try:
        report["exists"] = exe_path.exists()
        avail_before = avail_reader()
        load_before = load_reader()
        report["avail_mb_before"] = None if avail_before is None else round(avail_before, 1)
        report["load_pct_before"] = None if load_before is None else round(load_before, 1)
        report["avail_mb_after"] = report["avail_mb_before"]
        report["load_pct_after"] = report["load_pct_before"]
        report["readings_available"] = avail_before is not None or load_before is not None
        low_avail = avail_before is not None and avail_before < threshold
        high_load = load_before is not None and load_before >= MEM_LOAD_TRIGGER_PCT
        report["triggered"] = bool(low_avail or high_load)
        if not report["readings_available"]:
            report["note"] = "readings_unavailable"
            return _finish_mem_clean(report, evidence_dir)
        if not report["triggered"]:
            report["note"] = "not_triggered"
            return _finish_mem_clean(report, evidence_dir)
        if not IS_WINDOWS:
            report["skipped"] = "not_windows"
            report["note"] = "skipped"
            return _finish_mem_clean(report, evidence_dir)
        if not report["exists"]:
            report["skipped"] = "exe_missing"
            report["note"] = "skipped"
            return _finish_mem_clean(report, evidence_dir)
        report["is_admin"] = bool(admin_checker())
        if not report["is_admin"]:
            report["skipped"] = "not_admin"
            report["note"] = "skipped"
            return _finish_mem_clean(report, evidence_dir)

        report["attempted"] = True
        commands = ["/StandbyListLowPriority", "/StandbyList"]
        for idx, command in enumerate(commands):
            if deadline_mono is not None and time.monotonic() >= float(deadline_mono):
                report["skipped"] = "whole_deadline_before_command"
                break
            cur_avail = avail_reader()
            per_cmd_timeout = MEM_CLEAN_TIMEOUT_S
            if deadline_mono is not None:
                per_cmd_timeout = max(1.0, min(MEM_CLEAN_TIMEOUT_S, float(deadline_mono) - time.monotonic()))
            step = command_runner(str(exe_path), command, per_cmd_timeout)
            step["avail_mb_before"] = None if cur_avail is None else round(cur_avail, 1)
            avail_after = avail_reader()
            load_after = load_reader()
            step["avail_mb_after"] = None if avail_after is None else round(avail_after, 1)
            step["load_pct_after"] = None if load_after is None else round(load_after, 1)
            report["steps"].append(step)
            report["avail_mb_after"] = step["avail_mb_after"]
            report["load_pct_after"] = step["load_pct_after"]
            if step.get("error") or step.get("timed_out"):
                break
            if idx == 0 and len(commands) > 1:
                still_short = (
                    avail_after is not None and avail_after < target
                ) or (
                    avail_after is None and load_after is not None and load_after >= MEM_LOAD_TRIGGER_PCT
                )
                if not still_short:
                    break
        if report["avail_mb_after"] is not None:
            report["reached_target"] = bool(report["avail_mb_after"] >= target)
        report["relieved"] = bool(
            report.get("reached_target") is True
            and (report["load_pct_after"] is None or report["load_pct_after"] < MEM_LOAD_TRIGGER_PCT)
        )
        report["note"] = "attempted"
    except BaseException as exc:
        report["note"] = "internal_error"
        report["error"] = "%s: %s" % (type(exc).__name__, exc)
    return _finish_mem_clean(report, evidence_dir)


def self_rss_mb():
    if _HAS_PSUTIL:
        try:
            return float(psutil.Process(os.getpid()).memory_info().rss) / (1024.0 * 1024.0)
        except Exception:
            return 0.0
    return 0.0


def tree_rss_mb(pid):
    if pid is None or not _HAS_PSUTIL:
        return 0.0
    try:
        root = psutil.Process(pid)
    except Exception:
        return 0.0
    total = 0
    for p in [root] + _safe_children(root):
        try:
            total += p.memory_info().rss
        except Exception:
            pass
    return float(total) / (1024.0 * 1024.0)


def evaluate_resources(avail_mb_value, adapter_rss_mb, child_rss_mb, rss_limit_mb, avail_floor_mb):
    """Pure resource decision used by preflight, runtime watchdog and self-test S8."""
    if avail_mb_value is not None and float(avail_mb_value) < float(avail_floor_mb):
        return "resource_avail_low"
    total = (adapter_rss_mb or 0.0) + (child_rss_mb or 0.0)
    if total > float(rss_limit_mb):
        return "resource_rss_high"
    return None


EST_CASE_MB = 2048


def cap_concurrency(requested, avail_mb_value, per_case_mb=EST_CASE_MB):
    """Cap case concurrency by available memory. Never returns below 1.

    When avail is unknown (None) the requested value is kept: the entry never
    degrades concurrency on an unquantified reading. Per-case preflight gates
    still apply afterwards.
    """
    try:
        requested = max(1, int(requested))
    except Exception:
        requested = 1
    if avail_mb_value is None:
        return requested
    try:
        cap = int(float(avail_mb_value) // float(per_case_mb))
    except Exception:
        return requested
    return max(1, min(requested, cap))


INTERNAL_ERROR_REASON_PREFIXES = (
    "internal_error",
    "watchdog_error",
    "worker_error",
    "finalize_error",
    "watchdog_no_response",
)


def is_internal_error_result(result):
    if not result:
        return False
    if result.get("status") != "UNDECIDABLE":
        return False
    if result.get("wall_trigger") == "internal":
        return True
    return str(result.get("reason") or "").startswith(INTERNAL_ERROR_REASON_PREFIXES)


def classify_exit(results, approval_ok):
    """Pure exit-code classifier (spec §5.5; four-value independent mapping).

    Priority: approval/preflight refusal (2) > adapter internal error (3) >
    UNDECIDABLE non-internal (4) > other non-PASS (1) > all PASS (0).

    "四值映射 UNDECIDABLE 独立"：非内部错误引起的 `UNDECIDABLE` 不再与 FAIL
    共用 exit 1，而是独立 exit 4（G 项），使「不可判定」在退出码层面与产品红/
    绿可区分。A BLOCKED(runtime) is a normal non-PASS (1); a BLOCKED(preflight)
    is a refusal (2). An UNDECIDABLE caused by an adapter internal error is 3.
    """
    results = list(results or [])
    if not approval_ok:
        return 2
    any_preflight_block = any(
        r is not None and r.get("status") == "BLOCKED" and r.get("wall_trigger") == "preflight" for r in results
    )
    if any_preflight_block:
        return 2
    if any(is_internal_error_result(r) for r in results):
        return 3
    if any(r is not None and r.get("status") == "UNDECIDABLE" for r in results):
        return 4
    if any(r is not None and r.get("status") != "PASS" for r in results):
        return 1
    return 0


def approval_level(value):
    try:
        v = float(value)
    except Exception:
        return "allowed"
    if v <= 120.0:
        return "allowed"
    if v <= 300.0:
        return "overrun"
    return "human"


def check_approval(case_timeout_s, whole_timeout_s, approved_overrun, human_approved, approval_ref):
    ref = (approval_ref or "").strip()
    problems = []
    for label, value in (("case_timeout_s", case_timeout_s), ("whole_timeout_s", whole_timeout_s)):
        level = approval_level(value)
        if level == "overrun":
            if not approved_overrun:
                problems.append("%s=%ss>120s requires --approved-overrun (approval_required)" % (label, value))
            elif not ref:
                problems.append("%s=%ss>120s requires non-empty --approval-ref (approval_required)" % (label, value))
        elif level == "human":
            if not human_approved:
                problems.append("%s=%ss>300s requires --human-approved (human_approval_required)" % (label, value))
            elif not ref:
                problems.append("%s=%ss>300s requires non-empty --approval-ref (human_approval_required)" % (label, value))
    if problems:
        return False, "; ".join(problems)
    return True, ""


def resolve_argv(script, script_args, cwd):
    candidates = []
    sp = Path(script)
    if sp.is_absolute():
        candidates.append(sp)
    else:
        if cwd:
            candidates.append(Path(cwd) / sp)
        candidates.append(Path.cwd() / sp)
    for cand in candidates:
        try:
            if cand.is_file() and cand.suffix.lower() == ".py":
                return {"ok": True, "kind": "python", "argv": [sys.executable, str(cand.resolve())] + list(script_args)}
        except Exception:
            pass
    found = shutil.which(script)
    if found:
        return {"ok": True, "kind": "exe", "argv": [found] + list(script_args)}
    return {"ok": False, "kind": None, "reason": "script_not_found", "argv": []}


def _run_cmd_bounded(argv, timeout_s, creationflags):
    try:
        proc = subprocess.Popen(argv, stdout=DEVNULL, stderr=DEVNULL, creationflags=creationflags)
    except Exception:
        return False
    start = time.monotonic()
    while True:
        if proc.poll() is not None:
            return True
        if time.monotonic() - start > timeout_s:
            try:
                proc.kill()
            except Exception:
                pass
            try:
                proc.wait(timeout=min(2.0, max(0.1, timeout_s)))
            except Exception:
                pass
            return False
        time.sleep(0.02)


def kill_pid_tree(pid, step_timeout_s=30.0):
    if pid is None:
        return {"method": "none"}
    method = "none"
    if IS_WINDOWS:
        ok = _run_cmd_bounded(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            max(1.0, min(float(step_timeout_s), 30.0)),
            CREATE_NO_WINDOW,
        )
        method = "taskkill" if ok else "taskkill_failed"
    if method in ("none", "taskkill_failed") and _HAS_PSUTIL:
        try:
            root = psutil.Process(pid)
            for child in root.children(recursive=True):
                try:
                    child.kill()
                except Exception:
                    pass
            try:
                root.kill()
            except Exception:
                pass
            method = "psutil" if method == "none" else "psutil_fallback"
        except Exception:
            pass
    return {"method": method}


def _is_alive_match(pid, create_time_value):
    if not _HAS_PSUTIL:
        return False
    try:
        if not psutil.pid_exists(pid):
            return False
        proc = psutil.Process(pid)
        if create_time_value is None:
            return True
        return abs(float(proc.create_time()) - float(create_time_value)) < 2.0
    except Exception:
        return False


class CaseRunner:
    def __init__(self, case_spec, opts, run_id, run_start, evidence_root, logger):
        self.spec = case_spec
        self.opts = opts
        self.run_id = run_id
        self.run_start = run_start
        self.evidence_root = Path(evidence_root)
        self.logger = logger
        self.case_dir = self.evidence_root / case_spec["case_id"]
        self.stdout_path = self.case_dir / "stdout.log"
        self.stderr_path = self.case_dir / "stderr.log"
        self.progress_path = self.case_dir / "progress.txt"
        self.runbook_version = (
            getattr(opts, "runbook_version_resolved", None)
            or getattr(opts, "runbook_version", None)
            or ADAPTER_RUNBOOK_VERSION
        )
        self.runbook_version_source = getattr(opts, "runbook_version_source", None) or "fallback_const"
        self.phase_path = self.case_dir / "phases.jsonl"
        self.phase_records = []
        self.case_result_path = self.case_dir / CASE_RESULT_DEFAULT_NAME
        self.adapter_status = None
        self.case_verdict = None
        self.verdict_conflict = False
        self.verdict_info = {}
        self._core_write_failures = []
        self.manifest_report = None
        self.proc = None
        self.pid = None
        self.argv = []
        self.cwd = opts.cwd
        self.creationflags = CREATE_NO_WINDOW if opts.no_window else 0
        self.decision = None
        self.done = threading.Event()
        self._lock = threading.Lock()
        self._out_f = None
        self._err_f = None
        self._recorded_pids = {}
        self._proc_create_time = None
        self._start_mono = None
        self._started_at = None
        self._res_samples = []
        self._avail_before = None
        self._avail_min = None
        self._avail_low_streak = 0
        self._avail_low_streak_max = 0
        self._avail_os_min = None
        self._instrument_delta_max = 0.0
        self._adapter_rss_max = 0.0
        self._child_rss_max = 0.0
        self._hb_last = None
        self._hb_stdout = 0
        self._hb_stderr = 0
        self._hb_progress = None
        self._kill_method = None
        self._resolved_kind = None

    def run(self):
        self._started_at = utc_now_iso()
        try:
            ensure_dir(self.case_dir)
            _create_empty_file(self.stdout_path)
            _create_empty_file(self.stderr_path)
            _create_empty_file(self.progress_path)
            preflight = self._preflight()
            self._write_core(self.case_dir / "preflight.json", preflight)
            self._record_phase(
                "preflight",
                "BLOCKED" if preflight.get("blocked") else "PASS",
                {
                    "blocked": bool(preflight.get("blocked")),
                    "reason": preflight.get("reason") or "",
                    "resolved_kind": preflight.get("resolved_kind"),
                    "avail_mb": preflight.get("avail_mb"),
                },
            )
            if preflight.get("blocked"):
                self.decision = {
                    "status": "BLOCKED",
                    "reason": preflight.get("reason") or "preflight_blocked",
                    "wall_violation": False,
                    "wall_trigger": "preflight",
                }
                self._record_phase("drive", "SKIPPED", {"why": "preflight_blocked"})
                return self._finalize()
            if time.monotonic() >= self.run_start + float(self.opts.whole_timeout_s):
                self.decision = {
                    "status": "TIMEOUT",
                    "reason": "whole_deadline_exceeded_before_spawn",
                    "wall_violation": True,
                    "wall_trigger": "whole",
                }
                self._record_phase("drive", "SKIPPED", {"why": "whole_deadline_before_spawn"})
                return self._finalize()
            self._spawn()
            self._record_phase("drive", "SPAWNED", {"pid": self.pid, "resolved_kind": self._resolved_kind})
            watchdog = threading.Thread(target=self._watchdog, name="wd-" + self.spec["case_id"], daemon=True)
            watchdog.start()
            self._wait_done()
            return self._finalize()
        except BaseException as exc:
            self.logger.log("[%s] internal error: %s\n%s" % (self.spec["case_id"], exc, traceback.format_exc()))
            if self.decision is None:
                self.decision = {
                    "status": "UNDECIDABLE",
                    "reason": "internal_error: %s: %s" % (type(exc).__name__, exc),
                    "wall_violation": False,
                    "wall_trigger": "internal",
                }
            try:
                self._kill_tree()
            except Exception:
                pass
            try:
                return self._finalize()
            except Exception as exc2:
                self.logger.log("[%s] finalize error: %s" % (self.spec["case_id"], exc2))
                return {
                    "case_id": self.spec["case_id"],
                    "script": self.spec.get("script"),
                    "status": "UNDECIDABLE",
                    "reason": "finalize_error: %s" % exc2,
                    "wall_actual": 0.0,
                    "wall_limit": float(self.opts.case_timeout_s),
                    "wall_violation": False,
                    "exit_code": None,
                    "evidence": {},
                    "resource": {},
                    "orphans": [],
                    "run_id": self.run_id,
                    "runbook_version": self.runbook_version,
                    "runbook_version_source": self.runbook_version_source,
                    "adapter_status": "UNDECIDABLE",
                    "case_verdict": None,
                    "verdict_conflict": False,
                    "verdict_source": {"path": str(self.case_result_path), "exists": False, "verdict": None, "source": None, "problems": ["finalize_error"]},
                    "phases": list(self.phase_records),
                    "phases_jsonl": str(self.phase_path),
                    "mdlt_gate": getattr(self.opts, "mdlt_gate", "off"),
                    "manifest_validation": self.manifest_report,
                }

    def _preflight(self):
        preflight = {
            "approval_ok": True,
            "script_ok": False,
            "resource_ok": False,
            "blocked": False,
            "reason": "",
            "resolved_kind": None,
            "avail_mb": None,
            "avail_floor_mb": float(self.opts.avail_floor_mb),
        }
        blocked = getattr(self.opts, "global_block_reason", None)
        if blocked:
            preflight["blocked"] = True
            preflight["reason"] = blocked
            preflight["approval_ok"] = False
            return preflight
        gate_mode = getattr(self.opts, "mdlt_gate", "off") or "off"
        if gate_mode in ("warn", "hard"):
            self.manifest_report = validate_mdlt_manifest(getattr(self.opts, "manifest", None))
            self.manifest_report["gate_mode"] = gate_mode
            self._write_json(self.case_dir / "manifest_validation.json", self.manifest_report)
            problems = self.manifest_report.get("problems") or []
            if problems:
                self.logger.log(
                    "[%s] mdlt_gate=%s manifest problems=%d reason=%s"
                    % (self.spec["case_id"], gate_mode, len(problems), self.manifest_report.get("reason"))
                )
            preflight["mdlt_gate"] = {
                "gate_mode": gate_mode,
                "ok": bool(self.manifest_report.get("ok")),
                "reason": self.manifest_report.get("reason"),
                "problem_count": len(problems),
                "recipe_id": self.manifest_report.get("recipe_id"),
                "recipe_hit": bool(self.manifest_report.get("recipe_hit")),
            }
            if gate_mode == "hard" and problems:
                preflight["blocked"] = True
                preflight["reason"] = self.manifest_report.get("reason") or "manifest_invalid"
                return preflight
        else:
            preflight["mdlt_gate"] = {"gate_mode": "off", "skipped": True}
        resolved = resolve_argv(self.spec["script"], self.spec["args"], self.opts.cwd)
        preflight["resolved_kind"] = resolved.get("kind")
        self._resolved_kind = resolved.get("kind")
        if not resolved.get("ok"):
            preflight["blocked"] = True
            preflight["reason"] = resolved.get("reason") or "script_not_found"
            return preflight
        self.argv = resolved["argv"]
        preflight["script_ok"] = True
        avail = read_avail_mb_stable(3)
        os_avail = _avail_mb_ctypes()
        self._avail_before = avail
        self._avail_min = avail
        if os_avail is not None:
            self._avail_os_min = os_avail
        preflight["avail_mb"] = None if avail is None else round(avail, 1)
        preflight["os_avail_mb"] = None if os_avail is None else round(os_avail, 1)
        if avail is not None and avail < float(self.opts.avail_floor_mb):
            preflight["blocked"] = True
            preflight["reason"] = "resource_avail_low"
            return preflight
        preflight["resource_ok"] = True
        return preflight

    def _spawn(self):
        self._out_f = open(self.stdout_path, "ab")
        self._err_f = open(self.stderr_path, "ab")
        env = dict(os.environ)
        env["TEST_WALL_PROGRESS_FILE"] = str(self.progress_path.resolve())
        env[CASE_RESULT_ENV] = str(self.case_result_path.resolve())
        self.logger.log("[%s] spawn argv=%s cwd=%s" % (self.spec["case_id"], self.argv, self.opts.cwd))
        self._start_mono = time.monotonic()
        self._started_at = utc_now_iso()
        self.proc = subprocess.Popen(
            self.argv,
            cwd=self.opts.cwd,
            stdin=DEVNULL,
            stdout=self._out_f,
            stderr=self._err_f,
            env=env,
            creationflags=self.creationflags,
        )
        self.pid = self.proc.pid
        self._proc_create_time = _process_create_time(self.pid)
        self._recorded_pids[self.pid] = self._proc_create_time
        self._snapshot_tree()
        now = time.monotonic()
        self._hb_last = now
        self._hb_stdout = _file_size(self.stdout_path)
        self._hb_stderr = _file_size(self.stderr_path)
        self._hb_progress = _progress_signature(self.progress_path)

    def _snapshot_tree(self):
        if self.proc is None:
            return
        if _HAS_PSUTIL:
            try:
                root = psutil.Process(self.proc.pid)
                for p in [root] + _safe_children(root):
                    try:
                        if p.pid != root.pid and (p.name() or "").lower() in OS_HELPER_NAMES:
                            continue
                        self._recorded_pids[p.pid] = float(p.create_time())
                    except Exception:
                        pass
                return
            except Exception:
                pass
        if self.proc.pid not in self._recorded_pids:
            self._recorded_pids[self.proc.pid] = self._proc_create_time

    def _sample_resources(self):
        avail = read_avail_mb()
        os_avail = _avail_mb_ctypes()
        child = tree_rss_mb(self.pid)
        adapter = self_rss_mb()
        if avail is not None:
            self._avail_min = avail if self._avail_min is None else min(self._avail_min, avail)
        if os_avail is not None:
            self._avail_os_min = os_avail if self._avail_os_min is None else min(self._avail_os_min, os_avail)
        if avail is not None and os_avail is not None:
            self._instrument_delta_max = max(self._instrument_delta_max, abs(float(avail) - float(os_avail)))
        gate_avail, self._avail_low_streak, confirmed_low = confirm_avail_gate(
            avail, self.opts.avail_floor_mb, self._avail_low_streak)
        self._avail_low_streak_max = max(self._avail_low_streak_max, self._avail_low_streak)
        self._adapter_rss_max = max(self._adapter_rss_max, adapter)
        self._child_rss_max = max(self._child_rss_max, child)
        if len(self._res_samples) < 200:
            self._res_samples.append(
                {
                    "t": round(time.monotonic() - self._start_mono, 3),
                    "avail_mb": None if avail is None else round(avail, 1),
                    "os_avail_mb": None if os_avail is None else round(os_avail, 1),
                    "avail_gate_mb": None if gate_avail is None else round(gate_avail, 1),
                    "avail_low_streak": self._avail_low_streak,
                    "confirmed_low": bool(confirmed_low),
                    "adapter_rss_mb": round(adapter, 1),
                    "child_rss_mb": round(child, 1),
                }
            )
        return evaluate_resources(gate_avail, adapter, child, self.opts.rss_limit_mb, self.opts.avail_floor_mb)

    def _watchdog(self):
        tick = max(0.05, min(0.5, float(self.opts.step_timeout_s) / 10.0))
        try:
            while not self.done.is_set():
                now = time.monotonic()
                size_out = _file_size(self.stdout_path)
                size_err = _file_size(self.stderr_path)
                sig_prog = _progress_signature(self.progress_path)
                if size_out > self._hb_stdout or size_err > self._hb_stderr or sig_prog != self._hb_progress:
                    self._hb_last = now
                    self._hb_stdout = max(self._hb_stdout, size_out)
                    self._hb_stderr = max(self._hb_stderr, size_err)
                    self._hb_progress = sig_prog
                resource_reason = self._sample_resources()
                if resource_reason:
                    self._decide("BLOCKED", resource_reason, True, "resource")
                    return
                case_deadline = self._start_mono + float(self.opts.case_timeout_s)
                whole_deadline = self.run_start + float(self.opts.whole_timeout_s)
                if now >= case_deadline:
                    self._decide("TIMEOUT", "case_deadline_exceeded:%ss" % self.opts.case_timeout_s, True, "case")
                    return
                if now >= whole_deadline:
                    self._decide("TIMEOUT", "whole_deadline_exceeded:%ss" % self.opts.whole_timeout_s, True, "whole")
                    return
                if float(self.opts.stall_s) > 0 and (now - self._hb_last) >= float(self.opts.stall_s):
                    self._decide("STALL", "stall_no_heartbeat:%ss" % self.opts.stall_s, True, "stall")
                    return
                rc = self.proc.poll()
                if rc is not None:
                    self._decide_exit(rc)
                    return
                self.done.wait(timeout=tick)
        except BaseException as exc:
            self.logger.log("[%s] watchdog error: %s\n%s" % (self.spec["case_id"], exc, traceback.format_exc()))
            if self.decision is None:
                self._decide("UNDECIDABLE", "watchdog_error:%s" % exc, False, "internal")

    def _decide(self, status, reason, wall_violation, wall_trigger):
        with self._lock:
            if self.decision is not None:
                return
            self.adapter_status = status
            self.decision = {
                "status": status,
                "reason": reason,
                "wall_violation": bool(wall_violation),
                "wall_trigger": wall_trigger,
            }
        self.logger.log("[%s] decision=%s reason=%s trigger=%s" % (self.spec["case_id"], status, reason, wall_trigger))
        self._kill_tree()
        self.done.set()

    def _decide_exit(self, rc):
        """Record the process status only (F41 WP-0.2 / B-106).

        `rc` never decides the product verdict by itself: it is stored as
        `adapter_status` and `_finalize` merges it with the script's four-value
        verdict (`case_result.json`). A non-zero rc with a BLOCKED / UNDECIDABLE
        verdict must not become a product FAIL.
        """
        with self._lock:
            if self.decision is not None:
                return
            if rc == 0:
                self.adapter_status = "PASS"
                self.decision = {"status": "PASS", "reason": "completed_exit_0", "wall_violation": False, "wall_trigger": "natural_exit"}
            else:
                self.adapter_status = "FAIL"
                self.decision = {"status": "FAIL", "reason": "nonzero_exit:%s" % rc, "wall_violation": False, "wall_trigger": "natural_exit"}
        self.logger.log(
            "[%s] natural exit rc=%s adapter_status=%s (final verdict resolved in finalize)"
            % (self.spec["case_id"], rc, self.adapter_status)
        )
        self.done.set()

    def _kill_tree(self):
        if self.proc is None:
            return
        if self.proc.poll() is not None:
            return
        self._snapshot_tree()
        result = kill_pid_tree(self.proc.pid, float(self.opts.step_timeout_s))
        self._kill_method = result.get("method")
        try:
            self.proc.wait(timeout=min(5.0, max(1.0, float(self.opts.step_timeout_s))))
        except Exception:
            pass

    def _wait_done(self):
        remaining = max(0.0, (self.run_start + float(self.opts.whole_timeout_s)) - time.monotonic())
        hard = max(1.0, remaining + min(5.0, max(1.0, float(self.opts.step_timeout_s))))
        started = time.monotonic()
        while not self.done.is_set():
            if time.monotonic() - started > hard:
                self.logger.log("[%s] watchdog no response; forcing internal stop" % self.spec["case_id"])
                self._decide("UNDECIDABLE", "watchdog_no_response", False, "internal")
                break
            self.done.wait(timeout=0.1)

    def _is_os_helper(self, pid):
        if not _HAS_PSUTIL:
            return False
        try:
            return (psutil.Process(pid).name() or "").lower() in OS_HELPER_NAMES
        except Exception:
            return False

    def _collect_orphans(self):
        settle_deadline = time.monotonic() + min(2.0, max(0.1, float(self.opts.step_timeout_s)))
        while time.monotonic() < settle_deadline:
            pending = [
                pid
                for pid, create_time_value in self._recorded_pids.items()
                if pid != self.pid and _is_alive_match(pid, create_time_value) and not self._is_os_helper(pid)
            ]
            if not pending:
                break
            time.sleep(0.05)
        orphans = []
        ignored = []
        for pid, create_time_value in list(self._recorded_pids.items()):
            alive = _is_alive_match(pid, create_time_value)
            if not alive:
                continue
            if pid == self.pid:
                if self.proc is not None and self.proc.poll() is None:
                    orphans.append({"pid": pid, "kind": "root", "recorded_create_time": create_time_value})
                continue
            if self._is_os_helper(pid):
                ignored.append({"pid": pid, "kind": "os_helper", "recorded_create_time": create_time_value})
                continue
            orphans.append({"pid": pid, "kind": "descendant", "recorded_create_time": create_time_value})
        return orphans, ignored

    def _finalize(self):
        if self.proc is not None and self.proc.poll() is None:
            self._kill_tree()
        if self._out_f is not None:
            try:
                self._out_f.close()
            except Exception:
                pass
            self._out_f = None
        if self._err_f is not None:
            try:
                self._err_f.close()
            except Exception:
                pass
            self._err_f = None
        wall_actual = round(time.monotonic() - self._start_mono, 3) if self._start_mono is not None else 0.0
        exit_code = None
        if self.proc is not None:
            rc = self.proc.poll()
            exit_code = rc if rc is not None else -1
        decision = self.decision or {
            "status": "UNDECIDABLE",
            "reason": "no_decision",
            "wall_violation": False,
            "wall_trigger": "internal",
        }
        adapter_status = decision["status"]
        if adapter_status not in STATUSES:
            adapter_status = "UNDECIDABLE"
        self.adapter_status = adapter_status
        adapter_reason = decision.get("reason") or ""
        trigger = decision.get("wall_trigger")
        wall_violation = bool(decision.get("wall_violation"))
        if adapter_status in FALSE_TRIGGER_ONLY_PASS:
            wall_violation = True

        self.case_verdict, self.verdict_info = read_case_verdict(self.case_result_path)
        status, self.verdict_conflict, conflict_reason = resolve_verdict(adapter_status, self.case_verdict)
        reason = adapter_reason
        if conflict_reason:
            reason = conflict_reason + ("; adapter:" + adapter_reason if adapter_reason else "")
        elif status != adapter_status:
            reason = "case_verdict:%s (adapter:%s)" % (self.case_verdict, adapter_reason or adapter_status)
        if status in FALSE_TRIGGER_ONLY_PASS and not reason:
            reason = "%s_unspecified" % status.lower()
        if status != "PASS" and not reason:
            reason = "%s_unspecified" % status.lower()
        if status in FALSE_TRIGGER_ONLY_PASS:
            wall_violation = True
        orphans, ignored_helpers = self._collect_orphans()
        self._write_json(
            self.case_dir / "orphans.json",
            {
                "orphans": orphans,
                "ignored_os_helpers": ignored_helpers,
                "recorded_pids": [{"pid": k, "create_time": v} for k, v in self._recorded_pids.items()],
                "kill_method": self._kill_method,
            },
        )
        blocked_reason = None
        if adapter_status == "BLOCKED" and (str(adapter_reason).startswith("resource") or trigger == "resource"):
            blocked_reason = adapter_reason
        resources = {
            "avail_mb_before": None if self._avail_before is None else round(self._avail_before, 1),
            "avail_mb_min": None if self._avail_min is None else round(self._avail_min, 1),
            "avail_os_mb_min": None if self._avail_os_min is None else round(self._avail_os_min, 1),
            "avail_low_streak_max": self._avail_low_streak_max,
            "avail_confirm_ticks": AVAIL_CONFIRM_TICKS,
            "instrument_delta_max_mb": round(self._instrument_delta_max, 3),
            "instrument_consistent": bool(self._instrument_delta_max <= 64.0),
            "adapter_rss_mb_max": round(self._adapter_rss_max, 3),
            "child_rss_mb_max": round(self._child_rss_max, 3),
            "rss_limit_mb": float(self.opts.rss_limit_mb),
            "avail_floor_mb": float(self.opts.avail_floor_mb),
            "blocked_reason": blocked_reason,
            "samples": self._res_samples[-50:],
        }
        self._write_json(self.case_dir / "resources.json", resources)
        wall_limit = float(self.opts.case_timeout_s)
        if trigger == "whole":
            wall_limit = float(self.opts.whole_timeout_s)
        if trigger == "preflight":
            wall_limit = 0.0
        approval = {
            "approved_overrun": bool(self.opts.approved_overrun),
            "human_approved": bool(self.opts.human_approved),
            "approval_ref": self.opts.approval_ref or "",
            "case_level": approval_level(self.opts.case_timeout_s),
            "whole_level": approval_level(self.opts.whole_timeout_s),
            "effective_case_timeout_s": float(self.opts.case_timeout_s),
            "effective_whole_timeout_s": float(self.opts.whole_timeout_s),
        }
        finished_at = utc_now_iso()
        time_wall = {
            "case_id": self.spec["case_id"],
            "case_timeout_s": float(self.opts.case_timeout_s),
            "whole_timeout_s": float(self.opts.whole_timeout_s),
            "step_timeout_s": float(self.opts.step_timeout_s),
            "stall_s": float(self.opts.stall_s),
            "approval": approval,
            "wall_actual": wall_actual,
            "wall_limit": wall_limit,
            "wall_violation": wall_violation,
            "wall_trigger": trigger,
            "started_at": self._started_at,
            "finished_at": finished_at,
        }
        self._write_core(self.case_dir / "time_wall.json", time_wall)
        cmd_info = {
            "case_id": self.spec["case_id"],
            "argv": self.argv,
            "cwd": self.cwd,
            "env_whitelist": {
                "TEST_WALL_PROGRESS_FILE": str(self.progress_path.resolve()),
                CASE_RESULT_ENV: str(self.case_result_path.resolve()),
            },
            "pid": self.pid,
            "creationflags": self.creationflags,
            "resolved_kind": self._resolved_kind,
        }
        self._write_json(self.case_dir / "cmd.json", cmd_info)
        evidence = {
            "dir": str(self.case_dir),
            "result_json": str(self.case_dir / "result.json"),
            "time_wall": str(self.case_dir / "time_wall.json"),
            "preflight": str(self.case_dir / "preflight.json"),
            "cmd": str(self.case_dir / "cmd.json"),
            "stdout": str(self.stdout_path),
            "stderr": str(self.stderr_path),
            "progress": str(self.progress_path),
            "resources": str(self.case_dir / "resources.json"),
            "orphans": str(self.case_dir / "orphans.json"),
            "phases": str(self.phase_path),
            "case_result": str(self.case_result_path),
            "manifest_validation": (
                str(self.case_dir / "manifest_validation.json") if self.manifest_report is not None else None
            ),
        }
        # U7 overlay: core evidence writes that already failed (preflight / time_wall).
        status, reason = evidence_write_overlay(status, self._core_write_failures, reason)
        self._record_phase(
            "judge",
            status,
            {
                "adapter_status": adapter_status,
                "case_verdict": self.case_verdict,
                "verdict_conflict": self.verdict_conflict,
                "verdict_source": self.verdict_info,
                "exit_code": exit_code,
                "wall_trigger": trigger,
                "reason": reason,
            },
        )
        result = {
            "case_id": self.spec["case_id"],
            "script": self.spec.get("script"),
            "argv": self.argv,
            "cwd": self.cwd,
            "status": status,
            "reason": reason,
            "exit_code": exit_code,
            "wall_actual": wall_actual,
            "wall_limit": wall_limit,
            "wall_violation": wall_violation,
            "wall_trigger": trigger,
            "started_at": self._started_at,
            "finished_at": finished_at,
            "evidence": evidence,
            "resource": resources,
            "orphans": orphans,
            "run_id": self.run_id,
            "runbook_version": self.runbook_version,
            "runbook_version_source": self.runbook_version_source,
            "adapter_status": adapter_status,
            "case_verdict": self.case_verdict,
            "verdict_conflict": bool(self.verdict_conflict),
            "verdict_source": self.verdict_info,
            "phases": list(self.phase_records),
            "phases_jsonl": str(self.phase_path),
            "mdlt_gate": (self.manifest_report or {}).get("gate_mode", getattr(self.opts, "mdlt_gate", "off")),
            "manifest_validation": self.manifest_report,
            "evidence_dir_policy": getattr(self.opts, "evidence_dir_policy", None),
        }
        self._record_phase(
            "closeout",
            "DONE",
            {
                "evidence_dir": str(self.case_dir),
                "orphans": len(orphans),
                "core_write_failures": list(self._core_write_failures),
            },
        )
        phases_error = self._flush_phases()
        result["phases"] = list(self.phase_records)
        if phases_error:
            result["phases_error"] = phases_error
        wrote = self._write_core(self.case_dir / "result.json", result)
        if not wrote:
            status, reason = evidence_write_overlay(status, ["result.json"], reason)
            self._record_phase("closeout", "EVIDENCE_WRITE_FAILED", {"failed": "result.json"})
            self._flush_phases()
            result["status"] = status
            result["reason"] = reason
            result["phases"] = list(self.phase_records)
            self._write_core(self.case_dir / "result.json", result)
        return result

    def _record_phase(self, stage, status, detail=None):
        detail_obj = dict(detail or {})
        detail_obj.setdefault("case_id", self.spec.get("case_id"))
        rec = phase_record(stage, status, detail_obj)
        self.phase_records.append(rec)
        return rec

    def _flush_phases(self):
        try:
            write_jsonl(self.phase_path, self.phase_records)
            return None
        except Exception as exc:
            msg = "phases_jsonl_write_failed:%s:%s" % (type(exc).__name__, exc)
            self.logger.log("[%s] %s" % (self.spec.get("case_id"), msg))
            return msg

    def _write_core(self, path, obj):
        try:
            write_json(path, obj)
            return True
        except Exception as exc:
            name = Path(path).name
            if name not in self._core_write_failures:
                self._core_write_failures.append(name)
            self.logger.log(
                "[%s] CORE evidence write failed %s: %s" % (self.spec.get("case_id"), name, exc)
            )
            return False

    def _write_json(self, path, obj):
        try:
            write_json(path, obj)
        except Exception as exc:
            self.logger.log("[%s] failed to write %s: %s" % (self.spec.get("case_id"), path, exc))


class _OrderedScriptAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        seq = getattr(namespace, "script_seq", None)
        if seq is None:
            seq = []
            setattr(namespace, "script_seq", seq)
        seq.append(("script", values))


class _OrderedScriptArgAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        seq = getattr(namespace, "script_seq", None)
        if not seq:
            parser.error("--script-arg must follow a --script")
        seq.append(("arg", values))


def build_parser():
    parser = argparse.ArgumentParser(
        description="F40 test entry adapter: single code-level time wall entry for channel A / MDLT / RT runs.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--script", action=_OrderedScriptAction, dest="script_seq", metavar="SCRIPT", default=None,
                        help="repeatable; each occurrence opens one case (existing .py -> python, else PATH executable)")
    parser.add_argument("--script-arg", action=_OrderedScriptArgAction, dest="script_seq", metavar="ARG", default=None,
                        help="repeatable; binds to the most recent --script")
    parser.add_argument("--cwd", default=None, help="child working directory (also used for relative --script resolution)")
    parser.add_argument("--case-id", action="append", default=None, metavar="ID",
                        help="repeatable; omit for auto ids, or give exactly one per case")
    parser.add_argument("--evidence-dir", default=None, help="evidence root (default: evidence/runs/f40_test_adapter/runs/<utc>_<pid>)")
    parser.add_argument("--json-out", default=None, help="aggregate summary path (default: <evidence-dir>/summary.json)")
    parser.add_argument("--case-timeout-s", type=float, default=120.0, help="per-case wall seconds")
    parser.add_argument("--whole-timeout-s", type=float, default=300.0, help="whole-run wall seconds")
    parser.add_argument("--step-timeout-s", type=float, default=30.0, help="single observation / cleanup step wall seconds")
    parser.add_argument("--stall-s", type=float, default=30.0, help="no-heartbeat stall seconds (0 disables)")
    parser.add_argument("--approved-overrun", action="store_true", help="approve case/whole wall in (120s, 300s]")
    parser.add_argument("--human-approved", action="store_true", help="human approval for case/whole wall >300s")
    parser.add_argument("--approval-ref", default="", help="approval reference (required with overrun / human)")
    parser.add_argument("--parallel", type=int, default=1, help="concurrent cases")
    parser.add_argument("--max-concurrency", type=int, default=None, help="alias cap; overrides --parallel when given")
    parser.add_argument("--rss-limit-mb", type=float, default=1024.0, help="adapter + child tree RSS limit")
    parser.add_argument("--avail-floor-mb", type=float, default=6144.0, help="system available memory floor")
    parser.add_argument("--mem-cleaner", default=None, metavar="PATH",
                        help="optional WinMemoryCleaner.exe; when set, pre-spawn memory relief runs if avail < threshold or load >= 80%% (default: disabled)")
    parser.add_argument("--mem-clean-threshold-mb", type=float, default=6144.0,
                        help="avail threshold (MB) that triggers --mem-cleaner")
    parser.add_argument("--mem-clean-target-mb", type=float, default=6144.0,
                        help="post-clean avail target (MB); /StandbyListLowPriority then /StandbyList until reached")
    parser.add_argument("--self-test", action="store_true",
                        help="run built-in S1-S23 self-test (26 ids: S6a/b/c, S10a/b, S14-S17, S18-S21, S22/S23) and exit")
    parser.add_argument("--runbook-version", default=None,
                        help="explicit override for result.json.runbook_version; default = read the runbook.md first line (`# MDLT Runbook vX.Y.Z`), constant only as fallback")
    parser.add_argument("--mdlt-gate", choices=MDLT_GATE_MODES, default="off",
                        help="MDLT manifest structural gate: off (default, legacy behaviour) / warn (record only) / hard (BLOCKED on missing or invalid manifest)")
    parser.add_argument("--manifest", default=None, metavar="PATH",
                        help="manifest document (json / yaml / runbook.md with a fenced yaml block); consumed by --mdlt-gate warn|hard")
    parser.add_argument("--allow-existing-evidence-dir", action="store_true",
                        help="escape hatch (self-test only): allow a non-empty evidence dir; otherwise it is BLOCKED(evidence_dir_not_unique) before any write/spawn")
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--no-window", dest="no_window", action="store_true", default=True,
                        help="use CREATE_NO_WINDOW for children")
    window.add_argument("--allow-window", dest="no_window", action="store_false", default=argparse.SUPPRESS,
                        help="allow child console windows (debug only)")
    return parser


def normalize_argv(argv):
    if argv is None:
        argv = sys.argv[1:]
    out = []
    idx = 0
    consumes_value = {"--script", "--script-arg"}
    while idx < len(argv):
        token = argv[idx]
        if token in consumes_value and idx + 1 < len(argv):
            out.append(token + "=" + argv[idx + 1])
            idx += 2
            continue
        out.append(token)
        idx += 1
    return out


def parse_case_specs(ns):
    seq = getattr(ns, "script_seq", None) or []
    raw = []
    current = None
    for kind, value in seq:
        if kind == "script":
            current = {"script": value, "args": []}
            raw.append(current)
        elif kind == "arg":
            if current is None:
                raise ArgError("--script-arg given before any --script")
            current["args"].append(value)
    if not raw:
        raise ArgError("no --script provided")
    case_ids = ns.case_id or []
    if len(case_ids) not in (0, len(raw)):
        raise ArgError("--case-id count (%d) must be 0 or equal to --script count (%d)" % (len(case_ids), len(raw)))
    specs = []
    if case_ids:
        for idx, (item, cid) in enumerate(zip(raw, case_ids), start=1):
            specs.append({"case_id": sanitize_id(cid), "script": item["script"], "args": item["args"], "ordinal": idx})
    else:
        for idx, item in enumerate(raw, start=1):
            base = Path(item["script"]).name
            specs.append({"case_id": "%02d_%s" % (idx, sanitize_id(base)), "script": item["script"], "args": item["args"], "ordinal": idx})
    seen = {}
    for spec in specs:
        cid = spec["case_id"]
        if cid in seen:
            seen[cid] += 1
            spec["case_id"] = "%s_%d" % (cid, seen[cid])
        else:
            seen[cid] = 0
    return specs


def _args_effective(ns, requested_concurrency, effective_concurrency, degraded_by_resource):
    return {
        "case_timeout_s": float(ns.case_timeout_s),
        "whole_timeout_s": float(ns.whole_timeout_s),
        "step_timeout_s": float(ns.step_timeout_s),
        "stall_s": float(ns.stall_s),
        "parallel": int(ns.parallel),
        "max_concurrency": None if ns.max_concurrency is None else int(ns.max_concurrency),
        "requested_concurrency": int(requested_concurrency),
        "effective_concurrency": int(effective_concurrency),
        "degraded_by_resource": bool(degraded_by_resource),
        "est_case_mb": EST_CASE_MB,
        "rss_limit_mb": float(ns.rss_limit_mb),
        "avail_floor_mb": float(ns.avail_floor_mb),
        "approved_overrun": bool(ns.approved_overrun),
        "human_approved": bool(ns.human_approved),
        "approval_ref": ns.approval_ref or "",
        "no_window": bool(ns.no_window),
        "mem_cleaner": ns.mem_cleaner or None,
        "mem_clean_threshold_mb": float(ns.mem_clean_threshold_mb),
        "mem_clean_target_mb": float(ns.mem_clean_target_mb),
        "runbook_version": getattr(ns, "runbook_version_resolved", None) or getattr(ns, "runbook_version", None) or ADAPTER_RUNBOOK_VERSION,
        "runbook_version_source": getattr(ns, "runbook_version_source", None) or "fallback_const",
        "mdlt_gate": getattr(ns, "mdlt_gate", "off") or "off",
        "manifest": getattr(ns, "manifest", None),
        "allow_existing_evidence_dir": bool(getattr(ns, "allow_existing_evidence_dir", False)),
        "evidence_dir_policy": getattr(ns, "evidence_dir_policy", None),
    }


def _counts_by(results, field):
    counts = {}
    for result in results or []:
        if not result:
            continue
        key = result.get(field) or "UNKNOWN"
        counts[key] = counts.get(key, 0) + 1
    return counts


def run_cases(specs, ns, run_id, evidence_dir, logger, concurrency, run_start=None):
    if run_start is None:
        run_start = time.monotonic()
    results = [None] * len(specs)
    if concurrency <= 1 or len(specs) <= 1:
        for idx, spec in enumerate(specs):
            results[idx] = CaseRunner(spec, ns, run_id, run_start, evidence_dir, logger).run()
        return results, run_start
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {}
        for idx, spec in enumerate(specs):
            runner = CaseRunner(spec, ns, run_id, run_start, evidence_dir, logger)
            futures[pool.submit(runner.run)] = idx
        for fut in as_completed(futures):
            idx = futures[fut]
            try:
                results[idx] = fut.result()
            except BaseException as exc:
                logger.log("[%s] worker crashed: %s" % (specs[idx]["case_id"], exc))
                results[idx] = {
                    "case_id": specs[idx]["case_id"],
                    "script": specs[idx].get("script"),
                    "status": "UNDECIDABLE",
                    "reason": "worker_error: %s" % exc,
                    "wall_actual": 0.0,
                    "wall_limit": float(ns.case_timeout_s),
                    "wall_violation": False,
                    "exit_code": None,
                    "evidence": {},
                    "resource": {},
                    "orphans": [],
                    "run_id": run_id,
                    "runbook_version": getattr(ns, "runbook_version_resolved", None) or getattr(ns, "runbook_version", None) or ADAPTER_RUNBOOK_VERSION,
                    "runbook_version_source": getattr(ns, "runbook_version_source", None) or "fallback_const",
                    "adapter_status": "UNDECIDABLE",
                    "case_verdict": None,
                    "verdict_conflict": False,
                    "verdict_source": {"path": None, "exists": False, "verdict": None, "source": None, "problems": ["worker_error"]},
                    "phases": [],
                    "phases_jsonl": None,
                    "mdlt_gate": getattr(ns, "mdlt_gate", "off"),
                    "manifest_validation": None,
                }
    return results, run_start


def main(argv=None):
    parser = build_parser()
    ns = parser.parse_args(normalize_argv(argv))
    if ns.self_test:
        return run_self_test(ns)
    runbook_info = resolve_runbook_version(getattr(ns, "runbook_version", None))
    ns.runbook_version_resolved = runbook_info["version"]
    ns.runbook_version_source = runbook_info["source"]
    ns.runbook_version_info = runbook_info
    if runbook_info.get("problem"):
        sys.stderr.write(
            "WARN runbook_version fallback: %s (using %s, source=%s, path=%s)\n"
            % (runbook_info["problem"], runbook_info["version"], runbook_info["source"], runbook_info["path"])
        )
    try:
        specs = parse_case_specs(ns)
    except ArgError as exc:
        sys.stderr.write("argument error: %s\n" % exc)
        return 2
    requested_concurrency = ns.max_concurrency if ns.max_concurrency is not None else ns.parallel
    try:
        requested_concurrency = max(1, int(requested_concurrency))
    except Exception:
        requested_concurrency = 1
    approval_ok, approval_reason = check_approval(
        ns.case_timeout_s, ns.whole_timeout_s, ns.approved_overrun, ns.human_approved, ns.approval_ref
    )
    ns.global_block_reason = None if approval_ok else ("approval_required: " + approval_reason)
    run_id = "%s_%d" % (utc_stamp(), os.getpid())
    evidence_dir = Path(ns.evidence_dir) if ns.evidence_dir else (DEFAULT_RUN_ROOT / run_id)
    evidence_dir_policy = check_evidence_dir_policy(
        evidence_dir, bool(getattr(ns, "allow_existing_evidence_dir", False))
    )
    ns.evidence_dir_policy = evidence_dir_policy
    if not evidence_dir_policy["allowed"]:
        blocked = {
            "status": "BLOCKED",
            "reason": evidence_dir_policy["reason"] or "evidence_dir_not_unique",
            "evidence_dir": str(evidence_dir),
            "entries_sample": (evidence_dir_policy.get("entries") or [])[:20],
            "allow_existing_evidence_dir": bool(getattr(ns, "allow_existing_evidence_dir", False)),
            "wrote_files": False,
            "spawned": False,
        }
        sys.stderr.write(
            "BLOCKED(%s): evidence dir %s already exists and is not empty; no file written, nothing spawned. "
            "Use a fresh --evidence-dir (--allow-existing-evidence-dir is only for self-referential runs).\n"
            % (blocked["reason"], evidence_dir)
        )
        print("ADAPTER_PREFLIGHT_BLOCKED=" + json.dumps(blocked, ensure_ascii=False))
        return 2
    evidence_dir = ensure_dir(evidence_dir)
    logger = Logger(evidence_dir / "adapter.log")
    logger.log("run_id=%s adapter=%s" % (run_id, ADAPTER_PATH))
    logger.log("approval_ok=%s reason=%s" % (approval_ok, approval_reason))
    pre_start = time.monotonic()
    clean_report = None
    if ns.global_block_reason:
        logger.log("mem cleaner skipped: approval blocked, no case will spawn")
    else:
        try:
            clean_report = maybe_clean_memory(
                ns, evidence_dir, logger, deadline_mono=pre_start + float(ns.whole_timeout_s)
            )
        except BaseException as exc:
            logger.log("mem cleaner internal error (ignored): %s" % exc)
    if clean_report is not None:
        logger.log(
            "mem_cleaner triggered=%s attempted=%s skipped=%s note=%s avail=%s->%s steps=%d"
            % (
                clean_report.get("triggered"),
                clean_report.get("attempted"),
                clean_report.get("skipped"),
                clean_report.get("note"),
                clean_report.get("avail_mb_before"),
                clean_report.get("avail_mb_after"),
                len(clean_report.get("steps") or []),
            )
        )
    avail_before = read_avail_mb()
    effective_concurrency = cap_concurrency(requested_concurrency, avail_before)
    degraded_by_resource = effective_concurrency < requested_concurrency
    if degraded_by_resource:
        logger.log(
            "concurrency capped by resource: requested=%d -> effective=%d (avail_mb=%s, est_case_mb=%d)"
            % (
                requested_concurrency,
                effective_concurrency,
                "unknown" if avail_before is None else round(avail_before, 1),
                EST_CASE_MB,
            )
        )
    whole_start_iso = utc_now_iso()
    results, run_start = run_cases(
        specs, ns, run_id, evidence_dir, logger, effective_concurrency, run_start=pre_start
    )
    total_wall = round(time.monotonic() - run_start, 3)
    counts = {status: 0 for status in STATUSES}
    for result in results:
        if result is None:
            continue
        status = result.get("status", "UNDECIDABLE")
        counts[status] = counts.get(status, 0) + 1
    exit_code = classify_exit(results, approval_ok)
    summary = {
        "run_id": run_id,
        "generated_at": utc_now_iso(),
        "args_effective": _args_effective(ns, requested_concurrency, effective_concurrency, degraded_by_resource),
        "preflight": {
            "approval_ok": approval_ok,
            "approval_reason": approval_reason,
            "global_block_reason": ns.global_block_reason,
            "avail_mb": None if avail_before is None else round(avail_before, 1),
            "avail_floor_mb": float(ns.avail_floor_mb),
            "whole_started_at": whole_start_iso,
            "mem_cleaner": clean_report,
        },
        "cases": [
            {
                "id": r.get("case_id") if r else None,
                "status": r.get("status") if r else "UNDECIDABLE",
                "wall_actual": r.get("wall_actual") if r else 0.0,
                "exit_code": r.get("exit_code") if r else None,
                "reason": r.get("reason") if r else "no_result",
                "adapter_status": r.get("adapter_status") if r else "UNDECIDABLE",
                "case_verdict": r.get("case_verdict") if r else None,
                "verdict_conflict": bool(r.get("verdict_conflict")) if r else False,
                "run_id": r.get("run_id") if r else None,
                "runbook_version": r.get("runbook_version") if r else None,
                "phase_count": len(r.get("phases") or []) if r else 0,
                "mdlt_gate": (r.get("manifest_validation") or {}).get("gate_mode") if r else None,
                "manifest_ok": (r.get("manifest_validation") or {}).get("ok") if r else None,
                "manifest_reason": (r.get("manifest_validation") or {}).get("reason") if r else None,
            }
            for r in results
        ],
        "counts": counts,
        "counts_adapter_status": _counts_by(results, "adapter_status"),
        "verdict_conflicts": sum(1 for r in results if r and r.get("verdict_conflict")),
        "runbook_version": getattr(ns, "runbook_version_resolved", None) or getattr(ns, "runbook_version", None) or ADAPTER_RUNBOOK_VERSION,
        "runbook_version_source": getattr(ns, "runbook_version_source", None) or "fallback_const",
        "mdlt_gate": getattr(ns, "mdlt_gate", "off") or "off",
        "manifest": getattr(ns, "manifest", None),
        "allow_existing_evidence_dir": bool(getattr(ns, "allow_existing_evidence_dir", False)),
        "evidence_dir_policy": getattr(ns, "evidence_dir_policy", None),
        "manifest_validations": [
            {
                "case_id": r.get("case_id"),
                "ok": (r.get("manifest_validation") or {}).get("ok"),
                "reason": (r.get("manifest_validation") or {}).get("reason"),
                "recipe_id": (r.get("manifest_validation") or {}).get("recipe_id"),
                "problems": (r.get("manifest_validation") or {}).get("problems"),
            }
            for r in results
            if r and r.get("manifest_validation") is not None
        ],
        "exit_code": exit_code,
        "whole_wall": float(ns.whole_timeout_s),
        "wall_actual_total": total_wall,
    }
    json_out = Path(ns.json_out) if ns.json_out else (evidence_dir / "summary.json")
    write_json(json_out, summary)
    logger.log("exit_code=%s counts=%s total_wall=%ss" % (exit_code, counts, total_wall))
    return exit_code


def spawn_bounded(argv, cwd, out_path, err_path, timeout_s, creationflags, env_extra=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    ensure_dir(Path(out_path).parent)
    with open(out_path, "wb") as out_f, open(err_path, "wb") as err_f:
        try:
            proc = subprocess.Popen(
                argv, cwd=cwd, stdin=DEVNULL, stdout=out_f, stderr=err_f,
                creationflags=creationflags, env=env,
            )
        except Exception as exc:
            with open(err_path, "a", encoding="utf-8") as ef:
                ef.write("spawn_failed: %s\n" % exc)
            return 1, False, 0.0
        start = time.monotonic()
        while True:
            rc = proc.poll()
            if rc is not None:
                return rc, False, round(time.monotonic() - start, 3)
            if time.monotonic() - start > timeout_s:
                kill_pid_tree(proc.pid, min(10.0, max(1.0, timeout_s)))
                try:
                    proc.wait(timeout=min(3.0, max(0.1, timeout_s)))
                except Exception:
                    pass
                rc = proc.returncode if proc.returncode is not None else -1
                return rc, True, round(time.monotonic() - start, 3)
            time.sleep(0.05)


def _load_case_results(evidence_dir):
    results = []
    evidence_dir = Path(evidence_dir)
    if not evidence_dir.exists():
        return results
    for child in sorted(evidence_dir.iterdir()):
        if child.is_dir() and (child / "result.json").exists():
            try:
                results.append(read_json(child / "result.json"))
            except Exception:
                pass
    return results


def _load_case_time_walls(evidence_dir):
    walls = []
    evidence_dir = Path(evidence_dir)
    if not evidence_dir.exists():
        return walls
    for child in sorted(evidence_dir.iterdir()):
        if child.is_dir() and (child / "time_wall.json").exists():
            try:
                walls.append(read_json(child / "time_wall.json"))
            except Exception:
                pass
    return walls


def _scan_token_processes(token):
    if not _HAS_PSUTIL:
        return None
    hits = []
    try:
        iterator = psutil.process_iter(["pid", "cmdline"])
    except Exception:
        return []
    for proc in iterator:
        try:
            cmdline = proc.info.get("cmdline") or []
            if any(token in (part or "") for part in cmdline):
                hits.append(proc.info.get("pid"))
        except Exception:
            pass
    return hits


def _validate_result_schema(result):
    problems = []
    required = (
        "case_id", "script", "argv", "cwd", "status", "reason", "exit_code",
        "wall_actual", "wall_limit", "wall_violation", "started_at", "finished_at",
        "evidence", "resource", "orphans",
    )
    for key in required:
        if key not in result:
            problems.append("missing_field:%s" % key)
    status = result.get("status")
    if status not in STATUSES:
        problems.append("bad_status:%s" % status)
    evidence = result.get("evidence") or {}
    for key in ("dir", "result_json", "time_wall", "preflight", "cmd", "stdout", "stderr", "progress", "resources", "orphans"):
        if key not in evidence:
            problems.append("missing_evidence:%s" % key)
    if status != "PASS" and not (result.get("reason") or "").strip():
        problems.append("empty_reason_for_%s" % status)
    if status in FALSE_TRIGGER_ONLY_PASS:
        if result.get("wall_violation") is not True:
            problems.append("wall_violation_false_for_%s" % status)
        if not (result.get("reason") or "").strip():
            problems.append("empty_reason_for_%s" % status)
    if not isinstance(result.get("orphans"), list):
        problems.append("orphans_not_list")
    resource = result.get("resource") or {}
    for key in ("avail_mb_before", "avail_mb_min", "adapter_rss_mb_max", "child_rss_mb_max", "rss_limit_mb", "avail_floor_mb", "blocked_reason"):
        if key not in resource:
            problems.append("missing_resource:%s" % key)
    return problems


def _validate_metering_fields(result):
    """F41 FC1: metering fields must be present on NEW results.

    Deliberately NOT part of `_validate_result_schema`: legacy result.json files
    (pre-F41) must keep validating unchanged.
    """
    problems = []
    for key in ("phases", "run_id", "runbook_version", "adapter_status", "case_verdict", "verdict_conflict"):
        if key not in result:
            problems.append("missing_metering:%s" % key)
    phases = result.get("phases")
    if not isinstance(phases, list):
        problems.append("phases_not_list")
    else:
        stages = [p.get("stage") for p in phases if isinstance(p, dict)]
        if stages != list(PHASE_STAGES):
            problems.append("phase_stages:%s" % (stages,))
        for row in phases:
            if not isinstance(row, dict) or not set(("stage", "ts", "status", "detail")).issubset(set(row)):
                problems.append("phase_row_shape")
                break
    if result.get("adapter_status") not in STATUSES:
        problems.append("bad_adapter_status:%s" % (result.get("adapter_status"),))
    case_verdict = result.get("case_verdict")
    if case_verdict is not None and case_verdict not in FOUR_VALUES:
        problems.append("bad_case_verdict:%s" % (case_verdict,))
    if not isinstance(result.get("verdict_conflict"), bool):
        problems.append("verdict_conflict_not_bool")
    if not str(result.get("runbook_version") or "").strip():
        problems.append("empty_runbook_version")
    return problems


def run_self_test(ns):
    token = "f40selftest_%s_%d" % (utc_stamp(), os.getpid())
    base = ensure_dir(DEFAULT_SELF_TEST_ROOT / ("%s_%d" % (utc_stamp(), os.getpid())))
    scripts_dir = ensure_dir(base / "scripts")
    logger = Logger(base / "self_test.log")
    if getattr(ns, "runbook_version_resolved", None) is None:
        runbook_info = resolve_runbook_version(getattr(ns, "runbook_version", None))
        ns.runbook_version_resolved = runbook_info["version"]
        ns.runbook_version_source = runbook_info["source"]
        ns.runbook_version_info = runbook_info
    logger.log(
        "runbook_version resolved=%s source=%s"
        % (ns.runbook_version_resolved, ns.runbook_version_source)
    )
    logger.log("self_test start base=%s token=%s" % (base, token))
    scenarios = []
    all_evidence = []
    t_start = time.monotonic()
    hard_budget = 55.0
    aborted = False

    def elapsed():
        return round(time.monotonic() - t_start, 3)

    def budget_left():
        return hard_budget - (time.monotonic() - t_start)

    def record(sid, name, passed, detail):
        scenarios.append({"id": sid, "name": name, "passed": bool(passed), "detail": detail, "wall_s": elapsed()})
        logger.log("self_test %s passed=%s detail=%s" % (sid, passed, detail))
        return bool(passed)

    def run_adapter(name, args, timeout_s, evidence_dir=None):
        sdir = ensure_dir(base / name)
        out_path = sdir / "adapter_stdout.log"
        err_path = sdir / "adapter_stderr.log"
        evidence_dir = Path(evidence_dir) if evidence_dir is not None else (sdir / "evidence")
        full = [sys.executable, str(ADAPTER_PATH)] + list(args) + ["--evidence-dir", str(evidence_dir), "--no-window"]
        rc, timed_out, wall = spawn_bounded(
            full, str(REPO_ROOT), out_path, err_path,
            min(float(timeout_s), max(1.0, budget_left())), CREATE_NO_WINDOW,
        )
        all_evidence.append(evidence_dir)
        return {"rc": rc, "timed_out": timed_out, "wall": wall, "evidence": evidence_dir, "sdir": sdir}

    def quick_python(label):
        return [
            "--script", sys.executable,
            "--script-arg", "-c",
            "--script-arg", "print('%s')" % label,
            "--script-arg", "--f40-selftest-token=%s" % token,
        ]

    try:
        try:
            res = run_adapter(
                "S1_fast_pass",
                quick_python("ok") + ["--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"],
                25,
            )
            results = _load_case_results(res["evidence"])
            ok = res["rc"] == 0 and len(results) == 1 and results[0].get("status") == "PASS"
            if not record("S1", "fast_script_PASS", ok, {"rc": res["rc"], "timed_out": res["timed_out"], "statuses": [r.get("status") for r in results], "evidence": str(res["evidence"])}):
                aborted = True
        except BaseException as exc:
            record("S1", "fast_script_PASS", False, {"error": repr(exc)})
            aborted = True
        if not aborted:
            try:
                s2 = scripts_dir / "s2_sleep.py"
                s2.write_text("import time\ntime.sleep(10)\n", encoding="utf-8")
                res = run_adapter(
                    "S2_timeout",
                    ["--script", str(s2), "--script-arg", "--f40-selftest-token=%s" % token,
                     "--case-timeout-s", "1.5", "--whole-timeout-s", "20", "--stall-s", "5"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                ok = (
                    len(results) == 1
                    and results[0].get("status") == "TIMEOUT"
                    and results[0].get("wall_violation") is True
                    and bool((results[0].get("reason") or "").strip())
                )
                detail = {"rc": res["rc"], "status": results[0].get("status") if results else None,
                          "wall_actual": results[0].get("wall_actual") if results else None,
                          "reason": results[0].get("reason") if results else None}
                if not record("S2", "timeout", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S2", "timeout", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                s3 = scripts_dir / "s3_sleep.py"
                s3.write_text("import time\ntime.sleep(10)\n", encoding="utf-8")
                res = run_adapter(
                    "S3_stall",
                    ["--script", str(s3), "--script-arg", "--f40-selftest-token=%s" % token,
                     "--case-timeout-s", "8", "--whole-timeout-s", "20", "--stall-s", "1"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                ok = (
                    len(results) == 1
                    and results[0].get("status") == "STALL"
                    and results[0].get("wall_violation") is True
                    and results[0].get("wall_actual", 99) < 5.0
                )
                detail = {"rc": res["rc"], "status": results[0].get("status") if results else None,
                          "wall_actual": results[0].get("wall_actual") if results else None}
                if not record("S3", "stall", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S3", "stall", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                args = ["--parallel", "3", "--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"]
                for label in ("a", "b", "c"):
                    args += quick_python(label)
                res = run_adapter("S4_parallel", args, 30)
                results = _load_case_results(res["evidence"])
                case_dirs = [c for c in Path(res["evidence"]).iterdir() if c.is_dir() and (c / "result.json").exists()] if Path(res["evidence"]).exists() else []
                inner_summary_path = Path(res["evidence"]) / "summary.json"
                inner_args = {}
                if inner_summary_path.exists():
                    try:
                        inner_args = read_json(inner_summary_path).get("args_effective", {})
                    except Exception:
                        inner_args = {}
                ok = (
                    res["rc"] == 0
                    and len(results) == 3
                    and all(r.get("status") == "PASS" for r in results)
                    and len(case_dirs) >= 3
                    and len({str(c) for c in case_dirs}) == len(case_dirs)
                    and inner_args.get("requested_concurrency") == 3
                    and inner_args.get("effective_concurrency") == 3
                    and inner_args.get("degraded_by_resource") is False
                )
                detail = {
                    "rc": res["rc"],
                    "statuses": [r.get("status") for r in results],
                    "case_dirs": len(case_dirs),
                    "requested_concurrency": inner_args.get("requested_concurrency"),
                    "effective_concurrency": inner_args.get("effective_concurrency"),
                    "degraded_by_resource": inner_args.get("degraded_by_resource"),
                }
                if not record("S4", "parallel_3", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S4", "parallel_3", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                marker = scripts_dir / "s5_marker_exists.txt"
                if marker.exists():
                    marker.unlink()
                s5 = scripts_dir / "s5_marker.py"
                s5.write_text(
                    "from pathlib import Path\nPath(r'%s').write_text('spawned')\nprint('spawned')\n" % marker,
                    encoding="utf-8",
                )
                res = run_adapter(
                    "S5_approval_reject",
                    ["--script", str(s5), "--script-arg", "--f40-selftest-token=%s" % token,
                     "--case-timeout-s", "121", "--whole-timeout-s", "121"],
                    20,
                )
                results = _load_case_results(res["evidence"])
                case_dirs = [c for c in Path(res["evidence"]).iterdir() if c.is_dir() and (c / "result.json").exists()] if Path(res["evidence"]).exists() else []
                pid_value = None
                stdout_empty = True
                if case_dirs:
                    try:
                        cmd = read_json(case_dirs[0] / "cmd.json")
                        pid_value = cmd.get("pid")
                        stdout_empty = _file_size(case_dirs[0] / "stdout.log") == 0
                    except Exception:
                        pass
                reason = results[0].get("reason", "") if results else ""
                wall_actual_s5 = results[0].get("wall_actual") if results else None
                ok = (
                    res["rc"] == 2
                    and len(results) >= 1
                    and results[0].get("status") == "BLOCKED"
                    and "approval" in (reason or "").lower()
                    and not marker.exists()
                    and pid_value is None
                    and stdout_empty
                    and wall_actual_s5 == 0.0
                )
                detail = {"rc": res["rc"], "status": results[0].get("status") if results else None,
                          "reason": reason, "marker_absent": not marker.exists(), "pid": pid_value,
                          "stdout_empty": stdout_empty, "wall_actual": wall_actual_s5}
                if not record("S5", "approval_reject_no_spawn", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S5", "approval_reject_no_spawn", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                res = run_adapter(
                    "S6a_overrun_pass",
                    quick_python("ok") + ["--case-timeout-s", "121", "--whole-timeout-s", "121",
                                          "--approved-overrun", "--approval-ref", "SELFTEST"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                walls = _load_case_time_walls(res["evidence"])
                approval = walls[0].get("approval", {}) if walls else {}
                ok = (
                    res["rc"] == 0
                    and len(results) == 1
                    and results[0].get("status") == "PASS"
                    and approval.get("approved_overrun") is True
                    and approval.get("approval_ref") == "SELFTEST"
                )
                detail = {"rc": res["rc"], "status": results[0].get("status") if results else None, "approval": approval}
                if not record("S6a", "overrun_approved_pass", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S6a", "overrun_approved_pass", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                res = run_adapter(
                    "S6b_human_pass",
                    quick_python("ok") + ["--case-timeout-s", "301", "--whole-timeout-s", "301",
                                          "--human-approved", "--approval-ref", "SELFTEST"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                walls = _load_case_time_walls(res["evidence"])
                approval = walls[0].get("approval", {}) if walls else {}
                ok = (
                    res["rc"] == 0
                    and len(results) == 1
                    and results[0].get("status") == "PASS"
                    and approval.get("human_approved") is True
                    and approval.get("approval_ref") == "SELFTEST"
                )
                detail = {"rc": res["rc"], "status": results[0].get("status") if results else None, "approval": approval}
                if not record("S6b", "human_approved_pass", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S6b", "human_approved_pass", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                res = run_adapter(
                    "S6c_human_missing_reject",
                    quick_python("ok") + ["--case-timeout-s", "301", "--whole-timeout-s", "301",
                                          "--approved-overrun", "--approval-ref", "SELFTEST"],
                    20,
                )
                results = _load_case_results(res["evidence"])
                reason = results[0].get("reason", "") if results else ""
                ok = (
                    res["rc"] == 2
                    and len(results) >= 1
                    and results[0].get("status") == "BLOCKED"
                    and "human_approval_required" in (reason or "")
                )
                detail = {"rc": res["rc"], "status": results[0].get("status") if results else None, "reason": reason}
                if not record("S6c", "human_missing_reject", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S6c", "human_missing_reject", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                hits = []
                settle_deadline = time.monotonic() + 2.0
                while time.monotonic() < settle_deadline:
                    scanned = _scan_token_processes(token)
                    if scanned is None:
                        hits = None
                        break
                    hits = scanned
                    if not hits:
                        break
                    time.sleep(0.1)
                per_case_orphans = []
                for evidence_dir in all_evidence:
                    for result in _load_case_results(evidence_dir):
                        if result.get("orphans"):
                            per_case_orphans.append({result.get("case_id"): result.get("orphans")})
                ok = hits == [] and not per_case_orphans
                detail = {"token_hits": hits, "per_case_orphans": per_case_orphans, "psutil": _HAS_PSUTIL}
                if not record("S7", "no_orphans", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S7", "no_orphans", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                r_avail_low = evaluate_resources(100.0, 0.0, 0.0, 1024.0, 6144.0)
                r_allowed = evaluate_resources(8000.0, 100.0, 100.0, 1024.0, 6144.0)
                r_rss_high = evaluate_resources(8000.0, 2000.0, 0.0, 1024.0, 6144.0)
                cap_high = cap_concurrency(3, 8000.0)
                cap_low = cap_concurrency(3, 3072.0)
                cap_one = cap_concurrency(1, 100.0)
                cap_unknown = cap_concurrency(3, None)
                ok = (
                    r_avail_low == "resource_avail_low"
                    and r_allowed is None
                    and r_rss_high == "resource_rss_high"
                    and cap_high == 3
                    and cap_low == 1
                    and cap_one == 1
                    and cap_unknown == 3
                )
                detail = {
                    "avail_low": r_avail_low,
                    "allowed": r_allowed,
                    "rss_high": r_rss_high,
                    "cap_high_avail": cap_high,
                    "cap_low_avail": cap_low,
                    "cap_requested_1": cap_one,
                    "cap_unknown_avail": cap_unknown,
                    "est_case_mb": EST_CASE_MB,
                }
                if not record("S8", "resource_synthetic", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S8", "resource_synthetic", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                problems = []
                timeout_stall_checked = 0
                for evidence_dir in all_evidence:
                    for result in _load_case_results(evidence_dir):
                        for problem in _validate_result_schema(result):
                            problems.append({"case": result.get("case_id"), "problem": problem})
                        if result.get("status") in FALSE_TRIGGER_ONLY_PASS:
                            timeout_stall_checked += 1
                s5_dir = base / "S5_approval_reject" / "evidence"
                s5_results = _load_case_results(s5_dir)
                s5_ok = bool(s5_results) and s5_results[0].get("status") == "BLOCKED" and "approval" in (s5_results[0].get("reason") or "").lower()
                ok = not problems and timeout_stall_checked >= 2 and s5_ok
                detail = {"problems": problems[:20], "problem_count": len(problems),
                          "timeout_stall_checked": timeout_stall_checked, "s5_reject_ok": s5_ok}
                if not record("S9", "schema_assertions", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S9", "schema_assertions", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                res = run_adapter(
                    "S10a_fail",
                    ["--script", sys.executable,
                     "--script-arg", "-c",
                     "--script-arg", "import sys; sys.exit(7)",
                     "--script-arg", "--f40-selftest-token=%s" % token,
                     "--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"],
                    20,
                )
                results = _load_case_results(res["evidence"])
                schema_problems = _validate_result_schema(results[0]) if results else ["no_result"]
                ok = (
                    res["rc"] == 1
                    and len(results) == 1
                    and results[0].get("status") == "FAIL"
                    and results[0].get("exit_code") == 7
                    and results[0].get("wall_violation") is False
                    and bool((results[0].get("reason") or "").strip())
                    and not schema_problems
                )
                detail = {
                    "rc": res["rc"],
                    "status": results[0].get("status") if results else None,
                    "exit_code": results[0].get("exit_code") if results else None,
                    "wall_violation": results[0].get("wall_violation") if results else None,
                    "reason": results[0].get("reason") if results else None,
                    "schema_problems": schema_problems,
                }
                if not record("S10a", "fail_end_to_end", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S10a", "fail_end_to_end", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                def _synthetic_undecidable(reason, wall_trigger):
                    return {
                        "case_id": "synthetic_undecidable",
                        "script": "synthetic",
                        "argv": [],
                        "cwd": None,
                        "status": "UNDECIDABLE",
                        "reason": reason,
                        "exit_code": None,
                        "wall_actual": 0.0,
                        "wall_limit": 120.0,
                        "wall_violation": False,
                        "wall_trigger": wall_trigger,
                        "started_at": utc_now_iso(),
                        "finished_at": utc_now_iso(),
                        "evidence": {
                            "dir": "synthetic",
                            "result_json": "synthetic",
                            "time_wall": "synthetic",
                            "preflight": "synthetic",
                            "cmd": "synthetic",
                            "stdout": "synthetic",
                            "stderr": "synthetic",
                            "progress": "synthetic",
                            "resources": "synthetic",
                            "orphans": "synthetic",
                        },
                        "resource": {
                            "avail_mb_before": 0.0,
                            "avail_mb_min": 0.0,
                            "adapter_rss_mb_max": 0.0,
                            "child_rss_mb_max": 0.0,
                            "rss_limit_mb": 1024.0,
                            "avail_floor_mb": 6144.0,
                            "blocked_reason": None,
                        },
                        "orphans": [],
                    }

                internal_by_trigger = _synthetic_undecidable("internal_error: synthetic", "internal")
                internal_by_reason = _synthetic_undecidable("watchdog_error: synthetic", "unknown")
                non_internal = _synthetic_undecidable("observation_missing", "observation")
                exit_internal_trigger = classify_exit([internal_by_trigger], True)
                exit_internal_reason = classify_exit([internal_by_reason], True)
                exit_non_internal = classify_exit([non_internal], True)
                schema_problems = _validate_result_schema(non_internal)
                ok = (
                    exit_internal_trigger == 3
                    and exit_internal_reason == 3
                    and exit_non_internal == 4  # 四值映射：非内部 UNDECIDABLE 独立 exit 4
                    and schema_problems == []
                )
                detail = {
                    "exit_internal_trigger": exit_internal_trigger,
                    "exit_internal_reason": exit_internal_reason,
                    "exit_non_internal": exit_non_internal,
                    "schema_problems": schema_problems,
                }
                if not record("S10b", "undecidable_classification", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S10b", "undecidable_classification", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                res = run_adapter(
                    "S11_blocked_resource",
                    quick_python("ok") + ["--avail-floor-mb", "100000000",
                                          "--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"],
                    20,
                )
                results = _load_case_results(res["evidence"])
                case_dirs = [c for c in Path(res["evidence"]).iterdir() if c.is_dir() and (c / "result.json").exists()] if Path(res["evidence"]).exists() else []
                pid_value = None
                stdout_empty = True
                preflight_reason = None
                if case_dirs:
                    try:
                        cmd = read_json(case_dirs[0] / "cmd.json")
                        pid_value = cmd.get("pid")
                        stdout_empty = _file_size(case_dirs[0] / "stdout.log") == 0
                        preflight = read_json(case_dirs[0] / "preflight.json")
                        preflight_reason = preflight.get("reason")
                    except Exception:
                        pass
                resource = results[0].get("resource", {}) if results else {}
                blocked_reason = resource.get("blocked_reason")
                ok = (
                    res["rc"] == 2
                    and len(results) == 1
                    and results[0].get("status") == "BLOCKED"
                    and results[0].get("wall_violation") is False
                    and "resource" in str(blocked_reason or "")
                    and "resource" in str(preflight_reason or "")
                    and pid_value is None
                    and stdout_empty
                )
                detail = {
                    "rc": res["rc"],
                    "status": results[0].get("status") if results else None,
                    "wall_violation": results[0].get("wall_violation") if results else None,
                    "blocked_reason": blocked_reason,
                    "preflight_reason": preflight_reason,
                    "pid": pid_value,
                    "stdout_empty": stdout_empty,
                }
                if not record("S11", "blocked_resource_end_to_end", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S11", "blocked_resource_end_to_end", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                s12 = scripts_dir / "s12_silent_sleep.py"
                s12.write_text("import time\ntime.sleep(5)\n", encoding="utf-8")
                res = run_adapter(
                    "S12_runtime_rss_block",
                    ["--script", str(s12),
                     "--script-arg", "--f40-selftest-token=%s" % token,
                     "--rss-limit-mb", "1",
                     "--case-timeout-s", "5", "--whole-timeout-s", "15", "--stall-s", "5"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                case_dirs = [c for c in Path(res["evidence"]).iterdir() if c.is_dir() and (c / "result.json").exists()] if Path(res["evidence"]).exists() else []
                pid_value = None
                kill_method = None
                if case_dirs:
                    try:
                        cmd = read_json(case_dirs[0] / "cmd.json")
                        pid_value = cmd.get("pid")
                    except Exception:
                        pass
                    try:
                        orphans_info = read_json(case_dirs[0] / "orphans.json")
                        kill_method = orphans_info.get("kill_method")
                    except Exception:
                        pass
                result = results[0] if results else {}
                resource = result.get("resource", {}) or {}
                blocked_reason = resource.get("blocked_reason")
                orphans = result.get("orphans") or []
                ok = (
                    res["rc"] == 1
                    and len(results) == 1
                    and result.get("status") == "BLOCKED"
                    and "resource_rss_high" in str(result.get("reason") or "")
                    and "resource_rss_high" in str(blocked_reason or "")
                    and result.get("wall_trigger") == "resource"
                    and result.get("wall_violation") is True
                    and pid_value is not None
                    and kill_method in ("taskkill", "psutil", "psutil_fallback")
                    and orphans == []
                )
                detail = {
                    "rc": res["rc"],
                    "status": result.get("status"),
                    "reason": result.get("reason"),
                    "blocked_reason": blocked_reason,
                    "wall_trigger": result.get("wall_trigger"),
                    "wall_violation": result.get("wall_violation"),
                    "pid": pid_value,
                    "kill_method": kill_method,
                    "orphans": orphans,
                }
                if not record("S12", "runtime_rss_blocked_end_to_end", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S12", "runtime_rss_blocked_end_to_end", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                s13_dir = ensure_dir(base / "S13_mem_cleaner")
                fake_exe = s13_dir / "WinMemoryCleaner.exe"
                fake_exe.write_bytes(b"stub")

                def _mk_opts(**kw):
                    o = argparse.Namespace(
                        mem_cleaner=str(fake_exe),
                        mem_clean_threshold_mb=6144.0,
                        mem_clean_target_mb=6144.0,
                    )
                    for key, val in kw.items():
                        setattr(o, key, val)
                    return o

                def _seq(values):
                    seq = list(values)

                    def reader():
                        return seq.pop(0) if len(seq) > 1 else seq[0]
                    return reader

                def _fake_runner(calls, error=None):
                    def runner(exe, command, timeout_s=MEM_CLEAN_TIMEOUT_S):
                        calls.append(command)
                        return {"command": command, "argv": [str(exe), command], "exit_code": 0,
                                "error": error, "timed_out": False, "elapsed_s": 0.01}
                    return runner

                calls_a = []
                rep_a = maybe_clean_memory(
                    _mk_opts(), s13_dir / "a", avail_reader=_seq([3000.0]), load_reader=_seq([50.0]),
                    admin_checker=lambda: False, command_runner=_fake_runner(calls_a),
                )
                calls_b = []
                rep_b = maybe_clean_memory(
                    _mk_opts(), s13_dir / "b", avail_reader=_seq([3000.0, 3000.0, 7000.0]),
                    load_reader=_seq([60.0]), admin_checker=lambda: True,
                    command_runner=_fake_runner(calls_b),
                )
                calls_c = []
                rep_c = maybe_clean_memory(
                    _mk_opts(), s13_dir / "c", avail_reader=_seq([3000.0, 3000.0, 4000.0, 4000.0, 7100.0]),
                    load_reader=_seq([60.0]), admin_checker=lambda: True,
                    command_runner=_fake_runner(calls_c),
                )
                rep_d = maybe_clean_memory(
                    _mk_opts(), s13_dir / "d", avail_reader=_seq([3000.0]), load_reader=_seq([60.0]),
                    admin_checker=lambda: True, command_runner=_fake_runner([], error="boom"),
                )
                calls_e = []
                rep_e = maybe_clean_memory(
                    _mk_opts(), s13_dir / "e", avail_reader=_seq([9000.0]), load_reader=_seq([50.0]),
                    admin_checker=lambda: True, command_runner=_fake_runner(calls_e),
                )
                rep_f = maybe_clean_memory(
                    _mk_opts(), s13_dir / "f", avail_reader=lambda: None, load_reader=lambda: None,
                    admin_checker=lambda: True, command_runner=_fake_runner([]),
                )
                calls_g = []
                rep_g = maybe_clean_memory(
                    _mk_opts(), s13_dir / "g", avail_reader=_seq([3000.0]), load_reader=_seq([60.0]),
                    admin_checker=lambda: True, command_runner=_fake_runner(calls_g),
                    deadline_mono=time.monotonic() - 1.0,
                )
                calls_h = []
                rep_h = maybe_clean_memory(
                    _mk_opts(), s13_dir / "h", avail_reader=_seq([9000.0]), load_reader=_seq([85.0]),
                    admin_checker=lambda: True, command_runner=_fake_runner(calls_h),
                )
                unit_ok = (
                    rep_a.get("skipped") == "not_admin"
                    and rep_a.get("attempted") is False
                    and calls_a == []
                    and (s13_dir / "a" / "mem_cleaner.json").exists()
                    and rep_b.get("attempted") is True
                    and calls_b == ["/StandbyListLowPriority"]
                    and rep_b.get("reached_target") is True
                    and rep_b.get("relieved") is True
                    and rep_b.get("avail_mb_after") == 7000.0
                    and calls_c == ["/StandbyListLowPriority", "/StandbyList"]
                    and rep_c.get("reached_target") is True
                    and len(rep_d.get("steps") or []) == 1
                    and rep_d["steps"][0].get("error") == "boom"
                    and rep_d.get("attempted") is True
                    and rep_e.get("triggered") is False
                    and rep_e.get("attempted") is False
                    and calls_e == []
                    and rep_f.get("note") == "readings_unavailable"
                    and rep_f.get("triggered") is False
                    and calls_g == []
                    and rep_g.get("attempted") is True
                    and rep_g.get("skipped") == "whole_deadline_before_command"
                    and calls_h == ["/StandbyListLowPriority"]
                    and rep_h.get("reached_target") is True
                    and rep_h.get("relieved") is False
                )
                e2e = run_adapter(
                    "S13_e2e_skip",
                    quick_python("ok") + [
                        "--mem-cleaner", str(s13_dir / "missing.exe"),
                        "--mem-clean-threshold-mb", "100000000",
                        "--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5",
                    ],
                    20,
                )
                e2e_results = _load_case_results(e2e["evidence"])
                e2e_report = {}
                e2e_path = Path(e2e["evidence"]) / "mem_cleaner.json"
                if e2e_path.exists():
                    try:
                        e2e_report = read_json(e2e_path)
                    except Exception:
                        e2e_report = {}
                e2e_ok = (
                    e2e["rc"] == 0
                    and len(e2e_results) == 1
                    and e2e_results[0].get("status") == "PASS"
                    and e2e_report.get("skipped") == "exe_missing"
                    and e2e_report.get("triggered") is True
                    and e2e_report.get("attempted") is False
                )
                detail = {
                    "unit_ok": unit_ok,
                    "unit": {
                        "a": {"skipped": rep_a.get("skipped"), "calls": calls_a},
                        "b": {"calls": calls_b, "reached_target": rep_b.get("reached_target"),
                              "avail_after": rep_b.get("avail_mb_after")},
                        "c": {"calls": calls_c, "reached_target": rep_c.get("reached_target")},
                        "d": {"steps": rep_d.get("steps")},
                        "e": {"triggered": rep_e.get("triggered"), "calls": calls_e},
                        "f": {"note": rep_f.get("note"), "triggered": rep_f.get("triggered")},
                        "g": {"skipped": rep_g.get("skipped"), "calls": calls_g},
                        "h": {"calls": calls_h, "reached_target": rep_h.get("reached_target"),
                              "relieved": rep_h.get("relieved")},
                    },
                    "e2e_ok": e2e_ok,
                    "e2e_rc": e2e["rc"],
                    "e2e_status": e2e_results[0].get("status") if e2e_results else None,
                    "e2e_skipped": e2e_report.get("skipped"),
                }
                if not record("S13", "mem_cleaner_optional_and_non_blocking", unit_ok and e2e_ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S13", "mem_cleaner_optional_and_non_blocking", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                recipes_index, recipes_problems = load_recipes_index()
                recipe_ids = sorted(recipes_index.keys())
                base_recipe = recipe_ids[0] if recipe_ids else "gov_skill_visibility"
                base_version = (recipes_index.get(base_recipe) or {}).get("version") or "1.0.0"

                def _phase_block():
                    return {"steps": ["step"], "evidence": ["result.json"], "pass_criteria": ["ok == true"]}

                def _valid_manifest():
                    return {
                        "manifest": {
                            "recipe_id": base_recipe,
                            "version": base_version,
                            "applies_to": "self-test structural MDLT gate",
                            "phases": {name: _phase_block() for name in MDLT_PHASES},
                            "evidence": {"result.json": {"phase": "P2", "purpose": "self-test"}},
                        }
                    }

                def _write_manifest(name, obj):
                    path = scripts_dir / name
                    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
                    return path

                def _assert_gate_blocked(res, expected_reason):
                    results = _load_case_results(res["evidence"])
                    result = results[0] if results else {}
                    case_dirs = [
                        c for c in Path(res["evidence"]).iterdir()
                        if c.is_dir() and (c / "result.json").exists()
                    ] if Path(res["evidence"]).exists() else []
                    pid_value = None
                    stdout_empty = True
                    preflight_reason = None
                    manifest_validation = {}
                    if case_dirs:
                        try:
                            pid_value = read_json(case_dirs[0] / "cmd.json").get("pid")
                            stdout_empty = _file_size(case_dirs[0] / "stdout.log") == 0
                            preflight_reason = read_json(case_dirs[0] / "preflight.json").get("reason")
                        except Exception:
                            pass
                        try:
                            manifest_validation = read_json(case_dirs[0] / "manifest_validation.json")
                        except Exception:
                            manifest_validation = {}
                    ok = (
                        res["rc"] == 2
                        and len(results) == 1
                        and result.get("status") == "BLOCKED"
                        and result.get("wall_trigger") == "preflight"
                        and result.get("wall_violation") is False
                        and str(result.get("reason") or "").startswith(expected_reason)
                        and str(preflight_reason or "").startswith(expected_reason)
                        and pid_value is None
                        and stdout_empty
                        and manifest_validation.get("ok") is False
                        and bool(manifest_validation.get("problems"))
                    )
                    detail = {
                        "rc": res["rc"],
                        "status": result.get("status"),
                        "reason": result.get("reason"),
                        "preflight_reason": preflight_reason,
                        "pid": pid_value,
                        "stdout_empty": stdout_empty,
                        "manifest_ok": manifest_validation.get("ok"),
                        "problems": (manifest_validation.get("problems") or [])[:6],
                    }
                    return ok, detail

                gate_tail = ["--mdlt-gate", "hard", "--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"]
                valid_path = _write_manifest("s14_valid_manifest.json", _valid_manifest())

                # S14: no --manifest at all -> manifest_missing
                res = run_adapter("S14_manifest_missing", quick_python("ok") + gate_tail, 20)
                ok, detail = _assert_gate_blocked(res, "manifest_missing")
                if not record("S14", "manifest_missing_blocked", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S14", "manifest_missing_blocked", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                unknown = _valid_manifest()
                unknown["manifest"]["recipe_id"] = "zz_not_registered_recipe_zz"
                unknown_path = _write_manifest("s15_unknown_manifest.json", unknown)
                res = run_adapter(
                    "S15_unknown_recipe",
                    quick_python("ok") + ["--manifest", str(unknown_path)] + gate_tail,
                    20,
                )
                ok, detail = _assert_gate_blocked(res, "recipe_unknown")
                if not record("S15", "unknown_recipe_blocked", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S15", "unknown_recipe_blocked", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                missing_phase = _valid_manifest()
                del missing_phase["manifest"]["phases"]["P2"]
                missing_path = _write_manifest("s16_missing_phase_manifest.json", missing_phase)
                res = run_adapter(
                    "S16_manifest_invalid_phase",
                    quick_python("ok") + ["--manifest", str(missing_path)] + gate_tail,
                    20,
                )
                ok, detail = _assert_gate_blocked(res, "manifest_invalid")
                control_runbook = validate_mdlt_manifest(default_recipes_path().parent / "runbook.md")
                control_json = validate_mdlt_manifest(valid_path)
                detail["positive_control_runbook_ok"] = control_runbook.get("ok")
                detail["positive_control_json_ok"] = control_json.get("ok")
                detail["positive_control_runbook_reason"] = control_runbook.get("reason")
                ok = ok and control_runbook.get("ok") is True and control_json.get("ok") is True
                if not record("S16", "manifest_invalid_phase_blocked", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S16", "manifest_invalid_phase_blocked", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                undefined = _valid_manifest()
                undefined["manifest"]["phases"]["P0"]["evidence"] = ["result.json", "ghost.json"]
                undefined_path = _write_manifest("s17_undefined_evidence_manifest.json", undefined)
                res = run_adapter(
                    "S17_undefined_evidence",
                    quick_python("ok") + ["--manifest", str(undefined_path)] + gate_tail,
                    20,
                )
                ok, detail = _assert_gate_blocked(res, "manifest_invalid")
                detail["undefined_problem"] = [
                    p for p in detail.get("problems", []) if "evidence_undefined" in str(p)
                ]
                ok = ok and bool(detail["undefined_problem"])
                if not record("S17", "undefined_evidence_blocked", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S17", "undefined_evidence_blocked", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                res = run_adapter(
                    "S18_metering_fields",
                    quick_python("ok") + ["--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                result = results[0] if results else {}
                phases = result.get("phases") or []
                phases_jsonl = Path(result.get("phases_jsonl") or (res["evidence"] / "phases.jsonl"))
                jsonl_rows = []
                if phases_jsonl.exists():
                    for line in phases_jsonl.read_text(encoding="utf-8").splitlines():
                        line = line.strip()
                        if line:
                            jsonl_rows.append(json.loads(line))
                legacy = {
                    "case_id": "legacy",
                    "script": "legacy.py",
                    "argv": [],
                    "cwd": None,
                    "status": "PASS",
                    "reason": "completed_exit_0",
                    "exit_code": 0,
                    "wall_actual": 0.0,
                    "wall_limit": 120.0,
                    "wall_violation": False,
                    "started_at": utc_now_iso(),
                    "finished_at": utc_now_iso(),
                    "evidence": {
                        "dir": "legacy", "result_json": "legacy", "time_wall": "legacy",
                        "preflight": "legacy", "cmd": "legacy", "stdout": "legacy",
                        "stderr": "legacy", "progress": "legacy", "resources": "legacy",
                        "orphans": "legacy",
                    },
                    "resource": {
                        "avail_mb_before": 0.0, "avail_mb_min": 0.0, "adapter_rss_mb_max": 0.0,
                        "child_rss_mb_max": 0.0, "rss_limit_mb": 1024.0, "avail_floor_mb": 6144.0,
                        "blocked_reason": None,
                    },
                    "orphans": [],
                }
                legacy_read, legacy_info = read_case_verdict(base / "S18_missing_case_result.json")
                ok = (
                    res["rc"] == 0
                    and len(results) == 1
                    and result.get("status") == "PASS"
                    and _validate_metering_fields(result) == []
                    and result.get("runbook_version") == ns.runbook_version_resolved
                    and result.get("runbook_version_source") == ns.runbook_version_source
                    and bool(result.get("run_id"))
                    and len(phases) == 4
                    and [p.get("stage") for p in phases] == list(PHASE_STAGES)
                    and len(jsonl_rows) == 4
                    and all(set(("stage", "ts", "status", "detail")).issubset(set(row)) for row in jsonl_rows)
                    and _validate_result_schema(legacy) == []
                    and _validate_metering_fields(legacy) != []
                    and legacy_read is None
                    and legacy_info.get("exists") is False
                )
                detail = {
                    "rc": res["rc"],
                    "status": result.get("status"),
                    "metering_problems": _validate_metering_fields(result),
                    "phase_stages": [p.get("stage") for p in phases],
                    "phases_jsonl_rows": len(jsonl_rows),
                    "runbook_version": result.get("runbook_version"),
                    "legacy_schema_problems": _validate_result_schema(legacy),
                    "legacy_metering_problems": _validate_metering_fields(legacy),
                }
                if not record("S18", "metering_fields_and_phases", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S18", "metering_fields_and_phases", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                def _verdict_script(path, verdict, exit_code):
                    path.write_text(
                        "import json, os, sys\n"
                        "p = os.environ.get('TEST_WALL_CASE_RESULT_FILE')\n"
                        "if p:\n"
                        "    open(p, 'w', encoding='utf-8').write(json.dumps({'status': %r}))\n"
                        "sys.exit(%d)\n" % (verdict, exit_code),
                        encoding="utf-8",
                    )
                    return path

                s19 = _verdict_script(scripts_dir / "s19_rc0_blocked.py", "BLOCKED", 0)
                res = run_adapter(
                    "S19_verdict_conflict",
                    ["--script", str(s19), "--script-arg", "--f40-selftest-token=%s" % token,
                     "--case-timeout-s", "5", "--whole-timeout-s", "20", "--stall-s", "10"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                result = results[0] if results else {}
                ok = (
                    res["rc"] == 4
                    and len(results) == 1
                    and result.get("status") == "UNDECIDABLE"
                    and result.get("adapter_status") == "PASS"
                    and result.get("case_verdict") == "BLOCKED"
                    and result.get("verdict_conflict") is True
                    and "verdict_conflict" in str(result.get("reason") or "")
                )
                detail = {
                    "rc": res["rc"],
                    "status": result.get("status"),
                    "adapter_status": result.get("adapter_status"),
                    "case_verdict": result.get("case_verdict"),
                    "verdict_conflict": result.get("verdict_conflict"),
                    "reason": result.get("reason"),
                }
                if not record("S19", "rc0_vs_blocked_undefined", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S19", "rc0_vs_blocked_undefined", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                s20 = _verdict_script(scripts_dir / "s20_rc1_blocked.py", "BLOCKED", 1)
                res = run_adapter(
                    "S20_blocked_not_product_fail",
                    ["--script", str(s20), "--script-arg", "--f40-selftest-token=%s" % token,
                     "--case-timeout-s", "5", "--whole-timeout-s", "20", "--stall-s", "10"],
                    25,
                )
                results = _load_case_results(res["evidence"])
                result = results[0] if results else {}
                ok = (
                    res["rc"] == 1
                    and len(results) == 1
                    and result.get("status") == "BLOCKED"
                    and result.get("adapter_status") == "FAIL"
                    and result.get("case_verdict") == "BLOCKED"
                    and result.get("verdict_conflict") is False
                    and "case_verdict:BLOCKED" in str(result.get("reason") or "")
                )
                detail = {
                    "rc": res["rc"],
                    "status": result.get("status"),
                    "adapter_status": result.get("adapter_status"),
                    "case_verdict": result.get("case_verdict"),
                    "verdict_conflict": result.get("verdict_conflict"),
                    "reason": result.get("reason"),
                }
                if not record("S20", "nonzero_rc_blocked_stays_blocked", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S20", "nonzero_rc_blocked_stays_blocked", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                overlay_time_wall = evidence_write_overlay("PASS", ["time_wall.json"])
                overlay_result = evidence_write_overlay("FAIL", ["result.json"], "nonzero_exit:3")
                overlay_none = evidence_write_overlay("BLOCKED", [])
                overlay_blocked_fail = evidence_write_overlay("UNDECIDABLE", ["preflight.json"])
                ok = (
                    overlay_time_wall == ("UNDECIDABLE", "evidence_write_failed:time_wall.json")
                    and overlay_result[0] == "UNDECIDABLE"
                    and "evidence_write_failed:result.json" in overlay_result[1]
                    and "prior_reason=nonzero_exit:3" in overlay_result[1]
                    and overlay_none == ("BLOCKED", "")
                    and overlay_blocked_fail[0] == "UNDECIDABLE"
                )
                detail = {
                    "overlay_time_wall": list(overlay_time_wall),
                    "overlay_result": list(overlay_result),
                    "overlay_none": list(overlay_none),
                    "overlay_undecidable": list(overlay_blocked_fail),
                }
                if not record("S21", "core_evidence_write_failure", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S21", "core_evidence_write_failure", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                s22_evidence = ensure_dir(base / "S22_evidence_not_unique" / "evidence")
                sentinel = s22_evidence / "sentinel.txt"
                sentinel.write_text("keep-me", encoding="utf-8")
                names_before = sorted(entry.name for entry in s22_evidence.iterdir())
                text_before = sentinel.read_text(encoding="utf-8")
                res = run_adapter(
                    "S22_evidence_not_unique_run",
                    quick_python("ok") + ["--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"],
                    20,
                    evidence_dir=s22_evidence,
                )
                names_after = sorted(entry.name for entry in s22_evidence.iterdir())
                text_after = sentinel.read_text(encoding="utf-8")
                adapter_out = ""
                for log_name in ("adapter_stdout.log", "adapter_stderr.log"):
                    try:
                        adapter_out += (res["sdir"] / log_name).read_text(encoding="utf-8", errors="replace")
                    except Exception:
                        pass
                ok = (
                    res["rc"] == 2
                    and names_before == names_after == ["sentinel.txt"]
                    and text_before == text_after
                    and "evidence_dir_not_unique" in adapter_out
                    and "ADAPTER_PREFLIGHT_BLOCKED=" in adapter_out
                    and not (s22_evidence / "summary.json").exists()
                    and not (s22_evidence / "adapter.log").exists()
                )
                detail = {
                    "rc": res["rc"],
                    "names_before": names_before,
                    "names_after": names_after,
                    "sentinel_unchanged": text_before == text_after,
                    "blocked_marker": "ADAPTER_PREFLIGHT_BLOCKED=" in adapter_out,
                    "summary_absent": not (s22_evidence / "summary.json").exists(),
                    "adapter_log_absent": not (s22_evidence / "adapter.log").exists(),
                }
                if not record("S22", "evidence_dir_not_unique_blocked", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S22", "evidence_dir_not_unique_blocked", False, {"error": repr(exc)})
                aborted = True
        if not aborted:
            try:
                s23_evidence = ensure_dir(base / "S23_empty_first" / "evidence")
                res = run_adapter(
                    "S23_empty_first_run",
                    quick_python("ok") + ["--case-timeout-s", "2", "--whole-timeout-s", "20", "--stall-s", "5"],
                    20,
                    evidence_dir=s23_evidence,
                )
                results = _load_case_results(s23_evidence)
                result = results[0] if results else {}
                policy = result.get("evidence_dir_policy") or {}
                summary_path = s23_evidence / "summary.json"
                inner_summary = {}
                if summary_path.exists():
                    try:
                        inner_summary = read_json(summary_path)
                    except Exception:
                        inner_summary = {}
                summary_policy = inner_summary.get("evidence_dir_policy") or {}
                ok = (
                    res["rc"] == 0
                    and len(results) == 1
                    and result.get("status") == "PASS"
                    and summary_path.exists()
                    and policy.get("first_use") is True
                    and policy.get("allowed") is True
                    and policy.get("allow_existing_evidence_dir") is False
                    and summary_policy.get("first_use") is True
                )
                detail = {
                    "rc": res["rc"],
                    "status": result.get("status"),
                    "policy": policy,
                    "summary_policy": summary_policy,
                    "summary_present": summary_path.exists(),
                }
                if not record("S23", "empty_evidence_dir_first_use_allowed", ok, detail):
                    aborted = True
            except BaseException as exc:
                record("S23", "empty_evidence_dir_first_use_allowed", False, {"error": repr(exc)})
                aborted = True
    finally:
        total = elapsed()
        expected = ["S1", "S2", "S3", "S4", "S5", "S6a", "S6b", "S6c", "S7", "S8", "S9", "S10a", "S10b", "S11", "S12", "S13",
                    "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23"]
        by_id = {s["id"]: s for s in scenarios}
        all_expected = all(sid in by_id and by_id[sid]["passed"] for sid in expected)
        all_passed = all_expected and not aborted
        summary = {
            "run_id": base.name,
            "generated_at": utc_now_iso(),
            "adapter_path": str(ADAPTER_PATH),
            "self_test_mode": True,
            "token": token,
            "expected_ids": expected,
            "expected_total": len(expected),
            "scenarios": scenarios,
            "counts": {
                "passed": sum(1 for s in scenarios if s["passed"]),
                "failed": sum(1 for s in scenarios if not s["passed"]),
                "total": len(scenarios),
            },
            "all_passed": all_passed,
            "aborted": aborted,
            "exit_code": 0 if all_passed else 1,
            "wall_actual_total": total,
            "wall_budget_s": 60.0,
        }
        write_json(base / "summary.json", summary)
        write_json(
            base / "time_wall.json",
            {
                "total_wall_s": total,
                "budget_s": 60.0,
                "hard_budget_s": hard_budget,
                "under_budget": total < 60.0,
                "aborted": aborted,
                "per_scenario": [{"id": s["id"], "name": s["name"], "wall_s": s["wall_s"], "passed": s["passed"]} for s in scenarios],
            },
        )
        logger.log("self_test done all_passed=%s total=%ss base=%s" % (all_passed, total, base))
        runbook_info = getattr(ns, "runbook_version_info", None) or read_runbook_version()
        print(
            "RUNBOOK_VERSION_RESOLVED=%s SOURCE=%s PATH=%s HEAD=%r PROBLEM=%s"
            % (
                runbook_info.get("version"),
                runbook_info.get("source"),
                runbook_info.get("path"),
                runbook_info.get("head"),
                runbook_info.get("problem"),
            )
        )
        print("SELF_TEST_EVIDENCE=%s" % base)
        print("SELF_TEST_ALL_PASSED=%s" % all_passed)
        print("SELF_TEST_TOTAL_WALL_S=%s" % total)
    return 0 if all_passed and total < 60.0 else 1


if __name__ == "__main__":
    sys.exit(main())
