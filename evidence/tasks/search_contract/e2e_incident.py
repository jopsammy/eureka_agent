"""Search-contract (WPD/WFTS) 隔离 E2E + 87k 性能基线。

隔离性：
- 独立进程（本脚本），不触碰共享核 23336 / 共享桥。
- 临时根目录 + 临时 manifest DB（``EUREKA_INDEX_DIR`` 指向临时目录）。
- 退出时精确清理自建临时目录。

覆盖：
1. manifest hot 名字查询 p50/p95（合成 87k 行的真实 schema DB，测 SQL 快路）。
2. 真实 87k 文件树：cold walk（无 manifest）延迟、事故发现（FOUND 目标，绝无假 ABSENT）。
3. include 收窄 + 广义内容正/负例。
4. 进程 RSS、单次搜索耗时上限。

运行：python test_reports/search_contract/e2e_incident.py --n 87000
本脚本不是判据裁判，只产原始数字与结论行；结论由执行者/独立验证裁定。
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SESSION = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
sys.path.insert(0, SESSION)

import builtin_tools as bt  # noqa: E402
import search_manifest as sm  # noqa: E402


def rss_mb() -> float:
    try:
        import psutil
        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        pass
    try:
        class PMC(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_uint32), ("PageFaultCount", ctypes.c_uint32),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]
        p = PMC(); p.cb = ctypes.sizeof(PMC)
        ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(p), p.cb)
        return round(p.WorkingSetSize / (1024 * 1024), 1)
    except Exception:
        return -1.0


def pctl(vals, q):
    s = sorted(vals)
    if not s:
        return None
    idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[idx]


def dot(name, args):
    from types import SimpleNamespace
    return bt.dispatch_tool(name, args,
                            context={"session": SimpleNamespace(agent="eureka")})


# ------------------------------------------------------------------ hot manifest
def synth_manifest_db(root: str, n: int, shard_span: int = 87) -> str:
    """直接按真实 schema 造 87k 行 DB（测 manifest SQL 快路，不创建 87k 真实文件）。"""
    directory = sm.index_root_dir(root)
    os.makedirs(directory, exist_ok=True)
    db = os.path.join(directory, "manifest.db")
    for suf in ("", "-wal", "-shm"):
        try:
            os.unlink(db + suf)
        except OSError:
            pass
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("CREATE TABLE shards(shard TEXT PRIMARY KEY, status TEXT,"
                 " built_at REAL, count INTEGER)")
    conn.execute("CREATE TABLE files(path TEXT PRIMARY KEY, name TEXT, mtime_ns INTEGER,"
                 " size INTEGER, is_dir INTEGER, shard TEXT)")
    conn.execute("CREATE INDEX idx_files_shard ON files(shard)")
    conn.execute("CREATE INDEX idx_files_name ON files(name)")
    expected = []
    rows = []
    for i in range(n):
        shard = "s%03d" % (i % shard_span)
        name = "meeting_%05d_notes.txt" % i
        rel = "%s/%s" % (shard, name)
        rows.append((rel, name, 1, 16, 0, shard))
    # 目标文件 + 一些 115 相关名
    for j in range(5):
        shard = "s%03d" % (j % shard_span)
        name = "115次会议_%d.marp" % j
        rel = "%s/%s" % (shard, name)
        rows.append((rel, name, 1, 32, 0, shard))
    for s in range(shard_span):
        expected.append("s%03d" % s)
    shard_set = sorted({r[5] for r in rows})
    conn.executemany("INSERT OR REPLACE INTO files(path,name,mtime_ns,size,is_dir,shard)"
                     " VALUES(?,?,?,?,?,?)", rows)
    now = time.time()
    for s in shard_set:
        cnt = sum(1 for r in rows if r[5] == s)
        conn.execute("INSERT OR REPLACE INTO shards(shard,status,built_at,count)"
                     " VALUES(?,?,?,?)", (s, "ok", now, cnt))
    meta = {
        "schema_version": str(sm.MANIFEST_SCHEMA_VERSION),
        "root_realpath": os.path.realpath(root),
        "builder_version": sm.MANIFEST_BUILDER_VERSION,
        "exclude_sig": "",
        "expected_shards": json.dumps(expected),
        "built_at": repr(now),
    }
    conn.executemany("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", list(meta.items()))
    conn.commit()
    conn.close()
    return db


def hot_query_perf(root: str, n: int):
    synth_manifest_db(root, n)
    # 子串/精确名查询（basename glob，可翻译 SQLite）
    patterns = ["*115次会议*", "meeting_00001_*", "*_notes.txt", "115次会议_0.marp"]
    lat = {}
    for pat in patterns:
        samples = []
        for _ in range(30):
            t0 = time.perf_counter()
            gp = sm.glob_page(root, base_rel="", pattern=pat, cursor=None, page_size=100)
            samples.append((time.perf_counter() - t0) * 1000.0)
            assert gp.get("available") is True, gp
        lat[pat] = {"p50_ms": round(pctl(samples, 0.5), 2),
                    "p95_ms": round(pctl(samples, 0.95), 2)}
    return lat


# ------------------------------------------------------------------ real tree
def build_real_tree(root: str, n: int):
    n_dirs = 87
    per = (n + n_dirs - 1) // n_dirs
    made = 0
    for d in range(n_dirs):
        sub = os.path.join(root, "s%03d" % d)
        os.makedirs(sub, exist_ok=True)
        for j in range(per):
            if made >= n:
                break
            with open(os.path.join(sub, "meeting_%05d.txt" % made), "w",
                      encoding="utf-8") as fh:
                fh.write("agenda note %d\n" % made)
            made += 1
        if made >= n:
            break
    # 事故目标：115次会议 文件 + marp
    tgt_dir = os.path.join(root, "s042")
    os.makedirs(tgt_dir, exist_ok=True)
    tgt = os.path.join(tgt_dir, "115次会议_纪要.marp")
    with open(tgt, "w", encoding="utf-8") as fh:
        fh.write("# 115次会议\n日程 marp\n")
    with open(os.path.join(tgt_dir, "115次会议_议程.txt"), "w", encoding="utf-8") as fh:
        fh.write("115次会议 议程正文\n")
    return made


def run_incident(root: str, n: int):
    results = {}
    # 1) cold walk：名字发现（无 manifest）
    os.environ["EUREKA_SEARCH_MANIFEST"] = "0"
    t0 = time.perf_counter()
    g = dot("glob", {"pattern": "*115次会议*", "path": ".", "page_size": 50})
    cold_ms = (time.perf_counter() - t0) * 1000.0
    c = g["content"]
    results["incident_glob_name"] = {
        "elapsed_ms": round(cold_ms, 2), "state": c.get("state"),
        "claim": c.get("claim"), "ok": g.get("ok"),
        "count": c.get("count"), "truncated": c.get("truncated"),
        "paths_sample": c.get("paths", [])[:5],
        "found_target": any("115次会议" in p for p in c.get("paths", [])),
    }
    # 2) marp 收窄
    t0 = time.perf_counter()
    gm = dot("glob", {"pattern": "**/*115次会议*.marp", "path": ".", "page_size": 50})
    results["incident_glob_marp"] = {
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "state": gm["content"].get("state"), "ok": gm.get("ok"),
        "paths": gm["content"].get("paths", []),
        "found_target": any(p.endswith(".marp") and "115次会议" in p
                            for p in gm["content"].get("paths", [])),
    }
    # 3) 通用内容正例（include 收窄，只读候选）
    os.environ["EUREKA_SEARCH_MANIFEST"] = "0"
    t0 = time.perf_counter()
    gr = dot("grep", {"pattern": "115次会议", "path": ".", "include": "*.marp"})
    results["content_positive_include"] = {
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "state": gr["content"].get("state"), "ok": gr.get("ok"),
        "match_count": gr["content"].get("match_count"),
        "scanned": gr["content"].get("coverage", {}).get("scanned"),
        "found": gr["content"].get("match_count", 0) >= 1,
    }
    # 4) 通用内容负例（完备扫描 → ABSENT，或 INCOMPLETE 但绝不假 ABSENT）
    os.environ["EUREKA_SEARCH_MAX_FILES"] = "200000"
    t0 = time.perf_counter()
    gn = dot("grep", {"pattern": "zzz_绝不存在_zzz", "path": "s000", "include": "*.txt"})
    results["content_negative"] = {
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "state": gn["content"].get("state"), "ok": gn.get("ok"),
        "truncated": gn["content"].get("truncated"),
        "claim": gn["content"].get("claim"),
    }
    return results


def cold_walk_perf(root: str):
    os.environ["EUREKA_SEARCH_MANIFEST"] = "0"
    os.environ["EUREKA_SEARCH_MAX_FILES"] = "200000"
    samples = []
    for _ in range(5):
        t0 = time.perf_counter()
        g = dot("glob", {"pattern": "*115次会议*", "path": ".", "page_size": 50})
        samples.append((time.perf_counter() - t0) * 1000.0)
        assert g["content"].get("state") == "FOUND", g["content"]
    return {"p50_ms": round(pctl(samples, 0.5), 2), "p95_ms": round(pctl(samples, 0.95), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=87000)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()

    saved_env = dict(os.environ)
    base = tempfile.mkdtemp(prefix="eureka_search_e2e_")
    root = os.path.join(base, "root")
    idx = os.path.join(base, "index")
    os.makedirs(root, exist_ok=True)
    os.makedirs(idx, exist_ok=True)
    os.environ["EUREKA_INDEX_DIR"] = idx
    os.environ["EUREKA_SEARCH_PARALLEL"] = "0"
    os.environ.pop("EUREKA_SEARCH_CLAIM", None)
    bt.REPO_ROOT = root
    sm._reset_failure_state()

    report = {"n": args.n, "root": root}
    try:
        t0 = time.perf_counter()
        made = build_real_tree(root, args.n)
        report["build_real_files"] = made
        report["build_real_tree_s"] = round(time.perf_counter() - t0, 2)

        # 真实树 manifest 构建（供 hot 查询 + 冷热对照）
        t0 = time.perf_counter()
        qp = sm.query_paths(root, max_files=200000, build_timeout_s=120.0)
        report["real_manifest_build_s"] = round(time.perf_counter() - t0, 2)
        report["real_manifest_available"] = bool(qp.get("available"))

        report["cold_walk_glob"] = cold_walk_perf(root)
        report["incident"] = run_incident(root, args.n)
        report["rss_mb"] = round(rss_mb(), 1)

        # hot manifest 名字查询（合成 87k DB，独立 index 目录）
        hot_idx = os.path.join(base, "index_hot")
        os.makedirs(hot_idx, exist_ok=True)
        os.environ["EUREKA_INDEX_DIR"] = hot_idx
        sm._reset_failure_state()
        report["hot_manifest_query"] = hot_query_perf(root, args.n)
        report["rss_mb_after"] = round(rss_mb(), 1)
    finally:
        os.environ.clear()
        os.environ.update(saved_env)
        if not args.keep:
            shutil.rmtree(base, ignore_errors=True)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
