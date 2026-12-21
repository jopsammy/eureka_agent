# -*- coding: utf-8 -*-
"""Offline structural check: OBS_MULTI instantiation is valid JS + stop_pilot AST ok."""
import ast
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = r"D:\eureka_agent"
HP = os.path.join(ROOT, "test_reports", "r17", "_harness")
sys.path.insert(0, HP)
os.environ.setdefault("R17_OFFSET", "70")
import probe_r17 as P  # noqa: E402

js = P.OBS_MULTI % json.dumps(["session_a", "session_b"])
checks = {}
checks["obs_has_flip"] = "const FLIP=(function(a)" in js
checks["obs_attr_filter_activity"] = "'data-node-activity'" in js
checks["obs_attr_filter_node_terminal"] = "'data-cluster-node-terminal'" in js
checks["obs_label_query"] = "data-cluster-label=" in js
synth = P.OBS_MULTI_SYNTH % json.dumps(["session_a"])
checks["synth_valid_index"] = synth.count("%s") >= 0  # instantiation did not raise
checks["read_has_basis"] = "flip_basis" in P.READ_MULTI
checks["trail_fn"] = '"x"' in P.root_dom_trail_js("x")

tmp = os.path.join(tempfile.gettempdir(), "oracle_obs_check.js")
with open(tmp, "w", encoding="utf-8") as fh:
    fh.write(js)
proc = subprocess.run(["node", "--check", tmp], capture_output=True, text=True, timeout=60,
                      creationflags=0x08000000)
checks["node_check_rc"] = proc.returncode
checks["node_check_err"] = (proc.stderr or "")[:300]

sp = os.path.join(HP, "stop_pilot_r17.py")
ast.parse(io.open(sp, encoding="utf-8-sig").read())
checks["stop_pilot_ast"] = True

out = {"ok": (proc.returncode == 0 and all(v for k, v in checks.items()
                                          if isinstance(v, bool))),
       "checks": checks, "js_len": len(js)}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oracle_struct_check_v4.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
print(json.dumps({"ok": out["ok"], "node_rc": proc.returncode,
                  "checks": {k: v for k, v in checks.items() if isinstance(v, bool)},
                  "out": path}, ensure_ascii=True))
sys.exit(0 if out["ok"] else 1)
