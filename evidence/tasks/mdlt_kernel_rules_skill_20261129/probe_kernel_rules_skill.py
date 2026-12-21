# -*- coding: utf-8 -*-
"""MDLT 通道 B（机器活测）探针：真实运行的新核 prokaryon rules/skill 装配 + skill 工具真实执行。

验证三环（J1/J2/J3）——全部以「核实际发往 provider 的请求体」为证据面（不采信自述）：
- J1 system 注入：请求 messages 含 role=="system"，system 文本含 `Instructions from:` 且路径指向
  真实 `.eureka/rules/*.md`；含 `<available_skills>` 且索引里同时有探针 skill 与至少一个真实
  `.eureka/skills` skill。
- J2 skill 工具可见：请求 `tools` 含 `function.name == "skill"`。
- J3 skill 工具真实执行：模型侧（确定性 fake 上游）发出 `skill` tool_call 后，核执行该工具并把
  `role=="tool"` 结果回传——结果内容含 `<skill_content` 与唯一探针 marker。

实现要点：
- 起**真实** prokaryon 执行面（WriteGateway + managed shard 子进程 + RouterService + ExecutionApp +
  真实 HTTP），与 `session/server.py` / `smoke_e2e.py` 同构；shard worker 经 env 构建真实
  `ModelRunner`，base_url 指向本进程内的**确定性 fake OpenAI 上游**（捕获请求体）。
- 隔离：gateway db 用临时文件；HTTP 用 127.0.0.1:0 临时端口；**不占用共享核/桥/他人实例**。
- 探针 skill 落在**临时目录**（`EUREKA_SKILLS_DIRS` 指向 `<tmp>/skills,<repo>/.eureka/skills`），
  不写 `.eureka/skills`。
- 红先证：对真实捕获体做确定性变异（去 system / 去 tools / 去 tool 结果 / 去 marker），断言判据
  能 RED（AssertionError）；真实捕获体 GREEN。

代码级时间墙：CASE_WALL_S=120s（内建硬 timer，非仅外部 subprocess timeout）。资源门：avail>=6144MB、
本进程 RSS<1024MB。收尾仅按自身 PID 树（pool.shutdown 精确停 shard），不碰共享面。
"""

from __future__ import annotations

import copy
import json
import os
import re
import sys
import tempfile
import threading
import time
import uuid
from http.server import ThreadingHTTPServer  # noqa: F401  (kept for type clarity)
from pathlib import Path

MARKER = "EUREKA-SKILL-PROBE-7391"
PROBE_SKILL = "eureka-skill-probe-7391"
CASE_WALL_S = 120.0
STEP_WALL_S = 30.0
STALL_S = 30.0


# ---------------------------------------------------------------- small utils
def _iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _safe_norm(path: str) -> str:
    return str(path).replace("\\", "/").lower()


def _find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for _ in range(12):
        if (cur / "modules" / "模块i_EurekaProkaryon" / "session").is_dir() and (cur / ".eureka").is_dir():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    env = (os.environ.get("EUREKA_REPO_ROOT") or "").strip()
    if env and Path(env).is_dir():
        return Path(env)
    return Path.cwd()


def _case_dir() -> Path:
    raw = (os.environ.get("TEST_WALL_CASE_RESULT_FILE") or "").strip()
    if raw:
        return Path(raw).resolve().parent
    return Path(__file__).resolve().parent.parent / "_manual_evidence"


def _progress(msg: str) -> None:
    line = f"[{_iso()}] {msg}\n"
    path = (os.environ.get("TEST_WALL_PROGRESS_FILE") or "").strip()
    try:
        if path:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line)
                fh.flush()
        else:
            case = _case_dir()
            case.mkdir(parents=True, exist_ok=True)
            with open(case / "progress.txt", "a", encoding="utf-8") as fh:
                fh.write(line)
    except OSError:
        pass


def _write_json(path: Path, payload) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


def _mem_mb() -> tuple:
    """返回 (avail_mb, rss_mb)；psutil 缺失时尽力回退 ctypes。"""
    try:
        import psutil  # type: ignore
        avail = int(psutil.virtual_memory().available // (1024 * 1024))
        rss = int(psutil.Process().memory_info().rss // (1024 * 1024))
        return avail, rss
    except Exception:  # noqa: BLE001
        pass
    avail = None
    try:
        import ctypes

        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = _MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        avail = int(stat.ullAvailPhys // (1024 * 1024))
    except Exception:  # noqa: BLE001
        avail = None
    return avail, None


def _http(host: str, port: int, method: str, path: str, body=None, timeout: float = 10.0):
    import urllib.error
    import urllib.request

    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://{host}:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        return int(exc.code), payload
    except Exception as exc:  # noqa: BLE001
        return 0, {"error": f"{type(exc).__name__}: {exc}"}


# -------------------------------------------------------------- fake upstream
def _build_fake(repo: Path):
    arms = repo / "modules" / "模块i_EurekaProkaryon" / "arms"
    if str(arms) not in sys.path:
        sys.path.insert(0, str(arms))
    from fake_openai_server import FakeOpenAIServer, _message_response  # noqa: E402

    class SkillProbeFake(FakeOpenAIServer):
        """确定性：首轮返回 skill tool_call；出现 role=tool 后返回终态文本。"""

        def decide(self, payload: dict) -> dict:
            model = payload.get("model") or "deepseek-flash"
            messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
            last = messages[-1] if messages and isinstance(messages[-1], dict) else {}
            last_role = last.get("role")
            has_tool_msg = any(isinstance(m, dict) and m.get("role") == "tool" for m in messages)
            if last_role == "tool" or has_tool_msg:
                return _message_response(model, f"PROBE-DONE {MARKER}", None)
            tools = payload.get("tools")
            if isinstance(tools, list) and tools:
                call = {
                    "id": "call_fake_skill_1", "type": "function",
                    "function": {"name": "skill",
                                 "arguments": json.dumps({"name": PROBE_SKILL}, ensure_ascii=False)},
                }
                return _message_response(model, None, [call])
            return _message_response(model, "NO-TOOLS-OFFERED", None)

    srv = SkillProbeFake(mode="ok").start()
    # 抑制 socketserver 在 keep-alive 连接被客户端关闭时打印的 benign traceback
    # （ConnectionResetError；不影响判定，仅清噪）。
    try:
        srv._httpd.handle_error = lambda *a, **k: None  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    return srv


# ------------------------------------------------------------------ judge core
def _split_available_skills(system: str) -> list:
    """解析 <available_skills> 内每个 <skill> 的 (name, location)。"""
    out = []
    block = re.search(r"<available_skills>(.*?)</available_skills>", system or "", re.S)
    if not block:
        return out
    for seg in re.findall(r"<skill>(.*?)</skill>", block.group(1), re.S):
        nm = re.search(r"<name>(.*?)</name>", seg, re.S)
        loc = re.search(r"<location>(.*?)</location>", seg, re.S)

        def _un(v):
            return (v or "").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")

        out.append((_un(nm.group(1)).strip() if nm else "",
                    _un(loc.group(1)).strip() if loc else ""))
    return out


def _first_system(requests: list):
    for req in requests:
        for m in (req.get("messages") or []):
            if isinstance(m, dict) and m.get("role") == "system":
                return m.get("content") or ""
    return None


def _tools_names(req: dict) -> list:
    names = []
    tools = req.get("tools")
    if isinstance(tools, list):
        for t in tools:
            fn = t.get("function") if isinstance(t, dict) else None
            if isinstance(fn, dict) and isinstance(fn.get("name"), str):
                names.append(fn["name"])
    return names


def _tool_messages(requests: list) -> list:
    out = []
    for req in requests:
        for m in (req.get("messages") or []):
            if isinstance(m, dict) and m.get("role") == "tool":
                out.append((req, m))
    return out


def judge_requests(requests: list) -> dict:
    system = _first_system(requests)
    instr_paths = []
    for line in (system or "").splitlines():
        if line.startswith("Instructions from:"):
            instr_paths.append(line.split("Instructions from:", 1)[1].strip())
    instr_eureka = any("/.eureka/rules/" in _safe_norm(p) for p in instr_paths)

    skills = _split_available_skills(system or "")
    probe_in_index = any(nm == PROBE_SKILL for nm, _ in skills)
    real_in_index = any(
        _safe_norm(loc).find("/.eureka/skills/") >= 0 and nm != PROBE_SKILL
        for nm, loc in skills
    )

    first_req = requests[0] if requests else {}
    tools_names = _tools_names(first_req)
    skill_tool_present = "skill" in tools_names

    tool_msgs = _tool_messages(requests)
    tool_role_present = bool(tool_msgs)
    skill_content_ok = False
    marker_ok = False
    skill_call_name = False
    for req, msg in tool_msgs:
        raw = msg.get("content")
        text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
        if "<skill_content" in text:
            skill_content_ok = True
        if MARKER in text:
            marker_ok = True
        # 解析结构化结果：ok==True 且 content.content 含 <skill_content> + marker
        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            inner = (parsed or {}).get("content") if isinstance(parsed, dict) else None
            inner_text = inner.get("content") if isinstance(inner, dict) else (inner if isinstance(inner, str) else "")
            if isinstance(parsed, dict) and parsed.get("ok") is True \
                    and isinstance(inner_text, str) and "<skill_content" in inner_text and MARKER in inner_text:
                pass  # 已在上面布尔里体现
        except Exception:  # noqa: BLE001
            pass
        # 同请求内 assistant tool_calls 的 name == "skill"
        for am in (req.get("messages") or []):
            if isinstance(am, dict) and am.get("role") == "assistant":
                for call in (am.get("tool_calls") or []):
                    fn = call.get("function") if isinstance(call, dict) else None
                    if isinstance(fn, dict) and fn.get("name") == "skill":
                        skill_call_name = True
        if skill_content_ok and marker_ok and skill_call_name:
            break

    return {
        "J1": {
            "has_system": bool(system is not None),
            "instructions_from_eureka_rules": bool(instr_eureka),
            "available_skills_block": ("<available_skills>" in (system or "")
                                       and "</available_skills>" in (system or "")),
            "probe_skill_in_index": bool(probe_in_index),
            "real_skill_in_index": bool(real_in_index),
        },
        "J2": {"skill_tool_present": bool(skill_tool_present)},
        "J3": {
            "tool_role_present": bool(tool_role_present),
            "skill_content_present": bool(skill_content_ok),
            "probe_marker_in_result": bool(marker_ok),
            "skill_call_name": bool(skill_call_name),
        },
        "_meta": {
            "instructions_paths": instr_paths,
            "skills_in_index": [{"name": nm, "location": loc} for nm, loc in skills],
            "tools_names": tools_names,
        },
    }


def _all_true(checks: dict) -> bool:
    for face, vals in checks.items():
        if face == "_meta":
            continue
        if not isinstance(vals, dict) or not all(bool(v) for v in vals.values()):
            return False
    return True


def _judge_or_raise(requests: list) -> dict:
    checks = judge_requests(requests)
    failed = [f"{f}.{k}" for f, vals in checks.items() if f != "_meta"
              for k, v in (vals or {}).items() if not v]
    assert not failed, "judge_failed:" + ",".join(failed)
    return checks


def red_first(requests: list) -> dict:
    """对真实捕获体做确定性变异，证明判据能 RED（AssertionError）；真实体 GREEN。"""
    result = {"marker": MARKER, "RED": [], "GREEN": []}

    def _run(name, mutated):
        try:
            _judge_or_raise(mutated)
            result["RED"].append({"case": name, "ok": False, "error_type": None,
                                  "detail": "did_not_raise (criterion may be refl-true)"})
        except AssertionError as exc:
            result["RED"].append({"case": name, "ok": True, "error_type": "AssertionError",
                                  "detail": str(exc)})
        except Exception as exc:  # noqa: BLE001
            result["RED"].append({"case": name, "ok": False,
                                  "error_type": type(exc).__name__, "detail": str(exc)})

    # RED-1: 去掉 system 消息 → J1.has_system 应红
    m1 = copy.deepcopy(requests)
    for r in m1:
        r["messages"] = [m for m in (r.get("messages") or [])
                         if not (isinstance(m, dict) and m.get("role") == "system")]
    _run("drop_system", m1)

    # RED-2: 去掉 tools → J2.skill_tool_present 应红
    m2 = copy.deepcopy(requests)
    for r in m2:
        r.pop("tools", None)
        r.pop("tool_choice", None)
    _run("drop_tools", m2)

    # RED-3: 去掉 tool 结果消息 → J3.tool_role_present 应红
    m3 = copy.deepcopy(requests)
    for r in m3:
        r["messages"] = [m for m in (r.get("messages") or [])
                         if not (isinstance(m, dict) and m.get("role") == "tool")]
    _run("drop_tool_result", m3)

    # RED-4: 抹掉 marker → J3.probe_marker_in_result 应红
    m4 = copy.deepcopy(requests)

    def _scrub(obj):
        if isinstance(obj, str):
            return obj.replace(MARKER, "REDACTED-MARKER")
        if isinstance(obj, list):
            return [_scrub(x) for x in obj]
        if isinstance(obj, dict):
            return {k: _scrub(v) for k, v in obj.items()}
        return obj

    m4 = _scrub(m4)
    _run("drop_marker", m4)

    # GREEN: 真实捕获体
    try:
        _judge_or_raise(requests)
        result["GREEN"].append({"case": "real_capture", "ok": True})
    except AssertionError as exc:
        result["GREEN"].append({"case": "real_capture", "ok": False, "detail": str(exc)})
    except Exception as exc:  # noqa: BLE001
        result["GREEN"].append({"case": "real_capture", "ok": False,
                                "error_type": type(exc).__name__, "detail": str(exc)})
    return result


# ---------------------------------------------------------------- capture view
def summarize_capture(requests: list) -> dict:
    cap = {"request_count": len(requests), "requests": []}
    for idx, req in enumerate(requests):
        msgs = req.get("messages") or []
        roles = [m.get("role") for m in msgs if isinstance(m, dict)]
        system = next((m.get("content") for m in msgs
                       if isinstance(m, dict) and m.get("role") == "system"), None)
        instr_paths = [ln.split("Instructions from:", 1)[1].strip()
                       for ln in (system or "").splitlines() if ln.startswith("Instructions from:")]
        skills = _split_available_skills(system or "")
        tool_result_summary = None
        for m in msgs:
            if isinstance(m, dict) and m.get("role") == "tool":
                raw = m.get("content")
                text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
                tool_result_summary = {
                    "contains_skill_content": "<skill_content" in text,
                    "contains_marker": MARKER in text,
                    "excerpt": text[:400],
                }
                break
        cap["requests"].append({
            "index": idx,
            "model": req.get("model"),
            "stream": req.get("stream"),
            "message_count": len(msgs),
            "roles": roles,
            "has_system": system is not None,
            "system_chars": len(system or ""),
            "system_excerpt": (system or "")[:400],
            "instructions_paths": instr_paths,
            "available_skills_present": "<available_skills>" in (system or ""),
            "skills_in_index_count": len(skills),
            "probe_skill_in_index": any(nm == PROBE_SKILL for nm, _ in skills),
            "real_skill_locations": [loc for nm, loc in skills
                                     if "/.eureka/skills/" in _safe_norm(loc)][:3],
            "tools_names": _tools_names(req),
            "tool_result": tool_result_summary,
        })
    return cap


# ---------------------------------------------------------------- runtime core
_STATE = {
    "gateway": None, "pool": None, "router": None, "app": None, "server": None,
    "thread": None, "fake": None, "db_path": None, "cleanup_done": False,
    "verdict_sig": None,
}


def _constraint_cleanup() -> None:
    if _STATE["cleanup_done"]:
        return
    _STATE["cleanup_done"] = True
    for key in ("app", "router", "pool", "gateway"):
        obj = _STATE.get(key)
        if obj is None:
            continue
        fn = getattr(obj, "stop", None) or getattr(obj, "shutdown", None)
        try:
            if fn is not None:
                fn()
        except Exception:  # noqa: BLE001
            pass
    pool = _STATE.get("pool")
    try:
        if pool is not None and hasattr(pool, "shutdown"):
            pool.shutdown()
    except Exception:  # noqa: BLE001
        pass
    server = _STATE.get("server")
    try:
        if server is not None:
            server.shutdown()
            server.server_close()
    except Exception:  # noqa: BLE001
        pass
    fake = _STATE.get("fake")
    try:
        if fake is not None:
            fake.stop()
    except Exception:  # noqa: BLE001
        pass
    db_path = _STATE.get("db_path")
    if db_path:
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
    # 清理临时探针 skill 根（best-effort）
    probe_root = _STATE.get("probe_root")
    if probe_root:
        try:
            import shutil

            shutil.rmtree(probe_root, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass


def _write_probe_skill(probe_root: Path) -> Path:
    skills_dir = probe_root / "skills"
    skill_dir = skills_dir / PROBE_SKILL
    skill_dir.mkdir(parents=True, exist_ok=True)
    body = (
        "---\n"
        f"name: {PROBE_SKILL}\n"
        "description: MDLT probe skill for prokaryon skill-tool live verification (J3).\n"
        "---\n\n"
        f"# Probe Skill\n\nUNIQUE-MARKER: {MARKER}\n\n"
        "This skill exists only inside the MDLT temporary skills dir.\n"
    )
    (skill_dir / "SKILL.md").write_text(body, encoding="utf-8")
    return skills_dir


def _set_env(repo: Path, skills_dir: Path, fake_base_url: str) -> None:
    os.environ["EUREKA_REPO_ROOT"] = str(repo)
    os.environ["EUREKA_INSTRUCTIONS_GLOBS"] = os.path.join(str(repo), ".eureka", "rules", "*.md")
    real_skills = os.path.join(str(repo), ".eureka", "skills")
    os.environ["EUREKA_SKILLS_DIRS"] = f"{skills_dir},{real_skills}"
    os.environ["F701_MODEL_BASE"] = fake_base_url
    os.environ["DEEPSEEK_API_KEY"] = "mdlt-fake-key-not-real"
    os.environ["F701_MODEL"] = "deepseek-flash"
    os.environ["F701_MODEL_STREAM"] = "0"
    os.environ["EUREKA_TOOL_POLICY"] = "default"
    os.environ["EUREKA_MODEL_RUNNER"] = "active"
    os.environ["EUREKA_INSTANCE_ID"] = f"mdlt-kernel-{os.getpid()}"
    os.environ["EUREKA_SSE_HEARTBEAT_MS"] = "200"


def _wait_terminal(host: str, port: int, sid: str, deadline: float) -> tuple:
    last = {}
    while time.monotonic() < deadline:
        status, payload = _http(host, port, "GET", f"/session/{sid}/state")
        if status == 200 and isinstance(payload, dict):
            last = payload
            if payload.get("state") == "terminal":
                return True, payload
        time.sleep(0.05)
    return False, last


def run() -> dict:
    case_dir = _case_dir()
    case_dir.mkdir(parents=True, exist_ok=True)
    repo = _find_repo_root(Path(__file__).resolve().parent)
    sig = {
        "verdict": None, "reason": "", "marker": MARKER, "probe_skill": PROBE_SKILL,
        "repo_root": str(repo), "case_dir": str(case_dir),
        "preflight": {}, "drive": {}, "checks": {}, "red_first": None,
        "selfcheck": {}, "resources": [], "terminal": None,
    }
    _STATE["verdict_sig"] = sig
    deadline = time.monotonic() + CASE_WALL_S
    avail0, rss0 = _mem_mb()
    sig["resources"].append({"stage": "start", "avail_mb": avail0, "rss_mb": rss0, "ts": _iso()})
    _progress(f"start avail_mb={avail0} rss_mb={rss0} repo={repo}")

    # ---- hard code-level wall (backstop) ----
    def _hard_wall():
        try:
            sig["verdict"] = "UNDECIDABLE"
            sig["reason"] = f"case_wall_{int(CASE_WALL_S)}s_exceeded"
            _progress("HARD-WALL fired")
            _constraint_cleanup()
            _persist(sig, case_dir)
        finally:
            os._exit(1)

    wall_timer = threading.Timer(CASE_WALL_S, _hard_wall)
    wall_timer.daemon = True
    wall_timer.start()

    fake = None
    try:
        # ---- P0: resource gate (probe-level) ----
        avail, rss = _mem_mb()
        preflight = {"checks": {}, "verdict": None}
        preflight["checks"]["resource"] = bool(avail is not None and avail >= 6144
                                               and (rss is None or rss < 1024))

        # ---- fake upstream + env ----
        fake = _build_fake(repo)
        _STATE["fake"] = fake
        probe_root = Path(tempfile.mkdtemp(prefix="eureka_mdlt_probe_"))
        _STATE["probe_root"] = str(probe_root)
        skills_dir = _write_probe_skill(probe_root)
        _set_env(repo, skills_dir, fake.base_url)
        sig["preflight"]["fake_base_url"] = fake.base_url
        _progress(f"fake upstream ready {fake.base_url}")

        # ---- import real kernel modules (env already set) ----
        session_dir = repo / "modules" / "模块i_EurekaProkaryon" / "session"
        aep_dir = repo / "modules" / "模块i_EurekaProkaryon" / "aep"
        for p in (str(session_dir), str(aep_dir), str(repo)):
            if p not in sys.path:
                sys.path.insert(0, p)

        from config import ExecConfig  # noqa: E402
        from controller import AepController  # noqa: E402
        from event_port import load_event_port  # noqa: E402
        from http_api import ExecutionApp, make_server  # noqa: E402
        from pool import Pool, PoolConfig  # noqa: E402
        from router import RouterService  # noqa: E402
        from modules.模块i_EurekaProkaryon.event import WriteGateway  # noqa: E402
        from model_runner import ModelRunner  # noqa: E402

        runner_status = ModelRunner.from_env(os.environ).status()
        preflight["checks"]["provider_model"] = bool(
            runner_status.get("credential_present")
            and bool(runner_status.get("model"))
            and (runner_status.get("blocked_reason") is None)
        )
        sig["preflight"]["runner_status"] = runner_status

        # ---- build real runtime ----
        token = f"tok-{uuid.uuid4().hex}"
        db_path = os.path.join(tempfile.gettempdir(),
                               f"eureka_mdlt_{os.getpid()}_{uuid.uuid4().hex[:6]}.db")
        gateway = WriteGateway(db_path, token=token)
        gateway.start()
        _STATE["gateway"] = gateway
        _STATE["db_path"] = db_path

        cfg = ExecConfig.from_env(env=os.environ.copy())
        cfg.port = 0
        host = "127.0.0.1"
        pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                    manage_processes=True, gateway_url=gateway.write_url,
                    write_token=token, spawn_timeout_s=25.0)
        _STATE["pool"] = pool
        event_port = load_event_port(env={"EUREKA_GATEWAY_WRITE_URL": gateway.write_url,
                                          "EUREKA_PROKARYON_WRITE_TOKEN": token})
        controller = AepController(event_port, executor_id="exec", pool=pool,
                                   lease_ttl_ms=cfg.lease_ttl_ms)
        router = RouterService(pool=pool, port=event_port, config=cfg, controller=controller)
        _STATE["router"] = router
        app = ExecutionApp(service=router, controller=controller, pool=pool, config=cfg)
        server = make_server(app, host, 0)
        cfg.port = int(server.server_address[1])
        try:  # 清噪：客户端 keep-alive 关闭导致的 benign ConnectionReset traceback
            server.handle_error = lambda *a, **k: None  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
        _STATE["app"] = app
        _STATE["server"] = server
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        _STATE["thread"] = thread
        port = cfg.port

        shard_pids = [int(getattr(s, "pid", 0)) for s in pool.shards]
        health_status, health_body = _http(host, port, "GET", "/healthz")
        preflight["checks"]["kernel_ready"] = bool(health_status == 200)
        preflight["checks"]["shard_ready"] = bool(len(shard_pids) >= 1 and all(shard_pids))
        preflight["port"] = port
        preflight["shard_pids"] = shard_pids
        preflight["healthz"] = {"status": health_status, "body": health_body}
        preflight["gateway_write_url"] = gateway.write_url
        preflight["verdict"] = "PASS" if all(preflight["checks"].values()) else "BLOCKED"
        sig["preflight"] = {**sig["preflight"], **preflight}
        _progress(f"runtime ready port={port} healthz={health_status} shards={shard_pids}")

        if preflight["verdict"] != "PASS":
            sig["verdict"] = "BLOCKED"
            sig["reason"] = "preflight_failed:" + ",".join(
                [k for k, v in preflight["checks"].items() if not v])
            return sig

        # ---- P1: drive over real HTTP ----
        status, created = _http(host, port, "POST", "/session",
                                {"agent": "eureka",
                                 "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
        if status != 201 or not created.get("session_id"):
            sig["verdict"] = "BLOCKED"
            sig["reason"] = f"create_session_failed:status={status}"
            sig["drive"] = {"create_session": created}
            return sig
        sid = created["session_id"]
        sig["drive"]["session_id"] = sid
        _progress(f"session created {sid}")

        prompt_text = (f"MDLT probe: please load skill {PROBE_SKILL} and report its first line.")
        status, admitted = _http(host, port, "POST", f"/session/{sid}/prompt", {"text": prompt_text})
        sig["drive"]["prompt"] = {"status": status, "admitted": admitted, "text": prompt_text}
        if status != 202:
            sig["verdict"] = "BLOCKED"
            sig["reason"] = f"prompt_not_admitted:status={status}"
            return sig
        _progress(f"prompt admitted seq={admitted.get('admitted_seq')}")

        term_ok, term_state = _wait_terminal(host, port, sid,
                                             min(deadline, time.monotonic() + STEP_WALL_S))
        sig["terminal"] = {"ok": term_ok, "state": term_state}

        # 投影面（system 不应泄入 /message）——观测性证据，非 J 判据
        try:
            mstatus, mview = _http(host, port, "GET", f"/session/{sid}/message")
            if mstatus == 200 and isinstance(mview, dict):
                msgs = mview.get("messages") or []
                sig["drive"]["projection_roles"] = [r.get("role") for r in msgs if isinstance(r, dict)]
                sig["drive"]["projection_has_system"] = any(
                    isinstance(r, dict) and r.get("role") == "system" for r in msgs)
        except Exception:  # noqa: BLE001
            pass

        # ---- P2: judge on captured real provider requests ----
        requests = list(getattr(fake, "requests", []) or [])
        sig["drive"]["provider_request_count"] = len(requests)
        sig["capture"] = summarize_capture(requests)
        checks = judge_requests(requests) if requests else {
            "J1": {"has_system": False}, "J2": {"skill_tool_present": False},
            "J3": {"tool_role_present": False}, "_meta": {}}
        sig["checks"] = checks
        sig["red_first"] = red_first(requests) if requests else {
            "RED": [], "GREEN": [], "marker": MARKER,
            "note": "no_requests_captured"}
        _progress(f"captured_provider_requests={len(requests)} checks_all_true={_all_true(checks)}")

        avail2, rss2 = _mem_mb()
        sig["resources"].append({"stage": "post_drive", "avail_mb": avail2, "rss_mb": rss2, "ts": _iso()})

        # ---- verdict resolution ----
        red_all_ok = bool(sig["red_first"].get("RED")) and all(
            r.get("ok") for r in sig["red_first"].get("RED", []))
        green_ok = bool(sig["red_first"].get("GREEN")) and all(
            g.get("ok") for g in sig["red_first"].get("GREEN", []))
        if len(requests) == 0:
            sig["verdict"] = "UNDECIDABLE"
            sig["reason"] = "no_provider_request_observed (model call never reached fake upstream)"
        elif not term_ok:
            sig["verdict"] = "UNDECIDABLE"
            sig["reason"] = f"turn_not_terminal_within_{int(STEP_WALL_S)}s (window/stall)"
        elif not red_all_ok:
            sig["verdict"] = "UNDECIDABLE"
            sig["reason"] = "red_first_invalid (criterion not falsifiable / did not raise)"
        elif _all_true(checks) and green_ok:
            sig["verdict"] = "PASS"
            sig["reason"] = "J1+J2+J3 all true on captured real provider requests"
        else:
            failed = [f"{f}.{k}" for f, vals in checks.items() if f != "_meta"
                      for k, v in (vals or {}).items() if not v]
            sig["verdict"] = "FAIL"
            sig["reason"] = "judge_failed:" + ",".join(failed)
        return sig

    except Exception as exc:  # noqa: BLE001
        import traceback
        sig["verdict"] = "BLOCKED" if _STATE.get("server") is None else "UNDECIDABLE"
        sig["reason"] = f"probe_exception:{type(exc).__name__}: {exc}"
        sig["traceback"] = traceback.format_exc()[-2000:]
        return sig
    finally:
        wall_timer.cancel()
        # snapshot capture before stopping fake
        try:
            fake_ref = _STATE.get("fake")
            if fake_ref is not None and "capture" not in sig:
                reqs = list(getattr(fake_ref, "requests", []) or [])
                sig["capture"] = summarize_capture(reqs)
                sig["drive"]["provider_request_count"] = len(reqs)
        except Exception:  # noqa: BLE001
            pass
        _constraint_cleanup()
        avail3, rss3 = _mem_mb()
        sig["resources"].append({"stage": "post_cleanup", "avail_mb": avail3, "rss_mb": rss3, "ts": _iso()})
        _persist(sig, case_dir)


def _persist(sig: dict, case_dir: Path) -> None:
    verdict = sig.get("verdict") or "UNDECIDABLE"
    checks = sig.get("checks") or {}
    red = sig.get("red_first") or {}
    red_all_ok = bool(red.get("RED")) and all(r.get("ok") for r in red.get("RED", []))
    green_ok = bool(red.get("GREEN")) and all(g.get("ok") for g in red.get("GREEN", []))
    selfcheck = {
        "ok": bool((sig.get("drive", {}).get("provider_request_count") or 0) > 0
                   and (sig.get("terminal", {}).get("ok"))),
        "observations": {
            "provider_request_count": sig.get("drive", {}).get("provider_request_count", 0),
            "terminal_reached": bool(sig.get("terminal", {}).get("ok")),
            "http_port": sig.get("preflight", {}).get("port"),
            "shard_pids": sig.get("preflight", {}).get("shard_pids"),
            "healthz_status": (sig.get("preflight", {}).get("healthz") or {}).get("status"),
            "gateway_write_url_present": bool(sig.get("preflight", {}).get("gateway_write_url")),
        },
        "preflight": sig.get("preflight", {}),
        "checks": checks,
        "terminal": sig.get("terminal"),
        "projection": {k: sig.get("drive", {}).get(k)
                       for k in ("projection_roles", "projection_has_system")},
    }
    case_result = {
        "case_verdict": verdict,
        "status": verdict,
        "verdict": verdict,
        "reason": sig.get("reason", ""),
        "marker": MARKER,
        "probe_skill": PROBE_SKILL,
        "checks": checks,
        "red_first_ok": bool(red_all_ok and green_ok),
        "selfcheck_ok": selfcheck["ok"],
        "terminal": sig.get("terminal"),
        "provider_request_count": sig.get("drive", {}).get("provider_request_count", 0),
    }
    _write_json(case_dir / "case_result.json", case_result)
    _write_json(case_dir / "selfcheck.json", selfcheck)
    _write_json(case_dir / "capture.json", sig.get("capture") or {"request_count": 0, "requests": []})
    _write_json(case_dir / "red_first.json", red)
    _write_json(case_dir / "probe_summary.json", {
        "verdict": verdict, "reason": sig.get("reason", ""),
        "checks": checks, "preflight": sig.get("preflight", {}),
        "drive": sig.get("drive", {}), "resources": sig.get("resources", []),
        "traceback": sig.get("traceback"),
    })
    _progress(f"persist verdict={verdict} reason={sig.get('reason', '')}")
    # stdout one-liner for humans
    try:
        sys.stdout.write(json.dumps({
            "case_verdict": verdict, "reason": sig.get("reason", ""),
            "provider_request_count": sig.get("drive", {}).get("provider_request_count", 0),
            "checks": checks,
        }, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    sig = run()
    verdict = sig.get("verdict") or "UNDECIDABLE"
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
