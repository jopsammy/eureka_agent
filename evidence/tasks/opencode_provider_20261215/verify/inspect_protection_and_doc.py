"""Check protected surfaces, out/ evidence consistency, doc claims consistency."""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime

ROOT = r"D:\eureka_agent"
CH = os.path.join(ROOT, "cherry-studio-v1.9")
out = {}

CUTOFF = datetime(2026, 12, 15, 18, 25, 0).timestamp()

# protected surfaces newer than task start
def newer_than(rel_dir, cutoff=CUTOFF):
    base = os.path.join(ROOT, rel_dir)
    hits = []
    if not os.path.exists(base):
        return {"exists": False}
    for dp, dn, fn in os.walk(base):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if mt > cutoff:
                hits.append({"path": os.path.relpath(p, ROOT),
                             "mtime": datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M:%S")})
    return {"exists": True, "newer_count": len(hits), "newer_sample": hits[:25]}

out["protected_public_newer"] = newer_than("public")
out["protected_trae_rules_newer"] = newer_than(os.path.join(".trae", "rules"))
# eureka excluding .anchors/.anchors state
out["protected_eureka_newer"] = newer_than(os.path.join(".eureka", "specs"))
out["protected_eureka_docs_newer"] = newer_than(os.path.join(".eureka", "documents"))

for rel in ["AGENTS.md", "current-note.md",
            "modules/模块i_EurekaProkaryon/contracts/provider_contract.json"]:
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    st = os.stat(p)
    out.setdefault("protected_files", {})[rel] = {
        "mtime": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "size": st.st_size,
        "newer_than_task_start": st.st_mtime > CUTOFF,
    }

cn = open(os.path.join(ROOT, "current-note.md"), encoding="utf-8", errors="replace").read()
out["current_note_opencode_provider_mentions"] = {
    "OpenCode Zen": cn.count("OpenCode Zen"),
    "opencode-go": cn.count("opencode-go"),
    "内置 provider": cn.count("内置 provider"),
    "opencode_provider_20261215": cn.count("opencode_provider_20261215"),
}

pc = json.load(open(os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "contracts",
                                 "provider_contract.json"), encoding="utf-8"))
out["prod_contract_providers"] = sorted((pc.get("providers") or {}).keys())
out["prod_contract_has_opencode"] = any("opencode" in k for k in (pc.get("providers") or {}))

# out artifacts
outdir = os.path.join(CH, "out")
latest = []
for dp, dn, fn in os.walk(outdir):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            latest.append((os.path.getmtime(p), p))
        except OSError:
            pass
latest.sort(reverse=True)
out["out_latest"] = [{"mtime": datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S"),
                      "path": os.path.relpath(p, CH)} for t, p in latest[:5]]
needles = ["OpenCode Go", "OpenCode Zen", "https://opencode.ai/zen/go/v1",
           "https://opencode.ai/zen/v1", "opencode-go"]
rroot = os.path.join(outdir, "renderer")
counts = {n: 0 for n in needles}
fc = {n: 0 for n in needles}
for dp, dn, fn in os.walk(rroot):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            data = open(p, "rb").read()
        except OSError:
            continue
        for n in needles:
            c = data.count(n.encode("utf-8"))
            if c:
                counts[n] += c
                fc[n] += 1
out["out_renderer_counts"] = counts
out["out_renderer_file_counts"] = fc

# doc claims consistency
doc = open(os.path.join(ROOT, ".trae", "documents",
                        "20261215_模块0_opencode内置provider接入.md"), encoding="utf-8").read()
paths_in_doc = re.findall(r"`(cherry-studio-v1\.9/[^`]+|modules/[^`]+\.py)`", doc)
out["doc_referenced_code_paths_exist"] = {
    p: os.path.exists(os.path.join(ROOT, p.replace("/", os.sep)))
    for p in sorted(set(paths_in_doc))
}
ref_scripts = [
    "test_reports/opencode_provider_20261215/leaf_a/run_vitest.py",
    "test_reports/opencode_provider_20261215/leaf_a/run_build_startdev_style.py",
    "test_reports/opencode_provider_20261215/leaf_a/gen_out_grep.py",
    "test_reports/opencode_provider_20261215/leaf_b/run_pytest.py",
    "test_reports/opencode_provider_20261215/leaf_b/run_vitest.py",
    "test_reports/opencode_provider_20261215/leaf_b/verify_live_opencode.py",
]
out["doc_min_cmd_scripts_exist"] = {s: os.path.exists(os.path.join(ROOT, s.replace("/", os.sep)))
                                    for s in ref_scripts}

# check evidence tails
def tail_summary(rel):
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(p):
        return None
    txt = open(p, encoding="utf-8", errors="replace").read()
    txt = re.sub(r"\x1b\[[0-9;]*m", "", txt)
    lines = [l.strip() for l in txt.splitlines() if l.strip()]
    keys = [l for l in lines if any(k in l for k in
            ["passed", "failed", "Tests ", "Test Files", "RC:"])]
    return keys[-5:]

out["evidence_tails"] = {
    "leaf_a_green": tail_summary("test_reports/opencode_provider_20261215/leaf_a/green_vitest.txt"),
    "leaf_a_red": tail_summary("test_reports/opencode_provider_20261215/leaf_a/red_vitest.txt"),
    "leaf_b_green": tail_summary("test_reports/opencode_provider_20261215/leaf_b/green_new_and_regression.txt"),
    "leaf_b_red_direct": tail_summary("test_reports/opencode_provider_20261215/leaf_b/red_direct.txt"),
    "leaf_b_cherry_main": tail_summary("test_reports/opencode_provider_20261215/leaf_b/green_cherry_main_vitest.txt"),
    "leaf_b_test_execution": tail_summary("test_reports/opencode_provider_20261215/leaf_b/green_test_execution.txt"),
    "leaf_b_stub_regression": tail_summary("test_reports/opencode_provider_20261215/leaf_b/green_stub_runner_regression.txt"),
    "group_lead_renderer": tail_summary("test_reports/opencode_provider_20261215/group_lead_verify/renderer_green.txt"),
}

# typecheck error count in group_lead_verify
tc = open(os.path.join(ROOT, "test_reports", "opencode_provider_20261215",
                       "group_lead_verify", "typecheck_web_tsgo.txt"), encoding="utf-8",
          errors="replace").read()
errs = re.findall(r"^([^\s:]+\.tsx?)\((\d+),\d+\): error TS\d+", tc, re.M)
files = sorted(set(f for f, _ in errs))
out["group_lead_typecheck"] = {"error_lines": len(errs), "unique_files": len(files),
                               "files_sample": files[:12]}
# check modified files not in error list
modified = ["src/renderer/src/types/provider.ts", "src/renderer/src/config/providers.ts",
            "src/renderer/src/config/models/default.ts", "src/renderer/src/i18n/label.ts",
            "src/renderer/src/store/migrate.ts", "src/renderer/src/store/index.ts",
            "src/renderer/src/config/__tests__/opencodeProviders.test.ts"]
out["group_lead_typecheck"]["modified_in_errors"] = [f for f in files if f in modified]

print(json.dumps(out, ensure_ascii=False, indent=2))
