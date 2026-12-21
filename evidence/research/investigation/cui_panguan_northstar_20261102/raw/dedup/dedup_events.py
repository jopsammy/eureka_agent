"""M2-b / dedup_events.py

Cross-session / cross-instance content dedup on the real durable event sample
(snapshot_algo_20261102/raw/event/v1_toolparts_sample.jsonl, READ-ONLY).

Also measures file-level dedup on a real source working set (modules/ +
opencode/packages/*/src, READ-ONLY) and chunk-level (gear CDC) dedup.

stdlib only. Writes only to raw/dedup/ and _bench/dedup/.
"""
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
import time
from collections import Counter, defaultdict

DEADLINE = 240.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline %.0fs exceeded" % DEADLINE)


HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.abspath(os.path.join(HERE, "..", "..", "_bench", "dedup"))
os.makedirs(BENCH, exist_ok=True)
SAMPLE = os.path.abspath(os.path.join(
    HERE, "..", "..", "..", "snapshot_algo_20261102", "raw", "event",
    "v1_toolparts_sample.jsonl"))
CORE = os.path.abspath(os.path.join(
    HERE, "..", "..", "..", "snapshot_algo_20261102", "raw", "core"))

sys.path.insert(0, CORE)
import cas_store  # noqa: E402  (read-only import of prototype)


def sha_b(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def b(x) -> bytes:
    return x.encode("utf-8", "surrogatepass")


def load_events():
    rows = []
    with open(SAMPLE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def multiset_stats(items):
    """items: list of (session, path, text). Returns content-blob dedup stats."""
    blobs = [(s, p, b(t)) for s, p, t in items]
    n = len(blobs)
    total = sum(len(x[2]) for x in blobs)
    h2 = {}
    h2sessions = defaultdict(set)
    occ = []
    for s, p, data in blobs:
        h = sha_b(data)
        occ.append(h)
        h2.setdefault(h, len(data))
        h2sessions[h].add(s)
    uniq = len(h2)
    uniq_bytes = sum(h2.values())
    dup_writes = n - uniq
    cross_hashes = {h for h, ss in h2sessions.items() if len(ss) > 1}
    # potential cross-session reuse = occurrences that are not the first global occurrence
    seen = set()
    cross_reuse = 0
    for h in occ:
        if h in cross_hashes and h in seen:
            cross_reuse += 1
        seen.add(h)
    # within-session duplicates (occurrence beyond first within the same session)
    per_sess = defaultdict(list)
    for (s, _, data) in blobs:
        per_sess[s].append(sha_b(data))
    within_dup = 0
    for s, hs in per_sess.items():
        c = Counter(hs)
        within_dup += sum(v - 1 for v in c.values() if v > 1)
    return {
        "writes": n,
        "unique_blobs": uniq,
        "dup_writes": dup_writes,
        "dedup_rate_by_count": (dup_writes / n) if n else 0.0,
        "total_bytes": total,
        "unique_bytes": uniq_bytes,
        "byte_saving": (1 - uniq_bytes / total) if total else 0.0,
        "sessions": len(per_sess),
        "cross_session_hashes": len(cross_hashes),
        "cross_session_writes_affected": sum(1 for h in occ if h in cross_hashes),
        "cross_session_reuse_writes": cross_reuse,
        "cross_session_reuse_rate": (cross_reuse / n) if n else 0.0,
        "within_session_dup_writes": within_dup,
        "within_session_dup_rate": (within_dup / n) if n else 0.0,
    }


def chunk_stats(items, min_size=512, max_size=8192, mask_bits=9):
    """Chunk-level dedup over a list of bytes blobs (gear CDC)."""
    all_chunks = []
    total_chunk_bytes = 0
    nblobs = 0
    for _, _, data in items:
        nblobs += 1
        for _, ch in cas_store.Store.chunk_cdc(
                data, min_size=min_size, max_size=max_size,
                mask_bits=mask_bits):
            all_chunks.append(ch)
            total_chunk_bytes += len(ch)
    seen = {}
    for ch in all_chunks:
        seen.setdefault(sha_b(ch), len(ch))
    unique_bytes = sum(seen.values())
    return {
        "params": {"min": min_size, "max": max_size, "mask_bits": mask_bits},
        "blobs": nblobs,
        "total_chunks": len(all_chunks),
        "unique_chunks": len(seen),
        "chunk_dedup_rate": (1 - len(seen) / len(all_chunks)) if all_chunks else 0.0,
        "total_chunk_bytes": total_chunk_bytes,
        "unique_chunk_bytes": unique_bytes,
        "chunk_byte_saving": (1 - unique_bytes / total_chunk_bytes) if total_chunk_bytes else 0.0,
    }


def rewrite_version_dedup(rows):
    """Consecutive rewrites of the same path (regardless of session).

    Measures how much of the newer version's bytes are CDC chunks already
    present in the previous version -> the real 'version dedup' rate.
    """
    seq = []
    for r in rows:
        if r["tool"] == "write" and r["status"] == "completed":
            t = r.get("time", {}).get("start", 0)
            seq.append((t, r["session"], r["input"].get("filePath", ""),
                        b(r["input"].get("content", ""))))
    seq.sort(key=lambda x: x[0])
    by_path = defaultdict(list)
    for t, s, p, data in seq:
        by_path[p].append((t, s, data))
    pairs = []
    for p, lst in by_path.items():
        for (_, s1, a), (_, s2, b2) in zip(lst, lst[1:]):
            if a == b2:
                pairs.append({"path": p, "identical": True, "reuse": 1.0,
                              "prefix": min(len(a), len(b2)), "suffix": 0,
                              "bytes_a": len(a), "bytes_b": len(b2)})
                continue
            # common prefix / suffix
            pre = 0
            m = min(len(a), len(b2))
            while pre < m and a[pre] == b2[pre]:
                pre += 1
            suf = 0
            while suf < m - pre and a[len(a) - 1 - suf] == b2[len(b2) - 1 - suf]:
                suf += 1
            ca = {sha_b(ch) for _, ch in cas_store.Store.chunk_cdc(a, 512, 8192, 9)}
            reuse_bytes = 0
            new_bytes = len(b2)
            for _, ch in cas_store.Store.chunk_cdc(b2, 512, 8192, 9):
                if sha_b(ch) in ca:
                    reuse_bytes += len(ch)
            pairs.append({
                "path": p,
                "identical": False,
                "reuse_b_bytes_from_a": reuse_bytes / new_bytes if new_bytes else 0.0,
                "common_prefix_bytes": pre,
                "common_suffix_bytes": suf,
                "bytes_a": len(a),
                "bytes_b": new_bytes,
                "reused_bytes": reuse_bytes,
            })
    total_new = sum(p["bytes_b"] for p in pairs)
    total_reuse = sum(
        (p["bytes_b"] if p.get("identical") else p["reused_bytes"]) for p in pairs)
    return {
        "rewrite_pairs": len(pairs),
        "identical_pairs": sum(1 for p in pairs if p.get("identical")),
        "bytes_total_new_versions": total_new,
        "bytes_reusable_via_chunks": total_reuse,
        "version_byte_reuse_rate": total_reuse / total_new if total_new else 0.0,
        "pairs": pairs,
    }


def working_set_files():
    roots = [
        r"D:\eureka_agent\opencode\packages",
        r"D:\eureka_agent\modules",
    ]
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


def main():
    rows = load_events()
    writes = [(r["session"], r["input"].get("filePath", ""), r["input"].get("content", ""))
              for r in rows if r["tool"] == "write" and r["status"] == "completed"]
    edits = [(r["session"], r["input"].get("filePath", ""), r["input"].get("newString", ""))
             for r in rows if r["tool"] == "edit" and r["status"] == "completed"]
    # drop empty contents for dedup accounting (empty file is one shared blob)
    writes_ne = [x for x in writes if x[2] != ""]
    edits_ne = [x for x in edits if x[2] != ""]

    res = {"sample": SAMPLE, "rows": len(rows)}
    res["write_dedup"] = multiset_stats(writes)
    res["write_dedup_nonempty"] = multiset_stats(writes_ne)
    res["edit_new_dedup"] = multiset_stats(edits)
    res["edit_new_dedup_nonempty"] = multiset_stats(edits_ne)
    res["write_empty_count"] = len(writes) - len(writes_ne)
    res["write_unique_paths"] = len({p for _, p, _ in writes})
    res["write_rewrite_same_path"] = len(writes) - res["write_unique_paths"]
    rw = rewrite_version_dedup(rows)
    res["version_rewrite_dedup"] = rw
    res["version_rewrite_dedup"].pop("pairs", None)

    # chunk-level dedup on write content (both cas_store default and fine grid)
    ch_items = [(s, p, b(t)) for s, p, t in writes_ne]
    res["write_chunk_cas_default"] = chunk_stats(ch_items, 4096, 65536, 13)
    res["write_chunk_fine"] = chunk_stats(ch_items, 512, 8192, 9)
    e_items = [(s, p, b(t)) for s, p, t in edits_ne]
    res["edit_chunk_fine"] = chunk_stats(e_items, 512, 8192, 9)

    # working set file-level dedup + writes already present in working set
    check_deadline()
    ws = working_set_files()
    ws_hashes = {}
    ws_total = 0
    for p in ws:
        try:
            data = open(p, "rb").read()
        except OSError:
            continue
        ws_total += len(data)
        ws_hashes.setdefault(sha_b(data), len(data))
    ws_unique = sum(ws_hashes.values())
    # write content that already exists as a file in the working set
    hit_w = 0
    hit_bytes = 0
    for s, p, t in writes_ne:
        h = sha_b(b(t))
        if h in ws_hashes:
            hit_w += 1
            hit_bytes += ws_hashes[h]
    res["working_set"] = {
        "files": len(ws),
        "total_bytes": ws_total,
        "unique_blobs": len(ws_hashes),
        "unique_bytes": ws_unique,
        "file_dedup_rate_by_count": (1 - len(ws_hashes) / len(ws)) if ws else 0.0,
        "file_byte_saving": (1 - ws_unique / ws_total) if ws_total else 0.0,
        "write_content_already_in_ws": hit_w,
        "write_content_already_in_ws_bytes": hit_bytes,
        "write_content_already_in_ws_rate": (hit_w / len(writes_ne)) if writes_ne else 0.0,
    }

    # chunk-level dedup across the working set (sample cap to keep < deadline)
    check_deadline()
    cap_files = 1500
    chunk_ws = []
    ws_bytes_seen = 0
    for p in ws[:cap_files]:
        try:
            data = open(p, "rb").read()
        except OSError:
            continue
        ws_bytes_seen += len(data)
        for _, ch in cas_store.Store.chunk_cdc(data, 512, 8192, 9):
            chunk_ws.append(ch)
    uniq_chunks = {}
    for ch in chunk_ws:
        uniq_chunks.setdefault(sha_b(ch), len(ch))
    res["working_set_chunk"] = {
        "files_capped": min(cap_files, len(ws)),
        "bytes_seen": ws_bytes_seen,
        "total_chunks": len(chunk_ws),
        "unique_chunks": len(uniq_chunks),
        "unique_bytes": sum(uniq_chunks.values()),
        "chunk_byte_saving": (1 - sum(uniq_chunks.values()) / ws_bytes_seen) if ws_bytes_seen else 0.0,
        "params": {"min": 512, "max": 8192, "mask_bits": 9},
    }

    # projections (explicit assumptions; grade [推断])
    wr = res["write_dedup"]
    ws_ratio = res["working_set"]["file_byte_saving"]
    res["projection"] = {
        "grade": "[推断]",
        "basis": {
            "write_exact_byte_saving": wr["byte_saving"],
            "write_exact_dedup_rate": wr["dedup_rate_by_count"],
            "working_set_file_byte_saving": ws_ratio,
            "note": "exact content dedup on sampled tool writes is ~0; "
                    "the only recurring exact-dup source is duplicated files already "
                    "on disk (0.065% of bytes) and cross-instance shared base.",
        },
        "70k": {
            "scenario_A_observed_write_workload": {
                "unique_ratio": 1 - wr["byte_saving"],
                "byte_saving": wr["byte_saving"],
            },
            "scenario_B_shared_base_70k_from_dev": {
                "assumption": "70k files copied from existing dev tree; "
                              "file-level duplicate byte ratio = working-set measured %.4f%%"
                              % (ws_ratio * 100),
                "unique_ratio": 1 - ws_ratio,
                "byte_saving": ws_ratio,
            },
            "scenario_C_cross_instance_shared_cas": {
                "assumption": "N instances share one CAS; the common base tree is "
                              "stored once. With 2 instances and 70k identical files, "
                              "marginal dedup ~50% of total bytes.",
                "byte_saving": 0.5,
                "condition": "shared CAS + read-only common base + no divergent rewrites",
            },
        },
        "550k": {
            "scenario_A_observed_write_workload": {
                "unique_ratio": 1 - wr["byte_saving"],
                "byte_saving": wr["byte_saving"],
                "condition": "assumes dedup rate does not rise with N (conservative; "
                             "no evidence of large repeated write corpus)",
            },
            "scenario_C_cross_instance_shared_cas": {
                "assumption": "N=4 instances × 550k mostly overlapping trees; "
                              "marginal dedup up to 75% of total bytes",
                "byte_saving": 0.75,
                "condition": "shared CAS + common base + divergence limited",
            },
        },
    }

    res["wall_s"] = round(time.perf_counter() - T0, 2)
    out = os.path.join(HERE, "dedup_events.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
