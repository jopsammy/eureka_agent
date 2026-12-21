#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchor_validate (H-02, f37 Homura-s-gun W2).

Lightweight, deterministic, local-only anchor declaration validator.
It is a *mechanical legality* checker, not a semantic judge.

Rules (spec 6.2):
  L-01  schema / required / enum            (reuses H-01 draft schema verbatim)
  L-02  scope missing / not in registry     (reads H-04 scopes.yaml, never a copied enum)
  L-03  evidence missing / sha256 mismatch  (real sha256 recomputation; .anchors/ read-only)
  L-04  closure authority not human|gn004   (explicit archived-legacy exemption, P2-1 gate)
  L-05  closure without valid_until
  L-06  generation non-monotonic / bad supersedes (same batch/document)
  L-07  placeholder / template text         (`_` is a token separator; cross-doc fingerprint)
  L-08  self-reference (B7 note / self / .anchors/ history; archived-legacy exemption)

Non-L document guards (kept from H-01, spec 5.1):
  DOC-UNIQUE   exactly one fenced ```anchor block per document
  BATCH-SIZE   per-document byte cap

Constraints: local only, no network, no LLM, no unbounded loops, hard deadline,
batch caps (files/claims), deterministic JSON output (no wall clock inside JSON).

Usage:
  python anchor_validate.py <path...> [--json-out out.json]
  python anchor_validate.py dir/ --cross-doc --hash-scope all

Exit codes: 0 = no block violations; 1 = block violations;
            2 = usage/environment/batch-cap error; 3 = internal deadline.
"""

from __future__ import annotations

import argparse
import copy
import functools
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:  # required dependencies
    import jsonschema
    from jsonschema import Draft7Validator, FormatChecker
except Exception as exc:  # pragma: no cover - environment guard
    jsonschema = None
    Draft7Validator = None
    FormatChecker = None
    _JSONSCHEMA_IMPORT_ERROR = exc
else:
    _JSONSCHEMA_IMPORT_ERROR = None

try:
    import yaml
except Exception as exc:  # pragma: no cover - environment guard
    yaml = None
    _YAML_IMPORT_ERROR = exc
else:
    _YAML_IMPORT_ERROR = None

# Sibling packages (``core/``, ``extractors/``) must be importable both when the
# validator is imported as ``validators.anchor_validate`` and when it is run as
# a standalone script (``python .../validators/anchor_validate.py``).
_MODULE_DIR = Path(__file__).resolve().parent.parent
if str(_MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(_MODULE_DIR))

from core.ah_codes import (  # noqa: E402
    AH_BODYHASH,
    AH_DUAL,
    AH_MISSING,
    AH_MULTI,
    AH_POSITION,
    AH_RETIRED,
    AH_RETIRED_MANIFEST,
    AH_SCHEMA,
    LEGACY_CARRIER,
    also_primary,
    primary as primary_ah_code,
    severity as ah_severity,
)
from core.header_policy import describe as describe_header_policy  # noqa: E402
from core.header_policy import policy as header_policy_value  # noqa: E402
from core.retired_carriers import by_path as retired_carrier_by_path  # noqa: E402
from extractors.header_declared import (  # noqa: E402
    CARRIER_ANCHOR,
    CARRIER_DUAL,
    CARRIER_HEADER,
    CARRIER_NONE,
    HEADER_SCHEMA,
    HEADER_SCHEMA_V2,
    HEADER_SCHEMAS,
    DeclaredDoc,
    HeaderCaptureError,
    extract_declared,
    parse_declared_text,
)


TOOL = "anchor_validate"
VERSION = "1.0.0"

HERE = Path(__file__).resolve().parent
MODULE_DIR = HERE.parent
REPO_ROOT_DEFAULT = MODULE_DIR.parents[1]
DEFAULT_SCHEMA = REPO_ROOT_DEFAULT / "public" / "schema" / "anchor" / "anchor.schema.json"
DEFAULT_REGISTRY = MODULE_DIR / "core" / "scopes.yaml"
DEFAULT_HEADER_SCHEMA = REPO_ROOT_DEFAULT / "public" / "schema" / "anchor" / "anchor_header.schema.json"
DEFAULT_HEADER_V2_SCHEMA = REPO_ROOT_DEFAULT / "public" / "schema" / "anchor" / "anchor_header_v2.schema.json"
DEFAULT_RELATIONS_SCHEMA = REPO_ROOT_DEFAULT / "public" / "schema" / "anchor" / "anchor_relations.schema.json"
DRAFT_HEADER_SCHEMA = MODULE_DIR / "validators" / "schemas" / "anchor_header.schema.json"

ARCHIVE_LEGACY_PATH_PREFIX = ".trae/documents/archive/anchors/legacy/"
ARCHIVE_LEGACY_DRAFT_PATH = "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h05/legacy-86.anchor.draft.md"
CARRIER_MODES = ("auto", "header", "legacy")

MAX_BYTES_DEFAULT = 2 * 1024 * 1024
MAX_FILES_DEFAULT = 64
MAX_CLAIMS_DEFAULT = 256
TIMEOUT_DEFAULT = 2.0

FENCE_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor\s*$")
FENCE_CLOSE = re.compile(r"^\s{0,3}`{3,}\s*$")
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
PLACEHOLDER_RE = re.compile(r"<[^<>\n]{1,80}>")
PLACEHOLDER_TOKENS = ("XXX-PLACEHOLDER", "PLACEHOLDER", "TODO", "TBD", "FIXME")
# Legal vocabulary values that contain a placeholder-looking substring and must
# NOT be flagged (P1-4 / P2-2). Matching treats `_` as part of the word here.
LEGAL_L07_WORDS = (
    "legacy_placeholder",
    "placeholder_bucket",
    "placeholder_fingerprint",
    "placeholder_no_event",
    "placeholder_with_event",
    "placeholder-no-event",
    "placeholder-with-event",
)
ARCHIVE_REF_PREFIX = ".anchors/"
# P2-1 gate: archived-legacy exemption only covers claim types that can carry
# closure/evidence semantics. craft/coverage/counter/custom are never exempt.
ARCHIVE_EXEMPT_CLAIM_TYPES = frozenset({"closure", "evidence"})

# Precompiled L-07 patterns (P2-2 parity with H-01, without per-call re.escape).
_LEGAL_L07_RES = tuple(
    re.compile(r"(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])", re.IGNORECASE)
    for word in LEGAL_L07_WORDS
)
_PLACEHOLDER_TOKEN_RES = tuple(
    (token, re.compile(r"(?<![A-Za-z0-9])" + re.escape(token) + r"(?![A-Za-z0-9])"))
    for token in PLACEHOLDER_TOKENS
)

FIX_TEXT = {
    "L-01": "Fix/add the field or enum per the anchor/v1 schema (H-01 draft). Do not write notary-derived fields (basis_key/content_hash/created_at/updated_at/closed_at).",
    "L-02": "Use a scope registered in modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml; ask H-04 to register a genuinely new scope.",
    "L-03": "Point evidence at an existing repo-relative file and its real sha256; body_hash must be sha256 of the body with the whole anchor block removed.",
    "L-04": "Closure claims require authority.kind human|gn004. Archived legacy is exempt only for claim_type closure|evidence + status=archived + provenance=structured + .anchors/ file evidence + authority.kind=none.",
    "L-05": "Add valid_until with seq|time|dependency. Closure claims must not be permanently valid.",
    "L-06": "Use a new generation and make supersedes point at the immediately previous generation of the same claim id; never overwrite.",
    "L-07": "Replace placeholder/template text with a concrete value. `_` is a token separator (TODO_value hits); legal vocabulary values such as legacy_placeholder are allowed.",
    "L-08": "Do not use the document itself, .anchors/ history, or B7 annotations as evidence. Only archived legacy closure/evidence claims may cite .anchors/.",
    "L-10": "Remove the relation edge: a relation target must not be the enclosing claim itself (self-reference), and type=supersedes must not duplicate the authoritative claim.supersedes edge. Supersedes remains the generation-correction field.",
    "DOC-UNIQUE": "Keep exactly one fenced ```anchor block per document.",
    "BATCH-SIZE": "Split or shrink the document; the validator enforces a per-document byte cap.",
    "AH-SCHEMA": "Make the header block satisfy anchor-header/v1: schema=anchor-header/v1, all 14 claim fields, no notary-derived keys. L-01 does not apply to header carriers.",
    "AH-MISSING": "Add exactly one fenced ```anchor-header block at the top of the document (AH-POS), or move an archive-legacy document behind the explicit archive path guard.",
    "AH-POSITION": "Move the anchor-header block so that only optional front matter, at most one H1 and blank lines precede it, and it is the first fenced block.",
    "AH-DUAL": "Remove the legacy ```anchor block; one document carries one carrier only (header preferred).",
    "AH-RETIRED": "Migrate the legacy ```anchor carrier to a top-of-document ```anchor-header block; archive legacy is exempt only through the path-guarded predicate.",
    "AH-MULTI": "Keep exactly one ```anchor-header block per document.",
    "AH-BODYHASH": "Recompute body_hash as sha256 of the LF-normalized body with every declaration block (fence lines included) removed; the block position must not matter.",
    "legacy_carrier": "Informational: the document only has the legacy anchor carrier. It is not a pass; migrate it to anchor-header/v1.",
    "AH-RETIRED-MANIFEST": "Informational: this path is an explicit RETIRED_CARRIERS entry. It is never a block or violation; use the successor carrier.",
}


class AnchorValidateError(Exception):
    """Base error for CLI-facing failures."""


class UsageError(AnchorValidateError):
    """Bad arguments / missing environment / batch cap exceeded (exit 2)."""


class Deadline(AnchorValidateError):
    """Internal hard deadline exceeded (exit 3)."""


class Guard:
    """Bounded operation guard: every loop calls tick(); timeout is a hard stop."""

    def __init__(self, deadline: float) -> None:
        self.deadline = deadline
        self.ops = 0

    def tick(self) -> None:
        self.ops += 1
        if time.perf_counter() > self.deadline:
            raise Deadline(f"internal deadline exceeded after {self.ops} bounded operations")


@dataclass
class Registry:
    names: set
    source: Path
    version: str = ""


@dataclass
class Context:
    schema_path: Path
    schema: dict
    schema_sha256: str
    validator: Any
    registry_path: Path
    registry: Registry
    repo_root: Path
    schema_self_check: str = "PASS"
    header_schema_path: Optional[Path] = None
    header_schema: Optional[dict] = None
    header_schema_sha256: str = ""
    header_schema_source: str = "none"
    header_validator: Any = None
    header_v2_schema_path: Optional[Path] = None
    header_v2_schema: Optional[dict] = None
    header_v2_schema_sha256: str = ""
    header_v2_schema_source: str = "none"
    header_v2_validator: Any = None
    relations_schema_path: Optional[Path] = None
    relations_schema: Optional[dict] = None
    relations_schema_sha256: str = ""
    relations_validator: Any = None


def normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def rel_path(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except Exception:
        return path.resolve().as_posix()


def extract_blocks(text: str, guard: Guard) -> Tuple[List[dict], List[str]]:
    """Return (blocks, lines); block fences are line indexes (0-based, inclusive)."""
    lines = normalize_text(text).splitlines(keepends=True)
    blocks: List[dict] = []
    i = 0
    n = len(lines)
    while i < n:
        guard.tick()
        if FENCE_OPEN.match(lines[i].rstrip("\n")):
            start = i
            j = i + 1
            while j < n and not FENCE_CLOSE.match(lines[j].rstrip("\n")):
                j += 1
                guard.tick()
            if j >= n:
                raise ValueError(f"unterminated ```anchor fence starting at line {start + 1}")
            blocks.append({"start": start, "end": j, "content": "".join(lines[start + 1 : j])})
            i = j + 1
        else:
            i += 1
    return blocks, lines


def body_hash_of(lines: List[str], block: dict) -> str:
    body = "".join(lines[: block["start"]] + lines[block["end"] + 1 :])
    return sha256_bytes(body.encode("utf-8"))


def norm_scope(value: str) -> str:
    s = value.strip().replace("\\", "/")
    low = s.lower()
    prefixes = (REPO_ROOT_DEFAULT.as_posix().lower() + "/", "./")
    for prefix in prefixes:
        while low.startswith(prefix):
            s = s[len(prefix) :]
            low = s.lower()
    return s.strip("/").lower()


@functools.lru_cache(maxsize=8)
def _load_registry_cached(path_str: str, mtime_ns: int) -> Registry:
    if yaml is None:
        raise UsageError(f"PyYAML is required for L-02: {_YAML_IMPORT_ERROR}")
    path = Path(path_str)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("scopes"), list):
        raise UsageError(f"scope registry has no scopes[] list: {path}")
    names = set()
    for entry in data["scopes"]:
        if not isinstance(entry, dict):
            continue
        if isinstance(entry.get("scope"), str):
            names.add(norm_scope(entry["scope"]))
        for alias in entry.get("aliases") or []:
            if isinstance(alias, str):
                names.add(norm_scope(alias))
    if not names:
        raise UsageError(f"scope registry contains zero scopes: {path}")
    return Registry(names=names, source=path, version=str(data.get("version", "")))


def load_registry(path: Path) -> Registry:
    if not path.exists():
        raise UsageError(f"scope registry not found: {path}")
    return _load_registry_cached(str(path.resolve()), path.stat().st_mtime_ns)


@functools.lru_cache(maxsize=8)
def _load_schema_cached(path_str: str, mtime_ns: int) -> Tuple[dict, str]:
    if jsonschema is None:
        raise UsageError(f"jsonschema is required for L-01: {_JSONSCHEMA_IMPORT_ERROR}")
    path = Path(path_str)
    schema = json.loads(path.read_text(encoding="utf-8"))
    try:
        Draft7Validator.check_schema(schema)
    except Exception as exc:
        raise UsageError(f"schema self-check failed ({path}): {exc}")
    digest = sha256_bytes(path.read_bytes())
    return schema, digest


def _build_format_checker():
    """FormatChecker with an lru_cache around date-time.

    The anchor schema uses only `format: date-time`; legacy batches repeat the
    same asserted_at/decided_at values across claims. Caching keeps the exact
    jsonschema semantics while removing repeated rfc3339 checks (performance).
    """
    checker = FormatChecker()
    original = checker.checkers.get("date-time")
    if original is not None:
        @functools.lru_cache(maxsize=8192)
        def _cached_date_time(value):
            return original(value)

        checker.checkers = dict(checker.checkers)
        checker.checkers["date-time"] = _cached_date_time
    return checker


def _load_header_schema(
    anchor_schema: dict, explicit: Optional[Path] = None
) -> Tuple[dict, Optional[Path], str, str]:
    """Resolve the ``anchor-header/v1`` schema.

    Order: explicit ``--header-schema`` -> CH-DRIFT-1 public path (once landed)
    -> WP1 draft path -> derived from the anchor/v1 schema by swapping only the
    discriminator.  The last branch is the "built-in schema" fallback required
    before the contract lands in ``public/``; it never forks claim structure.
    """
    candidates: List[Tuple[Optional[Path], str]] = []
    if explicit is not None:
        candidates.append((explicit, "explicit"))
    candidates.append((DEFAULT_HEADER_SCHEMA, "public"))
    candidates.append((DRAFT_HEADER_SCHEMA, "drift_draft"))
    for path, source in candidates:
        if path is None or not Path(path).exists():
            continue
        resolved = Path(path).resolve()
        schema = json.loads(resolved.read_text(encoding="utf-8"))
        if Draft7Validator is not None:
            Draft7Validator.check_schema(schema)
        return schema, resolved, sha256_bytes(resolved.read_bytes()), source

    derived = copy.deepcopy(anchor_schema)
    derived["$id"] = "urn:eureka:anchor-header:v1"
    derived["title"] = "Eureka anchor header declaration block (anchor-header/v1, built-in fallback)"
    props = derived.setdefault("properties", {})
    props["schema"] = {
        "const": HEADER_SCHEMA,
        "$comment": "Built-in fallback discriminator (CH-DRIFT-1 not landed in public/ yet).",
    }
    if Draft7Validator is not None:
        Draft7Validator.check_schema(derived)
    digest = sha256_bytes(json.dumps(derived, sort_keys=True).encode("utf-8"))
    return derived, None, digest, "derived_from_anchor_v1"


def _load_required_schema(path: Path, label: str) -> Tuple[dict, Path, str]:
    """Load a schema that must exist (fail-closed, never a silent downgrade)."""
    resolved = Path(path)
    if not resolved.exists():
        raise UsageError(f"{label} not found (fail-closed): {resolved}")
    resolved = resolved.resolve()
    schema, digest = _load_schema_cached(str(resolved), resolved.stat().st_mtime_ns)
    return schema, resolved, digest


LOCAL_REGISTRY_REL = (".eureka", ".anchors", "scopes.yaml")


def _same_root(a: Path, b: Path) -> bool:
    try:
        left = os.path.normcase(str(a.resolve()))
        right = os.path.normcase(str(b.resolve()))
    except OSError:
        left = os.path.normcase(str(a))
        right = os.path.normcase(str(b))
    return left == right


def resolve_registry_path(
    repo_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Path:
    """Resolve the L-02 scope registry (D1=A: follow the project repo).

    Order:
      1. explicit ``--registry`` / ``registry_path`` always wins;
      2. non-platform ``repo_root`` -> ``<repo_root>/.eureka/.anchors/scopes.yaml``;
         a missing local registry is fail-closed (UsageError) and never falls
         back to the platform ``core/scopes.yaml``;
      3. no ``repo_root`` or the platform repo root -> platform DEFAULT_REGISTRY.
    """
    resolved_root = (repo_root or REPO_ROOT_DEFAULT).resolve()
    if registry_path is not None:
        return Path(registry_path).resolve()
    if not _same_root(resolved_root, REPO_ROOT_DEFAULT):
        local = resolved_root.joinpath(*LOCAL_REGISTRY_REL)
        if not local.exists():
            raise UsageError(f"scope registry not found in repo: {local}")
        return local.resolve()
    return DEFAULT_REGISTRY.resolve()


def build_context(
    schema_path: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    repo_root: Optional[Path] = None,
    header_schema_path: Optional[Path] = None,
    header_v2_schema_path: Optional[Path] = None,
    relations_schema_path: Optional[Path] = None,
) -> Context:
    schema_path = (schema_path or DEFAULT_SCHEMA).resolve()
    repo_root = (repo_root or REPO_ROOT_DEFAULT).resolve()
    registry_path = resolve_registry_path(repo_root, registry_path)
    if not schema_path.exists():
        raise UsageError(f"anchor schema not found: {schema_path}")
    schema, digest = _load_schema_cached(str(schema_path), schema_path.stat().st_mtime_ns)
    registry = load_registry(registry_path)
    validator = Draft7Validator(schema, format_checker=_build_format_checker())
    header_schema, header_path, header_digest, header_source = _load_header_schema(
        schema, header_schema_path
    )
    header_validator = Draft7Validator(header_schema, format_checker=_build_format_checker())
    v2_path_arg = Path(header_v2_schema_path) if header_v2_schema_path else DEFAULT_HEADER_V2_SCHEMA
    rel_path_arg = Path(relations_schema_path) if relations_schema_path else DEFAULT_RELATIONS_SCHEMA
    v2_schema, v2_path, v2_digest = _load_required_schema(v2_path_arg, "anchor-header/v2 schema")
    rel_schema, rel_path, rel_digest = _load_required_schema(
        rel_path_arg, "anchor-relation/v2 schema"
    )
    v2_validator = Draft7Validator(v2_schema, format_checker=_build_format_checker())
    rel_validator = Draft7Validator(rel_schema, format_checker=_build_format_checker())
    return Context(
        schema_path=schema_path,
        schema=schema,
        schema_sha256=digest,
        validator=validator,
        registry_path=registry_path,
        registry=registry,
        repo_root=repo_root,
        header_schema_path=header_path,
        header_schema=header_schema,
        header_schema_sha256=header_digest,
        header_schema_source=header_source,
        header_validator=header_validator,
        header_v2_schema_path=v2_path,
        header_v2_schema=v2_schema,
        header_v2_schema_sha256=v2_digest,
        header_v2_schema_source="public",
        header_v2_validator=v2_validator,
        relations_schema_path=rel_path,
        relations_schema=rel_schema,
        relations_schema_sha256=rel_digest,
        relations_validator=rel_validator,
    )


# ---------------------------------------------------------------------------
# JSON Pointer -> line mapping (precise line numbers for violations)
# ---------------------------------------------------------------------------


class JsonPositionParser:
    """Parse JSON once and record the 1-based line/column of every pointer."""

    _WS = " \t\r\n"

    def __init__(self, text: str) -> None:
        self.s = text
        self.n = len(text)
        self.i = 0
        self.line = 1
        self.col = 1
        self.pos: Dict[str, Tuple[int, int]] = {}
        self.key_pos: Dict[str, Tuple[int, int]] = {}

    def parse(self) -> Dict[str, Tuple[int, int]]:
        self._skip_ws()
        self._value("")
        return self.pos

    def _advance(self) -> str:
        ch = self.s[self.i]
        self.i += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _skip_ws(self) -> None:
        while self.i < self.n and self.s[self.i] in self._WS:
            self._advance()

    def _value(self, ptr: str) -> None:
        self._skip_ws()
        if self.i >= self.n:
            raise ValueError("unexpected end of JSON")
        self.pos.setdefault(ptr, (self.line, self.col))
        ch = self.s[self.i]
        if ch == "{":
            self._object(ptr)
        elif ch == "[":
            self._array(ptr)
        elif ch == '"':
            self._string()
        else:
            self._literal()

    def _string(self) -> str:
        if self.s[self.i] != '"':
            raise ValueError("expected string")
        self._advance()
        out = []
        while self.i < self.n:
            ch = self._advance()
            if ch == '"':
                return "".join(out)
            if ch == "\\":
                if self.i >= self.n:
                    raise ValueError("bad escape")
                esc = self._advance()
                out.append(esc)
            else:
                out.append(ch)
        raise ValueError("unterminated string")

    def _literal(self) -> None:
        start = self.i
        while self.i < self.n and self.s[self.i] not in ",]}" and self.s[self.i] not in self._WS:
            self._advance()
        if self.i == start:
            raise ValueError("expected literal")

    def _object(self, ptr: str) -> None:
        self._advance()  # {
        self._skip_ws()
        if self.i < self.n and self.s[self.i] == "}":
            self._advance()
            return
        while True:
            self._skip_ws()
            key_line, key_col = self.line, self.col
            key = self._string()
            key_ptr = ptr + "/" + _escape_pointer(key)
            self.key_pos[key_ptr] = (key_line, key_col)
            self.pos.setdefault(key_ptr, (key_line, key_col))
            self._skip_ws()
            if self.i >= self.n or self.s[self.i] != ":":
                raise ValueError("expected ':'")
            self._advance()
            self._value(key_ptr)
            self._skip_ws()
            if self.i >= self.n:
                raise ValueError("unterminated object")
            if self.s[self.i] == ",":
                self._advance()
                continue
            if self.s[self.i] == "}":
                self._advance()
                return
            raise ValueError("expected ',' or '}'")

    def _array(self, ptr: str) -> None:
        self._advance()  # [
        self._skip_ws()
        if self.i < self.n and self.s[self.i] == "]":
            self._advance()
            return
        idx = 0
        while True:
            self._value(ptr + "/" + str(idx))
            idx += 1
            self._skip_ws()
            if self.i >= self.n:
                raise ValueError("unterminated array")
            if self.s[self.i] == ",":
                self._advance()
                continue
            if self.s[self.i] == "]":
                self._advance()
                return
            raise ValueError("expected ',' or ']'")


def _escape_pointer(part: str) -> str:
    return str(part).replace("~", "~0").replace("/", "~1")


def _parent_pointer(ptr: str) -> Optional[str]:
    if ptr in ("", "/"):
        return None
    idx = ptr.rfind("/")
    if idx <= 0:
        return ""
    return ptr[:idx]


def pointer_of_error(err) -> str:
    parts = [str(p) for p in err.absolute_path]
    if err.validator == "required":
        m = re.search(r"'([^']+)' is a required property", err.message)
        if m:
            parts.append(m.group(1))
    elif err.validator == "additionalProperties":
        m = re.search(r"'([^']+)' was unexpected", err.message)
        if m:
            parts.append(m.group(1))
    escaped = [_escape_pointer(p) for p in parts]
    return "/" + "/".join(escaped) if escaped else ""


def line_for_pointer(positions: Dict[str, Tuple[int, int]], pointer: str, block_start_line: int) -> int:
    ptr: Optional[str] = pointer
    while ptr is not None:
        if ptr in positions:
            return block_start_line + positions[ptr][0]
        ptr = _parent_pointer(ptr)
    return block_start_line + 1


def walk_strings(node: Any, prefix: str = "") -> Iterable[Tuple[str, str]]:
    if isinstance(node, str):
        yield prefix, node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from walk_strings(value, f"{prefix}/{_escape_pointer(str(key))}")
    elif isinstance(node, list):
        for idx, value in enumerate(node):
            yield from walk_strings(value, f"{prefix}/{idx}")


# ---------------------------------------------------------------------------
# L-04 / L-08 archived-legacy predicate and L-07 scanner (H-01 parity)
# ---------------------------------------------------------------------------


def _ref_is_anchors_history(ref: str) -> bool:
    r = ref.strip().replace("\\", "/").lower()
    while r.startswith("./"):
        r = r[2:]
    return r.startswith(ARCHIVE_REF_PREFIX)


def is_archived_legacy(claim: Any) -> bool:
    """Explicit predicate (spec 6.2). L-04/L-08 and AH exemption consume it.

    Consumers: the legacy L-04/L-08 checks and (f37 drift repair WP2) the
    document-level :func:`is_archived_legacy_doc` used by the ``AH-*`` rules.
    Conditions are frozen and must not be copied or relaxed: claim_type in
    {closure, evidence} (P2-1 gate); status=archived; provenance=structured;
    authority.kind=none; evidence non-empty and every item is kind=file with ref
    under `.anchors/`. Active claims can never satisfy it.
    """
    if not isinstance(claim, dict):
        return False
    if claim.get("claim_type") not in ARCHIVE_EXEMPT_CLAIM_TYPES:
        return False
    if claim.get("status") != "archived":
        return False
    if claim.get("provenance") != "structured":
        return False
    authority = claim.get("authority")
    if not isinstance(authority, dict) or authority.get("kind") != "none":
        return False
    evidence = claim.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        return False
    for item in evidence:
        if not isinstance(item, dict):
            return False
        if item.get("kind") != "file":
            return False
        ref = item.get("ref")
        if not isinstance(ref, str) or not _ref_is_anchors_history(ref):
            return False
    return True


@functools.lru_cache(maxsize=8192)
def placeholder_tokens(value: str) -> Tuple[str, ...]:
    """Return the normalized placeholder tokens present in a string.

    `_` is NOT a word character for token boundaries (P2-2): TODO_value hits.
    Legal vocabulary values are stripped first with a stricter boundary that
    treats `_` as part of the word (legacy_placeholder does not hit).
    The result is cached because asserted_status/actor values repeat across claims.
    """
    tokens: set = set()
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


def placeholder_hit(value: str) -> bool:
    return bool(placeholder_tokens(value))


SELF_REF_MESSAGES = {
    "self": "evidence points to the document itself (self-reference)",
    "anchors": "evidence points to legacy .anchors/ (B7 annotation)",
    "b7": "evidence points to a B7 annotation",
}


def self_ref_reason(ref: str, doc_name: str, doc_rel: str, doc_abs: str = "") -> str:
    """Classify self / anchors / b7 evidence refs.

    Self-reference is intentionally narrow (G-HSG-W2 P1 fix):
      * bare basename equal to the document basename; or
      * normalized ref equal to the document's repo-relative path; or
      * the literal `#anchor` / `self`.
    A path with the same basename but a different directory is NOT self
    (e.g. selfprobe/REPORT.md -> other/REPORT.md). Absolute refs are self only
    when they equal the document's absolute path, never by basename suffix.
    """
    r = ref.strip().replace("\\", "/")
    low = r.lower()
    while low.startswith("./"):
        r = r[2:]
        low = r.lower()
    base = doc_name.lower()
    rel = doc_rel.lower()
    is_bare = "/" not in low
    if low in ("#anchor", "self"):
        return "self"
    if is_bare and low == base:
        return "self"
    if low == rel or (doc_abs and low == doc_abs.lower()):
        return "self"
    if low.startswith(ARCHIVE_REF_PREFIX) or "/" + ARCHIVE_REF_PREFIX in low:
        return "anchors"
    if "状态_标注" in r or "origin=b7" in low or "b7_note" in low or "b7-annotation" in low:
        return "b7"
    return ""


# ---------------------------------------------------------------------------
# Evidence resolution (L-03)
# ---------------------------------------------------------------------------


_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")


def looks_like_path(ref: str) -> bool:
    r = ref.strip().replace("\\", "/")
    if "/" in r or r.startswith("."):
        return True
    tail = r.rsplit("/", 1)[-1]
    if "." in tail:
        suffix = tail.rsplit(".", 1)[-1]
        return 1 <= len(suffix) <= 8 and suffix.isalnum()
    return False


def _archive_relative(path: object, repo_root: Optional[Path] = None) -> str:
    text = str(path or "").strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    if repo_root is not None:
        candidate = Path(text)
        if candidate.is_absolute():
            try:
                text = candidate.resolve().relative_to(Path(repo_root).resolve()).as_posix()
            except (ValueError, OSError):
                text = candidate.as_posix()
    return text.casefold()


def is_archive_path(path: object, repo_root: Optional[Path] = None) -> bool:
    """Path guard for the archive-legacy exemption (spec 2.4 P1-B).

    Only ``.trae/documents/archive/anchors/legacy/**`` or the exact h05 draft
    path may enter document-level exemption.  ``new_standard/documents/**``
    copies of the same archived claims are deliberately NOT exempt.
    """
    rel = _archive_relative(path, repo_root)
    return rel == ARCHIVE_LEGACY_DRAFT_PATH.casefold() or rel.startswith(
        ARCHIVE_LEGACY_PATH_PREFIX.casefold()
    )


def is_archived_legacy_doc(
    claims: Any, path: object, repo_root: Optional[Path] = None
) -> bool:
    """Document-level archive exemption: path guard AND every claim exempt.

    The path guard may not be omitted by callers (spec 2.4).  Any claim that is
    not ``is_archived_legacy`` (active/declared status, craft/coverage type,
    non-``.anchors/`` evidence, ...) makes the whole document non-exempt.
    """
    if not is_archive_path(path, repo_root):
        return False
    if not isinstance(claims, (list, tuple)) or not claims:
        return False
    return all(is_archived_legacy(claim) for claim in claims)
    tail = r.rsplit("/", 1)[-1]
    if "." in tail:
        suffix = tail.rsplit(".", 1)[-1]
        return 1 <= len(suffix) <= 8 and suffix.isalnum()
    return False


def resolve_evidence_ref(ref: str, kind: Optional[str], repo_root: Path) -> Tuple[str, Optional[Path], str]:
    """Return (status, path, detail). status in ok|missing|outside|network|skip.

    Containment is lexical for repo-relative refs (no realpath syscalls), which
    keeps the 86-claim legacy batch fast. Absolute refs are checked with
    os.path.commonpath. Symlink escape is out of scope for this local validator.
    """
    r = ref.strip().replace("\\", "/")
    if _SCHEME_RE.match(r):
        return "network", None, "network evidence refs are not permitted (local-only validator)"
    is_path_kind = kind in ("file", "report", "test", "decision")
    if not is_path_kind and not looks_like_path(r):
        return "skip", None, "non-path evidence ref (event/other domain; H-07 witness)"
    p = Path(r)
    if p.is_absolute():
        candidate = Path(os.path.normpath(str(p)))
        try:
            common = os.path.commonpath(
                [os.path.normcase(str(candidate)), os.path.normcase(str(repo_root))]
            )
        except ValueError:
            return "outside", None, "evidence ref escapes the repository root"
        if os.path.normcase(common) != os.path.normcase(str(repo_root)):
            return "outside", None, "evidence ref escapes the repository root"
    else:
        parts = [x for x in r.split("/") if x not in ("", ".")]
        if not parts or ".." in parts:
            return "outside", None, "evidence ref escapes the repository root"
        candidate = repo_root.joinpath(*parts)
    if not candidate.is_file():
        return "missing", candidate, "evidence file does not exist"
    return "ok", candidate, ""


def should_check_hash(kind: Optional[str], hash_scope: str) -> bool:
    if hash_scope == "none":
        return False
    if hash_scope == "file":
        return kind == "file"
    return True


# ---------------------------------------------------------------------------
# Per-document validation
# ---------------------------------------------------------------------------


def _violation(
    path: str,
    pointer: str,
    rule: str,
    message: str,
    line: Optional[int] = None,
    claim_index: Optional[int] = None,
    severity: str = "block",
) -> dict:
    v = {
        "path": path,
        "pointer": pointer,
        "line": line,
        "rule": rule,
        "severity": severity,
        "message": message,
        "fix": FIX_TEXT.get(rule, "Fix the anchor declaration."),
    }
    if claim_index is not None:
        v["claim_index"] = claim_index
    return v


def _schema_violation(path, pointer, message, line, claim_index=None):
    return _violation(path, pointer, "L-01", message, line=line, claim_index=claim_index)


def _validate_legacy_document(
    path: Path,
    ctx: Context,
    guard: Guard,
    hash_scope: str,
    max_bytes: int,
    stats: dict,
) -> dict:
    """Pre-drift behaviour verbatim: legacy ``anchor`` block only, no AH codes.

    This is the code-level rollback path (``EUREKA_HSG_HEADER=off`` and
    ``--carrier legacy``).  It must stay byte-compatible with the pre-WP2
    implementation; do not add header handling here.
    """
    rel = rel_path(path, ctx.repo_root)
    doc_abs = path.resolve().as_posix()
    result = {
        "path": rel,
        "absolute_path": path.resolve().as_posix(),
        "anchor_block_line": None,
        "claims": 0,
        "violations": [],
        "notes": [],
    }
    try:
        raw_bytes = path.read_bytes()
    except Exception as exc:
        result["violations"].append(
            _violation(rel, "/", "BATCH-SIZE", f"cannot read document: {exc}", line=None)
        )
        return result
    if len(raw_bytes) > max_bytes:
        result["violations"].append(
            _violation(
                rel,
                "/",
                "BATCH-SIZE",
                f"document is {len(raw_bytes)} bytes > cap {max_bytes}",
                line=None,
            )
        )
        return result
    try:
        raw = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        result["violations"].append(
            _violation(rel, "/", "L-01", f"document is not valid UTF-8: {exc}", line=None)
        )
        return result

    try:
        blocks, lines = extract_blocks(raw, guard)
    except ValueError as exc:
        result["violations"].append(
            _violation(rel, "/blocks", "DOC-UNIQUE", str(exc), line=None)
        )
        return result

    if not blocks:
        result["violations"].append(
            _violation(rel, "/blocks", "DOC-UNIQUE", "no ```anchor block found", line=None)
        )
        return result

    block = blocks[0]
    block_start_line = block["start"] + 1
    result["anchor_block_line"] = block_start_line
    if len(blocks) > 1:
        for idx in range(1, len(blocks)):
            result["violations"].append(
                _violation(
                    rel,
                    f"/blocks/{idx}",
                    "DOC-UNIQUE",
                    "more than one ```anchor block in one document",
                    line=blocks[idx]["start"] + 1,
                )
            )

    computed_body_hash = body_hash_of(lines, block)

    try:
        obj = json.loads(block["content"])
    except json.JSONDecodeError as exc:
        result["violations"].append(
            _violation(rel, "/", "L-01", f"anchor block is not valid JSON: {exc}", line=block_start_line + 1)
        )
        return result

    if not isinstance(obj, dict):
        result["violations"].append(
            _violation(rel, "/", "L-01", "anchor block JSON must be an object", line=block_start_line + 1)
        )
        return result

    # Positions are parsed lazily: a clean document (e.g. the 86-claim legacy
    # block) never pays for the JSON position scan. It is only needed once a
    # violation must carry a line number.
    _pos_cache = {"ready": False, "pos": {}}

    def _positions() -> Dict[str, Tuple[int, int]]:
        if not _pos_cache["ready"]:
            try:
                _pos_cache["pos"] = JsonPositionParser(block["content"]).parse()
            except Exception:
                _pos_cache["pos"] = {}
            _pos_cache["ready"] = True
        return _pos_cache["pos"]

    def line_of(pointer: str) -> int:
        return line_for_pointer(_positions(), pointer, block_start_line)

    # --- L-01 -----------------------------------------------------------------
    schema_errors = []
    for err in ctx.validator.iter_errors(obj):
        guard.tick()
        pointer = pointer_of_error(err)
        schema_errors.append(
            (pointer, err.message, line_of(pointer))
        )
    seen_l01 = set()
    for pointer, message, line in sorted(schema_errors, key=lambda x: (x[0], x[1])):
        key = (pointer, message)
        if key in seen_l01:
            continue
        seen_l01.add(key)
        result["violations"].append(_schema_violation(rel, pointer, message, line))

    # --- L-02 -----------------------------------------------------------------
    scope = obj.get("scope")
    if isinstance(scope, str) and scope.strip():
        if norm_scope(scope) not in ctx.registry.names:
            result["violations"].append(
                _violation(
                    rel,
                    "/scope",
                    "L-02",
                    f"scope {scope!r} is not registered in {ctx.registry.source.name}",
                    line=line_of("/scope"),
                )
            )
    else:
        result["violations"].append(
            _violation(
                rel,
                "/scope",
                "L-02",
                "scope missing or not a string",
                line=line_of("/scope"),
            )
        )

    claims = obj.get("claims")
    if not isinstance(claims, list):
        return result

    result["claims"] = len(claims)

    for idx, claim in enumerate(claims):
        guard.tick()
        if not isinstance(claim, dict):
            continue
        base = f"/claims/{idx}"
        archived_legacy = is_archived_legacy(claim)

        # --- L-04 / L-05 ------------------------------------------------------
        if claim.get("claim_type") == "closure":
            authority = claim.get("authority")
            kind = authority.get("kind") if isinstance(authority, dict) else None
            if kind not in ("human", "gn004") and not archived_legacy:
                msg = f"closure claim requires authority human|gn004, got {kind!r}"
                if claim.get("status") == "archived":
                    msg += " (archive exemption not applicable)"
                result["violations"].append(
                    _violation(
                        rel,
                        f"{base}/authority/kind",
                        "L-04",
                        msg,
                        line=line_of(f"{base}/authority/kind"),
                        claim_index=idx,
                    )
                )
            valid_until = claim.get("valid_until")
            has_window = isinstance(valid_until, dict) and any(
                valid_until.get(k) is not None for k in ("seq", "time", "dependency")
            )
            if not has_window:
                result["violations"].append(
                    _violation(
                        rel,
                        f"{base}/valid_until",
                        "L-05",
                        "closure claim requires valid_until with seq|time|dependency",
                        line=line_of(f"{base}/valid_until"),
                        claim_index=idx,
                    )
                )

        # --- L-01 body_hash / L-03 body hash ---------------------------------
        if len(blocks) == 1:
            declared_body = claim.get("body_hash")
            if isinstance(declared_body, str) and SHA256_RE.match(declared_body):
                if declared_body != computed_body_hash:
                    result["violations"].append(
                        _violation(
                            rel,
                            f"{base}/body_hash",
                            "L-03",
                            "body_hash mismatch: declared "
                            f"{declared_body[:19]}... != computed {computed_body_hash[:19]}...",
                            line=line_of(f"{base}/body_hash"),
                            claim_index=idx,
                        )
                    )

        # --- L-03 evidence existence + hash ----------------------------------
        evidence = claim.get("evidence")
        if isinstance(evidence, list):
            for j, item in enumerate(evidence):
                guard.tick()
                if not isinstance(item, dict):
                    continue
                ref = item.get("ref")
                if not isinstance(ref, str):
                    continue
                kind = item.get("kind")
                status, resolved, detail = resolve_evidence_ref(ref, kind, ctx.repo_root)
                if status == "skip":
                    result["notes"].append(
                        {
                            "pointer": f"{base}/evidence/{j}/ref",
                            "rule": "L-03",
                            "detail": detail,
                        }
                    )
                    continue
                if status in ("missing", "outside", "network"):
                    result["violations"].append(
                        _violation(
                            rel,
                            f"{base}/evidence/{j}/ref",
                            "L-03",
                            f"evidence {ref!r}: {detail}",
                            line=line_of(f"{base}/evidence/{j}/ref"),
                            claim_index=idx,
                        )
                    )
                    continue
                if should_check_hash(kind, hash_scope) and resolved is not None:
                    declared_hash = item.get("hash")
                    guard.tick()
                    try:
                        computed = sha256_bytes(resolved.read_bytes())
                    except Exception as exc:
                        result["violations"].append(
                            _violation(
                                rel,
                                f"{base}/evidence/{j}/ref",
                                "L-03",
                                f"evidence {ref!r} cannot be read for hashing: {exc}",
                                line=line_of(f"{base}/evidence/{j}/ref"),
                                claim_index=idx,
                            )
                        )
                        continue
                    stats["hash_recomputations"] += 1
                    if isinstance(declared_hash, str) and declared_hash != computed:
                        result["violations"].append(
                            _violation(
                                rel,
                                f"{base}/evidence/{j}/hash",
                                "L-03",
                                "evidence hash mismatch: declared "
                                f"{declared_hash[:19]}... != computed {computed[:19]}...",
                                line=line_of(f"{base}/evidence/{j}/hash"),
                                claim_index=idx,
                            )
                        )

        # --- L-07 placeholder / template text --------------------------------
        claim_tokens = set()
        for sub_path, value in walk_strings(claim):
            guard.tick()
            tokens_here = placeholder_tokens(value)
            claim_tokens.update(tokens_here)
            if tokens_here:
                result["violations"].append(
                    _violation(
                        rel,
                        base + sub_path,
                        "L-07",
                        "placeholder/template text detected",
                        line=line_of(base + sub_path),
                        claim_index=idx,
                    )
                )
        result.setdefault("_claim_tokens", {})[idx] = claim_tokens

        # --- L-08 self-reference ---------------------------------------------
        if isinstance(evidence, list):
            for j, item in enumerate(evidence):
                guard.tick()
                if not isinstance(item, dict) or not isinstance(item.get("ref"), str):
                    continue
                why = self_ref_reason(item["ref"], path.name, rel, doc_abs)
                if not why:
                    continue
                if archived_legacy and why == "anchors":
                    continue
                result["violations"].append(
                    _violation(
                        rel,
                        f"{base}/evidence/{j}/ref",
                        "L-08",
                        SELF_REF_MESSAGES[why],
                        line=line_of(f"{base}/evidence/{j}/ref"),
                        claim_index=idx,
                    )
                )

    result["_claims"] = claims
    result["_obj"] = obj
    result["_positions"] = _pos_cache["pos"] if _pos_cache["ready"] else None
    result["_block_start_line"] = block_start_line
    result["_block_content"] = block["content"]
    return result


def _ah_hit(
    code: str,
    pointer: str,
    message: str,
    line: Optional[int] = None,
    claim_index: Optional[int] = None,
) -> dict:
    return {
        "code": code,
        "pointer": pointer,
        "message": message,
        "line": line,
        "claim_index": claim_index,
    }


def _note_info(result: dict, rule: str, pointer: str, detail: str, **extra) -> None:
    note = {"pointer": pointer, "rule": rule, "detail": detail, "severity": "info"}
    note.update(extra)
    result["notes"].append(note)


def _positions_for(content: str) -> Dict[str, Tuple[int, int]]:
    try:
        return JsonPositionParser(content).parse()
    except Exception:
        return {}


def _relations_schema_errors(
    payload: dict, ctx: Context, guard: Guard
) -> List[Tuple[str, str]]:
    """Anti-drift double validation of every ``relations[j]`` (v2 only).

    The header v2 schema embeds the relation definition; each item is also
    validated against the standalone public ``anchor_relations.schema.json`` so
    the two copies can never drift into disagreement.
    """
    errors: List[Tuple[str, str]] = []
    claims = payload.get("claims")
    if not isinstance(claims, list):
        return errors
    for i, claim in enumerate(claims):
        guard.tick()
        if not isinstance(claim, dict):
            continue
        relations = claim.get("relations")
        if not isinstance(relations, list):
            continue
        for j, relation in enumerate(relations):
            guard.tick()
            for err in ctx.relations_validator.iter_errors(relation):
                rel_pointer = pointer_of_error(err)
                errors.append((f"/claims/{i}/relations/{j}{rel_pointer}", err.message))
    return errors


def _header_schema_hits(
    payload: Optional[dict], block, ctx: Context, guard: Guard
) -> List[dict]:
    """AH-SCHEMA hits for one header block (L-01 is not used for headers)."""
    if block is None:
        return []
    if block.parse_error or not isinstance(payload, dict):
        message = block.parse_error or "anchor-header block JSON must be an object"
        return [_ah_hit(AH_SCHEMA.code, "/", message, line=block.start + 1)]
    schema_value = payload.get("schema")
    if not isinstance(schema_value, str) or schema_value not in HEADER_SCHEMAS:
        # Unknown/missing discriminator: report the carrier field itself instead
        # of falling through to unrelated claim-field errors (e.g. a v1 reader
        # complaining that 'relations' is unexpected).  Verdict stays AH-SCHEMA.
        message = "schema must be one of %r, got %r" % (list(HEADER_SCHEMAS), schema_value)
        positions = _positions_for(block.content)
        line = (
            line_for_pointer(positions, "/schema", block.start + 1)
            if positions
            else block.start + 1
        )
        return [_ah_hit(AH_SCHEMA.code, "/schema", message, line=line)]
    is_v2 = schema_value == HEADER_SCHEMA_V2
    validator = ctx.header_v2_validator if is_v2 else ctx.header_validator
    errors: List[Tuple[str, str]] = []
    for err in validator.iter_errors(payload):
        guard.tick()
        errors.append((pointer_of_error(err), err.message))
    if is_v2:
        errors.extend(_relations_schema_errors(payload, ctx, guard))
    if not errors:
        return []
    # Same defect can be reported by both the embedded and standalone relation
    # schemas; deterministic de-duplication keeps the primary hit stable.
    seen: set = set()
    unique: List[Tuple[str, str]] = []
    for pointer, message in errors:
        key = (pointer, message)
        if key in seen:
            continue
        seen.add(key)
        unique.append((pointer, message))
    unique.sort(key=lambda item: (item[0], item[1]))
    pointer, message = unique[0]
    detail = message if len(unique) == 1 else f"{message} (+{len(unique) - 1} more schema errors)"
    positions = _positions_for(block.content)
    line = line_for_pointer(positions, pointer, block.start + 1) if positions else block.start + 1
    return [_ah_hit(AH_SCHEMA.code, pointer, detail, line=line)]


def _header_claim_checks(
    result: dict,
    doc: DeclaredDoc,
    block,
    ctx: Context,
    guard: Guard,
    hash_scope: str,
    stats: dict,
    rel: str,
    path: Path,
) -> List[dict]:
    """L-02..L-08 on header claims; body mismatch is returned as AH-BODYHASH.

    L-01 is intentionally not emitted for header carriers: every structural
    failure of an ``anchor-header/v1`` block is AH-SCHEMA (spec 2.5 / WP1
    classification).  L-03 evidence checks stay L-03; only the *body_hash* check
    moves to AH-BODYHASH so a carrier is never double-reported (N-03).
    """
    payload = block.payload if block is not None else None
    if not isinstance(payload, dict):
        return []
    positions = _positions_for(block.content)
    block_start_line = block.start + 1

    def line_of(pointer: str) -> int:
        return line_for_pointer(positions, pointer, block_start_line) if positions else block_start_line

    # --- L-02 -----------------------------------------------------------------
    scope = payload.get("scope")
    if isinstance(scope, str) and scope.strip():
        if norm_scope(scope) not in ctx.registry.names:
            result["violations"].append(
                _violation(
                    rel,
                    "/scope",
                    "L-02",
                    f"scope {scope!r} is not registered in {ctx.registry.source.name}",
                    line=line_of("/scope"),
                )
            )
    else:
        result["violations"].append(
            _violation(rel, "/scope", "L-02", "scope missing or not a string", line=line_of("/scope"))
        )

    claims = payload.get("claims")
    if not isinstance(claims, list):
        return []

    doc_abs = path.resolve().as_posix()
    body_hash_hits: List[dict] = []
    claim_tokens: Dict[int, set] = {}
    result["claims"] = len(claims)

    for idx, claim in enumerate(claims):
        guard.tick()
        if not isinstance(claim, dict):
            continue
        base = f"/claims/{idx}"
        archived_legacy = is_archived_legacy(claim)

        # --- AH-BODYHASH ------------------------------------------------------
        declared_body = claim.get("body_hash")
        if isinstance(declared_body, str) and SHA256_RE.match(declared_body):
            if declared_body != doc.body_hash:
                body_hash_hits.append(
                    _ah_hit(
                        AH_BODYHASH.code,
                        f"{base}/body_hash",
                        "body_hash mismatch: declared "
                        f"{declared_body[:19]}... != computed {doc.body_hash[:19]}...",
                        line=line_of(f"{base}/body_hash"),
                        claim_index=idx,
                    )
                )

        # --- L-04 / L-05 ------------------------------------------------------
        if claim.get("claim_type") == "closure":
            authority = claim.get("authority")
            kind = authority.get("kind") if isinstance(authority, dict) else None
            if kind not in ("human", "gn004") and not archived_legacy:
                msg = f"closure claim requires authority human|gn004, got {kind!r}"
                if claim.get("status") == "archived":
                    msg += " (archive exemption not applicable)"
                result["violations"].append(
                    _violation(
                        rel,
                        f"{base}/authority/kind",
                        "L-04",
                        msg,
                        line=line_of(f"{base}/authority/kind"),
                        claim_index=idx,
                    )
                )
            valid_until = claim.get("valid_until")
            has_window = isinstance(valid_until, dict) and any(
                valid_until.get(k) is not None for k in ("seq", "time", "dependency")
            )
            if not has_window:
                result["violations"].append(
                    _violation(
                        rel,
                        f"{base}/valid_until",
                        "L-05",
                        "closure claim requires valid_until with seq|time|dependency",
                        line=line_of(f"{base}/valid_until"),
                        claim_index=idx,
                    )
                )

        # --- L-03 evidence existence + hash ----------------------------------
        evidence = claim.get("evidence")
        if isinstance(evidence, list):
            for j, item in enumerate(evidence):
                guard.tick()
                if not isinstance(item, dict):
                    continue
                ref = item.get("ref")
                if not isinstance(ref, str):
                    continue
                kind = item.get("kind")
                status, resolved, detail = resolve_evidence_ref(ref, kind, ctx.repo_root)
                if status == "skip":
                    result["notes"].append(
                        {
                            "pointer": f"{base}/evidence/{j}/ref",
                            "rule": "L-03",
                            "detail": detail,
                        }
                    )
                    continue
                if status in ("missing", "outside", "network"):
                    result["violations"].append(
                        _violation(
                            rel,
                            f"{base}/evidence/{j}/ref",
                            "L-03",
                            f"evidence {ref!r}: {detail}",
                            line=line_of(f"{base}/evidence/{j}/ref"),
                            claim_index=idx,
                        )
                    )
                    continue
                if should_check_hash(kind, hash_scope) and resolved is not None:
                    declared_hash = item.get("hash")
                    guard.tick()
                    try:
                        computed = sha256_bytes(resolved.read_bytes())
                    except Exception as exc:
                        result["violations"].append(
                            _violation(
                                rel,
                                f"{base}/evidence/{j}/ref",
                                "L-03",
                                f"evidence {ref!r} cannot be read for hashing: {exc}",
                                line=line_of(f"{base}/evidence/{j}/ref"),
                                claim_index=idx,
                            )
                        )
                        continue
                    stats["hash_recomputations"] += 1
                    if isinstance(declared_hash, str) and declared_hash != computed:
                        result["violations"].append(
                            _violation(
                                rel,
                                f"{base}/evidence/{j}/hash",
                                "L-03",
                                "evidence hash mismatch: declared "
                                f"{declared_hash[:19]}... != computed {computed[:19]}...",
                                line=line_of(f"{base}/evidence/{j}/hash"),
                                claim_index=idx,
                            )
                        )

        # --- L-07 placeholder / template text --------------------------------
        claim_tokens = set()
        for sub_path, value in walk_strings(claim):
            guard.tick()
            tokens_here = placeholder_tokens(value)
            claim_tokens.update(tokens_here)
            if tokens_here:
                result["violations"].append(
                    _violation(
                        rel,
                        base + sub_path,
                        "L-07",
                        "placeholder/template text detected",
                        line=line_of(base + sub_path),
                        claim_index=idx,
                    )
                )
        result.setdefault("_claim_tokens", {})[idx] = claim_tokens
        # --- L-08 self-reference ---------------------------------------------
        if isinstance(evidence, list):
            for j, item in enumerate(evidence):
                guard.tick()
                if not isinstance(item, dict) or not isinstance(item.get("ref"), str):
                    continue
                why = self_ref_reason(item["ref"], path.name, rel, doc_abs)
                if not why:
                    continue
                if archived_legacy and why == "anchors":
                    continue
                result["violations"].append(
                    _violation(
                        rel,
                        f"{base}/evidence/{j}/ref",
                        "L-08",
                        SELF_REF_MESSAGES[why],
                        line=line_of(f"{base}/evidence/{j}/ref"),
                        claim_index=idx,
                    )
                )

        # --- L-10 relation semantics (v2 only) --------------------------------
        if doc.is_v2:
            relations = claim.get("relations")
            if isinstance(relations, list):
                cid = claim.get("id")
                supersedes = claim.get("supersedes")
                for j, relation in enumerate(relations):
                    guard.tick()
                    if not isinstance(relation, dict):
                        continue
                    target = relation.get("target")
                    if isinstance(cid, str) and target == cid:
                        pointer = f"{base}/relations/{j}/target"
                        result["violations"].append(
                            _violation(
                                rel,
                                pointer,
                                "L-10",
                                "relation_self_reference: relation target equals the enclosing claim id",
                                line=line_of(pointer),
                                claim_index=idx,
                            )
                        )
                    if (
                        relation.get("type") == "supersedes"
                        and isinstance(supersedes, str)
                        and target == supersedes
                    ):
                        pointer = f"{base}/relations/{j}"
                        result["violations"].append(
                            _violation(
                                rel,
                                pointer,
                                "L-10",
                                "relation_duplicate_supersedes: claim.supersedes already carries this edge",
                                line=line_of(pointer),
                                claim_index=idx,
                            )
                        )

    result["_claims"] = claims
    result["_obj"] = payload
    result["_positions"] = positions
    result["_block_start_line"] = block_start_line
    result["_block_content"] = block.content
    return body_hash_hits


def _apply_ah_hits(
    result: dict,
    rel: str,
    hits: List[dict],
    infos: List[Tuple[str, str, str]],
    policy: str,
    carrier: str,
    position_ok: bool,
    position_reason: str,
) -> None:
    """Pick the single primary AH code (spec 2.5 P2-8) and emit it."""
    codes = [hit["code"] for hit in hits]
    primary = primary_ah_code(codes)
    also = also_primary(codes)
    primary_hit = next((hit for hit in hits if hit["code"] == primary), None)
    if primary_hit is not None:
        result["violations"].append(
            _violation(
                rel,
                primary_hit["pointer"],
                primary_hit["code"],
                primary_hit["message"],
                line=primary_hit.get("line"),
                claim_index=primary_hit.get("claim_index"),
                severity=ah_severity(primary_hit["code"], policy),
            )
        )
    for rule, pointer, detail in infos:
        _note_info(result, rule, pointer, detail)
    result["ah"] = {
        "policy": policy,
        "carrier": carrier,
        "position_ok": bool(position_ok),
        "position_reason": position_reason,
        "primary": primary,
        "severity": ah_severity(primary, policy) if primary else None,
        "also": also,
        "info": [rule for (rule, _, _) in infos],
    }


def _validate_ah_document(
    path: Path,
    ctx: Context,
    guard: Guard,
    hash_scope: str,
    max_bytes: int,
    stats: dict,
    policy: str,
    carrier_mode: str,
) -> dict:
    """AH-aware validation for ``warn``/``enforce`` (header + legacy carriers)."""
    rel = rel_path(path, ctx.repo_root)
    result: dict = {
        "path": rel,
        "absolute_path": path.resolve().as_posix(),
        "anchor_block_line": None,
        "claims": 0,
        "violations": [],
        "notes": [],
    }
    try:
        raw_bytes = path.read_bytes()
    except Exception as exc:
        result["violations"].append(
            _violation(rel, "/", "BATCH-SIZE", f"cannot read document: {exc}", line=None)
        )
        return result
    if len(raw_bytes) > max_bytes:
        result["violations"].append(
            _violation(
                rel,
                "/",
                "BATCH-SIZE",
                f"document is {len(raw_bytes)} bytes > cap {max_bytes}",
                line=None,
            )
        )
        return result
    try:
        raw = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        result["violations"].append(
            _violation(rel, "/", "L-01", f"document is not valid UTF-8: {exc}", line=None)
        )
        return result

    try:
        doc = parse_declared_text(raw, path, policy=policy)
    except HeaderCaptureError as exc:
        result["violations"].append(_violation(rel, "/", "L-01", str(exc), line=None))
        return result

    # Effective carrier for this run.  ``--carrier header`` requires a header
    # (legacy-only documents become AH-MISSING), but never hides a dual carrier.
    if doc.carrier == CARRIER_DUAL:
        carrier = CARRIER_DUAL
    elif doc.has_header:
        carrier = CARRIER_HEADER
    elif carrier_mode == "header":
        carrier = CARRIER_NONE
    else:
        carrier = doc.carrier

    header_block = doc.header_blocks[0] if doc.header_blocks else None
    anchor_block = doc.anchor_blocks[0] if doc.anchor_blocks else None

    # --- explicit RETIRED_CARRIERS manifest: info only, never block/violation
    manifest = retired_carrier_by_path(rel)
    if manifest is not None:
        info = (
            AH_RETIRED_MANIFEST.code,
            "/",
            f"retired carrier hit: successor={manifest.successor_path} "
            f"(generation {manifest.successor_generation}); reason={manifest.reason}",
        )
        if carrier in (CARRIER_ANCHOR, CARRIER_NONE):
            base = _validate_legacy_document(path, ctx, guard, hash_scope, max_bytes, stats)
            base["ah"] = {
                "policy": policy,
                "carrier": carrier,
                "position_ok": False,
                "position_reason": doc.position_reason,
                "primary": None,
                "severity": None,
                "also": [],
                "info": [AH_RETIRED_MANIFEST.code],
                "manifest": manifest.to_dict(),
            }
            _note_info(base, *info)
            return base
        hits = _header_schema_hits(doc.header_blocks[0].payload if header_block else None, header_block, ctx, guard)
        hits += _header_claim_checks(result, doc, header_block, ctx, guard, hash_scope, stats, rel, path)
        _apply_ah_hits(result, rel, hits, [info], policy, carrier, doc.position_ok, doc.position_reason)
        result["ah"]["manifest"] = manifest.to_dict()
        result["anchor_block_line"] = header_block.start + 1 if header_block else None
        return result

    # --- legacy anchor carrier only -----------------------------------------
    if carrier == CARRIER_ANCHOR:
        base = _validate_legacy_document(path, ctx, guard, hash_scope, max_bytes, stats)
        if is_archived_legacy_doc(doc.claims, rel, ctx.repo_root):
            base["ah"] = {
                "policy": policy,
                "carrier": CARRIER_ANCHOR,
                "position_ok": False,
                "position_reason": doc.position_reason,
                "primary": None,
                "severity": None,
                "also": [],
                "info": [LEGACY_CARRIER.code],
                "archive_exempt": True,
            }
            _note_info(
                base,
                LEGACY_CARRIER.code,
                "/blocks",
                "document carries only the legacy anchor carrier but is archive-exempt "
                "(path guard + every claim is_archived_legacy); informational, not a pass",
            )
            return base
        hits = [
            _ah_hit(
                AH_RETIRED.code,
                "/blocks",
                "legacy anchor carrier only (anchor/v1 retired for active documents)",
                line=anchor_block.start + 1 if anchor_block else None,
            ),
            _ah_hit(AH_MISSING.code, "/blocks", "no anchor-header block", line=None),
        ]
        _apply_ah_hits(
            base,
            rel,
            hits,
            [
                (
                    LEGACY_CARRIER.code,
                    "/blocks",
                    "document carries only the legacy anchor carrier; informational, not a pass",
                )
            ],
            policy,
            CARRIER_ANCHOR,
            False,
            doc.position_reason,
        )
        base["ah"]["archive_exempt"] = False
        return base

    # --- no carrier ----------------------------------------------------------
    if carrier == CARRIER_NONE:
        hits = [_ah_hit(AH_MISSING.code, "/blocks", "no anchor-header block", line=None)]
        _apply_ah_hits(result, rel, hits, [], policy, CARRIER_NONE, False, doc.position_reason)
        return result

    # --- header carrier (or dual) -------------------------------------------
    hits: List[dict] = []
    if carrier == CARRIER_DUAL:
        hits.append(
            _ah_hit(
                AH_DUAL.code,
                "/blocks",
                "anchor-header and legacy anchor carriers coexist (dual carrier not allowed)",
                line=(header_block.start + 1) if header_block else None,
            )
        )
    if len(doc.header_blocks) > 1:
        hits.append(
            _ah_hit(
                AH_MULTI.code,
                "/blocks/1",
                f"more than one anchor-header block ({len(doc.header_blocks)})",
                line=doc.header_blocks[1].start + 1,
            )
        )
    hits += _header_schema_hits(header_block.payload if header_block else None, header_block, ctx, guard)
    if doc.position_reason.startswith("AH-POS-2") or doc.position_reason.startswith("AH-POS-3"):
        hits.append(
            _ah_hit(
                AH_POSITION.code,
                "/blocks/0",
                doc.position_reason,
                line=(header_block.start + 1) if header_block else None,
            )
        )
    if header_block is not None:
        hits += _header_claim_checks(
            result, doc, header_block, ctx, guard, hash_scope, stats, rel, path
        )
        result["anchor_block_line"] = header_block.start + 1
        result["header_block_line"] = header_block.start + 1
    _apply_ah_hits(
        result,
        rel,
        hits,
        [],
        policy,
        carrier,
        doc.position_ok,
        doc.position_reason,
    )
    result["ah"]["archive_exempt"] = False
    return result


def validate_document(
    path: Path,
    ctx: Context,
    guard: Guard,
    hash_scope: str,
    max_bytes: int,
    stats: dict,
    *,
    policy: Optional[str] = None,
    carrier: str = "auto",
) -> dict:
    """Dispatch between the code-level rollback path and the AH-aware path."""
    policy_value = policy if policy is not None else header_policy_value()
    if policy_value == "off" or carrier == "legacy":
        return _validate_legacy_document(path, ctx, guard, hash_scope, max_bytes, stats)
    return _validate_ah_document(
        path, ctx, guard, hash_scope, max_bytes, stats, policy_value, carrier
    )


def _doc_line(doc: dict, pointer: str) -> Optional[int]:
    positions = doc.get("_positions")
    block_start_line = doc.get("_block_start_line")
    if not positions or not isinstance(block_start_line, int):
        return None
    return line_for_pointer(positions, pointer, block_start_line)


# ---------------------------------------------------------------------------
# L-06 (generation / supersedes) and L-07 cross-document fingerprint
# ---------------------------------------------------------------------------


def _same_claim_key(a: dict, b: dict) -> bool:
    if a.get("claim_type") != b.get("claim_type"):
        return False
    sa, sb = a.get("subject"), b.get("subject")
    if not isinstance(sa, dict) or not isinstance(sb, dict):
        return False
    return sa.get("kind") == sb.get("kind") and sa.get("id") == sb.get("id")


def check_generation(docs: List[dict], guard: Guard) -> None:
    records = []
    for doc in docs:
        for idx, claim in enumerate(doc.get("_claims") or []):
            guard.tick()
            if isinstance(claim, dict) and isinstance(claim.get("id"), str):
                records.append((doc, idx, claim))

    by_id: Dict[str, List[Tuple[dict, int, dict]]] = {}
    seen_pairs = {}
    for doc, idx, claim in records:
        cid = claim["id"]
        gen = claim.get("generation")
        by_id.setdefault(cid, []).append((doc, idx, claim))
        if not isinstance(gen, int) or isinstance(gen, bool):
            continue
        key = (cid, gen)
        if key in seen_pairs:
            other_doc, other_idx, _ = seen_pairs[key]
            if other_doc is not doc or other_idx != idx:
                doc["violations"].append(
                    _violation(
                        doc["path"],
                        f"/claims/{idx}/generation",
                        "L-06",
                        f"duplicate (id={cid!r}, generation={gen}) also declared at "
                        f"{other_doc['path']}#/claims/{other_idx}",
                        line=None,
                        claim_index=idx,
                    )
                )
        else:
            seen_pairs[key] = (doc, idx, claim)

    # supersedes target checks (resolved only inside the supplied batch/document)
    for doc, idx, claim in records:
        sup = claim.get("supersedes")
        if not isinstance(sup, str) or not sup:
            continue
        gen = claim.get("generation")
        if not isinstance(gen, int) or isinstance(gen, bool):
            continue
        targets = [
            (d, i, c)
            for (d, i, c) in by_id.get(sup, [])
            if not (d is doc and i == idx)  # exclude self
        ]
        if gen == 1:
            doc["violations"].append(
                _violation(
                    doc["path"],
                    f"/claims/{idx}/supersedes",
                    "L-06",
                    "generation 1 must use supersedes=null",
                    line=None,
                    claim_index=idx,
                )
            )
            continue
        if not targets:
            # External target: not resolvable inside this validation set. L-06 is
            # a same-batch/document check (spec 6.2); H-07/notary owns cross-time
            # resolution. Never fabricate validity.
            doc["notes"].append(
                {
                    "pointer": f"/claims/{idx}/supersedes",
                    "rule": "L-06",
                    "detail": f"supersedes target {sup!r} not present in validation set; not judged",
                }
            )
            continue
        expected_gen = gen - 1
        exact = [(d, i, c) for (d, i, c) in targets if c.get("generation") == expected_gen]
        if not exact:
            got = sorted({c.get("generation") for (_, _, c) in targets}, key=lambda x: (x is None, x))
            doc["violations"].append(
                _violation(
                    doc["path"],
                    f"/claims/{idx}/supersedes",
                    "L-06",
                    f"supersedes target {sup!r} generation {got} != expected {expected_gen}",
                    line=None,
                    claim_index=idx,
                )
            )
            continue
        if not any(_same_claim_key(claim, target_claim) for (_, _, target_claim) in exact):
            doc["violations"].append(
                _violation(
                    doc["path"],
                    f"/claims/{idx}/supersedes",
                    "L-06",
                    f"supersedes target {sup!r} has a different (subject, claim_type) key",
                    line=None,
                    claim_index=idx,
                )
            )

    # same-id generation chain monotonicity
    for cid, recs in by_id.items():
        if len(recs) <= 1:
            continue
        sortable = []
        for (d, i, c) in recs:
            gen = c.get("generation")
            if isinstance(gen, int) and not isinstance(gen, bool):
                sortable.append((gen, d, i, c))
        sortable.sort(key=lambda x: x[0])
        for (prev_gen, _, _, _), (cur_gen, cur_doc, cur_idx, cur_claim) in zip(sortable, sortable[1:]):
            guard.tick()
            if cur_gen == prev_gen:
                continue  # duplicate already reported
            if cur_gen < prev_gen:
                cur_doc["violations"].append(
                    _violation(
                        cur_doc["path"],
                        f"/claims/{cur_idx}/generation",
                        "L-06",
                        f"generation {cur_gen} is not monotonic for id {cid!r} (previous {prev_gen})",
                        line=None,
                        claim_index=cur_idx,
                    )
                )
                continue
            if cur_gen != prev_gen + 1:
                cur_doc["violations"].append(
                    _violation(
                        cur_doc["path"],
                        f"/claims/{cur_idx}/generation",
                        "L-06",
                        f"generation gap for id {cid!r}: {prev_gen} -> {cur_gen}",
                        line=None,
                        claim_index=cur_idx,
                    )
                )
            if cur_claim.get("supersedes") != cid:
                cur_doc["violations"].append(
                    _violation(
                        cur_doc["path"],
                        f"/claims/{cur_idx}/supersedes",
                        "L-06",
                        f"generation {cur_gen} of id {cid!r} must supersede the previous generation",
                        line=None,
                        claim_index=cur_idx,
                    )
                )


def check_cross_doc_placeholders(docs: List[dict], guard: Guard) -> None:
    """L-07 cross-document placeholder fingerprint.

    Fingerprint = sha256 of the sorted placeholder tokens found in a claim.
    Only claims that actually contain placeholder tokens participate, so a
    single document with 86 claims can never be misread as a cross-document
    duplicate. Legal vocabulary values are stripped by placeholder_tokens().
    """
    groups: Dict[str, List[Tuple[dict, int, str]]] = {}
    for doc in docs:
        claim_tokens = doc.get("_claim_tokens") or {}
        for idx, claim in enumerate(doc.get("_claims") or []):
            guard.tick()
            if not isinstance(claim, dict):
                continue
            tokens = claim_tokens.get(idx) or set()
            if not tokens:
                continue
            sig = hashlib.sha256("\n".join(sorted(tokens)).encode("utf-8")).hexdigest()
            groups.setdefault(sig, []).append((doc, idx, doc["path"]))
    for sig, entries in groups.items():
        paths = sorted({p for (_, _, p) in entries})
        if len(paths) < 2:
            continue
        for doc, idx, _ in entries:
            doc["violations"].append(
                _violation(
                    doc["path"],
                    f"/claims/{idx}",
                    "L-07",
                    f"cross-document placeholder fingerprint {sig[:12]} shared by "
                    f"{len(paths)} documents: {', '.join(paths)}",
                    line=None,
                    claim_index=idx,
                )
            )


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def expand_inputs(raw_paths: Sequence[str], repo_root: Path, guard: Guard) -> List[Path]:
    out: List[Path] = []
    for raw in raw_paths:
        guard.tick()
        p = Path(raw)
        if not p.is_absolute():
            p = (repo_root / p) if (repo_root / p).exists() else Path(raw)
        if p.is_dir():
            for child in sorted(p.glob("*.md")):
                guard.tick()
                out.append(child)
        elif p.exists():
            out.append(p)
        else:
            raise UsageError(f"input path not found: {raw}")
    # deterministic order, de-duplicated by resolved path
    uniq = {}
    for p in out:
        uniq[p.resolve()] = p
    ordered = [uniq[k] for k in sorted(uniq, key=lambda x: x.as_posix())]
    if not ordered:
        raise UsageError("no input documents after directory expansion")
    return ordered


def _sort_violations(violations: List[dict]) -> List[dict]:
    return sorted(
        violations,
        key=lambda v: (
            v.get("path") or "",
            v.get("line") if isinstance(v.get("line"), int) else -1,
            v.get("pointer") or "",
            v.get("rule") or "",
            v.get("message") or "",
        ),
    )


def validate_paths(
    paths: Sequence[str],
    ctx: Context,
    *,
    cross_doc: Optional[bool] = None,
    hash_scope: str = "all",
    max_files: int = MAX_FILES_DEFAULT,
    max_claims: int = MAX_CLAIMS_DEFAULT,
    max_bytes: int = MAX_BYTES_DEFAULT,
    timeout_s: float = TIMEOUT_DEFAULT,
    carrier: str = "auto",
) -> dict:
    """Validate files/directories. Deterministic payload (no wall clock inside)."""
    start = time.perf_counter()
    if timeout_s is None or timeout_s <= 0:
        raise Deadline("timeout must be > 0 (hard deadline at start)")
    if carrier not in CARRIER_MODES:
        raise UsageError(f"unknown carrier mode {carrier!r}; expected one of {CARRIER_MODES}")
    policy_value = header_policy_value()
    guard = Guard(start + float(timeout_s))
    guard.tick()

    files = expand_inputs(paths, ctx.repo_root, guard)
    if len(files) > max_files:
        raise UsageError(f"batch has {len(files)} files > cap {max_files}")
    if max_claims <= 0:
        raise UsageError("max_claims must be > 0")

    stats = {"hash_recomputations": 0, "schema_errors": 0, "files": 0, "claims": 0}
    docs: List[dict] = []
    for path in files:
        guard.tick()
        doc = validate_document(
            path,
            ctx,
            guard,
            hash_scope,
            max_bytes,
            stats,
            policy=policy_value,
            carrier=carrier,
        )
        docs.append(doc)

    total_claims = sum(int(d.get("claims") or 0) for d in docs)
    if total_claims > max_claims:
        raise UsageError(f"batch has {total_claims} claims > cap {max_claims}")

    check_generation(docs, guard)
    if cross_doc is None:
        cross_doc = len(docs) > 1
    if cross_doc:
        check_cross_doc_placeholders(docs, guard)

    results = []
    by_rule: Dict[str, int] = {}
    by_severity: Dict[str, int] = {}
    total_violations = 0
    for doc in docs:
        violations = _sort_violations(doc["violations"])
        # add precise lines for deferred L-06/cross-doc violations
        block_line = doc.get("anchor_block_line")
        if block_line:
            positions_available = doc.get("_obj") is not None
            for v in violations:
                if v.get("line") is None and positions_available:
                    v["line"] = _line_for_deferred(doc, v.get("pointer") or "", block_line)
        for v in violations:
            by_rule[v["rule"]] = by_rule.get(v["rule"], 0) + 1
            by_severity[v["severity"]] = by_severity.get(v["severity"], 0) + 1
        total_violations += len(violations)
        entry = {
            "path": doc["path"],
            "absolute_path": doc["absolute_path"],
            "anchor_block_line": doc["anchor_block_line"],
            "claims": doc["claims"],
            "violations": violations,
            "notes": doc.get("notes") or [],
        }
        if "ah" in doc:
            entry["ah"] = doc["ah"]
        results.append(entry)

    block_count = by_severity.get("block", 0)
    ah_primary: Dict[str, int] = {}
    ah_info: Dict[str, int] = {}
    ah_carrier: Dict[str, int] = {}
    for doc in docs:
        ah = doc.get("ah")
        if not isinstance(ah, dict):
            continue
        if ah.get("primary"):
            ah_primary[ah["primary"]] = ah_primary.get(ah["primary"], 0) + 1
        for rule in ah.get("info") or []:
            ah_info[rule] = ah_info.get(rule, 0) + 1
        carrier_name = ah.get("carrier")
        if carrier_name:
            ah_carrier[carrier_name] = ah_carrier.get(carrier_name, 0) + 1

    header_schema_path = (
        rel_path(ctx.header_schema_path, ctx.repo_root) if ctx.header_schema_path else None
    )
    payload = {
        "tool": TOOL,
        "version": VERSION,
        "schema": {
            "path": rel_path(ctx.schema_path, ctx.repo_root),
            "sha256": ctx.schema_sha256,
            "self_check": ctx.schema_self_check,
        },
        "header_schema": {
            "path": header_schema_path,
            "sha256": ctx.header_schema_sha256,
            "source": ctx.header_schema_source,
        },
        "header_schema_v2": {
            "path": rel_path(ctx.header_v2_schema_path, ctx.repo_root)
            if ctx.header_v2_schema_path
            else None,
            "sha256": ctx.header_v2_schema_sha256,
            "source": ctx.header_v2_schema_source,
        },
        "relations_schema": {
            "path": rel_path(ctx.relations_schema_path, ctx.repo_root)
            if ctx.relations_schema_path
            else None,
            "sha256": ctx.relations_schema_sha256,
        },
        "header_policy": describe_header_policy(),
        "registry": {
            "path": rel_path(ctx.registry_path, ctx.repo_root),
            "version": ctx.registry.version,
            "names": len(ctx.registry.names),
        },
        "options": {
            "cross_doc": bool(cross_doc),
            "hash_scope": hash_scope,
            "max_files": max_files,
            "max_claims": max_claims,
            "max_bytes": max_bytes,
            "timeout_s": timeout_s,
            "carrier": carrier,
        },
        "inputs": [
            {"path": d["path"], "bytes": _safe_size(d["absolute_path"])} for d in docs
        ],
        "results": results,
        "summary": {
            "files": len(docs),
            "claims": total_claims,
            "violations": total_violations,
            "block": block_count,
            "warn": by_severity.get("warn", 0),
            "by_rule": {k: by_rule[k] for k in sorted(by_rule)},
            "by_severity": {k: by_severity[k] for k in sorted(by_severity)},
            "hash_recomputations": stats["hash_recomputations"],
            "deadline_s": timeout_s,
            "policy": policy_value,
            "carrier": carrier,
            "ah_primary": {k: ah_primary[k] for k in sorted(ah_primary)},
            "ah_info": {k: ah_info[k] for k in sorted(ah_info)},
            "ah_carrier": {k: ah_carrier[k] for k in sorted(ah_carrier)},
        },
        "verdict": "PASS" if block_count == 0 else "FAIL",
    }
    return payload


def _safe_size(abs_path: str) -> Optional[int]:
    try:
        return Path(abs_path).stat().st_size
    except Exception:
        return None


def _line_for_deferred(doc: dict, pointer: str, block_start_line: int) -> Optional[int]:
    """Line lookup for L-06/cross-doc pointers added after parse.

    Positions are parsed lazily only if this document actually has a deferred
    violation; clean documents never pay the position-scan cost.
    """
    positions = doc.get("_positions")
    if positions is None:
        content = doc.get("_block_content")
        if not content:
            return None
        try:
            positions = JsonPositionParser(content).parse()
        except Exception:
            positions = {}
        doc["_positions"] = positions
    if not positions:
        return None
    return line_for_pointer(positions, pointer, block_start_line)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_human(payload: dict) -> None:
    for res in payload.get("results", []):
        for v in res.get("violations", []):
            line = v.get("line")
            loc = f"{v['path']}:{line}" if line else v["path"]
            print(f"{loc}: [{v['severity']}] {v['rule']} {v['pointer']} - {v['message']}")
            print(f"    fix: {v['fix']}")
    s = payload.get("summary", {})
    print(
        f"[{TOOL}] files={s.get('files')} claims={s.get('claims')} "
        f"violations={s.get('violations')} block={s.get('block')} "
        f"hash_recomputations={s.get('hash_recomputations')} "
        f"schema={payload.get('schema', {}).get('sha256', '')[:19]} "
        f"registry={payload.get('registry', {}).get('names')} "
        f"verdict={payload.get('verdict')}"
    )


def _error_payload(kind: str, message: str) -> dict:
    return {
        "tool": TOOL,
        "version": VERSION,
        "error": {"kind": kind, "message": message},
        "verdict": "ERROR",
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="anchor_validate (H-02): L-01..L-08 mechanical legality checker"
    )
    parser.add_argument("paths", nargs="*", help="documents or directories containing ```anchor blocks")
    parser.add_argument("--schema", default=None, help=f"anchor/v1 schema (default: {DEFAULT_SCHEMA})")
    parser.add_argument("--header-schema", default=None, help="anchor-header/v1 schema (default: public path, then WP1 draft, then derived)")
    parser.add_argument(
        "--registry",
        default=None,
        help=(
            "scope registry (explicit always wins; default: "
            "<repo-root>/.eureka/.anchors/scopes.yaml when --repo-root is a "
            "non-platform project repo -- if that local registry is missing the "
            "run fails closed and never falls back to platform; otherwise "
            f"platform {DEFAULT_REGISTRY})"
        ),
    )
    parser.add_argument("--repo-root", default=None, help="repo root for evidence refs (default: module repo root)")
    parser.add_argument("--json-out", default=None, help="write deterministic JSON payload here")
    parser.add_argument(
        "--carrier",
        choices=CARRIER_MODES,
        default="auto",
        help="carrier selection: auto (policy-driven), header (header required), legacy (pre-migration audit)",
    )
    parser.add_argument(
        "--print-carrier-policy",
        action="store_true",
        help="print the effective header policy (single read point) and exit",
    )
    parser.add_argument(
        "--cross-doc",
        dest="cross_doc",
        action="store_true",
        default=None,
        help="force cross-document L-07 fingerprint check (default: auto when >1 file)",
    )
    parser.add_argument(
        "--no-cross-doc",
        dest="cross_doc",
        action="store_false",
        help="disable cross-document L-07 fingerprint check",
    )
    parser.add_argument(
        "--hash-scope",
        choices=("all", "file", "none"),
        default="all",
        help="evidence sha256 scope (default: all path-resolved evidence)",
    )
    parser.add_argument("--max-files", type=int, default=MAX_FILES_DEFAULT)
    parser.add_argument("--max-claims", type=int, default=MAX_CLAIMS_DEFAULT)
    parser.add_argument("--max-bytes", type=int, default=MAX_BYTES_DEFAULT)
    parser.add_argument("--timeout", type=float, default=TIMEOUT_DEFAULT, help="hard deadline seconds (default 2.0)")
    parser.add_argument("--timing-json", default=None, help="write wall-clock timing (outside deterministic payload)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if args.print_carrier_policy:
        snapshot = {
            "tool": TOOL,
            "header_policy": describe_header_policy(),
            "carrier": args.carrier,
            "carrier_modes": list(CARRIER_MODES),
        }
        print(json.dumps(snapshot, ensure_ascii=False, indent=2))
        return 0

    if not args.paths:
        parser.error("at least one path is required")

    started = time.perf_counter()
    try:
        ctx = build_context(
            Path(args.schema) if args.schema else None,
            Path(args.registry) if args.registry else None,
            Path(args.repo_root) if args.repo_root else None,
            Path(args.header_schema) if args.header_schema else None,
        )
        payload = validate_paths(
            args.paths,
            ctx,
            cross_doc=args.cross_doc,
            hash_scope=args.hash_scope,
            max_files=args.max_files,
            max_claims=args.max_claims,
            max_bytes=args.max_bytes,
            timeout_s=args.timeout,
            carrier=args.carrier,
        )
    except Deadline as exc:
        payload = _error_payload("timeout", str(exc))
        _emit(payload, args)
        if not args.quiet:
            print(f"[{TOOL}] STOP: {exc}", file=sys.stderr)
        return 3
    except UsageError as exc:
        payload = _error_payload("usage", str(exc))
        _emit(payload, args)
        if not args.quiet:
            print(f"[{TOOL}] ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # environment / unexpected
        payload = _error_payload("internal", f"{type(exc).__name__}: {exc}")
        _emit(payload, args)
        if not args.quiet:
            print(f"[{TOOL}] ERROR: {exc}", file=sys.stderr)
        return 2

    _emit(payload, args)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    if args.timing_json:
        Path(args.timing_json).write_text(
            json.dumps(
                {
                    "tool": TOOL,
                    "elapsed_ms": round(elapsed_ms, 3),
                    "files": payload.get("summary", {}).get("files"),
                    "claims": payload.get("summary", {}).get("claims"),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
            newline="",
        )
    if not args.quiet:
        _print_human(payload)
        print(f"[{TOOL}] wall={elapsed_ms:.2f}ms (python process incl. imports; load-sensitive)", file=sys.stderr)
    return 0 if payload.get("verdict") == "PASS" else 1


def _emit(payload: dict, args) -> None:
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="",
        )


if __name__ == "__main__":
    sys.exit(main())
