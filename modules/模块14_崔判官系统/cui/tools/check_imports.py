"""Static import-boundary scan for the unified CUI package.

Outputs four counters (all zero means the boundary holds):

  * ``cycle``            — strongly connected components of the import graph
  * ``adapter_to_core``  — adapters importing ``cui.core``
  * ``host_leak``        — core/ports/timeline importing host or IDE code
  * ``core_io``          — core importing OS/IO-bound standard-library modules

Pure standard-library helpers already used by core (``hashlib``/``json``/
``struct``/``math``/``datetime``/``time``) are not classified as IO here; the
scan targets OS/IO modules (filesystem, sockets, subprocess, sqlite, zlib).
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from collections import defaultdict
from typing import Any, Iterable

HOST_TOKENS = {
    "electron",
    "cherry",
    "opencode",
    "eurekaagent",
    "renderer",
    "idepanel",
    "modules",
}
CORE_LIKE = ("cui.core", "cui.ports", "cui.timeline")
CORE_IO_MODULES = {
    "os",
    "pathlib",
    "shutil",
    "tempfile",
    "socket",
    "subprocess",
    "sqlite3",
    "zlib",
    "zstandard",
}


def _cui_root(explicit: str | None = None) -> str:
    if explicit:
        return os.path.abspath(explicit)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _package_parent(cui_root: str) -> str:
    return os.path.dirname(cui_root)


def _module_name(cui_root: str, path: str) -> str:
    parent = _package_parent(cui_root)
    relative = os.path.relpath(path, parent).replace("\\", "/")
    if relative.endswith(".py"):
        relative = relative[:-3]
    if relative.endswith("/__init__"):
        relative = relative[: -len("/__init__")]
    return relative.replace("/", ".")


def _iter_python_files(cui_root: str) -> Iterable[str]:
    for dirpath, dirnames, filenames in os.walk(cui_root):
        dirnames[:] = sorted(name for name in dirnames if name != "__pycache__")
        for name in sorted(filenames):
            if name.endswith(".py"):
                yield os.path.join(dirpath, name)


def _resolve_from(module: str, node: ast.ImportFrom) -> list[str]:
    package = module
    if node.level:
        parts = package.split(".")
        trim = node.level - 1
        if trim:
            parts = parts[:-trim] if trim <= len(parts) else []
        base = ".".join(parts)
    else:
        base = ""
    if node.module:
        base = f"{base}.{node.module}" if base else node.module
    targets: list[str] = []
    if not node.module:
        for alias in node.names:
            targets.append(f"{base}.{alias.name}" if base else alias.name)
    else:
        targets.append(base)
    return targets


def _imports(module: str, tree: ast.AST) -> list[str]:
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            out.extend(_resolve_from(module, node))
    return out


def _tarjan(graph: dict[str, set[str]]) -> list[list[str]]:
    index = 0
    stack: list[str] = []
    on_stack: set[str] = set()
    indices: dict[str, int] = {}
    low: dict[str, int] = {}
    components: list[list[str]] = []

    def visit(node: str) -> None:
        nonlocal index
        indices[node] = index
        low[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for child in graph.get(node, ()):  # deterministic set iteration handled below
            if child not in indices:
                visit(child)
                low[node] = min(low[node], low[child])
            elif child in on_stack:
                low[node] = min(low[node], indices[child])
        if low[node] == indices[node]:
            component: list[str] = []
            while True:
                item = stack.pop()
                on_stack.remove(item)
                component.append(item)
                if item == node:
                    break
            components.append(sorted(component))

    for node in sorted(graph):
        if node not in indices:
            visit(node)
    return components


def scan(root: str | None = None) -> dict[str, Any]:
    cui_root = _cui_root(root)
    files = list(_iter_python_files(cui_root))
    modules: dict[str, str] = {_module_name(cui_root, path): path for path in files}
    graph: dict[str, set[str]] = defaultdict(set)
    raw_edges: list[tuple[str, str]] = []

    for module, path in modules.items():
        try:
            with open(path, "r", encoding="utf-8") as handle:
                tree = ast.parse(handle.read(), filename=path)
        except (OSError, SyntaxError) as exc:
            raise RuntimeError(f"cannot parse {path}: {exc}") from exc
        for target in _imports(module, tree):
            raw_edges.append((module, target))
            if target in modules:
                graph[module].add(target)

    components = _tarjan(graph)
    cycles = [
        component
        for component in components
        if len(component) > 1 or (len(component) == 1 and component[0] in graph.get(component[0], set()))
    ]

    adapter_to_core: list[dict[str, str]] = []
    host_leak: list[dict[str, str]] = []
    core_io: list[dict[str, str]] = []

    for source, target in raw_edges:
        if source.startswith("cui.adapters.") and (
            target == "cui.core" or target.startswith("cui.core.")
        ):
            adapter_to_core.append({"from": source, "to": target})
        if source.startswith(CORE_LIKE):
            if target == "cui.adapters" or target.startswith("cui.adapters."):
                host_leak.append({"from": source, "to": target, "reason": "adapter_import"})
                continue
            tokens = set(target.replace(".", "/").split("/"))
            if tokens & HOST_TOKENS:
                host_leak.append({"from": source, "to": target, "reason": "host_token"})
        if source.startswith("cui.core."):
            top = target.split(".", 1)[0]
            if top in CORE_IO_MODULES:
                core_io.append({"from": source, "to": target, "reason": "io_module"})

    counts = {
        "cycle": len(cycles),
        "adapter_to_core": len(adapter_to_core),
        "host_leak": len(host_leak),
        "core_io": len(core_io),
    }
    return {
        "root": cui_root,
        "modules": len(modules),
        **counts,
        "ok": all(value == 0 for value in counts.values()),
        "details": {
            "cycle": cycles,
            "adapter_to_core": adapter_to_core,
            "host_leak": host_leak,
            "core_io": core_io,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check CUI import boundaries.")
    parser.add_argument("--root", default=None, help="path to the cui package")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    result = scan(args.root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    else:
        print(
            "cycle={cycle} adapter_to_core={adapter_to_core} "
            "host_leak={host_leak} core_io={core_io} ok={ok}".format(**result)
        )
        if not result["ok"]:
            for name, items in result["details"].items():
                if items:
                    print(f"{name}: {items}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
