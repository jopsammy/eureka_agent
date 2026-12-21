# -*- coding: utf-8 -*-
"""One child writer for the cross-process Recovery x Undo probe."""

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
    parser.add_argument("--action", choices=("undo", "restore"), required=True)
    parser.add_argument("--seq", type=int, required=True)
    parser.add_argument("--root", required=True)
    parser.add_argument("--gate", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    deadline = time.time() + 10.0
    while not os.path.exists(args.gate):
        if time.time() > deadline:
            with open(args.out, "w", encoding="utf-8") as handle:
                json.dump({"error": "gate_timeout"}, handle)
            return 0
        time.sleep(0.01)

    out: dict = {"action": args.action, "pid": os.getpid()}
    runtime = None
    try:
        runtime = create_runtime(
            workspace=args.workspace,
            data_dir=args.data_dir,
            backend="fs",
            attach=True,
        )
        control = create_control(runtime)
        if args.action == "undo":
            out["receipt"] = control.undo(
                {
                    "v": "eureka.undo.intent/1",
                    "request_id": "req-undo",
                    "actor": "human",
                    "session_id": "s1",
                    "kind": "action",
                    "scope": {"kind": "action", "ref": "a1", "paths": ["a.txt"]},
                    "policy": {
                        "version": "p1",
                        "mode": "in_place",
                        "allow_partial": False,
                        "confirmation": "none",
                    },
                }
            )
        else:
            out["receipt"] = control.restore(
                {
                    "v": "eureka.restore.intent/1",
                    "request_id": "req-restore",
                    "actor": "system",
                    "checkpoint_ref": {"seq": args.seq, "root": args.root},
                }
            )
    except BaseException as exc:  # noqa: BLE001
        out["error"] = _err(exc)
        out["trace"] = traceback.format_exc(limit=6)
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
