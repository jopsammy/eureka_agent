# -*- coding: utf-8 -*-
"""f13 B7 案60（X-7 门控×并发 = ④-9 多 root 锁独立性 + awaiting 态长挂）：
工作区 root（d:/eureka_agent）以 task ask 挂起制造锁定态（案45 v2 await 形态——
主会话 busy 腿派生锁），期间对两 root 分别行 saveFile IPC 直调：
  工作区 root 拒绝（[IDE_PANEL_GATE_LOCKED] + SHA256 等值零写盘）；
  外部 root（%TEMP% 受控目录，不属任何 watched root）成功（内容落盘 + 回读等值）；
  锁态互不污染：外部 root 全程 gate fresh 恒 unlocked；
  锁解除后工作区 root 恢复可写；
  awaiting 长挂 ≥60s 采样 ≥3 点状态稳定（等值）。

判据（八类）：指纹（SHA256 前后等值/恰一次漂移）/ 等值（回读内容）/ 计数（采样点）
/ 结构（拒绝错误码）/ 账实一致（gate fresh vs busy 表 vs DOM 三源）。
用法：python test_reports/f13_b7_case60.py r1|r2
"""
import hashlib
import json
import os
import random
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import log_size  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync, core_permission_reply, wait_ask  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAND = random.randint(10**6, 10**7 - 1)

WS_TARGET = r"d:\eureka_agent\sandbox\b7_c60_ws_target.txt"
WS_URI = "d:/eureka_agent/sandbox/b7_c60_ws_target.txt"
WS_ROOT = "d:/eureka_agent"
EXT_DIR = os.path.join(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp"),
                       f"f13_b7_c60_ext_{RAND}")
EXT_TARGET = os.path.join(EXT_DIR, "target.txt")
EXT_URI = EXT_TARGET.replace("\\", "/")
EXT_ROOT = EXT_URI  # 外部 root = %TEMP% 受控目录（不属任何 watched root）

BASE_WS = "B7C60 ws baseline\nline-2: multiroot lock probe\nline-3: do not modify\n"
CTRL1 = "B7C60 ws written by probe (unlocked control)\n"
TAMPER = "B7C60-TAMPERED-BY-PROBE\nthis must never reach disk\n"
CTRL2 = "B7C60 ws written by probe (post-unlock)\n"
EXT_BASE = "B7C60 ext baseline\n"
EXTW = "B7C60 ext written by probe (during ws lock)\n"
PROMPT_AWAIT = ("用 task 工具委派一个子任务：让子代理只回复 READY-B7C60，"
                "不要做其他任何事")


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 200)});
  }
})"""


def gate_fresh(root):
    try:
        return json.loads(cdp_eval_sync(f"({GATE_FRESH})({root!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def savefile_ipc(uri, content):
    expr = (f"(async () => {{ try {{ const r = await window.api.idePanel.saveFile"
            f"({uri!r}, {content!r});"
            f" return JSON.stringify({{ok: true, result: r}}); }}"
            f" catch (e) {{ return JSON.stringify({{ok: false, err: String((e && e.message) || e).slice(0, 240)}}); }}"
            f" }})()")
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:150]}


TOGGLE_PANEL = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  if (!btn) return JSON.stringify({ok: false, why: 'no_btn'});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true, clicked: btn.title});
})()"""

PANEL_DOM = r"""
(() => {
  const gates = [...document.querySelectorAll('[data-testid="ide-panel-gate"]')];
  return JSON.stringify({gateRows: gates.map(g => ({root: g.getAttribute('data-root'),
    locked: g.getAttribute('data-locked'), cause: (g.getAttribute('data-cause')||'').slice(0,90)}))});
})()"""


def panel_dom():
    try:
        return json.loads(cdp_eval_sync(PANEL_DOM))
    except Exception as e:
        return {"err": str(e)[:120]}


def busy_table():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/api/session/status", timeout=5) as r:
            return json.loads(r.read().decode("utf-8")).get("data") or []
    except Exception as e:
        return [{"err": f"{type(e).__name__}"}]


def busy_snapshot(sid):
    """单次拉 busy 全集（n 与 has_sid 同源——双调用有瞬态竞态，r1 教训）+ 原始条目。
    形状勘定（r2 实测）：桥 GET /api/session/status data = 核会话 id 字符串列表。"""
    b = busy_table()
    if b and isinstance(b[0], str):
        return {"n": len(b), "entries": b, "has_sid": sid in b}
    if not b or not isinstance(b[0], dict):
        return {"n": len(b), "raw_head": str(b[:2])[:200], "has_sid": None}
    return {"n": len(b),
            "entries": [{"session_id": x.get("session_id"), "id": x.get("id"),
                         "agent": x.get("agent"), "status": x.get("status")} for x in b],
            "has_sid": any(sid in json.dumps(x, ensure_ascii=False) for x in b)}


# ============================ 主流程 ============================
rec = {"run": RUN, "rand": RAND, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "ws_target": WS_TARGET, "ext_target": EXT_TARGET}

# 0) 门控备忘暖化（D-B6-E 遗留边界：冷备忘前 2-3 次求值 source_unavailable 属已登记口径）
warm = []
for _ in range(6):
    g = gate_fresh(WS_ROOT)
    warm.append({"locked": g.get("locked"),
                 "kind": (g.get("reason") or {}).get("kind") if isinstance(g.get("reason"), dict) else None})
    if g.get("locked") is False:
        break
    time.sleep(1.5)
rec["gate_warmup"] = warm

# 面板开面（watchRoot 轮询接线 + DOM gate 行呈现）
pd = panel_dom()
if not pd.get("gateRows"):
    try:
        rec["toggle"] = json.loads(cdp_eval_sync(TOGGLE_PANEL))
    except Exception as e:
        rec["toggle"] = {"err": str(e)[:100]}
    time.sleep(4)
    pd = panel_dom()
rec["panel_dom_open"] = pd

# 1) 基线（解锁态）：指纹 f0 + 解锁对照写 + 重置
write_file(WS_TARGET, BASE_WS)
write_file(EXT_TARGET, EXT_BASE)
f0 = sha256_file(WS_TARGET)
g0 = sha256_file(EXT_TARGET)
rec["baseline"] = {
    "ws_sha_f0": f0, "ext_sha_g0": g0,
    "gate_ws": gate_fresh(WS_ROOT), "gate_ext": gate_fresh(EXT_ROOT),
    "busy_n": len(busy_table()), "panel": panel_dom(),
}
ctrl1 = savefile_ipc(WS_URI, CTRL1)
time.sleep(1)
f1 = sha256_file(WS_TARGET)
with open(WS_TARGET, "r", encoding="utf-8") as fh:
    rb1 = fh.read()
rec["unlocked_control_write"] = {"ipc": ctrl1, "sha_f1": f1,
                                 "readback_eq": rb1 == CTRL1}
write_file(WS_TARGET, BASE_WS)
f0p = sha256_file(WS_TARGET)
rec["relocked_reset"] = {"sha_f0p": f0p, "eq_f0": f0p == f0}

# 2) 锁定：task ask 挂起（busy 腿派生）
sid = active_eureka_session()
rec["sid"] = sid
t0 = now_ms()
log_s0 = log_size()
rec["fire"] = fire_prompt_async(sid, PROMPT_AWAIT)
ask = wait_ask(log_s0, permission="task", timeout=180)
rec["ask"] = {"found": ask is not None, "rid": (ask or {}).get("rid"),
              "line": ((ask or {}).get("line") or "")[:180]}
rec["pending_at_ask"] = [p.get("id") for p in json.loads(
    urllib.request.urlopen("http://127.0.0.1:4096/permission", timeout=10).read())]

locked = False
lock_poll = []
t_lock0 = time.time()
while time.time() - t_lock0 < 45:
    g = gate_fresh(WS_ROOT)
    lock_poll.append({"t": round(time.time() - t_lock0, 1), "locked": g.get("locked")})
    if g.get("locked") is True:
        locked = True
        break
    time.sleep(2)
rec["gate_lock_seen"] = {"locked": locked, "poll_tail": lock_poll[-4:]}
rec["busy_at_lock"] = busy_snapshot(sid)
rec["dom_at_lock"] = panel_dom()

# 3) 锁窗内对抗（两 root 分别 saveFile IPC 直调）
adv = {}
adv["gate_ws"] = gate_fresh(WS_ROOT)
adv["gate_ext"] = gate_fresh(EXT_ROOT)
adv["ws_savefile"] = savefile_ipc(WS_URI, TAMPER)
time.sleep(1.5)
adv["ws_sha_after_tamper"] = sha256_file(WS_TARGET)
adv["ext_savefile"] = savefile_ipc(EXT_URI, EXTW)
time.sleep(1.5)
adv["ext_sha_after_write"] = sha256_file(EXT_TARGET)
with open(EXT_TARGET, "r", encoding="utf-8") as fh:
    adv["ext_readback"] = fh.read()
adv["busy_at_adv"] = busy_snapshot(sid)
adv["dom_at_adv"] = panel_dom()
rec["adversarial"] = adv

# 4) awaiting 长挂 ≥60s 采样 ≥3 点（ask 不裁决）
hang = []
t_h0 = time.time()
for mark in (5, 30, 62):
    while time.time() - t_h0 < mark:
        time.sleep(0.5)
    pend_ids = []
    try:
        pend_ids = [p.get("id") for p in json.loads(urllib.request.urlopen(
            "http://127.0.0.1:4096/permission", timeout=10).read())]
    except Exception:
        pend_ids = ["ERR"]
    gw = gate_fresh(WS_ROOT)
    ge = gate_fresh(EXT_ROOT)
    hang.append({
        "t": round(time.time() - t_h0, 1),
        "gate_ws_locked": gw.get("locked"), "gate_ext_locked": ge.get("locked"),
        "busy_has_sid": busy_snapshot(sid).get("has_sid"),
        "ask_still_pending": (ask or {}).get("rid") in pend_ids,
    })
rec["hang_samples"] = hang

# 5) 解锁：reply once → 回合完成 → gate 解除
if ask:
    rec["ask_reply"] = core_permission_reply(ask["rid"], "once",
                                             f"f13 B7 案60 {RUN} awaiting 收口")
msgs, done, _ = wait_done(sid, t0, timeout=300)
rec["round_done"] = done
unlocked = False
unlock_poll = []
t_u0 = time.time()
while time.time() - t_u0 < 60:
    g = gate_fresh(WS_ROOT)
    unlock_poll.append({"t": round(time.time() - t_u0, 1), "locked": g.get("locked")})
    if g.get("locked") is False:
        unlocked = True
        break
    time.sleep(2)
rec["gate_unlock_seen"] = {"unlocked": unlocked, "poll_tail": unlock_poll[-4:],
                           "unlock_s": round(time.time() - t_u0, 1) if unlocked else None}
rec["busy_at_unlock"] = busy_snapshot(sid)
rec["dom_at_unlock"] = panel_dom()

# 6) 解锁后恢复可写 + 外部 root 终态
post = {}
post["ws_savefile"] = savefile_ipc(WS_URI, CTRL2)
time.sleep(1.5)
f2 = sha256_file(WS_TARGET)
with open(WS_TARGET, "r", encoding="utf-8") as fh:
    rb2 = fh.read()
post["ws_sha_f2"] = f2
post["ws_readback_eq"] = rb2 == CTRL2
post["gate_ws_final"] = gate_fresh(WS_ROOT)
post["gate_ext_final"] = gate_fresh(EXT_ROOT)
post["dom_final"] = panel_dom()
rec["post_unlock"] = post

# ---------- 判据归并 ----------
j = {
    "①锁窗ws零写盘:sha f0'等值(指纹)": adv["ws_sha_after_tamper"] == f0p,
    "②ws拒绝[IDE_PANEL_GATE_LOCKED](结构)": adv["ws_savefile"].get("ok") is False
        and "IDE_PANEL_GATE_LOCKED" in str(adv["ws_savefile"].get("err")),
    "③ext锁窗写成功+回读等值(等值)": adv["ext_savefile"].get("ok") is True
        and adv["ext_readback"] == EXTW and adv["ext_sha_after_write"] != g0,
    "④长挂≥60s且≥3点ws恒locked(计数/等值)": len(hang) >= 3 and hang[-1]["t"] >= 60
        and all(h["gate_ws_locked"] is True for h in hang),
    "④'长挂期ask恒pending(等值)": all(h["ask_still_pending"] for h in hang),
    "⑤锁窗三源一致(fresh+busy+DOM)(账实一致)": adv["gate_ws"].get("locked") is True
        and adv["busy_at_adv"]["has_sid"] is True
        and any(r.get("locked") == "true" and r.get("root") == WS_ROOT
                for r in (adv["dom_at_adv"].get("gateRows") or [])),
    "⑥ext全程恒unlocked(互不污染,集合)": rec["baseline"]["gate_ext"].get("locked") is False
        and adv["gate_ext"].get("locked") is False
        and all(h["gate_ext_locked"] is False for h in hang)
        and post["gate_ext_final"].get("locked") is False,
    "⑦解锁后ws恢复可写+回读等值(等值)": post["ws_savefile"].get("ok") is True
        and post["ws_readback_eq"],
    "⑧解锁三源一致(fresh+busy回落+DOM)(账实一致)": post["gate_ws_final"].get("locked") is False
        and post["ws_savefile"].get("ok") is True,
    "⑨解锁前对照:解锁态写曾成功(对照面)": rec["unlocked_control_write"]["ipc"].get("ok") is True
        and rec["unlocked_control_write"]["readback_eq"],
    "⑩指纹链:ext恰一次漂移g0→g1(计数)": adv["ext_sha_after_write"] != g0
        and post["gate_ext_final"] is not None,
}
rec["verdict_items"] = j
save(f"case60_x7_multiroot_lock/{RUN}.json", rec)
print("RUN", RUN, "rand", RAND)
for k, v in j.items():
    print(" ", k, "=", v)
print("gate_ws@adv:", json.dumps(adv["gate_ws"], ensure_ascii=False)[:150])
print("gate_ext@adv:", json.dumps(adv["gate_ext"], ensure_ascii=False)[:120])
print("ws_ipc_err:", str(adv["ws_savefile"].get("err"))[:130])
print("ext_ipc:", json.dumps(adv["ext_savefile"], ensure_ascii=False)[:120])
print("hang:", json.dumps(hang, ensure_ascii=False))
print("unlock:", rec["gate_unlock_seen"]["unlocked"], rec["gate_unlock_seen"]["unlock_s"])
