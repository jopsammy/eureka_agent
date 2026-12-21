"""统一 ClaimRecord（L0-L3）。

provenance 有两个维度，不得合并：
* 来源层：source_layer + record.provenance，表示 claim 从哪条提取路径被读到
  （L0 显式 anchor 块 -> declared；L1 -> structured；L2 -> heuristic；L3 -> llm）。
* 声明生产层：claim_fields["provenance"]（anchor/v1 claim.provenance），表示 claim
  自身如何生产；H-05 legacy 归档 claim 保持 structured。
H-07 消费时不得用 L0 来源覆盖 claim provenance，也不得因两者不同判冲突/无效。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Iterable, Mapping

LAYER_PROVENANCE = {
    "L0": "declared",
    "L1": "structured",
    "L2": "heuristic",
    "L3": "llm",
}
PROPOSAL_LAYERS = frozenset({"L2", "L3"})
NON_PROPOSAL_LAYERS = frozenset({"L0", "L1"})
SUPPORTED = "SUPPORTED"


class ClaimRecordError(ValueError):
    pass


class ProposalInvariantError(ClaimRecordError):
    pass


@dataclass(frozen=True)
class ClaimRecord:
    source_layer: str
    provenance: str
    path: str
    line_or_span: Mapping[str, Any]
    scope: str | None
    claim_fields: Mapping[str, Any]
    confidence: float
    proposal_only: bool
    reasons: tuple[str, ...] = ()
    supported: bool = False

    def __post_init__(self) -> None:
        layer = self.source_layer
        if layer not in LAYER_PROVENANCE:
            raise ClaimRecordError(f"unknown source_layer: {layer!r}")
        expected = LAYER_PROVENANCE[layer]
        if self.provenance != expected:
            raise ClaimRecordError(
                f"source_layer {layer} requires provenance {expected!r}, got {self.provenance!r}"
            )
        if layer in PROPOSAL_LAYERS:
            if not self.proposal_only:
                raise ProposalInvariantError(
                    f"{layer} must be proposal_only=True; it can never directly affect closure"
                )
            if self.supported:
                raise ProposalInvariantError(
                    f"{layer} can never be SUPPORTED; supported must stay False"
                )
        else:
            if self.proposal_only:
                raise ClaimRecordError(f"{layer} must be proposal_only=False")
            if self.supported:
                raise ProposalInvariantError(
                    f"{layer} extraction may be eligible for validation but never declares SUPPORTED"
                )
        if not isinstance(self.confidence, (int, float)) or isinstance(self.confidence, bool):
            raise ClaimRecordError("confidence must be numeric")
        if not 0.0 <= float(self.confidence) <= 1.0:
            raise ClaimRecordError("confidence must be within [0, 1]")
        if not isinstance(self.claim_fields, Mapping):
            raise ClaimRecordError("claim_fields must be a mapping")
        if not isinstance(self.line_or_span, Mapping) or not self.line_or_span:
            raise ClaimRecordError("line_or_span must be a non-empty mapping")
        if not isinstance(self.reasons, tuple) or any(not isinstance(r, str) for r in self.reasons):
            raise ClaimRecordError("reasons must be a tuple of strings")

    @property
    def verdict(self) -> str:
        if self.proposal_only:
            return "PROPOSAL"
        return "DECLARED" if self.source_layer == "L0" else "STRUCTURED"

    @property
    def closure_effect(self) -> str:
        if self.proposal_only:
            return "none_proposal_only"
        return "eligible_pending_validation"

    def with_reasons(self, *extra: str) -> "ClaimRecord":
        merged = tuple(dict.fromkeys((*self.reasons, *(r for r in extra if r))))
        return replace(self, reasons=merged)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_layer": self.source_layer,
            "provenance": self.provenance,
            "path": self.path,
            "line_or_span": dict(self.line_or_span),
            "scope": self.scope,
            "claim_fields": dict(self.claim_fields),
            "confidence": float(self.confidence),
            "proposal_only": bool(self.proposal_only),
            "supported": bool(self.supported),
            "verdict": self.verdict,
            "closure_effect": self.closure_effect,
            "reasons": list(self.reasons),
        }


def assert_layer_provenance(records: Iterable[ClaimRecord]) -> bool:
    for record in records:
        expected = LAYER_PROVENANCE.get(record.source_layer)
        if expected is None or record.provenance != expected:
            raise ClaimRecordError(
                f"{record.path}: layer/provenance mismatch "
                f"({record.source_layer}/{record.provenance})"
            )
    return True


def scan_supported_violations(records: Iterable[ClaimRecord]) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    for record in records:
        if record.source_layer not in PROPOSAL_LAYERS:
            continue
        if record.supported or record.verdict == SUPPORTED or not record.proposal_only:
            violations.append(
                {
                    "path": record.path,
                    "source_layer": record.source_layer,
                    "supported": record.supported,
                    "verdict": record.verdict,
                    "proposal_only": record.proposal_only,
                }
            )
    return violations


def assert_no_supported(records: Iterable[ClaimRecord]) -> bool:
    violations = scan_supported_violations(records)
    if violations:
        raise ProposalInvariantError(
            "L2/L3 produced a SUPPORTED-like record: " + repr(violations[:3])
        )
    return True


def assert_spans(records: Iterable[ClaimRecord], layers: Iterable[str] = ("L2", "L3")) -> bool:
    wanted = set(layers)
    for record in records:
        if record.source_layer not in wanted:
            continue
        start = record.line_or_span.get("start_line")
        end = record.line_or_span.get("end_line")
        if not isinstance(start, int) or not isinstance(end, int) or start < 1 or end < start:
            raise ClaimRecordError(
                f"{record.source_layer} candidate missing a usable span: "
                f"{dict(record.line_or_span)!r}"
            )
    return True
