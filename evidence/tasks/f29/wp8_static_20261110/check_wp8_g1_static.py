#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f29 WP8 / FC8 · G1 索引投影静态核对（只读，不跑 live、不起 dev）。

范围（静态）：
  1) G1 三个 append 写点的代码符号与调用点（file:line，动态定位，不硬编码）。
  2) append-only 纪律：无 writeFileSync / truncate / createWriteStream / 整表重建。
  3) 幂等去重：appendWorkspaceSessionIndexIfChanged 的语义等价比较（忽略 updated_at / instanceTag）。
  4) `.eureka/sessions.index.jsonl` 只读基线复算（raw / folded / 未命名 / parent 非空 / 重复 id / 字段完整性）。

用法（正式执行必须经 F40 唯一入口 test_reports/_harness/test_entry_adapter.py）：
  python check_wp8_g1_static.py --mode green --json-out <path> [--baseline-out ...] [--symbols-out ...]
  python check_wp8_g1_static.py --mode red   --json-out <path>

时间墙（代码级）：--max-seconds 默认 100s（< 适配器 case 120s / whole 300s）；
  watchdog 线程到点强制 os._exit(124)，外加各阶段 monotonic 检查；无无界循环（索引逐行单趟读）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
from collections import Counter

ROOT = r"D:\eureka_agent"
INDEX = os.path.join(ROOT, ".eureka", "sessions.index.jsonl")
SESSION_SERVICE = os.path.join(
    ROOT, "cherry-studio-v1.9", "src", "main", "services", "agents", "services", "SessionService.ts"
)
WORKSPACE_INDEX = os.path.join(
    ROOT, "cherry-studio-v1.9", "src", "main", "services", "agents", "services", "workspaceSessionIndex.ts"
)

REQUIRED_FIELDS = [
    "id", "agent_id", "agent_type", "name", "accessible_paths", "model",
    "source", "parent_session_id", "created_at", "updated_at", "workspace_key",
]
FORBIDDEN_WRITE_PATTERNS = ["writeFileSync", "truncateSync", "createWriteStream", "fs.truncate", "ftruncateSync"]

START = time.monotonic()
MAX_SECONDS = 100.0


# ---------------------------------------------------------------- time wall
def _watchdog(deadline_s: float) -> None:
    time.sleep(deadline_s)
    try:
        sys.stdout.write(json.dumps({"ok": False, "aborted": "code_wall_timeout"}, ensure_ascii=False) + "\n")
        sys.stdout.flush()
        sys.stderr.write("WALL_TIMEOUT: exceeded %.1fs code-level wall\n" % deadline_s)
        sys.stderr.flush()
    finally:
        os._exit(124)


def elapsed() -> float:
    return time.monotonic() - START


def check_wall() -> None:
    if elapsed() > MAX_SECONDS:
        raise TimeoutError("code wall exceeded: %.3fs > %.1fs" % (elapsed(), MAX_SECONDS))


# ---------------------------------------------------------------- source read
def read_lines(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read().split("\n")


def find_line(lines: list[str], pattern: str) -> int | None:
    rx = re.compile(pattern)
    for i, line in enumerate(lines, 1):
        if rx.search(line):
            return i
    return None


def function_span(lines: list[str], header_line: int) -> tuple[str, int, int]:
    """从 1-based header_line 起，按大括号配平截出函数体（粗粒度但足以做语义断言）。"""
    depth = 0
    started = False
    body_lines: list[str] = []
    end = header_line
    for i in range(header_line - 1, min(len(lines), header_line + 400)):
        line = lines[i]
        body_lines.append(line)
        for ch in line:
            if ch == "{":
                depth += 1
                started = True
            elif ch == "}":
                depth -= 1
        end = i + 1
        if started and depth <= 0:
            break
    return "\n".join(body_lines), header_line, end


def enclosing_function(lines: list[str], call_line: int) -> str | None:
    """向上找最近的类方法/函数签名（2 空格缩进 async/非 async）。"""
    rx = re.compile(r"^  (?:async\s+)?([A-Za-z_$][\w$]*)\s*\(")
    for i in range(call_line - 1, 0, -1):
        m = rx.match(lines[i - 1])
        if m:
            return m.group(1)
    return None


def all_call_sites(lines: list[str], symbol: str) -> list[dict]:
    rx = re.compile(re.escape(symbol) + r"\(")
    sites = []
    for i, line in enumerate(lines, 1):
        if i <= 40:  # 跳过 import 区
            continue
        if rx.search(line) and "export function" not in line and "import" not in line:
            sites.append({"line": i, "enclosing": enclosing_function(lines, i), "text": line.strip()[:160]})
    return sites


# ---------------------------------------------------------------- index scan
def scan_index() -> dict:
    raw = 0
    empty = 0
    malformed = 0
    rows: dict[str, dict] = {}
    id_counts: Counter[str] = Counter()
    name_counts: Counter[str] = Counter()
    raw_unnamed = 0
    raw_parent = 0
    missing_any = 0
    missing_fields: Counter[str] = Counter()
    created_days: Counter[str] = Counter()

    with open(INDEX, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            raw += 1
            if raw % 5000 == 0:
                check_wall()
            s = line.strip()
            if not s:
                empty += 1
                continue
            try:
                row = json.loads(s)
            except Exception:
                malformed += 1
                continue
            rid = row.get("id")
            if not isinstance(rid, str) or rid == "":
                malformed += 1
                continue
            id_counts[rid] += 1
            miss = [k for k in REQUIRED_FIELDS if k not in row]
            if miss:
                missing_any += 1
                for k in miss:
                    missing_fields[k] += 1
            if row.get("name") == "未命名":
                raw_unnamed += 1
            if row.get("parent_session_id"):
                raw_parent += 1
            rows[rid] = row  # last-wins

    folded_all = rows
    folded_alive = {k: v for k, v in folded_all.items() if v.get("deleted") is not True}
    alive_rows = list(folded_alive.values())

    def cnt(pred) -> int:
        return sum(1 for v in alive_rows if pred(v))

    for v in alive_rows:
        n = v.get("name") or ""
        name_counts[n] += 1
        created = (v.get("created_at") or "")[:10]
        if created.startswith("2026-11"):
            created_days[created] += 1

    dup_ids = {k: c for k, c in id_counts.items() if c > 1}
    src = Counter(str(v.get("source")) for v in alive_rows)
    atype = Counter(str(v.get("agent_type")) for v in alive_rows)
    wkeys = Counter(str(v.get("workspace_key")) for v in alive_rows)

    baseline = {
        "path": INDEX,
        "size_bytes": os.path.getsize(INDEX),
        "mtime_iso": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(INDEX))),
        "scanned_at_iso": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "raw_lines": raw,
        "empty_lines": empty,
        "malformed_lines": malformed,
        "unique_ids": len(folded_all),
        "folded_alive": len(folded_alive),
        "deleted_folded": len(folded_all) - len(folded_alive),
        "dup_id_count": len(dup_ids),
        "max_rows_per_id": max(id_counts.values()) if id_counts else 0,
        "rows_over_unique": raw - len(id_counts),
        "raw_name_unnamed": raw_unnamed,
        "folded_name_unnamed": cnt(lambda v: v.get("name") == "未命名"),
        "folded_name_empty": cnt(lambda v: v.get("name") in (None, "")),
        "raw_parent_nonempty": raw_parent,
        "folded_parent_nonempty": cnt(lambda v: bool(v.get("parent_session_id"))),
        "parent_nonempty_delegation": cnt(lambda v: v.get("parent_session_id") and v.get("source") == "delegation"),
        "parent_nonempty_governance": cnt(lambda v: v.get("parent_session_id") and v.get("source") == "governance"),
        "name_contains_unnamed": cnt(lambda v: (v.get("name") or "").startswith("未命名")),
        "name_with_colon": cnt(lambda v: (":" in (v.get("name") or "")) or ("：" in (v.get("name") or ""))),
        "name_colon_ge2": cnt(lambda v: (v.get("name") or "").count(":") >= 2 or (v.get("name") or "").count("：") >= 2),
        "name_fallback_subtask": cnt(lambda v: "子任务" in (v.get("name") or "")),
        "name_new_session_prefix": cnt(lambda v: (v.get("name") or "").startswith("New session - ")),
        "name_child_session_prefix": cnt(lambda v: (v.get("name") or "").startswith("Child session - ")),
        "name_contains_subagent": cnt(lambda v: "subagent" in (v.get("name") or "")),
        "name_with_governance_family_suffix": cnt(
            lambda v: (v.get("name") or "").endswith(("（GN-004）", "（Geass）", "（Homura）"))
        ),
        "missing_required_rows": missing_any,
        "missing_field_counts": dict(missing_fields),
        "source_dist": dict(src),
        "agent_type_dist": dict(atype),
        "workspace_key_distinct": len(wkeys),
        "workspace_key_top": [[k, c] for k, c in wkeys.most_common(5)],
        "created_days_2026_11": dict(sorted(created_days.items())),
        "top_dup_ids": [[k, c] for k, c in id_counts.most_common(5)],
        "all_folded_parent_nonempty": cnt(lambda v: bool(v.get("parent_session_id"))) == len(alive_rows),
    }
    return baseline


# ---------------------------------------------------------------- symbol scan
def scan_symbols() -> dict:
    ss = read_lines(SESSION_SERVICE)
    wi = read_lines(WORKSPACE_INDEX)

    exported_ifchanged = find_line(wi, r"^export function appendWorkspaceSessionIndexIfChanged")
    exported_append = find_line(wi, r"^export function appendWorkspaceSessionIndex\(")
    append_line_fn = find_line(wi, r"^function appendLine\(")
    tombstone_fn = find_line(wi, r"^export function tombstoneWorkspaceSessionIndex")

    append_body = function_span(wi, append_line_fn)[0] if append_line_fn else ""
    ifchanged_body = function_span(wi, exported_ifchanged)[0] if exported_ifchanged else ""
    eq_line = find_line(wi, r"^function isIndexRowSemanticallyEqual")
    eq_body = function_span(wi, eq_line)[0] if eq_line else ""

    update_session = find_line(ss, r"^  async updateSession\(")
    child_session = find_line(ss, r"^  async registerChildSession\(")
    mirror_session = find_line(ss, r"^  async registerKernelMirrorSession\(")
    create_session = find_line(ss, r"^  async createSession\(")

    update_body = function_span(ss, update_session)[0] if update_session else ""
    child_body = function_span(ss, child_session)[0] if child_session else ""
    mirror_body = function_span(ss, mirror_session)[0] if mirror_session else ""

    def in_text(text: str, needle: str) -> bool:
        return needle in text

    symbols = {
        "files": {"session_service": SESSION_SERVICE, "workspace_session_index": WORKSPACE_INDEX},
        "workspace_session_index": {
            "append_workspace_session_index_if_changed_line": exported_ifchanged,
            "append_workspace_session_index_line": exported_append,
            "append_line_fn_line": append_line_fn,
            "tombstone_line": tombstone_fn,
            "is_index_row_semantically_equal_line": eq_line,
            "append_line_uses_append_file_sync": in_text(append_body, "fs.appendFileSync"),
            "ifchanged_calls_semantic_equal": in_text(ifchanged_body, "isIndexRowSemanticallyEqual"),
            "ifchanged_returns_false_on_equal": in_text(ifchanged_body, "return false"),
            "ifchanged_calls_append_line": in_text(ifchanged_body, "appendLine"),
            "semantic_equal_compares_name": in_text(eq_body, "a.name === b.name"),
            "semantic_equal_compares_parent": in_text(eq_body, "a.parent_session_id === b.parent_session_id"),
            "semantic_equal_ignores_updated_at": not in_text(eq_body, "updated_at"),
            "semantic_equal_ignores_instance_tag": not in_text(eq_body, "instanceTag"),
        },
        "session_service": {
            "update_session_line": update_session,
            "register_child_session_line": child_session,
            "register_kernel_mirror_session_line": mirror_session,
            "create_session_line": create_session,
            "update_session_rename_guard": in_text(
                update_body, "if (!workspaceMoved && nameChanged && newWorkspaceKey && result)"
            ),
            "update_session_namechanged_expr": in_text(
                update_body, "(updates.name ?? '') !== (existing.name ?? '')"
            ),
            "child_session_heal_guard": in_text(child_body, "existing[0].parent_session_id === null"),
            "child_session_index_has_parent": in_text(child_body, "parent_session_id: parentSessionId"),
            "mirror_index_has_parent": in_text(mirror_body, "parent_session_id: parent?.id ?? null"),
            "append_ifchanged_calls": all_call_sites(ss, "appendWorkspaceSessionIndexIfChanged"),
            "append_plain_calls": all_call_sites(ss, "appendWorkspaceSessionIndex"),
            "imports_ifchanged": find_line(ss, r"^\s*appendWorkspaceSessionIndexIfChanged,\s*$") is not None,
            "imports_append": find_line(ss, r"^\s*appendWorkspaceSessionIndex,\s*$") is not None,
            "imports_tombstone": find_line(ss, r"^\s*tombstoneWorkspaceSessionIndex\s*$") is not None,
        },
        "forbidden_writes": {
            "workspace_session_index": [p for p in FORBIDDEN_WRITE_PATTERNS if p in "\n".join(wi)],
            "session_service": [p for p in FORBIDDEN_WRITE_PATTERNS if p in "\n".join(ss)],
        },
    }
    return symbols


# ---------------------------------------------------------------- checks
def build_checks(baseline: dict, symbols: dict) -> list[tuple[str, str]]:
    """返回 [(check_id, detail)]；任何一条不成立直接抛 AssertionError。"""
    out: list[tuple[str, str]] = []

    def ok(cid: str, cond: bool, detail: str) -> None:
        assert cond, "%s failed: %s" % (cid, detail)
        out.append((cid, detail))

    wsi = symbols["workspace_session_index"]
    svc = symbols["session_service"]

    ok("S1_ifchanged_exported", wsi["append_workspace_session_index_if_changed_line"] is not None,
       "workspaceSessionIndex.ts:%s export appendWorkspaceSessionIndexIfChanged" % wsi["append_workspace_session_index_if_changed_line"])
    ok("S2_append_exported", wsi["append_workspace_session_index_line"] is not None,
       "workspaceSessionIndex.ts:%s export appendWorkspaceSessionIndex" % wsi["append_workspace_session_index_line"])
    ok("S3_append_file_sync", wsi["append_line_uses_append_file_sync"] is True,
       "appendLine body uses fs.appendFileSync (line %s)" % wsi["append_line_fn_line"])
    ok("S4_no_table_rebuild", symbols["forbidden_writes"]["workspace_session_index"] == [],
       "forbidden writes in workspaceSessionIndex.ts: %s" % symbols["forbidden_writes"]["workspace_session_index"])
    ok("S5_no_table_rebuild_service", symbols["forbidden_writes"]["session_service"] == [],
       "forbidden writes in SessionService.ts: %s" % symbols["forbidden_writes"]["session_service"])
    ok("S6_ifchanged_semantic_equal", wsi["ifchanged_calls_semantic_equal"] and wsi["ifchanged_returns_false_on_equal"],
       "IfChanged compares semantic equality and returns false when unchanged")
    ok("S7_ignore_timestamps", wsi["semantic_equal_ignores_updated_at"] and wsi["semantic_equal_ignores_instance_tag"],
       "isIndexRowSemanticallyEqual ignores updated_at / instanceTag (line %s)" % wsi["is_index_row_semantically_equal_line"])
    ok("S8_compare_name_parent", wsi["semantic_equal_compares_name"] and wsi["semantic_equal_compares_parent"],
       "semantic equality compares name + parent_session_id")
    ok("S9_imports", svc["imports_ifchanged"] and svc["imports_append"] and svc["imports_tombstone"],
       "SessionService imports appendUsed/IfChanged/tombstone")
    ok("S10_rename_guard", svc["update_session_rename_guard"] and svc["update_session_namechanged_expr"],
       "updateSession rename projection guarded by !workspaceMoved && nameChanged && newWorkspaceKey (line %s)" % svc["update_session_line"])

    enclosing = {(c.get("enclosing") or "") for c in svc["append_ifchanged_calls"]}
    ok("S11_three_append_points",
       {"updateSession", "registerChildSession", "registerKernelMirrorSession"}.issubset(enclosing),
       "IfChanged call sites enclosing = %s (sites=%s)" % (sorted(enclosing), [(c["line"], c["enclosing"]) for c in svc["append_ifchanged_calls"]]))
    ok("S12_child_parent_in_row", svc["child_session_index_has_parent"] and svc["child_session_heal_guard"],
       "registerChildSession appends parent_session_id + heal branch (line %s)" % svc["register_child_session_line"])
    ok("S13_mirror_parent_in_row", svc["mirror_index_has_parent"],
       "registerKernelMirrorSession birth append carries parent (line %s)" % svc["register_kernel_mirror_session_line"])
    ok("S14_create_legacy_append", any((c.get("enclosing") == "createSession") for c in svc["append_plain_calls"]),
       "createSession legacy append sites = %s" % [(c["line"], c["enclosing"]) for c in svc["append_plain_calls"]])

    ok("I1_lines_identity", baseline["raw_lines"] == baseline["unique_ids"] + baseline["rows_over_unique"],
       "raw %d = unique %d + extra %d" % (baseline["raw_lines"], baseline["unique_ids"], baseline["rows_over_unique"]))
    ok("I2_fold_identity",
       baseline["folded_alive"] + baseline["deleted_folded"] == baseline["unique_ids"],
       "folded_alive %d + deleted %d = unique %d" % (baseline["folded_alive"], baseline["deleted_folded"], baseline["unique_ids"]))
    ok("I3_fields_complete", baseline["missing_required_rows"] == 0,
       "rows missing required fields = %d" % baseline["missing_required_rows"])
    ok("I4_folded_name_nonempty", baseline["folded_name_empty"] == 0,
       "folded rows with empty name = %d" % baseline["folded_name_empty"])
    ok("I5_parent_chain_present", baseline["folded_parent_nonempty"] > 0,
       "folded parent_session_id non-empty = %d (delegation %d / governance %d)"
       % (baseline["folded_parent_nonempty"], baseline["parent_nonempty_delegation"], baseline["parent_nonempty_governance"]))
    ok("I6_single_workspace", baseline["workspace_key_distinct"] == 1,
       "workspace_key distinct = %d top=%s" % (baseline["workspace_key_distinct"], baseline["workspace_key_top"]))
    ok("I7_no_full_parent_claim", baseline["all_folded_parent_nonempty"] is False,
       "not all folded rows have parent (parent=%d / folded=%d)"
       % (baseline["folded_parent_nonempty"], baseline["folded_alive"]))
    ok("I8_post_f04_rows", baseline["created_days_2026_11"].get("2026-11-09", 0) > 0,
       "rows created 2026-11-09 = %d (post-F-04 append activity)" % baseline["created_days_2026_11"].get("2026-11-09", 0))
    return out


def build_red_cases(baseline: dict, symbols: dict) -> list[tuple[str, callable]]:
    """反事实断言：每条都必须抛 AssertionError 才算判据有区分力（红先证）。"""
    wsi = symbols["workspace_session_index"]
    svc = symbols["session_service"]
    return [
        ("R1_parent_chain_zero", lambda: _assert(baseline["folded_parent_nonempty"] == 0,
                                                 "expected 0 parent rows (counterfactual)")),
        ("R2_unnamed_zero", lambda: _assert(baseline["folded_name_unnamed"] == 0,
                                            "expected 0 unnamed rows (counterfactual)")),
        ("R3_write_file_sync_present", lambda: _assert("writeFileSync" in _read_plain(WORKSPACE_INDEX),
                                                      "expected writeFileSync present (counterfactual)")),
        ("R4_no_ifchanged", lambda: _assert(wsi["append_workspace_session_index_if_changed_line"] is None,
                                           "expected no IfChanged export (counterfactual)")),
        ("R5_raw_equals_folded_plus_one", lambda: _assert(baseline["raw_lines"] == baseline["folded_alive"] + 1,
                                                          "expected raw == folded+1 (counterfactual)")),
        ("R6_timestamp_in_semantic_equal", lambda: _assert("updated_at" in _function_body(WORKSPACE_INDEX),
                                                           "expected updated_at inside equality fn (counterfactual)")),
        ("R7_no_mirror_append", lambda: _assert(
            not any((c.get("enclosing") == "registerKernelMirrorSession") for c in svc["append_ifchanged_calls"]),
            "expected no mirror append site (counterfactual)")),
        ("R8_governance_dominant", lambda: _assert(
            baseline["source_dist"].get("governance", 0) > 10000,
            "expected governance-dominant source dist (counterfactual)")),
        ("R9_truncate_present", lambda: _assert("truncateSync" in _read_plain(SESSION_SERVICE),
                                                "expected truncateSync in SessionService (counterfactual)")),
        ("R10_all_parented", lambda: _assert(baseline["all_folded_parent_nonempty"] is True,
                                             "expected all folded rows parented (counterfactual)")),
    ]


def _assert(cond: bool, msg: str) -> None:
    assert cond, msg


def _read_plain(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _function_body(path: str) -> str:
    lines = read_lines(path)
    eq = find_line(lines, r"^function isIndexRowSemanticallyEqual")
    return function_span(lines, eq)[0] if eq else ""


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["green", "red"], default="green")
    ap.add_argument("--json-out", default="")
    ap.add_argument("--baseline-out", default="")
    ap.add_argument("--symbols-out", default="")
    ap.add_argument("--max-seconds", type=float, default=100.0)
    args = ap.parse_args()

    global MAX_SECONDS
    MAX_SECONDS = args.max_seconds
    threading.Thread(target=_watchdog, args=(MAX_SECONDS + 15.0,), daemon=True).start()

    started = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
    baseline = scan_index()
    check_wall()
    symbols = scan_symbols()
    check_wall()

    if args.mode == "green":
        passed = build_checks(baseline, symbols)
        result = {
            "mode": "green",
            "verdict": "PASS",
            "checks_passed": len(passed),
            "checks_failed": 0,
            "checks": [{"id": cid, "detail": detail} for cid, detail in passed],
        }
        if args.baseline_out:
            _dump(args.baseline_out, baseline)
        if args.symbols_out:
            _dump(args.symbols_out, symbols)
    else:
        reds = build_red_cases(baseline, symbols)
        raised = 0
        not_raised: list[str] = []
        for cid, fn in reds:
            try:
                fn()
            except AssertionError:
                raised += 1
            except Exception as exc:  # 非 AssertionError 不算红
                not_raised.append("%s: %s" % (cid, type(exc).__name__))
                continue
            else:
                not_raised.append(cid)
        result = {
            "mode": "red",
            "verdict": "PASS" if raised == len(reds) else "FAIL",
            "checks_passed": raised,
            "checks_failed": len(reds) - raised,
            "red_total": len(reds),
            "not_raised": not_raised,
        }

    result.update({
        "started_at": started,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "wall_seconds": round(elapsed(), 3),
        "max_seconds": MAX_SECONDS,
        "index": {
            "raw_lines": baseline["raw_lines"],
            "folded_alive": baseline["folded_alive"],
            "folded_name_unnamed": baseline["folded_name_unnamed"],
            "folded_parent_nonempty": baseline["folded_parent_nonempty"],
        },
    })
    if args.json_out:
        _dump(args.json_out, result)
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0 if result["verdict"] == "PASS" else 1


def _dump(path: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except TimeoutError as exc:
        sys.stderr.write("WALL: %s\n" % exc)
        raise SystemExit(124)
