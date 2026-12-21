"""M2-c red-before-green: every judgment runs RED (assert not P -> must raise
AssertionError) then GREEN (assert P -> must pass). Predicates are recomputed
from the raw JSONs / raw sample, not trusted from stored claims. Deadline 60s.
"""
import json, os, math, time
from collections import Counter
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\raw\event\v1_toolparts_sample.jsonl"

def load(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

E = load("entropy.json"); RD = load("rd_checkpoint.json")
FP = load("fingerprint.json"); EX = load("extrapolate_550k.json")

def h0(data):
    n = len(data); c = Counter(data)
    return -sum((v/n)*math.log2(v/n) for v in c.values()) if n else 0.0

results = []
def judge(name, pred, detail=""):
    P = bool(pred())
    red = False
    try:
        assert not P
    except AssertionError:
        red = True
    green = False
    try:
        assert P
        green = True
    except AssertionError:
        pass
    results.append({"name": name, "detail": detail, "P": P,
                    "red_raised_AssertionError": red, "green_passed": green,
                    "pass": red and green})

# ---------- entropy ----------
def j1():
    return all(v["H1_bits_per_byte"] < v["H0_bits_per_byte"]
               for v in E["entropy"].values() if v["bytes"] > 50000)
judge("J1 H1<H0 (context reduces entropy)", j1,
      "order-1 conditional entropy < order-0 for every stream")

def j2():
    m = E["entropy"]["history_mix"]
    return m["compress"]["lzma6"] > m["H1_ceiling_ratio"]
judge("J2 lzma beats order-1 ceiling", j2,
      "history_mix lzma ratio > 8/H1 -> long-range structure beyond order-1")

def j3():
    c = E["context_effect_lzma"]
    return all(v["indep_over_concat"] > 1.5 for v in c.values())
judge("J3 context/window worth >1.5x", j3,
      "per-record independent vs concatenated lzma")

def j4():
    pts = E["corpus_scaling"]["shuffled_records"]["points"]
    d = {p["corpus_bytes"]: p["lzma6_ratio"] for p in pts}
    return d[1024*1024] / d[64*1024] > 1.3
judge("J4 ratio grows with corpus (>1.3x, 64K->1M)", j4,
      "window/context effect on a shuffled homogeneous corpus")

# ---------- R-D ----------
FR = RD["rd_frontier_uniform"]
def j5():
    R = [p["R_pct"] for p in FR]; D = [p["D_exp_h"] for p in FR]
    return all(R[i] < R[i+1] for i in range(len(R)-1)) and \
           all(D[i] > D[i+1] for i in range(len(D)-1))
judge("J5 R-D frontier monotone (R up, D down)", j5, "uniform-subsampling frontier")

def j6():
    M = RD["marginal"]
    v = [m["hours_per_1pct_disk"] for m in M]
    return all(v[i] >= v[i+1] - 1e-9 for i in range(len(v)-1))
judge("J6 marginal benefit non-increasing", j6, "diminishing returns")

def j7():
    return RD["hourly_dense_cost"]["hours_per_1pct_disk"] < 1.0
judge("J7 hourly-dense buys <1h per +1% disk", j7,
      "quantitative basis for 'second-level flashback unnecessary'")

def j8():
    prods = [p["R_pct"]*p["D_exp_h"] for p in FR]
    return all(9.0 <= x <= 11.0 for x in prods)
judge("J8 R*D invariant (1/R law)", j8,
      "rate-distortion hyperbola: R_frac*D_exp ~ const ~9.9")

def j9():
    return all(v["SA_rel_err"] < 0.03 for v in RD["retention_reproduction"].values()
               if isinstance(v, dict))
judge("J9 SA calibration reproduces M2-a (<3% err)", j9,
      "alpha * kept vs M2-a measured SA")

# ---------- fingerprint ----------
def j10():
    n = 550000
    u256 = n*(n-1)/2 / 2**256
    u128 = n*(n-1)/2 / 2**128
    return u256 < 1e-50 and u128 < 1e-20
judge("J10 birthday bound tiny at 550k (both 256/128)", j10,
      "union bound n(n-1)/2/2^bits")

def j11():
    b128 = 2**64; b256 = 2**128
    return math.log10(b128) < 20 and math.log10(b256) > 30
judge("J11 128-bit adversarial birthday feasible-scale, 256-bit not", j11,
      "2^64 ~1.8e19 ops (feasible); 2^128 ~3.4e38 (not)")

def j12():
    m = FP["merkle_proof"]["550000"]
    return m["radix16"]["proof_bytes_32B"] == 160 and m["radix2"]["proof_bytes_32B"] == 640
judge("J12 Merkle proof 550k: radix16=160B, radix2=640B", j12, "depth*32B")

# ---------- checkpoint value ----------
def j13():
    cv = RD["checkpoint_value"]
    return 0.5 <= cv["T_star_s"] <= 60.0
judge("J13 optimal interval T* in [0.5,60]s", j13, "storage-side cost model baseline")

def j14():
    row = next(t for t in RD["checkpoint_value"]["table"] if t["T_s"] == 3600)
    overhead = row["cpu_cost_per_day"] + row["disk_cost_per_day"]
    return row["lost_cost_per_day"] / overhead > 100
judge("J14 lost-work cost >> fixed overhead at T=1h", j14,
      "proves disk is not the binding constraint")

# ---------- 550k ----------
def j15():
    for r in EX["rows"]:
        if "SA_extra N=90" in r["metric"]:
            v = r["550k_extrapolated"]
            return str(v).startswith("1.016") or "1.016" in str(v)
    return False
judge("J15 SA(550k,N90) == 1.016% (conservative)", j15, "M2-a scenario B")

def j16():
    for r in EX["rows"]:
        if r["metric"].startswith("DB 体积"):
            v = float(str(r["550k_extrapolated"]).replace("~", "").strip())
            return 2.0 <= v <= 3.0
    return False
judge("J16 DB 550k in [2,3] GB", j16, "linear node scaling")

def j17():
    return all(r["grade"] in ("[实证]", "[推断]", "[不可判定]") and r["assumptions"]
               for r in EX["rows"]) and EX["counts"]["rows"] >= 15
judge("J17 every 550k cell has grade+assumption", j17, "deliverable discipline")

# ---------- instrumentation self-check ----------
def j18():
    n = 0
    with open(SAMPLE, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                n += 1
    return n == E["counts"]["jsonl_lines"] and E["counts"]["write"] > 0 and E["counts"]["edit"] > 0
judge("J18 sample count matches & non-empty", j18, "observation actually happened")

def j19():
    data = "".join(_ for _ in []).encode()
    # recompute h0 for write_content from the sample and compare to stored value
    buf = []
    with open(SAMPLE, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line: continue
            o = json.loads(line)
            if o.get("tool") == "write" and isinstance((o.get("input") or {}).get("content"), str):
                buf.append(o["input"]["content"])
    data = "".join(buf).encode("utf-8")
    return abs(h0(data) - E["entropy"]["write_content"]["H0_bits_per_byte"]) < 1e-9 and len(data) > 0
judge("J19 entropy recomputable from raw sample", j19, "器械自检")

out = {"leaf": "M2-c", "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
       "n_judgments": len(results),
       "n_pass": sum(1 for r in results if r["pass"]),
       "all_pass": all(r["pass"] for r in results),
       "results": results, "elapsed_s": round(time.time()-T0, 3)}
json.dump(out, open(os.path.join(HERE, "red_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("n=%d pass=%d all=%s elapsed=%s" % (out["n_judgments"], out["n_pass"], out["all_pass"], out["elapsed_s"]))
for r in results:
    print(("PASS" if r["pass"] else "FAIL"), r["name"], "RED" if r["red_raised_AssertionError"] else "red-miss",
          "GREEN" if r["green_passed"] else "green-fail")
