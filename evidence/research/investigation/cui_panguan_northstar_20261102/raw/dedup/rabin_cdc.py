"""M2-b / rabin_cdc.py

Rabin fingerprint vs gear rolling-hash CDC vs fixed-size chunking:
boundary stability under 1-byte insert/delete, chunk reuse rate.

Reads real source files READ-ONLY; writes only raw/dedup/rabin_cdc.json.
stdlib only.
"""
import hashlib
import json
import os
import random
import statistics
import sys

sys.dont_write_bytecode = True
import time

DEADLINE = 240.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline exceeded")


HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.abspath(os.path.join(
    HERE, "..", "..", "..", "snapshot_algo_20261102", "raw", "core"))
sys.path.insert(0, CORE)
import cas_store  # noqa: E402

# CRC-64-ECMA polynomial: x^64 + x^4 + x^3 + x + 1 (implicit x^64 bit)
POLY_FULL = 0x142F0E1EBA9EA3693
POLY = POLY_FULL & ((1 << 64) - 1)
MASK64 = (1 << 64) - 1


def gf_mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a >> 64:
            a ^= POLY_FULL
    return r & MASK64


def mod_p(v):
    # v < 2^72 -> v mod POLY over GF(2)[x]
    for i in range(71, 63, -1):
        if (v >> i) & 1:
            v ^= POLY_FULL << (i - 64)
    return v & MASK64


class Rabin:
    def __init__(self, window=64):
        self.window = window
        self.pow = 1
        x = 2  # polynomial 'x'
        e = 8 * window
        while e:
            if e & 1:
                self.pow = gf_mul(self.pow, x)
            x = gf_mul(x, x)
            e >>= 1
        self.rem = [gf_mul(o, self.pow) for o in range(256)]

    def chunk(self, data, min_size=512, max_size=8192, mask_bits=9):
        mask = (1 << mask_bits) - 1
        n = len(data)
        out = []
        i = 0
        while i < n:
            end_lim = min(i + max_size, n)
            start = i
            f = 0
            j = i
            while j < end_lim:
                # rolling over the last `window` bytes: incorporate data[j],
                # then cancel data[j-window] (which just fell out)
                f = mod_p((f << 8) | data[j])
                if j - start >= self.window:
                    f = (f ^ self.rem[data[j - self.window]]) & MASK64
                j += 1
                if j - start >= min_size and (f & mask) == 0:
                    break
            out.append((start, data[start:j]))
            i = j
        return out


def fixed_chunk(data, size=4096):
    return [(i, data[i:i + size]) for i in range(0, len(data), size)]


def chunk_hashes(chunks):
    out = {}
    for _, ch in chunks:
        out.setdefault(hashlib.sha256(ch).digest(), len(ch))
    return out


def boundary_set(chunks):
    return {off for off, _ in chunks[1:]}


def mutate(data, pos, op, byte=ord("Q")):
    if op == "insert":
        return data[:pos] + bytes([byte]) + data[pos:], 1
    return data[:pos] + data[pos + 1:], -1


def evaluate(data, pos, op, chunker, min_s=512, max_s=8192):
    mut, d = mutate(data, pos, op)
    c0 = chunker(data)
    c1 = chunker(mut)
    b0 = {off for off, _ in c0[1:]}
    b1 = {off for off, _ in c1[1:]}
    # map original boundary offsets through the shift d
    mapped = {b + d for b in b0 if b > pos}
    stable = mapped & b1
    denom = len(mapped)
    stab = len(stable) / denom if denom else 0.0
    h0 = chunk_hashes(c0)
    h1 = chunk_hashes(c1)
    common = set(h0) & set(h1)
    total0 = sum(h0.values())
    reuse = sum(h0[h] for h in common) / total0 if total0 else 0.0
    return {
        "boundary_stability": stab,
        "chunk_reuse_bytes": reuse,
        "n_chunks": len(c0),
    }


def main():
    root = r"D:\eureka_agent\opencode\packages\opencode\src"
    files = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [x for x in dn if x not in ("node_modules", ".git", "dist")]
        for f in fn:
            if f.endswith((".ts", ".tsx")):
                p = os.path.join(dp, f)
                sz = os.path.getsize(p)
                if 2048 <= sz <= 65536:
                    files.append(p)
    files.sort()
    rnd = random.Random(2026)
    rnd.shuffle(files)
    files = files[:40]
    rabin = Rabin(window=64)

    def rabin_chunker9(d):
        return rabin.chunk(d, 512, 8192, 9)

    def rabin_chunker8(d):
        return rabin.chunk(d, 512, 8192, 8)

    def gear_chunker(d):
        return cas_store.Store.chunk_cdc(d, 512, 8192, 9)

    def gear_cas_default(d):
        return cas_store.Store.chunk_cdc(d, 4096, 65536, 13)

    def rabin_cas_default(d):
        return rabin.chunk(d, 4096, 65536, 13)

    def fixed_chunker(d):
        return fixed_chunk(d, 4096)

    variants = {
        "rabin_rho9_512_8192": rabin_chunker9,
        "rabin_rho8_512_8192": rabin_chunker8,
        "gear_rho9_512_8192": gear_chunker,
        "rabin_cas_default_4k_64k_rho13": rabin_cas_default,
        "gear_cas_default_4k_64k_rho13": gear_cas_default,
        "fixed_4096": fixed_chunker,
    }
    res = {"files": len(files), "variants": {}}
    for name, chunker in variants.items():
        stabs, reuses, nch = [], [], []
        bytes_per_chunk = []
        for p in files:
            check_deadline()
            data = open(p, "rb").read()
            base = chunker(data)
            bytes_per_chunk.append(len(data) / max(1, len(base)))
            for op in ("insert", "delete"):
                for _ in range(3):
                    pos = rnd.randrange(len(data) // 4, 3 * len(data) // 4)
                    m = evaluate(data, pos, op, chunker)
                    stabs.append(m["boundary_stability"])
                    reuses.append(m["chunk_reuse_bytes"])
                    nch.append(m["n_chunks"])
        res["variants"][name] = {
            "runs": len(stabs),
            "boundary_stability_mean": statistics.mean(stabs),
            "boundary_stability_p05": sorted(stabs)[max(0, int(0.05 * len(stabs)) - 1)],
            "chunk_reuse_mean": statistics.mean(reuses),
            "chunk_reuse_min": min(reuses),
            "n_chunks_mean": statistics.mean(nch),
            "bytes_per_chunk_mean": statistics.mean(bytes_per_chunk),
        }
    res["params"] = {"min": 512, "max": 8192, "mask_bits": 9, "window": 64}
    res["wall_s"] = round(time.perf_counter() - T0, 2)
    with open(os.path.join(HERE, "rabin_cdc.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
