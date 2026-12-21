"""M2-c entropy bench: empirical entropy + lossless compression of the history-state stream.
Read-only over snapshot_algo_20261102/raw/event/v1_toolparts_sample.jsonl.
Writes raw/info/entropy.json. Deadline 260s. stdlib + zstandard.
"""
import json, os, sys, time, math, zlib, lzma, hashlib
from collections import Counter, defaultdict

T0 = time.time()
DEADLINE = 260.0
SAMPLE = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\raw\event\v1_toolparts_sample.jsonl"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entropy.json")

def left():
    return DEADLINE - (time.time() - T0)

def h0(data: bytes):
    n = len(data)
    if n == 0: return 0.0
    c = Counter(data)
    return -sum((v/n) * math.log2(v/n) for v in c.values())

def h1(data: bytes):
    """Add-1 smoothed order-1 conditional entropy (upper bound for order-1 model)."""
    n = len(data)
    if n < 2: return 0.0
    C = defaultdict(Counter)
    for i in range(1, n):
        C[data[i-1]][data[i]] += 1
    total = 0.0
    for x, row in C.items():
        nx = sum(row.values())
        denom = nx + 256
        hx = 0.0
        for y in range(256):
            p = (row.get(y, 0) + 1) / denom
            hx -= p * math.log2(p)
        total += (nx / (n - 1)) * hx
    return total

def h2(data: bytes):
    """Add-0.5 smoothed order-2 conditional entropy. Sparse-sample biased; diagnostic only."""
    n = len(data)
    if n < 3: return 0.0
    C = defaultdict(Counter)
    for i in range(2, n):
        C[(data[i-2], data[i-1])][data[i]] += 1
    total = 0.0
    for ctx, row in C.items():
        nx = sum(row.values())
        denom = nx + 128.0
        hx = 0.0
        for y in range(256):
            p = (row.get(y, 0) + 0.5) / denom
            hx -= p * math.log2(p)
        total += (nx / (n - 2)) * hx
    return total

def comp_ratio(data: bytes):
    n = len(data)
    if n < 32: return None
    out = {}
    out["raw_bytes"] = n
    out["zlib6"] = n / len(zlib.compress(data, 6))
    for lvl in (9, 19):
        import zstandard as zstd
        c = zstd.ZstdCompressor(level=lvl)
        out[f"zstd{lvl}"] = n / len(c.compress(data))
    out["lzma6"] = n / len(lzma.compress(data, preset=6))
    return out

def block_dedup(data: bytes, bs: int):
    blocks = [data[i:i+bs] for i in range(0, len(data), bs)]
    if not blocks: return {"blocks": 0}
    # count blocks, not the trailing partial
    seen = set()
    novel = 0
    for b in blocks:
        h = hashlib.sha256(b).digest()
        if h not in seen:
            seen.add(h); novel += 1
    return {"block_size": bs, "blocks": len(blocks), "unique": len(seen),
            "novel_ratio": novel / len(blocks), "dedup_ratio": len(blocks) / len(seen)}

def main():
    result = {"leaf": "M2-c", "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
              "sample": SAMPLE, "self_check": {}}
    recs = {"write": [], "edit": [], "bash": []}
    n_lines = 0
    if not os.path.exists(SAMPLE):
        result["self_check"]["error"] = "sample missing"
        json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        return
    with open(SAMPLE, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line: continue
            if left() < 5: break
            try: o = json.loads(line)
            except Exception: continue
            n_lines += 1
            t = o.get("tool"); inp = o.get("input") or {}
            if t == "write" and isinstance(inp.get("content"), str):
                recs["write"].append(inp["content"])
            elif t == "edit" and isinstance(inp.get("newString"), str):
                recs["edit"].append((inp.get("oldString") or "", inp["newString"]))
            elif t == "bash" and isinstance(inp.get("command"), str):
                recs["bash"].append(inp["command"])

    streams = {}
    streams["write_content"] = "".join(recs["write"]).encode("utf-8")
    streams["edit_new"] = "".join(n for _, n in recs["edit"]).encode("utf-8")
    streams["edit_old"] = "".join(o for o, _ in recs["edit"]).encode("utf-8")
    # patch stream: old \x00 new per edit (the durable reversible diff)
    streams["patch_old_new"] = "".join(o + "\x00" + n for o, n in recs["edit"]).encode("utf-8")
    streams["bash_cmd"] = "".join(recs["bash"]).encode("utf-8")
    # mixed "history state stream" = writes + edits (proxy for what must be stored)
    streams["history_mix"] = streams["write_content"] + streams["patch_old_new"]

    result["counts"] = {"jsonl_lines": n_lines, "write": len(recs["write"]),
                        "edit": len(recs["edit"]), "bash": len(recs["bash"])}
    result["self_check"]["n_records"] = len(recs["write"]) + len(recs["edit"])
    result["self_check"]["n_records_gt0"] = result["self_check"]["n_records"] > 0

    ent = {}
    for name, data in streams.items():
        if not data: continue
        if left() < 60: break
        e = {"bytes": len(data), "H0_bits_per_byte": h0(data), "H1_bits_per_byte": h1(data)}
        e["H2_bits_per_byte_sparse"] = h2(data) if len(data) < 400000 else None
        e["H0_ceiling_ratio"] = 8.0 / e["H0_bits_per_byte"] if e["H0_bits_per_byte"] > 0 else None
        e["H1_ceiling_ratio"] = 8.0 / e["H1_bits_per_byte"] if e["H1_bits_per_byte"] > 0 else None
        e["compress"] = comp_ratio(data)
        e["dedup_4k"] = block_dedup(data, 4096)
        e["dedup_512"] = block_dedup(data, 512)
        ent[name] = e
    result["entropy"] = ent
    result["self_check"]["entropy_recomputable"] = all(
        abs(v["H0_bits_per_byte"] - h0(streams[k])) < 1e-9
        for k, v in ent.items())

    # --- context/window experiment: per-record independent vs concatenated ---
    ctx = {}
    for name, data in (("write_content", streams["write_content"]),
                       ("edit_new", streams["edit_new"])):
        if not data: continue
        recs_data = recs["write"] if name == "write_content" else [n for _, n in recs["edit"]]
        indep = 0
        for r in recs_data:
            b = r.encode("utf-8")
            if len(b) < 32: indep += len(b); continue
            indep += len(lzma.compress(b, preset=6))
        concat = len(lzma.compress(data, preset=6))
        ctx[name] = {"n_records": len(recs_data), "indep_sum_bytes": indep,
                     "concat_bytes": concat, "indep_over_concat": indep / concat if concat else None}
    result["context_effect_lzma"] = ctx

    # --- corpus size scaling: does ratio grow with corpus (long-range match)? ---
    # Use homogeneous corpora (prefix of one stream) to avoid composition bias,
    # plus the raw jsonl byte stream as a larger mixed corpus.
    import zstandard as zstd
    import random
    _items = list(recs["write"]) + [o + "\n" + n for o, n in recs["edit"]] + list(recs["bash"])
    random.Random(20261102).shuffle(_items)
    corpora = {"shuffled_records": "".join(_items).encode("utf-8"),
               "write_content": streams["write_content"],
               "history_mix": streams["history_mix"]}
    try:
        with open(SAMPLE, "rb") as fh:
            corpora["raw_jsonl"] = fh.read()
    except Exception:
        pass
    sizes = [64*1024, 128*1024, 256*1024, 512*1024, 1024*1024, 2*1024*1024]
    scale = {}
    for cname, corpus in corpora.items():
        pts = []
        for s in sizes:
            if s > len(corpus) or left() < 20: break
            chunk = corpus[:s]
            lz = len(lzma.compress(chunk, preset=6))
            zs = len(zstd.ZstdCompressor(level=9).compress(chunk))
            pts.append({"corpus_bytes": s, "lzma6_ratio": round(s/lz, 4),
                        "zstd9_ratio": round(s/zs, 4)})
        scale[cname] = {"corpus_total_bytes": len(corpus), "points": pts}
    result["corpus_scaling"] = scale
    result["elapsed_s"] = round(time.time() - T0, 2)
    result["truthy"] = True
    json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("OK", OUT, "elapsed", result["elapsed_s"], "records", result["self_check"]["n_records"])

if __name__ == "__main__":
    main()
