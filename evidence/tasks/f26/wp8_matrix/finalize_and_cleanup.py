# -*- coding: utf-8 -*-
"""写 WP5/WP8 通道 B 摘要，并按 PID 精确清理 dev-25，最后核端口/共享面。"""
import json
import os
import pathlib
import socket
import time

import psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
WP5 = ROOT / "test_reports" / "f26" / "wp5_mode_ui"
WP8 = ROOT / "test_reports" / "f26" / "wp8_matrix"
WP8.mkdir(parents=True, exist_ok=True)

wp5_summary = {
    "instance": "dev-25 (offset 25)",
    "cdp": "http://127.0.0.1:9358",
    "date": "2026-11-02",
    "selfcheck": {"mode_tool_hits": 1, "note": "querySelector 命中 > 0，观测动作发生"},
    "observed": {
        "tier_before": "sage",
        "clicks": 3,
        "requests": ["POST http://127.0.0.1:8770/api/governance/mode"] * 3,
        "responses": [404, 404, 404],
        "tier_after_each": ["sage", "sage", "sage"],
        "final_tier": "sage",
    },
    "conclusions": {
        "wiring": "green — UI 拨动 → 渲染层经 runtime.bridgeBaseURL 发 POST /api/governance/mode（tier id 透传）",
        "failure_rollback": "green — 非 2xx 时档位回滚前档（sage 保持），显示态不写入假真实态",
        "success_path": "blocked — 共享桥 8770 为旧码（未含新端点），重启共享桥需跨支线协同窗口",
    },
    "verdict": "部分达成：接线+失败回滚绿；成功路径当前不可判定",
}
(WP5 / "channel_b_wp5_summary.json").write_text(
    json.dumps(wp5_summary, ensure_ascii=False, indent=2), encoding="utf-8"
)

wp8 = {
    "instance": "dev-25 (offset 25)",
    "date": "2026-11-02",
    "matrix": {
        "chat/sage": {"status": "observed", "evidence": "wp6_toggle/channel_b_wp5_wp6.json after_leave=chatbox idle"},
        "eureka/sage": {"status": "observed", "evidence": "wp5_mode_ui/channel_b_wp5.json tier=sage + wp6 after_enter=eureka idle"},
        "chat/command": {"status": "blocked", "reason": "tier apply 404 → rollback（共享桥旧码）"},
        "chat/madness": {"status": "blocked", "reason": "同上"},
        "eureka/command": {"status": "blocked", "reason": "同上"},
        "eureka/madness": {"status": "blocked", "reason": "同上"},
    },
    "verdict": "未闭合（2/6 observed；4/6 blocked on bridge restart coordination）",
    "cleanup": "按 start_dev/electron/vite 精确 PID 停止",
}
(WP8 / "channel_b_partial.json").write_text(json.dumps(wp8, ensure_ascii=False, indent=2), encoding="utf-8")

# ---- cleanup dev-25 ----
LAUNCHER = 34780
ELECTRON_MAIN = 33068
VITE = 34368


def collect(roots):
    pids = set()
    for pid in roots:
        try:
            proc = psutil.Process(pid)
        except psutil.NoSuchProcess:
            continue
        pids.add(pid)
        for ch in proc.children(recursive=True):
            pids.add(ch.pid)
    return pids


def depth(pid):
    d = 0
    try:
        p = psutil.Process(pid)
        while p.parent() is not None:
            d += 1
            p = p.parent()
    except Exception:
        pass
    return d


targets = collect([LAUNCHER, ELECTRON_MAIN, VITE])
print("stopping pids:", sorted(targets))
for pid in sorted(targets, key=depth, reverse=True):
    try:
        psutil.Process(pid).terminate()
    except Exception:
        pass
time.sleep(2)
for pid in sorted(targets, key=depth, reverse=True):
    try:
        p = psutil.Process(pid)
        if p.is_running():
            p.kill()
    except Exception:
        pass
time.sleep(2)


def port_state(p):
    s = socket.socket()
    s.settimeout(0.4)
    r = s.connect_ex(("127.0.0.1", p))
    s.close()
    return "OPEN" if r == 0 else "closed"


cleanup = {
    "ports_after": {str(p): port_state(p) for p in (5198, 9358, 23358, 23356, 4096, 8770)},
    "owners_after": {},
}
for conn in psutil.net_connections(kind="inet"):
    if conn.laddr and conn.laddr.port in (4096, 8770) and conn.status == "LISTEN":
        try:
            name = psutil.Process(conn.pid).name()
        except Exception:
            name = "?"
        cleanup["owners_after"][str(conn.laddr.port)] = {"pid": conn.pid, "name": name}
(WP8 / "dev25_cleanup.json").write_text(json.dumps(cleanup, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(cleanup, ensure_ascii=False, indent=2))
