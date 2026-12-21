# -*- coding: utf-8 -*-
"""scan_brand.py —— f30 品牌残留扫描器（B1/B5 判据工具；纯只读）。

本脚本是 f30 支线「品牌与表现层统一」的静态判据工具：
- B1 / C-B：应用身份字符串（应用名/描述/作者/homepage/appId/协议/窗口标题）无 cherry 指向；
- B5 / C-T：品牌文案 / 链接 / 反馈 / UI 说明残留清理闭合（含 i18n locales 与 translate）；
- B4 / C-U：更新源指向（dev-app-update.yml / electron-builder publish / nsis 安装器 URL）。

用法 / 白名单 schema / 退出码 / 护栏说明：见同目录 README.md。
红先证两跑证据由 run_red_green.py 产出（evidence/summary_<phase>.md / .json）。
实现为纯 Python（不依赖 ripgrep、不起任何子进程）；扫描全程只读，不写任何被测文件。
"""
from __future__ import annotations

import argparse
import bisect
import ctypes
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

TOOL_NAME = "scan_brand.py"
SCHEMA_VERSION = "1.0.0"
BINARY_SNIFF_BYTES = 8192
SNIPPET_MAX = 200
MATCHED_MAX = 120
RSS_CHECK_EVERY = 250

DEFAULT_PATTERNS = [
    {
        "id": "name",
        "regex": r"cherry[-\s]*studio",
        "desc": "品牌名（合写 CherryStudio / 连字符 cherry-studio / 空格 Cherry Studio / 小写变体）",
    },
    {
        "id": "hq",
        "regex": r"cherryhq",
        "desc": "GitHub 组织名（github.com/CherryHQ，反馈/源码链接）",
    },
    {
        "id": "domain",
        "regex": r"cherry-ai",
        "desc": "域名/邮箱/更新源（cherry-ai.com、releases.cherry-ai.com、docs.cherry-ai.com、support@cherry-ai.com）",
    },
    {
        "id": "author",
        "regex": r"kangfenmao",
        "desc": "作者名/npm 命名空间（com.kangfenmao.CherryStudio、@kangfenmao/*）",
    },
]

SURFACE_PRESETS = {
    "f30": [
        "src/renderer",
        "src/main",
        "packages/shared",
        "package.json",
        "electron-builder.yml",
        "dev-app-update.yml",
        "build",
    ],
    "b1": ["package.json", "electron-builder.yml", "src/main", "packages/shared"],
    "b4": [
        "electron-builder.yml",
        "dev-app-update.yml",
        "src/main/services/AppUpdater.ts",
        "build/nsis-installer.nsh",
    ],
    "b5": ["src/renderer"],
}

EXCLUDE_DIR_NAMES = {
    "node_modules",
    ".git",
    "dist",
    "out",
    "coverage",
    "__pycache__",
    ".vscode",
    ".turbo",
}
EXCLUDE_FILE_SUFFIXES = (".map", ".min.js", ".min.css")


class _Stop(Exception):
    def __init__(self, reason: str, detail: str):
        super().__init__(reason)
        self.reason = reason
        self.detail = detail


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def avail_system_mb():
    if sys.platform != "win32":
        return None
    try:
        status = _MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return status.ullAvailPhys / (1024 * 1024)
    except Exception:
        return None


def self_rss_mb():
    if sys.platform != "win32":
        return None
    try:
        counters = _PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        fn = None
        for dll, name in (("kernel32", "K32GetProcessMemoryInfo"), ("psapi", "GetProcessMemoryInfo")):
            try:
                fn = getattr(getattr(ctypes.windll, dll), name)
                break
            except Exception:
                fn = None
        if fn is None:
            return None
        if not fn(handle, ctypes.byref(counters), counters.cb):
            return None
        return counters.WorkingSetSize / (1024 * 1024)
    except Exception:
        return None


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def glob_to_regex(pattern: str) -> str:
    p = pattern.replace("\\", "/")
    out = []
    i = 0
    n = len(p)
    while i < n:
        c = p[i]
        if c == "*":
            if p.startswith("**/", i):
                out.append("(?:.*/)?")
                i += 3
            elif p.startswith("**", i):
                out.append(".*")
                i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return "(?s:" + "".join(out) + r")\Z"


def load_patterns(path):
    if path is None:
        raw = [dict(p) for p in DEFAULT_PATTERNS]
    else:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        raw = doc["patterns"] if isinstance(doc, dict) else doc
    patterns = []
    for p in raw:
        if not p.get("id") or not p.get("regex"):
            raise ValueError(f"invalid pattern entry: {p!r}")
        item = dict(p)
        item["_rx"] = re.compile(p["regex"], re.IGNORECASE)
        item.setdefault("desc", "")
        patterns.append(item)
    if not patterns:
        raise ValueError("empty pattern set")
    return patterns


def load_whitelist(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    entries = []
    for e in doc.get("entries", []):
        if e.get("status", "active") != "active":
            continue
        if not e.get("reason"):
            raise ValueError(f"whitelist entry {e.get('id')!r} missing mandatory 'reason'")
        entry = {
            "id": e.get("id") or f"W-{len(entries) + 1:03d}",
            "category": e.get("category", "uncategorized"),
            "reason": e["reason"],
            "pattern_ids": e.get("pattern_ids") or ["*"],
            "path_rx": [re.compile(glob_to_regex(g)) for g in (e.get("path_globs") or ["**"])],
            "line_rx": re.compile(e["line_regex"]) if e.get("line_regex") else None,
        }
        entries.append(entry)
    return entries


def whitelist_match(entry, rel_path, pattern_id, line_text):
    if entry["pattern_ids"] != ["*"] and pattern_id not in entry["pattern_ids"]:
        return False
    if not any(rx.match(rel_path) for rx in entry["path_rx"]):
        return False
    if entry["line_rx"] is not None and not entry["line_rx"].search(line_text):
        return False
    return True


def iter_candidates(root: Path, roots):
    missing = []
    for entry in roots:
        base = root / entry
        if base.is_file():
            yield base
        elif base.is_dir():
            for dp, dn, fn in os.walk(base):
                dn[:] = sorted(d for d in dn if d not in EXCLUDE_DIR_NAMES)
                for f in sorted(fn):
                    if f.endswith(EXCLUDE_FILE_SUFFIXES):
                        continue
                    yield Path(dp) / f
        else:
            missing.append(entry)
    if missing:
        iter_candidates.missing = missing


def scan_tree(root: Path, roots, patterns, whitelist, args):
    hits = []
    files_scanned = 0
    skipped_binary = 0
    skipped_large = 0
    aborted = None
    t0 = time.monotonic()

    iter_candidates.missing = []
    try:
        for fp in iter_candidates(root, roots):
            if time.monotonic() - t0 > args.deadline_sec:
                raise _Stop("deadline", f">{args.deadline_sec:g}s")
            if files_scanned >= args.max_files:
                raise _Stop("max-files", str(args.max_files))
            try:
                data = fp.read_bytes()
            except OSError:
                continue
            if len(data) > args.max_file_mb * 1024 * 1024:
                skipped_large += 1
                continue
            if b"\x00" in data[:BINARY_SNIFF_BYTES]:
                skipped_binary += 1
                continue
            text = data.decode("utf-8", errors="ignore")
            files_scanned += 1
            if files_scanned % RSS_CHECK_EVERY == 0:
                rss = self_rss_mb()
                if rss is not None and rss > args.max_rss_mb:
                    raise _Stop("rss", f"{rss:.0f}MB")
            rel = fp.relative_to(root).as_posix()
            line_starts = None
            for pat in patterns:
                for m in pat["_rx"].finditer(text):
                    if len(hits) >= args.max_hits:
                        raise _Stop("hit-cap", str(args.max_hits))
                    if line_starts is None:
                        line_starts = [0]
                        line_starts.extend(mm.end() for mm in re.finditer("\n", text))
                    idx = bisect.bisect_right(line_starts, m.start()) - 1
                    ls = line_starts[idx]
                    le = text.find("\n", ls)
                    if le == -1:
                        le = len(text)
                    line_text = text[ls:le]
                    hit = {
                        "file": rel,
                        "line": idx + 1,
                        "column": m.start() - ls + 1,
                        "pattern_id": pat["id"],
                        "matched": m.group(0)[:MATCHED_MAX],
                        "snippet": line_text.strip()[:SNIPPET_MAX],
                        "whitelisted": False,
                        "whitelist_id": None,
                        "whitelist_reason": None,
                    }
                    for entry in whitelist:
                        if whitelist_match(entry, rel, pat["id"], line_text):
                            hit["whitelisted"] = True
                            hit["whitelist_id"] = entry["id"]
                            hit["whitelist_reason"] = entry["reason"]
                            break
                    hits.append(hit)
    except _Stop as stop:
        aborted = {"reason": stop.reason, "detail": stop.detail}

    return {
        "hits": hits,
        "files_scanned": files_scanned,
        "skipped_binary": skipped_binary,
        "skipped_large": skipped_large,
        "missing_roots": list(iter_candidates.missing),
        "aborted": aborted,
        "elapsed_sec": round(time.monotonic() - t0, 3),
    }


def build_report(args, root, patterns, whitelist, scan):
    by_pattern = {p["id"]: {"desc": p["desc"], "total": 0, "whitelisted": 0, "unwhitelisted": 0} for p in patterns}
    by_entry = {}
    for h in scan["hits"]:
        slot = by_pattern[h["pattern_id"]]
        slot["total"] += 1
        slot["whitelisted" if h["whitelisted"] else "unwhitelisted"] += 1
        if h["whitelisted"]:
            e = by_entry.setdefault(h["whitelist_id"], {"count": 0, "reason": h["whitelist_reason"]})
            e["count"] += 1
    total = len(scan["hits"])
    whitelisted = sum(1 for h in scan["hits"] if h["whitelisted"])
    unwhitelisted = total - whitelisted
    if scan["aborted"]:
        result = "aborted"
    elif unwhitelisted > 0:
        result = "hits"
    else:
        result = "clean"
    satisfied = {
        "report": True,
        "clean": unwhitelisted == 0,
        "hits": unwhitelisted >= 1,
    }[args.expect]
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": TOOL_NAME,
        "generated_at": now_iso(),
        "root": str(root),
        "surface": args.surface,
        "surface_roots": list(args.roots) if args.roots else SURFACE_PRESETS[args.surface],
        "missing_roots": scan["missing_roots"],
        "patterns": [{"id": p["id"], "regex": p["regex"], "desc": p["desc"]} for p in patterns],
        "whitelist": {
            "path": str(Path(args.whitelist).resolve()),
            "entries_active": len(whitelist),
            "entries": [
                {"id": e["id"], "category": e["category"], "reason": e["reason"], "pattern_ids": e["pattern_ids"]}
                for e in whitelist
            ],
        },
        "limits": {
            "deadline_sec": args.deadline_sec,
            "max_hits": args.max_hits,
            "max_files": args.max_files,
            "max_file_mb": args.max_file_mb,
            "min_avail_mb": args.min_avail_mb,
            "max_rss_mb": args.max_rss_mb,
        },
        "summary": {
            "files_scanned": scan["files_scanned"],
            "skipped_binary": scan["skipped_binary"],
            "skipped_large": scan["skipped_large"],
            "total_hits": total,
            "whitelisted_hits": whitelisted,
            "unwhitelisted_hits": unwhitelisted,
            "by_pattern": by_pattern,
            "by_whitelist_entry": by_entry,
            "elapsed_sec": scan["elapsed_sec"],
            "aborted": scan["aborted"],
        },
        "expectation": {"mode": args.expect, "satisfied": satisfied, "result": result},
        "hits": scan["hits"],
    }


def print_console(report, max_sample):
    s = report["summary"]
    print(f"[scan_brand] root={report['root']}")
    print(f"[scan_brand] surface={report['surface']} patterns={len(report['patterns'])} "
          f"whitelist_entries={report['whitelist']['entries_active']}")
    if report["missing_roots"]:
        print(f"[scan_brand] WARN missing roots: {report['missing_roots']}")
    print(f"[scan_brand] files_scanned={s['files_scanned']} skipped_binary={s['skipped_binary']} "
          f"skipped_large={s['skipped_large']} elapsed={s['elapsed_sec']}s")
    print(f"[scan_brand] hits total={s['total_hits']} whitelisted={s['whitelisted_hits']} "
          f"unwhitelisted={s['unwhitelisted_hits']}")
    for pid, slot in s["by_pattern"].items():
        if slot["total"]:
            print(f"[scan_brand]   pattern {pid}: total={slot['total']} "
                  f"whitelisted={slot['whitelisted']} unwhitelisted={slot['unwhitelisted']}")
    if s["aborted"]:
        print(f"[scan_brand] ABORTED guard={s['aborted']['reason']} detail={s['aborted']['detail']}")
    samples = [h for h in report["hits"] if not h["whitelisted"]][:max_sample]
    if samples:
        print(f"[scan_brand] sample unwhitelisted hits (<= {max_sample}):")
        for h in samples:
            print(f"[scan_brand]   {h['file']}:{h['line']} [{h['pattern_id']}] {h['snippet']}")
    print(f"[scan_brand] expect={report['expectation']['mode']} "
          f"satisfied={report['expectation']['satisfied']} result={report['expectation']['result']}")


def parse_args(argv=None):
    ap = argparse.ArgumentParser(prog=TOOL_NAME, description="f30 brand residue scanner (read-only)")
    ap.add_argument("--root", required=True, help="scan root (e.g. D:/eureka_agent/cherry-studio-v1.9)")
    ap.add_argument("--surface", default="f30", choices=sorted(SURFACE_PRESETS), help="scan surface preset")
    ap.add_argument("--roots", nargs="*", default=None, help="explicit relative roots (override --surface)")
    ap.add_argument("--whitelist", default=str(Path(__file__).with_name("brand_whitelist.json")), help="whitelist json path")
    ap.add_argument("--patterns-file", default=None, help="optional pattern set json (overrides built-in)")
    ap.add_argument("--expect", default="report", choices=["report", "clean", "hits"], help="exit-code assertion mode")
    ap.add_argument("--json-out", default=None, help="write full structured report json to this path")
    ap.add_argument("--deadline-sec", type=float, default=120.0)
    ap.add_argument("--max-hits", type=int, default=5000)
    ap.add_argument("--max-files", type=int, default=20000)
    ap.add_argument("--max-file-mb", type=float, default=2.0)
    ap.add_argument("--min-avail-mb", type=float, default=2048.0)
    ap.add_argument("--max-rss-mb", type=float, default=1024.0)
    ap.add_argument("--print-sample", type=int, default=20)
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    root = Path(args.root).resolve()
    if not root.exists():
        print(f"[scan_brand] ERROR root not found: {root}")
        return 2
    avail = avail_system_mb()
    if avail is not None and avail < args.min_avail_mb:
        print(f"[scan_brand] ABORTED guard=avail detail=avail={avail:.0f}MB < {args.min_avail_mb:g}MB")
        return 3
    try:
        patterns = load_patterns(args.patterns_file)
        whitelist = load_whitelist(args.whitelist)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"[scan_brand] ERROR config: {exc}")
        return 2

    roots = args.roots if args.roots else SURFACE_PRESETS[args.surface]
    scan = scan_tree(root, roots, patterns, whitelist, args)
    report = build_report(args, root, patterns, whitelist, scan)

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print_console(report, args.print_sample)

    if report["summary"]["aborted"]:
        return 3
    return 0 if report["expectation"]["satisfied"] else 1


if __name__ == "__main__":
    sys.exit(main())
