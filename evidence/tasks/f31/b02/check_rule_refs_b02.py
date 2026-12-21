#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规则内引用路径存在性核验器 v2（⑤ 规则失配；非引用扫描——引用检索经 E12 单点 scan）。

用法：python test_reports/f31/b02/check_rule_refs_b02.py --out <txt>
范围：`.trae/rules/*.md`、`.opencode/rules/*.md`、`.eureka/rules/*.md`。
抽取路径形 token 并核验存在性；分类：
  OK        = 存在
  MISS      = 不存在（真实路径引用缺口候选）
  skip(*)   = 占位/模板示例/纯扩展名/星号示例/花括号包裹残片
  AMBIG     = 单斜杠无扩展名无尾斜杠（散文短语与目录引用难分——单列供人读）
裸文件名在候选目录（根/.trae/documents/.trae/specs/.trae/rules/.opencode/rules/.opencode/skills/.eureka 等）
做有界非递归查找；找不到且形如 202605xx_（模板示例日期段）→ skip(example)。
"""
import argparse
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

REPO = Path(__file__).resolve().parents[3]

KNOWN_PREFIXES = (
    "modules/", "public/", ".trae/", ".opencode/", ".eureka/", ".anchors/",
    "test_reports/", "tests/", "cherry-studio-v1.9/", "cherry-studio/",
    "opencode/", "vscode/", "工程预思考/", "理论基础/", "sandbox/",
    "evidence/", "probe-targets/", "skill_tune_env/", ".dbg/", "docs/",
    "src/", "packages/", "scripts/",
)
ROOT_FILES = ("AGENTS.md", "README.md", "current-note.md", "ANCHORSHISTORY.md",
              "STARTUP.md", "OPENCODE_MIGRATION.md")
GENERIC_BARE_SKIP = ("config.json", "config.yaml", "settings.json", "app.py",
                     "main.py", "start.bat", "SKILL.md", "CHANGELOG.md", "HISTORY.md",
                     "note.md", "spec.md", "tasks.md", "checklist.md", "topology.md")
BARE_SEARCH_DIRS = (".", ".trae/documents", ".trae/specs", ".trae/rules", ".trae/skills",
                    ".opencode/rules", ".opencode/skills", ".eureka/rules", ".eureka",
                    "public/schema", "public/interface_stub", "public/config_template",
                    "modules", "tests", "test_reports")
EXT_RX = re.compile(r"\.(md|py|ts|tsx|json|pyi|tex|log|sh|bat|mjs|mts|cjs)$", re.I)
TOKEN_RX = re.compile(r"[A-Za-z0-9_\u4e00-\u9fa5./\\\-]+")
PLACEHOLDER_MARKERS = ("<", ">", "{", "}", "*", "NN_", "YYYY", "模块N", "…", "...", "xxx", "yyy")


def clean(tok):
    tok = tok.strip().strip("`'\"()[]<>|,;:、。；：！？!?")
    tok = tok.replace("\\", "/")
    low = tok.lower()
    for pref in ("d:/eureka_agent/", "d:/eureka_agent", "file:///d:/eureka_agent/"):
        if low.startswith(pref):
            tok = tok[len(pref):]
            low = tok.lower()
    while tok.startswith("./"):
        tok = tok[2:]
    return tok.rstrip("/").strip()


def is_placeholder(tok):
    low = tok.lower()
    if any(m.lower() in low for m in PLACEHOLDER_MARKERS):
        return True
    if tok in ("modules", "public", ".trae", ".opencode", ".eureka", "tests", "test_reports", "docs"):
        return True
    return False


def bare_found(name):
    for d in BARE_SEARCH_DIRS:
        if (REPO / d / name).exists():
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    rules_dirs = [".trae/rules", ".opencode/rules", ".eureka/rules"]
    lines = []
    lines.append("== check_rule_refs_b02 v2 ==")
    lines.append("REPO=%s" % REPO)
    missing, ambig = [], []
    per_file = {}
    for rd in rules_dirs:
        d = REPO / rd
        if not d.exists():
            lines.append("DIR-MISSING: %s" % rd)
            continue
        for f in sorted(d.glob("*.md")):
            rel = "%s/%s" % (rd, f.name)
            stats = {"ok": 0, "miss": 0, "skip": 0, "ambig": 0}
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for m in TOKEN_RX.finditer(line):
                    raw = m.group(0)
                    start = m.start()
                    prev = line[start - 1] if start > 0 else ""
                    tok = clean(raw)
                    if not tok:
                        continue
                    if prev in ("*", ">"):
                        stats["skip"] += 1
                        continue
                    if is_placeholder(tok):
                        stats["skip"] += 1
                        continue
                    if tok.startswith(".") and "/" not in tok:
                        stats["skip"] += 1
                        continue
                    if "/" in tok:
                        low = tok.lower()
                        if not any(low.startswith(p.lower()) for p in KNOWN_PREFIXES):
                            stats["skip"] += 1
                            continue
                        seg = tok.rstrip("/").split("/")[-1]
                        trailing_slash = raw.rstrip().endswith("/")
                        if tok.count("/") == 1 and not EXT_RX.search(seg) and not trailing_slash:
                            stats["ambig"] += 1
                            ambig.append((rel, i, tok, line.strip()[:170]))
                            continue
                        if (REPO / tok.rstrip("/")).exists():
                            stats["ok"] += 1
                        else:
                            stats["miss"] += 1
                            missing.append((rel, i, tok, line.strip()[:170]))
                        continue
                    if EXT_RX.search(tok):
                        if tok in GENERIC_BARE_SKIP or re.match(r"^202605\d{2}_", tok):
                            stats["skip"] += 1
                            continue
                        if bare_found(tok):
                            stats["ok"] += 1
                        else:
                            stats["miss"] += 1
                            missing.append((rel, i, tok, line.strip()[:170]))
                        continue
                    stats["skip"] += 1
            per_file[rel] = stats
    lines.append("PER-FILE (ok/miss/skip/ambig)：")
    for rel, s in per_file.items():
        lines.append("  %-42s ok=%3d miss=%2d skip=%2d ambig=%2d" % (rel, s["ok"], s["miss"], s["skip"], s["ambig"]))
    lines.append("MISS_TOTAL=%d" % len(missing))
    for rel, i, tok, snippet in missing:
        lines.append("  MISS %s:%d  %s" % (rel, i, tok))
        lines.append("       | %s" % snippet)
    lines.append("AMBIG_TOTAL=%d" % len(ambig))
    for rel, i, tok, snippet in ambig:
        lines.append("  AMBIG %s:%d  %s" % (rel, i, tok))
        lines.append("       | %s" % snippet)
    out = "\n".join(lines)
    print(out)
    op = Path(args.out)
    if not op.is_absolute():
        op = REPO / op
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(out + "\n", encoding="utf-8")
    print("wrote: %s" % op)
    return 0


if __name__ == "__main__":
    sys.exit(main())
