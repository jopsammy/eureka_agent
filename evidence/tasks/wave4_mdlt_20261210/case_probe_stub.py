# -*- coding: utf-8 -*-
"""wave-4B DRAFT probe stub（未注册 recipe 的 case 脚本占位）。

本脚本属 **DRAFT**：在 `--mdlt-gate hard` 下，因 recipe_id 未注册，适配器在 P0
manifest 结构闸门即 BLOCKED(recipe_unknown)，**本脚本不会被执行**。保留其存在只为
让候选 recipe 自洽（P1 drive 有实际载体）。若人类授权后直接运行，它会落一条
UNDECIDABLE（未进入被测路径），绝不伪造 PASS。
"""
from __future__ import annotations

import json
import os


def _write(name: str, payload: dict) -> None:
    out_dir = os.environ.get("MDLT_EVIDENCE_DIR") or os.path.dirname(os.path.abspath(__file__))
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


def main() -> int:
    _write("result.json", {
        "verdict": "UNDECIDABLE",
        "reason": "draft_probe_not_executed_or_new_code_not_loaded",
        "note": "wave-4B 候选 recipe 未注册；live P1-P3 需人类重启加载新码后再跑。",
    })
    print("UNDECIDABLE: draft probe stub (not a product verdict)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
