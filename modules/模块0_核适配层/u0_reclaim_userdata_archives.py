# -*- coding: utf-8 -*-
"""userData 整箱副本按策略回收（2026-11-23，P4「摘户口本、扔箱子」）。

定位：`test_reports/` 下存在大量「整份 Electron userData 复制」（`userData-70.archived-*`
/ `userData.r9_polluted_*` / `userData_xxxx_backup_*` / `userData.fresh*` / `userData.w6g1d*`），
每份 99% 体积是 `ide_panel/baselines`（相册）+ `logs`（噪声）+ 缓存，真正真相源只有
`Data/agents.db`（会话登记簿）、`Local Storage`、`IndexedDB`、`Session Storage`、
`blackbox_ring`（合计约 5–10MB）。

本工具是**回收侧治理**（创建者不在本仓，不能依赖改创建方）：
1. 识别整箱副本目录（名字白名单正则；跳过 live 目录与 reparse point，绝不穿越 junction）；
2. 先按白名单提取真相源（保持相对路径）到 `userdata_registries/<箱名>/`；
3. 每个 `agents.db` 复制后以只读方式对**副本**执行 `PRAGMA quick_check`，非 ok 不删箱；
4. 提取成功后才删箱体（递归删除 + 只读清除 + reparse 不穿越，语义等价 `shutil.rmtree`）；
5. 输出 MANIFEST TSV（箱名 / 原体积 / 提取字节 / 校验 / 删除状态），追加式、run-scoped。

默认 dry-run；`--apply` 才真删；`--keep N` 按 offset 保留最近 N 份整箱不处理。
`--deadline`（默认 85s）为单命令软时限：到点未完成的箱标 `PARTIAL_DEADLINE` 或
`DEFERRED_DEADLINE`，重跑幂等续做（已提取并校验的库不重复拷贝）。

`--baselines`（2026-11-23）：回收 `ide_panel/baselines` 内的旧快照**目录**（`<sid>.snap` /
`<sid>.round.snap`），保留全部 `<sid>.json` 清单。按活跃度分档配额：活动实例（electron.exe
`--user-data-dir` 实时匹配）`--active-cap-mb`（默认 1024），非活动/历史臂
`--inactive-cap-mb`（默认 128）；每目录至少保留最新 3 个会话（`--keep` 低于 3 时按 3）；
全局合计按 `--global-cap-gb`（默认 5.0，10^9 口径）继续最旧优先回收；`--protect-active`
= 活动实例目录整体跳过（start_dev spawn 前置自清理用）。逐目录写
`test_reports/_cleanup_20261123/MANIFEST_BASELINES_L2.tsv`。

安全边界：只删「发现阶段命中白名单」的目录；`public/`、`.eureka/`、`modules/`、`.git`、
`.opencode/`、`.trae/` 一律不进入（发现阶段剪枝 + 删除前断言双保险）；不触碰提取目录自身。

变更档：`.trae/documents/20261123_模块0_回收userData整箱副本.md`。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

FILE_ATTRIBUTE_REPARSE_POINT = 0x400
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BOX_PATTERN = re.compile(
    r"userData.*(?:\.(?:archived-|r9_|r10_|fresh|w6g1d)|_backup_)", re.IGNORECASE
)
LIVE_PATTERN = re.compile(r"^userData(?:-\d+)?$", re.IGNORECASE)
OFFSET_IN_NAME = re.compile(r"userData-(\d+)", re.IGNORECASE)
OFFSET_IN_PARENT = re.compile(r"(?:^|[\\/])dev-(\d+)(?:[\\/]|$)", re.IGNORECASE)
TS_IN_NAME = re.compile(r"(20\d{2}[01]\d[0-3]\d(?:[T_-]?\d{4,6})?)")

PRUNE_NAMES = {
    ".git", ".opencode", ".trae", ".eureka", "public", "modules",
    "node_modules", "opencode", "cherry-studio-v1.9", "vscode",
    "理论基础", "工程预思考",
}

TRUTH_SOURCES = (
    ("Data/agents.db", "file"),
    ("Local Storage", "dir"),
    ("IndexedDB", "dir"),
    ("Session Storage", "dir"),
    ("blackbox_ring", "dir"),
)
MARKER_NAME = "_EXTRACT_MARKER.json"

MANIFEST_COLUMNS = [
    "box_name", "offset", "source_path", "original_bytes", "extracted_bytes",
    "extracted_files", "agents_db_n", "quick_check", "delete_status", "note",
]

DEFAULT_OUT_REL = os.path.join("runtime", "_cleanup_20261123", "userdata_registries")
DEFAULT_MANIFEST_DIR_REL = os.path.join("runtime", "_cleanup_20261123")

# ---------------------------------------------------------------- baselines quota
# 与 cherry `sessionBaseline.ts` 同口径（1GiB/userData），但本工具面向**不再活跃**的
# 历史 userData / 历史臂：非活动目录按 128MiB（全局总预算 ≤5GB，个位数 G）。
BASELINE_ACTIVE_CAP_DEFAULT = 1 * 1024 ** 3
BASELINE_IDLE_CAP_DEFAULT = 128 * 1024 ** 2
BASELINE_GLOBAL_CAP_GB_DEFAULT = 5.0
BASELINE_KEEP_MIN_SESSIONS = 3
BASELINE_MANIFEST_NAME = "MANIFEST_BASELINES_L2.tsv"
BASELINE_SNAP_SUFFIX = ".snap"
BASELINE_ROUND_SUFFIX = ".round.snap"

BASELINE_MANIFEST_COLUMNS = [
    "baseline_dir", "offset", "active", "cap_bytes", "dir_bytes_before",
    "dir_bytes_after", "sessions_before", "sessions_after", "sessions_deleted",
    "bytes_freed", "status", "note",
]


# --------------------------------------------------------------------------- utils

def _now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_reparse(path: str) -> bool:
    try:
        st = os.stat(path, follow_symlinks=False)
    except OSError:
        return False
    return bool(getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT)


def _norm(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


def _is_under(child: str, parent: str) -> bool:
    c, p = _norm(child), _norm(parent)
    return c == p or c.startswith(p + os.sep)


def _protected_roots(root: str) -> list:
    return [
        os.path.join(root, "public"),
        os.path.join(root, ".eureka"),
        os.path.join(root, "modules"),
        os.path.join(root, ".git"),
        os.path.join(root, ".opencode"),
        os.path.join(root, ".trae"),
    ]


def _assert_deletable(path: str, root: str) -> None:
    if not BOX_PATTERN.search(os.path.basename(path)):
        raise RuntimeError("refuse: basename not in whitelist: %s" % path)
    if LIVE_PATTERN.match(os.path.basename(path)):
        raise RuntimeError("refuse: live userData dir: %s" % path)
    if _is_reparse(path):
        raise RuntimeError("refuse: reparse point: %s" % path)
    for pr in _protected_roots(root):
        if _is_under(path, pr):
            raise RuntimeError("refuse: protected root %s: %s" % (pr, path))
    if not _is_under(path, root):
        raise RuntimeError("refuse: outside root: %s" % path)


def _tree_size(path: str) -> tuple:
    total, n = 0, 0
    for dp, dns, fns in os.walk(path, followlinks=False):
        dns[:] = [d for d in dns if not _is_reparse(os.path.join(dp, d))]
        for f in fns:
            try:
                st = os.stat(os.path.join(dp, f), follow_symlinks=False)
                total += st.st_size
                n += 1
            except OSError:
                pass
    return total, n


def _find_ci(parent: str, name: str):
    try:
        for e in os.scandir(parent):
            if e.name.lower() == name.lower():
                return e.path
    except OSError:
        return None
    return None


def _copy_any(src: str, dst: str) -> tuple:
    """Copy file or dir (no reparse traversal); return (bytes, files)."""
    if os.path.isfile(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        size = os.path.getsize(src)
        with open(src, "rb") as fi, open(dst, "wb") as fo:
            while True:
                chunk = fi.read(1024 * 1024)
                if not chunk:
                    break
                fo.write(chunk)
        return size, 1
    total, n = 0, 0
    os.makedirs(dst, exist_ok=True)
    for dp, dns, fns in os.walk(src, followlinks=False):
        rel = os.path.relpath(dp, src)
        out_dir = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(out_dir, exist_ok=True)
        dns[:] = [d for d in dns if not _is_reparse(os.path.join(dp, d))]
        for f in fns:
            sp = os.path.join(dp, f)
            if _is_reparse(sp):
                continue
            dpth = os.path.join(out_dir, f)
            try:
                size = os.path.getsize(sp)
                with open(sp, "rb") as fi, open(dpth, "wb") as fo:
                    while True:
                        chunk = fi.read(1024 * 1024)
                        if not chunk:
                            break
                        fo.write(chunk)
                total += size
                n += 1
            except OSError:
                continue
    return total, n


def _quick_check(db_path: str) -> str:
    try:
        uri = Path(db_path).as_uri() + "?mode=ro"
        con = sqlite3.connect(uri, uri=True, timeout=5)
        try:
            row = con.execute("PRAGMA quick_check").fetchone()
        finally:
            con.close()
    except sqlite3.Error as exc:
        return "error: %s" % exc
    if not row:
        return "empty"
    return str(row[0])


def live_userdata_dirs() -> list:
    """Running electron.exe instances' --user-data-dir (realpath, normcase)."""
    ps = (
        "Get-CimInstance Win32_Process -Filter \"Name='electron.exe'\" | "
        "ForEach-Object { $_.CommandLine }"
    )
    try:
        cp = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, timeout=20, creationflags=CREATE_NO_WINDOW,
        )
    except Exception as exc:  # noqa: BLE001
        print("[warn] live-check failed: %s" % exc)
        return []
    out = []
    rx = re.compile(r'--user-data-dir(?:=|\s+)("([^"]+)"|(\S+))')
    for line in (cp.stdout or "").splitlines():
        for m in rx.finditer(line):
            raw = m.group(2) or m.group(3)
            if raw:
                out.append(_norm(raw.strip('"').rstrip("\\")))
    return out


# ----------------------------------------------------------------------- discovery

def discover(root: str, exclude_dirs: list) -> list:
    """Return list of dicts: path, name, offset, reparse, protected."""
    anchors = [_norm(p) for p in exclude_dirs]
    found = []

    def _excluded(path: str) -> bool:
        return any(_is_under(path, a) for a in anchors)

    for dp, dns, fns in os.walk(root, followlinks=False):
        keep = []
        for d in dns:
            full = os.path.join(dp, d)
            if d in PRUNE_NAMES or _excluded(full):
                continue
            if LIVE_PATTERN.match(d):
                continue
            if BOX_PATTERN.search(d):
                found.append({
                    "path": full,
                    "name": d,
                    "offset": _offset_of(full),
                    "reparse": _is_reparse(full),
                })
                continue
            keep.append(d)
        dns[:] = keep
    found.sort(key=lambda b: (_offset_sort_key(b["offset"]), b["name"]))
    return found


def _offset_of(path: str) -> str:
    m = OFFSET_IN_NAME.search(os.path.basename(path))
    if m:
        return m.group(1)
    m = OFFSET_IN_PARENT.search(path)
    if m:
        return m.group(1)
    return "unknown"


def _offset_sort_key(off: str):
    return (0, int(off)) if off.isdigit() else (1, 0)


def _box_sort_key(box: dict):
    m = TS_IN_NAME.search(box["name"])
    ts = m.group(1) if m else ""
    try:
        mtime = os.stat(box["path"], follow_symlinks=False).st_mtime
    except OSError:
        mtime = 0.0
    return (ts, mtime)


# ------------------------------------------------------------------ baselines quota

def _tree_size_fast(path: str) -> tuple:
    """Directory size via DirEntry.stat() (Windows: cached, no extra syscall)."""
    total, n = 0, 0
    stack = [path]
    while stack:
        cur = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                    if e.is_dir(follow_symlinks=False):
                        if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                            continue
                        stack.append(e.path)
                    else:
                        total += st.st_size
                        n += 1
                except OSError:
                    pass
    return total, n


def discover_baseline_dirs(root: str, exclude_dirs: list = None) -> list:
    """Find `.../ide_panel/baselines` dirs; never traverse reparse/protected roots."""
    anchors = [_norm(p) for p in (exclude_dirs or [])]
    found = []
    for dp, dns, fns in os.walk(root, followlinks=False):
        keep = []
        for d in dns:
            full = os.path.join(dp, d)
            if d in PRUNE_NAMES or _is_reparse(full):
                continue
            if any(_is_under(full, a) for a in anchors):
                continue
            if d.lower() == "baselines" and os.path.basename(dp).lower() == "ide_panel":
                found.append({
                    "path": full,
                    "instance_dir": os.path.dirname(dp),
                    "offset": _offset_of(full),
                })
                continue
            keep.append(d)
        dns[:] = keep
    found.sort(key=lambda b: b["path"])
    return found


def _session_key(name: str):
    if name.endswith(BASELINE_ROUND_SUFFIX):
        return name[: -len(BASELINE_ROUND_SUFFIX)]
    if name.endswith(BASELINE_SNAP_SUFFIX):
        return name[: -len(BASELINE_SNAP_SUFFIX)]
    return None


def _collect_baseline_sessions(bdir: str) -> tuple:
    """Return (sessions{sid:{bytes,mtime,paths}}, other_bytes, error)."""
    sessions, other = {}, 0
    try:
        entries = list(os.scandir(bdir))
    except OSError as exc:
        return sessions, 0, "scandir: %s" % exc
    for e in entries:
        try:
            st = e.stat(follow_symlinks=False)
        except OSError:
            continue
        is_dir = e.is_dir(follow_symlinks=False)
        key = _session_key(e.name) if is_dir else None
        if key is None:
            other += _tree_size_fast(e.path)[0] if is_dir else st.st_size
            continue
        if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
            # junction/symlink: never traversed, never counted as a deletable session
            other += 0
            continue
        size, _n = _tree_size_fast(e.path)
        rec = sessions.setdefault(key, {"bytes": 0, "mtime": 0.0, "paths": []})
        rec["bytes"] += size
        rec["mtime"] = max(rec["mtime"], st.st_mtime)
        rec["paths"].append(e.path)
    return sessions, other, None


def _plan_baseline_dir(bdir: str, live: list, *, keep_min: int, active_cap: int,
                       idle_cap: int, protect_active: bool) -> dict:
    sessions, other, err = _collect_baseline_sessions(bdir)
    active = any(_is_under(bdir, ld) for ld in live)
    cap = active_cap if active else idle_cap
    before = other + sum(s["bytes"] for s in sessions.values())
    state = {
        "path": bdir, "active": active, "cap": cap, "before": before,
        "after": before, "sessions": sessions, "other_bytes": other,
        "delete": [], "deleted_sids": set(), "bytes_freed": 0, "sessions_deleted": 0,
        "status": "OK", "note": err or "",
    }
    if protect_active and active:
        state["status"] = "SKIPPED_ACTIVE"
        state["note"] = "protected: in use by electron.exe --user-data-dir"
        return state
    order = sorted(sessions.items(), key=lambda kv: (kv[1]["mtime"], kv[0]))
    remaining = before
    kept = len(order)
    for sid, rec in order:
        if remaining <= cap or kept <= keep_min:
            break
        state["delete"].append((sid, rec))
        state["deleted_sids"].add(sid)
        remaining -= rec["bytes"]
        kept -= 1
    state["after"] = remaining
    if remaining > cap:
        state["note"] = ("cap unmet: min %d sessions retained" % keep_min)
    return state


def _plan_global_budget(states: list, global_cap: int, keep_min: int) -> int:
    """Add oldest-first deletions across dirs (never below keep_min per dir)."""
    total = sum(s["after"] for s in states if s.get("before") is not None)
    if total <= global_cap:
        return total
    candidates = []
    for st in states:
        if st.get("before") is None or st["status"] == "SKIPPED_ACTIVE":
            continue
        order = sorted(st["sessions"].items(), key=lambda kv: (kv[1]["mtime"], kv[0]))
        newest = set(sid for sid, _ in order[-keep_min:]) if order else set()
        for sid, rec in order:
            if sid in newest or sid in st["deleted_sids"]:
                continue
            candidates.append((rec["mtime"], sid, st, rec))
    candidates.sort(key=lambda c: (c[0], c[1]))
    for _mt, sid, st, rec in candidates:
        if total <= global_cap:
            break
        st["delete"].append((sid, rec))
        st["deleted_sids"].add(sid)
        total -= rec["bytes"]
    return total


def _assert_baseline_deletable(path: str, bdir: str, root: str) -> None:
    name = os.path.basename(path)
    if not (name.endswith(BASELINE_SNAP_SUFFIX) or name.endswith(BASELINE_ROUND_SUFFIX)):
        raise RuntimeError("refuse: not a snapshot dir: %s" % path)
    if os.path.dirname(path) != bdir:
        raise RuntimeError("refuse: not direct child of baselines dir: %s" % path)
    if _is_reparse(path):
        raise RuntimeError("refuse: reparse point: %s" % path)
    for pr in _protected_roots(root):
        if _is_under(path, pr):
            raise RuntimeError("refuse: protected root %s: %s" % (pr, path))
    if not _is_under(path, root):
        raise RuntimeError("refuse: outside root: %s" % path)


def _delete_session_paths(paths: list, deadline) -> tuple:
    """Delete all snap dirs of one session; return (all_gone, hit_deadline, errors)."""
    errors = []
    for p in paths:
        st = {"partial": False, "errors": []}
        _rmtree_limited(p, deadline, st)
        errors.extend(st["errors"])
        if st["partial"]:
            return False, True, errors
    return all(not os.path.exists(p) for p in paths), False, errors


def _execute_baseline_state(state: dict, *, apply: bool, root: str, deadline) -> tuple:
    freed = deleted = 0
    partial, errors = False, []
    for sid, rec in state["delete"]:
        if sid in state.get("_executed", set()):
            continue
        if deadline is not None and time.time() > deadline:
            partial = True
            break
        if not apply:
            state.setdefault("_executed", set()).add(sid)
            freed += rec["bytes"]
            deleted += 1
            continue
        try:
            gone, hit_deadline, errs = _delete_session_paths(rec["paths"], deadline)
        except Exception as exc:  # noqa: BLE001
            errors.append("%s: %s" % (sid, exc))
            continue
        errors.extend(errs)
        if gone:
            state.setdefault("_executed", set()).add(sid)
            freed += rec["bytes"]
            deleted += 1
        elif hit_deadline:
            partial = True
            break
    state["bytes_freed"] += freed
    state["sessions_deleted"] += deleted
    if state.get("before") is not None:
        state["after"] = state["before"] - state["bytes_freed"]
    if partial:
        state["status"] = "PARTIAL_DEADLINE"
    elif errors:
        state["status"] = "DELETE_FAILED"
        state["note"] = "; ".join(errors[:3])
    elif state["delete"] and apply:
        state["status"] = "TRIMMED"
    elif state["delete"]:
        state["status"] = "DRY_RUN"
    return partial, errors


def _write_baseline_manifest(path: str, rows: list, summary: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new_file = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        fh.write("# run %s mode=baselines apply=%s keep_min=%s global_cap_bytes=%s\n" % (
            _utc_iso(), summary.get("apply"), summary.get("keep_min"),
            summary.get("global_cap_bytes")))
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        if new_file:
            w.writerow(BASELINE_MANIFEST_COLUMNS)
        for r in rows:
            w.writerow([r.get(c, "") for c in BASELINE_MANIFEST_COLUMNS])
        fh.write("# summary %s\n" % json.dumps(summary, ensure_ascii=False))


def run_baselines(args, root: str, deadline, t0: float, manifest: str) -> int:
    keep_min = max(BASELINE_KEEP_MIN_SESSIONS, int(args.keep or 0))
    active_cap = int(args.active_cap_mb * 1048576)
    idle_cap = int(args.inactive_cap_mb * 1048576)
    global_cap = int(args.global_cap_gb * 10 ** 9)

    bdirs = discover_baseline_dirs(root)
    if args.only:
        pats = [p.lower() for p in args.only]
        bdirs = [d for d in bdirs if any(p in d["path"].lower() for p in pats)]

    def _count(d):
        try:
            return sum(1 for e in os.scandir(d["path"]) if e.is_dir(follow_symlinks=False))
        except OSError:
            return 0

    for d in bdirs:
        d["session_count"] = _count(d)
    # deadline-limited runs hit the worst dirs first (cheap proxy for size)
    bdirs.sort(key=lambda d: (-d["session_count"], d["path"]))

    live = [] if args.no_live_check else live_userdata_dirs()
    if args.keep and int(args.keep) < BASELINE_KEEP_MIN_SESSIONS:
        print("[info] --keep %d clamped to %d (per-dir safety floor)"
              % (int(args.keep), BASELINE_KEEP_MIN_SESSIONS))
    print("[info] mode=BASELINES %s root=%s dirs=%d keep_min=%d active_cap=%s idle_cap=%s "
          "global_cap=%sGB live_dirs=%d" % (
              "APPLY" if args.apply else "DRY-RUN", root, len(bdirs), keep_min,
              _fmt_mb(active_cap), _fmt_mb(idle_cap), args.global_cap_gb, len(live)))
    for ld in live:
        print("[info] live: %s" % ld)

    states = []
    for d in bdirs:
        if deadline is not None and time.time() > deadline:
            states.append({
                "path": d["path"], "offset": d["offset"], "active": False,
                "cap": idle_cap, "before": None, "after": None, "sessions": {},
                "other_bytes": 0, "delete": [], "deleted_sids": set(),
                "bytes_freed": 0, "sessions_deleted": 0,
                "status": "DEFERRED_DEADLINE", "note": "not measured (deadline)",
            })
            continue
        st = _plan_baseline_dir(d["path"], live, keep_min=keep_min,
                                active_cap=active_cap, idle_cap=idle_cap,
                                protect_active=args.protect_active)
        st["offset"] = d["offset"]
        states.append(st)
        _execute_baseline_state(st, apply=args.apply, root=root, deadline=deadline)

    all_sized = all(st.get("before") is not None for st in states)
    if all_sized:
        _plan_global_budget(states, global_cap, keep_min)
        for st in states:
            _execute_baseline_state(st, apply=args.apply, root=root, deadline=deadline)

    rows = []
    total_before = total_after = total_freed = 0
    n_skipped = n_deferred = n_failed = 0
    for st in states:
        sessions_after = len(st["sessions"]) - st["sessions_deleted"]
        row = {
            "baseline_dir": st["path"], "offset": st.get("offset", ""),
            "active": "1" if st["active"] else "0", "cap_bytes": st["cap"],
            "dir_bytes_before": st["before"], "dir_bytes_after": st["after"],
            "sessions_before": len(st["sessions"]), "sessions_after": sessions_after,
            "sessions_deleted": st["sessions_deleted"], "bytes_freed": st["bytes_freed"],
            "status": st["status"], "note": st["note"],
        }
        rows.append(row)
        if st["before"] is not None:
            total_before += st["before"]
        if st["after"] is not None:
            total_after += st["after"]
        total_freed += st["bytes_freed"]
        if st["status"] == "SKIPPED_ACTIVE":
            n_skipped += 1
        elif st["status"] == "DEFERRED_DEADLINE":
            n_deferred += 1
        elif st["status"] in ("DELETE_FAILED",):
            n_failed += 1

    summary = {
        "apply": bool(args.apply), "keep_min": keep_min,
        "active_cap_bytes": active_cap, "idle_cap_bytes": idle_cap,
        "global_cap_bytes": global_cap, "dirs": len(states),
        "all_sized": all_sized, "skipped_active": n_skipped,
        "deferred": n_deferred, "failed": n_failed,
        "total_before_bytes": total_before, "total_after_bytes": total_after,
        "freed_bytes": total_freed, "elapsed_s": round(time.time() - t0, 2),
    }
    _write_baseline_manifest(manifest, rows, summary)

    for r in rows:
        print("[dir] %-15s before=%-10s after=%-10s cap=%-9s sessions=%s->%s deleted=%s freed=%s %s"
              % (r["status"], _fmt_mb(r["dir_bytes_before"]), _fmt_mb(r["dir_bytes_after"]),
                 _fmt_mb(r["cap_bytes"]), r["sessions_before"], r["sessions_after"],
                 r["sessions_deleted"], _fmt_mb(r["bytes_freed"]), r["baseline_dir"]))
    print("[reclaim] freed_bytes=%d elapsed_s=%.1f skipped=%d dirs=%d total_before=%d "
          "total_after=%d" % (total_freed, time.time() - t0, n_skipped, len(states),
                              total_before, total_after))
    print("[done] baselines total_before=%s total_after=%s global_cap=%s all_sized=%s"
          % (_fmt_mb(total_before), _fmt_mb(total_after), _fmt_mb(global_cap), all_sized))
    print("[done] manifest=%s" % manifest)
    if n_failed:
        return 1
    if n_deferred or (all_sized and total_after > global_cap):
        return 2
    return 0


# ---------------------------------------------------------------------- extraction

def _dest_for(box: dict, out_dir: str) -> str:
    base = os.path.join(out_dir, box["name"])
    marker = os.path.join(base, MARKER_NAME)
    if not os.path.exists(marker):
        return base
    try:
        with open(marker, "r", encoding="utf-8") as fh:
            prev = json.load(fh).get("source_path")
    except (OSError, ValueError):
        prev = None
    if prev and _norm(prev) != _norm(box["path"]):
        digest = "%08x" % (abs(hash(_norm(box["path"]))) & 0xFFFFFFFF)
        return os.path.join(out_dir, "%s__%s" % (box["name"], digest))
    return base


def extract_truth_sources(box: dict, dest: str) -> dict:
    """Extract truth sources; verify copied agents.db. Returns result dict."""
    res = {
        "extracted_bytes": 0, "extracted_files": 0,
        "agents_db_n": 0, "quick_check": "none", "notes": [],
        "verified": False, "error": None,
    }
    src_box = box["path"]
    os.makedirs(dest, exist_ok=True)
    db_copy = os.path.join(dest, "Data", "agents.db")

    for rel, kind in TRUTH_SOURCES:
        if kind == "file":
            src = _find_ci(src_box, "Data")
            src = _find_ci(src, "agents.db") if src else None
            if src:
                try:
                    b, n = _copy_any(src, db_copy)
                    res["extracted_bytes"] += b
                    res["extracted_files"] += n
                    res["agents_db_n"] += 1
                except OSError as exc:
                    res["error"] = "copy agents.db failed: %s" % exc
                    return res
            continue
        src = _find_ci(src_box, rel)
        if src and os.path.isdir(src) and not _is_reparse(src):
            try:
                b, n = _copy_any(src, os.path.join(dest, rel))
                res["extracted_bytes"] += b
                res["extracted_files"] += n
            except OSError as exc:
                res["error"] = "copy %s failed: %s" % (rel, exc)
                return res

    if os.path.exists(db_copy):
        if res["agents_db_n"] == 0:
            res["agents_db_n"] = 1
            res["notes"].append("agents_db_reused")
        check = _quick_check(db_copy)
        res["quick_check"] = check
        res["verified"] = (check == "ok")
    else:
        if res["agents_db_n"] == 0:
            res["notes"].append("no_agents_db")
        res["verified"] = True  # nothing to verify; box handled per policy

    marker = {
        "source_path": src_box,
        "updated": _utc_iso(),
        "original_bytes": box.get("original_bytes"),
        "extracted_bytes": res["extracted_bytes"],
        "agents_db_n": res["agents_db_n"],
        "quick_check": res["quick_check"],
        "verified": res["verified"],
    }
    try:
        with open(os.path.join(dest, MARKER_NAME), "w", encoding="utf-8") as fh:
            json.dump(marker, fh, ensure_ascii=False, indent=1)
    except OSError:
        pass
    return res


# ------------------------------------------------------------------------ deletion

def _force_unlink(path: str) -> None:
    try:
        os.unlink(path)
    except PermissionError:
        os.chmod(path, 0o666)
        os.unlink(path)


def _force_rmdir(path: str) -> None:
    try:
        os.rmdir(path)
    except PermissionError:
        os.chmod(path, 0o777)
        os.rmdir(path)


def _rmtree_limited(root: str, deadline, state: dict) -> None:
    """Recursive delete (shutil.rmtree-equivalent) with deadline + reparse guard."""
    if state["partial"]:
        return
    if deadline is not None and time.time() > deadline:
        state["partial"] = True
        return
    try:
        entries = list(os.scandir(root))
    except OSError as exc:
        state["errors"].append("%s: %s" % (root, exc))
        return
    for e in entries:
        if deadline is not None and time.time() > deadline:
            state["partial"] = True
            return
        p = e.path
        try:
            is_reparse = _is_reparse(p)
            if e.is_dir(follow_symlinks=False) and not is_reparse:
                _rmtree_limited(p, deadline, state)
            else:
                try:
                    _force_unlink(p)
                except IsADirectoryError:
                    _force_rmdir(p)
        except OSError as exc:
            state["errors"].append("%s: %s" % (p, exc))
    if not state["partial"]:
        try:
            _force_rmdir(root)
        except OSError as exc:
            state["errors"].append("%s: %s" % (root, exc))


def delete_box(box: dict, root: str, deadline) -> tuple:
    _assert_deletable(box["path"], root)
    state = {"partial": False, "errors": []}
    _rmtree_limited(box["path"], deadline, state)
    if not os.path.exists(box["path"]):
        return "DELETED", ""
    if state["partial"]:
        return "PARTIAL_DEADLINE", "still exists; rerun to resume (deadline hit)"
    return "DELETE_FAILED", "; ".join(state["errors"][:3])


# -------------------------------------------------------------------------- report

def _write_manifest(path: str, rows: list, run_meta: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new_file = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        fh.write("# run %s mode=%s keep=%s only=%r\n" % (
            _utc_iso(), run_meta["mode"], run_meta["keep"], run_meta["only"]))
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        if new_file:
            w.writerow(MANIFEST_COLUMNS)
        for r in rows:
            w.writerow([r.get(c, "") for c in MANIFEST_COLUMNS])


def _fmt_mb(n) -> str:
    if n is None:
        return "?"
    return "%.2fMB" % (n / 1048576.0)


# ---------------------------------------------------------------------------- main

def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Reclaim userData whole-directory copies (extract registries, then delete).")
    ap.add_argument("--root", default=_REPO_ROOT, help="repository root to scan")
    ap.add_argument("--out", default=None, help="registry extraction dir (default: <root>/runtime/_cleanup_20261123/userdata_registries)")
    ap.add_argument("--apply", action="store_true", help="actually delete boxes (default: dry-run)")
    ap.add_argument("--keep", type=int, default=0, help="keep newest N boxes per offset untouched")
    ap.add_argument("--only", action="append", default=[], help="only boxes whose name/path contains this substring (repeatable)")
    ap.add_argument("--manifest", default=None, help="manifest TSV path (default: run-scoped under _cleanup_20261123)")
    ap.add_argument("--deadline", type=float, default=85.0, help="soft per-invocation wallclock seconds (0 = disabled)")
    ap.add_argument("--no-live-check", action="store_true", help="skip electron.exe --user-data-dir probe")
    ap.add_argument("--baselines", action="store_true",
                    help="reclaim ide_panel/baselines snapshot dirs (activity-tiered quota)")
    ap.add_argument("--protect-active", action="store_true",
                    help="with --baselines: skip active instances entirely (startup wiring)")
    ap.add_argument("--active-cap-mb", type=float, default=BASELINE_ACTIVE_CAP_DEFAULT / 1048576.0,
                    help="with --baselines: cap (MiB) for active instances")
    ap.add_argument("--inactive-cap-mb", type=float, default=BASELINE_IDLE_CAP_DEFAULT / 1048576.0,
                    help="with --baselines: cap (MiB) for inactive/history dirs")
    ap.add_argument("--global-cap-gb", type=float, default=BASELINE_GLOBAL_CAP_GB_DEFAULT,
                    help="with --baselines: global total budget in GB (10^9 bytes)")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    t0 = time.time()
    deadline = (t0 + args.deadline) if args.deadline and args.deadline > 0 else None
    root = os.path.abspath(args.root)
    if args.keep < 0:
        print("[error] --keep must be >= 0")
        return 1
    if args.baselines:
        manifest = os.path.abspath(args.manifest or os.path.join(
            root, DEFAULT_MANIFEST_DIR_REL, BASELINE_MANIFEST_NAME))
        return run_baselines(args, root, deadline, t0, manifest)

    out_dir = os.path.abspath(args.out or os.path.join(root, DEFAULT_OUT_REL))
    manifest = os.path.abspath(args.manifest or os.path.join(
        root, DEFAULT_MANIFEST_DIR_REL,
        "MANIFEST_USERDATA_RECLAIM_%s_%s.tsv" % (_now_stamp(), "apply" if args.apply else "dryrun")))

    boxes = discover(root, [out_dir])
    if args.only:
        pats = [p.lower() for p in args.only]
        boxes = [b for b in boxes if any(p in b["path"].lower() for p in pats)]

    live = [] if args.no_live_check else live_userdata_dirs()
    print("[info] root=%s\n[info] out=%s\n[info] mode=%s keep=%d candidates=%d live_dirs=%d"
          % (root, out_dir, "APPLY" if args.apply else "DRY-RUN", args.keep, len(boxes), len(live)))
    for ld in live:
        print("[info] live: %s" % ld)

    # keep newest N per offset
    keepers = set()
    if args.keep > 0:
        by_off = {}
        for b in boxes:
            by_off.setdefault(b["offset"], []).append(b)
        for off, group in by_off.items():
            group.sort(key=_box_sort_key, reverse=True)
            for b in group[:args.keep]:
                keepers.add(b["path"])

    rows = []
    sum_original = 0
    sum_extracted = 0
    n_deleted = n_kept = n_failed = n_deferred = 0

    for box in boxes:
        row = {
            "box_name": box["name"], "offset": box["offset"], "source_path": box["path"],
            "original_bytes": "", "extracted_bytes": "", "extracted_files": "",
            "agents_db_n": "", "quick_check": "", "delete_status": "", "note": "",
        }
        if box["reparse"]:
            row["delete_status"] = "SKIPPED_REPARSE"
            row["note"] = "junction/symlink; never traversed"
            rows.append(row)
            continue
        if box["path"] in keepers:
            row["delete_status"] = "KEPT_KEEP_N"
            row["note"] = "kept newest %d per offset" % args.keep
            rows.append(row)
            n_kept += 1
            continue
        for pr in _protected_roots(root):
            if _is_under(box["path"], pr):
                row["delete_status"] = "SKIPPED_PROTECTED"
                row["note"] = pr
                break
        if row["delete_status"]:
            rows.append(row)
            continue
        if any(_is_under(box["path"], ld) for ld in live):
            row["delete_status"] = "SKIPPED_LIVE"
            row["note"] = "in use by electron.exe --user-data-dir"
            rows.append(row)
            continue
        if deadline is not None and args.apply and time.time() > deadline:
            row["delete_status"] = "DEFERRED_DEADLINE"
            row["note"] = "not started this run"
            rows.append(row)
            n_deferred += 1
            continue

        dest = _dest_for(box, out_dir)
        marker_path = os.path.join(dest, MARKER_NAME)
        original = None
        if os.path.exists(marker_path):
            try:
                with open(marker_path, "r", encoding="utf-8") as fh:
                    original = json.load(fh).get("original_bytes")
            except (OSError, ValueError):
                original = None
        if original is None:
            original, _ = _tree_size(box["path"])
            box["original_bytes"] = original
            if args.apply:
                os.makedirs(dest, exist_ok=True)
                try:
                    with open(marker_path, "w", encoding="utf-8") as fh:
                        json.dump({"source_path": box["path"], "updated": _utc_iso(),
                                   "original_bytes": original}, fh, ensure_ascii=False, indent=1)
                except OSError:
                    pass
        else:
            box["original_bytes"] = original
        row["original_bytes"] = original
        sum_original += int(original or 0)

        if not args.apply:
            row["delete_status"] = "DRY_RUN"
            rows.append(row)
            continue

        try:
            res = extract_truth_sources(box, dest)
        except Exception as exc:  # noqa: BLE001
            row["delete_status"] = "EXTRACT_FAILED"
            row["note"] = str(exc)
            rows.append(row)
            n_failed += 1
            continue
        row["extracted_bytes"] = res["extracted_bytes"]
        row["extracted_files"] = res["extracted_files"]
        row["agents_db_n"] = res["agents_db_n"]
        row["quick_check"] = res["quick_check"]
        row["note"] = "; ".join(res["notes"])
        sum_extracted += res["extracted_bytes"]
        if res["error"]:
            row["delete_status"] = "EXTRACT_FAILED"
            row["note"] = res["error"]
            rows.append(row)
            n_failed += 1
            continue
        if not res["verified"]:
            row["delete_status"] = "VERIFY_FAILED"
            row["note"] = "quick_check=%s; box kept" % res["quick_check"]
            rows.append(row)
            n_failed += 1
            continue

        status, note = delete_box(box, root, deadline)
        row["delete_status"] = status
        if note:
            row["note"] = (row["note"] + "; " + note).strip("; ")
        rows.append(row)
        if status == "DELETED":
            n_deleted += 1
        elif status == "PARTIAL_DEADLINE":
            n_deferred += 1
        else:
            n_failed += 1

    _write_manifest(manifest, rows, {"mode": "apply" if args.apply else "dry-run",
                                     "keep": args.keep, "only": args.only})
    remaining = sum(1 for b in boxes if os.path.exists(b["path"]))
    print("[done] %.1fs candidates=%d remaining=%d deleted=%d kept=%d deferred=%d failed=%d"
          % (time.time() - t0, len(boxes), remaining, n_deleted, n_kept, n_deferred, n_failed))
    print("[done] original_total=%s extracted_total=%s" % (_fmt_mb(sum_original), _fmt_mb(sum_extracted)))
    print("[done] manifest=%s" % manifest)
    if n_failed:
        return 1
    if n_deferred:
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    sys.exit(main())
