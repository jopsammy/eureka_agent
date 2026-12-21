# -*- coding: utf-8 -*-
"""f13 B8 / D1 落地器械自检：data_0006 迁移生效核验（变更档步骤 6 的一部分）。

判据（八类形态：结构 + 集合 + 计数）：
  1. sessions 表存在 source 列（结构）
  2. source 分布回填：governance 行 = configuration.kind='governance-child' 行数（等值）；
     delegation 行 = parent_session_id 非空且非 governance 行数（等值）；无 NULL 残留（计数=0）
  3. 既有登记行（agent_session_id 非空）不受影响（计数对比基线口径）

用法：python test_reports/f13_b8_d1_migrate_check.py
"""
import json
import sqlite3

DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"


def main():
    db = sqlite3.connect(DB)
    cols = [r[1] for r in db.execute("PRAGMA table_info(sessions)")]
    rec = {"source_col": "source" in cols}
    if "source" not in cols:
        rec["verdict"] = "RED: source 列缺失（迁移未生效）"
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return
    dist = db.execute(
        "SELECT COALESCE(source, '<NULL>'), COUNT(1) FROM sessions GROUP BY COALESCE(source, '<NULL>')"
    ).fetchall()
    rec["source_dist"] = {k: v for k, v in dist}
    rec["null_residual"] = rec["source_dist"].get("<NULL>", 0)
    rec["gov_expected"] = db.execute(
        "SELECT COUNT(1) FROM sessions WHERE configuration LIKE '%governance-child%'"
    ).fetchone()[0]
    rec["gov_actual"] = rec["source_dist"].get("governance", 0)
    rec["deleg_expected"] = db.execute(
        "SELECT COUNT(1) FROM sessions WHERE parent_session_id IS NOT NULL AND parent_session_id != '' "
        "AND configuration NOT LIKE '%governance-child%'"
    ).fetchone()[0]
    rec["deleg_actual"] = rec["source_dist"].get("delegation", 0)
    rec["mapped_rows"] = db.execute(
        "SELECT COUNT(1) FROM sessions WHERE length(COALESCE(agent_session_id, '')) > 0"
    ).fetchone()[0]
    rec["total_rows"] = db.execute("SELECT COUNT(1) FROM sessions").fetchone()[0]
    ok = (
        rec["null_residual"] == 0
        and rec["gov_actual"] == rec["gov_expected"]
        and rec["deleg_actual"] == rec["deleg_expected"]
    )
    rec["verdict"] = "GREEN: 迁移生效且回填等值" if ok else "RED: 回填不等值或有 NULL 残留"
    print(json.dumps(rec, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
