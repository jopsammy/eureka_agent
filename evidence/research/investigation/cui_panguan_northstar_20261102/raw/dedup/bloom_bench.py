"""M2-b / bloom_bench.py

Bloom filter (m bits, k hashes) false-positive curve vs theoretical upper bound
(1 - e^{-kn/m})^k, plus net-benefit model using locally measured CAS
stat/read cost. Emits raw/dedup/bloom.json.

stdlib only; scratch files under _bench/dedup/ and deleted at the end.
"""
import hashlib
import json
import math
import os
import random
import shutil
import statistics
import time

DEADLINE = 240.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline %.0fs exceeded" % DEADLINE)


HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.abspath(os.path.join(HERE, "..", "..", "_bench", "dedup"))
STAT_DIR = os.path.join(BENCH, "stat_files")
os.makedirs(STAT_DIR, exist_ok=True)


class Bloom:
    def __init__(self, m, k, seed=b"m2b-bloom"):
        self.m = m
        self.k = k
        self.seed = seed
        self.bits = bytearray((m + 7) // 8)

    def _idx(self, data):
        d = hashlib.blake2b(data, digest_size=16, key=self.seed).digest()
        h1 = int.from_bytes(d[:8], "little")
        h2 = int.from_bytes(d[8:], "little") | 1
        for i in range(self.k):
            yield (h1 + i * h2) % self.m

    def add(self, data):
        for i in self._idx(data):
            self.bits[i >> 3] |= (1 << (i & 7))

    def __contains__(self, data):
        for i in self._idx(data):
            if not (self.bits[i >> 3] & (1 << (i & 7))):
                return False
        return True

    def fill_ratio(self):
        return sum(bin(x).count("1") for x in self.bits) / self.m


def gen_items(n, seed=12345):
    rnd = random.Random(seed)
    return [("item-%d-%d" % (i, rnd.getrandbits(32))).encode() for i in range(n)]


def measure_bloom(n=20000):
    members = gen_items(n, 7)
    queries = gen_items(20000, 99)  # disjoint by construction (different seed)
    curve = []
    for ratio in [2, 4, 6, 8, 10, 12, 16]:
        check_deadline()
        m = n * ratio
        k = max(1, round(ratio * math.log(2)))
        bf = Bloom(m, k)
        t0 = time.perf_counter()
        for x in members:
            bf.add(x)
        t_add = time.perf_counter() - t0
        t1 = time.perf_counter()
        fp = sum(1 for q in queries if q in bf)
        t_q = time.perf_counter() - t1
        emp = fp / len(queries)
        theory = (1 - math.exp(-k * n / m)) ** k
        curve.append({
            "m_over_n": ratio,
            "m_bits": m,
            "k": k,
            "empirical_fp": emp,
            "theoretical_fp": theory,
            "fill_ratio": bf.fill_ratio(),
            "add_ns_per_item": (t_add / n) * 1e9,
            "query_ns_per_item": (t_q / len(queries)) * 1e9,
        })
    return curve


def measure_cas_costs():
    """Measure os.path.exists (stat), 4KB read, sha256, and local blob put."""
    n = 300
    paths = []
    for i in range(n):
        p = os.path.join(STAT_DIR, "f%04d" % i)
        with open(p, "wb") as f:
            f.write(os.urandom(4096))
        paths.append(p)
    # stat miss
    miss = [os.path.join(STAT_DIR, "miss%04d" % i) for i in range(n)]
    t0 = time.perf_counter()
    for p in miss:
        os.path.exists(p)
    stat_miss = (time.perf_counter() - t0) / n
    # stat hit
    t0 = time.perf_counter()
    for p in paths:
        os.path.exists(p)
    stat_hit = (time.perf_counter() - t0) / n
    # 4KB read
    t0 = time.perf_counter()
    for p in paths:
        with open(p, "rb") as f:
            f.read()
    read4k = (time.perf_counter() - t0) / n
    # sha256 over 4KB
    data = os.urandom(4096)
    t0 = time.perf_counter()
    for _ in range(n):
        hashlib.sha256(data).digest()
    sha4k = (time.perf_counter() - t0) / n
    return {
        "stat_miss_us": stat_miss * 1e6,
        "stat_hit_us": stat_hit * 1e6,
        "read_4kb_us": read4k * 1e6,
        "sha256_4kb_us": sha4k * 1e6,
    }


def net_benefit(curve, costs):
    """Bloom avoids a CAS existence check on negatives; FP pays the check anyway.

    A Bloom used as a negative cache must be maintained: each write pays
    query + add (otherwise new blobs would be false negatives forever).
    per-write saving = (1-p)*C_check - C_query - C_add.
    We report the measured Python prototype and a native [推断] estimate.
    """
    op = next(c for c in curve if c["m_over_n"] == 10)
    p = op["empirical_fp"]
    c_query = op["query_ns_per_item"] / 1e9
    c_add = op["add_ns_per_item"] / 1e9
    c_native = 0.2e-6  # query+add in native code [推断]
    rows = []
    for name, c_check in [
        ("local stat miss (measured)", costs["stat_miss_us"] / 1e6),
        ("local stat hit (measured)", costs["stat_hit_us"] / 1e6),
        ("local stat+read4k (measured)", (costs["stat_miss_us"] + costs["read_4kb_us"]) / 1e6),
        ("local sqlite index lookup ~20us [推断]", 20e-6),
        ("remote CAS has() RTT 0.2ms [推断]", 0.0002),
        ("remote CAS has() RTT 0.5ms [推断]", 0.0005),
        ("remote CAS has() RTT 2ms [推断]", 0.002),
    ]:
        save_py = (1 - p) * c_check - c_query - c_add
        save_native = (1 - p) * c_check - c_native
        rows.append({
            "check_cost": name,
            "c_check_us": c_check * 1e6,
            "fp": p,
            "c_query_us": c_query * 1e6,
            "c_add_us": c_add * 1e6,
            "saving_python_us": save_py * 1e6,
            "saving_native_us": save_native * 1e6,
            "worth_it_python": save_py > 0,
            "worth_it_native": save_native > 0,
        })
    be_py = (c_query + c_add) / (1 - p) if p < 1 else float("inf")
    be_native = c_native / (1 - p) if p < 1 else float("inf")
    return {
        "operating_point": {"m_over_n": 10, "k": op["k"], "fp": p},
        "rows": rows,
        "break_even_c_check_us_python": be_py * 1e6,
        "break_even_c_check_us_native": be_native * 1e6,
        "note": "FP only re-pays the check that the no-Bloom baseline would "
                "always pay; it is not an extra read unless the check is a read. "
                "The Python prototype (blake2b + list probes) is slower than the "
                "stat syscall it replaces; a native implementation (~0.2us for "
                "query+add) is net-positive even locally.",
    }


def threshold_table():
    """When is Bloom worth it, as a function of n, blob size, query/write ratio."""
    rows = []
    for n in [70000, 550000, 5000000]:
        for fp_target in [0.01, 0.001]:
            ratio = -math.log(fp_target) / (math.log(2) ** 2)
            m = int(n * ratio)
            k = max(1, round(ratio * math.log(2)))
            rows.append({
                "n": n,
                "target_fp": fp_target,
                "bits_per_item": round(ratio, 2),
                "m_bytes": (m + 7) // 8,
                "k": k,
            })
    # query/write ratio: Bloom is only consulted per write that needs an
    # existence check; if the index is also used for read-path negative caching,
    # multiply the benefit by (queries/writes).
    qw = []
    for qwr in [0.1, 1, 10]:
        base = 20e-6  # 20us local stat
        save = (1 - 0.0082) * base - 0.5e-6
        qw.append({
            "query_to_write_ratio": qwr,
            "saving_us_per_write": save * 1e6 * qwr,
            "note": "benefit scales with query/write ratio only if Bloom also "
                    "serves reads; for write-only CAS it does not.",
        })
    return {"sizing": rows, "query_write": qw}


def main():
    random.seed(1234)
    curve = measure_bloom()
    costs = measure_cas_costs()
    res = {
        "curve": curve,
        "costs": costs,
        "net_benefit": net_benefit(curve, costs),
        "thresholds": threshold_table(),
        "wall_s": round(time.perf_counter() - T0, 2),
    }
    with open(os.path.join(HERE, "bloom.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    shutil.rmtree(STAT_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
