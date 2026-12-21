from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Iterable

import yaml

from .claim_record import ClaimRecord

DEFAULT_REGISTRY = Path(__file__).resolve().parents[1] / "core" / "scopes.yaml"
_REPO_ROOT = Path(__file__).resolve().parents[3]
REPO_PREFIXES = tuple(dict.fromkeys((
    _REPO_ROOT.as_posix().lower() + "/",
    str(_REPO_ROOT).lower() + "/",
    "./",
)))
UNKNOWN_SCOPE_RULE = "S-UNKNOWN-SCOPE"
DERIVE_NOMATCH_RULE = "S-DERIVE-NOMATCH"
DERIVE_AMBIGUOUS_RULE = "S-DERIVE-AMBIGUOUS"


def load_registry(path: str | Path | None = None) -> dict[str, Any]:
    source = Path(path) if path is not None else DEFAULT_REGISTRY
    with source.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError("scope registry must be a mapping")
    return data


def registry_fingerprint(path: str | Path | None = None) -> str:
    source = Path(path) if path is not None else DEFAULT_REGISTRY
    return "sha256:" + hashlib.sha256(source.read_bytes()).hexdigest()


def normalize_scope(value: str) -> str:
    text = value.strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text.strip("/")


def normalize_path(value: str) -> str:
    text = value.strip().replace("\\", "/")
    low = text.lower()
    for prefix in REPO_PREFIXES:
        while low.startswith(prefix):
            text = text[len(prefix) :]
            low = text.lower()
    return text.strip("/")


def _registry_index(registry: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    canonical: dict[str, str] = {}
    aliases: dict[str, str] = {}
    for entry in registry.get("scopes", []):
        if not isinstance(entry, dict):
            continue
        scope = entry.get("scope")
        if not isinstance(scope, str):
            continue
        canonical[normalize_scope(scope).lower()] = scope
        for alias in entry.get("aliases", []) or []:
            if isinstance(alias, str):
                aliases[alias.strip().lower()] = scope
    return canonical, aliases


def resolve_scope(scope: str, registry: dict[str, Any]) -> dict[str, Any]:
    canonical, aliases = _registry_index(registry)
    key = normalize_scope(scope).lower()
    if key in canonical:
        return {"known": True, "scope": canonical[key], "reason": "registered"}
    if key in aliases:
        return {
            "known": True,
            "scope": aliases[key],
            "reason": "registered_alias",
        }
    return {
        "known": False,
        "scope": None,
        "reason": f"{UNKNOWN_SCOPE_RULE}:{scope}",
        "policy": (registry.get("unknown_scope_policy") or {}).get("action"),
    }


def _segment_match(path: str, prefix: str) -> bool:
    prefix = normalize_path(prefix)
    if not prefix:
        return False
    return path == prefix or path.startswith(prefix + "/")


def derive_scope(path: str, registry: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_path(path)
    rules = [r for r in registry.get("derivation_rules", []) if isinstance(r, dict)]
    matched = [
        rule
        for rule in rules
        if isinstance(rule.get("prefix"), str) and _segment_match(normalized, rule["prefix"])
    ]
    if not matched:
        return {"scope": None, "rule_id": None, "reason": DERIVE_NOMATCH_RULE, "path": normalized}
    longest = max(len(normalize_path(rule["prefix"])) for rule in matched)
    top = [rule for rule in matched if len(normalize_path(rule["prefix"])) == longest]
    scopes = {rule.get("scope") for rule in top}
    if len(scopes) > 1:
        return {
            "scope": None,
            "rule_id": None,
            "reason": DERIVE_AMBIGUOUS_RULE,
            "path": normalized,
            "candidates": sorted({str(s) for s in scopes}),
        }
    rule = top[0]
    return {
        "scope": rule.get("scope"),
        "rule_id": rule.get("id"),
        "reason": "derived",
        "path": normalized,
    }


def apply_scope_hints(
    records: Iterable[ClaimRecord], registry: dict[str, Any] | None = None
) -> tuple[ClaimRecord, ...]:
    reg = registry if registry is not None else load_registry()
    hinted: list[ClaimRecord] = []
    for record in records:
        reasons: list[str] = []
        if record.scope:
            resolved = resolve_scope(record.scope, reg)
            if resolved["known"]:
                reasons.append(f"scope_registered:{resolved['scope']}")
                if resolved["scope"] != record.scope:
                    reasons.append(f"scope_normalized:{resolved['scope']}")
            else:
                reasons.append(resolved["reason"])
                reasons.append("unknown_scope_rejected_from_active_set")
        else:
            derived = derive_scope(record.path, reg)
            if derived.get("scope"):
                reasons.append(f"scope_derived:{derived['scope']}:{derived.get('rule_id')}")
            else:
                reasons.append(derived["reason"])
        if not record.claim_fields.get("evidence"):
            reasons.append("no_evidence_unbacked")
        hinted.append(record.with_reasons(*reasons))
    return tuple(hinted)
