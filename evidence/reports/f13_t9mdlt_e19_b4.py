# -*- coding: utf-8 -*-
"""f13 E19 通道B B4：断桥（GES 断）→ 窗口内 DB 注入子行 → guardian 恢复 → focus 边沿 → 委派区补偿出现。

设计依据：变更档 §二.2-3（useChildSessions GES 断连补偿：window focus + visibilitychange→visible
边沿触发 reload——renderer 无 GES 可订阅边沿，J.1 §5.2-4 勘察）；窗口 15s（OB-26 B1 实测
kill→重启 4.146s ×3.6）。
纪律：DB 注入类操作先快照（PARENT_A 子行行级记录）后注入，终态还原并对照。
"""
import asyncio
import hashlib
import json
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
PARENT_A = "session_1790592000160_7v1746jts"
INJ_ID = f"session_b4test_{int(time.time())}"
INJ_NAME = "B4补偿活测注入行"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b4.json")

result = {"probe": "e19_b4", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "inj_id": INJ_ID}


def bridge_pid():
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "127.0.0.1:8770" in line and "LISTENING" in line:
            return int(line.split()[-1])
    return None


def bridge_alive():
    try:
        r = urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=3)
        return r.status == 200
    except Exception:
        return False


def snapshot_children():
    """行级快照：PARENT_A 子行的 (id, name, source) + 全表行数。"""
    con = sqlite3.connect(AG, timeout=10)
    cur = con.cursor()
    rows = cur.execute(
        "SELECT id, name, source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    total = cur.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    con.close()
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    return {"rows": rows, "total": total, "sha256": digest}


def inject_child():
    con = sqlite3.connect(AG, timeout=10)
    cur = con.cursor()
    agent_id, model = cur.execute("SELECT agent_id, model FROM sessions WHERE id=?", (PARENT_A,)).fetchone()
    cur.execute(
        "INSERT INTO sessions (id, agent_type, agent_id, name, description, accessible_paths, instructions, "
        "model, plan_model, small_model, mcps, allowed_tools, configuration, created_at, updated_at, "
        "slash_commands, sort_order, agent_session_id, parent_session_id, source) "
        "VALUES (?, 'eureka', ?, ?, NULL, NULL, NULL, ?, NULL, NULL, NULL, NULL, '{}', "
        "strftime('%s','now')*1000, strftime('%s','now')*1000, NULL, 0, NULL, ?, 'delegation')",
        (INJ_ID, agent_id, INJ_NAME, model, PARENT_A),
    )
    con.commit()
    n = cur.execute("SELECT COUNT(*) FROM sessions WHERE parent_session_id=?", (PARENT_A,)).fetchone()[0]
    con.close()
    return {"injected": INJ_ID, "children_n": n}


def restore(snapshot):
    con = sqlite3.connect(AG, timeout=10)
    cur = con.cursor()
    cur.execute("DELETE FROM sessions WHERE id=?", (INJ_ID,))
    con.commit()
    rows = cur.execute(
        "SELECT id, name, source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    total = cur.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    con.close()
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    return {"restored": True, "digest_match": digest == snapshot["sha256"],
            "total_match": total == snapshot["total"]}


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    snap = snapshot_children()
    result["snapshot"] = {"n": len(snap["rows"]), "sha256": snap["sha256"][:16], "total": snap["total"]}

    bpid = bridge_pid()
    result["bridge_pid"] = bpid
    assert bpid, "桥 pid 未找到"

    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        return {"exc": json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:300]}
                    return r.get("result", {}).get("value")

        read_deleg = ("(() => { const section = document.querySelector('[data-testid=\"delegated-section\"]');"
                      " if (!section) return {present:false};"
                      " const titles = [...new Set([...section.querySelectorAll('[title]')].map(e => e.title).filter(Boolean))];"
                      " const leafs = [...new Set([...section.querySelectorAll('*')].filter(e => e.children.length===0"
                      " && (e.textContent||'').trim().length>1).map(e => (e.textContent||'').trim().slice(0,40)))];"
                      " return { present:true, titles, leafs }; })()")

        s0 = await ev(read_deleg)
        result["baseline_deleg"] = s0
        base_has_inj = any(INJ_NAME in (t or "") or INJ_NAME in (l or "") for t in (s0.get("titles") or []) for l in (s0.get("leafs") or []))
        result["baseline_has_injection"] = base_has_inj
        assert not base_has_inj, "基线已含注入行（异常）"

        # 1) kill 桥（GES 断）
        subprocess.run(["taskkill", "/PID", str(bpid), "/T", "/F"], capture_output=True)
        await asyncio.sleep(1.0)
        result["bridge_killed"] = not bridge_alive()

        # 2) 断窗内 DB 注入子行（主进程直写语义模拟——无 GES 广播）
        result["inject"] = inject_child()

        # 3) 断窗内观测：委派区应无注入行（无广播 → 无 reload 触发）
        await asyncio.sleep(1.0)
        during = await ev(read_deleg)
        during_has = any(INJ_NAME in (l or "") for l in (during.get("leafs") or []))
        result["during_outage_has_injection"] = during_has

        # 4) guardian 恢复桥（kill→重启 4.146s 底噪；窗口 20s）
        t0 = time.time()
        recovered_s = None
        while time.time() - t0 < 20:
            if bridge_alive():
                recovered_s = round(time.time() - t0, 2)
                break
            await asyncio.sleep(0.5)
        result["bridge_recovered_s"] = recovered_s

        # 5) 恢复后未触发任何会话切换——「15s 内无用户交互」裸等待观测（J.3 预告形态）
        t0 = time.time()
        spontaneous = None
        while time.time() - t0 < 15:
            s = await ev(read_deleg)
            if any(INJ_NAME in (l or "") for l in (s.get("leafs") or [])):
                spontaneous = round(time.time() - t0, 2)
                break
            await asyncio.sleep(1.0)
        result["spontaneous_appear_s"] = spontaneous  # 预期 None（无 focus 边沿不补偿——形态登记）

        # 6) focus 边沿（E19 修复⑤：window focus → reload）
        await ev("window.dispatchEvent(new Event('focus'))")
        t0 = time.time()
        appear_s = None
        final = None
        while time.time() - t0 < 15:
            final = await ev(read_deleg)
            if any(INJ_NAME in (l or "") for l in (final.get("leafs") or [])):
                appear_s = round(time.time() - t0, 2)
                break
            await asyncio.sleep(0.6)
        result["after_focus_appear_s"] = appear_s
        result["final_deleg"] = final

    # 7) DB 还原 + 快照对照
    result["restore"] = restore(snap)

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("bridge_pid", "bridge_killed", "inject", "during_outage_has_injection",
                                             "bridge_recovered_s", "spontaneous_appear_s", "after_focus_appear_s",
                                             "restore")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
