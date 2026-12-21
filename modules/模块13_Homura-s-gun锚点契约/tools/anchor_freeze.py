#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchor_freeze.py — Homura 锚点固定 / 更新机械头工具（self-contained）。

CLI:
  python anchor_freeze.py freeze --task <slug> --approval-ref "<ref>"
      [--root <workspace>] [--now <ISO8601>] [--asserted-status <三值>]
      [--schema <path>] [--validator <path>] [--json-out <path>]
  python anchor_freeze.py renew --task <slug> --status declared|closed
      --asserted-status <三值> --approval-ref "<ref>"
      [--root <workspace>] [--now <ISO8601>] [--doc <name> ...]
      [--schema <path>] [--validator <path>] [--json-out <path>]

语义严格复刻 modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py
与 extractors/header_declared.py：
  * AH-POS：仅可选 YAML frontmatter + 至多一个 H1 + 空行可位于 header 之前，
    header 必须是首个 fenced block（`extractors/header_declared.py:_position`）。
  * AH-BODYHASH：body_hash = sha256(LF 归一经文去掉全部声明块（含 fence 行）后的文本)。
  * L-02 scope 必须在 `.eureka/.anchors/scopes.yaml` 注册；
    L-03 evidence 存在 + raw bytes sha256（body_hash 另用归一文本 sha256）；
    L-04/05 closure = authority human|gn004 + valid_until.seq|time|dependency；
    L-06 generation 单调 + supersedes（generation 1 = null；>1 = 同 claim id）；
    L-07 placeholder 扫描；L-08 自引用 / .anchors/ 历史证据禁止。

Exit codes: 0 成功；2 用法/业务错误；3 校验失败（已回滚，无半成品）。
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:  # optional: local schema validation
    from jsonschema import Draft7Validator, FormatChecker
except Exception:  # pragma: no cover - environment dependent
    Draft7Validator = None  # type: ignore
    FormatChecker = None  # type: ignore

try:  # optional: registry membership cross-check
    import yaml as _yaml  # type: ignore
except Exception:  # pragma: no cover
    _yaml = None

TOOL = "anchor_freeze"


def _locate_repo_root_from_file() -> Path:
    """从脚本位置向上回溯定位含 .eureka/specs 或 .eureka/.anchors 的仓库根。

    与 locate_repo_root() 同口径；兼容正本位置 modules/.../tools/ 与
    产品模板位置 <repo>/.eureka/agents/Homura/tools/。未命中则回退旧口径。
    """
    cur = Path(__file__).resolve().parent
    while True:
        if (cur / ".eureka" / "specs").is_dir() or (cur / ".eureka" / ".anchors").is_dir():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    try:
        return Path(__file__).resolve().parents[3]
    except IndexError:
        return Path.cwd()


_REPO_ROOT = _locate_repo_root_from_file()
VERSION = "1.0.0"
HEADER_SCHEMA = "anchor-header/v1"
FIVE_DOCS = ("spec.md", "topology.md", "tasks.md", "checklist.md", "note.md")
DOC_ROLES = {
    "spec.md": "定形面",
    "topology.md": "结构面",
    "tasks.md": "执行面",
    "checklist.md": "证据面",
    "note.md": "三段交接",
}
THREE_VALUES = ("已闭合", "未闭合", "当前不可判定")

FENCE_HEADER_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor-header\s*$")
FENCE_ANCHOR_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor\s*$")
FENCE_CLOSE = re.compile(r"^\s{0,3}`{3,}\s*$")
ANY_FENCE = re.compile(r"^\s{0,3}`{3,}")
H1_LINE = re.compile(r"^# (?!#)")

SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
CLAIM_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SCOPE_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*"
    r"(@[A-Za-z0-9][A-Za-z0-9._-]*)?$"
)
DATETIME_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$"
)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")

PLACEHOLDER_RE = re.compile(r"<[^<>\n]{1,80}>")
PLACEHOLDER_TOKENS = ("XXX-PLACEHOLDER", "PLACEHOLDER", "TODO", "TBD", "FIXME")
LEGAL_L07_WORDS = (
    "legacy_placeholder",
    "placeholder_bucket",
    "placeholder_fingerprint",
    "placeholder_no_event",
    "placeholder_with_event",
    "placeholder-no-event",
    "placeholder-with-event",
)
_LEGAL_L07_RES = tuple(
    re.compile(r"(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])", re.IGNORECASE)
    for word in LEGAL_L07_WORDS
)
_PLACEHOLDER_TOKEN_RES = tuple(
    (token, re.compile(r"(?<![A-Za-z0-9])" + re.escape(token) + r"(?![A-Za-z0-9])"))
    for token in PLACEHOLDER_TOKENS
)

REQUIRED_CLAIM_FIELDS = (
    "id",
    "subject",
    "claim_type",
    "asserted_status",
    "asserted_by",
    "asserted_at",
    "generation",
    "supersedes",
    "status",
    "body_hash",
    "evidence",
    "authority",
    "valid_until",
    "provenance",
)
CLAIM_TYPES = ("closure", "evidence", "coverage", "counter", "craft", "custom")
CLAIM_STATUSES = (
    "declared",
    "active",
    "closed",
    "reopened",
    "superseded",
    "retracted",
    "archived",
    "quarantined",
    "unverified",
)
PROVENANCES = ("declared", "structured", "heuristic", "llm")
SUBJECT_KINDS = ("checkpoint", "task", "document", "artifact", "other")
ACTOR_KINDS = ("agent", "human", "subagent", "system")
EVIDENCE_KINDS = ("report", "event", "test", "decision", "file", "other")
AUTHORITY_KINDS = ("human", "gn004", "rule_engine", "system_auto", "none")
NOTARY_FIELDS = ("basis_key", "content_hash", "created_at", "updated_at", "closed_at")


class BusinessError(Exception):
    """用法 / 前置条件 / 业务错误 → exit 2."""


class ValidationFailure(Exception):
    """写后自校验 / validator 失败 → exit 3（调用方已回滚）."""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------


def normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def norm_scope(value: str) -> str:
    s = value.strip().replace("\\", "/")
    low = s.lower()
    prefixes = (_REPO_ROOT.as_posix().lower() + "/", "./")
    for prefix in prefixes:
        while low.startswith(prefix):
            s = s[len(prefix):]
            low = s.lower()
    return s.strip("/").lower()


def make_claim_id(slug: str, doc: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9._:/-]", "-", slug)
    if not safe or not re.match(r"[A-Za-z0-9]", safe[0]):
        safe = "T" + safe
    stem = doc[:-3] if doc.endswith(".md") else doc
    return f"{safe}.doc.{stem}"


def resolve_now(value: Optional[str]) -> str:
    if value is None:
        return datetime.now().astimezone().isoformat(timespec="seconds")
    raw = value.strip()
    if not raw:
        raise BusinessError("--now 不能为空")
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00").replace("z", "+00:00"))
    except ValueError as exc:
        raise BusinessError(f"--now 不是合法 ISO8601: {value!r} ({exc})") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
    if not DATETIME_RE.match(dt.isoformat()):
        raise BusinessError(f"--now 缺少时区或格式非法: {value!r}")
    return dt.isoformat()


def validate_time_string(value: Any) -> bool:
    if not isinstance(value, str) or not DATETIME_RE.match(value):
        return False
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))
    except ValueError:
        return False
    return dt.tzinfo is not None


def locate_repo_root(root_arg: Optional[str]) -> Path:
    start_raw = root_arg if root_arg else os.getcwd()
    start = Path(start_raw).expanduser()
    try:
        start = start.resolve()
    except OSError as exc:
        raise BusinessError(f"--root 无法解析: {start_raw!r} ({exc})") from exc
    if not start.exists() or not start.is_dir():
        raise BusinessError(f"--root 不存在或不是目录: {start_raw!r}")
    cur = start
    while True:
        if (cur / ".eureka" / "specs").is_dir() or (cur / ".eureka" / ".anchors").is_dir():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise BusinessError(
        f"在 {start} 及其祖先目录中找不到含 .eureka/specs 或 .eureka/.anchors 的工程仓根"
    )


def require_task_slug(task: str) -> str:
    if not isinstance(task, str) or not task.strip():
        raise BusinessError("--task 不能为空")
    slug = task.strip()
    if "/" in slug or "\\" in slug or slug in (".", ".."):
        raise BusinessError(f"--task 必须是单段任务 slug: {slug!r}")
    if not SLUG_RE.match(slug):
        raise BusinessError(
            f"--task slug 不满足 scope/claim-id 安全字符集 ^[A-Za-z0-9][A-Za-z0-9._-]*$: {slug!r}"
        )
    return slug


def require_approval_ref(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BusinessError("--approval-ref 不能为空（必须记录人类 [V] 批准依据）")
    return value.strip()


def require_asserted_status(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BusinessError("--asserted-status 不能为空")
    status = value.strip()
    if any(ch in status for ch in "\r\n"):
        raise BusinessError("--asserted-status 不能含换行")
    return status


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-af")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except Exception:
                pass


def read_utf8(path: Path, label: str) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BusinessError(f"{label} 不是合法 UTF-8: {path} ({exc})") from exc
    except OSError as exc:
        raise BusinessError(f"无法读取 {label}: {path} ({exc})") from exc


# ---------------------------------------------------------------------------
# Header 捕获 / 位置 / body_hash（精确复刻 extractors.header_declared）
# ---------------------------------------------------------------------------


def scan_blocks(lines: List[str]) -> Tuple[List[dict], List[dict]]:
    """按 header_declared.scan_blocks 语义扫描分块（lines 为 LF 归一 split('\\n')）。"""
    headers: List[dict] = []
    anchors: List[dict] = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i].rstrip("\n")
        if FENCE_HEADER_OPEN.match(raw):
            carrier = "header"
        elif FENCE_ANCHOR_OPEN.match(raw):
            carrier = "anchor"
        else:
            i += 1
            continue
        start = i
        j = i + 1
        while j < n and not FENCE_CLOSE.match(lines[j].rstrip("\n")):
            j += 1
        if j >= n:
            block = {
                "carrier": carrier,
                "start": start,
                "end": n - 1 if n else start,
                "content": "\n".join(lines[start + 1: n]),
                "unterminated": True,
            }
            (headers if carrier == "header" else anchors).append(block)
            break
        block = {
            "carrier": carrier,
            "start": start,
            "end": j,
            "content": "\n".join(lines[start + 1: j]),
            "unterminated": False,
        }
        (headers if carrier == "header" else anchors).append(block)
        i = j + 1
    return headers, anchors


def compute_body_text(lines: List[str], block: dict) -> str:
    body_lines = lines[: block["start"]] + lines[block["end"] + 1:]
    return "\n".join(body_lines)


def compute_body_hash_from_lines(lines: List[str], block: dict) -> str:
    return sha256_text(compute_body_text(lines, block))


def check_position(lines: List[str], headers: List[dict]) -> Tuple[bool, str]:
    """精确复刻 header_declared._position（AH-POS-1/2/3）。"""
    if len(headers) == 0:
        return False, "no_header"
    if len(headers) > 1:
        return False, f"AH-POS-1: {len(headers)} anchor-header blocks (exactly one required)"
    start = headers[0]["start"]
    n = len(lines)
    i = 0
    if i < n and lines[i].strip() == "---":
        close = None
        for j in range(1, n):
            if lines[j].strip() == "---":
                close = j
                break
        if close is None:
            return False, "AH-POS-3: YAML front matter is not closed by '---'"
        i = close + 1
    while i < n and lines[i].strip() == "":
        i += 1
    if i < n and H1_LINE.match(lines[i]):
        i += 1
    while i < n and lines[i].strip() == "":
        i += 1
    for k in range(0, start):
        if ANY_FENCE.match(lines[k].rstrip("\n")):
            return False, (
                "AH-POS-2: an earlier fenced block starts at line "
                f"{k + 1}; the anchor-header block must be the first fence"
            )
    if i >= n:
        return False, "AH-POS-3: document ends before the anchor-header fence"
    if i != start:
        return False, (
            "AH-POS-3: only optional front matter, at most one H1 and blank "
            f"lines may precede the fence (fence expected at line {i + 1}, "
            f"found at line {start + 1})"
        )
    return True, "ok"


def insertion_index(lines: List[str]) -> int:
    """按 AH-POS 谓词计算可插入位置（0-based line index）。"""
    n = len(lines)
    i = 0
    if i < n and lines[i].strip() == "---":
        close = None
        for j in range(1, n):
            if lines[j].strip() == "---":
                close = j
                break
        if close is None:
            raise BusinessError("草稿 YAML front matter 未闭合（AH-POS-3）")
        i = close + 1
    while i < n and lines[i].strip() == "":
        i += 1
    if i < n and H1_LINE.match(lines[i]):
        i += 1
    while i < n and lines[i].strip() == "":
        i += 1
    for k in range(0, i):
        if ANY_FENCE.match(lines[k].rstrip("\n")):
            raise BusinessError(
                f"草稿在 line {k + 1} 已有 fenced block，位于 anchor-header 允许位置之前（AH-POS-2）"
            )
    return i


def render_header_block(payload: dict) -> List[str]:
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return ["```anchor-header"] + body.split("\n") + ["```"]


def inject_header(text: str, payload: dict) -> str:
    normalized = normalize_text(text)
    lines = normalized.split("\n")
    headers, anchors = scan_blocks(lines)
    if headers or anchors:
        raise BusinessError("草稿已含 ```anchor-header 或 ```anchor 声明块，拒绝重复注入（AH-MULTI/AH-DUAL）")
    idx = insertion_index(lines)
    block = render_header_block(payload)
    return "\n".join(lines[:idx] + block + lines[idx:])


def replace_header_block(text: str, block: dict, payload: dict) -> str:
    normalized = normalize_text(text)
    lines = normalized.split("\n")
    # block 的 start/end 基于同一 normalized.split("\n") 得到
    new_lines = lines[: block["start"]] + render_header_block(payload) + lines[block["end"] + 1:]
    return "\n".join(new_lines)


# ---------------------------------------------------------------------------
# claim 构造
# ---------------------------------------------------------------------------


def build_freeze_claim(
    slug: str,
    doc: str,
    body_hash: str,
    evidence_ref: str,
    evidence_hash: str,
    asserted_at: str,
    asserted_status: str,
) -> dict:
    return {
        "id": make_claim_id(slug, doc),
        "subject": {
            "kind": "document",
            "id": f".eureka/.anchors/specs/{slug}/{doc}",
        },
        "claim_type": "evidence",
        "asserted_status": asserted_status,
        "asserted_by": {"kind": "agent", "actor": "Homura"},
        "asserted_at": asserted_at,
        "generation": 1,
        "supersedes": None,
        "status": "declared",
        "body_hash": body_hash,
        "evidence": [
            {"kind": "file", "ref": evidence_ref, "hash": evidence_hash}
        ],
        "authority": {"kind": "human", "actor": "human", "decided_at": asserted_at},
        "valid_until": {"dependency": body_hash},
        "provenance": "declared",
    }


def build_header_payload(slug: str, claim: dict) -> dict:
    return {"schema": HEADER_SCHEMA, "scope": slug, "claims": [claim]}


# ---------------------------------------------------------------------------
# Schema 校验（jsonschema 可选 + 内建必填/枚举/pattern/额外字段）
# ---------------------------------------------------------------------------


def resolve_schema(explicit: Optional[str]) -> Tuple[Optional[dict], str]:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise BusinessError(f"--schema 文件不存在: {explicit}")
    else:
        path = Path(__file__).resolve().parent / "anchor_header.schema.json"
        if not path.is_file():
            return None, "builtin(no schema file)"
    try:
        schema = json.loads(path.read_bytes().decode("utf-8"))
    except Exception as exc:
        raise BusinessError(f"schema 解析失败: {path} ({exc})") from exc
    return schema, f"jsonschema({path.name})" if Draft7Validator is not None else "builtin(jsonschema unavailable)"


def _builtin_check_claim(claim: Any, idx: int) -> List[str]:
    errs: List[str] = []
    base = f"/claims/{idx}"
    if not isinstance(claim, dict):
        return [f"{base}: claim must be an object"]
    keys = set(claim.keys())
    missing = [k for k in REQUIRED_CLAIM_FIELDS if k not in keys]
    if missing:
        errs.append(f"{base}: missing required fields {missing}")
    extra = keys - set(REQUIRED_CLAIM_FIELDS)
    if extra:
        errs.append(f"{base}: unexpected fields {sorted(extra)}")
    notary = [k for k in NOTARY_FIELDS if k in keys]
    if notary:
        errs.append(f"{base}: notary-derived fields not allowed {notary}")

    cid = claim.get("id")
    if not isinstance(cid, str) or not (1 <= len(cid) <= 200) or not CLAIM_ID_RE.match(cid):
        errs.append(f"{base}/id: invalid id pattern/length")

    subj = claim.get("subject")
    if not isinstance(subj, dict) or set(subj.keys()) != {"kind", "id"}:
        errs.append(f"{base}/subject: must be object with exact keys kind,id")
    else:
        if subj.get("kind") not in SUBJECT_KINDS:
            errs.append(f"{base}/subject/kind: invalid enum")
        sid = subj.get("id")
        if not isinstance(sid, str) or not (1 <= len(sid) <= 300):
            errs.append(f"{base}/subject/id: invalid string length")

    if claim.get("claim_type") not in CLAIM_TYPES:
        errs.append(f"{base}/claim_type: invalid enum")
    ast = claim.get("asserted_status")
    if not isinstance(ast, str) or not (1 <= len(ast) <= 2000):
        errs.append(f"{base}/asserted_status: invalid string length")

    ab = claim.get("asserted_by")
    if not isinstance(ab, dict) or set(ab.keys()) != {"kind", "actor"}:
        errs.append(f"{base}/asserted_by: must be object with exact keys kind,actor")
    else:
        if ab.get("kind") not in ACTOR_KINDS:
            errs.append(f"{base}/asserted_by/kind: invalid enum")
        if not isinstance(ab.get("actor"), str) or not (1 <= len(ab["actor"]) <= 200):
            errs.append(f"{base}/asserted_by/actor: invalid string length")

    if not validate_time_string(claim.get("asserted_at")):
        errs.append(f"{base}/asserted_at: must be RFC3339 date-time with timezone")

    gen = claim.get("generation")
    if not isinstance(gen, int) or isinstance(gen, bool) or gen < 1:
        errs.append(f"{base}/generation: must be integer >= 1")
    sup = claim.get("supersedes")
    if sup is not None and (not isinstance(sup, str) or not (1 <= len(sup) <= 200)):
        errs.append(f"{base}/supersedes: must be null or string 1..200")
    if claim.get("status") not in CLAIM_STATUSES:
        errs.append(f"{base}/status: invalid enum")
    bh = claim.get("body_hash")
    if not isinstance(bh, str) or not SHA256_RE.match(bh):
        errs.append(f"{base}/body_hash: must match sha256:<64hex>")

    ev = claim.get("evidence")
    if not isinstance(ev, list):
        errs.append(f"{base}/evidence: must be array")
    else:
        if len(ev) > 256:
            errs.append(f"{base}/evidence: maxItems 256 exceeded")
        for j, item in enumerate(ev):
            jb = f"{base}/evidence/{j}"
            if not isinstance(item, dict) or set(item.keys()) != {"kind", "ref", "hash"}:
                errs.append(f"{jb}: must be object with exact keys kind,ref,hash")
                continue
            if item.get("kind") not in EVIDENCE_KINDS:
                errs.append(f"{jb}/kind: invalid enum")
            ref = item.get("ref")
            if not isinstance(ref, str) or not (1 <= len(ref) <= 1000):
                errs.append(f"{jb}/ref: invalid string length")
            h = item.get("hash")
            if not isinstance(h, str) or not SHA256_RE.match(h):
                errs.append(f"{jb}/hash: must match sha256:<64hex>")

    auth = claim.get("authority")
    if not isinstance(auth, dict) or set(auth.keys()) != {"kind", "actor", "decided_at"}:
        errs.append(f"{base}/authority: must be object with exact keys kind,actor,decided_at")
    else:
        if auth.get("kind") not in AUTHORITY_KINDS:
            errs.append(f"{base}/authority/kind: invalid enum")
        if not isinstance(auth.get("actor"), str) or not (1 <= len(auth["actor"]) <= 200):
            errs.append(f"{base}/authority/actor: invalid string length")
        if not validate_time_string(auth.get("decided_at")):
            errs.append(f"{base}/authority/decided_at: must be RFC3339 date-time with timezone")

    vu = claim.get("valid_until")
    if not isinstance(vu, dict):
        errs.append(f"{base}/valid_until: must be object")
    else:
        if not set(vu.keys()) <= {"seq", "time", "dependency"}:
            errs.append(f"{base}/valid_until: unexpected fields")
        if not vu or not any(vu.get(k) is not None for k in ("seq", "time", "dependency")):
            errs.append(f"{base}/valid_until: requires seq|time|dependency")
        if "seq" in vu and (not isinstance(vu["seq"], int) or isinstance(vu["seq"], bool) or vu["seq"] < 0):
            errs.append(f"{base}/valid_until/seq: must be integer >= 0")
        if "time" in vu and not validate_time_string(vu["time"]):
            errs.append(f"{base}/valid_until/time: must be date-time")
        if "dependency" in vu and (
            not isinstance(vu["dependency"], str) or not (1 <= len(vu["dependency"]) <= 300)
        ):
            errs.append(f"{base}/valid_until/dependency: invalid string length")

    if claim.get("provenance") not in PROVENANCES:
        errs.append(f"{base}/provenance: invalid enum")
    return errs


def builtin_validate_payload(payload: Any) -> List[str]:
    errs: List[str] = []
    if not isinstance(payload, dict):
        return ["header payload must be a JSON object"]
    keys = set(payload.keys())
    for k in ("schema", "scope", "claims"):
        if k not in keys:
            errs.append(f"missing top-level field: {k}")
    extra = keys - {"schema", "scope", "claims"}
    if extra:
        errs.append(f"unexpected top-level fields: {sorted(extra)}")
    if payload.get("schema") != HEADER_SCHEMA:
        errs.append(f"schema must be {HEADER_SCHEMA!r}, got {payload.get('schema')!r}")
    scope = payload.get("scope")
    if not isinstance(scope, str) or not (1 <= len(scope) <= 256):
        errs.append("scope must be string length 1..256")
    elif not SCOPE_PATTERN.match(scope):
        errs.append(f"scope does not match schema pattern: {scope!r}")
    claims = payload.get("claims")
    if not isinstance(claims, list):
        errs.append("claims must be an array")
    else:
        if len(claims) < 1:
            errs.append("claims requires minItems 1")
        if len(claims) > 1024:
            errs.append("claims exceeds maxItems 1024")
        for idx, claim in enumerate(claims):
            errs.extend(_builtin_check_claim(claim, idx))
    return errs


def validate_payload(payload: Any, schema: Optional[dict]) -> Tuple[List[str], bool]:
    """Returns (errors, jsonschema_used)."""
    errs = list(builtin_validate_payload(payload))
    used = False
    if schema is not None and Draft7Validator is not None:
        try:
            checker = FormatChecker() if FormatChecker is not None else None
            validator = Draft7Validator(schema, format_checker=checker)
            for err in validator.iter_errors(payload):
                errs.append(f"jsonschema: {err.message}")
            used = True
        except Exception as exc:  # pragma: no cover
            errs.append(f"jsonschema validation error: {exc}")
    return sorted(set(errs)), used


# ---------------------------------------------------------------------------
# L-07 placeholder / L-08 self-reference（复刻 validator）
# ---------------------------------------------------------------------------


def placeholder_tokens(value: str) -> Tuple[str, ...]:
    tokens = set()
    if PLACEHOLDER_RE.search(value):
        tokens.add("ANGLE")
    scan = value
    for pattern in _LEGAL_L07_RES:
        scan = pattern.sub(" ", scan)
    upper = scan.upper()
    for token, pattern in _PLACEHOLDER_TOKEN_RES:
        if pattern.search(upper):
            tokens.add(token)
    return tuple(sorted(tokens))


def walk_strings(node: Any) -> List[str]:
    out: List[str] = []
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, dict):
        for v in node.values():
            out.extend(walk_strings(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(walk_strings(v))
    return out


def self_ref_reason(ref: str, doc_name: str, doc_rel: str) -> str:
    r = ref.strip().replace("\\", "/")
    low = r.lower()
    while low.startswith("./"):
        r = r[2:]
        low = r.lower()
    base = doc_name.lower()
    rel = doc_rel.lower()
    if low in ("#anchor", "self"):
        return "self"
    if "/" not in low and low == base:
        return "self"
    if low == rel:
        return "self"
    if low.startswith(".anchors/") or "/.anchors/" in low:
        return "anchors"
    if "状态_标注" in r or "origin=b7" in low or "b7_note" in low or "b7-annotation" in low:
        return "b7"
    return ""


def resolve_evidence_path(
    ref: str,
    repo_root: Path,
    archive_prefix: str,
    archive_lookup_root: Optional[Path],
) -> Tuple[str, Optional[Path]]:
    r = ref.strip().replace("\\", "/")
    if SCHEME_RE.match(r):
        return "network", None
    p = Path(r)
    if p.is_absolute():
        try:
            candidate = p.resolve()
            candidate.relative_to(repo_root.resolve())
        except Exception:
            return "outside", None
        if not candidate.is_file():
            return "missing", candidate
        return "ok", candidate
    parts = [x for x in r.split("/") if x not in ("", ".")]
    if not parts or ".." in parts:
        return "outside", None
    if archive_lookup_root is not None and r.startswith(archive_prefix):
        prefix_parts = [x for x in archive_prefix.split("/") if x]
        rest = parts[len(prefix_parts):]
        candidate = archive_lookup_root.joinpath(*rest) if rest else archive_lookup_root
    else:
        candidate = repo_root.joinpath(*parts)
    if not candidate.is_file():
        return "missing", candidate
    return "ok", candidate


# ---------------------------------------------------------------------------
# 本地 scope registry（`.eureka/.anchors/scopes.yaml`）
# ---------------------------------------------------------------------------


def registry_scope_names(text: str) -> set:
    names = set()
    if _yaml is not None:
        try:
            data = _yaml.safe_load(text)
            if isinstance(data, dict) and isinstance(data.get("scopes"), list):
                for entry in data["scopes"]:
                    if not isinstance(entry, dict):
                        continue
                    if isinstance(entry.get("scope"), str):
                        names.add(norm_scope(entry["scope"]))
                    for alias in entry.get("aliases") or []:
                        if isinstance(alias, str):
                            names.add(norm_scope(alias))
                return names
        except Exception:
            pass
    for match in re.finditer(r"(?m)^\s*-\s*scope:\s*[\"']?([^\"'\n#]+?)[\"']?\s*(?:#.*)?$", text):
        names.add(norm_scope(match.group(1)))
    return names


def scope_entry_lines(slug: str, task: str) -> List[str]:
    q = lambda s: json.dumps(s, ensure_ascii=False)
    desc = (
        f"锚点固定任务 scope（Homura anchor_freeze 本地注册）：任务 {task}；"
        "固定正式区与草稿归档区的唯一 L-02 解析入口。"
    )
    return [
        f"  - scope: {q(slug)}",
        f"    project: {q(slug)}",
        "    line: null",
        "    phase: null",
        "    environment: null",
        "    owner: Homura",
        "    status: active",
        "    parent: null",
        f"    description: {q(desc)}",
        "    allowed_path_prefixes:",
        f"      - {q(f'.eureka/.anchors/specs/{task}/')}",
        f"      - {q(f'.eureka/specs/_draft-archive/{task}/')}",
        "    aliases: []",
        "    supersedes: []",
    ]


def new_registry_text(slug: str, task: str, date_str: str) -> str:
    entry = "\n".join(scope_entry_lines(slug, task))
    return (
        "# Eureka Scope Registry (scope/v1) —— 本地工程仓 scope 注册表\n"
        "version: scope/v1\n"
        "registry_id: eureka-scope-registry\n"
        "owner: Homura\n"
        "maintainer_leaf: Homura\n"
        f'updated_at: "{date_str}"\n'
        "authority_note: >-\n"
        "  L-02 的唯一真相源。anchor 声明块的 scope 必须能由本注册表解析为已注册 scope；\n"
        "  Homura 固定（anchor_freeze.py）在本地工程仓创建/追加任务 scope。\n"
        "scope_string_form:\n"
        '  grammar: "<project>/<line>[/<phase>][@<environment>]"\n'
        "  normalization:\n"
        "    trim: true\n"
        "    unify_slashes: true\n"
        "    case_insensitive_match: true\n"
        "    strip_repo_root: true\n"
        "  match_semantics:\n"
        "    path_derivation: segment_prefix\n"
        "scopes:\n"
        f"{entry}\n"
        "derivation:\n"
        '  order: "prefix_length_desc_then_rule_id_asc"\n'
        "  on_no_match: null\n"
        "  on_ambiguous: reject\n"
        "  rule_id_on_no_match: S-DERIVE-NOMATCH\n"
        "  rule_id_on_ambiguous: S-DERIVE-AMBIGUOUS\n"
        "derivation_rules: []\n"
        "unknown_scope_policy:\n"
        "  action: reject\n"
        "  active_set: false\n"
        "  quarantine_only: true\n"
        '  quarantine_bucket: "legacy/quarantine"\n'
        "  rule_id: S-UNKNOWN-SCOPE\n"
    )


def ensure_scope_registered(
    existing_text: Optional[str], slug: str, task: str, date_str: str
) -> Tuple[str, bool]:
    """Return (new_text, changed). 不存在 -> 创建；同名 scope 已存在 -> 不重复。"""
    if existing_text is None:
        return new_registry_text(slug, task, date_str), True
    names = registry_scope_names(existing_text)
    if norm_scope(slug) in names:
        return existing_text, False
    lines = normalize_text(existing_text).split("\n")
    entry = scope_entry_lines(slug, task)
    idx = None
    for i, line in enumerate(lines):
        if re.match(r"^scopes:\s*(\[\s*\])?\s*(#.*)?$", line):
            idx = i
            break
    if idx is None:
        raise BusinessError("既有 .eureka/.anchors/scopes.yaml 缺少顶层 scopes: 键，无法安全追加")
    scopes_line = lines[idx]
    empty_match = re.match(r"^(scopes:\s*)\[\s*\](\s*#.*)?$", scopes_line)
    if empty_match:
        new_lines = (
            lines[:idx]
            + ["scopes:" + (empty_match.group(2) or "")]
            + entry
            + lines[idx + 1:]
        )
    elif re.match(r"^scopes:\s*$", scopes_line):
        last_content = idx
        j = idx + 1
        while j < len(lines):
            line = lines[j]
            if line.strip() == "" or line.lstrip().startswith("#"):
                j += 1
                continue
            if line[:1] in (" ", "\t"):
                last_content = j
                j += 1
                continue
            break
        insert_at = last_content + 1 if last_content > idx else idx + 1
        new_lines = lines[:insert_at] + entry + lines[insert_at:]
    else:
        raise BusinessError(
            "既有 .eureka/.anchors/scopes.yaml 的 scopes: 不是块序列，无法安全文本追加"
        )
    text = "\n".join(new_lines)
    text = re.sub(r'(?m)^updated_at:.*$', f'updated_at: "{date_str}"', text, count=1)
    return text, True


# ---------------------------------------------------------------------------
# README 固定登记表
# ---------------------------------------------------------------------------


REG_TABLE_HEADER = "| 任务 | 固定时间 | 批准依据 | FREEZE 路径 | 状态 |"
REG_TABLE_SEP = "|---|---|---|---|---|"


def _md_escape(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def new_readme_text(task: str, now: str, approval_ref: str, freeze_rel: str) -> str:
    row = (
        f"| {_md_escape(task)} | {_md_escape(now)} | {_md_escape(approval_ref)} | "
        f"{_md_escape(freeze_rel)} | frozen |"
    )
    return (
        "# .anchors —— 锚点主收纳（eureka 形态）\n"
        "\n"
        "> 本文件由 `anchor_freeze.py` 在缺失时初始化；固定登记表记录任务锚点固定。\n"
        "\n"
        "## 分区\n"
        "\n"
        "| 区 | 内容 | 写者 / 纪律 |\n"
        "|---|---|---|\n"
        "| `specs/<task>/` | 固定正式副本（任务四锚 + note，注入 `anchor-header/v1` 机械头；`FREEZE.json` 记录固定/更新） | Homura 固定（`anchor_freeze.py`）；固定后为权威 |\n"
        "| `../../specs/<task>/` | 草稿工作区（规划态） | 任意线程起草；固定成功后整体移入 `../../specs/_draft-archive/<task>/` |\n"
        "| `documents/` | 锚点文档 / 冻结文档 | 按锚点域纪律 |\n"
        "| `state/` | 运行时状态锚点 | Homura 唯一写域 |\n"
        "| `craft/` | 实现工艺锚点族（按域分册） | rules-8 收纳 / 写入 / 路由纪律 |\n"
        "| `.anchor-drafts/` | 其他锚点草稿区 | 起草任意线程；冻结归 Homura |\n"
        "\n"
        "## 固定登记表\n"
        "\n"
        f"{REG_TABLE_HEADER}\n"
        f"{REG_TABLE_SEP}\n"
        f"{row}\n"
    )


def update_readme_text(
    existing: Optional[str], task: str, now: str, approval_ref: str, freeze_rel: str
) -> str:
    if existing is None:
        return new_readme_text(task, now, approval_ref, freeze_rel)
    row = (
        f"| {_md_escape(task)} | {_md_escape(now)} | {_md_escape(approval_ref)} | "
        f"{_md_escape(freeze_rel)} | frozen |"
    )
    text = normalize_text(existing)
    lines = text.split("\n")
    head = None
    for i, line in enumerate(lines):
        if line.strip().startswith("#") and "固定登记表" in line:
            head = i
            break
    if head is not None:
        thead = None
        for j in range(head + 1, len(lines)):
            stripped = lines[j].strip()
            if stripped.startswith("|") and "任务" in stripped:
                thead = j
                break
            if lines[j].startswith("#"):
                break
        if thead is not None:
            last = thead
            k = thead + 1
            while k < len(lines) and lines[k].strip().startswith("|"):
                last = k
                k += 1
            return "\n".join(lines[: last + 1] + [row] + lines[last + 1:])
        # heading without table
        insertion = ["", REG_TABLE_HEADER, REG_TABLE_SEP, row]
        return "\n".join(lines[: head + 1] + insertion + lines[head + 1:])
    if not text.endswith("\n"):
        text += "\n"
    if text and not text.endswith("\n\n"):
        text += "\n"
    return (
        text
        + "## 固定登记表\n\n"
        + REG_TABLE_HEADER + "\n" + REG_TABLE_SEP + "\n" + row + "\n"
    )


# ---------------------------------------------------------------------------
# 自校验（builtin；复刻 validator 判据）
# ---------------------------------------------------------------------------


def run_self_check(
    repo_root: Path,
    slug: str,
    target_root: Path,
    archive_root: Path,
    expected_body_hashes: Dict[str, str],
    originals: Optional[Dict[str, bytes]],
    schema: Optional[dict],
    registry_text: Optional[str],
    archive_lookup_root: Optional[Path],
    strict_identity: bool = True,
) -> Tuple[List[dict], bool]:
    """返回 (checks, jsonschema_used)；失败抛 ValidationFailure。"""
    checks: List[dict] = []
    errors: List[str] = []
    jsonschema_used = False

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})
        if not ok:
            errors.append(f"{name}: {detail}")

    if registry_text is None:
        reg_path = repo_root / ".eureka" / ".anchors" / "scopes.yaml"
        registry_text = read_utf8(reg_path, "scope registry") if reg_path.is_file() else ""
    names = registry_scope_names(registry_text)

    archive_prefix = f".eureka/specs/_draft-archive/{slug}/"
    for doc in FIVE_DOCS:
        path = target_root / doc
        if not path.is_file():
            add(f"{doc}:exists", False, "target document missing")
            continue
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError as exc:
            add(f"{doc}:utf8", False, str(exc))
            continue
        normalized = normalize_text(text)
        lines = normalized.split("\n")
        headers, anchors = scan_blocks(lines)
        add(
            f"{doc}:header_unique",
            len(headers) == 1 and len(anchors) == 0,
            f"headers={len(headers)} anchors={len(anchors)}",
        )
        if len(headers) != 1:
            continue
        hb = headers[0]
        if hb.get("unterminated"):
            add(f"{doc}:header_position", False, "unterminated anchor-header fence")
            continue
        pos_ok, pos_reason = check_position(lines, headers)
        add(f"{doc}:header_position", pos_ok, pos_reason)
        try:
            payload = json.loads(hb["content"])
        except Exception as exc:
            add(f"{doc}:header_json", False, f"invalid JSON: {exc}")
            continue
        schema_errs, used = validate_payload(payload, schema)
        jsonschema_used = jsonschema_used or used
        add(f"{doc}:schema", not schema_errs, "; ".join(schema_errs[:6]) or "ok")
        if not isinstance(payload, dict):
            continue
        scope = payload.get("scope")
        scope_registered = isinstance(scope, str) and bool(scope.strip()) and norm_scope(scope) in names
        scope_ok = scope_registered and (scope == slug if strict_identity else True)
        add(
            f"{doc}:scope",
            scope_ok,
            f"scope={scope!r} registered={scope_registered}",
        )
        claims = payload.get("claims")
        if not isinstance(claims, list) or len(claims) != 1 or not isinstance(claims[0], dict):
            add(f"{doc}:one_claim", False, f"claims count={len(claims) if isinstance(claims, list) else 'n/a'}")
            continue
        add(f"{doc}:one_claim", True, "1 claim")
        claim = claims[0]

        body_text = compute_body_text(lines, hb)
        computed_hash = sha256_text(body_text)
        add(
            f"{doc}:body_hash",
            claim.get("body_hash") == computed_hash,
            f"declared={claim.get('body_hash')} computed={computed_hash}",
        )
        if doc in expected_body_hashes:
            add(
                f"{doc}:body_hash_expected",
                computed_hash == expected_body_hashes[doc],
                f"expected={expected_body_hashes[doc]} computed={computed_hash}",
            )
        if originals is not None and doc in originals:
            orig_text = normalize_text(originals[doc].decode("utf-8"))
            add(f"{doc}:body_matches_draft", body_text == orig_text, "body text equals draft body")

        target_rel = f".eureka/.anchors/specs/{slug}/{doc}"
        cid = claim.get("id")
        if strict_identity:
            id_ok = cid == make_claim_id(slug, doc)
        else:
            id_ok = isinstance(cid, str) and bool(CLAIM_ID_RE.match(cid))
        add(f"{doc}:claim_id", id_ok, f"id={cid!r}")
        subj = claim.get("subject")
        add(
            f"{doc}:subject",
            isinstance(subj, dict)
            and subj.get("kind") == "document"
            and subj.get("id") == target_rel,
            f"subject={subj!r}",
        )
        gen = claim.get("generation")
        sup = claim.get("supersedes")
        if gen == 1:
            add(f"{doc}:l06_generation", sup is None, f"generation=1 supersedes={sup!r}")
        else:
            add(
                f"{doc}:l06_generation",
                isinstance(gen, int)
                and not isinstance(gen, bool)
                and gen >= 2
                and sup == claim.get("id"),
                f"generation={gen!r} supersedes={sup!r}",
            )
        ct = claim.get("claim_type")
        st = claim.get("status")
        auth = claim.get("authority")
        auth_kind = auth.get("kind") if isinstance(auth, dict) else None
        vu = claim.get("valid_until")
        has_window = isinstance(vu, dict) and any(
            vu.get(k) is not None for k in ("seq", "time", "dependency")
        )
        if ct == "closure":
            add(
                f"{doc}:l04_closure_authority",
                auth_kind in ("human", "gn004"),
                f"authority.kind={auth_kind!r}",
            )
            add(f"{doc}:l05_closure_valid_until", has_window, f"valid_until={vu!r}")
        if st == "closed":
            add(
                f"{doc}:closed_semantics",
                ct == "closure" and auth_kind in ("human", "gn004") and has_window,
                f"claim_type={ct!r} authority.kind={auth_kind!r} has_window={has_window}",
            )
        if st == "declared":
            add(f"{doc}:declared_semantics", ct == "evidence", f"claim_type={ct!r}")

        ev = claim.get("evidence")
        if not isinstance(ev, list) or len(ev) < 1:
            add(f"{doc}:evidence", False, "evidence must be non-empty list")
        else:
            ev_ok = True
            details: List[str] = []
            for j, item in enumerate(ev):
                if not isinstance(item, dict) or not isinstance(item.get("ref"), str):
                    ev_ok = False
                    details.append(f"evidence[{j}] invalid")
                    continue
                ref = item["ref"]
                why = self_ref_reason(ref, doc, target_rel)
                if why:
                    ev_ok = False
                    details.append(f"evidence[{j}] L-08 {why}: {ref}")
                    continue
                status, resolved = resolve_evidence_path(
                    ref, repo_root, archive_prefix, archive_lookup_root
                )
                if status != "ok" or resolved is None:
                    ev_ok = False
                    details.append(f"evidence[{j}] {status}: {ref}")
                    continue
                computed = sha256_bytes(resolved.read_bytes())
                if item.get("hash") != computed:
                    ev_ok = False
                    details.append(
                        f"evidence[{j}] hash mismatch declared={item.get('hash')} computed={computed} ref={ref}"
                    )
            add(f"{doc}:evidence", ev_ok, "; ".join(details) or "ok")

        toks = set()
        for value in walk_strings(claim):
            toks.update(placeholder_tokens(value))
        add(f"{doc}:l07_no_placeholder", not toks, f"tokens={sorted(toks)}")

    if originals is not None:
        if not archive_root.is_dir():
            add("archive:exists", False, f"archive dir missing: {archive_root}")
        else:
            add("archive:exists", True, str(archive_root))
            ark_ok = True
            ark_detail = "draft bytes preserved in archive"
            for doc in FIVE_DOCS:
                ap = archive_root / doc
                if not ap.is_file() or ap.read_bytes() != originals[doc]:
                    ark_ok = False
                    ark_detail = f"archive draft mismatch: {doc}"
                    break
            add("archive:draft_bytes", ark_ok, ark_detail)

    if errors:
        raise ValidationFailure("self-check failed: " + " | ".join(errors[:10]))
    return checks, jsonschema_used


# ---------------------------------------------------------------------------
# app 仓 validator（可选）
# ---------------------------------------------------------------------------


def resolve_validator(explicit: Optional[str]) -> Optional[Path]:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise BusinessError(f"--validator 文件不存在: {explicit}")
        return path.resolve()
    candidate = Path(__file__).resolve().parent.parent / "validators" / "anchor_validate.py"
    if candidate.is_file():
        return candidate.resolve()
    return None


def run_external_validator(
    validator_path: Path,
    repo_root: Path,
    target_root: Path,
    registry_path: Path,
    docs: Sequence[str],
) -> dict:
    if not registry_path.is_file():
        return {
            "executed": False,
            "path": str(validator_path),
            "reason": "registry missing",
        }
    with tempfile.TemporaryDirectory(prefix="anchor_freeze_val_") as td:
        json_out = Path(td) / "out.json"
        cmd = [
            sys.executable,
            str(validator_path),
            *[str(target_root / d) for d in docs],
            "--registry",
            str(registry_path),
            "--repo-root",
            str(repo_root),
            "--json-out",
            str(json_out),
            "--quiet",
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            return {
                "executed": True,
                "path": str(validator_path),
                "command": [str(validator_path), str(target_root), "--registry", str(registry_path), "--repo-root", str(repo_root)],
                "returncode": None,
                "verdict": "TIMEOUT",
                "summary": None,
                "violations": ["validator timed out after 60s"],
            }
        payload = None
        if json_out.is_file():
            try:
                payload = json.loads(json_out.read_bytes().decode("utf-8"))
            except Exception:
                payload = None
        verdict = payload.get("verdict") if isinstance(payload, dict) else None
        summary = payload.get("summary") if isinstance(payload, dict) else None
        violations: List[str] = []
        if isinstance(payload, dict):
            for res in payload.get("results", []) or []:
                for v in res.get("violations", []) or []:
                    if v.get("severity") == "block" or v.get("severity") == "warn":
                        violations.append(
                            f"{v.get('rule')} {v.get('path')}:{v.get('line')} {v.get('message')}"
                        )
        ok = proc.returncode == 0 and verdict == "PASS" and (summary or {}).get("block", 0) == 0
        return {
            "executed": True,
            "ok": ok,
            "path": str(validator_path),
            "command": [
                "python",
                str(validator_path),
                *[str(target_root / d) for d in docs],
                "--registry",
                str(registry_path),
                "--repo-root",
                str(repo_root),
            ],
            "returncode": proc.returncode,
            "verdict": verdict,
            "summary": summary,
            "violations": violations[:10],
            "stderr": (proc.stderr or "").strip()[-500:],
        }


# ---------------------------------------------------------------------------
# 事务化写盘 helper
# ---------------------------------------------------------------------------


class _CommitState:
    def __init__(self) -> None:
        self.created_dirs: List[Path] = []
        self.target_created = False
        self.archive_moved = False
        self.registry_backup: Optional[bytes] = None
        self.registry_backed = False
        self.registry_touched = False
        self.readme_backup: Optional[bytes] = None
        self.readme_backed = False
        self.readme_touched = False
        self.freeze_written = False

    def mkdir(self, path: Path) -> None:
        if path.is_dir():
            return
        parent = path.parent
        if not parent.is_dir():
            self.mkdir(parent)
        path.mkdir(parents=True, exist_ok=True)
        self.created_dirs.append(path)


def rollback_commit(
    state: _CommitState,
    source_root: Path,
    target_root: Path,
    archive_root: Path,
    registry_path: Path,
    readme_path: Path,
) -> None:
    try:
        if state.freeze_written:
            freeze = target_root / "FREEZE.json"
            if freeze.is_file():
                freeze.unlink()
    except Exception:
        pass
    try:
        if state.readme_touched:
            if state.readme_backed and state.readme_backup is not None:
                atomic_write(readme_path, state.readme_backup)
            elif not state.readme_backed and readme_path.is_file():
                readme_path.unlink()
    except Exception:
        pass
    try:
        if state.registry_touched:
            if state.registry_backed and state.registry_backup is not None:
                atomic_write(registry_path, state.registry_backup)
            elif not state.registry_backed and registry_path.is_file():
                registry_path.unlink()
    except Exception:
        pass
    try:
        if state.archive_moved and archive_root.exists():
            if not source_root.exists():
                source_root.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(archive_root), str(source_root))
    except Exception:
        pass
    try:
        if state.target_created and target_root.exists():
            shutil.rmtree(target_root, ignore_errors=True)
    except Exception:
        pass
    for d in reversed(state.created_dirs):
        try:
            d.rmdir()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# freeze
# ---------------------------------------------------------------------------


def cmd_freeze(args: argparse.Namespace) -> dict:
    approval_ref = require_approval_ref(args.approval_ref)
    slug = require_task_slug(args.task)
    asserted_status = require_asserted_status(args.asserted_status or "未闭合")
    now = resolve_now(args.now)
    repo_root = locate_repo_root(args.root)
    eureka = repo_root / ".eureka"
    source_root = eureka / "specs" / slug
    archive_root = eureka / "specs" / "_draft-archive" / slug
    target_root = eureka / ".anchors" / "specs" / slug

    if target_root.exists():
        raise BusinessError(
            f"固定目标已存在: {target_root}；已固定任务更新请使用 renew 子命令"
        )
    if archive_root.exists():
        raise BusinessError(f"草稿归档目标已存在: {archive_root}")
    if not source_root.is_dir():
        raise BusinessError(f"源草稿目录不存在: {source_root}")
    missing = [d for d in FIVE_DOCS if not (source_root / d).is_file()]
    if missing:
        raise BusinessError(f"源草稿缺少必需文档: {missing} ({source_root})")

    schema, schema_desc = resolve_schema(args.schema)
    validator_path = resolve_validator(args.validator)

    originals: Dict[str, bytes] = {}
    original_texts: Dict[str, str] = {}
    for doc in FIVE_DOCS:
        raw = (source_root / doc).read_bytes()
        originals[doc] = raw
        original_texts[doc] = read_utf8(source_root / doc, f"草稿 {doc}")

    # 构造 header 注入文本（内存）
    injected: Dict[str, str] = {}
    expected_body: Dict[str, str] = {}
    claims_by_doc: Dict[str, dict] = {}
    for doc in FIVE_DOCS:
        text = original_texts[doc]
        normalized = normalize_text(text)
        body_hash = sha256_text(normalized)
        expected_body[doc] = body_hash
        ev_ref = f".eureka/specs/_draft-archive/{slug}/{doc}"
        ev_hash = sha256_bytes(originals[doc])
        claim = build_freeze_claim(
            slug, doc, body_hash, ev_ref, ev_hash, now, asserted_status
        )
        claims_by_doc[doc] = claim
        payload = build_header_payload(slug, claim)
        injected[doc] = inject_header(text, payload)

    # 列出整树文件（包括 research/ 等）
    draft_rel_files = sorted(
        p.relative_to(source_root).as_posix()
        for p in source_root.rglob("*")
        if p.is_file()
    )

    registry_path = eureka / ".anchors" / "scopes.yaml"
    existing_registry_text = (
        read_utf8(registry_path, "scope registry") if registry_path.is_file() else None
    )
    new_registry, registry_changed = ensure_scope_registered(
        existing_registry_text, slug, slug, now[:10]
    )

    state = _CommitState()
    tmpdir = tempfile.mkdtemp(prefix="anchor_freeze_stage_")
    freeze_id = f"freeze-{slug}-{datetime.fromisoformat(now).strftime('%Y%m%dT%H%M%S')}"
    summary: dict = {}
    try:
        stage_target = Path(tmpdir) / "target"
        stage_archive = Path(tmpdir) / "archive"
        shutil.copytree(source_root, stage_target)
        shutil.copytree(source_root, stage_archive)
        for doc in FIVE_DOCS:
            (stage_target / doc).write_bytes(injected[doc].encode("utf-8"))

        # 预校验（临时区，不影响工程仓）
        pre_checks, _ = run_self_check(
            repo_root,
            slug,
            stage_target,
            stage_archive,
            expected_body,
            originals,
            schema,
            new_registry,
            stage_archive,
        )

        # 事务提交
        state.mkdir(target_root.parent)
        state.target_created = True
        shutil.copytree(stage_target, target_root)

        if registry_changed:
            if registry_path.is_file():
                state.registry_backup = registry_path.read_bytes()
                state.registry_backed = True
            else:
                state.registry_backed = False
            state.mkdir(registry_path.parent)
            atomic_write(registry_path, new_registry.encode("utf-8"))
            state.registry_touched = True

        state.mkdir(archive_root.parent)
        shutil.move(str(source_root), str(archive_root))
        state.archive_moved = True

        validator_result = None
        if validator_path is not None:
            validator_result = run_external_validator(
                validator_path, repo_root, target_root, registry_path, FIVE_DOCS
            )
            if validator_result.get("executed") and not validator_result.get("ok"):
                raise ValidationFailure(
                    "anchor_validate failed: "
                    f"rc={validator_result.get('returncode')} verdict={validator_result.get('verdict')} "
                    f"violations={validator_result.get('violations')}"
                )

        # 提交后自校验（真实路径）
        post_checks, js_used = run_self_check(
            repo_root,
            slug,
            target_root,
            archive_root,
            expected_body,
            originals,
            schema,
            None,
            None,
        )

        method_parts = ["builtin self-check"]
        if js_used:
            method_parts.append(schema_desc if schema_desc.startswith("jsonschema") else "jsonschema(anchor_header.schema.json)")
        elif schema is not None:
            method_parts.append(schema_desc)
        if validator_result and validator_result.get("executed"):
            method_parts.append("anchor_validate(validator)")

        validation_obj = {
            "method": " + ".join(method_parts),
            "result": "PASS",
            "checks": post_checks,
            "validator": (
                {
                    "executed": bool(validator_result.get("executed")),
                    "path": validator_result.get("path"),
                    "command": validator_result.get("command"),
                    "returncode": validator_result.get("returncode"),
                    "verdict": validator_result.get("verdict"),
                    "summary": validator_result.get("summary"),
                }
                if validator_result is not None
                else {"executed": False, "path": None, "reason": "no validator available"}
            ),
        }

        files_entries = []
        for doc in FIVE_DOCS:
            fixed_path = target_root / doc
            claim = claims_by_doc[doc]
            files_entries.append(
                {
                    "path": f".eureka/.anchors/specs/{slug}/{doc}",
                    "role": DOC_ROLES[doc],
                    "body_hash": claim["body_hash"],
                    "file_sha256": sha256_bytes(fixed_path.read_bytes()),
                    "claim_id": claim["id"],
                    "generation": claim["generation"],
                    "claim_status": claim["status"],
                    "original_draft_sha256": sha256_bytes(originals[doc]),
                    "header_injected": True,
                }
            )

        freeze_obj = {
            "freeze_id": freeze_id,
            "task": slug,
            "kind": "spec-freeze",
            "frozen_at_local": now,
            "actor": "Homura",
            "authority": {
                "source": "human",
                "approval_ref": approval_ref,
                "approved_objects": ["body (5 docs)", "all draft files (tree copy)"],
            },
            "source_root": f".eureka/specs/{slug}",
            "archive_root": f".eureka/specs/_draft-archive/{slug}",
            "target_root": f".eureka/.anchors/specs/{slug}",
            "copy_mode": "正文逐字节复制 + 固定时注入 anchor-header（剔除 header 后正文 LF 归一与草稿逐字节一致）",
            "scope": slug,
            "scope_registry": ".eureka/.anchors/scopes.yaml",
            "files": files_entries,
            "validation": validation_obj,
            "archived_drafts": [
                f".eureka/specs/_draft-archive/{slug}/{rel}" for rel in draft_rel_files
            ],
            "state_after_freeze": {
                "anchor_handover": "已闭合（固定正式副本已建立；正式区为权威）",
                "task_three_value": asserted_status,
                "next": "关键进展变化时使用 renew 更新 generation/status，并保持 body_hash 与正文一致",
            },
            "history": [
                {
                    "event": "freeze",
                    "at": now,
                    "actor": "Homura",
                    "approval_ref": approval_ref,
                    "freeze_id": freeze_id,
                    "status": "declared",
                    "asserted_status": asserted_status,
                    "scope": slug,
                    "generation": 1,
                    "files": [
                        {
                            "doc": doc,
                            "claim_id": claims_by_doc[doc]["id"],
                            "body_hash": claims_by_doc[doc]["body_hash"],
                            "file_sha256": sha256_bytes(originals[doc]),
                        }
                        for doc in FIVE_DOCS
                    ],
                }
            ],
            "notes": [
                "固定由 Homura 执行：整树复制到正式区（含 research 等全部文件），5 件文档顶部注入唯一 anchor-header/v1（一篇一 claim）。",
                "header 为固定元数据写入；批准对象=正文（剔除 header 后与归档草稿正文 LF 归一逐字节一致）。",
                "evidence 指向草稿归档路径 .eureka/specs/_draft-archive/<task>/<file>，hash 为其原始字节 sha256。",
                "草稿目录固定成功后整体移动至 .eureka/specs/_draft-archive/<task>/；正式区为权威。",
            ],
        }
        atomic_write(
            target_root / "FREEZE.json",
            (json.dumps(freeze_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
        state.freeze_written = True

        # README 固定登记表
        readme_path = eureka / ".anchors" / "README.md"
        readme_existing = (
            read_utf8(readme_path, "anchors README") if readme_path.is_file() else None
        )
        if readme_path.is_file():
            state.readme_backup = readme_path.read_bytes()
            state.readme_backed = True
        state.mkdir(readme_path.parent)
        new_readme = update_readme_text(
            readme_existing,
            slug,
            now,
            approval_ref,
            f".eureka/.anchors/specs/{slug}/FREEZE.json",
        )
        atomic_write(readme_path, new_readme.encode("utf-8"))
        state.readme_touched = True

        summary = {
            "ok": True,
            "command": "freeze",
            "task": slug,
            "freeze_id": freeze_id,
            "scope": slug,
            "asserted_status": asserted_status,
            "approval_ref": approval_ref,
            "now": now,
            "source_root": f".eureka/specs/{slug}",
            "archive_root": f".eureka/specs/_draft-archive/{slug}",
            "target_root": f".eureka/.anchors/specs/{slug}",
            "freeze_json": f".eureka/.anchors/specs/{slug}/FREEZE.json",
            "scope_registry": ".eureka/.anchors/scopes.yaml",
            "scope_registry_changed": registry_changed,
            "files": [
                {
                    "doc": doc,
                    "claim_id": claims_by_doc[doc]["id"],
                    "generation": 1,
                    "status": "declared",
                    "body_hash": claims_by_doc[doc]["body_hash"],
                    "file_sha256": next(
                        f["file_sha256"] for f in files_entries if f["path"].endswith("/" + doc)
                    ),
                }
                for doc in FIVE_DOCS
            ],
            "archived_drafts": freeze_obj["archived_drafts"],
            "validation": {
                "method": validation_obj["method"],
                "result": "PASS",
                "checks": post_checks,
                "validator": validation_obj["validator"],
            },
        }
        return summary
    except Exception:
        rollback_commit(
            state, source_root, target_root, archive_root, registry_path, eureka / ".anchors" / "README.md"
        )
        raise
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# renew
# ---------------------------------------------------------------------------


def _normalize_doc_names(values: Optional[Sequence[str]]) -> List[str]:
    if not values:
        return list(FIVE_DOCS)
    out: List[str] = []
    for raw in values:
        name = str(raw).strip()
        if not name:
            raise BusinessError("--doc 不能为空")
        if not name.endswith(".md"):
            name = name + ".md"
        if name not in FIVE_DOCS:
            raise BusinessError(f"--doc 必须是 {list(FIVE_DOCS)} 之一，收到 {raw!r}")
        if name not in out:
            out.append(name)
    return out


def cmd_renew(args: argparse.Namespace) -> dict:
    approval_ref = require_approval_ref(args.approval_ref)
    slug = require_task_slug(args.task)
    if args.status not in ("declared", "closed"):
        raise BusinessError("--status 必须是 declared 或 closed")
    asserted_status = require_asserted_status(args.asserted_status)
    now = resolve_now(args.now)
    docs = _normalize_doc_names(args.doc)
    repo_root = locate_repo_root(args.root)
    eureka = repo_root / ".eureka"
    target_root = eureka / ".anchors" / "specs" / slug
    archive_root = eureka / "specs" / "_draft-archive" / slug
    registry_path = eureka / ".anchors" / "scopes.yaml"
    freeze_path = target_root / "FREEZE.json"

    if not target_root.is_dir():
        raise BusinessError(f"固定目标不存在: {target_root}（未 freeze，不能 renew）")
    if not freeze_path.is_file():
        raise BusinessError(f"FREEZE.json 不存在: {freeze_path}")
    missing = [d for d in FIVE_DOCS if not (target_root / d).is_file()]
    if missing:
        raise BusinessError(f"固定目标缺少必需文档: {missing}")

    schema, schema_desc = resolve_schema(args.schema)
    validator_path = resolve_validator(args.validator)

    backups: Dict[str, bytes] = {}
    old_body_hashes: Dict[str, str] = {}
    new_texts: Dict[str, str] = {}
    renew_entries: List[dict] = []
    existing_claims: Dict[str, dict] = {}

    for doc in FIVE_DOCS:
        path = target_root / doc
        raw = path.read_bytes()
        backups[doc] = raw
        text = read_utf8(path, f"固定件 {doc}")
        lines = normalize_text(text).split("\n")
        headers, anchors = scan_blocks(lines)
        if len(headers) != 1 or anchors:
            raise BusinessError(
                f"{doc} 机械头不合法：headers={len(headers)} anchors={len(anchors)}（需恰好 1 个 anchor-header）"
            )
        hb = headers[0]
        if hb.get("unterminated"):
            raise BusinessError(f"{doc} anchor-header fence 未闭合")
        try:
            payload = json.loads(hb["content"])
        except Exception as exc:
            raise BusinessError(f"{doc} anchor-header JSON 解析失败: {exc}") from exc
        if not isinstance(payload, dict):
            raise BusinessError(f"{doc} anchor-header 不是 JSON 对象")
        old_hash = compute_body_hash_from_lines(lines, hb)
        old_body_hashes[doc] = old_hash
        if doc not in docs:
            # 未指定的文档保持原样（仍做基本结构备份）
            claims = payload.get("claims")
            if isinstance(claims, list) and claims and isinstance(claims[0], dict):
                existing_claims[doc] = claims[0]
            continue
        claims = payload.get("claims")
        if not isinstance(claims, list) or len(claims) != 1 or not isinstance(claims[0], dict):
            raise BusinessError(f"{doc} 必须一篇一 claim（当前 claims 数={len(claims) if isinstance(claims, list) else 'n/a'}）")
        old_claim = claims[0]
        existing_claims[doc] = old_claim
        old_gen = old_claim.get("generation")
        if not isinstance(old_gen, int) or isinstance(old_gen, bool) or old_gen < 1:
            raise BusinessError(f"{doc} 既有 generation 非法: {old_gen!r}")
        old_id = old_claim.get("id")
        if not isinstance(old_id, str) or not old_id:
            raise BusinessError(f"{doc} 既有 claim 缺少 id")
        new_gen = old_gen + 1
        new_claim = copy.deepcopy(old_claim)
        new_claim["generation"] = new_gen
        new_claim["supersedes"] = old_id
        new_claim["status"] = args.status
        new_claim["claim_type"] = "closure" if args.status == "closed" else "evidence"
        new_claim["asserted_status"] = asserted_status
        new_claim["asserted_by"] = {"kind": "agent", "actor": "Homura"}
        new_claim["asserted_at"] = now
        new_claim["body_hash"] = old_hash
        new_claim["authority"] = {"kind": "human", "actor": "human", "decided_at": now}
        new_claim["valid_until"] = {"dependency": old_hash}
        new_claim.setdefault("provenance", "declared")
        new_payload = copy.deepcopy(payload)
        new_payload["claims"] = [new_claim]
        new_text = replace_header_block(text, hb, new_payload)
        # 正文不变断言（LF 归一后剔除 header 的文本必须与旧正文一致）
        new_lines = normalize_text(new_text).split("\n")
        nh, na = scan_blocks(new_lines)
        if len(nh) != 1 or na:
            raise BusinessError(f"{doc} renew 后机械头不唯一/退化")
        if compute_body_hash_from_lines(new_lines, nh[0]) != old_hash:
            raise BusinessError(f"{doc} renew 后正文可能被改动（body_hash 不一致），中止")
        new_texts[doc] = new_text
        renew_entries.append(
            {
                "doc": doc,
                "claim_id": old_id,
                "generation_from": old_gen,
                "generation_to": new_gen,
                "supersedes": old_id,
                "claim_type": new_claim["claim_type"],
                "status": new_claim["status"],
                "asserted_status": asserted_status,
                "body_hash": old_hash,
            }
        )

    # 预校验新文本（schema + claim 语义；evidence 校验在写入后 self-check 完整做）
    for doc, new_text in new_texts.items():
        lines = normalize_text(new_text).split("\n")
        headers, _ = scan_blocks(lines)
        payload = json.loads(headers[0]["content"])
        errs, _ = validate_payload(payload, schema)
        if errs:
            raise ValidationFailure(f"renew schema validation failed for {doc}: {errs[:5]}")

    freeze_backup = freeze_path.read_bytes()
    try:
        freeze_obj = json.loads(freeze_backup.decode("utf-8"))
        if not isinstance(freeze_obj, dict):
            raise ValueError("FREEZE.json root must be object")
    except Exception as exc:
        raise BusinessError(f"FREEZE.json 无法解析: {exc}") from exc

    # 事务：先备份，后写文件
    try:
        for doc, new_text in new_texts.items():
            atomic_write(target_root / doc, new_text.encode("utf-8"))

        validator_result = None
        if validator_path is not None:
            validator_result = run_external_validator(
                validator_path, repo_root, target_root, registry_path, list(FIVE_DOCS)
            )
            if validator_result.get("executed") and not validator_result.get("ok"):
                raise ValidationFailure(
                    "anchor_validate failed: "
                    f"rc={validator_result.get('returncode')} verdict={validator_result.get('verdict')} "
                    f"violations={validator_result.get('violations')}"
                )

        post_checks, js_used = run_self_check(
            repo_root,
            slug,
            target_root,
            archive_root,
            old_body_hashes,
            None,
            schema,
            None,
            None,
            strict_identity=False,
        )

        method_parts = ["builtin self-check"]
        if js_used:
            method_parts.append(schema_desc if schema_desc.startswith("jsonschema") else "jsonschema(anchor_header.schema.json)")
        elif schema is not None:
            method_parts.append(schema_desc)
        if validator_result and validator_result.get("executed"):
            method_parts.append("anchor_validate(validator)")

        validation_obj = {
            "method": " + ".join(method_parts),
            "result": "PASS",
            "checks": post_checks,
            "validator": (
                {
                    "executed": bool(validator_result.get("executed")),
                    "path": validator_result.get("path"),
                    "command": validator_result.get("command"),
                    "returncode": validator_result.get("returncode"),
                    "verdict": validator_result.get("verdict"),
                    "summary": validator_result.get("summary"),
                }
                if validator_result is not None
                else {"executed": False, "path": None, "reason": "no validator available"}
            ),
        }

        # 更新 FREEZE.json（保留原字段；files[] 当前态刷新；history 追加 renew）
        files = freeze_obj.get("files")
        by_doc: Dict[str, dict] = {}
        if isinstance(files, list):
            for entry in files:
                if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                    by_doc[Path(entry["path"]).name] = entry
        for entry in renew_entries:
            doc = entry["doc"]
            fe = by_doc.get(doc)
            if fe is None:
                fe = {
                    "path": f".eureka/.anchors/specs/{slug}/{doc}",
                    "role": DOC_ROLES[doc],
                    "original_draft_sha256": sha256_bytes(backups[doc]),
                    "header_injected": True,
                }
                if isinstance(files, list):
                    files.append(fe)
            fe["body_hash"] = entry["body_hash"]
            fe["file_sha256"] = sha256_bytes((target_root / doc).read_bytes())
            fe["claim_id"] = entry["claim_id"]
            fe["generation"] = entry["generation_to"]
            fe["claim_status"] = entry["status"]
        if "history" not in freeze_obj or not isinstance(freeze_obj.get("history"), list):
            freeze_obj["history"] = []
        freeze_obj["history"].append(
            {
                "event": "renew",
                "at": now,
                "actor": "Homura",
                "approval_ref": approval_ref,
                "status": args.status,
                "asserted_status": asserted_status,
                "docs": renew_entries,
                "validation": {
                    "method": validation_obj["method"],
                    "result": "PASS",
                    "validator": validation_obj["validator"],
                },
            }
        )
        atomic_write(
            freeze_path,
            (json.dumps(freeze_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )

        return {
            "ok": True,
            "command": "renew",
            "task": slug,
            "status": args.status,
            "asserted_status": asserted_status,
            "approval_ref": approval_ref,
            "now": now,
            "docs": docs,
            "generation_updates": renew_entries,
            "freeze_json": f".eureka/.anchors/specs/{slug}/FREEZE.json",
            "validation": validation_obj,
        }
    except Exception:
        # 回滚：恢复所有 5 件与 FREEZE.json 备份
        try:
            for doc, raw in backups.items():
                atomic_write(target_root / doc, raw)
        except Exception:
            pass
        try:
            atomic_write(freeze_path, freeze_backup)
        except Exception:
            pass
        raise


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class _ArgParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # argparse error → business error (exit 2)
        raise BusinessError(f"用法错误: {message}")


def build_parser() -> argparse.ArgumentParser:
    parser = _ArgParser(prog=TOOL, description="Homura 锚点固定/更新机械头工具")
    parser.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    fz = sub.add_parser("freeze", help="固定任务四锚 + note，注入 anchor-header 并归档草稿")
    fz.add_argument("--task", required=True, help="任务 slug（= .eureka/specs/<task>）")
    fz.add_argument("--approval-ref", required=True, help="人类 [V] 批准依据")
    fz.add_argument("--root", default=None, help="工程仓根（缺省 cwd；自动向上定位 .eureka）")
    fz.add_argument("--now", default=None, help="ISO8601 时间（带时区；缺省本机带时区当前时间）")
    fz.add_argument("--asserted-status", default="未闭合", help="三值：已闭合|未闭合|当前不可判定")
    fz.add_argument("--schema", default=None, help="anchor_header.schema.json 路径")
    fz.add_argument("--validator", default=None, help="可选 anchor_validate.py 路径")
    fz.add_argument("--json-out", default=None, help="可选 JSON 摘要输出文件")

    rn = sub.add_parser("renew", help="关键进展更新已固定锚点（generation+1 + 状态更新）")
    rn.add_argument("--task", required=True, help="任务 slug")
    rn.add_argument("--status", required=True, choices=("declared", "closed"))
    rn.add_argument("--asserted-status", required=True, help="三值：已闭合|未闭合|当前不可判定")
    rn.add_argument("--approval-ref", required=True, help="人类 [V] 批准依据")
    rn.add_argument("--root", default=None, help="工程仓根（缺省 cwd；自动向上定位 .eureka）")
    rn.add_argument("--now", default=None, help="ISO8601 时间（带时区）")
    rn.add_argument("--doc", action="append", default=None, help="指定文档名（可重复；缺省全部 5 件）")
    rn.add_argument("--schema", default=None, help="anchor_header.schema.json 路径")
    rn.add_argument("--validator", default=None, help="可选 anchor_validate.py 路径")
    rn.add_argument("--json-out", default=None, help="可选 JSON 摘要输出文件")
    return parser


def _scan_json_out(argv: Optional[Sequence[str]]) -> Optional[Path]:
    if not argv:
        return None
    try:
        idx = list(argv).index("--json-out")
    except ValueError:
        return None
    if idx + 1 >= len(argv):
        return None
    return Path(argv[idx + 1])


def _emit_json(summary: dict, json_out: Optional[Path]) -> None:
    if json_out is not None:
        try:
            atomic_write(
                json_out,
                (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            )
        except Exception:
            pass


def _print_human_success(summary: dict) -> None:
    cmd = summary.get("command")
    print(f"[{TOOL}] {cmd} OK: task={summary.get('task')}")
    if cmd == "freeze":
        print(f"[{TOOL}]   target={summary.get('target_root')}")
        print(f"[{TOOL}]   archive={summary.get('archive_root')}")
        print(f"[{TOOL}]   freeze_json={summary.get('freeze_json')}")
        print(
            f"[{TOOL}]   scope_registry={summary.get('scope_registry')} "
            f"changed={summary.get('scope_registry_changed')}"
        )
        for item in summary.get("files", []):
            print(
                f"[{TOOL}]   {item['doc']}: gen={item['generation']} status={item['status']} "
                f"body_hash={item['body_hash']} file_sha256={item['file_sha256']}"
            )
    else:
        print(f"[{TOOL}]   status={summary.get('status')} asserted_status={summary.get('asserted_status')}")
        for item in summary.get("generation_updates", []):
            print(
                f"[{TOOL}]   {item['doc']}: gen {item['generation_from']} -> {item['generation_to']} "
                f"supersedes={item['supersedes']} claim_type={item['claim_type']} status={item['status']}"
            )
    val = summary.get("validation", {})
    print(f"[{TOOL}]   validation={val.get('result')} method={val.get('method')}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if argv is None:
        argv = sys.argv[1:]
    argv_list = list(argv)
    json_out_hint = _scan_json_out(argv_list)
    parser = build_parser()
    try:
        args = parser.parse_args(argv_list)
        json_out = Path(args.json_out) if getattr(args, "json_out", None) else None
        if args.command == "freeze":
            summary = cmd_freeze(args)
        elif args.command == "renew":
            summary = cmd_renew(args)
        else:
            raise BusinessError(f"未知子命令: {args.command}")
        _print_human_success(summary)
        _emit_json(summary, json_out)
        print(json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
        return 0
    except BusinessError as exc:
        payload = {"ok": False, "command": TOOL, "error": {"kind": "business", "message": str(exc)}}
        print(f"[{TOOL}] ERROR: {exc}", file=sys.stderr)
        _emit_json(payload, json_out_hint)
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        return 2
    except ValidationFailure as exc:
        payload = {"ok": False, "command": TOOL, "error": {"kind": "validation", "message": str(exc)}}
        print(f"[{TOOL}] VALIDATION FAILED (rolled back): {exc}", file=sys.stderr)
        _emit_json(payload, json_out_hint)
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        return 3
    except KeyboardInterrupt:
        payload = {"ok": False, "command": TOOL, "error": {"kind": "interrupted", "message": "interrupted"}}
        _emit_json(payload, json_out_hint)
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        return 2


if __name__ == "__main__":
    sys.exit(main())
