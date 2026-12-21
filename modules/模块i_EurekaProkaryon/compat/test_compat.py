"""A0-COMPAT 兼容套件（F701 / FC-09）——纯离线、静态、无 live 实例。

判据（compat_proposal@0.md §三）：
1. 样例载荷**双通过**：同一合法载荷（双发：id + event_id）在旧名/新名两侧都通过。
2. 非法载荷**双拒绝**：同一非法载荷两侧都拒绝。
3. 签名匹配：端点方法/路径/必填字段 与 `execution_contract@0 §二` 一致。
4. 映射全覆盖：10 面 × 每面对象都有映射行。
5. 未批准纪律：全部条目 status=proposal，且 meta.approved=false。

时间墙：每用例 ≤ 30s（autouse fixture），整轮 ≤ 120s（conftest）。
"""

from __future__ import annotations

import _thread
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

COMPAT_DIR = Path(__file__).resolve().parent
MODULE_DIR = COMPAT_DIR.parent
CONTRACTS_DIR = MODULE_DIR / "contracts"
REPO_ROOT = COMPAT_DIR.parents[2]

RENAME_MAP_PATH = COMPAT_DIR / "rename_map.json"
LEGACY_SCHEMA_PATH = COMPAT_DIR / "schemas" / "legacy_event_envelope.schema.json"
NEW_SCHEMA_PATH = COMPAT_DIR / "schemas" / "prokaryon_event_envelope.schema.json"
EXEC_CONTRACT_PATH = CONTRACTS_DIR / "execution_contract@0.json"
TRUTH_HOT_PATH = CONTRACTS_DIR / "truth_hot_contract@0.md"
COMPAT_PROPOSAL_PATH = CONTRACTS_DIR / "compat_proposal@0.md"
PUBLIC_IDE_TYPES_PATH = REPO_ROOT / "public" / "schema" / "ide_panel" / "types.schema.json"

REQUIRED_ITEM_FIELDS = (
    "surface",
    "current",
    "proposed",
    "external",
    "breaking",
    "migration",
    "rollback",
    "regression_case",
    "status",
)

EXPECTED_SURFACE_COUNTS = {1: 11, 2: 6, 3: 2, 4: 3, 5: 1, 6: 3, 7: 2, 8: 4, 9: 4, 10: 3}

# (method, path) -> 必填请求字段（来自 execution_contract@0 §二 的正文口径）
EXPECTED_SIGNATURES = {
    ("POST", "/session"): {"agent", "model"},
    ("POST", "/session/{id}/prompt"): {"text", "parts"},
    ("POST", "/session/{id}/interrupt"): set(),
    ("GET", "/session/{id}/state"): set(),
    ("GET", "/api/event"): set(),
    ("GET", "/session"): set(),
    ("GET", "/session/{id}/message"): set(),
    ("GET", "/healthz"): set(),
}

CASE_WALL_S = 30.0


# ---------------------------------------------------------------------------
# 时间墙：每用例 ≤ 30s
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _case_wall():
    fired = {"hit": False}

    def _boom():
        fired["hit"] = True
        _thread.interrupt_main()

    timer = threading.Timer(CASE_WALL_S, _boom)
    timer.daemon = True
    start = time.monotonic()
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
    elapsed = time.monotonic() - start
    assert not fired["hit"], f"case wall exceeded {CASE_WALL_S:.0f}s (watchdog fired)"
    assert elapsed <= CASE_WALL_S, f"case wall exceeded: {elapsed:.2f}s > {CASE_WALL_S:.0f}s"


# ---------------------------------------------------------------------------
# 载荷与 schema 工具
# ---------------------------------------------------------------------------
def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _legacy_validator() -> Draft7Validator:
    return Draft7Validator(_load_json(LEGACY_SCHEMA_PATH))


def _new_validator() -> Draft7Validator:
    return Draft7Validator(_load_json(NEW_SCHEMA_PATH))


def _dual_send_payload() -> dict:
    return {
        "id": "evt_0123456789abcdefghij",
        "event_id": "evt_0123456789abcdefghij",
        "aggregate_id": "ses_0123456789abcdefghij",
        "seq": 0,
        "type": "session.created.v1",
        "data": {"agent": "eureka"},
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": 1,
        "schema_version": 1,
        "appended_at_ms": 1762740000000,
    }


def _new_only_payload() -> dict:
    payload = _dual_send_payload()
    payload.pop("id")
    return payload


def _invalid_missing_ids() -> dict:
    payload = _dual_send_payload()
    payload.pop("id")
    payload.pop("event_id")
    return payload


def _invalid_negative_seq() -> dict:
    payload = _dual_send_payload()
    payload["seq"] = -1
    return payload


def _invalid_bad_type() -> dict:
    payload = _dual_send_payload()
    payload["type"] = "Session Created"
    return payload


def _invalid_terminal_reason() -> dict:
    payload = _dual_send_payload()
    payload["type"] = "session.terminal.v1"
    payload["data"] = {"reason": "exploded"}
    return payload


INVALID_PAYLOADS = {
    "missing_id_and_event_id": _invalid_missing_ids,
    "negative_seq": _invalid_negative_seq,
    "bad_type_format": _invalid_bad_type,
    "bad_terminal_reason": _invalid_terminal_reason,
}


def read_event_id_legacy(payload: dict) -> str | None:
    """旧客户端读法：优先 id，窗口期回退 event_id（C-SCH-02 的读侧别名）。"""
    return payload.get("id") or payload.get("event_id")


def read_event_id_new(payload: dict) -> str | None:
    """新客户端读法：canonical event_id；窗口期回退 id（读旧库/旧帧）。"""
    return payload.get("event_id") or payload.get("id")


def validate_event_batch(events: list[dict], mode: str) -> tuple[bool, str]:
    """批次级语义校验，镜像 DB 的「终态恰好一次」+ per-aggregate seq 严格递增。

    mode ∈ {"legacy","new"}；两种模式共享同一语义判据（改名不放松校验）。
    """
    validator = _legacy_validator() if mode == "legacy" else _new_validator()
    seen_terminal: set[str] = set()
    last_seq: dict[str, int] = {}
    for event in events:
        errors = list(validator.iter_errors(event))
        if errors:
            return False, f"schema: {errors[0].message}"
        aggregate = event["aggregate_id"]
        seq = event["seq"]
        if aggregate in last_seq and seq <= last_seq[aggregate]:
            return False, "seq_not_increasing"
        last_seq[aggregate] = seq
        if event["type"].startswith("session.terminal"):
            if aggregate in seen_terminal:
                return False, "terminal_duplicate"
            seen_terminal.add(aggregate)
    return True, ""


def _rename_items() -> list[dict]:
    return _load_json(RENAME_MAP_PATH)["items"]


def _run_scanner(*extra_args: str) -> dict:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(COMPAT_DIR / "scan_product_terms.py"), *extra_args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    return json.loads(proc.stdout)


# ---------------------------------------------------------------------------
# 1. 映射表结构 / 未批准纪律 / 全覆盖
# ---------------------------------------------------------------------------
def test_rename_map_all_items_proposal_and_complete():
    doc = _load_json(RENAME_MAP_PATH)
    assert doc["meta"]["approved"] is False, "提案不得标记为已批准"
    assert doc["meta"]["kind"] == "proposal"
    items = doc["items"]
    assert items, "映射为空"
    for item in items:
        for field in REQUIRED_ITEM_FIELDS:
            assert field in item, f"{item.get('id')} 缺字段 {field}"
        assert item["status"] == "proposal", f"{item['id']} status 必须为 proposal"
        assert isinstance(item["external"], bool)
        assert isinstance(item["breaking"], bool)
        assert item["migration"].strip(), f"{item['id']} migration 为空"
        assert item["rollback"].strip(), f"{item['id']} rollback 为空"
        assert isinstance(item["regression_case"], list) and item["regression_case"], (
            f"{item['id']} regression_case 为空"
        )
    # breaking 与 change_class 不得矛盾
    for item in items:
        cls = item.get("change_class", "none")
        if item["breaking"]:
            assert cls in {"MINOR", "MAJOR"}, f"{item['id']} breaking=true 但 change_class={cls}"
        else:
            assert cls != "MAJOR", f"{item['id']} breaking=false 但 change_class=MAJOR"


def test_rename_map_covers_all_10_surfaces():
    items = _rename_items()
    counts: dict[int, int] = {}
    for item in items:
        counts[item["surface_id"]] = counts.get(item["surface_id"], 0) + 1
    assert set(counts) == set(range(1, 11)), f"面缺失: {sorted(set(range(1, 11)) - set(counts))}"
    assert counts == EXPECTED_SURFACE_COUNTS, f"面计数不符: {counts} != {EXPECTED_SURFACE_COUNTS}"
    # 每个面在 surfaces 声明中存在
    declared = {s["surface_id"] for s in _load_json(RENAME_MAP_PATH)["surfaces"]}
    assert declared == set(range(1, 11))


def test_irreversible_surfaces_have_dual_write_window_rollback():
    items = [i for i in _rename_items() if i["surface_id"] in (7, 8, 9, 10)]
    assert items, "不可逆面为空"
    for item in items:
        assert item.get("dual_write", "").strip(), f"{item['id']} 缺 dual_write"
        assert item.get("compat_window", "").strip(), f"{item['id']} 缺 compat_window"
        assert item["rollback"].strip(), f"{item['id']} 缺 rollback"


def test_regression_cases_unique_and_prefixed():
    seen: set[str] = set()
    for item in _rename_items():
        for case in item["regression_case"]:
            assert case.startswith("C-"), f"回归用例命名不合规: {case}"
            assert case not in seen, f"回归用例重复: {case}"
            seen.add(case)


# ---------------------------------------------------------------------------
# 2. 签名匹配（endpoint 方法/路径/必填字段 vs execution_contract@0 §二）
# ---------------------------------------------------------------------------
def test_http_signature_matches_execution_contract():
    contract = _load_json(EXEC_CONTRACT_PATH)
    endpoints = {(e["method"], e["path"]): e for e in contract["http"]["endpoints"]}

    for (method, path), required in EXPECTED_SIGNATURES.items():
        assert (method, path) in endpoints, f"execution_contract@0 缺端点 {method} {path}"
        endpoint = endpoints[(method, path)]
        request = endpoint.get("request") or {}
        assert required <= set(request), (
            f"{method} {path} 必填字段 {sorted(required)} 不在契约请求字段 {sorted(request)} 中"
        )

    # 映射表侧：同名端点 + 同样的必填字段（新增端点的 key 取 proposed）
    mapped = {
        i["proposed"]: i
        for i in _rename_items()
        if i["surface_id"] == 1 and i.get("contract_endpoint_id")
    }
    for (method, path), required in EXPECTED_SIGNATURES.items():
        key = f"{method} {path}"
        assert key in mapped, f"rename_map 缺端点行: {key}"
        assert set(mapped[key]["required_request"]) == required, (
            f"{key} 必填字段不符: {mapped[key]['required_request']} != {sorted(required)}"
        )
        assert mapped[key]["proposed"] == key, f"{key} 提案路径不得变更（面 1 零路径改名）"
        # 既有端点：current 必须仍是同一路径；新增端点：current 显式标记为「无」
        if mapped[key]["change_class"] == "none":
            assert mapped[key]["current"] == key, f"{key} 既有端点不得改名"


def test_execution_contract_error_codes_in_map_proposal():
    """错误码闭集是签名的一部分：映射/提案必须声明零改动（面 1/4）。"""
    contract = _load_json(EXEC_CONTRACT_PATH)
    codes = contract["http"]["common"]["error_codes"]
    assert len(codes) == len(set(codes)) and len(codes) >= 10
    assert all(code.startswith("EUREKA_") for code in codes)
    text = COMPAT_PROPOSAL_PATH.read_text(encoding="utf-8")
    assert "409" in text
    # 面 1 的映射行不得出现错误码改名（零改动）
    for item in _rename_items():
        if item["surface_id"] in (1, 4):
            assert "EUREKA_" not in item["proposed"], f"{item['id']} 不得改错误码"


# ---------------------------------------------------------------------------
# 3. 样例载荷双通过
# ---------------------------------------------------------------------------
def test_valid_payload_dual_accept():
    payload = _dual_send_payload()
    assert _legacy_validator().is_valid(payload), list(_legacy_validator().iter_errors(payload))
    assert _new_validator().is_valid(payload), list(_new_validator().iter_errors(payload))


def test_legacy_only_payload_still_accepted_by_legacy():
    payload = _dual_send_payload()
    for key in ("event_id", "causation_id", "correlation_id", "fencing_token", "schema_version"):
        payload.pop(key)
    assert _legacy_validator().is_valid(payload)


def test_new_only_payload_accepted_and_alias_readable():
    payload = _new_only_payload()
    assert _new_validator().is_valid(payload)
    expected = payload["event_id"]
    # 双发窗口内的读侧别名：旧客户端仍能读到 id
    assert read_event_id_legacy(payload) == expected
    assert read_event_id_new(payload) == expected


# ---------------------------------------------------------------------------
# 4. 非法载荷双拒绝
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", sorted(INVALID_PAYLOADS))
def test_invalid_payload_dual_reject(name):
    payload = INVALID_PAYLOADS[name]()
    legacy_ok = _legacy_validator().is_valid(payload)
    new_ok = _new_validator().is_valid(payload)
    assert not legacy_ok, f"{name} 被旧名侧错误接受"
    assert not new_ok, f"{name} 被新名侧错误接受"


def test_full_new_payload_missing_new_field_rejected():
    payload = _dual_send_payload()
    payload.pop("fencing_token")
    assert not _new_validator().is_valid(payload)


@pytest.mark.parametrize("mode", ["legacy", "new"])
def test_terminal_duplicate_rejected_on_both_sides(mode):
    first = _dual_send_payload()
    first["type"] = "session.terminal.v1"
    first["data"] = {"reason": "interrupted"}
    second = _dual_send_payload()
    second.update({"seq": 1, "type": "session.terminal.v1", "data": {"reason": "completed"}})
    if mode == "legacy":
        second.pop("event_id")
        second["id"] = "evt_zzzzzzzzzzzzzzzzzzzz"
    else:
        second.pop("id")
        second["event_id"] = "evt_zzzzzzzzzzzzzzzzzzzz"

    ok, reason = validate_event_batch([first, second], mode)
    assert not ok and reason == "terminal_duplicate", f"{mode} 未拒绝重复终态: {reason}"


@pytest.mark.parametrize("mode", ["legacy", "new"])
def test_seq_regression_rejected_on_both_sides(mode):
    first = _dual_send_payload()
    second = _dual_send_payload()
    second.update({"seq": 0, "type": "message.created.v1", "data": {}})
    if mode == "legacy":
        second.pop("event_id")
        second["id"] = "evt_yyyyyyyyyyyyyyyyyyyy"
    else:
        second.pop("id")
        second["event_id"] = "evt_yyyyyyyyyyyyyyyyyyyy"
    ok, reason = validate_event_batch([first, second], mode)
    assert not ok and reason == "seq_not_increasing"


# ---------------------------------------------------------------------------
# 5. public/ 只读对照（不写）
# ---------------------------------------------------------------------------
def test_public_schema_reference_uses_event_id_naming():
    """新名 event_id 在既有 public 契约中已有先例（只读对照，不写入 public/）。"""
    assert PUBLIC_IDE_TYPES_PATH.exists(), "public/schema/ide_panel/types.schema.json 缺失"
    doc = _load_json(PUBLIC_IDE_TYPES_PATH)
    text = json.dumps(doc, ensure_ascii=False)
    assert "event_id" in text
    assert '"required"' in text


def test_truth_hot_contract_field_names_covered_by_new_schema():
    md = TRUTH_HOT_PATH.read_text(encoding="utf-8")
    schema = _load_json(NEW_SCHEMA_PATH)
    for field in schema["required"]:
        assert f"`{field}`" in md, f"新名 schema 字段 {field} 未在 truth_hot_contract@0 §二 出现"


# ---------------------------------------------------------------------------
# 6. 扫描器（产品面 opencode 名词）
# ---------------------------------------------------------------------------
def test_scanner_output_shape_and_exclusions():
    result = _run_scanner()
    assert set(("hits", "count", "scanned_paths")) <= set(result)
    assert isinstance(result["hits"], list)
    assert result["count"] == len(result["hits"])
    assert result["scanned_paths"], "未扫描到任何文件（器械自检失败）"
    assert result["timed_out"] is False
    lowered = [p.replace("\\", "/").lower() for p in result["scanned_paths"]]
    assert not any("/node_modules/" in p for p in lowered)
    assert not any("/opencode/" in p for p in lowered), "只读参考仓 opencode/ 不得进入产品面扫描"
    for hit in result["hits"]:
        assert hit["category"] in {"opencode", "OpenCode", "OPENCODE"}
        assert "opencode" in hit["term"].lower()


def test_scanner_comment_stripping_has_discrimination(tmp_path):
    """红先证：注释里的 opencode 不计，代码里的 opencode 必计（判据有区分力）。"""
    sample = tmp_path / "sample.tsx"
    sample.write_text(
        "// opencode in a line comment must be ignored\n"
        "/* OpenCode in a block comment must be ignored */\n"
        "const label = 'opencode'\n"
        "export const OPENCODE_KEY = 'x'\n",
        encoding="utf-8",
    )
    result = _run_scanner("--root", str(tmp_path))
    assert result["count"] == 2, result
    terms = sorted(h["term"] for h in result["hits"])
    assert terms == ["OPENCODE_KEY", "opencode"], terms


# ---------------------------------------------------------------------------
# 7. s0601 材料存在性与硬约束声明
# ---------------------------------------------------------------------------
def test_s0601_materials_exists_and_declares_no_public_write():
    path = COMPAT_DIR / "s0601_materials.md"
    assert path.exists(), "缺 s0601_materials.md"
    text = path.read_text(encoding="utf-8")
    assert "未写 `public/`" in text or "未写 public/" in text
    assert "governance_submit" in text
    assert "public/schema/" in text
    for surface_id in range(1, 11):
        assert f"面 {surface_id}" in text, f"s0601 材料缺面 {surface_id} 的影响面"
