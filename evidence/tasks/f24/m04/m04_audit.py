# -*- coding: utf-8 -*-
"""f24 · M-04 覆盖断言审计 / 基线回填（表内四要素 + 来源计数对齐）。

用法：
    python test_reports/f24/m04/m04_audit.py            # 只读审计（默认）
    python test_reports/f24/m04/m04_audit.py --fill     # 回填 §五 基线值占位（R-00 对照锚）

判据（M-04 独立闭合）：
1. §5.1 语义 21 行（CS-01..CS-18 + CS-19-a/b/c）；来源 = 19 CS 面（CS-19 拆 3）。
2. §5.2 坑 61 行；来源 = f13 `20_缺陷与修复台账.md` 实算 61 行（D-*/OB-* 表行）逐项对齐。
3. §5.3 动作 71 行（T17-1..4 + case1..67），编号连续无缺无重。
4. 每行四要素齐备：通道归属 ∈ {A,B,A+B}；判据非空；复算命令非空；基线值非占位。
5. 红锚不以独立条目另列（由对应 D-*/OB-* 行的判据/复算承载），统计承载行数。
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
from typing import Dict, List, Tuple

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)
))))
_MAP = os.path.join(
    _ROOT, ".trae", "specs", "f24-dual-channel-suite", "ledger", "semantic_map.md"
)
_F13_LEDGER = os.path.join(
    _ROOT, ".trae", "documents", "f13-infra-sweep", "ledger", "20_缺陷与修复台账.md"
)
_R00_COUNTS = os.path.join(_ROOT, "test_reports", "f24", "baseline", "counts_20261017.txt")

# R-00 §2.1 对照锚（来源 counts_20261017.txt；静态文件/近似用例）
_R00_AREAS: Dict[str, Tuple[int, int]] = {
    "py:modules": (51, 1194),
    "py:tests": (15, 103),
    "probes:test_reports-py": (2417, 0),
    "ts:cherry-main": (184, 1915),
    "ts:cherry-renderer": (339, 4022),
    "ts:m8-ide-panel": (50, 334),
    "ts:m9-watcher-host": (32, 170),
    "ts:m10-blackbox": (32, 412),
}
_TOTAL = (726, 8713)

_SECTIONS = {
    "5.1": ("### 5.1", "### 5.2"),
    "5.2": ("### 5.2", "### 5.3"),
    "5.3": ("### 5.3", "## 六"),
}
_PLACEHOLDER = "（R-00 回填）"
_VALID_CHANNELS = {"A", "B", "A+B"}
_EXPECTED_ROWS = {"5.1": 21, "5.2": 61, "5.3": 71}
_ACTION_ID = re.compile(r"^(T17-[1-4]|case([1-9]|[1-6][0-9]|7[0-7]))$")


def _read(path: str) -> str:
    return io.open(path, encoding="utf-8").read()


def _section_lines(lines: List[str], start: str, end: str) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    active = False
    for idx, line in enumerate(lines):
        if line.startswith(start):
            active = True
            continue
        if active and line.startswith(end):
            break
        if active:
            out.append((idx, line))
    return out


def _split_row(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _malformed(lines: List[str], start: str, end: str) -> List[int]:
    """段内所有表格行必须恰 10 列；返回列数异常的物理行号（1-based）。"""
    bad: List[int] = []
    for idx, line in _section_lines(lines, start, end):
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if cells[0] in ("id",) or set(cells[0]) <= set("-: "):
            continue
        if len(cells) != 10:
            bad.append(idx + 1)
    return bad


def _rows(lines: List[str], start: str, end: str) -> List[Tuple[int, List[str]]]:
    rows: List[Tuple[int, List[str]]] = []
    for idx, line in _section_lines(lines, start, end):
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if len(cells) != 10:
            continue
        if cells[0] in ("id",) or set(cells[0]) <= set("-: "):
            continue
        rows.append((idx, cells))
    return rows


_ANCHOR_RE = re.compile(
    r"D-[A-Za-z0-9]+|OB-\d+|ledger/\d+|B8|F5|F6-γ|C4|T7\.5|T\d+|D1|"
    r"registry|H\d+|Q\d+|C\d+|GN-004|E\d+"
)
_EXPECTED_OPEN = ["case2", "case5", "case6", "case12", "case49"]


def _final_assert_issues(text: str) -> List[str]:
    """§九 定稿断言与实体一致性（实算，非字符串存在性）。

    §1.3 注4 唯一锚族规则：非「无」41 行 = 36 行含锚 + 5 行无锚开放。
    §九 文本同时须列出 36/5 与 5 个开放 id。
    """
    issues: List[str] = []
    if "## 九" not in text:
        return ["9.missing_section"]
    lines = text.splitlines()
    rows: List[List[str]] = []
    for start, end in _SECTIONS.values():
        rows.extend(c for _, c in _rows(lines, start, end))
    non = [c for c in rows if c[9] not in ("无", "")]
    anchored = [c for c in non if _ANCHOR_RE.search(c[9])]
    open_ids = sorted(c[0] for c in non if not _ANCHOR_RE.search(c[9]))
    if len(non) != 41:
        issues.append("9.non_wu_count: %d != 41" % len(non))
    if len(anchored) != 36:
        issues.append("9.anchored_count: %d != 36" % len(anchored))
    if open_ids != sorted(_EXPECTED_OPEN):
        issues.append("9.open_ids: %s != %s" % (open_ids, sorted(_EXPECTED_OPEN)))
    sec = text.split("## 九", 1)[1]
    for needle in ("36 行含", "5 行无锚"):
        if needle not in sec:
            issues.append("9.final_assert_missing: %s" % needle)
    for ref in _EXPECTED_OPEN:
        if ref not in sec:
            issues.append("9.open_item_missing: %s" % ref)
    return issues


def _area_for(command: str) -> str:
    c = command
    if "modules/模块8" in c or "modules\\模块8" in c:
        return "ts:m8-ide-panel"
    if "modules/模块9" in c or "modules\\模块9" in c:
        return "ts:m9-watcher-host"
    if "modules/模块10" in c or "modules\\模块10" in c:
        return "ts:m10-blackbox"
    if re.search(r"modules[/\\]模块[0-6]", c):
        return "py:modules"
    if "tests/" in c or "tests\\" in c:
        return "py:tests"
    if "cherry-studio" in c and ("renderer" in c or "browser" in c):
        return "ts:cherry-renderer"
    if "cherry-studio" in c:
        return "ts:cherry-main"
    if "test_reports" in c:
        return "probes:test_reports-py"
    return ""


def _baseline_text(command: str) -> str:
    area = _area_for(command)
    if area and area in _R00_AREAS:
        files, cases = _R00_AREAS[area]
        return "R-00[%s]=%d/%d" % (area, files, cases)
    return "R-00[总账]=%d/%d" % _TOTAL


def _f13_rows() -> List[str]:
    rows: List[str] = []
    for line in _read(_F13_LEDGER).splitlines():
        m = re.match(r"\| (D-[^| ]+|OB-\d+) \|", line)
        if m:
            rows.append(m.group(1))
    return rows


def _sequence_check(ids: List[str]) -> Dict[str, List[str]]:
    """动作谱编号断言：T17-1..4 + case1..67，缺/余/重/非法 id 全部报出。"""
    issues: Dict[str, List[str]] = {"missing": [], "extra": [], "dup": [], "invalid": []}
    seen = set()
    for i in ids:
        if i in seen:
            issues["dup"].append(i)
        seen.add(i)
        if not _ACTION_ID.match(i):
            issues["invalid"].append(i)
    for n in range(1, 5):
        if "T17-%d" % n not in seen:
            issues["missing"].append("T17-%d" % n)
    for n in range(1, 68):
        if "case%d" % n not in seen:
            issues["missing"].append("case%d" % n)
    for i in seen:
        if not _ACTION_ID.match(i):
            issues["extra"].append(i)
    return issues


def audit(text: str | None = None) -> Dict[str, object]:
    raw = text if text is not None else _read(_MAP)
    lines = raw.splitlines()
    pools = {k: _rows(lines, *v) for k, v in _SECTIONS.items()}
    result: Dict[str, object] = {}
    all_issues: List[str] = []

    for key, rows in pools.items():
        ids = [c[0] for _, c in rows]
        dup = sorted({i for i in ids if ids.count(i) > 1})
        bad_channel = [i for i, c in rows if c[4] not in _VALID_CHANNELS]
        empty_criterion = [c[0] for _, c in rows if not c[5]]
        empty_command = [c[0] for _, c in rows if not c[6]]
        placeholder = [c[0] for _, c in rows if c[7] == _PLACEHOLDER or not c[7]]
        empty_source = [c[0] for _, c in rows if not c[3]]
        empty_semantic = [c[0] for _, c in rows if not c[1]]
        empty_unattributed = [c[0] for _, c in rows if not c[9]]
        malformed = _malformed(lines, *_SECTIONS[key])
        if malformed:
            all_issues.append("%s.malformed_rows(1-based): %s" % (key, malformed))
        if empty_source:
            all_issues.append("%s.empty_source: %s" % (key, empty_source[:8]))
        if empty_semantic:
            all_issues.append("%s.empty_semantic: %s" % (key, empty_semantic[:8]))
        if empty_unattributed:
            all_issues.append(
                "%s.empty_unattributed: %s" % (key, empty_unattributed[:8])
            )
        if len(rows) != _EXPECTED_ROWS[key]:
            all_issues.append(
                "%s.row_count: %d != expected %d"
                % (key, len(rows), _EXPECTED_ROWS[key])
            )
        result[key] = {
            "rows": len(rows),
            "duplicate_ids": dup,
            "bad_channel": bad_channel,
            "empty_criterion": empty_criterion,
            "empty_command": empty_command,
            "baseline_placeholder": placeholder,
        }
        for label, items in (
            ("duplicate_ids", dup),
            ("bad_channel", bad_channel),
            ("empty_criterion", empty_criterion),
            ("empty_command", empty_command),
            ("baseline_placeholder", placeholder),
        ):
            if items:
                all_issues.append("%s.%s: %s" % (key, label, items[:8]))

    sem_ids = [c[0] for _, c in pools["5.1"]]
    pit_ids = [c[0] for _, c in pools["5.2"]]
    act_ids = [c[0] for _, c in pools["5.3"]]

    expected_sem = ["CS-%02d" % n for n in range(1, 19)] + [
        "CS-19-a", "CS-19-b", "CS-19-c",
    ]
    sem_missing = [i for i in expected_sem if i not in sem_ids]
    sem_extra = [i for i in sem_ids if i not in expected_sem]
    if sem_missing or sem_extra:
        all_issues.append("5.1 来源对齐失败 missing=%s extra=%s" % (sem_missing, sem_extra))

    f13_ids = _f13_rows()
    pit_missing = [i for i in f13_ids if i not in pit_ids]
    pit_extra = [i for i in pit_ids if i not in f13_ids]
    if pit_missing or pit_extra:
        all_issues.append("5.2 来源对齐失败 missing=%s extra=%s" % (pit_missing, pit_extra))

    seq = _sequence_check(act_ids)
    if seq["missing"] or seq["extra"] or seq["dup"] or seq["invalid"]:
        all_issues.append("5.3 编号序列失败 %s" % seq)

    red_anchor_rows = sum(
        1 for _, c in pools["5.2"]
        if any(k in (c[5] + c[6]) for k in ("红先证", "消融", "红锚", "red"))
    )

    channel_split: Dict[str, int] = {}
    for _, cells in pools["5.1"] + pools["5.2"] + pools["5.3"]:
        channel_split[cells[4]] = channel_split.get(cells[4], 0) + 1

    result["source_counts"] = {
        "semantic_rows": len(sem_ids),
        "semantic_source": 19,
        "semantic_split": "CS-19 -> a/b/c (3)",
        "pit_rows": len(pit_ids),
        "f13_ledger_rows": len(f13_ids),
        "action_rows": len(act_ids),
        "action_source": 4 + 67,
        "red_anchor_rows_embedded": red_anchor_rows,
        "channel_split": channel_split,
    }
    final_issues = _final_assert_issues(raw)
    result["final_assert"] = final_issues
    all_issues.extend(final_issues)
    result["issues"] = all_issues
    return result


def _mutate(lines: List[str], row_id: str, col: int, value: str) -> List[str]:
    out = list(lines)
    for idx, ln in enumerate(out):
        if ln.startswith("| %s |" % row_id):
            cells = _split_row(ln)
            cells[col] = value
            out[idx] = "| " + " | ".join(cells) + " |"
            break
    return out


def selftest() -> int:
    """红先证两跑（判据非恒真）：每类断言都必须能红，GREEN 原文零 issue。"""
    text = _read(_MAP)
    lines = text.splitlines()
    checks: List[Tuple[str, bool]] = []

    # RED-1 基线占位
    r = audit("\n".join(_mutate(lines, "CS-01", 7, _PLACEHOLDER)))
    checks.append(("RED-1 基线占位", any("baseline_placeholder" in i for i in r["issues"])))

    # RED-2 坑行缺失（来源对齐）
    r = audit("\n".join(ln for ln in lines if not ln.startswith("| OB-35 |")))
    checks.append(("RED-2 坑行缺失", any("5.2 来源对齐失败" in i for i in r["issues"])))

    # RED-3a 动作余项（10 列 + 行数）
    insert_at = next((i for i, ln in enumerate(lines) if ln.startswith("## 六")), len(lines))
    extra = list(lines)
    extra.insert(
        insert_at,
        "| U9-extra | 注入余项 | 动作 | 无 | A | 判据 | `echo x` | R-00[总账]=726/8713 | — | 无 |",
    )
    r = audit("\n".join(extra))
    checks.append(("RED-3a 动作余项", any("row_count" in i for i in r["issues"])))

    # RED-3b 非法 id（保持行数不变 → 只能由 id 白名单检出）
    r = audit("\n".join(_mutate(lines, "case67", 0, "U9-extra")))
    checks.append(("RED-3b 非法 id", any("编号序列失败" in i for i in r["issues"])))

    # RED-4 非法通道
    r = audit("\n".join(_mutate(lines, "CS-02", 4, "X")))
    checks.append(("RED-4 非法通道", any("bad_channel" in i for i in r["issues"])))

    # RED-5 判据清空
    r = audit("\n".join(_mutate(lines, "CS-03", 5, "")))
    checks.append(("RED-5 判据清空", any("empty_criterion" in i for i in r["issues"])))

    # RED-6 复算命令清空
    r = audit("\n".join(_mutate(lines, "CS-04", 6, "")))
    checks.append(("RED-6 复算命令清空", any("empty_command" in i for i in r["issues"])))

    # RED-7 重复 id
    r = audit("\n".join(_mutate(lines, "case67", 0, "case66")))
    checks.append(("RED-7 重复 id", any("duplicate_ids" in i for i in r["issues"])))

    # RED-8 列数异常（9 列）不得被静默丢弃
    bad = list(lines)
    bad.insert(
        insert_at,
        "| U9-malformed | 少列 | 动作 | 无 | A | 判据 | `echo x` | R-00[总账]=726/8713 | 无 |",
    )
    r = audit("\n".join(bad))
    checks.append(("RED-8 列数异常", any("malformed_rows" in i for i in r["issues"])))

    # RED-9 来源证据清空
    r = audit("\n".join(_mutate(lines, "CS-05", 3, "")))
    checks.append(("RED-9 来源证据清空", any("empty_source" in i for i in r["issues"])))

    # RED-10 §九 定稿断言缺少开放项 id
    head, tail = text.split("## 九", 1)
    r = audit(head + "## 九" + tail.replace("case2", "caseX"))
    checks.append(
        ("RED-10 定稿断言漏开放项", any("9.open_item_missing" in i for i in r["issues"]))
    )

    # GREEN 原文
    g = audit(text)
    checks.append(("GREEN 原文", g["issues"] == []))

    for label, ok in checks:
        print("%s -> %s" % (label, "OK" if ok else "FAIL"))
    return 0 if all(ok for _, ok in checks) else 1


def fill_baselines() -> int:
    lines = _read(_MAP).splitlines()
    filled = 0
    for key, (start, end) in _SECTIONS.items():
        for idx, cells in _rows(lines, start, end):
            if cells[7] != _PLACEHOLDER:
                continue
            cells[7] = _baseline_text(cells[6])
            lines[idx] = "| " + " | ".join(cells) + " |"
            filled += 1
    io.open(_MAP, "w", encoding="utf-8", newline="").write("\n".join(lines) + "\n")
    return filled


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    if "--fill" in sys.argv:
        n = fill_baselines()
        print("FILLED %d baseline cells（R-00 对照锚）" % n)
    result = audit()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result["issues"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
