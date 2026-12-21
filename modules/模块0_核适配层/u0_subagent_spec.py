# -*- coding: utf-8 -*-
"""U0 桥侧子会话四轴语义模型（SubagentSpec）——f14 SB1 / E53。

变更文档：.trae/documents/20261001_模块0_子会话四轴语义模型.md
依据：plans/01 §1（核心洞见）/§2（四轴）/§2.3（封闭枚举 + unknown 显式）/§2.4（元规则）
      /§2.5（信封最小化）/§9（遗留迁移表）/§11（元规则自证三断言）；spec §四 I10/I11/I12 + M1/M2/M3；
      §五 IV2；契约 = public/config_template/subagent_role_registry.schema.json（SB0① 冻结，**只读消费**）。

定位（本模块是「以注册表为唯一真相源」的四轴语义模型在桥侧的**唯一落点**）：
- 四个正交维度：origin（谁派生）/ role（干什么）/ authority（权限位势）/ depth（第几层）；
- **封闭枚举**：三轴取值必须来自注册表；非法值 **fail-loud**（写路径抛 SubagentSpecError）；
- **unknown 是一等值且语义真空**：中性视觉、无治理权限、必须显式「未知」标记，禁止冒充已知类别；
- **meta 派生**：displayName / visualMark 由 role×authority 查表得出（注册表 role_entry）；
- **四层访问口**（元规则作用域）：呈现（derive_meta）/ 门控（is_legal_combination）/ 审计（audit_record）/ 聚合（aggregate_key）；
- **元规则**：新增一类子会话 = ①注册表登记 role ②桥侧登记 spawn 触发 ③身份契约硬清单同步；
  **新增 role 时判定代码 diff 必须为空**（一切判定 = 查本模型 `roles` 数据）。

信封最小化（M1/M3，plans/01 §2.5）：四轴 / meta / depth **不内联进事件信封**；消费端查表/投影得出
（O(1)，注册表为静态小表 **启动期一次加载**，运行期零 I/O）。`to_legacy_wire` 只投影「不可派生」字段（name/kind）。

双轨纪律（plans/01 §九）：**写路径 fail-loud**（`build_spec` 非法值抛错）；**读路径降级**
（`safe_resolve` 对遗留/畸形数据降级为 `unknown` 显式标记 + readOnly，绝不硬失败、绝不冒充）。

IV6 状态主权：本模型是**纯值对象**（无任何写主状态 API）——子会话只提交产出，不提供直写主状态的口子。
"""

import json
import os
from typing import Any, Dict, List, Optional, Set, Tuple

__all__ = [
    "SubagentSpecError",
    "SubagentModel",
    "DEFAULT_MODEL",
    "DEFAULT_ROLES",
    "DEFAULT_COMBOS",
    "DEFAULT_AUTHORITIES",
    "DEFAULT_ORIGINS",
    "DEFAULT_ROLES_WITH_FEDERATION",
    "DEFAULT_COMBOS_WITH_FEDERATION",
    "DEFAULT_AUTHORITIES_WITH_FEDERATED",
    "build_spec",
    "derive_meta",
    "authority_route",
    "is_read_only_authority",
    "resolve_legacy_kind",
    "legacy_kind_for",
    "resolve_origin",
    "resolve_identity",
    "safe_resolve",
    "ownership_ok",
    "to_legacy_wire",
]

# ---------------------------------------------------------------------------
# 契约加载（唯一真相源；启动期一次加载 → 运行期 O(1) 查表、零 I/O）
# ---------------------------------------------------------------------------

_CONTRACT_REL = os.path.join("public", "config_template", "subagent_role_registry.schema.json")


def _contract_path() -> str:
    # modules/模块0_核适配层/u0_subagent_spec.py -> 工程根
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(here))
    return os.path.join(root, _CONTRACT_REL)


def _load_contract(path: Optional[str] = None) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[str], List[str]]:
    p = path or _contract_path()
    try:
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as e:  # noqa: BLE001 —— 启动期 fail-loud：契约缺失/畸形不得静默
        raise SubagentSpecError("子会话角色注册表契约不可读/不可解析：%s -> %s" % (p, e))
    try:
        defaults = doc["properties"]["defaults"]["properties"]
        roles = defaults["roles"]["default"]
        combos = defaults["legalCombinations"]["default"]
        authorities = doc["definitions"]["authority"]["enum"]
        origins = doc["definitions"]["origin"]["enum"]
    except (KeyError, TypeError) as e:
        raise SubagentSpecError("子会话角色注册表契约结构不符合预期：%s" % (e,))
    return roles, combos, authorities, origins


class SubagentSpecError(ValueError):
    """非法四轴取值 / 未登记组合 / 越权组合 / 契约不可用 —— fail-loud（禁止静默兜底）。"""


DEFAULT_ROLES: Dict[str, Dict[str, Any]] = {}
DEFAULT_COMBOS: List[Dict[str, Any]] = []
DEFAULT_AUTHORITIES: List[str] = []
DEFAULT_ORIGINS: List[str] = []


# ---------------------------------------------------------------------------
# 遗留迁移表（plans/01 §9 的唯一落点；判定改查此表，name 仅作 displayName）
# ---------------------------------------------------------------------------

# kind → (origin, role, authority)
LEGACY_KIND_TO_AXES: Dict[str, Tuple[str, str, str]] = {
    "task": ("subagent", "worker", "none"),
    "governance": ("governance", "governor", "advisory"),
    "authority": ("governance", "authorizer", "contract-writer"),
    "independent": ("governance", "reviewer", "adjudicative"),
    "unknown": ("unknown", "unknown", "unknown"),
}

# source（旧混轴字段）→ origin
SOURCE_TO_ORIGIN: Dict[str, str] = {
    "user": "user",
    "delegation": "subagent",
    "governance": "governance",
    "channel": "channel",
    "test-bridge": "internal",
}

# governance_type → (origin, role, authority)（遗留身份适配；非治理链判定）
_GOV_TYPE_TO_AXES: Dict[str, Tuple[str, str, str]] = {
    "homura": ("governance", "governor", "advisory"),
    "gn004": ("governance", "reviewer", "advisory"),
    "geass": ("governance", "authorizer", "contract-writer"),
}

# role → 默认 legacy kind（往返稳定；新 role 不在表内时按角色族回退）
_ROLE_TO_KIND: Dict[str, str] = {
    "governor": "governance",
    "reviewer": "independent",
    "authorizer": "authority",
    "worker": "task",
    "explorer": "task",
    "recorder": "review",
    "unknown": "unknown",
}

# authority → 门控默认路由等级（0 local / 1 escalate_one / 2 escalate_root）
_AUTHORITY_LEVEL: Dict[str, int] = {
    "none": 0,
    "read": 0,
    "advisory": 1,
    "adjudicative": 2,
    "contract-writer": 2,
    "unknown": 0,
}


def _normalize_agent_key(value: Any) -> str:
    """治理名/类型归一：小写、去非字母数字（'GN-004'→'gn004'）。"""
    if not isinstance(value, str):
        return ""
    return "".join(ch for ch in value.strip().lower() if ch.isalnum())


class SubagentModel:
    """四轴语义模型（纯值对象 + 查表判定；无状态写入 API —— IV6 状态主权）。

    构造参数全部为**数据**（roles / legal_combinations / authorities / origins）——
    新增 role / authority 只传数据，判定函数体不变（元规则自证断言1）。
    """

    def __init__(self, roles: Dict[str, Dict[str, Any]],
                 legal_combinations: List[Dict[str, Any]],
                 authorities: List[str], origins: List[str]) -> None:
        self.roles = dict(roles)
        self.authorities: Set[str] = set(authorities)
        self.origins: Set[str] = set(origins)
        self.legal: Set[Tuple[str, str, str]] = {
            (c.get("origin"), c.get("role"), c.get("authority")) for c in legal_combinations
        }
        self.validate()

    # ---- 启动期封闭性校验（fail-loud） ----

    def validate(self) -> None:
        if "unknown" not in self.roles:
            raise SubagentSpecError("注册表缺失 unknown role（unknown 必须为一等值）")
        if "unknown" not in self.authorities:
            raise SubagentSpecError("authority 枚举缺失 unknown（unknown 必须为一等值）")
        for role, entry in self.roles.items():
            if not isinstance(entry, dict):
                raise SubagentSpecError("role %r 的注册项非对象" % role)
            for f in ("visualMark", "defaultAuthority", "allowedOrigins"):
                if f not in entry:
                    raise SubagentSpecError("role %r 缺少必填字段 %s" % (role, f))
            if entry["defaultAuthority"] not in self.authorities:
                raise SubagentSpecError("role %r 的 defaultAuthority=%r 不在 authority 枚举内"
                                        % (role, entry["defaultAuthority"]))
            for o in entry["allowedOrigins"]:
                if o not in self.origins:
                    raise SubagentSpecError("role %r 的 allowedOrigins 含非法 origin %r" % (role, o))
        for (origin, role, authority) in self.legal:
            if role not in self.roles:
                raise SubagentSpecError("合法组合矩阵引用了未登记 role：%r" % (role,))
            if authority not in self.authorities:
                raise SubagentSpecError("合法组合矩阵引用了未登记 authority：%r" % (authority,))
            if origin not in self.origins:
                raise SubagentSpecError("合法组合矩阵引用了未登记 origin：%r" % (origin,))

    # ---- 轴封闭性 ----

    def is_known_role(self, role: Any) -> bool:
        return isinstance(role, str) and role in self.roles

    def is_known_origin(self, origin: Any) -> bool:
        return isinstance(origin, str) and origin in self.origins

    def is_known_authority(self, authority: Any) -> bool:
        return isinstance(authority, str) and authority in self.authorities

    def is_legal_combination(self, origin: Any, role: Any, authority: Any) -> bool:
        """门控层：合法组合矩阵求值（放行/拒绝）。

        unknown 为语义真空——凡涉及 unknown 的组合属于「可被接收登记」的降级态，
        不适用合法组合矩阵（但仍是合法的一等值，不是 fail-loud）。
        """
        if role == "unknown" or authority == "unknown" or origin == "unknown":
            return True
        return (origin, role, authority) in self.legal

    def gateway_admits(self, origin: Any, role: Any, authority: Any) -> bool:
        """门控闸门：三轴均已知且组合合法方才放行；否则拒绝（由调用方降级或 fail-loud）。"""
        return (self.is_known_origin(origin) and self.is_known_role(role)
                and self.is_known_authority(authority)
                and self.is_legal_combination(origin, role, authority))

    # ---- 四层访问口 ----

    def derive_meta(self, role: str, authority: str) -> Dict[str, str]:
        """呈现层：role×authority 查表派生 {displayName, visualMark}。"""
        if not self.is_known_role(role):
            raise SubagentSpecError("derive_meta: 未登记 role=%r" % (role,))
        entry = self.roles[role]
        mark = entry["visualMark"]
        if role == "unknown":  # 语义真空：中性标记，禁止冒充已知类别
            return {"displayName": "未知子会话", "visualMark": mark}
        if self.is_known_authority(authority) and authority != entry.get("defaultAuthority"):
            return {"displayName": "%s·%s" % (role, authority), "visualMark": mark}
        return {"displayName": role, "visualMark": mark}

    def authority_route(self, authority: str) -> str:
        """门控层：authority → 默认请示路由（none/read⇒local、advisory⇒escalate_one、
        adjudicative/contract-writer⇒escalate_root；unknown⇒local 不升级到治理链）。
        仅定**默认**，不构成禁止（覆盖序见 plans/01 §6.1.1；路由引擎归 E58）。"""
        level = _AUTHORITY_LEVEL.get(authority, 0)
        if level >= 2:
            return "escalate_root"
        if level == 1:
            return "escalate_one"
        return "local"

    def is_read_only_authority(self, authority: str) -> bool:
        """unknown / none / read = 无写权（治理写权仅在 advisory 以上）。"""
        return authority in ("unknown", "none", "read")

    def audit_record(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """审计层：审计投影（四轴 + depth 全部来自注册表派生，无 name 判类）。"""
        return {
            "sessionId": spec.get("id"),
            "origin": spec.get("origin"),
            "role": spec.get("role"),
            "authority": spec.get("authority"),
            "depth": spec.get("depth"),
        }

    def aggregate_key(self, spec: Dict[str, Any]) -> str:
        """聚合层：按 role 聚合的桶键（N 路 M 层按 role 计数）。"""
        return spec.get("role") or "unknown"

    # ---- 写路径（fail-loud） ----

    def build_spec(self, id: str, parent_id: Optional[str], origin: str, role: str,
                   authority: str, depth: Optional[int] = None) -> Dict[str, Any]:
        """构造子会话身份规格；非法值/未登记/越权组合一律 fail-loud。"""
        if not isinstance(id, str) or not id:
            raise SubagentSpecError("build_spec: id 必须为非空字符串（实际=%r）" % (id,))
        if parent_id is not None and not isinstance(parent_id, str):
            raise SubagentSpecError("build_spec: parentId 必须为字符串或 None（实际=%r）" % (parent_id,))
        if not self.is_known_origin(origin):
            raise SubagentSpecError("build_spec: 非法 origin=%r（不在注册表闭合枚举内）" % (origin,))
        if not self.is_known_role(role):
            raise SubagentSpecError("build_spec: 非法 role=%r（不在注册表闭合枚举内）" % (role,))
        if not self.is_known_authority(authority):
            raise SubagentSpecError("build_spec: 非法 authority=%r（不在注册表闭合枚举内）" % (authority,))
        if not self.is_legal_combination(origin, role, authority):
            raise SubagentSpecError(
                "build_spec: 未登记/越权组合 (origin=%r, role=%r, authority=%r)" % (origin, role, authority))
        derived_depth = depth if isinstance(depth, int) and depth >= 0 else (0 if parent_id is None else 1)
        return {
            "id": id,
            "parentId": parent_id,
            "depth": derived_depth,
            "origin": origin,
            "role": role,
            "authority": authority,
            "meta": self.derive_meta(role, authority),
        }

    # ---- 读路径（降级：unknown 显式标记；绝不硬失败、绝不冒充） ----

    def safe_resolve(self, record: Any) -> Dict[str, Any]:
        """从遗留/半结构化记录中解析四轴；对非法/畸形输入 **降级为只读 + 局部 unknown**，
        不得全局崩溃，不得冒充已知类别（I11）。永不抛异常。"""
        degraded = False
        data: Dict[str, Any] = record if isinstance(record, dict) else {}
        if not isinstance(record, dict):
            degraded = True

        try:
            origin, role, authority = self._axes_from_record(data)
        except Exception:  # noqa: BLE001 —— 任何解析异常 = 降级，不扩散
            origin, role, authority = "unknown", "unknown", "unknown"
            degraded = True

        if not (self.is_known_origin(origin) and self.is_known_role(role) and self.is_known_authority(authority)):
            origin, role, authority = "unknown", "unknown", "unknown"
            degraded = True
        if not self.is_legal_combination(origin, role, authority):
            origin, role, authority = "unknown", "unknown", "unknown"
            degraded = True

        sid = data.get("id")
        if not isinstance(sid, str) or not sid:
            sid = ""
            degraded = True

        parent_raw = data.get("parentId", data.get("parent_session_id"))
        if parent_raw is None:
            parent_id: Optional[str] = None
        elif isinstance(parent_raw, str) and parent_raw.strip():
            parent_id = parent_raw
        else:
            parent_id = None
            degraded = True  # 畸形 parentId：显式降级（不得静默挂根）

        if role == "unknown" or authority == "unknown" or origin == "unknown":
            degraded = True

        name = data.get("name")
        meta = self.derive_meta(role, authority)
        if isinstance(name, str) and name:
            meta = dict(meta)
            meta["displayName"] = name

        return {
            "id": sid,
            "parentId": parent_id,
            "depth": data.get("depth") if isinstance(data.get("depth"), int) else (0 if parent_id is None else 1),
            "origin": origin,
            "role": role,
            "authority": authority,
            "meta": meta,
            "readOnly": bool(degraded),
            "degraded": bool(degraded),
        }

    def _axes_from_record(self, data: Dict[str, Any]) -> Tuple[Any, Any, Any]:
        # 优先级：显式四轴 > governance_type 查表 > legacy kind 查表 > unknown
        if data.get("role") or data.get("authority"):
            return (data.get("origin", "unknown"), data.get("role", "unknown"), data.get("authority", "unknown"))
        gov = _normalize_agent_key(data.get("governance_type", data.get("governanceType")))
        if gov in _GOV_TYPE_TO_AXES:
            return _GOV_TYPE_TO_AXES[gov]
        kind = data.get("kind")
        if isinstance(kind, str) and kind in LEGACY_KIND_TO_AXES:
            return LEGACY_KIND_TO_AXES[kind]
        return "unknown", "unknown", "unknown"

    # ---- IV2 归属唯一 ----

    def ownership_ok(self, spec: Any) -> Tuple[bool, List[str]]:
        """IV2 归属唯一：四轴非空且合法（unknown = 未归属态，不构成唯一归属）。"""
        reasons: List[str] = []
        if not isinstance(spec, dict):
            return False, ["spec 非对象"]
        sid = spec.get("id")
        if not isinstance(sid, str) or not sid:
            reasons.append("id 为空")
        if "parentId" not in spec:
            reasons.append("parentId 键缺失")
        for axis, known in (("origin", self.origins), ("role", set(self.roles)),
                            ("authority", self.authorities)):
            v = spec.get(axis)
            if not isinstance(v, str) or not v:
                reasons.append("%s 为空" % axis)
            elif v not in known:
                reasons.append("%s 非法:%r" % (axis, v))
            elif v == "unknown":
                reasons.append("%s 未归属(unknown)" % axis)
        return (len(reasons) == 0), reasons

    # ---- 信封最小化：legacy 投影（只含不可派生字段） ----

    def to_legacy_wire(self, spec: Dict[str, Any], name: Optional[str] = None) -> Dict[str, str]:
        """投影回既有线上信封形态 {name, kind}（四轴/meta **不内联**，消费端查表）。"""
        display = name or (spec.get("meta") or {}).get("displayName") or ""
        return {"name": display, "kind": legacy_kind_for(spec.get("origin"), spec.get("role"), spec.get("authority"))}


# ---------------------------------------------------------------------------
# 模块级默认模型（启动期一次加载）
# ---------------------------------------------------------------------------

DEFAULT_ROLES, DEFAULT_COMBOS, DEFAULT_AUTHORITIES, DEFAULT_ORIGINS = _load_contract()
DEFAULT_MODEL = SubagentModel(DEFAULT_ROLES, DEFAULT_COMBOS, DEFAULT_AUTHORITIES, DEFAULT_ORIGINS)

# I10 抽象隔离演示数据（数据扩展，判定代码零改）
DEFAULT_AUTHORITIES_WITH_FEDERATED: List[str] = list(DEFAULT_AUTHORITIES) + ["federated"]
DEFAULT_ROLES_WITH_FEDERATION: Dict[str, Dict[str, Any]] = dict(DEFAULT_ROLES)
DEFAULT_ROLES_WITH_FEDERATION["federation"] = {
    "visualMark": "mark:federation",
    "defaultAuthority": "federated",
    "allowedOrigins": ["internal"],
    "description": "federation：跨组织联邦子会话（I10 抽象隔离演示 role）。",
}
DEFAULT_COMBOS_WITH_FEDERATION: List[Dict[str, Any]] = list(DEFAULT_COMBOS) + [
    {"origin": "internal", "role": "federation", "authority": "federated"}
]


# ---------------------------------------------------------------------------
# 模块级便捷函数（委托 DEFAULT_MODEL；等价于既有调用形态）
# ---------------------------------------------------------------------------

def build_spec(id: str, parent_id: Optional[str], origin: str, role: str,
               authority: str, depth: Optional[int] = None) -> Dict[str, Any]:
    return DEFAULT_MODEL.build_spec(id, parent_id, origin, role, authority, depth)


def derive_meta(role: str, authority: str) -> Dict[str, str]:
    return DEFAULT_MODEL.derive_meta(role, authority)


def authority_route(authority: str) -> str:
    return DEFAULT_MODEL.authority_route(authority)


def is_read_only_authority(authority: str) -> bool:
    return DEFAULT_MODEL.is_read_only_authority(authority)


def resolve_legacy_kind(kind: Any) -> Tuple[str, str, str]:
    """kind → (origin, role, authority)；未登记 kind = fail-loud。"""
    if not isinstance(kind, str) or kind not in LEGACY_KIND_TO_AXES:
        raise SubagentSpecError("未登记的遗留 kind=%r（fail-loud，禁止静默兜底）" % (kind,))
    return LEGACY_KIND_TO_AXES[kind]


def legacy_kind_for(origin: Any, role: Any, authority: Any) -> str:
    """四轴 → 默认 legacy kind（不触发 fail-loud：未知一律 'unknown'，不冒充）。"""
    for kind, axes in LEGACY_KIND_TO_AXES.items():
        if axes == (origin, role, authority):
            return kind
    return _ROLE_TO_KIND.get(role if isinstance(role, str) else "", "unknown")


def resolve_origin(source: Any) -> str:
    """遗留 source（混轴字段）→ origin；未登记 = fail-loud。"""
    if source in SOURCE_TO_ORIGIN:
        return SOURCE_TO_ORIGIN[source]
    if DEFAULT_MODEL.is_known_origin(source):
        return source
    raise SubagentSpecError("未登记的来源 source=%r（fail-loud）" % (source,))


def resolve_identity(name: Optional[str] = None, governance_type: Optional[str] = None,
                     kind: Optional[str] = None, role: Optional[str] = None,
                     authority: Optional[str] = None, origin: Optional[str] = None) -> Dict[str, Any]:
    """读路径身份解析（容错，永不抛）：显式四轴 > governance_type > legacy kind > unknown。
    `name` **仅作 displayName**，绝不参与 role 判定。"""
    record: Dict[str, Any] = {}
    if name is not None:
        record["name"] = name
    if governance_type is not None:
        record["governance_type"] = governance_type
    if kind is not None:
        record["kind"] = kind
    if role is not None:
        record["role"] = role
    if authority is not None:
        record["authority"] = authority
    if origin is not None:
        record["origin"] = origin
    return DEFAULT_MODEL.safe_resolve(record)


def safe_resolve(record: Any) -> Dict[str, Any]:
    return DEFAULT_MODEL.safe_resolve(record)


def ownership_ok(spec: Any) -> Tuple[bool, List[str]]:
    return DEFAULT_MODEL.ownership_ok(spec)


def to_legacy_wire(spec: Dict[str, Any], name: Optional[str] = None) -> Dict[str, str]:
    return DEFAULT_MODEL.to_legacy_wire(spec, name)
