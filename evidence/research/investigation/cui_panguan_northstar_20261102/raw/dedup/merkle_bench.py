"""M2-b / merkle_bench.py

Measured Merkle/radix tree at 550k leaves: depth, proof bytes, proof
verification CPU, and tamper detection (proof must fail on a flipped leaf).

stdlib only. Emits raw/dedup/merkle.json.
"""
import hashlib
import json
import os
import random
import time

DEADLINE = 240.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline exceeded")


HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = 550000


def H(b):
    return hashlib.sha256(b).digest()


def build_binary(leaves):
    level = [H(x) for x in leaves]
    levels = [level]
    while len(level) > 1:
        check_deadline()
        if len(level) % 2:
            level = level + [level[-1]]
        nxt = [H(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(nxt)
        level = nxt
    return levels


def proof_binary(levels, idx):
    proof = []
    for lv in levels[:-1]:
        is_left = (idx % 2 == 0)
        sib = idx + 1 if is_left else idx - 1
        if sib >= len(lv):
            sib = idx
        proof.append((is_left, lv[sib]))
        idx //= 2
    return proof


def verify_binary(leaf_hash, proof, root):
    h = leaf_hash
    for is_left, sib in proof:
        h = H(h + sib) if is_left else H(sib + h)
    return h == root


def build_fanout(leaves, fanout=16):
    level = [H(x) for x in leaves]
    levels = [level]
    while len(level) > 1:
        check_deadline()
        nxt = []
        for i in range(0, len(level), fanout):
            group = level[i:i + fanout]
            nxt.append(H(b"".join(group)))
        levels.append(nxt)
        level = nxt
    return levels


def proof_fanout(levels, idx, fanout=16):
    proof = []
    for lv in levels[:-1]:
        base = (idx // fanout) * fanout
        end = min(base + fanout, len(lv))
        sibs = [lv[k] for k in range(base, end) if k != idx]
        proof.append((idx - base, sibs))
        idx //= fanout
    return proof


def verify_fanout(leaf_hash, proof, root, fanout=16):
    h = leaf_hash
    for pos, sibs in proof:
        group = sibs[:pos] + [h] + sibs[pos:]
        h = H(b"".join(group))
    return h == root


def main():
    rnd = random.Random(7)
    leaves = [hashlib.sha256(str(i).encode()).digest() for i in range(LEAVES)]
    check_deadline()

    t0 = time.perf_counter()
    bl = build_binary(leaves)
    t_bin_build = time.perf_counter() - t0
    broot = bl[-1][0]
    t0 = time.perf_counter()
    fl = build_fanout(leaves, 16)
    t_fan_build = time.perf_counter() - t0
    froot = fl[-1][0]

    # proof sizes / verify CPU
    samples = [rnd.randrange(LEAVES) for _ in range(200)]
    b_sizes, b_ok, b_time = [], 0, 0.0
    f_sizes, f_ok, f_time = [], 0, 0.0
    for idx in samples:
        check_deadline()
        lh = H(leaves[idx])
        p = proof_binary(bl, idx)
        b_sizes.append(sum(len(x[1]) for x in p))
        t0 = time.perf_counter()
        b_ok += 1 if verify_binary(lh, p, broot) else 0
        b_time += time.perf_counter() - t0
        p2 = proof_fanout(fl, idx, 16)
        f_sizes.append(sum(len(s) for _, ss in p2 for s in ss) + len(p2))
        t0 = time.perf_counter()
        f_ok += 1 if verify_fanout(lh, p2, froot, 16) else 0
        f_time += time.perf_counter() - t0

    # tamper: flip one leaf, proof for that leaf must fail on both trees
    victim = samples[0]
    bad = hashlib.sha256(b"tampered").digest()
    t_bin = verify_binary(H(bad), proof_binary(bl, victim), broot)
    t_fan = verify_fanout(H(bad), proof_fanout(fl, victim, 16), froot, 16)

    res = {
        "leaves": LEAVES,
        "binary": {
            "depth": len(bl) - 1,
            "root": broot.hex(),
            "build_s": round(t_bin_build, 2),
            "proof_bytes_mean": sum(b_sizes) / len(b_sizes),
            "verify_ok": b_ok,
            "verify_us_mean": b_time / len(samples) * 1e6,
        },
        "fanout16": {
            "depth": len(fl) - 1,
            "root": froot.hex(),
            "build_s": round(t_fan_build, 2),
            "proof_bytes_mean": sum(f_sizes) / len(f_sizes),
            "verify_ok": f_ok,
            "verify_us_mean": f_time / len(samples) * 1e6,
        },
        "tamper": {"binary_detected": not t_bin, "fanout16_detected": not t_fan},
        "note": "build time is the Python prototype; production uses a "
                "radix/persistent tree and never rebuilds the whole tree.",
        "wall_s": round(time.perf_counter() - T0, 2),
    }
    with open(os.path.join(HERE, "merkle.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
