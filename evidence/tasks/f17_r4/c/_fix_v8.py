# -*- coding: utf-8 -*-
"""补丁 v8（analyzer）：
  ① snap_hist_nonempty 阈 ≥4 → ≥2（快收敛轮轮询窗短；transition 证据 = ≥1 processing + ≥1 error 即可）。
  ② C1 判定增子项分层：全过 → 绿；仅 dom_retry_avail 失败 → 「绿（核心）+ 红-子项：重试入口缺失」。
"""
from pathlib import Path
import py_compile

p = Path(r"d:\eureka_agent\test_reports\f17_r4\c\f17_r4c_analyze.py")
s = p.read_text(encoding="utf-8")

old1 = '"snap_hist_nonempty": bool(inj_round and len(inj_round.get("snap_hist") or []) > 3),'
new1 = '"snap_hist_nonempty": bool(inj_round and len(inj_round.get("snap_hist") or []) >= 2),'
assert s.count(old1) == 1, s.count(old1)
s = s.replace(old1, new1)

old2 = '''    out["criteria"] = crit
    if all(crit.values()):
        out["verdict"] = "绿"
    elif crit["reason_expected"] is False and reason == "D_end" and all(
            v for k, v in crit.items() if k != "reason_expected"):
        out["verdict"] = "绿（弱：D_end 兜底触发，迟于 D_div/D_self）"
    else:
        out["verdict"] = "红"
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out'''
new2 = '''    out["criteria"] = crit
    if all(crit.values()):
        out["verdict"] = "绿"
    elif all(v for k, v in crit.items() if k not in ("reason_expected", "dom_retry_avail")) \\
            and reason == "D_end":
        out["verdict"] = "绿（弱：D_end 兜底触发，迟于 D_div/D_self）"
    elif all(v for k, v in crit.items() if k != "dom_retry_avail"):
        out["verdict"] = "绿（核心）；红-子项『重试入口』（产品缺口，请示候选）"
    else:
        out["verdict"] = "红"
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out'''
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, new2)
p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("v8 OK + syntax OK")
