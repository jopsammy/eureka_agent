#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f31 单点扫描工具集（E12 单点资产；B-01/B-02/C-03 复用，不各写一套）。

子命令：
  scan  有界引用/出现扫描（literal 或 regex；排除目录；deadline/上限护栏）
  dups  有界精确重复检测（同 size 再同 md5 分组；排除目录；护栏同上）
  rows  债项表行校验（编号/类型/证据/影响/优先级/建议动作 六列非空）
  tree  有界目录枚举（目录条目计数；供证据落盘）

运行示例（cwd = D:/eureka_agent）：
  python test_reports/f31/tools/f31_tools.py scan --pattern governance_submit --roots modules --exts .py
  python test_reports/f31/tools/f31_tools.py scan --pattern "seq_X\\d" --regex --roots . --out test_reports/f31/b02/seq_scan.txt
  python test_reports/f31/tools/f31_tools.py dups --roots . --min-size 0 --deadline 150
  python test_reports/f31/tools/f31_tools.py rows --file .trae/specs/f31-architecture-audit/ledger/debt_B01_redundant.md
  python test_reports/f31/tools/f31_tools.py tree --path . --depth 1 --out test_reports/f31/a06_tree.txt

护栏：每次运行内建 deadline（默认 180s，硬上限 280s）+ 文件数上限 + 内存阈值断言；
     禁无界循环；输出含 STATUS（OK / DEADLINE_ABORTED / CAP_REACHED）与器械自检计数。
用法纪律：脚本只读被扫描对象；写输出仅当显式 --out（父目录自动创建）。
"""

import argparse
import hashlib
import os
import re
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_EXCLUDE_DIRS = [
    "node_modules", ".git", "__pycache__", ".pytest_cache", ".venv", "venv",
    ".mypy_cache", ".ruff_cache", ".pytest_tmp", ".cache",
]

DEADLINE_HARD_CAP = 280.0
DEFAULT_DEADLINE = 180.0


class Budget:
    def __init__(self, deadline):
        self.t0 = time.time()
        self.deadline = min(max(1.0, float(deadline)), DEADLINE_HARD_CAP)
        self.expired = False

    def check(self):
        if time.time() - self.t0 > self.deadline:
            self.expired = True
        return self.expired

    @property
    def elapsed(self):
        return time.time() - self.t0


def mem_check(min_mb=3000.0):
    """资源阈值断言 + 自检回显。返回 (ok, avail_mb_or_None)。"""
    try:
        import psutil
        avail = psutil.virtual_memory().available / 1024.0 / 1024.0
        print("avail_MB=%.0f" % avail)
        if avail < min_mb:
            return False, avail
        return True, avail
    except Exception as e:
        print("psutil-unavailable: %s" % e)
        return True, None


def repo_rel(p, root):
    try:
        return str(Path(p).resolve().relative_to(Path(root).resolve())).replace("\\", "/")
    except Exception:
        return str(p)


def iter_files(roots, root, exclude_dirs, exts, max_files, budget, stats):
    """repr 有界文件迭代；产出 (openable_path, relpath)。"""
    excluded = {d.lower() for d in exclude_dirs}
    extset = None
    if exts:
        extset = tuple(
            (e if e.startswith(".") else "." + e).lower() for e in exts
        )
    for r in roots:
        rp = Path(r)
        if not rp.is_absolute():
            rp = Path(root) / r
        if not rp.exists():
            stats["missing_roots"].append(str(r))
            continue
        if rp.is_file():
            stats["considered"] += 1
            if extset and not rp.name.lower().endswith(extset):
                continue
            yield rp
            continue
        for dirpath, dirnames, filenames in os.walk(str(rp)):
            dirnames[:] = sorted(
                [d for d in dirnames if d.lower() not in excluded]
            )
            for fn in sorted(filenames):
                stats["considered"] += 1
                if stats["considered"] > max_files:
                    stats["cap"] = True
                    return
                if budget.check():
                    stats["deadline"] = True
                    return
                if extset and not fn.lower().endswith(extset):
                    continue
                yield Path(dirpath) / fn


def read_text(path, max_size):
    try:
        if os.path.getsize(path) > max_size:
            return None, "size"
        data = Path(path).read_bytes()
    except Exception:
        return None, "io"
    if b"\x00" in data[:4096]:
        return None, "binary"
    try:
        return data.decode("utf-8", errors="replace"), None
    except Exception:
        return None, "decode"


def cmd_scan(args):
    root = Path(args.repo_root).resolve()
    ok, _ = mem_check(args.min_avail_mb)
    if not ok:
        print("STATUS=LOW_MEMORY_ABORT")
        return 4
    budget = Budget(args.deadline)
    stats = {"considered": 0, "scanned": 0, "skipped": 0,
             "missing_roots": [], "cap": False, "deadline": False}
    if not args.no_default_excludes:
        exclude_dirs = DEFAULT_EXCLUDE_DIRS + list(args.exclude_dirs or [])
    else:
        exclude_dirs = list(args.exclude_dirs or [])
    pat = args.pattern if args.regex else re.escape(args.pattern)
    rx = re.compile(pat)
    matches_total = 0
    match_files = []
    samples = []
    for p in iter_files(args.roots, root, exclude_dirs, args.exts,
                        args.max_files, budget, stats):
        text, why = read_text(p, args.max_size)
        if text is None:
            stats["skipped"] += 1
            continue
        stats["scanned"] += 1
        cnt = 0
        for i, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                cnt += 1
                if len(samples) < args.max_samples:
                    samples.append("%s:%d: %s" % (
                        repo_rel(p, root), i, line.strip()[:160]))
        if cnt:
            matches_total += cnt
            match_files.append((repo_rel(p, root), cnt))
    match_files.sort(key=lambda x: (-x[1], x[0]))
    lines = []
    lines.append("== f31_tools scan ==")
    lines.append("PATTERN=%r regex=%s" % (args.pattern, args.regex))
    lines.append("ROOTS=%s" % ",".join(args.roots))
    lines.append("FILTER_EXTS=%s" % (",".join(args.exts) if args.exts else "*"))
    lines.append("EXCLUDE_DIRS=%s" % ",".join(exclude_dirs))
    lines.append("FILES_CONSIDERED=%d" % stats["considered"])
    lines.append("FILES_SCANNED=%d" % stats["scanned"])
    lines.append("FILES_SKIPPED=%d" % stats["skipped"])
    lines.append("MATCH_FILES=%d" % len(match_files))
    lines.append("MATCHES_TOTAL=%d" % matches_total)
    lines.append("MISSING_ROOTS=%s" % (",".join(stats["missing_roots"]) or "-"))
    for rel, cnt in match_files[:60]:
        lines.append("  FILE %-100s x%d" % (rel, cnt))
    if len(match_files) > 60:
        lines.append("  ... (%d more files)" % (len(match_files) - 60))
    if samples:
        lines.append("SAMPLES:")
        lines.extend("  " + s for s in samples)
    if stats["cap"]:
        status = "CAP_REACHED"
    elif stats["deadline"]:
        status = "DEADLINE_ABORTED"
    else:
        status = "OK"
    lines.append("STATUS=%s" % status)
    lines.append("ELAPSED=%.1fs" % budget.elapsed)
    out = "\n".join(lines)
    print(out)
    if args.out:
        op = Path(args.out)
        if not op.is_absolute():
            op = root / op
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(out + "\n", encoding="utf-8")
        print("wrote: %s" % op)
    return 3 if stats["deadline"] else 0


def cmd_dups(args):
    root = Path(args.repo_root).resolve()
    ok, _ = mem_check(args.min_avail_mb)
    if not ok:
        print("STATUS=LOW_MEMORY_ABORT")
        return 4
    budget = Budget(args.deadline)
    stats = {"considered": 0, "scanned": 0, "skipped": 0,
             "missing_roots": [], "cap": False, "deadline": False}
    if not args.no_default_excludes:
        exclude_dirs = DEFAULT_EXCLUDE_DIRS + list(args.exclude_dirs or [])
    else:
        exclude_dirs = list(args.exclude_dirs or [])
    size_map = {}
    for p in iter_files(args.roots, root, exclude_dirs, args.exts,
                        args.max_files, budget, stats):
        try:
            size = os.path.getsize(p)
        except Exception:
            stats["skipped"] += 1
            continue
        if size < args.min_size:
            stats["skipped"] += 1
            continue
        stats["scanned"] += 1
        size_map.setdefault(size, []).append(p)
    hash_map = {}
    for size, files in sorted(size_map.items()):
        if len(files) < 2:
            continue
        for p in files:
            if budget.check():
                stats["deadline"] = True
                break
            try:
                h = hashlib.md5(Path(p).read_bytes()).hexdigest()
            except Exception:
                stats["skipped"] += 1
                continue
            hash_map.setdefault((size, h), []).append(p)
        if stats["deadline"]:
            break
    groups = [(k, v) for k, v in hash_map.items() if len(v) >= 2]
    groups.sort(key=lambda kv: (-kv[0][0] * (len(kv[1]) - 1), -len(kv[1])))
    lines = []
    lines.append("== f31_tools dups ==")
    lines.append("ROOTS=%s" % ",".join(args.roots))
    lines.append("MIN_SIZE=%d" % args.min_size)
    lines.append("FILES_CONSIDERED=%d" % stats["considered"])
    lines.append("FILES_HASHED_CANDIDATES=%d" % stats["scanned"])
    lines.append("DUP_GROUPS=%d" % len(groups))
    wasted = sum(k[0] * (len(v) - 1) for k, v in groups)
    lines.append("WASTED_BYTES_EXTRA_COPIES=%d" % wasted)
    for (size, h), files in groups[:80]:
        lines.append("  GROUP size=%d md5=%s n=%d" % (size, h, len(files)))
        for p in files[:12]:
            lines.append("    - %s" % repo_rel(p, root))
        if len(files) > 12:
            lines.append("    ... (%d more)" % (len(files) - 12))
    if len(groups) > 80:
        lines.append("  ... (%d more groups)" % (len(groups) - 80))
    if stats["cap"]:
        status = "CAP_REACHED"
    elif stats["deadline"]:
        status = "DEADLINE_ABORTED"
    else:
        status = "OK"
    lines.append("STATUS=%s" % status)
    lines.append("ELAPSED=%.1fs" % budget.elapsed)
    out = "\n".join(lines)
    print(out)
    if args.out:
        op = Path(args.out)
        if not op.is_absolute():
            op = root / op
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(out + "\n", encoding="utf-8")
        print("wrote: %s" % op)
    return 3 if stats["deadline"] else 0


def cmd_rows(args):
    root = Path(args.repo_root).resolve()
    f = Path(args.file)
    if not f.is_absolute():
        f = root / f
    if not f.exists():
        print("file not found: %s" % f)
        return 5
    rx = re.compile(args.id_regex)
    rows = 0
    fails = []
    for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if not cells or not rx.match(cells[0]):
            continue
        rows += 1
        rid = cells[0]
        need = ["类型", "证据", "影响", "优先级", "建议动作"]
        reasons = []
        if len(cells) < 6:
            reasons.append("cols=%d (<6)" % len(cells))
        else:
            for idx, name in enumerate(need, start=1):
                if not cells[idx]:
                    reasons.append("empty:%s" % name)
                elif name == "证据" and len(cells[idx]) < args.min_evidence_len:
                    reasons.append("evidence-too-short(<%d)" % args.min_evidence_len)
        if reasons:
            fails.append("L%d %s: %s" % (i, rid, "; ".join(reasons)))
    print("== f31_tools rows ==")
    print("FILE=%s" % f)
    print("ROWS_FOUND=%d" % rows)
    print("ROWS_FAIL=%d" % len(fails))
    for x in fails:
        print("  FAIL " + x)
    if rows == 0:
        print("STATUS=NO_ROWS")
        return 2
    if fails:
        print("STATUS=FAIL")
        return 1
    print("STATUS=OK")
    return 0


def cmd_tree(args):
    root = Path(args.repo_root).resolve()
    ok, _ = mem_check(args.min_avail_mb)
    if not ok:
        print("STATUS=LOW_MEMORY_ABORT")
        return 4
    budget = Budget(args.deadline)
    base = Path(args.path)
    if not base.is_absolute():
        base = root / base
    if not base.exists():
        print("path not found: %s" % base)
        return 5
    excluded = {d.lower() for d in (args.exclude_dirs or [])}
    lines = []
    lines.append("== f31_tools tree ==")
    lines.append("PATH=%s depth=%d" % (repo_rel(base, root), args.depth))
    counter = {"files": 0, "dirs": 0}

    def walk(d, depth, prefix):
        if depth > args.depth or budget.check():
            return
        try:
            entries = sorted(os.scandir(str(d)), key=lambda e: e.name.lower())
        except Exception as e:
            lines.append(prefix + "  <error: %s>" % e)
            return
        for e in entries:
            if e.is_dir():
                if e.name.lower() in excluded:
                    if args.show_excluded:
                        lines.append(prefix + e.name + "/ (excluded)")
                    continue
                counter["dirs"] += 1
                cnt = ""
                try:
                    n = sum(1 for _ in os.scandir(e.path))
                    cnt = " (%d entries)" % n
                except Exception:
                    cnt = ""
                lines.append(prefix + e.name + "/" + cnt)
                walk(Path(e.path), depth + 1, prefix + "    ")
            else:
                counter["files"] += 1
                try:
                    sz = os.path.getsize(e.path)
                    lines.append(prefix + "%s (%d B)" % (e.name, sz))
                except Exception:
                    lines.append(prefix + e.name)

    walk(base, 1, "")
    if base.is_file():
        counter["files"] += 1
        lines.append(base.name)
    lines.append("FILES=%d DIRS=%d" % (counter["files"], counter["dirs"]))
    lines.append("STATUS=%s" % ("DEADLINE_ABORTED" if budget.expired else "OK"))
    lines.append("ELAPSED=%.1fs" % budget.elapsed)
    out = "\n".join(lines)
    print(out)
    if args.out:
        op = Path(args.out)
        if not op.is_absolute():
            op = root / op
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(out + "\n", encoding="utf-8")
        print("wrote: %s" % op)
    return 3 if budget.expired else 0


def build_parser():
    ap = argparse.ArgumentParser(description="f31 single-point scan tools")
    ap.add_argument("--repo-root", default=str(DEFAULT_REPO_ROOT))
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan")
    s.add_argument("--pattern", required=True)
    s.add_argument("--regex", action="store_true")
    s.add_argument("--roots", nargs="+", required=True)
    s.add_argument("--exts", nargs="*", default=[])
    s.add_argument("--exclude-dirs", nargs="*", default=[])
    s.add_argument("--no-default-excludes", action="store_true")
    s.add_argument("--deadline", type=float, default=DEFAULT_DEADLINE)
    s.add_argument("--max-files", type=int, default=200000)
    s.add_argument("--max-size", type=int, default=2000000)
    s.add_argument("--max-samples", type=int, default=120)
    s.add_argument("--min-avail-mb", type=float, default=3000)
    s.add_argument("--out", default=None)
    s.set_defaults(func=cmd_scan)

    d = sub.add_parser("dups")
    d.add_argument("--roots", nargs="+", required=True)
    d.add_argument("--exts", nargs="*", default=[])
    d.add_argument("--exclude-dirs", nargs="*", default=[])
    d.add_argument("--no-default-excludes", action="store_true")
    d.add_argument("--min-size", type=int, default=0)
    d.add_argument("--deadline", type=float, default=DEFAULT_DEADLINE)
    d.add_argument("--max-files", type=int, default=200000)
    d.add_argument("--min-avail-mb", type=float, default=3000)
    d.add_argument("--out", default=None)
    d.set_defaults(func=cmd_dups)

    r = sub.add_parser("rows")
    r.add_argument("--file", required=True)
    r.add_argument("--id-regex", default=r"D-B\d{2}-\d{3}")
    r.add_argument("--min-evidence-len", type=int, default=4)
    r.set_defaults(func=cmd_rows)

    t = sub.add_parser("tree")
    t.add_argument("--path", required=True)
    t.add_argument("--depth", type=int, default=1)
    t.add_argument("--exclude-dirs", nargs="*", default=[])
    t.add_argument("--show-excluded", action="store_true")
    t.add_argument("--deadline", type=float, default=DEFAULT_DEADLINE)
    t.add_argument("--min-avail-mb", type=float, default=3000)
    t.add_argument("--out", default=None)
    t.set_defaults(func=cmd_tree)

    return ap


def main():
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
