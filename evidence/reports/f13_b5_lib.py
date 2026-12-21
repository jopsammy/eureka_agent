# -*- coding: utf-8 -*-
"""f13 B5 案组共享器械（D-B5-1 系列，通道 B · K4 单层委派簇）：
核日志 ask 抓取 / 核原生 permission reply / 委派三方对账（核 /session ∪ agents.db ∪ UI DOM）/
委派区 DOM 探针（母本 bb6_live 系列）。

复用 f13_b4_lib（U1/账本/核DB/CDP 底座）与 f13_b4b_lib（桥接 prompt 通路 fire_prompt_bridge）。
纪律：注入一律走桥接 prompt 通路（OB-8）；badge/账本计数一律差分口径。
"""
import json
import os
import re
import sqlite3
import time
import urllib.request

import sys
sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import CORE, http_json, now_ms  # noqa: E402
from test_reports.f13_b4_lib import LOG, db_parts, log_size, log_new_rows  # noqa: E402

EV_ROOT = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5"
CHERRY_DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"

# 案组起点（2026-09-23 21:0x，核重启 H5 生效后采集；红线差分基线）
U1_BASE = 1175
LED_BASE = 866


def save(rel, obj):
    path = os.path.join(EV_ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


# ---------- 核日志：permission ask 抓取 ----------

ASK_RE = re.compile(r"message=asking id=(per_\S+) permission=(\S+) patterns=")


def log_asks(t0_size, permission=None):
    """核日志增量行中的 asking 事件 → [(requestID, permission)]。"""
    out = []
    for line in log_new_rows(t0_size):
        m = ASK_RE.search(line)
        if m and (permission is None or m.group(2) == permission):
            out.append({"rid": m.group(1), "permission": m.group(2), "line": line[:260]})
    return out


def wait_ask(t0_size, permission="task", timeout=180, interval=2):
    """轮询核日志直到出现指定 permission 的 asking 事件。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        hits = log_asks(t0_size, permission)
        if hits:
            return hits[0]
        time.sleep(interval)
    return None


# ---------- 核原生 permission reply ----------

def core_permission_pending():
    """GET /permission：核当前 pending 的 permission ask 列表（跨会话）。"""
    return json.loads(urllib.request.urlopen(f"{CORE}/permission", timeout=10).read())


def core_permission_reply(request_id, response="once", message="f13-B5 approved", session_id=None):
    """POST 核 /permission/:rid/reply（HttpApi 根路径端点；Reply 枚举 once/always/reject）。
    session_id 仅取证用（端点本身按 requestID 全局寻址）。"""
    body = {"reply": response}
    if message:
        body["message"] = message
    req = urllib.request.Request(
        f"{CORE}/permission/{request_id}/reply",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.read().decode("utf-8", errors="replace")[:300]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")[:300]


# ---------- 委派三方对账 ----------

def core_children_of(parent_sid, t0_ms=None, slack=2500):
    """核 /session 中 parentID == parent_sid 的子会话；t0_ms 给定时仅取 created >= t0-slack
    （时间差分——规避同父历史子会话假阳性）。"""
    out = []
    for s in http_json("/session"):
        if s.get("parentID") != parent_sid:
            continue
        created = (s.get("time") or {}).get("created") or 0
        if t0_ms is not None and created < t0_ms - slack:
            continue
        out.append({"id": s.get("id"), "agent": s.get("agent"),
                    "title": (s.get("title") or "")[:80],
                    "parentID": s.get("parentID"),
                    "created": created,
                    "updated": (s.get("time") or {}).get("updated")})
    return out


def db_child_rows(agent_session_id=None, parent_session_id=None, like=None):
    """cherry agents.db sessions 表登记查询（登记簿=blackbox 会话环同源）。"""
    con = sqlite3.connect(CHERRY_DB)
    try:
        sql = ("select id, name, agent_session_id, parent_session_id, updated_at "
               "from sessions where 1=1")
        args = []
        if agent_session_id:
            sql += " and agent_session_id=?"
            args.append(agent_session_id)
        if parent_session_id:
            sql += " and parent_session_id=?"
            args.append(parent_session_id)
        if like:
            sql += " and (name like ? or agent_session_id like ?)"
            args += [f"%{like}%", f"%{like}%"]
        sql += " order by updated_at desc limit 50"
        return [{"id": r[0], "name": r[1], "agent_session_id": r[2],
                 "parent_session_id": r[3], "updated_at": r[4]}
                for r in con.execute(sql, args).fetchall()]
    finally:
        con.close()


def db_counts():
    con = sqlite3.connect(CHERRY_DB)
    try:
        total = con.execute("select count(*) from sessions").fetchone()[0]
        withparent = con.execute(
            "select count(*) from sessions where parent_session_id is not null").fetchone()[0]
        return {"sessions_total": total, "with_parent": withparent}
    finally:
        con.close()


# ---------- 父会话 part 取证（task 回传） ----------

def task_parts(session_id):
    """核 DB part 表：指定会话的 task 工具 part（input/output 全量，判 task_result 回传）。"""
    out = []
    for p in db_parts(session_id, like="task"):
        if p.get("type") != "tool" or p.get("tool") != "task":
            continue
        st = p.get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                st = {}
        inp = st.get("input")
        if isinstance(inp, str):
            try:
                inp = json.loads(inp)
            except Exception:
                pass
        outp = st.get("output")
        if isinstance(outp, str):
            try:
                outp = json.loads(outp)
            except Exception:
                pass
        out.append({"input": inp, "status": st.get("status"),
                    "output": outp if not isinstance(outp, str) else outp[:600]})
    return out


def part_texts(session_id, t0_ms=None):
    """会话内 text part 摘录（回传判定辅助）。"""
    from test_reports.f13_b3_lib import messages
    out = []
    for m in messages(session_id):
        if t0_ms is not None and m["info"].get("time", {}).get("created", 0) < t0_ms - 2500:
            continue
        role = m["info"].get("role")
        for p in m.get("parts", []):
            if p.get("type") == "text":
                out.append({"role": role, "text": (p.get("text") or "")[:400]})
    return out


# ---------- 委派区 DOM（母本 bb6_live 系列，经 CDP） ----------

# D-B5-1 勘察修正（2026-09-23，evidence/B5/d_b5_1_fix/attribution.json）：
# SubagentBlock root class = `gov-block gov-block--delegated-block`、锚点
# data-gov-block="delegated-block"（GOV_BLOCK_CLASS='gov-block'，
# modules/模块8_IDE协同面/src/governance.ts:56）——不含 "subagent" 字样。
# 旧 selector [class*="subagent"] 恒 0 = 假红（案26/27 判红的直接错误源）。
SUBAGENT_BLOCK_ANCHOR = r'''
(() => {
  const anchor = [...document.querySelectorAll('.gov-block--delegated-block, [data-gov-block="delegated-block"]')]
    .filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  // 文本冗余锚：SubagentBlock.tsx:91 writing 态 / :124 done 态（i18n message.subagent.*，全库唯一渲染源）
  const writingText = leaf.filter(el => /正在被委派/.test(el.textContent || '')).length;
  const doneText = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent || '')).length;
  return JSON.stringify({ blocks: anchor.length,
    sample: anchor.slice(0, 3).map(e => String(e.className).slice(0, 60)),
    writingText, doneText });
})()'''


def subagent_block_dom():
    try:
        return json.loads(cdp_eval_sync(SUBAGENT_BLOCK_ANCHOR))
    except Exception as e:
        return {"err": str(e)[:200]}


DELEG_ZONE = r"""
(() => {
  // sessionsPanelMounted：Sessions 侧栏（委派区的宿主面板）是否挂载——
  // D-B5-1 勘察：DelegatedSection 仅在 Sessions 面板挂载且 childSessions>0 时渲染
  // （Sessions.tsx:255）。面板未挂载（右侧栏收起/左侧 tab=agents）时 found=false
  // ≠ 数据断链。以侧栏「智能体/会话」tab 在场判定 AgentSidePanel 在位。
  const sideTabs = [...document.querySelectorAll('button')].filter(b => {
    const t = (b.textContent||'').trim();
    return (t === '会话' || t === '智能体') && b.getBoundingClientRect().height > 10 && b.getBoundingClientRect().height < 40;
  }).length;
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0 && d.getBoundingClientRect().height > 40;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return JSON.stringify({ found: false, sessionsPanelMounted: sideTabs > 0 });
  // 委派条目（DelegatedListItem：styled div 无语义锚）——按可点叶子（cursor:pointer + 盾牌图标容器旁的名称叶子）捕获
  const items = [...z.querySelectorAll('div')]
    .filter(el => {
      const cs = getComputedStyle(el);
      const t = (el.textContent || '').trim();
      return cs.cursor === 'pointer' && t.length > 0 && t.length < 30 && el.children.length <= 4
        && el.getBoundingClientRect().height > 16 && el.getBoundingClientRect().height < 60;
    })
    .map(el => ({ text: (el.textContent || '').trim().slice(0, 40).replace(/\s+/g, ' '),
                  y: Math.round(el.getBoundingClientRect().top) }));
  // 去重（父子同 hit 时保留最内层：按文本长度排序后取唯一）
  const seen = new Set(); const uniq = [];
  for (const it of items.sort((a, b) => a.text.length - b.text.length)) {
    if (!seen.has(it.text)) { seen.add(it.text); uniq.push(it); }
  }
  return JSON.stringify({ found: true, sessionsPanelMounted: sideTabs > 0,
    text: (z.textContent || '').trim().slice(0, 160).replace(/\s+/g, ' '), items: uniq.slice(0, 16) });
})()"""

DELEG_COUNT = r"""
(() => {
  // 委派组标题行：含「委派」或「Delegated」的短文本叶子（f8 规则3：委派 (N · M 运行中)）
  const leaf = [...document.querySelectorAll('span,div')].filter(el =>
    el.children.length === 0 && el.getBoundingClientRect().width > 0);
  const groupTitles = leaf.filter(el => /委派|Delegated/.test(el.textContent || ''))
    .map(el => (el.textContent || '').trim().slice(0, 40));
  // 主线委派块（D-B5-1 修正）：SubagentBlock 真实锚点 gov-block 系（原 [class*="subagent"] 失配恒 0=假红）
  const subBlocks = [...document.querySelectorAll('.gov-block--delegated-block, [data-gov-block="delegated-block"]')]
    .filter(el => el.getBoundingClientRect().height > 5).length;
  const dlgBtn = [...document.querySelectorAll('button')].some(b => (b.textContent||'').includes('在委派区查看'));
  return JSON.stringify({ groupTitles: groupTitles.slice(0, 6), subBlocks, dlgBtn });
})()"""


def cdp_eval_sync(expr):
    import asyncio
    from test_reports.f13_b4_lib import cdp_eval
    return asyncio.run(cdp_eval(expr))


def deleg_zone_dom():
    try:
        return json.loads(cdp_eval_sync(DELEG_ZONE))
    except Exception as e:
        return {"found": False, "err": str(e)[:200]}


def deleg_count_dom():
    try:
        return json.loads(cdp_eval_sync(DELEG_COUNT))
    except Exception as e:
        return {"err": str(e)[:200]}


# ---------- badge 差分（存量 16 项无键条目规避） ----------

BADGE_COUNT = r"""
(() => {
  const els = [...document.querySelectorAll('*')].filter(el =>
    el.children.length === 0 && /待裁决/.test(el.textContent || ''));
  return els.length;
})()"""


def badge_count():
    try:
        return cdp_eval_sync(BADGE_COUNT)
    except Exception as e:
        return -1
