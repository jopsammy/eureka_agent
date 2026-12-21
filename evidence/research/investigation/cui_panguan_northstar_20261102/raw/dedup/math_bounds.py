"""M2-b / math_bounds.py

Closed-form, recomputable number-theoretic bounds:
  * birthday collision probability for 64/128/256-bit hashes at n=550k
  * Schwartz-Zippel bound for polynomial fingerprint equality
  * Merkle proof size / depth for 550k leaves at fanout 2/16/256
No heavy computation; every number is a formula evaluated exactly-ish.
Emits raw/dedup/math_bounds.json.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def birthday(n, bits):
    # P(collision) ~= 1 - exp(-n(n-1)/2^(bits+1)); -expm1 avoids cancellation
    x = n * (n - 1) / (2.0 ** (bits + 1))
    return -math.expm1(-x)


def sz(d_bits, q_bits, n_comparisons):
    per = 2.0 ** (d_bits - q_bits)
    return {"per_comparison": per, "union_bound": min(1.0, n_comparisons * per)}


def main():
    ns = [70000, 550000, 5000000]
    birthday_tbl = {}
    for n in ns:
        birthday_tbl[str(n)] = {str(bits): birthday(n, bits) for bits in (32, 64, 128, 256)}

    # polynomial fingerprint: degree d = max blob bytes (power of two)
    sz_tbl = {}
    for d_bits in (10, 16, 20, 24):  # 1KB / 64KB / 1MB / 16MB
        sz_tbl["d=2^%d" % d_bits] = {
            "64-bit": sz(d_bits, 64, 550000),
            "128-bit": sz(d_bits, 128, 550000),
            "256-bit": sz(d_bits, 256, 550000),
        }

    merkle = {}
    leaves = 550000
    for fanout in (2, 16, 256):
        depth = math.ceil(math.log(leaves, fanout))
        # proof needs fanout-1 sibling hashes per level (worst case)
        proof_bytes = depth * (fanout - 1) * 32
        # minimal proof (only one path) if pruned: still (fanout-1) per level
        merkle["fanout_%d" % fanout] = {
            "depth": depth,
            "max_nodes_at_leaf_level": fanout ** depth,
            "proof_bytes_worst_case": proof_bytes,
            "proof_hashes": depth * (fanout - 1),
        }
    # binary path-only proof is depth*32 bytes
    merkle["fanout_2"]["proof_bytes_path_only"] = 20 * 32

    res = {
        "birthday": birthday_tbl,
        "schwartz_zippel": sz_tbl,
        "merkle_550k": merkle,
        "formulas": {
            "birthday": "1-exp(-n(n-1)/2^(b+1))",
            "sz": "Pr[false equal] <= d/q, d=deg=blob_bytes, q=2^bits",
            "merkle_depth": "ceil(log_fanout(leaves))",
        },
        "notes": {
            "64bit": "64-bit fingerprint is NOT collision-safe for 550k under "
                     "an adversarial writer (union bound ~3e-8 at 1MB blobs); "
                     "fine for random non-adversarial content (~8e-9 birthday).",
            "128bit": "128-bit is safe for 550k (union bound << 1e-20).",
            "256bit": "256-bit (sha256) has negligible collision probability.",
        },
    }
    with open(os.path.join(HERE, "math_bounds.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
