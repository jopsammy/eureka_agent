# -*- coding: utf-8 -*-
"""T9-N6a/E29-β（O-44-1）：契约终验逐项判定清单（项名 + 断言 + 结果）。

落 evidence/T9N/e29/beta/contract_verify_beta.{txt,json}（≥18 项）。
"""
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

S = json.load(io.open(r"d:\eureka_agent\public\schema\blackbox\snapshot.schema.json", encoding="utf-8"))
I = json.load(io.open(r"d:\eureka_agent\public\schema\blackbox\ipc.schema.json", encoding="utf-8"))
P = json.load(io.open(r"d:\eureka_agent\public\schema\blackbox\probes.schema.json", encoding="utf-8"))
R = json.load(io.open(r"d:\eureka_agent\public\schema\blackbox\probes.registry.json", encoding="utf-8"))
CH = io.open(r"d:\eureka_agent\public\schema\blackbox\CHANGELOG.md", encoding="utf-8").read()
REG = io.open(
    r"d:\eureka_agent\modules\模块10_黑盒真相感知\src\shared\probesRegistry.ts", encoding="utf-8"
).read()

p = S["properties"]
g = p["governance"]
tt = p["turnTrace"]
et = p["eventTail"]
rp = p["rendererProbe"]
dl = p["delegation"]
d = I["definitions"]["InvokeHandler"]["properties"]

TOP_REQUIRED = ["meta", "processBus", "chainLine", "sessionRing", "moduleMatrix", "governance", "eventTail", "selfState"]
GOV_REQUIRED = ["pendingCount", "lockRoot", "lastEventSummary", "asOfMs"]

checks = [
    ("snapshot.const==1.4.0", p["meta"]["properties"]["schemaVersion"]["const"] == "1.4.0",
     p["meta"]["properties"]["schemaVersion"]["const"]),
    ("顶层 required 零变更（8 项）", S["required"] == TOP_REQUIRED, S["required"]),
    ("governance.required 保留 pendingCount", g["required"] == GOV_REQUIRED, g["required"]),
    ("add-only: turnTrace 节在场", "turnTrace" in p, "turnTrace" in p),
    ("add-only: turnTrace.turns maxItems=32", tt["properties"]["turns"]["maxItems"] == 32, tt["properties"]["turns"].get("maxItems")),
    ("P1-A: promptAdmittedAtMs 在场", "promptAdmittedAtMs" in tt["properties"]["turns"]["items"]["properties"], True),
    ("P1-A: promptModelVisibleAtMs 在场（与 admitted 可分）", "promptModelVisibleAtMs" in tt["properties"]["turns"]["items"]["properties"], True),
    ("P1-B: eventTail.firstSeq 在场", "firstSeq" in et["properties"], True),
    ("P1-B: eventTail.droppedCount 在场", "droppedCount" in et["properties"], True),
    ("P1-B: eventTail.suppressedCount 在场", "suppressedCount" in et["properties"], True),
    ("P1-B: eventTail.aggregatedCount 在场", "aggregatedCount" in et["properties"], True),
    ("P0-A: rendererProbe 节保留（1.3.0）", "rendererProbe" in p, True),
    ("P0-B: rendererProbe.revealRequests 契约位", "revealRequests" in rp["properties"], True),
    ("P0-B: rendererProbe.treeNodesLoaded 契约位", "treeNodesLoaded" in rp["properties"], True),
    ("P0-B: rendererProbe.editorOpenCount 契约位", "editorOpenCount" in rp["properties"], True),
    ("P0-B: rendererProbe.lastRevealPathTail 契约位", "lastRevealPathTail" in rp["properties"], True),
    ("P0-B: rendererProbe.lastRevealSource 契约位", "lastRevealSource" in rp["properties"], True),
    ("P0-C: delegation 节保留（1.3.0）", "delegation" in p, True),
    ("P0-C: delegation 多 active 并集口径钉死（description）", "并集" in (dl.get("description") or ""), (dl.get("description") or "")[:60]),
    ("P1-C: ProcessBusRow.detail 键名声明 desiredRoots/rootsDiff", "desiredRoots" in json.dumps(S["definitions"]["ProcessBusRow"]) and "rootsDiff" in json.dumps(S["definitions"]["ProcessBusRow"]), True),
    ("P2-C: ProcessBusRow.detail 键名声明 apiPort/apiHost", "apiPort" in json.dumps(S["definitions"]["ProcessBusRow"]) and "apiHost" in json.dumps(S["definitions"]["ProcessBusRow"]), True),
    ("1.3.0 保留: sessionRing.sessions[].source", "source" in p["sessionRing"]["properties"]["sessions"]["items"]["properties"], True),
    ("1.2.0 保留: activityHistogram", "activityHistogram" in p, True),
    ("ipc $comment @version==1.2.1（1.2.0→PATCH）", I["$comment"].startswith("@version 1.2.1"), I["$comment"][:24]),
    ("ipc channel enum 4 handler（renderReport 在场）", d["channel"]["enum"] == ["blackbox:getSnapshot", "blackbox:exportDiagnostics", "blackbox:panelVisibility", "blackbox:renderReport"], d["channel"]["enum"]),
    ("ipc request.report $ref 不变", d["request"]["properties"]["report"]["$ref"] == "snapshot.schema.json#/properties/rendererProbe", True),
    ("ipc response.accepted 保留", "accepted" in d["response"]["properties"], True),
    ("ipc pushChannels enum 零变更", I["definitions"]["PushChannel"]["properties"]["channel"]["enum"] == ["blackbox:snapshot", "blackbox:pulse", "blackbox:chain", "blackbox:export-progress"], True),
    ("ipc errorCodes 零变更", I["properties"]["errorCodes"]["items"]["enum"] == ["BLACKBOX_INVALID_PAYLOAD", "BLACKBOX_PROBE_UNREACHABLE", "BLACKBOX_EXPORT_FAILED", "BLACKBOX_UNKNOWN_CHANNEL"], True),
    ("probes.schema version const==1.0.2", P["properties"]["version"]["const"] == "1.0.2", P["properties"]["version"]["const"]),
    ("probes.registry version==1.0.2", R["version"] == "1.0.2", R["version"]),
    ("模块10 REGISTRY_VERSION==1.0.2（三处一致）", "REGISTRY_VERSION = '1.0.2'" in REG, True),
    ("CHANGELOG: snapshot 1.4.0 四要素齐", all(k in CH for k in ["### 1.4.0", "变更内容", "变更原因", "影响范围"]), True),
    ("CHANGELOG: ipc 1.2.1 PATCH 条目（O-44-4）", "### 1.2.1" in CH and "PATCH" in CH and "O-44-4" in CH, True),
    ("CHANGELOG: probes 1.0.2 条目", "1.0.2（2026-09-29 PATCH" in CH, True),
    ("CHANGELOG: snapshot 1.3.0 历史条目保留", "### 1.3.0" in CH, True),
    ("CHANGELOG: 1.4.0 影响范围=MINOR 通知级", "通知级" in CH, True),
]

results = [{"item": k, "assert": bool(v), "observed": (str(o)[:120])} for k, v, o in checks]
allok = all(r["assert"] for r in results)
out = {"ts": None, "total": len(results), "passed": sum(1 for r in results if r["assert"]), "all": allok, "results": results}

with io.open(r"d:\eureka_agent\evidence\T9N\e29\beta\contract_verify_beta.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
with io.open(r"d:\eureka_agent\evidence\T9N\e29\beta\contract_verify_beta.txt", "w", encoding="utf-8") as f:
    for r in results:
        f.write(("PASS" if r["assert"] else "FAIL") + "  " + r["item"] + "  | observed=" + r["observed"] + "\n")
    f.write("ALL: %s (%d/%d)\n" % (allok, out["passed"], out["total"]))

for r in results:
    print(("PASS" if r["assert"] else "FAIL"), r["item"])
print("ALL:", allok, "(%d/%d)" % (out["passed"], out["total"]))
