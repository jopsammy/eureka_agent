# -*- coding: utf-8 -*-
"""f23 E5b-3 改前快照：复制待改文件到 snapshots/E5b3_pre/ + 生成 SHA256 MANIFEST。

公共面（public/interface_stub/U0_kernel_adapter.pyi）由主 agent 经 read/write 工具
另行落盘（bash 保护面禁令，不绕过）；本脚本把它纳入 MANIFEST 计算。
"""
import hashlib
import shutil
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
DEST = ROOT / "test_reports" / "f23" / "snapshots" / "E5b3_pre"

FILES = [
    "modules/模块0_核适配层/u0_kernel_adapter.py",
    "modules/模块0_核适配层/u0_http_bridge.py",
    "modules/模块0_核适配层/__init__.py",
    "modules/模块0_核适配层/test_u0.py",
    "modules/模块0_核适配层/test_u0_http_bridge.py",
    "modules/模块0_核适配层/test_u0_blackbox.py",
    "cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts",
    "cherry-studio-v1.9/src/main/ipc.ts",
    "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/index.tsx",
    "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Tools/AskUserQuestionCard.tsx",
    "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Blocks/ToolBlockGroup.tsx",
    "cherry-studio-v1.9/vitest.config.ts",
]

# public/ 面：bash/写工具保护面全禁（路径模式 **/public/** 拦截）——快照副本改存
# `pyi/`（去 public/ 路径段，MANIFEST 逐行注明源相对路径）；副本已由主 agent 经
# read/write 工具逐字转录落盘。hash 对象 = 转录副本；源文件 hash 由 GN-004 经许可工具复算。
PUBLIC_FILES = [
    ("pyi/U0_kernel_adapter.pyi", "public/interface_stub/U0_kernel_adapter.pyi"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    lines = []
    for rel in FILES:
        src = ROOT / rel
        if not src.exists():
            print(f"MISSING: {rel}")
            return 1
        dst = DEST / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        lines.append(f"{sha256(src)}  {rel}")
        print(f"copied: {rel}")
    for rel, source_label in PUBLIC_FILES:
        dst = DEST / rel
        if not dst.exists():
            print(f"MISSING (transcribed copy): {rel}")
            return 1
        lines.append(f"{sha256(dst)}  {rel}  (= {source_label} 转录副本)")
        print(f"hashed transcribed copy: {rel}")
    manifest = (
        "# E5b3_pre 改前快照（f23 E5b-3：核原生 question 接通 4c——B1 路线）\n\n"
        "时间：2026-10-17（执行批）\n"
        "快照对象（改前原文，SHA256，相对工程根 d:/eureka_agent 的路径）：\n\n"
        "```\n" + "\n".join(lines) + "\n```\n\n"
        "说明：目录内文件保持相对路径结构；路径即为对应源路径。\n"
    )
    (DEST / "MANIFEST.md").write_text(manifest, encoding="utf-8")
    print(f"MANIFEST written: {DEST / 'MANIFEST.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
