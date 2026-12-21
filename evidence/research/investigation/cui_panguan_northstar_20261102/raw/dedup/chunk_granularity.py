"""M2-b / chunk_granularity.py

Chunk-level dedup vs chunk granularity on the real 4,199-file working set
(opencode/packages/*/src + modules). Reports unique chunk bytes, chunk count,
index overhead and NET saving, so the "dedup lower bound" is not mistaken for
a free lunch.

READ-ONLY on sources; emits raw/dedup/chunk_granularity.json. stdlib only.
"""
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
import time

DEADLINE = 280.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline exceeded")


HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.abspath(os.path.join(
    HERE, "..", "..", "..", "snapshot_algo_20261102", "raw", "core"))
sys.path.insert(0, CORE)
import cas_store  # noqa: E402

ROOTS = [r"D:\eureka_agent\opencode\packages", r"D:\eureka_agent\modules"]
SKIP = {"node_modules", ".git", "dist", "build", "__pycache__", ".venv"}
EXTS = (".ts", ".tsx", ".py", ".json", ".md", ".js", ".css")
INDEX_BYTES_PER_CHUNK = 48  # 32B hash + 16B offset/len (rough)


def files():
    out = []
    for root in ROOTS:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in SKIP]
            for f in fn:
                if f.endswith(EXTS):
                    out.append(os.path.join(dp, f))
    return out


def main():
    fs = files()
    datas = []
    total = 0
    for p in fs:
        try:
            d = open(p, "rb").read()
        except OSError:
            continue
        datas.append(d)
        total += len(d)
    configs = [
        (4096, 65536, 13),
        (2048, 32768, 11),
        (1024, 16384, 10),
        (512, 8192, 9),
        (256, 4096, 8),
        (128, 2048, 7),
    ]
    rows = []
    for (mn, mx, mb) in configs:
        check_deadline()
        t0 = time.perf_counter()
        uniq = {}
        nchunks = 0
        for d in datas:
            for _, ch in cas_store.Store.chunk_cdc(d, mn, mx, mb):
                nchunks += 1
                uniq.setdefault(hashlib.sha256(ch).digest(), len(ch))
        unique_bytes = sum(uniq.values())
        index_overhead = len(uniq) * INDEX_BYTES_PER_CHUNK
        stored = unique_bytes + index_overhead
        gross_saving = 1 - unique_bytes / total if total else 0
        net_saving = 1 - stored / total if total else 0
        rows.append({
            "params": {"min": mn, "max": mx, "mask_bits": mb},
            "avg_chunk_bytes": total / nchunks if nchunks else 0,
            "total_chunks": nchunks,
            "unique_chunks": len(uniq),
            "unique_chunk_bytes": unique_bytes,
            "gross_saving": gross_saving,
            "index_overhead_bytes": index_overhead,
            "stored_with_index_bytes": stored,
            "net_saving": net_saving,
            "wall_s": round(time.perf_counter() - t0, 1),
        })
    res = {
        "files": len(datas),
        "total_bytes": total,
        "index_bytes_per_chunk": INDEX_BYTES_PER_CHUNK,
        "configs": rows,
        "note": "gross_saving counts unique chunk bytes only; net_saving also "
                "charges a 48B index entry per unique chunk. Finer chunking "
                "raises gross dedup but the index cost grows with chunk count.",
        "wall_s": round(time.perf_counter() - T0, 2),
    }
    with open(os.path.join(HERE, "chunk_granularity.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
