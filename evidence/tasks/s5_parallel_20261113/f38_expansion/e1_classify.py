#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared unlock-condition classifier for E1 artifacts.

Single source of truth = ``gen_expandable.C`` (+ ``O3_NOTE`` for the 30 live O-3
rows).  Both the registry matrix builder and the expandable builder import this
module so a row can never carry two different classes.
"""

from __future__ import annotations

from gen_expandable import C as DETAIL, O3_NOTE

CLASSES = ("static_now", "impl_needed", "live_needed", "human_needed")


def class_of(case_id: str, phase: str):
    rec = DETAIL.get(case_id)
    if rec is not None:
        return rec["cls"]
    if phase == "O-3":
        return O3_NOTE["cls"]
    return None
