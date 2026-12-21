# -*- coding: utf-8 -*-
"""R17-RERUN-3 single-sample driver: reuse run_r17.run_case (F40 adapter entry).

Reads env (R17_OFFSET=77 etc.), imports the R17 harness, runs ONE probe sample with a
given tier + variant, dumps the returned case dict to r17_rerun3/measure.
Never starts/stops the dev stack.
"""
import json
import os
import sys
import pathlib

os.environ.setdefault("R155F_ARM", "clean")
ROOT = pathlib.Path(r"D:\eureka_agent")
HARNESS = ROOT / "test_reports" / "r17" / "_harness"
sys.path.insert(0, str(HARNESS))
sys.argv = ["r3_measure.py", "--arm", "clean"]
import run_r17 as R  # noqa: E402

idx = int(os.environ.get("R3_IDX", "1"))
prefix = os.environ.get("R3_PREFIX", "r3lt_")
tier = os.environ.get("R3_TIER", "long-tail")
variant = os.environ.get("R3_VARIANT", "C2")
extra = [("--tier", tier)]
vcfg = R._resolve_variant(variant)
extra += list((vcfg or {}).get("extra") or [])
observer = (vcfg.get("observer") if (vcfg and vcfg.get("observer")) else "off")
case = R.run_case(idx, trace=False, case_prefix=prefix, extra_args=extra,
                  observer=observer, variant=variant, order_index=0, root_mode="new")
out = ROOT / "test_reports" / "r17_rerun3" / "measure" / ("case_%s_%s_%s.json" % (prefix.rstrip("_"), idx, variant))
out.parent.mkdir(parents=True, exist_ok=True)
slim = {k: case.get(k) for k in ("case", "variant", "root_mode", "node_count_pre",
                                 "label_count_pre", "sample_status", "sample_reason",
                                 "sid_kernel", "sid_cherry", "nonce", "metrics",
                                 "metrics_c3", "metrics_complete", "valid",
                                 "layout", "instrument", "c3_selfcheck", "post_idle_null_reason")}
slim["t_click"] = case.get("t_click"); slim["t_main"] = case.get("t_main"); slim["t_ui"] = case.get("t_ui")
slim["layout_dom"] = (case.get("layout") or {})
out.write_text(json.dumps({"slim": slim, "full": case}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"case": case.get("case"), "variant": variant, "tier": tier,
                  "sample_status": case.get("sample_status"),
                  "sample_reason": case.get("sample_reason"),
                  "node_pre": case.get("node_count_pre"), "label_pre": case.get("label_count_pre"),
                  "dom_hits": (case.get("instrument") or {}).get("dom"),
                  "metrics": case.get("metrics"), "valid": case.get("valid"),
                  "selfcheck": (case.get("c3_selfcheck") or {}).get("verdict"),
                  "out": str(out)}, ensure_ascii=True))
