import re
from pathlib import Path

p = None
for cand in Path(r"D:\eureka_agent\cherry-studio-v1.9\out\renderer\assets").glob("AgentPage-*.js"):
    txt = cand.read_text(encoding="utf-8", errors="replace")
    if "spawn-instance-button" in txt:
        p = cand
        break
t = p.read_text(encoding="utf-8", errors="replace")
out = ["chunk: " + str(p)]
for needle in ["var SpawnInstanceButton", "if (!(dev || prod))", '"data-eureka": "spawn-instance-button"', 'title: "多开新实例"']:
    i = t.find(needle)
    out.append("\n### " + needle + " @ " + str(i))
    if i >= 0:
        out.append(t[max(0, i - 120): i + 360])
Path(r"D:\eureka_agent\test_reports\spawn_fix_20261215\verify\gate_snippet.txt").write_text("\n".join(out), encoding="utf-8")
print("wrote gate_snippet.txt")
