#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline migration of root sessions from legacy agents.db / sessions.index.jsonl
into per-workspace session directories:

    <workspaceKey>/.eureka/sessions.index.db   (table root_sessions)

Admission invariants:
  * parent_session_id IS NULL
  * source == 'user'  (NULL treated as 'user': column DEFAULT is 'user')
  * not a mirror (configuration is NULL or json_extract(configuration,'$.mirror') != 1)
  * not tombstoned (deleted == 0 / false when the source exposes such a column/field)
  * .jsonl side additionally requires non-empty model
  * dedup by id, DB row wins; jsonl only fills ids missing from DB

New columns in <workspace>/.eureka/sessions.index.db : root_sessions
  * agent_session_id TEXT  (opencode kernel session id; only ever sourced
    from a real agents.db row or an existing directory value - never faked)
  * content_state TEXT    ('available' when agent_session_id is non-empty,
    otherwise 'archived'; historical rows whose kernel id is missing from
    every discoverable DB are 'archived' / archived_reason='historical_db_missing')

DB discovery covers both:
  * <instances-root>/**/userData/Data/agents.db
  * <APPDATA>/<X>/Data/agents.db  (--appdata-root / --no-appdata)

Safety:
  * code-level time wall (time.monotonic, --deadline-s, default 100s)
  * read-only sqlite (file:...?mode=ro)
  * no TS/JS source, public/**, .eureka/rules/**, .trae/rules/** touched
  * --dry-run = read-only (no writes, no renames, no backups)
  * old jsonl is renamed (kept, never deleted)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sqlite3
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

LEGACY_SUFFIX_BASE = ".legacy-20261116"
BATCH_SIZE = 500

TARGET_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS root_sessions (
  id TEXT PRIMARY KEY,
  agent_id TEXT,
  agent_type TEXT,
  name TEXT,
  model TEXT,
  source TEXT,
  parent_session_id TEXT,
  accessible_paths TEXT,
  workspace_key TEXT,
  deleted INTEGER DEFAULT 0,
  created_at TEXT,
  updated_at TEXT,
  agent_session_id TEXT,
  content_state TEXT
);
"""

# columns added after the initial 1.0.0 schema; applied idempotently via ALTER
TARGET_ADDED_COLUMNS = (
    ("agent_session_id", "TEXT"),
    ("content_state", "TEXT"),
)

TARGET_CONTENT_STATE_SQL = (
    "CASE WHEN agent_session_id IS NOT NULL AND agent_session_id != '' "
    "THEN 'available' ELSE 'archived' END"
)

ARCHIVED_REASON = "historical_db_missing"

TARGET_INDEX_DDL = [
    """
    CREATE INDEX IF NOT EXISTS idx_root_sessions_ws_agent
      ON root_sessions(workspace_key, agent_id, deleted, parent_session_id, created_at DESC);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_root_sessions_ws
      ON root_sessions(workspace_key, deleted, parent_session_id, created_at DESC);
    """,
]

UPSERT_SQL = """
INSERT INTO root_sessions (
  id, agent_id, agent_type, name, model, source, parent_session_id,
  accessible_paths, workspace_key, deleted, created_at, updated_at,
  agent_session_id, content_state
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(id) DO UPDATE SET
  agent_id = excluded.agent_id,
  agent_type = excluded.agent_type,
  name = excluded.name,
  model = excluded.model,
  source = excluded.source,
  parent_session_id = excluded.parent_session_id,
  accessible_paths = excluded.accessible_paths,
  workspace_key = excluded.workspace_key,
  deleted = excluded.deleted,
  created_at = excluded.created_at,
  updated_at = excluded.updated_at,
  agent_session_id = COALESCE(NULLIF(excluded.agent_session_id, ''), root_sessions.agent_session_id),
  content_state = CASE
    WHEN COALESCE(NULLIF(excluded.agent_session_id, ''), root_sessions.agent_session_id) IS NOT NULL
     AND COALESCE(NULLIF(excluded.agent_session_id, ''), root_sessions.agent_session_id) != ''
    THEN 'available' ELSE 'archived' END;
"""

ROW_FIELDS = (
    "id", "agent_id", "agent_type", "name", "model", "source",
    "parent_session_id", "accessible_paths", "workspace_key",
    "deleted", "created_at", "updated_at",
    "agent_session_id", "content_state",
)


class DeadlineExceeded(RuntimeError):
    pass


class Deadline:
    def __init__(self, seconds: float):
        self.seconds = float(seconds)
        self.start = time.monotonic()
        self.hit = False

    def elapsed(self) -> float:
        return time.monotonic() - self.start

    def check(self, where: str = "") -> None:
        if self.elapsed() > self.seconds:
            self.hit = True
            raise DeadlineExceeded(
                "deadline %.1fs exceeded (at %s, elapsed %.1fs)"
                % (self.seconds, where or "loop", self.elapsed())
            )


def _json_dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


class Evidence(dict):
    pass


def _new_evidence(deadline: Deadline, args) -> Evidence:
    return Evidence({
        "source_db_root_count": 0,
        "jsonl_root_count": 0,
        "dedup_after": 0,
        "directory_rows_total": 0,
        "per_workspace": {},
        "per_agent": {},
        "backup_paths": [],
        "archived_jsonl": [],
        "skipped_null_workspace": 0,
        "elapsed_s": 0.0,
        "deadline_hit": False,
        "dry_run": bool(args.dry_run),
        "limit_rows": args.limit_rows,
        "limit_rows_hit": False,
        "scanned_db_files": 0,
        "scanned_jsonl_files": 0,
        "appdata_root": None,
        "appdata_db_files": 0,
        "appdata_dbs": [],
        "db_without_agent_session_id": [],
        "db_without_session_columns": [],
        "kernel_id_map_size": 0,
        "kernel_id_conflicts": 0,
        "kernel_id_backfilled": 0,
        "total_with_kernel_id": 0,
        "total_archived": 0,
        "archived_reason": ARCHIVED_REASON,
        "errors": [],
    })


# ---------------------------------------------------------------- helpers

def open_sqlite_readonly(path: Path) -> sqlite3.Connection:
    """Open sqlite strictly read-only via URI (never creates the file)."""
    posix = Path(path).resolve().as_posix()
    uri = "file:" + urllib.parse.quote(posix, safe="/:") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=5.0)
    con.text_factory = str
    return con


def is_mirror_configuration(configuration) -> bool:
    if configuration is None:
        return False
    if isinstance(configuration, (bytes, bytearray)):
        try:
            configuration = configuration.decode("utf-8", "replace")
        except Exception:
            return False
    if isinstance(configuration, str):
        text = configuration.strip()
        if not text:
            return False
        try:
            configuration = json.loads(text)
        except Exception:
            return False
    if isinstance(configuration, dict):
        try:
            return int(configuration.get("mirror")) == 1
        except (TypeError, ValueError):
            return False
    return False


def truthy_deleted(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return int(value) != 0
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes")
    return bool(value)


def normalise_accessible_paths(value):
    if value is None:
        return None
    if isinstance(value, str):
        return value
    try:
        return _json_dumps(value)
    except Exception:
        return None


def _clean_kernel_id(value):
    if value is None:
        return None
    try:
        text = str(value).strip()
    except Exception:
        return None
    return text or None


def make_row(source: dict, deleted_default=0) -> dict:
    return {
        "id": source.get("id"),
        "agent_id": source.get("agent_id"),
        "agent_type": source.get("agent_type"),
        "name": source.get("name"),
        "model": source.get("model"),
        "source": source.get("source") or "user",
        "parent_session_id": source.get("parent_session_id"),
        "accessible_paths": normalise_accessible_paths(source.get("accessible_paths")),
        "workspace_key": _normalize_workspace_key(source.get("workspace_key")) or None,
        "deleted": 1 if truthy_deleted(source.get("deleted")) else deleted_default,
        "created_at": source.get("created_at"),
        "updated_at": source.get("updated_at"),
        "agent_session_id": _clean_kernel_id(source.get("agent_session_id")),
        "content_state": None,
    }


def _normalize_workspace_key(value) -> str:
    """Mirror workspaceKeyOf: slash form + lowercase drive + win32 full lowercase."""
    s = ("" if value is None else str(value)).strip().replace("\\", "/")
    s = s.rstrip("/")
    if re.match(r"^[A-Za-z]:($|/)", s):
        s = s[0].lower() + s[1:]
    if os.name == "nt":
        s = s.lower()
    return s


def target_eureka_dir(workspace_key: str) -> Path:
    raw = workspace_key
    if os.name == "nt":
        raw = raw.replace("/", "\\")
    return Path(raw) / ".eureka"


def archive_legacy_jsonl(jsonl_path: Path, evidence: Evidence, dry_run: bool):
    """Rename the old jsonl (keep it, never delete). Never overwrite."""
    if dry_run:
        evidence_append(evidence, "archived_jsonl", {
            "path": str(jsonl_path),
            "would_archive_to": str(jsonl_path.with_name(
                jsonl_path.name + LEGACY_SUFFIX_BASE)),
            "dry_run": True,
        })
        return
    if not jsonl_path.exists():
        return
    candidate = jsonl_path.with_name(jsonl_path.name + LEGACY_SUFFIX_BASE)
    n = 1
    while candidate.exists():
        candidate = jsonl_path.with_name(
            jsonl_path.name + LEGACY_SUFFIX_BASE + ".%d" % n)
        n += 1
        if n > 1000:
            raise RuntimeError("archive suffix exhaustion for %s" % jsonl_path)
    jsonl_path.rename(candidate)
    evidence_append(evidence, "archived_jsonl", {
        "path": str(jsonl_path),
        "archived_to": str(candidate),
    })


def evidence_append(evidence: Evidence, key: str, value) -> None:
    bucket = evidence.get(key)
    if isinstance(bucket, list):
        bucket.append(value)


def backup_target_db(db_path: Path, evidence: Evidence) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate = db_path.with_name(db_path.name + ".backup-" + stamp)
    n = 1
    while candidate.exists():
        candidate = db_path.with_name(db_path.name + ".backup-" + stamp + ".%d" % n)
        n += 1
        if n > 1000:
            raise RuntimeError("backup suffix exhaustion for %s" % db_path)
    # consistent snapshot (handles WAL); fall back to a plain copy on failure
    try:
        src = sqlite3.connect(str(db_path), timeout=5.0)
        dst = sqlite3.connect(str(candidate))
        try:
            try:
                src.execute("PRAGMA wal_checkpoint(FULL)")
            except sqlite3.Error:
                pass
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    except sqlite3.Error:
        if candidate.exists():
            candidate.unlink()
        shutil.copy2(db_path, candidate)
    evidence_append(evidence, "backup_paths", str(candidate))
    return str(candidate)


# ------------------------------------------------------------- scanning

def discover_agent_dbs(instances_root: Path, deadline: Deadline = None):
    found = []
    if not instances_root.exists():
        return found
    for dirpath, dirnames, filenames in os.walk(instances_root):
        if deadline is not None:
            deadline.check("instances-walk")
        dirnames[:] = [d for d in dirnames if d.lower() not in ("node_modules", ".git")]
        for name in filenames:
            if name.lower() != "agents.db":
                continue
            p = Path(dirpath) / name
            parts = [x.lower() for x in p.parts]
            if len(parts) >= 3 and parts[-2] == "data" and "userdata" in parts:
                found.append(p)
    found.sort()
    return found


APPDATA_MAX_DIRS = 200
APPDATA_MAX_DBS = 50


def discover_appdata_dbs(appdata_root, deadline: Deadline, evidence: Evidence):
    """Scan <APPDATA>/<X>/Data/agents.db with a bounded depth/count walk."""
    found = []
    if not appdata_root:
        return found
    root = Path(appdata_root)
    try:
        if not root.is_dir():
            return found
    except OSError as exc:
        evidence["errors"].append("cannot stat appdata root %s: %s" % (root, exc))
        return found
    scanned = 0
    try:
        with os.scandir(root) as it:
            for entry in it:
                scanned += 1
                if scanned > APPDATA_MAX_DIRS:
                    evidence["errors"].append(
                        "appdata scan truncated at %d dirs" % APPDATA_MAX_DIRS)
                    break
                deadline.check("appdata-scan")
                try:
                    if not entry.is_dir():
                        continue
                except OSError:
                    continue
                candidate = Path(entry.path) / "Data" / "agents.db"
                try:
                    if candidate.is_file():
                        found.append(candidate)
                        if len(found) >= APPDATA_MAX_DBS:
                            evidence["errors"].append(
                                "appdata db discovery truncated at %d files"
                                % APPDATA_MAX_DBS)
                            break
                except OSError:
                    continue
    except OSError as exc:
        evidence["errors"].append("cannot scan appdata root %s: %s" % (root, exc))
    found.sort()
    return found


def dedup_db_paths(paths):
    seen = set()
    out = []
    for p in paths:
        try:
            key = str(Path(p).resolve()).lower()
        except OSError:
            key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(Path(p))
    return out


def build_kernel_id_map(agent_dbs, deadline: Deadline, evidence: Evidence):
    """id -> agent_session_id, sourced from real agents.db rows only."""
    mapping = {}
    conflicts = 0
    for agents_db in agent_dbs:
        deadline.check("kernel-map:%s" % agents_db.name)
        con = None
        try:
            con = open_sqlite_readonly(agents_db)
            cols = {r[1] for r in con.execute("PRAGMA table_info(sessions)")}
            if "agent_session_id" not in cols:
                evidence["db_without_agent_session_id"].append(str(agents_db))
                continue
            if "id" not in cols:
                evidence["errors"].append(
                    "skip kernel map %s: sessions table missing id column" % agents_db)
                continue
            sql = ("SELECT id, agent_session_id FROM sessions "
                   "WHERE agent_session_id IS NOT NULL AND agent_session_id != ''")
            for sid, kid in con.execute(sql):
                deadline.check("kernel-map-row:%s" % agents_db.name)
                if sid is None:
                    continue
                kid_clean = _clean_kernel_id(kid)
                if not kid_clean:
                    continue
                sid = str(sid)
                if sid in mapping:
                    if mapping[sid] != kid_clean:
                        conflicts += 1
                    continue
                mapping[sid] = kid_clean
        except DeadlineExceeded:
            raise
        except sqlite3.Error as exc:
            evidence["errors"].append(
                "sqlite error (kernel map) on %s: %s" % (agents_db, exc))
        finally:
            if con is not None:
                try:
                    con.close()
                except Exception:
                    pass
    evidence["kernel_id_conflicts"] = conflicts
    return mapping


def discover_nearby_jsonls(agents_db: Path):
    """Legacy jsonls live next to agents.db: <userData>/Data/Agents/*/.eureka/*.jsonl"""
    out = []
    data_dir = agents_db.parent  # .../userData/Data
    agents_dir = data_dir / "Agents"
    if not agents_dir.exists():
        return out
    for child in sorted(agents_dir.iterdir()):
        candidate = child / ".eureka" / "sessions.index.jsonl"
        if candidate.is_file():
            out.append(candidate)
    return out


def read_db_root_rows(agents_db: Path, deadline: Deadline, evidence: Evidence,
                      limit_state: dict):
    rows = []
    con = None
    try:
        con = open_sqlite_readonly(agents_db)
        cur = con.cursor()
        cols = {r[1] for r in cur.execute("PRAGMA table_info(sessions)")}
        if "id" not in cols:
            evidence["errors"].append(
                "skip %s: sessions table missing id column" % agents_db)
            return rows
        if "parent_session_id" not in cols or "workspace_key" not in cols:
            # legacy agents DB (e.g. old CherryStudio) with no session shape
            evidence["db_without_session_columns"].append(str(agents_db))
            return rows
        select_cols = ["id"] + [
            c for c in ("agent_id", "agent_type", "name", "model", "source",
                        "parent_session_id", "accessible_paths", "workspace_key",
                        "created_at", "updated_at", "configuration")
            if c in cols]
        if "deleted" in cols:
            select_cols.append("deleted")
        elif "deleted_at" in cols:
            select_cols.append("deleted_at")
        if "agent_session_id" in cols:
            select_cols.append("agent_session_id")
        sql = "SELECT %s FROM sessions WHERE parent_session_id IS NULL" % ",".join(select_cols)
        for raw in cur.execute(sql):
            deadline.check("db-scan:%s" % agents_db.name)
            rec = dict(zip(select_cols, raw))
            if "deleted_at" in rec and rec.get("deleted") is None:
                rec["deleted"] = 1 if rec.get("deleted_at") else 0
            if not _db_row_admitted(rec):
                continue
            rows.append(rec)
            if limit_state["limit"] is not None and len(rows) + limit_state["used"] >= limit_state["limit"]:
                evidence["limit_rows_hit"] = True
                break
    except DeadlineExceeded:
        raise
    except sqlite3.Error as exc:
        evidence["errors"].append("sqlite error on %s: %s" % (agents_db, exc))
    finally:
        if con is not None:
            try:
                con.close()
            except Exception:
                pass
    return rows


def _db_row_admitted(rec: dict) -> bool:
    if rec.get("id") is None:
        return False
    source = rec.get("source")
    if source is not None and str(source) != "user":
        return False
    if is_mirror_configuration(rec.get("configuration")):
        return False
    if truthy_deleted(rec.get("deleted")):
        return False
    return True


def scan_jsonl(jsonl_path: Path, deadline: Deadline, evidence: Evidence,
               seen_ids: set, workspace_rows: dict, workspace_sources: dict,
               limit_state: dict):
    """Stream the jsonl line by line. Fills workspace_rows only for ids not in seen_ids."""
    count = 0
    file_workspaces = set()
    try:
        with open(jsonl_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                deadline.check("jsonl:%s" % jsonl_path.name)
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    evidence["errors"].append(
                        "bad json line in %s" % jsonl_path)
                    continue
                if not isinstance(rec, dict):
                    continue
                if not _jsonl_row_admitted(rec):
                    continue
                sid = rec.get("id")
                if sid is None or sid in seen_ids:
                    continue
                ws = _normalize_workspace_key(rec.get("workspace_key"))
                if not ws:
                    evidence["skipped_null_workspace"] += 1
                    continue
                seen_ids.add(sid)
                row = make_row(rec)
                workspace_rows.setdefault(ws, []).append(("jsonl", row))
                workspace_sources.setdefault(ws, set()).add(str(jsonl_path))
                file_workspaces.add(ws)
                count += 1
                if limit_state["limit"] is not None and limit_state["used"] + count >= limit_state["limit"]:
                    evidence["limit_rows_hit"] = True
                    return count, file_workspaces
    except DeadlineExceeded:
        raise
    except OSError as exc:
        evidence["errors"].append("cannot read %s: %s" % (jsonl_path, exc))
    return count, file_workspaces


def _jsonl_row_admitted(rec: dict) -> bool:
    if rec.get("parent_session_id") not in (None, ""):
        return False
    source = rec.get("source")
    if source is not None and str(source) != "user":
        return False
    if not rec.get("model"):
        return False
    if truthy_deleted(rec.get("deleted")):
        return False
    if is_mirror_configuration(rec.get("configuration")):
        return False
    return True


# -------------------------------------------------------------- writing

def _ensure_target_columns(con: sqlite3.Connection) -> None:
    """Idempotent ALTER for columns added after the initial schema."""
    existing = {r[1] for r in con.execute("PRAGMA table_info(root_sessions)")}
    for name, decl in TARGET_ADDED_COLUMNS:
        if name not in existing:
            con.execute(
                "ALTER TABLE root_sessions ADD COLUMN %s %s" % (name, decl))
            existing.add(name)


def ensure_target_db(db_path: Path, evidence: Evidence, dry_run: bool) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists() and not dry_run:
        backup_target_db(db_path, evidence)
    con = sqlite3.connect(str(db_path), timeout=5.0)
    con.execute("PRAGMA busy_timeout=5000")
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(TARGET_TABLE_DDL)
    _ensure_target_columns(con)
    for ddl in TARGET_INDEX_DDL:
        con.execute(ddl)
    con.commit()
    return con


def prepare_rows(entries, kernel_id_map: dict, counters: dict):
    """Attach effective agent_session_id (own DB value > kernel map) + content_state."""
    prepared = []
    for _kind, row in entries:
        r = dict(row)
        own = _clean_kernel_id(r.get("agent_session_id"))
        sid = own
        if not sid:
            sid = _clean_kernel_id(kernel_id_map.get(r.get("id")))
            if sid:
                counters["kernel_id_backfilled"] += 1
        r["agent_session_id"] = sid
        r["content_state"] = "available" if sid else "archived"
        prepared.append(r)
    return prepared


def apply_content_state(con: sqlite3.Connection, workspace_key: str,
                        deadline: Deadline) -> None:
    """Recompute content_state for every directory row of this workspace."""
    deadline.check("content-state:%s" % workspace_key)
    con.execute(
        "UPDATE root_sessions SET content_state = " + TARGET_CONTENT_STATE_SQL +
        " WHERE workspace_key = ?", (workspace_key,))
    con.commit()


def directory_kernel_stats(con: sqlite3.Connection, workspace_key: str):
    """(total_rows, with_kernel_id, archived) straight from the directory."""
    total, with_kid = con.execute(
        "SELECT COUNT(*), "
        "COALESCE(SUM(CASE WHEN agent_session_id IS NOT NULL AND agent_session_id != '' "
        "THEN 1 ELSE 0 END), 0) "
        "FROM root_sessions WHERE workspace_key=?",
        (workspace_key,)).fetchone()
    total = int(total or 0)
    with_kid = int(with_kid or 0)
    return total, with_kid, total - with_kid


def upsert_rows(con: sqlite3.Connection, rows: list, deadline: Deadline) -> int:
    written = 0
    batch = []
    for row in rows:
        deadline.check("upsert")
        batch.append(tuple(row.get(f) for f in ROW_FIELDS))
        if len(batch) >= BATCH_SIZE:
            con.executemany(UPSERT_SQL, batch)
            con.commit()
            written += len(batch)
            batch = []
    if batch:
        con.executemany(UPSERT_SQL, batch)
        con.commit()
        written += len(batch)
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.commit()
    return written


# ---------------------------------------------------------------- main

def run(args) -> int:
    deadline = Deadline(args.deadline_s)
    evidence = _new_evidence(deadline, args)
    instances_root = Path(args.instances_root)
    limit_state = {"limit": args.limit_rows, "used": 0}

    workspace_rows = {}      # ws -> [("db"|"jsonl", row)]
    workspace_sources = {}   # ws -> {jsonl paths}
    seen_ids = set()
    scanned_jsonls = set()
    explicit_workspaces = []

    try:
        # 0) discover DBs: instances root + APPDATA/<X>/Data/agents.db
        appdata_root = None
        if not getattr(args, "no_appdata", False):
            appdata_root = getattr(args, "appdata_root", None) or os.environ.get("APPDATA")
        evidence["appdata_root"] = str(appdata_root) if appdata_root else None
        appdata_dbs = []
        if appdata_root:
            appdata_dbs = discover_appdata_dbs(appdata_root, deadline, evidence)
        evidence["appdata_db_files"] = len(appdata_dbs)
        evidence["appdata_dbs"] = [str(p) for p in appdata_dbs]

        agent_dbs = dedup_db_paths(
            discover_agent_dbs(instances_root, deadline) + list(appdata_dbs))
        evidence["scanned_db_files"] = len(agent_dbs)

        # 0b) kernel id map (id -> agent_session_id) from all discoverable DBs
        kernel_id_map = build_kernel_id_map(agent_dbs, deadline, evidence)
        evidence["kernel_id_map_size"] = len(kernel_id_map)
        backfill_counters = {"kernel_id_backfilled": 0}

        # 1) scan all DBs first (DB rows win on duplicate ids)
        for agents_db in agent_dbs:
            deadline.check("db-loop")
            raw_rows = read_db_root_rows(agents_db, deadline, evidence, limit_state)
            for rec in raw_rows:
                sid = rec.get("id")
                ws = _normalize_workspace_key(rec.get("workspace_key"))
                if not ws:
                    evidence["skipped_null_workspace"] += 1
                    continue
                if sid in seen_ids:
                    continue
                seen_ids.add(sid)
                workspace_rows.setdefault(ws, []).append(("db", make_row(rec)))
                evidence["source_db_root_count"] += 1
                limit_state["used"] += 1
                if limit_state["limit"] is not None and limit_state["used"] >= limit_state["limit"]:
                    evidence["limit_rows_hit"] = True
                    break
            if evidence["limit_rows_hit"]:
                break

        # 2) then stream legacy jsonls: only fill ids missing from DB
        jsonl_candidates = []
        for agents_db in agent_dbs:
            jsonl_candidates.extend(discover_nearby_jsonls(agents_db))
        for ws_arg in (args.workspace or []):
            explicit_workspaces.append(Path(ws_arg))
            jsonl_candidates.append(
                Path(ws_arg) / ".eureka" / "sessions.index.jsonl")

        for jsonl in jsonl_candidates:
            if evidence["limit_rows_hit"]:
                break
            deadline.check("jsonl-loop")
            if not jsonl.is_file():
                continue
            key = str(jsonl.resolve()).lower()
            if key in scanned_jsonls:
                continue
            scanned_jsonls.add(key)
            evidence["scanned_jsonl_files"] += 1
            n, _ = scan_jsonl(jsonl, deadline, evidence, seen_ids,
                              workspace_rows, workspace_sources, limit_state)
            evidence["jsonl_root_count"] += n
            limit_state["used"] += n

        evidence["dedup_after"] = len(seen_ids)

        # 3) ensure explicit workspaces are migration targets even with no rows
        extra_targets = {}
        for ws_path in explicit_workspaces:
            key = _normalize_workspace_key(ws_path.resolve().as_posix())
            if key and key not in workspace_rows:
                extra_targets[key] = []

        targets = dict(workspace_rows)
        targets.update(extra_targets)

        # 4) per workspace write
        for ws, entries in sorted(targets.items()):
            deadline.check("workspace-write")
            db_rows = [r for k, r in entries if k == "db"]
            jsonl_rows = [r for k, r in entries if k == "jsonl"]
            prepared = prepare_rows(entries, kernel_id_map, backfill_counters)
            with_kid = sum(1 for r in prepared if r["agent_session_id"])
            ws_archived = len(prepared) - with_kid
            ws_evidence = {
                "db_root": len(db_rows),
                "jsonl_root": len(jsonl_rows),
                "upserted": 0,
                "with_kernel_id": with_kid,
                "archived": ws_archived,
                "directory_rows": 0,
                "directory_with_kernel_id": 0,
                "directory_archived": 0,
            }
            evidence["per_workspace"][ws] = ws_evidence
            for _, row in entries:
                agent = row.get("agent_id") or ""
                evidence["per_agent"][agent] = evidence["per_agent"].get(agent, 0) + 1
            if args.dry_run:
                ws_evidence["upserted"] = len(prepared)
                ws_evidence["directory_rows"] = None
                ws_evidence["directory_with_kernel_id"] = None
                ws_evidence["directory_archived"] = None
                evidence["directory_rows_total"] = None
                # dry-run: totals reflect the rows we would write
                evidence["total_with_kernel_id"] += with_kid
                evidence["total_archived"] += ws_archived
                continue

            eureka_dir = target_eureka_dir(ws)
            db_path = eureka_dir / "sessions.index.db"
            con = None
            try:
                con = ensure_target_db(db_path, evidence, dry_run=False)
                written = upsert_rows(con, prepared, deadline)
                ws_evidence["upserted"] = written
                apply_content_state(con, ws, deadline)
                total, dir_with_kid, dir_archived = directory_kernel_stats(con, ws)
                ws_evidence["directory_rows"] = total
                ws_evidence["directory_with_kernel_id"] = dir_with_kid
                ws_evidence["directory_archived"] = dir_archived
                evidence["total_with_kernel_id"] += dir_with_kid
                evidence["total_archived"] += dir_archived
                if evidence["directory_rows_total"] is not None:
                    evidence["directory_rows_total"] += total
                else:
                    evidence["directory_rows_total"] = total
            finally:
                if con is not None:
                    con.close()

        evidence["kernel_id_backfilled"] = backfill_counters["kernel_id_backfilled"]

        # 5) archive legacy jsonl (only those feeding migrated workspaces)
        migrated = set(targets.keys())
        migrated_lower = {ws.lower(): ws for ws in migrated}
        for path_str in sorted(scanned_jsonls):
            deadline.check("archive")
            p = Path(path_str)
            if not p.is_file():
                continue
            owners = set()
            for ws in migrated:
                if p in {Path(s) for s in workspace_sources.get(ws, set())}:
                    owners.add(ws)
            if not owners:
                direct_owner = _jsonl_owner_workspace(p)
                if direct_owner and direct_owner.lower() in migrated_lower:
                    owners.add(migrated_lower[direct_owner.lower()])
            if owners:
                archive_legacy_jsonl(p, evidence, args.dry_run)

        return 0
    except DeadlineExceeded as exc:
        evidence["deadline_hit"] = True
        evidence["errors"].append(str(exc))
        print("ERROR: %s" % exc, file=sys.stderr)
        return 3
    except Exception as exc:  # noqa: BLE001
        evidence["errors"].append("%s: %s" % (type(exc).__name__, exc))
        print("ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 1
    finally:
        evidence["elapsed_s"] = round(deadline.elapsed(), 3)
        evidence["deadline_hit"] = evidence["deadline_hit"] or deadline.hit
        _emit_evidence(evidence, args)


def _jsonl_owner_workspace(jsonl_path: Path):
    """Best-effort: <workspace>/.eureka/sessions.index.jsonl -> <workspace>"""
    if jsonl_path.parent.name.lower() != ".eureka":
        return None
    return _normalize_workspace_key(jsonl_path.parent.parent.resolve().as_posix())


def _emit_evidence(evidence: Evidence, args) -> None:
    payload = dict(evidence)
    sys.stdout.write(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
    sys.stdout.write("\n")
    out = getattr(args, "evidence_out", None)
    if out:
        try:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            Path(out).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
                encoding="utf-8")
        except OSError as exc:
            print("ERROR: cannot write evidence to %s: %s" % (out, exc), file=sys.stderr)


# ------------------------------------------------------------ self-test

ROOT_USER_ID = "sess_root_user"
CHILD_ID = "sess_child"
MIRROR_ID = "sess_mirror"
TOMBSTONE_ID = "sess_tombstone"
DUP_ID = "sess_dup"
JSONL_ONLY_ID = "sess_jsonl_only"
JSONL_EMPTY_MODEL_ID = "sess_jsonl_empty_model"
DB_EMPTY_MODEL_ID = "sess_db_empty_model"  # DB side does NOT require model
ROOT_KERNEL_ID = "ses_kernel_root"
DUP_KERNEL_ID = "ses_kernel_dup_cross_db"


def _make_fake_agents_db(db_path: Path, workspace_key: str) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    try:
        con.execute("""
            CREATE TABLE sessions (
              id TEXT PRIMARY KEY NOT NULL,
              agent_type TEXT NOT NULL,
              agent_id TEXT NOT NULL,
              name TEXT NOT NULL,
              model TEXT NOT NULL,
              accessible_paths TEXT,
              configuration TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              parent_session_id TEXT,
              source TEXT DEFAULT 'user',
              workspace_key TEXT,
              deleted INTEGER DEFAULT 0,
              agent_session_id TEXT
            )""")
        base = dict(agent_id="agent_a", agent_type="eureka", created_at="2026-01-01T00:00:00.000Z",
                    updated_at="2026-01-01T00:00:00.000Z", parent_session_id=None,
                    source="user", workspace_key=workspace_key, configuration=None,
                    accessible_paths=None, deleted=0, agent_session_id=None)
        rows = [
            dict(base, id=ROOT_USER_ID, name="root-ok", model="deepseek-flash",
                 accessible_paths='["d:/tmp/ws1"]', agent_session_id=ROOT_KERNEL_ID),
            dict(base, id=CHILD_ID, name="child", model="deepseek-flash",
                 parent_session_id=ROOT_USER_ID),
            dict(base, id=MIRROR_ID, name="mirror", model="deepseek-flash",
                 configuration='{"mirror":1}'),
            dict(base, id=TOMBSTONE_ID, name="tomb", model="deepseek-flash", deleted=1),
            dict(base, id=DUP_ID, name="db-wins", model="deepseek-flash",
                 agent_session_id=None),
            dict(base, id=DB_EMPTY_MODEL_ID, name="db-empty-model", model="",
                 agent_session_id=""),
        ]
        cols = ["id", "agent_id", "agent_type", "name", "model", "accessible_paths",
                "configuration", "created_at", "updated_at", "parent_session_id",
                "source", "workspace_key", "deleted", "agent_session_id"]
        sql = "INSERT INTO sessions (%s) VALUES (%s)" % (
            ",".join(cols), ",".join("?" for _ in cols))
        con.executemany(sql, [tuple(r[c] for c in cols) for r in rows])
        con.commit()
    finally:
        con.close()


def _make_fake_cross_db(db_path: Path, workspace_key: str) -> None:
    """Second agents.db: same id as DUP_ID but carries the kernel id.

    parent_session_id is non-null so this DB contributes no root rows; it only
    feeds the cross-DB kernel id map.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    try:
        con.execute("""
            CREATE TABLE sessions (
              id TEXT PRIMARY KEY NOT NULL,
              agent_type TEXT NOT NULL,
              agent_id TEXT NOT NULL,
              name TEXT NOT NULL,
              model TEXT NOT NULL,
              accessible_paths TEXT,
              configuration TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              parent_session_id TEXT,
              source TEXT DEFAULT 'user',
              workspace_key TEXT,
              deleted INTEGER DEFAULT 0,
              agent_session_id TEXT
            )""")
        con.execute(
            "INSERT INTO sessions (id, agent_type, agent_id, name, model, "
            "created_at, updated_at, parent_session_id, source, workspace_key, "
            "deleted, agent_session_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (DUP_ID, "eureka", "agent_a", "dup-source", "deepseek-flash",
             "2026-01-01T00:00:00.000Z", "2026-01-01T00:00:00.000Z",
             "sess_some_parent", "eureka", workspace_key, 0, DUP_KERNEL_ID))
        con.execute(
            "INSERT INTO sessions (id, agent_type, agent_id, name, model, "
            "created_at, updated_at, parent_session_id, source, workspace_key, "
            "deleted, agent_session_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            ("sess_no_col_legacy", "eureka", "agent_a", "legacy", "deepseek-flash",
             "2026-01-01T00:00:00.000Z", "2026-01-01T00:00:00.000Z",
             None, "eureka", workspace_key, 0, None))
        con.commit()
    finally:
        con.close()


def _write_fake_jsonl(path: Path, workspace_key: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    base = dict(agent_id="agent_a", agent_type="eureka",
                accessible_paths=[workspace_key], created_at="2026-01-01T00:00:00.000Z",
                updated_at="2026-01-01T00:00:00.000Z", parent_session_id=None,
                source="user", workspace_key=workspace_key)
    rows = [
        dict(base, id=JSONL_ONLY_ID, name="jsonl-only", model="deepseek-flash"),
        dict(base, id=JSONL_EMPTY_MODEL_ID, name="jsonl-empty-model", model=""),
        dict(base, id=DUP_ID, name="jsonl-should-lose", model="deepseek-flash"),
        dict(base, id="sess_jsonl_child", name="jsonl-child", model="deepseek-flash",
             parent_session_id=JSONL_ONLY_ID),
        dict(base, id="sess_jsonl_deleted", name="jsonl-deleted", model="deepseek-flash",
             deleted=True),
        dict(base, id="sess_jsonl_mirror", name="jsonl-mirror", model="deepseek-flash",
             configuration={"mirror": 1}),
    ]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


class _SelfTestFailure(AssertionError):
    pass


def _check(cond, msg):
    if not cond:
        raise _SelfTestFailure(msg)


def run_self_test() -> int:
    import tempfile

    tmp = Path(tempfile.mkdtemp(prefix="migrate_roots_selftest_"))
    try:
        instances = tmp / "instances"
        inst = instances / "dev-0"
        data_dir = inst / "userData" / "Data"
        db_path = data_dir / "agents.db"
        ws_dir = data_dir / "Agents" / "ws1"
        ws_key = ws_dir.resolve().as_posix()
        jsonl_path = ws_dir / ".eureka" / "sessions.index.jsonl"

        # second fake agents.db (cross-DB kernel id source; no root rows)
        cross_db = instances / "dev-1" / "userData" / "Data" / "agents.db"

        _make_fake_agents_db(db_path, ws_key)
        _make_fake_cross_db(cross_db, ws_key)
        _write_fake_jsonl(jsonl_path, ws_key)

        class Args:
            instances_root = str(instances)
            workspace = []
            dry_run = False
            deadline_s = 60
            evidence_out = None
            limit_rows = None
            appdata_root = None
            no_appdata = True

        import contextlib
        import io

        def run_once(**overrides):
            a = Args()
            for k, v in overrides.items():
                setattr(a, k, v)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = run(a)
            try:
                ev = json.loads(buf.getvalue())
            except Exception:
                ev = {}
            return code, ev

        target_db = ws_dir / ".eureka" / "sessions.index.db"

        # --- dry run first: must not create/rename anything
        code, ev = run_once(dry_run=True)
        _check(code == 0, "dry-run exit code %r" % code)
        _check(not target_db.exists(), "dry-run must not create target db")
        _check(jsonl_path.exists(), "dry-run must not rename jsonl")
        _check(ev.get("dry_run") is True, "dry-run flag missing in evidence")
        _check(ev.get("source_db_root_count") == 3,
               "dry-run source_db_root_count=%r (expected 3: root-ok + dup + db-null-model)"
               % ev.get("source_db_root_count"))
        _check(ev.get("jsonl_root_count") == 1,
               "dry-run jsonl_root_count=%r (expected 1)" % ev.get("jsonl_root_count"))
        _check(ev.get("dedup_after") == 4,
               "dry-run dedup_after=%r (expected 4)" % ev.get("dedup_after"))
        _check(ev.get("kernel_id_map_size") == 2,
               "dry-run kernel_id_map_size=%r (expected 2: root + cross-db dup)"
               % ev.get("kernel_id_map_size"))
        _check(ev.get("kernel_id_backfilled") == 1,
               "dry-run kernel_id_backfilled=%r (expected 1: dup via cross-db)"
               % ev.get("kernel_id_backfilled"))
        _check(ev.get("total_with_kernel_id") == 2,
               "dry-run total_with_kernel_id=%r (expected 2)"
               % ev.get("total_with_kernel_id"))
        _check(ev.get("total_archived") == 2,
               "dry-run total_archived=%r (expected 2)"
               % ev.get("total_archived"))
        dry_ws = ev["per_workspace"].get(_normalize_workspace_key(ws_key), {})
        _check(dry_ws.get("with_kernel_id") == 2,
               "dry-run ws.with_kernel_id=%r" % dry_ws.get("with_kernel_id"))
        _check(dry_ws.get("archived") == 2,
               "dry-run ws.archived=%r" % dry_ws.get("archived"))
        _check(not target_db.exists(), "dry-run must not create target db (post-check)")

        # --- real run
        code, ev = run_once()
        _check(code == 0, "real run exit code %r (evidence=%r)" % (code, ev))
        _check(target_db.exists(), "target db not created")
        _check(not jsonl_path.exists(), "jsonl not renamed")
        archived = Path(str(jsonl_path) + LEGACY_SUFFIX_BASE)
        _check(archived.exists(), "archive file missing")

        real_ev = ev
        _check(ev["source_db_root_count"] == 3,
               "source_db_root_count=%r expected 3" % ev["source_db_root_count"])
        _check(ev["jsonl_root_count"] == 1,
               "jsonl_root_count=%r expected 1" % ev["jsonl_root_count"])
        _check(ev["dedup_after"] == 4, "dedup_after=%r expected 4" % ev["dedup_after"])
        _check(ev["directory_rows_total"] == 4,
               "directory_rows_total=%r expected 4" % ev["directory_rows_total"])
        _check(ev["skipped_null_workspace"] == 0,
               "skipped_null_workspace=%r expected 0" % ev["skipped_null_workspace"])
        _check(len(ev["archived_jsonl"]) == 1, "archived_jsonl should have 1 entry")
        ws_ev = ev["per_workspace"].get(_normalize_workspace_key(ws_key), {})
        _check(ws_ev.get("db_root") == 3, "per_workspace.db_root=%r" % ws_ev.get("db_root"))
        _check(ws_ev.get("jsonl_root") == 1, "per_workspace.jsonl_root=%r" % ws_ev.get("jsonl_root"))
        _check(ws_ev.get("upserted") == 4, "per_workspace.upserted=%r" % ws_ev.get("upserted"))
        _check(ws_ev.get("directory_rows") == 4, "per_workspace.directory_rows=%r" % ws_ev.get("directory_rows"))
        _check(ws_ev.get("with_kernel_id") == 2,
               "per_workspace.with_kernel_id=%r expected 2" % ws_ev.get("with_kernel_id"))
        _check(ws_ev.get("archived") == 2,
               "per_workspace.archived=%r expected 2" % ws_ev.get("archived"))
        _check(ws_ev.get("directory_with_kernel_id") == 2,
               "per_workspace.directory_with_kernel_id=%r expected 2"
               % ws_ev.get("directory_with_kernel_id"))
        _check(ws_ev.get("directory_archived") == 2,
               "per_workspace.directory_archived=%r expected 2"
               % ws_ev.get("directory_archived"))
        _check(ev.get("kernel_id_map_size") == 2,
               "kernel_id_map_size=%r expected 2" % ev.get("kernel_id_map_size"))
        _check(ev.get("kernel_id_backfilled") == 1,
               "kernel_id_backfilled=%r expected 1" % ev.get("kernel_id_backfilled"))
        _check(ev.get("total_with_kernel_id") == 2,
               "total_with_kernel_id=%r expected 2" % ev.get("total_with_kernel_id"))
        _check(ev.get("total_archived") == 2,
               "total_archived=%r expected 2" % ev.get("total_archived"))
        _check(ev.get("archived_reason") == ARCHIVED_REASON,
               "archived_reason=%r" % ev.get("archived_reason"))
        _check(ev.get("appdata_db_files") == 0 and ev.get("appdata_dbs") == [],
               "self-test must not scan real APPDATA")

        con = sqlite3.connect(str(target_db))
        try:
            ids = {r[0] for r in con.execute("SELECT id FROM root_sessions")}
            _check(ids == {ROOT_USER_ID, DB_EMPTY_MODEL_ID, DUP_ID, JSONL_ONLY_ID},
                   "unexpected ids in directory: %r" % sorted(ids))
            n = con.execute("SELECT COUNT(*) FROM root_sessions").fetchone()[0]
            _check(n == 4, "directory row count %r expected 4" % n)
            dup_name = con.execute(
                "SELECT name FROM root_sessions WHERE id=?", (DUP_ID,)).fetchone()
            _check(dup_name is not None and dup_name[0] == "db-wins",
                   "DB row must win on duplicate id (got %r)" % (dup_name,))
            jsonl_name = con.execute(
                "SELECT name FROM root_sessions WHERE id=?", (JSONL_ONLY_ID,)).fetchone()
            _check(jsonl_name is not None and jsonl_name[0] == "jsonl-only",
                   "jsonl-only row missing")
            cols = {r[1] for r in con.execute("PRAGMA table_info(root_sessions)")}
            _check("agent_session_id" in cols, "agent_session_id column missing")
            _check("content_state" in cols, "content_state column missing")
            kernel_by_id = dict(con.execute(
                "SELECT id, agent_session_id FROM root_sessions"))
            _check(kernel_by_id.get(ROOT_USER_ID) == ROOT_KERNEL_ID,
                   "ROOT_USER_ID kernel id=%r expected %r"
                   % (kernel_by_id.get(ROOT_USER_ID), ROOT_KERNEL_ID))
            _check(kernel_by_id.get(DUP_ID) == DUP_KERNEL_ID,
                   "DUP cross-db backfill=%r expected %r"
                   % (kernel_by_id.get(DUP_ID), DUP_KERNEL_ID))
            _check(kernel_by_id.get(DB_EMPTY_MODEL_ID) in (None, ""),
                   "DB_EMPTY_MODEL_ID must stay empty (got %r)"
                   % kernel_by_id.get(DB_EMPTY_MODEL_ID))
            _check(kernel_by_id.get(JSONL_ONLY_ID) in (None, ""),
                   "JSONL_ONLY_ID must stay empty (got %r)"
                   % kernel_by_id.get(JSONL_ONLY_ID))
            states = dict(con.execute("SELECT id, content_state FROM root_sessions"))
            _check(states.get(ROOT_USER_ID) == "available",
                   "ROOT content_state=%r" % states.get(ROOT_USER_ID))
            _check(states.get(DUP_ID) == "available",
                   "DUP content_state=%r" % states.get(DUP_ID))
            _check(states.get(DB_EMPTY_MODEL_ID) == "archived",
                   "DB_EMPTY_MODEL_ID content_state=%r" % states.get(DB_EMPTY_MODEL_ID))
            _check(states.get(JSONL_ONLY_ID) == "archived",
                   "JSONL_ONLY_ID content_state=%r" % states.get(JSONL_ONLY_ID))
            n_archived = con.execute(
                "SELECT COUNT(*) FROM root_sessions WHERE content_state='archived'"
            ).fetchone()[0]
            _check(n_archived == 2,
                   "directory archived count %r expected 2" % n_archived)
            idx = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='index'")}
            _check("idx_root_sessions_ws_agent" in idx, "missing idx_root_sessions_ws_agent")
            _check("idx_root_sessions_ws" in idx, "missing idx_root_sessions_ws")
            jm = con.execute("PRAGMA journal_mode").fetchone()[0].lower()
            _check(jm == "wal", "journal_mode=%r expected wal" % jm)
        finally:
            con.close()

        # --- second run: target exists -> backup; jsonl is gone -> no archive
        code, ev = run_once()
        _check(code == 0, "second run exit code %r" % code)
        _check(len(ev["backup_paths"]) == 1,
               "second run should create 1 backup (got %r)" % ev["backup_paths"])
        _check(Path(ev["backup_paths"][0]).exists(), "backup file missing")
        _check(ev["archived_jsonl"] == [], "second run should not archive again")
        _check(ev["total_with_kernel_id"] == 2,
               "second run total_with_kernel_id=%r" % ev["total_with_kernel_id"])
        _check(ev["total_archived"] == 2,
               "second run total_archived=%r" % ev["total_archived"])

        # idempotency: non-empty kernel ids must survive a re-run
        con = sqlite3.connect(str(target_db))
        try:
            kernel_by_id = dict(con.execute(
                "SELECT id, agent_session_id FROM root_sessions"))
            _check(kernel_by_id.get(ROOT_USER_ID) == ROOT_KERNEL_ID,
                   "second run cleared ROOT kernel id (%r)"
                   % kernel_by_id.get(ROOT_USER_ID))
            _check(kernel_by_id.get(DUP_ID) == DUP_KERNEL_ID,
                   "second run cleared DUP kernel id (%r)"
                   % kernel_by_id.get(DUP_ID))
            states = dict(con.execute("SELECT id, content_state FROM root_sessions"))
            _check(states.get(ROOT_USER_ID) == "available"
                   and states.get(DB_EMPTY_MODEL_ID) == "archived",
                   "second run content_state drifted: %r" % states)
            cols = {r[1] for r in con.execute("PRAGMA table_info(root_sessions)")}
            _check(cols >= {"agent_session_id", "content_state"},
                   "second run lost added columns: %r" % sorted(cols))
            n_rows = con.execute("SELECT COUNT(*) FROM root_sessions").fetchone()[0]
            _check(n_rows == 4, "second run row count %r expected 4" % n_rows)
        finally:
            con.close()

        # --- idempotent ALTER on a legacy (pre-upgrade) target schema
        legacy_dir = tmp / "legacy_ws" / ".eureka"
        legacy_dir.mkdir(parents=True, exist_ok=True)
        legacy_db = legacy_dir / "sessions.index.db"
        lcon = sqlite3.connect(str(legacy_db))
        try:
            lcon.execute("""
                CREATE TABLE root_sessions (
                  id TEXT PRIMARY KEY,
                  agent_id TEXT,
                  agent_type TEXT,
                  name TEXT,
                  model TEXT,
                  source TEXT,
                  parent_session_id TEXT,
                  accessible_paths TEXT,
                  workspace_key TEXT,
                  deleted INTEGER DEFAULT 0,
                  created_at TEXT,
                  updated_at TEXT
                )""")
            lcon.commit()
        finally:
            lcon.close()
        for attempt in (1, 2):
            stop = Deadline(60)
            evidence = _new_evidence(stop, Args())
            lcon = ensure_target_db(legacy_db, evidence, dry_run=False)
            try:
                cols = {r[1] for r in lcon.execute("PRAGMA table_info(root_sessions)")}
            finally:
                lcon.close()
            _check("agent_session_id" in cols,
                   "ALTER attempt %d: agent_session_id missing" % attempt)
            _check("content_state" in cols,
                   "ALTER attempt %d: content_state missing" % attempt)

        # --- archive suffix .1 when legacy target already exists
        shutil.copy2(archived, jsonl_path)
        code, ev = run_once()
        _check(code == 0, "third run exit code %r" % code)
        _check((Path(str(jsonl_path) + LEGACY_SUFFIX_BASE + ".1")).exists(),
               "archive suffix .1 not created")
        _check(len(ev["backup_paths"]) == 1, "third run backup count %r" % len(ev["backup_paths"]))

        # --- deadline guard: deadline 0 must stop and report
        code, ev = run_once(deadline_s=0)
        _check(code != 0, "deadline 0 must exit non-zero")
        _check(ev.get("deadline_hit") is True, "deadline_hit not reported")

        print("SELF-TEST PASS")
        print(json.dumps({
            "source_db_root_count": real_ev["source_db_root_count"],
            "jsonl_root_count": real_ev["jsonl_root_count"],
            "dedup_after": real_ev["dedup_after"],
            "directory_rows_total": real_ev["directory_rows_total"],
            "kernel_id_map_size": real_ev["kernel_id_map_size"],
            "kernel_id_backfilled": real_ev["kernel_id_backfilled"],
            "total_with_kernel_id": real_ev["total_with_kernel_id"],
            "total_archived": real_ev["total_archived"],
            "content_state_ok": True,
            "alter_idempotent_ok": True,
            "rerun_preserves_kernel_id": True,
            "archived_suffix_ok": True,
            "backup_ok": True,
            "deadline_guard_ok": True,
        }, ensure_ascii=True, sort_keys=True))
        return 0
    except _SelfTestFailure as exc:
        print("SELF-TEST FAIL: %s" % exc, file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print("SELF-TEST FAIL: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ CLI

def build_parser():
    p = argparse.ArgumentParser(
        description="Migrate legacy root sessions into <workspace>/.eureka/sessions.index.db")
    p.add_argument("--instances-root",
                   default=r"D:\eureka_agent\runtime\instances",
                   help="root scanned recursively for */userData/Data/agents.db")
    p.add_argument("--workspace", action="append", default=None,
                   help="extra workspace dir; scans <workspace>/.eureka/sessions.index.jsonl")
    p.add_argument("--appdata-root", default=None,
                   help="APPDATA root scanned for <X>/Data/agents.db "
                        "(default: %%APPDATA%%; ignored when --no-appdata)")
    p.add_argument("--no-appdata", action="store_true",
                   help="disable the APPDATA agents.db scan")
    p.add_argument("--dry-run", action="store_true", help="read-only, no writes/renames")
    p.add_argument("--deadline-s", type=float, default=100.0,
                   help="code-level time wall in seconds (default 100)")
    p.add_argument("--evidence-out", default=None, help="write JSON evidence to this path")
    p.add_argument("--limit-rows", type=int, default=None,
                   help="optional safety cap on total processed rows")
    p.add_argument("--self-test", action="store_true", help="run in-process fixture self-test")
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.deadline_s is None or args.deadline_s > 300:
        print("ERROR: --deadline-s must be <= 300 (hard test ceiling)", file=sys.stderr)
        return 2
    if args.deadline_s <= 0:
        print("ERROR: --deadline-s must be > 0", file=sys.stderr)
        return 2
    if args.limit_rows is not None and args.limit_rows <= 0:
        print("ERROR: --limit-rows must be > 0", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
