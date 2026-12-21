import sqlite3, os, json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

db = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
c = sqlite3.connect(db)

# chain2 sessions (L0..L3)
chain = [
    ("L0", "ses_eef3ab745ffefo4J5V6D6pIV1n"),
    ("L1", "ses_eef3a9ff0ffeIKvEzQmA9rxEM3"),
    ("L2", "ses_eef3a9851ffe5dWCiC9g7h4dey"),
    ("L3", "ses_eef3a90cbffem2GgDFRVSIC4TV"),
]

for lvl, sid in chain:
    print("=" * 72)
    print(f"--- {lvl} {sid} ---")
    parts = c.execute("SELECT data FROM part WHERE session_id=? ORDER BY time_created", (sid,)).fetchall()
    print("parts:", len(parts))
    for (d,) in parts:
        try:
            p = json.loads(d)
        except Exception:
            continue
        t = p.get("type")
        if t == "tool":
            tool = p.get("tool")
            st = p.get("state", {})
            out = st.get("output", "")
            inp = st.get("input", {})
            if tool == "task":
                print(f"  [TOOL] task -> subagent={inp.get('subagent_type')} desc={inp.get('description')}")
                tail = str(out)[-320:]
                print("     OUTPUT tail:", tail.replace("\n", " | "))
            elif tool in ("write", "edit"):
                print(f"  [TOOL] {tool} filePath={inp.get('filePath')}")
            elif tool == "bash":
                print(f"  [TOOL] bash cmd={str(inp.get('command'))[:160]}")
                print("     OUT:", str(out)[-160:].replace("\n", " | "))
            else:
                print(f"  [TOOL] {tool} status={st.get('status')}")
        elif t == "text":
            txt = str(p.get("text", ""))
            # only show report-like or short texts
            if "SHA256=" in txt or "PATH=" in txt:
                print("  [TEXT-REPORT]", txt.replace("\n", " | ")[:400])
            else:
                print("  [TEXT]", txt.replace("\n", " | ")[:200])
    print()

c.close()
print("DONE")
