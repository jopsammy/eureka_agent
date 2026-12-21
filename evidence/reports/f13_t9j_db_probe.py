# -*- coding: utf-8 -*-
"""T9-J/J.1 只读 DB 探针（OB-25 运行期复核·数据面）。

只读：SELECT only，不开写事务。探针落 test_reports/ 白名单。
用法：python test_reports/f13_t9j_db_probe.py [db_path]
"""
import json
import sqlite3
import sys
from datetime import datetime

DB = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"

conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

out = {"probe_time": datetime.now().isoformat(), "db": DB, "sections": {}}


def sec(name, rows):
    out["sections"][name] = [dict(r) for r in rows]


# 0. 总量与 schema 确认
sec("s0_schema_sessions_cols", cur.execute("PRAGMA table_info(sessions)").fetchall())
sec("s1_total", cur.execute("SELECT COUNT(*) AS n FROM sessions").fetchall())

# 1. source × parent 分布全景
sec(
    "s2_source_parent_matrix",
    cur.execute(
        """
        SELECT source, parent_session_id IS NULL AS parent_null, COUNT(*) AS n
        FROM sessions GROUP BY source, parent_session_id IS NULL ORDER BY n DESC
        """
    ).fetchall(),
)

# 2. 左栏谓词行集（listSessions 默认口径：parent IS NULL AND source IN (NULL,'user')）
sec(
    "s3_leftbar_predicate_rows",
    cur.execute(
        """
        SELECT id, name, source, parent_session_id, agent_session_id,
               json_extract(configuration,'$.kind') AS cfg_kind,
               json_extract(configuration,'$.parentKernelId') AS cfg_parent_kernel_id,
               json_extract(configuration,'$.mirror') AS cfg_mirror,
               json_extract(configuration,'$.taskSummary') AS cfg_task_summary,
               created_at, updated_at
        FROM sessions
        WHERE parent_session_id IS NULL AND (source IS NULL OR source='user')
        ORDER BY created_at DESC
        """
    ).fetchall(),
)

# 3. 左栏谓词行集中的「疑似 subagent 镜像行」（name/cfg_kind 特征）
sec(
    "s4_leftbar_suspect_subagent_rows",
    cur.execute(
        """
        SELECT id, name, source, agent_session_id,
               json_extract(configuration,'$.kind') AS cfg_kind,
               json_extract(configuration,'$.parentKernelId') AS cfg_parent_kernel_id,
               json_extract(configuration,'$.mirror') AS cfg_mirror,
               created_at
        FROM sessions
        WHERE parent_session_id IS NULL AND (source IS NULL OR source='user')
          AND (
            json_extract(configuration,'$.kind') IS NOT NULL
            OR json_extract(configuration,'$.mirror') = 1
            OR name IN ('GN-004','Homura','Geass','gn004','homura','geass')
            OR name LIKE '%subagent%'
          )
        ORDER BY created_at DESC
        """
    ).fetchall(),
)

# 4. cherry id 自指行：parent_session_id == id
sec(
    "s5_cherry_self_parent_rows",
    cur.execute(
        """
        SELECT id, name, source, parent_session_id, agent_session_id,
               json_extract(configuration,'$.kind') AS cfg_kind,
               json_extract(configuration,'$.parentKernelId') AS cfg_parent_kernel_id,
               created_at
        FROM sessions WHERE parent_session_id = id
        """
    ).fetchall(),
)

# 5. 核 id 自指（configuration 层）：parentKernelId == agent_session_id
sec(
    "s6_kernel_self_parent_rows",
    cur.execute(
        """
        SELECT id, name, source, parent_session_id, agent_session_id,
               json_extract(configuration,'$.parentKernelId') AS cfg_parent_kernel_id,
               json_extract(configuration,'$.kind') AS cfg_kind,
               created_at
        FROM sessions
        WHERE json_extract(configuration,'$.parentKernelId') IS NOT NULL
          AND json_extract(configuration,'$.parentKernelId') = agent_session_id
        """
    ).fetchall(),
)

# 6. parentKernelId 指向自身 agent_session_id 之外的悬挂/可解析性分布：
#    每个带 parentKernelId 的行，核父是否已登记（存在 agent_session_id=parentKernelId 的行）
sec(
    "s7_parent_kernel_resolvability",
    cur.execute(
        """
        SELECT
          CASE WHEN p.id IS NOT NULL THEN 'resolved' ELSE 'unresolved' END AS resolvability,
          s.source, s.parent_session_id IS NULL AS parent_null, COUNT(*) AS n
        FROM sessions s
        LEFT JOIN sessions p ON p.agent_session_id = json_extract(s.configuration,'$.parentKernelId')
        WHERE json_extract(s.configuration,'$.parentKernelId') IS NOT NULL
        GROUP BY resolvability, s.source, s.parent_session_id IS NULL
        """
    ).fetchall(),
)

# 7. 委派区数据面：非空 parent_session_id 的子行 → 父锚点存在性 + 悬挂分类
sec(
    "s8_child_parent_anchor_integrity",
    cur.execute(
        """
        SELECT
          CASE
            WHEN s.parent_session_id = s.id THEN 'self_ref'
            WHEN p.id IS NULL THEN 'dangling_missing_parent'
            ELSE 'ok' END AS anchor_state,
          s.source, COUNT(*) AS n
        FROM sessions s
        LEFT JOIN sessions p ON p.id = s.parent_session_id
        WHERE s.parent_session_id IS NOT NULL
        GROUP BY anchor_state, s.source
        """
    ).fetchall(),
)

# 8. 对每个用户面父会话（左栏行）模拟 listChildSessions 现值
sec(
    "s9_leftbar_parents_child_count",
    cur.execute(
        """
        SELECT u.id AS parent_id, u.name AS parent_name,
               (SELECT COUNT(*) FROM sessions c WHERE c.parent_session_id = u.id) AS children
        FROM sessions u
        WHERE u.parent_session_id IS NULL AND (u.source IS NULL OR u.source='user')
        ORDER BY u.created_at DESC LIMIT 50
        """
    ).fetchall(),
)

# 9. 最近 40 行全谱（时间线观察：镜像/登记顺序）
sec(
    "s10_recent_rows",
    cur.execute(
        """
        SELECT id, name, source, parent_session_id, agent_session_id,
               json_extract(configuration,'$.kind') AS cfg_kind,
               json_extract(configuration,'$.parentKernelId') AS cfg_parent_kernel_id,
               json_extract(configuration,'$.mirror') AS cfg_mirror,
               created_at, updated_at
        FROM sessions ORDER BY rowid DESC LIMIT 40
        """
    ).fetchall(),
)

conn.close()

dest = r"d:\eureka_agent\test_reports\f13_t9j_db_probe.json"
with open(dest, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=str)

print(f"[probe] written {dest}")
for k, v in out["sections"].items():
    print(f"[probe] {k}: {len(v)} rows")
