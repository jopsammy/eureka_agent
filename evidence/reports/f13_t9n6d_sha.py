# -*- coding: utf-8 -*-
"""f13 T9-N6d 契约 presnap/postsnap SHA256 快照器（public/schema/blackbox 五契约）。

用法：python f13_t9n6d_sha.py presnap|postsnap
输出：evidence/T9N/e29/beta/t9n6d_public_<tag>_sha256.json
"""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

BB = Path(r"d:\eureka_agent\public\schema\blackbox")
OUT_DIR = Path(r"d:\eureka_agent\evidence\T9N\e29\beta")
FILES = ["snapshot.schema.json", "ipc.schema.json", "probes.schema.json",
         "probes.registry.json", "frames.schema.json", "CHANGELOG.md"]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "presnap"
    data = {
        "tag": tag,
        "ts": datetime.now().isoformat(timespec="seconds"),
        "dir": str(BB),
        "files": {f: sha256(BB / f) for f in FILES if (BB / f).exists()},
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUT_DIR / f"t9n6d_public_{tag}_sha256.json"
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    print("written", dest)


if __name__ == "__main__":
    main()
