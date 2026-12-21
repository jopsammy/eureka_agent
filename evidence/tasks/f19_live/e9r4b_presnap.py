# -*- coding: utf-8 -*-
"""F19 R4b presnap：改动前产品文件 SHA256 + 副本快照（变因对照基线 / 消融复位依据）。

零进程操作；只读产品文件 + 写 test_reports/f19_live/e9r4b_presnap/。
"""
import hashlib
import io
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP_DIR = os.path.join(HERE, "e9r4b_presnap")
OUT = os.path.join(HERE, "e9r4b_presnap.json")

FILES = [
    r"d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\callbacks\subagentCallbacks.ts",
    r"d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\BlockManager.ts",
]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> None:
    os.makedirs(SNAP_DIR, exist_ok=True)
    rec = {"captured_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": []}
    for path in FILES:
        if not os.path.exists(path):
            raise SystemExit("missing: " + path)
        digest = sha256(path)
        dest = os.path.join(SNAP_DIR, os.path.basename(path) + ".pre")
        if os.path.exists(dest):
            raise SystemExit("snapshot already exists, refuse overwrite: " + dest)
        shutil.copy2(path, dest)
        assert sha256(dest) == digest, "copy mismatch: " + path
        rec["files"].append(
            {"path": path, "sha256": digest, "size": os.path.getsize(path), "snapshot": dest}
        )
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(rec, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
