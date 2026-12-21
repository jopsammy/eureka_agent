# -*- coding: utf-8 -*-
"""e6c · Task1 核心项：restored 路径构造（免重启）+ V1.1/V1.2/V1.5 + V2.4 第四桶真值采集。

构造链（全部真实产品行为，零进程操作、零重启）：
  1) 基线：五端口 owner 全量去重快照 + Dexie 双子会话 topic 逐块快照 + DOM 词桶
  2) 对每个目标父会话（子会话 = 治理三族连通性探测，Oct 4 历史、本实例未 bridged 未 backfilled）：
     a. 真实点击激活父会话（渲染层订阅 bus）→ b. playwright trusted 输入发暖场消息
        【F19E6C-WARM-x】（invoke 路径注册 relay——ensureReady 在 register 之前，不会提前回填）
        → c. 核侧 needle 反查（注入类自检）→ d. 等回合收口（loadingMap 空）
        → e. 渲染层调 window.api.kernel.ensureReady() → 主侧 ensureReady 成功 → onReady
        → backfill 再武装（EurekaAgentService.ts:3996 接线）→ 新鲜 restored 投递
        → f. 轮询 store 捕获新鲜 restored 块（createdAt > t_trigger，decision 前缀
        「状态对账：历史会话重放」），逐块记状态轨迹（首见态 + 25s 内迁移）
        → g. 逐块 getGovernanceChildStatus 原始返回（C4 反查通道实见）+ 核侧终态代理
        → h. DOM 词桶 Δ + Dexie 落库复核（C3）
  3) 主进程日志通道：tail app 日志「delegation presentation backfill done」摘要行（t_trigger 后增量）。

判据：
  V1.2 第三态存在：新鲜 restored 块首见 status=='unknown' 且 DOM 第三态锚点/文案 Δ>0；
       核态不可经治理通道反查者保持第三态（不锁死证据 = 反查 raw 记录）。
  V1.1 restored 反例绿：新鲜 restored 块无一 FAILED；DOM「委派异常/委派失败」Δ==0。
  V1.5/C4 核态覆盖：若反查命中终态（ok+status 终态）⇒ 块被覆盖 done/failed（记录为覆盖证据）。
  V2.4 第四桶：第三态块不被归入「委派中」（delegating 文案 Δ==0）。
红先证（两跑制）：RED1 断言存在 fresh failed ⇒ 期望 AssertionError；
  RED2 断言无新鲜投递 ⇒ 期望 AssertionError；RED3 断言 DOM 委派异常 Δ>0 ⇒ 期望 AssertionError。
器械自检：S1 connect / S2 store / S4 kernel+db / S5 会话切换 / S7 trusted 输入 /
  S-inject needle 核侧可检索 / S6 新鲜投递 / S9 ensureReady 返回 restarted=false 且 4096 owner PID 不变。
"""
import asyncio
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e5_case_lib import _assert, expect_assert, record, ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import (  # noqa: E402
    GET_ACTIVE_JS, install_trust_probe, get_trust_events, trust_summary,
    type_into_textarea, press_enter, wait_for, LOADING_STATE_JS, SESSION_ITEMS_JS,
)
from e2_human_input import cdp_lock  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
LOG_DIR = os.path.expandvars(r"%APPDATA%\CherryStudioDev\logs")
RESTORED_PREFIX = "状态对账：历史会话重放"
OUT = os.path.join(HERE, "e6c_restored_construct.json")

PARENTS = [
    {"tag": "PB", "sid": "session_1791118518465_sdseqj234",
     "kernel": "ses_ef9044980ffeDIKULw7m6purms",
     "children": {"session_1791118831016_7xtwc35b5": "ses_ef9034704ffer5qs4HcXhsfjWa",
                   "session_1791118831764_u0xb045lq": "ses_ef903454cffefaZnUTJLf5t1aI",
                   "session_1791118840004_hii2a0r1x": "ses_ef903412bffd5xVx6x4yVbZcDx"}},
    {"tag": "PC", "sid": "session_1791118334849_sz8dl5wz1",
     "kernel": "ses_ef9069aa3ffeBHvNa6OvHLrT1f",
     "children": {"session_1791118589826_p151xm6dm": "ses_ef903d440ffej0n9Ib1LfFQBV4",
                   "session_1791118591201_xt6b15yvx": "ses_ef903d22cffdMw4Kks0KR5K7J6",
                   "session_1791118601330_b4qtb23bi": "ses_ef903cea5ffdWoWvtfAXswb03C"}},
]

TOPIC_BLOCKS_JS = r"""(async () => {
  const topic = __TOPIC__;
  // Dexie 逐块（topic 限定）
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dbx = await open('CherryStudio');
  const all = await new Promise((res, rej) => {
    const rq = dbx.transaction('message_blocks', 'readonly').objectStore('message_blocks').getAll();
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dex = (all || []).filter(b => b && b.type === 'subagent'
      && (b.metadata && b.metadata.topicId) === topic)
    .map(b => ({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 createdAt: b.createdAt, decision: (b.decision || '').slice(0, 28) }));
  // store 同 topic 块
  const st = window.store.getState();
  const store = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent' && (b.metadata && b.metadata.topicId) === topic) {
      store.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                   createdAt: b.createdAt, updatedAt: b.updatedAt || null,
                   decision: (b.decision || '').slice(0, 28) });
    }
  }
  return { dexie: dex, store: store };
})()"""

DOM_BUCKETS_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const leaf = (t) => qa('*').filter(e => e.children.length === 0 && (e.textContent || '').trim() === t).length;
  return {
    third_state_anchor: qa('[data-delegation-third-state="restored-unknown"]').length,
    third_state_text: qa('*').filter(e => e.children.length === 0 && ((e.textContent || '').trim().startsWith('历史重放'))).length,
    failed_text_ex: leaf('委派异常'),
    failed_text_grp: qa('*').filter(e => e.children.length === 0 && /个委派失败$/.test((e.textContent || '').trim())).length,
    delegating_text: qa('*').filter(e => e.children.length === 0 && /正在被委派/.test((e.textContent || '').trim())).length,
    delegation_groups: qa('[data-gov-block="delegation-group"]').length,
    delegated_blocks: qa('[data-gov-block="delegated-block"]').length,
    delegated_entries: qa('[data-delegation-role]').length,
  };
})()"""

HIT_SCAN_JS = r"""(() => {
  const ta = document.querySelector('textarea[data-insp-path*="InputbarCore"]')
        || Array.from(document.querySelectorAll('textarea')).find(t => t.getBoundingClientRect().height > 20);
  if (!ta) return { found: false };
  const r = ta.getBoundingClientRect();
  for (let fx = 0.05; fx <= 0.95; fx += 0.05) {
    for (let fy = 0.2; fy <= 0.8; fy += 0.3) {
      const x = r.x + r.width * fx, y = r.y + r.height * fy;
      if (document.elementFromPoint(x, y) === ta) return { found: true, x, y };
    }
  }
  return { found: true, x: null, y: null };
})()"""


async def type_into_textarea_robust(page, text):
    """先扫可命中点 → page.mouse.click（trusted）→ keyboard.type；遮挡则等待重扫，最多 5 轮。"""
    for _ in range(5):
        hit = await ev(page, HIT_SCAN_JS)
        if hit.get("found") and hit.get("x") is not None:
            await page.mouse.click(hit["x"], hit["y"])
            await asyncio.sleep(0.3)
            await page.keyboard.type(text, delay=15)
            return {"found": True, "via": "mouse+keyboard"}
        await asyncio.sleep(2)
    return await type_into_textarea(page, text)  # 兜底：库内 click 路径（可能仍被遮挡）


ENSURE_READY_JS = "(async () => { try { return { ok: true, res: await window.api.kernel.ensureReady() }; } catch (e) { return { ok: false, err: String(e).slice(0, 200) }; } })()"


def port_owners():
    import subprocess
    out = {}
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "$ports=@(5173,9333,23334,4096,8770); $o=@{}; foreach ($p in $ports) { "
         "$c=Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue; "
         "$o[$p]=@($c | Select-Object -ExpandProperty OwningProcess -Unique) }; "
         "$o | ConvertTo-Json -Compress"],
        capture_output=True, encoding="gbk", errors="replace", timeout=30)
    try:
        out = json.loads(r.stdout)
    except Exception:  # noqa: BLE001
        out = {"parse_err": (r.stdout or "")[:200], "stderr": (r.stderr or "")[:200]}
    return out


def kernel_get(path, timeout=6):
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def kernel_needle_in_parent(parent_kernel, needle):
    d = kernel_get(f"/session/{parent_kernel}/message")
    if isinstance(d, dict) and d.get("__err__"):
        return False
    msgs = d if isinstance(d, list) else (d.get("messages") or [])
    return any(needle in json.dumps(m, ensure_ascii=False) for m in msgs)


def kernel_child_terminal(kernel_id):
    """终态代理：session 元 + 消息面（last assistant completed 时间戳存在）。"""
    s = kernel_get(f"/session/{kernel_id}")
    m = kernel_get(f"/session/{kernel_id}/message")
    out = {"session_http": None if not isinstance(s, dict) else (200 if not s.get("__err__") else s["__err__"]),
           "msg_n": len(m) if isinstance(m, list) else None}
    if isinstance(m, list) and m:
        last = m[-1]
        info = last.get("info") or {}
        out["last_role"] = info.get("role")
        out["last_completed"] = (info.get("time") or {}).get("completed")
    return out


def backfill_log_lines(t_since):
    """tail 当日/前日 app 日志中 backfill 摘要行（时间戳 >= t_since 本地时刻）。"""
    lines = []
    for fn in ("app.2026-10-06.log", "app.2026-10-05.108.log"):
        p = os.path.join(LOG_DIR, fn)
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for ln in f:
                    if "delegation presentation backfill" in ln or "delegation backfill" in ln:
                        try:
                            j = json.loads(ln)
                            if (j.get("timestamp") or "") >= t_since:
                                lines.append(j)
                        except Exception:  # noqa: BLE001
                            continue
        except Exception:  # noqa: BLE001
            continue
    lines.sort(key=lambda j: j.get("timestamp") or "")
    return lines


def parse_ms(iso):
    import datetime
    try:
        return datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp() * 1000
    except Exception:  # noqa: BLE001
        return 0.0


async def activate_session(page, sid):
    """真实点击会话条目；兜底 redux dispatch。返回 {ok, via}。"""
    cur = await ev(page, GET_ACTIVE_JS)
    if cur.get("sessionId") == sid:
        return {"ok": True, "via": "already"}
    items = await ev(page, SESSION_ITEMS_JS)
    it = next((i for i in items if i["id"] == sid), None)
    if it:
        try:
            loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
            await loc.scroll_into_view_if_needed(timeout=5000)
            await loc.click(timeout=10000)
            await wait_for(page,
                           f"(() => {{ const c = window.store.getState().runtime.chat;"
                           f" return c.activeSessionIdMap[c.activeAgentId] === {json.dumps(sid)}; }})()",
                           timeout=15, desc=f"active={sid}")
            return {"ok": True, "via": "click"}
        except Exception as e:  # noqa: BLE001
            log(f"click activate failed: {str(e)[:120]} — fallback redux")
    agent = cur.get("agentId") or "agent_1786455138768_4d2dad0c"
    await ev(page, "(() => { window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                   f"payload:{{agentId:'{agent}',sessionId:'{sid}'}}}}); return true; }})()")
    await asyncio.sleep(3)
    after = await ev(page, GET_ACTIVE_JS)
    return {"ok": after.get("sessionId") == sid, "via": "redux", "after": after}


async def run_parent(page, P, doc, evd):
    """单父会话全链。返回该父的 subdoc。"""
    sub = {"tag": P["tag"], "sid": P["sid"], "kernel": P["kernel"]}
    sid = P["sid"]
    topic = f"agent-session:{sid}"

    act = await activate_session(page, sid)
    sub["activate"] = act
    if not act.get("ok"):
        sub["verdict"] = "当前不可判定（S5 会话切换失败）"
        return sub
    await asyncio.sleep(4)  # 消息回灌窗

    base_blocks = await ev(page, TOPIC_BLOCKS_JS.replace("__TOPIC__", json.dumps(topic)), timeout_ms=20000)
    base_dom = await ev(page, DOM_BUCKETS_JS)
    sub["baseline"] = {"dexie_n": len(base_blocks["dexie"]), "store_n": len(base_blocks["store"]),
                        "dexie_statuses": sorted({b["status"] for b in base_blocks["dexie"]}),
                        "dom": base_dom}

    # 暖场消息（invoke → relay 注册）
    needle = f"F19E6C-WARM-{P['tag']}"
    tm = len(await get_trust_events(page))
    ty = await type_into_textarea_robust(
        page, f"【{needle}】只回复两个字母 OK。不要调用任何工具，不要读文件。")
    sub["typed"] = ty
    if not ty.get("found"):
        sub["verdict"] = "当前不可判定（textarea 不在场）"
        return sub
    await press_enter(page)
    sub["t_send"] = time.time()
    # needle 核侧反查（注入类自检）
    t0 = time.time()
    while time.time() - t0 < 90:
        if kernel_needle_in_parent(P["kernel"], needle):
            sub["needle_kernel"] = True
            break
        await asyncio.sleep(3)
    sub.setdefault("needle_kernel", False)
    evs = (await get_trust_events(page))[tm:]
    tr = trust_summary(evs)
    sub["trusted_input"] = {"keydown": (tr.get("by_type", {}).get("keydown", {}).get("trusted") or 0),
                            "input": (tr.get("by_type", {}).get("input", {}).get("trusted") or 0)}
    # 等回合收口
    try:
        await wait_for(page, LOADING_STATE_JS + ".loadingTrue.length === 0", timeout=120,
                       desc="turn complete")
        sub["turn_completed"] = True
    except TimeoutError:
        sub["turn_completed"] = False
    sub["t_turn_done"] = time.time()

    # 触发 backfill（免重启路径：ensureReady → onReady → runDelegationBackfillOnce）
    sub["t_trigger"] = time.time()
    sub["t_trigger_local"] = time.strftime("%Y-%m-%d %H:%M:%S")
    er = await ev(page, ENSURE_READY_JS, timeout_ms=60000)
    sub["ensure_ready"] = er
    sub["pid_4096_after_er"] = port_owners().get("4096")

    # 轮询 store 捕新鲜 restored 块（首见 + 迁移轨迹）
    fresh = {}
    t0 = time.time()
    while time.time() - t0 < 40:
        blk = await ev(page, TOPIC_BLOCKS_JS.replace("__TOPIC__", json.dumps(topic)), timeout_ms=20000)
        for b in blk["store"]:
            if not (b.get("decision") or "").startswith(RESTORED_PREFIX):
                continue
            if parse_ms(b.get("createdAt")) < (sub["t_trigger"] - 5) * 1000:
                continue
            rec = fresh.setdefault(b["id"], {"id": b["id"], "childSessionId": b.get("childSessionId"),
                                              "createdAt": b.get("createdAt"), "seq": []})
            if not rec["seq"] or rec["seq"][-1][1] != b["status"]:
                rec["seq"].append([round(time.time() - sub["t_trigger"], 2), b["status"]])
        if fresh and time.time() - t0 > 20:  # 已捕到 ≥1 且观测窗 ≥20s（覆盖反查覆盖时序）
            break
        await asyncio.sleep(1.5)
    sub["fresh_blocks"] = list(fresh.values())

    # C4 反查通道实见 + 核侧终态代理
    ch = {}
    for cid, kid in P["children"].items():
        raw = await ev(page, "(async () => { try { return await window.api.agentSessionStream"
                             f".getGovernanceChildStatus({json.dumps(cid)}, {json.dumps(sid)});"
                             " } catch (e) { return { __err__: String(e).slice(0,150) }; } })()",
                       timeout_ms=15000)
        ch[cid] = {"kernel": kid, "reconcile_raw": raw, "kernel_terminal": kernel_child_terminal(kid)}
    sub["children"] = ch

    sub["dom_after"] = await ev(page, DOM_BUCKETS_JS)
    after_blocks = await ev(page, TOPIC_BLOCKS_JS.replace("__TOPIC__", json.dumps(topic)), timeout_ms=20000)
    fresh_ids = {b["id"] for b in sub["fresh_blocks"]}
    sub["dexie_fresh_persisted"] = [b for b in after_blocks["dexie"] if b["id"] in fresh_ids]
    sub["dexie_after_n"] = len(after_blocks["dexie"])

    # 判据
    firsts = [b["seq"][0][1] for b in sub["fresh_blocks"] if b["seq"]]
    settled = [b["seq"][-1][1] for b in sub["fresh_blocks"] if b["seq"]]
    d_dom = {k: (sub["dom_after"].get(k, 0) - base_dom.get(k, 0)) for k in base_dom}
    sub["dom_delta"] = d_dom
    covered = [b for b in sub["fresh_blocks"]
               if b["seq"] and b["seq"][-1][1] in ("done", "failed")]
    covered_ok = all(
        (ch.get(b["childSessionId"], {}).get("reconcile_raw") or {}).get("ok")
        and (ch.get(b["childSessionId"], {}).get("kernel_terminal") or {}).get("last_completed")
        for b in covered)
    sub["checks"] = {
        "S6_fresh_delivery": len(sub["fresh_blocks"]) > 0,
        "V12_first_seen_unknown": bool(firsts) and all(s == "unknown" for s in firsts),
        "V11_no_fresh_failed": all(s != "failed" for b in sub["fresh_blocks"] for _, s in b["seq"]),
        "V15_coverage_legit": (len(covered) == 0) or covered_ok,
        "C3_dexie_persisted": len(sub["dexie_fresh_persisted"]) == len(sub["fresh_blocks"]) > 0,
        "V24_no_delegating_delta": d_dom.get("delegating_text", 0) == 0,
        "DOM_third_state_delta_pos": (d_dom.get("third_state_anchor", 0) > 0
                                      or d_dom.get("third_state_text", 0) > 0),
        "DOM_failed_text_delta_0": (d_dom.get("failed_text_ex", 0) == 0
                                    and d_dom.get("failed_text_grp", 0) == 0),
    }
    return sub


async def main():
    doc = {"case": "e6c_restored_construct", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "overall": None, "evidence": [], "parents": []}
    evd = doc["evidence"]
    doc["env_window"] = ensure_dev_window_visible()
    doc["pid_baseline"] = port_owners()
    async with cdp_lock("f19-task6-e6c-restored", expected_seconds=900):
        async with pw_connect() as w:
            page = w.page
            sc = {"S1_connect": True}
            st0 = await ev(page, "(() => ({ob: localStorage.getItem('onboarding-completed'), hash: location.hash}))()")
            if st0.get("hash") != "#/agents":
                await ev(page, "location.hash='#/agents'")
                await asyncio.sleep(4)
            sc["S4_kernel"] = isinstance(kernel_get("/session"), list)
            c = sqlite3.connect(AGENTS_DB)
            sc["S4_agents_db"] = bool(list(c.execute("SELECT 1 FROM sessions LIMIT 1")))
            c.close()
            doc["active0"] = await ev(page, GET_ACTIVE_JS)
            await install_trust_probe(page)

            for P in PARENTS:
                try:
                    sub = await run_parent(page, P, doc, evd)
                except Exception as e:  # noqa: BLE001
                    sub = {"tag": P["tag"], "sid": P["sid"], "verdict": "当前不可判定（脚本异常）",
                           "error": str(e)[:300]}
                sc[f"S5_switch_{P['tag']}"] = sub.get("activate", {}).get("ok")
                sc[f"S7_trusted_{P['tag']}"] = (sub.get("trusted_input", {}).get("input") or 0) > 0
                sc[f"S_inject_{P['tag']}"] = bool(sub.get("needle_kernel"))
                sc[f"S6_fresh_{P['tag']}"] = sub["checks"].get("S6_fresh_delivery", False) if "checks" in sub else False
                doc["parents"].append(sub)
                doc["pid_after_" + P["tag"]] = port_owners().get("4096")
                with open(OUT, "w", encoding="utf-8") as f:
                    json.dump(doc, f, ensure_ascii=False, indent=1, default=str)

            # 日志通道：backfill 摘要增量
            t_min = min((p.get("t_trigger_local") for p in doc["parents"] if p.get("t_trigger_local")),
                        default=None)
            doc["backfill_logs"] = backfill_log_lines(t_min) if t_min else []

            # 器械自检
            doc["pid_final"] = port_owners()
            sc["S9_no_kernel_restart"] = (
                doc["pid_baseline"].get("4096") == doc["pid_final"].get("4096")
                and all((p.get("ensure_ready") or {}).get("ok") for p in doc["parents"])
                and all((p.get("ensure_ready", {}).get("res") or {}).get("restarted") is False
                        for p in doc["parents"]))
            doc["instrument_selfcheck"] = sc
            sc_ok = all(sc.get(k) for k in (
                "S1_connect", "S4_kernel", "S4_agents_db", "S9_no_kernel_restart",
                "S5_switch_PB", "S5_switch_PC", "S_inject_PB", "S_inject_PC"))
            if not sc_ok:
                doc["verdict"] = "当前不可判定（器械自检未过）"
                doc["overall"] = None
                with open(OUT, "w", encoding="utf-8") as f:
                    json.dump(doc, f, ensure_ascii=False, indent=1, default=str)
                return doc

            # 汇总判据
            allfresh = [b for p in doc["parents"] for b in p.get("fresh_blocks", [])]
            allchecks = {}
            for p in doc["parents"]:
                for k, v in (p.get("checks") or {}).items():
                    allchecks.setdefault(k, []).append(v)
            v12 = record(evd, "①GREEN(V1.2 第三态存在·restored 路径)",
                         [("新鲜restored块>0", len(allfresh) > 0),
                          ("首见全unknown", all(allchecks.get("V12_first_seen_unknown", [False]))),
                          ("DOM第三态Δ>0", all(allchecks.get("DOM_third_state_delta_pos", [False])))],
                         key_numbers={"fresh": len(allfresh),
                                      "per_parent": {p["tag"]: p.get("checks") for p in doc["parents"]}})
            v11 = record(evd, "①GREEN(V1.1 restored 反例绿·无FAILED)",
                         [("无fresh failed", all(allchecks.get("V11_no_fresh_failed", [False]))),
                          ("DOM委派异常/失败Δ==0", all(allchecks.get("DOM_failed_text_delta_0", [False])))],
                         key_numbers={"dom_delta": {p["tag"]: p.get("dom_delta") for p in doc["parents"]}})
            v15 = record(evd, "①GREEN(V1.5/C4 核态覆盖合法)",
                         [("覆盖块均有反查+核终态证据", all(allchecks.get("V15_coverage_legit", [True])))],
                         key_numbers={"covered": [
                             {"tag": p["tag"], "blocks": [b["seq"] for b in p.get("fresh_blocks", [])
                                                          if b["seq"] and b["seq"][-1][1] in ("done", "failed")]}
                             for p in doc["parents"]]})
            v24 = record(evd, "①GREEN(V2.4 第四桶·restored 不归委派中)",
                         [("delegating文案Δ==0", all(allchecks.get("V24_no_delegating_delta", [False]))),
                          ("第三态锚点或文案Δ>0", all(allchecks.get("DOM_third_state_delta_pos", [False])))])
            c3 = record(evd, "①GREEN(C3 落库幂等·新鲜块落Dexie)",
                        [("fresh块全落库", all(allchecks.get("C3_dexie_persisted", [False])))],
                        key_numbers={"dexie_fresh": {p["tag"]: len(p.get("dexie_fresh_persisted", []))
                                                     for p in doc["parents"]}})

            # RED 反事实（两跑制）
            r1 = expect_assert(
                lambda: _assert(any(s == "failed" for b in allfresh for _, s in b["seq"]),
                                "counterfactual held: 无 fresh failed"),
                "②RED反事实(断言存在fresh failed块)", evd)
            r2 = expect_assert(
                lambda: _assert(len(allfresh) == 0, "counterfactual held: 无新鲜投递"),
                "②RED反事实(断言无新鲜投递)", evd)
            r3 = expect_assert(
                lambda: _assert(any((p.get("dom_delta") or {}).get("failed_text_ex", 0) > 0
                                    for p in doc["parents"]), "counterfactual held: 委派异常Δ==0"),
                "②RED反事实(断言DOM委派异常Δ>0)", evd)

            doc["i8_steps"] = {"1_green": bool(v12 and v11 and v15 and v24 and c3),
                               "2_red_counterfactual": bool(r1 and r2 and r3)}
            doc["overall"] = bool(doc["i8_steps"]["1_green"] and doc["i8_steps"]["2_red_counterfactual"])
            doc["verdict"] = "GREEN" if doc["overall"] else "见分项"
            # 还原初始活动会话（礼貌）
            try:
                sid0 = (doc.get("active0") or {}).get("sessionId")
                if sid0:
                    await activate_session(page, sid0)
            except Exception:  # noqa: BLE001
                pass
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict", "instrument_selfcheck")}, ensure_ascii=False, indent=1))
    for p in d.get("parents", []):
        print(p["tag"], json.dumps(p.get("checks"), ensure_ascii=False))
        print("  fresh:", [(b["childSessionId"], b["seq"]) for b in p.get("fresh_blocks", [])])
        print("  dom_delta:", p.get("dom_delta"))
    print("backfill_logs:", json.dumps(d.get("backfill_logs"), ensure_ascii=False)[:600])
