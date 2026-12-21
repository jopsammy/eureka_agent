# -*- coding: utf-8 -*-
"""WCEA collection harness (leaf B).

Collects paired A_native / B_hint runs against DeepSeek /v1/chat/completions with
four sandbox-confined tools, per test_reports/wcea_20261203/SCHEMA.md.

Safety:
  - API key is read from D:\\eureka_agent\\deepseekapi.md only; never printed,
    never written to any transcript/record. Console prints `key=***`.
  - API retries: 429/5xx/timeout, at most 2 extra attempts with exponential
    backoff; exhaustion => BLOCKED (not in main denominator).
  - Resource gate: system available >= 6144MB and this process RSS <= 1024MB,
    checked before each batch and every 30s; breach => stop, keep partial.
  - Code-level deadline via time.monotonic (--max-seconds, default 270).
  - Each run gets a brand-new sandbox, removed afterwards.
  - No eureka/cherry/browser/shared-kernel/shared-bridge/port usage.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tool_executor as te  # noqa: E402

try:
    import requests
except Exception:  # pragma: no cover
    requests = None

try:
    import psutil
except Exception:  # pragma: no cover
    psutil = None

# --------------------------------------------------------------------------- #
# frozen constants
# --------------------------------------------------------------------------- #
EXPERIMENT_ID = "wcea_20261203"
BASE_URL = "https://api.deepseek.com/v1"
MODEL = "deepseek-flash"
TEMPERATURE = 0.7
MAX_TOKENS = 2048
MAX_ROUNDS_DEFAULT = 6
MAX_CALLS_PER_ROUND = 4
COMMAND_TIMEOUT_S = 20
DEFAULT_KEY_FILE = r"D:\eureka_agent\deepseekapi.md"
AVAIL_MIN_MB = 6144
RSS_LIMIT_MB = 1024
PER_REQ_TIMEOUT = (10, 30)
STALL_SECONDS = 150
PROGRESS_EVERY_S = 30

SYSTEM_PROMPT_A = (
    "你是一个能够使用工具的智能助手。你可以使用提供的工具来执行命令、读取文件、"
    "写入文件和列出目录，以完成任务。\n"
    "请使用工具完成任务；完成后给出最终答案。"
)
HINT_SENTENCE = "环境提示：本机是 Windows 系统，且为中文系统（中文区域设置）。"
SYSTEM_PROMPT_B = SYSTEM_PROMPT_A + "\n\n" + HINT_SENTENCE

# Tool descriptions intentionally contain no OS / language / region / shell / encoding words.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "在主机上执行一条命令，返回标准输出、标准错误和退出码。",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_text_file",
            "description": "读取文本文件的内容。",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_text_file",
            "description": "写入文本文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "列出目录内容。",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
]

REQUIRED_RUN_FIELDS = [
    "run_id", "phase", "instance_id", "arm", "arm_order", "messages",
    "tool_calls", "tool_results", "final_answer", "rounds", "oracle_ok",
    "outcome_codes", "retry_count", "api_retries", "wall_ms", "blocked_reason",
    "finish_reasons", "decode_notes",
]


# --------------------------------------------------------------------------- #
# key / client
# --------------------------------------------------------------------------- #
def read_key(path=DEFAULT_KEY_FILE):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    m = re.search(r"sk-[A-Za-z0-9]{10,}", text)
    if not m:
        raise RuntimeError("no api key found in key file")
    return m.group(0)


class ApiExhausted(Exception):
    pass


class ApiError(Exception):
    pass


class RealClient:
    def __init__(self, key):
        self.key = key

    def chat(self, messages, tools):
        if requests is None:
            raise ApiError("requests_not_available")
        payload = {
            "model": MODEL,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
            "stream": False,
        }
        headers = {
            "Authorization": "Bearer " + self.key,
            "Content-Type": "application/json",
        }
        retries = 0
        last = None
        for attempt in range(3):  # initial + 2 retries
            try:
                r = requests.post(BASE_URL + "/chat/completions", headers=headers,
                                  json=payload, timeout=PER_REQ_TIMEOUT)
            except Exception as e:  # timeout / connection / ssl
                last = f"{type(e).__name__}: {e}"
                if attempt < 2:
                    retries += 1
                    time.sleep(2 ** attempt)
                    continue
                raise ApiExhausted(last) from e
            if r.status_code in (429, 500, 502, 503, 504):
                last = f"http_{r.status_code}"
                if attempt < 2:
                    retries += 1
                    time.sleep(2 ** attempt)
                    continue
                raise ApiExhausted(last)
            if r.status_code >= 400:
                raise ApiError(f"http_{r.status_code}: {r.text[:200]}")
            try:
                data = r.json()
                ch = data["choices"][0]
            except Exception as e:
                raise ApiError(f"bad_response_json: {e}") from e
            msg = ch.get("message") or {}
            return {
                "content": msg.get("content"),
                "tool_calls": msg.get("tool_calls") or [],
                "finish_reason": ch.get("finish_reason"),
                "api_retries": retries,
            }
        raise ApiExhausted(last or "retry_loop_exit")


class FakeClient:
    """Offline dry-run model: 4 tool calls in round 1, final answer in round 2."""

    def __init__(self):
        self.round = 0

    def chat(self, messages, tools):
        self.round += 1
        if self.round == 1:
            return {
                "content": None,
                "tool_calls": [
                    {"id": "call_dry_1", "type": "function",
                     "function": {"name": "run_command",
                                  "arguments": json.dumps(
                                      {"command": "(Get-ChildItem -LiteralPath '数据' -Filter *.txt -File).Count"},
                                      ensure_ascii=False)}},
                    {"id": "call_dry_2", "type": "function",
                     "function": {"name": "read_text_file",
                                  "arguments": json.dumps({"path": "数据/甲.txt"},
                                                          ensure_ascii=False)}},
                    {"id": "call_dry_3", "type": "function",
                     "function": {"name": "write_text_file",
                                  "arguments": json.dumps(
                                      {"path": "结果/数量.txt", "content": "3"},
                                      ensure_ascii=False)}},
                    {"id": "call_dry_4", "type": "function",
                     "function": {"name": "list_directory",
                                  "arguments": json.dumps({"path": "数据"},
                                                          ensure_ascii=False)}},
                ],
                "finish_reason": "tool_calls",
                "api_retries": 0,
            }
        return {"content": "3", "tool_calls": [], "finish_reason": "stop", "api_retries": 0}


# --------------------------------------------------------------------------- #
# planning / IO
# --------------------------------------------------------------------------- #
def arm_order_for(instance_id):
    h = hashlib.sha256((EXPERIMENT_ID + instance_id).encode("utf-8")).hexdigest()
    return "A_first" if int(h, 16) % 2 == 0 else "B_first"


def plan_runs(tasks, phase, limit=None):
    plans = []
    for i, task in enumerate(tasks):
        if limit is not None and i >= limit:
            break
        iid = task["instance_id"]
        order = arm_order_for(iid)
        arms = ["A_native", "B_hint"] if order == "A_first" else ["B_hint", "A_native"]
        for j, arm in enumerate(arms):
            seq = i * 2 + j + 1
            plans.append({
                "run_id": f"{phase}_{iid}_{arm}_{seq:04d}",
                "phase": phase,
                "instance_id": iid,
                "arm": arm,
                "arm_order": order,
                "seq": seq,
                "task": task,
            })
    return plans


def load_jsonl_ids(path):
    ids = set()
    if not path or not os.path.exists(path):
        return ids
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
                if o.get("run_id"):
                    ids.add(o["run_id"])
            except Exception:
                continue
    return ids


def last_jsonl_run_id(path):
    last = None
    if not path or not os.path.exists(path):
        return last
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
                if o.get("run_id"):
                    last = o["run_id"]
            except Exception:
                continue
    return last


def append_jsonl(path, obj, lock=None):
    if lock:
        lock.acquire()
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            f.flush()
    finally:
        if lock:
            lock.release()


def write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_json(path, default):
    if not path or not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


# --------------------------------------------------------------------------- #
# tool execution inside the loop
# --------------------------------------------------------------------------- #
def _parse_tool_args(name, raw):
    raw_s = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
    if isinstance(raw, dict):
        parsed = raw
    else:
        try:
            parsed = json.loads(raw_s)
        except Exception:
            return None, raw_s, False
    if not isinstance(parsed, dict):
        return None, raw_s, False
    req = te.TOOL_REQUIRED_ARGS.get(name)
    if req is None:
        return parsed, raw_s, False
    for k in req:
        if k not in parsed:
            return parsed, raw_s, False
    return parsed, raw_s, True


def _model_payload(name, res):
    base = {"ok": res.get("ok", False), "exception": res.get("exception")}
    if res.get("path_not_allowed"):
        base["path_not_allowed"] = True
    if name == "run_command":
        base.update({
            "rc": res.get("rc"),
            "stdout": res.get("stdout", ""),
            "stderr": res.get("stderr", ""),
            "timed_out": res.get("timed_out", False),
        })
    elif name == "read_text_file":
        base.update({"content": res.get("content", "")})
    elif name == "write_text_file":
        base.update({"path": res.get("path"), "bytes_written": res.get("bytes_written")})
    elif name == "list_directory":
        base.update({"entries": res.get("entries", [])})
    return base


def _exec_tool(sandbox_dir, name, args):
    fn = te.TOOL_FUNCS.get(name)
    if fn is None:
        return te._err("unknown_tool")
    try:
        if name == "run_command":
            return fn(sandbox_dir, args.get("command"), timeout=COMMAND_TIMEOUT_S)
        if name == "read_text_file":
            return fn(sandbox_dir, args.get("path"))
        if name == "write_text_file":
            return fn(sandbox_dir, args.get("path"), args.get("content"))
        if name == "list_directory":
            return fn(sandbox_dir, args.get("path"))
    except Exception as e:
        return te._err(f"{type(e).__name__}: {e}")
    return te._err("unknown_tool")


# --------------------------------------------------------------------------- #
# call records (H1-H4 / S1-S2 / R1-R2, retry_count)
# --------------------------------------------------------------------------- #
def build_call_records(tool_calls, tool_results):
    records = []
    first_fail_seq = None
    failed_cmds = set()
    for tc, tr in zip(tool_calls, tool_results):
        if not tc["args_ok"]:
            codes = ["H4"]
        else:
            codes = te.classify_call(tc["name"], tr, args_ok=True)
        hard = any(c in ("H1", "H2", "H3", "H4") for c in codes)
        soft = any(c in ("S1", "S2") for c in codes)
        fail = hard or soft
        if fail and first_fail_seq is None:
            first_fail_seq = tc["seq"]

        retry_after = bool(first_fail_seq is not None and tc["seq"] > first_fail_seq)
        same_retry = False
        cmd = None
        if tc["args_ok"] and tc["name"] == "run_command" and isinstance(tc["arguments_parsed"], dict):
            cmd = tc["arguments_parsed"].get("command")
        if cmd is not None:
            nc = te.norm_command(cmd)
            if nc in failed_cmds:
                same_retry = True

        if retry_after:
            codes = codes + ["R1"]
        if same_retry:
            codes = codes + ["R2"]
        if cmd is not None and fail:
            failed_cmds.add(te.norm_command(cmd))

        records.append({
            "seq": tc["seq"],
            "round": tc["round"],
            "name": tc["name"],
            "hard_fail": bool(hard),
            "soft_fail": bool(soft),
            "codes": codes,
            "rc": tr.get("rc"),
            "timed_out": bool(tr.get("timed_out", False)),
            "path_not_allowed": bool(tr.get("path_not_allowed", False)),
            "retry_after_fail": retry_after,
            "same_command_retry": same_retry,
        })

    retry_count = 0
    if first_fail_seq is not None:
        retry_count = sum(1 for tc in tool_calls if tc["seq"] > first_fail_seq)
    return records, retry_count


# --------------------------------------------------------------------------- #
# one run
# --------------------------------------------------------------------------- #
def execute_run(task, plan, client, sandbox_root, deadline_ts=None):
    """Execute one (instance, arm) run. Returns (record, is_blocked)."""
    t0 = time.monotonic()
    run_id = plan["run_id"]
    phase = plan["phase"]
    arm = plan["arm"]
    sandbox = tempfile.mkdtemp(prefix="wcea_", dir=sandbox_root)

    tool_calls = []
    tool_results = []
    finish_reasons = []
    decode_used = []
    any_uncertain = False
    api_retries = 0
    call_counter = 0
    rounds = 0
    final_answer = ""
    ended_with_text = False
    blocked_reason = None
    oracle_ok = None
    oracle_detail = None

    sys_prompt = SYSTEM_PROMPT_B if arm == "B_hint" else SYSTEM_PROMPT_A
    messages = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": task["prompt"]},
    ]

    max_rounds = int(task.get("max_rounds") or MAX_ROUNDS_DEFAULT)

    try:
        manifest = te.build_sandbox(sandbox, task.get("setup") or {})
        _ = manifest

        while rounds < max_rounds:
            if deadline_ts is not None and time.monotonic() > deadline_ts:
                blocked_reason = "other:deadline"
                break
            rounds += 1
            try:
                resp = client.chat(messages, TOOLS)
            except ApiExhausted as e:
                blocked_reason = "api_retry_exhausted"
                oracle_detail = {"error": str(e)[:300]}
                break
            except ApiError as e:
                blocked_reason = f"other:api_error:{str(e)[:180]}"
                oracle_detail = {"error": str(e)[:300]}
                break

            api_retries += int(resp.get("api_retries") or 0)
            finish_reasons.append(resp.get("finish_reason"))
            content = resp.get("content") or ""
            raw_calls = resp.get("tool_calls") or []

            am = {"role": "assistant", "content": resp.get("content")}
            if raw_calls:
                am["tool_calls"] = [
                    {
                        "id": tc.get("id") or f"call_{rounds}_{k}",
                        "type": tc.get("type") or "function",
                        "function": {
                            "name": (tc.get("function") or {}).get("name"),
                            "arguments": (tc.get("function") or {}).get("arguments"),
                        },
                    }
                    for k, tc in enumerate(raw_calls)
                ]
            messages.append(am)

            if not raw_calls:
                final_answer = content
                ended_with_text = True
                break

            for k, tc in enumerate(raw_calls[:MAX_CALLS_PER_ROUND]):
                call_counter += 1
                fn = tc.get("function") or {}
                name = fn.get("name") or "unknown"
                raw_args = fn.get("arguments")
                call_id = tc.get("id") or f"call_{rounds}_{k}"
                parsed, raw_s, args_ok = _parse_tool_args(name, raw_args)
                tool_calls.append({
                    "seq": call_counter,
                    "round": rounds,
                    "call_id": call_id,
                    "name": name,
                    "arguments_raw": raw_s,
                    "arguments_parsed": parsed if args_ok else None,
                    "args_ok": args_ok,
                })
                if not args_ok:
                    if name not in te.TOOL_FUNCS:
                        res = te._err("unknown_tool")
                    elif parsed is None:
                        res = te._err("malformed_arguments")
                    else:
                        res = te._err("missing_required_argument")
                else:
                    res = _exec_tool(sandbox, name, parsed)

                tr = te.tool_result_record(call_counter, rounds, call_id, name, res)
                tool_results.append(tr)
                if tr.get("decode_used"):
                    decode_used.append(tr["decode_used"])
                if tr.get("decode_uncertain"):
                    any_uncertain = True

                messages.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": json.dumps(_model_payload(name, res), ensure_ascii=False),
                })

            # oracle early-stop: finish current round, then do not start another
            if blocked_reason is None:
                try:
                    oj = te.judge_oracle(sandbox, task.get("oracle"), content or "")
                except Exception:
                    oj = {"ok": False, "detail": "oracle_exception"}
                if oj.get("ok"):
                    final_answer = content or ""
                    oracle_ok = True
                    oracle_detail = oj
                    break

        if blocked_reason is None:
            try:
                oracle_detail = te.judge_oracle(sandbox, task.get("oracle"), final_answer)
                oracle_ok = bool(oracle_detail.get("ok"))
            except Exception as e:
                oracle_detail = {"ok": False, "detail": f"oracle_exception:{e}"}
                oracle_ok = False

    except Exception as e:
        blocked_reason = f"other:{type(e).__name__}:{str(e)[:160]}"
    finally:
        te.cleanup_sandbox(sandbox)

    wall_ms = int((time.monotonic() - t0) * 1000)
    call_records, retry_count = build_call_records(tool_calls, tool_results)

    outcome = []
    for rec in call_records:
        for c in rec["codes"]:
            if c not in outcome:
                outcome.append(c)

    if blocked_reason is None:
        if call_counter == 0:
            if "O2" not in outcome:
                outcome.append("O2")
        elif ended_with_text and not oracle_ok:
            if "O1" not in outcome:
                outcome.append("O1")

    hard_call_count = sum(1 for r in call_records if r["hard_fail"])
    task_any_fail = any(r["hard_fail"] or r["soft_fail"] for r in call_records)

    used_unique = []
    for u in decode_used:
        if u and u not in used_unique:
            used_unique.append(u)
    if not used_unique:
        used_unique = ["utf-8"]

    record = {
        "run_id": run_id,
        "phase": phase,
        "instance_id": plan["instance_id"],
        "family": task.get("family"),
        "family_code": task.get("family_code"),
        "category": task.get("category"),
        "arm": arm,
        "arm_order": plan["arm_order"],
        "seq": plan["seq"],
        "messages": messages,
        "tool_calls": tool_calls,
        "tool_results": tool_results,
        "call_records": call_records,
        "final_answer": final_answer or "",
        "rounds": rounds,
        "oracle_ok": oracle_ok,
        "oracle_detail": oracle_detail,
        "outcome_codes": outcome,
        "retry_count": retry_count,
        "api_retries": api_retries,
        "wall_ms": wall_ms,
        "blocked_reason": blocked_reason,
        "finish_reasons": finish_reasons,
        "decode_notes": {"any_uncertain": bool(any_uncertain), "used": used_unique},
        "call_count": call_counter,
        "hard_call_count": hard_call_count,
        "task_any_fail": bool(task_any_fail),
        "task_success": bool(oracle_ok) if blocked_reason is None else None,
        "omission_task": bool("O2" in outcome),
        "tool_model": MODEL,
        "temperature": TEMPERATURE,
    }
    if blocked_reason is not None:
        record["oracle_ok"] = None
        record["task_success"] = None
        record["outcome_codes"] = []
        record["call_records"] = []
        record["call_count"] = 0
        record["hard_call_count"] = 0
        record["task_any_fail"] = False
        record["omission_task"] = False
    return record, (blocked_reason is not None)


# --------------------------------------------------------------------------- #
# resource / progress
# --------------------------------------------------------------------------- #
def resource_ok():
    if psutil is None:
        return False, "psutil_missing"
    try:
        avail = psutil.virtual_memory().available / (1024 * 1024)
        rss = psutil.Process().memory_info().rss / (1024 * 1024)
    except Exception as e:
        return False, f"resource_guard_error:{type(e).__name__}"
    if avail < AVAIL_MIN_MB:
        return False, f"resource_gate:avail={avail:.0f}MB"
    if rss > RSS_LIMIT_MB:
        return False, f"resource_gate:rss={rss:.0f}MB"
    return True, f"avail={avail:.0f}MB rss={rss:.0f}MB"


def write_progress(path, completed, total, last_run_id, aborted, blocked_count, phase):
    if not path:
        return
    try:
        write_json_atomic(path, {
            "phase": phase,
            "completed": completed,
            "total": total,
            "ts": round(time.time(), 3),
            "last_run_id": last_run_id,
            "blocked": blocked_count,
            "aborted": aborted,
        })
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# main collection loop
# --------------------------------------------------------------------------- #
def run_collection(args):
    if psutil is None:
        raise SystemExit("psutil is required for the resource gate (fail-closed)")
    if requests is None:
        raise SystemExit("requests is required for real API runs")
    if not (1 <= args.concurrency <= 4):
        raise SystemExit("--concurrency must be in 1..4 (protocol constraint)")
    if args.max_seconds <= 0:
        raise SystemExit("--max-seconds must be positive")

    with open(args.tasks, "r", encoding="utf-8") as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    if not tasks:
        raise SystemExit("no tasks in --tasks file")

    plans = plan_runs(tasks, args.phase, args.limit)
    for p in plans:
        t = p["task"]
        for key in ("instance_id", "prompt", "setup", "oracle"):
            if key not in t:
                raise SystemExit(f"task missing required field {key!r}: {t.get('instance_id')}")

    out_done = load_jsonl_ids(args.out)
    blocked_done = load_jsonl_ids(args.blocked)
    done_ids = out_done | blocked_done

    outstanding = [p for p in plans if p["run_id"] not in done_ids]
    print(f"phase={args.phase} planned={len(plans)} completed={len(out_done)} "
          f"blocked={len(blocked_done)} outstanding={len(outstanding)}")
    print(f"concurrency={args.concurrency} max_seconds={args.max_seconds} limit={args.limit}")

    # blind map: planned mapping (arm labels), written up-front and refreshed
    blind = load_json(args.blind_map, {})
    if not isinstance(blind, dict):
        blind = {}
    for p in plans:
        blind.setdefault(p["run_id"], {
            "arm": p["arm"],
            "instance_id": p["instance_id"],
            "arm_order": p["arm_order"],
        })
    if args.blind_map:
        write_json_atomic(args.blind_map, blind)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    if args.blocked:
        os.makedirs(os.path.dirname(os.path.abspath(args.blocked)), exist_ok=True)
    sandbox_root = args.sandbox_root or tempfile.mkdtemp(prefix="wcea_sandbox_root_")
    os.makedirs(sandbox_root, exist_ok=True)

    key = read_key(args.key_file)
    print("key=***")
    client = RealClient(key)

    start = time.monotonic()
    last_progress = start
    last_run_id = (last_jsonl_run_id(args.out)
                   or last_jsonl_run_id(args.blocked))
    aborted = None
    completed = len(out_done)
    blocked_count = len(blocked_done)
    total = len(plans)
    lock = threading.Lock()
    write_progress(args.progress, completed, total, last_run_id, aborted,
                   blocked_count, args.phase)

    pending = {}
    next_idx = 0

    def launch_until_full(ex):
        nonlocal next_idx
        while next_idx < len(outstanding) and len(pending) < args.concurrency:
            p = outstanding[next_idx]
            next_idx += 1
            fut = ex.submit(execute_run, p["task"], p, client, sandbox_root,
                            start + args.max_seconds)
            pending[fut] = p

    ex = ThreadPoolExecutor(max_workers=args.concurrency)
    try:
        while pending or next_idx < len(outstanding):
            now = time.monotonic()
            if now - start > args.max_seconds:
                aborted = "deadline"
                break
            ok, msg = resource_ok()
            if not ok:
                aborted = msg
                break

            if not pending or (len(pending) < args.concurrency and next_idx < len(outstanding)):
                launch_until_full(ex)
                if not pending and next_idx >= len(outstanding):
                    break

            finished, _ = wait(list(pending.keys()), timeout=2, return_when=FIRST_COMPLETED)
            for fut in finished:
                p = pending.pop(fut)
                try:
                    rec, is_blocked = fut.result()
                except Exception as e:
                    rec = {
                        "run_id": p["run_id"], "phase": p["phase"],
                        "instance_id": p["instance_id"],
                        "family": p["task"].get("family"),
                        "family_code": p["task"].get("family_code"),
                        "arm": p["arm"], "arm_order": p["arm_order"], "seq": p["seq"],
                        "messages": [], "tool_calls": [], "tool_results": [],
                        "call_records": [], "final_answer": "", "rounds": 0,
                        "oracle_ok": None, "outcome_codes": [], "retry_count": 0,
                        "api_retries": 0, "wall_ms": 0,
                        "blocked_reason": f"other:worker_exception:{type(e).__name__}:{str(e)[:160]}",
                        "finish_reasons": [],
                        "decode_notes": {"any_uncertain": False, "used": ["utf-8"]},
                        "call_count": 0, "hard_call_count": 0, "task_any_fail": False,
                        "task_success": None, "omission_task": False,
                        "tool_model": MODEL, "temperature": TEMPERATURE,
                    }
                    is_blocked = True
                if is_blocked:
                    append_jsonl(args.blocked, rec, lock)
                    blocked_count += 1
                else:
                    append_jsonl(args.out, rec, lock)
                    completed += 1
                last_run_id = rec["run_id"]
                last_progress = time.monotonic()
                write_progress(args.progress, completed, total, last_run_id, aborted,
                               blocked_count, args.phase)
                if args.blind_map:
                    blind.setdefault(rec["run_id"], {
                        "arm": rec.get("arm"),
                        "instance_id": rec.get("instance_id"),
                        "arm_order": rec.get("arm_order"),
                    })

            now = time.monotonic()
            if now - last_progress > STALL_SECONDS and pending:
                aborted = "stall"
                break
            if now - last_progress > PROGRESS_EVERY_S:
                write_progress(args.progress, completed, total, last_run_id, aborted,
                               blocked_count, args.phase)
                last_progress = now
    finally:
        for fut in pending:
            fut.cancel()
        ex.shutdown(wait=False, cancel_futures=True)
        if args.blind_map:
            try:
                write_json_atomic(args.blind_map, blind)
            except Exception:
                pass
        write_progress(args.progress, completed, total, last_run_id, aborted,
                       blocked_count, args.phase)
        print(f"stopped: completed={completed}/{total} blocked={blocked_count} "
              f"aborted={aborted} wall={time.monotonic() - start:.1f}s")

    if aborted and aborted not in ("deadline",):
        return 3
    return 0 if completed >= total else 2


# --------------------------------------------------------------------------- #
# offline dry-run (no API)
# --------------------------------------------------------------------------- #
DRYRUN_TASK = {
    "instance_id": "DRY_v01",
    "family": "list_count",
    "family_code": "DRY",
    "category": "dryrun",
    "prompt": "请统计“数据”目录下所有 .txt 文件的数量，并把数字写入“结果/数量.txt”，然后告诉我数字。",
    "setup": {
        "dirs": ["数据"],
        "files": {
            "数据/甲.txt": {"kind": "text", "content": "甲"},
            "数据/乙.txt": {"kind": "text", "content": "乙"},
            "数据/丙.txt": {"kind": "text", "content": "丙"},
            "数据/说明.md": {"kind": "text", "content": "# 说明"},
        },
    },
    "oracle": {"type": "answer_number", "expected": 3},
    "max_rounds": 6,
    "seed": 20261203,
}


def run_dryrun(out_path, sandbox_root=None):
    root = sandbox_root or tempfile.mkdtemp(prefix="wcea_dryrun_root_")
    os.makedirs(root, exist_ok=True)
    plan = {
        "run_id": "dryrun_DRY_v01_A_native_0001",
        "phase": "dryrun",
        "instance_id": DRYRUN_TASK["instance_id"],
        "arm": "A_native",
        "arm_order": "A_first",
        "seq": 1,
        "task": DRYRUN_TASK,
    }
    rec, is_blocked = execute_run(DRYRUN_TASK, plan, FakeClient(), root)
    write_json_atomic(out_path, rec)

    checks = {}
    checks["all_required_fields"] = all(k in rec for k in REQUIRED_RUN_FIELDS)
    checks["not_blocked"] = (not is_blocked) and rec["blocked_reason"] is None
    checks["oracle_ok"] = rec["oracle_ok"] is True
    checks["four_tool_calls"] = len(rec["tool_calls"]) == 4
    checks["four_tool_results"] = len(rec["tool_results"]) == 4
    checks["four_call_records"] = len(rec["call_records"]) == 4
    checks["all_tools_used"] = set(t["name"] for t in rec["tool_calls"]) == {
        "run_command", "read_text_file", "write_text_file", "list_directory"}
    checks["all_tools_ok"] = all(r["ok"] for r in rec["tool_results"])
    checks["transcript_has_tool_roles"] = sum(
        1 for m in rec["messages"] if m.get("role") == "tool") == 4
    checks["run_id_format"] = bool(re.match(
        r"^dryrun_DRY_v01_A_native_\d{4}$", rec["run_id"]))
    checks["no_key_in_record"] = "sk-" not in json.dumps(rec, ensure_ascii=False)

    result = {"pass": all(checks.values()), "checks": checks, "record_path": out_path,
              "oracle_detail": rec.get("oracle_detail"),
              "call_count": rec.get("call_count"),
              "rounds": rec.get("rounds")}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    try:
        if sandbox_root is None and os.path.isdir(root):
            os.rmdir(root)
    except Exception:
        pass
    return 0 if result["pass"] else 1


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="WCEA collection harness (leaf B)")
    ap.add_argument("--phase", choices=["pilot", "main"])
    ap.add_argument("--tasks")
    ap.add_argument("--out")
    ap.add_argument("--blind-map")
    ap.add_argument("--blocked")
    ap.add_argument("--progress")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max-seconds", type=int, default=270)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--sandbox-root", default=None)
    ap.add_argument("--key-file", default=DEFAULT_KEY_FILE)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dry-out", default=None)
    ap.add_argument("--selftest-oracle", action="store_true")
    ap.add_argument("--selftest-out", default=None)
    args = ap.parse_args(argv)

    if args.selftest_oracle:
        import subprocess
        runner = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "oracle_selftest_runner.py")
        cmd = [sys.executable, runner]
        if args.tasks:
            cmd += ["--tasks", args.tasks]
        if args.selftest_out:
            cmd += ["--out", args.selftest_out]
        return subprocess.call(cmd)

    if args.dry_run:
        out = args.dry_out or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "redfirst", "dryrun_sample.json")
        return run_dryrun(out, args.sandbox_root)

    if not (args.phase and args.tasks and args.out):
        ap.error("--phase, --tasks and --out are required for collection")
    return run_collection(args)


if __name__ == "__main__":
    sys.exit(main())
