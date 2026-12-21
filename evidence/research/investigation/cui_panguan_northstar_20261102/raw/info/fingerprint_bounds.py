"""M2-c: fingerprint / collision / Merkle-proof information-theoretic bounds.
Pure math; deadline 30s; stdlib only. Writes raw/info/fingerprint.json.
"""
import json, os, math, time
T0 = time.time()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fingerprint.json")

def birthday_union(n, bits):
    return n * (n - 1) / 2 / (2 ** bits)

def birthday_exact(n, bits):
    return 1.0 - math.exp(-n * (n - 1) / (2.0 ** (bits + 1)))

out = {"leaf": "M2-c", "generated": time.strftime("%Y-%m-%d %H:%M:%S")}
# n scenarios: 550k files; 1e6 (files + 90d changes); 1e9 (long-lived blob universe)
ns = {"550k_files": 550_000, "1e6_blobs_90d": 1_000_000, "1e9_lifetime_blobs": 1_000_000_000}
coll = {}
for name, n in ns.items():
    row = {}
    for bits in (256, 128, 64):
        row[f"{bits}bit"] = {
            "union_bound": birthday_union(n, bits),
            "exact": birthday_exact(n, bits),
            "log10": round(math.log10(birthday_union(n, bits)) if birthday_union(n, bits) > 0 else -999, 3)}
    coll[name] = row
out["collision"] = coll

# adversarial cost (birthday attack / second-preimage)
out["adversarial"] = {
    "second_preimage_ops": {"256bit": 2**256, "128bit": 2**128, "64bit": 2**64},
    "birthday_ops": {"256bit": 2**128, "128bit": 2**64, "64bit": 2**32},
    "note": "an agent that writes content can choose it; 128-bit birthday = 2^64 ops. "
            "At ~1e18-1e21 SHA-256/s (Bitcoin-scale ASIC) 2^64 = 18 ms - 18 s. "
            "256-bit birthday = 2^128 ~ 3e38 ops, infeasible."}

# Merkle / radix proof sizes
def depth(n, fan):
    return math.ceil(math.log(n, fan)) if n > 1 else 1
merkle = {}
for n in (70_000, 550_000, 14_600_000):
    row = {}
    for fan in (2, 16, 256):
        d = depth(n, fan)
        row[f"radix{fan}"] = {"depth": d, "proof_bytes_32B": d * 32,
                              "node_fanout_pointers": fan}
    merkle[str(n)] = row
out["merkle_proof"] = merkle
out["merkle_note"] = ("node = 32B oid per child; radix16 keeps depth log16(N) "
                      "(550k -> 5 levels, 160B proof) while radix2 needs 20 levels (640B). "
                      "radix256 shrinks proof but 256*32B=8KB per node -> read amplification.")
out["elapsed_s"] = round(time.time() - T0, 3)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK", OUT)
print("550k 256bit union", coll["550k_files"]["256bit"]["union_bound"])
print("550k 128bit union", coll["550k_files"]["128bit"]["union_bound"])
print("merkle 550k", merkle[str(550_000)])
