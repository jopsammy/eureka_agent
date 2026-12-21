import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MATRIX = os.path.join(HERE, "matrix.json")
DECISION_REF = "2026-11-16 D7=A"
TARGET = "human_accepted_no_action"

matrix = json.load(open(MATRIX, encoding="utf-8"))
static = [e for e in matrix["items"] if e["class"] == "candidate_static"]
assert len(static) == 53, len(static)

for e in static:
    prev = e.get("prior_disposition")
    if prev is None:
        prev = e.get("disposition")
    e["prior_disposition"] = prev if prev != TARGET else e.get("prior_disposition", "register_no_action")
    e["disposition"] = TARGET
    e["decided_by"] = "human"
    e["decision_ref"] = DECISION_REF
    e["options"][0]["key"] = "G2_ACCEPTED"
    e["options"][0]["label"] = "G2 聚合接受（保留 / 无动作 / 不可删；D7=A 已采纳）"

matrix["counts"]["human_accepted_no_action"] = 53
matrix["counts"]["pending_human_decision"] = 5
matrix["counts"]["pending_attribution"] = 1
decisions = [d for d in matrix.get("decisions", []) if d.get("id") != "D7"]
decisions.append({
    "id": "D7",
    "decision": "A",
    "title": "聚合接受 53 项 candidate_static（保留 / 无动作 / 不可删）",
    "decided_by": "human",
    "decided_at": "2026-11-16",
    "scope": "53 candidate_static（全部位于 opencode/** 禁写面）",
    "semantics": "接受 ≠ 删除授权；接受 ≠ CP6 闭合；技术可关 ≠ 已关",
    "state": "已采纳（human_accepted_no_action 53）",
    "not_decided": ["D8", "D9"],
    "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
})
matrix["decisions"] = decisions
matrix["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")

with open(MATRIX, "w", encoding="utf-8") as f:
    json.dump(matrix, f, ensure_ascii=False, indent=1)

print(json.dumps({"updated": len(static), "disposition": TARGET,
                  "decision_ref": DECISION_REF,
                  "counts": matrix["counts"]}, ensure_ascii=False))
