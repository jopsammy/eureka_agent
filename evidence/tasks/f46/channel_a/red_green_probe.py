"""f46 P5a 红先证探针（两跑制）：先证 on 断言能红，再证能绿。

用法（经 ``test_reports/_harness/test_entry_adapter.py`` 执行）：
    python red_green_probe.py red    # 强制 off，却断言提示存在 -> AssertionError（期望 rc=1）
    python red_green_probe.py green  # 打开提示，断言提示存在 -> 通过（期望 rc=0）

判据：同一断言在 off 下必须红、在 on 下必须绿；两跑同时成立才算判据非恒真。
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

_SESSION = Path(__file__).resolve().parents[3] / "modules" / "模块i_EurekaProkaryon" / "session"
sys.path.insert(0, str(_SESSION))

import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402

_HINT = "本系统属于 windows 系统，是中文系统。"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _repo(root: Path) -> ExecConfig:
    _write(root / ".eureka" / "rules" / "rules-0.md", "RULE-BODY-0")
    _write(root / "active.md", "SEGMENT-BODY")
    _write(root / ".eureka" / "skills" / "skill-a" / "SKILL.md",
           "---\nname: skill-a\ndescription: Skill A description\n---\nbody\n")
    return ExecConfig(
        repo_root=str(root),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )


def main(mode: str) -> int:
    root = Path(tempfile.mkdtemp(prefix="f46_redgreen_"))
    cfg = _repo(root)
    sess = SimpleNamespace(agent="eureka")
    prompt_assembly._CACHE.clear()

    os.environ["EUREKA_SYSTEM_HINT_OS"] = "windows"
    os.environ["EUREKA_SYSTEM_HINT_CHINESE"] = "true"
    if mode == "red":
        os.environ["EUREKA_SYSTEM_HINT"] = "off"
    elif mode == "green":
        os.environ["EUREKA_SYSTEM_HINT"] = "on"
    else:
        print(f"unknown mode: {mode}", file=sys.stderr)
        return 2

    text = build_system_text(sess, cfg) or ""
    print(f"[{mode.upper()}] hint_present={_HINT in text!r}")
    assert _HINT in text, f"[{mode.upper()}] 期望提示存在但缺失"
    print(f"[{mode.upper()}] OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
