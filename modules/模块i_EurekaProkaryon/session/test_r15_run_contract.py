"""R15 W1-E7b · 模块内契约 run 级一致性契约测试（防漂移）。

判据（R15 W1-E7b 委派契约 A-F）：
- A：`truth_hot_contract@0` / `execution_contract@0` 的终态作用域 = **run 级**
  （terminal 结束当前 run；新 run 可开启；旧 run terminal exactly-once；session 级 tombstone 已废弃）。
- B：契约 JSON 与实现一致——`event/ddl.sql`（`event_run_terminal` 表 + `PRIMARY KEY (aggregate_id, run_start_seq)`
  + `event_run_terminal_once`）、`event/store.py`（`_REQUIRED_INDEXES` / `TERMINAL_TYPE` / `RUN_OPENER_TYPE`）。
- D：断言 run 级键/描述存在，session 级表述为 0；**红先证** = 契约更新前 FAIL、更新后 PASS。

本测试只读契约与实现文本（不导入 `event.store`，避免既有 `_freeze` / 包路径副作用）。
器械自检：解析到的键数 / DDL 条数写 `instrumentation.json` 并断言 > 0（观测动作确实发生）。

时间墙：`conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
证据：`EUREKA_R15_E7B_PHASE=red|green` → `test_reports/r15/w1/e7b/<phase>/`。
"""

from __future__ import annotations

import json
import os
import re

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
_CONTRACT_DIR = os.path.join(_MODULE_DIR, "contracts")
_TRUTH_JSON = os.path.join(_CONTRACT_DIR, "truth_hot_contract@0.json")
_TRUTH_MD = os.path.join(_CONTRACT_DIR, "truth_hot_contract@0.md")
_EXEC_JSON = os.path.join(_CONTRACT_DIR, "execution_contract@0.json")
_EXEC_MD = os.path.join(_CONTRACT_DIR, "execution_contract@0.md")
_DDL_SQL = os.path.join(_MODULE_DIR, "event", "ddl.sql")
_STORE_PY = os.path.join(_MODULE_DIR, "event", "store.py")

_EVIDENCE_ROOT = os.path.join(_REPO_ROOT, "evidence", "tasks", "r15", "w1", "e7b")
_PHASE = os.environ.get("EUREKA_R15_E7B_PHASE", "green")


# ---------------------------------------------------------------------------
# IO + 证据
# ---------------------------------------------------------------------------
def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _load(path: str) -> dict:
    return json.loads(_read(path))


def _evidence(name: str, payload: dict) -> None:
    """先落证据再断言：RED（断言失败）也留下可复核的原始观测。"""
    root = os.path.join(_EVIDENCE_ROOT, _PHASE)
    try:
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
    except OSError:
        pass  # 证据落盘失败不得改变判定；断言原文承担


def _contract_version_floor_ok(contract: dict, floor: tuple[int, int, int]) -> bool:
    """契约版本闸门：``version`` 必须等于 changelog 首条且不低于 ``floor``。

    回退拦截：只断言 ``>=0.2.0`` 会放行「删 0.3.0 条目 + version 回退」；
    本函数把下限与「首条 == version」绑定，回退即 ``False``。
    """
    changelog = contract.get("changelog") or []
    if not changelog or not isinstance(changelog[0], dict):
        return False
    version = str(contract.get("version", ""))
    if version != str(changelog[0].get("version", "")):
        return False
    try:
        parsed = tuple(int(part) for part in version.split("."))
    except (TypeError, ValueError):
        return False
    return parsed >= floor


# ---------------------------------------------------------------------------
# 器械自检（观测动作发生性）
# ---------------------------------------------------------------------------
def test_instrumentation_self_check():
    truth = _load(_TRUTH_JSON)
    exec_c = _load(_EXEC_JSON)
    ddl_sql = _read(_DDL_SQL)
    store_py = _read(_STORE_PY)

    counts = {
        "phase": _PHASE,
        "truth_top_keys": len(truth),
        "truth_ddl_entries": len(truth.get("ddl") or []),
        "truth_envelope_fields": len((truth.get("envelope") or {}).get("fields") or []),
        "truth_contract_tests": len(truth.get("contract_tests_required") or []),
        "exec_top_keys": len(exec_c),
        "exec_endpoints": len((exec_c.get("http") or {}).get("endpoints") or []),
        "exec_state_rows": len(exec_c.get("state_transition_table") or []),
        "ddl_sql_chars": len(ddl_sql),
        "store_py_chars": len(store_py),
        "truth_md_chars": len(_read(_TRUTH_MD)),
        "exec_md_chars": len(_read(_EXEC_MD)),
        "paths": {
            "truth_json": _TRUTH_JSON, "truth_md": _TRUTH_MD,
            "exec_json": _EXEC_JSON, "exec_md": _EXEC_MD,
            "ddl_sql": _DDL_SQL, "store_py": _STORE_PY,
        },
    }
    _evidence("instrumentation.json", counts)

    # 观测动作确实发生：解析面体量符合契约既有结构（非 0、非空文件）
    assert counts["truth_top_keys"] >= 10, counts
    assert counts["truth_ddl_entries"] >= 6, counts
    assert counts["truth_envelope_fields"] == 11, counts
    assert counts["exec_endpoints"] == 8, counts
    assert counts["exec_state_rows"] >= 7, counts
    assert counts["ddl_sql_chars"] > 500, counts
    assert counts["store_py_chars"] > 5000, counts


# ---------------------------------------------------------------------------
# A/B：truth_hot_contract 的 run 级断言
# ---------------------------------------------------------------------------
def test_truth_hot_contract_is_run_level():
    raw = _read(_TRUTH_JSON)
    truth = _load(_TRUTH_JSON)
    ddl_joined = "\n".join(truth["ddl"])
    steps_joined = "\n".join((truth.get("append_protocol") or {}).get("steps") or [])
    terminal_fact = truth.get("terminal_fact") or {}
    tests_joined = "\n".join(truth.get("contract_tests_required") or [])
    changelog = truth.get("changelog") or []

    observed = {
        "version": truth.get("version"),
        "ddl_run_terminal_lines": [line for line in truth["ddl"] if "event_run_terminal" in line],
        "ddl_has_session_level_index": "event_session_terminal_once" in ddl_joined,
        "terminal_fact_keys": sorted(terminal_fact),
        "exactly_once": terminal_fact.get("exactly_once"),
        "post_terminal": terminal_fact.get("post_terminal"),
        "run_boundary": terminal_fact.get("run_boundary"),
        "opener_type": terminal_fact.get("opener_type"),
        "changelog": changelog,
    }
    _evidence("truth_json_observed.json", observed)

    # C：版本推进 + changelog（原因 / 影响 / 日期）
    # E1-S10（2026-11-25）已把 truth_hot_contract@0 升到 0.3.0（delta 解钉 MINOR）。
    # 判据改为「契约版本 == 最新 changelog 首条版本，且不得回退到 < 0.3.0」——
    # 不硬钉历史版本号、不删测试；同时保留 run 级 0.2.0 条目仍在案（append-only 不回退）。
    assert changelog, "changelog 必须存在（版本推进需记录原因/影响/日期）"
    latest = changelog[0]
    assert truth["version"] == latest.get("version"), (truth["version"], latest)
    _latest_ver = tuple(int(p) for p in str(latest.get("version", "")).split("."))
    assert _latest_ver >= (0, 3, 0), (
        f"契约版本须 >= 0.3.0（E1-S10 delta 解钉不得回退），实际 {latest.get('version')!r}")
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", str(latest.get("date") or "")), latest
    for key in ("reason", "impact", "change"):
        assert latest.get(key), (key, latest)
    run_level = next((c for c in changelog if c.get("version") == "0.2.0"), None)
    assert run_level is not None, "run 级契约（0.2.0）changelog 条目丢失"
    assert run_level.get("date") == "2026-11-18", run_level

    # A：DDL 改为 run 级载体（表 + (aggregate_id, run_start_seq) + 唯一索引）
    assert "event_run_terminal" in ddl_joined, ddl_joined
    assert "PRIMARY KEY (aggregate_id, run_start_seq)" in ddl_joined, ddl_joined
    assert "event_run_terminal_once" in ddl_joined, ddl_joined
    assert "run_start_seq" in ddl_joined, ddl_joined
    # session 级唯一索引不得残留（机读正本无「废弃但保留」的二义陈述）
    assert "event_session_terminal_once" not in raw, "契约 JSON 残留 session 级唯一索引"
    assert "per-session" not in raw, "契约 JSON 残留 per-session 表述"

    # A：append 协议第 6 步为 run 级门（新 run opener 例外）
    assert "当前 run" in steps_joined, steps_joined
    assert "message.user" in steps_joined, steps_joined
    assert "aggregate 已有 session.terminal" not in steps_joined, steps_joined

    # A：terminal_fact 改为按 run 恰好一次 + session 级 tombstone 显式废弃
    assert terminal_fact.get("run_boundary"), terminal_fact
    assert terminal_fact.get("opener_type") == "message.user", terminal_fact
    assert "event_run_terminal" in terminal_fact["exactly_once"], terminal_fact
    assert "run_start_seq" in terminal_fact["exactly_once"], terminal_fact
    assert "新 run" in terminal_fact["post_terminal"], terminal_fact
    assert "已废弃" in terminal_fact["post_terminal"], terminal_fact

    # B：启动守卫改为 run 级索引
    startup_guard = (truth.get("append_only") or {}).get("startup_guard") or ""
    assert "event_run_terminal_once" in startup_guard, startup_guard
    assert "event_session_terminal_once" not in startup_guard, startup_guard

    # A：契约测试项改为 run 级（T-HOT-5/6），并新增 run 复活项
    assert "T-HOT-5" in tests_joined and "T-HOT-6" in tests_joined, tests_joined
    for tid in ("T-HOT-5", "T-HOT-6", "T-HOT-11"):
        line = next((row for row in truth["contract_tests_required"] if row.startswith(tid)), "")
        assert line, f"缺少契约测试项 {tid}"
        assert "run" in line, (tid, line)


# ---------------------------------------------------------------------------
# A/B：execution_contract 的 run 级断言
# ---------------------------------------------------------------------------
def test_execution_contract_is_run_level():
    raw = _read(_EXEC_JSON)
    exec_c = _load(_EXEC_JSON)
    single = exec_c.get("single_execution_contract") or {}
    rows = exec_c.get("state_transition_table") or []
    endpoints = (exec_c.get("http") or {}).get("endpoints") or []
    e2 = next((row for row in endpoints if row.get("id") == "E2"), {})
    e2_409 = (e2.get("response") or {}).get("409", "")

    from_terminal = [row for row in rows if row.get("from") == "terminal"]
    observed = {
        "version": exec_c.get("version"),
        "terminal_exactly_once": single.get("terminal_exactly_once"),
        "post_terminal_rule": single.get("post_terminal_rule"),
        "a0_session_scope": single.get("a0_session_scope"),
        "run_scope": single.get("run_scope"),
        "e2_409": e2_409,
        "terminal_rows": from_terminal,
        "changelog": exec_c.get("changelog"),
    }
    _evidence("exec_json_observed.json", observed)

    # C：版本推进 + changelog（最新首条 = 契约版本；0.2.0 run 级条目 append-only 不回退）
    changelog = exec_c.get("changelog") or []
    assert changelog, "changelog 必须存在（版本推进需记录原因/影响/日期）"
    latest = changelog[0]
    assert exec_c["version"] == latest.get("version"), (exec_c["version"], latest)
    # 0.3.0 = G2 lease healthz additive MINOR；回退（删条目 + version 降级）须被拦。
    assert _contract_version_floor_ok(exec_c, (0, 3, 0)), (exec_c["version"], latest)
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", str(latest.get("date") or "")), latest
    for key in ("reason", "impact", "change"):
        assert latest.get(key), (key, latest)
    run_level = next((c for c in changelog if c.get("version") == "0.2.0"), None)
    assert run_level is not None, "run 级契约（0.2.0）changelog 条目丢失"
    assert run_level.get("date") == "2026-11-18", run_level

    # A：单一执行契约的终态作用域 = run
    assert "run" in single["terminal_exactly_once"], single
    assert "run_start_seq" in single["terminal_exactly_once"], single
    assert "per-session" not in raw, "契约 JSON 残留 per-session 表述"
    assert "run" in single["post_terminal_rule"], single
    # A：A0 session 不再 = 单次 run（session 级 tombstone 废弃）
    assert "单次 run" not in raw, "契约 JSON 残留「A0 session = 单次 run」"
    assert "terminal 后不可再 prompt" not in raw, "契约 JSON 残留「terminal 后不可再 prompt」"
    assert single.get("run_scope"), "缺少 run_scope（run 键 / opener / 关闭态）"
    assert "run_start_seq" in json.dumps(single["run_scope"], ensure_ascii=False), single["run_scope"]

    # A：E2（prompt）不再返回 session 级终态错误；新 prompt = 新 run
    assert "不再由本端点返回" in e2_409, e2_409
    assert "新 run" in e2_409, e2_409

    # A：状态机含 terminal → busy（新 run opener），且 terminal 行允许新 run prompt
    assert any(row.get("to") == "busy" for row in from_terminal), from_terminal
    star_row = next((row for row in rows if row.get("from") == "terminal"
                     and row.get("event") == "*"), None)
    assert star_row is not None, rows
    allowed = star_row.get("allowed") or []
    assert any("new_run" in str(item) for item in allowed), star_row


def test_execution_contract_version_floor_rejects_rollback():
    """RED（反事实）：删 0.3.0 条目并回退版本，旧 >=0.2.0 会放行，新下限必须拦截。"""
    rolled_back = {
        "version": "0.2.0",
        "changelog": [{"version": "0.2.0", "date": "2026-11-18",
                       "change": "run 级", "reason": "x", "impact": "y"}],
    }
    # 漏洞复现：旧下限 (0,2,0) 放行回退。
    assert _contract_version_floor_ok(rolled_back, (0, 2, 0)) is True
    # 回钉后：(0,3,0) 必须失败。
    assert _contract_version_floor_ok(rolled_back, (0, 3, 0)) is False
    # 另一形态：version=0.3.0 但首条被替换为 0.2.0（删/改 0.3.0 条目）。
    replaced = {
        "version": "0.3.0",
        "changelog": [{"version": "0.2.0", "date": "2026-11-18",
                       "change": "run 级", "reason": "x", "impact": "y"}],
    }
    assert _contract_version_floor_ok(replaced, (0, 3, 0)) is False


def test_execution_contract_version_floor_accepts_real_contract():
    """GREEN：真实 execution_contract@0.json 通过 >=0.3.0 下限。"""
    exec_c = _load(_EXEC_JSON)
    assert _contract_version_floor_ok(exec_c, (0, 3, 0)) is True, exec_c.get("version")
    assert exec_c.get("version") == "0.3.0"


# ---------------------------------------------------------------------------
# B：契约 ↔ 实现一致性（ddl.sql / store.py）
# ---------------------------------------------------------------------------
def test_contract_matches_implementation():
    truth = _load(_TRUTH_JSON)
    ddl_sql = _read(_DDL_SQL)
    store_py = _read(_STORE_PY)

    contract_ddl = "\n".join(truth["ddl"])

    # store.py 权威常量
    indexes_match = re.search(r"_REQUIRED_INDEXES\s*=\s*\((.*?)\)", store_py, re.S)
    assert indexes_match, "store.py 缺 _REQUIRED_INDEXES"
    required_indexes = re.findall(r'"([^"]+)"', indexes_match.group(1))
    terminal_type = re.search(r'^TERMINAL_TYPE\s*=\s*"([^"]+)"', store_py, re.M)
    opener_type = re.search(r'^RUN_OPENER_TYPE\s*=\s*"([^"]+)"', store_py, re.M)
    legacy = re.search(r'^_LEGACY_TERMINAL_INDEX\s*=\s*"([^"]+)"', store_py, re.M)
    assert terminal_type and opener_type, "store.py 缺 TERMINAL_TYPE / RUN_OPENER_TYPE"

    # ddl.sql 的 run 级载体列名（器械自检：列数 = 4）
    table_match = re.search(
        r"CREATE TABLE IF NOT EXISTS event_run_terminal\s*\((.*?)\);", ddl_sql, re.S
    )
    assert table_match, "ddl.sql 缺 event_run_terminal 表"
    table_body = table_match.group(1)
    columns = sorted(set(re.findall(r"^\s*([a-z_]+)\s+[A-Z]", table_body, re.M)))
    assert columns == ["aggregate_id", "run_start_seq", "terminal_event_id", "terminal_seq"], columns

    observed = {
        "required_indexes": required_indexes,
        "terminal_type": terminal_type.group(1),
        "opener_type": opener_type.group(1),
        "legacy_index_constant": legacy.group(1) if legacy else None,
        "ddl_run_terminal_columns": columns,
        "ddl_creates_legacy_session_index": bool(
            re.search(r"CREATE\s+UNIQUE\s+INDEX[^;]*event_session_terminal_once", ddl_sql, re.I)
        ),
        "contract_ddl_creates_legacy_session_index": bool(
            re.search(r"CREATE\s+UNIQUE\s+INDEX[^;]*event_session_terminal_once", contract_ddl, re.I)
        ),
    }
    _evidence("contract_vs_impl.json", observed)

    # B：唯一约束常量一致
    assert required_indexes == ["event_aggregate_seq_uidx", "event_run_terminal_once"], required_indexes
    assert "event_run_terminal_once" in contract_ddl, contract_ddl
    # B：实现常量与契约声明一致
    assert terminal_type.group(1) == truth["terminal_fact"]["type"], terminal_type.group(1)
    assert opener_type.group(1) == truth["terminal_fact"]["opener_type"], opener_type.group(1)
    # B：实现不再创建 session 级唯一索引；契约机读正本同样不创建
    assert not observed["ddl_creates_legacy_session_index"], ddl_sql
    assert not observed["contract_ddl_creates_legacy_session_index"], contract_ddl
    # 旧库迁移标记仍在（append-only：只删索引、不动数据行）
    assert legacy and legacy.group(1) == "event_session_terminal_once", legacy
    # B：契约 DDL 与 ddl.sql 列名逐项对齐
    for column in columns:
        assert column in contract_ddl, (column, contract_ddl)
    assert "PRIMARY KEY (aggregate_id, run_start_seq)" in ddl_sql, ddl_sql
    assert "CREATE UNIQUE INDEX IF NOT EXISTS event_run_terminal_once" in ddl_sql, ddl_sql


# ---------------------------------------------------------------------------
# A：MD 解释面同步（无 session 级残留表述）
# ---------------------------------------------------------------------------
def test_markdown_no_session_level_residue():
    truth_md = _read(_TRUTH_MD)
    exec_md = _read(_EXEC_MD)
    observed = {
        "truth_md_has_run_terminal": "event_run_terminal" in truth_md,
        "truth_md_has_run_start_seq": "run_start_seq" in truth_md,
        "exec_md_has_run_start_seq": "run_start_seq" in exec_md,
        "truth_md_residue": [p for p in (
            "per-session",
            "同一 aggregate 只允许一条 session.terminal",
            "对该 aggregate 的任何 append",
        ) if p in truth_md],
        "exec_md_residue": [p for p in (
            "A0 session = 单次 run",
            "单次 run",
            "terminal 后不可再 prompt",
            "不可逆终态",
        ) if p in exec_md],
    }
    _evidence("markdown_observed.json", observed)

    assert observed["truth_md_has_run_terminal"], "truth md 未同步 run 级载体"
    assert observed["truth_md_has_run_start_seq"], "truth md 缺 run_start_seq"
    assert observed["exec_md_has_run_start_seq"], "exec md 缺 run_start_seq"
    assert observed["truth_md_residue"] == [], observed["truth_md_residue"]
    assert observed["exec_md_residue"] == [], observed["exec_md_residue"]
    assert "新 run" in truth_md, "truth md 未声明新 run 语义"
    assert "新 run" in exec_md, "exec md 未声明新 run 语义"


if __name__ == "__main__":
    # F40 唯一入口以「python <script>」运行本文件；内嵌 pytest 主入口使套件可直接执行。
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q"]))
