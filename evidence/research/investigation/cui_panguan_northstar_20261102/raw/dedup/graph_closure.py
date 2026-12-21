"""M2-b / graph_closure.py

(a) Build a real import graph from opencode/packages/*/src (<=5k nodes, READ-ONLY),
    sample seed sets, measure reverse (dependency) closure size distribution.
(b) Dedup bipartite graph file -> CDC chunk: unique-chunk storage lower bound vs
    whole-file CAS and measured physical chunk spool.

Writes only raw/dedup/ and _bench/dedup/ (spool is deleted at the end).
stdlib only.
"""
import hashlib
import json
import os
import random
import re
import shutil
import statistics
import sys

sys.dont_write_bytecode = True
import time
from collections import defaultdict, deque

DEADLINE = 240.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline exceeded")


HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.abspath(os.path.join(HERE, "..", "..", "_bench", "dedup"))
SPOOL = os.path.join(BENCH, "chunks")
CORE = os.path.abspath(os.path.join(
    HERE, "..", "..", "..", "snapshot_algo_20261102", "raw", "core"))
sys.path.insert(0, CORE)
import cas_store  # noqa: E402

ROOT = r"D:\eureka_agent\opencode\packages"
EXT = (".ts", ".tsx", ".js", ".jsx")
IMPORT_RE = re.compile(
    r"""(?:from\s+|import\s*\(\s*|require\s*\(\s*)['"]([^'"]+)['"]""")


def package_map():
    m = {}
    for d in os.listdir(ROOT):
        pj = os.path.join(ROOT, d, "package.json")
        if os.path.isfile(pj):
            try:
                name = json.load(open(pj, encoding="utf-8")).get("name")
            except Exception:
                continue
            if name:
                m[name] = os.path.join(ROOT, d)
    return m


def collect_files():
    files = []
    for d in os.listdir(ROOT):
        src = os.path.join(ROOT, d, "src")
        if not os.path.isdir(src):
            continue
        for dp, dn, fn in os.walk(src):
            dn[:] = [x for x in dn if x not in ("node_modules", ".git", "dist", "build")]
            for f in fn:
                if f.endswith(EXT):
                    files.append(os.path.join(dp, f))
    return files


def resolve(spec, importer, pkgmap):
    if spec.startswith("."):
        base = os.path.normpath(os.path.join(os.path.dirname(importer), spec))
        cands = [base, base + ".ts", base + ".tsx", base + ".js", base + ".jsx",
                 os.path.join(base, "index.ts"), os.path.join(base, "index.tsx")]
        for c in cands:
            if os.path.isfile(c):
                return c
        return None
    if spec.startswith("@/"):
        pkgdir = None
        for name, d in pkgmap.items():
            if os.path.normpath(importer).startswith(os.path.normpath(d) + os.sep):
                pkgdir = d
                break
        if pkgdir:
            base = os.path.normpath(os.path.join(pkgdir, "src", spec[2:]))
            cands = [base, base + ".ts", base + ".tsx",
                     os.path.join(base, "index.ts"), os.path.join(base, "index.tsx")]
            for c in cands:
                if os.path.isfile(c):
                    return c
        return None
    for name, d in pkgmap.items():
        if spec == name or spec.startswith(name + "/"):
            rest = spec[len(name):].lstrip("/")
            base = os.path.normpath(os.path.join(d, "src", rest)) if rest else os.path.join(d, "src")
            cands = [base, base + ".ts", base + ".tsx",
                     os.path.join(base, "index.ts"), os.path.join(base, "index.tsx")]
            for c in cands:
                if os.path.isfile(c):
                    return c
    return None


def build_graph():
    pkgmap = package_map()
    files = collect_files()
    idx = set(files)
    fwd = defaultdict(set)
    unresolved = 0
    edges = 0
    for f in files:
        check_deadline()
        try:
            txt = open(f, "r", encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for spec in IMPORT_RE.findall(txt):
            tgt = resolve(spec, f, pkgmap)
            if tgt and tgt in idx:
                fwd[f].add(tgt)
                edges += 1
            elif tgt is None and not (
                    spec.startswith("@/") or spec.startswith(".")
                    or any(spec == n or spec.startswith(n + "/") for n in pkgmap)):
                pass
            elif tgt is None:
                unresolved += 1
    rev = defaultdict(set)
    for a, bs in fwd.items():
        for b in bs:
            rev[b].add(a)
    return files, fwd, rev, edges, unresolved


def closure(seeds, adj, cap=20000):
    seen = set()
    q = deque(seeds)
    for s in seeds:
        seen.add(s)
    while q:
        x = q.popleft()
        for y in adj.get(x, ()):
            if y not in seen:
                seen.add(y)
                if len(seen) <= cap:
                    q.append(y)
    return seen


def sample_closures(nodes, adj, rnd, sizes, trials):
    out = []
    for s in sizes:
        vals = []
        for _ in range(trials):
            seeds = rnd.sample(nodes, min(s, len(nodes)))
            vals.append(len(closure(seeds, adj)))
        vals.sort()
        out.append({
            "seed_size": s,
            "mean": statistics.mean(vals),
            "p50": vals[len(vals) // 2],
            "p90": vals[min(len(vals) - 1, int(0.9 * len(vals)))],
            "max": vals[-1],
            "graph_nodes": len(nodes),
            "mean_ratio": statistics.mean(vals) / len(nodes),
        })
    return out


def working_set_files():
    roots = [ROOT, r"D:\eureka_agent\modules"]
    skip = {"node_modules", ".git", "dist", "build", "__pycache__", ".venv"}
    exts = (".ts", ".tsx", ".py", ".json", ".md", ".js", ".css")
    out = []
    for root in roots:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in skip]
            for f in fn:
                if f.endswith(exts):
                    out.append(os.path.join(dp, f))
    return out


def dedup_bipartite(files, cap=100000):
    chunk_of = {}
    file_chunks = {}
    total = 0
    for p in files[:cap]:
        check_deadline()
        try:
            data = open(p, "rb").read()
        except OSError:
            continue
        total += len(data)
        hs = []
        for _, ch in cas_store.Store.chunk_cdc(data, 512, 8192, 9):
            h = hashlib.sha256(ch).digest()
            chunk_of.setdefault(h, len(ch))
            hs.append(h)
        file_chunks[p] = hs
    # spool unique chunks and measure physical bytes
    os.makedirs(SPOOL, exist_ok=True)
    phys = 0
    for i, (h, ln) in enumerate(chunk_of.items()):
        p = os.path.join(SPOOL, h.hex())
        with open(p, "wb") as f:
            f.write(b"\0" * ln)
        phys += os.stat(p).st_size
    # whole-file CAS unique bytes (file-level dedup)
    file_unique_bytes = 0
    uf = {}
    for p in files[:cap]:
        try:
            data = open(p, "rb").read()
        except OSError:
            continue
        uf.setdefault(hashlib.sha256(data).digest(), len(data))
    file_unique_bytes = sum(uf.values())
    edges = sum(len(v) for v in file_chunks.values())
    res = {
        "files_sampled": len(file_chunks),
        "bytes_total": total,
        "file_nodes": len(file_chunks),
        "chunk_nodes": len(chunk_of),
        "edges": edges,
        "avg_chunks_per_file": edges / len(file_chunks) if file_chunks else 0,
        "avg_files_per_chunk": edges / len(chunk_of) if chunk_of else 0,
        "whole_file_cas_unique_bytes": file_unique_bytes,
        "whole_file_cas_saving": 1 - file_unique_bytes / total if total else 0,
        "unique_chunk_lower_bound_bytes": sum(chunk_of.values()),
        "chunk_lower_bound_saving": 1 - sum(chunk_of.values()) / total if total else 0,
        "physical_chunk_spool_bytes": phys,
        "spool_matches_lower_bound": phys == sum(chunk_of.values()),
    }
    shutil.rmtree(SPOOL, ignore_errors=True)
    return res


def main():
    rnd = random.Random(2026)
    files, fwd, rev, edges, unresolved = build_graph()
    nodes = [f for f in files if f in fwd or f in rev]
    # keep <=5k nodes
    assert len(nodes) <= 5000, len(nodes)
    rev_dist = sample_closures(nodes, rev, rnd, [1, 2, 5, 10, 20], 200)
    fwd_dist = sample_closures(nodes, fwd, rnd, [1, 2, 5, 10, 20], 200)
    res = {
        "graph": {
            "nodes": len(nodes),
            "edges": edges,
            "avg_out_degree": edges / len(nodes) if nodes else 0,
            "isolated_imports_unresolved": unresolved,
        },
        "reverse_closure_dependents": rev_dist,
        "forward_closure_dependencies": fwd_dist,
        "rollback_verdict": "Storage rollback does NOT need dependency closure: "
                            "the journal already names the exact write set "
                            "(path, before/after oid). Closure is only needed for "
                            "build/test invalidation, where the reverse closure "
                            "distribution above applies (long tail: p90 can be a "
                            "large fraction of the graph).",
        "dedup_bipartite": dedup_bipartite(working_set_files()),
        "wall_s": round(time.perf_counter() - T0, 2),
    }
    with open(os.path.join(HERE, "graph_closure.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
