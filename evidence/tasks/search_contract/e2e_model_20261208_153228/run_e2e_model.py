"""R4b（补）真实 provider 驱动的隔离核提示词活测 —— WPD/WFTS 假 ABSENT / 事故定位验证。

角色：独立 E2E 验证叶（只写 test_reports/ 证据，不改生产代码）。
隔离：独立 server.py 进程（端口 23366，独立 EUREKA_TRUTH_DB + EUREKA_INDEX_DIR），
      不触碰共享核 23336 / 桥 8770。
provider：真实 deepseek，模型固定 deepseek-flash。密钥运行期从
      %USERPROFILE%/.config/opencode/opencode.json 读入子进程 env，不打印、不落盘。
观测：truth DB event 表（tool.call / tool.result）+ /session/{id}/message（文本）。
判定：PASS / FAIL / BLOCKED / UNDECIDABLE（四值，不压扁；不自闭合）。

本脚本不是判据裁判，只产原始事件、耗时、RSS 与机械分类；
最终结论由执行叶按任务判据给出。
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

try:
    import psutil
except Exception:  # noqa: BLE001
    psutil = None

NO_WINDOW = 0x08000000 if os.name == "nt" else 0

REPO = r"D:\eureka_agent"
SESSION_DIR = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
SERVER = os.path.join(SESSION_DIR, "server.py")
CONTRACT = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "contracts",
                        "provider_contract.json")
OPENCODE_JSON = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
MODEL_PROVIDER = "deepseek"
MODEL_ID = "deepseek-flash"
PORT = 23366

PROMPTS = [
    "找下，115次会议的文件在哪里",
    "找到115次会议的marp",
]


# ------------------------------------------------------------------ http
def http(method: str, path: str, body=None, timeout: float = 30.0) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8") or "{}"
            try:
                return int(resp.status), json.loads(raw)
            except Exception:
                return int(resp.status), {"_raw": raw}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            return int(exc.code), json.loads(raw)
        except Exception:
            return int(exc.code), {"_raw": raw}


def healthz() -> bool:
    try:
        code, _ = http("GET", "/healthz", timeout=3.0)
        return code == 200
    except Exception:
        return False


# ------------------------------------------------------------------ key (never printed)
def read_api_key() -> str:
    with open(OPENCODE_JSON, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    providers = cfg.get("provider") or {}
    for name in (MODEL_PROVIDER, "Cherry-deepseek"):
        entry = providers.get(name) or {}
        key = (entry.get("options") or {}).get("apiKey") or ""
        if isinstance(key, str) and key.strip():
            return key.strip()
    return ""


# ------------------------------------------------------------------ target discovery
def find_target(workspace: str) -> tuple[str, str]:
    """返回 (basename, abspath)。在 workspace 根找名字含 115次会议 且 .md 的文件。"""
    try:
        for name in os.listdir(workspace):
            if "115次会议" in name and name.lower().endswith(".md"):
                return name, os.path.join(workspace, name)
    except OSError:
        pass
    return "彗星计划第115次会议(marp验证).md", os.path.join(workspace, "彗星计划第115次会议(marp验证).md")


# ------------------------------------------------------------------ proc tree rss
def tree_rss_mb(root_pid: int) -> float:
    if psutil is None:
        return -1.0
    try:
        proc = psutil.Process(root_pid)
        total = proc.memory_info().rss
        for child in proc.children(recursive=True):
            try:
                total += child.memory_info().rss
            except Exception:
                pass
        return round(total / (1024 * 1024), 1)
    except Exception:
        return -1.0


def kill_tree(root_pid: int) -> None:
    """只杀本脚本启动的 PID 树（先子后根），不按名/端口模糊杀。"""
    if psutil is None:
        return
    try:
        proc = psutil.Process(root_pid)
        children = proc.children(recursive=True)
    except Exception:
        return
    for child in reversed(children):
        try:
            child.terminate()
        except Exception:
            pass
    gone, alive = psutil.wait_procs(children, timeout=4.0)
    for child in alive:
        try:
            child.kill()
        except Exception:
            pass
    try:
        proc.terminate()
        proc.wait(timeout=5.0)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


# ------------------------------------------------------------------ events
def read_events(db_path: str, session_id: str) -> list[dict]:
    rows = None
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5.0)
        try:
            conn.execute("PRAGMA busy_timeout=4000")
            rows = conn.execute(
                "SELECT event_id, seq, type, data, durable, appended_at_ms "
                "FROM event WHERE aggregate_id=? ORDER BY seq", (session_id,)).fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        conn = sqlite3.connect(db_path, timeout=5.0)
        try:
            conn.execute("PRAGMA busy_timeout=4000")
            rows = conn.execute(
                "SELECT event_id, seq, type, data, durable, appended_at_ms "
                "FROM event WHERE aggregate_id=? ORDER BY seq", (session_id,)).fetchall()
        finally:
            conn.close()
    out = []
    for eid, seq, etype, data, durable, ts in rows:
        try:
            payload = json.loads(data) if isinstance(data, str) else data
        except Exception:
            payload = {"_raw": data}
        out.append({"event_id": eid, "seq": int(seq), "type": etype,
                    "data": payload, "durable": int(durable),
                    "appended_at_ms": int(ts)})
    return out


def glob_would_match(pattern: str, basename: str) -> bool:
    if not pattern:
        return False
    pat = pattern.replace("\\", "/").split("/")[-1]
    if not pat:
        pat = pattern
    return fnmatch.fnmatch(basename.lower(), pat.lower()) or \
        fnmatch.fnmatch(basename.lower(), pattern.lower())


def normalize_args(arg) -> dict:
    if isinstance(arg, dict):
        return arg
    if isinstance(arg, str):
        try:
            v = json.loads(arg)
            return v if isinstance(v, dict) else {}
        except Exception:
            return {}
    return {}


def analyze(session_id, events, basename, workspace, messages_resp, elapsed_s, rss_peak):
    calls = {}
    results = {}
    for ev in events:
        d = ev["data"] or {}
        if ev["type"] == "tool.call":
            calls[d.get("tool_call_id")] = {
                "name": d.get("name"), "arguments": normalize_args(d.get("arguments")),
                "ts": ev["appended_at_ms"], "seq": ev["seq"]}
        elif ev["type"] == "tool.result":
            results[d.get("tool_call_id")] = {
                "name": d.get("name"), "ok": d.get("ok"), "content": d.get("content"),
                "error_code": d.get("error_code"), "ts": ev["appended_at_ms"], "seq": ev["seq"]}

    tool_trace = []
    fake_absent = []
    for cid, call in calls.items():
        res = results.get(cid) or {}
        content = res.get("content")
        state = None
        claim = None
        paths = []
        if isinstance(content, dict):
            state = content.get("state")
            claim = content.get("claim")
            p = content.get("paths")
            if isinstance(p, list):
                paths = [str(x) for x in p]
        dur = None
        if res.get("ts") is not None:
            dur = int(res["ts"]) - int(call["ts"])
        tool_trace.append({
            "tool_call_id": cid, "name": call["name"], "arguments": call["arguments"],
            "ok": res.get("ok"), "error_code": res.get("error_code"),
            "state": state, "claim": claim, "count": (content or {}).get("count")
            if isinstance(content, dict) else None,
            "paths_sample": paths[:8], "duration_ms": dur,
        })
        # 假 ABSENT：glob/list 在根范围对可匹配目标的模式返回 ABSENT
        if call["name"] in ("glob", "list"):
            args = call["arguments"]
            scope = str(args.get("path") or ".").strip()
            root_scope = scope in (".", "", "./", workspace, workspace.replace("/", "\\"))
            if state == "ABSENT" and root_scope and glob_would_match(str(args.get("pattern") or ""), basename):
                fake_absent.append({"tool": call["name"], "pattern": args.get("pattern"),
                                    "path": scope, "state": state, "claim": claim})

    # located?
    flat = json.dumps([r.get("content") for r in results.values()], ensure_ascii=False)
    found_in_tools = (basename in flat) or ("115次会议" in flat and ".md" in flat)
    found_state_found = any(t.get("state") == "FOUND" for t in tool_trace)

    # final assistant text from /message
    answer = ""
    try:
        msgs = (messages_resp or {}).get("messages") or []
        assistant_texts = []
        for node in msgs:
            if node.get("role") != "assistant":
                continue
            txt = []
            for part in node.get("parts") or []:
                d = part.get("data") or {}
                t = d.get("text")
                if isinstance(t, str) and t.strip():
                    txt.append(t)
            if txt:
                assistant_texts.append("".join(txt))
        if assistant_texts:
            answer = assistant_texts[-1]
    except Exception:
        pass
    found_in_answer = (basename in answer) or ("彗星计划" in answer and ".md" in answer) or \
        ("115次会议" in answer and ".md" in answer)

    return {
        "tool_trace": tool_trace,
        "fake_absent": fake_absent,
        "found_in_tools": found_in_tools,
        "found_state_found": found_state_found,
        "found_in_answer": found_in_answer,
        "located": bool(found_in_tools or found_in_answer),
        "final_answer": answer,
        "elapsed_s": round(elapsed_s, 2),
        "rss_peak_mb": rss_peak,
        "tool_count": len(calls),
    }


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=REPO)
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--base", default=os.path.join(
        os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp"), "opencode",
        os.path.basename(os.path.dirname(os.path.abspath(__file__)))))
    ap.add_argument("--wall", type=float, default=280.0)
    ap.add_argument("--prompts", default="")  # 以 \n 分隔；空=默认两条
    ap.add_argument("--limit", type=int, default=0)  # >0 仅跑前 N 条（smoke 用）
    args = ap.parse_args()

    os.makedirs(args.base, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    truth_db = os.path.join(args.base, "truth.db")
    index_dir = os.path.join(args.base, "index")
    os.makedirs(index_dir, exist_ok=True)
    out_log = os.path.join(args.base, "server.stdout.log")
    err_log = os.path.join(args.base, "server.stderr.log")

    result = {"role": "R4b-e2e-model", "workspace": args.workspace, "port": PORT,
              "provider": MODEL_PROVIDER, "model": MODEL_ID, "base": args.base,
              "truth_db": truth_db, "prompts": [], "blocked": None}

    # P0 preflight
    s = socket.socket()
    rc = s.connect_ex(("127.0.0.1", PORT))
    s.close()
    if rc == 0:
        result["blocked"] = {"reason": f"port {PORT} already in use (not ours)", "connect_ex": rc}
        _dump(result, args.out)
        return 0
    key = read_api_key()
    if not key:
        result["blocked"] = {"reason": "provider credential missing: DEEPSEEK_API_KEY "
                                       "(opencode.json provider.deepseek/Cherry-deepseek apiKey absent)"}
        _dump(result, args.out)
        return 0

    basename, target_path = find_target(args.workspace)
    result["target"] = {"basename": basename, "abspath": target_path,
                        "exists": os.path.isfile(target_path)}

    child_env = dict(os.environ)
    for k in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_PROKARYON_WRITE_TOKEN",
              "EUREKA_WRITE_TOKEN", "EUREKA_PROVIDER_CONTRACT", "EUREKA_TRUTH_DB",
              "EUREKA_INDEX_DIR", "EUREKA_MODEL_REF", "DEEPSEEK_API_KEY"):
        child_env.pop(k, None)
    child_env.update({
        "EUREKA_TRUTH_DB": truth_db,
        "EUREKA_INDEX_DIR": index_dir,
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_MODEL_REF": f"{MODEL_PROVIDER}/{MODEL_ID}",
        "EUREKA_MODEL_RUNNER": "active",
        "DEEPSEEK_API_KEY": key,  # 仅注入子进程 env，不打印/不落盘
        "EUREKA_INSTANCE_ID": "e2e-model-r4b-" + os.path.basename(args.out),
        "EUREKA_INSTANCE_TAG": "e2e_model_r4b",
        # 隔离确定性：固定单分片 + 关自动扩缩容，避免 adaptive 缩容 drain 打断在飞回合。
        "EUREKA_AUTOSCALE": "0",
        "AEP_MODE": "fixed", "EUREKA_AEP_MODE": "fixed",
        "AEP_MIN": "1", "EUREKA_AEP_MIN_SHARDS": "1",
        "AEP_MAX": "1", "EUREKA_AEP_MAX_SHARDS": "1",
        "PYTHONPATH": os.pathsep.join([os.path.join(REPO, "modules"), REPO,
                                       SESSION_DIR]),
    })

    stdout_f = open(out_log, "wb")
    stderr_f = open(err_log, "wb")
    proc = subprocess.Popen(
        [sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(PORT),
         "--db", truth_db],
        cwd=REPO, env=child_env, stdout=stdout_f, stderr=stderr_f,
        creationflags=NO_WINDOW)

    try:
        # P0 wait ready
        ready = False
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                break
            if healthz():
                ready = True
                break
            time.sleep(0.5)
        if not ready:
            result["blocked"] = {"reason": "kernel not ready (/healthz != 200 or process exited)",
                                 "returncode": proc.poll(),
                                 "stderr_tail": _tail(err_log)}
            _copy_logs(args.base, args.out)
            return 0

        prompts = [p for p in args.prompts.split("\n") if p.strip()] if args.prompts else PROMPTS
        if args.limit and args.limit > 0:
            prompts = prompts[:args.limit]
        events_by_prompt = []

        for idx, ptext in enumerate(prompts):
            # 每提示独立会话：事件按 session 隔离，避免上一提示 tool 事件污染本提示判定。
            code, body = http("POST", "/session", {
                "agent": "eureka",
                "model": {"provider": MODEL_PROVIDER, "model_id": MODEL_ID},
                "location": {"directory": args.workspace},
                "metadata": {"title": f"e2e_model_r4b_{idx}"},
            }, timeout=20.0)
            if code >= 400:
                result["prompts"].append({"prompt": ptext, "verdict": "BLOCKED",
                                          "reason": f"create_session failed: {code}", "body": body})
                break
            session_id = body.get("session_id") or body.get("id")
            entry = {"prompt": ptext, "session_id": session_id}
            rss_peak = 0.0
            code, pbody = http("POST", f"/session/{session_id}/prompt", {"text": ptext},
                               timeout=20.0)
            entry["prompt_status"] = code
            if code >= 400:
                entry["verdict"] = "BLOCKED"
                entry["reason"] = f"prompt rejected: {code}"
                entry["body"] = pbody
                result["prompts"].append(entry)
                break
            t0 = time.monotonic()
            final_state = None
            busy_seen = False
            timed_out = False
            while True:
                if proc.poll() is not None:
                    entry["kernel_exited"] = proc.poll()
                    break
                st_code, frame = http("GET", f"/session/{session_id}", timeout=10.0)
                st = (frame or {}).get("state")
                if st == "busy":
                    busy_seen = True
                rss = tree_rss_mb(proc.pid)
                if rss > rss_peak:
                    rss_peak = rss
                if busy_seen and st in ("idle", "terminal"):
                    final_state = st
                    break
                if st == "terminal" and not busy_seen:
                    final_state = "terminal"
                    break
                if time.monotonic() - t0 > args.wall:
                    timed_out = True
                    break
                time.sleep(0.5)
            elapsed = time.monotonic() - t0

            if timed_out:
                try:
                    http("POST", f"/session/{session_id}/interrupt", {}, timeout=8.0)
                except Exception:
                    pass
                entry["verdict"] = "UNDECIDABLE"
                entry["reason"] = f"wall {args.wall}s exceeded (no turn end)"
                entry["elapsed_s"] = round(elapsed, 2)
                entry["rss_peak_mb"] = rss_peak
                result["prompts"].append(entry)
                break

            # read state frame for terminal error
            _, frame = http("GET", f"/session/{session_id}", timeout=10.0)
            term_code = (frame or {}).get("terminal_error_code")
            term_reason = (frame or {}).get("terminal_reason")
            entry["final_state"] = final_state or (frame or {}).get("state")
            entry["terminal_error_code"] = term_code
            entry["terminal_reason"] = term_reason

            events = read_events(truth_db, session_id)
            mcode, mresp = http("GET", f"/session/{session_id}/message?after_seq=-1&limit=200",
                                timeout=15.0)
            analysis = analyze(session_id, events, basename, args.workspace, mresp,
                               elapsed, rss_peak)
            # 追加本 prompt 新增事件里本次 message 子集即可（全量事件按 seq 去重存储一次）
            entry.update(analysis)
            entry["events_count_total"] = len(events)

            # verdict
            if term_code in ("model_credential_missing", "model_disabled") or \
                    (isinstance(term_code, str) and term_code.startswith("provider_contract")):
                entry["verdict"] = "BLOCKED"
                entry["reason"] = f"provider/model blocked: {term_code}"
            elif analysis["fake_absent"]:
                entry["verdict"] = "FAIL"
                entry["reason"] = "fake ABSENT on glob/list for pattern matching existing target"
            elif analysis["located"]:
                entry["verdict"] = "PASS"
                entry["reason"] = "target located; no fake ABSENT"
            else:
                entry["verdict"] = "FAIL"
                entry["reason"] = "target not located in tool results or final answer"

            result["prompts"].append(entry)
            events_by_prompt.append({"index": idx, "session_id": session_id,
                                     "verdict": entry.get("verdict"), "events": events})
            # 留出稳定间隔，下一提示复用小核
            time.sleep(1.0)

        try:
            _write_json(os.path.join(args.out, "events.json"), events_by_prompt)
        except Exception as exc:  # noqa: BLE001
            result["events_dump_error"] = repr(exc)

        _copy_logs(args.base, args.out)
        _dump(result, args.out)
        return 0
    finally:
        try:
            stdout_f.close()
            stderr_f.close()
        except Exception:
            pass
        kill_tree(proc.pid)


def _tail(path: str, n: int = 40) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
        return "".join(lines[-n:])
    except Exception:
        return ""


def _copy_logs(base: str, out: str) -> None:
    import shutil
    for name in ("server.stdout.log", "server.stderr.log"):
        src = os.path.join(base, name)
        if os.path.isfile(src):
            try:
                shutil.copy2(src, os.path.join(out, name))
            except Exception:
                pass


def _write_json(path: str, obj) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def _dump(result: dict, out: str) -> None:
    _write_json(os.path.join(out, "result.json"), result)
    safe = {k: v for k, v in result.items() if k != "prompts"}
    print(json.dumps({"summary": safe,
                      "verdicts": [{"prompt": p.get("prompt"), "verdict": p.get("verdict"),
                                    "reason": p.get("reason"),
                                    "located": p.get("located"),
                                    "fake_absent": len(p.get("fake_absent") or []),
                                    "elapsed_s": p.get("elapsed_s"),
                                    "rss_peak_mb": p.get("rss_peak_mb")}
                                   for p in result.get("prompts", [])]},
                     ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
