# -*- coding: utf-8 -*-
"""Q2 scale counting rubric — shared definitions.

Single source of truth for:
  - which roots are "self-built product code" vs vendor/history/evidence
  - which directory names are build/dependency noise to prune
  - language classification by extension

Used by scan_code.py / scan_infra.py / scan_tests.py / crosscheck.py.
"""
import os

PROJECT_ROOT = r"D:\eureka_agent"

# Build / dependency / cache directories pruned at ANY depth.
PRUNE_DIRS = {
    "node_modules", "dist", "out", "build", "target",
    ".venv", "venv", ".env.d", "__pycache__",
    ".next", ".cache", ".parcel-cache", "coverage",
    ".pytest_cache", "site-packages", ".git", ".turbo", ".svelte-kit",
    ".pnpm-store", ".tsc-verify", ".dbg",
}

# --- Root scope buckets (inclusion-based, so historical root dirs never leak) ---

# Self-built product code roots (the headline "product" number).
PRODUCT_ROOTS = ["modules", "tests", "public", "tools"]

# Development-side governance / infra asset roots (rule/skill/config code).
DEV_INFRA_ROOTS = [".opencode", ".eureka"]

# Evidence / live-test artifact roots (counted separately, never as code).
EVIDENCE_ROOTS = ["test_reports", "evidence", "mdlt", "phaseC"]

# Vendor / reference base — NOT self-built, excluded from product code.
# (Reported only as a reference line, never merged into product numbers.)
VENDOR_ROOTS = [
    "opencode", "cherry-studio", "cherry-studio-v1.9", "vscode",
]

# Historical / thinking-source material at root — excluded from product code.
# (These are never reached by inclusion roots above; listed for transparency.)
HISTORY_ROOT_HINTS = [
    # Windows-mangled Chinese names observed in `dir`; matched by prefix/fragment
    "eureka规划前置思考与资料", "工程预思考", "理论基础",
    "前瞻思考", "每日前沿", "认知",
]

# Programming-source extensions (headline code line count).
CODE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".rs", ".css", ".scss", ".sass", ".less",
    ".svelte", ".vue", ".html", ".htm",
}
# Data / config extensions (counted separately).
DATA_EXTS = {".json", ".jsonl", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".xml", ".csv", ".lock"}
# Doc / text extensions.
DOC_EXTS = {".md", ".txt", ".rst"}

# Headline core source languages. JS family is split into .js / .mjs(ESM) / .cjs(CJS)
# so that a "JavaScript" headline cannot silently drop ESM/CJS.
CORE_LANGS = (
    "Python", "TypeScript", "TSX",
    "JavaScript", "JavaScript(ESM)", "JavaScript(CJS)", "Rust",
)

LANG_BY_EXT = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TSX", ".js": "JavaScript",
    ".jsx": "JSX", ".mjs": "JavaScript(ESM)", ".cjs": "JavaScript(CJS)",
    ".rs": "Rust", ".css": "CSS", ".scss": "SCSS", ".sass": "Sass", ".less": "Less",
    ".svelte": "Svelte", ".vue": "Vue", ".html": "HTML", ".htm": "HTML",
    ".json": "JSON", ".jsonl": "JSONL", ".yaml": "YAML", ".yml": "YAML",
    ".toml": "TOML", ".ini": "INI", ".cfg": "CFG", ".xml": "XML",
    ".csv": "CSV", ".lock": "Lock", ".md": "Markdown", ".txt": "Text", ".rst": "RST",
}


def is_pruned(dirpath):
    """True if any path segment is a prune dir (checked on absolute path)."""
    parts = set(os.path.normpath(dirpath).split(os.sep))
    return bool(parts & PRUNE_DIRS)


def walk(root, prune=True):
    """os.walk wrapper that prunes build/dep dirs and yields (root, files)."""
    for dirpath, dirs, files in os.walk(root):
        if prune and is_pruned(dirpath):
            dirs[:] = []
            continue
        if prune:
            dirs[:] = [d for d in dirs if d not in PRUNE_DIRS]
        yield dirpath, files


def count_lines(path):
    """Physical line count; returns (total_lines, non_empty_lines). Binary -> (0,0)."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        if b"\x00" in raw[:8192]:
            return 0, 0
        text = raw.decode("utf-8", errors="ignore")
        total = text.count("\n") + (0 if text.endswith("\n") else 1 if text else 0)
        nonempty = sum(1 for ln in text.splitlines() if ln.strip())
        return total, nonempty
    except OSError:
        return 0, 0


def rel(path):
    return os.path.relpath(path, PROJECT_ROOT).replace(os.sep, "/")
