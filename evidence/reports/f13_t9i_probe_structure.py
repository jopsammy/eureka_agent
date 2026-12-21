# -*- coding: utf-8 -*-
"""T9-I.1 探针step1：探明桥 GET /api/session/:sid/message 响应 data 内层真实结构。
只读 GET，零注入。产出 test_reports/f13_t9i_probe_structure.json
"""
import json
import sys
from pathlib import Path

import requests

BRIDGE = "http://127.0.0.1:8770"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9i_probe_structure.json")


def shape(x, depth=0, max_depth=6):
    """递归描述结构：dict -> {key: shape}, list -> [首元素shape xN]"""
    if depth >= max_depth:
        return type(x).__name__
    if isinstance(x, dict):
        return {k: shape(v, depth + 1, max_depth) for k, v in list(x.items())[:24]}
    if isinstance(x, list):
        if not x:
            return []
        return [shape(x[0], depth + 1, max_depth), f"...len={len(x)}"]
    if isinstance(x, str):
        return f"str({x[:40]!r})" if len(x) < 80 else f"str[:{len(x)}]={x[:40]!r}..."
    return type(x).__name__ if x is not None else "null"


def main():
    sid = sys.argv[1] if len(sys.argv) > 1 else "ses_f17d06d98ffe609YLIvTzWTy8e"
    r = requests.get(f"{BRIDGE}/api/session/{sid}/message", timeout=30)
    body = r.json()
    result = {
        "probe": "f13_t9i_probe_structure",
        "sid": sid,
        "http_status": r.status_code,
        "top_shape": shape(body, max_depth=4),
    }
    d = body.get("data") if isinstance(body, dict) else None
    if isinstance(d, dict):
        result["data_shape"] = shape(d, max_depth=4)
        # 找到消息列表键
        for key, val in d.items():
            if isinstance(val, list) and val and isinstance(val[0], dict):
                result["list_key"] = key
                result["first_item_shape"] = shape(val[0], max_depth=5)
                result["first_item_raw_head"] = json.dumps(val[0], ensure_ascii=False)[:1500]
                result["second_item_raw_head"] = (
                    json.dumps(val[1], ensure_ascii=False)[:1200] if len(val) > 1 else None
                )
                break
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[t9i] structure written:", OUT)
    print(json.dumps({k: v for k, v in result.items() if k in ("list_key", "first_item_shape")}, ensure_ascii=False, indent=1)[:2000])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
