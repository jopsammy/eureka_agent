# -*- coding: utf-8 -*-
"""E51-b 活测：等待 Vite + CDP 两端口释放（人类既定原则：dev 冲突互抢时等待重试，无需请示）。

E59（F14d/SB8·L1）：端口不再硬编码——经端口谱（test_reports/lib/runtime_ports）解析；
CDP 已 env 化后，我方自有实例可持独立 CDP 口，本等待脚本仅在「共享基线实例（offset 0）」
场景下作为保险。口径：socket connect 成功 = 该口在监听。
释放判定：两候选口均未监听，且维持 2 个连续采样点（防瞬时抖动）。
超时：WAIT_TIMEOUT_S（默认 2700s）→ exit 2。
释放后写 marker 文件 release_marker.json（含时刻）→ exit 0。
"""
import json
import os
import socket
import sys
import time
from datetime import datetime
from pathlib import Path

# E59：共享助手（端口谱 / runtime_ports.json 自动发现）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

OUT_DIR = Path(r"d:\eureka_agent\test_reports\e51b_live")
MARKER = OUT_DIR / "release_marker.json"
LOG = OUT_DIR / "wait_ports.log"

PORTS = [rp.base("vite"), rp.base("cdp")]
CHECK_S = 30.0
WAIT_TIMEOUT_S = 2700.0


def listening(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def owner_pid(port: int):
    import subprocess
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-NetTCPConnection -State Listen -LocalPort {port} -ErrorAction SilentlyContinue"
             f" | Select-Object -First 1).OwningProcess"],
            capture_output=True, text=True, timeout=15)
        v = (r.stdout or "").strip()
        return int(v) if v.isdigit() else None
    except Exception:  # noqa: BLE001
        return None


def log(msg: str):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    consecutive_free = 0
    log(f"start waiting for ports {PORTS} to be FREE (timeout {WAIT_TIMEOUT_S}s)")
    while time.time() - t0 < WAIT_TIMEOUT_S:
        states = {p: listening(p) for p in PORTS}
        if not any(states.values()):
            consecutive_free += 1
            log(f"all free ({consecutive_free}/2 consecutive)")
            if consecutive_free >= 2:
                MARKER.write_text(json.dumps({
                    "released_at": datetime.now().isoformat(),
                    "waited_s": round(time.time() - t0, 1),
                    "ports": {str(p): "free" for p in PORTS},
                }, ensure_ascii=False, indent=2), encoding="utf-8")
                log(f"RELEASED -> {MARKER}")
                return 0
        else:
            consecutive_free = 0
            owners = {str(p): owner_pid(p) for p, on in states.items() if on}
            log(f"busy: { {p: ('LISTENING' if on else 'free') for p, on in states.items()} } owners={owners}")
        time.sleep(CHECK_S)
    log("TIMEOUT waiting for ports")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
