import io, sys, json, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
pk = r"D:\eureka_agent\test_reports\f17_r1\pack_A0_r1\blackbox_20261005_192521"
d = json.load(open(pk + r"\tree.json", encoding="utf-8"))
print("top keys:", list(d.keys())[:20] if isinstance(d, dict) else type(d))
s = json.dumps(d, ensure_ascii=False)
print("len:", len(s))
# 找 text block 样本
for m in re.finditer(r'\{"[^{}]{0,80}"type"\s*:\s*"text"[^{}]{0,300}\}', s):
    print("TEXT BLOCK:", m.group(0)[:380])
    print("---")
    break
# block type 分布
types = re.findall(r'"type"\s*:\s*"([a-z_]+)"', s)
from collections import Counter
print("type dist:", Counter(types).most_common(15))
# assistant 消息样例
for m in re.finditer(r'\{"[^{}]{0,50}"role"\s*:\s*"assistant"[^{}]{0,250}\}', s):
    print("ASSISTANT:", m.group(0)[:320])
    break
