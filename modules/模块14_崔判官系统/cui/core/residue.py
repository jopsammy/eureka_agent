"""Append-only residue ledger for ``cui.core/1.0.0`` (URSL G8).

Residue is *not* a verdict.  ``OUT_OF_SCOPE`` entries describe effects that are
irreducible in principle (external side effects, cognitive commitments,
observations, cost, audit records); ``IN_SCOPE_UNRESOLVED`` entries describe
work inside the promise that did not complete.  The two dispositions are kept
in separate projections so an out-of-scope item can never downgrade a verdict.

The ledger is append-only: every entry is a ``kind="residual"`` journal frame.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from ..constants import CORE_VERSION, RESIDUAL_VERSION
from ..errors import CuiError

RESIDUAL_KINDS = ("EXT", "COG", "OBS", "COST", "AUDIT")
RESIDUAL_DISPOSITIONS = ("OUT_OF_SCOPE", "IN_SCOPE_UNRESOLVED")
OUT_OF_SCOPE = "OUT_OF_SCOPE"
IN_SCOPE_UNRESOLVED = "IN_SCOPE_UNRESOLVED"


def _require_text(value: Any, field: str) -> str:
    text = "" if value is None else str(value)
    if not text:
        raise CuiError("CUI-E-100", f"{field} must be a non-empty string", field=field)
    return text


@dataclass(frozen=True)
class Residual:
    """One residue entry (spec §4.3).

    ``AUDIT`` is a designed, non-erased record; it is only ever
    ``OUT_OF_SCOPE`` and is never counted as a failure.
    """

    kind: str
    disposition: str
    ref: str
    description: str
    compensable: bool = False
    proposed_compensation: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.kind not in RESIDUAL_KINDS:
            raise CuiError(
                "CUI-E-100",
                f"residual.kind must be one of {RESIDUAL_KINDS}",
                field="residual.kind",
            )
        if self.disposition not in RESIDUAL_DISPOSITIONS:
            raise CuiError(
                "CUI-E-100",
                f"residual.disposition must be one of {RESIDUAL_DISPOSITIONS}",
                field="residual.disposition",
            )
        _require_text(self.ref, "residual.ref")
        _require_text(self.description, "residual.description")
        if self.kind == "AUDIT" and self.disposition != OUT_OF_SCOPE:
            raise CuiError(
                "CUI-E-100",
                "AUDIT residual must be OUT_OF_SCOPE (never a failure)",
                field="residual.disposition",
            )
        if self.proposed_compensation is not None and not self.compensable:
            raise CuiError(
                "CUI-E-100",
                "proposed_compensation requires compensable=true",
                field="residual.proposed_compensation",
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "disposition": self.disposition,
            "ref": self.ref,
            "description": self.description,
            "compensable": bool(self.compensable),
            "proposed_compensation": (
                dict(self.proposed_compensation)
                if self.proposed_compensation is not None
                else None
            ),
        }

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "Residual":
        if not isinstance(value, Mapping):
            raise CuiError("CUI-E-100", "residual must be an object", field="residual")
        proposed = value.get("proposed_compensation")
        return cls(
            kind=str(value.get("kind", "")),
            disposition=str(value.get("disposition", "")),
            ref=str(value.get("ref", "")),
            description=str(value.get("description", "")),
            compensable=bool(value.get("compensable", False)),
            proposed_compensation=(
                dict(proposed) if isinstance(proposed, Mapping) else proposed
            ),
        )


class ResidualLedger:
    """Append-only residue ledger backed by the core journal."""

    def __init__(self, journal: Any | None = None) -> None:
        self._journal = journal
        self._records: list[dict[str, Any]] = []
        # P0-6: each entry keeps its producing scope so receipts can filter by
        # this undo's root/seq/session instead of leaking the global trash bin.
        self._envelopes: list[dict[str, Any]] = []

    # --------------------------------------------------------------- append
    def append(
        self,
        residual: Residual | Mapping[str, Any],
        *,
        session_id: str | None = None,
        root: str | None = None,
        seq: int | None = None,
        sync: bool = True,
    ) -> dict[str, Any]:
        entry = residual if isinstance(residual, Residual) else Residual.from_mapping(residual)
        payload = entry.to_dict()
        record = {
            "v": CORE_VERSION,
            "kind": "residual",
            "residual_version": RESIDUAL_VERSION,
            "session_id": session_id,
            "root": root,
            "seq": seq,
            "paths": [entry.ref],
            "payload": payload,
            "idempotency_key": "",
        }
        if self._journal is not None:
            self._journal.append(record, sync=sync)
        self._records.append(payload)
        self._envelopes.append(
            {"root": root, "seq": seq, "session_id": session_id}
        )
        return payload

    def extend(
        self,
        residuals: Iterable[Residual | Mapping[str, Any]],
        *,
        session_id: str | None = None,
        root: str | None = None,
        seq: int | None = None,
    ) -> list[dict[str, Any]]:
        return [
            self.append(
                item, session_id=session_id, root=root, seq=seq
            )
            for item in residuals
        ]

    # --------------------------------------------------------------- replay
    def replay(self, records: Sequence[Mapping[str, Any]]) -> int:
        """Load residual frames in order.  Returns the number of entries."""

        loaded = 0
        for record in records:
            if str(record.get("kind", "")) != "residual":
                continue
            payload = record.get("payload")
            if not isinstance(payload, Mapping):
                continue
            entry = Residual.from_mapping(payload).to_dict()
            self._records.append(entry)
            self._envelopes.append(
                {
                    "root": record.get("root"),
                    "seq": record.get("seq"),
                    "session_id": record.get("session_id"),
                }
            )
            loaded += 1
        return loaded

    # --------------------------------------------------------------- views
    @property
    def entries(self) -> tuple[dict[str, Any], ...]:
        return tuple(dict(item) for item in self._records)

    def residuals(self) -> list[dict[str, Any]]:
        """``IN_SCOPE_UNRESOLVED`` projection (drives ``partial``)."""

        return [
            dict(item)
            for item in self._records
            if item.get("disposition") == IN_SCOPE_UNRESOLVED
        ]

    def out_of_scope(self) -> list[dict[str, Any]]:
        """``OUT_OF_SCOPE`` projection (never enters the verdict)."""

        return [
            dict(item)
            for item in self._records
            if item.get("disposition") == OUT_OF_SCOPE
        ]

    def _matching_indices(
        self,
        *,
        root: str | None = None,
        seq: int | None = None,
        session_id: str | None = None,
        until_seq: int | None = None,
    ) -> list[int]:
        out: list[int] = []
        for index, envelope in enumerate(self._envelopes):
            if session_id is not None and envelope.get("session_id") != session_id:
                continue
            item_seq = envelope.get("seq")
            if until_seq is not None:
                # P0-6: this undo's slice is ``(target.seq, head.seq]``.  Root is
                # intentionally not pinned: a residual recorded at a later
                # checkpoint (possibly a different tree root) still belongs to
                # the window between target and head.
                if seq is not None and isinstance(item_seq, int) and item_seq <= seq:
                    continue
                if isinstance(item_seq, int) and item_seq > until_seq:
                    continue
            else:
                if seq is not None and envelope.get("seq") != seq:
                    continue
                if root is not None and envelope.get("root") != root:
                    continue
            out.append(index)
        return out

    def entries_for(
        self,
        *,
        root: str | None = None,
        seq: int | None = None,
        session_id: str | None = None,
        until_seq: int | None = None,
    ) -> list[dict[str, Any]]:
        """Return only entries produced by the given root/seq/session scope.

        When ``until_seq`` is supplied, ``seq`` is an exclusive lower bound and
        ``until_seq`` an inclusive upper bound (operation slice).  Otherwise the
        legacy exact root/seq match applies.
        """

        return [
            dict(self._records[index])
            for index in self._matching_indices(
                root=root, seq=seq, session_id=session_id, until_seq=until_seq
            )
        ]

    def summary_for(
        self,
        *,
        root: str | None = None,
        seq: int | None = None,
        session_id: str | None = None,
        until_seq: int | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        entries = self.entries_for(
            root=root, seq=seq, session_id=session_id, until_seq=until_seq
        )
        return {
            "residuals": [
                entry for entry in entries if entry.get("disposition") == IN_SCOPE_UNRESOLVED
            ],
            "out_of_scope": [
                entry for entry in entries if entry.get("disposition") == OUT_OF_SCOPE
            ],
        }

    def summary(self) -> dict[str, list[dict[str, Any]]]:
        return {
            "residuals": self.residuals(),
            "out_of_scope": self.out_of_scope(),
        }

    def counts(self) -> dict[str, int]:
        return {
            "total": len(self._records),
            "residuals": len(self.residuals()),
            "out_of_scope": len(self.out_of_scope()),
        }
