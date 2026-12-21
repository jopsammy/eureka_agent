# E9R3 O3: DB-side self-check for the red run + global config untouched re-verify.
import hashlib
import json
import os
import sqlite3

OUTDIR = r"D:\eureka_agent\test_reports\f19_live"
DBS = [
    os.path.expanduser(r"~\.local\share\opencode\opencode-dev.db"),
    os.path.expanduser(r"~\.local\share\opencode\opencode.db"),
]
L0 = "ses_eedf5a56effeurjn1FBw0kB30A"
L1 = "ses_eedf54221ffe5X697A7VAJ1Jgz"
NONCE = "20261007_o3red"

report = {"L0": L0, "L1": L1, "nonce": NONCE, "dbs": {}}

for dbpath in DBS:
    entry = {"exists": os.path.exists(dbpath)}
    if not entry["exists"]:
        report["dbs"][dbpath] = entry
        continue
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % dbpath.replace("\\", "/"), uri=True)
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(session)")
        cols = [r[1] for r in cur.fetchall()]
        entry["session_cols"] = cols
        rows = {}
        for sid in (L0, L1):
            cur.execute("SELECT * FROM session WHERE id=?", (sid,))
            r = cur.fetchone()
            if r:
                row = dict(zip(cols, r))
                rows[sid] = row
        entry["sessions"] = rows
        # parts containing nonce (injected content retrievable) and todowrite tool calls
        cur.execute("SELECT COUNT(*) FROM part WHERE data LIKE ?", ("%" + NONCE + "%",))
        entry["parts_with_nonce"] = cur.fetchone()[0]
        for sid in (L0, L1):
            cur.execute("SELECT COUNT(*) FROM part WHERE session_id=? AND data LIKE '%todowrite%'", (sid,))
            entry["todowrite_parts_" + sid] = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM part WHERE session_id=? AND data LIKE '%\"tool\":\"task\"%'", (sid,))
            entry["task_tool_parts_" + sid] = cur.fetchone()[0]
        conn.close()
    except Exception as exc:
        entry["error"] = repr(exc)
    report["dbs"][dbpath] = entry

GLOBALCFG = os.path.expanduser(r"~\.config\opencode\opencode.json")
report["global_cfg_sha256_after_red"] = hashlib.sha256(open(GLOBALCFG, "rb").read()).hexdigest().upper()
report["global_cfg_mtime"] = os.stat(GLOBALCFG).st_mtime

with open(os.path.join(OUTDIR, "e9r3_o3_dbcheck.json"), "w", encoding="utf-8") as fh:
    fh.write(json.dumps(report, ensure_ascii=False, indent=2, default=str))
print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
