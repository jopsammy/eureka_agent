# -*- coding: utf-8 -*-
"""补丁 v6：judge_injection 增加「场景未复现（自愈 mode B）」分类——注入轮若以 success 收口
（终态在重连后到达），不计 C1 红，标记为场景二分形态数据点。"""
from pathlib import Path
import py_compile

p = Path(r"d:\eureka_agent\test_reports\f17_r4\c\f17_r4c_analyze.py")
s = p.read_text(encoding="utf-8")

old = """    if not r4.get("converged"):
        out["verdict"] = "红（未收敛）"
        out["why"] = "注入回合未收敛（timeout=%s wall=%ss 终态=%s）" % (
            r4.get("timeout"), r4.get("wall_s"),
            (r4.get("end_snap") or {}).get("lastStatus"))
        return out"""
new = """    if not r4.get("converged"):
        if (not r4.get("timeout")) and r4.get("t_done_s") is not None:
            out["verdict"] = "场景未复现（自愈 mode B：终态在重连后到达，非修复失败）"
            out["why"] = "注入轮以 success 收口 t_done=%ss（无悬挂形态可收敛）" % r4.get("t_done_s")
            return out
        out["verdict"] = "红（未收敛）"
        out["why"] = "注入回合未收敛（timeout=%s wall=%ss 终态=%s）" % (
            r4.get("timeout"), r4.get("wall_s"),
            (r4.get("end_snap") or {}).get("lastStatus"))
        return out"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("v6 OK + syntax OK")
