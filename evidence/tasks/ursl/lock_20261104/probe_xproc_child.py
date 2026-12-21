# -*- coding: utf-8 -*-
"""One child writer/reader for the cross-process single-writer probe."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback

MODULE_ROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui.api import create_control, create_runtime  # noqa: E402


def _err(exc: BaseException) -> str:
    code = getattr(exc, "code", "")
    return f"{type(exc).__name__}:{code}" if code else f"{type(exc).__name__}:{exc}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--mode", choices=("undo", "restore"), required=True)
    parser.add_argument("--gate", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    deadline = time.time() + 15.0
    while not os.path.exists(args.gate):
        if time.time() > deadline:
            with open(args.out, "w", encoding="utf-8") as handle:
                json.dump({"error": "gate_timeout"}, handle)
            return 0
        time.sleep(0.01)

    out: dict = {"pid": os.getpid(), "mode": args.mode}
    runtime = None
    try:
        runtime = create_runtime(
            workspace=args.workspace, data_dir=args.data_dir, backend="fs"
        )
        out["read_only"] = bool(runtime.write_locked)
        out["holder_after_attach"] = runtime.runtime.lock_status()
        # Keep both processes inside the overlap window so one really holds the
        # lease while the other attempts to write.
        time.sleep(0.5)
        payload = json.load(open(args.plan, encoding="utf-8"))
        control = create_control(runtime)
        if args.mode == "undo":
            out["result"] = control.undo(payload["undo"])
        else:
            out["result"] = control.restore(payload["restore"])
        out["status"] = str(out["result"].get("status"))
        out["reason"] = out["result"].get("reason")
    except BaseException as exc:  # noqa: BLE001
        out["error"] = _err(exc)
        out["trace"] = traceback.format_exc(limit=8)
    finally:
        if runtime is not None:
            try:
                runtime.close()
            except Exception:
                pass
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(out, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
