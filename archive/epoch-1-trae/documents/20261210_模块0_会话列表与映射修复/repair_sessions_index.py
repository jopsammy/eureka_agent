#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
repair_sessions_index.py —— 一次性清洗「会话列表污染」与「断映射」。
变更档：.trae/documents/20261210_模块0_会话列表污染与用户消息投影修复.md

★ 不自动执行。默认 **dry-run**（只读、只打印将改动行，不写库）。
★ --apply 才写库；写前**先备份** .db 副本（校验行数）；**幂等**（重复跑不会二次改动）。
★ 只治"存量数据"。根治（新会话不再污染）需重启后由已修代码维护。

三层数据（默认路径，可 --agents-db/--index-db/--truth-db 覆盖）：
- agents.db        本地会话内容真相源（sessions 表）        —— 归属/父子/source 权威
- sessions.index.db 左侧会话栏列表源（root_sessions 表）    —— 展示投影
- truth_eureka.db   核真相（rm_session）                     —— 判定 kernel 是否仍存活

动作（--apply 时）：
  [A] root_sessions：**墓碑**(deleted=1) 所有「非当前真实根用户会话」的行——
      判定"真实根"= id 在 agents.db 且 parent_session_id IS NULL 且 source=='user'。
      其余（目录独有/子会话/治理/委派/fork/同 kernel 重复）一律墓碑 → 从左侧移除。
      * 不物理删除：deleted=1 可撤；备份保留原文。
  [B] agents.db 11 条 agent_session_id='' 的断映射：若 root_sessions 同 id 有非空 asid
      且该 asid 在 truth_eureka.rm_session 中存在 → 回填 agent_session_id（真修复）；
      否则报告"不可修（核会话已丢失）"，**绝不臆造 kernel id**（需 --fix-agent-mappings）。

用法：
  python repair_sessions_index.py                 # dry-run（推荐先跑）
  python repair_sessions_index.py --apply         # 执行 [A] 清洗 + 备份
  python repair_sessions_index.py --apply --fix-agent-mappings  # 追加 [B]
建议：**关闭 EurekaGui（避免库被占用）后再 --apply**；WAL 下 busy_timeout=5000 兜底。
"""
from __future__ import annotations
import argparse
import os
import shutil
import sqlite3
import sys
import time


def _ro_conn(path: str) -> sqlite3.Connection:
    uri = "file:" + path.replace("\\", "/") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _rw_conn(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def _backup(path: str) -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = f"{path}.bak.{stamp}"
    if os.path.exists(dst):
        dst = f"{path}.bak.{stamp}.{os.getpid()}"
    # WAL 安全：用 sqlite backup API 生成一致副本。文件级 shutil.copy2 仅复制主
    # .db，源库若处 WAL 模式会漏掉 -wal 中已提交事务 → 行数失配 / 备份不完整
    # （2026-12-10 实证：root_sessions 行数一致性校验失败）。backup API 由 SQLite
    # 保证快照一致性，包含 WAL 内已提交内容。
    src = sqlite3.connect(path)
    try:
        src.execute("PRAGMA busy_timeout=5000")
        bak = sqlite3.connect(dst)
        try:
            src.backup(bak)
            def cnt(conn, tbl):
                try: return conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                except sqlite3.Error: return None
            for tbl in ("sessions", "root_sessions"):
                if cnt(src, tbl) is not None:
                    assert cnt(src, tbl) == cnt(bak, tbl), f"backup integrity fail: {tbl}"
        finally:
            bak.close()
    finally:
        src.close()
    return dst


def load_agents(path: str):
    conn = _ro_conn(path)
    try:
        rows = conn.execute(
            "SELECT id, parent_session_id, source, agent_session_id, workspace_key FROM sessions"
        ).fetchall()
    finally:
        conn.close()
    # id -> dict
    return {
        r[0]: {"parent": r[1], "source": r[2], "asid": (r[3] or "").strip(), "workspace": r[4]}
        for r in rows
    }


def load_truth_alive(path: str) -> set[str]:
    if not os.path.exists(path):
        print(f"  [warn] truth db 不存在，跳过存活判定：{path}")
        return set()
    conn = _ro_conn(path)
    try:
        return {r[0] for r in conn.execute("SELECT session_id FROM rm_session").fetchall()}
    finally:
        conn.close()


def is_genuine_root(agents: dict, rid: str) -> bool:
    a = agents.get(rid)
    if not a:
        return False
    return (a["parent"] is None or a["parent"] == "") and a["source"] == "user"


def main(argv=None):
    ap = argparse.ArgumentParser(description="清洗会话列表污染与断映射（默认 dry-run）")
    ap.add_argument("--agents-db", default=os.path.join(
        os.path.expandvars(r"%APPDATA%"), "EurekaAgent", "Data", "agents.db"))
    ap.add_argument("--index-db", default=r"D:\eureka_agent\.eureka\sessions.index.db")
    ap.add_argument("--truth-db", default=r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db")
    ap.add_argument("--apply", action="store_true", help="真正写库（先备份）；缺省 dry-run")
    ap.add_argument("--fix-agent-mappings", action="store_true", help="追加回填 agents.db 空 agent_session_id")
    args = ap.parse_args(argv)

    for p in (args.agents_db, args.index_db):
        if not os.path.exists(p):
            print(f"[FATAL] 缺库：{p}"); return 2

    agents = load_agents(args.agents_db)
    truth_alive = load_truth_alive(args.truth_db)

    # ---- 读 root_sessions（只读，dry-run 与 apply 共用计划）----
    ic = _ro_conn(args.index_db)
    try:
        idx_rows = ic.execute(
            "SELECT id, name, source, parent_session_id, agent_session_id, deleted, content_state "
            "FROM root_sessions"
        ).fetchall()
    finally:
        ic.close()

    to_tombstone = []          # 目录行 id 列表
    keep = 0
    for rid, name, source, parent, asid, deleted, cstate in idx_rows:
        if deleted == 1:
            continue  # 已墓碑，跳过（幂等）
        if is_genuine_root(agents, rid):
            keep += 1
            continue
        to_tombstone.append((rid, name, source, parent, asid))

    # ---- [B] 11 条空 asid 的断映射计划 ----
    idx_asid_by_id = {}
    for rid, name, source, parent, asid, deleted, cstate in idx_rows:
        if asid and str(asid).strip():
            idx_asid_by_id[rid] = str(asid).strip()
    fixable, unfixable = [], []
    for rid, a in agents.items():
        if a["asid"] == "":
            cand = idx_asid_by_id.get(rid)
            if cand and (not truth_alive or cand in truth_alive):
                fixable.append((rid, cand))
            else:
                unfixable.append((rid, cand))

    print("=" * 66)
    print(f"模式: {'APPLY(写库)' if args.apply else 'DRY-RUN(只读)'}")
    print(f"agents.db sessions: {len(agents)}  | root_sessions 总行: {len(idx_rows)}")
    print(f"[A] 保留真实根: {keep}  | 待墓碑(污染/子会话/孤儿/重复): {len(to_tombstone)}")
    print(f"[B] agents.db 空 asid 断映射: 可回填 {len(fixable)}  | 不可修 {len(unfixable)}")
    print("-" * 66)
    print("[A] 待墓碑样例（前 12）：")
    for rid, name, source, parent, asid in to_tombstone[:12]:
        why = []
        if rid not in agents: why.append("agents无行/孤儿")
        else:
            a = agents[rid]
            if not (a["parent"] is None or a["parent"] == ""): why.append("有父")
            if a["source"] != "user": why.append(f"source={a['source']}")
        print(f"   - {rid:36s} name={name[:16]!r:20s} src={source} why={','.join(why) or '非根'}")
    if len(to_tombstone) > 12:
        print(f"   ... 其余 {len(to_tombstone)-12} 行")
    print("[B] 可回填样例：", fixable[:8])
    print("[B] 不可修样例：", unfixable[:8])

    if not args.apply:
        print("-" * 66)
        print("DRY-RUN 结束：未写任何库。确认无误后加 --apply 执行（建议先关闭 GUI）。")
        return 0

    # ---- APPLY：备份 ----
    print("-" * 66)
    b1 = _backup(args.index_db); print(f"[备份] {b1}")
    b2 = None
    if args.fix_agent_mappings and fixable:
        b2 = _backup(args.agents_db); print(f"[备份] {b2}")

    # ---- [A] 墓碑 ----
    wc = _rw_conn(args.index_db)
    n_tomb = 0
    try:
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        with wc:  # 事务
            for rid, *_ in to_tombstone:
                cur = wc.execute(
                    "UPDATE root_sessions SET deleted=1, updated_at=? "
                    "WHERE id=? AND deleted=0", (now, rid))
                n_tomb += cur.rowcount
    finally:
        wc.close()
    print(f"[A] 已墓碑 {n_tomb} 行（deleted=1，可撤，备份在 {b1}）")

    # ---- [B] 回填 agents.db ----
    n_fix = 0
    if args.fix_agent_mappings and fixable:
        ac = _rw_conn(args.agents_db)
        try:
            now = time.strftime("%Y-%m-%dT%H:%M:%S")
            with ac:
                for rid, asid in fixable:
                    cur = ac.execute(
                        "UPDATE sessions SET agent_session_id=?, updated_at=? "
                        "WHERE id=? AND (agent_session_id IS NULL OR agent_session_id='')",
                        (asid, now, rid))
                    n_fix += cur.rowcount
        finally:
            ac.close()
        print(f"[B] 已回填 agents.db 断映射 {n_fix} 行（备份在 {b2}）")
    elif args.fix_agent_mappings:
        print("[B] 无可回填项")

    # ---- 幂等自检：再算一遍应剩 0 ----
    ic = _ro_conn(args.index_db)
    try:
        remaining = 0
        for rid, name, source, parent, asid, deleted, cstate in ic.execute(
                "SELECT id,name,source,parent_session_id,agent_session_id,deleted,content_state FROM root_sessions"):
            if deleted == 1:
                continue
            if not is_genuine_root(agents, rid):
                remaining += 1
    finally:
        ic.close()
    print(f"[自检] 再算待墓碑剩余={remaining}（应为 0；非 0 说明并发新写入，重跑即可幂等收敛）")
    print("完成。**需重启 EurekaGui 后**左侧列表才会按新数据刷新。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
