# -*- coding: utf-8 -*-
"""f13 B7 案62（X-3 幂等×重放 B7 侧）：活动会话运行中 reload（断连重连）+
同内容 fs-event 重放 + GES 重连 SSE 回放（D-B7-A 修复后重连必发，回放幂等性首次可测）
三重叠加下的零重复副作用。

与 B6 案52 的区分：案52 = reload+同内容 fs 重放的指纹闸门（已承证）；
本案 = 组合形态——活动回合运行中 reload + fs 重放 + GES 回放三重叠加。

机判（判据八类：等值/计数/单调性/结构）：
  C1 渲染面零重复：回合 marker 在 DOM 消息区计数 reload 前后不因回放翻倍；
     时间线 probe 条目按 OB-15 口径过滤（data-kind+path）后 delta ≤ 重放次数
  C2 核日志 read 零差分：reload+重放+回放全窗内核日志零新增 read 工具行
  C3 写面零重复：probe 文件 SHA256 全程等值（重放=同内容零漂移）
  C4 事件面回放归并：eventTail.events 的 seq 全窗单调无重复入账（GES 回放幂等）；
     seqCursor 单调不回退
  C5 已知边界登记：复活回放 awaiting 幽灵（D-B7-A 修复遗留观察项）——
     若 awaitingHuman 折叠桶出现无主 enter，按观察登记不判红

复算：python test_reports/f13_b7_case62.py <run_id>
"""
import json
import os
import random
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import LOG, log_size  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import v3_reload  # noqa: E402
from test_reports.f13_b6_lib import open_panel  # noqa: E402
from test_reports.f13_b6a_lib import sha256_file  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402
from test_reports.f13_b3_lib import messages, now_ms  # noqa: E402

SID = "ses_f3347e160ffe8lyWqw2bAAZaK6"
PROBE = r"d:\eureka_agent\sandbox\f13_c62_probe.txt"
BRG = "http://127.0.0.1:8770"
SLEEP_S = 50

MSG_PROBE = r"""
(() => {
  const mc = document.querySelector('[class*="messages-container"], [class*="message-list"], #messages');
  const txt = mc ? (mc.textContent || '') : '';
  return JSON.stringify({msgsTextLen: txt.length});
})()"""

TL_PROBE = r"""
(() => {
  const items = [...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')];
  const probeFs = items.filter(e => (e.getAttribute('data-kind') === 'fs')
    && (e.textContent || '').includes('f13_c62_probe')).length;
  return JSON.stringify({total: items.length, probe_fs_filtered: probeFs});
})()"""

SNAP_TAIL = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const snap = s.snapshot || {};
    const tail = snap.eventTail || {};
    const seqs = (tail.events || []).map(e => e && (e.seq ?? e.payload?.seq)).filter(x => x != null);
    const dupSeq = seqs.filter((x, i) => seqs.indexOf(x) !== i);
    return JSON.stringify({channelAlive: tail.channelAlive ?? null,
      seqCursor: tail.seqCursor ?? null, events_n: (tail.events || []).length,
      seqs_dup_n: dupSeq.length, seqs_dup_sample: [...new Set(dupSeq)].slice(0, 8),
      seqs_monotonic: seqs.every((x, i) => i === 0 || x > seqs[i - 1])});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,100)}); }
})()"""

U6_AWAIT = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    return JSON.stringify({ok: true});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,80)}); }
})()"""


def ev(expr):
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:120]}


def fire_bg(prompt, sid):
    """后台线程发起桥接 prompt（不等待 done——保持回合运行态）。"""
    box = {"result": None, "error": None}

    def _run():
        import urllib.request
        req = urllib.request.Request(
            f"{BRG}/api/session/{sid}/prompt",
            data=json.dumps({"prompt": {"text": prompt}, "agent": "eureka"}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            r = urllib.request.urlopen(req, timeout=90)
            box["result"] = {"http": r.status, "body": r.read().decode("utf-8", "replace")[:150]}
        except Exception as e:
            box["error"] = f"{type(e).__name__}: {str(e)[:150]}"

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return box, t


def log_reads(t0_size):
    with open(LOG, "rb") as f:
        f.seek(t0_size)
        tail = f.read().decode("utf-8", errors="replace")
    return [l[:160] for l in tail.splitlines()
            if "tool=read" in l or '"read"' in l][:8]


def msg_created(m):
    """Created-ms for a kernel message. W6-G1i (D-T1): the kernel shape is
    {info:{time:{created}},...}; the old probe read only top-level m['time'] and
    therefore returned 0 for every message (marker_hit always false). Accept
    both shapes so a top-level 'time' remains compatible."""
    t = m.get("time")
    if isinstance(t, dict) and t.get("created") is not None:
        return t.get("created")
    ti = (m.get("info") or {}).get("time")
    if isinstance(ti, dict):
        return ti.get("created", 0)
    return 0


def msg_role(m):
    """Role of a kernel message. W6-G1k (D-T1): the fired prompt itself contains
    the marker, so scanning every text part matches the USER prompt and yields a
    false positive. Only assistant output counts as the round producing it."""
    r = m.get("role")
    if r:
        return r
    return (m.get("info") or {}).get("role")


def marker_hit(sid, marker, t0):
    try:
        m0 = [m for m in messages(sid)
              if msg_created(m) >= t0 - 30000 and msg_role(m) == "assistant"]
        blob = " ".join((p.get("text") or "") for m in m0 for p in m.get("parts", [])
                        if p.get("type") == "text")
        return marker in blob
    except Exception:
        return False


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else "run1"
    rnd = random.randint(10**6, 10**7 - 1)
    marker = f"F13-C62-{rnd}-DONE"
    content = f"F13-C62-REPLAY-{rnd} line-1\nline-2 fixed\nline-3\n"
    # 首写新鲜内容（建立基线 fs 事件+sha）
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

    rec = {"case": "case62_x3_replay_combo", "run_id": run_id, "rand": rnd,
           "marker": marker, "probe": PROBE}

    # ---- t0 基线 ----
    sz0 = log_size()
    sha0 = sha256_file(PROBE)
    rec["t0"] = {"sha": sha0, "msgs": ev(MSG_PROBE), "tail": ev(SNAP_TAIL)}
    t_msg0 = now_ms()

    # ---- 1. 活动回合（长 bash）后台发起 ----
    prompt = (f"用 bash 工具执行这一条命令：sleep {SLEEP_S} 然后输出 {marker}。"
              f"除此之外不要做任何其他事。")
    box, th = fire_bg(prompt, SID)
    time.sleep(8)  # 等回合进入运行态
    rec["round_fired"] = {"box": box}
    rec["t_running"] = {"tail": ev(SNAP_TAIL), "msgs": ev(MSG_PROBE)}

    # ---- 2. 运行中 reload（断连重连） ----
    rec["reload"] = v3_reload(settle_s=8)
    # reload 后 GES 重连（看护 15s 窗）——采样 channelAlive 恢复
    time.sleep(6)
    rec["post_reload_ges"] = ev(SNAP_TAIL)
    rec["reopen_panel"] = open_panel(settle_s=4)
    tl0 = ev(TL_PROBE)
    rec["tl_base_after_reload"] = tl0
    msgs1 = ev(MSG_PROBE)
    rec["msgs_after_reload"] = msgs1

    # ---- 3. 同内容 fs 重放 ×3（间隔>200ms 去重窗） ----
    sz1 = log_size()
    for i in range(3):
        with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        time.sleep(1.6)
    time.sleep(4)
    tl1 = ev(TL_PROBE)
    sha1 = sha256_file(PROBE)
    rec["after_replay"] = {"tl": tl1, "sha": sha1, "reads": log_reads(sz1)}
    rec["tail_after_replay"] = ev(SNAP_TAIL)

    # ---- 4. 等回合 done + marker 命中（渲染面零重复=DOM marker 计数不翻倍）----
    t_wait = time.time()
    hit = False
    while time.time() - t_wait < 120:
        if marker_hit(SID, marker, t_msg0):
            hit = True
            break
        time.sleep(4)
    rec["round_done_marker_hit"] = hit
    time.sleep(4)
    msgs2 = ev(MSG_PROBE)
    rec["msgs_after_round"] = msgs2

    # DOM marker 计数（渲染面零重复核心判据：出现次数恰 1）
    MCOUNT = f"""
    (() => {{
      const mc = document.querySelector('[class*="messages-container"], [class*="message-list"], #messages');
      const txt = mc ? (mc.textContent || '') : '';
      const m = txt.match(/F13-C62-{rnd}-DONE/g) || [];
      return JSON.stringify({{marker_count: m.length, msgsTextLen: txt.length}});
    }})()"""
    rec["dom_marker_count"] = ev(MCOUNT)

    # ---- 5. awaiting 幽灵观测（C5 观察项）----
    rec["u6_after"] = ev(U6_AWAIT)
    # 折叠桶经 store 直读（f13_b5c_lib.u6store 需要 CDP store 访问）
    try:
        from test_reports.f13_b5c_lib import u6store
        st = u6store()
        rec["u6_store"] = {"awaitingHuman": st.get("awaitingHuman"),
                           "adjPending": st.get("adjPending")}
    except Exception as e:
        rec["u6_store"] = {"err": str(e)[:120]}

    # ---- 机判 ----
    j = {}
    t0_tail, rt_tail, pr_tail, rp_tail = (rec["t0"]["tail"], rec["t_running"]["tail"],
                                          rec["post_reload_ges"], rec["tail_after_replay"])
    j["C1_marker_count_eq_1"] = (rec["dom_marker_count"].get("marker_count") == 1)
    j["C1_timeline_probe_delta"] = (tl1.get("probe_fs_filtered", -1)
                                    - tl0.get("probe_fs_filtered", 0))
    j["C1_timeline_delta_le_replays"] = j["C1_timeline_probe_delta"] <= 3
    j["C2_zero_reread"] = len(rec["after_replay"]["reads"]) == 0
    j["C3_sha_equal_all"] = (sha1 == sha0 == sha256_file(PROBE))
    j["C4_seq_no_dup_final"] = (rp_tail.get("seqs_dup_n") == 0
                                and rp_tail.get("seqs_monotonic") is True)
    j["C4_seqcursor_monotonic"] = all(
        isinstance(t.get("seqCursor"), int) for t in (t0_tail, rt_tail, pr_tail, rp_tail)) and (
        (t0_tail.get("seqCursor") or 0) <= (rt_tail.get("seqCursor") or 0)
        <= (pr_tail.get("seqCursor") or 0) <= (rp_tail.get("seqCursor") or 0))
    j["C4_tails"] = {k: {"seqCursor": t.get("seqCursor"), "dup_n": t.get("seqs_dup_n"),
                         "monotonic": t.get("seqs_monotonic"),
                         "alive": t.get("channelAlive")}
                     for k, t in [("t0", t0_tail), ("running", rt_tail),
                                  ("post_reload", pr_tail), ("after_replay", rp_tail)]}
    j["C5_ghost_observed"] = (rec.get("u6_store", {}).get("awaitingHuman") not in (0, None))

    core_pass = (j["C1_marker_count_eq_1"] and j["C1_timeline_delta_le_replays"]
                 and j["C2_zero_reread"] and j["C3_sha_equal_all"]
                 and j["C4_seq_no_dup_final"] and j["C4_seqcursor_monotonic"])
    rec["asserts"] = j
    rec["verdict"] = "通过" if core_pass else "未闭合（红）"
    p = save(f"case62_x3_replay_combo/{run_id}.json", rec)
    print(json.dumps(j, ensure_ascii=False, indent=1)[:2600])
    print("marker_hit:", hit, "verdict:", rec["verdict"], "saved:", p)


if __name__ == "__main__":
    main()
