# -*- coding: utf-8 -*-
"""E51-c 第四轮 C22 红取证脚本（只读；零产品代码改动）。

三路取证：
  ① agents.db（Data 目录，C22 run 写入态）sessions 表 → child 行的 Cherry↔kernel 映射
  ② run_C22.json events.r1 → subagent 块落帧时序 + 块 id 内嵌 ts vs t_submit_wall_ms
  ③ dev_C22.log → 主进程侧 subagent-start 投递/打标/反查痕迹
"""
import json
import re
import sqlite3
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\e51b_live")
OUT = HERE / "forensics_C22.txt"
lines = []


def emit(s=""):
    print(s)
    lines.append(s)


# ---------- ① agents.db child 映射 ----------
emit("=" * 30 + " [1] agents.db sessions（C22 写入态）" + "=" * 30)
db = Path(r"d:\eureka_agent\test_reports\e51_userdata\Data\agents.db")
try:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=3)
    cols = [d[0] for d in con.execute("SELECT * FROM sessions LIMIT 1").description]
    emit(f"cols: {cols}")
    rows = con.execute("SELECT * FROM sessions ORDER BY rowid DESC LIMIT 20").fetchall()
    for r in rows:
        d = dict(zip(cols, r))
        emit(json.dumps({k: (str(v)[:70] if v is not None else None) for k, v in d.items()},
                        ensure_ascii=False))
    con.close()
except Exception as e:  # noqa: BLE001
    emit(f"[db-err] {e}")

# ---------- ② run_C22.json events.r1 时序 ----------
emit("")
emit("=" * 30 + " [2] run_C22.json events.r1（块帧时序）" + "=" * 30)
rec = json.loads((HERE / "run_C22.json").read_text(encoding="utf-8"))
r1 = (rec.get("rounds") or [{}])[0]
emit(f"r1 t_submit_wall_ms = {r1.get('t_submit_wall_ms')}")
emit(f"r1 t_subblocks_first_s = {r1.get('t_subblocks_first_s')}  t_subwriting_zero_s = {r1.get('t_subwriting_zero_s')}")
emit(f"r1 subStatuses(end) = {r1.get('subStatuses')}")
ev1 = ((rec.get("events") or {}).get("r1") or {})
t0wall = ev1.get("t0wall")
emit(f"event hook t0wall = {t0wall}")
for e in ev1.get("ev") or []:
    perf, ty, meta = e[0], e[1], (e[2] or {})
    # wall 换算：t0wall + (perf - t0perf)/1000
    emit(f"  +{perf}ms  {ty}  id={str(meta.get('id'))[:46]}  status={meta.get('status')}  btype={meta.get('btype')}  role={meta.get('role')}")

# 块 id 内嵌 ts vs 提交时刻
emit("")
emit("-- 块 id 内嵌 ts 对照（块实体创建时刻 vs 提交） --")
sub_ids = []
for e in ev1.get("ev") or []:
    mid = str((e[2] or {}).get("id") or "")
    m = re.match(r"blk_subagent_session_(\d+)_", mid)
    if m:
        sub_ids.append(int(m.group(1)))
t_sub = r1.get("t_submit_wall_ms") or 0
for ts in sorted(set(sub_ids)):
    emit(f"  blk ts={ts}  delta_vs_submit={round((ts - t_sub) / 1000.0, 2)}s")

# ---------- ③ dev log 关键行 ----------
emit("")
emit("=" * 30 + " [3] dev_C22.log 关键行" + "=" * 30)
log = (HERE / "dev_C22.log").read_text(encoding="utf-8", errors="replace")
emit(f"log size = {len(log)} chars, lines = {log.count(chr(10))}")
pats = [
    r"(?i)restored",
    r"(?i)isRestored",
    r"subagent-start",
    r"(?i)handleSubagentStart",
    r"(?i)ownership",
    r"(?i)backfill",
    r"registerChildSession",
]
for p in pats:
    hits = [ln for ln in log.splitlines() if re.search(p, ln)]
    emit(f"-- pattern {p!r}: {len(hits)} hits")
    for ln in hits[:12]:
        emit(f"   {ln[:240]}")
    if len(hits) > 12:
        emit(f"   ... (+{len(hits) - 12} more)")

# turn 开始/结束与会话映射加载痕迹
emit("-- turn / 会话映射加载时序（首尾各 8 行） --")
tl = [ln for ln in log.splitlines() if re.search(r"(?i)(subscribeTurn|turn-listener|session map|kernelSessionId|ses_f0f968ad3ffe8fQQt199wieJjn)", ln)]
for ln in tl[:8]:
    emit(f"   {ln[:240]}")
if len(tl) > 16:
    emit("   ...")
    for ln in tl[-8:]:
        emit(f"   {ln[:240]}")
elif len(tl) > 8:
    for ln in tl[8:]:
        emit(f"   {ln[:240]}")

OUT.write_text("\n".join(lines), encoding="utf-8")
emit("")
emit(f"[saved] {OUT}")
