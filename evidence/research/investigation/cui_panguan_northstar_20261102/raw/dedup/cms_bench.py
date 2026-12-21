"""M2-b / cms_bench.py

Count-Min Sketch: measured overestimate vs the eps*N guarantee, over a Zipf
stream, plus parameter recommendations for hot-blob tiering.

stdlib only. Emits raw/dedup/cms.json.
"""
import hashlib
import json
import math
import os
import random
import time

DEADLINE = 240.0
T0 = time.perf_counter()


def check_deadline():
    if time.perf_counter() - T0 > DEADLINE:
        raise TimeoutError("deadline exceeded")


HERE = os.path.dirname(os.path.abspath(__file__))


def item_hashes(item):
    d = hashlib.blake2b(item, digest_size=16).digest()
    return [int.from_bytes(d[i:i + 4], "little") for i in range(0, 16, 4)]


class CMS:
    def __init__(self, w, d):
        self.w = w
        self.d = d
        self.table = [[0] * w for _ in range(d)]

    def add(self, hs, c=1):
        for i in range(self.d):
            self.table[i][hs[i % len(hs)] % self.w] += c

    def estimate(self, hs):
        return min(self.table[i][hs[i % len(hs)] % self.w] for i in range(self.d))

    def bytes(self):
        return self.w * self.d * 4


def zipf_stream(n_draws, universe, s=1.1, seed=5):
    import bisect
    rnd = random.Random(seed)
    # inverse-CDF sampling for Zipf(s) over rank 1..universe.
    # Approximate the CDF on a rank grid (exact CDF needs the generalized
    # harmonic number); grid resolution 1/20000 of the universe.
    weights = [1.0 / (i ** s) for i in range(1, universe + 1)]
    total = sum(weights)
    cum = []
    acc = 0.0
    step = max(1, universe // 20000)
    for i, w in enumerate(weights):
        acc += w
        if i % step == 0:
            cum.append((acc / total, i))
    cum.append((1.0, universe - 1))
    fracs = [c[0] for c in cum]
    out = []
    for _ in range(n_draws):
        idx = bisect.bisect_left(fracs, rnd.random())
        if idx >= len(cum):
            idx = len(cum) - 1
        out.append(cum[idx][1])
    return out


def main():
    rnd = random.Random(11)
    n_draws = 200000
    universe = 550000
    labels = zipf_stream(n_draws, universe, 1.1)
    items = [b"blob-%d" % x for x in labels]
    hs = [item_hashes(x) for x in items]
    true_counts = {}
    for x in labels:
        true_counts[x] = true_counts.get(x, 0) + 1
    check_deadline()

    configs = []
    for w in [512, 1024, 2048, 4096]:
        for d in [3, 5, 7]:
            check_deadline()
            cms = CMS(w, d)
            t0 = time.perf_counter()
            for h in hs:
                cms.add(h)
            add_s = time.perf_counter() - t0
            over = []
            for x in list(true_counts)[:20000]:
                est = cms.estimate(item_hashes(b"blob-%d" % x))
                over.append(est - true_counts[x])
            eps_theory = math.e / w
            eps_n = eps_theory * n_draws
            max_over = max(over)
            mean_over = sum(over) / len(over)
            frac_exceed = sum(1 for e in over if e > eps_n) / len(over)
            configs.append({
                "w": w,
                "d": d,
                "eps_theory": eps_theory,
                "epsN_theory": eps_n,
                "max_overestimate": max_over,
                "mean_overestimate": mean_over,
                "frac_over_epsN": frac_exceed,
                "memory_bytes": cms.bytes(),
                "add_ns_per_item": add_s / n_draws * 1e9,
            })

    # parameter recommendations for hot-blob tiering at universe 550k
    def params(eps, delta):
        w = math.ceil(math.e / eps)
        d = math.ceil(math.log(1.0 / delta))
        return {"eps": eps, "delta": delta, "w": w, "d": d,
                "memory_bytes": w * d * 4}

    recs = {
        "550k_universe": {
            "conservative_eps_0.001_delta_0.01": params(0.001, 0.01),
            "hot_top1pct_eps_0.005_delta_0.01": params(0.005, 0.01),
            "note": "eps is relative to stream length N, not to the universe. "
                    "A hot set of 1% of 550k blobs is 5.5k keys; CMS only gives "
                    "point-frequency estimates and cannot enumerate the hot set "
                    "by itself (pair with Space-Saving or a min-heap).",
        },
        "measured": configs,
        "reference_to_N": {
            "n_draws": n_draws,
            "universe": universe,
            "zipf_s": 1.1,
        },
    }

    res = {
        "guarantee": "with w=ceil(e/eps), d=ceil(ln(1/delta)): "
                     "Pr[err > eps*N] < delta",
        "configs": configs,
        "recommendations": recs,
        "wall_s": round(time.perf_counter() - T0, 2),
    }
    with open(os.path.join(HERE, "cms.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
