import os, re, ast, sys, json

ROOT = r"D:\eureka_agent"
C = os.path.join(ROOT, "cherry-studio-v1.9")
RT = os.path.join(C, "resources", "runtime")
cutoff = 1765843200  # 2026-12-16 00:00 local approx? use mtime from path with date compare via datetime
from datetime import datetime
cut = datetime(2026, 12, 16, 0, 0, 0)

RUNTIME_MODULES = [
  '模块0_核适配层','模块1_治理事件日志','模块2_状态投影引擎','模块3_控制面闸门',
  '模块5_独立评测调度','模块5p_Subagent治理域','模块6_人机信号网关','模块7_档位配置器',
  '模块13_Homura-s-gun锚点契约','模块14_崔判官系统','模块17_anyaforger-system','模块i_EurekaProkaryon'
]
EXCL_DIRS = {'node_modules','tests','test','__tests__','evidence','bench','oracles','snapshots','__pycache__','.pytest_cache','_freeze','target','sandbox'}
EXCL_FILE_RE = [re.compile(p) for p in [r'\.(pyc|pyo|orig|log|tmp)$', r'\.db(-wal|-shm)?$', r'-(wal|shm)$', r'\.bak([.-].*)?$', r'^test_.*\.py$', r'_test\.py$', r'^conftest\.py$', r'^m17_test_helpers\.py$', r'\.(test|spec)\.[^.]+$']]

print("=== changed module files since 12-16 not staged (RUNTIME_MODULES, passing filter) ===")
missing = []
for mod in RUNTIME_MODULES:
    base = os.path.join(ROOT, "modules", mod)
    for root, dirs, files in os.walk(base):
        relroot = os.path.relpath(root, os.path.join(ROOT, "modules")).replace("\\", "/")
        parts = relroot.split("/")
        if any(seg in EXCL_DIRS for seg in parts[2:]):
            dirs[:] = []
            continue
        if len(parts) >= 3 and parts[2] == "data":
            dirs[:] = []
            continue
        for f in files:
            fp = os.path.join(root, f)
            try:
                mt = datetime.fromtimestamp(os.path.getmtime(fp))
            except Exception:
                continue
            if mt <= cut:
                continue
            rel = os.path.relpath(fp, os.path.join(ROOT, "modules")).replace("\\", "/")
            if rel.startswith("模块13_Homura-s-gun锚点契约/ui/react/"):
                continue
            if any(p.search(f) for p in EXCL_FILE_RE):
                continue
            dst = os.path.join(RT, "modules", *rel.split("/"))
            if not os.path.exists(dst):
                missing.append(rel)
print("count", len(missing))
for m in sorted(missing):
    print("  MISSING", m)

print("=== changed module files in module13/ui/data (excluded from mirror? no, runtime includes) ===")
print("ui/data in runtime (RUNTIME module):", os.path.exists(os.path.join(RT, "modules", "模块13_Homura-s-gun锚点契约", "ui", "data")))

print("=== python imports of changed py files (since 12-16) ===")
changed_py = []
for root, dirs, files in os.walk(os.path.join(ROOT, "modules")):
    dirs[:] = [d for d in dirs if d not in ("node_modules", "target", "__pycache__", "data", ".pytest_cache")]
    for f in files:
        if not f.endswith(".py"):
            continue
        fp = os.path.join(root, f)
        try:
            mt = datetime.fromtimestamp(os.path.getmtime(fp))
        except Exception:
            continue
        if mt <= cut:
            continue
        if f.startswith("test_") or "_test.py" in f or "/tests/" in fp.replace("\\", "/"):
            continue
        changed_py.append(fp)
mods = {}
for fp in changed_py:
    try:
        tree = ast.parse(open(fp, encoding="utf-8").read())
    except Exception as e:
        print("PARSEFAIL", fp, e)
        continue
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
        for n in names:
            mods.setdefault(n, set()).add(os.path.relpath(fp, ROOT).replace("\\", "/"))
stdlib = set(sys.stdlib_module_names)
print("changed py files:", len(changed_py))
third = {k: v for k, v in mods.items() if k not in stdlib}
print("non-stdlib import names:", sorted(third.keys()))
for k in sorted(third):
    print(" ", k, "used by", sorted(third[k])[:3])

# check importability in runtime python (static paths)
print("=== runtime python top-level files ===")
pydir = os.path.join(RT, "python")
print(sorted(os.listdir(pydir))[:40])
print("Lib/site-packages:", sorted(os.listdir(os.path.join(pydir, "Lib", "site-packages")))[:50] if os.path.exists(os.path.join(pydir, "Lib", "site-packages")) else "missing")
print("python313.zip exists:", os.path.exists(os.path.join(pydir, "python313.zip")), "Lib exists:", os.path.isdir(os.path.join(pydir, "Lib")))
