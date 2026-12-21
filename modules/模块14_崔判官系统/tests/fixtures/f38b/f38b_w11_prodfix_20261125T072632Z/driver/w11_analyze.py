# -*- coding: utf-8 -*-
"""W11-A offline RED/GREEN: feed the SAME real 3-turn replay into (a) OLD producer
copy (oldpkg/producer_old.py) and (b) NEW patched cui.producer, and check the
step window_index per turn; also S0 turn triggers (no-drift). Real events; no fake.
"""
import json, os, shutil, sys

REPO = r"D:\eureka_agent"; RD = sys.argv[1]
MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path: sys.path.insert(0, MODULES)
if RD not in sys.path: sys.path.insert(0, RD)
from 模块0_核适配层.u0_cui_producer import _maybe_strip_post_exec_write  # noqa
import oldpkg.producer_old as OLD  # noqa
import 模块14_崔判官系统.cui.producer as CUIM  # noqa
# old copy lives in a bare package without cui.api; point its lazy runtime factory
# at the REAL product runtime so RED is a faithful run of the OLD window logic.
OLD._default_runtime_factory = CUIM._default_runtime_factory
NEW = CUIM.CheckpointProducer

meta = json.load(open(os.path.join(RD, "capture", "meta.json"), encoding="utf-8"))
frames = [json.loads(l) for l in open(os.path.join(RD, "capture", "replay.jsonl"), encoding="utf-8-sig") if l.strip()]
wd_rel = meta["write_dir"]; wdir = os.path.join(REPO, wd_rel.replace("/", os.sep)); sid = meta["sid"]


def feed(prod, strip):
    for raw in frames:
        if not isinstance(raw, dict): continue
        d = raw.get("data") if isinstance(raw.get("data"), dict) else None
        hs = d is not None and any(d.get(k) for k in ("sessionID", "session_id", "sessionId"))
        if not hs and not raw.get("aggregate_id"): raw = dict(raw); raw["aggregate_id"] = sid
        if strip: _maybe_strip_post_exec_write(prod, raw)
        prod.feed(raw)


def run(cls, arm, k, seed, enabled, tag, strip):
    # fresh data dir each run (avoid persisted _turn_floor from prior runs)
    shutil.rmtree(os.path.join(RD, "data_" + tag), ignore_errors=True)
    stash = os.path.join(RD, "stash_" + tag)
    shutil.rmtree(stash, ignore_errors=True); os.makedirs(stash, exist_ok=True)
    moved = []
    for n in os.listdir(wdir):
        if n.startswith("w11_"):
            src = os.path.join(wdir, n); dst = os.path.join(stash, n)
            try: shutil.move(src, dst); moved.append((src, dst))
            except OSError: pass
    prod = cls(REPO, os.path.join(RD, "data_" + tag), bridge_url="http://127.0.0.1:0",
               baseline_prefixes=[wd_rel], strategy_enabled=enabled, arm=arm, k=k, b_bytes=0, budget_tier=0.0, seed=seed)
    for s, d in moved:
        try: shutil.move(d, s)
        except OSError: pass
    feed(prod, strip)
    pubs = prod.snapshot().get("published") or []
    out = {"arm": arm, "k": k, "enabled": enabled, "published": len(pubs)}
    if arm in ("S2", "S3"):
        step_wi = []
        for p in pubs:
            trig = str(p.get("trigger_id") or "")
            if trig.startswith("step:"):
                t = p.get("turn")
                step_wi.append(int(t) + 1 if isinstance(t, int) else None)
        out["step_window_index"] = step_wi
        out["step_wi_set"] = sorted({x for x in step_wi if x is not None})
        out["step_rules"] = sorted({p.get("decision_rule") for p in pubs if str(p.get("trigger_id") or "").startswith("step:")})
    turn_trigs = [str(p.get("trigger_id")) for p in pubs if str(p.get("trigger_id") or "").startswith("turn:")]
    out["turn_triggers"] = turn_trigs
    out["arm_ids"] = sorted({p.get("arm_id") for p in pubs})
    out["rules"] = sorted({p.get("decision_rule") for p in pubs})
    out["propensities"] = sorted({p.get("propensity") for p in pubs if p.get("propensity") is not None})
    out["bytes_after_len_sum_per_pub"] = [sum(int((c or {}).get("after_len") or 0) for c in (p.get("changes") or [])) for p in pubs][:12]
    return out


old_s2 = run(OLD.CheckpointProducer, "S2", 1, 7, True, "old_s2k1", strip=False)
new_s2 = run(NEW, "S2", 1, 7, True, "new_s2k1", strip=True)
old_s0 = run(OLD.CheckpointProducer, "S0", 0, 7, False, "old_s0", strip=False)
new_s0 = run(NEW, "S0", 0, 7, False, "new_s0", strip=False)

expected = {1, 2, 3}
red = {
    "old_s2_step_wi_set": old_s2["step_wi_set"],
    "old_s2_expected_1_2_3_holds": old_s2["step_wi_set"] == sorted(expected),
    "old_s2_is_stuck_at_1": old_s2["step_wi_set"] == [1],
}
red["RED_true"] = (not red["old_s2_expected_1_2_3_holds"]) and red["old_s2_is_stuck_at_1"]
green = {
    "new_s2_step_wi_set": new_s2["step_wi_set"],
    "new_s2_has_1_2_3": set(new_s2["step_wi_set"]) >= expected,
}
green["GREEN_true"] = green["new_s2_has_1_2_3"]
s0_ok = {
    "new_s0_turn_triggers": new_s0["turn_triggers"],
    "new_s0_has_turn_1_2_3": len([t for t in new_s0["turn_triggers"] if t.startswith("turn:")]) >= 3,
    "new_s0_arm_rule_prop": [new_s0["arm_ids"], new_s0["rules"], new_s0["propensities"]],
    "old_s0_turn_triggers": old_s0["turn_triggers"],
}
report = {"replay_frames": len(frames), "sid_token_ok": bool(sid),
          "old_s2": old_s2, "new_s2": new_s2, "old_s0": old_s0, "new_s0": new_s0,
          "RED": red, "GREEN": green, "S0_GREEN": s0_ok}
json.dump(report, open(os.path.join(RD, "redgreen_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"RED": red, "GREEN": green,
                  "new_s2_step_rules": new_s2.get("step_rules"),
                  "old_s2_rules": old_s2.get("rules"),
                  "new_s0_trigs": s0_ok["new_s0_turn_triggers"],
                  "new_s0_arm_rule_prop": s0_ok["new_s0_arm_rule_prop"]}, ensure_ascii=False))
