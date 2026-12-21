# -*- coding: utf-8 -*-
"""F19 Task2 E1 · R1 先红 live 观测（CDP 锁互斥 · 与 Task4 并行段共享 9333）。

观测面（popper-sword 步骤②：探头=store SUBAGENT 块投影；基线=修前行为快照）：
  - store messageBlocks 中全部 SUBAGENT 块（status/decision/childSessionId/updatedAt）
  - restored 族签名 = decision 前缀「状态对账：历史会话重放」
  - 红侧签名（修前缺陷形态）= restored 族块 status=='failed'（假失败）
  - 核态证据链 = childSessionId(行id) --agents.db--> agent_session_id(核id)
        --GET /session/{id}/message--> 子会话真实产出（assistant 消息在场 = 已运行完成）

器械自检（AGENTS.md §4.13）：S1 CDP 往返 / S2 store 可达 / S3 锚点命中>0 / S4 核+DB 可达。
任一不成立 ⇒ overall=None（当前不可判定），不得报产品红绿。

用法：python e1_r1_live_red.py [--tag red|green|ablate]（输出 e1_case1_live_<tag>.json）
"""
import argparse
import asyncio
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.join(HERE, "..", "f16_live")
sys.path.insert(0, os.path.abspath(F16))

from e1_cdp_lib import connect_page, log  # noqa: E402
import e3_lock  # noqa: E402  复用 F16 锁（同一 cdp_run.lock 单点互斥）

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
RESTORED_PREFIX = "状态对账：历史会话重放"

STORE_BLOCKS_JS = r"""(() => {
  const st = window.store && window.store.getState && window.store.getState();
  if (!st || !st.messageBlocks) return { ok: false, reason: 'store-or-messageBlocks-absent' };
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, messageId: b.messageId, status: b.status,
                 decision: b.decision || null, childSessionId: b.childSessionId || null,
                 failureReason: b.failureReason || null,
                 createdAt: b.createdAt, updatedAt: b.updatedAt || null });
    }
  }
  return { ok: true, blocks: out };
})()"""


def row_to_kernel_map():
    """行 id → 核 id（agents.db sessions.agent_session_id；E3 id 空间归一的 DB 通道）。"""
    try:
        c = sqlite3.connect(AGENTS_DB)
        rows = list(c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL"))
        c.close()
        return {r[0]: r[1] for r in rows}, None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def kernel_session_msgs(kernel_id):
    """核深查：子会话消息（assistant 产出在场性 = 已运行证据）。异常 ⇒ None。"""
    try:
        with urllib.request.urlopen(f"{CORE}/session/{kernel_id}/message", timeout=6) as r:
            data = json.loads(r.read())
        msgs = data if isinstance(data, list) else data.get("messages") or []
        roles = {}
        last_text_len = 0
        for m in msgs:
            roles[m.get("role")] = roles.get(m.get("role"), 0) + 1
            for p in m.get("parts") or []:
                if p.get("type") == "text" and m.get("role") == "assistant":
                    last_text_len += len(str(p.get("text") or ""))
        return {"msg_count": len(msgs), "roles": roles, "assistant_text_len": last_text_len}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:120]}


async def observe(tag):
    doc = {
        "case": "f19_e1_r1_live", "tag": tag,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "invariant": "restored 块不得以 FAILED 呈现（修前=红侧签名：restored∧failed）",
        "evidence": {}, "overall": None,
    }
    lock_owner = f"f19-task2-e1-r1-{tag}"
    # 锁纪律（2026-10-05 事故后加固）：e3_lock 对无 epoch 异构锁（f18 pid 锁）误判陈旧——
    # 此处包一层判龄防御（同 v2 acquire_lock_cautious；本脚本为轻量首 pass，主证据走 v2）。
    def _cautious(owner):
        import time as _t, datetime as _dt
        LOCK = e3_lock.LOCK_PATH
        if not os.path.exists(LOCK):
            return e3_lock.acquire(owner, 120)
        try:
            with open(LOCK, encoding="utf-8") as f:
                info = json.load(f)
        except Exception:  # noqa: BLE001
            info = {}
        if "epoch" in info:
            return e3_lock.acquire(owner, 120)
        ts = info.get("ts_iso") or info.get("ts")
        try:
            age = _t.time() - _dt.datetime.strptime(str(ts)[:19], "%Y-%m-%d %H:%M:%S").timestamp()
        except Exception:  # noqa: BLE001
            return False
        if age > e3_lock.FRESH_S:
            return e3_lock.acquire(owner, 120)
        return False  # 异构新鲜锁 ⇒ 不抢（保守）
    if not _cautious(lock_owner):
        doc["verdict"] = "当前不可判定（CDP 锁不可得或被异构新鲜锁持有）"
        return doc
    try:
        async with connect_page() as cdp:
            sc = {}
            sc["S1_cdp_roundtrip"] = await cdp.eval_js("1+1") == 2
            res = await cdp.eval_js(STORE_BLOCKS_JS)
            sc["S2_store_reachable"] = bool(res.get("ok"))
            blocks = res.get("blocks") or []
            sc["S3_subagent_blocks"] = len(blocks)
            sc["S3_anchor_hit_positive"] = len(blocks) > 0
            r2k, db_err = row_to_kernel_map()
            sc["S4_agents_db"] = r2k is not None or db_err
            try:
                urllib.request.urlopen(f"{CORE}/session", timeout=5)
                sc["S4_kernel"] = True
            except Exception:
                sc["S4_kernel"] = False
            doc["instrument_selfcheck"] = sc
            ok = (sc["S1_cdp_roundtrip"] and sc["S2_store_reachable"]
                  and sc["S3_anchor_hit_positive"] and r2k is not None and sc["S4_kernel"])
            if not ok:
                doc["verdict"] = "当前不可判定（器械自检未过）"
                doc["overall"] = None
                return doc

            restored = [b for b in blocks if (b.get("decision") or "").startswith(RESTORED_PREFIX)]
            hits = [b for b in restored if b.get("status") == "failed"]
            third = [b for b in restored if b.get("status") == "unknown"]
            # 核态证据：restored-failed 块的行id→核id→深查（assistant 产出在场=已运行）
            enriched = []
            for b in hits[:12]:
                kid = r2k.get(b.get("childSessionId") or "")
                enriched.append({
                    "blockId": b["id"][:18], "childSessionId": b.get("childSessionId"),
                    "kernelId": kid, "status": b["status"],
                    "decision": (b.get("decision") or "")[:40],
                    "kernel_msgs": kernel_session_msgs(kid) if kid else None
                })
            doc["evidence"] = {
                "subagent_blocks_total": len(blocks),
                "restored_family": len(restored),
                "restored_failed_hits": len(hits),
                "restored_third_state": len(third),
                "status_histogram": {},
                "red_signature_detail": enriched,
            }
            hist = {}
            for b in restored:
                hist[b.get("status")] = hist.get(b.get("status"), 0) + 1
            doc["evidence"]["status_histogram"] = hist
            # 红 = 修前缺陷形态在场（restored ∧ failed）。tag=red 期望 hits>0；
            # tag=green（修正后）期望 hits==0（第三态或真实终态）。
            if tag == "red":
                doc["overall"] = len(hits) > 0
                doc["verdict"] = "RED 成立（restored 块以 FAILED 呈现 = 假失败缺陷形态）" if hits else "未见红签名（如实记录）"
            else:
                doc["overall"] = len(hits) == 0
                doc["verdict"] = "GREEN（无 restored∧failed 块）" if not hits else "仍有 restored∧failed（红/残留）"
    finally:
        e3_lock.release()
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="red")
    args = ap.parse_args()
    d = asyncio.run(observe(args.tag))
    out = os.path.join(HERE, f"e1_case1_live_{args.tag}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("tag", "overall", "verdict", "instrument_selfcheck")},
                     ensure_ascii=False, indent=1))
    print(json.dumps(d.get("evidence", {}), ensure_ascii=False, indent=1)[:2000])
