"""U1 读侧 schema 降级（W1-05）——机械化测试（通道 A / L5）。

覆盖：
    - 轻量校验与写侧契约**检测力等价**（good/bad 语料逐条比对）
    - 非严格：坏行跳过 + 登记（registry），`read_integrity_ok() == False`，合法事件照常返回
    - 严格（`EUREKA_LEDGER_STRICT=1`）：坏行抛 `ReplayError`
    - schema 漂移（manifest `schema_sha` ≠ 当前 schema）：非严格标记 + 强制重验；严格抛错
    - 合法历史不受影响（两种模式结果一致、`ok == True`）
    - JSON 结构损坏仍在两种模式抛 `ReplayError`（保留既有语义）

纪律：每案内嵌红先证（先故意断言反事实 → 期望 `AssertionError`，再正向断言）。
设置 `W1_EVIDENCE_DIR` 时落证据 JSON（含 self_checks）。
"""

import json
import os
import sys
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import u1_governance_ledger as u1  # noqa: E402
import u1_ledger_manifest as lm  # noqa: E402

EVIDENCE_DIR = os.environ.get("W1_EVIDENCE_DIR")


def _record(name, red, green, self_checks):
    if not EVIDENCE_DIR:
        return
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    payload = {
        "case": name,
        "red_first": red,
        "green": green,
        "self_checks": self_checks,
    }
    target = os.path.join(EVIDENCE_DIR, f"{name}.json")
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, target)


def _event(**overrides):
    event = {
        "event_type": "状态_标注",
        "checkpoint_ref": "read-side",
        "decision": "读侧降级测试事件",
        "rationale": "f37 W1-05 读侧降级",
        "source": "系统自动",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": "2026-10-28T12:00:00+00:00",
    }
    event.update(overrides)
    return event


def _write_jsonl(path, records):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _forge_manifest_schema_drift(ledger):
    """把已生成 manifest 的 `schema_sha` 改为伪造值，制造 schema 漂移。"""
    manifest_path = lm.manifest_path_for(ledger)
    manifest = lm.load_manifest(manifest_path)
    manifest["schema_sha"] = "sha256:" + "0" * 64
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return manifest_path


@pytest.fixture(autouse=True)
def _isolate(monkeypatch):
    monkeypatch.delenv("EUREKA_LEDGER_STRICT", raising=False)
    monkeypatch.delenv(lm.MANIFEST_PATH_ENV, raising=False)
    monkeypatch.delenv("EUREKA_LEDGER_BADLINE_REGISTRY", raising=False)
    monkeypatch.delenv(lm.MANIFEST_ENV, raising=False)
    u1.reset_manifest_state()
    u1._READ_DIAGNOSTICS.clear()
    yield
    u1.reset_manifest_state()
    u1._READ_DIAGNOSTICS.clear()


# ---------------------------------------------------------------------------
# 1. 检测力等价（轻量 vs 写侧契约）
# ---------------------------------------------------------------------------
def test_light_validator_equivalent_to_contract():
    valid = _event()
    corpus = [valid]
    for field in u1._REQUIRED_EVENT_FIELDS:
        broken = dict(valid)
        del broken[field]
        corpus.append(broken)
    extra = dict(valid)
    extra["unexpected"] = "x"
    corpus.append(extra)
    corpus.extend(
        [
            _event(event_type="非法类型"),
            _event(source="未知来源"),
            _event(closure_status="二值"),
            _event(id="not-a-uuid"),
            _event(decision=123),
        ]
    )

    bad = _event(source="未知来源")
    # RED：断言「轻量校验放过非法 source」→ 必失败
    with pytest.raises(AssertionError):
        assert u1._light_contract_error(bad) is None, "counterfactual: 轻量校验必须拒绝非法枚举"

    for idx, record in enumerate(corpus):
        light = u1._light_contract_error(record) is None
        contract = u1._contract_error(record) is None
        assert light == contract, f"检测力不等价 @ corpus[{idx}]: light={light} contract={contract}"

    # 唯一刻意收紧项（已登记）：timestamp 可解析性是回放排序前置；
    # jsonschema 不做 format 校验，故此处 light 比 strict 更严（非等价）。
    ts_bad = _event(timestamp="2026-13-99 25:99:99")
    assert u1._contract_error(ts_bad) is None
    assert u1._light_contract_error(ts_bad) is not None

    assert u1._light_contract_error(valid) is None
    _record(
        "read_side_light_validator_equivalent_to_contract",
        red={"assertion": "assert light(bad) is None", "expected": "AssertionError", "raised": True},
        green={"assertion": "light/contract agree on schema corpus; timestamp known tighter", "passed": True},
        self_checks={
            "corpus_size": len(corpus),
            "valid_accepted": True,
            "timestamp_asymmetry_documented": True,
        },
    )


def test_historical_non_uuid_id_not_treated_as_bad(tmp_path):
    """历史账本存在 `evt_*` 形态 id（13 行）——读侧不得因此判坏行。"""
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(
        ledger,
        [
            _event(id="evt_1786177150267_9vm1pr", decision="早期事件"),
            _event(decision="新事件"),
        ],
    )
    events = u1._replay("read-side", ledger)
    diag = u1.read_diagnostics()

    # RED：断言「历史 id 被判坏行」→ 必失败
    with pytest.raises(AssertionError):
        assert diag["bad_lines"] != [], "counterfactual: 非 UUID 历史 id 不得判坏行（写侧加固不回溯）"

    assert len(events) == 2
    assert diag["ok"] is True
    _record(
        "read_side_historical_non_uuid_id_not_treated_as_bad",
        red={"assertion": "assert diag['bad_lines'] != []", "expected": "AssertionError", "raised": True},
        green={"assertion": "both rows valid; ok True", "passed": True},
        self_checks={"returned": len(events), "bad_lines": len(diag["bad_lines"])},
    )


# ---------------------------------------------------------------------------
# 2. 非严格：坏行跳过 + 登记
# ---------------------------------------------------------------------------
def test_non_strict_bad_row_skipped_and_registered(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    bad = _event(decision="坏行-非法枚举", source="未知来源")
    good = _event(decision="合法行")
    _write_jsonl(ledger, [bad, good])

    events = u1._replay("read-side", ledger)
    diag = u1.read_diagnostics()
    registry = ledger + ".badlines.json"

    self_checks = {
        "returned_events": len(events),
        "bad_lines": diag["bad_lines"],
        "lines_total": diag["lines_total"],
        "lines_valid": diag["lines_valid"],
        "registry_exists": os.path.isfile(registry),
        "integrity_ok": u1.read_integrity_ok(),
    }

    # RED：断言「坏行未被登记」→ 必失败
    with pytest.raises(AssertionError):
        assert diag["bad_lines"] == [], "counterfactual: 坏行必须被登记，不得静默当合法"

    assert len(events) == 1
    assert events[0]["decision"] == "合法行"
    assert diag["lines_total"] == 2 and diag["lines_valid"] == 1
    assert len(diag["bad_lines"]) == 1 and diag["bad_lines"][0]["line"] == 1
    assert diag["schema_drift"] is False
    assert u1.read_integrity_ok() is False
    assert os.path.isfile(registry)
    with open(registry, "r", encoding="utf-8") as f:
        payload = json.load(f)
    assert payload["bad_line_total"] == 1
    assert payload["schema_drift"] is False
    _record(
        "read_side_non_strict_bad_row_skipped_and_registered",
        red={"assertion": "assert diag['bad_lines'] == []", "expected": "AssertionError", "raised": True},
        green={"assertion": "1 skipped+registered, 1 valid returned, integrity false", "passed": True},
        self_checks=self_checks,
    )


# ---------------------------------------------------------------------------
# 3. 严格：坏行抛错
# ---------------------------------------------------------------------------
def test_strict_raises_on_bad_row(tmp_path, monkeypatch):
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(ledger, [_event(decision="合法行"), _event(decision="坏行", closure_status="二值")])
    monkeypatch.setenv("EUREKA_LEDGER_STRICT", "1")

    raised = False
    try:
        u1._replay("read-side", ledger)
    except u1.ReplayError:
        raised = True
    diag = u1.read_diagnostics()

    # RED：断言「严格模式不抛」→ 必失败
    with pytest.raises(AssertionError):
        assert raised is False, "counterfactual: strict 模式遇到坏行必须抛 ReplayError"

    assert raised is True
    assert diag["strict"] is True
    _record(
        "read_side_strict_raises_on_bad_row",
        red={"assertion": "assert raised is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "ReplayError raised in strict mode", "passed": True},
        self_checks={"strict_flag": diag["strict"], "lines_total": diag["lines_total"]},
    )


def test_strict_accepts_valid_history(tmp_path, monkeypatch):
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(ledger, [_event(decision=f"合法-{i}") for i in range(5)])
    monkeypatch.setenv("EUREKA_LEDGER_STRICT", "1")

    events = u1._replay("read-side", ledger)
    self_checks = {"returned": len(events), "strict": u1.read_diagnostics()["strict"]}

    # RED：断言「合法历史在 strict 被拒」→ 必失败
    with pytest.raises(AssertionError):
        assert len(events) == 0, "counterfactual: 合法历史不得被 strict 拒绝"

    assert len(events) == 5
    assert u1.read_diagnostics()["ok"] is True
    _record(
        "read_side_strict_accepts_valid_history",
        red={"assertion": "assert len(events) == 0", "expected": "AssertionError", "raised": True},
        green={"assertion": "5 valid events accepted", "passed": True},
        self_checks=self_checks,
    )


# ---------------------------------------------------------------------------
# 4. 合法历史不受影响（两种模式一致）
# ---------------------------------------------------------------------------
def test_valid_history_unaffected_in_both_modes(tmp_path, monkeypatch):
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(ledger, [_event(decision=f"e-{i}", checkpoint_ref="read-side") for i in range(4)])

    relaxed = u1._replay("read-side", ledger)
    relaxed_diag = u1.read_diagnostics()
    monkeypatch.setenv("EUREKA_LEDGER_STRICT", "1")
    strict = u1._replay("read-side", ledger)
    diag = u1.read_diagnostics()

    self_checks = {
        "relaxed": len(relaxed),
        "strict": len(strict),
        "relaxed_ok": relaxed_diag["ok"],
        "strict_ok": diag["ok"],
        "registry_created": os.path.exists(ledger + ".badlines.json"),
    }

    # RED：断言「合法历史产生坏行」→ 必失败
    with pytest.raises(AssertionError):
        assert relaxed_diag["bad_lines"] != [], "counterfactual: 合法历史不得登记坏行"

    assert relaxed == strict
    assert len(relaxed) == 4
    assert relaxed_diag["ok"] is True and diag["ok"] is True
    assert not os.path.exists(ledger + ".badlines.json")
    _record(
        "read_side_valid_history_unaffected_in_both_modes",
        red={"assertion": "assert relaxed_diag['bad_lines'] != []", "expected": "AssertionError", "raised": True},
        green={"assertion": "relaxed == strict == 4, ok True, no registry", "passed": True},
        self_checks=self_checks,
    )


# ---------------------------------------------------------------------------
# 5. schema 漂移
# ---------------------------------------------------------------------------
def test_schema_drift_detected_non_strict(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    u1._append(_event(decision="建基线"), ledger)
    assert os.path.isfile(lm.manifest_path_for(ledger)), "器械自检：manifest 必须存在"
    _forge_manifest_schema_drift(ledger)

    events = u1._replay("read-side", ledger)
    diag = u1.read_diagnostics()

    # RED：断言「漂移未被识别」→ 必失败
    with pytest.raises(AssertionError):
        assert diag["schema_drift"] is False, "counterfactual: manifest schema_sha 与当前不一致必须标记漂移"

    assert diag["schema_drift"] is True
    assert diag["schema_sha_manifest"] != diag["schema_sha_current"]
    assert diag["ok"] is False and u1.read_integrity_ok() is False
    assert len(events) == 1  # 行内容仍合规 → 可读，但完整性不成立
    assert os.path.isfile(ledger + ".badlines.json"), "漂移亦须登记"
    _record(
        "read_side_schema_drift_detected_non_strict",
        red={"assertion": "assert diag['schema_drift'] is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "drift flagged, ok False, valid row readable", "passed": True},
        self_checks={"manifest_sha": diag["schema_sha_manifest"], "current_sha": diag["schema_sha_current"]},
    )


def test_schema_drift_strict_raises(tmp_path, monkeypatch):
    ledger = str(tmp_path / "events.jsonl")
    u1._append(_event(decision="建基线"), ledger)
    _forge_manifest_schema_drift(ledger)
    monkeypatch.setenv("EUREKA_LEDGER_STRICT", "1")

    raised = False
    try:
        u1._replay("read-side", ledger)
    except u1.ReplayError as exc:
        raised = "drift" in str(exc) or "漂移" in str(exc)
    diag = u1.read_diagnostics()

    # RED：断言「strict 下漂移仍放行」→ 必失败
    with pytest.raises(AssertionError):
        assert raised is False, "counterfactual: strict + schema 漂移必须 fail-closed"

    assert raised is True
    assert diag["schema_drift"] is True
    _record(
        "read_side_schema_drift_strict_raises",
        red={"assertion": "assert raised is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "ReplayError on drift under strict", "passed": True},
        self_checks={"drift": diag["schema_drift"], "strict": diag["strict"]},
    )


def test_drift_forces_contract_revalidation(tmp_path, monkeypatch):
    """漂移时即使轻量校验被削弱，也必须用 jsonschema 重验并拒绝不合规行。"""
    ledger = str(tmp_path / "events.jsonl")
    u1._append(_event(decision="建基线"), ledger)
    # 追加一个「轻量校验看不出、jsonschema 能看出」的坏行（额外字段）
    bad = _event(decision="漂移重验坏行")
    bad["unexpected_extra"] = "x"
    with open(ledger, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(bad, ensure_ascii=False) + "\n")

    monkeypatch.setattr(u1, "_light_contract_error", lambda record: None)

    # 无漂移 + 被削弱的轻量校验 → 坏行被误当合法（证明漂移重验不是恒真）
    _events_no_drift = u1._replay("read-side", ledger)
    no_drift_diag = u1.read_diagnostics()
    assert len(_events_no_drift) == 2

    _forge_manifest_schema_drift(ledger)
    events = u1._replay("read-side", ledger)
    diag = u1.read_diagnostics()

    # RED：断言「漂移后坏行仍被接受」→ 必失败
    with pytest.raises(AssertionError):
        assert len(events) == 2, "counterfactual: 漂移必须触发 jsonschema 重验并拒掉坏行"

    assert no_drift_diag["schema_drift"] is False
    assert len(events) == 1
    assert diag["schema_drift"] is True
    assert diag["bad_lines"] and diag["bad_lines"][0]["reason"] == "schema_drift_revalidation"
    assert diag["ok"] is False
    _record(
        "read_side_drift_forces_contract_revalidation",
        red={"assertion": "assert len(events) == 2 after drift", "expected": "AssertionError", "raised": True},
        green={"assertion": "drift revalidation drops bad row (1 left)", "passed": True},
        self_checks={
            "no_drift_bad_lines": len(no_drift_diag["bad_lines"]),
            "drift_bad_lines": len(diag["bad_lines"]),
            "reason": diag["bad_lines"][0]["reason"] if diag["bad_lines"] else None,
        },
    )


# ---------------------------------------------------------------------------
# 6. JSON 结构损坏仍是硬错误（保留既有语义）
# ---------------------------------------------------------------------------
def test_malformed_json_still_raises_in_relaxed_mode(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    os.makedirs(os.path.dirname(ledger), exist_ok=True)
    with open(ledger, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"broken": \n')

    raised = False
    try:
        u1._replay("read-side", ledger)
    except u1.ReplayError:
        raised = True

    # RED：断言「非严格模式吞掉 JSON 损坏」→ 必失败
    with pytest.raises(AssertionError):
        assert raised is False, "counterfactual: JSON 结构损坏必须抛 ReplayError"

    assert raised is True
    _record(
        "read_side_malformed_json_still_raises_in_relaxed_mode",
        red={"assertion": "assert raised is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "ReplayError raised", "passed": True},
        self_checks={"strict": u1.strict_mode()},
    )


def test_clean_replay_reports_integrity_ok(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(ledger, [_event(decision="干净历史")])
    u1._replay("read-side", ledger)
    diag = u1.read_diagnostics()

    # RED：断言「干净历史完整性不成立」→ 必失败
    with pytest.raises(AssertionError):
        assert diag["ok"] is False, "counterfactual: 无坏行/无漂移时 ok 必须为 True"

    assert diag["ok"] is True and u1.read_integrity_ok() is True
    _record(
        "read_side_clean_replay_reports_integrity_ok",
        red={"assertion": "assert diag['ok'] is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "ok True and integrity_ok True", "passed": True},
        self_checks={"ok": diag["ok"], "bad_lines": len(diag["bad_lines"])},
    )
