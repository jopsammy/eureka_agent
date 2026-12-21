# -*- coding: utf-8 -*-
"""F17 R5 B1 器械：M7 补丁开关（红先证两跑用）。

- snapshot：保存当前（M7 已修复）源文件快照 → SessionMessageService.ts.m7fixed.bak
- revert  ：从现场源文件移除 M7 三处补丁（还原修前形态；red 跑用）
- restore ：从快照恢复修复形态（green 跑用）

安全：全部基于精确锚点串替换 + 存在性断言（fail-loud，不静默改错）。
"""
import shutil
import sys
from pathlib import Path

LIVE = Path(r"d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\SessionMessageService.ts")
BAK = Path(r"d:\eureka_agent\test_reports\f17_r5\SessionMessageService.ts.m7fixed.bak")

FLAG_FIXED = (
    "    let finished = false\n"
    "    // F17 R5 M7（2026-10-06，变更档 20261006_模块0_F17R5B1终态合成修复.md）：本流是否\n"
    "    // 已发出过终态 chunk（finish/abort/error）——complete/cancelled 收口补帧的幂等前置。\n"
    "    let terminalChunkSent = false\n"
)
FLAG_ORIG = "    let finished = false\n"

MARK_FIXED = (
    "                // F17 R5 M7：终态 chunk 标记（幂等前置；正常回合由 step.ended 先发 finish）。\n"
    "                if (chunk.type === 'finish' || chunk.type === 'abort' || chunk.type === 'error') {\n"
    "                  terminalChunkSent = true\n"
    "                }\n"
)

COMPLETE_HEAD = "              case 'complete': {\n                cleanup()\n"
COMPLETE_TAIL = "                controller.close()\n"
CANCELLED_HEAD = "              case 'cancelled': {\n                cleanup()\n"


def snapshot():
    BAK.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LIVE, BAK)
    print(f"[snapshot] {LIVE} -> {BAK}")


def revert():
    if not BAK.exists():
        snapshot()
    txt = LIVE.read_text(encoding="utf-8")
    assert FLAG_FIXED in txt, "revert: flag anchor not found (already reverted?)"
    txt = txt.replace(FLAG_FIXED, FLAG_ORIG, 1)
    assert MARK_FIXED in txt, "revert: mark anchor not found"
    txt = txt.replace(MARK_FIXED, "", 1)
    for head, tail in ((COMPLETE_HEAD, COMPLETE_TAIL), (CANCELLED_HEAD, COMPLETE_TAIL)):
        i = txt.index(head) + len(head)
        j = txt.index(tail, i)
        assert "F17 R5 M7" in txt[i:j], f"revert: synthesis block not found after {head[:30]!r}"
        txt = txt[:i] + txt[j:]
    assert "terminalChunkSent" not in txt, "revert: residual terminalChunkSent"
    assert "F17 R5 M7" not in txt, "revert: residual M7 markers"
    LIVE.write_text(txt, encoding="utf-8")
    print(f"[revert] M7 removed from {LIVE}")


def restore():
    assert BAK.exists(), "restore: snapshot missing"
    shutil.copy2(BAK, LIVE)
    txt = LIVE.read_text(encoding="utf-8")
    assert "terminalChunkSent" in txt and "F17 R5 M7" in txt, "restore: M7 not present after restore"
    print(f"[restore] M7 restored to {LIVE}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    {"snapshot": snapshot, "revert": revert, "restore": restore}.get(mode, lambda: sys.exit(f"unknown mode {mode!r}"))()
