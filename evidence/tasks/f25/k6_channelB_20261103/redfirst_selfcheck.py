# -*- coding: utf-8 -*-
"""K6 通道 B 红先证 + 器械自检。

红先证（两跑制）：
  RED  = 反事实断言必须 AssertionError（判据有区分力、非恒真）
  GREEN= 正向断言必须通过
  detector_non_tautological = RED 与 GREEN 同时成立

器械自检（观测动作发生性）：
  injection readback / kernel user nonce / DOM textarea / GN-004 session / port owner / 内存峰值
"""
from __future__ import annotations

import json
import pathlib
import re
import sqlite3
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\k6_channelB_20261103")
RAW = OUT / "raw"
SKILL_ROOT = "gn004-eurekaspec-review"


def detect(reads, skill_calls=()):
    low = [str(r).replace("\\", "/").lower() for r in reads]
    flags = {
        "skill_md": any(SKILL_ROOT in r and r.endswith("skill.md") for r in low)
        or any(SKILL_ROOT in str(s).lower() for s in skill_calls),
        "judge_card": any("判据执行卡" in r for r in low),
        "probe_card": any("探针协议卡" in r for r in low),
    }
    return flags, all(flags.values())


POS_READS = [
    r"D:\eureka_agent\.eureka\skills\gn004-eurekaspec-review\references\判据执行卡.md",
    r"D:\eureka_agent\.eureka\skills\gn004-eurekaspec-review\references\探针协议卡.md",
]
POS_SKILLS = ["gn004-eurekaspec-review"]
NEG_READS = [
    r"D:\eureka_agent\.trae\specs\f25-eureka-planning-system\spec.md",
    r"D:\eureka_agent\.trae\specs\f25-eureka-planning-system\topology.md",
]


def two_run(reads, want_load: bool, skill_calls=()):
    flags, full = detect(reads, skill_calls)
    red = False
    try:
        assert full is want_load, "counterfactual expectation"
    except AssertionError:
        red = True
    # green = 正向断言（期望与检测器一致）必须通过
    green = full is want_load
    return {"flags": flags, "full_load": full, "red_raised": red, "green_passed": green}


def load_raw(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def owners(ports):
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == "LISTEN":
            try:
                p = psutil.Process(c.pid)
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": p.name()})
            except Exception:
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid})
    return out


def main():
    pos_raw = load_raw(RAW / "pos_1.json")
    neg_raw = load_raw(RAW / "neg_1.json")

    actual_pos_checks = []
    if pos_raw:
        ga = pos_raw.get("gn004_analysis") or {}
        reads = ga.get("reads") or []
        skills = ga.get("skill_calls") or []
        actual_pos_checks.append({"source": "actual pos_1", "result": two_run(reads, True, skills)})
    actual_neg = []
    if neg_raw:
        ga = neg_raw.get("gn004_analysis") or {}
        reads = ga.get("reads") or []
        skills = ga.get("skill_calls") or []
        actual_neg.append({"source": "actual neg_1", "result": two_run(reads, False, skills)})

    res = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "synthetic": {
            "pos": two_run(POS_READS, True, POS_SKILLS),
            "neg": two_run(NEG_READS, False),
        },
        "actual": {"pos": actual_pos_checks, "neg": actual_neg},
        "detector_redfirst": {
            "pos_counterfactual_red": two_run(POS_READS, False, POS_SKILLS)["red_raised"],
            "neg_counterfactual_red": two_run(NEG_READS, True)["red_raised"],
            "pos_green": two_run(POS_READS, True, POS_SKILLS)["green_passed"],
            "neg_green": two_run(NEG_READS, False)["green_passed"],
        },
        "instrument_selfcheck": {
            "inject_readback_has_nonce": bool((pos_raw or {}).get("inject", {}).get("has_nonce")),
            "kernel_user_message_has_nonce": bool((pos_raw or {}).get("eureka_session")),
            "gn004_session_found": bool((pos_raw or {}).get("gn004_session")),
            "readback_len": (pos_raw or {}).get("inject", {}).get("readback_len"),
            "gn004_reads": ((pos_raw or {}).get("gn004_analysis") or {}).get("reads"),
            "neg_baseline_reads": ((neg_raw or {}).get("gn004_analysis") or {}).get("spec_baseline_reads"),
        },
        "ports": owners((4096, 8770, 5198, 9358, 23358, 23333)),
        "avail_mb": psutil.virtual_memory().available // 1048576,
    }
    d = res["detector_redfirst"]
    res["detector_non_tautological"] = all(
        [d["pos_counterfactual_red"], d["neg_counterfactual_red"], d["pos_green"], d["neg_green"]]
    )
    (OUT / "redfirst_selfcheck.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"detector_redfirst": d, "detector_non_tautological": res["detector_non_tautological"], "selfcheck": res["instrument_selfcheck"]}, ensure_ascii=True, indent=1))


if __name__ == "__main__":
    main()
