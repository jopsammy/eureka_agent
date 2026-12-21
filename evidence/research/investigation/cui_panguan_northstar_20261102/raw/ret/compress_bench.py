"""M2-a: cold-compression benchmark on real text sampled read-only from the repo.

Codecs: gzip/zlib (1/6/9), lzma (preset 0/6), zstd (1/3/9/19 if available).
Also measures small-blob behaviour (4KB / 987B / 330B) where headers matter.
Writes: raw/ret/compress.json
"""
import gzip
import json
import lzma
import os
import statistics
import time
import zlib

try:
    import zstandard as zstd
    ZSTD_AVAILABLE = True
except Exception:
    zstd = None
    ZSTD_AVAILABLE = False

BASE = r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102"
OUT = os.path.join(BASE, "raw", "ret")
DEV = r"D:\eureka_agent"
EXCLUDE = {"node_modules", ".git", "test_reports", ".venv", "venv", "dist", "build",
           "__pycache__", ".next", "out", ".cache", ".idea", "coverage",
           ".turbo", "target", ".gradle"}
TEXT_EXT = {".ts", ".tsx", ".js", ".jsx", ".py", ".md", ".json", ".css", ".html",
            ".rs", ".go", ".yaml", ".yml", ".toml", ".txt", ".c", ".h", ".cpp",
            ".java", ".sh", ".ps1"}


def collect(limit=200, total_cap=8_000_000):
    files = []
    total = 0
    stack = [DEV]
    while stack and len(files) < limit:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if e.name not in EXCLUDE:
                                stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            if os.path.splitext(e.name)[1].lower() in TEXT_EXT:
                                sz = e.stat().st_size
                                if 512 <= sz <= 300_000 and total + sz <= total_cap:
                                    files.append(e.path)
                                    total += sz
                                    if len(files) >= limit:
                                        break
                    except OSError:
                        continue
        except OSError:
            continue
    return files


def bench(name, comp, decomp, blobs):
    total_in = sum(len(b) for b in blobs)
    outs = []
    t0 = time.perf_counter()
    for b in blobs:
        outs.append(comp(b))
    t_c = time.perf_counter() - t0
    total_out = sum(len(o) for o in outs)
    t0 = time.perf_counter()
    for o in outs:
        decomp(o)
    t_d = time.perf_counter() - t0
    return {
        "codec": name,
        "input_B": total_in,
        "output_B": total_out,
        "ratio": total_in / total_out if total_out else 0,
        "saving_pct": (1 - total_out / total_in) * 100 if total_in else 0,
        "compress_MBps": total_in / 1e6 / t_c,
        "decompress_MBps": total_in / 1e6 / t_d,
        "compress_s": t_c,
        "decompress_s": t_d,
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    files = collect()
    if len(files) < 100:
        raise RuntimeError("too few text files sampled: %d" % len(files))
    blobs = []
    with open(os.path.join(OUT, "compress_sample_list.txt"), "w", encoding="utf-8") as lf:
        for p in files:
            with open(p, "rb") as f:
                blobs.append(f.read())
            lf.write(p + "\n")
    total_in = sum(len(b) for b in blobs)

    codecs = []
    codecs.append(bench("zlib-1", lambda b: zlib.compress(b, 1), zlib.decompress, blobs))
    codecs.append(bench("gzip-6", lambda b: gzip.compress(b, 6), gzip.decompress, blobs))
    codecs.append(bench("gzip-9", lambda b: gzip.compress(b, 9), gzip.decompress, blobs))
    codecs.append(bench("lzma-0", lambda b: lzma.compress(b, preset=0), lzma.decompress, blobs))
    codecs.append(bench("lzma-6", lambda b: lzma.compress(b, preset=6), lzma.decompress, blobs))
    if ZSTD_AVAILABLE:
        for lvl in (1, 3, 9, 19):
            c = zstd.ZstdCompressor(level=lvl)
            d = zstd.ZstdDecompressor()
            codecs.append(bench("zstd-%d" % lvl, c.compress, d.decompress, blobs))

    # ---- small-blob behaviour (headers / expansion matter) ----
    sample = blobs[0][:4096]
    small = {
        "4096B": sample,
        "987B": sample[:987],
        "330B": sample[:330],
    }
    small_rows = {}
    for label, data in small.items():
        row = {}
        for name, comp, decomp in (
            ("zlib-6", lambda b: zlib.compress(b, 6), zlib.decompress),
            ("gzip-6", lambda b: gzip.compress(b, 6), gzip.decompress),
            ("lzma-0", lambda b: lzma.compress(b, preset=0), lzma.decompress),
        ):
            out = comp(data)
            row[name] = {"in": len(data), "out": len(out),
                         "ratio": len(data) / len(out),
                         "saving_pct": (1 - len(out) / len(data)) * 100}
        if ZSTD_AVAILABLE:
            c = zstd.ZstdCompressor(level=3)
            out = c.compress(data)
            row["zstd-3"] = {"in": len(data), "out": len(out),
                             "ratio": len(data) / len(out),
                             "saving_pct": (1 - len(out) / len(data)) * 100}
        small_rows[label] = row

    res = {
        "env": {"zstd_available": ZSTD_AVAILABLE,
                "zstd_version": getattr(zstd, "__version__", None) if ZSTD_AVAILABLE else None,
                "n_files": len(blobs), "total_in_B": total_in,
                "mean_file_B": statistics.fmean(len(b) for b in blobs),
                "median_file_B": statistics.median(len(b) for b in blobs)},
        "codecs": codecs,
        "small_blobs": small_rows,
        "self_check": {
            "n_files": len(blobs),
            "total_in_positive": total_in > 0,
            "all_codecs_produced_output": all(c["output_B"] > 0 for c in codecs),
        },
    }
    with open(os.path.join(OUT, "compress.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
