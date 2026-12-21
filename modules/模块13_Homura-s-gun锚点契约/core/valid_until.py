"""``valid_until`` evaluator (H-07b).

Supports ``seq`` / ``time`` / ``dependency`` individually or combined.  All
present rules must hold; a failing or under-specified rule is fail-closed
(``valid=False``).  Closure claims may not be permanently valid: an empty or
missing ``valid_until`` is rejected.

Inputs are plain mappings (a claim record and an evaluation context); no file,
network or ledger access happens here.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

from .api import ValidUntilResult


_ALLOWED_RULES = frozenset({"seq", "time", "dependency"})


class _DependencyError(ValueError):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _parse_ts(value: object, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"invalid_{field}")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid_{field}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _resolve_now(context: Mapping[str, Any]) -> tuple[datetime, str]:
    raw = context.get("now")
    if raw is None:
        current = datetime.now(timezone.utc)
        return current, current.isoformat(timespec="seconds")
    if isinstance(raw, datetime):
        current = raw if raw.tzinfo is not None else raw.replace(tzinfo=timezone.utc)
        return current, raw.isoformat()
    if isinstance(raw, str):
        return _parse_ts(raw, "now"), raw
    raise ValueError("invalid_now")


def _normalize_dependencies(value: object) -> dict[str, str]:
    if isinstance(value, Mapping):
        if "ref" in value and "hash" in value and set(value) <= {"ref", "hash"}:
            ref = value.get("ref")
            digest = value.get("hash")
            if not isinstance(ref, str) or not ref.strip():
                raise _DependencyError("invalid_dependency")
            if not isinstance(digest, str) or not digest.strip():
                raise _DependencyError("invalid_dependency")
            return {ref.strip(): digest.strip()}
        result: dict[str, str] = {}
        for key, digest in value.items():
            if not isinstance(key, str) or not key.strip():
                raise _DependencyError("invalid_dependency")
            if not isinstance(digest, str) or not digest.strip():
                raise _DependencyError("invalid_dependency")
            if key.strip() in result:
                raise _DependencyError("duplicate_dependency")
            result[key.strip()] = digest.strip()
        return result
    if isinstance(value, (list, tuple)):
        result = {}
        for item in value:
            if not isinstance(item, Mapping):
                raise _DependencyError("invalid_dependency")
            ref = item.get("ref", item.get("anchor_id"))
            digest = item.get("hash")
            if not isinstance(ref, str) or not ref.strip():
                raise _DependencyError("invalid_dependency")
            if not isinstance(digest, str) or not digest.strip():
                raise _DependencyError("invalid_dependency")
            if ref.strip() in result:
                raise _DependencyError("duplicate_dependency")
            result[ref.strip()] = digest.strip()
        return result
    raise _DependencyError("invalid_dependency")


@dataclass(frozen=True)
class ValidUntilChecker:
    """Implements ``core.api.ValidUntilEvaluator``."""

    max_dependencies: int = 4096

    def evaluate(
        self,
        claim: Mapping[str, Any],
        context: Mapping[str, Any],
    ) -> ValidUntilResult:
        if not isinstance(context, Mapping):
            context = {}
        try:
            now, evaluated_at = _resolve_now(context)
        except ValueError:
            current = datetime.now(timezone.utc)
            return ValidUntilResult(
                False, "invalid_now", current.isoformat(timespec="seconds")
            )

        if not isinstance(claim, Mapping):
            return ValidUntilResult(False, "invalid_claim", evaluated_at)

        valid_until = claim.get("valid_until")
        claim_type = claim.get("claim_type")
        if valid_until is None:
            return ValidUntilResult(False, "missing_valid_until", evaluated_at)
        if not isinstance(valid_until, Mapping):
            return ValidUntilResult(False, "invalid_valid_until", evaluated_at)
        if not valid_until:
            reason = (
                "permanent_closure_forbidden"
                if claim_type == "closure"
                else "empty_valid_until"
            )
            return ValidUntilResult(False, reason, evaluated_at)

        unknown = sorted(set(valid_until) - _ALLOWED_RULES)
        if unknown:
            return ValidUntilResult(
                False, "unknown_rule:" + ",".join(unknown), evaluated_at
            )

        if "seq" in valid_until:
            result = self._evaluate_seq(valid_until["seq"], context, evaluated_at)
            if result is not None:
                return result

        if "time" in valid_until:
            result = self._evaluate_time(valid_until["time"], now, evaluated_at)
            if result is not None:
                return result

        if "dependency" in valid_until:
            result = self._evaluate_dependency(
                valid_until["dependency"], context, evaluated_at
            )
            if result is not None:
                return result

        return ValidUntilResult(True, "ok", evaluated_at)

    def _evaluate_seq(
        self, value: object, context: Mapping[str, Any], evaluated_at: str
    ) -> ValidUntilResult | None:
        if type(value) is not int or value < 0:
            return ValidUntilResult(False, "invalid_seq", evaluated_at)
        if "seq" not in context:
            return ValidUntilResult(False, "missing_context:seq", evaluated_at)
        current = context.get("seq")
        if type(current) is not int:
            return ValidUntilResult(False, "invalid_context:seq", evaluated_at)
        if current > value:
            return ValidUntilResult(False, "expired_seq", evaluated_at)
        return None

    def _evaluate_time(
        self, value: object, now: datetime, evaluated_at: str
    ) -> ValidUntilResult | None:
        try:
            expiry = _parse_ts(value, "time")
        except ValueError:
            return ValidUntilResult(False, "invalid_time", evaluated_at)
        if now > expiry:
            return ValidUntilResult(False, "expired_time", evaluated_at)
        return None

    def _evaluate_dependency(
        self,
        value: object,
        context: Mapping[str, Any],
        evaluated_at: str,
    ) -> ValidUntilResult | None:
        try:
            dependencies = _normalize_dependencies(value)
        except _DependencyError as exc:
            return ValidUntilResult(False, exc.reason, evaluated_at)
        if not dependencies:
            return ValidUntilResult(False, "empty_dependency", evaluated_at)
        if len(dependencies) > self.max_dependencies:
            return ValidUntilResult(False, "too_many_dependencies", evaluated_at)

        current = context.get("dependency_hashes")
        if current is None:
            current = context.get("evidence_hashes")
        if not isinstance(current, Mapping):
            return ValidUntilResult(
                False, "missing_context:dependency", evaluated_at
            )
        for ref, expected in dependencies.items():
            if ref not in current:
                return ValidUntilResult(
                    False, f"dependency_missing_context:{ref}", evaluated_at
                )
            if current[ref] != expected:
                return ValidUntilResult(
                    False, f"dependency_hash_mismatch:{ref}", evaluated_at
                )
        return None


__all__ = ["ValidUntilChecker"]
