# -*- coding: utf-8 -*-
"""Structural diff: f39 W0 drafts vs current public schemas. Read-only."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
W0 = Path(r"d:\eureka_agent\.trae\specs\f39-unified-termination\w0")
PUB = Path(r"d:\eureka_agent\public\schema\subagent")

PAIRS = [
    ("subagent_cluster_actions", W0 / "subagent_cluster_actions.draft.schema.json", PUB / "subagent_cluster_actions.schema.json"),
    ("root_terminal_record", W0 / "root_terminal_record.draft.schema.json", PUB / "root_terminal_record.schema.json"),
    ("subagent_state", W0 / "subagent_state.draft.schema.json", PUB / "subagent_state.schema.json"),
    ("subagent_tree", W0 / "subagent_tree.draft.schema.json", PUB / "subagent_tree.schema.json"),
]


def diff(a, b, path=""):
    """a=public baseline, b=draft. Return list of change dicts."""
    out = []
    if type(a) is not type(b):
        return [{"path": path or "$", "kind": "type", "public": type(a).__name__, "draft": type(b).__name__}]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            p = f"{path}.{k}" if path else k
            if k not in a:
                out.append({"path": p, "kind": "added"})
            elif k not in b:
                out.append({"path": p, "kind": "removed"})
            else:
                out.extend(diff(a[k], b[k], p))
        return out
    if isinstance(a, list):
        if a == b:
            return []
        return [{"path": path or "$", "kind": "changed", "public": a, "draft": b}]
    if a != b:
        return [{"path": path or "$", "kind": "changed", "public": a, "draft": b}]
    return []


def summarize(name, draft_path, public_path):
    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    public = json.loads(public_path.read_text(encoding="utf-8"))
    changes = diff(public, draft)
    added_defs = sorted(set(draft.get("definitions", {})) - set(public.get("definitions", {})))
    removed_defs = sorted(set(public.get("definitions", {})) - set(draft.get("definitions", {})))
    added_props = sorted(set(draft.get("properties", {})) - set(public.get("properties", {})))
    removed_props = sorted(set(public.get("properties", {})) - set(draft.get("properties", {})))
    changed_required = None
    if public.get("required") != draft.get("required"):
        changed_required = {
            "added": sorted(set(draft.get("required", [])) - set(public.get("required", []))),
            "removed": sorted(set(public.get("required", [])) - set(draft.get("required", []))),
        }
    defs = {}
    for d in added_defs:
        defs[d] = "added"
    for d in removed_defs:
        defs[d] = "removed"
    for d in sorted(set(draft.get("definitions", {})) & set(public.get("definitions", {}))):
        if draft["definitions"][d] != public["definitions"][d]:
            defs[d] = "changed"
    doc_keys = {"description", "$comment", "title"}
    doc_only = [c for c in changes if c["path"].split(".")[-1] in doc_keys]
    semantic = [c for c in changes if c["path"].split(".")[-1] not in doc_keys]
    return {
        "draft": str(draft_path),
        "public": str(public_path),
        "doc_only_change_count": len(doc_only),
        "semantic_change_count": len(semantic),
        "semantic_changes": semantic,
        "public_version_comment": public.get("$comment", "")[:120],
        "draft_version_comment": draft.get("$comment", "")[:120],
        "added_definitions": added_defs,
        "removed_definitions": removed_defs,
        "changed_definitions": defs,
        "added_top_level_properties": added_props,
        "removed_top_level_properties": removed_props,
        "changed_required": changed_required,
        "change_count": len(changes),
        "changes": changes,
    }


def main():
    out = {}
    for name, draft_path, public_path in PAIRS:
        out[name] = summarize(name, draft_path, public_path)
    (HERE / "diff_vs_public.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = []
    for name, s in out.items():
        lines.append(f"## {name}")
        lines.append(f"- draft: {s['draft']}")
        lines.append(f"- public: {s['public']}")
        lines.append(f"- added definitions: {s['added_definitions']}")
        lines.append(f"- removed definitions: {s['removed_definitions']}")
        lines.append(f"- changed definitions: {sorted(k for k, v in s['changed_definitions'].items() if v == 'changed')}")
        lines.append(f"- added top-level props: {s['added_top_level_properties']}")
        lines.append(f"- changed required: {s['changed_required']}")
        lines.append(f"- total structural changes: {s['change_count']} (doc-only={s['doc_only_change_count']}, semantic={s['semantic_change_count']})")
        lines.append("")
    (HERE / "diff_vs_public.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
