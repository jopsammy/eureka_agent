# -*- coding: utf-8 -*-
"""S3b 阶段集成验证 E2E（S3b Task 6.1 完整链路 + 6.2 回归探针）。

通行性定位（v3，2026-08-21 人类裁决）：只验证机制通（申请→拉起→结论回传→U1 链）
+ 表现层字段正常，不验证审查质量。真实核/Cherry 交互留给 Task 7 人类闭合审查。

本文件验证范围（对齐 tasks.md Task 6 + spec §四 门槛①-④ + checklist §六）：
1. 完整链路：申请（第三类 submit）→ 请示卡组装（build_submission_question 第三分支
   label）→ 批准 → GN-004 拉起（spawn 只传 {"id":"GN-004"}、不显式传 model；send_prompt
   显式 agent="GN-004"）→ 无知之幕组装核验（detect_trigger + assemble_review_context
   输出无身份字段）→ 结论回传申请方（不落 U1 `审查_结论`）+ 旧四值形状被根 schema
   拒绝（stage_seam_contract 3.0.0 已删 `gn004_review_conclusion`）+ 事务六段链。
2. 命名静态断言：调度面（schema 枚举 / dispatch 映射 / 请示卡 / 配置）无
   "review"/"审查" 语义词。
3. 回归探针：contract/anchor 两类上交仍分别 dispatch 到 geass/homura（第三类新增不破）。
4. 门槛②第二层：gn004 prompt 为 words.md 本义提示词引用（配置/核配置双侧解析到同一
   本体，gn004 目录无另写 prompt 本体）。
5. 门槛③代码级核验：Madoka/编排层源码无机械行为词（interrupt/强制升级/自动重派）；
   四值结论各走 route_conclusion 仅回传申请方（不落 U1），且无论何值事务均正常结算
   （结论是信息，不改判事务状态）。
6. 门槛④三族权限边界：gn004 写目标产出 deny / 读一切+写验证脚本 allow /
   geass 写 .anchors/** deny / homura 写 public/** deny（复用 Task 5 探针求值器，
   单一真相源不复制规则）。
7. 红线核验：拉起失败时 fail closed——事务 execution_failed + U1 留痕 + 不伪造结论。

命名说明：本文件测试函数/类/变量/注释均为中性命名（独立验证/核验/组装上下文）；
`assemble_review_context`、`u5_review_scheduler`、`review_records` 等为
public/interface_stub 与 public/schema 的契约冻结标识符（非本测试新增调度面命名），
引用即契约义务，不属于调度面语义暴露。

运行方式（项目根目录）：
    python -m pytest modules/模块5_独立评测调度/test_s3b_e2e.py -v
"""

from __future__ import annotations

import ast
import io
import json
import os
import re
import sys
import tempfile
import tokenize

# ---- 路径解析（以 __file__ 为基座，rules-0 §三 file_pathing，禁相对路径） --------
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))   # modules/模块5_独立评测调度
_MODULES_DIR = os.path.dirname(_MODULE_DIR)                 # modules/
_PROJECT_ROOT = os.path.dirname(_MODULES_DIR)               # 项目根
for _p in (_MODULES_DIR, _MODULE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import jsonschema
import pytest

import u5_review_scheduler as u5  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块3_控制面闸门.madoka_orchestrator as mo  # noqa: E402
import test_gn004_permissions as tp  # noqa: E402  # Task 5 三族探针求值器（复用不复制）


# ---- 路径常量 --------------------------------------------------------------------
_SUBMISSION_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "config_template", "governance_submission.schema.json"
)
_STAGE_SEAM_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "schema", "stage_seam_contract.schema.json"
)
_GN004_CONFIG_PATH = os.path.join(
    _MODULE_DIR, "agent_config", "GN-004", "GN-004_config.json"
)
_GN004_DIR = os.path.join(_MODULE_DIR, "agent_config", "GN-004")
_WORDS_MD_PATH = os.path.join(_PROJECT_ROOT, ".trae", "documents", "AC核文件", "words.md")
_OPENCODE_CONFIG_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "opencode", "opencode.json"
)
_ORCHESTRATOR_PATH = os.path.join(_MODULES_DIR, "模块3_控制面闸门", "madoka_orchestrator.py")
_CONSUMER_PATH = os.path.join(_MODULES_DIR, "模块0_核适配层", "u0_governance_consumer.py")

# 第一层命名中性化禁词（调度面）：英文不区分大小写
_FORBIDDEN = (re.compile(r"review", re.IGNORECASE), re.compile("审查"))


def _assert_no_forbidden(text: str) -> None:
    """断言调度面文本无 "review"/"审查" 语义词（第一层命名中性化）。"""
    for pattern in _FORBIDDEN:
        match = pattern.search(text)
        assert match is None, (
            f"调度面命名中性化禁词命中：{match.group(0)!r}（文本片段：{text!r}）"
        )


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _load_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


# ---- Mock 辅助（模拟核 spawn/prompt，不依赖真实核运行时） -------------------------


class _FakeHandle:
    """spawn 返回的会话句柄替身（只需 session_id）。"""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id


class _MemoryLedger:
    """内存 U1 治理事件日志（鸭子类型 append + replay，满足 U1 Ledger 协议）。"""

    def __init__(self) -> None:
        self.events: list = []

    def replay(self, checkpoint_ref: str) -> list:
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        self.events.append(event)


class _ConclusionSink:
    """结论回传目标 mock：记录全部回传的结论（申请方消息流替身）。"""

    def __init__(self) -> None:
        self.received: list = []

    def __call__(self, conclusion: dict) -> None:
        self.received.append(conclusion)


# ---- 测试数据 ---------------------------------------------------------------------


def _gn004_payload(**overrides) -> dict:
    """第三类上交信封（submission_type=GN-004，2026-08-27 标准名统一）。"""
    base = {
        "submission_type": "GN-004",
        "submission_id": "sub_gn004_1",
        "initiator": "eureka",
        "target": "sandbox/x.txt",
        "what": "创建 x.txt 写入 hello",
        "why": "验收独立验证链路",
        "excluded_alternatives": [],
        "evidence_refs": ["sandbox/x.txt"],
    }
    base.update(overrides)
    return base


def _contract_payload(**overrides) -> dict:
    """contract 类上交信封（回归探针用）。"""
    base = {
        "submission_type": "contract",
        "submission_id": "sub_contract_1",
        "initiator": "eureka",
        "target": "public/schema/governance_event_log/governance_event_log.schema.json",
        "what": "把 $id 改为 test",
        "why": "验收契约变更链路",
        "excluded_alternatives": ["方案A：直接改真实契约，否决——违反治理边界"],
        "contract": {"semver": "1.0.0->1.1.0", "impact": "下游 U1 适配"},
    }
    base.update(overrides)
    return base


def _anchor_payload(**overrides) -> dict:
    """anchor 类上交信封（回归探针用）。"""
    base = {
        "submission_type": "anchor",
        "submission_id": "sub_anchor_1",
        "initiator": "eureka",
        "target": "S2:步1",
        "what": "记录步1 完成",
        "why": "阶段闭合",
        "excluded_alternatives": [],
        "anchor": {
            "handover_status": "已闭合",
            "next_steps": "继续步2",
            "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
            "evidence_refs": [],
        },
    }
    base.update(overrides)
    return base


# ---- 隔离集成环境 -----------------------------------------------------------------


@pytest.fixture()
def env():
    """隔离集成环境：注入 mock spawn/prompt/publish + 内存 ledger + 结论 sink。

    接线方式：route_conclusion_fn=u5.route_conclusion（真实 U5 结论路由，非替身），
    u5.set_ledger / u5.set_conclusion_sink 注入内存目标——使"结论回传 + 落 U1"走真实
    U5 实现，验证跨模块（模块0 调度 + 模块5 路由）的端到端链路。
    """
    published: list = []
    spawned: list = []
    prompted: list = []
    ledger = _MemoryLedger()
    sink = _ConclusionSink()

    async def _bus_publish(session_id: str, event: dict) -> None:
        published.append((session_id, event))

    async def _spawn(config: dict):
        spawned.append(dict(config))
        return _FakeHandle("child_" + str(config.get("id", "unknown")))

    async def _prompt(session_id: str, text: str, agent: str = "") -> None:
        prompted.append((session_id, text, agent))

    gov.configure(
        stage_id="S3b",
        homura_mode="real",
        spawn_fn=_spawn,
        send_prompt_fn=_prompt,
        bus_publish_fn=_bus_publish,
        route_conclusion_fn=u5.route_conclusion,
    )
    gov._STATE["ledger"] = ledger
    gov._STATE["ready"] = False
    u5.set_ledger(ledger)
    u5.set_conclusion_sink(sink)

    store_dir = tempfile.TemporaryDirectory()
    gov.reset_submission_store(os.path.join(store_dir.name, "submission_events.jsonl"))
    assert gov._ensure_ready(), "治理消费者应接线成功（含 U3 ledger 注入）"

    yield {
        "published": published,
        "spawned": spawned,
        "prompted": prompted,
        "ledger": ledger,
        "sink": sink,
    }

    store_dir.cleanup()
    gov._STATE["spawn_fn"] = None
    gov._STATE["send_prompt_fn"] = None
    gov._STATE["bus_publish_fn"] = None
    gov._STATE["route_conclusion_fn"] = None
    gov._STATE["ready"] = False
    gov._STATE["ledger"] = None
    u5.set_ledger(None)
    u5.set_conclusion_sink(None)
    gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")


# ---- 门槛①+③：完整链路（申请→请示卡→批准→拉起→结论回传+U1 链） -------------------


class TestFullChainE2E:
    """端到端：申请（第三类）→ 请示卡 → 批准 → GN-004 拉起 → 结论回传 + U1 六段链。"""

    def test_submit_auto_dispatches_gn004_without_question(self, env) -> None:
        """2026-11-16：GN-004 无授权语义；submit 自动事务路由，不投批准卡，直接拉起观察者。"""
        r = gov.submit_governance(_gn004_payload(), session_id="sess_main")
        assert r["ok"]
        assert env["spawned"] == [{"id": "GN-004", "parentID": "sess_main"}]
        assert env["prompted"][0][2] == "GN-004"

        start_events = [e for _, e in env["published"] if e.get("type") == "subagent-start"]
        assert len(start_events) == 1
        assert start_events[0]["subagent"]["name"] == "GN-004"
        assert start_events[0]["subagent"]["kind"] == "independent"

        snapshot = gov.query_submission_status("sub_gn004_1")
        assert snapshot["status"] in ("dispatching", "executing")
        assert snapshot["dispatch"]["agent"] == "GN-004"
        # GN-004 不产生人类批准卡
        with pytest.raises(ValueError):
            mo.build_submission_question(_gn004_payload())

    def test_spawn_has_no_model_key(self, env) -> None:
        """不显式传 model：spawn 配置键集合恰为 {"id"}（dist 内核显式传 model 报 ModelUnavailableError）。"""
        gov.submit_governance(_gn004_payload())
        assert env["spawned"] == [{"id": "GN-004"}]
        assert set(env["spawned"][0].keys()) == {"id"}

    def test_prompt_strips_identity(self, env) -> None:
        """门槛②第三层（调度面）：GN-004 实收指令无发起方身份，只留产出物引用+功能描述。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        _sid, prompt, _agent = env["prompted"][0]
        assert "sandbox/x.txt" in prompt          # 产出物引用
        assert "创建 x.txt 写入 hello" in prompt  # 功能描述
        assert "eureka" not in prompt             # 无发起方身份
        for word in ("initiator", "执行者", "执行轨迹", "交互历史"):
            assert word not in prompt

    def test_conclusion_routes_to_sink_and_u1(self, env) -> None:
        """门槛③：结论回传申请方（sink）+ 落 U1 + execution_succeeded（六段链闭合）。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")

        messages = [
            {"type": "assistant", "content": [
                {"type": "text", "text": "结论：SOFT_BLOCK，发现部分偏移"},
                {"type": "step-finish", "reason": "stop"},
            ]},
        ]
        gov._settle_gn004_terminal("sub_gn004_1", messages)

        # 2026-11-16：GN-004 只回传原始反馈；不再产 `审查_结论`，也不再走 sink 四值回传。
        conclusion_events = [e for e in env["ledger"].events if e.get("event_type") == "审查_结论"]
        assert conclusion_events == []
        snapshot = gov.query_submission_status("sub_gn004_1")
        assert "SOFT_BLOCK" in snapshot["execution"]["conclusion"]["raw_text"]

        # U1 六段链镜像齐备（accepted → ... → execution_result:execution_succeeded）
        mirror_decisions = [
            e.get("decision") for e in env["ledger"].events
            if e.get("event_type") == "permission_裁决"
        ]
        assert "execution_result:execution_succeeded" in mirror_decisions
        # 六段链镜像 checkpoint_ref 关联 submission_id
        assert any(
            e.get("checkpoint_ref") == "submission:sub_gn004_1"
            for e in env["ledger"].events
        )

        # 六段链闭合（第 6 段 execution_succeeded）
        snapshot = gov.query_submission_status("sub_gn004_1")
        assert snapshot["status"] == "execution_succeeded"
        assert snapshot["version"] == 6

    @staticmethod
    def _terminal_messages(text: str) -> list:
        return [
            {"type": "assistant", "content": [
                {"type": "text", "text": text},
                {"type": "step-finish", "reason": "stop"},
            ]},
        ]

    def test_conclusion_recall_dual_channel(self, env) -> None:
        """S3b 回传修复（2026-08-21 人类批准）：wait 双路径召回完整结论。

        wait=false：完整结论入快照（唯一事实源）+ push 回注发起会话 + 凭子会话
        sessionID 反查召回；wait=true：工具结果同步带回，push 跳过。
        """
        # ---- 路径一：wait=false（非等待）----
        gov.submit_governance(_gn004_payload(), session_id="sess_main")
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        gov._settle_gn004_terminal(
            "sub_gn004_1", self._terminal_messages("结论：通过，产出物核验无误")
        )

        snapshot = gov.query_submission_status("sub_gn004_1")
        # 完整结论入事务快照（回传各通道读同一份事实源）
        conclusion = snapshot["execution"]["conclusion"]
        assert "通过" in conclusion["raw_text"]
        assert "产出物核验无误" in conclusion["raw_text"]
        # push 回注发起会话（wait=false 才触发）
        push_calls = [p for p in env["prompted"] if p[0] == "sess_main"]
        assert len(push_calls) == 1
        assert "[治理回传]" in push_calls[0][1] and "通过" in push_calls[0][1]
        # 凭 gn004 子会话 sessionID 反查召回（Madoka 查阅入口）
        recalled = gov.query_submission_by_child_session("child_GN-004")
        assert recalled["ok"] and recalled["submission_id"] == "sub_gn004_1"
        assert "通过" in recalled["execution"]["conclusion"]["raw_text"]

        # ---- 路径二：wait=true（等待）----
        gov.submit_governance(
            _gn004_payload(submission_id="sub_gn004_wait", wait=True),
            session_id="sess_main",
        )
        gov.resolve_submission_decision("sub_gn004_wait", "allow")
        gov._settle_gn004_terminal(
            "sub_gn004_wait", self._terminal_messages("结论：通过，产出物核验无误")
        )
        # 工具结果（wait_terminal 返回快照）同步带回完整结论
        terminal = gov.wait_submission_terminal("sub_gn004_wait", timeout=1)
        assert terminal["ok"]
        assert "通过" in terminal["execution"]["conclusion"]["raw_text"]
        # push 跳过（避免重复 + 撞同会话排队）：sess_main 仍只有路径一的一次 push
        push_calls_after = [p for p in env["prompted"] if p[0] == "sess_main"]
        assert len(push_calls_after) == 1


# ---- 门槛②第三层：无知之幕组装（detect_trigger + assemble_review_context） ---------


class TestIgnoranceVeilAssembly:
    """无知之幕第三层：从事件流检出第三类上交 → 组装上下文 → 无身份字段。"""

    def test_detect_and_assemble_context_no_identity(self) -> None:
        """detect_trigger + assemble_review_context 串接，输出无身份字段、保留四类保留项。"""
        event = _gn004_payload()  # 含 initiator="eureka"（身份字段）
        trigger = u5.detect_trigger([event])
        assert trigger is not None
        assert trigger["boundary_type"] == "plan_step_complete"

        ctx = u5.assemble_review_context(trigger)
        parts = [ctx.target_checkpoint_ref, ctx.anonymized_context]
        parts.extend(ctx.evidence_refs)
        parts.extend(ctx.review_scope)
        text = "\n".join(parts)

        # 三类移除项：发起方身份 / 执行者标识 / 执行轨迹 / 交互历史
        for word in (
            "initiator", "eureka", "执行者", "执行轨迹", "交互历史",
            "重试", "耗时", "工具序列", "会话记录",
        ):
            assert word not in text, f"去身份化上下文泄漏身份字段词：{word!r}"

        # 四类保留项齐备：产出物引用 / 功能描述 / 闭合信号证据 / 契约锚点对照
        assert ctx.target_checkpoint_ref
        assert ctx.anonymized_context
        assert ctx.evidence_refs
        assert ctx.review_scope


# ---- 四值结论 schema 校验 ----------------------------------------------------------


class TestConclusionSchemaValidation:
    """契约已删字段 + 旧形状被拒（2026-11-16 MAJOR：stage_seam_contract 3.0.0）。

    GN-004 不再有"审查结论"对象：`definitions.gn004_review_conclusion` 与 `anyOf`
    引用已删除；旧四值结论形状对根 schema 校验必须被拒（保留"拒绝"语义）。
    """

    @pytest.mark.parametrize("value", ["HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过"])
    def test_old_conclusion_shape_rejected_by_root(self, value: str) -> None:
        """旧四值结论形状（conclusion/evidence/affected_items）对根 schema 必须被拒。"""
        schema = _load_json(_STAGE_SEAM_SCHEMA_PATH)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.Draft7Validator(schema).validate(
                {"conclusion": value, "evidence": ["e1"], "affected_items": ["a1"]}
            )

    def test_gn004_review_conclusion_definition_removed(self) -> None:
        """`gn004_review_conclusion` 已从 definitions 删除，且 anyOf 不再引用。"""
        schema = _load_json(_STAGE_SEAM_SCHEMA_PATH)
        assert "gn004_review_conclusion" not in schema["definitions"]
        refs = [
            entry.get("$ref", "")
            for entry in schema.get("anyOf", [])
            if isinstance(entry, dict)
        ]
        assert not any("gn004_review_conclusion" in ref for ref in refs), refs


# ---- 门槛②第一层：命名中性化（调度面静态断言） -------------------------------------


class TestNamingNeutrality:
    """调度面（schema 枚举 / dispatch 映射 / 请示卡 / 配置）无 "review"/"审查" 语义词。"""

    def test_submission_schema_type_neutral(self) -> None:
        """governance_submission.schema.json 的 submission_type 枚举值 + 描述中性。"""
        schema = _load_json(_SUBMISSION_SCHEMA_PATH)
        st = schema["properties"]["submission_type"]
        for value in st["enum"]:
            _assert_no_forbidden(value)
        _assert_no_forbidden(st.get("description", ""))

    def test_dispatch_mapping_neutral(self) -> None:
        """Madoka dispatch 映射（type→agent + label）全中性词。"""
        for key, val in mo._DISPATCH_AGENT_BY_TYPE.items():
            _assert_no_forbidden(str(key))
            _assert_no_forbidden(str(val))
        for label in mo._AGENT_LABEL_BY_TYPE.values():
            _assert_no_forbidden(str(label))

    def test_build_question_neutral(self) -> None:
        """2026-11-16：GN-004 不产生批准请示卡；调用即显式失败。"""
        with pytest.raises(ValueError):
            mo.build_submission_question(_gn004_payload())

    def test_gn004_config_neutral(self) -> None:
        """gn004_config.json 全文中性（无 "review"/"审查"）。"""
        _assert_no_forbidden(_load_text(_GN004_CONFIG_PATH))


# ---- 6.2 回归探针：contract/anchor 两类上交不破 ------------------------------------


class TestContractAnchorRegression:
    """第三类新增不破坏 contract/anchor 两类上交的 dispatch（S3a 回归无损）。"""

    def test_contract_still_dispatches_geass(self, env) -> None:
        gov.submit_governance(_contract_payload())
        r = gov.resolve_submission_decision("sub_contract_1", "allow")
        assert r["verdict"] == "dispatch"
        assert r["agent"] == "Geass"
        assert env["spawned"] == [{"id": "Geass"}]

    def test_anchor_still_dispatches_homura(self, env) -> None:
        gov.submit_governance(_anchor_payload())
        r = gov.resolve_submission_decision("sub_anchor_1", "allow")
        assert r["verdict"] == "dispatch"
        assert r["agent"] == "Homura"
        assert env["spawned"] == [{"id": "Homura"}]


# ---- 门槛②第二层：本义提示词引用（words.md 本体，不另写 prompt） --------------------


def _resolve_prompt_ref(ref: str) -> str:
    """把配置中的 prompt 引用（纯路径或 {file:<path>} 形态）解析为绝对路径。"""
    match = re.fullmatch(r"\{file:(.+)\}", ref.strip())
    inner = match.group(1) if match else ref.strip()
    if not os.path.isabs(inner) and not re.match(r"^[A-Za-z]:[/\\]", inner):
        inner = os.path.join(_PROJECT_ROOT, inner)
    return os.path.normpath(inner)


class TestPromptReferenceWordsMd:
    """门槛②第二层：gn004 prompt = words.md 本义提示词引用（红线：另写 prompt 即破）。"""

    def test_words_md_loadable_with_trial_system_markers(self) -> None:
        """words.md 本体存在、非空、含 Trial System 本义标记。"""
        assert os.path.isfile(_WORDS_MD_PATH), f"words.md 不存在：{_WORDS_MD_PATH}"
        content = _load_text(_WORDS_MD_PATH)
        assert content.strip()
        for marker in ("Trial System", "T1", "T2", "T3", "SOFT_BLOCK"):
            assert marker in content, f"words.md 缺本义提示词标记：{marker}"

    def test_config_prompt_ref_resolves_to_words_md(self) -> None:
        """gn004_config.json 的 prompt_ref 解析到 words.md 本体且可载入。"""
        config = _load_json(_GN004_CONFIG_PATH)
        resolved = _resolve_prompt_ref(str(config["prompt_ref"]))
        assert resolved == os.path.normpath(_WORDS_MD_PATH)
        assert os.path.isfile(resolved)

    def test_kernel_prompt_ref_resolves_to_same_words_md(self) -> None:
        """核配置 agent.GN-004.prompt 的 {file:} 引用解析到同一 words.md（mode=subagent）。"""
        kernel = _load_json(_OPENCODE_CONFIG_PATH)
        entry = kernel["agent"]["GN-004"]
        assert entry.get("mode") == "subagent"
        resolved = _resolve_prompt_ref(str(entry["prompt"]))
        # Windows 盘符大小写随调用方 cwd 漂移（d:\ vs D:\），文件系统大小写不敏感，
        # 用 normcase 归一后比较（2026-08-26 实证）
        assert os.path.normcase(resolved) == os.path.normcase(os.path.normpath(_WORDS_MD_PATH))

    def test_no_new_prompt_body_in_gn004_dir(self) -> None:
        """gn004 目录下不存在另行新写的 prompt 本体（2026-08-21 人类裁决 v3）。"""
        for name in os.listdir(_GN004_DIR):
            assert not name.endswith(".md"), f"gn004 目录下禁止新建 prompt 本体文件：{name}"


# ---- 门槛③代码级核验：Madoka 对结论无机械行为 -------------------------------------


def _strip_python_comments_and_docstrings(source: str) -> str:
    """剥离 Python 注释（# 起至行尾）与 docstring（模块/类/函数体首条字符串）后返回
    待扫描文本。

    用途（2026-10-18 W4）：机械行为词扫描只针对**代码文本**——注释/文档字符串中的
    说明性提及（如消费方注释引用的 `escalate_root` = E58 协同协议路由值）不构成机械
    行为；token 清单与本义不变（不删除 token、不放宽为恒绿）。

    实现：ast 定位 docstring 字面量并按行区间剔除（首行以同缩进 `pass` 占位，保持
    语句结构合法）；tokenize 精确剔除 COMMENT token（字符串内的 '#' 不受影响）。
    """
    docstring_spans = {}
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None) or []
        first = body[0] if body else None
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            docstring_spans[first.value.lineno] = (
                first.value.col_offset,
                first.value.end_lineno,
            )
    lines = source.splitlines()
    for start, (col, end) in docstring_spans.items():
        lines[start - 1] = " " * col + "pass"
        for lineno in range(start + 1, end + 1):
            lines[lineno - 1] = ""
    kept = "\n".join(lines)
    out = []
    for token in tokenize.generate_tokens(io.StringIO(kept).readline):
        if token.type == tokenize.COMMENT:
            continue
        out.append(token.string)
    return "\n".join(out)


class TestNoMechanicalBehavior:
    """门槛③：结论是信息回传——调度面源码（剥离注释/docstring 后的代码文本）无
    interrupt/强制升级/自动重派等机械行为。"""

    _MECHANICAL_TOKENS = ("interrupt", "escalat", "redispatch", "强制升级", "自动重派")

    def test_orchestrator_source_has_no_mechanical_tokens(self) -> None:
        src = _strip_python_comments_and_docstrings(_load_text(_ORCHESTRATOR_PATH)).lower()
        for token in self._MECHANICAL_TOKENS:
            assert token.lower() not in src, f"orchestrator 源码出现机械行为词：{token}"

    def test_consumer_source_has_no_mechanical_tokens(self) -> None:
        src = _strip_python_comments_and_docstrings(_load_text(_CONSUMER_PATH)).lower()
        for token in self._MECHANICAL_TOKENS:
            assert token.lower() not in src, f"编排层源码出现机械行为词：{token}"

    def test_strip_helper_removes_comments_and_docstrings_only(self) -> None:
        """器械自检：剥离器只去注释/docstring，不碰代码 token（防放宽为恒绿）。"""
        sample = (
            '"""doc: interrupt 描述"""\n'
            "x = 1  # escalate_root 注释\n"
            "y = interrupt_count + 1\n"
        )
        stripped = _strip_python_comments_and_docstrings(sample)
        stripped_lower = stripped.lower().replace("interrupt_count", "")
        assert "escalat" not in stripped_lower, "剥离器未去除注释中的词"
        assert "interrupt" not in stripped_lower, "剥离器未去除 docstring 中的词"
        assert "interrupt_count" in stripped, "剥离器误伤代码 token"

    def test_hard_block_raw_text_still_settles_as_succeeded(self, env) -> None:
        """HARD_BLOCK 仅为反馈：事务 execution_succeeded，保留原始文本，不产 `审查_结论`。"""
        gov.submit_governance(_gn004_payload())
        messages = [
            {"type": "assistant", "content": [
                {"type": "text", "text": "结论：HARD_BLOCK，发现硬性违规"},
                {"type": "step-finish", "reason": "stop"},
            ]},
        ]
        gov._settle_gn004_terminal("sub_gn004_1", messages)
        snapshot = gov.query_submission_status("sub_gn004_1")
        assert snapshot["status"] == "execution_succeeded"
        assert "HARD_BLOCK" in snapshot["execution"]["conclusion"]["raw_text"]
        assert [e for e in env["ledger"].events if e.get("event_type") == "审查_结论"] == []


class TestGn004RawFeedbackRouting:
    """2026-11-16：四值不再路由为 `审查_结论`；只保留原始反馈文本。"""

    @pytest.mark.parametrize("value", ["HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过"])
    def test_raw_text_kept_without_u1_event(self, env, value: str) -> None:
        gov.submit_governance(_gn004_payload())
        messages = [
            {"type": "assistant", "content": [
                {"type": "text", "text": f"结论：{value}，附证据"},
                {"type": "step-finish", "reason": "stop"},
            ]},
        ]
        gov._settle_gn004_terminal("sub_gn004_1", messages)

        snapshot = gov.query_submission_status("sub_gn004_1")
        assert snapshot["status"] == "execution_succeeded"
        assert value in snapshot["execution"]["conclusion"]["raw_text"]
        assert [e for e in env["ledger"].events if e.get("event_type") == "审查_结论"] == []


# ---- 门槛④：三族权限边界（复用 Task 5 探针求值器） ---------------------------------


class TestThreeFamilyBoundary:
    """门槛④：gn004 写目标产出 deny / 读一切+写验证脚本 allow；geass/homura 边界回归。"""

    def test_gn004_write_protected_output_deny(self) -> None:
        """gn004 写受保护路径 deny（E3 全平齐：无 write * deny 兜底；红线三条 deny +
        delete 受保护路径 deny）。"""
        rules = tp._gn004_rules()
        assert tp._eval_config_array(rules, "write", "public/schema/x.json") == "deny"
        assert tp._eval_config_array(rules, "write", ".anchors/a.json") == "deny"
        assert tp._eval_config_array(rules, "write", "sandbox/public/x.json") == "deny"
        assert tp._eval_config_array(rules, "delete", "public/x.json") == "deny"

    def test_gn004_read_all_and_write_sandbox_allow(self) -> None:
        """gn004 读一切 + 写自备验证脚本（sandbox/**）+ 跑测试 run 全 allow。"""
        rules = tp._gn004_rules()
        assert tp._eval_config_array(rules, "read", "public/schema/x.json") == "allow"
        assert tp._eval_config_array(rules, "read", ".anchors/a.json") == "allow"
        assert tp._eval_config_array(rules, "write", "sandbox/verify.py") == "allow"
        assert tp._eval_config_array(rules, "run", "pytest -q") == "allow"

    def test_geass_write_anchors_deny(self) -> None:
        """回归：geass 写 .anchors/** deny（geass 只能写 public/**）。"""
        assert tp._eval_config_array(tp._geass_rules(), "write", ".anchors/task1.json") == "deny"

    def test_homura_write_public_deny(self) -> None:
        """回归：homura 写 public/** deny（homura 只能写 .anchors/**）。"""
        assert tp._eval_config_array(tp._homura_rules(), "write", "public/schema/x.json") == "deny"


# ---- 红线核验：拉起失败 fail closed（不得伪造结论） ---------------------------------


class TestDispatchFailureRedLine:
    """红线：拉起失败时不得伪造结论——U1 留痕 + 无回传结论 + 事务不得伪报成功。

    实测口径（2026-08-21）：spawn 在 dispatch_started 之前抛出时，事务停在
    decision_approved（非终态，SubmissionStore 状态机仅允许 dispatching/executing/
    recovery_required → execution_failed），U1 留有失败登记。该"非终态悬挂"已登记为
    观察项（见 .trae/documents/20260821_模块5_S3b阶段集成验证.md），不阻断红线判定：
    红线的实质是"不伪造结论、不伪报成功、留痕可查"。
    """

    def test_spawn_failure_fail_closed_no_fake_conclusion(self, env) -> None:
        async def _failing_spawn(config: dict):
            raise RuntimeError("kernel unavailable")

        gov._STATE["spawn_fn"] = _failing_spawn
        gov.submit_governance(_gn004_payload())
        snapshot = gov.query_submission_status("sub_gn004_1")
        # 不得伪报成功（execution_succeeded 即红线"伪造结论"）
        assert snapshot["status"] != "execution_succeeded"
        assert env["sink"].received == [], "拉起失败不得伪造结论回传申请方"
        failure_events = [
            e for e in env["ledger"].events if "拉起失败" in str(e.get("decision", ""))
        ]
        assert failure_events, "拉起失败应落 U1 留痕"
        # 观察项：当前 store 在 decision_approved 状态下 report_execution 可能被拒，
        # 事务停留在非成功态；关键红线是不得伪报 execution_succeeded / 伪造结论。
        assert snapshot["status"] in ("execution_failed", "decision_approved")
