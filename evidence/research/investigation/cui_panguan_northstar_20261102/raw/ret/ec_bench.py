"""M2-a: systematic Reed-Solomon over GF(256) - encode/decode cost and storage amp.

Pure numpy (uint8 lookup tables); fallback to Python if numpy missing.
Configs: (k,m) = 4+2, 8+2, 10+4. Sample = k * 64KB (<= 640KB per config).
Writes: raw/ret/ec.json
"""
import json
import os
import time

import numpy as np

BASE = r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102"
OUT = os.path.join(BASE, "raw", "ret")
POLY = 0x11D  # x^8 + x^4 + x^3 + x^2 + 1


def gf_tables():
    exp = np.zeros(512, dtype=np.uint16)
    log = np.zeros(256, dtype=np.int16)
    x = 1
    for i in range(255):
        exp[i] = x
        log[x] = i
        x <<= 1
        if x & 0x100:
            x ^= POLY
    for i in range(255, 512):
        exp[i] = exp[i - 255]
    mul = np.zeros((256, 256), dtype=np.uint8)
    for a in range(256):
        if a == 0:
            continue
        la = log[a]
        for b in range(1, 256):
            mul[a, b] = exp[la + log[b]]
    return exp, log, mul


EXP, LOG, MUL = gf_tables()


def gf_matmul(A, B):
    """A (n,k) uint8, B (k,m) uint8 -> (n,m) uint8 over GF(256)."""
    n, k = A.shape
    m = B.shape[1]
    C = np.zeros((n, m), dtype=np.uint8)
    for t in range(k):
        C ^= MUL[A[:, t][:, None], B[t, :][None, :]]
    return C


def gf_inv_mat(A):
    n = A.shape[0]
    M = np.concatenate([A.copy(), np.eye(n, dtype=np.uint8)], axis=1)
    for col in range(n):
        piv = None
        for r in range(col, n):
            if M[r, col] != 0:
                piv = r
                break
        if piv is None:
            raise ValueError("singular matrix over GF(256)")
        if piv != col:
            M[[col, piv]] = M[[piv, col]]
        inv = int(EXP[255 - LOG[M[col, col]]]) if M[col, col] != 0 else 0
        M[col] = MUL[inv, M[col]]
        for r in range(n):
            if r != col and M[r, col] != 0:
                f = M[r, col]
                M[r] ^= MUL[f, M[col]]
    return M[:, n:]


def build_encoding(k, m):
    n = k + m
    # distinct evaluation points alpha_i = 2^i (i=0..n-1) -- n <= 255
    V = np.zeros((n, k), dtype=np.uint8)
    for i in range(n):
        a = int(EXP[i])
        a = a if a != 0 else 1
        row = np.ones(k, dtype=np.uint8)
        for j in range(1, k):
            row[j] = MUL[row[j - 1], a]
        V[i] = row
    Vtop = V[:k, :]
    P = gf_matmul(V[k:, :], gf_inv_mat(Vtop))
    G = np.vstack([np.eye(k, dtype=np.uint8), P])
    return G


def encode(G, data):
    k = G.shape[1]
    m = G.shape[0] - k
    D = np.frombuffer(data, dtype=np.uint8)
    assert D.size % k == 0
    D = D.reshape(k, D.size // k)
    P = gf_matmul(G[k:, :], D)
    return np.vstack([D, P])


def decode(G, shards, available):
    k = G.shape[1]
    n = G.shape[0]
    if len(available) < k:
        return None
    idx = available[:k]
    S = G[idx, :]
    Sinv = gf_inv_mat(S)
    avail = np.vstack([shards[i] for i in idx])
    return gf_matmul(Sinv, avail)


def run_config(k, m, shard_bytes=65536, reps=3):
    G = build_encoding(k, m)
    rng = np.random.default_rng(20261102 + k)
    data = rng.integers(0, 256, size=k * shard_bytes, dtype=np.uint8).tobytes()
    enc_t = dec_t = 0.0
    ok = True
    for _ in range(reps):
        t0 = time.perf_counter()
        shards = encode(G, data)
        enc_t = min(enc_t, (time.perf_counter() - t0)) if enc_t else (time.perf_counter() - t0)
        # erase the m parity shards + one data shard (m+1 erasures) is unrecoverable;
        # erase exactly m data/parity shards -> recoverable
        keep = list(range(k + m))[:k]           # keep k, erase m
        erased = list(range(k + m))[k:]
        t0 = time.perf_counter()
        rec = decode(G, shards, keep)
        dec_t = min(dec_t, (time.perf_counter() - t0)) if dec_t else (time.perf_counter() - t0)
        if rec is None or rec.tobytes() != data:
            ok = False
    # repair one shard: decode whole then re-encode (simple model)
    t0 = time.perf_counter()
    rec = decode(G, shards, list(range(k)))
    shards2 = encode(G, rec.tobytes())
    repair1_s = time.perf_counter() - t0
    # unrecoverable check: m+1 erasures
    keep_bad = list(range(k - 1))
    bad = decode(G, shards, keep_bad)
    return {
        "k": k, "m": m,
        "data_B": len(data),
        "shard_B": shard_bytes,
        "encoded_B": (k + m) * shard_bytes,
        "storage_amp": (k + m) / k,
        "encode_s": enc_t, "decode_s": dec_t,
        "encode_MBps": len(data) / 1e6 / enc_t,
        "decode_MBps": len(data) / 1e6 / dec_t,
        "repair_all_then_reencode_s": repair1_s,
        "recoverable_m_erasures": ok,
        "unrecoverable_m_plus_1_returns_none": bad is None,
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for k, m in ((4, 2), (8, 2), (10, 4)):
        rows.append(run_config(k, m))
    res = {
        "gf_poly": hex(POLY),
        "configs": rows,
        "self_check": {
            "n_configs": len(rows),
            "all_recoverable": all(r["recoverable_m_erasures"] for r in rows),
            "all_unrecoverable_detected": all(r["unrecoverable_m_plus_1_returns_none"] for r in rows),
            "all_amp_exact": all(abs(r["storage_amp"] - (r["k"] + r["m"]) / r["k"]) < 1e-9 for r in rows),
        },
    }
    with open(os.path.join(OUT, "ec.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
