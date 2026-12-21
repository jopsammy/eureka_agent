# -*- coding: utf-8 -*-
"""F20 活测波次共享库（wave lib）。

复用：pw_e2lib/pw_lib（playwright 主轨 + cdp 锁）+ r1_abort_replay 的核侧/日志/DB
取证手法。本库只做薄封装：案卷记录器 / 红先证两跑 / 三方证据通道取法 / 桥上交。
纪律：不改产品代码；观测动作发生性（I7）不成立即「当前不可判定」。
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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "f16_live", "pw_probe"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "f16_live"))
sys.path.insert(0, HERE)

from pw_e2lib import (FIND_PAUSE_JS, GET_ACTIVE_JS, TA_SEL, cdp_lock,  # noqa: E402,F401
                      click_button_text, click_rect_of, ensure_sessions_tab, ev,
                      install_trust_probe, get_trust_events, log, prepare,
                      press_enter, snapshot, trust_summary, type_into_textarea,
                      wait_for)
from pw_lib import pw_connect  # noqa: E402

CORE = "http://127.0.0.1:4096"
BRG = "http://127.0.0.1:8770"
LOG_DIR = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs")
OPENCODE_LOG = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
BRIDGE_LOG = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
LEDGER = r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
CHERRY_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
KERNEL_DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
EUREKA_AGENT = "agent_1786455138768_4d2dad0c"

OUT = HERE

# 装置无窗（E1，2026-10-08 F21×F20 协同共识 3.1）：所有 spawn 一律带 CREATE_NO_WINDOW，
# 禁可见 console 窗（powershell 单靠 -WindowStyle Hidden 不足）。ad-hoc bash spawn
# （如 powershell 长轮询）亦须带本旗标；长轮询应改短周期单发检查（避免长阻塞 + 反复弹窗）。
NO_WINDOW = 0x08000000
DETACHED_NO_WINDOW = 0x00000008 | 0x00000200 | 0x08000000


def save(name, obj):
    p = os.path.join(OUT, f"{name}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)
    log(f"[evidence] {p}")
    return p


def rnd6():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


# ---------------------------------------------------------------- HTTP / 核

def http_json(method, url, body=None, timeout=15, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=h)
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
    code, body = http_json("GET", f"{CORE}/session/status", timeout=10)
    return body if code == 200 and isinstance(body, dict) else {}


def core_busy_ids():
    st = core_status()
    return {sid for sid, ent in st.items() if (ent or {}).get("type") == "busy"}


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


def kernel_task_parts_background(sid):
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


# ---------------------------------------------------------------- DB（cherry 登记簿）

def db_core_id(cherry_id):
    con = sqlite3.connect(CHERRY_DB)
    try:
        row = con.execute("SELECT agent_session_id FROM sessions WHERE id=?", (cherry_id,)).fetchone()
        return row[0] if row and row[0] else None
    finally:
        con.close()


def db_rows_by_kernel_ids(kernel_ids):
    """按核 id 集合反查 sessions 行（L-1 判据：子会话行/映射存在）。"""
    con = sqlite3.connect(CHERRY_DB)
    try:
        rows = con.execute(
            "SELECT id, agent_session_id, parent_session_id, source FROM sessions").fetchall()
    finally:
        con.close()
    want = set(kernel_ids)
    hits = {}
    for (rid, kid, pid, src) in rows:
        if kid and kid in want:
            hits[kid] = {"cherry_row": rid, "parent_session_id": pid, "source": src}
    return hits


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


def p_contains(jlines, fragment):
    return [j for j in jlines if fragment in str(j.get("message", "")) or fragment in json.dumps(j, ensure_ascii=False)]


def file_size(p):
    return os.path.getsize(p) if p and os.path.exists(p) else 0


def ledger_rows(all_rows=False):
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER, encoding="utf-8") as f:
        rows = [json.loads(l) for l in f if l.strip()]
    return rows if all_rows else rows


def ledger_rows_from(n0):
    return ledger_rows()[n0:]


def ledger_count():
    return len(ledger_rows())


def port_owners(port):
    out = subprocess.run(
        ["powershell", "-Command",
         f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
         f"ForEach-Object {{ $_.OwningProcess }} | Sort-Object -Unique"],
        capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
    return sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})


# ---------------------------------------------------------------- 桥上交（L-3 触发）

def bridge_submit_governance(envelope, session_id, timeout=30):
    body = dict(envelope)
    body["session_id"] = session_id
    body["wait"] = False
    return http_json("POST", f"{BRG}/api/governance/submit", body, timeout=timeout)


# ---------------------------------------------------------------- I8 红先证两跑

def red_first(rec, name, red_fn, green_fn):
    """RED = 反事实断言（期望 AssertionError）；GREEN = 正向断言（期望通过）。"""
    try:
        red_fn()
        red = {"pass": False, "note": "反事实断言未抛 AssertionError——判据恒真/无区分力"}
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
    entry = {"name": name, "red": red, "green": green, "criterion_valid": ok}
    rec.setdefault("i8", []).append(entry)
    log(f"[I8] {name}: red={'PASS' if red['pass'] else 'FAIL'} green={'PASS' if green['pass'] else 'FAIL'}"
        f" -> {'判据有效' if ok else '当前不可判定'}")
    return ok


# ---------------------------------------------------------------- ask 自动应答（限本子树）

class AskResponder:
    def __init__(self):
        self.allowed = set()
        self.replies = []
        self._stop = False

    async def run(self):
        while not self._stop:
            try:
                code, body = http_json("GET", f"{CORE}/permission", timeout=8)
                for ent in (body if isinstance(body, list) else []):
                    blob = json.dumps(ent, ensure_ascii=False)
                    if any(s and s in blob for s in self.allowed):
                        rid = ent.get("id") or ent.get("requestID")
                        c2, b2 = http_json("POST", f"{CORE}/permission/{rid}/reply",
                                           {"reply": "once", "message": "f20-wave MDLT 批准（豁免范围内）"}, timeout=20)
                        self.replies.append({"rid": rid, "http": c2, "body": str(b2)[:160], "ts": time.strftime("%H:%M:%S")})
                        log(f"[ask] reply {rid} -> http {c2}")
            except Exception as e:
                self.replies.append({"err": str(e)[:150]})
            await asyncio.sleep(1.5)

    def stop(self):
        self._stop = True


# ---------------------------------------------------------------- 通用案前 I7（进程类 + 页面）

async def i7_process_check(rec):
    chk = {}
    # F20 2026-10-08：核口按运行时实际口取——port_spectrum kernel pick=free_scan（核口非恒 4096），
    # 旧硬编码 4096 在漂移口（4100/4101）下致 I7 假失败（观测已发生却判失败）。
    # 原文保真·旧表述：(4096, "core")。
    try:
        _core_port = int(CORE.rsplit(":", 1)[-1])
    except Exception:  # noqa: BLE001
        _core_port = 4096
    for port, tag in ((5173, "renderer"), (9333, "cdp"), (_core_port, "core"), (8770, "bridge")):
        chk[tag] = {"port": port, "owners": port_owners(port)}
    chk["bridge_healthz"] = http_json("GET", f"{BRG}/healthz", timeout=6)[0]
    chk["core_health"] = http_json("GET", f"{CORE}/api/health", timeout=6)[0]
    rec.setdefault("i7", {})["process"] = chk
    ok = all(chk[t]["owners"] for t in ("renderer", "cdp", "core", "bridge")) and chk["bridge_healthz"] == 200 and chk["core_health"] == 200
    log(f"[I7-process] {'PASS' if ok else 'FAIL'} {json.dumps({k: v for k, v in chk.items()})[:220]}")
    return ok


def log_window(rec, keys=("main", "bridge", "opencode", "ledger")):
    w = {"main_path": latest_main_log(), "main_size": file_size(latest_main_log()),
         "bridge_size": file_size(BRIDGE_LOG), "opencode_size": file_size(OPENCODE_LOG),
         "ledger_lines": ledger_count()}
    rec.setdefault("log_windows", []).append(w)
    return w


async def ensure_eureka_active(page, rec, timeout=20):
    """确保活动 agent = eureka。页面重载后常处「首页态」（activeAgentId 空）——
    先试点击侧栏会话条目激活；无条目则点含 eureka 文本的智能体条目。"""
    active0 = await ev(page, GET_ACTIVE_JS)
    if active0.get("agentId") == EUREKA_AGENT:
        return active0
    # 路径一：会话 tab + 点击任一会话条目（会话全属 eureka——本实例唯一 agent）
    try:
        n = await ev(page, "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
        if not n:
            await click_button_text(page, "会话", timeout=8)
            await asyncio.sleep(1)
        items_js = ("Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))"
                    ".map(e => e.getAttribute('data-rfd-drag-handle-draggable-id'))"
                    ".filter(v => /^session_\\d+_/.test(v || ''))")
        sids = await ev(page, items_js)
        if sids:
            await page.locator(f'[data-rfd-drag-handle-draggable-id="{sids[0]}"]').first.click(timeout=8000)
            try:
                await wait_for(page,
                               f"(() => {{ const st = window.store.getState(); return st.runtime.chat.activeAgentId === {json.dumps(EUREKA_AGENT)}; }})()",
                               timeout=timeout, desc="eureka active via session click")
            except TimeoutError:
                pass
    except Exception as e:
        rec.setdefault("steps", []).append({"step": "ensure_eureka_active", "path1_err": str(e)[:150]})
    active1 = await ev(page, GET_ACTIVE_JS)
    if active1.get("agentId") != EUREKA_AGENT:
        # 路径二：点击含 eureka 文本的智能体条目（文本包含匹配，防止星级/嵌套）
        try:
            idx = await ev(page, """(() => {
              const cands = Array.from(document.querySelectorAll('div,span,li')).filter(e => {
                const t = (e.textContent || '').trim();
                return t.includes('eureka') && t.length < 40 && e.querySelector('[data-rfd-drag-handle-draggable-id]') === null;
              });
              const hit = cands[cands.length - 1];
              if (!hit) return -1;
              const all = Array.from(document.querySelectorAll('div,span,li'));
              return all.indexOf(hit);
            })()""")
            if isinstance(idx, int) and idx >= 0:
                await page.locator("div,span,li").nth(idx).click(timeout=8000)
                try:
                    await wait_for(page,
                                   f"(() => {{ const st = window.store.getState(); return st.runtime.chat.activeAgentId === {json.dumps(EUREKA_AGENT)}; }})()",
                                   timeout=timeout, desc="eureka active via agent click")
                except TimeoutError:
                    pass
        except Exception as e:
            rec.setdefault("steps", []).append({"step": "ensure_eureka_active", "path2_err": str(e)[:150]})
    active2 = await ev(page, GET_ACTIVE_JS)
    if active2.get("agentId") != EUREKA_AGENT:
        # 路径三（末位兜底）：整页 reload 重建自举（实测：桥故障窗内半死态下 agents 拉取失败
        # → activeAgentId 恒 null；健康环境下 reload 后自举恢复）——带 reload 类 I7 自检。
        try:
            t0_before = await ev(page, "performance.timeOrigin")
            await page.reload(timeout=60000, wait_until="domcontentloaded")
            await asyncio.sleep(8)
            t0_after = await ev(page, "performance.timeOrigin")
            rec.setdefault("steps", []).append(
                {"step": "ensure_eureka_active_reload", "timeOrigin_changed": t0_before != t0_after})
            for _ in range(10):
                a = await ev(page, GET_ACTIVE_JS)
                if a.get("agentId") == EUREKA_AGENT:
                    break
                await asyncio.sleep(2)
            active2 = await ev(page, GET_ACTIVE_JS)
        except Exception as e:
            rec.setdefault("steps", []).append({"step": "ensure_eureka_active_reload", "err": str(e)[:150]})
    rec.setdefault("steps", []).append({"step": "ensure_eureka_active", "from": active0, "mid": active1, "to": active2})
    # 激活后等待输入面挂载（重载后 lazy 挂载）；缺席则 hash 重导航一轮；仍缺 → 整页 reload
    # （w6 系列实证：视图可卡死在「首页」态——agentId 已设而 Inputbar 不挂载，仅 reload 可恢复）
    if active2.get("agentId") == EUREKA_AGENT:
        try:
            await wait_for(page, "document.querySelectorAll('textarea').length > 0", timeout=15, desc="textarea mounted")
        except TimeoutError:
            try:
                await ev(page, "location.hash = '#/'; location.hash = '#/agents'")
                await wait_for(page, "document.querySelectorAll('textarea').length > 0", timeout=20, desc="textarea after renav")
            except TimeoutError:
                try:
                    t0b = await ev(page, "performance.timeOrigin")
                    await page.reload(timeout=60000, wait_until="domcontentloaded")
                    await asyncio.sleep(8)
                    t0a = await ev(page, "performance.timeOrigin")
                    rec.setdefault("steps", []).append(
                        {"step": "view_reload", "timeOrigin_changed": t0b != t0a})
                    for _ in range(12):
                        a3 = await ev(page, GET_ACTIVE_JS)
                        if a3.get("agentId") == EUREKA_AGENT:
                            break
                        await asyncio.sleep(2)
                    active2 = await ev(page, GET_ACTIVE_JS)
                except Exception as e:
                    rec.setdefault("steps", []).append({"step": "view_reload", "err": str(e)[:150]})
        # 残留探针 marker 清理（fixed 覆盖层，崩溃轮次可遗留）
        try:
            await ev(page, "(() => { document.querySelectorAll('[id^=\"__f20w\"]').forEach(e => e.remove()); return true; })()")
        except Exception:
            pass
    return active2


def api_server_config():
    p = os.path.expandvars(r"%APPDATA%\cherrystudioDev\api-server-config-cache.json")
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}


def http_create_session(name):
    """apiServer 直建会话（w6 四跑实证：UI「添加会话」点击可静默失效——服务端可达且鉴权过；
    HTTP 建 + redux 激活 = 等价兜底。属探针侧视图态注入，登记于案卷器械手法）。"""
    cfg = api_server_config()
    port, key = cfg.get("port"), cfg.get("apiKey")
    if not (port and key):
        return None, {"err": "no api-server config"}
    body = {"name": name, "accessible_paths": ["d:\\eureka_agent"], "model": "deepseek-flash | 深度求索"}
    code, resp = http_json("POST", f"http://127.0.0.1:{port}/v1/agents/{EUREKA_AGENT}/sessions", body,
                           timeout=15, headers={"Authorization": "Bearer " + key})
    if code in (200, 201) and isinstance(resp, dict):
        return resp.get("id"), {"http": code}
    return None, {"http": code, "body": str(resp)[:200]}


async def fresh_eureka_session(page, rec):
    """新建 eureka 会话（活动 agent 必须是 eureka；缺席时先激活；不越权切其他 agent）。"""
    active0 = await ensure_eureka_active(page, rec)
    if active0.get("agentId") != EUREKA_AGENT:
        rec["verdict"] = f"当前不可判定：活动 agent 非 eureka（{active0.get('agentId')}）"
        return None, active0
    tab = await ensure_sessions_tab(page)
    rec.setdefault("steps", []).append({"step": "ensure_sessions_tab", "result": tab})
    if not tab.get("already") and not tab.get("clicked"):
        rec["verdict"] = "当前不可判定：会话 tab 未激活（侧栏锚点缺失）"
        return None, active0
    # 浮层清理（w6 二跑实证：ant 浮层会拦截「添加会话」指针事件致 click 超时）
    try:
        for _ in range(3):
            await page.keyboard.press("Escape")
            await asyncio.sleep(0.3)
        n_modal = await ev(page, "Array.from(document.querySelectorAll('.ant-modal-wrap')).filter(m => (m.offsetWidth||m.offsetHeight)).length")
        rec.setdefault("steps", []).append({"step": "modal_clear", "left": n_modal})
    except Exception as e:
        rec.setdefault("steps", []).append({"step": "modal_clear", "err": str(e)[:100]})
    add = await click_button_text(page, "添加会话", timeout=10)
    if not add.get("found"):
        # 兜底：scrollIntoView 后坐标点击（w6 三跑实证：按钮可落视口外 y<0）
        try:
            info = await ev(page, """(() => {
              const bs = Array.from(document.querySelectorAll('button'));
              const b = bs.find(x => (x.textContent || '').trim() === '添加会话');
              if (!b) return {found: false};
              b.scrollIntoView({ block: 'center' });
              const r = b.getBoundingClientRect();
              return {found: true, x: r.x + r.width/2, y: r.y + r.height/2, vy: r.y};
            })()""")
            if info and info.get("found"):
                await asyncio.sleep(0.4)
                await page.mouse.click(info["x"], info["y"])
                add = {"found": True, "fallback": "coord+scroll", "info": info}
        except Exception as e:
            add = {"found": False, "fallback_err": str(e)[:120]}
    try:
        await wait_for(page,
                       f"(() => {{ const st = window.store.getState(); const c = st.runtime.chat; const s = c.activeSessionIdMap[c.activeAgentId]; return s && s !== {json.dumps(active0.get('sessionId'))}; }})()",
                       timeout=20, desc="fresh session active")
    except TimeoutError:
        # 末位兜底（w6 四跑实证：UI 点击可静默失效）：apiServer 直建 + redux 激活
        # （视图态注入——探针器械手法，被测链〔发送/中止/IPC/呈现〕仍走真实通道）
        new_sid, info = http_create_session(f"f20wave-{int(time.time())}")
        rec.setdefault("steps", []).append({"step": "add_click_fallback_http", "sid": new_sid, "info": info})
        if new_sid:
            ok_act = False
            for rd in range(6):
                try:
                    await ev(page, f"""(() => {{
                      window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction',
                        payload: {{ agentId: {json.dumps(EUREKA_AGENT)}, sessionId: {json.dumps(new_sid)} }} }});
                      return true;
                    }})()""")
                except Exception as e:
                    rec.setdefault("steps", []).append({"step": "fallback_redispatch_err", "err": str(e)[:100]})
                    break
                await asyncio.sleep(0.6)
                try:
                    cur = await ev(page, GET_ACTIVE_JS)
                    if cur.get("sessionId") == new_sid:
                        ok_act = True
                        break
                except Exception:
                    continue
            if ok_act:
                # keeper 立即上岗（重置效应可在任意时刻再打回）
                try:
                    await install_session_keeper(page, new_sid)
                except Exception:
                    pass
            else:
                rec["verdict"] = "当前不可判定：HTTP 兜底激活失败（dispatch 被重置效应持续覆盖）"
                rec.setdefault("steps", []).append({"step": "add_click", "result": add})
                return None, active0
        else:
            rec["verdict"] = "当前不可判定：新建会话未激活（UI 点击与 HTTP 兜底双失败）"
            rec.setdefault("steps", []).append({"step": "add_click", "result": add})
            return None, active0
    active1 = await ev(page, GET_ACTIVE_JS)
    cherry_id = active1.get("sessionId")
    if cherry_id:
        # 新会话输入面挂载等待（w6 四跑实证：新建后 textarea 可迟到）
        try:
            await wait_for(page, "document.querySelectorAll('textarea').length > 0", timeout=15, desc="textarea after fresh session")
        except TimeoutError:
            await ev(page, "location.hash = '#/'; location.hash = '#/agents'")
            try:
                await wait_for(page, "document.querySelectorAll('textarea').length > 0", timeout=30, desc="textarea after renav")
            except TimeoutError:
                rec.setdefault("notes", []).append("新会话 textarea 未挂载")
    return active1.get("sessionId"), active1


KEEPER_INSTALL_JS_TEMPLATE = r"""(() => {
  window.__f20Keeper = { sid: __SID__, agent: __AGENT__, on: true };
  if (!window.__f20KeeperInstalled) {
    window.__f20KeeperInstalled = true;
    let lastSeen = null;
    window.store.subscribe(() => {
      try {
        const k = window.__f20Keeper;
        if (!k || !k.on) return;
        const st = window.store.getState();
        const cur = st.runtime.chat.activeSessionIdMap[st.runtime.chat.activeAgentId];
        if (cur !== k.sid && cur !== lastSeen) {
          lastSeen = cur;
          window.store.dispatch({ type: 'runtime/setActiveSessionIdAction',
            payload: { agentId: k.agent, sessionId: k.sid } });
        }
      } catch (e) {}
    });
  }
  return { installed: true, sid: __SID__ };
})()"""


async def install_session_keeper(page, cherry_id):
    """active 会话保持器（w6 系列实证：列表 SWR 重置效应会把活动会话漂移到旧会话 →
    视图卸载 → 在途请求 abort → 回合起跑即被 cancel）。store subscriber 自动复位；
    子视图导航前必须 keeper_off（子视图切换本身合法改变活动会话）。"""
    js = KEEPER_INSTALL_JS_TEMPLATE.replace("__SID__", json.dumps(cherry_id)).replace("__AGENT__", json.dumps(EUREKA_AGENT))
    return await ev(page, js)


async def keeper_off(page):
    return await ev(page, "(() => { if (window.__f20Keeper) window.__f20Keeper.on = false; return {on: false}; })()")


async def fire_prompt(page, prompt, rec, tag="fire", expect_cherry=None):
    """受控注入（§4.13 原生 setter + input + Enter；单行化 prompt）。

    expect_cherry：注入前校验活动会话未漂移（w6 系列实证：active 会话会被 SWR
    自愈效应重置到旧会话）；漂移则重派 redux 激活后重试（≤3 轮）。"""
    typed = {"found": False}
    for attempt in range(3):
        if expect_cherry:
            try:
                cur = await ev(page, GET_ACTIVE_JS)
                if cur.get("sessionId") != expect_cherry:
                    await ev(page, f"""(() => {{
                      window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction',
                        payload: {{ agentId: {json.dumps(EUREKA_AGENT)}, sessionId: {json.dumps(expect_cherry)} }} }});
                      return true;
                    }})()""")
                    await asyncio.sleep(0.5)
            except Exception as e:
                rec.setdefault("steps", []).append({"step": f"{tag}_re_dispatch_err", "err": str(e)[:100]})
        try:
            await wait_for(page,
                           "Array.from(document.querySelectorAll('textarea')).filter(t => (t.offsetHeight || 0) > 20).length > 0",
                           timeout=8, desc="usable textarea at fire")
        except TimeoutError:
            typed = {"found": False, "attempt": attempt}
            await asyncio.sleep(2)
            continue
        typed = await ev(page, f"""(() => {{
          let ta = document.querySelector({json.dumps(TA_SEL)});
          if (!ta) {{
            const tas = Array.from(document.querySelectorAll('textarea')).filter(t => (t.offsetHeight || 0) > 20);
            ta = tas[tas.length - 1] || null;
          }}
          if (!ta) return {{ found: false }};
          ta.focus();
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
          setter.call(ta, {json.dumps(prompt)});
          ta.dispatchEvent(new Event('input', {{ bubbles: true }}));
          return {{ found: true, value_len: ta.value.length, ph: ta.placeholder || null }};
        }})()""")
        if typed.get("found"):
            break
        await asyncio.sleep(2)
    rec.setdefault("steps", []).append({"step": tag, "typed": typed})
    t0_ms = int(time.time() * 1000)
    await press_enter(page)
    log(f"[{tag}] fired t0={t0_ms} typed={typed}")
    return t0_ms


async def kernel_persist_gate(cherry_id, needle, t0_ms, rec, timeout=240):
    """F16-E2-4 核侧持久化前置闸门：needle 在核侧可检索才允许下一步。"""
    gate = {"needle_landed": False, "kernel_sid": None, "source": None}
    t_g = time.monotonic()
    while time.monotonic() - t_g < timeout:
        if gate["kernel_sid"] is None:
            m = db_core_id(cherry_id)
            if m:
                gate["kernel_sid"] = m
                gate["source"] = "agents.db"
        if gate["kernel_sid"] is None:
            for s in core_sessions():
                c = (s.get("time") or {}).get("created") or 0
                if c >= t0_ms - 2000:
                    r = core_msg_count(s.get("id"), needle)
                    if r.get("hits", 0) > 0:
                        gate["kernel_sid"] = s.get("id")
                        gate["source"] = "kernel-scan"
                        gate["needle_landed"] = True
                        break
        if gate["kernel_sid"]:
            break
        if int(time.monotonic() - t_g) % 12 < 2:
            log(f"[gate] needle wait {time.monotonic()-t_g:.0f}/{timeout}s")
        await asyncio.sleep(2)
    if gate["kernel_sid"] and not gate["needle_landed"]:
        t_n = time.monotonic()
        while time.monotonic() - t_n < 90:
            r = core_msg_count(gate["kernel_sid"], needle)
            if r.get("hits", 0) > 0:
                gate["needle_landed"] = True
                break
            await asyncio.sleep(3)
    gate["map_at_close"] = db_core_id(cherry_id)
    rec["persist_gate"] = gate
    log(f"[gate] {gate}")
    return gate


async def main_pause_click(page, rec):
    """等暂停钮在场并真实点击（FIND_PAUSE_JS 锚点；rAF 失焦陷阱不适用于按钮存在性）。"""
    try:
        await wait_for(page, "!!document.querySelector('svg.lucide-circle-pause')",
                       timeout=30, desc="pause visible")
    except TimeoutError:
        rec.setdefault("notes", []).append("暂停钮 30s 未出现")
        return None
    click = await click_rect_of(page, FIND_PAUSE_JS)
    rec.setdefault("steps", []).append({"step": "pause_click", "click": click, "ts": time.strftime("%H:%M:%S")})
    log(f"[pause_click] {click}")
    return click
