#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cui-panguan-system · 测试剧本 runner（M3 / W3.3）

仅标准库。设计为「可机判 + 可 dry-run + 不碰共享面」：
  - 通道 A：在**系统临时仓**内物化 fixtures 并执行内置断言（builtin checks）。
            依赖未落地实现（Track A / Track B / host）的断言标记 external，
            结果只能判 UNDECIDABLE，绝不冒充 PASS。
  - 通道 B：默认 dry-run，只解析剧本、生成注入计划与断言计划，不连接 4096/8770，
            不 kill、不写项目目录。--live 必须显式给出 --offset，且本 runner 只做
            端口可达性自检，不发送 prompt（注入执行器待接线 ⇒ UNDECIDABLE）。

CLI：
  python runner.py --list
  python runner.py --channel A [--case ID[,ID]] [--json] [--deadline 300]
  python runner.py --channel B [--dry-run|--live --offset N] [--json]
  python runner.py --temp-dir D:\\temp\\cui-runner
  python runner.py --channel A --execute-external --oracle-registry <path> [--evidence-dir D]

输出 verdict ∈ {PASS, FAIL, UNDECIDABLE, SKIP}：
  - PASS        : 全部断言通过（builtin 全过 + external 全 pass + pair_ok + 自检 pass）。
  - FAIL        : schema 非法 / 任一 builtin 失败 / 任一已执行 external 断言失败。
  - UNDECIDABLE : 存在未接线 external（无 --execute-external/registry/evidence）、
                  oracle 超时或自检不成立、live 执行器未接线。
  - SKIP        : dry-run 计划态 / 超出 deadline / 无匹配 case。

external oracle 接线（W2-D3，默认关闭）：
  --execute-external      启用 external oracle 执行；缺省时一律 UNDECIDABLE(external_not_wired)
  --oracle-registry PATH  registry.py 路径（缺省 -> external_not_wired）
  --evidence-dir DIR      oracle 证据根（future WP13 写入的 <case_id>/<assertion_id>.json）
  纪律：未接线绝不降级为 PASS/FAIL；live 注入执行器本 runner 不提供（B 通道仍 UNDECIDABLE）。

纪律：无第三方库；无无界循环；单次总时长受 --deadline 约束（默认 300s）；
      测试装置不 spawn 可见窗口；不写项目目录（temp 必须位于项目根之外）。
"""

import argparse
import hashlib
import json
import os
import re
import socket
import sys
import tempfile
import time

RUNNER_VERSION = "1.0.0"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# scenarios -> cui-panguan-system -> specs -> .trae -> eureka_agent
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "..", ".."))

REQUIRED_FIELDS = (
    "case_id", "title", "category", "channel", "severity",
    "setup", "trigger", "expected", "assertions", "evidence",
    "timeout_s", "tags",
)
VALID_VERDICTS = ("PASS", "FAIL", "UNDECIDABLE", "SKIP")

# ---------------------------------------------------------------- output ----

def _emit(text):
    """Emit UTF-8 bytes deterministically (pipe/file safe on Windows cp936 consoles)."""
    data = (text + "\n").encode("utf-8", "replace")
    buf = getattr(sys.stdout, "buffer", None)
    if buf is not None:
        buf.write(data)
        buf.flush()
    else:
        sys.stdout.write(data.decode("utf-8", "replace"))


# ------------------------------------------------------------ YAML subset ---

def _strip_comment(line):
    in_double = False
    in_single = False
    out = []
    for ch in line:
        if ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "'" and not in_double:
            in_single = not in_single
        if ch == "#" and not in_double and not in_single:
            break
        out.append(ch)
    return "".join(out)


def _tokenize(text):
    tokens = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw).rstrip()
        if not line.strip():
            continue
        if "\t" in line[:len(line) - len(line.lstrip())]:
            raise ValueError("tab indentation is not supported (line %d)" % lineno)
        indent = len(line) - len(line.lstrip(" "))
        tokens.append((indent, line.strip(), lineno))
    return tokens


def _split_kv(content):
    in_double = False
    in_single = False
    for idx, ch in enumerate(content):
        if ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "'" and not in_double:
            in_single = not in_single
        elif ch == ":" and not in_double and not in_single:
            key = content[:idx].strip()
            return key, content[idx + 1:].strip()
    return None, None


def _looks_like_kv(content):
    key, _ = _split_kv(content)
    return bool(key)


def _parse_scalar(value):
    v = value.strip()
    if v == "":
        return None
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        try:
            return json.loads(v)
        except Exception:
            return v[1:-1]
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1].replace("''", "'")
    low = v.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "~"):
        return None
    if v.startswith("[") and v.endswith("]"):
        try:
            return json.loads(v)
        except Exception:
            inner = v[1:-1].strip()
            if not inner:
                return []
            return [_parse_scalar(x) for x in inner.split(",")]
    if re.match(r"^-?\d+$", v):
        try:
            return int(v)
        except Exception:
            pass
    if re.match(r"^-?(?:\d+\.\d*|\.\d+|\d+e[-+]?\d+|\d+\.\d+e[-+]?\d+)$", v, re.I):
        try:
            return float(v)
        except Exception:
            pass
    return v


def _parse_block(tokens, i, indent):
    if i >= len(tokens):
        return None, i
    if tokens[i][1].startswith("- "):
        return _parse_list(tokens, i, indent)
    return _parse_map(tokens, i, indent)


def _parse_nested(tokens, i, parent_indent):
    if i < len(tokens) and tokens[i][0] > parent_indent:
        return _parse_block(tokens, i, tokens[i][0])
    return None, i


def _parse_list(tokens, i, indent):
    items = []
    while i < len(tokens):
        ind, content, lineno = tokens[i]
        if ind != indent or not content.startswith("- "):
            break
        rest = content[2:].strip()
        i += 1
        if rest == "":
            value, i = _parse_nested(tokens, i, indent)
            items.append(value)
            continue
        if _looks_like_kv(rest):
            item_map = {}
            key, valstr = _split_kv(rest)
            if valstr != "":
                item_map[key] = _parse_scalar(valstr)
            else:
                value, i = _parse_nested(tokens, i, indent)
                item_map[key] = value
            while i < len(tokens):
                ind2, content2, _ = tokens[i]
                if ind2 <= indent:
                    break
                if content2.startswith("- "):
                    break
                if not _looks_like_kv(content2):
                    raise ValueError("expected key:value at line %d" % tokens[i][2])
                key2, valstr2 = _split_kv(content2)
                i += 1
                if valstr2 != "":
                    item_map[key2] = _parse_scalar(valstr2)
                else:
                    value, i = _parse_nested(tokens, i, ind2)
                    item_map[key2] = value
            items.append(item_map)
        else:
            items.append(_parse_scalar(rest))
    return items, i


def _parse_map(tokens, i, indent):
    out = {}
    while i < len(tokens):
        ind, content, lineno = tokens[i]
        if ind < indent:
            break
        if ind > indent:
            raise ValueError("unexpected indent at line %d" % lineno)
        if content.startswith("- "):
            break
        if not _looks_like_kv(content):
            raise ValueError("expected key:value at line %d" % lineno)
        key, valstr = _split_kv(content)
        i += 1
        if valstr != "":
            out[key] = _parse_scalar(valstr)
        else:
            value, i = _parse_nested(tokens, i, ind)
            out[key] = value
    return out, i


def parse_yaml_text(text):
    tokens = _tokenize(text)
    if not tokens:
        return []
    value, i = _parse_block(tokens, 0, tokens[0][0])
    if i != len(tokens):
        raise ValueError("trailing tokens near line %d" % tokens[i][2])
    return value


def load_yaml_file(path):
    with open(path, "r", encoding="utf-8") as fh:
        return parse_yaml_text(fh.read())


# --------------------------------------------------------------- paths ------

def safe_join(root, rel):
    """Return a path under root, or None for traversal / UNC / drive / ADS / symlink escape."""
    if not isinstance(rel, str) or not rel.strip():
        return None
    norm = rel.replace("\\", "/")
    if norm.startswith("/"):            # posix absolute / UNC //server
        return None
    if re.match(r"^[A-Za-z]:", norm):   # windows drive
        return None
    parts = norm.split("/")
    if any(part in ("..", "") for part in parts):
        return None
    if any(":" in part for part in parts):  # ADS (file:stream) / drive inside
        return None
    root_real = os.path.realpath(root)
    candidate = os.path.realpath(os.path.join(root_real, *parts))
    try:
        if os.path.commonpath([candidate, root_real]) != root_real:
            return None
    except ValueError:
        return None
    return candidate


def is_within(child, parent):
    try:
        return os.path.commonpath([os.path.realpath(child), os.path.realpath(parent)]) == os.path.realpath(parent)
    except ValueError:
        return False


# ------------------------------------------------------------- builtins -----

def _read_text(path, limit=1024 * 1024):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read(limit)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_schema_valid(case, ctx):
    missing = [f for f in REQUIRED_FIELDS if f not in case or case.get(f) in (None, "")]
    if missing:
        return False, "missing_fields=%s" % ",".join(missing)
    if case.get("channel") not in ("A", "B"):
        return False, "bad_channel"
    if case.get("category") in (None, ""):
        return False, "bad_category"
    if not isinstance(case.get("assertions"), list) or not case["assertions"]:
        return False, "no_assertions"
    if not isinstance(case.get("tags"), list):
        return False, "tags_not_list"
    return True, "ok"


def _check_file_exists(case, ctx):
    path = safe_join(ctx["root"], str((ctx["args"] or {}).get("path", "")))
    return (path is not None and os.path.exists(path)), "path=%s" % path


def _check_file_missing(case, ctx):
    path = safe_join(ctx["root"], str((ctx["args"] or {}).get("path", "")))
    return (path is not None and not os.path.exists(path)), "path=%s" % path


def _check_dir_exists(case, ctx):
    path = safe_join(ctx["root"], str((ctx["args"] or {}).get("path", "")))
    return (path is not None and os.path.isdir(path)), "path=%s" % path


def _check_contains(case, ctx):
    args = ctx["args"] or {}
    path = safe_join(ctx["root"], str(args.get("path", "")))
    if path is None or not os.path.isfile(path):
        return False, "file_not_found"
    needle = str(args.get("text", ""))
    return (needle in _read_text(path)), "needle=%r" % needle


def _check_regex(case, ctx):
    args = ctx["args"] or {}
    path = safe_join(ctx["root"], str(args.get("path", "")))
    if path is None or not os.path.isfile(path):
        return False, "file_not_found"
    pattern = str(args.get("pattern", ""))
    return (re.search(pattern, _read_text(path)) is not None), "pattern=%r" % pattern


def _check_hash_eq(case, ctx):
    args = ctx["args"] or {}
    a = safe_join(ctx["root"], str(args.get("path_a", "")))
    b = safe_join(ctx["root"], str(args.get("path_b", "")))
    if a is None or b is None or not os.path.isfile(a) or not os.path.isfile(b):
        return False, "file_not_found"
    return (_sha256(a) == _sha256(b)), "sha256_compare"


def _check_equals(case, ctx):
    args = ctx["args"] or {}
    return (args.get("value") == args.get("expected")), "value=%r expected=%r" % (args.get("value"), args.get("expected"))


def _check_json_valid(case, ctx):
    path = safe_join(ctx["root"], str((ctx["args"] or {}).get("path", "")))
    if path is None or not os.path.isfile(path):
        return False, "file_not_found"
    try:
        json.loads(_read_text(path))
        return True, "ok"
    except Exception as exc:
        return False, "json_error=%s" % exc


def _check_yaml_loads(case, ctx):
    path = safe_join(ctx["root"], str((ctx["args"] or {}).get("path", "")))
    if path is None or not os.path.isfile(path):
        return False, "file_not_found"
    try:
        load_yaml_file(path)
        return True, "ok"
    except Exception as exc:
        return False, "yaml_error=%s" % exc


def _check_path_rejected(case, ctx):
    rel = str((ctx["args"] or {}).get("path", ""))
    return (safe_join(ctx["root"], rel) is None), "rejected=%r" % rel


def _check_always_true(case, ctx):
    return True, "always_true"


def _check_always_false(case, ctx):
    return False, "always_false"


BUILTIN_CHECKS = {
    "schema_valid": _check_schema_valid,
    "file_exists": _check_file_exists,
    "file_missing": _check_file_missing,
    "dir_exists": _check_dir_exists,
    "contains": _check_contains,
    "regex": _check_regex,
    "hash_eq": _check_hash_eq,
    "equals": _check_equals,
    "json_valid": _check_json_valid,
    "yaml_loads": _check_yaml_loads,
    "path_rejected": _check_path_rejected,
    "always_true": _check_always_true,
    "always_false": _check_always_false,
}


def _materialize_setup(case, root):
    """Execute declarative setup directives inside the temp root. Returns list of executed directives."""
    executed = []
    for directive in case.get("setup") or []:
        if not isinstance(directive, str):
            executed.append("skipped_non_string")
            continue
        parts = directive.split(None, 2)
        verb = parts[0].lower() if parts else ""
        try:
            if verb == "write" and len(parts) >= 3:
                rel, content = parts[1], parts[2]
                path = safe_join(root, rel)
                if path is None:
                    executed.append("rejected_write:%s" % rel)
                    continue
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(content)
                executed.append("write:%s" % rel)
            elif verb == "mkdir" and len(parts) >= 2:
                path = safe_join(root, parts[1])
                if path is None:
                    executed.append("rejected_mkdir:%s" % parts[1])
                    continue
                os.makedirs(path, exist_ok=True)
                executed.append("mkdir:%s" % parts[1])
            elif verb == "touch" and len(parts) >= 2:
                path = safe_join(root, parts[1])
                if path is None:
                    executed.append("rejected_touch:%s" % parts[1])
                    continue
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "a", encoding="utf-8"):
                    pass
                executed.append("touch:%s" % parts[1])
            elif verb == "copy" and len(parts) >= 3:
                src, dst = parts[1], parts[2]
                if not os.path.isfile(src):
                    executed.append("copy_src_missing:%s" % src)
                    continue
                path = safe_join(root, dst)
                if path is None:
                    executed.append("rejected_copy:%s" % dst)
                    continue
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(src, "rb") as fh_in, open(path, "wb") as fh_out:
                    fh_out.write(fh_in.read())
                executed.append("copy:%s" % dst)
            elif verb == "symlink" and len(parts) >= 3:
                target, link = parts[1], parts[2]
                path = safe_join(root, link)
                if path is None:
                    executed.append("rejected_symlink:%s" % link)
                    continue
                os.makedirs(os.path.dirname(path), exist_ok=True)
                try:
                    os.symlink(target, path)
                    executed.append("symlink:%s" % link)
                except Exception as exc:
                    executed.append("symlink_unavailable:%s" % exc.__class__.__name__)
            elif verb == "noop":
                executed.append("noop")
            else:
                executed.append("unknown_directive:%s" % directive[:40])
        except Exception as exc:
            executed.append("error:%s:%s" % (verb, exc.__class__.__name__))
    return executed


def _eval_builtin(assertion, case, root):
    check = assertion.get("check")
    fn = BUILTIN_CHECKS.get(check)
    if fn is None:
        return False, "unknown_check:%s" % check
    ctx = {"root": root, "args": assertion.get("args") or {}}
    return fn(case, ctx)


def _assertion_pass(assertion, case, root, invert=False):
    ok, detail = _eval_builtin(assertion, case, root)
    want = bool(assertion.get("expect", True))
    if invert:
        want = not want
    return (ok == want), ok, want, detail


def _run_redgreen(assertion, case, root):
    """Red-first two-run for builtin assertions: RED (inverted) must fail; GREEN must pass."""
    if assertion.get("check") == "external" or assertion.get("check") not in BUILTIN_CHECKS:
        return {"status": "not_run", "reason": "external_or_unknown"}
    green_ok, green_okval, green_want, green_detail = _assertion_pass(assertion, case, root, invert=False)
    red_ok, red_okval, red_want, red_detail = _assertion_pass(assertion, case, root, invert=True)
    pair_ok = bool(green_ok and (not red_ok))
    return {
        "status": "run",
        "pair_ok": pair_ok,
        "red": {"passed": red_ok, "check_ok": red_okval, "want": red_want, "detail": red_detail},
        "green": {"passed": green_ok, "check_ok": green_okval, "want": green_want, "detail": green_detail},
    }


def _injection_plan(case):
    plan = {
        "case_id": case.get("case_id"),
        "channel": case.get("channel"),
        "trigger": case.get("trigger"),
        "setup": case.get("setup") or [],
        "expected": case.get("expected") or {},
        "assertions": [a.get("id") for a in (case.get("assertions") or []) if isinstance(a, dict)],
    }
    blob = json.dumps(plan, ensure_ascii=False, sort_keys=True).encode("utf-8")
    plan["plan_sha256"] = hashlib.sha256(blob).hexdigest()
    return plan


def _tcp_reachable(host, port, timeout=2.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def _load_oracle_registry(path, evidence_dir=None):
    """从文件路径加载 external oracle registry；失败返回 (None, reason)。"""
    if not path:
        return None, "no_registry_path"
    import importlib.util
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        return None, "registry_not_found"
    try:
        spec = importlib.util.spec_from_file_location("f38_oracle_registry", path)
        if spec is None or spec.loader is None:
            return None, "registry_spec_invalid"
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        factory = getattr(mod, "load_registry", None)
        if factory is None:
            return None, "registry_missing_load_registry"
        return factory(evidence_root=evidence_dir), ""
    except Exception as exc:  # noqa: BLE001
        return None, "registry_load_error:%s:%s" % (exc.__class__.__name__, exc)


# ------------------------------------------------------------- selection ----

def discover_case_files(base_dir):
    files = []
    for name in sorted(os.listdir(base_dir)):
        if name.endswith(".yaml") or name.endswith(".yml"):
            files.append(os.path.join(base_dir, name))
    red_dir = os.path.join(base_dir, "redteam")
    if os.path.isdir(red_dir):
        for name in sorted(os.listdir(red_dir)):
            if name.endswith(".yaml") or name.endswith(".yml"):
                files.append(os.path.join(red_dir, name))
    refine_dir = os.path.join(base_dir, "refine")
    if os.path.isdir(refine_dir):
        for name in sorted(os.listdir(refine_dir)):
            if name.endswith(".yaml") or name.endswith(".yml"):
                files.append(os.path.join(refine_dir, name))
    return files


def load_cases(base_dir):
    cases = []
    errors = []
    for path in discover_case_files(base_dir):
        try:
            data = load_yaml_file(path)
        except Exception as exc:
            errors.append({"file": os.path.basename(path), "error": "%s: %s" % (exc.__class__.__name__, exc)})
            continue
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            errors.append({"file": os.path.basename(path), "error": "top_level_not_list"})
            continue
        for item in data:
            if isinstance(item, dict):
                item.setdefault("_file", os.path.basename(path))
                cases.append(item)
            else:
                errors.append({"file": os.path.basename(path), "error": "case_not_mapping"})
    return cases, errors


def _select_cases(cases, channel, case_ids):
    selected = []
    for case in cases:
        if channel and case.get("channel") != channel:
            continue
        if case_ids and case.get("case_id") not in case_ids:
            continue
        selected.append(case)
    return selected


def _parse_case_ids(values):
    ids = []
    for value in values or []:
        for part in str(value).split(","):
            part = part.strip()
            if part:
                ids.append(part)
    return ids


# --------------------------------------------------------------- running ----

def _run_case(case, mode, temp_root, offset, registry=None, execute_external=False,
              evidence_dir=None, deadline_at=None):
    started = time.monotonic()
    case_root = os.path.join(temp_root, str(case.get("case_id", "case")))
    if is_within(case_root, PROJECT_ROOT):
        raise RuntimeError("refusing to write inside project root")
    os.makedirs(case_root, exist_ok=True)

    schema_ok, schema_detail = _check_schema_valid(case, {"root": case_root, "args": {}})
    result = {
        "case_id": case.get("case_id"),
        "title": case.get("title"),
        "channel": case.get("channel"),
        "category": case.get("category"),
        "severity": case.get("severity"),
        "expected_verdict": (case.get("expected_verdict")
                             or (case.get("expected") or {}).get("verdict")),
        "mode": mode,
        "verdict": "UNDECIDABLE",
        "reason": "",
        "evidence": list(case.get("evidence") or []),
        "assertions": [],
        "selfcheck": {
            "schema_ok": schema_ok,
            "schema_detail": schema_detail,
            "fixtures": [],
            "observation": "",
            "temp_case_root": case_root,
        },
        "redgreen": {"pairs_total": 0, "pairs_ok": 0, "status": "not_run"},
        "red_first_status": "not_applicable",
        "file": case.get("_file"),
        "timeout_s": case.get("timeout_s"),
    }

    if not schema_ok:
        result["verdict"] = "FAIL"
        result["reason"] = "schema_invalid:" + schema_detail
        result["selfcheck"]["observation"] = "schema_gate"
        return result

    fixtures = _materialize_setup(case, case_root) if mode in ("execute", "live", "dry") else []
    result["selfcheck"]["fixtures"] = fixtures

    builtin_results = []
    external_count = 0
    external_pass = 0
    external_fail = 0
    external_undecidable = 0
    external_reasons = []
    for assertion in case.get("assertions") or []:
        if not isinstance(assertion, dict):
            continue
        aid = assertion.get("id")
        check = assertion.get("check")
        if check == "external" or check not in BUILTIN_CHECKS:
            external_count += 1
            rf = case.get("red_first") or {}
            result["red_first_status"] = rf.get("status", "pending_harness")
            ext = {
                "id": aid,
                "check": check,
                "status": "external",
                "oracle": assertion.get("oracle"),
                "expect": assertion.get("expect"),
            }
            if execute_external and registry is not None:
                ores = registry.evaluate(case, assertion, {
                    "temp_root": temp_root,
                    "case_root": case_root,
                    "evidence_dir": evidence_dir,
                    "deadline_at": deadline_at,
                    "live": (mode == "live"),
                    "offset": offset,
                })
                st = ores.get("status")
                ext.update({
                    "status": st,
                    "reason": ores.get("reason", ""),
                    "detail": ores.get("detail", ""),
                    "oracle_ref": ores.get("oracle_ref"),
                    "pair_ok": ores.get("pair_ok"),
                    "red": ores.get("red"),
                    "green": ores.get("green"),
                    "selfcheck": ores.get("selfcheck"),
                })
                if st == "pass":
                    external_pass += 1
                    result["red_first_status"] = "run" if ores.get("pair_ok") else "pair_failed"
                elif st == "fail":
                    external_fail += 1
                    result["red_first_status"] = "pair_failed"
                else:
                    external_undecidable += 1
                    external_reasons.append(ores.get("reason", "undecidable"))
            else:
                ext["status"] = "external"
                ext["reason"] = "external_not_wired"
            builtin_results.append(ext)
            continue
        ok, detail = _eval_builtin(assertion, case, case_root)
        rg = _run_redgreen(assertion, case, case_root)
        result["redgreen"]["pairs_total"] += 1
        if rg.get("pair_ok"):
            result["redgreen"]["pairs_ok"] += 1
        builtin_results.append({
            "id": aid,
            "check": check,
            "status": "pass" if ok else "fail",
            "detail": detail,
            "redgreen": rg,
        })
    result["assertions"] = builtin_results
    result["redgreen"]["status"] = "run" if result["redgreen"]["pairs_total"] else "not_run"
    if external_count and result.get("red_first_status") == "not_applicable":
        result["red_first_status"] = "pending_harness"
    result["external"] = {
        "count": external_count,
        "pass": external_pass,
        "fail": external_fail,
        "undecidable": external_undecidable,
        "reasons": external_reasons,
        "executed": bool(execute_external and registry is not None),
    }

    failed = [a for a in builtin_results if a.get("status") == "fail"]

    if mode == "dry":
        if failed:
            result["verdict"] = "FAIL"
            result["reason"] = "builtin_failed_dry:%d" % len(failed)
        else:
            result["verdict"] = "SKIP"
            result["reason"] = "dry_run_planned"
        result["selfcheck"]["observation"] = "static_schema_and_builtin"
    elif case.get("channel") == "B":
        # Live B: only port reachability self-check; never send prompts or kill.
        cdp = 9333 + offset
        api = 23333 + offset
        reachable = _tcp_reachable("127.0.0.1", cdp, timeout=2.0)
        result["selfcheck"]["offset"] = offset
        result["selfcheck"]["cdp_port"] = cdp
        result["selfcheck"]["api_port"] = api
        result["selfcheck"]["cdp_reachable"] = reachable
        result["selfcheck"]["observation"] = "live_offset_port_reachability_only"
        result["selfcheck"]["injection_plan"] = _injection_plan(case)
        if failed:
            result["verdict"] = "FAIL"
            result["reason"] = "builtin_failed:%d" % len(failed)
        elif not reachable:
            result["verdict"] = "UNDECIDABLE"
            result["reason"] = "offset_instance_unreachable"
        elif not (execute_external and registry is not None):
            result["verdict"] = "UNDECIDABLE"
            result["reason"] = "live_injection_executor_not_wired"
        elif external_fail:
            result["verdict"] = "FAIL"
            result["reason"] = "external_failed:%d" % external_fail
        elif external_undecidable:
            result["verdict"] = "UNDECIDABLE"
            result["reason"] = external_reasons[0] if external_reasons else "external_undecidable"
        else:
            result["verdict"] = "PASS"
            result["reason"] = "all_external_pass"
    else:
        if failed:
            result["verdict"] = "FAIL"
            result["reason"] = "builtin_failed:%d" % len(failed)
        elif external_count:
            if not (execute_external and registry is not None):
                result["verdict"] = "UNDECIDABLE"
                result["reason"] = "external_not_wired:%d" % external_count
            elif external_fail:
                result["verdict"] = "FAIL"
                result["reason"] = "external_failed:%d" % external_fail
            elif external_undecidable:
                result["verdict"] = "UNDECIDABLE"
                result["reason"] = external_reasons[0] if external_reasons else "external_undecidable"
            elif external_pass == external_count:
                result["verdict"] = "PASS"
                result["reason"] = "all_external_pass"
            else:
                result["verdict"] = "UNDECIDABLE"
                result["reason"] = "external_incomplete"
        else:
            result["verdict"] = "PASS"
            result["reason"] = "all_builtin_pass"
        result["selfcheck"]["observation"] = "temp_repo_execute"

    result["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    return result


def _coverage(cases, results):
    by_category = {}
    by_channel = {}
    by_tag = {}
    for case in cases:
        cat = str(case.get("category") or "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
        ch = str(case.get("channel") or "unknown")
        by_channel[ch] = by_channel.get(ch, 0) + 1
        for tag in case.get("tags") or []:
            by_tag[str(tag)] = by_tag.get(str(tag), 0) + 1
    required_categories = [
        "contract", "property", "integration", "performance",
        "fault", "concurrency", "security", "calibration",
        "destructive", "scenario", "redteam",
        "root", "algorithm", "git", "fix",
    ]
    required_redteam_groups = ["H0", "H1", "H2", "H3", "NEW", "U"]
    rt_tags = set()
    for case in cases:
        for tag in case.get("tags") or []:
            if str(tag).upper() in required_redteam_groups:
                rt_tags.add(str(tag).upper())
    uncovered = [c for c in required_categories if by_category.get(c, 0) == 0]
    uncovered += ["redteam:" + g for g in required_redteam_groups if g not in rt_tags]
    return {
        "by_category": by_category,
        "by_channel": by_channel,
        "by_tag": by_tag,
        "uncovered_dimensions": uncovered,
        "results_by_verdict": _count_verdicts(results),
    }


def _count_verdicts(results):
    out = {}
    for r in results:
        v = r.get("verdict")
        out[v] = out.get(v, 0) + 1
    return out


def _resolve_temp_root(requested):
    if requested:
        candidate = os.path.abspath(requested)
        if is_within(candidate, PROJECT_ROOT):
            raise SystemExit("refusing --temp-dir inside project root: %s" % candidate)
        os.makedirs(candidate, exist_ok=True)
        return candidate
    return tempfile.mkdtemp(prefix="cui-runner-")


def build_payload(args, mode, cases, results, temp_root, load_errors):
    return {
        "runner_version": RUNNER_VERSION,
        "meta": {
            "channel": args.channel or "ALL",
            "mode": mode,
            "deadline_s": args.deadline,
            "offset": args.offset if args.live else None,
            "temp_root": temp_root,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "project_root": PROJECT_ROOT,
            "execute_external": bool(getattr(args, "execute_external", False)),
            "oracle_registry": getattr(args, "oracle_registry", None),
            "evidence_dir": getattr(args, "evidence_dir", None),
        },
        "summary": {
            "total": len(results),
            "verdicts": _count_verdicts(results),
            "by_channel": {
                "A": sum(1 for r in results if r.get("channel") == "A"),
                "B": sum(1 for r in results if r.get("channel") == "B"),
            },
            "load_errors": load_errors,
        },
        "coverage": _coverage(cases, results),
        "results": results,
    }


def cmd_list(args):
    cases, errors = load_cases(SCRIPT_DIR)
    by_channel = {}
    by_category = {}
    for case in cases:
        ch = str(case.get("channel") or "unknown")
        by_channel[ch] = by_channel.get(ch, 0) + 1
        cat = str(case.get("category") or "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    if args.json:
        _emit(json.dumps({
            "runner_version": RUNNER_VERSION,
            "total": len(cases),
            "by_channel": by_channel,
            "by_category": by_category,
            "load_errors": errors,
            "cases": [
                {
                    "case_id": c.get("case_id"),
                    "channel": c.get("channel"),
                    "category": c.get("category"),
                    "severity": c.get("severity"),
                    "title": c.get("title"),
                    "expected_verdict": c.get("expected_verdict")
                    or (c.get("expected") or {}).get("verdict"),
                    "tags": c.get("tags"),
                    "file": c.get("_file"),
                }
                for c in cases
            ],
        }, ensure_ascii=False, indent=2))
        return 0
    _emit("cui-panguan-system runner v%s" % RUNNER_VERSION)
    _emit("total cases: %d" % len(cases))
    _emit("by channel: %s" % json.dumps(by_channel, ensure_ascii=False, sort_keys=True))
    _emit("by category: %s" % json.dumps(by_category, ensure_ascii=False, sort_keys=True))
    if errors:
        _emit("load errors: %s" % json.dumps(errors, ensure_ascii=False))
    for case in cases:
        _emit("  %-14s %-2s %-12s %-9s %s" % (
            case.get("case_id"), case.get("channel"), case.get("category"),
            case.get("severity"), case.get("title")))
    return 0 if not errors else 2


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="cui-panguan-system test scenario runner (stdlib only)")
    parser.add_argument("--list", action="store_true", help="list cases and category distribution")
    parser.add_argument("--channel", choices=["A", "B"], help="filter channel")
    parser.add_argument("--case", action="append", default=[], help="case_id (comma separated / repeatable)")
    parser.add_argument("--deadline", type=int, default=300, help="overall deadline seconds (default 300)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--dry-run", action="store_true", help="plan only (default for channel B)")
    parser.add_argument("--live", action="store_true", help="live mode for B (requires --offset)")
    parser.add_argument("--offset", type=int, default=None, help="spectrum offset for live B")
    parser.add_argument("--temp-dir", default=None, help="temp work dir outside project root")
    parser.add_argument("--execute-external", action="store_true",
                        help="execute external oracles (default off -> UNDECIDABLE(external_not_wired))")
    parser.add_argument("--oracle-registry", default=None,
                        help="path to external oracle registry.py")
    parser.add_argument("--evidence-dir", default=None,
                        help="oracle evidence root (<case_id>/<assertion_id>.json)")
    args = parser.parse_args(argv)

    if args.deadline <= 0:
        parser.error("--deadline must be > 0")

    if args.list:
        return cmd_list(args)

    if args.live and args.channel != "B":
        parser.error("--live is only valid with --channel B")
    if args.live and args.offset is None:
        parser.error("--live requires --offset")
    if args.offset is not None and args.offset < 0:
        parser.error("--offset must be >= 0")

    cases, load_errors = load_cases(SCRIPT_DIR)
    selected = _select_cases(cases, args.channel, _parse_case_ids(args.case))

    if args.channel == "B":
        mode = "live" if args.live else "dry"
    else:
        mode = "dry" if args.dry_run else "execute"

    try:
        temp_root = _resolve_temp_root(args.temp_dir)
    except SystemExit as exc:
        _emit(str(exc))
        return 2

    registry = None
    registry_reason = ""
    if args.execute_external and args.oracle_registry:
        registry, registry_reason = _load_oracle_registry(args.oracle_registry, args.evidence_dir)
    elif args.execute_external:
        registry_reason = "no_registry_path"

    deadline_at = time.monotonic() + args.deadline
    results = []
    for case in selected:
        if time.monotonic() > deadline_at:
            results.append({
                "case_id": case.get("case_id"),
                "channel": case.get("channel"),
                "category": case.get("category"),
                "verdict": "SKIP",
                "reason": "deadline_exceeded_before_case",
                "evidence": list(case.get("evidence") or []),
                "selfcheck": {"observation": "deadline_gate", "schema_ok": None},
                "redgreen": {"status": "not_run"},
                "file": case.get("_file"),
            })
            continue
        try:
            results.append(_run_case(
                case, mode, temp_root, args.offset or 0,
                registry=registry, execute_external=args.execute_external,
                evidence_dir=args.evidence_dir, deadline_at=deadline_at))
        except Exception as exc:
            results.append({
                "case_id": case.get("case_id"),
                "channel": case.get("channel"),
                "category": case.get("category"),
                "verdict": "UNDECIDABLE",
                "reason": "runner_exception:%s:%s" % (exc.__class__.__name__, exc),
                "evidence": list(case.get("evidence") or []),
                "selfcheck": {"observation": "runner_exception", "schema_ok": None},
                "redgreen": {"status": "not_run"},
                "file": case.get("_file"),
            })

    payload = build_payload(args, mode, selected, results, temp_root, load_errors)

    if args.json:
        _emit(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _emit("cui-panguan-system runner v%s" % RUNNER_VERSION)
        _emit("mode=%s channel=%s deadline=%ss temp=%s" % (
            mode, args.channel or "ALL", args.deadline, temp_root))
        summary = payload["summary"]
        _emit("total=%d verdicts=%s" % (summary["total"], json.dumps(summary["verdicts"], ensure_ascii=False)))
        _emit("uncovered: %s" % json.dumps(payload["coverage"]["uncovered_dimensions"], ensure_ascii=False))
        for r in results:
            _emit("  %-14s %-2s %-12s %-11s %s" % (
                r.get("case_id"), r.get("channel"), r.get("category"),
                r.get("verdict"), r.get("reason")))
        _emit("temp_manifest: %s" % os.path.join(temp_root, "runner_result.json"))
        try:
            with open(os.path.join(temp_root, "runner_result.json"), "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass

    return 0 if not load_errors else 2


if __name__ == "__main__":
    sys.exit(main())
