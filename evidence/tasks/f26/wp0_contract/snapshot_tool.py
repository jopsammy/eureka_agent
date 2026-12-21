"""f26 WP0 契约快照工具（改前/改后通用）。

用法：
    python snapshot_tool.py pre    # 写 presnap_sha256.json
    python snapshot_tool.py post   # 写 post_sha256.json

只读 public/ 契约文件并计算 sha256 + 字节数；不修改任何契约。
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = r"D:\eureka_agent"
OUT_DIR = os.path.join(ROOT, "test_reports", "f26", "wp0_contract")

FILES = [
    r"public\config_template\governance_mode_preset.schema.json",
    r"public\interface_stub\U7_mode_configurator.pyi",
    r"public\schema\CHANGELOG.md",
]

# 文件 D：改前不存在，改后为新增（1.0.0）
NEW_FILE = r"public\config_template\governance_mode_preset.presets.json"


def digest(abs_path: str) -> dict:
    with open(abs_path, "rb") as fh:
        blob = fh.read()
    return {
        "path": abs_path.replace("\\", "/"),
        "exists": True,
        "bytes": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest().upper(),
    }


def main() -> int:
    phase = (sys.argv[1] if len(sys.argv) > 1 else "pre").strip().lower()
    if phase not in ("pre", "post"):
        print("phase must be pre|post")
        return 2

    entries = []
    for rel in FILES:
        abs_path = os.path.join(ROOT, rel)
        if os.path.exists(abs_path):
            entries.append(digest(abs_path))
        else:
            entries.append(
                {
                    "path": abs_path.replace("\\", "/"),
                    "exists": False,
                    "bytes": None,
                    "sha256": None,
                }
            )

    new_abs = os.path.join(ROOT, NEW_FILE)
    new_entry = (
        digest(new_abs)
        if os.path.exists(new_abs)
        else {
            "path": new_abs.replace("\\", "/"),
            "exists": False,
            "bytes": None,
            "sha256": None,
            "note": "不存在→创建",
        }
    )

    payload = {
        "phase": phase,
        "algorithm": "SHA256",
        "generated_at_local": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "files": entries,
        "new_file_presets_json": new_entry,
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    out_name = "presnap_sha256.json" if phase == "pre" else "post_sha256.json"
    out_path = os.path.join(OUT_DIR, out_name)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print(f"\nwritten -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
