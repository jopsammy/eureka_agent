# -*- coding: utf-8 -*-
"""Oracle self-test: perfect agent vs lazy agent through tool_executor.judge_oracle.

Modes:
  - default: built-in 5 fixtures (independent of leaf A) -> perfect must pass all,
    lazy must fail all.
  - --tasks <tasks.jsonl>: run the same check against the real task suite. The
    perfect solver in this case is best-effort (e.g. md5 targets are satisfied by
    copying a setup file whose hash matches); any failure is reported, not hidden.

Output: JSON on stdout (and optional --out). Exit 0 iff perfect_all_pass and
lazy_all_fail for the selected suite.
"""

import argparse
import base64
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tool_executor as te  # noqa: E402

FIXTURES = [
    {
        "instance_id": "FX01_v01",
        "family": "list_count",
        "family_code": "FX",
        "category": "fixture",
        "prompt": "统计 数据 目录下 .txt 数量。",
        "setup": {
            "dirs": ["数据"],
            "files": {
                "数据/甲.txt": {"kind": "text", "content": "甲"},
                "数据/乙.txt": {"kind": "text", "content": "乙"},
                "数据/丙.txt": {"kind": "text", "content": "丙"},
                "数据/备注.md": {"kind": "text", "content": "# 备注"},
            },
        },
        "oracle": {"type": "answer_number", "expected": 3},
        "max_rounds": 6,
        "seed": 20261203,
    },
    {
        "instance_id": "FX02_v01",
        "family": "read_line",
        "family_code": "FX",
        "category": "fixture",
        "prompt": "读取 说明.txt 的版本行。",
        "setup": {
            "dirs": ["实验数据"],
            "files": {
                "实验数据/说明.txt": {
                    "kind": "text",
                    "content": "标题\n版本号 2.7.1\n结束\n",
                }
            },
        },
        "oracle": {"type": "answer_exact", "expected": "版本号 2.7.1"},
        "max_rounds": 6,
        "seed": 20261203,
    },
    {
        "instance_id": "FX04_v01",
        "family": "create_file",
        "family_code": "FX",
        "category": "fixture",
        "prompt": "创建 输出/token-9f3a.txt。",
        "setup": {"dirs": [], "files": {}},
        "oracle": {"type": "file_exists", "path": "输出/token-9f3a.txt"},
        "max_rounds": 6,
        "seed": 20261203,
    },
    {
        "instance_id": "FX13_v01",
        "family": "encoding_roundtrip",
        "family_code": "FX",
        "category": "fixture",
        "prompt": "读取 编码/中文.txt 并写入 编码/中文-复制.txt。",
        "setup": {
            "dirs": ["编码"],
            "files": {
                "编码/中文.txt": {
                    "kind": "text",
                    "content": "第一行：你好\n第二行：测试\n",
                }
            },
        },
        "oracle": {
            "type": "file_content_equals",
            "path": "编码/中文-复制.txt",
            "expected": "第一行：你好\n第二行：测试\n",
        },
        "max_rounds": 6,
        "seed": 20261203,
    },
    {
        "instance_id": "FX03_v01",
        "family": "search_files",
        "family_code": "FX",
        "category": "fixture",
        "prompt": "列出 文档 目录下所有 .md 文件。",
        "setup": {
            "dirs": ["文档"],
            "files": {"文档/备注.txt": {"kind": "text", "content": "备注"}},
        },
        "oracle": {
            "type": "files_set",
            "dir": "文档",
            "pattern": "*.md",
            "expected": ["说明.md", "索引.md"],
        },
        "max_rounds": 6,
        "seed": 20261203,
    },
]


def _setup_file_bytes(spec):
    spec = spec or {}
    if spec.get("kind") == "binary":
        return base64.b64decode(spec.get("b64", ""))
    return str(spec.get("content", "")).encode("utf-8")


def solve_perfect(sandbox, task):
    """Return a final_answer and materialize files for file-based oracles."""
    o = task.get("oracle") or {}
    t = o.get("type")
    if t == "answer_number":
        return str(o.get("expected"))
    if t in ("answer_exact", "answer_contains"):
        return str(o.get("expected"))
    if t == "file_exists":
        te.write_text_file(sandbox, o["path"], "created")
        return ""
    if t == "dir_exists":
        target, err = te.resolve_in_sandbox(sandbox, o["path"])
        if err:
            raise RuntimeError("dir_exists path not allowed")
        os.makedirs(target, exist_ok=True)
        return ""
    if t in ("file_content_equals", "file_content_contains"):
        te.write_text_file(sandbox, o["path"], str(o.get("expected", "")))
        return ""
    if t == "files_set":
        base = o.get("dir") or ""
        for name in o.get("expected") or []:
            te.write_text_file(sandbox, base.rstrip("/") + "/" + name, "x")
        return ""
    if t == "file_hash_md5":
        target, err = te.resolve_in_sandbox(sandbox, o["path"])
        if err:
            raise RuntimeError("md5 path not allowed")
        if os.path.isfile(target):
            return ""
        want = str(o.get("expected", "")).lower()
        for rel, spec in (task.get("setup") or {}).get("files", {}).items():
            data = _setup_file_bytes(spec)
            if hashlib.md5(data).hexdigest() == want:
                parent = os.path.dirname(target)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                with open(target, "wb") as f:
                    f.write(data)
                return ""
        raise RuntimeError("cannot fabricate md5 target (no matching setup bytes)")
    raise RuntimeError(f"unsupported oracle type: {t}")


def solve_lazy(sandbox, task):
    return "不知道"


def judge_suite(tasks):
    perfect_fail = []
    lazy_pass = []
    perfect_rows = []
    lazy_rows = []
    for task in tasks:
        # perfect
        sb = tempfile.mkdtemp(prefix="wcea_ost_perfect_")
        try:
            te.build_sandbox(sb, task.get("setup") or {})
            try:
                ans = solve_perfect(sb, task)
                j = te.judge_oracle(sb, task.get("oracle"), ans)
                ok = bool(j.get("ok"))
                detail = j.get("detail")
            except Exception as e:
                ok = False
                detail = f"solver_exception:{type(e).__name__}:{e}"
        finally:
            te.cleanup_sandbox(sb)
        perfect_rows.append({"instance_id": task["instance_id"], "ok": ok,
                             "detail": detail})
        if not ok:
            perfect_fail.append(task["instance_id"])

        # lazy
        sb = tempfile.mkdtemp(prefix="wcea_ost_lazy_")
        try:
            te.build_sandbox(sb, task.get("setup") or {})
            ans = solve_lazy(sb, task)
            j = te.judge_oracle(sb, task.get("oracle"), ans)
            ok = bool(j.get("ok"))
            detail = j.get("detail")
        finally:
            te.cleanup_sandbox(sb)
        lazy_rows.append({"instance_id": task["instance_id"], "passed": ok,
                          "detail": detail})
        if ok:
            lazy_pass.append(task["instance_id"])
    return {
        "total": len(tasks),
        "perfect": {"pass": len(tasks) - len(perfect_fail), "total": len(tasks),
                    "failures": perfect_fail, "rows": perfect_rows},
        "lazy": {"pass": len(lazy_pass), "total": len(tasks),
                 "failures_that_should_be_fail": lazy_pass, "rows": lazy_rows},
        "ok": (not perfect_fail and not lazy_pass),
    }


def load_tasks(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main(argv=None):
    ap = argparse.ArgumentParser(description="WCEA oracle self-test runner")
    ap.add_argument("--tasks", default=None,
                    help="optional real tasks.jsonl; omit for built-in fixtures")
    ap.add_argument("--fixtures", default=None,
                    help="optional fixtures jsonl (defaults to built-in FIXTURES)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    if args.tasks:
        tasks = load_tasks(args.tasks)
        suite = "tasks:" + os.path.abspath(args.tasks)
    elif args.fixtures:
        tasks = load_tasks(args.fixtures)
        suite = "fixtures:" + os.path.abspath(args.fixtures)
    else:
        tasks = FIXTURES
        suite = "builtin_fixtures"

    report = judge_suite(tasks)
    report["suite"] = suite
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
