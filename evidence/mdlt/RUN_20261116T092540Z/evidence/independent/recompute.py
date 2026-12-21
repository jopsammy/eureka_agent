# -*- coding: utf-8 -*-
"""Independent recomputation of MDLT run. READ-ONLY on product/shared surfaces.
Writes only its own JSON next to this script. Code-level time wall: whole <= 200s,
each DB/HTTP step guarded by watchdog + per-query progress markers.
"""
import json, os, sqlite3, sys, time, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

KERNEL_DB = os.path.expanduser(r"~/.local/share/opencode/opencode-dev.db")
CHERRY_DB = r"D:\eureka_agent\test_reports\instances\dev-58\userData\Data\agents.db"
RUNTIME_PORTS = r"D:\eureka_agent\test_reports\runtime_ports_dev-58.json"
BRIDGE = "http://127.0.0.1:8770/healthz"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = {}
STEP_LOG = []
T0 = time.monotonic()
WALL = 200.0


def step(name):
    dt = round(time.monotonic() - T0, 2)
    STEP_LOG.append({"step": name, "t": dt})
    print("STEP %s t=%.2f" % (name, dt), flush=True)
    if dt > WALL:
        raise SystemExit("WALL_EXCEEDED at %s (%.1fs)" % (name, dt))


def ro_connect(path):
    return sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True, timeout=15)


def safe(name, fn):
    try:
        step("begin:" + name)
        v = fn()
        step("end:" + name)
        return v
    except Exception as e:
        step("err:" + name + ":" + type(e).__name__)
        return {"__error__": "%s: %s" % (type(e).__name__, str(e)[:300])}


def main():
    OUT["kernel_db_exists"] = os.path.exists(KERNEL_DB)
    OUT["cherry_db_exists"] = os.path.exists(CHERRY_DB)

    # ---- kernel DB ----
    def kernel_work():
        c = ro_connect(KERNEL_DB)
        cur = c.cursor()
        res = {}
        # schema of session/part to know columns
        for tbl in ("session", "message", "part"):
            cols = [r[1] for r in cur.execute("PRAGMA table_info(%s)" % tbl)]
            res["schema_" + tbl] = cols
        # all needles present
        rows = cur.execute(
            "SELECT p.session_id, p.data FROM part p WHERE p.data LIKE '%MDLT-MIN-%'"
        ).fetchall()
        import re
        by_needle = {}
        for sid, data in rows:
            for m in re.findall(r"MDLT-MIN-\d+", data or ""):
                by_needle.setdefault(m, set()).add(sid)
        res["needles"] = {k: sorted(v) for k, v in sorted(by_needle.items())}
        res["mdlt_part_row_count"] = len(rows)

        # counterfactual: bogus needle must not exist
        bog = "%MDLT-NONEXIST-BOGUS-999999%"
        cnt = cur.execute("SELECT COUNT(*) FROM part WHERE data LIKE ?", (bog,)).fetchone()[0]
        res["counterfactual_bogus_count"] = cnt
        # second counterfactual: also check in message table
        cnt2 = cur.execute("SELECT COUNT(*) FROM message WHERE data LIKE ?", (bog,)).fetchone()[0]
        res["counterfactual_bogus_message_count"] = cnt2

        # determine target sessions for 173232 and 173225
        targets = {}
        for needle in ("MDLT-MIN-173232", "MDLT-MIN-173225", "MDLT-MIN-172949"):
            sids = sorted(by_needle.get(needle, []))
            targets[needle] = sids
        res["needle_to_sessions"] = targets

        def deep(sid):
            sr = cur.execute(
                "SELECT id, parent_id, agent, model, time_created FROM session WHERE id=?", (sid,)
            ).fetchone()
            msg_rows = cur.execute(
                "SELECT id, data FROM message WHERE session_id=? ORDER BY time_created", (sid,)
            ).fetchall()
            part_rows = cur.execute(
                "SELECT id, message_id, data FROM part WHERE session_id=? ORDER BY time_created", (sid,)
            ).fetchall()
            msgs = []
            for mid, mdata in msg_rows:
                d = json.loads(mdata)
                msgs.append({
                    "id": mid,
                    "role": d.get("role"),
                    "modelID": d.get("modelID"),
                    "providerID": d.get("providerID"),
                    "finish": d.get("finish"),
                    "error": d.get("error"),
                    "time_created": d.get("time", {}).get("created") if isinstance(d.get("time"), dict) else d.get("time_created"),
                    "has_needle": "MDLT-MIN-" in (mdata or ""),
                })
            parts = []
            type_counts = {}
            for pid, mid, pdata in part_rows:
                d = json.loads(pdata)
                t = d.get("type")
                type_counts[t] = type_counts.get(t, 0) + 1
                parts.append({
                    "id": pid, "message_id": mid, "type": t,
                    "text": (d.get("text") or "")[:400],
                    "has_needle": "MDLT-MIN-" in (pdata or ""),
                })
            return {
                "session_row": sr,
                "messages": msgs,
                "part_type_counts": type_counts,
                "parts": parts,
            }

        hot = targets.get("MDLT-MIN-173232") or targets.get("MDLT-MIN-173225")
        res["deep"] = {}
        for sid in (hot or []):
            res["deep"][sid] = deep(sid)
        # also deep first-run session(s)
        first = targets.get("MDLT-MIN-172949") or []
        for sid in first:
            res["deep"][sid] = deep(sid)
        # reference: other sessions time_created window
        rows2 = cur.execute("SELECT id, agent, time_created FROM session ORDER BY time_created DESC LIMIT 8").fetchall()
        res["recent_sessions"] = rows2
        c.close()
        return res

    OUT["kernel"] = safe("kernel", kernel_work)

    # ---- cherry DB ----
    def cherry_work():
        c = ro_connect(CHERRY_DB)
        cur = c.cursor()
        cols = [r[1] for r in cur.execute("PRAGMA table_info(sessions)")]
        res = {"schema_sessions": cols}
        # find rows matching target session ids discovered from kernel
        kd = OUT.get("kernel") or {}
        hot = (kd.get("needle_to_sessions") or {}).get("MDLT-MIN-173232") or \
              (kd.get("needle_to_sessions") or {}).get("MDLT-MIN-173225") or []
        first = (kd.get("needle_to_sessions") or {}).get("MDLT-MIN-172949") or []
        all_sids = list(hot) + list(first)
        res["queried_sids"] = all_sids
        res["rows_for_sids"] = {}
        for sid in all_sids:
            r = cur.execute(
                "SELECT * FROM sessions WHERE agent_session_id=?", (sid,)
            ).fetchall()
            res["rows_for_sids"][sid] = [list(x) for x in r]
        # also check the cherry id claimed by script result
        claimed = "session_1794821549123_6ha2t0vlw"
        try:
            r = cur.execute("SELECT * FROM sessions WHERE id=?", (claimed,)).fetchall()
            res["claimed_id_row"] = [list(x) for x in r]
        except Exception as e:
            res["claimed_id_row_err"] = str(e)
        c.close()
        return res

    OUT["cherry"] = safe("cherry", cherry_work)

    # ---- runtime_ports ----
    def rp_work():
        with open(RUNTIME_PORTS, "r", encoding="utf-8") as f:
            return json.load(f)

    OUT["runtime_ports"] = safe("runtime_ports", rp_work)

    # ---- bridge healthz (read-only GET) ----
    def bridge_work():
        req = urllib.request.Request(BRIDGE, method="GET")
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = resp.read().decode("utf-8", "replace")
            return {"status": resp.status, "body": body[:2000]}

    OUT["bridge"] = safe("bridge", bridge_work)

    OUT["steps"] = STEP_LOG
    OUT["wall_seconds"] = round(time.monotonic() - T0, 2)

    outp = os.path.join(HERE, "recompute_raw.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(OUT, f, ensure_ascii=False, indent=2, default=str)
    print("WROTE " + outp, flush=True)
    print("WALL %.2fs" % (time.monotonic() - T0), flush=True)


if __name__ == "__main__":
    # hard whole wall via watchdog thread
    import threading
    def _kill():
        print("WATCHDOG_FIRE whole>%.0fs" % WALL, flush=True)
        os._exit(9)
    wd = threading.Timer(WALL, _kill)
    wd.daemon = True
    wd.start()
    try:
        main()
    finally:
        wd.cancel()
