"""AH validation code table (f37 drift repair, WP1).

Seven main codes plus two informational markers, frozen by spec 2.5
(``AH-*`` 主码 7 条 + 2 条信息级).  Severity depends on the header policy;
``off`` emits no AH code at all because the legacy ``DOC-UNIQUE`` path keeps
its own semantics (code-level rollback, spec 2.4 / P1-8).

Main-code uniqueness (spec 2.5, P2-8): one document yields exactly one primary
code, chosen by :data:`PRIMARY_PRIORITY`; every other hit goes to ``also[]``
for audit only.  ``L-03`` is not part of that ordering: a header carrier's
body mismatch is ``AH-BODYHASH``, a legacy carrier's is ``L-03``, decided by
the ``carrier`` field and never double-reported.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from .header_policy import POLICY_ENFORCE, POLICY_WARN

SEVERITY_BLOCK: Final = "block"
SEVERITY_WARN: Final = "warn"
SEVERITY_INFO: Final = "info"

KIND_MAIN: Final = "main"
KIND_INFO: Final = "info"


@dataclass(frozen=True)
class AhCode:
    """One frozen AH code with its per-policy severities."""

    code: str
    kind: str
    warn: str
    enforce: str
    summary: str

    def severity(self, policy: str) -> str:
        """Return the severity of this code under ``policy``.

        ``off`` raises: the legacy path emits no AH code, so asking for a
        severity there is a caller bug, not a default.
        """
        if policy == POLICY_WARN:
            return self.warn
        if policy == POLICY_ENFORCE:
            return self.enforce
        raise ValueError("no AH severity for policy " + repr(policy))


AH_SCHEMA: Final = AhCode(
    "AH-SCHEMA",
    KIND_MAIN,
    SEVERITY_BLOCK,
    SEVERITY_BLOCK,
    "Header block fails anchor-header/v1 (discriminator value, required field, "
    "additional/notary field, or any other structural violation).",
)
AH_MISSING: Final = AhCode(
    "AH-MISSING",
    KIND_MAIN,
    SEVERITY_WARN,
    SEVERITY_BLOCK,
    "No header block and the document is not archive-exempt.",
)
AH_POSITION: Final = AhCode(
    "AH-POSITION",
    KIND_MAIN,
    SEVERITY_BLOCK,
    SEVERITY_BLOCK,
    "Header block violates AH-POS-2/AH-POS-3, judged only for documents that "
    "do carry a header block.",
)
AH_DUAL: Final = AhCode(
    "AH-DUAL",
    KIND_MAIN,
    SEVERITY_WARN,
    SEVERITY_BLOCK,
    "Header block and legacy anchor block coexist in one document.",
)
AH_RETIRED: Final = AhCode(
    "AH-RETIRED",
    KIND_MAIN,
    SEVERITY_WARN,
    SEVERITY_BLOCK,
    "Legacy anchor carrier only, and the document is not archive-exempt.",
)
AH_MULTI: Final = AhCode(
    "AH-MULTI",
    KIND_MAIN,
    SEVERITY_BLOCK,
    SEVERITY_BLOCK,
    "More than one header block in the document.",
)
AH_BODYHASH: Final = AhCode(
    "AH-BODYHASH",
    KIND_MAIN,
    SEVERITY_BLOCK,
    SEVERITY_BLOCK,
    "Header carrier body_hash does not match recomputation (legacy carriers "
    "keep L-03 and are never double-reported).",
)
LEGACY_CARRIER: Final = AhCode(
    "legacy_carrier",
    KIND_INFO,
    SEVERITY_WARN,
    SEVERITY_WARN,
    "Document carries only the legacy anchor carrier; informational, and it "
    "does not mean the document passed.",
)
AH_RETIRED_MANIFEST: Final = AhCode(
    "AH-RETIRED-MANIFEST",
    KIND_INFO,
    SEVERITY_INFO,
    SEVERITY_INFO,
    "Hit recorded in the explicit RETIRED_CARRIERS manifest; informational, "
    "never counted as a block or a violation.",
)

AH_CODES: Final = (
    AH_SCHEMA,
    AH_MISSING,
    AH_POSITION,
    AH_DUAL,
    AH_RETIRED,
    AH_MULTI,
    AH_BODYHASH,
    LEGACY_CARRIER,
    AH_RETIRED_MANIFEST,
)

MAIN_CODES: Final = tuple(item.code for item in AH_CODES if item.kind == KIND_MAIN)
INFO_CODES: Final = tuple(item.code for item in AH_CODES if item.kind == KIND_INFO)
ALL_CODES: Final = tuple(item.code for item in AH_CODES)

BY_CODE: Final = {item.code: item for item in AH_CODES}

PRIMARY_PRIORITY: Final = (
    AH_DUAL.code,
    AH_MULTI.code,
    AH_SCHEMA.code,
    AH_POSITION.code,
    AH_RETIRED.code,
    AH_MISSING.code,
    AH_BODYHASH.code,
)


def get(code: str) -> AhCode:
    """Return the frozen entry for ``code`` (raises ``KeyError`` if unknown)."""
    return BY_CODE[code]


def severity(code: str, policy: str) -> str:
    """Return the severity of ``code`` under ``policy`` (``off`` raises)."""
    return get(code).severity(policy)


def primary(hits: "list[str] | tuple[str, ...] | set[str]") -> "str | None":
    """Return the primary code per :data:`PRIMARY_PRIORITY` (or ``None``)."""
    present = set(hits)
    for code in PRIMARY_PRIORITY:
        if code in present:
            return code
    return None


def also_primary(hits: "list[str] | tuple[str, ...] | set[str]") -> list[str]:
    """Return the non-primary main hits in priority order (audit ``also[]``)."""
    present = set(hits)
    first = primary(present)
    return [code for code in PRIMARY_PRIORITY if code in present and code != first]
