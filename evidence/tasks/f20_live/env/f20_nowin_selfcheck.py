# -*- coding: utf-8 -*-
"""F20 E1 器械自检：装置无窗旗标全谱扫描（观测动作发生性 + 判据红先证）。

做法：AST 解析 `test_reports/f20_live/**/*.py`，找全部
`subprocess.{run,Popen,call,check_output,check_call}` 调用，断言每个调用都带
`creationflags` 关键字（无窗旗标）。
- 观测发生性（I7 类比）：命中 spawn 点计数 > 0——「没测到」≠「全合规」。
- 判据红先证（I8）：合成含缺旗标的源码 → 扫描器须报违规（红）；合成合规源码 → 无违规（绿）。
产物：test_reports/f20_live/env/f20_nowin_selfcheck.json
"""
from __future__ import annotations

import ast
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
F20 = os.path.dirname(HERE)  # test_reports/f20_live
SPAWN_FUNCS = ("run", "Popen", "call", "check_output", "check_call")
SKIP_DIRS = {"__pycache__"}


def _is_spawn_call(node):
    f = getattr(node, "func", None)
    return (isinstance(node, ast.Call) and isinstance(f, ast.Attribute)
            and isinstance(f.value, ast.Name) and f.value.id == "subprocess"
            and f.attr in SPAWN_FUNCS)


def scan_source(src, fname="<src>"):
    """返回缺 creationflags 的 spawn 调用列表 [(fname, lineno, funcname)]。"""
    missing = []
    for node in ast.walk(ast.parse(src)):
        if _is_spawn_call(node) and not any(k.arg == "creationflags" for k in node.keywords):
            missing.append((fname, node.lineno, "subprocess." + node.func.attr))
    return missing


def scan_tree(root):
    missing, total, files = [], 0, []
    for r, dirs, fs in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in fs:
            if fn.endswith(".py"):
                files.append(os.path.join(r, fn))
    for p in files:
        try:
            src = open(p, encoding="utf-8").read()
            tree = ast.parse(src)
        except Exception as e:  # noqa: BLE001
            missing.append((p, -1, "PARSE_ERR:" + str(e)[:80]))
            continue
        total += sum(1 for n in ast.walk(tree) if _is_spawn_call(n))
        missing += scan_source(src, p)
    return total, missing, files


def red_first():
    bad = 'import subprocess\nsubprocess.run(["x"])\n'
    good = 'import subprocess\nsubprocess.run(["x"], creationflags=0x08000000)\n'
    try:
        assert scan_source(bad) == [], "反事实：缺旗标源码未被检出"
        red = {"pass": False, "note": "判据恒真/无区分力"}
    except AssertionError:
        red = {"pass": True, "got": "缺旗标源码被检出: %s" % scan_source(bad)}
    try:
        assert scan_source(good) == [], "合规源码被误报: %s" % scan_source(good)
        green = {"pass": True}
    except AssertionError as e:
        green = {"pass": False, "got": str(e)[:150]}
    return {"red": red, "green": green, "criterion_valid": bool(red["pass"] and green["pass"])}


def main():
    total, missing, files = scan_tree(F20)
    rf = red_first()
    observed = total > 0
    ok = observed and not missing and rf["criterion_valid"]
    out = {
        "entry": "F20 E1 装置无窗器械自检（AST 全谱扫描）",
        "scan_root": F20,
        "py_files": len(files),
        "spawn_sites_observed": total,
        "observation_occurred": observed,
        "missing_creationflags": missing,
        "judgement_redfirst": rf,
        "verdict": ("PASS：观测发生（%d spawn 点）且全部带 creationflags，判据红先证成立" % total)
                   if ok else "FAIL/当前不可判定：见 missing 与 judgement_redfirst",
    }
    p = os.path.join(HERE, "f20_nowin_selfcheck.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("spawn_sites_observed", "observation_occurred",
                                          "missing_creationflags", "judgement_redfirst", "verdict")},
                     ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
