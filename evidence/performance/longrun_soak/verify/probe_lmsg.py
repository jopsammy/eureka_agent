# -*- coding: utf-8 -*-
"""Independent verifier probe for L-MSG D-LKM-2 (bounded message hot window +
durable readback, history completeness, prompt equivalence, revert switch).

Independence: our own params (cap=30 / 80 turns; cap=0 / 80 turns; equivalence
at 40 turns), our own independent completeness cross-check: paginated messages()
is compared node-by-node against a direct durable projection
(_project_history_nodes over port.events_for(sid)) built independently.
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MOD = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
for p in (os.path.join(MOD, "session"), os.path.join(MOD, "aep"), MOD, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, _project_history_nodes  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


class FixedRunner:
    stream = False

    def __init__(self, text="answer"):
        self._t = text

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": False}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None):
        return ModelResponse(text=self._t, tool_calls=[],
                             usage={"prompt_tokens": 1, "completion_tokens": len(self._t),
                                    "total_tokens": 1 + len(self._t)},
                             latency_ms=0, http_status=200, model="stub", ttft_ms=0,
                             stream=False, chunks=1)


def make(hot):
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="verify-lmsg", pool=pool)
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_INSTANCE_ID": "verify-lmsg", "EUREKA_AEP_CONTROL": "1",
        "EUREKA_SESSION_MESSAGES_HOT_MAX": str(hot),
    })
    svc = ExecutionService(port=port, pool=pool, controller=controller, config=cfg,
                           runner=FixedRunner())
    return svc, port


def create(svc, sid=None):
    body = {"agent": "eureka", "model": {"provider": "stub", "model_id": "stub-1"}}
    if sid:
        body["session_id"] = sid
    status, frame = svc.create_session(body)
    assert status in (200, 201), frame
    return frame["session_id"]


def wait_terminal(svc, sid, timeout=10.0):
    dl = time.monotonic() + timeout
    while time.monotonic() < dl:
        try:
            if svc._get(sid).state == "terminal":
                return True
        except Exception:
            return False
        time.sleep(0.001)
    return False


def run_turns(svc, sid, n):
    for i in range(n):
        svc.prompt(sid, {"text": "turn-%05d-payload" % i})
        assert wait_terminal(svc, sid), "turn %d not terminal" % i


def text_of(node):
    return "".join(str((p.get("data") or {}).get("text") or "")
                   for p in node.get("parts", []) if p.get("type") == "text")


def main():
    out = {}
    cap = 30
    turns = 80

    # bounded
    svc, port = make(cap)
    sid = create(svc, "ses_verifylmsg00000000001")
    run_turns(svc, sid, turns)
    sess = svc._get(sid)
    total_durable = len(_project_history_nodes(port.events_for(sid)))
    out["bounded"] = {
        "cap": cap, "turns": turns,
        "len_messages_mem": len(sess.messages),
        "evicted_upto": int(sess.messages_evicted_upto_seq),
        "evicted_total": int(svc._counters.get("messages_window_evicted_total", 0)),
        "durable_nodes": total_durable,
    }

    # independent completeness: paginate small pages and compare to durable projection
    collected = []
    after = -1
    for _ in range(200):
        page = svc.messages(sid, after, 13)
        collected.extend(page["messages"])
        nxt = page.get("next_cursor")
        if not nxt:
            break
        after = int(nxt)
    durable_nodes = _project_history_nodes(port.events_for(sid))
    durable_pairs = [(n.role, text_of(n.to_dict())) for n in durable_nodes]
    got_pairs = [(m["role"], text_of(m)) for m in collected]
    users = [m for m in collected if m["role"] == "user"]
    assists = [m for m in collected if m["role"] == "assistant"]
    out["history"] = {
        "collected": len(collected),
        "users": len(users),
        "assistants": len(assists),
        "first_user": text_of(users[0]) if users else None,
        "last_user": text_of(users[-1]) if users else None,
        "matches_durable_projection": got_pairs == durable_pairs,
        "durable_projection_len": len(durable_pairs),
    }

    # prompt assembly equivalence: bounded(durable rebuild) vs unbounded(memory)
    svc_b, _ = make(0)
    sid_b = create(svc_b, "ses_verifylmsg00000000002")
    run_turns(svc_b, sid_b, 40)
    sess_b = svc_b._get(sid_b)
    svc_c, _ = make(cap)
    sid_c = create(svc_c, "ses_verifylmsg00000000003")
    run_turns(svc_c, sid_c, 40)
    sess_c = svc_c._get(sid_c)
    mm_unb = svc_b._model_messages(sess_b)
    mm_bnd = svc_c._model_messages(sess_c)
    out["equivalence"] = {
        "bounded_evicted_upto": int(sess_c.messages_evicted_upto_seq),
        "unbounded_evicted_upto": int(sess_b.messages_evicted_upto_seq),
        "model_messages_equal": mm_bnd == mm_unb,
        "model_messages_len": len(mm_unb),
        "roles": [m["role"] for m in mm_unb][:4],
    }

    # revert switch cap=0 -> old behavior (unbounded)
    out["revert"] = {
        "cap0_len_messages": len(sess_b.messages),
        "cap0_evicted_upto": int(sess_b.messages_evicted_upto_seq),
        "expected_len": turns * 0 + 40 * 2,  # 40 turns -> 80 nodes
    }

    out["PASS"] = bool(
        out["bounded"]["len_messages_mem"] <= cap
        and out["bounded"]["evicted_upto"] >= 0
        and out["bounded"]["evicted_total"] > 0
        and out["history"]["collected"] == turns * 2
        and out["history"]["users"] == turns
        and out["history"]["assistants"] == turns
        and out["history"]["first_user"] == "turn-00000-payload"
        and out["history"]["last_user"] == "turn-%05d-payload" % (turns - 1)
        and out["history"]["matches_durable_projection"] is True
        and out["equivalence"]["model_messages_equal"] is True
        and out["equivalence"]["model_messages_len"] == 80
        and out["revert"]["cap0_len_messages"] == 80
        and out["revert"]["cap0_evicted_upto"] == -1
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "bench_lmsg.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0 if out["PASS"] else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
