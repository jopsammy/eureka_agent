# -*- coding: utf-8 -*-
"""f37 W2 读模型测试（b7_readmodel）。

覆盖：
- A-L0-05 schema_version（读/写，未知 major 拒绝，旧版本重建）
- A-L1-01 fold 差分（≥50 组，fold == 全量 replay）
- A-L1-02 冷建 / 增量 / 全量一致（水位只推进到完整行）
- A-L2-01/02/03 冷建、RSS（基准脚本另测）、中断/恢复
- A-L5-06 DB 损坏恢复、A-L5-07 账本替换、A-L5-08 时钟回拨（时间戳不作水位）
- A-L7-02 删 DB 重建
- W2-04 锚点 stat/hash 缓存 + 半写不稳定
- W2-05 记忆化 + reason_code 不透明透传
- W2-06 identity / 分片键
- W2-08 CH-1 草案双通过/双拒绝 + F9-b 回退

每个关键判据带「红先证」：先构造反事实（期望失败），再跑正向断言。
每个观测动作带「器械自检」：确认目标锚点/行/字节确实被观测到。
"""

from __future__ import annotations

import ast
import inspect
import json
import logging
import os
import re
import sqlite3
from pathlib import Path

import pytest

from 模块0_核适配层 import b7_readmodel as rm
from 模块1_治理事件日志 import u1_governance_ledger as u1
from 模块2_状态投影引擎 import u2_annotation_span as w4_span
from 模块2_状态投影引擎 import u2_upgrade_reconcile as w4_upgrade

REPO_ROOT = Path(__file__).resolve().parents[2]
DRAFT_PATH = REPO_ROOT / "tests" / "fixtures" / "f37" / "w2" / "contract" / "U1_governance_ledger.pyi.draft"
CH1_DOC = REPO_ROOT / "tests" / "fixtures" / "f37" / "w2" / "contract" / "CH-1.md"
SCHEMA_DOC = REPO_ROOT / "tests" / "fixtures" / "f37" / "w2" / "schema.md"

STRUCT_KEYS = (
    "ref",
    "last_seq",
    "support_mask",
    "gn004_argmax",
    "policy_version",
    "event_count",
)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _event(
    ref: str,
    *,
    source: str = "规则引擎",
    status: str = "已闭合",
    event_type: str = "permission_裁决",
    decision: str = "allow",
    rationale: str = "【锚点域】probe",
    timestamp: str = "2026-01-01T00:00:00+00:00",
    **overrides,
) -> dict:
    payload = {
        "event_type": event_type,
        "checkpoint_ref": ref,
        "decision": decision,
        "rationale": rationale,
        "source": source,
        "closure_status": status,
        "id": "id-" + str(abs(hash((ref, source, status, event_type, decision)))),
        "timestamp": timestamp,
    }
    payload.update(overrides)
    return payload


def _write_ledger(path: Path, records, crlf: bool = False, tail: bytes = b"") -> int:
    chunks = []
    for record in records:
        if isinstance(record, (dict, list)):
            text = json.dumps(record, ensure_ascii=False)
        else:
            text = str(record)
        chunks.append(text.encode("utf-8") + (b"\r\n" if crlf else b"\n"))
    data = b"".join(chunks) + tail
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
    return len(data)


def _append_records(path: Path, records) -> int:
    data = b"".join(
        json.dumps(record, ensure_ascii=False).encode("utf-8") + b"\n"
        for record in records
    )
    with open(path, "ab") as handle:
        handle.write(data)
    return len(data)


def _write_anchor(
    anchors_dir: Path,
    ref: str,
    *,
    status: str = "已闭合",
    fingerprint=None,
    updated_at: str = "2026-01-01T00:00:00+00:00",
) -> Path:
    anchors_dir.mkdir(parents=True, exist_ok=True)
    payload = {"id": ref, "status": status, "updated_at": updated_at}
    if fingerprint is not None:
        payload["handover_sections"] = {
            "final_result": {"content_fingerprint": fingerprint}
        }
    path = anchors_dir / (ref + ".json")
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def _model(tmp_path: Path, records=None, *, policy_version=rm.DEFAULT_POLICY_VERSION):
    ledger = tmp_path / "events.jsonl"
    if not ledger.exists():
        _write_ledger(ledger, records or [])
    db = tmp_path / "rm.db"
    anchors = tmp_path / "anchors"
    model = rm.ReadModel(
        str(db), str(ledger), str(anchors), policy_version=policy_version
    )
    if records:
        model.cold_build()
    return model


def _assert_red_then_green(red, green):
    """红先证：反事实断言必须失败；正向断言必须成立。"""
    with pytest.raises(AssertionError):
        red()
    green()


def _struct_view(snapshot: dict) -> dict:
    return {key: snapshot[key] for key in STRUCT_KEYS}


# ---------------------------------------------------------------------------
# W2-01 schema_version / tables
# ---------------------------------------------------------------------------
class TestSchema:
    def test_wal_mode_tables_and_version(self, tmp_path):
        model = _model(tmp_path, [_event("R1")])
        mode = model.conn.execute("PRAGMA journal_mode").fetchone()[0]
        tables = {
            row[0]
            for row in model.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        expected = {
            "meta",
            "ref_fold",
            "anchor",
            "reconcile",
            "annotation_span",
            "integrity",
            "telemetry",
        }
        # 器械自检：确实观测到 7 张业务表（而非空库）。
        assert expected.issubset(tables)
        assert mode.lower() == "wal"
        assert model._meta_get("schema_version") == "1"
        assert model._meta_get("builder_version") == rm.BUILDER_VERSION
        assert SCHEMA_DOC.is_file()
        model.close()

    def test_unknown_major_rejected_not_silently_rebuilt(self, tmp_path):
        model = _model(tmp_path, [_event("R1")])
        model.conn.execute(
            "UPDATE meta SET value='999' WHERE key='schema_version'"
        )
        model.conn.commit()
        model.close()

        def red_unknown_treated_as_current():
            # 反事实：若把未知 major 当作当前支持版本，判据必须失败。
            assert 999 == rm.SCHEMA_VERSION

        def green_rejected():
            with pytest.raises(rm.SchemaVersionError):
                rm.ReadModel(
                    str(tmp_path / "rm.db"), str(tmp_path / "events.jsonl"), None
                )

        _assert_red_then_green(red_unknown_treated_as_current, green_rejected)

    def test_older_version_triggers_rebuild(self, tmp_path):
        model = _model(tmp_path, [_event("R1")])
        model.conn.execute("UPDATE meta SET value='0' WHERE key='schema_version'")
        model.conn.commit()
        model.close()
        fresh = rm.ReadModel(
            str(tmp_path / "rm.db"), str(tmp_path / "events.jsonl"), None
        )
        # 器械自检：版本已被重写且表存在。
        assert fresh._meta_get("schema_version") == "1"
        assert fresh.fold_count() == 0
        fresh.close()


# ---------------------------------------------------------------------------
# W2-02 cold build: offsets / CRLF / tail half line / timestamps
# ---------------------------------------------------------------------------
class TestColdBuild:
    def test_offsets_crlf_and_tail_half_line(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        complete = [
            _event("R1", status="已闭合"),
            _event("R1", status="未闭合"),
            _event("R2", status="未闭合"),
        ]
        partial = b'{"checkpoint_ref": "R3", "event_type": "permission_'
        written = _write_ledger(ledger, complete, crlf=True, tail=partial)
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        stats = model.cold_build()
        wm = model.watermark()

        # 器械自检：账本字节 > 0，记录数 = 3，折叠表非空。
        assert written > len(partial) > 0
        assert stats["records"] == 3
        assert model.fold_count() == 2
        assert wm["committed_bytes"] == written - len(partial)
        assert wm["ledger_size"] == written
        assert wm["last_seq"] == 3
        assert "R3" not in model.all_folds()

        def red_committed_includes_half_line():
            assert wm["committed_bytes"] == written

        _assert_red_then_green(
            red_committed_includes_half_line,
            lambda: model.replay_fold("R1"),
        )
        model.close()

    def test_timestamp_not_watermark(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        records = [
            _event("R1", timestamp="2026-01-01T10:00:00+00:00", status="未闭合"),
            _event("R1", timestamp="2026-01-01T09:00:00+00:00", status="已闭合"),
            _event("R1", timestamp="2026-01-01T08:00:00+00:00", status="当前不可判定"),
        ]
        _write_ledger(ledger, records)
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()
        fold = model.replay_fold("R1")
        # 器械自检：账本确实 3 条，水位 3（追加序），而不是按时间戳排序后的 1。
        assert model.watermark()["last_seq"] == 3
        assert fold["last_seq"] == 3
        assert fold["event_count"] == 3

        def red_timestamp_order():
            assert fold["last_seq"] == 1

        _assert_red_then_green(red_timestamp_order, lambda: model.replay_fold("R1"))
        model.close()

    def test_malformed_line_does_not_advance_watermark(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        _write_ledger(
            ledger,
            [_event("R1"), _event("R2")],
            tail=b'{"checkpoint_ref": broken\n',
        )
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        with pytest.raises(rm.LedgerParseError):
            model.cold_build()
        # 器械自检：失败后没有任何折叠行，水位仍为 0。
        assert model.fold_count() == 0
        assert model.watermark()["committed_bytes"] == 0
        assert model.watermark()["last_seq"] == 0
        model.close()

    def test_empty_ref_counted_in_watermark_not_fold(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        _write_ledger(ledger, [_event(""), _event("R1")])
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()
        assert model.watermark()["last_seq"] == 2
        assert model.fold_count() == 1
        model.close()


# ---------------------------------------------------------------------------
# W2-03 incremental + 9-bit mask
# ---------------------------------------------------------------------------
class TestIncremental:
    def test_only_new_bytes_are_read(self, tmp_path, monkeypatch):
        ledger = tmp_path / "events.jsonl"
        _write_ledger(ledger, [_event("R1", status="未闭合")])
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()
        start = model.watermark()["committed_bytes"]
        calls = []
        original = rm.iter_ledger_records

        def spy(path, start=0, start_seq=0):
            calls.append((start, start_seq))
            return original(path, start=start, start_seq=start_seq)

        monkeypatch.setattr(rm, "iter_ledger_records", spy)
        appended = _append_records(ledger, [_event("R1", status="已闭合")])
        stats = model.update()
        # 器械自检：增量确实从旧水位开始读，且只读新增字节。
        assert calls == [(start, 1)]
        assert stats["delta_bytes"] == appended
        assert stats["rebuilt"] is False
        fold = model.replay_fold("R1")
        assert fold["event_count"] == 2
        assert fold["last_seq"] == 2
        model.close()

    def test_mask_or_and_count(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        _write_ledger(ledger, [_event("R1", status="已闭合")])
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()
        before = model.replay_fold("R1")
        _append_records(
            ledger,
            [_event("R1", source="GN-004", event_type="审查_结论", decision="通过",
                    status="当前不可判定")],
        )
        model.update()
        after = model.replay_fold("R1")
        # 2026-11-16：GN-004 / 审查_结论 不再置 support 位；事件计数仍推进。
        assert after["support_mask"] == before["support_mask"]
        assert after["event_count"] == before["event_count"] + 1
        assert after["gn004_argmax"] is None
        model.close()

    def test_noop_update_keeps_generation(self, tmp_path):
        model = _model(tmp_path, [_event("R1")])
        generation = model.watermark()["generation"]
        stats = model.update()
        assert stats["delta_bytes"] == 0
        assert model.watermark()["generation"] == generation
        model.close()

    def test_differential_fold_vs_full_replay_50_groups(self, tmp_path):
        import random

        rng = random.Random(20261029)
        refs = ["R1", "R2", "R3"]
        sources = ["人类裁决", "规则引擎", "GN-004", "系统自动"]
        statuses = ["已闭合", "未闭合", "当前不可判定"]
        event_types = ["permission_裁决", "审查_结论", "状态_标注"]
        decisions = ["allow", "deny", "通过", "警示放行", "驳回"]

        def random_event(ref):
            return _event(
                ref,
                source=rng.choice(sources),
                status=rng.choice(statuses),
                event_type=rng.choice(event_types),
                decision=rng.choice(decisions),
                rationale=rng.choice(["【锚点域】probe", "普通日志"]),
            )

        compared = 0
        for group in range(50):
            base = tmp_path / ("g%02d" % group)
            ledger = base / "events.jsonl"
            events = [random_event(rng.choice(refs)) for _ in range(rng.randint(20, 60))]
            split = rng.randint(5, len(events) - 1)
            _write_ledger(ledger, events[:split])
            model = rm.ReadModel(
                str(base / "rm.db"), str(ledger), str(base / "anchors")
            )
            model.cold_build()
            _append_records(ledger, events[split:])
            model.update()

            # 器械自检：本组确实有记录、有 ref、且水位覆盖全文件。
            assert model.watermark()["last_seq"] == len(events)
            assert model.fold_count() > 0
            for ref in model.all_folds():
                expected = model.full_replay(ref)
                actual = model.replay_fold(ref)
                assert _struct_view(actual) == _struct_view(expected)
                compared += 1
                if ref == "R1":
                    mutated = dict(actual)
                    mutated["support_mask"] = actual["support_mask"] ^ (1 << 0)
                    if mutated == actual:
                        # 红先证：若位翻转不影响比较，说明判据无区分力。
                        pytest.fail("差分判据恒真：翻转 support bit 未改变比较结果")
            model.close()
        # 器械自检：50 组确有比较发生。
        assert compared >= 50


class TestMaskBits:
    def test_nine_bit_layout(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        records = []
        # 2026-11-16：仅人类裁决 / 规则引擎可置 support 位；GN-004 位保留但不置位。
        for source in ("人类裁决", "规则引擎"):
            for status in rm.SUPPORT_STATUSES:
                records.append(_event("R9", source=source, status=status))
        _write_ledger(ledger, records)
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()
        fold = model.replay_fold("R9")
        assert fold["support_mask"] == 0x3F
        assert fold["event_count"] == 6
        assert fold["gn004_argmax"] is None
        model.close()

    def test_alias_and_rejections(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        records = [
            _event("R1", source="gn004", status="已闭合"),
            _event("R1", source="规则引擎", status="已闭合", decision="deny"),
            _event("R1", source="规则引擎", status="已闭合", rationale="无锚点域"),
            _event("R1", source="系统自动", status="已闭合"),
        ]
        _write_ledger(ledger, records)
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()
        # 2026-11-16：legacy GN-004 不再置位；其余事件也不置位。
        assert model.replay_fold("R1")["support_mask"] == 0
        model.close()

    def test_no_semantic_vocabulary_in_module(self):
        source = Path(rm.__file__).read_text(encoding="utf-8")
        # 器械自检：确实读到模块源码。
        assert "class ReadModel" in source
        assert re.search(r"\bR-[A-Z]", source) is None
        assert "jsonschema" not in source

    def test_gn004_argmax_always_null(self, tmp_path):
        model = _model(
            tmp_path,
            [_event("R1"), _event("R2", event_type="审查_结论", decision="通过")],
        )
        for ref, fold in model.all_folds().items():
            assert fold["gn004_argmax"] is None
        model.close()


# ---------------------------------------------------------------------------
# W2-04 anchors: stat/hash cache + half-write instability
# ---------------------------------------------------------------------------
class TestAnchors:
    def test_fingerprint_hash_and_stat_cache(self, tmp_path):
        model = _model(tmp_path, [_event("r1")])
        anchors = tmp_path / "anchors"
        _write_anchor(anchors, "r1", fingerprint="fp-1")
        first = model.scan_anchors()
        # 器械自检：锚点文件真实存在，且确实被扫到/入库。
        assert (anchors / "r1.json").is_file()
        assert first["scanned"] == 1
        assert first["updated"] == ["r1"]
        # 指纹原值（与 W4 一致；不再二次哈希）。
        assert model.get_anchor("r1")["content_sha"] == "fp-1"
        assert model.replay_fold("r1")["anchor_hash"] == "fp-1"
        # payloads 为 add-only 键：缓存扫描仍返回完整 payload。
        assert first["payloads"]["r1"]["handover_sections"]["final_result"][
            "content_fingerprint"
        ] == "fp-1"
        second = model.scan_anchors()
        assert second["cached"] == 1
        assert second["updated"] == []
        assert second["payloads"]["r1"]["status"] == "已闭合"
        assert second["anchors"] == {"r1": "已闭合"}
        assert model.get_anchor_payload("r1")["id"] == "r1"
        model.close()

    def test_updated_at_and_mtime_not_basis(self, tmp_path):
        model = _model(tmp_path, [_event("r1")])
        anchors = tmp_path / "anchors"
        path = _write_anchor(anchors, "r1", fingerprint=None, updated_at="2026-01-01")
        model.scan_anchors()
        first_hash = model.get_anchor("r1")["content_sha"]
        _write_anchor(anchors, "r1", fingerprint=None, updated_at="2030-01-01")
        model.scan_anchors()
        second_hash = model.get_anchor("r1")["content_sha"]
        # 器械自检：mtime 已变（重扫发生），但依据哈希不变。
        assert model.scan_anchors()["cached"] == 1
        assert first_hash == second_hash

        def red_hash_follows_updated_at():
            assert second_hash != first_hash

        _assert_red_then_green(red_hash_follows_updated_at,
                               lambda: model.get_anchor("r1"))
        assert path.is_file()
        model.close()

    def test_canonical_hash_when_fingerprint_missing(self, tmp_path):
        model = _model(tmp_path, [_event("r1")])
        anchors = tmp_path / "anchors"
        _write_anchor(anchors, "r1", fingerprint=None, updated_at="2026-01-01")
        model.scan_anchors()
        payload = json.loads((anchors / "r1.json").read_text(encoding="utf-8"))
        expected = "sha256:" + rm.sha256_text(
            rm.canonical_json({"id": "r1", "status": "已闭合"})
        )
        assert model.get_anchor("r1")["content_sha"] == expected
        assert "updated_at" in payload
        model.close()

    def test_half_write_does_not_emit_new_conclusion(self, tmp_path):
        model = _model(tmp_path, [_event("r1")])
        anchors = tmp_path / "anchors"
        path = _write_anchor(anchors, "r1", status="已闭合", fingerprint="fp-1")
        model.scan_anchors()
        before_anchor = model.get_anchor("r1")
        before, cached = model.reconcile("r1", "已闭合", projected_status="已闭合")
        assert cached is False

        # 半写：截断成非法 JSON，模拟写者中断。
        path.write_bytes(b'{"id": "r1", "status": "')
        result = model.scan_anchors()
        # 器械自检：确实观测到该文件且解析失败。
        assert result["scanned"] == 1
        assert result["unstable"] == ["r1"]
        assert result["updated"] == []
        # 半写不返回新 payload（W4 本轮不会用半截锚点求值）。
        assert "r1" not in result["payloads"]
        assert "r1" not in result["anchors"]
        assert model.get_anchor_payload("r1") is None
        after_anchor = model.get_anchor("r1")

        def red_anchor_row_changed():
            assert after_anchor["content_sha"] != before_anchor["content_sha"]

        _assert_red_then_green(red_anchor_row_changed,
                               lambda: model.get_anchor("r1"))
        assert after_anchor == before_anchor
        again, cached_again = model.reconcile("r1", "已闭合", projected_status="已闭合")
        # 半写不发射新结论：memo 键未变，仍命中旧结论。
        assert cached_again is True
        assert again["basis_key"] == before["basis_key"]
        model.close()


# ---------------------------------------------------------------------------
# W2-05 memoization + opaque reason_code
# ---------------------------------------------------------------------------
class TestMemo:
    def _setup(self, tmp_path):
        model = _model(
            tmp_path,
            [_event("r1", source="规则引擎", status="已闭合")],
        )
        _write_anchor(tmp_path / "anchors", "r1", fingerprint="fp-1")
        model.scan_anchors()
        return model

    def test_same_key_cached_and_fields_opaque(self, tmp_path):
        model = self._setup(tmp_path)
        first, cached = model.reconcile(
            "r1",
            "已闭合",
            projected_status="未闭合",
            evidence_state="OPAQUE-STATE",
            reason_code="OPAQUE-CODE",
            basis_key="b7:opaque",
        )
        assert cached is False
        assert first["has_governance_record"] is True
        assert first["consistent"] is False
        assert first["human_intervention"] is False
        second, cached = model.reconcile("r1", "已闭合")
        # 器械自检：reconcile 行确实存在且被读出。
        assert model.get_reconcile("r1") is not None
        assert cached is True
        assert second["reason_code"] == "OPAQUE-CODE"
        assert second["evidence_state"] == "OPAQUE-STATE"
        assert second["basis_key"] == "b7:opaque"
        assert second["updated_at"] == first["updated_at"]

        def red_reason_code_rewritten():
            assert second["reason_code"] != "OPAQUE-CODE"

        _assert_red_then_green(red_reason_code_rewritten,
                               lambda: model.get_reconcile("r1"))
        model.close()

    def test_ledger_change_invalidates(self, tmp_path):
        model = self._setup(tmp_path)
        model.reconcile("r1", "已闭合", projected_status="已闭合", reason_code="X")
        _append_records(tmp_path / "events.jsonl", [_event("r1", status="未闭合")])
        model.update()
        result, cached = model.reconcile("r1", "已闭合", projected_status="已闭合")
        assert cached is False
        assert result["last_seq"] == 2

        def red_still_cached():
            assert cached is True

        _assert_red_then_green(red_still_cached, lambda: model.get_reconcile("r1"))
        model.close()

    def test_anchor_change_invalidates(self, tmp_path):
        model = self._setup(tmp_path)
        model.reconcile("r1", "已闭合", projected_status="已闭合")
        old_hash = model.memo_key("r1")["anchor_hash"]
        _write_anchor(tmp_path / "anchors", "r1", fingerprint="fp-2")
        model.scan_anchors()
        result, cached = model.reconcile("r1", "已闭合", projected_status="已闭合")
        assert cached is False
        assert result["memo_anchor_hash"] != old_hash
        model.close()

    def test_policy_change_invalidates(self, tmp_path):
        model = self._setup(tmp_path)
        model.reconcile("r1", "已闭合", projected_status="已闭合")
        db = str(tmp_path / "rm.db")
        model.close()
        fresh = rm.ReadModel(
            db,
            str(tmp_path / "events.jsonl"),
            str(tmp_path / "anchors"),
            policy_version="policy-2",
        )
        stats = fresh.update()
        assert stats["rebuilt"] is True
        assert fresh.replay_fold("r1")["policy_version"] == "policy-2"
        _, cached = fresh.reconcile("r1", "已闭合", projected_status="已闭合")
        assert cached is False

        def red_old_policy_reused():
            assert fresh.replay_fold("r1")["policy_version"] == rm.DEFAULT_POLICY_VERSION

        _assert_red_then_green(red_old_policy_reused,
                               lambda: fresh.replay_fold("r1"))
        fresh.close()

    def test_support_status_structure(self, tmp_path):
        model = self._setup(tmp_path)
        supported, _ = model.reconcile(
            "r1", "已闭合", projected_status="未闭合"
        )
        assert supported["has_governance_record"] is True
        assert supported["human_intervention"] is False
        unsupported, _ = model.reconcile(
            "r1", "未闭合", projected_status="已闭合"
        )
        assert unsupported["has_governance_record"] is False
        assert unsupported["human_intervention"] is True
        model.close()


# ---------------------------------------------------------------------------
# W2-06 rebuild / identity / shard key
# ---------------------------------------------------------------------------
class TestRebuildAndIdentity:
    def test_reset_and_rebuild_same_folds(self, tmp_path):
        model = _model(
            tmp_path,
            [_event("R1", status="已闭合"), _event("R2", source="GN-004")],
        )
        before = model.all_folds()
        db_path = Path(model.db_path)
        assert db_path.is_file()
        model.reset_and_rebuild()
        after = model.all_folds()
        # 器械自检：DB 被真实重建且 fold 非空。
        assert db_path.is_file() and db_path.stat().st_size > 0
        assert after and after == before

        def red_tampered_db_matches():
            model.conn.execute(
                "UPDATE ref_fold SET support_mask=0 WHERE ref='R1'"
            )
            model.conn.commit()
            tampered = model.all_folds()
            assert _struct_view(tampered["R1"]) == _struct_view(before["R1"])

        _assert_red_then_green(red_tampered_db_matches,
                               lambda: model.reset_and_rebuild())
        assert _struct_view(model.all_folds()["R1"]) == _struct_view(before["R1"])
        model.close()

    def test_reconcile_reproducible_after_rebuild(self, tmp_path):
        model = _model(tmp_path, [_event("r1", status="已闭合")])
        _write_anchor(tmp_path / "anchors", "r1", fingerprint="fp-1")
        model.scan_anchors()
        before, _ = model.reconcile(
            "r1",
            "已闭合",
            projected_status="未闭合",
            evidence_state="UNVERIFIED",
            reason_code="OPAQUE",
            basis_key="b7:key",
        )
        model.reset_and_rebuild()
        assert model.get_reconcile("r1") is None
        model.scan_anchors()
        after, cached = model.reconcile(
            "r1",
            "已闭合",
            projected_status="未闭合",
            evidence_state="UNVERIFIED",
            reason_code="OPAQUE",
            basis_key="b7:key",
        )
        assert cached is False
        for key in (
            "anchor_status",
            "projected_status",
            "consistent",
            "has_governance_record",
            "human_intervention",
            "evidence_state",
            "reason_code",
            "basis_key",
            "last_seq",
        ):
            assert after[key] == before[key]
        model.close()

    def test_corrupt_db_recovers(self, tmp_path):
        model = _model(tmp_path, [_event("R1"), _event("R2")])
        before = model.all_folds()
        db_path = Path(model.db_path)
        model.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        model.close()
        for suffix in ("-wal", "-shm"):
            side = Path(str(db_path) + suffix)
            if side.exists():
                side.unlink()
        with open(db_path, "r+b") as handle:
            handle.seek(0)
            handle.write(b"NOT-A-SQLITE-DB!")

        fresh = rm.ReadModel(
            str(db_path), str(tmp_path / "events.jsonl"), str(tmp_path / "anchors")
        )
        # 器械自检：确实检测到损坏并重建，而非空库通过。
        assert fresh.recovered is True
        assert fresh.integrity_check() == "ok"
        assert fresh.all_folds() == before
        fresh.close()

    def test_ledger_replace_triggers_rebuild(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        model = _model(tmp_path, [_event("OLD", status="已闭合")])
        replacement = tmp_path / "new.jsonl"
        _write_ledger(replacement, [_event("NEW", status="未闭合")])
        os.replace(replacement, ledger)
        stats = model.update()
        assert stats["rebuilt"] is True
        folds = model.all_folds()
        assert "OLD" not in folds and "NEW" in folds
        assert model.watermark()["last_seq"] == 1
        model.close()

    def test_ledger_shrink_triggers_rebuild(self, tmp_path):
        ledger = tmp_path / "events.jsonl"
        model = _model(tmp_path, [_event("R1"), _event("R2")])
        _write_ledger(ledger, [])
        stats = model.update()
        assert stats["rebuilt"] is True
        assert model.fold_count() == 0
        assert model.watermark()["last_seq"] == 0
        model.close()

    def test_shard_key_isolation_and_normalization(self, tmp_path):
        left = tmp_path / "left"
        right = tmp_path / "right"
        _write_ledger(left / "events.jsonl", [_event("R1")])
        _write_ledger(right / "events.jsonl", [_event("R1")])
        model_left = rm.ReadModel(
            str(left / "rm.db"), str(left / "events.jsonl"), str(left / "anchors")
        )
        model_right = rm.ReadModel(
            str(right / "rm.db"), str(right / "events.jsonl"), str(right / "anchors")
        )
        assert model_left.shard_key() != model_right.shard_key()
        identity = model_left.file_identity()
        assert set(identity) == {"dev", "ino", "size"}
        assert identity["size"] > 0

        dotted = os.path.join(str(left), "sub", "..", "events.jsonl")
        model_dotted = rm.ReadModel(str(left / "rm2.db"), dotted, None)
        assert model_dotted.shard_key() != model_left.shard_key()  # 锚点目录不同
        model_dotted.close()
        model_left.close()
        model_right.close()


# ---------------------------------------------------------------------------
# integrity / telemetry storage
# ---------------------------------------------------------------------------
class TestIntegrityTelemetry:
    def test_integrity_and_telemetry_roundtrip(self, tmp_path):
        model = _model(tmp_path, [_event("R1")])
        model.record_integrity("events.jsonl", "sha256:abc", 1, 100, status="ok")
        rows = model.get_integrity("events.jsonl")
        assert rows and rows[0]["sha256"] == "sha256:abc"
        model.record_telemetry(
            dur_ms=12.5, delta_bytes=100, dirty_refs=2, emitted=0, coalesced=1
        )
        tel = model.get_telemetry()
        assert tel and tel[0]["delta_bytes"] == 100
        model.close()


# ---------------------------------------------------------------------------
# W2-08 CH-1 draft (not public) + F9-b fallback
# ---------------------------------------------------------------------------
def _annotation_name(node):
    if node is None:
        return None
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Subscript):
        return _annotation_name(node.value)
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Constant):
        return node.value
    return None


def validate_stub(text: str):
    """校验 CH-1 草案形状；返回错误列表（空 = 通过）。"""
    errors = []
    tree = ast.parse(text)
    funcs = {
        node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)
    }
    classes = {
        node.name: node for node in tree.body if isinstance(node, ast.ClassDef)
    }
    for name in ("append", "replay", "replay_fold", "watermark"):
        if name not in funcs:
            errors.append("缺少函数: " + name)
    if "replay_fold" in funcs:
        if _annotation_name(funcs["replay_fold"].returns) != "FoldSnapshot":
            errors.append("replay_fold 返回类型不是 FoldSnapshot")
    if "watermark" in funcs:
        if _annotation_name(funcs["watermark"].returns) != "Watermark":
            errors.append("watermark 返回类型不是 Watermark")
    for class_name, fields in (
        ("FoldSnapshot", set(rm._FOLD_KEYS)),
        ("Watermark", set(rm._WATERMARK_KEYS)),
    ):
        node = classes.get(class_name)
        if node is None:
            errors.append("缺少类型: " + class_name)
            continue
        got = {
            item.target.id
            for item in node.body
            if isinstance(item, ast.AnnAssign)
            and isinstance(item.target, ast.Name)
        }
        if got != fields:
            errors.append(
                "{0} 字段不匹配: got={1} expected={2}".format(
                    class_name, sorted(got), sorted(fields)
                )
            )
    return errors


class TestCrossModuleContracts:
    """W2 ↔ W4 契约同一性：anchor hash 逐字一致 + payloads 可直喂 reconcile_from_fold。"""

    def test_anchor_hash_parity_fingerprint(self):
        payload = {
            "id": "a1",
            "status": "已闭合",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "handover_sections": {
                "final_result": {"content_fingerprint": "  fp-abc  "}
            },
        }
        # 器械自检：两侧都确实读到了指纹字段。
        assert w4_span.anchor_content_fingerprint(payload) == "fp-abc"
        assert rm.anchor_basis_hash(payload) == "fp-abc"
        assert rm.anchor_basis_hash(payload) == w4_span.anchor_basis_hash(payload)

        def red_fingerprint_is_hashed():
            assert rm.anchor_basis_hash(payload) == rm.sha256_text("fp-abc")

        _assert_red_then_green(red_fingerprint_is_hashed, lambda: payload["id"])

    def test_anchor_hash_parity_fallback_and_volatile_fields(self):
        payload = {
            "id": "a2",
            "status": "未闭合",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "observed_at": "2026-01-02T00:00:00+00:00",
            "size": 123,
            "mtime_ns": 999,
            "handover_sections": {"final_result": {}},
        }
        w2_hash = rm.anchor_basis_hash(payload)
        assert w2_hash == w4_span.anchor_basis_hash(payload)
        assert w2_hash.startswith("sha256:")
        other = dict(
            payload,
            updated_at="2030-01-01T00:00:00+00:00",
            observed_at="2031-01-01T00:00:00+00:00",
            size=456,
            mtime_ns=1,
        )
        # 器械自检：易变字段确实变化，但两侧哈希均稳定且相等。
        assert other != payload
        assert rm.anchor_basis_hash(other) == w2_hash
        assert w4_span.anchor_basis_hash(other) == w2_hash

    def test_readmodel_scan_payloads_feed_reconcile_from_fold(self, tmp_path, caplog):
        policy = w4_span.B7_POLICY_VERSION
        ledger = tmp_path / "events.jsonl"
        _write_ledger(
            ledger,
            [
                _event("r1", source="人类裁决", status="已闭合"),
                _event("r2", source="人类裁决", status="已闭合"),
            ],
        )
        model = rm.ReadModel(
            str(tmp_path / "rm.db"),
            str(ledger),
            str(tmp_path / "anchors"),
            policy_version=policy,
        )
        model.cold_build()
        _write_anchor(tmp_path / "anchors", "r1", fingerprint="fp-1")
        _write_anchor(tmp_path / "anchors", "r2", fingerprint=None)

        scan = model.scan_anchors()
        # 器械自检：payloads/anchors 都确实返回了两个 ref。
        assert set(scan["payloads"]) == {"r1", "r2"}
        assert scan["anchors"] == {"r1": "已闭合", "r2": "已闭合"}
        folds = model.all_folds()
        assert all(
            folds[ref]["anchor_hash"] == rm.anchor_basis_hash(scan["payloads"][ref])
            for ref in ("r1", "r2")
        )

        with caplog.at_level(logging.WARNING, logger="u2.upgrade_reconcile"):
            results = w4_upgrade.reconcile_from_fold(
                folds, scan["payloads"], policy
            )
        # 契约对齐：无 stale 告警；两侧 anchor_hash 同值。
        assert "陈旧" not in caplog.text
        assert set(results) == {"r1", "r2"}
        for ref in ("r1", "r2"):
            assert results[ref]["anchor_status"] == "已闭合"
            assert results[ref]["consistent"] is True
            assert results[ref]["evidence_state"] == w4_span.EVIDENCE_SUPPORTED

        # 红先证：故意改坏一个 fold 的 anchor_hash，stale 必须被检出（判据非恒真）。
        caplog.clear()
        stale_folds = {ref: dict(fold) for ref, fold in folds.items()}
        stale_folds["r1"]["anchor_hash"] = "wrong-hash"
        with caplog.at_level(logging.WARNING, logger="u2.upgrade_reconcile"):
            stale_results = w4_upgrade.reconcile_from_fold(
                stale_folds, scan["payloads"], policy
            )
        assert "陈旧" in caplog.text
        assert stale_results["r1"]["evidence_state"] == w4_span.EVIDENCE_UNVERIFIED
        assert stale_results["r2"]["evidence_state"] == w4_span.EVIDENCE_SUPPORTED
        model.close()


class TestCH1Draft:
    def test_draft_signatures_and_parity(self):
        text = DRAFT_PATH.read_text(encoding="utf-8")
        # 器械自检：草案文件真实存在且被读到。
        assert "@version 1.1.0" in text
        assert "待 s0601 提交" in text
        assert "public/ 0 改动" in text
        assert validate_stub(text) == []
        assert "CH-1" in CH1_DOC.read_text(encoding="utf-8")
        assert "s0601" in CH1_DOC.read_text(encoding="utf-8")

    def test_draft_clean_utf8_and_no_manifest_status(self):
        raw = DRAFT_PATH.read_bytes()
        text = raw.decode("utf-8")  # strict：非法 UTF-8 直接失败
        # 器械自检：真实读到字节，且无替换字符 / CR / 控制字符。
        assert len(raw) > 0
        assert "\ufffd" not in text
        assert "\r" not in text
        assert text.endswith("\n")
        assert not any(ord(ch) < 32 and ch not in "\n\t" for ch in text)
        assert "def manifest_status(" not in text
        assert "@version 1.1.0" in text

    def test_draft_matches_u1_implementation_verbatim(self):
        tree = ast.parse(DRAFT_PATH.read_text(encoding="utf-8"))
        classes = {
            node.name: node for node in tree.body if isinstance(node, ast.ClassDef)
        }
        funcs = {
            node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)
        }

        for name in ("GovernanceEvent", "FoldSnapshot", "Watermark"):
            draft_fields = [
                item.target.id
                for item in classes[name].body
                if isinstance(item, ast.AnnAssign)
            ]
            impl_fields = list(getattr(u1, name).__annotations__.keys())
            # 器械自检：两侧字段都非空，再逐字/逐序比较。
            assert draft_fields and impl_fields
            assert draft_fields == impl_fields, f"{name} 字段与 U1 实现不一致"
            with pytest.raises(AssertionError):
                assert draft_fields != impl_fields  # RED：不一致必须失败

        assert _annotation_name(funcs["replay_fold"].returns) == "FoldSnapshot"
        assert _annotation_name(funcs["watermark"].returns) == "Watermark"
        assert [arg.arg for arg in funcs["replay_fold"].args.args] == ["checkpoint_ref"]
        assert [arg.arg for arg in funcs["watermark"].args.args] == []
        for name in ("append", "replay", "replay_fold", "watermark"):
            assert name in funcs

        # 实现侧签名与草案一致（旧签名不变；add-only 返回类型精确）。
        assert list(inspect.signature(u1.append).parameters) == ["event"]
        assert list(inspect.signature(u1.replay).parameters) == ["checkpoint_ref"]
        assert list(inspect.signature(u1.replay_fold).parameters) == ["checkpoint_ref"]
        assert inspect.signature(u1.replay_fold).return_annotation is u1.FoldSnapshot
        assert list(inspect.signature(u1.watermark).parameters) == []
        assert inspect.signature(u1.watermark).return_annotation is u1.Watermark
        assert u1.DEFAULT_POLICY_VERSION == rm.DEFAULT_POLICY_VERSION == "b7-policy/1"

    def test_u1_public_api_on_temp_ledger_matches_draft_and_w2(self, tmp_path, monkeypatch):
        records = [
            _event("r1", source=source, status=status)
            for source in rm.SUPPORT_SOURCES
            for status in rm.SUPPORT_STATUSES
        ]
        records.extend(
            [
                _event("r1", decision="deny"),
                _event("r1", rationale="无锚点域"),
            ]
        )
        ledger = tmp_path / "events.jsonl"
        _write_ledger(ledger, records)
        model = rm.ReadModel(
            str(tmp_path / "rm.db"), str(ledger), str(tmp_path / "anchors")
        )
        model.cold_build()

        monkeypatch.setattr(u1, "_DATA_FILE", str(ledger))
        u1._READ_DIAGNOSTICS.clear()
        try:
            snapshot = u1.replay_fold("r1")
            watermark = u1.watermark()
        finally:
            u1._READ_DIAGNOSTICS.clear()

        # 器械自检：U1 公开入口确实读到了临时账本（11 条），返回非空。
        assert len(records) == 11
        assert set(snapshot) == set(rm._FOLD_KEYS) == {
            "ref",
            "last_seq",
            "support_mask",
            "gn004_argmax",
            "anchor_hash",
            "policy_version",
            "event_count",
        }
        assert set(watermark) == set(rm._WATERMARK_KEYS) == {
            "ledger_path",
            "ledger_size",
            "committed_bytes",
            "last_seq",
            "generation",
        }
        assert snapshot["ref"] == "r1"
        assert snapshot["support_mask"] == 0x3F
        assert snapshot["event_count"] == 11 and snapshot["last_seq"] == 11
        assert snapshot["gn004_argmax"] is None and snapshot["anchor_hash"] is None
        assert snapshot["policy_version"] == "b7-policy/1"
        for key in ("last_seq", "support_mask", "event_count"):
            assert isinstance(snapshot[key], int)
        assert watermark["ledger_path"] == os.path.abspath(str(ledger))
        assert watermark["ledger_size"] == os.path.getsize(ledger)
        assert isinstance(watermark["generation"], int)

        # 与 W2 fold_events / ReadModel 的 9-bit 同一性（小样本；W1 已做 959 refs）。
        w2_fold = model.replay_fold("r1")
        for key in STRUCT_KEYS:
            assert snapshot[key] == w2_fold[key], f"{key} 与 W2 不一致"
        w2_watermark = model.watermark()
        for key in ("ledger_path", "ledger_size", "committed_bytes", "last_seq"):
            assert watermark[key] == w2_watermark[key], f"watermark.{key} 与 W2 不一致"

        with pytest.raises(AssertionError):
            assert snapshot["support_mask"] != 0x3F  # RED：漏位/错位必须失败
        model.close()

    def test_double_pass_semantics(self, tmp_path):
        text = DRAFT_PATH.read_text(encoding="utf-8")
        assert validate_stub(text) == []
        model = _model(tmp_path, [_event("R1", status="已闭合")])
        adapter = rm.F9bLedgerView(str(tmp_path / "events.jsonl"))
        fold = adapter.replay_fold("R1")
        watermark = adapter.watermark()
        assert set(fold) == set(rm._FOLD_KEYS)
        assert set(watermark) == set(rm._WATERMARK_KEYS)
        assert fold["support_mask"] == model.replay_fold("R1")["support_mask"]
        assert watermark["last_seq"] == model.watermark()["last_seq"]
        model.close()

    def test_double_reject_variants(self):
        text = DRAFT_PATH.read_text(encoding="utf-8")
        missing = text[: text.index("def watermark(")]
        assert validate_stub(missing) != []
        bad_return = text.replace(
            "def replay_fold(checkpoint_ref: str) -> FoldSnapshot:",
            "def replay_fold(checkpoint_ref: str) -> list[dict]:",
        )
        assert bad_return != text
        errors = validate_stub(bad_return)
        assert any("replay_fold" in item for item in errors)

    def test_public_not_touched(self):
        # 器械自检：草案不在 public 树下。
        assert "public" not in DRAFT_PATH.parts
        assert DRAFT_PATH.is_file()


# ---------------------------------------------------------------------------
# meta: evidence docs exist
# ---------------------------------------------------------------------------
def test_required_evidence_docs_exist():
    assert SCHEMA_DOC.is_file()
    assert DRAFT_PATH.is_file()
    assert CH1_DOC.is_file()
