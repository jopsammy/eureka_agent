"""A6 契约测试同步：SSE error frame schema 1.0.0 <-> 实现 ``_sse_error_payload``。

权威两侧（本测试只做「一致性钉死」，不改任一侧）：
- 契约：``public/schema/prokaryon/sse_error_frame.schema.json``（1.0.0，6 字段全必填、
  ``additionalProperties:false``、``type`` 常量 ``"error"``、``code`` = ``ERROR_CODES`` 13 项 enum）。
- 实现：``modules/模块i_EurekaProkaryon/session/http_api.py::_sse_error_payload``
  / ``_emit_sse_error_frame``（约 419-541）。

覆盖（对应任务测试清单）：
1. **GREEN**：真实 ``_sse_error_payload(ExecutionError(...))`` 产出 -> ``jsonschema`` 校验通过
   （retryable=NOT_READY / non-retryable / 带 details / 503 / PortCapabilityMissing）。
2. **RED**：非法载荷（缺 code / type!=error / 多未知字段 / retryable 非 bool / code 非闭集）
   -> 校验必须失败。
3. **防漂移**：``schema.code.enum`` 与 ``ERROR_CODES`` 闭集集合相等；且 schema 必须接受
   ``ERROR_CODES`` 全部成员（未来闭集变化未同步 schema -> 红）。
4. **语义**：``session_id`` / ``details`` 允许 null；``additionalProperties:false`` 生效；
   ``required`` 恰为 6 字段；``type`` 常量 ``error``。

说明：本叶为纯单测（引擎内单测，规则允许直跑 pytest，不需要经 MDLT 适配器）。
"""

from __future__ import annotations

import json
import os
import sys

import jsonschema
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from errors import ERROR_CODES, ExecutionError, PortCapabilityMissing  # noqa: E402
from http_api import _sse_error_payload  # noqa: E402

_REQUIRED_FIELDS = {"type", "code", "message", "session_id", "details", "retryable"}


def _find_schema_path() -> str:
    """从测试文件目录向上寻找权威 schema（避免硬编码盘符）。"""
    directory = _HERE
    rel = os.path.join("public", "schema", "prokaryon", "sse_error_frame.schema.json")
    while True:
        candidate = os.path.join(directory, rel)
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(directory)
        if parent == directory:
            raise FileNotFoundError(
                "sse_error_frame.schema.json not found walking up from test file"
            )
        directory = parent


_SCHEMA_PATH = _find_schema_path()

with open(_SCHEMA_PATH, "r", encoding="utf-8") as _fh:
    SCHEMA = json.load(_fh)

_VALIDATOR = jsonschema.Draft7Validator(SCHEMA)


# --------------------------------------------------------------------------- helpers
def _base_valid_payload() -> dict:
    """合法基准载荷：直接取真实实现产出（避免手写漂移）。"""
    return _sse_error_payload(
        ExecutionError("EUREKA_BAD_REQUEST", "bad payload",
                       session_id="ses_a6_base", details={"field": "model"})
    )


def _illegal_payloads() -> dict:
    """5 例非法载荷（在真实合法载荷上定向破环）。"""
    cases: dict[str, dict] = {}

    payload = _base_valid_payload()
    del payload["code"]
    cases["missing_code"] = payload

    payload = _base_valid_payload()
    payload["type"] = "event"
    cases["type_not_error"] = payload

    payload = _base_valid_payload()
    payload["unexpected_field"] = "x"
    cases["unknown_field"] = payload

    payload = _base_valid_payload()
    payload["retryable"] = "yes"
    cases["retryable_not_bool"] = payload

    payload = _base_valid_payload()
    payload["code"] = "EUREKA_BOGUS"
    cases["code_outside_closed_set"] = payload

    return cases


# --------------------------------------------------------------------------- GREEN
_GREEN_CASES = [
    (
        "not_ready_retryable",
        lambda: ExecutionError("EUREKA_NOT_READY", "upstream pool not ready"),
        {"code": "EUREKA_NOT_READY", "retryable": True, "session_id": None, "details": None},
    ),
    (
        "non_retryable_bad_request",
        lambda: ExecutionError("EUREKA_BAD_REQUEST", "bad payload",
                               session_id="ses_a6_1", details={"field": "model"}),
        {"code": "EUREKA_BAD_REQUEST", "retryable": False,
         "session_id": "ses_a6_1", "details": {"field": "model"}},
    ),
    (
        "with_details_seq_gap",
        lambda: ExecutionError("EUREKA_SEQ_GAP", "seq gap",
                               session_id="ses_a6_2", details={"expected": 5, "got": 7}),
        {"code": "EUREKA_SEQ_GAP", "retryable": False,
         "details": {"expected": 5, "got": 7}},
    ),
    (
        "pool_not_ready_503_retryable",
        lambda: ExecutionError("EUREKA_POOL_NOT_READY", "pool not ready",
                               details={"pool": "p1"}),
        {"code": "EUREKA_POOL_NOT_READY", "retryable": True, "details": {"pool": "p1"}},
    ),
    (
        "port_capability_missing",
        lambda: PortCapabilityMissing("drain unsupported"),
        {"code": "EUREKA_NOT_READY", "retryable": True, "session_id": None, "details": None},
    ),
]


@pytest.mark.parametrize(
    "case_id,factory,expected",
    _GREEN_CASES,
    ids=[case[0] for case in _GREEN_CASES],
)
def test_green_real_payload_validates(case_id, factory, expected):
    """GREEN：真实实现产出的载荷必须通过 schema 校验，且关键字段符合语义。"""
    payload = _sse_error_payload(factory())

    # 先做字段级语义断言（失败信息比 schema 报错更直观）
    assert payload["type"] == "error", payload
    assert set(payload) == _REQUIRED_FIELDS, payload
    for key, value in expected.items():
        assert payload[key] == value, (case_id, key, payload[key], value)

    # 再走权威 schema 校验（契约闸门）
    _VALIDATOR.validate(payload)


# --------------------------------------------------------------------------- RED
_ILLEGAL_CASES = _illegal_payloads()


@pytest.mark.parametrize("case_id", sorted(_ILLEGAL_CASES), ids=sorted(_ILLEGAL_CASES))
def test_red_illegal_payload_rejected(case_id):
    """RED：非法载荷必须被 schema 拒绝（ValidationError），不得放过。"""
    payload = _ILLEGAL_CASES[case_id]
    with pytest.raises(jsonschema.ValidationError):
        _VALIDATOR.validate(payload)


# ------------------------------------------------------------- 防漂移（核心价值）
def test_schema_code_enum_matches_error_codes_closed_set():
    """防漂移：schema.code.enum 与 ERROR_CODES 闭集集合相等（多重集相等）。

    这是本测试的核心价值：未来 ``ERROR_CODES`` 新增/删除码而 schema 未同步 -> 本断言红。
    用集合相等（而非字面 list==sorted）判语义：schema 保留 ERROR_CODES 定义顺序，
    与字典序不同；闭集语义等价以集合 + 长度为准（长度相等额外排除重复项）。
    """
    enum = SCHEMA["properties"]["code"]["enum"]
    assert isinstance(enum, list), type(enum)
    assert set(enum) == set(ERROR_CODES), {
        "schema_only": sorted(set(enum) - set(ERROR_CODES)),
        "error_codes_only": sorted(set(ERROR_CODES) - set(enum)),
    }
    assert len(enum) == len(ERROR_CODES), (len(enum), len(ERROR_CODES))


@pytest.mark.parametrize("code", ERROR_CODES, ids=list(ERROR_CODES))
def test_schema_accepts_every_closed_set_code(code):
    """防漂移（反向）：ERROR_CODES 每个成员的真实载荷都必须被 schema 接受。

    若未来 ERROR_CODES 新增码而 schema.enum 未同步 -> 该新码在此红。
    """
    payload = _sse_error_payload(ExecutionError(code, f"probe {code}"))
    assert payload["code"] == code, payload
    _VALIDATOR.validate(payload)


# --------------------------------------------------------------------------- 语义
def test_schema_required_fields_exact():
    """required 恰为 6 字段（全必填）。"""
    assert set(SCHEMA["required"]) == _REQUIRED_FIELDS, SCHEMA["required"]
    assert SCHEMA["properties"]["type"].get("const") == "error", SCHEMA["properties"]["type"]


def test_schema_allows_null_session_id_and_details():
    """语义：session_id / details 允许 null（且非 null 同样合法）。"""
    # null：真实产出（NOT_READY 无关联会话）
    null_payload = _sse_error_payload(ExecutionError("EUREKA_NOT_READY", "x"))
    assert null_payload["session_id"] is None, null_payload
    assert null_payload["details"] is None, null_payload
    _VALIDATOR.validate(null_payload)

    # 非 null：真实产出
    filled = _sse_error_payload(
        ExecutionError("EUREKA_BAD_REQUEST", "x", session_id="ses_n", details={"a": 1})
    )
    assert filled["session_id"] == "ses_n", filled
    assert filled["details"] == {"a": 1}, filled
    _VALIDATOR.validate(filled)


def test_additional_properties_false_enforced():
    """语义：additionalProperties:false 生效（多余字段被拒）。"""
    assert SCHEMA.get("additionalProperties") is False, SCHEMA.get("additionalProperties")

    payload = _base_valid_payload()
    payload["_extra"] = 1
    with pytest.raises(jsonschema.ValidationError):
        _VALIDATOR.validate(payload)


if __name__ == "__main__":  # pragma: no cover - 仅供证据取证（比对 / RED 原文），不参与 pytest
    _enum = SCHEMA["properties"]["code"]["enum"]
    print(f"schema: {_SCHEMA_PATH}")
    print(f"ERROR_CODES (n={len(ERROR_CODES)}): {list(ERROR_CODES)}")
    print(f"schema.code.enum (n={len(_enum)}): {_enum}")
    print(f"set(enum) == set(ERROR_CODES): {set(_enum) == set(ERROR_CODES)}")
    print(f"len(enum) == len(ERROR_CODES): {len(_enum) == len(ERROR_CODES)}")
    print(f"schema_only (in enum, not ERROR_CODES): {sorted(set(_enum) - set(ERROR_CODES))}")
    print(f"error_codes_only (in ERROR_CODES, not enum): {sorted(set(ERROR_CODES) - set(_enum))}")
    print(f"enum == list(ERROR_CODES) [order-preserving, informational]: {_enum == list(ERROR_CODES)}")
    print(f"enum == sorted(ERROR_CODES) [literal, informational]: {_enum == sorted(ERROR_CODES)}")
    print("--- RED 原文演示（非法载荷逐个触发 ValidationError）---")
    for name in sorted(_ILLEGAL_CASES):
        try:
            _VALIDATOR.validate(_ILLEGAL_CASES[name])
        except jsonschema.ValidationError as exc:
            print(f"[RED-OK] {name}: {exc.message}")
        else:
            print(f"[RED-FAIL] {name}: schema 未拒绝（不应发生）")
