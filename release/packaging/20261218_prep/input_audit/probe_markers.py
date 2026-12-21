import os, re, glob, json

C = r"D:\eureka_agent\cherry-studio-v1.9"
RT = os.path.join(C, "resources", "runtime")
ROOT = r"D:\eureka_agent"

main_p = os.path.join(C, "out", "main", "index.js")
main = open(main_p, encoding="utf-8", errors="replace").read()
pre = open(os.path.join(C, "out", "preload", "index.js"), encoding="utf-8", errors="replace").read()
print("out/main size", os.path.getsize(main_p), "chars", len(main))
for m in ["SessionHistoryFetchGate", "decideRendererCrashRecovery", "oom-auto-reload-suppressed",
          "preserveAvailableContentState", "preserveDirectoryDisplayName", "resolveReorderWorkspaceKey",
          "kernelMirrorCherryId", "findLiveRootSessionByKernelId", "listKnownRootSessionIds",
          "EUREKA_SPAWN_UNSUPPORTED_PACKAGED", "workspace_key", "workspaceKey", "api/session/catalog",
          "preserveDirectoryDisplayName", "sessionHistoryFetchGate", "bypassCooldownOnce",
          "rendererCrashRecovery", "firstScreenRuntimeWiring", "packagedDataDirs"]:
    print(f"main[{m}] =", main.count(m))

print("--- renderer aggregate ---")
agg = ""
files = glob.glob(os.path.join(C, "out", "renderer", "assets", "*.js"))
for f in files:
    agg += open(f, encoding="utf-8", errors="replace").read() + "\n"
for m in ["SessionHistoryFetchGate", "nextAllowedAt", "bypassCooldownOnce", "sessionHistoryFetchGate",
          "preserveAvailableContentState", "preserveDirectoryDisplayName", "resolveReorderWorkspaceKey",
          "workspace_key", "workspaceKey", "allowProposedApi", "convertEol",
          "eureka-unicode-width-0.2.3", "createEurekaUnicodeWidthProvider", "transportObserved",
          "useSubagentRunning", "finalReplyReconcile"]:
    print(f"renderer[{m}] =", agg.count(m))

print("--- preload ---")
for m in ["workspace_key", "tui", "session", "launchTui", "openTui"]:
    print(f"preload[{m}] =", pre.count(m))

print("--- local import resolution in staged runtime ---")
for name in ["core", "event", "extractors", "readmodel"]:
    hits = []
    for root, dirs, files in os.walk(os.path.join(RT, "modules")):
        for d in dirs:
            if d == name:
                hits.append(os.path.relpath(os.path.join(root, d), RT))
        for f in files:
            if f == name + ".py":
                hits.append(os.path.relpath(os.path.join(root, f), RT))
    print(name, "->", hits[:10])

print("--- changed file import lines / sys.path context ---")
for relp in ["modules/模块i_EurekaProkaryon/session/http_api.py",
             "modules/模块i_EurekaProkaryon/session/execution.py",
             "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py",
             "modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py"]:
    fp = os.path.join(ROOT, *relp.split("/"))
    lines = open(fp, encoding="utf-8").read().splitlines()
    print("###", relp)
    for i, ln in enumerate(lines[:80], 1):
        if re.search(r"sys\.path|^import |^from .* import .*(core|event|extractors|readmodel|httpx|jsonschema|psutil|yaml)", ln):
            print(f"  {i}: {ln.strip()}")

print("--- staged module13 validators/core etc ---")
for sub in ["validators", "ui"]:
    d = os.path.join(RT, "modules", "模块13_Homura-s-gun锚点契约", sub)
    if os.path.exists(d):
        print(sub, sorted(os.listdir(d))[:30])
