#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only page examples / cross-instance visibility proof for the workspace
session directory (`<workspace>/.eureka/sessions.index.db`).

No writes. Code-level deadline (time.monotonic). Output JSON evidence.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
import urllib.parse
from pathlib import Path


class Deadline:
    def __init__(self, seconds: float):
        self.seconds = seconds
        self.start = time.monotonic()

    def check(self) -> None:
        if time.monotonic() - self.start > self.seconds:
            raise TimeoutError("deadline %.1fs exceeded" % self.seconds)

    @property
    def elapsed(self) -> float:
        return round(time.monotonic() - self.start, 3)


def open_ro(path: Path) -> sqlite3.Connection:
    uri = "file:" + urllib.parse.quote(path.resolve().as_posix(), safe="/:") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=5.0)
    con.row_factory = sqlite3.Row
    return con


def row_brief(row: sqlite3.Row) -> dict:
    data = {
        "id": row["id"],
        "agent_id": row["agent_id"],
        "name": row["name"],
        "model": row["model"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
    if "agent_session_id" in row.keys():
        data["agent_session_id"] = row["agent_session_id"]
    if "content_state" in row.keys():
        data["content_state"] = row["content_state"]
    return data


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--workspace", required=True)
    p.add_argument("--instance-db", default=None)
    p.add_argument("--agent-id", default=None)
    p.add_argument("--page-size", type=int, default=20)
    p.add_argument("--deadline-s", type=float, default=60.0)
    p.add_argument("--evidence-out", default=None)
    args = p.parse_args(argv)

    deadline = Deadline(args.deadline_s)
    page_size = max(1, min(200, args.page_size))
    ws = args.workspace.replace("\\", "/").rstrip("/")
    db_path = Path(args.workspace.replace("/", "\\" if sys.platform == "win32" else "/")) / ".eureka" / "sessions.index.db"
    evidence: dict = {
        "workspace": ws,
        "db_path": str(db_path),
        "page_size": page_size,
        "table_exists": False,
        "errors": [],
    }

    try:
        if not db_path.is_file():
            evidence["errors"].append("directory db missing")
            return 1
        con = open_ro(db_path)
        try:
            deadline.check()
            names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            evidence["table_exists"] = "root_sessions" in names
            if not evidence["table_exists"]:
                evidence["errors"].append("root_sessions table missing")
                return 1

            base_where = "deleted = 0 AND parent_session_id IS NULL AND source = 'user'"
            total = con.execute("SELECT COUNT(*) FROM root_sessions WHERE " + base_where).fetchone()[0]
            evidence["directory_total"] = int(total)

            with_kernel = con.execute(
                "SELECT COUNT(*) FROM root_sessions WHERE "
                + base_where
                + " AND agent_session_id IS NOT NULL AND agent_session_id != ''"
            ).fetchone()[0]
            evidence["with_kernel_id"] = int(with_kernel)
            evidence["archived"] = int(total) - int(with_kernel)
            evidence["content_state_counts"] = {
                str(r[0]): int(r[1])
                for r in con.execute(
                    "SELECT content_state, COUNT(*) FROM root_sessions WHERE "
                    + base_where
                    + " GROUP BY content_state"
                )
            }

            agents = []
            for r in con.execute(
                "SELECT agent_id, COUNT(*) AS n FROM root_sessions WHERE "
                + base_where
                + " GROUP BY agent_id ORDER BY n DESC"
            ):
                deadline.check()
                agents.append({"agent_id": r[0], "total": int(r[1])})
            evidence["per_agent_top"] = agents[:10]
            evidence["agent_count"] = len(agents)

            # Workspace-level pages (no agent filter) — mirrors SessionService default
            # workspace list after the 2026-11-16 follow-up (agentId is NOT in WHERE).
            workspace_pages = []
            for offset in (0, page_size):
                deadline.check()
                rows = con.execute(
                    "SELECT id, agent_id, name, model, agent_session_id, content_state, created_at, updated_at FROM root_sessions WHERE "
                    + base_where
                    + " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                    (page_size, offset),
                ).fetchall()
                workspace_pages.append(
                    {
                        "offset": offset,
                        "limit": page_size,
                        "count": len(rows),
                        "rows": [row_brief(r) for r in rows],
                        "distinct_agent_ids": sorted({r["agent_id"] for r in rows}),
                    }
                )
            evidence["workspace_pages"] = workspace_pages

            agent_id = args.agent_id or (agents[0]["agent_id"] if agents else None)
            evidence["selected_agent_id"] = agent_id
            if agent_id:
                agent_where = base_where + " AND agent_id = ?"
                agent_total = con.execute(
                    "SELECT COUNT(*) FROM root_sessions WHERE " + agent_where, (agent_id,)
                ).fetchone()[0]
                evidence["selected_agent_total"] = int(agent_total)
                pages = []
                for offset in (0, page_size):
                    deadline.check()
                    rows = con.execute(
                        "SELECT id, agent_id, name, model, agent_session_id, content_state, created_at, updated_at FROM root_sessions WHERE "
                        + agent_where
                        + " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                        (agent_id, page_size, offset),
                    ).fetchall()
                    pages.append(
                        {
                            "offset": offset,
                            "limit": page_size,
                            "count": len(rows),
                            "rows": [row_brief(r) for r in rows],
                        }
                    )
                evidence["pages"] = pages

            # Cross-instance visibility proof: directory ids not present in the
            # selected instance's local agents.db (for the selected agent).
            if args.instance_db and agent_id:
                deadline.check()
                inst_path = Path(args.instance_db)
                if inst_path.is_file():
                    inst = open_ro(inst_path)
                    try:
                        local_ids = {
                            r[0]
                            for r in inst.execute(
                                "SELECT id FROM sessions WHERE parent_session_id IS NULL"
                            )
                        }
                    finally:
                        inst.close()
                    dir_ids = {
                        r[0]
                        for r in con.execute(
                            "SELECT id FROM root_sessions WHERE "
                            + base_where
                            + " AND agent_id = ?",
                            (agent_id,),
                        )
                    }
                    only_dir = sorted(dir_ids - local_ids)
                    evidence["instance_cross_check"] = {
                        "instance_db": str(inst_path),
                        "local_root_ids_total": len(local_ids),
                        "directory_ids_for_agent": len(dir_ids),
                        "directory_only_ids": len(only_dir),
                        "directory_only_sample": only_dir[:5],
                    }
        finally:
            con.close()
    except TimeoutError as exc:
        evidence["errors"].append(str(exc))
        evidence["deadline_hit"] = True
        _emit(evidence, args)
        return 3
    except Exception as exc:  # noqa: BLE001
        evidence["errors"].append("%s: %s" % (type(exc).__name__, exc))
        _emit(evidence, args)
        return 1

    evidence["elapsed_s"] = deadline.elapsed
    _emit(evidence, args)
    return 0


def _emit(evidence: dict, args) -> None:
    payload = json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True)
    sys.stdout.write(payload + "\n")
    if getattr(args, "evidence_out", None):
        out = Path(args.evidence_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
