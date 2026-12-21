# -*- coding: utf-8 -*-
"""F44-C 技能一般化扫描器（通道 A / FC5 契约 oracle）。

判据：`.eureka/skills/**` 中不得出现「eureka 仓操作性硬编码路径」。
扫描面：**整个 skill 目录树** `<skills_root>/<skill>/**`（含 SKILL.md / references / scripts / assets 等文本文件）。
排除：任意 `HISTORY.md`；非 UTF-8 / 二进制文件（无法判定即跳过）。

禁止 token（命中即违规）：
  - 绝对路径 `D:\\eureka_agent` / `D:/eureka_agent` / `/d/eureka_agent` 等（任意盘符 + 任意斜杠形态）
  - `modules/` `modules\\`、`.trae/` `.trae\\`、`test_reports/` `test_reports\\`、`cherry-studio-v1.9`

白名单（历史豁免仅限 `references/`，防 scripts/SKILL 借标记藏操作性路径）：
  - `references/` 下含 `[historical example]` 的行（整行跳过）
  - `references/` 下文件前 8 行含 `[historical example]` 的文件（整文件为历史示例，跳过）
  - `eureka-migration/` 下 `.trae/` / `.trae\\` 为迁移源语义，允许；其余 token 仍受限
  - `public/`、`.eureka/` 天然不被本规则命中（允许）

判定值：命中=FAIL（退出码 1），零命中=PASS（退出码 0），读错=ERROR（退出码 2）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SKILLS_ROOT = ROOT / ".eureka" / "skills"

HIST_MARK = "[historical example]"
HIST_HEAD_LINES = 8

# 绝对仓路径（任意盘符 / 斜杠形态，大小写不敏感）
ABS_RE = re.compile(r"[A-Za-z]:[\\/]+eureka_agent|/d/eureka_agent", re.I)
# 仓内操作性相对路径 token（前导非 . \w，斜杠正/反皆捕获）
TOKEN_RE = re.compile(
    r"(?:^|[^.\w])(modules[\\/]|\.trae[\\/]|test_reports[\\/]|cherry-studio-v1\.9)",
    re.M,
)

TEXT_SUFFIXES = {".md", ".markdown", ".py", ".yaml", ".yml", ".json", ".jsonl",
                 ".txt", ".sh", ".ps1", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".toml",
                 ".html", ".htm", ".css", ".xml", ".ini", ".cfg"}

# 引号内「裸目录字面量」（无尾斜杠），如 os.walk('modules') / Path("test_reports")
BARE_RE = re.compile(
    r"""['"](?:[^'"\n]*[/\\])?(modules|test_reports|\.trae|cherry-studio[^'"\n]*)['"]"""
)


def _iter_skill_files(skills_root: Path, skills_filter=None):
    """扫描整个 skill 目录树（不只是 SKILL.md/references/scripts），排除 HISTORY.md。"""
    if not skills_root.is_dir():
        return
    for skill_dir in sorted(p for p in skills_root.iterdir() if p.is_dir()):
        if skills_filter and skill_dir.name not in skills_filter:
            continue
        for f in sorted(skill_dir.rglob("*")):
            if not f.is_file():
                continue
            if f.name == "HISTORY.md":
                continue
            if f.suffix.lower() not in TEXT_SUFFIXES:
                continue
            yield skill_dir.name, f


def _read_text(path: Path):
    raw = path.read_bytes()
    if not raw.strip():
        return ""
    if b"\x00" in raw[:4096]:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _is_file_historical(text: str) -> bool:
    head = text.splitlines()[:HIST_HEAD_LINES]
    return any(HIST_MARK in ln.lower() for ln in head)


def scan(skills_root: Path | None = None, skills_filter=None):
    """返回违规列表 [{skill, file, line, token, text}]。"""
    skills_root = Path(skills_root) if skills_root else DEFAULT_SKILLS_ROOT
    violations = []
    for skill, path in _iter_skill_files(skills_root, skills_filter):
        text = _read_text(path)
        if text is None:
            continue
        rel = path.relative_to(skills_root).as_posix()
        is_ref = "/references/" in "/" + rel
        # 历史豁免（文件级 / 行级）仅限 references/——防 scripts/SKILL 借标记藏操作性路径
        if is_ref and _is_file_historical(text):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if is_ref and HIST_MARK in line.lower():
                continue
            hits = []
            if ABS_RE.search(line):
                hits.append(ABS_RE.search(line).group(0))
            for m in TOKEN_RE.finditer(line):
                tok = m.group(1)
                if skill == "eureka-migration" and tok.startswith(".trae"):
                    continue  # 迁移源语义白名单（仅 .trae）
                hits.append(tok)
            for m in BARE_RE.finditer(line):
                tok = m.group(1)
                if skill == "eureka-migration" and tok.startswith(".trae"):
                    continue
                hits.append(tok)
            if hits:
                violations.append({
                    "skill": skill,
                    "file": rel,
                    "line": lineno,
                    "token": hits[0],
                    "text": line.strip()[:240],
                })
    return violations


def _format(violations):
    if not violations:
        return "PASS: 0 operational hardcode violations"
    out = ["FAIL: %d operational hardcode violation(s)" % len(violations)]
    for v in violations:
        out.append("  {file}:{line}  [{token}]  {text}".format(**v))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="F44-C skill generality scanner")
    ap.add_argument("--skills-root", default=None, help="override skills root")
    ap.add_argument("--skills", nargs="*", default=None, help="only these skill dir names")
    ap.add_argument("--json", default=None, help="write violations JSON here")
    args = ap.parse_args(argv)

    root = Path(args.skills_root) if args.skills_root else DEFAULT_SKILLS_ROOT
    try:
        violations = scan(root, args.skills)
    except OSError as e:
        print("ERROR: %s" % e)
        return 2

    if args.json:
        Path(args.json).write_text(
            json.dumps(violations, ensure_ascii=False, indent=2), encoding="utf-8")
    print(_format(violations))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
