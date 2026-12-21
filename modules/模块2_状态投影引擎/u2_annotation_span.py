# -*- coding: utf-8 -*-
"""W4A 公共前置：B7「结论依据」（basis）规范化 / 锚点依据哈希 / 注记区间（span）
读写模型 / 历史 span 只读构建（f37 W4-00 + W4-01 的公共底层）。

口径来源：`test_reports/f37/CONTRACT.md §4` + `.trae/specs/f37-b7-reconcile-overhaul/spec.md §七.3/§七.4`。

四条硬口径（不得就地改写）：

1. **basis_key** = ``"b7:" + sha256(canonical_json({ref, anchor_status,
   projected_status, evidence_state, reason_code, anchor_hash, policy_version}))``
   ——七字段齐全、键序规范、UTF-8；同输入必得同 key（同状态重写不产生新 key）。
2. **anchor_basis_hash** 优先取锚点 ``final_result.content_fingerprint``；缺失时才
   回退「规范 JSON SHA-256」；**绝不使用 mtime / updated_at**（锚点 mtime 曾被批量
   touch，`updated_at` 是自述字段，二者都不能充当内容身份）。
3. **evidence_state** 四值 ``SUPPORTED | CONTRADICTED | UNVERIFIED | NO_CLAIM``，
   **reason_code** 四值 ``R-SUPPORTED | R-CONTRADICTED | R-UNVERIFIED | R-NO-CLAIM``；
   ``UNVERIFIED`` = **有锚点一致性声明但无证据**，``NO_CLAIM`` = **无一致性声明**。
4. **span** 是「同一依据区间」的账本证据载体：``count_ledger``（该区间已落账注记数）
   与 ``count_observed``（区间内观测趟数，off-ledger）分离；解除 = ``open=False``
   + ``closed_at`` + ``close_event_id``。

**边界（W4A 不越过）**：本模块**不写 U1 账本**、不写 ``.anchors`` / ``public/``、
不调用 GN-004、不解释 ``gn004_argmax``；历史构建**只读**（不回写、不删除、不追加
折叠声明，spec §3.2 / I1 / R15）。

**support_mask = 9 bit 结构编码（CONTRACT §2 冻结；与 W2 ``b7_readmodel`` 同序同位）**：
``bit = source_index * 3 + status_index``（source 0=人类裁决 / 1=规则引擎 / 2=GN-004；
status 0=已闭合 / 1=未闭合 / 2=当前不可判定）。**mask 是事实编码**（W2 只存不解释），
**``assess_evidence`` 是语义过滤器**（G1-C：只认 source 0/1；source 2 的位存而不算）。
``gn004_argmax`` 恒空、不参与判定。
"""

import json
import re
from datetime import datetime
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, TypedDict

from .u2_closure_validation import CLOSURE_STATUSES, CLOSURE_UNDECIDED

# ---- 常量（冻结） ---------------------------------------------------------------

#: basis_key 前缀（rationale 内嵌形：``[b7:<64 hex>]``）
B7_BASIS_PREFIX: str = "b7:"

#: B7 策略版本（谓词/证据语义变化 ⇒ 递增，并触发全量重建，spec §8.3）
B7_POLICY_VERSION: str = "b7-policy/1"

#: 四值证据态（I10 / C-f37-6）
EVIDENCE_SUPPORTED: str = "SUPPORTED"
EVIDENCE_CONTRADICTED: str = "CONTRADICTED"
EVIDENCE_UNVERIFIED: str = "UNVERIFIED"
EVIDENCE_NO_CLAIM: str = "NO_CLAIM"

EVIDENCE_STATES: tuple[str, ...] = (
    EVIDENCE_SUPPORTED,
    EVIDENCE_CONTRADICTED,
    EVIDENCE_UNVERIFIED,
    EVIDENCE_NO_CLAIM,
)

#: 四值 reason_code（旧词典 R-VACUOUS-UNDECIDED / R-CONST-PROJECTION 等已被取代）
REASON_SUPPORTED: str = "R-SUPPORTED"
REASON_CONTRADICTED: str = "R-CONTRADICTED"
REASON_UNVERIFIED: str = "R-UNVERIFIED"
REASON_NO_CLAIM: str = "R-NO-CLAIM"

EVIDENCE_TO_REASON: Dict[str, str] = {
    EVIDENCE_SUPPORTED: REASON_SUPPORTED,
    EVIDENCE_CONTRADICTED: REASON_CONTRADICTED,
    EVIDENCE_UNVERIFIED: REASON_UNVERIFIED,
    EVIDENCE_NO_CLAIM: REASON_NO_CLAIM,
}

#: **注记发射范围**（C-f37-6 / G2-A）：只有「非一致」结论才需要账本区间证据。
#: ``SUPPORTED`` 已有一致证据、``NO_CLAIM`` 无声明 —— 二者都**不写**新注记；
#: gauge 仍统计全部锚点（全量 86），但发射只覆盖非一致（真实数据 12 条）。
ANNOTATION_EVIDENCE_STATES: tuple[str, ...] = (EVIDENCE_UNVERIFIED, EVIDENCE_CONTRADICTED)

#: 关闭区间的原因取值（进 ``B7 依据解除：<reason>``；语义归 W4）
CLOSE_REASON_BASIS_CHANGED: str = "basis_changed"
CLOSE_REASON_RECOVERED: str = "recovered"
CLOSE_REASON_NO_CLAIM: str = "no_claim"
CLOSE_REASON_REF_GONE: str = "ref_gone"
CLOSE_REASON_PER_TRIP: str = "per_trip"


def should_annotate(evidence_state: object) -> bool:
    """该证据态是否需要开注记区间（**发射范围收窄的唯一判据**）。

    仅 ``UNVERIFIED``（有声明无证据）与 ``CONTRADICTED``（证据与声明矛盾）需要区间证据；
    ``SUPPORTED``（已有一致证据）/ ``NO_CLAIM``（无一致性声明）**不开**新区间。
    未知取值一律 **不发射**（fail-closed：宁少写，不凭空造区间）。
    """
    return evidence_state in ANNOTATION_EVIDENCE_STATES


def close_reason_for(evidence_state: object) -> str:
    """区间因结论「不再需要注记」而解除时的原因值（进 decision/rationale）。"""
    if evidence_state == EVIDENCE_SUPPORTED:
        return CLOSE_REASON_RECOVERED
    if evidence_state == EVIDENCE_NO_CLAIM:
        return CLOSE_REASON_NO_CLAIM
    return CLOSE_REASON_BASIS_CHANGED

#: basis 七字段（顺序即 CONTRACT 顺序，canonical_json 会再按键名排序）
BASIS_FIELDS: tuple[str, ...] = (
    "ref",
    "anchor_status",
    "projected_status",
    "evidence_state",
    "reason_code",
    "anchor_hash",
    "policy_version",
)

# ---- support_mask：9 bit 结构编码（与 W2 `b7_readmodel` **同序同位**） -----------
#
# 位布局（CONTRACT §2 冻结，W2 只是不透明存储）：``bit = source_index * 3 + status_index``
#   source_index：0=人类裁决 / 1=规则引擎 / 2=GN-004
#   status_index：0=已闭合   / 1=未闭合   / 2=当前不可判定
#
#   bit0..2  = 人类裁决 + (已闭合 / 未闭合 / 当前不可判定)
#   bit3..5  = 规则引擎 + (已闭合 / 未闭合 / 当前不可判定)
#   bit6..8  = GN-004   + (已闭合 / 未闭合 / 当前不可判定)   ← **G1-C：存储但不得作为对账证据**
#
# 分工：**mask = 事实（谁在何时裁决了什么状态）**；``assess_evidence`` = 语义过滤器
# （只认 source 0/1）。两者分离，W2 可以只存不解释，W4 只解释不重编码。

#: 证据来源顺序（与 W2 `SUPPORT_SOURCES` 逐项同序；顺序即 bit 布局）
SUPPORT_SOURCES: tuple[str, ...] = ("人类裁决", "规则引擎", "GN-004")
#: 证据状态顺序（与 W2 `SUPPORT_STATUSES` 逐项同序）
SUPPORT_STATUSES: tuple[str, ...] = ("已闭合", "未闭合", "当前不可判定")

#: G1-C 允许参与对账语义的来源下标（GN-004 = 2 被切出）
EVIDENCE_SOURCE_INDEXES: tuple[int, ...] = (0, 1)
#: GN-004 来源下标（存储保留、语义忽略）
GN004_SOURCE_INDEX: int = 2

SUPPORT_MASK_BITS: int = 9
SUPPORT_MASK_MAX: int = (1 << SUPPORT_MASK_BITS) - 1
#: source 0/1 的 6 个证据位（W4 语义只读这 6 位）
SUPPORT_MASK_EVIDENCE_BITS: int = 0b000111111
#: source 2（GN-004）的 3 个位（存储保留、**不参与对账**）
SUPPORT_MASK_GN004_BITS: int = 0b111000000

#: 肯定性裁决词表（2026-11-16 语义切薄：GN-004 / `审查_结论` 不再参与事实编码）
AFFIRMATIVE_DECISIONS: Dict[str, frozenset[str]] = {
    "permission_裁决": frozenset({"allow"}),
}
#: 旧 source 名读时归一（账本历史不回填；仅消费侧归一）
LEGACY_SOURCE_ALIASES: Dict[str, str] = {"gn004": "GN-004", "gn-004": "GN-004"}
#: 锚点域标记（与 W2 / U0 同值）
ANCHOR_DOMAIN_MARKER: str = "【锚点域】"

#: 历史 B7 注记的既有 rationale 短语（2026-08-13 起落账形态；只读识别用）
B7_LEGACY_ANNOTATION_PHRASE: str = "锚点变更检测：无对应事件流操作，疑似人类介入或外部变更"
#: 历史 B7 注记可识别的附注括注（`_log_human_intervention` 追加）
B7_LEGACY_ANNOTATION_TAG: str = "（B7 三方对账）"


def support_status_index(status: object) -> Optional[int]:
    """状态 → ``status_index``（非三值状态返回 None）。"""
    if not isinstance(status, str) or status not in SUPPORT_STATUSES:
        return None
    return SUPPORT_STATUSES.index(status)


def support_source_index(source: object) -> Optional[int]:
    """来源 → ``source_index``（旧名先归一；未知来源返回 None）。"""
    if not isinstance(source, str):
        return None
    normalized = LEGACY_SOURCE_ALIASES.get(source, source)
    if normalized not in SUPPORT_SOURCES:
        return None
    return SUPPORT_SOURCES.index(normalized)


def mask_bit(source_index: int, status: str) -> int:
    """``source_index × status`` 对应的单个 bit（越界/非法状态抛 ValueError）。"""
    if source_index not in range(len(SUPPORT_SOURCES)):
        raise ValueError(
            f"source_index 越界：{source_index}（合法 0..{len(SUPPORT_SOURCES) - 1}）"
        )
    status_index = support_status_index(status)
    if status_index is None:
        raise ValueError(f"status 非三值枚举：{status!r}")
    return 1 << (source_index * 3 + status_index)


def support_bit_index(event: object) -> Optional[int]:
    """事件对 ``support_mask`` 的位索引（**与 W2 ``b7_readmodel.support_bit_index`` 同义**）。

    谓词（B7_ARCH_DESIGN §2.3 / CONTRACT §2）：
    ``source ∈ {人类裁决, 规则引擎, GN-004}`` ∧ 肯定裁决
    （``permission_裁决 + allow`` 或 ``审查_结论 + {通过, 警示放行}``）∧
    ``rationale`` 含 ``【锚点域】`` ∧ ``closure_status`` ∈ 三值。

    本函数只做**结构编码**（含 GN-004 位）；「GN-004 不算证据」是
    ``assess_evidence`` 的语义过滤，不在编码层丢信息。
    """
    if not isinstance(event, Mapping):
        return None
    source_index = support_source_index(event.get("source"))
    status_index = support_status_index(event.get("closure_status"))
    if source_index is None or status_index is None:
        return None
    event_type = str(event.get("event_type") or "")
    if str(event.get("decision") or "") not in AFFIRMATIVE_DECISIONS.get(event_type, ()):
        return None
    if ANCHOR_DOMAIN_MARKER not in str(event.get("rationale") or ""):
        return None
    return source_index * 3 + status_index


def mask_for_status(status: str) -> int:
    """某状态对应的三来源位（与 W2 ``mask_for_status`` 同义）。"""
    status_index = support_status_index(status)
    if status_index is None:
        return 0
    return (1 << status_index) | (1 << (3 + status_index)) | (1 << (6 + status_index))


def mask_for_evidence(status: str) -> int:
    """某状态对应的**证据位**（仅 source 0/1；G1-C 后 GN-004 不算证据）。"""
    status_index = support_status_index(status)
    if status_index is None:
        return 0
    return (1 << status_index) | (1 << (3 + status_index))


#: 锚点规范 JSON 回退哈希时剔除的易变字段（mtime/自述时间戳不得充当内容身份）
_ANCHOR_VOLATILE_FIELDS: frozenset[str] = frozenset(
    {
        "updated_at",
        "mtime",
        "mtime_ns",
        "file_mtime",
        "file_mtime_ns",
        "size",
        "file_size",
        "observed_at",
    }
)

_BASIS_KEY_RE = re.compile(r"^b7:[0-9a-f]{64}$")
_BASIS_MARKER_RE = re.compile(r"\[(b7:[0-9a-f]{64})\]")


# ---- 规范 JSON / 哈希 -----------------------------------------------------------


def canonical_json(value: Any) -> str:
    """返回规范 JSON 文本（键名排序、无多余空白、UTF-8 保真）。

    规范化的目的是**同语义同字节**：`sort_keys=True` + 最小分隔符 + `ensure_ascii=False`
    保证跨进程/跨平台哈希一致；`allow_nan=False` 拒绝不可确定性的 NaN/Infinity。
    """
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha256_hex(text: str) -> str:
    """返回 ``text``（UTF-8）的 SHA-256 十六进制摘要。"""
    import hashlib

    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


# ---- 锚点读取（源 A） -----------------------------------------------------------


def _mapping_of(anchor: object, *, what: str = "anchor") -> Mapping[str, Any]:
    if not isinstance(anchor, Mapping):
        raise ValueError(f"{what} 必须为 Mapping（锚点文档/已解析锚点记录）")
    return anchor


def _nested(anchor: Mapping[str, Any], path: Sequence[str]) -> Any:
    node: Any = anchor
    for key in path:
        if not isinstance(node, Mapping) or key not in node:
            return None
        node = node[key]
    return node


def anchor_status_of(anchor: object) -> str:
    """读取锚点的闭合状态（源 A）；接受 ``anchor_status`` 或 ``status`` 键。

    Raises:
        ValueError: 锚点非 Mapping，或状态缺失/非三值枚举。
    """
    doc = _mapping_of(anchor)
    status = doc.get("anchor_status")
    if status is None:
        status = doc.get("status")
    if not isinstance(status, str) or status not in CLOSURE_STATUSES:
        raise ValueError(
            f"锚点状态非法（非三值枚举）：{status!r}（应为 "
            f"{' / '.join(CLOSURE_STATUSES)} 之一）"
        )
    return status


def anchor_content_fingerprint(anchor: object) -> Optional[str]:
    """取锚点的 ``final_result.content_fingerprint``（含兼容路径），缺失返回 None。"""
    doc = _mapping_of(anchor)
    for path in (
        ("content_fingerprint",),
        ("final_result", "content_fingerprint"),
        ("handover_sections", "final_result", "content_fingerprint"),
    ):
        value = _nested(doc, path)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def anchor_canonical_payload(anchor: object) -> Dict[str, Any]:
    """返回锚点的规范 JSON 载荷（剔除 ``updated_at`` / mtime / size 等易变字段）。

    只剔除**顶层**易变字段：这些字段是「何时被触碰」而非「内容是什么」，且历史锚点
    的 mtime 曾被 2026-10-15 批量 touch（`B7_SEMANTICS §5.5`）。若把它们纳入身份，
    「同状态重写」会产生新 basis（违反 W4-00 闭合判据）。
    """
    doc = _mapping_of(anchor)
    return {
        key: value
        for key, value in doc.items()
        if key not in _ANCHOR_VOLATILE_FIELDS
    }


def anchor_basis_hash(anchor: object) -> str:
    """锚点依据哈希：**优先** ``final_result.content_fingerprint``，缺失回退规范 JSON SHA-256。

    - 命中指纹 → 原样返回指纹字符串（来源可读、与账本/锚点同形）；
    - 缺失指纹 → ``"sha256:" + sha256(canonical_json(anchor_canonical_payload))``
      （前缀显式区分「指纹」与「回退哈希」，避免两类值碰撞）；
    - **永不使用 mtime / updated_at**（spec §七.3 / CONTRACT §4）。
    """
    fingerprint = anchor_content_fingerprint(anchor)
    if fingerprint is not None:
        return fingerprint
    payload = anchor_canonical_payload(anchor)
    return "sha256:" + sha256_hex(canonical_json(payload))


# ---- basis_key 规范化 -----------------------------------------------------------


def basis_fields_for(
    *,
    ref: str,
    anchor_status: str,
    projected_status: str,
    evidence_state: str,
    reason_code: str,
    anchor_hash: str,
    policy_version: str,
) -> Dict[str, str]:
    """按 CONTRACT 顺序组出 basis 七字段（供 ``basis_key`` 使用）。"""
    return {
        "ref": ref,
        "anchor_status": anchor_status,
        "projected_status": projected_status,
        "evidence_state": evidence_state,
        "reason_code": reason_code,
        "anchor_hash": anchor_hash,
        "policy_version": policy_version,
    }


def basis_key(fields: Mapping[str, object]) -> str:
    """计算 ``basis_key = "b7:" + sha256(canonical_json(七字段))``。

    Args:
        fields: 至少含 ``BASIS_FIELDS`` 七键的映射；取值必须为非空字符串
            （``anchor_hash`` 可为空串，表示来源未提供内容身份）。额外键忽略
            （向前兼容：未来加字段必须改 ``BASIS_FIELDS`` 并递增
            ``B7_POLICY_VERSION``）。

    Returns:
        ``b7:<64 hex>``。

    Raises:
        ValueError: 缺字段 / 字段非字符串 / ``ref``、``anchor_status``、
            ``projected_status``、``evidence_state``、``reason_code``、
            ``policy_version`` 为空。
    """
    if not isinstance(fields, Mapping):
        raise ValueError("basis 字段必须为 Mapping")
    payload: Dict[str, str] = {}
    for name in BASIS_FIELDS:
        if name not in fields:
            raise ValueError(f"basis 字段缺失：{name}")
        value = fields[name]
        if not isinstance(value, str):
            raise ValueError(f"basis 字段 {name} 必须为字符串，实得 {type(value).__name__}")
        if name != "anchor_hash" and not value:
            raise ValueError(f"basis 字段 {name} 不得为空")
        payload[name] = value
    return B7_BASIS_PREFIX + sha256_hex(canonical_json(payload))


def is_basis_key(value: object) -> bool:
    """是否为合法 ``b7:<64 hex>`` 依据键（供读模型/审查做形状校验）。"""
    return isinstance(value, str) and bool(_BASIS_KEY_RE.match(value))


def render_basis_marker(basis: str) -> str:
    """返回 rationale 内嵌标记 ``[b7:<basis_key>]``（CONTRACT §4）。"""
    if not is_basis_key(basis):
        raise ValueError(f"basis_key 形状非法：{basis!r}（应为 b7:<64 hex>）")
    return f"[{basis}]"


def extract_basis_key(text: object) -> Optional[str]:
    """从任意文本（典型为账本 ``rationale``）提取首个 ``[b7:<basis_key>]``。"""
    if not isinstance(text, str):
        return None
    match = _BASIS_MARKER_RE.search(text)
    return match.group(1) if match else None


# ---- 证据判定（四值） -----------------------------------------------------------


class EvidenceAssessment(TypedDict):
    """单个 ref 的证据判定（四值 + 投影 + mask 分解）。"""

    evidence_state: str
    reason_code: str
    projected_status: str
    claim: str  # 锚点一致性声明；无声明时为空串
    support_mask: int
    evidence_mask: int  # source 0/1 的 6 位（真正参与语义的部分）
    gn004_mask: int  # source 2 的 3 位（存储保留、**被语义忽略**，G1-C）
    self_annotation: bool  # 9 bit 布局内无自注记位；**恒 False**（保留字段供旧调用方）
    support: bool
    contradiction: bool
    has_evidence: bool


def assess_evidence(anchor_status: str, support_mask: int) -> EvidenceAssessment:
    """把「锚点声明 + 9 bit 证据掩码」映射为四值证据态（W4 语义唯一入口）。

    位布局（CONTRACT §2 冻结，``bit = source_index * 3 + status_index``）：

    | 位 | 来源 | 状态 |
    |---|---|---|
    | 0/1/2 | 人类裁决 | 已闭合 / 未闭合 / 当前不可判定 |
    | 3/4/5 | 规则引擎 | 已闭合 / 未闭合 / 当前不可判定 |
    | 6/7/8 | GN-004 | 已闭合 / 未闭合 / 当前不可判定（**G1-C：存储但忽略**） |

    判定序（**先保守、后肯定**）：

    1. 锚点状态为 ``当前不可判定`` → ``NO_CLAIM`` / ``R-NO-CLAIM``（无一致性声明；
       证据再多也不改判定，也不得显示为「一致」）；
    2. **只取 source 0/1 的 6 位**（``SUPPORT_MASK_EVIDENCE_BITS``）；source 2
       （GN-004）位**一律忽略**——不支撑、也不矛盾（G1-C）；
    3. 与 ``anchor_status`` **同 status_index** 的 source 0/1 位任一置位 → ``support``；
    4. 与 ``anchor_status`` **不同 status_index** 的 source 0/1 位任一置位 →
       ``contradiction``（**矛盾优先**：正反证据并存时报矛盾，不得报绿）；
    5. ``contradiction`` → ``CONTRADICTED``；``support`` → ``SUPPORTED``；
       否则 → ``UNVERIFIED``（**有声明无证据**，不得静默变「一致」）。

    ``has_evidence`` = ``support or contradiction``（即「存在对账可用的治理证据」）；
    ``self_annotation`` 恒 ``False``：9 bit 布局里没有自注记位（U2 自身 ``状态_标注``
    不满足肯定裁决谓词，根本不进入 mask），字段保留只为旧调用方兼容。

    ``projected_status`` 在 ``SUPPORTED`` 时 = 锚点声明本身，其余一律
    ``当前不可判定``（「无可信投影」）。

    Raises:
        ValueError: ``anchor_status`` 非三值枚举，或 ``support_mask`` 不是
            [0, ``SUPPORT_MASK_MAX``] 内的整数。
    """
    if anchor_status not in CLOSURE_STATUSES:
        raise ValueError(
            f"锚点状态非法（非三值枚举）：{anchor_status!r}（应为 "
            f"{' / '.join(CLOSURE_STATUSES)} 之一）"
        )
    if isinstance(support_mask, bool) or not isinstance(support_mask, int):
        raise ValueError(f"support_mask 必须为整数，实得 {type(support_mask).__name__}")
    if support_mask < 0 or support_mask > SUPPORT_MASK_MAX:
        raise ValueError(
            f"support_mask 越界：{support_mask}（合法范围 0..{SUPPORT_MASK_MAX}，9 bit）"
        )

    claim = "" if anchor_status == CLOSURE_UNDECIDED else anchor_status
    evidence_mask = support_mask & SUPPORT_MASK_EVIDENCE_BITS
    gn004_mask = support_mask & SUPPORT_MASK_GN004_BITS

    support = False
    contradiction = False
    if claim:
        support_bits = mask_for_evidence(claim)
        support = bool(evidence_mask & support_bits)
        contradiction = bool(evidence_mask & ~support_bits)

    has_evidence = support or contradiction

    if not claim:
        state = EVIDENCE_NO_CLAIM
    elif contradiction:
        state = EVIDENCE_CONTRADICTED
    elif support:
        state = EVIDENCE_SUPPORTED
    else:
        state = EVIDENCE_UNVERIFIED

    return EvidenceAssessment(
        evidence_state=state,
        reason_code=EVIDENCE_TO_REASON[state],
        projected_status=anchor_status if state == EVIDENCE_SUPPORTED else CLOSURE_UNDECIDED,
        claim=claim,
        support_mask=support_mask,
        evidence_mask=evidence_mask,
        gn004_mask=gn004_mask,
        self_annotation=False,
        support=support,
        contradiction=contradiction,
        has_evidence=has_evidence,
    )


# ---- span 读写模型 --------------------------------------------------------------


class AnnotationSpan(TypedDict):
    """注记区间（与 W2 ``annotation_span`` 表同形，CONTRACT §2）。

    - ``basis_key``：区间身份（W2 表主键；亦作 ``annotation_span_id``）；
    - ``ref``：所属锚点引用；
    - ``opened_at`` / ``closed_at``：区间开/闭时间（ISO-8601 含时区）；
    - ``count_ledger``：该区间**已落账**注记条数（历史区间 = 538/540/542 等）；
    - ``count_observed``：区间内**观测趟数**（off-ledger，不进账本）；
    - ``evidence_state`` / ``reason_code``：区间依据的四值态；
    - ``first_event_id`` / ``close_event_id``：首条注记 / 解除事件 id；
    - ``open``：是否开放（False = 已解除，不再追加）。
    """

    basis_key: str
    ref: str
    opened_at: str
    closed_at: Optional[str]
    count_ledger: int
    count_observed: int
    evidence_state: str
    reason_code: str
    first_event_id: Optional[str]
    close_event_id: Optional[str]
    open: bool


def _now_iso(now: Optional[object] = None) -> str:
    if now is None:
        return datetime.now().astimezone().isoformat()
    if isinstance(now, str):
        return now
    raise ValueError("now 必须为 None 或 ISO-8601 字符串")


def new_span(
    *,
    basis_key: str,
    ref: str,
    evidence_state: str,
    reason_code: str,
    count_ledger: int = 0,
    count_observed: int = 0,
    first_event_id: Optional[str] = None,
    opened_at: Optional[object] = None,
) -> AnnotationSpan:
    """构造一条**开放** span（未落账/刚落账均可）。

    Raises:
        ValueError: basis 形状非法 / ref 为空 / 四值非法 / 计数为负。
    """
    if not is_basis_key(basis_key):
        raise ValueError(f"basis_key 形状非法：{basis_key!r}（应为 b7:<64 hex>）")
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError("ref 必须为非空字符串")
    if evidence_state not in EVIDENCE_STATES:
        raise ValueError(f"evidence_state 非法：{evidence_state!r}（四值之一）")
    if EVIDENCE_TO_REASON[evidence_state] != reason_code:
        raise ValueError(
            f"reason_code 与 evidence_state 不匹配：{reason_code!r} vs {evidence_state!r}"
        )
    if not isinstance(count_ledger, int) or count_ledger < 0:
        raise ValueError("count_ledger 必须为非负整数")
    if not isinstance(count_observed, int) or count_observed < 0:
        raise ValueError("count_observed 必须为非负整数")
    return AnnotationSpan(
        basis_key=basis_key,
        ref=ref,
        opened_at=_now_iso(opened_at),
        closed_at=None,
        count_ledger=count_ledger,
        count_observed=count_observed,
        evidence_state=evidence_state,
        reason_code=reason_code,
        first_event_id=first_event_id,
        close_event_id=None,
        open=True,
    )


def observe_span(span: AnnotationSpan, n: int = 1) -> AnnotationSpan:
    """区间观测 +1（off-ledger）：只增 ``count_observed``，不触账本。

    就地把 ``span`` 更新后返回同一对象（调用方通常持有 span 表）。

    Raises:
        ValueError: ``n`` 非正整数，或区间已解除（解除区间不得继续观测）。
    """
    if not isinstance(n, int) or n <= 0:
        raise ValueError("n 必须为正整数")
    if not span.get("open"):
        raise ValueError("已解除（open=False）的区间不得继续观测")
    span["count_observed"] = int(span.get("count_observed", 0)) + n
    return span


def close_span(
    span: AnnotationSpan,
    *,
    close_event_id: Optional[str] = None,
    closed_at: Optional[object] = None,
) -> AnnotationSpan:
    """解除区间：``open=False`` + ``closed_at`` + ``close_event_id``（就地更新后返回）。"""
    if not span.get("open"):
        return span
    span["open"] = False
    span["closed_at"] = _now_iso(closed_at)
    span["close_event_id"] = close_event_id
    return span


def span_to_row(span: AnnotationSpan) -> Dict[str, object]:
    """span → W2 ``annotation_span`` 行（``open`` 落库为 0/1）。"""
    row = dict(span)
    row["open"] = 1 if span.get("open") else 0
    return row


def span_from_row(row: Mapping[str, object]) -> AnnotationSpan:
    """W2 ``annotation_span`` 行 → span（``open`` 0/1 还原为 bool）。"""
    if not isinstance(row, Mapping):
        raise ValueError("span 行必须为 Mapping")
    return AnnotationSpan(
        basis_key=str(row.get("basis_key") or ""),
        ref=str(row.get("ref") or ""),
        opened_at=str(row.get("opened_at") or ""),
        closed_at=(str(row["closed_at"]) if row.get("closed_at") else None),
        count_ledger=int(row.get("count_ledger") or 0),
        count_observed=int(row.get("count_observed") or 0),
        evidence_state=str(row.get("evidence_state") or ""),
        reason_code=str(row.get("reason_code") or ""),
        first_event_id=(str(row["first_event_id"]) if row.get("first_event_id") else None),
        close_event_id=(str(row["close_event_id"]) if row.get("close_event_id") else None),
        open=bool(int(row.get("open") or 0)),
    )


# ---- 历史 span 只读构建（W4-01） ------------------------------------------------


def is_b7_annotation_event(event: Mapping[str, object]) -> bool:
    """是否为 B7 自身的历史注记事件（只读识别，不解释其他事件类型）。

    识别口径（两者取一）：① ``rationale`` 内嵌 ``[b7:<basis_key>]`` 标记；②
    历史形态（``状态_标注`` + ``锚点变更检测…`` 短语 + ``（B7 三方对账）`` 括注）。
    """
    if not isinstance(event, Mapping):
        return False
    rationale = event.get("rationale")
    if extract_basis_key(rationale) is not None:
        return True
    text = rationale if isinstance(rationale, str) else ""
    return (
        str(event.get("event_type") or "") == "状态_标注"
        and B7_LEGACY_ANNOTATION_PHRASE in text
        and B7_LEGACY_ANNOTATION_TAG in text
    )


def history_basis_of(
    ref: str,
    anchor: Mapping[str, Any],
    *,
    policy_version: str = B7_POLICY_VERSION,
    support_mask: int = 0,
) -> Dict[str, str]:
    """历史区间的依据（离线、只读重建）：当前锚点态 + 给定证据位（缺省 0 = 无证据）。

    > **诚实边界**：历史注记的 rationale 是**同一个字符串**（每 ref 538–542 条完全
    > 同义），历史上没有记录 basis；本函数给出的是「按现行语义对**当前锚点态 + U1-only
    > 无证据**重建的依据」。它不改写历史、不追加折叠声明，只用于只读 span 报告
    > （spec §3.2 / R15）。
    """
    status = anchor_status_of(anchor)
    assessment = assess_evidence(status, support_mask)
    return basis_fields_for(
        ref=ref,
        anchor_status=status,
        projected_status=assessment["projected_status"],
        evidence_state=assessment["evidence_state"],
        reason_code=assessment["reason_code"],
        anchor_hash=anchor_basis_hash(anchor),
        policy_version=policy_version,
    )


def build_history_spans(
    events: Iterable[Mapping[str, object]],
    anchors: Mapping[str, Mapping[str, Any]],
    *,
    policy_version: str = B7_POLICY_VERSION,
    refs: Optional[Iterable[str]] = None,
) -> List[AnnotationSpan]:
    """把历史 B7 注记**只读**折成 span 列表（同 basis 区间合并；每 ref 仅末区间开放）。

    规则：
    - 按 ``(ref, basis_key)`` 分组，保持首次出现顺序；``count_ledger`` = 组内事件数，
      ``count_observed = 0``（历史观测趟数未落账，不可伪造）；
    - ``opened_at`` = 组内首条 ``timestamp``，``first_event_id`` = 组内首条 ``id``；
    - **每 ref 仅最后一个区间 ``open=True``**，更早区间以「组内末条 timestamp」闭合、
      ``close_event_id=None``（历史上没有解除事件，不伪造）；
    - 事件含 ``[b7:<basis_key>]`` 标记 → 用该 basis；无标记（历史形态）→ 以
      ``history_basis_of`` 重建（需要 ``anchors[ref]``）。

    Args:
        events: 已解析的账本事件序列（append 顺序）。
        anchors: ``ref -> 锚点文档``（只读）；某 ref 无锚点且无标记时跳过该组
            （无法确定依据，不猜）。
        policy_version: 策略版本（入 basis）。
        refs: 限定 ref 范围；缺省不限。

    Returns:
        按 ``ref`` 分组后的 span 列表（每 ref 一个或多个区间，末区间开放）。

    Raises:
        ValueError: ``anchors`` 非 Mapping，或某 ref 的锚点状态非法。
    """
    if not isinstance(anchors, Mapping):
        raise ValueError("anchors 必须为 Mapping（ref -> 锚点文档）")
    wanted = set(refs) if refs is not None else None

    # (ref) -> [(basis_key, first_ts, first_id, last_ts, count)]，保持首次出现顺序
    groups: Dict[str, List[Dict[str, object]]] = {}
    order: List[str] = []

    for event in events:
        if not isinstance(event, Mapping) or not is_b7_annotation_event(event):
            continue
        ref = str(event.get("checkpoint_ref") or "")
        if not ref or (wanted is not None and ref not in wanted):
            continue
        basis = extract_basis_key(event.get("rationale"))
        if basis is None:
            anchor = anchors.get(ref)
            if not isinstance(anchor, Mapping):
                continue
            basis = basis_key(history_basis_of(ref, anchor, policy_version=policy_version))
        ts = str(event.get("timestamp") or "")
        event_id = str(event.get("id") or "")
        if ref not in groups:
            groups[ref] = []
            order.append(ref)
        bucket = groups[ref]
        if bucket and bucket[-1]["basis_key"] == basis:
            bucket[-1]["last_ts"] = ts
            bucket[-1]["count"] = int(bucket[-1]["count"]) + 1
        else:
            bucket.append(
                {
                    "basis_key": basis,
                    "first_ts": ts,
                    "first_id": event_id,
                    "last_ts": ts,
                    "count": 1,
                }
            )

    spans: List[AnnotationSpan] = []
    for ref in order:
        bucket = groups[ref]
        anchor = anchors.get(ref)
        for index, item in enumerate(bucket):
            basis = str(item["basis_key"])
            if isinstance(anchor, Mapping):
                assessment = assess_evidence(anchor_status_of(anchor), 0)
                state, reason = assessment["evidence_state"], assessment["reason_code"]
            else:
                state, reason = EVIDENCE_UNVERIFIED, REASON_UNVERIFIED
            span = new_span(
                basis_key=basis,
                ref=ref,
                evidence_state=state,
                reason_code=reason,
                count_ledger=int(item["count"]),
                count_observed=0,
                first_event_id=str(item["first_id"]) or None,
                opened_at=str(item["first_ts"]),
            )
            if index < len(bucket) - 1:
                span["open"] = False
                span["closed_at"] = str(item["last_ts"])
            spans.append(span)
    return spans
