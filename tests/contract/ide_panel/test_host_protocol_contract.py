# -*- coding: utf-8 -*-
"""
host_protocol.schema.json 契约测试套件（F7 支线 G-0 Task 0.1，rules-3 §五 三层覆盖）

Rubric 通过判据清单（全部通过方视为契约自检有效——冻结仍需 GN-004 审查 + 人类批准）：
  [R1] 合法消息样本逐类型校验通过：16 个消息类型（主→子 8 + 子→主 8）每型至少 1 条正例，全过。
  [R2] 非法载荷拒绝：缺必填 / 类型错 / 越界值 / 未知消息类型 / 未知字段 / 条件必填违例
       （crash-signature 缺 exitCode、protocol-error 缺 error、ack(ok=false) 缺 error）全部拒绝。
  [R3] FsEventFrame 投影一致性：frame-batch 内帧经 frames.schema.json FsEventFrame 真校验
       （unlink 带 content 拒绝、content 无 hash 拒绝）——证明 $ref 投影真实生效而非复制改形。
  [R4] 默认值填充：config 空载荷按契约 default 补齐 7 字段；shutdown 空载荷补 graceMs=2000；
       填充后实例回校验通过。
  [R5] 信封签名匹配：schema oneOf 恰好覆盖 16 个 type const（签名清单钉死，新增/改名即红）。
  [R6] 崩溃签名字段存在性：fault-report.exitCode 字段在契约中存在且 crash-signature 条件必填
       （3221226505 = #250 签名面，GN-004 重点审查项之一的机械承载）。

执行：python -m pytest tests/contract/ide_panel/test_host_protocol_contract.py -v
"""
import copy
import json
import os
from pathlib import Path
from urllib.parse import urljoin

import pytest
from jsonschema import Draft7Validator, RefResolver

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCHEMA_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "..", "public", "schema", "ide_panel"))
_BASE_URI = Path(_SCHEMA_DIR).as_uri() + "/"


def _load(name):
    with open(os.path.join(_SCHEMA_DIR, name), "r", encoding="utf-8") as f:
        return json.load(f)


_SCHEMA_FILES = ["host_protocol.schema.json", "frames.schema.json", "types.schema.json", "ipc.schema.json"]
_DOCS = {name: _load(name) for name in _SCHEMA_FILES}
_STORE = {urljoin(_BASE_URI, name): doc for name, doc in _DOCS.items()}
_RESOLVER = RefResolver(base_uri=_BASE_URI, referrer=_DOCS["host_protocol.schema.json"], store=_STORE)
_SCHEMA = _DOCS["host_protocol.schema.json"]


def _validate(msg):
    Draft7Validator(_SCHEMA, resolver=_RESOLVER).validate(msg)


def _is_valid(msg):
    return Draft7Validator(_SCHEMA, resolver=_RESOLVER).is_valid(msg)


def _env(type_, payload, version="1.1.0", id_="m-1"):
    return {"version": version, "type": type_, "id": id_, "payload": payload}


# ---------------------------------------------------------------- R1 正例
VALID_SAMPLES = [
    ("watch-roots", _env("watch-roots", {"roots": ["d:/eureka_agent"]})),
    ("unwatch-roots", _env("unwatch-roots", {"roots": ["d:/eureka_agent"]})),
    ("config-full", _env("config", {
        "backend": "parcel-windows", "ignoreMode": "cpp-glob",
        "ignoreGlobs": ["**/node_modules/**", "**/*.asar"],
        "debounceMs": 100, "revalidateIntervalMs": 5000,
        "revalidateMaxPaths": 100, "heartbeatIntervalMs": 2000,
    })),
    ("config-empty", _env("config", {})),
    ("config-degraded", _env("config", {"backend": "fs-watch-recursive", "ignoreMode": "js-early-exit"})),
    ("heartbeat-ack", _env("heartbeat-ack", {"seq": 7})),
    ("recover-request-with-mirror", _env("recover-request", {
        "sinceSeq": 41,
        "mirror": [{"path": "d:/eureka_agent/a.ts", "mtimeMs": 1726000000000, "size": 128, "hash": "d41d8cd98f00b204e9800998ecf8427e"}],
    })),
    ("recover-request-empty-mirror", _env("recover-request", {"sinceSeq": 0, "mirror": []})),
    ("shutdown-full", _env("shutdown", {"graceMs": 2000})),
    ("shutdown-empty", _env("shutdown", {})),
    ("seed-fingerprint", _env("seed-fingerprint", {"path": "d:/eureka_agent/a.ts"})),
    ("expect-write", _env("expect-write", {"path": "d:/eureka_agent/a.ts"})),
    ("frame-batch-add", _env("frame-batch", {
        "seq": 0, "emittedAtMs": 1726000000123,
        "frames": [{"root": "d:/eureka_agent", "path": "d:/eureka_agent/a.ts", "kind": "add",
                    "content": "hello", "hash": "5d41402abc4b2a76b9719d911017c592"}],
    })),
    ("frame-batch-change", _env("frame-batch", {
        "seq": 1,
        "frames": [{"root": "d:/eureka_agent", "path": "d:/eureka_agent/a.ts", "kind": "change",
                    "content": "hello2", "hash": "7d793037a0760186574b0282f2f435e7"}],
    })),
    ("frame-batch-unlink", _env("frame-batch", {
        "seq": 2,
        "frames": [{"root": "d:/eureka_agent", "path": "d:/eureka_agent/a.ts", "kind": "unlink"}],
    })),
    ("heartbeat", _env("heartbeat", {"seq": 3, "rssBytes": 134217728,
                                     "watchedRoots": ["d:/eureka_agent"], "lastFrameSeq": 2})),
    ("seq-gap", _env("seq-gap", {"expectedSeq": 10, "actualSeq": 13, "cause": "buffer-overflow"})),
    ("fingerprint-mirror", _env("fingerprint-mirror", {
        "seq": 2, "roots": ["d:/eureka_agent"],
        "entries": [{"path": "d:/eureka_agent/a.ts", "mtimeMs": 1726000000000, "size": 128}],
    })),
    ("fault-report-overflow", _env("fault-report", {
        "kind": "engine-overflow", "atMs": 1726000001000,
        "detail": "Buffer overflow. Some events may have been lost.",
    })),
    ("fault-report-crash-signature", _env("fault-report", {
        "kind": "crash-signature", "atMs": 1726000002000, "exitCode": 3221226505,
        "detail": "#250 std::regex_match stack overflow signature",
    })),
    ("fault-report-protocol-error", _env("fault-report", {
        "kind": "protocol-error", "atMs": 1726000003000,
        "error": {"code": "IDE_PANEL_HOST_UNKNOWN_TYPE", "message": "[IDE_PANEL_HOST_UNKNOWN_TYPE] type=foo"},
    })),
    ("engine-self-check", _env("engine-self-check", {
        "backend": "parcel-windows", "ok": True, "scanMs": 320, "detail": "probe event arrived",
    })),
    ("recover-report", _env("recover-report", {"fromSeq": 42, "toSeq": 45, "replayedFrames": 4, "scanMs": 880})),
    ("recover-report-zero", _env("recover-report", {"fromSeq": 42, "toSeq": 42, "replayedFrames": 0, "scanMs": 300})),
    ("ack-ok", _env("ack", {"ackTo": "m-1", "ok": True})),
    ("ack-error", _env("ack", {"ackTo": "m-1", "ok": False,
                               "error": {"code": "IDE_PANEL_HOST_INVALID_PAYLOAD",
                                         "message": "[IDE_PANEL_HOST_INVALID_PAYLOAD] roots empty"}})),
]


@pytest.mark.parametrize("name,msg", VALID_SAMPLES, ids=[n for n, _ in VALID_SAMPLES])
def test_valid_message_passes(name, msg):
    """[R1] 合法消息样本逐类型校验通过。"""
    _validate(msg)


# ---------------------------------------------------------------- R2/R3 负例
INVALID_SAMPLES = [
    # 缺必填
    ("watch-roots-missing-roots", _env("watch-roots", {})),
    ("heartbeat-missing-seq", _env("heartbeat", {"rssBytes": 1, "watchedRoots": [], "lastFrameSeq": 0})),
    ("frame-batch-missing-frames", _env("frame-batch", {"seq": 0})),
    ("envelope-missing-type", {"version": "1.0.0", "id": "m-1", "payload": {"seq": 0}}),
    ("envelope-missing-version", {"type": "heartbeat-ack", "id": "m-1", "payload": {"seq": 0}}),
    ("envelope-missing-id", {"version": "1.0.0", "type": "heartbeat-ack", "payload": {"seq": 0}}),
    # 类型错
    ("roots-not-array", _env("watch-roots", {"roots": "d:/eureka_agent"})),
    ("seq-not-integer", _env("heartbeat", {"seq": "3", "rssBytes": 1, "watchedRoots": [], "lastFrameSeq": 0})),
    ("rss-not-integer", _env("heartbeat", {"seq": 3, "rssBytes": 1.5, "watchedRoots": [], "lastFrameSeq": 0})),
    ("debounce-not-integer", _env("config", {"debounceMs": "100"})),
    # 越界值
    ("debounce-below-min", _env("config", {"debounceMs": 5})),
    ("revalidate-max-zero", _env("config", {"revalidateMaxPaths": 0})),
    ("heartbeat-interval-too-small", _env("config", {"heartbeatIntervalMs": 100})),
    ("seq-negative", _env("heartbeat", {"seq": -1, "rssBytes": 1, "watchedRoots": [], "lastFrameSeq": 0})),
    ("version-not-semver", _env("heartbeat-ack", {"seq": 0}, version="1.0")),
    # 未知消息类型
    ("unknown-type", _env("foo-bar", {})),
    # 未知字段（additionalProperties:false）
    ("config-unknown-key", _env("config", {"debounceMs": 100, "unknownKey": 1})),
    ("envelope-unknown-key", dict(_env("heartbeat-ack", {"seq": 0}), extra=1)),
    # 条件必填违例
    ("crash-signature-without-exitcode", _env("fault-report", {"kind": "crash-signature", "atMs": 1})),
    ("protocol-error-without-error", _env("fault-report", {"kind": "protocol-error", "atMs": 1})),
    ("ack-false-without-error", _env("ack", {"ackTo": "m-1", "ok": False})),
    # 1.1.0 新增消息约束（seed-fingerprint / expect-write，载荷最小化 = 仅 path）
    ("seed-fingerprint-missing-path", _env("seed-fingerprint", {})),
    ("seed-fingerprint-empty-path", _env("seed-fingerprint", {"path": ""})),
    ("expect-write-unknown-key", _env("expect-write", {"path": "d:/eureka_agent/a.ts", "ttlMs": 5000})),
    # R3：FsEventFrame 投影约束真实生效
    ("unlink-frame-with-content", _env("frame-batch", {
        "seq": 0, "frames": [{"root": "d:/r", "path": "d:/r/a.ts", "kind": "unlink", "content": "x"}],
    })),
    ("content-frame-without-hash", _env("frame-batch", {
        "seq": 0, "frames": [{"root": "d:/r", "path": "d:/r/a.ts", "kind": "add", "content": "x"}],
    })),
]


@pytest.mark.parametrize("name,msg", INVALID_SAMPLES, ids=[n for n, _ in INVALID_SAMPLES])
def test_invalid_message_rejected(name, msg):
    """[R2/R3] 非法载荷（缺必填/类型错/越界/未知类型/未知字段/条件必填违例/投影帧约束违例）全部拒绝。"""
    assert not _is_valid(msg), f"非法样本 {name} 未被拒绝"


# ---------------------------------------------------------------- R4 默认值填充
def _resolve(node):
    while isinstance(node, dict) and "$ref" in node:
        _, node = _RESOLVER.resolve(node["$ref"])
    return node


def fill_defaults(schema_node, instance):
    """按契约 default 标注递归补齐缺省字段（rules-3 §三 配置契约 auto_fill 口径）。"""
    schema_node = _resolve(schema_node)
    props = schema_node.get("properties", {})
    for key, subschema in props.items():
        resolved = _resolve(subschema)
        if key not in instance:
            if "default" in resolved:
                instance[key] = copy.deepcopy(resolved["default"])
        elif isinstance(instance[key], dict):
            fill_defaults(resolved, instance[key])
    return instance


def _payload_schema(type_const):
    for branch in _SCHEMA["oneOf"]:
        if branch["properties"]["type"].get("const") == type_const:
            return branch["properties"]["payload"]
    raise AssertionError(f"type {type_const} 不在 oneOf 分支中")


def test_config_empty_payload_defaults_filled():
    """[R4] config 空载荷按契约默认值补齐 7 字段，填充后回校验通过。"""
    payload = fill_defaults(_payload_schema("config"), {})
    assert payload == {
        "backend": "parcel-windows",
        "ignoreMode": "cpp-glob",
        "ignoreGlobs": ["**/node_modules/**", "**/.git/**", "**/dist/**", "**/build/**",
                        "**/out/**", "**/coverage/**", "**/.next/**", "**/*.asar"],
        "debounceMs": 100,
        "revalidateIntervalMs": 5000,
        "revalidateMaxPaths": 100,
        "heartbeatIntervalMs": 2000,
    }
    _validate(_env("config", payload))


def test_shutdown_empty_payload_default_grace():
    """[R4] shutdown 空载荷补 graceMs=2000，填充后回校验通过。"""
    payload = fill_defaults(_payload_schema("shutdown"), {})
    assert payload == {"graceMs": 2000}
    _validate(_env("shutdown", payload))


# ---------------------------------------------------------------- R5/R6 签名面
EXPECTED_TYPES = {
    # 主→子（8；seed-fingerprint / expect-write 为 1.1.0 新增）
    "watch-roots", "unwatch-roots", "config", "heartbeat-ack", "recover-request", "shutdown",
    "seed-fingerprint", "expect-write",
    # 子→主（8）
    "frame-batch", "heartbeat", "seq-gap", "fingerprint-mirror",
    "fault-report", "engine-self-check", "recover-report", "ack",
}


def test_envelope_type_signature_pinned():
    """[R5] oneOf 恰好覆盖 16 个 type const——消息面签名钉死，新增/改名本测试即红。"""
    actual = {b["properties"]["type"]["const"] for b in _SCHEMA["oneOf"]}
    assert actual == EXPECTED_TYPES


def test_crash_signature_field_contract():
    """[R6] fault-report 含 exitCode 字段且 crash-signature 条件必填（3221226505 签名面机械承载）。"""
    payload_schema = _resolve(_payload_schema("fault-report"))
    assert "exitCode" in payload_schema["properties"]
    ok = _env("fault-report", {"kind": "crash-signature", "atMs": 1, "exitCode": 3221226505})
    bad = _env("fault-report", {"kind": "crash-signature", "atMs": 1})
    assert _is_valid(ok) and not _is_valid(bad)
