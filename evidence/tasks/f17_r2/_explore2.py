# -*- coding: utf-8 -*-
"""R2 探查2：A5-r4 悬挂定性 + envelope-metrics 形态 + B2-r3 帧密度。只读。"""
import json, datetime, os

R1 = r"D:\eureka_agent\test_reports\f17_r1"

def load_run(tag):
    return json.load(open(os.path.join(R1, f"run_{tag}.json"), encoding="utf-8"))

def t0_epoch(d):
    return datetime.datetime.fromisoformat(d["finished_at"]).timestamp() - d["wall_total_s"]

def timeline(d):
    p = os.path.join(d["packs"]["final"]["exportPath"], "timeline.jsonl")
    return [json.loads(l) for l in open(p, encoding="utf-8")]

print("=" * 70)
print("PART A: A5 轮4 悬挂——核侧事件（final pack 全序列，挑 r4 窗口）")
d5 = load_run("A5")
t0 = t0_epoch(d5)
evs = timeline(d5)
# rounds fire epochs
fires = {}
for r in d5["rounds"]:
    fires[r["i"]] = (t0 + r["t_submit"]) * 1000
print("A5 rounds:", [(r["i"], r["timeout"], r["wall_s"], r["end_snap"]["lastStatus"], r["sub_seen"]) for r in d5["rounds"]])
print("fire epochs:", {k: int(v) for k, v in fires.items()})
print("-- A5 事件（text.started/step/status/tool/error/subagent，全量）--")
for e in evs:
    t = e.get("type")
    if t in ("stream", "suppressed", "状态_标注", None):
        continue
    if t in ("session.next.text.started", "session.status", "session.next.step.started",
             "session.next.step.ended", "session.created", "session", "tool",
             "session.next.reasoning.started", "server.connected",
             "subagent-start", "subagent-finish", "session.error", "error"):
        print("  seq%-4d %d %-32s %s" % (e.get("seq", -1), e["atMs"], t, (e.get("summary") or "")[:60]))
