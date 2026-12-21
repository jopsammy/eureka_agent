# -*- coding: utf-8 -*-
"""F17-U1 live 驱动器薄包装（**复用** f17_r3_run_arm.py 全量逻辑，不重写）。

复用方式（task 指令「复用，不重写」）：importlib 加载 R3 驱动器模块 → 仅补丁
输出目录与自管桥三常量 → 以相同 argv 形状调用其 run()。R3 文件零修改。

补丁项（U1 特有）：
  OUT_DIR       → test_reports/f17_u1（所有 run/pack/进度件落本支线目录）
  BRIDGE_PORT   → env F17U1_BRIDGE_PORT（seq 探测空闲口后注入；默认 8775）
  BRIDGE_SIDECAR/BRIDGE_LOG → 本目录（独立 sidecar，防与共享桥 8770 串扰）

用法（seq 调用，一般不手跑）：
  python f17_u1_run_arm.py --arm B --run 1 --tag U1 [--sub-rounds 3,4,5]
"""
import argparse
import asyncio
import importlib.util
import os
import sys
import traceback
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")
R3_RUN_ARM = Path(r"d:\eureka_agent\test_reports\f17_r3\f17_r3_run_arm.py")


def load_base():
    spec = importlib.util.spec_from_file_location("f17_r3_run_arm_base", str(R3_RUN_ARM))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["f17_r3_run_arm_base"] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    mod = load_base()
    port = int(os.environ.get("F17U1_BRIDGE_PORT", "8775"))
    mod.OUT_DIR = HERE
    mod.BRIDGE_PORT = port
    mod.BRIDGE_SIDECAR = HERE / "bridge_sidecar.json"
    mod.BRIDGE_LOG = HERE / "bridge_f17u1.log"
    mod.BRIDGE_HEALTHZ = f"http://127.0.0.1:{port}/healthz"

    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["A", "B"], required=True)
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--inject-round", type=int, default=0)
    ap.add_argument("--kill-delay-s", type=float, default=6.0)
    ap.add_argument("--down-s", type=float, default=30.0)
    ap.add_argument("--sub-rounds", default="")
    args = ap.parse_args()
    try:
        return asyncio.run(mod.run(args))
    except Exception:
        # 崩溃落盘（对齐基座 __main__ 兜底：RuntimeError 抛出 ⇒ rec 全丢，失败现场零证据）
        rec = getattr(mod, "_LAST_REC", None)
        if isinstance(rec, dict):
            import json
            from datetime import datetime
            rec["fatal"] = traceback.format_exc()[-1500:]
            rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
            try:
                p = HERE / f"{'pilot_' if args.pilot else 'run_'}{args.tag}.json"
                p.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception:  # noqa: BLE001
                pass
        sys.stderr.write("F17U1 run_arm FATAL:\n" + traceback.format_exc()[-1200:])
        raise


if __name__ == "__main__":
    sys.exit(main())
