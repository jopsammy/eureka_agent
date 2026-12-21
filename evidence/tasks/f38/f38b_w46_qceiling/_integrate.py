"""W46 group-level integration: emit markdown tables from leaf result JSONs (read-only inputs)."""
import json

BASE = r"D:\eureka_agent\test_reports\f38\f38b_w46_qceiling"


def load(rel):
    with open(BASE + "\\" + rel, encoding="utf-8") as fh:
        return json.load(fh)


surface = load(r"r1b\surface.json")
cells = surface["cells"]
sc = load(r"r1c\surface_c.json")["cells"]
p070 = load(r"r1a\p070.json")

print("### T3 surface (n_obs x pi0 x pi1) -> slope | bias@0.70 | AUC | ECE")
print()
print("| n_obs | pi0 | pi1 | slope | bias@0.70 | AUC | ECE10 |")
print("|---:|---:|---:|---:|---:|---:|---:|")
for n in (4, 8, 16, 32, 64):
    for pi0 in (0.10, 0.05, 0.02):
        for pi1 in (0.55, 0.70, 0.85):
            key = "n%d_pi0_%03d_pi1_%03d" % (n, round(pi0 * 1000), round(pi1 * 1000))
            c = cells[key]
            print("| %d | %.2f | %.2f | **%.4f** | %+.4f | %.4f | %.4f |" % (
                n, pi0, pi1, c["slope"], c["bias_0_70"], c["auc"], c["ece10"]))
print()

slopes = sorted((c["slope"], c["run_id"]) for c in cells.values())
print("SLOPE_RANGE: min=%.4f (%s) max=%.4f (%s) n=%d" % (
    slopes[0][0], slopes[0][1], slopes[-1][0], slopes[-1][1], len(slopes)))
ach = [c for c in cells.values()
       if c["n_obs"] <= 32 and c["pi0"] >= 0.05 and c["pi1"] <= 0.70]
ach.sort(key=lambda c: -c["slope"])
print("ACHIEVABLE_REGIME: n=%d best=%.4f (%s) worst=%.4f" % (
    len(ach), ach[0]["slope"], ach[0]["run_id"], ach[-1]["slope"]))
print()

print("### TC tier-direct channel scan (n_obs=16, pi0=0.05, pi1=0.70)")
print()
print("| density_signal | d_hours_signal | slope | bias@0.70 | AUC | ECE10 |")
print("|---:|---:|---:|---:|---:|---:|")
for c in sorted(sc, key=lambda x: (x["density_signal"], x["d_hours_signal"])):
    star = " **>=0.8**" if c["slope"] >= 0.8 else ""
    print("| %.2f | %.2f | **%.4f**%s | %+.4f | %.4f | %.4f |" % (
        c["density_signal"], c["d_hours_signal"], c["slope"], star,
        c["bias_at_070"], c["auc"], c["ece10"]))
print()

cross = [c for c in sc if c["slope"] >= 0.8]
cross.sort(key=lambda c: (c["density_signal"], c["d_hours_signal"]))
if cross:
    b = cross[0]
    print("FIRST_CROSS_0.8: density_signal=%.2f d_hours_signal=%.2f slope=%.4f bias=%+.4f auc=%.4f ece=%.4f"
          % (b["density_signal"], b["d_hours_signal"], b["slope"], b["bias_at_070"], b["auc"], b["ece10"]))
print("SLOPE_C_MIN/MAX: %.4f / %.4f" % (min(c["slope"] for c in sc), max(c["slope"] for c in sc)))
print()

print("### TP070 (7-tier) mean_q at p=0.70")
for k in ("calib", "heldout"):
    d = p070[k]
    print("- %s seed=%s mean_q(0.70)=%.6f bias=%+.4f pearson=%.4f ece=%.4f brier=%.4f tier_mean_q=%s"
          % (k, d["seed"], d["mean_q_0.70"], d["bias_at_0.70"], d["pearson"],
             d["ece10"], d["brier"],
             json.dumps(d["tier_mean_q"], sort_keys=True)))
print()

print("### SELF-CHECK deltas")
sc_b = load(r"r1a\selfcheck.json")
print(json.dumps(sc_b, indent=1, ensure_ascii=False)[:1800])
print("--- r1b baseline ---")
print(json.dumps(load(r"r1b\baseline_selfcheck.json"), indent=1, ensure_ascii=False)[:1200])
print("--- r1c baseline ---")
print(json.dumps(load(r"r1c\baseline_selfcheck_c.json"), indent=1, ensure_ascii=False)[:1200])
