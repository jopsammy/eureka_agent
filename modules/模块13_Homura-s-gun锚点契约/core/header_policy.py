"""Header carrier policy single point (f37 drift repair, WP1).

``EUREKA_HSG_HEADER`` is read **only here** (spec 2.5 single-point discipline,
mirroring AGENTS 4.15 capacity-parameter discipline).  Extractors, validators
and the injection layer must import :func:`policy` from this module and must
never consult the environment themselves.

Values
------
``off``
    Legacy ``anchor`` carrier only (pre-drift behaviour).  Code-level rollback:
    no ``AH-*`` code is emitted and the legacy ``DOC-UNIQUE`` path decides.
``warn``
    Both carriers recognized.  Header documents are judged by all AH rules;
    legacy-only documents carry a ``legacy_carrier`` warning but pass.
``enforce``
    A header is mandatory.  Non-exempt legacy carriers are blocked.

Unset, blank or unknown values resolve to ``warn`` (``DEFAULT_POLICY``): an
unknown value must never silently upgrade the runtime to ``enforce``.
"""

from __future__ import annotations

import os
from typing import Final

ENV_VAR: Final = "EUREKA_HSG_HEADER"

POLICY_OFF: Final = "off"
POLICY_WARN: Final = "warn"
POLICY_ENFORCE: Final = "enforce"

POLICIES: Final = (POLICY_OFF, POLICY_WARN, POLICY_ENFORCE)
DEFAULT_POLICY: Final = POLICY_WARN


def raw_value() -> "str | None":
    """Return the raw environment value; the single environment read point."""
    return os.environ.get(ENV_VAR)


def resolve(raw: object = None) -> "tuple[str, str | None]":
    """Normalize ``raw`` into ``(effective_policy, reason)``.

    ``raw is None`` reads the environment through :func:`raw_value`.
    ``reason`` is ``None`` for a clean value, ``"unset"`` for an absent or
    blank value and ``"invalid:<raw>"`` for an unrecognized value; the two
    fallback cases resolve to :data:`DEFAULT_POLICY`.
    """
    if raw is None:
        raw = raw_value()
    if raw is None:
        return DEFAULT_POLICY, "unset"
    text = str(raw).strip().lower()
    if not text:
        return DEFAULT_POLICY, "unset"
    if text in POLICIES:
        return text, None
    return DEFAULT_POLICY, "invalid:" + str(raw)


def policy() -> str:
    """Return the effective policy: ``off``, ``warn`` or ``enforce``."""
    return resolve()[0]


def is_enforcing() -> bool:
    """Return True only when the effective policy is ``enforce``."""
    return policy() == POLICY_ENFORCE


def describe() -> "dict[str, object]":
    """Return an evidence-friendly snapshot of the single read point."""
    raw = raw_value()
    effective, reason = resolve(raw)
    return {
        "env_var": ENV_VAR,
        "raw": raw,
        "effective": effective,
        "reason": reason,
        "default": DEFAULT_POLICY,
        "allowed": list(POLICIES),
    }
