# -*- coding: utf-8 -*-
"""叶 T · channel B (MDLT) P0 preflight probe for ui_stop_idempotent_double / ui_stop_button_toggle.

只做 P0 前置门观测，不注入、不判产品红绿。真实 dev UI 未起 ⇒ 输出 BLOCKED(no_live_dev_ui)。
输出：stdout JSON + 可选写到 argv[1]（绝对路径）。退出码 0=PASS(前置满足) / 2=BLOCKED。
"""
import json
import socket
import sys
import urllib.request

CDP_PORT = 9333          # baseline；offset 实例应为 9333+N
VITE_PORT = 5173         # baseline；offset 实例应为 5173+N
KERNEL_PORT = 23336


def tcp_open(port, host="127.0.0.1", timeout=1.5):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def http_status(port, path="healthz", timeout=3.0):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/%s" % (port, path), timeout=timeout) as r:
            return int(getattr(r, "status", r.getcode()))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__


def main():
    cdp = tcp_open(CDP_PORT)
    vite = tcp_open(VITE_PORT)
    kernel_health = http_status(KERNEL_PORT, "healthz")

    checks = {
        "cdp_9333": cdp,
        "vite_5173": vite,
        "kernel_23336_healthz": kernel_health,
    }
    if not cdp or not vite:
        reason = "no_live_dev_ui"
    elif kernel_health != 200:
        reason = "kernel_unreachable"
    else:
        reason = None
    ok = reason is None
    res = {
        "recipe_ids": ["ui_stop_idempotent_double", "ui_stop_button_toggle"],
        "phase": "P0",
        "ok": ok,
        "reason": reason,
        "verdict": "PASS" if ok else "BLOCKED",
        "missing": [] if ok else [("cdp_9333" if not cdp else "vite_5173" if not vite else "kernel_23336_healthz")],
        "checks": checks,
        "note": "P0 preflight only; UI MDLT requires a live cherry dev instance (vite+cdp) for this offset.",
    }
    text = json.dumps(res, ensure_ascii=False)
    print(text)
    if len(sys.argv) > 1:
        try:
            with open(sys.argv[1], "w", encoding="utf-8") as fh:
                fh.write(json.dumps(res, ensure_ascii=False, indent=2))
        except Exception as exc:  # noqa: BLE001
            sys.stderr.write("write preflight failed: %s\n" % type(exc).__name__)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
