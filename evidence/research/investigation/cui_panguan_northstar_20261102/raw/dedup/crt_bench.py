"""M2-b / crt_bench.py

CRT sharding of a 256-bit OID: correctness, space, CPU, and 1-erasure
reconstruction with a redundant modulus.

stdlib only. Emits raw/dedup/crt.json.
"""
import json
import os
import random
import time

DEADLINE = 120.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline exceeded")


HERE = os.path.dirname(os.path.abspath(__file__))


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def primes_near(bits, count):
    out = []
    x = (1 << bits) - 1
    while len(out) < count:
        if is_prime(x):
            out.append(x)
        x -= 2
    return out


def crt(residues, moduli):
    """Garner / iterative CRT. Returns v in [0, prod)."""
    v = residues[0]
    m = moduli[0]
    for r, p in zip(residues[1:], moduli[1:]):
        # v + m*t ≡ r (mod p) => t = (r-v) * m^-1 mod p
        t = ((r - v) % p) * pow(m % p, -1, p) % p
        v = v + m * t
        m *= p
    return v


def main():
    rnd = random.Random(42)
    moduli = primes_near(52, 6)  # 6 x 52-bit => 312-bit product
    prod = 1
    for p in moduli:
        prod *= p
    check_deadline()

    n = 20000
    oids = [rnd.getrandbits(256) for _ in range(n)]

    t0 = time.perf_counter()
    encoded = [[v % p for p in moduli] for v in oids]
    t_enc = (time.perf_counter() - t0) / n

    t0 = time.perf_counter()
    decoded = [crt(r, moduli) for r in encoded]
    t_dec = (time.perf_counter() - t0) / n

    ok = sum(1 for a, b in zip(oids, decoded) if a == b)
    in_range = sum(1 for v in decoded if v < (1 << 256))

    # 1-erasure reconstruction: drop one residue, use remaining 5 (product 260 bits)
    erasures = 5  # 0..4
    rec_ok = 0
    t0 = time.perf_counter()
    for v, r in zip(oids, encoded):
        drop = rnd.randrange(6)
        rr = [x for i, x in enumerate(r) if i != drop]
        mm = [x for i, x in enumerate(moduli) if i != drop]
        rec = crt(rr, mm)
        if rec == v:
            rec_ok += 1
    t_rec = (time.perf_counter() - t0) / n

    # space accounting
    bytes_per_residue_naive = (max(moduli).bit_length() + 7) // 8  # 7 bytes
    space_naive = 6 * bytes_per_residue_naive
    space_bitpacked = (6 * 52 + 7) // 8
    space_naive5 = 5 * bytes_per_residue_naive
    space_bitpacked5 = (5 * 52 + 7) // 8
    space_32 = 32

    res = {
        "moduli_bits": [p.bit_length() for p in moduli],
        "product_bits": prod.bit_length(),
        "n_trials": n,
        "correctness": {"decoded_equal": ok, "rate": ok / n},
        "reconstruction_1_erasure": {
            "decoded_equal": rec_ok,
            "rate": rec_ok / n,
            "condition": "any 5 of 6 residues (260-bit product >= 2^256)",
        },
        "cpu_us": {
            "encode": t_enc * 1e6,
            "decode": t_dec * 1e6,
            "decode_with_1_erasure": t_rec * 1e6,
        },
        "space_bytes": {
            "raw_oid_32": space_32,
            "naive_5x7B_no_redundancy": space_naive5,
            "naive_6x7B_1erasure": space_naive,
            "naive_overhead_pct": (space_naive / space_32 - 1) * 100,
            "bitpacked_5x52b_no_redundancy": space_bitpacked5,
            "bitpacked_6x52b": space_bitpacked,
            "bitpacked_overhead_pct": (space_bitpacked / space_32 - 1) * 100,
        },
        "applicability": {
            "verdict": "CRT does not compress a 256-bit OID: 5x52-bit already "
                       "needs 260 bits (+9.4% naive / +3.1% bitpacked, no "
                       "redundancy); 6 moduli add 1-erasure resilience at "
                       "+31.25% naive / +21.9% bitpacked. Use it for shard-local "
                       "verification / any-(k-1)-of-k reconstruction in a "
                       "distributed CAS, not as a storage saving.",
            "condition": "only pay off if each shard must independently verify "
                         "or reconstruct the OID without fetching all bytes.",
        },
        "wall_s": round(time.perf_counter() - T0, 2),
    }
    with open(os.path.join(HERE, "crt.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
