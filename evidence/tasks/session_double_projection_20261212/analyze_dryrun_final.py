"""Independent dry-run of the FINAL repair rule (2026-12-12 二次复核·最终版).

Rule under test (implementer claim):
- dup group converges ONLY if a *local non-mirror owner* exists AND is a member
  (owner=ksOwner.get(ks) with !isMirror and id in group). Otherwise whole group untouched.
- keeper = that local non-mirror row; loser tombstoned ONLY if it is a *local mirror* row
  (localIds.has(id) and idIsMirror[id]==true). Remote losers go to orphan rule.
- orphan: id not local, ks non-empty, owner exists and !owner.isMirror and owner.id != id
  -> tombstone; no owner -> keptRemote.

Reads read-only copies under db_copies_v2/ (agents + directory incl WAL/SHM). No product import.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
AG = os.path.join(BASE, "db_copies_v2", "agents_copy.db")
DI = os.path.join(BASE, "db_copies_v2", "sessions_index_copy.db")


def is_mirror(cfg) -> bool:
    if cfg is None:
        return False
    p = cfg
    if isinstance(cfg, str):
        try:
            p = json.loads(cfg)
        except Exception:
            return False
    return isinstance(p, dict) and p.get("mirror") is True


def main() -> int:
    la = sqlite3.connect(f"file:{AG}?mode=ro", uri=True)
    la.row_factory = sqlite3.Row
    local = {}
    for r in la.execute("SELECT id, agent_session_id, configuration, workspace_key, name FROM sessions").fetchall():
        local[r["id"]] = {
            "id": r["id"],
            "ks": (r["agent_session_id"] or "").strip() if isinstance(r["agent_session_id"], str) else "",
            "is_mirror": is_mirror(r["configuration"]),
            "name": r["name"],
        }
    la.close()

    d = sqlite3.connect(f"file:{DI}?mode=ro", uri=True)
    d.row_factory = sqlite3.Row
    live = [dict(r) for r in d.execute(
        "SELECT id, name, workspace_key, agent_session_id, deleted, created_at, parent_session_id, source "
        "FROM root_sessions WHERE deleted = 0").fetchall()]
    d.close()

    localIds = set(local.keys())
    idIsMirror = {k: v["is_mirror"] for k, v in local.items()}
    ksOwner = {}
    for v in local.values():
        ks = v["ks"]
        if not ks:
            continue
        cur = ksOwner.get(ks)
        if cur is None or (cur["is_mirror"] and not v["is_mirror"]):
            ksOwner[ks] = {"id": v["id"], "is_mirror": v["is_mirror"]}

    by_ws = {}
    for r in live:
        by_ws.setdefault(r["workspace_key"], []).append(r)

    tot = {"scanned": 0, "dupGroups": 0, "convergedGroups": 0, "tombstone": 0, "keptRemote": 0}
    tomb_records = []
    group_detail = []
    fork_kept = 0
    fork_tomb = 0
    remote_deleted = []
    local_nonmirror_deleted = []

    for ws, rows in by_ws.items():
        tot["scanned"] += len(rows)
        byK = {}
        for r in rows:
            ks = (r["agent_session_id"] or "").strip() if isinstance(r["agent_session_id"], str) else ""
            if not ks:
                continue
            byK.setdefault(ks, []).append(r)
        tombstones = set()
        for ks, group in byK.items():
            if len(group) < 2:
                continue
            tot["dupGroups"] += 1
            ids = {r["id"] for r in group}
            owner = ksOwner.get(ks)
            converged = bool(owner and (not owner["is_mirror"]) and owner["id"] in ids)
            group_detail.append({
                "workspace_key": ws, "ks": ks,
                "members": [(r["id"], r["name"]) for r in group],
                "owner": owner, "converged": converged,
            })
            if not converged:
                continue
            tot["convergedGroups"] += 1
            keeper = owner["id"]
            for r in group:
                if r["id"] == keeper:
                    continue
                if r["id"] in localIds and idIsMirror.get(r["id"]) is True:
                    tombstones.add(r["id"])
        # orphan rule
        for r in rows:
            if r["id"] in localIds:
                continue
            ks = (r["agent_session_id"] or "").strip() if isinstance(r["agent_session_id"], str) else ""
            if not ks:
                continue
            owner = ksOwner.get(ks)
            if not owner:
                tot["keptRemote"] += 1
                continue
            if (not owner["is_mirror"]) and owner["id"] != r["id"]:
                tombstones.add(r["id"])

        # fork/history protection metric: local mirror rows with no local non-mirror owner of their ks
        for r in rows:
            if r["id"] not in localIds:
                continue
            lr = local[r["id"]]
            if not lr["is_mirror"]:
                continue
            owner = ksOwner.get(lr["ks"]) if lr["ks"] else None
            if owner and owner["is_mirror"]:
                if r["id"] in tombstones:
                    fork_tomb += 1
                else:
                    fork_kept += 1

        for tid in tombstones:
            dr = next((r for r in rows if r["id"] == tid), None)
            ks = (dr["agent_session_id"] or "").strip() if dr and isinstance(dr["agent_session_id"], str) else ""
            owner = ksOwner.get(ks)
            rec = {
                "id": tid, "workspace_key": ws, "ks": ks,
                "in_local": tid in localIds,
                "is_local_mirror": bool(tid in localIds and idIsMirror.get(tid) is True),
                "owner": owner,
            }
            tomb_records.append(rec)
            if tid not in localIds and (owner is None):
                remote_deleted.append(tid)
            if tid in localIds and not local[tid]["is_mirror"]:
                local_nonmirror_deleted.append(tid)
        tot["tombstone"] += len(tombstones)

    print("=== FINAL-RULE PER-WORKSPACE ===")
    for ws, rows in by_ws.items():
        print(f"[ws={ws}] live={len(rows)}")
    print("\n=== TOTALS ===")
    print(json.dumps(tot, ensure_ascii=False, indent=2))
    print(f"fork/history mirror dir rows: kept={fork_kept} tombstoned={fork_tomb}")
    print(f"误删本地非镜像行: {local_nonmirror_deleted}")
    print(f"误删远端(无本地 owner): {remote_deleted}")

    print("\n=== DUP GROUPS ===")
    for g in group_detail:
        print(f"  ks={g['ks']} converged={g['converged']} owner={g['owner']} members={g['members']}")

    print("\n=== TOMBSTONE RECORDS ===")
    for r in sorted(tomb_records, key=lambda x: x["id"]):
        o = r["owner"]
        print(f"  {r['id']} ks={r['ks']} inLocal={r['in_local']} isLocalMirror={r['is_local_mirror']} "
              f"owner={'id=%s mirror=%s' % (o['id'], o['is_mirror']) if o else 'NONE'}")

    ok = True
    if tot["tombstone"] != 12:
        print(f"WARN tombstone={tot['tombstone']} expected 12")
    if tot["dupGroups"] != 12:
        print(f"WARN dupGroups={tot['dupGroups']} expected 12")
    if tot["convergedGroups"] != 12:
        print(f"WARN convergedGroups={tot['convergedGroups']} expected 12")
    if local_nonmirror_deleted:
        ok = False
        print("FAIL 误删本地非镜像行")
    if remote_deleted:
        ok = False
        print("FAIL 误删远端无 owner 行")
    if fork_tomb != 0:
        ok = False
        print("FAIL fork/history 被误删")
    # every tombstone must be an orphan stale pointer (id not local) -> per implementer claim
    non_orphan = [r["id"] for r in tomb_records if r["in_local"]]
    if non_orphan:
        print(f"INFO non-orphan tombstones (local mirror losers): {non_orphan}")
    # every tombstone's ks owned by local non-mirror
    for r in tomb_records:
        o = r["owner"]
        if not (o and (not o["is_mirror"]) and o["id"] in localIds):
            ok = False
            print(f"FAIL tombstone owner not local non-mirror: {r}")
    print("\nRESULT:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
