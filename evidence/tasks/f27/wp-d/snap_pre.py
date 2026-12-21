# -*- coding: utf-8 -*-
"""f27 WP-D（B1/IS1）改前快照：4 个既有文件原文 + SHA256 MANIFEST。

用法：python test_reports/f27/wp-d/snap_pre.py
输出：test_reports/f27/wp-d/snapshots/pre/（逐文件原文）+ MANIFEST.md（SHA256）
"""
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHERRY = ROOT / "cherry-studio-v1.9"
OUT = Path(__file__).resolve().parent / "snapshots" / "pre"

TARGETS = [
    "src/main/services/agents/services/channels/sessionStreamIpc.ts",
    "src/main/services/agents/services/EurekaAgentService.ts",
    "src/preload/index.ts",
    "vitest.config.ts",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = [
        "# f27 WP-D 改前快照 MANIFEST（SHA256）",
        "",
        "| 相对路径 | SHA256 | 字节数 |",
        "|---|---|---|",
    ]
    for rel in TARGETS:
        src = CHERRY / rel
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        lines.append("| %s | %s | %d |" % (rel, sha256(src), src.stat().st_size))
    (OUT / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("snapshot ok ->", OUT)


if __name__ == "__main__":
    main()
