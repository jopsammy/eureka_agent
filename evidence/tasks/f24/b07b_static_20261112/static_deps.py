import ast, json, os, py_compile, sys

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(HERE, "rows_raw.json"), encoding="utf-8"))
probe = json.load(open(os.path.join(HERE, "scripts_probe.json"), encoding="utf-8"))

out = {}
for r in probe:
    sp = r.get("script")
    if not sp or not r.get("exists"):
        continue
    p = os.path.join(ROOT, sp.replace("/", os.sep))
    rec = {"compile": None, "missing_imports": []}
    try:
        py_compile.compile(p, cfile=os.path.join(HERE, "_pyc", os.path.basename(p) + "c"), doraise=True)
        rec["compile"] = "OK"
    except Exception as e:
        rec["compile"] = "FAIL: " + str(e)[:120]
    try:
        tree = ast.parse(open(p, encoding="utf-8", errors="replace").read())
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module]
            for m in mods:
                top = m.split(".")[0]
                if top in ("json", "os", "sys", "re", "time", "subprocess", "sqlite3", "urllib", "argparse",
                           "pathlib", "typing", "datetime", "hashlib", "shutil", "collections", "math",
                           "traceback", "glob", "random", "base64", "struct", "socket", "contextlib",
                           "tempfile", "difflib", "uuid", "textwrap", "asyncio", "http", "requests",
                           "playwright", "urllib3", "pytest", "numpy", "PIL", "yaml"):
                    continue
                cands = [os.path.join(ROOT, top + ".py"), os.path.join(ROOT, top, "__init__.py"),
                         os.path.join(ROOT, "test_reports", top + ".py"),
                         os.path.join(ROOT, "test_reports", top, "__init__.py")]
                if not any(os.path.exists(c) for c in cands):
                    rec["missing_imports"].append(m)
    except Exception as e:
        rec["missing_imports"].append("PARSE_FAIL:" + str(e)[:80])
    out[r["id"]] = rec

json.dump(out, open(os.path.join(HERE, "static_deps.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bad = {k: v for k, v in out.items() if v["compile"] != "OK" or v["missing_imports"]}
print("checked:", len(out), "problems:", len(bad))
for k, v in bad.items():
    print(k, v)
