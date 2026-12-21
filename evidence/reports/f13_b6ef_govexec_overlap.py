# -*- coding: utf-8 -*-
"""govexec 执行窗重叠探针：submit→allow 后在执行窗内每 2s 采（busy 电平 / gate fresh /
投影状态）直至终态——直接测量「治理子会话执行窗内 gate 是否锁定」。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
import urllib.request

from test_reports.f13_b4b_lib import poll_status, reply, status
from test_reports.f13_b5c_lib import submit_wait_bg  # noqa: F401  （保持导入面一致）
from test_reports.f13_b5_lib import cdp_eval_sync
from test_reports.f13_b6_lib import save

GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 140)});
  }
})"""


def _busy():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/api/session/status", timeout=3) as r:
            return json.loads(r.read().decode("utf-8")).get("data") or []
    except Exception as e:  # noqa: BLE001
        return [f"err:{type(e).__name__}"]


def main():
    rand = int(time.time()) % 10000000
    g_rel = f"sandbox/f13b6ef_gx_{rand}.md"
    with open(rf"d:\eureka_agent\{g_rel}", "w", encoding="utf-8") as f:
        f.write(f"# B6EF govexec 重叠探针 {rand}\n\n标题含 rand={rand} 即内容一致。\n")
    sub = f"f13b6ef-gx-{rand}"
    sid = "ses_f3347e160ffe8lyWqw2bAAZaK6"
    from test_reports.f13_b4b_lib import submit_direct
    env = {
        "submission_type": "GN-004", "submission_id": sub,
        "initiator": "f13-infra-sweep-B6-d_b6ef", "target": g_rel,
        "what": f"只读核验 {g_rel}（标题含 rand={rand} 即一致）",
        "why": "D-B6-E/F 修复收口：govexec 执行窗重叠测量",
        "excluded_alternatives": ["静态审查（无独立验证链路）"],
        "evidence_refs": ["evidence/B6/d_b6ef_fix/govexec_overlap.json"],
        "probe_instructions": [
            f"只读审查：用 read 工具读取 d:/eureka_agent/{g_rel}，逐字引用标题行，再给出结论：通过",
            "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作",
        ],
        "session_id": sid,
    }
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "submission": sub}
    rec["submit"] = str(submit_direct(env))[:100]
    ok_ask, _ = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
    rec["awaiting_seen"] = ok_ask
    rec["reply"] = str(reply(sub, "allow", "D-B6-E/F 修复收口重叠测量放行"))[:80]
    ok_exec, proj = poll_status(sub, lambda p: p.get("status") in ("dispatching", "executing"), timeout=120, interval=2)
    rec["execution_started"] = ok_exec
    samples = []
    t0 = time.time()
    terminal = False
    while time.time() - t0 < 120:
        b = _busy()
        try:
            fresh = json.loads(cdp_eval_sync(f"({GATE_FRESH})('d:/eureka_agent')"))
        except Exception as e:  # noqa: BLE001
            fresh = {"err": str(e)[:80]}
        proj_now = status(sub) or {}
        s = {
            "t": round(time.time() - t0, 1),
            "busy_n": len(b) if not (b and str(b[0]).startswith("err")) else b,
            "fresh_locked": fresh.get("locked"),
            "fresh_kind": (fresh.get("reason") or {}).get("kind") if isinstance(fresh.get("reason"), dict) else None,
            "fresh_sessions": [(s2.get("agent"), s2.get("status")) for s2 in
                               ((fresh.get("reason") or {}).get("sessions") or [])]
            if isinstance(fresh.get("reason"), dict) else None,
            "proj": proj_now.get("status"),
        }
        samples.append(s)
        if str(proj_now.get("status") or "").startswith(("execution_succeeded", "execution_failed", "rejected")):
            # 终态后再采两拍（解锁窗观察）
            for _ in range(2):
                time.sleep(2)
                samples.append({"t": round(time.time() - t0, 1), "proj": (status(sub) or {}).get("status"),
                                "fresh_locked": (json.loads(cdp_eval_sync(f"({GATE_FRESH})('d:/eureka_agent')"))
                                                 .get("locked"))})
            terminal = True
            break
        time.sleep(2)
    rec["samples"] = samples
    locked_in_window = any(s.get("fresh_locked") for s in samples
                           if str(s.get("proj") or "") in ("dispatching", "executing"))
    rec["locked_during_executing"] = locked_in_window
    rec["final_status"] = (status(sub) or {}).get("status")
    path = save("d_b6ef_fix/govexec_overlap.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("awaiting_seen", "execution_started",
                                              "locked_during_executing", "final_status")}, ensure_ascii=False))
    for s in samples[:14]:
        print(json.dumps(s, ensure_ascii=False))
    print("saved:", path)


if __name__ == "__main__":
    main()
