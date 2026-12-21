"""Skill 发现与索引（对齐 opencode skill/index.ts + Skill.fmt）。

- ``discover_skills(dirs)``：递归扫描 ``**/SKILL.md``，解析 frontmatter 的
  ``name`` / ``description``；非法 / 缺 name 的条目**跳过不崩**。
- ``format_available_skills(skills)``：产出 ``<available_skills>`` 块
  （name / description / location），与 opencode 的 system 注入格式一致。

仅读取技能元数据，不执行任何技能；供 ``prompt_assembly``（system 索引）与
``builtin_tools``（skill 工具发现回退）复用。
"""

from __future__ import annotations

import os
from pathlib import Path

try:  # pyyaml 可选：缺失时回退到最小解析（不阻断能力）
    import yaml as _yaml
except Exception:  # noqa: BLE001
    _yaml = None


def _default_repo_root() -> Path:
    # session -> 模块i -> modules -> 工程根
    return Path(__file__).resolve().parents[3]


def _split_frontmatter(text: str) -> tuple[str, str]:
    """切出 YAML frontmatter 与正文；无 frontmatter 返回 ("", text)。"""
    raw = text.lstrip("\ufeff")
    if not raw.startswith("---"):
        return "", raw
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return "", raw
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1:])
    return "", raw


def _parse_frontmatter(text: str) -> dict:
    block, _body = _split_frontmatter(text)
    if not block.strip():
        return {}
    if _yaml is not None:
        try:
            data = _yaml.safe_load(block)
            return data if isinstance(data, dict) else {}
        except Exception:  # noqa: BLE001 - 非法 YAML 跳过
            return {}
    # 最小回退：只认 key: value 单行
    out: dict = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and value:
            out[key] = value
    return out


def _read_skill(skill_md: Path) -> dict | None:
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    meta = _parse_frontmatter(text)
    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        return None
    description = meta.get("description")
    description = description.strip() if isinstance(description, str) else None
    try:
        location = str(skill_md.resolve())
        base_dir = str(skill_md.resolve().parent)
    except OSError:
        location = str(skill_md)
        base_dir = str(skill_md.parent)
    return {
        "name": name.strip(),
        "description": description,
        "location": location,
        "base_dir": base_dir,
    }


def discover_skills(dirs, *, repo_root: str | os.PathLike | None = None) -> list[dict]:
    """扫描 ``dirs`` 下所有 ``SKILL.md``，返回按 name 排序的技能列表（同名首个生效）。"""
    root = Path(repo_root) if repo_root is not None else _default_repo_root()
    roots: list[Path] = []
    for item in dirs or ():
        if not item:
            continue
        path = Path(item)
        if not path.is_absolute():
            path = root / path
        roots.append(path)

    found: dict[str, dict] = {}
    for base in roots:
        if not base.is_dir():
            continue
        for skill_md in sorted(base.glob("**/SKILL.md")):
            info = _read_skill(skill_md)
            if info is None:
                continue
            found.setdefault(info["name"], info)
    return sorted(found.values(), key=lambda item: item["name"])


def _xml_escape(value: str) -> str:
    return (str(value).replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;"))


def format_available_skills(skills: list[dict] | None) -> str:
    """产出 ``<available_skills>`` 块；无可用（或均无 description）返回空串。"""
    described = [s for s in (skills or []) if s.get("description")]
    described.sort(key=lambda item: str(item.get("name") or ""))
    if not described:
        return ""
    lines = ["<available_skills>"]
    for skill in described:
        lines.extend([
            "  <skill>",
            f"    <name>{_xml_escape(skill.get('name') or '')}</name>",
            f"    <description>{_xml_escape(skill.get('description') or '')}</description>",
            f"    <location>{_xml_escape(skill.get('location') or '')}</location>",
            "  </skill>",
        ])
    lines.append("</available_skills>")
    return "\n".join(lines)
