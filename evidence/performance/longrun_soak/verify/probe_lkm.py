# -*- coding: utf-8 -*-
"""Independent verifier probe for L-KM D-LKM-1 (sess.prompts bounded cache).

Independence: our own parameters (cap=64 / 200 turns; default-check; cap=0),
our own assertions, not the leaf's test values.
"""
from __future__ import annotations

import json
import os
import sys
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MOD = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
for p in (os.path.join(MOD, "session"), os.path.join(MOD, "aep"), MOD, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def make(cap):
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1,
                           target_sessions_per_shard=10_000_000), manage_processes=False)
    controller = AepController(port, executor_id="verify-lkm", pool=pool)
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_INSTANCE_ID": "verify-lkm", "EUREKA_AEP_CONTROL": "0",
    })
    if cap is not None:
        cfg.prompt_cache_max = int(cap)
    svc = ExecutionService(port=port, pool=pool, controller=controller, config=cfg, runner=None)
    return svc


def wait_terminal(svc, sid, timeout=10.0):
    dl = time.monotonic() + timeout
    while time.monotonic() < dl:
        if svc._get(sid).state == "terminal":
            return True
        time.sleep(0.001)
    return False


def run_turns(svc, sid, n, sample=None):
    peak = 0
    for i in range(n):
        svc.prompt(sid, {"text": "v-%05d" % i})
        assert wait_terminal(svc, sid), "turn %d not terminal" % i
        if sample and i % 20 == 0:
            peak = max(peak, len(svc._get(sid).prompts))
    return max(peak, len(svc._get(sid).prompts))


def main():
    out = {}
    # env / default parsing
    out["default_prompt_cache_max"] = ExecConfig.from_env(env={}).prompt_cache_max
    out["env_0"] = ExecConfig.from_env(env={"EUREKA_PROMPT_CACHE_MAX": "0"}).prompt_cache_max
    out["env_neg"] = ExecConfig.from_env(env={"EUREKA_PROMPT_CACHE_MAX": "-5"}).prompt_cache_max
    out["env_7"] = ExecConfig.from_env(env={"EUREKA_PROMPT_CACHE_MAX": "7"}).prompt_cache_max

    # bounded cap=64 over 200 turns
    svc = make(64)
    sid = svc.create_session({"session_id": "ses_verifylkm00000000000001", "agent": "eureka",
                              "model": {"provider": "stub", "model_id": "stub-1"}})[1]["session_id"]
    peak = run_turns(svc, sid, 200)
    sess = svc._get(sid)
    out["bounded_cap64"] = {"turns": 200, "len_prompts": len(sess.prompts),
                            "peak_prompts": peak, "len_messages": len(sess.messages)}

    # unbounded cap=0 over 80 turns
    svc0 = make(0)
    sid0 = svc0.create_session({"session_id": "ses_verifylkm00000000000002", "agent": "eureka",
                                "model": {"provider": "stub", "model_id": "stub-1"}})[1]["session_id"]
    run_turns(svc0, sid0, 80)
    sess0 = svc0._get(sid0)
    out["unbounded_cap0"] = {"turns": 80, "len_prompts": len(sess0.prompts),
                             "len_messages": len(sess0.messages)}

    out["PASS"] = bool(
        out["default_prompt_cache_max"] == 512
        and out["env_0"] == 0 and out["env_neg"] == 0 and out["env_7"] == 7
        and out["bounded_cap64"]["len_prompts"] == 64
        and out["bounded_cap64"]["peak_prompts"] <= 64
        and out["bounded_cap64"]["len_messages"] == 400
        and out["unbounded_cap0"]["len_prompts"] == 80
        and out["unbounded_cap0"]["len_messages"] == 160
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "bench_lkm.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0 if out["PASS"] else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
