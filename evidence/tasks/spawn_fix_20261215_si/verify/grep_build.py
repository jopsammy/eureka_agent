import re

p = r"D:\eureka_agent\cherry-studio-v1.9\out\main\index.js"
s = open(p, encoding="utf-8", errors="replace").read()
print("len", len(s))
pats = [
    "EUREKA_ISOLATION",
    "EUREKA_TARGET",
    "EUREKA_RENDERER",
    "EUREKA_MADOKA_ENABLED",
    "EUREKA_PROVIDER_KEYS_PATH",
    "EUREKA_SELF_ITERATION_SUFFIX",
    "EUREKA_LOCAL_MODEL_SIDECAR",
    "EUREKA_HSG_PORT",
    "EUREKA_TRUTH_DB",
    "EUREKA_ISOLATION = ",
]
for pat in pats:
    print(repr(pat), "->", s.count(pat))

# show the SI spawn env builder region
for key in ["buildSelfIterationSpawnEnv", "EUREKA_SELF_ITERATION_SUFFIX"]:
    i = s.find(key)
    print("\n=== first '%s' at %d ===" % (key, i))

# Extract around EUREKA_TARGET deletions near EUREKA_ISOLATION full set
for m in re.finditer(r"delete [A-Za-z_$]+\.EUREKA_TARGET", s):
    i = m.start()
    print("\n--- delete EUREKA_TARGET context ---")
    print(s[i - 200 : i + 400])
    break

for m in re.finditer(r"\.EUREKA_ISOLATION = .full.", s):
    i = m.start()
    print("\n--- EUREKA_ISOLATION=full context ---")
    print(s[i - 260 : i + 120])
    break
