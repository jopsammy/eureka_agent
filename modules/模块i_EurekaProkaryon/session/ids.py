"""标识符生成与格式校验（与 execution_contract@0 / truth_hot_contract@0 对齐）。"""

from __future__ import annotations

import re
import secrets

_ALPHABET = "abcdefghijklmnopqrstuvwxyz234567"

SESSION_RE = re.compile(r"^ses_[a-z0-9]{20,32}$")
EVENT_RE = re.compile(r"^evt_[a-z0-9]{20,32}$")
MESSAGE_RE = re.compile(r"^msg_[a-z0-9]{20,32}$")
INTERRUPT_RE = re.compile(r"^int_[a-z0-9]{20,32}$")
PART_RE = re.compile(r"^prt_[a-z0-9]{20,32}$")


def new_id(prefix: str, length: int = 24) -> str:
    return prefix + "".join(secrets.choice(_ALPHABET) for _ in range(length))


def new_session_id() -> str:
    return new_id("ses_")


def new_event_id() -> str:
    return new_id("evt_")


def new_message_id() -> str:
    return new_id("msg_")


def new_interrupt_id() -> str:
    return new_id("int_")


def new_part_id() -> str:
    return new_id("prt_")


def new_compaction_operation_id() -> str:
    """压缩 operation id（``cmp_`` 前缀；用于 join / cancel / 事件关联）。"""
    return new_id("cmp_")
