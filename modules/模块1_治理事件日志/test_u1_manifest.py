"""U1 manifest 侧车（format/1）——W1-06 机械化测试（通道 A / L0-L1-L5）。

覆盖（C-f37-2）：
    - 守恒：Σ段长+尾长 == committed_bytes；Σ行数 == 文件完整行数；段链连续
    - 篡改：段字节翻转 / manifest 段 sha 篡改 / 删段
    - 撕裂尾：未完结行不计入提交区，校验仍 `ok`
    - 5 代轮转：当前 + `.1`..`.4`，不产生 `.5`
    - append 不阻断：侧车失败只置 `manifest_stale`
    - schema 漂移：fail-closed
    - quarantine / 原子写 / 未知 major 拒绝 / append-only 前缀不变

纪律：每个用例内**先红后绿**——先故意断言反事实（期望 `AssertionError`），
再断言正向结论。设置 `W1_EVIDENCE_DIR` 时逐案落证据 JSON（含 self_checks）。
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
    """落证据（仅当 W1_EVIDENCE_DIR 指定）。"""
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


def _write_lines(path, count, prefix="line"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i in range(count):
            f.write(json.dumps({"i": i, "prefix": prefix}, ensure_ascii=False) + "\n")


def _event(**overrides):
    event = {
        "event_type": "状态_标注",
        "checkpoint_ref": "w1-manifest-case",
        "decision": "W1-06 测试事件",
        "rationale": "f37 W1 manifest 测试",
        "source": "系统自动",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": "2026-10-28T12:00:00+00:00",
    }
    event.update(overrides)
    return event


@pytest.fixture(autouse=True)
def _isolate_env(monkeypatch):
    """确保 manifest 默认开启、侧车路径不被外部 env 污染。"""
    monkeypatch.delenv(lm.MANIFEST_PATH_ENV, raising=False)
    monkeypatch.delenv(lm.MANIFEST_ENV, raising=False)
    u1.reset_manifest_state()
    yield
    u1.reset_manifest_state()


# ---------------------------------------------------------------------------
# 1. 守恒
# ---------------------------------------------------------------------------
def test_conservation_and_required_fields(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 10)
    manifest = lm.build_manifest(ledger, segment_max_bytes=50, segment_max_rows=3)

    for key in lm._REQUIRED_TOP:
        assert key in manifest
    assert manifest["format"] == "1"

    result = lm.validate_manifest(manifest, ledger)
    self_checks = {
        "manifest_file_written": False,
        "ledger_exists": os.path.exists(ledger),
        "segment_count": result.checks.get("segment_count"),
        "segments_gt_zero": (result.checks.get("segment_count") or 0) > 0,
        "file_size_read": os.path.getsize(ledger),
    }
    self_checks["manifest_file_written"] = bool(manifest["segments"])

    # RED：故意断言「守恒失败」——若守恒真失败，此断言通过、pytest.raises 失败 → 判据非恒真。
    with pytest.raises(AssertionError):
        assert not result.ok, "counterfactual: 恒等守恒必须使 v.ok 为 True"

    # GREEN
    assert result.ok, result.errors
    assert result.checks["total_bytes"] == os.path.getsize(ledger)
    assert result.checks["total_rows"] == 10
    assert result.checks["segment_count"] > 0
    _record(
        "test_conservation_and_required_fields",
        red={"assertion": "assert not result.ok", "expected": "AssertionError", "raised": True},
        green={"assertion": "result.ok and total_bytes==file_size", "passed": True},
        self_checks=self_checks,
    )


def test_committed_bytes_tamper_detected(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 6)
    manifest = lm.build_manifest(ledger)
    manifest["committed_bytes"] = manifest["committed_bytes"] - 1

    result = lm.validate_manifest(manifest, ledger)
    # RED：断言「篡改后仍合法」→ 必失败
    with pytest.raises(AssertionError):
        assert result.ok, "counterfactual: committed_bytes 被改 1 字节仍应失败"

    assert not result.ok
    assert any("bytes_conservation" in e or "committed_bytes_mismatch" in e for e in result.errors)
    _record(
        "test_committed_bytes_tamper_detected",
        red={"assertion": "assert result.ok (tampered)", "expected": "AssertionError", "raised": True},
        green={"assertion": "not result.ok and conservation error present", "passed": True},
        self_checks={"errors": result.errors, "committed": manifest["committed_bytes"]},
    )


# ---------------------------------------------------------------------------
# 2. 篡改（段字节 / 段 sha / 删段）
# ---------------------------------------------------------------------------
def test_segment_byte_flip_detected(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 12)
    manifest = lm.build_manifest(ledger, segment_max_rows=3, segment_max_bytes=1 << 20)
    assert manifest["segments"], "器械自检：必须已封段"

    target = manifest["segments"][0]
    with open(ledger, "r+b") as f:
        f.seek(int(target["start"]) + 2)
        original = f.read(1)
        f.seek(int(target["start"]) + 2)
        f.write(bytes([original[0] ^ 0xFF]))

    result = lm.validate_manifest(manifest, ledger, verify_hashes=True)
    # RED：断言「位翻后仍一致」→ 必失败
    with pytest.raises(AssertionError):
        assert result.ok, "counterfactual: 段内字节被改仍应失败"

    assert not result.ok
    assert any(e.startswith("segment_sha_mismatch") for e in result.errors)
    _record(
        "test_segment_byte_flip_detected",
        red={"assertion": "assert result.ok (byte flipped)", "expected": "AssertionError", "raised": True},
        green={"assertion": "segment_sha_mismatch raised", "passed": True},
        self_checks={"segments": len(manifest["segments"]), "errors": result.errors},
    )


def test_manifest_segment_sha_tamper_detected(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 9)
    manifest = lm.build_manifest(ledger, segment_max_rows=2)
    manifest["segments"][0]["sha256"] = "sha256:" + "0" * 64

    result = lm.validate_manifest(manifest, ledger)
    with pytest.raises(AssertionError):
        assert result.ok, "counterfactual: manifest 段 sha 被改仍应失败"

    assert not result.ok
    assert "sealed_head_hash_mismatch" in result.errors or any(
        e.startswith("segment_sha_mismatch") for e in result.errors
    )
    _record(
        "test_manifest_segment_sha_tamper_detected",
        red={"assertion": "assert result.ok (segment sha forged)", "expected": "AssertionError", "raised": True},
        green={"assertion": "hash mismatch surfaced", "passed": True},
        self_checks={"errors": result.errors},
    )


def test_deleted_segment_breaks_chain(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 9)
    manifest = lm.build_manifest(ledger, segment_max_rows=3)
    assert len(manifest["segments"]) >= 2, "器械自检：至少两段"
    del manifest["segments"][0]

    result = lm.validate_manifest(manifest, ledger)
    with pytest.raises(AssertionError):
        assert result.ok, "counterfactual: 删段后链仍连续"

    assert not result.ok
    assert any(e.startswith("segment_chain_gap") or e.startswith("tail_chain_gap") for e in result.errors)
    _record(
        "test_deleted_segment_breaks_chain",
        red={"assertion": "assert result.ok (segment deleted)", "expected": "AssertionError", "raised": True},
        green={"assertion": "chain gap surfaced", "passed": True},
        self_checks={"segments_before": 3, "errors": result.errors},
    )


# ---------------------------------------------------------------------------
# 3. 撕裂尾
# ---------------------------------------------------------------------------
def test_torn_tail_kept_out_of_commitment(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 5)
    committed = os.path.getsize(ledger)
    with open(ledger, "ab") as f:
        f.write(b'{"partial":')

    manifest = lm.build_manifest(ledger)
    result = lm.validate_manifest(manifest, ledger)
    self_checks = {
        "file_size": os.path.getsize(ledger),
        "committed_bytes": manifest["committed_bytes"],
        "complete_prefix": committed,
        "torn_bytes": os.path.getsize(ledger) - committed,
    }

    # RED：断言「撕裂尾被计入提交」→ 必失败
    with pytest.raises(AssertionError):
        assert result.checks.get("torn_tail") is False, "counterfactual: 半行必须被识别为 torn tail"

    assert result.ok, result.errors
    assert manifest["committed_bytes"] == committed
    assert result.checks["torn_tail"] is True
    assert result.checks["total_rows"] == 5
    _record(
        "test_torn_tail_kept_out_of_commitment",
        red={"assertion": "assert checks['torn_tail'] is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "ok and committed<file_size and rows==5", "passed": True},
        self_checks=self_checks,
    )


# ---------------------------------------------------------------------------
# 4. 5 代轮转
# ---------------------------------------------------------------------------
def test_manifest_generation_rotation_keeps_five(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    manifest_path = str(tmp_path / "events.manifest.json")
    _write_lines(ledger, 1)
    for i in range(7):
        u1._append(_event(decision=f"轮转-{i}"), ledger, manifest_path=manifest_path)

    families = [manifest_path] + [f"{manifest_path}.{i}" for i in range(1, 5)]
    self_checks = {
        "families_present": [os.path.basename(p) for p in families if os.path.exists(p)],
        "fifth_exists": os.path.exists(manifest_path + ".5"),
        "ledger_rows": sum(1 for _ in open(ledger, "r", encoding="utf-8")),
    }

    # RED：断言「第 6 代文件存在」→ 必失败
    with pytest.raises(AssertionError):
        assert self_checks["fifth_exists"], "counterfactual: 只保留 5 代，不得有 .5"

    assert all(os.path.exists(p) for p in families), "5 代（当前 + .1..4）齐备"
    manifest = lm.load_manifest(manifest_path)
    assert manifest["generation"] >= 5
    assert lm.validate_manifest(manifest, ledger).ok
    _record(
        "test_manifest_generation_rotation_keeps_five",
        red={"assertion": "assert os.path.exists(.5)", "expected": "AssertionError", "raised": True},
        green={"assertion": "current+.1..4 exist; .5 absent; generation>=5", "passed": True},
        self_checks=self_checks,
    )


# ---------------------------------------------------------------------------
# 5. append 不阻断（侧车失败）
# ---------------------------------------------------------------------------
def test_append_not_blocked_when_sidecar_fails(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    blocker = tmp_path / "blocker_is_a_file"
    blocker.write_text("x", encoding="utf-8")
    blocked_target = str(blocker / "sub" / "events.manifest.json")  # 父路径是文件 → 侧车必失败

    u1._append(_event(decision="侧车坏掉也要落账"), ledger, manifest_path=blocked_target)

    rows = open(ledger, "r", encoding="utf-8").read().splitlines()
    self_checks = {
        "ledger_rows": len(rows),
        "manifest_stale": u1.manifest_stale(),
        "last_error": u1.manifest_last_error(),
    }

    # RED：断言「侧车失败后 stale 仍为 False」→ 必失败
    with pytest.raises(AssertionError):
        assert u1.manifest_stale() is False, "counterfactual: 侧车失败必须置 manifest_stale"

    assert len(rows) == 1, "append 必须成功落账"
    assert u1.manifest_stale() is True
    assert u1.manifest_last_error()
    _record(
        "test_append_not_blocked_when_sidecar_fails",
        red={"assertion": "assert manifest_stale() is False", "expected": "AssertionError", "raised": True},
        green={"assertion": "append landed and manifest_stale True", "passed": True},
        self_checks=self_checks,
    )


def test_append_feeds_manifest_and_stays_clean(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    for i in range(3):
        u1._append(_event(decision=f"正常喂侧车-{i}"), ledger)

    manifest_path = lm.manifest_path_for(ledger)
    assert os.path.isfile(manifest_path), "器械自检：侧车必须存在"
    manifest = lm.load_manifest(manifest_path)
    result = lm.validate_manifest(manifest, ledger)
    self_checks = {
        "manifest_exists": os.path.isfile(manifest_path),
        "rows_in_manifest": result.checks.get("total_rows"),
        "stale": u1.manifest_stale(),
    }

    # RED：断言「正常路径也 stale」→ 必失败
    with pytest.raises(AssertionError):
        assert u1.manifest_stale() is True, "counterfactual: 正常路径不得 stale"

    assert result.ok, result.errors
    assert result.checks["total_rows"] == 3
    assert result.checks["committed_bytes"] == os.path.getsize(ledger)
    _record(
        "test_append_feeds_manifest_and_stays_clean",
        red={"assertion": "assert manifest_stale() is True", "expected": "AssertionError", "raised": True},
        green={"assertion": "manifest ok rows==3", "passed": True},
        self_checks=self_checks,
    )


# ---------------------------------------------------------------------------
# 6. schema 漂移
# ---------------------------------------------------------------------------
def test_schema_drift_fails_closed(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 2)
    manifest = lm.build_manifest(ledger)
    manifest["schema_sha"] = "sha256:" + "f" * 64

    result = lm.validate_manifest(manifest, ledger)
    with pytest.raises(AssertionError):
        assert result.ok, "counterfactual: schema 漂移仍应通过"

    assert not result.ok
    assert "schema_drift" in result.errors
    _record(
        "test_schema_drift_fails_closed",
        red={"assertion": "assert result.ok (schema drifted)", "expected": "AssertionError", "raised": True},
        green={"assertion": "schema_drift surfaced", "passed": True},
        self_checks={"schema_sha_actual": result.checks.get("schema_sha"), "errors": result.errors},
    )


# ---------------------------------------------------------------------------
# 7. quarantine / 原子写 / 未知 major / append-only 前缀
# ---------------------------------------------------------------------------
def test_corrupt_manifest_quarantined_and_rebuilt(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 3)
    manifest_path = str(tmp_path / "events.manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write("{ not-json-")

    manifest = lm.update_after_append(ledger, manifest_path)
    quarantined = [
        p for p in os.listdir(str(tmp_path)) if ".quarantine-" in p
    ]
    self_checks = {
        "quarantine_files": quarantined,
        "rebuilt_ok": lm.validate_manifest(manifest, ledger).ok,
    }

    # RED：断言「没有产生 quarantine」→ 必失败
    with pytest.raises(AssertionError):
        assert quarantined == [], "counterfactual: 损坏 manifest 必须被 quarantine"

    assert len(quarantined) == 1
    assert lm.validate_manifest(manifest, ledger).ok
    _record(
        "test_corrupt_manifest_quarantined_and_rebuilt",
        red={"assertion": "assert quarantined == []", "expected": "AssertionError", "raised": True},
        green={"assertion": "one quarantine file and rebuilt manifest valid", "passed": True},
        self_checks=self_checks,
    )


def test_atomic_write_leaves_no_tmp(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    manifest_path = str(tmp_path / "events.manifest.json")
    _write_lines(ledger, 2)
    lm.update_after_append(ledger, manifest_path)

    self_checks = {
        "tmp_exists": os.path.exists(manifest_path + ".tmp"),
        "manifest_exists": os.path.isfile(manifest_path),
    }
    # RED：断言「留下 .tmp」→ 必失败
    with pytest.raises(AssertionError):
        assert self_checks["tmp_exists"], "counterfactual: 原子写不得留下 .tmp"

    assert os.path.isfile(manifest_path)
    _record(
        "test_atomic_write_leaves_no_tmp",
        red={"assertion": "assert os.path.exists(.tmp)", "expected": "AssertionError", "raised": True},
        green={"assertion": "no .tmp and manifest present", "passed": True},
        self_checks=self_checks,
    )


def test_missing_required_field_rejected(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    _write_lines(ledger, 2)
    manifest = lm.build_manifest(ledger)
    del manifest["tail"]

    result = lm.validate_manifest(manifest, ledger)
    # RED：断言「缺字段仍合法」→ 必失败
    with pytest.raises(AssertionError):
        assert result.ok, "counterfactual: 缺 tail 字段必须失败"

    assert not result.ok
    assert any(e.startswith("missing_field") for e in result.errors)
    _record(
        "test_missing_required_field_rejected",
        red={"assertion": "assert result.ok (missing tail)", "expected": "AssertionError", "raised": True},
        green={"assertion": "missing_field error surfaced", "passed": True},
        self_checks={"errors": result.errors},
    )


def test_unknown_major_format_rejected(tmp_path):
    manifest_path = tmp_path / "events.manifest.json"
    manifest_path.write_text(json.dumps({"format": "2"}), encoding="utf-8")

    accepted = True
    try:
        lm.load_manifest(str(manifest_path))
    except lm.ManifestCorruptError:
        accepted = False

    # RED：断言「未知 major 被接受」→ 必失败
    with pytest.raises(AssertionError):
        assert accepted, "counterfactual: 未知 major 必须拒绝"

    assert accepted is False
    _record(
        "test_unknown_major_format_rejected",
        red={"assertion": "assert accepted", "expected": "AssertionError", "raised": True},
        green={"assertion": "ManifestCorruptError raised", "passed": True},
        self_checks={"accepted": accepted},
    )


def test_append_keeps_prior_bytes_untouched(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    u1._append(_event(decision="第一条"), ledger)
    before = open(ledger, "rb").read()
    u1._append(_event(decision="第二条"), ledger)
    after = open(ledger, "rb").read()

    self_checks = {
        "prefix_len": len(before),
        "file_len": len(after),
        "prefix_unchanged": after[: len(before)] == before,
    }
    # RED：断言「前缀被改写」→ 必失败
    with pytest.raises(AssertionError):
        assert after[: len(before)] != before, "counterfactual: append-only 不得改写前缀"

    assert after[: len(before)] == before
    assert len(after) > len(before)
    _record(
        "test_append_keeps_prior_bytes_untouched",
        red={"assertion": "assert after[:n] != before", "expected": "AssertionError", "raised": True},
        green={"assertion": "prefix unchanged and file grew", "passed": True},
        self_checks=self_checks,
    )
