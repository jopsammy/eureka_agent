"""H-09 · Signal-layer permission evaluation (W4 addendum P2-4 + G-HSG-W4 P2-1).

Two open boundaries of H-07b's raw protocol are closed *here* (the addendum
explicitly sanctions a wrapper; H-07b's files are not modified):

* ``check`` **must** go through ``TokenAuthority.check_with_evidence`` so the
  token's ``evidence_requirement`` is really evaluated (no "ignore evidence"
  path exists in this layer);
* ``quorum_ok_for`` **must** bind the quorum to a ``(capability, scope)`` domain
  **using the authority's registered token copy** (``TokenAuthority.get``), never
  the caller-supplied object.  A caller can therefore not stitch a quorum by
  handing in a forged copy of a real token id (e.g. a registered ``anchor.read``
  token relabelled as ``anchor.write``) or a forged scope: the domain filter and
  the quorum both read the registry, and unknown ids contribute nothing.

``_covers`` mirrors the path-segment rule already used by H-07b for grant ->
request coverage; tests pin the equivalence against ``TokenAuthority.check``
for single registered tokens so the two cannot drift silently.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import datetime, timezone
from typing import Any

try:  # package / flat import
    from ..core.api import CapabilityToken
    from ..core.tokens import TokenAuthority
    from .common import SignalError
except ImportError:  # pragma: no cover
    from core.api import CapabilityToken  # type: ignore
    from core.tokens import TokenAuthority  # type: ignore
    from signal_api.common import SignalError  # type: ignore


def _parts(value: str) -> list[str]:
    return [part for part in value.strip("/").split("/") if part]


def _covers(grant: Any, requested: Any) -> bool:
    if not isinstance(grant, str) or not isinstance(requested, str):
        return False
    if not grant or not requested:
        return False
    if grant == "*":
        return True
    grant_parts = _parts(grant)
    requested_parts = _parts(requested)
    return bool(grant_parts) and len(grant_parts) <= len(requested_parts) and (
        requested_parts[: len(grant_parts)] == grant_parts
    )


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _is_expired(token: CapabilityToken, moment: datetime) -> bool:
    if token.expiry is None:
        return False
    expiry = _parse_ts(token.expiry)
    if expiry is None:
        return True  # malformed expiry fails closed
    return moment >= expiry


def token_in_domain(token: Any, capability: str, scope: str) -> bool:
    """Does one **registered** token grant ``capability`` within ``scope``?"""
    if not isinstance(token, CapabilityToken):
        return False
    if token.revoked:
        return False
    return _covers(token.capability, capability) and _covers(token.scope, scope)


class SignalPermissions:
    """Thin, domain-binding wrapper around H-07b ``TokenAuthority``."""

    def __init__(self, authority: TokenAuthority) -> None:
        if not isinstance(authority, TokenAuthority):
            raise SignalError("authority must be a core.tokens.TokenAuthority")
        if not callable(getattr(authority, "check_with_evidence", None)):
            raise SignalError(
                "authority lacks check_with_evidence; refusing the ignore-evidence boundary"
            )
        self._authority = authority
        self.calls: list[dict[str, Any]] = []

    @property
    def authority(self) -> TokenAuthority:
        return self._authority

    def check(
        self,
        actor: str,
        capability: str,
        scope: str,
        evidence_refs: Iterable[str] | None = None,
        at: str | None = None,
    ) -> bool:
        """Evaluate a capability **with** the token's evidence requirement."""
        refs = tuple(evidence_refs or ())
        result = bool(
            self._authority.check_with_evidence(actor, capability, scope, refs, at)
        )
        self.calls.append(
            {
                "method": "check_with_evidence",
                "actor": actor,
                "capability": capability,
                "scope": scope,
                "evidence_count": len(refs),
                "at": at,
                "result": result,
            }
        )
        return result

    def quorum_ok_for(
        self,
        tokens: Sequence[CapabilityToken],
        capability: str,
        scope: str,
        required: int,
    ) -> bool:
        """Quorum restricted to **registered** tokens that grant ``capability`` @ ``scope``.

        The caller objects are only used as *ids*: every authority-bearing field
        (capability / scope / revoked / expiry) is read back from
        ``TokenAuthority.get(token_id)``.  Unknown ids contribute nothing, and
        forged copies are counted in ``forged`` for audit.
        """
        if isinstance(tokens, (str, bytes)) or tokens is None:
            self.calls.append({"method": "quorum_ok_for", "rejected": "malformed_tokens"})
            return False
        try:
            supplied = list(tokens)
        except TypeError:
            self.calls.append({"method": "quorum_ok_for", "rejected": "not_iterable"})
            return False

        moment = datetime.now(timezone.utc)
        resolved: list[CapabilityToken] = []
        unknown = 0
        forged = 0
        for supplied_token in supplied:
            if not isinstance(supplied_token, CapabilityToken):
                self.calls.append(
                    {"method": "quorum_ok_for", "rejected": "non_token_member"}
                )
                return False
            registered = self._authority.get(supplied_token.token_id)
            if registered is None:
                unknown += 1
                continue
            if (
                supplied_token.actor != registered.actor
                or supplied_token.capability != registered.capability
                or supplied_token.scope != registered.scope
                or supplied_token.revoked != registered.revoked
                or supplied_token.expiry != registered.expiry
            ):
                forged += 1
            resolved.append(registered)

        filtered = [
            registered
            for registered in resolved
            if token_in_domain(registered, capability, scope)
            and not _is_expired(registered, moment)
        ]
        result = bool(self._authority.quorum_ok(filtered, required))
        self.calls.append(
            {
                "method": "quorum_ok_for",
                "capability": capability,
                "scope": scope,
                "required": required,
                "supplied": len(supplied),
                "resolved_from_registry": len(resolved),
                "unknown_ids": unknown,
                "forged_copies": forged,
                "filtered": len(filtered),
                "filtered_token_ids": [token.token_id for token in filtered],
                "result": result,
            }
        )
        return result


__all__ = ["SignalPermissions", "token_in_domain"]
