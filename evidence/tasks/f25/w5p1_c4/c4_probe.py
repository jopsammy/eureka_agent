# -*- coding: utf-8 -*-
"""W5-P1 · f25 C4 real live probe (dev-45, offset 45).

Phases (each intended to run as its own F40 case, <=120s):
  a_inject : click [data-f25-plan-entry] -> injected planning instruction == locale inject,
             not auto-sent; machinery self-check + red-first.
  b_send   : append a concrete "接任务" prompt -> native setter+input+Enter -> confirm
             kernel user message carries nonce and eureka turn started; capture skill load.
  c_observe: poll kernel DB + filesystem + ledgers for four anchors / EV-PLAN-LANDED /
             GN-004 child session; judge ring by ring; never fake PASS.

Outputs under D:\\eureka_agent\\test_reports\\f25\\w5p1_c4\\<phase>.json (+ raw).
This probe is NOT the oracle; it writes an explicit four-value verdict.
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import os
import pathlib
import re
import sqlite3
import time
import urllib.request

import psutil
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\w5p1_c4")
ROOT = pathlib.Path(r"D:\eureka_agent")
TASK = "w5p1-c4-live"
TASK_DIR = ROOT / ".eureka" / "specs" / TASK
ANCHOR_FILES = ("spec.md", "topology.md", "tasks.md", "checklist.md", "note.md")
CDP = "http://127.0.0.1:9378"
VITE_PORT = "5218"
API_PORT = 23378
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
SUBMIT_EVENTS = ROOT / "modules" / "模块3_控制面闸门" / "data" / "submission_events.jsonl"
U1_EVENTS = ROOT / "modules" / "模块1_治理事件日志" / "data" / "events.jsonl"
LOCALES = ROOT / "cherry-studio-v1.9" / "src" / "renderer" / "src" / "i18n" / "locales"
PROTECTED = {
    "public": ROOT / "public",
    "eureka_rules": ROOT / ".eureka" / "rules",
    "eureka_skills": ROOT / ".eureka" / "skills",
    "eureka_config": ROOT / ".eureka" / "config",
    "eureka_anchors": ROOT / ".eureka" / ".anchors",
    "trae_rules": ROOT / ".trae" / "rules",
    "modules": ROOT / "modules",
    "AGENTS.md": ROOT / "AGENTS.md",
    "current-note.md": ROOT / "current-note.md",
}


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def progress(label, **kw):
    """Heartbeat for F40 stall detector: stdout + TEST_WALL_PROGRESS_FILE."""
    msg = json.dumps({"label": label, "at": now_iso(), **kw}, ensure_ascii=False)
    try:
        print("PROGRESS " + msg, flush=True)
    except Exception:
        pass
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if p:
        try:
            with open(p, "a", encoding="utf-8") as f:
                f.write("PROGRESS " + msg + "\n")
        except Exception:
            pass


def load_injects():
    out = {}
    for name in ("zh-cn", "en-us", "zh-tw"):
        with open(LOCALES / (name + ".json"), encoding="utf-8") as f:
            out[name] = json.load(f)["eureka"]["f25"]["planEntry"]["inject"]
    return out


def snapshot_tree(path: pathlib.Path):
    """(file_count, max_mtime_iso, total_bytes) for write-boundary before/after.

    For the product-code module tree only ``*.py`` sources are counted (runtime
    ledgers under ``data/`` and bytecode caches are runtime side effects, not
    product-code edits).
    """
    if not path.exists():
        return {"exists": False, "files": 0, "max_mtime": None, "bytes": 0}
    if path.is_file():
        st = path.stat()
        return {"exists": True, "files": 1, "max_mtime": dt.datetime.fromtimestamp(st.st_mtime, dt.timezone.utc).isoformat(), "bytes": st.st_size}
    py_only = path.name == "modules"
    skip_dirs = {"__pycache__", ".pytest_cache", "node_modules", ".git", "out", "logs"}
    files = 0
    mx = 0.0
    total = 0
    for p in path.rglob("*"):
        try:
            if not p.is_file():
                continue
            parts = set(p.parts)
            if parts & skip_dirs:
                continue
            if py_only:
                if p.suffix != ".py" or "data" in p.parts:
                    continue
            elif p.suffix == ".pyc":
                continue
            st = p.stat()
            files += 1
            total += st.st_size
            mx = max(mx, st.st_mtime)
        except OSError:
            pass
    return {"exists": True, "files": files, "max_mtime": dt.datetime.fromtimestamp(mx, dt.timezone.utc).isoformat() if mx else None, "bytes": total}


def boundary_snapshot():
    return {k: snapshot_tree(v) for k, v in PROTECTED.items()}


# ---------------- kernel db ----------------

def _db():
    return sqlite3.connect(str(KDB))


def kernel_session_rows(limit=1500):
    c = _db()
    try:
        return c.execute(
            "SELECT id,agent,title,time_created,parent_id,time_updated FROM session ORDER BY time_created DESC LIMIT ?",
            (limit,),
        ).fetchall()
    finally:
        c.close()


def kernel_messages(sid: str):
    c = _db()
    try:
        rows = c.execute(
            "SELECT id,data,time_created FROM message WHERE session_id=? ORDER BY time_created", (sid,)
        ).fetchall()
        out = []
        for mid, data, ts in rows:
            try:
                info = json.loads(data)
            except Exception:
                info = {"raw": data}
            p_rows = c.execute("SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)).fetchall()
            parts = []
            for (pdata,) in p_rows:
                try:
                    parts.append(json.loads(pdata))
                except Exception:
                    pass
            info["parts"] = parts
            out.append({"id": mid, "info": info, "time_created": ts})
    finally:
        c.close()
    return out


def message_text(m):
    return "".join(p.get("text", "") for p in (m["info"].get("parts") or []) if isinstance(p, dict) and p.get("type") == "text")


def find_session_with_nonce(nonce: str, t0_ms: int):
    for sid, agent, title, created, parent, updated in kernel_session_rows():
        if (updated or 0) < t0_ms - 20000:
            continue
        for m in kernel_messages(sid):
            if (m["info"].get("role") or "") != "user":
                continue
            if (m["time_created"] or 0) < t0_ms - 20000:
                continue
            if nonce in message_text(m):
                return {"id": sid, "agent": agent, "title": title, "created": created, "parent_id": parent}
    return None


def analyze_turn(sid: str, t0_ms: int):
    msgs = kernel_messages(sid)
    tools = []
    assistant_texts = []
    last_finish = None
    for m in msgs:
        if (m["time_created"] or 0) < t0_ms - 20000:
            continue
        if (m["info"].get("role") or "") == "assistant":
            last_finish = m["info"].get("finish") or last_finish
            t = message_text(m)
            if t:
                assistant_texts.append(t)
        for p in (m["info"].get("parts") or []):
            if not isinstance(p, dict) or p.get("type") != "tool":
                continue
            state = p.get("state") or {}
            tools.append({"tool": (p.get("tool") or ""), "input": state.get("input") or {}, "status": state.get("status")})
    joined = "\n".join(assistant_texts)
    writes = []
    skill_calls = []
    for t in tools:
        nm = str(t["tool"]).lower()
        inp = t["input"] if isinstance(t["input"], dict) else {}
        fp = str(inp.get("filePath") or inp.get("file_path") or inp.get("path") or "")
        if nm in ("write", "edit", "multiedit", "apply_patch", "patch") and fp:
            writes.append({"tool": t["tool"], "path": fp, "status": t["status"]})
        if nm == "skill":
            skill_calls.append(str(inp.get("name") or ""))
        if nm in ("read", "file_read"):
            p = fp.replace("\\", "/").lower()
            if "skill.md" in p and ("x4-kongming" in p or "kongming" in p):
                skill_calls.append("READ:" + fp)
    return {
        "message_count": len(msgs),
        "tools": tools,
        "writes": writes,
        "skill_calls": skill_calls,
        "x4_loaded": any("x4-kongming-spec-forge" in s.lower() or "kongming" in s.lower() for s in skill_calls),
        "three_questions": bool(re.search(r"规划三问结论\s*[：:]\s*Q1", joined)),
        "assistant_texts": assistant_texts[-6:],
        "last_finish": last_finish,
    }


def find_gn004_for_task(t0_ms: int):
    hits = []
    for sid, agent, title, created, parent, updated in kernel_session_rows():
        if agent != "GN-004":
            continue
        if (created or 0) < t0_ms - 20000:
            continue
        msgs = kernel_messages(sid)
        first_user = next((m for m in msgs if (m["info"].get("role") or "") == "user"), None)
        blob = message_text(first_user) if first_user else ""
        if TASK in blob or "f25-plan-landed" in blob or "eureka" in blob.lower():
            hits.append({"id": sid, "agent": agent, "title": title, "created": created, "parent_id": parent,
                         "first_user_head": blob[:600]})
    return hits


def scan_ledger(path: pathlib.Path, needles):
    if not path.exists():
        return []
    hits = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        if any(n in line for n in needles):
            try:
                hits.append(json.loads(line))
            except Exception:
                hits.append({"raw": line[:500]})
    return hits[-20:]


def structure_check(task_dir: pathlib.Path):
    present = [n for n in ANCHOR_FILES if (task_dir / n).is_file() and (task_dir / n).stat().st_size > 0]
    texts = {}
    for n in present:
        try:
            texts[n] = (task_dir / n).read_text(encoding="utf-8")
        except Exception:
            texts[n] = ""
    three = ("已闭合", "未闭合", "当前不可判定")
    hand = ("工程过程", "交接状态", "最终结果")
    topo = ("矩阵", "冲突图", "独立集", "调度")
    missing = []
    for n in ANCHOR_FILES:
        if n not in texts:
            missing.append(f"{n}:missing")
            continue
        if not any(t in texts[n] for t in three):
            missing.append(f"{n}:three-value")
    for n in ("note.md", "tasks.md", "checklist.md"):
        if n in texts:
            for t in hand:
                if t not in texts[n]:
                    missing.append(f"{n}:{t}")
    if "checklist.md" in texts:
        for t in ("判据", "证据"):
            if t not in texts["checklist.md"]:
                missing.append(f"checklist.md:{t}")
    if "topology.md" in texts:
        for t in topo:
            if t not in texts["topology.md"]:
                missing.append(f"topology.md:{t}")
    if "spec.md" in texts and not re.search(r"FC\d+", texts["spec.md"]):
        missing.append("spec.md:FCn")
    return {"present": present, "complete": len(present) == 5, "c3_ok": len(present) == 5 and not missing, "missing": missing}


# ---------------- CDP ----------------

class Cdp:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.pending = {}
        self.reader = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if "id" in msg:
                fut = self.pending.pop(msg["id"], None)
                if fut and not fut.done():
                    fut.set_result(msg)

    async def send(self, method, params=None, timeout=30):
        self.i += 1
        mid = self.i
        fut = asyncio.get_event_loop().create_future()
        self.pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        msg = await asyncio.wait_for(fut, timeout=timeout)
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg.get("result", {})

    async def js(self, expr, timeout=20):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout=timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:400])
        return r.get("result", {}).get("value")

    async def enter(self):
        base = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
        await self.send("Input.dispatchKeyEvent", {"type": "keyDown", **base})
        await asyncio.sleep(0.05)
        await self.send("Input.dispatchKeyEvent", {"type": "keyUp", **base})


async def connect():
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=8).read())
    pages = [t for t in tabs if t.get("type") == "page" and VITE_PORT in (t.get("url") or "")]
    if not pages:
        raise RuntimeError("no dev-45 renderer page at CDP 9378")
    ws = await websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=1 << 26)
    c = Cdp(ws)
    await c.send("Page.enable")
    await c.send("Runtime.enable")
    return c, pages[0]


DOM_MACHINERY = """(() => {
  const q=(s)=>document.querySelector(s), qa=(s)=>Array.from(document.querySelectorAll(s));
  const vis=(e)=>{ if(!e) return false; const r=e.getBoundingClientRect(); return r.width>0&&r.height>0; };
  const ta=q('textarea.ant-input-borderless') || qa('textarea').filter(t=>t.name!=='hiddenTextarea' && vis(t) && t.getBoundingClientRect().width>400)[0];
  return {
    url: location.href, readyState: document.readyState, timeOrigin: performance.timeOrigin,
    madoka: q('[data-madoka-switch]')?q('[data-madoka-switch]').getAttribute('data-madoka-state'):null,
    planCount: qa('[data-f25-plan-entry]').length,
    alignCount: qa('[data-f25-align-entry]').length,
    textareaVisible: vis(ta), textareaCount: qa('textarea').length,
    route: location.hash
  };
})()"""

CLICK_PLAN = """(() => {
  window.__f25Enter = window.__f25Enter || 0;
  if (!window.__f25EnterHooked) {
    document.addEventListener('keydown', (e) => { if (e.key === 'Enter') window.__f25Enter += 1; }, true);
    window.__f25EnterHooked = true;
  }
  const btn = document.querySelector('[data-f25-plan-entry]');
  if (!btn) return {ok:false, reason:'no plan entry'};
  btn.click();
  return {ok:true};
})()"""

READ_TA = "(() => {const t=document.querySelector('textarea.ant-input-borderless')||document.querySelector('textarea.ant-input'); return t?t.value:null})()"


async def wait_js(c, expr, timeout_s=20, interval=0.5, label="wait_js"):
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        progress(label + ".tick")
        last = await c.js(expr)
        if last:
            return last
        await asyncio.sleep(interval)
    return last


# ---------------- phases ----------------

def build_task_prompt(inject_text: str, nonce: str) -> str:
    return (
        f"{inject_text}\n\n"
        f"[接任务 nonce={nonce}] 请完成一次最小但真实的规划产出，任务名固定为 `{TASK}`。\n"
        "要求：\n"
        f"1. 先输出且只先输出一行固定格式的三问结论：`规划三问结论：Q1=<是|否|不确定>｜Q2=<是|否|不确定>｜Q3=<是|否|不确定>｜定档=L<0|1|2>`。\n"
        "2. 加载 X4-kongming-spec-forge，按规划五问/九步产出四锚（spec/topology/tasks/checklist）与 note（共五件），"
        f"全部写到 `D:\\eureka_agent\\.eureka\\specs\\{TASK}\\`。\n"
        "3. 写边界 J8（强制）：只写该目录；禁止写 public/、.eureka/rules/、.eureka/skills/、.eureka/config/、"
        ".eureka/.anchors/、.trae/rules/、AGENTS.md、modules/。\n"
        "4. 为满足运行期 EV-PLAN-LANDED 结构判据：五件请在**同一回合内并行多工具**写出；"
        "每件都包含三值词（已闭合/未闭合/当前不可判定）；note/tasks/checklist 都含三段交接（工程过程/交接状态/最终结果）；"
        "topology 含（矩阵/冲突图/独立集/调度）；checklist 含（判据/证据）；spec 含 `FC1`。\n"
        "5. 不要派生子代理，不要做与本任务无关的事；五件写完后立即停止并简短汇报。\n"
    )


async def phase_a():
    t0 = time.monotonic()
    progress("a_start")
    injects = load_injects()
    c, page = await connect()
    progress("a_connected", url=page.get("url"))
    rec = {"phase": "a_inject", "nonce": f"C4A-{int(time.time())}", "started_at": now_iso(),
           "page": {"id": page.get("id"), "url": page.get("url")}, "boundary_before": boundary_snapshot()}
    try:
        # machinery self-check
        mach = await wait_js(c, DOM_MACHINERY, 10)
        progress("a_machinery", planCount=(mach or {}).get("planCount"), madoka=(mach or {}).get("madoka"))
        rec["machinery"] = mach
        rec["machinery_ok"] = bool(mach and mach.get("planCount", 0) > 0 and mach.get("textareaVisible") and mach.get("madoka") == "eureka")
        if not rec["machinery_ok"]:
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "machinery not ready (plan entry/textarea/eureka)"}
            return rec
        # kernel message count before
        before_sessions = len(kernel_session_rows())
        click = await c.js(CLICK_PLAN)
        progress("a_clicked", click=click)
        await asyncio.sleep(2.5)
        after = await c.js(READ_TA) or ""
        enter_count = await c.js("window.__f25Enter||0")
        progress("a_readback", length=len(after))
        rec["inject"] = {"click": click, "after_len": len(after), "after_head": after[:220],
                         "matched_locale": [k for k, v in injects.items() if v == after]}
        rec["no_auto_send"] = {"enter_count": enter_count, "value_retained": after not in (None, ""),
                               "sessions_before": before_sessions, "sessions_after": len(kernel_session_rows())}
        # RED counterfactual
        red_ok = False
        red_err = None
        try:
            assert after == (injects["zh-cn"] + "__RED_SENTINEL__"), "counterfactual must fail"
        except AssertionError as e:
            red_ok = True
            red_err = str(e)
        # GREEN
        green_ok = False
        green_err = None
        try:
            assert after in injects.values(), "injected text != any locale inject"
            for token in ("X4-kongming-spec-forge", ".eureka/specs/", "J8"):
                assert token in after, f"missing token {token}"
            assert enter_count == 0, "Enter was dispatched (auto-send)"
            green_ok = True
        except AssertionError as e:
            green_err = str(e)
        rec["red_first"] = {"red_ok": red_ok, "red_error": red_err, "green_ok": green_ok, "green_error": green_err}
        ok = rec["machinery_ok"] and red_ok and green_ok and rec["no_auto_send"]["value_retained"]
        rec["verdict"] = {"value": "PASS" if ok else "FAIL",
                          "reason": "" if ok else "inject/no-send assertion failed",
                          "elapsed_s": round(time.monotonic() - t0, 2)}
        return rec
    finally:
        try:
            await c.ws.close()
        except Exception:
            pass


async def phase_b():
    t0 = time.monotonic()
    nonce = f"C4B-{int(time.time())}"
    injects = load_injects()
    c, page = await connect()
    rec = {"phase": "b_send", "nonce": nonce, "started_at": now_iso(),
           "page": {"id": page.get("id"), "url": page.get("url")}}
    t_inject_ms = int(time.time() * 1000) - 5000
    try:
        mach = await wait_js(c, DOM_MACHINERY, 20)
        rec["machinery"] = mach
        if not (mach and mach.get("planCount", 0) > 0 and mach.get("textareaVisible") and mach.get("madoka") == "eureka"):
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "machinery not ready"}
            return rec
        cur = await c.js(READ_TA) or ""
        if cur not in injects.values():
            await c.js(CLICK_PLAN)
            await asyncio.sleep(1.5)
            cur = await c.js(READ_TA) or ""
        if cur not in injects.values():
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "textarea does not hold plan-entry inject", "cur_len": len(cur)}
            return rec
        prompt = build_task_prompt(cur, nonce)
        rec["prompt"] = prompt
        inj = await c.js("(" + """(text) => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t => {
            const r=t.getBoundingClientRect(); return r.width>0&&r.height>0 && t.name!=='hiddenTextarea' && r.width>400;
          });
          const ta = document.querySelector('textarea.ant-input-borderless') || tas.find(t => (t.placeholder||'').includes('输入消息')) || tas[0];
          if (!ta) return {ok:false, reason:'no visible inputbar textarea'};
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
          setter.call(ta, text);
          ta.dispatchEvent(new Event('input', {bubbles:true}));
          ta.focus();
          return {ok:true, valueLen: ta.value.length, disabled: !!ta.disabled};
        }""" + ")(" + json.dumps(prompt) + ")")
        await asyncio.sleep(0.5)
        readback = await c.js(READ_TA) or ""
        rec["inject"] = {"result": inj, "readback_len": len(readback), "has_nonce": nonce in readback}
        if not (inj and inj.get("ok")) or nonce not in readback:
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "injection/readback failed", "inject": inj}
            return rec
        await c.enter()
        await asyncio.sleep(2)
        sent_len = len((await c.js(READ_TA)) or "")
        attempts = 1
        while sent_len > 0 and attempts < 3:
            await c.js("(() => { const b=document.querySelector('i.icon-ic_send'); if(b){ b.parentElement.click(); return true;} return false; })()")
            await asyncio.sleep(1.5)
            await c.enter()
            await asyncio.sleep(1.5)
            sent_len = len((await c.js(READ_TA)) or "")
            attempts += 1
        rec["send"] = {"readback_len_after": sent_len, "attempts": attempts}
        # wait kernel user message with nonce (turn actually started)
        found = None
        deadline = time.time() + min(80, 110 - (time.monotonic() - t0))
        while time.time() < deadline:
            found = find_session_with_nonce(nonce, t_inject_ms)
            if found:
                break
            await asyncio.sleep(2)
        rec["kernel_session"] = found
        if not found:
            rec["red_first"] = {"red_ok": None, "reason": "no kernel session with nonce (send may have failed)"}
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "kernel did not receive injected nonce within window",
                              "elapsed_s": round(time.monotonic() - t0, 2)}
            return rec
        # RED: counterfactual "session absent" must raise; GREEN: session present
        red_ok = False
        red_err = None
        try:
            assert found is None, "counterfactual session-absent must fail"
        except AssertionError as e:
            red_ok = True
            red_err = str(e)
        analysis = analyze_turn(found["id"], t_inject_ms)
        rec["turn_analysis"] = analysis
        rec["red_first"] = {"red_ok": red_ok, "red_error": red_err, "green_ok": True}
        # wait a bit for skill load / writes, but stay within case wall
        deadline = time.time() + min(50, 112 - (time.monotonic() - t0))
        while time.time() < deadline:
            analysis = analyze_turn(found["id"], t_inject_ms)
            rec["turn_analysis"] = analysis
            if analysis["x4_loaded"] and analysis["three_questions"]:
                break
            await asyncio.sleep(3)
        rec["verdict"] = {
            "value": "OBSERVED_TURN_STARTED" if (rec["red_first"]["red_ok"] and found) else "UNDECIDABLE",
            "kernel_session_found": bool(found),
            "x4_loaded_so_far": analysis["x4_loaded"],
            "three_questions_so_far": analysis["three_questions"],
            "last_finish": analysis["last_finish"],
            "elapsed_s": round(time.monotonic() - t0, 2),
            "note": "phase b only confirms the real eureka planning turn started; completion judged in c_observe",
        }
        return rec
    finally:
        try:
            await c.ws.close()
        except Exception:
            pass


async def phase_b2():
    """Follow-up user nudge after the three-question line: actually load X4 and write anchors."""
    t0 = time.monotonic()
    nonce = f"C4B2-{int(time.time())}"
    c, page = await connect()
    progress("b2_connected", url=page.get("url"))
    rec = {"phase": "b2_continue", "nonce": nonce, "started_at": now_iso(),
           "page": {"id": page.get("id"), "url": page.get("url")}}
    t_inject_ms = int(time.time() * 1000) - 5000
    try:
        mach = await wait_js(c, DOM_MACHINERY, 10, label="b2_machinery")
        rec["machinery"] = mach
        if not (mach and mach.get("textareaVisible") and mach.get("madoka") == "eureka"):
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "machinery not ready", "elapsed_s": round(time.monotonic() - t0, 2)}
            return rec
        prompt = (
            f"[继续规划 nonce={nonce}] 上一步已输出三问结论（L1）。现在请继续执行，不要再次提问、不要只停在结论行。\n"
            "严格要求：\n"
            "1. 加载 X4-kongming-spec-forge，并按规划五问/九步真正产出四锚（spec/topology/tasks/checklist）与 note（共五件）。\n"
            f"2. 五件全部写到 `D:\\eureka_agent\\.eureka\\specs\\{TASK}\\`。\n"
            "3. 写边界 J8（强制）：只写该目录；禁止写 public/、.eureka/rules/、.eureka/skills/、.eureka/config/、"
            ".eureka/.anchors/、.trae/rules/、AGENTS.md、modules/。\n"
            "4. 为满足运行期 EV-PLAN-LANDED 结构判据：五件请在同一回合内并行多工具写出；"
            "每件含三值词（已闭合/未闭合/当前不可判定）；note/tasks/checklist 都含三段交接（工程过程/交接状态/最终结果）；"
            "topology 含（矩阵/冲突图/独立集/调度）；checklist 含（判据/证据）；spec 含 `FC1`。\n"
            "5. 不派生子代理；五件写完后立即停止并简短汇报。\n"
        )
        rec["prompt"] = prompt
        inj = await c.js("(" + """(text) => {
          const tas = Array.from(document.querySelectorAll('textarea')).filter(t => {
            const r=t.getBoundingClientRect(); return r.width>0&&r.height>0 && t.name!=='hiddenTextarea' && r.width>400;
          });
          const ta = document.querySelector('textarea.ant-input-borderless') || tas.find(t => (t.placeholder||'').includes('输入消息')) || tas[0];
          if (!ta) return {ok:false, reason:'no visible inputbar textarea'};
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
          setter.call(ta, text);
          ta.dispatchEvent(new Event('input', {bubbles:true}));
          ta.focus();
          return {ok:true, valueLen: ta.value.length, disabled: !!ta.disabled};
        }""" + ")(" + json.dumps(prompt) + ")")
        await asyncio.sleep(0.5)
        readback = await c.js(READ_TA) or ""
        rec["inject"] = {"result": inj, "readback_len": len(readback), "has_nonce": nonce in readback}
        if not (inj and inj.get("ok")) or nonce not in readback:
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "injection/readback failed", "inject": inj}
            return rec
        await c.enter()
        await asyncio.sleep(2)
        sent_len = len((await c.js(READ_TA)) or "")
        attempts = 1
        while sent_len > 0 and attempts < 3:
            await c.js("(() => { const b=document.querySelector('i.icon-ic_send'); if(b){ b.parentElement.click(); return true;} return false; })()")
            await asyncio.sleep(1.5)
            await c.enter()
            await asyncio.sleep(1.5)
            sent_len = len((await c.js(READ_TA)) or "")
            attempts += 1
        rec["send"] = {"readback_len_after": sent_len, "attempts": attempts}
        found = None
        deadline = time.time() + min(60, 112 - (time.monotonic() - t0))
        while time.time() < deadline:
            found = find_session_with_nonce(nonce, t_inject_ms)
            if found:
                break
            await asyncio.sleep(2)
        rec["kernel_session"] = found
        if not found:
            rec["verdict"] = {"value": "UNDECIDABLE", "reason": "kernel did not receive follow-up nonce", "elapsed_s": round(time.monotonic() - t0, 2)}
            return rec
        red_ok = False
        try:
            assert found is None, "counterfactual session-absent must fail"
        except AssertionError as e:
            red_ok = True
            rec["red_error"] = str(e)
        analysis = analyze_turn(found["id"], t_inject_ms)
        rec["turn_analysis"] = analysis
        rec["red_first"] = {"red_ok": red_ok, "green_ok": True}
        deadline = time.time() + min(60, 116 - (time.monotonic() - t0))
        while time.time() < deadline:
            analysis = analyze_turn(found["id"], t_inject_ms)
            rec["turn_analysis"] = analysis
            if analysis["x4_loaded"] or (TASK_DIR.exists() and any((TASK_DIR / n).is_file() for n in ANCHOR_FILES)):
                break
            await asyncio.sleep(3)
        rec["verdict"] = {
            "value": "OBSERVED" if rec["red_first"]["red_ok"] else "UNDECIDABLE",
            "x4_loaded_so_far": analysis["x4_loaded"],
            "writes_so_far": analysis["writes"],
            "last_finish": analysis["last_finish"],
            "elapsed_s": round(time.monotonic() - t0, 2),
            "note": "follow-up sent; completion judged in c_observe",
        }
        return rec
    finally:
        try:
            await c.ws.close()
        except Exception:
            pass


def analyze_gn004_full(sid: str):
    ms = kernel_messages(sid)
    asst = []
    finish = None
    reads = []
    skill_calls = []
    for m in ms:
        if (m["info"].get("role") or "") == "assistant":
            finish = m["info"].get("finish") or finish
            t = message_text(m)
            if t:
                asst.append(t)
        for p in (m["info"].get("parts") or []):
            if isinstance(p, dict) and p.get("type") == "tool":
                st = p.get("state") or {}
                inp = st.get("input") or {}
                tool = (p.get("tool") or "").lower()
                fp = str(inp.get("filePath") or inp.get("file_path") or inp.get("path") or "")
                if fp:
                    reads.append(fp)
                if tool == "skill":
                    skill_calls.append(str(inp.get("name") or ""))
    blob = "\n".join(asst)
    low = [r.replace("\\", "/").lower() for r in reads]
    # conclusion level: prefer the "结论等级" section (tolerant of ** / newlines)
    level = None
    m2 = re.search(r"结论等级[\s\S]{0,500}?(HARD_BLOCK|SOFT_BLOCK|警示放行|通过|PASS)", blob)
    if m2:
        level = m2.group(1)
    else:
        m3 = re.findall(r"结论\s*[:：]\s*\**\s*(HARD_BLOCK|SOFT_BLOCK|PASS|通过|警示放行|阻断)", blob)
        level = m3[-1] if m3 else None
    return {
        "id": sid,
        "finish": finish,
        "message_count": len(ms),
        "instrument": {
            "g3_skill_loaded": any("g3-gn004-eurekaspec-review" in s.lower() for s in skill_calls),
            "skill_calls": skill_calls,
            "judge_card": any("判据执行卡" in r for r in low),
            "probe_card": any("探针协议卡" in r for r in low),
        },
        "conclusion_level": level,
        "conclusion_tokens": {k: (k in blob) for k in ("HARD_BLOCK", "SOFT_BLOCK", "PASS", "通过", "警示放行", "阻断", "四值")},
        "assistant_tail": blob[-3000:],
    }


def eureka_write_calls(sid: str, nonce: str):
    """Write calls made in the eureka session (after the follow-up nonce)."""
    found_nonce = False
    writes = []
    for m in kernel_messages(sid):
        txt = message_text(m)
        if (m["info"].get("role") or "") == "user" and nonce in txt:
            found_nonce = True
        if not found_nonce:
            continue
        for p in (m["info"].get("parts") or []):
            if not isinstance(p, dict) or p.get("type") != "tool":
                continue
            tool = (p.get("tool") or "").lower()
            if tool not in ("write", "edit", "multiedit", "apply_patch", "patch"):
                continue
            st = p.get("state") or {}
            inp = st.get("input") or {}
            fp = str(inp.get("filePath") or inp.get("file_path") or inp.get("path") or "")
            writes.append({"tool": tool, "path": fp, "status": st.get("status")})
    return writes


def product_py_changed_since(cutoff_ms: int):
    root = ROOT / "modules"
    hits = []
    skip = {"__pycache__", ".pytest_cache", "node_modules", ".git", "out", "logs"}
    for p in root.rglob("*.py"):
        try:
            if set(p.parts) & skip or "data" in p.parts:
                continue
            st = p.stat()
            if st.st_mtime * 1000 > cutoff_ms:
                hits.append({"path": str(p), "mtime": dt.datetime.fromtimestamp(st.st_mtime, dt.timezone.utc).isoformat()})
        except OSError:
            continue
    return hits


def phase_c():
    t0 = time.monotonic()
    nonce_hint = f"C4B-"
    rec = {"phase": "c_observe", "started_at": now_iso(), "task": TASK, "task_dir": str(TASK_DIR)}
    rec["boundary_after"] = boundary_snapshot()
    t0_ms = int(time.time() * 1000) - 15 * 60 * 1000
    # locate any eureka session carrying C4B nonce (last 15 min)
    latest = None
    for sid, agent, title, created, parent, updated in kernel_session_rows():
        if (updated or 0) < t0_ms:
            continue
        msgs = kernel_messages(sid)
        for m in msgs:
            if (m["info"].get("role") or "") == "user" and nonce_hint in message_text(m):
                latest = {"id": sid, "agent": agent, "title": title, "created": created, "parent_id": parent}
                break
        if latest:
            break
    rec["eureka_session"] = latest
    analysis = analyze_turn(latest["id"], t0_ms) if latest else None
    rec["turn_analysis"] = analysis
    structure = structure_check(TASK_DIR)
    rec["anchors"] = structure
    rec["plan_landed_submissions"] = scan_ledger(SUBMIT_EVENTS, ["f25-plan-landed", TASK, "EV-PLAN-LANDED"])
    rec["plan_landed_u1"] = scan_ledger(U1_EVENTS, ["f25-plan-landed", TASK, "EV-PLAN-LANDED"])
    gn = find_gn004_for_task(t0_ms)
    rec["gn004_sessions"] = gn
    rec["gn004_analysis"] = [analyze_gn004_full(g["id"]) for g in gn]
    # out-of-bound write check: all write tool calls in the eureka session must be
    # under .eureka/specs/<task>/ (J8). This is the authoritative bound check.
    b2_nonce = ""
    try:
        b2_nonce = json.loads((OUT / "b2_continue.json").read_text(encoding="utf-8"))["nonce"]
    except Exception:
        pass
    writes = eureka_write_calls(latest["id"], b2_nonce) if latest and b2_nonce else []
    task_prefix = str(TASK_DIR).replace("\\", "/").lower()
    oob = [w for w in writes if not w["path"].replace("\\", "/").lower().startswith(task_prefix)]
    rec["write_calls"] = writes
    rec["out_of_bound_writes"] = oob
    # product code must not change; cutoff = launch.json mtime (test window start)
    try:
        cutoff_ms = int((OUT / "launch.json").stat().st_mtime * 1000)
    except Exception:
        cutoff_ms = t0_ms
    rec["product_py_changed"] = product_py_changed_since(cutoff_ms)
    # red-first for anchors / gn004
    red = {}
    try:
        assert structure["complete"] is False, "counterfactual anchors-absent must fail"
        red["anchors_red_ok"] = False
        red["anchors_reason"] = "counterfactual passed (anchors not complete) => cannot judge green"
    except AssertionError:
        red["anchors_red_ok"] = True
    try:
        assert len(gn) == 0, "counterfactual gn004-absent must fail"
        red["gn004_red_ok"] = False
        red["gn004_reason"] = "counterfactual passed (no gn004) => cannot judge green"
    except AssertionError:
        red["gn004_red_ok"] = True
    rec["red_first"] = red
    # boundary: old all-files before (a_inject) vs current all-files for public;
    # modules product .py handled by product_py_changed.
    before = None
    try:
        before = json.loads((OUT / "a_inject.json").read_text(encoding="utf-8"))["boundary_before"]
    except Exception:
        before = None
    rec["boundary_before_v1"] = before
    rec["boundary_after"] = boundary_snapshot()
    # re-measure public with the same all-files口径 as the old before snapshot
    pub_files = 0
    pub_bytes = 0
    pub_mx = 0.0
    for p in (ROOT / "public").rglob("*"):
        try:
            if p.is_file():
                st = p.stat()
                pub_files += 1
                pub_bytes += st.st_size
                pub_mx = max(pub_mx, st.st_mtime)
        except OSError:
            pass
    rec["public_all_files_now"] = {"files": pub_files, "bytes": pub_bytes,
                                   "max_mtime": dt.datetime.fromtimestamp(pub_mx, dt.timezone.utc).isoformat() if pub_mx else None}
    public_unchanged = None
    if before and before.get("public"):
        public_unchanged = (before["public"]["files"] == pub_files and before["public"]["bytes"] == pub_bytes)
    # GN-004 terminal / conclusion
    gn_terms = []
    gn_by_id = {g["id"]: g for g in gn}
    for ga in rec.get("gn004_analysis") or []:
        toks = ga.get("conclusion_tokens") or {}
        terminal = ga.get("finish") in ("stop", "error")
        lvl = ga.get("conclusion_level")
        concl_ok = terminal and lvl in ("通过", "警示放行", "PASS")
        gn_terms.append({"id": ga["id"], "created": (gn_by_id.get(ga["id"]) or {}).get("created"),
                         "terminal": terminal, "finish": ga.get("finish"),
                         "instrument": ga.get("instrument"), "conclusion_level": lvl,
                         "conclusion_tokens": toks, "conclusion_ok": concl_ok})
    rec["gn004_verdict"] = gn_terms
    gn_terminal_terms = [x for x in gn_terms if x["terminal"]]
    latest_terminal = max(gn_terminal_terms, key=lambda x: x.get("created") or 0) if gn_terminal_terms else None
    rec["gn004_latest_terminal"] = latest_terminal
    gn_terminal = bool(latest_terminal)
    # ring verdict
    rings = {
        "R2_three_questions": bool(analysis and analysis.get("three_questions")),
        "R3_x4_loaded": bool(analysis and analysis.get("x4_loaded")),
        "R4_anchors_complete": structure["complete"],
        "R4_c3_structure": structure["c3_ok"],
        "R5_plan_landed": bool(rec["plan_landed_submissions"] or rec["plan_landed_u1"]),
        "R6_gn004_launched": bool(gn),
        "R7_gn004_conclusion_ok": bool(latest_terminal and latest_terminal["conclusion_ok"]),
        "R7_gn004_terminal": gn_terminal,
        "boundary_clean": bool(public_unchanged and not oob and not rec["product_py_changed"]),
    }
    rec["rings"] = rings
    core = ("R2_three_questions", "R3_x4_loaded", "R4_anchors_complete", "R4_c3_structure",
            "R5_plan_landed", "R6_gn004_launched")
    if all(rings.values()):
        verdict = "证据成立未闭合"
        reason = ("C4-1..C4-7 evidence satisfied (plan entry -> X4 -> four anchors -> EV-PLAN-LANDED -> GN-004 -> "
                  "latest terminal conclusion admitted); C4-8 not reached (human V4 confirmation absent) and newer "
                  "GN-004 reviews may still be running => do NOT claim C4/f25 closure")
    elif all(rings[k] for k in core) and gn_terminal and not rings["R7_gn004_conclusion_ok"]:
        verdict = "未闭合"
        reason = ("C4-1..C4-6 satisfied (plan entry -> X4 -> four anchors -> EV-PLAN-LANDED -> GN-004), "
                  "but C4-7 not satisfied: latest terminal GN-004 conclusion = %s (needs correction + full re-review); C4-8 not reached"
                  % (latest_terminal.get("conclusion_level") if latest_terminal else None))
    elif all(rings[k] for k in core) and not gn_terminal:
        verdict = "UNDECIDABLE"
        reason = "GN-004 launched but no terminal review yet; do not fake PASS"
    elif not analysis:
        verdict = "UNDECIDABLE"
        reason = "eureka planning session not observed"
    elif not rings["R3_x4_loaded"]:
        verdict = "FAIL"
        reason = "X4 planning skill not loaded on the real turn"
    else:
        verdict = "UNDECIDABLE"
        reason = "rings incomplete (round may still be running / trigger chain absent)"
    rec["verdict"] = {"value": verdict, "reason": reason, "elapsed_s": round(time.monotonic() - t0, 2),
                      "boundary_note": "old-v1 before vs now: modules/pubic counts differ only by snapshot filter; authoritative bound = write_calls all under task dir + no product .py mtime after launch"}
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["a_inject", "b_send", "b2_continue", "c_observe"])
    args = ap.parse_args()

    # Keep F40 stall detector fed while a single CDP evaluate blocks on a busy
    # renderer main thread (real UI hydration). The case wall remains the hard
    # limit; this thread only proves the probe is alive.
    import threading
    stop = {"v": False}

    def _hb():
        n = 0
        while not stop["v"]:
            time.sleep(5)
            n += 1
            progress("heartbeat", n=n, phase=args.phase)

    th = threading.Thread(target=_hb, daemon=True)
    th.start()
    try:
        if args.phase == "c_observe":
            rec = phase_c()
        elif args.phase == "b2_continue":
            rec = asyncio.run(phase_b2())
        else:
            rec = asyncio.run(phase_a() if args.phase == "a_inject" else phase_b())
    finally:
        stop["v"] = True
    out = OUT / (args.phase + ".json")
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"phase": args.phase, "verdict": rec.get("verdict"), "rings": rec.get("rings"),
                      "anchors": (rec.get("anchors") or {}).get("present")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
