"""Independent dry-run: replicate repairWorkspaceDirectoryDuplicatesOnce rules over
read-only copies of the live agents.db + workspace sessions.index.db.

Does NOT import product code; reimplements the documented rule set to cross-check the
12 duplicate groups / 12 tombstones / keptRemote / fork-history protection / false-delete.

Read-only: operates only on files under db_copies/ (copied by caller). Never opens live DB.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
AGENTS = os.path.join(BASE, "db_copies", "agents_copy.db")
DIRECTORY = os.path.join(BASE, "db_copies", "sessions_index_copy.db")


def is_mirror(configuration) -> bool:
    if configuration is None:
        return False
    parsed = configuration
    if isinstance(configuration, str):
        try:
            parsed = json.loads(configuration)
        except Exception:
            return False
    return isinstance(parsed, dict) and parsed.get("mirror") is True


def load_local():
    con = sqlite3.connect(f"file:{AGENTS}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, agent_session_id, configuration, workspace_key, source, parent_session_id, name FROM sessions"
    ).fetchall()
    con.close()
    out = {}
    for r in rows:
        out[r["id"]] = {
            "id": r["id"],
            "ks": (r["agent_session_id"] or "").strip() if isinstance(r["agent_session_id"], str) else "",
            "is_mirror": is_mirror(r["configuration"]),
            "workspace_key": r["workspace_key"],
            "source": r["source"],
            "parent_session_id": r["parent_session_id"],
            "name": r["name"],
        }
    return out


def load_directory():
    con = sqlite3.connect(f"file:{DIRECTORY}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, agent_id, agent_type, name, source, parent_session_id, workspace_key, "
        "agent_session_id, deleted, created_at FROM root_sessions WHERE deleted = 0"
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def analyze():
    local = load_local()
    localIds = set(local.keys())
    ksOwner = {}
    for row in local.values():
        ks = row["ks"]
        if not ks:
            continue
        cur = ksOwner.get(ks)
        if cur is None or (cur["is_mirror"] and not row["is_mirror"]):
            ksOwner[ks] = {"id": row["id"], "is_mirror": row["is_mirror"]}

    live = load_directory()
    # group by workspace_key (repair is per-workspace scoped)
    by_ws = {}
    for row in live:
        by_ws.setdefault(row["workspace_key"], []).append(row)

    total_scanned = 0
    total_dup_groups = 0
    total_tomb = 0
    total_kept_remote = 0
    tombstone_rows = []
    group_details = []
    false_delete_ui_local = []  # tombstoned id that is a local non-mirror row (bad)
    for ws, rows in by_ws.items():
        total_scanned += len(rows)
        byKernel = {}
        for row in rows:
            ks = (row["agent_session_id"] or "").strip() if isinstance(row["agent_session_id"], str) else ""
            if not ks:
                continue
            byKernel.setdefault(ks, []).append(row)
        tombstones = set()
        for ks, group in byKernel.items():
            if len(group) < 2:
                continue
            total_dup_groups += 1
            ids = {r["id"] for r in group}
            owner = ksOwner.get(ks)
            if owner and not owner["is_mirror"] and owner["id"] in ids:
                keeper = owner["id"]
            elif owner and owner["id"] in ids:
                keeper = owner["id"]
            else:
                keeper = sorted(group, key=lambda r: (r["created_at"] or ""))[0]["id"]
            losers = [r for r in group if r["id"] != keeper]
            for r in losers:
                tombstones.add(r["id"])
            group_details.append(
                {
                    "workspace_key": ws,
                    "ks": ks,
                    "members": [{"id": r["id"], "name": r["name"]} for r in group],
                    "keeper": keeper,
                    "tombstoned": [r["id"] for r in losers],
                }
            )
        kept_remote = 0
        for row in rows:
            if row["id"] in localIds:
                continue
            ks = (row["agent_session_id"] or "").strip() if isinstance(row["agent_session_id"], str) else ""
            if not ks:
                continue
            owner = ksOwner.get(ks)
            if not owner:
                kept_remote += 1
                continue
            if not owner["is_mirror"] and owner["id"] != row["id"]:
                tombstones.add(row["id"])
        total_kept_remote += kept_remote

        # fork/history protection audit: local mirror rows with no UI (non-mirror) owner of same ks
        fork_mirror_dir_rows = []
        for row in rows:
            lid = row["id"]
            if lid not in localIds:
                continue
            lrow = local[lid]
            if not lrow["is_mirror"]:
                continue
            ks = lrow["ks"]
            owner = ksOwner.get(ks)
            if owner and owner["is_mirror"]:
                fork_mirror_dir_rows.append(lid)
        fork_tombstoned = [i for i in fork_mirror_dir_rows if i in tombstones]

        for tid in tombstones:
            # locate directory row
            drow = next((r for r in rows if r["id"] == tid), None)
            ks = (
                (drow["agent_session_id"] or "").strip()
                if drow and isinstance(drow["agent_session_id"], str)
                else ""
            )
            owner = ksOwner.get(ks)
            tombstone_rows.append(
                {
                    "id": tid,
                    "workspace_key": ws,
                    "ks": ks,
                    "ks_owner": owner,
                }
            )
            if tid in localIds and not local[tid]["is_mirror"]:
                false_delete_ui_local.append(tid)

        total_tomb += len(tombstones)
        # audit each group structure: real-name row + eureka mirror
        for g in group_details:
            if g["workspace_key"] != ws:
                continue
            names = [m["name"] for m in g["members"]]
            g["has_eureka"] = any((n or "") == "eureka" for n in names)
            g["has_non_eureka"] = any((n or "") != "eureka" for n in names)
        print(
            f"[ws={ws}] scanned={len(rows)} dupGroups={sum(1 for g in group_details if g['workspace_key']==ws)} "
            f"tombstone={len(tombstones)} keptRemote={kept_remote} "
            f"fork_mirror_dir_rows={len(fork_mirror_dir_rows)} fork_tombstoned={len(fork_tombstoned)}"
        )

    print("\n=== TOTALS ===")
    print(
        json.dumps(
            {
                "scanned_live": total_scanned,
                "dupGroups": total_dup_groups,
                "tombstone": total_tomb,
                "keptRemote": total_kept_remote,
                "local_rows_total": len(local),
                "tombstoned_is_local_nonmirror (误删UI本地行)": len(false_delete_ui_local),
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print("\n=== TOMBSTONE ROWS (id / ks / owner) ===")
    for t in sorted(tombstone_rows, key=lambda x: x["id"]):
        owner = t["ks_owner"]
        owner_desc = (
            f"id={owner['id']} isMirror={owner['is_mirror']} fromLocal={owner['id'] in localIds}"
            if owner
            else "NONE(remote)"
        )
        print(f"  {t['id']}  ks={t['ks']}  owner: {owner_desc}")

    print("\n=== DUP GROUPS STRUCTURE ===")
    for g in group_details:
        print(
            f"  ks={g['ks']} keeper={g['keeper']} eureka={g['has_eureka']} nonEureka={g['has_non_eureka']} "
            f"members={[m['id'] for m in g['members']]} tombstoned={g['tombstoned']}"
        )

    # Assertions
    ok = True
    if total_tomb != 12:
        print(f"WARN total_tombstone={total_tomb} expected 12")
    if len(false_delete_ui_local) != 0:
        ok = False
        print(f"FAIL 误删本地非镜像行: {false_delete_ui_local}")
    if total_kept_remote != 0:
        print(f"INFO keptRemote={total_kept_remote}")
    for g in group_details:
        if not (g["has_eureka"] and g["has_non_eureka"]):
            print(f"WARN group not in expected UI+eureka shape: {g}")
    # every tombstone owner must be local non-mirror
    for t in tombstone_rows:
        o = t["ks_owner"]
        if not (o and (not o["is_mirror"]) and o["id"] in localIds):
            ok = False
            print(f"FAIL tombstone owner not local non-mirror: {t}")
    print("\nRESULT:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(analyze())
