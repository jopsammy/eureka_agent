import json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

path = sys.argv[1]
for ln in open(path, encoding="utf-8", errors="replace").read().splitlines():
    if not ln.strip() or not ln.startswith("{"):
        continue
    try:
        ev = json.loads(ln)
    except Exception:
        continue
    t = ev.get("type")
    if t == "text":
        print("=== TEXT ===")
        print(ev["part"].get("text", ""))
        print()
    elif t == "tool_use":
        p = ev.get("part", {})
        tool = p.get("tool")
        st = p.get("state", {})
        print(f"=== TOOL: {tool} ===")
        print("INPUT:", json.dumps(st.get("input", {}), ensure_ascii=False)[:3000])
        print("OUTPUT:", str(st.get("output", ""))[:3000])
        print()
