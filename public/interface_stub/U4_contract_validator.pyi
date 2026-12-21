# U4 契约与校验器——接口存根
# @version 1.0.0
# 契约冻结/版本化（A1）+ 契约/锚点/证据/顺序的 schema 校验（A2/C3/B4/B5）。
# 契约来源：六稿 §4.2 U4 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。

from typing import Literal, Optional, Protocol, TypedDict


class Contract(TypedDict, total=False):
    """契约对象（引用 public/schema/ 下的契约文件）。"""

    contract_id: str
    version: str
    schema_ref: str
    title: str


class Version(TypedDict):
    """语义版本号（对齐 rules-3 §六：MAJOR.MINOR.PATCH + 变更记录）。"""

    major: int
    minor: int
    patch: int
    contract_id: str
    change_log: str


class Action(TypedDict):
    """执行动作（对齐核 permission 三元组，供遵从校验）。"""

    agent: str
    action: str
    resource: str
    effect: Literal["allow", "ask", "deny"]


class Violation(TypedDict):
    """契约违规条目。"""

    rule_ref: str
    message: str
    severity: Literal["阻断", "警示"]


class ComplianceResult:
    """遵从校验结果。"""

    compliant: bool
    verified_version: str
    violations: list[Violation]


class Validator(Protocol):
    """校验器：对单个动作做契约遵从校验，返回违规条目或 None（放行）。"""

    def validate(self, action: Action, contract_ref: str) -> Optional[Violation]:
        ...


class ContractFreezeError(Exception):
    """契约冻结失败（已冻结同名契约/契约字段不满足 schema）。"""


class ContractNotFoundError(Exception):
    """契约引用不存在（contract_ref 无对应冻结版本）。"""


class ComplianceCheckError(Exception):
    """遵从校验执行失败。"""


class ValidatorRegistrationError(Exception):
    """校验器注册失败（重名/不合法）。"""


def freeze_contract(contract: Contract) -> Version:
    """冻结契约并产出语义版本号（契约冻结后变更须走 s0601）。

    Raises:
        ContractFreezeError: 冻结失败。
    """
    ...


def validate_compliance(actions: list[Action], contract_ref: str) -> ComplianceResult:
    """对动作清单做契约遵从校验（含顺序约束校验 C3、闭合判据实体校验 B4、三段交接 schema 校验 B5）。

    Raises:
        ContractNotFoundError: 契约引用不存在。
        ComplianceCheckError: 校验执行失败。
    """
    ...


def register_validator(validator: Validator) -> None:
    """注册契约校验器。

    Raises:
        ValidatorRegistrationError: 注册失败。
    """
    ...
