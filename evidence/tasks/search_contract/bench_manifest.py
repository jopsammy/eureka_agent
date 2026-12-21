"""search-contract 性能复测：glob_page pure / _run_glob hot/stale/cold + 争用尖峰。

隔离：独立进程；临时根 + 临时 manifest DB（EUREKA_INDEX_DIR）；不碰共享核 23336。
真实树规模默认 75410（≈仓库 root 受排除后的真实量级）。

复用：默认固定临时根 ``%TEMP%/eureka_bench75k``，若已建好则复用（--force-rebuild 强制重建）。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SESSION = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
sys.path.insert(0, SESSION)

import builtin_tools as bt  # noqa: E402
import search_manifest as sm  # noqa: E402


def pctl(v, q):
    s = sorted(v)
    if not s:
        return None
    return round(s[min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))], 2)


def stats(v):
    if not v:
        return {}
    return {"p50": pctl(v, 0.5), "p95": pctl(v, 0.95),
            "min": round(min(v), 2), "max": round(max(v), 2), "n": len(v)}


def build_tree(root, n):
    dirs = 87
    per = (n + dirs - 1) // dirs
    made = 0
    for d in range(dirs):
        sub = os.path.join(root, "s%03d" % d)
        os.makedirs(sub, exist_ok=True)
        for j in range(per):
            if made >= n:
                break
            kind = made % 251
            if kind == 0:
                name = "115会议_%05d.marp" % made
            elif kind == 1:
                name = "会议纪要_%05d.txt" % made
            else:
                name = "meeting_%05d_notes.txt" % made
            with open(os.path.join(sub, name), "w", encoding="utf-8") as fh:
                fh.write("agenda %d\n" % made)
            made += 1
        if made >= n:
            break
    sub = os.path.join(root, "s042")
    os.makedirs(sub, exist_ok=True)
    with open(os.path.join(sub, "115次会议_纪要.marp"), "w", encoding="utf-8") as fh:
        fh.write("115次会议 marp\n")
    return made


def ensure_tree(root, n, force):
    marker = os.path.join(root, ".built")
    if force and os.path.isdir(root):
        shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root, exist_ok=True)
    if os.path.isfile(marker):
        return False
    t0 = time.perf_counter()
    made = build_tree(root, n)
    with open(marker, "w") as fh:
        fh.write(str(made))
    print("built_tree files=%d in %.1fs" % (made, time.perf_counter() - t0), file=sys.stderr)
    return True


def dot(name, args):
    return bt.dispatch_tool(name, args,
                            context={"session": SimpleNamespace(agent="eureka")})


def glob_page_pure(root, patterns, reps):
    out = {}
    for pat in patterns:
        samples = []
        for _ in range(reps):
            t0 = time.perf_counter()
            gp = sm.glob_page(root, base_rel="", pattern=pat, cursor=None,
                              page_size=200, ttl_s=1e9,
                              exclude=tuple(bt._search_exclude_names()))
            samples.append((time.perf_counter() - t0) * 1000.0)
            assert gp.get("available"), gp
        out[pat] = {"stats": stats(samples), "last_count": len(gp.get("paths") or [])}
    return out


def run_glob_hot(root, patterns, reps):
    os.environ.pop("EUREKA_SEARCH_MANIFEST", None)
    out = {}
    for pat in patterns:
        samples = []
        info = {}
        for _ in range(reps):
            t0 = time.perf_counter()
            r = dot("glob", {"pattern": pat, "path": ".", "page_size": 200})
            samples.append((time.perf_counter() - t0) * 1000.0)
            c = r.get("content") or {}
            info = {"source": c.get("source"), "state": c.get("state"),
                    "stale": c.get("stale")}
        out[pat] = {"stats": stats(samples), **info}
    return out


def force_stale(root):
    db = os.path.join(sm.index_root_dir(root), "manifest.db")
    conn = sqlite3.connect(db)
    try:
        old = time.time() - 100000.0
        conn.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('built_at',?)",
                     (repr(old),))
        conn.commit()
    finally:
        conn.close()


def run_glob_stale(root, patterns, reps):
    os.environ.pop("EUREKA_SEARCH_MANIFEST", None)
    out = {}
    for pat in patterns:
        force_stale(root)
        sm._reset_failure_state()
        samples = []
        info = {}
        for _ in range(reps):
            t0 = time.perf_counter()
            r = dot("glob", {"pattern": pat, "path": ".", "page_size": 200})
            samples.append((time.perf_counter() - t0) * 1000.0)
            c = r.get("content") or {}
            info = {"source": c.get("source"), "state": c.get("state"),
                    "stale": c.get("stale")}
        out[pat] = {"stats": stats(samples), **info}
    return out


def run_glob_cold(root, patterns, reps):
    os.environ["EUREKA_SEARCH_MANIFEST"] = "0"
    os.environ["EUREKA_SEARCH_MAX_FILES"] = "200000"
    out = {}
    for pat in patterns:
        samples = []
        info = {}
        for _ in range(reps):
            t0 = time.perf_counter()
            r = dot("glob", {"pattern": pat, "path": ".", "page_size": 50})
            samples.append((time.perf_counter() - t0) * 1000.0)
            c = r.get("content") or {}
            info = {"source": c.get("source"), "state": c.get("state")}
        out[pat] = {"stats": stats(samples), **info}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=75410)
    ap.add_argument("--root", default=os.path.join(tempfile.gettempdir(), "eureka_bench75k"))
    ap.add_argument("--force-rebuild", action="store_true")
    ap.add_argument("--reps", type=int, default=20)
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    idx = os.path.join(os.path.dirname(root), os.path.basename(root) + "_index")
    os.makedirs(idx, exist_ok=True)
    os.environ["EUREKA_INDEX_DIR"] = idx
    os.environ.pop("EUREKA_SEARCH_PARALLEL", None)
    os.environ.pop("EUREKA_SEARCH_CLAIM", None)
    bt.REPO_ROOT = root
    sm._reset_failure_state()
    EXC = tuple(bt._search_exclude_names())

    report = {"n": args.n, "root": root}
    built = ensure_tree(root, args.n, args.force_rebuild)
    t0 = time.perf_counter()
    qp = sm.query_paths(root, max_files=200000, build_timeout_s=180.0, exclude=EXC)
    report["manifest_build_or_check_s"] = round(time.perf_counter() - t0, 2)
    report["manifest_available"] = bool(qp.get("available"))
    if not qp.get("available"):
        # 破坏性: 强制重建一次
        sm.invalidate(root)
        sm._reset_failure_state()
        qp = sm.query_paths(root, max_files=200000, build_timeout_s=180.0, exclude=EXC)
        report["manifest_available_retry"] = bool(qp.get("available"))
    report["tree_rebuilt"] = built

    patterns = ["**/*会议*", "*会议*", "**/*115*", "**/*marp*",
                "meeting_00001_*", "115次会议_0.marp"]

    report["glob_page_pure"] = glob_page_pure(root, patterns, args.reps)
    report["run_glob_hot"] = run_glob_hot(root, patterns[:4], 10)
    report["run_glob_stale"] = run_glob_stale(root, patterns[:4], 12)
    # stale 复测后 manifest 已被后台重建为 fresh
    time.sleep(0.5)
    report["run_glob_cold"] = run_glob_cold(root, patterns[:4], 3)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
