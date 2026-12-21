"""R15 W1-E13 · `contracts/authority_layers.md` R1 终态唯一性 run 级契约测试（防漂移）。

判据（委派契约 A-C）：

- A：R1 的终态唯一性按 ``(aggregate_id, run_start_seq)`` 计数（每 run 恰好 1 条 terminal），
  不得再写「每 aggregate 恰好 1」/ 按 aggregate 单独分组的 ``count(*) <> 1``。
- B：与 ``event/ddl.sql`` / ``event/store.py`` 的 ``event_run_terminal`` / 唯一索引一致；
  文本须说明「旧历史单 run 仍成立、run 复活后多条 terminal 属正常」。
- C：本测试解析 R1 文本，断言 ``run_start_seq`` 存在且无 aggregate 级唯一计数口径；
  **契约更新前 FAIL、更新后 PASS**（同一测试同一断言，两跑制）。

只读文本，不导入 ``event.store``（避免 ``_freeze`` / 包路径副作用）。
器械自检：R1 区段长度 / GROUP BY 子句数 / 关键字命中数落 ``instrumentation.json`` 并断言 > 0
（观测动作确实发生；锚点命中数为 0 时不得报产品红/绿）。

时间墙：``session/conftest.py``（单例 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
证据：``EUREKA_R15_E13_PHASE=red|green`` → ``test_reports/r15/w1/e13/<phase>/``。
"""

from __future__ import annotations

import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))

_AUTHORITY_MD = os.path.join(_MODULE_DIR, "contracts", "authority_layers.md")
_DDL_SQL = os.path.join(_MODULE_DIR, "event", "ddl.sql")
_STORE_PY = os.path.join(_MODULE_DIR, "event", "store.py")

_EVIDENCE_ROOT = os.path.join(_REPO_ROOT, "evidence", "tasks", "r15", "w1", "e13")
_PHASE = os.environ.get("EUREKA_R15_E13_PHASE", "green")

# R1 段落边界：从「R1: 终态唯一性」标记到「R2: seq 空洞」标记（契约更新前后均稳定）。
_R1_MARK = "-- R1: 终态唯一性"
_R1_END_MARK = "-- R2: seq 空洞"


# ---------------------------------------------------------------------------
# IO + 证据
# ---------------------------------------------------------------------------
def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _evidence(name: str, payload: dict) -> None:
    """先落证据再断言：RED（断言失败）也留下可复核的原始观测。"""
    root = os.path.join(_EVIDENCE_ROOT, _PHASE)
    try:
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
    except OSError:
        pass  # 证据落盘失败不得改变判定；断言原文承担


def _r1_section(text: str) -> str:
    """提取 R1「终态唯一性」区段原文（不含 R2 段）。"""
    start = text.find(_R1_MARK)
    if start < 0:
        return ""
    end = text.find(_R1_END_MARK, start)
    return text[start:end] if end > start else text[start:]


def _group_by_clauses(section: str) -> list[str]:
    """R1 段内所有 GROUP BY 子句（截到行尾，供逐条判 run 键）。"""
    return [clause.strip() for clause in re.findall(r"GROUP\s+BY\s+([^\n;]+)", section, re.I)]


# ---------------------------------------------------------------------------
# 器械自检（观测动作发生性）
# ---------------------------------------------------------------------------
def test_instrumentation_self_check():
    text = _read(_AUTHORITY_MD)
    section = _r1_section(text)
    group_by = _group_by_clauses(section)

    counts = {
        "phase": _PHASE,
        "authority_md_chars": len(text),
        "r1_section_chars": len(section),
        "r1_group_by_clauses": group_by,
        "r1_run_key_hits": section.count("run_start_seq"),
        "r1_run_terminal_hits": section.count("event_run_terminal"),
        "r1_terminal_mark_hits": text.count(_R1_MARK),
        "ddl_sql_chars": len(_read(_DDL_SQL)),
        "store_py_chars": len(_read(_STORE_PY)),
        "paths": {"authority_md": _AUTHORITY_MD, "ddl_sql": _DDL_SQL, "store_py": _STORE_PY},
    }
    _evidence("instrumentation.json", counts)

    # 观测动作确实发生：契约文档与 R1 段非空、GROUP BY 子句被解析到（非 0 命中）
    assert counts["authority_md_chars"] > 1000, counts
    assert counts["r1_section_chars"] > 20, counts
    assert counts["r1_terminal_mark_hits"] == 1, counts
    assert len(group_by) >= 1, counts
    assert counts["ddl_sql_chars"] > 500, counts
    assert counts["store_py_chars"] > 5000, counts


# ---------------------------------------------------------------------------
# A + C：R1 终态唯一性 = run 级（不是 aggregate 级）
# ---------------------------------------------------------------------------
def test_r1_terminal_uniqueness_is_run_level():
    section = _r1_section(_read(_AUTHORITY_MD))
    group_by = _group_by_clauses(section)

    observed = {
        "phase": _PHASE,
        "r1_section": section,
        "group_by_clauses": group_by,
        "has_run_start_seq": "run_start_seq" in section,
        "has_event_run_terminal": "event_run_terminal" in section,
        "group_by_all_run_level": bool(group_by) and all("run_start_seq" in c for c in group_by),
        "aggregate_only_count": bool(
            re.search(r"GROUP\s+BY\s+aggregate_id\s+HAVING", section, re.I)
        ),
        "aggregate_uniqueness_phrases": [
            p for p in (
                "每个 aggregate 恰好",
                "每 aggregate 恰好",
                "同一 aggregate 只允许一条 session.terminal",
            ) if p in section
        ],
        "has_run_revival_note": "run 复活" in section or "多条 terminal" in section,
    }
    _evidence("r1_run_level_observed.json", observed)

    # C-1：run 键出现（(aggregate_id, run_start_seq)）
    assert observed["has_run_start_seq"], section
    # B：与 event_run_terminal 终态账同口径
    assert observed["has_event_run_terminal"], section
    # C-2：每个 GROUP BY 子句都必须是 run 级（aggregate 单独分组 = 旧缺陷口径）
    assert observed["group_by_all_run_level"], group_by
    # C-3：不得残留 aggregate 级唯一计数写法
    assert not observed["aggregate_only_count"], section
    assert observed["aggregate_uniqueness_phrases"] == [], observed["aggregate_uniqueness_phrases"]
    # B：说明旧历史单 run 仍成立 / run 复活后多条 terminal 属正常
    assert observed["has_run_revival_note"], section


# ---------------------------------------------------------------------------
# B：R1 文本 ↔ 实现一致（ddl.sql / store.py）
# ---------------------------------------------------------------------------
def test_r1_matches_implementation():
    section = _r1_section(_read(_AUTHORITY_MD))
    ddl_sql = _read(_DDL_SQL)
    store_py = _read(_STORE_PY)

    ddl_pk = re.search(
        r"CREATE TABLE IF NOT EXISTS event_run_terminal\s*\(.*?PRIMARY KEY\s*\(\s*aggregate_id\s*,\s*run_start_seq\s*\)",
        ddl_sql,
        re.S,
    )
    ddl_uidx = re.search(
        r"CREATE UNIQUE INDEX IF NOT EXISTS event_run_terminal_once\s+ON\s+event_run_terminal\s*\(\s*aggregate_id\s*,\s*run_start_seq\s*\)",
        ddl_sql,
        re.I | re.S,
    )
    store_run_key = re.search(
        r"INSERT INTO event_run_terminal \(aggregate_id, run_start_seq,", store_py
    )
    store_last_terminal = re.search(r"run_start_seq = last_terminal_seq", store_py)

    observed = {
        "phase": _PHASE,
        "ddl_run_terminal_pk_run_level": bool(ddl_pk),
        "ddl_run_terminal_once_run_level": bool(ddl_uidx),
        "store_inserts_run_key": bool(store_run_key),
        "store_run_boundary_from_last_terminal": bool(store_last_terminal),
        "r1_mentions_run_terminal_table": "event_run_terminal" in section,
        "r1_aggregate_id_present": "aggregate_id" in section,
        "r1_stale_session_index": "event_session_terminal_once" in section,
    }
    _evidence("contract_vs_impl.json", observed)

    # 实现侧先成立（否则本测试的对照基线不成立）
    assert observed["ddl_run_terminal_pk_run_level"], ddl_sql
    assert observed["ddl_run_terminal_once_run_level"], ddl_sql
    assert observed["store_inserts_run_key"], store_py
    assert observed["store_run_boundary_from_last_terminal"], store_py
    # 文档侧与实现同口径
    assert observed["r1_mentions_run_terminal_table"], section
    assert observed["r1_aggregate_id_present"], section
    # 不得把已被替换的 session 级唯一索引写回 R1
    assert not observed["r1_stale_session_index"], section


if __name__ == "__main__":
    # F40 唯一入口以「python <script>」运行本文件；内嵌 pytest 主入口使套件可直接执行。
    import pytest

    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q"]))
