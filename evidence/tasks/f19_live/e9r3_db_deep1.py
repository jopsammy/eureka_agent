import sqlite3, os, json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

db = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
c = sqlite3.connect(db)

chain = {
    "L0": "ses_eef3e23fbffeNSS8mAuuAr5VW7",
    "L1": "ses_eef3e0e0effeYA8y5aTrMOMteJ",
    "L2": "ses_eef3e079bffe8EcrYxadBaM1IO",
}

for lvl, sid in chain.items():
    print("=" * 72)
    print(f"--- {lvl} {sid} ---")
    row = c.execute("SELECT agent, parent_id, permission FROM session WHERE id=?", (sid,)).fetchone()
    if row:
        agent, parent, perm = row
        print("agent:", agent, "| parent:", parent)
        print("permission:", perm)
    parts = c.execute(
        "SELECT data FROM part WHERE session_id=? ORDER BY time_created", (sid,)
    ).fetchall()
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
            print(f"  [TOOL] {tool} status={st.get('status')} input_keys={list(inp.keys())}")
            if tool == "task":
                print("     task subagent_type:", inp.get("subagent_type"), "| desc:", inp.get("description"))
                # print subagent's returned report (tail)
                tail = out[-900:] if isinstance(out, str) else str(out)
                print("     task OUTPUT tail:", tail.replace("\n", " | ")[:900])
            elif tool in ("write", "edit"):
                print("     filePath:", inp.get("filePath"), "| content:", str(inp.get("content"))[:200])
            elif tool == "bash":
                print("     command:", str(inp.get("command"))[:300])
                print("     bash output tail:", str(out)[-300:].replace("\n", " | "))
            elif tool == "todowrite":
                print("     todos:", str(inp.get("todos"))[:300])
        elif t == "text":
            txt = p.get("text", "")
            print("  [TEXT]", txt.replace("\n", " | ")[:600])
        elif t == "tool-invocation":
            print("  [tool-invocation]", str(p)[:200])
    print()

c.close()
print("DONE")
