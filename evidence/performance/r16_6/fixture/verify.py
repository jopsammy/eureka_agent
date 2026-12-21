"""R16.6 A3 / N-fixture — verify fixture DBs (read-only) and emit verify.json.

Every assertion is recorded with the exact SQL that produced it, so the lead can
re-run the same query independently. The fixture DBs are opened read-only
(sqlite3 URI mode=ro) — verification cannot mutate them.
"""
import hashlib
import json
import os
import sqlite3
import sys

FIX = os.path.dirname(os.path.abspath(__file__))

TARGETS = [
    {"name": "rep_tree", "root": "session_1793630831973_zltz278vw", "min_nodes": 10, "min_children": 2},
    {"name": "micro_2node", "root": "session_1795045083239_mgzi3qkc4", "min_nodes": 2, "min_children": 1},
]

REC = """
WITH RECURSIVE sub(id, depth) AS (
  SELECT id, 0 FROM sessions WHERE id = :root
  UNION ALL
  SELECT s.id, sub.depth + 1
  FROM sessions s JOIN sub ON s.parent_session_id = sub.id
  WHERE sub.depth < 64
)
SELECT id, depth FROM sub
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(item):
    db = os.path.join(FIX, item["name"], "userData", "Data", "agents.db")
    uri = "file:" + db.replace("\\", "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    res = {
        "fixture": item["name"],
        "db_path": db,
        "db_sha256": sha256(db),
        "db_size": os.path.getsize(db),
        "root_session_id": item["root"],
        "sql": {},
        "facts": {},
        "assertions": {},
    }

    def q(key, sql, params=()):
        res["sql"][key] = " ".join(sql.split())
        return cur.execute(sql, params).fetchall()

    res["facts"]["integrity_check"] = q("integrity", "PRAGMA quick_check")[0][0]
    res["facts"]["tables"] = [r[0] for r in q(
        "tables", "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]

    root_rows = q("root_row",
                  "SELECT id,name,source,agent_type,agent_session_id,parent_session_id,workspace_key,created_at "
                  "FROM sessions WHERE id = ?", (item["root"],))
    res["facts"]["root_row"] = dict(root_rows[0]) if root_rows else None

    sub = q("subtree", REC, {"root": item["root"]})
    ids = [r["id"] for r in sub]
    depths = {r["id"]: r["depth"] for r in sub}
    res["facts"]["subtree_nodes"] = len(ids)
    res["facts"]["max_depth"] = max(depths.values()) if depths else None
    res["facts"]["subtree_ids"] = ids
    res["facts"]["depths"] = depths

    ph = ",".join("?" * len(ids))
    node_rows = q("subtree_rows",
                  "SELECT id,parent_session_id,name,source,agent_type,workspace_key,agent_session_id,created_at,"
                  "json_extract(configuration,'$.mirror') AS mirror_flag "
                  "FROM sessions WHERE id IN (%s)" % ph, ids)
    nodes = [dict(r) for r in node_rows]
    res["facts"]["nodes"] = nodes
    res["facts"]["named_nodes"] = sum(1 for n in nodes if (n["name"] or "").strip())
    res["facts"]["mirror_nodes"] = sum(1 for n in nodes if n["mirror_flag"] == 1)
    res["facts"]["nodes_with_kernel_sid"] = sum(
        1 for n in nodes if (n["agent_session_id"] or "").strip())

    children = q("direct_children",
                 "SELECT id,name,source,created_at FROM sessions WHERE parent_session_id = ? ORDER BY created_at",
                 (item["root"],))
    res["facts"]["direct_children"] = [dict(r) for r in children]
    res["facts"]["direct_children_count"] = len(children)
    res["facts"]["named_direct_children"] = sum(1 for r in children if (r["name"] or "").strip())
    res["facts"]["source_dist"] = {
        (r[0] or "<null>"): r[1] for r in q(
            "sources", "SELECT source, COUNT(*) FROM sessions WHERE id IN (%s) GROUP BY 1" % ph, ids)}
    res["facts"]["titles"] = [(r["id"], r["name"]) for r in children if (r["name"] or "").strip()]

    orphan = q("orphans",
               "SELECT COUNT(*) FROM sessions s WHERE s.id IN (%s) AND s.parent_session_id IS NOT NULL "
               "AND TRIM(s.parent_session_id) <> '' AND NOT EXISTS "
               "(SELECT 1 FROM sessions p WHERE p.id = s.parent_session_id)" % ph, ids)[0][0]
    res["facts"]["orphans_in_subtree"] = orphan

    a = res["assertions"]
    a["root_exists"] = bool(root_rows)
    a["root_is_user_source"] = bool(root_rows) and (root_rows[0]["source"] == "user")
    a["root_is_eureka"] = bool(root_rows) and (root_rows[0]["agent_type"] == "eureka")
    a["subtree_nodes_ge_min"] = len(ids) >= item["min_nodes"]
    a["direct_children_ge_min"] = len(children) >= item["min_children"]
    a["all_nodes_named"] = res["facts"]["named_nodes"] == len(ids)
    a["zero_mirror_nodes"] = res["facts"]["mirror_nodes"] == 0
    a["all_nodes_have_kernel_sid"] = res["facts"]["nodes_with_kernel_sid"] == len(ids)
    a["no_orphans"] = orphan == 0
    a["db_integrity_ok"] = res["facts"]["integrity_check"] == "ok"
    a["all_pass"] = all(a.values())
    con.close()
    return res


def main():
    out = [verify(t) for t in TARGETS]
    path = os.path.join(FIX, "verify.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
                   "targets": out}, fh, ensure_ascii=False, indent=1)
    summary = [(r["fixture"], r["assertions"]["all_pass"],
                r["facts"]["subtree_nodes"], r["facts"]["direct_children_count"]) for r in out]
    print(json.dumps({"written": path, "summary": summary}, ensure_ascii=False))
    if not all(r["assertions"]["all_pass"] for r in out):
        sys.exit(1)


if __name__ == "__main__":
    main()
