#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1a-5 装配缓存核对：默认开 + 冷/热省时 + rules/skills 仍装配（内容标记）。"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(r"D:\eureka_agent", "modules"))
sys.path.insert(0, os.path.join(r"D:\eureka_agent", "modules", "模块i_EurekaProkaryon", "session"))
import prompt_assembly as pa  # noqa: E402


class _Cfg:
    repo_root = r"D:\eureka_agent"
    instructions_globs = ".eureka/rules/*.md"
    skills_dirs = ".eureka/skills"
    prompt_segment_path = ""
    agent_prompts_dir = ""


class _Sess:
    agent = "eureka"


def count_reads(fn):
    n = {"c": 0}
    def _wrapped(path):
        n["c"] += 1
        return fn(path)
    return _wrapped, n


def main():
    out = {"cache_enabled_default": pa._cache_enabled()}
    cfg = _Cfg(); sess = _Sess()
    # cold
    pa._CACHE.clear()
    orig = pa._read_text
    wrapped, ctr = count_reads(orig)
    pa._read_text = wrapped
    t0 = time.perf_counter()
    cold = pa.build_system_text(sess, cfg)
    tcold = (time.perf_counter() - t0) * 1000.0
    pa._read_text = orig
    cold_reads = ctr["c"]
    # warm
    wrapped2, ctr2 = count_reads(orig)
    pa._read_text = wrapped2
    t0 = time.perf_counter()
    warm = pa.build_system_text(sess, cfg)
    twarm = (time.perf_counter() - t0) * 1000.0
    pa._read_text = orig
    warm_reads = ctr2["c"]
    out.update({
        "cache_size": len(pa._CACHE),
        "cold_ms": round(tcold, 2),
        "warm_ms": round(twarm, 2),
        "saved_ms": round(tcold - twarm, 2),
        "cold_read_text_calls": cold_reads,
        "warm_read_text_calls": warm_reads,
        "byte_equal": cold == warm,
        "text_len": len(cold or ""),
        "has_rules_instructions": "Instructions from:" in (cold or ""),
        "has_available_skills": "<available_skills>" in (cold or ""),
        "rules_file_marker": ".eureka/rules/rules-0.md" in (cold or ""),
    })
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache_check.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
