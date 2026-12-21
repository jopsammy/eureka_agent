# -*- coding: utf-8 -*-
"""独立验证 D：红先证敏感性（不改产品文件）。

用「pre-F1」行为（移除 message 级 content 后再走现函数 = F1 合成块失效，其余逐字一致）
复跑测试文件里的关键断言：应 RED；再用真实函数复跑：应 GREEN。
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = os.path.join(r"D:\eureka_agent", "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
os.environ.setdefault("EUREKA_KERNEL_BACKEND", "prokaryon")
os.environ.setdefault("EUREKA_KERNEL_BASE_URL", "http://127.0.0.1:23336")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def pre_f1_normalize(item):
    stripped = dict(item)
    stripped["content"] = None
    return kernel._normalize_prokaryon_message(stripped)


def run_case(normalize, item):
    return kernel._project_message(normalize(item))


def texts(proj):
    return [c.get("text") for c in proj.get("content", []) if c.get("type") == "text"]


def check_user_fallback(normalize):
    proj = run_case(normalize, {"message_id": "m_user", "role": "user",
                                "content": "历史用户消息", "parts": []})
    return texts(proj) == ["历史用户消息"], texts(proj)


def check_assistant_append(normalize):
    proj = run_case(normalize, {
        "message_id": "m_asst", "role": "assistant", "content": "助手历史回复",
        "parts": [{"part_id": "p1", "type": "step-finish", "seq": 0,
                   "data": {"reason": "stop"}}]})
    content = proj.get("content") or []
    types = [c.get("type") for c in content]
    ok = bool(types) and types[-1] == "text" and content[-1].get("text") == "助手历史回复"
    return ok, types


def main():
    out = {}
    for name, fn in (("user_content_fallback", check_user_fallback),
                     ("assistant_content_fallback_appended", check_assistant_append)):
        red_ok, red_detail = fn(pre_f1_normalize)
        green_ok, green_detail = fn(kernel._normalize_prokaryon_message)
        out[name] = {
            "RED_pre_f1": {"pass": red_ok, "detail": red_detail},
            "GREEN_new": {"pass": green_ok, "detail": green_detail},
            "sensitive": (not red_ok) and green_ok,
        }
    out["overall_sensitive"] = all(v["sensitive"] for v in out.values() if isinstance(v, dict))
    print("D verdict:", out["overall_sensitive"])
    for k, v in out.items():
        if isinstance(v, dict):
            print(" ", k, "RED_pass=", v["RED_pre_f1"]["pass"], "GREEN_pass=", v["GREEN_new"]["pass"])
    import json
    with open(os.path.join(HERE, "verify_D_redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
