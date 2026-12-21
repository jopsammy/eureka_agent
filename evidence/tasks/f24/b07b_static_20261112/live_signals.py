import ast, json, os

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
probe = json.load(open(os.path.join(HERE, "scripts_probe.json"), encoding="utf-8"))

LIVE_MODS = {"websockets", "playwright", "requests", "sqlite3", "subprocess", "asyncio"}
LIVE_NAMES = {"cdp_page", "cdp_eval_sync", "cdp_eval", "cdp_run", "Popen", "run_ps", "check_output",
              "start_dev", "ensure_kernel", "ensure_bridge", "inject", "launch"}

out = {}
for r in probe:
    sp = r.get("script")
    if not sp or not r.get("exists"):
        continue
    p = os.path.join(ROOT, sp.replace("/", os.sep))
    src = open(p, encoding="utf-8", errors="replace").read()
    tree = ast.parse(src)
    live = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in LIVE_MODS:
                    live.add(a.name.split(".")[0])
        elif isinstance(n, ast.ImportFrom):
            if n.module and n.module.split(".")[0] in LIVE_MODS:
                live.add(n.module.split(".")[0])
            for a in n.names:
                if a.name in LIVE_NAMES:
                    live.add("lib:" + a.name)
    # raw textual markers not covered by imports
    for kw in ("Runtime.evaluate", "connect_over_cdp", "json/new", "start_dev.py", "127.0.0.1:9333", "9333"):
        if kw in src:
            live.add("txt:" + kw)
    out[r["id"]] = {"script": sp, "live_signals": sorted(live), "offline": not live}

json.dump(out, open(os.path.join(HERE, "live_signals.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("offline (static-capable) scripts:")
for k, v in out.items():
    if v["offline"]:
        print("  ", k, v["script"])
print("count offline:", sum(1 for v in out.values() if v["offline"]), "of", len(out))
