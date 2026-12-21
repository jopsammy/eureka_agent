import json, sys, time
from types import SimpleNamespace
sys.path.insert(0, r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session")
import builtin_tools

ctx = {"session": SimpleNamespace(agent="eureka")}
print("REPO_ROOT =", builtin_tools.REPO_ROOT)

def show(label, name, args):
    t0 = time.monotonic()
    result = builtin_tools.dispatch_tool(name, args, context=ctx)
    wall = int((time.monotonic() - t0) * 1000)
    c = result.get("content") or {}
    keys = {k: c.get(k) for k in ("match_count", "count", "scanned_files", "elapsed_ms",
                                  "truncated", "truncate_reason") if k in c}
    print(f"{label}: ok={result.get('ok')} err={result.get('error_code')} "
          f"wall_ms={wall} {json.dumps(keys, ensure_ascii=False)}")

show("grep-def-build", "grep", {"pattern": "def build_system_text", "include": "*.py", "path": "modules"})
show("grep-todo", "grep", {"pattern": "TODO", "include": "*.py", "path": "modules"})
show("glob-py-head", "glob", {"pattern": "**/*.py", "path": "modules", "max_results": 50})
show("list-modules", "list", {"path": "modules"})
