"""M2-a: tiering cost/latency model + 550k extrapolation (design/inference only).

Hot latency and hot blob-read p50 come from sa_retention.json (measured here).
Warm / cold latency multipliers and $/GB are [设计]/[推断] and are stated as such.
Writes: raw/ret/tiering.json
"""
import json
import os

BASE = r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102"
OUT = os.path.join(BASE, "raw", "ret")

with open(os.path.join(OUT, "sa_retention.json"), "r", encoding="utf-8") as f:
    sa = json.load(f)

R = sa["retention"]
W = sa["env"]["ws_total_70k_B"]
hot_read_ms = sa["rto"]["read_latency_4k"]["p50_ms"]
full_rto = sa["rto"]["single_file"]["full_blob"]["ms"]
k90_rto = sa["rto"]["single_file"]["delta_K90"]["ms"]

# --- tier parameters (latency multipliers and $/GB are DESIGN/INFERRED) ---
TIERS = {
    "hot":  {"lat_mult": 1.0,  "cost_per_GB": 1.00, "note": "measured latency; NVMe"},
    "warm": {"lat_mult": 3.0,  "cost_per_GB": 0.35, "note": "[推断] 2-5x latency; SATA/HDD"},
    "cold": {"lat_mult": 50.0, "cost_per_GB": 0.08, "note": "[推断] 20-100x latency; object/tape"},
}

# age split of the extra (historical) bytes, from the N7/N30/N90 cumulative curve
extra_n7 = R["N7"]["extra_bytes"]
extra_n30 = R["N30"]["extra_bytes"]
extra_n90 = R["N90"]["extra_bytes"]
split = {
    "hot_0_7d": extra_n7,
    "warm_7_30d": extra_n30 - extra_n7,
    "cold_30_90d": extra_n90 - extra_n30,
}
tot = sum(split.values())
frac = {k: v / tot for k, v in split.items()}

# all-hot baseline cost
cost_all_hot = tot / 1e9 * TIERS["hot"]["cost_per_GB"]
cost_tiered = (split["hot_0_7d"] / 1e9 * TIERS["hot"]["cost_per_GB"]
               + split["warm_7_30d"] / 1e9 * TIERS["warm"]["cost_per_GB"]
               + split["cold_30_90d"] / 1e9 * TIERS["cold"]["cost_per_GB"])

# RTO under tiering (restore single file)
def rto_for(lat_mult, base_ms):
    return base_ms * lat_mult

scenarios = {
    "all_hot": {"cost_index": cost_all_hot, "rto_full_blob_ms": full_rto,
                "rto_delta_K90_ms": k90_rto},
    "tiered": {"cost_index": cost_tiered,
               "cost_reduction_pct": (1 - cost_tiered / cost_all_hot) * 100,
               "rto_full_blob_ms": rto_for(TIERS["warm"]["lat_mult"], full_rto),
               "rto_delta_K90_ms": rto_for(TIERS["warm"]["lat_mult"], k90_rto)},
    "worst_cold_restore": {
        "rto_full_blob_ms": rto_for(TIERS["cold"]["lat_mult"], full_rto),
        "rto_delta_K90_ms": rto_for(TIERS["cold"]["lat_mult"], k90_rto),
    },
}

# --- 550k extrapolation (inference only) ---
# two bounding scenarios; model cannot resolve which without a live 550k run
scen_a = {"assumption": "same change throughput (Δ/ckpt constant)",
          "SA_total": {n: (W * (550_000 / 70_000) + R[n]["extra_bytes"])
                       / (W * (550_000 / 70_000)) for n in ("N7", "N30", "N90")}}
scen_b = {"assumption": "change throughput scales with file count (×7.86)",
          "extra_bytes": {n: R[n]["extra_bytes"] * (550_000 / 70_000)
                          for n in ("N7", "N30", "N90")},
          "SA_total": {n: (W * (550_000 / 70_000)
                           + R[n]["extra_bytes"] * (550_000 / 70_000))
                       / (W * (550_000 / 70_000)) for n in ("N7", "N30", "N90")}}

res = {
    "inputs": {"ws_total_70k_B": W, "hot_read_p50_ms": hot_read_ms,
               "full_blob_rto_ms": full_rto, "delta_K90_rto_ms": k90_rto},
    "tiers": TIERS,
    "age_split_bytes": split,
    "age_split_frac": frac,
    "cost_model": {"note": "relative unit; hot=1.0 [设计]",
                   "all_hot": cost_all_hot, "tiered": cost_tiered,
                   "reduction_pct": (1 - cost_tiered / cost_all_hot) * 100},
    "scenarios": scenarios,
    "extrapolate_550k": {"scenario_same_throughput": scen_a,
                         "scenario_proportional": scen_b,
                         "grade": "[推断]"},
    "coldable": [
        {"item": "blobs age > 30d", "action": "cold", "cost": "restore RTO x50"},
        {"item": "persistent-tree nodes of old roots", "action": "cold/pack", "cost": "tree walk slower"},
        {"item": "journal archive (jseq < oldest retained root)", "action": "cold/roll", "cost": "audit scan slower"},
        {"item": "CDC chunk index / bloom of historical blobs", "action": "cut/cold", "cost": "dedup hit rate drops"},
        {"item": "per-checkpoint full manifests", "action": "cut (derive by diff)", "cost": "diff CPU on demand"},
    ],
}
with open(os.path.join(OUT, "tiering.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, indent=2, ensure_ascii=False)
print(json.dumps(res, indent=2, ensure_ascii=False))
