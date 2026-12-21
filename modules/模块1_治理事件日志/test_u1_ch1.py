"""U1 CH-1（add-only `replay_fold` / `watermark`）——契约与语义测试。

覆盖（C-f37-10 / tasks W2-08 / CONTRACT §2）：
    - add-only 签名与字段：与 CH-1 草案 AST 逐字段一致；`append`/`replay` 签名不变
    - 9-bit support_mask：与 W2 `b7_readmodel.fold_events` **同序同位**（合成全组合 + 多 ref）
    - `gn004_argmax` / `anchor_hash` 恒 None；`policy_version = "b7-policy/1"`
    - watermark：offse/seq 口径（时间戳不参与）、尾半行不推进、manifest 缺失/损坏不报错
    - 空白 / 缺失账本
    - 读侧降级策略沿用（坏行跳过登记 / strict 抛错）
    - 红先证：漏位、时间戳当水位、generation 不同步均必红
"""

import ast
import importlib.util
import inspect
import json
import os
import sys
import uuid

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import u1_governance_ledger as u1  # noqa: E402
import u1_ledger_manifest as lm  # noqa: E402

_PROJECT_ROOT = os.path.dirname(os.path.dirname(_HERE))
_DRAFT_PATH = os.path.join(
    _PROJECT_ROOT,
    "tests",
    "fixtures",
    "f37",
    "w2",
    "contract",
    "U1_governance_ledger.pyi.draft",
)
_W2_PATH = os.path.join(_PROJECT_ROOT, "modules", "模块0_核适配层", "b7_readmodel.py")

EVIDENCE_DIR = os.environ.get("W1_EVIDENCE_DIR")


def _record(name, red, green, self_checks):
    if not EVIDENCE_DIR:
        return
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    payload = {"case": name, "red_first": red, "green": green, "self_checks": self_checks}
    target = os.path.join(EVIDENCE_DIR, f"{name}.json")
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, target)


def _load_w2():
    spec = importlib.util.spec_from_file_location("b7_readmodel_ch1_parity", _W2_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _event(**overrides):
    event = {
        "event_type": "permission_裁决",
        "checkpoint_ref": "CH1",
        "decision": "allow",
        "rationale": "【锚点域】测试事件",
        "source": "人类裁决",
        "closure_status": "已闭合",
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


def _w2_fold(records, workdir):
    """用 W2 的独立实现算 fold（差分 oracle；测试用临时目录，不写 W2 目录）。"""
    w2 = _load_w2()
    ledger = os.path.join(str(workdir), "_w2_parity_tmp.jsonl")
    with open(ledger, "w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    events = list(w2.iter_ledger_records(ledger))
    return w2.fold_events(events, w2.DEFAULT_POLICY_VERSION)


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
# 1. add-only 签名 / 字段（与草案 AST 对齐）
# ---------------------------------------------------------------------------
def _draft_ast():
    with open(_DRAFT_PATH, "r", encoding="utf-8") as f:
        return ast.parse(f.read())


def test_add_only_signatures_and_fields():
    tree = _draft_ast()
    classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

    # RED：断言草案缺少 watermark → 必失败
    with pytest.raises(AssertionError):
        assert "watermark" not in funcs, "counterfactual: 草案必须包含 watermark"

    for name in ("FoldSnapshot", "Watermark"):
        draft_fields = [
            n.target.id for n in classes[name].body if isinstance(n, ast.AnnAssign)
        ]
        impl_fields = list(getattr(u1, name).__annotations__.keys())
        assert draft_fields == impl_fields, f"{name} 字段与草案不一致"
        assert set(getattr(u1, name).__required_keys__) == set(impl_fields)
        assert not getattr(u1, name).__optional_keys__

    assert list(inspect.signature(u1.replay_fold).parameters) == ["checkpoint_ref"]
    assert inspect.signature(u1.replay_fold).return_annotation is u1.FoldSnapshot
    assert list(inspect.signature(u1.watermark).parameters) == []
    assert inspect.signature(u1.watermark).return_annotation is u1.Watermark

    # 旧签名不变（add-only）
    assert list(inspect.signature(u1.append).parameters) == ["event"]
    assert list(inspect.signature(u1.replay).parameters) == ["checkpoint_ref"]

    ann = u1.FoldSnapshot.__annotations__
    assert ann["ref"] is str and ann["last_seq"] is int and ann["support_mask"] is int
    assert ann["gn004_argmax"] == (str | None)
    assert ann["anchor_hash"] == (str | None)
    assert ann["policy_version"] is str and ann["event_count"] is int
    assert u1.DEFAULT_POLICY_VERSION == "b7-policy/1"

    _record(
        "ch1_add_only_signatures_and_fields",
        red={"assertion": "assert 'watermark' not in funcs", "expected": "AssertionError", "raised": True},
        green={"assertion": "draft fields == impl; old signatures unchanged", "passed": True},
        self_checks={
            "draft_path": _DRAFT_PATH,
            "fold_fields": list(u1.FoldSnapshot.__annotations__),
            "watermark_fields": list(u1.Watermark.__annotations__),
        },
    )


# ---------------------------------------------------------------------------
# 2. 9-bit mask 语义 + 与 W2 同一性
# ---------------------------------------------------------------------------
def test_support_mask_9bit_semantics_and_w2_parity(tmp_path):
    records = [
        _event(source="人类裁决", closure_status="已闭合"),  # bit0 置位
        _event(event_type="审查_结论", decision="通过", source="人类裁决", closure_status="未闭合"),  # 审查_结论 已删 → 不置位
        _event(source="人类裁决", closure_status="当前不可判定"),  # bit2 置位
        _event(source="规则引擎", closure_status="已闭合"),  # bit3 置位
        _event(event_type="审查_结论", decision="警示放行", source="规则引擎", closure_status="未闭合"),  # 审查_结论 已删 → 不置位
        _event(source="规则引擎", closure_status="当前不可判定"),  # bit5 置位
        _event(source="GN-004", closure_status="已闭合"),  # GN-004 语义切薄 → 不置位（历史位6）
        _event(source="GN-004", closure_status="未闭合"),  # 不置位（历史位7）
        _event(source="GN-004", closure_status="当前不可判定"),  # 不置位（历史位8）
        # 非证据事件（不得置位，但计入 event_count）
        _event(decision="deny"),
        _event(rationale="无锚点域标记"),
        _event(source="系统自动", closure_status="已闭合"),
        _event(event_type="状态_标注", rationale="【锚点域】非肯定裁决"),
    ]
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(ledger, records)

    snap = u1._replay_fold("CH1", ledger)
    # 2026-11-16 人类授权契约 MAJOR 语义切薄（governance_event_log 2.0.0）：GN-004 与
    # 已删除的 `审查_结论` 不再参与 support 求值。9-bit 位布局保留（bit = source_index*3
    # + status_index），GN-004 位 6..8 仅作历史位宽兼容、恒不置位。因此上述合成记录中
    # 可置位的仅 bit0 / bit2 / bit3 / bit5（均为 人类裁决/规则引擎 + permission_裁决 +
    # allow + 【锚点域】）。
    expected = (1 << 0) | (1 << 2) | (1 << 3) | (1 << 5)

    # 旧 source 名读时归一（`gn004` -> `GN-004`）；归一后仍按切薄谓词**排除**（不置位），
    # 与 W2 `LEGACY_SOURCE_ALIASES` 同义。此处同时钉归一表与编码层排除。
    assert u1._LEGACY_SOURCE_ALIASES["gn004"] == "GN-004"
    assert u1._support_bit_index(_event(source="gn004")) is None
    assert u1._support_bit_index(_event(source="gn004")) == u1._support_bit_index(
        _event(source="GN-004")
    )

    # 9-bit 位布局（结构）仍保留：3 source × 3 status，GN-004 历史位索引 = 2*3+0 = 6。
    assert len(u1._SUPPORT_SOURCES) == 3 and len(u1._SUPPORT_STATUSES) == 3
    assert (
        u1._SUPPORT_SOURCES.index("GN-004") * 3 + u1._SUPPORT_STATUSES.index("已闭合")
        == 2 * 3 + 0
    )

    # 正向位：合法来源（人类裁决 + 已闭合）仍置 bit0，切薄未伤及合法来源。
    assert u1._support_bit_index(_event(source="人类裁决")) == 0
    # `审查_结论` 已从契约删除，不再是肯定裁决 → 不置位。
    assert u1._support_bit_index(_event(event_type="审查_结论", decision="通过")) is None

    # RED（反事实 1）：断言 mask 漏掉 bit0 → 必失败
    with pytest.raises(AssertionError):
        assert snap["support_mask"] & (1 << 0) == 0, "counterfactual: bit0 必须置位"
    # RED（反事实 2）：若 GN-004 仍置位 bit6（切薄前旧语义）→ 预期 None 必失败
    with pytest.raises(AssertionError):
        assert u1._support_bit_index(_event(source="GN-004")) == 2 * 3 + 0, (
            "counterfactual: GN-004 语义切薄后不得再置 support 位"
        )

    assert snap["support_mask"] == expected, f"mask={snap['support_mask']:#b}"
    assert snap["event_count"] == len(records)
    assert snap["last_seq"] == len(records)
    assert snap["ref"] == "CH1"
    assert snap["gn004_argmax"] is None and snap["anchor_hash"] is None
    assert snap["policy_version"] == "b7-policy/1"

    w2_folds = _w2_fold(records, tmp_path)
    w2_snap = w2_folds["CH1"]
    assert snap["support_mask"] == w2_snap["support_mask"]
    assert snap["last_seq"] == w2_snap["last_seq"]
    assert snap["event_count"] == w2_snap["event_count"]
    assert snap["gn004_argmax"] == w2_snap["gn004_argmax"]
    assert snap["anchor_hash"] == w2_snap["anchor_hash"]
    assert snap["policy_version"] == w2_snap["policy_version"]

    _record(
        "ch1_support_mask_9bit_semantics_and_w2_parity",
        red={"assertion": "assert mask & 1 == 0 / GN-004 == bit6", "expected": "AssertionError", "raised": True},
        green={"assertion": "mask == 0x2D and equals W2 fold (GN-004/审查_结论 切薄)", "passed": True},
        self_checks={
            "mask": snap["support_mask"],
            "event_count": snap["event_count"],
            "w2_mask": int(w2_snap["support_mask"]),
            "ledger_rows": len(records),
        },
    )


def test_mask_parity_multi_ref_and_interleaved(tmp_path):
    records = [
        _event(checkpoint_ref="A", source="人类裁决", closure_status="已闭合"),
        _event(checkpoint_ref="B", source="规则引擎", closure_status="未闭合"),
        _event(checkpoint_ref="A", rationale="无锚点域"),  # A 计数不置位
        _event(checkpoint_ref="C", event_type="审查_结论", decision="警示放行", source="GN-004"),
        _event(checkpoint_ref="B", source="GN-004", closure_status="当前不可判定"),
        _event(checkpoint_ref="", source="人类裁决"),  # 空 ref 不 fold
        _event(checkpoint_ref="A", source="规则引擎", closure_status="已闭合"),
    ]
    ledger = str(tmp_path / "events.jsonl")
    _write_jsonl(ledger, records)

    w2_folds = _w2_fold(records, tmp_path)
    got = {ref: u1._replay_fold(ref, ledger) for ref in ("A", "B", "C")}

    # RED：断言 A 的 mask 与 W2 不等 → 必失败
    with pytest.raises(AssertionError):
        assert got["A"]["support_mask"] != w2_folds["A"]["support_mask"], (
            "counterfactual: 与 W2 同位编码必须相等"
        )

    for ref, snap in got.items():
        for field in (
            "ref",
            "last_seq",
            "support_mask",
            "gn004_argmax",
            "anchor_hash",
            "policy_version",
            "event_count",
        ):
            assert snap[field] == w2_folds[ref][field], f"{ref}.{field} 与 W2 不一致"

    assert got["A"]["event_count"] == 3 and got["A"]["support_mask"] == (1 << 0) | (1 << 3)
    with pytest.raises(u1.CheckpointNotFoundError):
        u1._replay_fold("", ledger)

    _record(
        "ch1_mask_parity_multi_ref_and_interleaved",
        red={"assertion": "assert A.mask != W2.mask", "expected": "AssertionError", "raised": True},
        green={"assertion": "A/B/C 七字段与 W2 逐字一致；空 ref 抛错", "passed": True},
        self_checks={"refs": sorted(got), "a_mask": got["A"]["support_mask"]},
    )


# ---------------------------------------------------------------------------
# 3. watermark：offset/seq、尾半行、时间戳不参与
# ---------------------------------------------------------------------------
def test_watermark_complete_lines_torn_tail_and_timestamp_ignored(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    # 时间戳乱序：水位必须按 seq/offset，不按时间戳
    _write_jsonl(
        ledger,
        [
            _event(timestamp="2026-10-28T20:00:00+00:00"),
            _event(timestamp="2026-10-28T10:00:00+00:00"),
            _event(timestamp="2026-10-28T15:00:00+00:00"),
        ],
    )
    size = os.path.getsize(ledger)
    wm = u1._watermark(ledger)

    # RED：断言「最小时间戳即水位」→ 必失败
    with pytest.raises(AssertionError):
        assert wm["last_seq"] == 1, "counterfactual: 水位按 seq 不是时间戳"

    assert wm["last_seq"] == 3
    assert wm["committed_bytes"] == size
    assert wm["ledger_size"] == size
    assert wm["ledger_path"] == os.path.abspath(ledger)

    with open(ledger, "ab") as f:
        f.write(b'{"partial":')
    torn = u1._watermark(ledger)

    # RED：断言「尾半行也推进水位」→ 必失败
    with pytest.raises(AssertionError):
        assert torn["committed_bytes"] == torn["ledger_size"], (
            "counterfactual: 尾半行不得计入 committed_bytes"
        )

    assert torn["committed_bytes"] == size
    assert torn["ledger_size"] == size + len(b'{"partial":')
    assert torn["last_seq"] == 3

    _record(
        "ch1_watermark_complete_lines_torn_tail_and_timestamp_ignored",
        red={"assertion": "assert wm['last_seq'] == 1 / committed == size(torn)", "expected": "AssertionError", "raised": True},
        green={"assertion": "seq/offset watermark; torn tail excluded", "passed": True},
        self_checks={"committed": torn["committed_bytes"], "ledger_size": torn["ledger_size"], "last_seq": torn["last_seq"]},
    )


def test_watermark_blank_and_missing_ledger(tmp_path):
    empty = str(tmp_path / "empty.jsonl")
    open(empty, "wb").close()
    wm_empty = u1._watermark(empty)
    assert wm_empty["ledger_size"] == 0 and wm_empty["committed_bytes"] == 0
    assert wm_empty["last_seq"] == 0 and wm_empty["generation"] == 0

    blank = str(tmp_path / "blank.jsonl")
    with open(blank, "wb") as f:
        f.write(b"\n\n")
    wm_blank = u1._watermark(blank)
    # RED：断言「空行占 seq」→ 必失败
    with pytest.raises(AssertionError):
        assert wm_blank["last_seq"] == 2, "counterfactual: 空行不占 seq"

    assert wm_blank["last_seq"] == 0 and wm_blank["committed_bytes"] == 0
    assert wm_blank["ledger_size"] == 2

    missing = str(tmp_path / "not_here.jsonl")
    wm_missing = u1._watermark(missing)
    assert wm_missing["ledger_size"] == 0 and wm_missing["last_seq"] == 0
    assert wm_missing["generation"] == 0

    with pytest.raises(u1.CheckpointNotFoundError):
        u1._replay_fold("CH1", empty)

    _record(
        "ch1_watermark_blank_and_missing_ledger",
        red={"assertion": "assert blank.last_seq == 2", "expected": "AssertionError", "raised": True},
        green={"assertion": "blank/missing => zeros; fold missing => CheckpointNotFound", "passed": True},
        self_checks={"blank_size": wm_blank["ledger_size"], "missing_seq": wm_missing["last_seq"]},
    )


def test_watermark_generation_from_manifest(tmp_path):
    ledger = str(tmp_path / "events.jsonl")
    u1._append(_event(decision="第一条"), ledger)  # 首建 manifest generation=0
    manifest_path = lm.manifest_path_for(ledger)
    first = u1._watermark(ledger)
    u1._append(_event(decision="第二条"), ledger)  # generation += 1
    second = u1._watermark(ledger)
    manifest = lm.load_manifest(manifest_path)

    # RED：断言「watermark generation 停滞在 0」→ 必失败
    with pytest.raises(AssertionError):
        assert second["generation"] == 0, "counterfactual: generation 必须来自 manifest"

    assert first["generation"] == 0
    assert second["generation"] == manifest["generation"] >= 1
    assert second["last_seq"] == 2

    # manifest 损坏 → generation=0，不报错
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write("{ broken")
    corrupt = u1._watermark(ledger)
    assert corrupt["generation"] == 0 and corrupt["last_seq"] == 2

    _record(
        "ch1_watermark_generation_from_manifest",
        red={"assertion": "assert second['generation'] == 0", "expected": "AssertionError", "raised": True},
        green={"assertion": "watermark.generation == manifest.generation; corrupt => 0", "passed": True},
        self_checks={"first_gen": first["generation"], "second_gen": second["generation"], "manifest_gen": manifest["generation"]},
    )


# ---------------------------------------------------------------------------
# 4. 读侧降级沿用（fold 亦不静默接受坏行）
# ---------------------------------------------------------------------------
def test_replay_fold_respects_read_side_policy(tmp_path, monkeypatch):
    ledger = str(tmp_path / "events.jsonl")
    bad = _event(decision="坏行", source="未知来源")
    good = _event(source="人类裁决", closure_status="已闭合")
    _write_jsonl(ledger, [bad, good])

    snap = u1._replay_fold("CH1", ledger)
    diag = u1.read_diagnostics()

    # RED：断言「坏行被静默当合法」→ 必失败
    with pytest.raises(AssertionError):
        assert diag["bad_lines"] == [], "counterfactual: 坏行必须登记"

    assert snap["event_count"] == 1 and snap["support_mask"] == 1
    assert len(diag["bad_lines"]) == 1 and u1.read_integrity_ok() is False

    monkeypatch.setenv("EUREKA_LEDGER_STRICT", "1")
    raised = False
    try:
        u1._replay_fold("CH1", ledger)
    except u1.ReplayError:
        raised = True
    with pytest.raises(AssertionError):
        assert raised is False, "counterfactual: strict 下坏行必须抛错"
    assert raised

    _record(
        "ch1_replay_fold_respects_read_side_policy",
        red={"assertion": "assert bad_lines == [] / strict not raising", "expected": "AssertionError", "raised": True},
        green={"assertion": "bad line skipped+registered; strict raises", "passed": True},
        self_checks={"mask": snap["support_mask"], "bad_lines": len(diag["bad_lines"])},
    )
