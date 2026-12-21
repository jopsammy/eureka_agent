# -*- coding: utf-8 -*-
"""E28 round2：结构性复现 B 态——直接 GET 桥治理端点模拟 agent webfetch 显式上报。

手法（popper-sword 手法库 #7 变因对照 + 结构性触发）：
  人类活测现场证据（bridge.log 13:25:14）显示触发入口 = agent webfetch
  GET /api/governance/checkpoint?ref=<ref>（request_checkpoint_anchor 同步等待拉起）。
  本轮绕过模型行为不确定性，直接 GET 该端点（= agent webfetch 的确定性等价物），
  复现「无 pending 条目 → 无归属 gov_event → subagent-start 键空 → P1-4 丢弃」。

判据（红）：
  R1 bridge.log 增量出现 [probe] subagent publish: type=subagent-start sessionID=None parentSessionId=None
  R2 agents.db 无新 sessions 子行（对照人类活测 13:25:39 键非空组有子行）
  R3 .anchors/ 出现新锚点文件（Homura 真实写盘——「锚点在、委派不可见」现象闭环）

窗口：S2-b 同步等待——GET 返回即事件已发布（秒级）；Homura 写锚点异步，收 30s 窗
（历史现场：13:25:15 拉起 → 13:26:12 写盘，约 1 分钟；本窗口收尾后 anchors 允许
「已拉起但未写完」形态，如实登记）。
产出：evidence/T9N/e28/round2_structural.json
"""
import io
import json
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BRIDGE = "http://127.0.0.1:8770"
BRIDGE_LOG = Path(r"d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log")
AGENTS_DB = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\Data\agents.db")
ANCHORS_DIR = Path(r"d:\eureka_agent\.anchors")
OUT = Path(r"d:\eureka_agent\evidence\T9N\e28\round2_structural.json")

REF = "E28:r2:webfetch-repro"

DB_COLS = "id, agent_id, parent_session_id, source, configuration, name, created_at"


def db_ids():
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute("SELECT id FROM sessions")
        return {r[0] for r in cur.fetchall()}
    finally:
        con.close()


def db_row(sid):
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute(f"SELECT {DB_COLS} FROM sessions WHERE id=?", (sid,))
        r = cur.fetchone()
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, r)) if r else None
    finally:
        con.close()


def anchors_names():
    return {p.name: p.stat().st_mtime for p in ANCHORS_DIR.glob("*.json")}


def log_delta_lines(offset):
    with io.open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as fh:
        fh.seek(offset)
        text = fh.read()
    return text.splitlines()


def main():
    result = {"t_start": time.strftime("%Y-%m-%d %H:%M:%S"), "ref": REF}
    t0 = time.time()

    off0 = BRIDGE_LOG.stat().st_size
    ids0 = db_ids()
    anc0 = anchors_names()
    result["baseline"] = {"log_offset": off0, "db_n": len(ids0), "anchors_n": len(anc0)}

    # ---- 结构性触发：GET 治理端点（agent webfetch 等价物） ----
    url = f"{BRIDGE}/api/governance/checkpoint?ref={urllib.parse.quote(REF)}"
    result["trigger"] = {"url": url}
    try:
        with urllib.request.urlopen(url, timeout=120) as resp:
            body = resp.read().decode("utf-8", errors="replace")[:600]
        result["trigger"]["status"] = resp.status
        result["trigger"]["body"] = body
    except Exception as exc:  # noqa: BLE001
        result["trigger"]["error"] = f"{type(exc).__name__}: {exc}"
    result["t_trigger_done"] = time.strftime("%Y-%m-%d %H:%M:%S")

    # ---- 事件发布即时证据（GET 返回时事件已发布——S2-b 同步等待） ----
    lines = log_delta_lines(off0)
    hit = [ln[-1400:] for ln in lines if ("[probe] subagent publish" in ln
                                          or "Homura" in ln or "已拉起" in ln)]
    result["log_probe_lines_after_trigger"] = hit[:40]

    # ---- Homura 写锚点窗口（30s；历史现场拉起→写盘约 1 分钟，允许未写完形态） ----
    time.sleep(max(0.0, 30.0 - (time.time() - t0)))
    anc1 = anchors_names()
    new_anc = sorted(set(anc1) - set(anc0))
    result["anchors_new"] = new_anc
    result["anchors_new_mtime"] = {n: anc1[n] for n in new_anc}

    ids1 = db_ids()
    new_ids = ids1 - ids0
    result["db_new_ids"] = sorted(new_ids)
    result["db_new_rows"] = {sid: db_row(sid) for sid in new_ids}

    # ---- 判定 ----
    start_empty = any("subagent-start" in ln and "sessionID=None" in ln and "parentSessionId=None" in ln for ln in hit)
    result["verdict"] = {
        "R1_start_published_with_empty_keys": start_empty,
        "R2_db_no_new_child_row": len(new_ids) == 0,
        "R3_anchor_written": len(new_anc) > 0,
    }
    result["verdict"]["B_STATE_REPRODUCED"] = (
        start_empty and len(new_ids) == 0
    )
    result["elapsed_s"] = round(time.time() - t0, 1)
    result["t_end"] = time.strftime("%Y-%m-%d %H:%M:%S")

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": result["verdict"], "anchors_new": new_anc,
                      "db_new": sorted(new_ids),
                      "probe_lines": [h[:220] for h in hit[:12]]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
