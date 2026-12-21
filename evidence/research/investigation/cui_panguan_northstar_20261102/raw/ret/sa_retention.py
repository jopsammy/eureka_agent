"""M2-a: sparse retention SA / delta-chain / RTO model at 70k.

Stdlib only. Reads dev repo file sizes read-only to ground the working-set
size distribution; anchors change sizes on the measured tool-write median
(write p50 3.9KB, patch p50 987B) from M0_contract.

Writes ONLY:
  raw/ret/*.json  (results)
  _bench/ret/**   (physical blob spool for the measurement, deleted after)
"""
import hashlib
import json
import math
import os
import random
import shutil
import statistics
import time

BASE = r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102"
OUT = os.path.join(BASE, "raw", "ret")
BENCH = os.path.join(BASE, "_bench", "ret")
DEV = r"D:\eureka_agent"

EXCLUDE_DIRS = {"node_modules", ".git", "test_reports", ".venv", "venv", "dist",
                "build", "__pycache__", ".next", "out", ".cache", ".idea",
                "coverage", ".turbo", "target", ".gradle", ".pytest_cache"}

# ------ measured anchors (M0_contract / L-CORE) ------
META_BYTES_PER_CHANGE = 14_830.0    # 70k-derived from L-CORE disk-amp (conservative)
META_LO = 3_270.0                   # measured here: 2k tree, path depth 10, 3.9KB files
WRITE_P50 = 3_900                    # measured write tool content p50
PATCH_P50 = 987                      # measured metadata diff p50
N_FILES_MODEL = 70_000
CPD = 24                             # checkpoints / day (model parameter)


def make_deadline(sec):
    end = time.perf_counter() + sec
    def check():
        if time.perf_counter() > end:
            raise TimeoutError("deadline %.1fs exceeded" % sec)
    return check


def sample_dev_sizes(cap=90_000, wall=40):
    sizes = []
    t0 = time.perf_counter()
    stack = [DEV]
    while stack and len(sizes) < cap and time.perf_counter() - t0 < wall:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if e.name in EXCLUDE_DIRS:
                                continue
                            stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            sizes.append(e.stat().st_size)
                    except OSError:
                        continue
        except OSError:
            continue
    return sizes


def lognorm_sample(rng, median, sigma, lo, hi):
    v = math.exp(math.log(median) + rng.gauss(0.0, sigma))
    return int(max(lo, min(hi, v)))


def draw_delta(rng):
    r = rng.random()
    if r < 0.85:
        return 3
    if r < 0.97:
        return 10
    return 100


def retention_keep(n_days, cpd=CPD, near_days=1.0, base=2, total_days=90):
    """Near-dense for `near_days`, then sampling spacing doubles per bucket.

    age <= near_days            -> keep every checkpoint
    age in [near*2^k, near*2^(k+1)) -> keep every base^k-th checkpoint
    Returns kept checkpoint indices (0 == oldest).
    """
    total = int(total_days * cpd)
    kept = []
    for idx in range(total):
        age_days = (total - 1 - idx) / cpd
        if age_days <= near_days:
            kept.append(idx)
        elif age_days <= n_days:
            k = int(math.floor(math.log(age_days / near_days, base)))
            if (total - 1 - idx) % (base ** k) == 0:
                kept.append(idx)
    return kept


def retention_gap_days(n_days, cpd=CPD, near_days=1.0, base=2):
    """Worst-case gap between two retained points, at the far edge."""
    if n_days <= near_days:
        return 1.0 / cpd
    k = int(math.floor(math.log(n_days / near_days, base)))
    return (base ** k) / cpd


def dir_bytes(path):
    tot = n = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                tot += os.path.getsize(os.path.join(root, f))
                n += 1
            except OSError:
                pass
    return tot, n


def write_unique_blob(spool, size):
    data = os.urandom(size)
    oid = hashlib.sha256(data).hexdigest()
    p = os.path.join(spool, oid[:2], oid)
    if os.path.exists(p):
        return 0
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)
    return size


def measure_read_latency(paths, reps):
    ts = []
    for i in range(reps):
        p = paths[i % len(paths)]
        t0 = time.perf_counter()
        with open(p, "rb") as f:
            f.read()
        ts.append((time.perf_counter() - t0) * 1e3)
    ts.sort()
    return {"mean_ms": statistics.fmean(ts), "p50_ms": ts[len(ts) // 2],
            "p95_ms": ts[int(len(ts) * 0.95)], "n": reps}


def measure_patch_apply(reps=2000):
    """Inverse-apply a ~960B byte patch onto a 4KB base (in-memory)."""
    rng = random.Random(7)
    base = bytearray(rng.randbytes(4096))
    patch = [(100 + i * 3, 40, rng.randbytes(40)) for i in range(24)]
    ts = []
    for _ in range(reps):
        buf = bytearray(base)
        t0 = time.perf_counter()
        for off, ln, new in patch:
            buf[off:off + ln] = new
        ts.append((time.perf_counter() - t0) * 1e6)
    ts.sort()
    return {"mean_us": statistics.fmean(ts), "p50_us": ts[len(ts) // 2],
            "patch_bytes": sum(len(n) for _, _, n in patch), "n": reps}


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(BENCH, exist_ok=True)
    check = make_deadline(280)

    # ================= instrument self-check: real size sample =================
    sizes = sample_dev_sizes()
    if len(sizes) < 1000:
        raise RuntimeError("size sample too small: %d (observation did not happen)" % len(sizes))
    srt = sorted(sizes)
    ws_mean = statistics.fmean(sizes)
    ws_p50 = srt[len(srt) // 2]
    ws_total = ws_mean * N_FILES_MODEL

    total = 90 * CPD
    rngd = random.Random(4242)
    per_cp_delta = [draw_delta(rngd) for _ in range(total)]
    offs = [0]
    for d in per_cp_delta:
        offs.append(offs[-1] + d)

    rngs = random.Random(8484)
    change_sizes = [lognorm_sample(rngs, WRITE_P50, 1.3, 64, 262_144)
                    for _ in range(offs[-1])]
    rngp = random.Random(3131)
    patch_sizes = [lognorm_sample(rngp, PATCH_P50, 1.0, 100, 65_536)
                   for _ in range(offs[-1])]
    mean_change = statistics.fmean(change_sizes)
    mean_patch = statistics.fmean(patch_sizes)

    results = {
        "env": {"n_size_sample": len(sizes), "ws_mean_B": ws_mean, "ws_p50_B": ws_p50,
                "ws_total_70k_B": ws_total, "meta_bytes_per_change": META_BYTES_PER_CHANGE,
                "write_p50": WRITE_P50, "patch_p50": PATCH_P50, "cpd": CPD,
                "mean_change_B": mean_change, "mean_patch_B": mean_patch,
                "n_checkpoints": total, "n_changes_total": offs[-1]},
        "calibration": {}, "retention": {}, "delta_chain": {}, "rto": {}, "self_check": {},
    }

    # ================= calibration vs L-CORE B5 =================
    cal_content = 100 * 3 * 204_800
    cal_meta = 300 * META_BYTES_PER_CHANGE
    results["calibration"] = {
        "content_B": cal_content, "meta_B": cal_meta,
        "model_total_B": cal_content + cal_meta,
        "measured_L_CORE_B": 65_924_472,
        "rel_err": abs(cal_content + cal_meta - 65_924_472) / 65_924_472,
    }

    # ================= sparse retention N=7/30/90 =================
    policies = {"all": list(range(total))}
    for n in (7, 30, 90):
        policies["N%d" % n] = retention_keep(n)

    for name in ("N7", "N30", "N90"):
        kept = policies[name]
        spool = os.path.join(BENCH, "spool_" + name)
        if os.path.isdir(spool):
            shutil.rmtree(spool)
        os.makedirs(spool, exist_ok=True)
        logical = 0
        n_changes = 0
        for idx in kept:
            check()
            for j in range(offs[idx], offs[idx + 1]):
                logical += write_unique_blob(spool, change_sizes[j])
                n_changes += 1
        disk_content, nfiles = dir_bytes(spool)
        meta = n_changes * META_BYTES_PER_CHANGE
        meta_lo = n_changes * META_LO
        extra = disk_content + meta
        extra_lo = disk_content + meta_lo
        results["retention"][name] = {
            "horizon_days": int(name[1:]),
            "kept_checkpoints": len(kept),
            "worst_rollback_gap_days": retention_gap_days(int(name[1:])),
            "changes": n_changes,
            "content_bytes_physical": disk_content,
            "content_files": nfiles,
            "content_bytes_logical": logical,
            "meta_bytes_est": meta,
            "extra_bytes": extra,
            "SA_extra": extra / ws_total,
            "SA_total": (ws_total + extra) / ws_total,
            "SA_extra_meta_lo": extra_lo / ws_total,
            "SA_total_meta_lo": (ws_total + extra_lo) / ws_total,
        }
        shutil.rmtree(spool)

    # "keep every checkpoint" = analytic (unique content, no dedup)
    all_content = sum(change_sizes[i] for i in range(offs[-1]))
    all_meta = offs[-1] * META_BYTES_PER_CHANGE
    results["retention"]["all"] = {
        "horizon_days": 90, "kept_checkpoints": total, "worst_rollback_gap_days": 1.0 / CPD,
        "changes": offs[-1], "content_bytes_physical": all_content,
        "content_files": offs[-1], "content_bytes_logical": all_content,
        "meta_bytes_est": all_meta, "extra_bytes": all_content + all_meta,
        "SA_extra": (all_content + all_meta) / ws_total,
        "SA_total": (ws_total + all_content + all_meta) / ws_total,
        "note": "analytic (unique content => physical == logical); not spooled to disk",
    }

    # ================= full blob / delta-only / delta+K =================
    def kept_change_indices(kept):
        out = []
        for i in kept:
            out.extend(range(offs[i], offs[i + 1]))
        return out

    for n in (7, 30, 90):
        kept = policies["N%d" % n]
        cidx = kept_change_indices(kept)
        n_changes = len(cidx)
        full = sum(change_sizes[i] for i in cidx)
        meta = n_changes * META_BYTES_PER_CHANGE
        meta_lo = n_changes * META_LO
        pat = sum(patch_sizes[i] for i in cidx)
        row = {
            "kept_checkpoints": len(kept), "changes": n_changes,
            "full_blob_B": full + meta, "delta_only_B": pat + meta,
            "SA_full": (full + meta) / ws_total,
            "SA_delta_only": (pat + meta) / ws_total,
            "SA_full_meta_lo": (full + meta_lo) / ws_total,
            "SA_delta_only_meta_lo": (pat + meta_lo) / ws_total, "K": {},
        }
        for K in (7, 30, 90):
            baseline = (n_changes / K) * mean_change
            tot_k = pat + meta + baseline
            tot_k_lo = pat + meta_lo + baseline
            row["K"]["K%d" % K] = {
                "baseline_B": baseline, "total_B": tot_k,
                "SA": tot_k / ws_total,
                "SA_meta_lo": tot_k_lo / ws_total,
                "max_replay_checkpoints": K - 1,
            }
        results["delta_chain"]["N%d" % n] = row

    # ================= RTO =================
    spool = os.path.join(BENCH, "rto")
    if os.path.isdir(spool):
        shutil.rmtree(spool)
    os.makedirs(spool, exist_ok=True)
    rng5 = random.Random(777)
    p4k, p200k = [], []
    for _ in range(60):
        for arr, sz in ((p4k, 4_096), (p200k, 204_800)):
            data = rng5.randbytes(sz)
            p = os.path.join(spool, hashlib.sha256(data).hexdigest())
            with open(p, "wb") as f:
                f.write(data)
            arr.append(p)
    lat4 = measure_read_latency(p4k, 400)
    lat200 = measure_read_latency(p200k, 200)
    apply_lat = measure_patch_apply()
    results["rto"]["read_latency_4k"] = lat4
    results["rto"]["read_latency_200k"] = lat200
    results["rto"]["patch_apply"] = apply_lat

    base_read = lat4["p50_ms"]
    per_patch = (mean_patch / 4096.0) * base_read + apply_lat["p50_us"] / 1000.0
    results["rto"]["per_patch_ms_model"] = per_patch

    single = {"full_blob": {"replay_avg": 0, "replay_max": 0, "ms": base_read}}
    single["delta_no_baseline"] = {"replay_avg": (90 * CPD - 1) / 2,
                                   "replay_max": 90 * CPD - 1,
                                   "ms": ((90 * CPD - 1) / 2) * per_patch}
    for K in (7, 30, 90):
        avg_replay = (K - 1) / 2.0
        single["delta_K%d" % K] = {"replay_avg": avg_replay, "replay_max": K - 1,
                                   "ms": avg_replay * per_patch}
    results["rto"]["single_file"] = single
    results["rto"]["bulk_3files_par4"] = {k: v["ms"] * 3 / 4.0 for k, v in single.items()}
    shutil.rmtree(spool)

    results["self_check"] = {
        "size_sample_count": len(sizes),
        "retention_kept_counts": {k: len(v) for k, v in policies.items()},
        "retention_monotone": (len(policies["N7"]) <= len(policies["N30"])
                               <= len(policies["N90"]) <= len(policies["all"])),
        "physical_bytes_positive": results["retention"]["N30"]["content_bytes_physical"] > 0,
        "physical_files_positive": results["retention"]["N30"]["content_files"] > 0,
        "physical_eq_logical": all(
            results["retention"][k]["content_bytes_physical"]
            == results["retention"][k]["content_bytes_logical"]
            for k in ("N7", "N30", "N90")),
        "read_observed": lat4["n"] == 400 and lat200["n"] == 200,
        "apply_observed": apply_lat["n"] == 2000,
        "delta_mix": {"3": per_cp_delta.count(3), "10": per_cp_delta.count(10),
                      "100": per_cp_delta.count(100)},
    }

    with open(os.path.join(OUT, "sa_retention.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
