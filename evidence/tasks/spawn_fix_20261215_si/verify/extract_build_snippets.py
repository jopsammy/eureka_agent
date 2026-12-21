import re

V = r"D:\eureka_agent\test_reports\spawn_fix_20261215_si\verify"

renderer = r"D:\eureka_agent\cherry-studio-v1.9\out\renderer\assets\AgentPage-BI3yUTPW.js"
r = open(renderer, encoding="utf-8", errors="replace").read()

out = []
i = r.find("!(dev || prod) || !panelOpen")
sig = re.search(r"panelPos[^}]{0,40}dev = false, prod = true \}", r)
out.append("=== RENDERER GATE SNIPPET (renderer chunk) ===")
out.append("signature: " + (sig.group(0) if sig else "NOT FOUND"))
out.append("gate(after gate): " + r[i - 40 : i + 70].replace("\n", " ") if i >= 0 else "gate NOT FOUND")
out.append("has 'prod = true': " + str("prod = true" in r))
out.append("has '!(dev || prod) || !panelOpen) return null': " + str(i >= 0))
open(V + r"\build_gate_snippet.txt", "w", encoding="utf-8").write("\n".join(out))

mainjs = r"D:\eureka_agent\cherry-studio-v1.9\out\main\index.js"
m = open(mainjs, encoding="utf-8", errors="replace").read()

# count INSTANCE_STATE_ENV_KEYS entries in built array
arr = re.search(r"INSTANCE_STATE_ENV_KEYS = \[(.*?)\] as const", m, re.S)
if not arr:
    arr = re.search(r"INSTANCE_STATE_ENV_KEYS = \[(.*?)\]", m, re.S)
keys = re.findall(r"['\"](EUREKA_[A-Z0-9_]+|XDG_[A-Z0-9_]+)['\"]", arr.group(1)) if arr else []
out2 = []
out2.append("=== MAIN LAUNCHER SNIPPETS ===")
out2.append("INSTANCE_STATE_ENV_KEYS count: %d" % len(keys))
out2.append("has EUREKA_ISOLATION in keys: %s" % ("EUREKA_ISOLATION" in keys))
out2.append("has EUREKA_TARGET in keys: %s" % ("EUREKA_TARGET" in keys))
out2.append("has EUREKA_RENDERER in keys: %s" % ("EUREKA_RENDERER" in keys))
out2.append("has EUREKA_MADOKA_ENABLED in keys: %s" % ("EUREKA_MADOKA_ENABLED" in keys))
out2.append("has EUREKA_PROVIDER_KEYS_PATH in keys: %s" % ("EUREKA_PROVIDER_KEYS_PATH" in keys))
out2.append("has EUREKA_PROKARYON_PORT in keys: %s" % ("EUREKA_PROKARYON_PORT" in keys))
out2.append("")

# SI builder region
si = m.find("function buildSelfIterationSpawnEnv")
if si < 0:
    si = m.find("buildSelfIterationSpawnEnv(suffix")
out2.append("--- buildSelfIterationSpawnEnv region ---")
out2.append(m[si : si + 520])

# regular builder region
rg = m.find("function buildRegularSpawnEnv")
if rg < 0:
    rg = m.find("buildRegularSpawnEnv(offset")
out2.append("")
out2.append("--- buildRegularSpawnEnv region ---")
out2.append(m[rg : rg + 420])

open(V + r"\build_launcher_snippet.txt", "w", encoding="utf-8").write("\n".join(out2))
print("written build_gate_snippet.txt and build_launcher_snippet.txt")
