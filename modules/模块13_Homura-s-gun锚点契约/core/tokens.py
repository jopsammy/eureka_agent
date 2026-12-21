"""Capability token evaluator (H-07b).

Implements ``core.api.CapabilityEvaluator``: issue / delegate / revoke / check /
quorum_ok.  Tokens are the only sanctioned way to make authority *flow*; the
authority ranking itself (``AUTHORITY_ORDER``) is never mutated here.

Fail-closed contract:
  * illegal lifecycle input raises ``CapabilityError``;
  * ``check`` / ``quorum_ok`` return ``False`` for unknown, revoked, expired,
    malformed or insufficient tokens instead of guessing.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Iterable, Sequence

from .api import AUTHORITY_ORDER, CapabilityToken


class CapabilityError(ValueError):
    """Raised on illegal capability token operations (fail-closed)."""


_EVIDENCE_RANK = {
    "none": 0,
    "file": 1,
    "event": 2,
    "hash": 2,
    "human": 3,
    "gn004": 3,
}


def _parse_ts(value: object, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise CapabilityError(f"invalid_{field}")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise CapabilityError(f"invalid_{field}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _parts(value: str) -> list[str]:
    return [part for part in value.strip("/").split("/") if part]


def _scope_covers(grant: str, requested: str) -> bool:
    if not grant or not requested:
        return False
    if grant == "*":
        return True
    grant_parts = _parts(grant)
    requested_parts = _parts(requested)
    return bool(grant_parts) and len(grant_parts) <= len(requested_parts) and (
        requested_parts[: len(grant_parts)] == grant_parts
    )


def _capability_covers(grant: str, requested: str) -> bool:
    if not grant or not requested:
        return False
    if grant == "*":
        return True
    grant_parts = _parts(grant)
    requested_parts = _parts(requested)
    return bool(grant_parts) and len(grant_parts) <= len(requested_parts) and (
        requested_parts[: len(grant_parts)] == grant_parts
    )


def _evidence_rank(requirement: str) -> int:
    if requirement not in _EVIDENCE_RANK:
        raise CapabilityError("invalid_evidence_requirement")
    return _EVIDENCE_RANK[requirement]


class TokenAuthority:
    """In-memory capability registry implementing ``CapabilityEvaluator``."""

    def __init__(self) -> None:
        self._tokens: dict[str, CapabilityToken] = {}
        self._children: dict[str, list[str]] = {}
        self._reasons: dict[str, str] = {}

    # ------------------------------------------------------------------
    # lifecycle
    # ------------------------------------------------------------------

    def issue(self, token: CapabilityToken) -> CapabilityToken:
        self._validate_token(token)
        if token.token_id in self._tokens:
            raise CapabilityError("duplicate_token_id")
        if token.revoked:
            raise CapabilityError("issued_token_already_revoked")
        self._tokens[token.token_id] = token
        return token

    def delegate(
        self,
        token: CapabilityToken,
        to_actor: str,
        capability: str,
        *,
        scope: str | None = None,
        evidence_requirement: str | None = None,
        expiry: str | None = None,
        quorum: int | None = None,
    ) -> CapabilityToken:
        parent = self._resolve(token)
        if parent.revoked:
            raise CapabilityError("parent_revoked")
        if not parent.delegable:
            raise CapabilityError("not_delegable")
        if not isinstance(to_actor, str) or not to_actor.strip():
            raise CapabilityError("invalid_actor")
        if not isinstance(capability, str) or not capability.strip():
            raise CapabilityError("invalid_capability")
        delegated_capability = capability.strip()
        if not _capability_covers(parent.capability, delegated_capability):
            raise CapabilityError("capability_escalation")

        delegated_scope = parent.scope if scope is None else scope
        if not isinstance(delegated_scope, str) or not _scope_covers(parent.scope, delegated_scope):
            raise CapabilityError("scope_escalation")

        delegated_evidence = (
            parent.evidence_requirement if evidence_requirement is None else evidence_requirement
        )
        if _evidence_rank(delegated_evidence) < _evidence_rank(parent.evidence_requirement):
            raise CapabilityError("evidence_weakening")

        delegated_expiry = parent.expiry if expiry is None else expiry
        if delegated_expiry is not None:
            _parse_ts(delegated_expiry, "expiry")
        if parent.expiry is not None:
            if delegated_expiry is None:
                raise CapabilityError("expiry_extension")
            if _parse_ts(delegated_expiry, "expiry") > _parse_ts(parent.expiry, "parent_expiry"):
                raise CapabilityError("expiry_extension")

        delegated_quorum = parent.quorum if quorum is None else quorum
        if type(delegated_quorum) is not int or delegated_quorum < parent.quorum:
            raise CapabilityError("quorum_weakening")

        ordinal = len(self._children.get(parent.token_id, ())) + 1
        child_id = f"{parent.token_id}.d{ordinal}"
        if child_id in self._tokens:
            raise CapabilityError("duplicate_token_id")
        child = replace(
            parent,
            token_id=child_id,
            actor=to_actor.strip(),
            capability=delegated_capability,
            scope=delegated_scope,
            evidence_requirement=delegated_evidence,
            expiry=delegated_expiry,
            quorum=delegated_quorum,
            revoked=False,
        )
        self._children.setdefault(parent.token_id, []).append(child_id)
        self._tokens[child_id] = child
        return child

    def revoke(self, token_id: str, reason: str) -> CapabilityToken:
        if not isinstance(token_id, str) or token_id not in self._tokens:
            raise CapabilityError("unknown_token")
        if not isinstance(reason, str) or not reason.strip():
            raise CapabilityError("invalid_reason")
        target = self._tokens[token_id]
        if not target.revocable:
            raise CapabilityError("not_revocable")

        visited: set[str] = set()
        stack = [token_id]
        while stack:
            current_id = stack.pop()
            if current_id in visited:
                continue
            visited.add(current_id)
            current = self._tokens[current_id]
            if not current.revoked:
                self._tokens[current_id] = replace(current, revoked=True)
                self._reasons[current_id] = reason.strip()
            stack.extend(self._children.get(current_id, ()))
        return self._tokens[token_id]

    # ------------------------------------------------------------------
    # evaluation
    # ------------------------------------------------------------------

    def check(
        self,
        actor: str,
        capability: str,
        scope: str,
        at: str | None = None,
    ) -> bool:
        matched = self._matching(actor, capability, scope, at)
        return matched is not None

    def check_with_evidence(
        self,
        actor: str,
        capability: str,
        scope: str,
        evidence_refs: Iterable[str] | None,
        at: str | None = None,
    ) -> bool:
        matched = self._matching(actor, capability, scope, at)
        if matched is None:
            return False
        if matched.evidence_requirement == "none":
            return True
        refs = tuple(
            ref for ref in (evidence_refs or ()) if isinstance(ref, str) and ref.strip()
        )
        return bool(refs)

    def quorum_ok(self, tokens: Sequence[CapabilityToken], required: int) -> bool:
        if type(required) is not int or required < 1:
            return False
        if tokens is None or isinstance(tokens, (str, bytes)):
            return False
        try:
            provided = list(tokens)
        except TypeError:
            return False

        moment = datetime.now(timezone.utc)
        distinct: set[str] = set()
        highest_quorum = 0
        for supplied in provided:
            if not isinstance(supplied, CapabilityToken):
                return False
            registered = self._tokens.get(supplied.token_id)
            if registered is None or registered.revoked:
                return False
            if registered.expiry is not None:
                try:
                    if moment >= _parse_ts(registered.expiry, "expiry"):
                        return False
                except CapabilityError:
                    return False
            distinct.add(registered.token_id)
            highest_quorum = max(highest_quorum, registered.quorum)

        count = len(distinct)
        if count < required:
            return False
        if highest_quorum > count:
            return False
        return True

    # ------------------------------------------------------------------
    # introspection
    # ------------------------------------------------------------------

    def get(self, token_id: str) -> CapabilityToken | None:
        return self._tokens.get(token_id)

    def revocation_reason(self, token_id: str) -> str | None:
        return self._reasons.get(token_id)

    def active_tokens(self) -> tuple[CapabilityToken, ...]:
        return tuple(token for token in self._tokens.values() if not token.revoked)

    # ------------------------------------------------------------------
    # internal
    # ------------------------------------------------------------------

    def _validate_token(self, token: object) -> None:
        if not isinstance(token, CapabilityToken):
            raise CapabilityError("invalid_token")
        for field_name in ("token_id", "actor", "capability", "scope"):
            value = getattr(token, field_name)
            if not isinstance(value, str) or not value.strip():
                raise CapabilityError(f"invalid_{field_name}")
        if token.evidence_requirement not in _EVIDENCE_RANK:
            raise CapabilityError("invalid_evidence_requirement")
        if type(token.quorum) is not int or token.quorum < 1:
            raise CapabilityError("invalid_quorum")
        if not isinstance(token.delegable, bool) or not isinstance(token.revocable, bool):
            raise CapabilityError("invalid_flags")
        if token.expiry is not None:
            _parse_ts(token.expiry, "expiry")

    def _resolve(self, token: object) -> CapabilityToken:
        if not isinstance(token, CapabilityToken):
            raise CapabilityError("invalid_token")
        registered = self._tokens.get(token.token_id)
        if registered is None:
            raise CapabilityError("unknown_token")
        return registered

    def _matching(
        self,
        actor: str,
        capability: str,
        scope: str,
        at: str | None,
    ) -> CapabilityToken | None:
        if not isinstance(actor, str) or not actor.strip():
            return None
        if not isinstance(capability, str) or not capability.strip():
            return None
        if not isinstance(scope, str) or not scope.strip():
            return None
        try:
            moment = datetime.now(timezone.utc) if at is None else _parse_ts(at, "at")
        except CapabilityError:
            return None
        for token in self._tokens.values():
            if token.revoked:
                continue
            if token.actor != actor:
                continue
            if not _capability_covers(token.capability, capability):
                continue
            if not _scope_covers(token.scope, scope):
                continue
            if token.expiry is not None:
                try:
                    if moment >= _parse_ts(token.expiry, "expiry"):
                        continue
                except CapabilityError:
                    continue
            return token
        return None


assert AUTHORITY_ORDER == ("human", "gn004", "rule_engine", "system_auto")


__all__ = ["CapabilityError", "TokenAuthority"]
