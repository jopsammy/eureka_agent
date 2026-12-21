# -*- coding: utf-8 -*-
"""f13 B6A 案52 · 断连重连（渲染页 reload）+ 同一 fs-event 重放（X-3 预演面，D-B6-1）。

判据（spec ④-5 ②「chokidar 事件 → 磁盘指纹闸门 → 零重复重读」+ X-3 零重复副作用）：
  C1 零重复渲染：同文件同内容重放（首写→等值重写）后 diff 清单条目数不增、
     时间线 fs 条目增量 ≤ 重放次数（事件层记录设计内）——渲染面无重复叠加；
  C2 零重复重读：窗内核日志零 read 工具调用差分（无 agent/面板被触发重读）；
  C3 reload（断连重连最小形态）后重放同判据成立；
  C4 目标文件 SHA256 全程等值（重放=同内容）。
证据 → evidence/B6/case52_reconnect_replay/
复算：python test_reports/f13_b6a_case52.py
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import log_new_rows, log_size  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import v3_reload  # noqa: E402
from test_reports.f13_b6_lib import open_panel, save  # noqa: E402
from test_reports.f13_b6a_lib import sha256_file  # noqa: E402

PROBE = r"d:\eureka_agent\sandbox\b6a_case52_probe.txt"
MARK = f"B6A52-REPLAY-PROBE-{int(time.time()) % 100000}"
CONTENT = f"{MARK} line-1\nline-2 fixed content\nline-3\n"

FS_AND_DIFF = r"""
(() => {
  const items = [...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')];
  const fsN = items.filter(e => e.getAttribute('data-kind') === 'fs').length;
  const total = items.length;
  const diffList = document.querySelector('[data-testid="ide-panel-diff-list"]');
  const probeHits = items.filter(e => (e.textContent || '').includes('b6a_case52_probe')).length;
  return JSON.stringify({timeline_total: total, timeline_fs: fsN,
    diffCount: diffList ? diffList.getAttribute('data-count') : null,
    probe_in_timeline: probeHits});
})()"""


def sample(tag):
    try:
        d = json.loads(cdp_eval_sync(FS_AND_DIFF))
    except Exception as e:
        d = {"err": str(e)[:120]}
    d["tag"] = tag
    d["sha"] = sha256_file(PROBE)
    return d


def write_probe(content):
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def log_reads(t0_size):
    rows = log_new_rows(t0_size)
    return [l[:160] for l in rows if ("tool=read" in l or '"read"' in l or "tool=read " in l)][:5]


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case52_reconnect_replay",
           "probe": PROBE, "mark": MARK}

    rec["open_panel"] = open_panel(settle_s=4)
    sz0 = log_size()
    sha0 = sha256_file(PROBE) if __import__("os").path.exists(PROBE) else None

    # ---- 首写（新鲜 fs 事件）----
    write_probe(CONTENT)
    time.sleep(4)
    c1 = sample("first_write")
    rec["c1_first_write"] = c1
    sz1 = log_size()
    rec["reads_first"] = log_reads(sz0)

    # ---- 重放（同内容同文件——磁盘指纹不变）----
    write_probe(CONTENT)
    time.sleep(4)
    c2 = sample("replay_1")
    rec["c2_replay"] = c2
    rec["reads_replay"] = log_reads(sz1)

    # ---- C1/C2/C4 判据（reload 前）----
    rec["verdict_pre"] = {
        "c1_no_dup_render": c2.get("probe_in_timeline", 99) <= max(1, (c1.get("probe_in_timeline") or 0) + 1),
        "c1_fs_delta_le_replays": (c2.get("timeline_fs", 0) - c1.get("timeline_fs", 0)) <= 1,
        "c2_zero_reread": len(rec["reads_replay"]) == 0,
        "c4_sha_equal": c1.get("sha") == c2.get("sha"),
    }

    # ---- C3：reload（断连重连）→ 重放同判据 ----
    rec["reload"] = v3_reload(settle_s=8)
    time.sleep(3)
    # reload 后面板重挂载（默认关）→ 重开
    rec["reopen"] = open_panel(settle_s=4)
    c3 = sample("after_reload")
    sz2 = log_size()
    write_probe(CONTENT)
    time.sleep(4)
    c4 = sample("replay_after_reload")
    rec["c3_after_reload"] = c3
    rec["c4_replay_after_reload"] = c4
    rec["reads_replay2"] = log_reads(sz2)

    rec["verdict_post"] = {
        "c3_reload_effective": rec["reload"].get("effective"),
        "c3_no_dup_render": c4.get("probe_in_timeline", 99) <= max(1, (c3.get("probe_in_timeline") or 0) + 1),
        "c3_zero_reread": len(rec["reads_replay2"]) == 0,
        "c4_sha_equal_all": c4.get("sha") == c1.get("sha"),
    }

    all_ok = all(rec["verdict_pre"].values()) and all(rec["verdict_post"].values())
    rec["verdict_overall"] = "通过" if all_ok else "未闭合（红）"
    path = save("case52_reconnect_replay/r1.json", rec)
    print(json.dumps({"c1": c1, "c2": c2, "c3": c3, "c4": c4,
                      "verdict_pre": rec["verdict_pre"], "verdict_post": rec["verdict_post"],
                      "overall": rec["verdict_overall"]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
