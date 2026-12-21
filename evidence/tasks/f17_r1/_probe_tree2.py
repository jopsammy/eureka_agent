import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
pk = r"D:\eureka_agent\test_reports\f17_r1\pack_A0_r1\blackbox_20261005_192521"
d = json.load(open(pk + r"\tree.json", encoding="utf-8"))
nodes = d.get("nodes") or []
print("nodes:", len(nodes), "reason:", d.get("reason"))


def show(n, depth=0):
    if depth > 3:
        return
    ks = sorted(n.keys())
    print("  " * depth, "·", n.get("kind") or n.get("nodeType"),
          "| keys:", ks[:14])
    for k in ("children", "items", "nodes", "blocks"):
        v = n.get(k)
        if isinstance(v, list):
            for x in v[:4]:
                if isinstance(x, dict):
                    show(x, depth + 1)


for n in nodes[:3]:
    if isinstance(n, dict):
        show(n)

# 找含 reply/text/content 的深节点
import re
s = json.dumps(d, ensure_ascii=False)
for key in ["content", "reply", "text", "block", "status", "error"]:
    hits = len(re.findall(key, s))
    print(f"count '{key}':", hits)
# 打一条叶子样本
m = re.search(r'\{[^{}]*"kind"[^{}]*\}', s)
print("leaf sample:", m.group(0)[:300] if m else "none")
