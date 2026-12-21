# -*- coding: utf-8 -*-
"""R17-A W3 · operationalised `t_ui` predicate (KPI refinement, pending human [V]).

Definition (Lead ruling, 2026-11-19):

    t_ui := the MutationObserver timestamp at which the FIRST NON-ROOT cluster node
            flips into a terminal DOM state after the composer pause click
            (`data-cluster-state in {cancelled, failed}` OR `data-cluster-terminated=true`).

Rationale: root == main session -> the root node carries NO terminal affordance
(`root_terminate_affordance.count == 0`); the visible terminal effect of stop-all lands on
the still-running descendants. `t_ui_root` is recorded as `null + root_no_terminal_affordance`
for honesty and MUST NOT be reported as valid.

This module is the single source of truth for the predicate; the measurement wrapper and the
red-first script both import it (no duplicated logic).
"""
from __future__ import annotations

import hashlib


def first_descendant_flip(flips: dict, root_id: str):
    """Return (t_ui, node_id) of the earliest non-root terminal DOM flip, else None."""
    best = None
    for node_id, t in (flips or {}).items():
        if not node_id or node_id == root_id or t is None:
            continue
        if best is None or float(t) < float(best[0]):
            best = (float(t), node_id)
    return best


def tui_desc(flips: dict, root_id: str):
    got = first_descendant_flip(flips, root_id)
    return None if got is None else got[0]


def layout_hash(node_ids, label_count) -> str:
    """Canonical layout fingerprint: sha256(join(sorted(ids)) + '|' + label_count)[:16].

    NOTE: not byte-comparable with W2's ad-hoc `85fa61...` (different algorithm); it is
    comparable *between C0 and C2 of this run* (same algorithm), which is what I-5 needs.
    """
    try:
        canon = "|".join(sorted(str(x) for x in (node_ids or []))) + "|" + str(int(label_count))
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


class TuiPredicateError(AssertionError):
    pass


def assert_tui_desc(value, expected_nonnull: bool = True) -> None:
    if expected_nonnull and value is None:
        raise TuiPredicateError("t_ui_desc is None (no non-root terminal DOM flip)")
    if (not expected_nonnull) and value is not None:
        raise TuiPredicateError("t_ui_desc is %r, expected None" % (value,))


def red_first() -> dict:
    """Two-run: RED = deliberate wrong expectation -> AssertionError; GREEN = forward."""
    # RED 1: only the root flipped -> the descendant predicate has NO value, so asserting a
    #        value must raise (proves the predicate is not vacuous).
    red1 = False
    try:
        assert_tui_desc(tui_desc({"root": 100.0}, "root"), True)
    except TuiPredicateError:
        red1 = True
    # RED 2: root+descendant present but we deliberately expect None -> must raise.
    red2 = False
    try:
        assert_tui_desc(tui_desc({"root": 100.0, "c1": 101.0}, "root"), False)
    except TuiPredicateError:
        red2 = True
    # GREEN: earliest non-root flip is selected (not the root, not the later descendant).
    green = (tui_desc({"root": 100.0, "c2": 120.0, "c1": 110.0}, "root") == 110.0
             and first_descendant_flip({"root": 100.0, "c2": 120.0, "c1": 110.0}, "root")
             == (110.0, "c1"))
    # layout_hash: stable under id order, changes with label_count (discriminating).
    lh = layout_hash(["b", "a"], 2)
    lh_stable = lh == layout_hash(["a", "b"], 2)
    lh_discriminates = lh != layout_hash(["a", "b"], 3)
    return {"predicate": "t_ui = first non-root terminal DOM flip",
            "red_only_root": red1, "red_wrong_null_expectation": red2,
            "green_earliest": green,
            "layout_hash_stable": lh_stable, "layout_hash_discriminates": lh_discriminates,
            "pair_ok": bool(red1 and red2 and green and lh_stable and lh_discriminates)}
