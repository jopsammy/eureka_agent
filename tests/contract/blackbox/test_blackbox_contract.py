# -*- coding: utf-8 -*-
"""
blackbox 四契约测试套件（f9 支线 P0/T1，rules-3 §五 三层覆盖）

Rubric 通过判据清单（全部通过方视为契约自检有效——冻结仍需 GN-004 审查 + 人类 [V] 批准）：
  [R1] probes.schema.json 结构钉死：9 条探针 id 枚举 = N1–N7 + KRL-HEALTH + WCH-HEARTBEAT；
       Probe 必填九字段（id/target/kind/timeoutMs/enabledWhen/phase/chainSegment/verdictRules/cadenceTier）；
       chainSegments 恰 5 段、member 枚举 = APP/KRL/BRG/RND/WCH、probeId 枚举覆盖 5 段位来源；
       三阈值 const = T_min 1200 / T_idle 10000 / T_path_ok 1500 且 calibration 三键齐备（标定依据）；
       verdictRuleSet 冻结六条映射（#5）且映射对由 rules.allOf/contains 机械化钉死（O-3 补强：
       正确六条过、任一条反转即拒、缺一条即拒）；structuralWhitelist 恰三类 + 约束串（#15）；
       presentation.absent 三 const（#4）；multiInstance.definition 一句话（#17）；
       实例层钉死（O2-B，人类裁决 P0 补强）：权威实例 probes.registry.json 过校验、
       9 探针 + 5 链段齐备、链位换位/乱序/端点漂移/超时漂移/链位漂移/缺探针/enabledWhen 漂移全拒。
  [R2] snapshot.schema.json 正/负例：合法快照样本通过；缺 asOfMs / 未知字段 / 五态枚举越界 /
       processBus 非 6 行 / 链线第三态 / 会话态越界 / eventTail 超 2000 行 全部拒绝；
       降级形态（null + reason）通过。
       1.1.0（2026-09-20 MINOR）：schemaVersion const = "1.1.0"；sessionRing 三计数
       （totalCount/activeCount/omittedCount）可选、整数、非负——合法携带通过、负值/非整数拒绝。
        1.2.0（2026-09-21 MINOR）：schemaVersion const = "1.2.0"；activityHistogram 可选节
        （bucketMs≥1000 + buckets≤30 桶 {startMs,total,bySource}）——合法携带/缺失均通过、
        total 负值 / bySource 非整数 / 缺 startMs / 桶宽 <1000ms 全部拒绝。
        1.9.0（2026-10-24 MINOR，add-only）：schemaVersion const = "1.9.0"；
        sessionRing.sessions[].status 枚举新增 "cancelled"（八态）——本快照 fixture 同步 1.9.0。

  [R3] frames.schema.json 三帧型正例通过（snapshot/pulse/chain）；pulse 帧带多余字段拒绝；
       chain 帧节点非 5 个拒绝；SnapshotFrame 对 snapshot.schema.json 的跨文件 $ref 真实解析生效。
  [R4] ipc.schema.json 结构钉死：namespace const "blackbox:"；invokeHandlers ≥2 且 channel 枚举
       = getSnapshot/exportDiagnostics；pushChannels ≥4 含 export-progress（#19）；错误码全集恰 4 条；
       redaction 两字段 const true（#9）。
  [R5] 跨契约一致性：五态词表在 probes/snapshot 两处枚举一致；链线两态在
       probes.presentation.chainLine.states / frames.ChainFrame / snapshot.chainLine 三处枚举一致。

执行：python -m pytest tests/contract/blackbox/test_blackbox_contract.py -v
"""
import json
import os
from pathlib import Path
from urllib.parse import urljoin

import pytest
from jsonschema import Draft7Validator, RefResolver

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCHEMA_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "..", "public", "schema", "blackbox"))
_BASE_URI = Path(_SCHEMA_DIR).as_uri() + "/"


def _load(name):
    with open(os.path.join(_SCHEMA_DIR, name), "r", encoding="utf-8") as f:
        return json.load(f)


_SCHEMA_FILES = ["probes.schema.json", "snapshot.schema.json", "frames.schema.json", "ipc.schema.json"]
_DOCS = {name: _load(name) for name in _SCHEMA_FILES}
_STORE = {urljoin(_BASE_URI, name): doc for name, doc in _DOCS.items()}
# frames.schema.json 内 $ref 以 "snapshot.schema.json" 相对引用 —— 解析基址须覆盖同目录
_STORE[urljoin(_BASE_URI, "snapshot.schema.json")] = _DOCS["snapshot.schema.json"]

_PROBES = _DOCS["probes.schema.json"]
_SNAPSHOT = _DOCS["snapshot.schema.json"]
_FRAMES = _DOCS["frames.schema.json"]
_IPC = _DOCS["ipc.schema.json"]

_FIVE_STATES = ["ACTIVE", "IDLE", "ABSENT", "UNKNOWN", "FAILED"]
_CHAIN_LINE_STATES = ["continuous", "broken"]


def _validator(name):
    return Draft7Validator(_DOCS[name], resolver=RefResolver(base_uri=_BASE_URI, referrer=_DOCS[name], store=_STORE))


# ----------------------------------------------------------------- R1 probes
class TestR1Probes:
    def test_schema_meta(self):
        assert _PROBES["$schema"] == "http://json-schema.org/draft-07/schema#"
        assert _PROBES["properties"]["version"]["const"] == "1.2.0"
        assert "@version 1.2.0" in _PROBES["$comment"]

    def test_probe_id_enum_covers_n1_n7_and_existing(self):
        ids = _PROBES["definitions"]["Probe"]["properties"]["id"]["enum"]
        assert ids == ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "KRL-HEALTH", "WCH-HEARTBEAT", "BRG-HIST-ERRSEM", "BRG-ABORT-ERRSEM"]

    def test_probe_required_nine_fields(self):
        req = _PROBES["definitions"]["Probe"]["required"]
        assert req == ["id", "target", "kind", "timeoutMs", "enabledWhen", "phase", "chainSegment", "verdictRules", "cadenceTier"]

    def test_chain_segments_frozen(self):
        cs = _PROBES["properties"]["chainSegments"]
        assert cs["minItems"] == 5 and cs["maxItems"] == 5
        seg = _PROBES["definitions"]["ChainSegment"]
        assert seg["properties"]["member"]["enum"] == ["APP", "KRL", "BRG", "RND", "WCH"]
        assert seg["properties"]["probeId"]["enum"] == ["N1", "N5", "N6", "KRL-HEALTH", "WCH-HEARTBEAT"]
        assert seg["properties"]["admissionBasis"]["enum"] == ["J1", "J3"]

    def test_thresholds_and_calibration(self):
        th = _PROBES["properties"]["thresholds"]["properties"]
        assert th["T_min_ms"]["const"] == 1200
        assert th["T_idle_ms"]["const"] == 10000
        assert th["T_path_ok_ms"]["const"] == 1500
        cal = th["calibration"]["properties"]
        assert set(cal.keys()) == {"T_min_ms", "T_idle_ms", "T_path_ok_ms"}
        for key in cal:
            assert len(cal[key]["const"]) > 20  # 标定依据非空串

    def test_verdict_rule_set_frozen_six(self):
        obs = _PROBES["properties"]["verdictRuleSet"]["properties"]["rules"]["items"]["properties"]["observation"]["enum"]
        assert obs == ["tcp_refused", "tcp_timeout", "http_5xx", "probe_self_failure", "field_missing", "not_instrumented"]

    def test_whitelist_15(self):
        wl = _PROBES["properties"]["structuralWhitelist"]["properties"]
        assert wl["allowed"]["items"]["enum"] == ["frame", "separator", "coordinate_baseline"]
        assert "不得携带可读真值以外的信息" in wl["constraint"]["const"]

    def test_absent_presentation_4(self):
        ab = _PROBES["properties"]["presentation"]["properties"]["absent"]["properties"]
        assert ab["panelMark"]["const"] == "solid_dot_same_as_active"
        assert ab["panelLabel"]["const"] == "不适用"
        assert ab["enabledWhenSurface"]["const"] == "tooltip_and_export_only"

    def test_multi_instance_17(self):
        d = _PROBES["properties"]["multiInstance"]["properties"]["definition"]["const"]
        assert "主窗口" in d and "最近活跃者" in d


_RULES_SCHEMA = _PROBES["properties"]["verdictRuleSet"]["properties"]["rules"]
_FROZEN_PAIRS = [("tcp_refused", "FAILED"), ("tcp_timeout", "UNKNOWN"), ("http_5xx", "FAILED"),
                 ("probe_self_failure", "UNKNOWN"), ("field_missing", "UNKNOWN"), ("not_instrumented", "UNKNOWN")]


def _rules_instance(pairs):
    return [{"observation": o, "verdict": v} for o, v in pairs]


class TestR1VerdictMappingPinned:
    """O-3 补强：六条映射对由 rules.allOf/contains 机械化钉死，错误映射不可过校验。"""

    def test_frozen_six_mappings_pass(self):
        Draft7Validator(_RULES_SCHEMA).validate(_rules_instance(_FROZEN_PAIRS))

    @pytest.mark.parametrize("idx", range(6), ids=[p[0] for p in _FROZEN_PAIRS])
    def test_wrong_mapping_rejected(self, idx):
        pairs = list(_FROZEN_PAIRS)
        obs, _ = pairs[idx]
        pairs[idx] = (obs, "UNKNOWN" if _FROZEN_PAIRS[idx][1] == "FAILED" else "FAILED")  # 反转映射
        assert not Draft7Validator(_RULES_SCHEMA).is_valid(_rules_instance(pairs))

    def test_missing_rule_rejected(self):
        assert not Draft7Validator(_RULES_SCHEMA).is_valid(_rules_instance(_FROZEN_PAIRS[:5]))


_REGISTRY = _load("probes.registry.json")


class TestR1InstancePinning:
    """O2-B（2026-09-18 人类裁决 P0 补强）：实例层钉死——权威实例 probes.registry.json
    与 schema 一致；逐探针端点/超时/链位绑定与空间序由契约机械化钉死。"""

    def test_registry_validates(self):
        _validator("probes.schema.json").validate(_REGISTRY)

    def test_registry_has_nine_probes_and_five_segments(self):
        assert len(_REGISTRY["probes"]) == 11
        assert [s["member"] for s in _REGISTRY["chainSegments"]] == ["APP", "KRL", "BRG", "RND", "WCH"]

    @pytest.mark.parametrize("mutate", [
        lambda r: r["chainSegments"][0].__setitem__("member", "WCH"),          # 链位 1 换位拒绝
        lambda r: r["chainSegments"].__setitem__(0, r["chainSegments"][1]),    # 乱序拒绝
        lambda r: [p.__setitem__("endpoint", "GET http://127.0.0.1:8770/health") for p in r["probes"] if p["id"] == "N1"],  # N1 端点漂移拒绝
        lambda r: [p.__setitem__("timeoutMs", 999) for p in r["probes"] if p["id"] == "N1"],                              # N1 超时漂移拒绝
        lambda r: [p.__setitem__("chainSegment", 1) for p in r["probes"] if p["id"] == "N1"],                             # N1 链位漂移拒绝
        lambda r: r["probes"].pop(),                                           # 缺一条探针拒绝
        lambda r: [p.__setitem__("enabledWhen", "always") for p in r["probes"] if p["id"] == "N7"],                       # N7 enabledWhen 漂移拒绝
        lambda r: [p.__setitem__("T_idle_ms", 10000) for p in r["probes"] if p["id"] == "N3"],                            # N3 T_idle 漂移拒绝（O3-C 补齐）
        lambda r: [p.__setitem__("enabledWhen", "always") for p in r["probes"] if p["id"] == "N2"],                       # N2 enabledWhen 漂移拒绝（O3-C 补齐）
    ])
    def test_registry_mutation_rejected(self, mutate):
        import copy
        r = copy.deepcopy(_REGISTRY)
        mutate(r)
        assert not _validator("probes.schema.json").is_valid(r)


# ----------------------------------------------------------------- R2 snapshot
def _sample_snapshot():
    return {
        "meta": {"capturedAtMs": 1789712000000, "uptimeMs": 2531000, "schemaVersion": "1.9.0",
                 "distMd5": {"blackbox": "a" * 32, "idePanel": "b" * 32}},
        "processBus": [
            {"member": m, "state": "ACTIVE", "latencyMs": 58, "asOfMs": 1789712000000}
            for m in ["APP", "KRL", "BRG", "RND", "WCH"]
        ] + [{"member": "DEV", "state": "ABSENT", "latencyMs": None, "asOfMs": 1789712000000,
              "enabledWhen": "mode==='dev'"}],
        "chainLine": {"pulseAgeMs": 600, "state": "continuous", "T_path_ok_ms": 1500, "asOfMs": 1789712000000},
        "sessionRing": {"sessions": [
            {"sessionId": "7f3a", "parentSessionId": None, "kind": "main", "status": "running", "asOfMs": 1789712000000},
            {"sessionId": "91c2", "parentSessionId": "7f3a", "kind": "child", "status": "unknown", "asOfMs": 1789712000000},
        ], "totalCount": 176, "activeCount": 1, "omittedCount": 174, "asOfMs": 1789712000000},
        "moduleMatrix": {"cells": [
            {"unitId": "U0", "state": "ACTIVE", "lastActivityAtMs": 1789711999000},
            {"unitId": "U4", "state": "UNKNOWN", "lastActivityAtMs": None, "reason": "probe_unreachable"},
            {"unitId": "U7", "state": "ABSENT", "lastActivityAtMs": None, "enabledWhen": "S5 首次启用"},
        ], "asOfMs": 1789712000000},
        "governance": {"pendingCount": 1, "lockRoot": None,
                       "lastEventSummary": "per_fe0745 deny", "reason": None, "asOfMs": 1789712000000},
        "eventTail": {"events": [
            {"seq": 4822, "atMs": 1789711999000, "source": "U1", "type": "dispatch_started", "summary": "…"}
        ], "seqCursor": 4822, "channelAlive": True, "asOfMs": 1789712000000},
        "selfState": {"blackboxOnline": True},
    }


class TestR2Snapshot:
    def test_valid_sample(self):
        _validator("snapshot.schema.json").validate(_sample_snapshot())

    def test_degraded_null_plus_reason(self):
        s = _sample_snapshot()
        s["governance"]["pendingCount"] = None
        s["governance"]["reason"] = "probe_unreachable"
        s["eventTail"]["channelAlive"] = None
        _validator("snapshot.schema.json").validate(s)

    def test_session_ring_counts_optional_1_1_0(self):
        # 1.1.0：三计数可选（向后兼容 1.0.0 形态）
        s = _sample_snapshot()
        for k in ("totalCount", "activeCount", "omittedCount"):
            s["sessionRing"].pop(k)
        _validator("snapshot.schema.json").validate(s)

    def test_activity_histogram_valid_1_2_0(self):
        # 1.2.0：独立活动直方图（30 桶 × 10s，末桶含快照时刻；分源计数）
        s = _sample_snapshot()
        s["activityHistogram"] = {"bucketMs": 10000, "buckets": [
            {"startMs": 1789712000000 - (30 - i) * 10000,
             "total": 6 if i == 29 else 0,
             "bySource": {"kernel": 4, "watcher": 2} if i == 29 else {}}
            for i in range(30)
        ]}
        _validator("snapshot.schema.json").validate(s)
        # 可选节：缺失合法（旧 1.1.0 帧回落路径）
        s2 = _sample_snapshot()
        assert "activityHistogram" not in s2
        _validator("snapshot.schema.json").validate(s2)

    @pytest.mark.parametrize("mutate_hist", [
        lambda h: h["buckets"].__setitem__(-1, {**h["buckets"][-1], "total": -1}),          # total 负值拒绝
        lambda h: h["buckets"].__setitem__(-1, {**h["buckets"][-1], "bySource": {"kernel": "4"}}),  # 分源非整数拒绝
        lambda h: h["buckets"].__setitem__(-1, {k: v for k, v in h["buckets"][-1].items() if k != "startMs"}),  # 缺 startMs 拒绝
        lambda h: h.__setitem__("bucketMs", 100),                                           # 桶宽 < 1000ms 拒绝
    ])
    def test_activity_histogram_negative_1_2_0(self, mutate_hist):
        s = _sample_snapshot()
        h = {"bucketMs": 10000, "buckets": [{"startMs": 1789711990000, "total": 3, "bySource": {"kernel": 3}}]}
        mutate_hist(h)
        s["activityHistogram"] = h
        assert not _validator("snapshot.schema.json").is_valid(s)

    @pytest.mark.parametrize("mutate", [
        lambda s: s["processBus"][0].pop("asOfMs"),                      # 缺必填 asOfMs
        lambda s: s["meta"].__setitem__("unknownField", 1),              # 未知字段
        lambda s: s["meta"].__setitem__("schemaVersion", "1.1.0"),       # 版本 const 漂移拒绝（1.9.0）
        lambda s: s["processBus"][0].__setitem__("state", "HEALTHY"),    # 五态枚举越界（伪装健康）
        lambda s: s["processBus"].pop(),                                 # processBus 非 6 行
        lambda s: s["chainLine"].__setitem__("state", "flickering"),     # 链线第三态拒绝
        lambda s: s["sessionRing"]["sessions"][0].__setitem__("status", "pending"),  # 会话 7 态越界
        lambda s: s["sessionRing"].__setitem__("omittedCount", -1),      # 计数负值拒绝（1.1.0）
        lambda s: s["sessionRing"].__setitem__("totalCount", "176"),     # 计数非整数拒绝（1.1.0）
        lambda s: s["eventTail"].__setitem__("events", [                 # eventTail 超 2000 行拒绝（有界环形硬要求）
            {"seq": i, "atMs": 1789711999000, "source": "U1", "type": "t", "summary": "…"}
            for i in range(2001)
        ]),
    ])
    def test_negative(self, mutate):
        s = _sample_snapshot()
        mutate(s)
        assert not _validator("snapshot.schema.json").is_valid(s)


# ----------------------------------------------------------------- R3 frames
class TestR3Frames:
    _PULSE = {"kind": "pulse", "seq": 41, "sentAtMs": 1789712000000}

    def test_pulse_valid(self):
        _validator("frames.schema.json").validate(self._PULSE)

    def test_pulse_extra_field_rejected(self):
        assert not _validator("frames.schema.json").is_valid({**self._PULSE, "animation": "breathe"})

    def test_chain_valid(self):
        frame = {"kind": "chain", "sentAtMs": 1789712000000,
                 "nodes": [{"member": m, "state": "IDLE", "warmthUntilMs": None, "asOfMs": 1789712000000}
                           for m in ["APP", "KRL", "BRG", "RND", "WCH"]],
                 "chainLine": {"state": "broken", "pulseAgeMs": 3200}}
        _validator("frames.schema.json").validate(frame)

    def test_chain_wrong_node_count_rejected(self):
        frame = {"kind": "chain", "sentAtMs": 1, "nodes": [], "chainLine": {"state": "continuous", "pulseAgeMs": 0}}
        assert not _validator("frames.schema.json").is_valid(frame)

    def test_snapshot_frame_cross_ref_resolves(self):
        frame = {"kind": "snapshot", "snapshot": _sample_snapshot(), "sentAtMs": 1789712000000}
        _validator("frames.schema.json").validate(frame)
        bad = {"kind": "snapshot", "snapshot": {"meta": {}}, "sentAtMs": 1}
        assert not _validator("frames.schema.json").is_valid(bad)


# ----------------------------------------------------------------- R4 ipc
class TestR4Ipc:
    def test_namespace(self):
        assert _IPC["properties"]["namespace"]["const"] == "blackbox:"

    def test_handlers_and_channels(self):
        ch = _IPC["definitions"]["InvokeHandler"]["properties"]["channel"]["enum"]
        assert ch == ["blackbox:getSnapshot", "blackbox:exportDiagnostics", "blackbox:panelVisibility", "blackbox:renderReport"]
        pc = _IPC["definitions"]["PushChannel"]["properties"]["channel"]["enum"]
        assert pc == ["blackbox:snapshot", "blackbox:pulse", "blackbox:chain", "blackbox:export-progress"]

    def test_error_codes_four(self):
        codes = _IPC["properties"]["errorCodes"]["items"]["enum"]
        assert codes == ["BLACKBOX_INVALID_PAYLOAD", "BLACKBOX_PROBE_UNREACHABLE",
                         "BLACKBOX_EXPORT_FAILED", "BLACKBOX_UNKNOWN_CHANNEL"]

    def test_redaction_consts(self):
        red = _IPC["definitions"]["InvokeHandler"]["properties"]["response"]["properties"]["redaction"]["properties"]
        assert red["pathTailOnly"]["const"] is True
        assert red["promptExcluded"]["const"] is True


# ----------------------------------------------------------------- R5 跨契约一致
class TestR5Consistency:
    def test_five_states_identical(self):
        a = _PROBES["properties"]["verdictRuleSet"]["properties"]["rules"]["items"]["properties"]["verdict"]["enum"]
        b = _SNAPSHOT["definitions"]["ProcessBusRow"]["properties"]["state"]["enum"]
        c = _SNAPSHOT["properties"]["moduleMatrix"]["properties"]["cells"]["items"]["properties"]["state"]["enum"]
        assert a == b == c == _FIVE_STATES

    def test_chain_line_states_identical(self):
        a = _PROBES["properties"]["presentation"]["properties"]["chainLine"]["properties"]["states"]["items"]["enum"]
        b = _FRAMES["definitions"]["ChainFrame"]["properties"]["chainLine"]["properties"]["state"]["enum"]
        c = _SNAPSHOT["properties"]["chainLine"]["properties"]["state"]["enum"]
        assert a == b == c == _CHAIN_LINE_STATES

    def test_four_schemas_loadable(self):
        for name in _SCHEMA_FILES:
            Draft7Validator.check_schema(_DOCS[name])
