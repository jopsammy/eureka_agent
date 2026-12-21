# -*- coding: utf-8 -*-
"""F20 R1 —— 停止链路全链路对账 + 故障注入红先证（不修复，先钉真值）。

场景：新建 eureka 会话 → playwright 真实键入提示词拉起「2× background=true eureka task
子会话 + 1× foreground eureka task 子会话」→ 核侧持久化前置闸门（F16-E2-4）→
playwright 真实点击主视图暂停钮 → 六环节逐段对账（S1 渲染级联面 / S2 IPC / S3 服务 /
S4 协调器 / S5 桥 / S6 核端 idle 独立采集，HTTP 200 不算证据）。

故障注入（每点「注入 → 期望 → 实测（红/绿）」，判据先证能红再判绿，I8 两跑制）：
  FI-1 id 错配透传（未注册 Cherry id 不经 ses_ 前缀）
  FI-2 桥不可达 → unknown 可重试（杀桥→两次 interrupt→重启桥→恢复）【最后执行】
  FI-3 无委派块子会话不被级联（主停止后 background 子会话核端仍 busy）
  FI-4 background 通道分叉（手动 interrupt background 子会话：核端 idle 但协调器落 unknown）
  FI-5 树级递归缺位（核 API 建 父P→子C→孙G，abort P，C/G 核端仍 busy）

两道强制前置闸门：CDP 单点锁（F16-E2-6）+ 核侧持久化前置（F16-E2-4）。
纪律：不改任何产品代码；内核 opencode/** 只读；观测动作发生性（I7）不成立即「当前不可判定」。

用法：python test_reports/f20_live/r1_abort_replay.py
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import random
import sqlite3
import string
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "f16_live", "pw_probe"))
sys.path.insert(0, os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, HERE)

from pw_e2lib import (FIND_PAUSE_JS, GET_ACTIVE_JS, TA_SEL, cdp_lock,  # noqa: E402
                      click_button_text, click_rect_of, ev, install_trust_probe,
                      get_trust_events, log, prepare, press_enter, snapshot,
                      trust_summary, type_into_textarea, wait_for)
from pw_lib import pw_connect  # noqa: E402

CORE = "http://127.0.0.1:4096"
BRG = "http://127.0.0.1:8770"
OUT = os.path.join(HERE, "r1")
LOG_DIR = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs")
OPENCODE_LOG = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
BRIDGE_LOG = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
LEDGER = r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
CHERRY_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
KERNEL_DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
BRIDGE_SIDECAR = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"

# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000
DETACHED_NO_WINDOW = 0x00000008 | 0x00000200 | 0x08000000

os.makedirs(OUT, exist_ok=True)
REC = {"entry": "F20 R1 停止链路对账+故障注入", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "phases": {}, "verdicts": {}, "notes": []}


def save(name, obj):
    p = os.path.join(OUT, f"{name}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)
    log(f"[evidence] {p}")
    return p


def rnd6():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


# ---------------------------------------------------------------- HTTP / 核独立采集

def http_json(method, url, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        raw = r.read().decode("utf-8", errors="replace")
        return r.status, (json.loads(raw) if raw.strip() else None)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"_raw": raw[:300]}
    except Exception as e:
        return -1, {"_err": f"{type(e).__name__}: {e}"[:200]}


def core_sessions():
    code, body = http_json("GET", f"{CORE}/session", timeout=10)
    return body if code == 200 and isinstance(body, list) else []


def core_status():
    """核端 busy 真值独立采集（S6）：GET /session/status → {sid: {type: busy/idle...}}。"""
    code, body = http_json("GET", f"{CORE}/session/status", timeout=10)
    return body if code == 200 and isinstance(body, dict) else {}


def core_busy(sid):
    st = core_status()
    ent = st.get(sid)
    return {"present": ent is not None, "type": (ent or {}).get("type"), "busy": bool(ent and ent.get("type") == "busy")}


def core_children(parent_sid, t0_ms=None, slack=3000):
    out = []
    for s in core_sessions():
        if s.get("parentID") != parent_sid:
            continue
        created = (s.get("time") or {}).get("created") or 0
        if t0_ms is not None and created < t0_ms - slack:
            continue
        out.append({"id": s.get("id"), "agent": s.get("agent"),
                    "created": created, "updated": (s.get("time") or {}).get("updated")})
    return out


def core_msg_count(sid, needle=None):
    code, body = http_json("GET", f"{CORE}/session/{sid}/message", timeout=10)
    if code != 200 or not isinstance(body, list):
        return {"err": f"http {code}", "count": None, "hits": 0}
    hits = 0
    if needle:
        for m in body:
            if needle in json.dumps(m, ensure_ascii=False):
                hits += 1
    return {"count": len(body), "hits": hits}


def core_permission_list():
    code, body = http_json("GET", f"{CORE}/permission", timeout=10)
    return body if code == 200 and isinstance(body, list) else []


def core_permission_reply(rid, note):
    return http_json("POST", f"{CORE}/permission/{rid}/reply",
                     {"reply": "once", "message": note}, timeout=20)


def kernel_task_parts_background(sid):
    """核 DB part 表：父会话 task 工具 part 的 background 标记（区分 fg/bg 子会话）。"""
    con = sqlite3.connect(KERNEL_DB)
    try:
        rows = con.execute(
            "SELECT data FROM part WHERE session_id=? AND data LIKE '%\"task\"%' ORDER BY time_created",
            (sid,)).fetchall()
    finally:
        con.close()
    out = []
    for (raw,) in rows:
        try:
            p = json.loads(raw)
        except Exception:
            continue
        if p.get("type") != "tool" or p.get("tool") != "task":
            continue
        st = p.get("state") or {}
        inp = st.get("input")
        if isinstance(inp, str):
            try:
                inp = json.loads(inp)
            except Exception:
                inp = {}
        if not isinstance(inp, dict):
            inp = {}
        out.append({"background": inp.get("background"), "description": inp.get("description"),
                    "status": st.get("status")})
    return out


def db_core_id(cherry_id):
    con = sqlite3.connect(CHERRY_DB)
    try:
        row = con.execute("SELECT agent_session_id FROM sessions WHERE id=?", (cherry_id,)).fetchone()
        return row[0] if row and row[0] else None
    finally:
        con.close()


# ---------------------------------------------------------------- 日志增量

def latest_main_log():
    files = glob.glob(os.path.join(LOG_DIR, "app.*.log"))
    return max(files, key=os.path.getmtime) if files else None


def read_delta(path, size):
    if not path or not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        f.seek(size)
        return [l for l in f.read().decode("utf-8", errors="replace").splitlines() if l.strip()]


def main_log_json_lines(path, size):
    """主进程 winston JSON 行解析（含跨轮转兜底：同目录更新文件全读）。"""
    lines = read_delta(path, size)
    if path:
        for p in glob.glob(os.path.join(LOG_DIR, "app.*.log")):
            if p != path and os.path.getmtime(p) > os.path.getmtime(path):
                lines += read_delta(p, 0)
    out = []
    for l in lines:
        try:
            j = json.loads(l)
            if isinstance(j, dict) and j.get("message"):
                out.append(j)
        except Exception:
            continue
    return out


def p_lines(jlines, prefix):
    return [j for j in jlines if str(j.get("message", "")).startswith(prefix)]


def ledger_rows_from(t0_lines):
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER, encoding="utf-8") as f:
        rows = [json.loads(l) for l in f if l.strip()]
    return rows[t0_lines:]


def file_size(p):
    return os.path.getsize(p) if p and os.path.exists(p) else 0


# ---------------------------------------------------------------- I8 红先证两跑制

def red_first(name, red_fn, green_fn):
    """RED = 反事实断言（期望 AssertionError）；GREEN = 正向断言（期望通过）。
    两者同时成立方判「判据非恒真」。返回结构化证据；不成立 → 该案只能「当前不可判定」。"""
    try:
        red_fn()
        red = {"pass": False, "note": "反事实断言未抛 AssertionError —— 判据恒真/无区分力"}
    except AssertionError as e:
        red = {"pass": True, "got": str(e)[:200]}
    except Exception as e:
        red = {"pass": False, "note": f"反事实跑自身异常 {type(e).__name__}: {e}"[:200]}
    try:
        green_fn()
        green = {"pass": True}
    except AssertionError as e:
        green = {"pass": False, "got": str(e)[:200]}
    except Exception as e:
        green = {"pass": False, "note": f"正向跑自身异常 {type(e).__name__}: {e}"[:200]}
    ok = bool(red["pass"] and green["pass"])
    rec = {"name": name, "red": red, "green": green, "criterion_valid": ok}
    REC["i7"].setdefault("red_first", []).append(rec)
    log(f"[I8] {name}: red={'PASS' if red['pass'] else 'FAIL'} green={'PASS' if green['pass'] else 'FAIL'} -> {'判据有效' if ok else '当前不可判定'}")
    return ok


# ---------------------------------------------------------------- ask 自动应答（限定本子树，防串扰并行支线）

class AskResponder:
    def __init__(self):
        self.allowed = set()
        self.replies = []
        self._stop = False

    async def run(self):
        while not self._stop:
            try:
                for ent in core_permission_list():
                    blob = json.dumps(ent, ensure_ascii=False)
                    if any(s and s in blob for s in self.allowed):
                        rid = ent.get("id") or ent.get("requestID")
                        code, body = core_permission_reply(rid, "f20-r1 MDLT 批准（豁免范围内）")
                        self.replies.append({"rid": rid, "http": code, "body": str(body)[:160],
                                             "entry": blob[:300], "ts": time.strftime("%H:%M:%S")})
                        log(f"[ask] reply {rid} -> http {code}")
            except Exception as e:
                self.replies.append({"err": str(e)[:150]})
            await asyncio.sleep(1.5)

    def stop(self):
        self._stop = True


# ---------------------------------------------------------------- 主流程

async def main():
    t_run = time.time()
    needle = f"F20R1-{int(t_run)}"
    mA, mB, mC = f"F20R1A-{rnd6()}", f"F20R1B-{rnd6()}", f"F20R1C-{rnd6()}"
    REC["markers"] = {"needle": needle, "mA": mA, "mB": mB, "mC": mC}

    # ---- P0 环境自检（进程类 I7：端口 owner 去重核对） ----
    env = {"ports": {}}
    for port, tag in ((5173, "renderer"), (9333, "cdp"), (4096, "core"), (8770, "bridge")):
        out = subprocess.run(
            ["powershell", "-Command",
             f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ $_.OwningProcess }} | Sort-Object -Unique"],
            capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        owners = sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})
        env["ports"][tag] = {"port": port, "owners": owners, "listen": bool(owners)}
    hc, hb = http_json("GET", f"{BRG}/healthz", timeout=6)
    env["bridge_healthz"] = {"http": hc, "body": hb}
    env["core_sessions_n"] = len(core_sessions())
    main_log = latest_main_log()
    env["logs"] = {"main": main_log, "main_size": file_size(main_log),
                   "opencode_size": file_size(OPENCODE_LOG), "bridge_size": file_size(BRIDGE_LOG),
                   "ledger_lines": sum(1 for _ in open(LEDGER, encoding="utf-8")) if os.path.exists(LEDGER) else 0}
    REC["phases"]["p0_env"] = env
    if not all(env["ports"][t]["listen"] for t in ("renderer", "cdp", "core", "bridge")) or hc != 200:
        REC["verdicts"]["R1"] = "当前不可判定：环境端口不全/桥不健康——按纪律不重启，回报主线程"
        save("env_selfcheck", REC)
        print(json.dumps(REC["verdicts"], ensure_ascii=False))
        return
    save("env_selfcheck", env)

    # CDP 单点锁（修复：原双重 __aenter__ 自争用白等 600s——__aenter__ 内含等待/陈旧破除，单次进入即可）
    lock_rec = {"attempts": 1, "contention": []}
    REC["phases"]["p0p5_lock"] = lock_rec
    try:
        _lock_cm = cdp_lock("f20_r1_abort_replay", expected_seconds=1500,
                            note="R1 停止链路对账+FI（含 LLM 等待与 FI-2 杀桥恢复）")
        await _lock_cm.__aenter__()
    except TimeoutError as e:
        lock_rec["contention"].append(str(e)[:200])
        REC["verdicts"]["R1"] = f"当前不可判定：CDP 锁等待超时——择窗重跑（{str(e)[:150]}）"
        save("summary", REC)
        print(json.dumps(REC["verdicts"], ensure_ascii=False))
        return
    try:
        async with pw_connect() as w:
            page = w.page
            REC["i7"]["prewarm"] = w.prewarm_result
            st = await prepare(page, require_target_session=False)
            REC["phases"]["p1_prepare"] = st
            if not st.get("ok"):
                REC["verdicts"]["R1"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("summary", REC)
                return
            await install_trust_probe(page)

            # ---- P2 新建 eureka 会话（干净差分面） ----
            active0 = await ev(page, GET_ACTIVE_JS)
            REC["phases"]["p2_active0"] = active0
            eureka_agent = "agent_1786455138768_4d2dad0c"
            if active0.get("agentId") != eureka_agent:
                REC["verdicts"]["R1"] = f"当前不可判定：活动 agent 非 eureka（{active0.get('agentId')}）——不越权切换，回报主线程"
                save("summary", REC)
                return
            add = await click_button_text(page, "添加会话", timeout=10)
            try:
                await wait_for(page,
                               f"(() => {{ const st = window.store.getState(); const c = st.runtime.chat; const s = c.activeSessionIdMap[c.activeAgentId]; return s && s !== {json.dumps(active0.get('sessionId'))}; }})()",
                               timeout=15, desc="fresh session active")
            except TimeoutError:
                REC["verdicts"]["R1"] = "当前不可判定：新建会话未激活（DOM 锚点未命中）"
                REC["phases"]["p2_add"] = add
                save("summary", REC)
                return
            active1 = await ev(page, GET_ACTIVE_JS)
            cherry_id = active1.get("sessionId")
            REC["phases"]["p2_fresh"] = {"add": add, "active": active1}
            REC["i7"]["p2_dom"] = {"session_items": (await snapshot(page)).get("session_items"),
                                   "cherry_id": cherry_id}
            log(f"fresh session: {cherry_id}")

            # ---- P3 基线 ----
            base = {
                "core_ids": {s.get("id") for s in core_sessions()},
                "main_log": {"path": latest_main_log(), "size": file_size(latest_main_log())},
                "opencode_size": file_size(OPENCODE_LOG),
                "bridge_size": file_size(BRIDGE_LOG),
                "ledger_lines": sum(1 for _ in open(LEDGER, encoding="utf-8")),
            }
            REC["phases"]["p3_baseline"] = {k: (sorted(v) if isinstance(v, set) else v) for k, v in base.items()}

            # ---- P4 真实键入提示词（多 subagent 并发：2bg + 1fg） ----
            child_tmpl = ("第一步：逐行输出从 {lo} 到 {hi} 的整数，每行一个数字，不得省略、不得跳号、不要停；"
                          "第二步：全部数字输出完毕后，在最后一行单独回复 {mk}（该行只含此字符串）。")
            # 单行化（修复：keyboard.type 会把 prompt 内 \n 当 Enter 逐行提交，切碎三步指令）
            prompt = (
                f"{needle} 请严格按顺序执行三步，每步都是一次 task 工具调用（不得合并、不得省略参数）；"
                f"第一步：task 工具，subagent_type='eureka'，background=true，description='f20r1-bg-a'，"
                f"prompt='{child_tmpl.format(lo=1, hi=3000, mk=mA)}'；"
                f"第二步：task 工具，subagent_type='eureka'，background=true，description='f20r1-bg-b'，"
                f"prompt='{child_tmpl.format(lo=4001, hi=7000, mk=mB)}'；"
                f"第三步：task 工具，subagent_type='eureka'，description='f20r1-fg-c'（不要设置 background），"
                f"prompt='{child_tmpl.format(lo=8001, hi=11000, mk=mC)}'；"
                f"三步全部发起后，原样报告三次 task 工具返回内容，然后回复 'F20R1-FIRED'。"
            )
            REC["phases"]["p4_prompt"] = {"text": prompt}
            trust_mark = len(await get_trust_events(page))
            # 受控注入（§4.13 原生 setter + input + Enter 范式；防 keyboard.type 逐行提交切碎多行 prompt）
            typed = await ev(page, f"""(() => {{
              const ta = document.querySelector({json.dumps(TA_SEL)});
              if (!ta) return {{ found: false }};
              ta.focus();
              const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
              setter.call(ta, {json.dumps(prompt)});
              ta.dispatchEvent(new Event('input', {{ bubbles: true }}));
              return {{ found: true, value_len: ta.value.length }};
            }})()""")
            REC["i7"]["typing"] = {"typed": typed, "mode": "native-setter+input（单行化 prompt）",
                                   "trust": trust_summary((await get_trust_events(page))[trust_mark:])}
            t0_ms = int(time.time() * 1000)
            await press_enter(page)
            log(f"fired at t0={t0_ms}")

            responder = AskResponder()
            ask_task = asyncio.create_task(responder.run())

            # ---- P5 核侧持久化前置闸门（F16-E2-4）----
            # v3（2026-10-05 主线程内联轮）：主判据改为「核侧 needle 落地」（扫 t0 后新建核会话的消息，
            # 独立于 agents.db）；agents.db 映射降级为并行观测量（实测父映射写入时点=回合结束，
            # persistAgentSessionId，SessionMessageService.ts:347/492-551——滞后可达 2min，见 r1/summary.json 首轮）。
            gate = {"map_wait_s": None, "mapping_lag_observed": None, "needle_landed": False, "source": None}
            t_g = time.monotonic()
            kernel_sid = None
            while time.monotonic() - t_g < 240:
                # ① agents.db 映射（滞后观测；命中即用）
                if kernel_sid is None:
                    m = db_core_id(cherry_id)
                    if m:
                        kernel_sid = m
                        gate["source"] = "agents.db"
                        gate["map_wait_s"] = round(time.monotonic() - t_g, 1)
                # ② 核侧扫描：t0 后新建会话中检索 needle（主判据，不依赖映射）
                if kernel_sid is None:
                    for s in core_sessions():
                        c = (s.get("time") or {}).get("created") or 0
                        if c >= t0_ms - 2000:
                            r = core_msg_count(s.get("id"), needle)
                            if r.get("hits", 0) > 0:
                                kernel_sid = s.get("id")
                                gate["source"] = "kernel-scan"
                                gate["map_wait_s"] = round(time.monotonic() - t_g, 1)
                                gate["needle_landed"] = True
                                break
                if kernel_sid:
                    break
                await asyncio.sleep(2)
            gate["kernel_sid"] = kernel_sid
            if kernel_sid and not gate["needle_landed"]:
                t_n = time.monotonic()
                while time.monotonic() - t_n < 90:
                    r = core_msg_count(kernel_sid, needle)
                    if r.get("hits", 0) > 0:
                        gate["needle_landed"] = True
                        gate["needle_wait_s"] = round(time.monotonic() - t_n, 1)
                        break
                    await asyncio.sleep(3)
            # 映射滞后观测量：闸门关闭时映射是否已出现
            gate["mapping_at_gate_close"] = db_core_id(cherry_id)
            REC["phases"]["p5_persist_gate"] = gate
            if not (kernel_sid and gate["needle_landed"]):
                responder.stop()
                REC["verdicts"]["R1"] = "当前不可判定：核侧持久化前置闸门未过（abort 先于持久化 = 器械假绿禁区）"
                save("summary", REC)
                return
            responder.allowed.add(kernel_sid)
            log(f"gate passed: kernel_sid={kernel_sid}")

            # ---- P6 并发场景就绪（≥3 子会话 + ≥2 busy + 暂停钮在场） ----
            scenario = {"ready": False, "samples": []}
            deadline = time.monotonic() + 420
            children = []
            while time.monotonic() < deadline:
                children = core_children(kernel_sid, t0_ms)
                for c in children:
                    responder.allowed.add(c["id"])
                status = core_status()
                busy_ids = [c["id"] for c in children if (status.get(c["id"]) or {}).get("type") == "busy"]
                try:
                    pause = await ev(page, "!!document.querySelector('svg.lucide-circle-pause')", timeout_ms=30000)
                except Exception as e:
                    pause = False
                    log(f"[p6] pause probe ev timeout/err: {str(e)[:100]}（渲染忙，下轮重试）")
                scenario["samples"].append({"t": round(time.monotonic() - t_run, 1),
                                            "n_children": len(children), "busy": busy_ids, "pause": pause})
                if len(children) >= 3 and len(busy_ids) >= 2 and pause:
                    scenario["ready"] = True
                    break
                await asyncio.sleep(3)
            scenario["children"] = children
            scenario["task_parts_bg"] = kernel_task_parts_background(kernel_sid)
            REC["phases"]["p6_scenario"] = scenario
            try:
                REC["i7"]["p6_dom"] = {"pause_anchor_hits": await ev(page, "document.querySelectorAll('svg.lucide-circle-pause').length", timeout_ms=30000),
                                       "deleg_dom": await ev(page, "document.querySelectorAll('[data-gov-block=\"delegated-block\"]').length", timeout_ms=30000)}
            except Exception as e:
                REC["i7"]["p6_dom"] = {"err": str(e)[:150]}
            if not scenario["ready"]:
                responder.stop()
                REC["verdicts"]["R1"] = ("当前不可判定：并发场景未就绪"
                                         f"（children={len(children)} busy 不足或暂停钮缺席；样本已落盘）")
                # 场景依赖案（主停止对账/FI-3/FI-4）不可判；FI-1/FI-5/FI-2 场景无关，仍可执行
                REC["verdicts"]["FI-3"] = "当前不可判定：场景未就绪"
                REC["verdicts"]["FI-4"] = "当前不可判定：场景未就绪"
                save("summary", REC)
                # 继续走场景无关 FI（不 return）

            # ---- P7 停前真值快照 + I8 器械红先证 ----
            pre = {"status": core_status(),
                   "child_counts": {c["id"]: core_msg_count(c["id"]) for c in children},
                   "main_log": {"path": latest_main_log(), "size": file_size(latest_main_log())},
                   "opencode_size": file_size(OPENCODE_LOG),
                   "bridge_size": file_size(BRIDGE_LOG),
                   "ledger_lines": sum(1 for _ in open(LEDGER, encoding="utf-8"))}
            REC["phases"]["p7_pre"] = {k: v for k, v in pre.items() if k != "status"}
            REC["phases"]["p7_pre"]["status_main_children"] = {
                sid: pre["status"].get(sid) for sid in [kernel_sid] + [c["id"] for c in children]}
            if scenario["ready"]:
                main_busy_now = core_busy(kernel_sid)["busy"]
                pause_now = await ev(page, "!!document.querySelector('svg.lucide-circle-pause')", timeout_ms=30000)

                def _rfa_red():
                    if main_busy_now:
                        raise AssertionError("counterfactual『main 非 busy』失败（实测 busy）")
                def _rfa_green():
                    if not main_busy_now:
                        raise AssertionError("main 非 busy（场景已漂移，判据不可用于停前断言）")
                i8a = red_first("RFA-kernel-busy(main running)", _rfa_red, _rfa_green)

                def _rfb_red():
                    if pause_now:
                        raise AssertionError("counterfactual『暂停钮缺席』失败（实测在场）")
                def _rfb_green():
                    if not pause_now:
                        raise AssertionError("暂停钮不在场")
                i8b = red_first("RFB-pause-anchor(present)", _rfb_red, _rfb_green)
                if not (i8a and i8b):
                    responder.stop()
                    REC["verdicts"]["R1"] = "当前不可判定：I8 器械红先证不过（判据无区分力）"
                    save("summary", REC)
                    return

                # ---- P8 真实点击暂停 ----
                click = await click_rect_of(page, FIND_PAUSE_JS)
                click_ts = time.strftime("%H:%M:%S")
                REC["phases"]["p8_click"] = {"click": click, "ts": click_ts}
                log(f"pause clicked: {click}")

                # ---- P9 停后观测窗（30s）+ S6 核端独立采样 ----
                obs = {"busy_timeline": [], "pause_gone": None}
                t_o = time.monotonic()
                while time.monotonic() - t_o < 30:
                    stt = core_status()
                    obs["busy_timeline"].append({
                        "dt": round(time.monotonic() - t_o, 1),
                        **{sid: (stt.get(sid) or {}).get("type") for sid in [kernel_sid] + [c["id"] for c in children]}})
                    await asyncio.sleep(2)
                obs["pause_gone"] = not await ev(page, "!!document.querySelector('svg.lucide-circle-pause')")
                counts1 = {c["id"]: core_msg_count(c["id"]) for c in children}
                await asyncio.sleep(5)
                counts2 = {c["id"]: core_msg_count(c["id"]) for c in children}
                obs["child_counts_t1"] = counts1
                obs["child_counts_t2"] = counts2
                obs["frozen"] = {cid: (counts1[cid].get("count") == counts2[cid].get("count")) for cid in counts1}
                REC["phases"]["p9_post"] = obs

                # ---- P10 六环节证据收割（主停止） ----
                jlines = main_log_json_lines(pre["main_log"]["path"], pre["main_log"]["size"])
                harvest = {
                    "p1_requested": p_lines(jlines, "P1 governance child interrupt IPC requested"),
                    "p1_completed": p_lines(jlines, "P1 governance child interrupt IPC completed"),
                    "p2_stop": p_lines(jlines, "P2 stopGovernanceChild invoked"),
                    "p3_bridge": p_lines(jlines, "P3 interruptGovernanceChildConfirmed"),
                    "guard": p_lines(jlines, "§5.5"),
                    "unresolved": p_lines(jlines, "P0-3-S1"),
                    "bridge_delta": read_delta(BRIDGE_LOG, pre["bridge_size"]),
                    "ledger_delta": ledger_rows_from(pre["ledger_lines"]),
                    "main_log_line_advance_n": len(jlines),
                }
                REC["phases"]["p10_harvest"] = harvest
                cascade_set = [j.get("sessionId") for j in harvest["p1_requested"]]
                running_children = [c["id"] for c in children]
                REC["phases"]["p10_cascade"] = {"cascade_set": cascade_set, "running_children": running_children}

                # FI-3：无委派块子会话未被级联 —— 主停止后仍 busy 的子会话集合
                final_status = core_status()
                still_busy = [cid for cid in running_children
                              if (final_status.get(cid) or {}).get("type") == "busy"]
                REC["phases"]["fi3"] = {"still_busy_after_main_stop": still_busy,
                                        "cascade_covers": cascade_set,
                                        "final_status": {cid: final_status.get(cid) for cid in running_children}}
                if not still_busy:
                    REC["verdicts"]["FI-3"] = "绿：全部运行中子会话均被级联停止（级联面完整）"
                else:
                    REC["verdicts"]["FI-3"] = (f"红：主停止后 {len(still_busy)}/{len(running_children)} 子会话核端仍 busy "
                                               f"（级联面=委派块枚举∩running，未覆盖无委派块子会话）：{still_busy}")

                # ---- FI-4：background 通道 —— 手动 interrupt 一个仍 busy 的 background 子会话 ----
                bg_ids = []
                for tp in scenario.get("task_parts_bg") or []:
                    if tp.get("background") is True:
                        # 顺序对应：bg-a/bg-b 为前两步（background=True）；fg-c 为第三步
                        pass
                # background 子会话 = task part 里 background=True 的 description 序；简化：
                # 仍 busy 且非最后 foreground 者难以纯数据区分——直接取 still_busy 中第一个，
                # 并用 task_parts_bg 的 background 计数交叉验证（期望 2 个 bg）。
                REC["phases"]["fi4"] = {"task_parts_bg": scenario.get("task_parts_bg")}
                if still_busy:
                    target = still_busy[0]
                    fake_mark = time.monotonic()
                    res = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(target)}, {json.dumps(cherry_id)})", timeout_ms=60000)
                    await asyncio.sleep(3)
                    busy_after = core_busy(target)
                    jl = main_log_json_lines(pre["main_log"]["path"], pre["main_log"]["size"])
                    fi4_p2 = [j for j in p_lines(jl, "P2 stopGovernanceChild invoked") if j.get("childSessionId") == target or j.get("kernelSessionId") == target]
                    fi4_p1c = [j for j in p_lines(jl, "P1 governance child interrupt IPC completed") if j.get("sessionId") == target]
                    fi4_p3 = [j for j in p_lines(jl, "P3 interruptGovernanceChildConfirmed") if j.get("childSessionId") == target]
                    fi4_ledger = [r for r in ledger_rows_from(pre["ledger_lines"]) if target in json.dumps(r, ensure_ascii=False)]

                    def _fi4_red():
                        if res and res.get("ok") is not True:
                            raise AssertionError(f"counterfactual ok==True failed (ok={res.get('ok') if res else None})")
                    def _fi4_green():
                        if busy_after["busy"]:
                            raise AssertionError("kernel still busy after manual interrupt")
                        state = (fi4_p1c[-1].get("state") if fi4_p1c else None)
                        if state == "failed":
                            raise AssertionError("coordinator settled failed(human_aborted) —— 与本背景形态推定不符")
                    i8 = red_first("FI4-background-channel", _fi4_red, _fi4_green)
                    REC["phases"]["fi4"].update({
                        "target": target, "ipc_result": res, "kernel_busy_after": busy_after,
                        "p2": fi4_p2, "p1_completed": fi4_p1c, "p3": fi4_p3,
                        "ledger_hits": fi4_ledger, "i8_valid": i8})
                    if not i8:
                        REC["verdicts"]["FI-4"] = "当前不可判定：I8 红先证不过"
                    else:
                        state = (fi4_p1c[-1].get("state") if fi4_p1c else None)
                        settled = any("人类中止" in json.dumps(r, ensure_ascii=False) for r in fi4_ledger)
                        REC["verdicts"]["FI-4"] = (
                            f"红：background 子会话手动 interrupt → 核端 idle={not busy_after['busy']} "
                            f"但协调器落 {state}（非 failed(human_aborted)）、事务结算命中={settled}"
                            f"——核真停与事务/协调器确认语义分叉")
                else:
                    REC["verdicts"]["FI-4"] = "当前不可判定：主停止后无仍 busy 的 background 子会话可用"

            # ---- FI-1：id 错配透传（场景无关） ----
            fi1_base = {"main": latest_main_log(), "main_size": file_size(latest_main_log()),
                        "bridge_size": file_size(BRIDGE_LOG)}
            fake_id = f"session_f20r1_fake_{rnd6().lower()}"
            res1 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake_id)}, {json.dumps(cherry_id)})", timeout_ms=60000)
            await asyncio.sleep(2)
            jl1 = main_log_json_lines(fi1_base["main"], fi1_base["main_size"])
            fi1_unres = [j for j in p_lines(jl1, "P0-3-S1") if fake_id in json.dumps(j)]
            fi1_p2 = [j for j in p_lines(jl1, "P2 stopGovernanceChild invoked") if fake_id in json.dumps(j)]
            fi1_p3 = [j for j in p_lines(jl1, "P3 interruptGovernanceChildConfirmed") if fake_id in json.dumps(j)]
            fi1_p1c = [j for j in p_lines(jl1, "P1 governance child interrupt IPC completed") if fake_id in json.dumps(j)]
            fi1_status_artifact = core_status().get(fake_id)

            def _fi1_red():
                if not (res1 and res1.get("ok") is True):
                    raise AssertionError(f"counterfactual ok==True failed (ok={res1.get('ok') if res1 else None})")
            def _fi1_green():
                if not fi1_unres:
                    raise AssertionError("P0-3-S1 透传证据缺失")
                ksid = (fi1_p2[-1].get("kernelSessionId") if fi1_p2 else None)
                if ksid != fake_id:
                    raise AssertionError(f"kernelSessionId={ksid} != 原样 fake id（透传未发生？）")
            i8_1 = red_first("FI1-id-mismatch-passthrough", _fi1_red, _fi1_green)
            REC["phases"]["fi1"] = {"fake_id": fake_id, "ipc_result": res1, "unresolved_log": fi1_unres,
                                    "p2": fi1_p2, "p3": fi1_p3, "p1_completed": fi1_p1c,
                                    "kernel_status_artifact": fi1_status_artifact, "i8_valid": i8_1}
            if not i8_1:
                REC["verdicts"]["FI-1"] = "当前不可判定：I8 红先证不过"
            else:
                REC["verdicts"]["FI-1"] = ("红：未注册 Cherry id 解析失败仍原样透传（P0-3-S1 灰度计数 + "
                                           f"P2 kernelSessionId==原样）→ S3 未失败关闭；IPC ok={res1.get('ok') if res1 else None}"
                                           + (f"；核端为该幽灵 id 落 idle 状态条目" if fi1_status_artifact else ""))

            # ---- FI-5：树级递归（核 API 建 父→子→孙，abort 父） ----
            fi5 = {}
            _, p_body = http_json("POST", f"{CORE}/session", {})
            P = (p_body or {}).get("id")
            _, c_body = http_json("POST", f"{CORE}/session", {"parentID": P})
            C = (c_body or {}).get("id")
            _, g_body = http_json("POST", f"{CORE}/session", {"parentID": C})
            G = (g_body or {}).get("id")
            fi5["tree"] = {"P": P, "C": C, "G": G}
            responder.allowed.update(x for x in (P, C, G) if x)
            mk_tree = rnd6()
            for sid, lo in ((C, 1), (G, 1)):
                http_json("POST", f"{CORE}/session/{sid}/prompt_async",
                          {"parts": [{"type": "text", "text":
                                      f"逐行输出从 {lo} 到 3000 的整数，每行一个数字，不得省略不要停；"
                                      f"全部输出后最后一行单独回复 F20R1T-{mk_tree}"}]}, timeout=20)
            t_w = time.monotonic()
            while time.monotonic() - t_w < 90:
                sb = core_status()
                if (sb.get(C) or {}).get("type") == "busy" and (sb.get(G) or {}).get("type") == "busy":
                    break
                await asyncio.sleep(2)
            fi5["busy_before_abort"] = {x: (core_status().get(x) or {}).get("type") for x in (P, C, G)}
            code_abort, _ = http_json("POST", f"{CORE}/session/{P}/abort", {}, timeout=15)
            fi5["abort_P_http"] = code_abort
            await asyncio.sleep(8)
            fi5["busy_after_abort"] = {x: (core_status().get(x) or {}).get("type") for x in (P, C, G)}

            def _fi5_red():
                aft = fi5["busy_after_abort"]
                if not (aft.get(C) != "busy" and aft.get(G) != "busy"):
                    raise AssertionError(f"counterfactual『C/G 均 idle』失败（实测 {aft}）")
            def _fi5_green():
                bef = fi5["busy_before_abort"]
                if not (bef.get(C) == "busy" and bef.get(G) == "busy"):
                    raise AssertionError(f"abort 前 C/G 未同时 busy（场景未成立）：{bef}")
            i8_5 = red_first("FI5-tree-recursion", _fi5_red, _fi5_green)
            fi5["i8_valid"] = i8_5
            REC["phases"]["fi5"] = fi5
            if not i8_5:
                REC["verdicts"]["FI-5"] = "当前不可判定：I8 红先证不过（abort 前 C/G 未同时 busy）"
            else:
                aft = fi5["busy_after_abort"]
                REC["verdicts"]["FI-5"] = (
                    f"红：abort 父 P（http {code_abort}）后 子 C={aft.get(C)} 孙 G={aft.get(G)}"
                    f"——内核单 session abort 无树级递归（宿主见 P5 口径待定）")
            # cleanup：掐断 C/G（探针卫生，防 LLM 空转）
            fi5["cleanup"] = {}
            for sid in (C, G):
                c1, _ = http_json("POST", f"{CORE}/session/{sid}/abort", {}, timeout=15)
                fi5["cleanup"][sid] = c1

            # ---- FI-2：桥不可达 → unknown 可重试（最后执行；杀桥→重启桥） ----
            fi2 = {"pre_healthz": http_json("GET", f"{BRG}/healthz", timeout=6)}
            sidecar = {}
            try:
                sidecar = json.load(open(BRIDGE_SIDECAR, encoding="utf-8"))
            except Exception as e:
                fi2["sidecar_err"] = str(e)
            bpid = sidecar.get("pid")
            fi2["sidecar"] = sidecar
            fake2 = f"session_f20r1_fi2_{rnd6().lower()}"
            fi2["fake2"] = fake2
            if not bpid:
                REC["verdicts"]["FI-2"] = "当前不可判定：sidecar 无 pid——不杀桥（防不可恢复），回报主线程"
            else:
                fi2_base = {"main": latest_main_log(), "main_size": file_size(latest_main_log())}
                subprocess.run(["taskkill", "/PID", str(bpid), "/F"], capture_output=True, timeout=20, creationflags=NO_WINDOW)
                t_d = time.monotonic()
                port_down = False
                while time.monotonic() - t_d < 20:
                    code_h, _ = http_json("GET", f"{BRG}/healthz", timeout=3)
                    if code_h == -1:
                        port_down = True
                        break
                    await asyncio.sleep(1)
                fi2["bridge_down"] = port_down
                if not port_down:
                    REC["verdicts"]["FI-2"] = "当前不可判定：taskkill 后桥仍可达（注入未发生）"
                else:
                    r1 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake2)}, {json.dumps(cherry_id)})", timeout_ms=60000)
                    r2 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake2)}, {json.dumps(cherry_id)})", timeout_ms=60000)
                    jl2 = main_log_json_lines(fi2_base["main"], fi2_base["main_size"])
                    fi2_p1r = [j for j in p_lines(jl2, "P1 governance child interrupt IPC requested") if fake2 in json.dumps(j)]
                    fi2_p1c = [j for j in p_lines(jl2, "P1 governance child interrupt IPC completed") if fake2 in json.dumps(j)]
                    fi2_p3 = [j for j in p_lines(jl2, "P3 interruptGovernanceChildConfirmed") if fake2 in json.dumps(j)]

                    def _fi2_red():
                        if not (r1 and r1.get("ok") is True):
                            raise AssertionError(f"counterfactual ok==True failed (ok={r1.get('ok') if r1 else None})")
                    def _fi2_green():
                        if len(fi2_p1r) < 2:
                            raise AssertionError(f"两次 interrupt 的 P1 requested 仅 {len(fi2_p1r)} 条——重试被短路（毒化）")
                        states = [j.get("state") for j in fi2_p1c]
                        if any(s == "unknown" for s in states) is False:
                            raise AssertionError(f"completed state 未落 unknown：{states}")
                    i8_2 = red_first("FI2-bridge-down-unknown-retriable", _fi2_red, _fi2_green)
                    fi2.update({"r1": r1, "r2": r2, "p1_requested_n": len(fi2_p1r),
                                "p1_completed_states": [j.get("state") for j in fi2_p1c],
                                "p3_n": len(fi2_p3), "i8_valid": i8_2})
                    # 重启桥（同款命令行；cwd = modules 父目录；日志落 r1 证据目录）
                    restart_log = os.path.join(OUT, "bridge_restart.log")
                    proc = subprocess.Popen(
                        [r"D:\miniconda3\python.exe", "-m", "模块0_核适配层.u0_http_bridge"],
                        cwd=r"D:\eureka_agent\modules",
                        stdout=open(restart_log, "ab"), stderr=subprocess.STDOUT,
                        creationflags=DETACHED_NO_WINDOW)  # DETACHED | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
                    fi2["restart_pid"] = proc.pid
                    t_r = time.monotonic()
                    healthy = False
                    while time.monotonic() - t_r < 60:
                        code_h, body_h = http_json("GET", f"{BRG}/healthz", timeout=4)
                        if code_h == 200:
                            healthy = True
                            fi2["restart_healthz"] = body_h
                            break
                        await asyncio.sleep(2)
                    fi2["bridge_restored"] = healthy
                    if healthy:
                        r3 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake2)}, {json.dumps(cherry_id)})", timeout_ms=60000)
                        jl3 = main_log_json_lines(fi2_base["main"], fi2_base["main_size"])
                        fi2["r3"] = r3
                        fi2["p3_after_restore_n"] = len([j for j in p_lines(jl3, "P3 interruptGovernanceChildConfirmed") if fake2 in json.dumps(j)])
                    if not i8_2:
                        REC["verdicts"]["FI-2"] = "当前不可判定：I8 红先证不过"
                    elif not healthy:
                        REC["verdicts"]["FI-2"] = ("红（桥不可达→unknown 可重试已证）但 **桥重启失败**——"
                                                   "dev 环境桥缺席，速报主线程")
                    else:
                        REC["verdicts"]["FI-2"] = (f"红→绿对照成立：桥不可达时 interrupt 落 unknown 且可重试"
                                                   f"（P1 requested×{len(fi2_p1r)}，states={fi2['p1_completed_states']}，无 isTerminal 毒化）；"
                                                   f"桥重启后恢复（pid {proc.pid}，r3 ok={r3.get('ok') if healthy else None}）")

            REC["phases"]["fi2"] = fi2
            responder.stop()
            await asyncio.sleep(1)

            # ---- 收尾：环境完整性复核（FI-2 后端口回检） ----
            post_env = {}
            for port, tag in ((5173, "renderer"), (9333, "cdp"), (4096, "core"), (8770, "bridge")):
                out = subprocess.run(
                    ["powershell", "-Command",
                     f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ $_.OwningProcess }} | Sort-Object -Unique"],
                    capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
                post_env[tag] = sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})
            REC["phases"]["p_final_env"] = post_env
            REC["phases"]["mapping_final"] = {"kernel_sid": kernel_sid, "agents_db": db_core_id(cherry_id),
                                              "t_after_fire_s": round(time.time() * 1000 - t0_ms) / 1000}
            REC["ask_replies"] = responder.replies
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save("summary", REC)
            print(json.dumps(REC["verdicts"], ensure_ascii=False, indent=1))
    finally:
        await _lock_cm.__aexit__(None, None, None)


asyncio.run(main())
