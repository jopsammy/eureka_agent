# -*- coding: utf-8 -*-
"""F16 E5 对抗用例集共享库（CP5 → 跃迁 L5 · popper-sword-coding 红先证两跑 + 承重四步）。

I8 五步证据结构（每案统一）：
  ① GREEN               正常态/健康入口 ⇒ 判据通过。
  ② RED（反事实）        对 GREEN 数据故意断言错误期望 ⇒ 须 AssertionError（证判据非恒真）。
  ③ DEFECT（缺陷注入红） 页内运行时桩注入缺陷态 ⇒ 判据红（三选一不变量违例）。
  ④ 消融缺陷注入⇒回绿     摘除缺陷桩还原 ⇒ 判据复绿（证 ③ 之红归因于桩）。
  ⑤ 摘除探针⇒回红         消融观测探针 ⇒ 判据不可判（indeterminate），非绿（证探针承重）。
红归因锚三件套：defect_stack / log_line / state_snapshot + 归因论证（E52-7）。
纪律：B-1 每步 deadline / B-2 心跳 / B-4 超时显式失败；CDP 锁协议（cdp_run.lock）。
"""
import json
import os
import time

from e1_cdp_lib import log  # noqa: F401  (re-export)

HERE = os.path.dirname(os.path.abspath(__file__))


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def expect_assert(fn, name, evidence):
    """C-2-2 RED 跑：期望 AssertionError。PASS = 如期抛错。"""
    try:
        fn()
    except AssertionError as e:
        evidence.append({"step": name, "expected": "AssertionError", "got": "AssertionError",
                         "detail": str(e)[:300], "verdict": "PASS"})
        log(f"  [{name}] AssertionError as expected: {str(e)[:140]}")
        return True
    evidence.append({"step": name, "expected": "AssertionError", "got": "no error", "verdict": "FAIL"})
    log(f"  [{name}] FAIL: counterfactual held (判据恒真嫌疑)")
    return False


def record(evidence, step, checks, verdict=None, **extra):
    """checks: list[(key, bool)]。verdict 缺省 = all(checks)。"""
    ok = all(bool(v) for _, v in checks) if verdict is None else verdict
    row = {"step": step, "checks": [{"k": k, "pass": bool(v)} for k, v in checks],
           "verdict": "PASS" if ok else "FAIL"}
    row.update(extra)
    evidence.append(row)
    log(f"  [{step}] verdict={row['verdict']} checks={[(k, bool(v)) for k, v in checks]}")
    return ok


def write_redgreen(case_name, doc):
    path = os.path.join(HERE, f"e5_redgreen_{case_name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    log(f"written {path}")
    return path


def base_doc(case_name, invariant, defect_injection, calibration):
    return {
        "case": case_name,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "method": "popper-sword-coding：三选一不变量 + 窗口化断言（标定见 calibration）+ I8 两跑 + 承重四步（C-2-2）+ 红归因锚三件套（E52-7）",
        "invariant": invariant,
        "defect_injection": defect_injection,
        "calibration": calibration,
        "i8_steps": {"1_green": None, "2_red_counterfactual": None, "3_defect_red": None,
                      "4_ablate_defect_restore_green": None, "5_ablate_probe_back_indeterminate": None},
        "overall": None,
        "evidence": [],
    }


def ensure_dev_window_visible():
    """rAF 依赖型捕获的前置环境门（2026-10-05 fracture 首跑器械假红实证固化）：
    dev 窗口最小化 ⇒ Chromium 遮挡节流 ⇒ rAF ~1fps（页面仍报 visibility=visible/hasFocus=True）
    ⇒ 送显帧间隔 ~1000ms ⇒ 一切帧连续性判据器械性假红。
    处置：按 9333 owner PID 找 dev 窗口（区分生产 Cherry 窗），若最小化则 ShowWindow(SW_RESTORE)
    （窗口状态恢复 ≠ 重启/杀进程）。返回 dict 证据（三值：restored / already_visible / unknown）。"""
    try:
        import ctypes
        import ctypes.wintypes as w
        import subprocess
        out = subprocess.run(
            ["powershell", "-Command",
             "Get-NetTCPConnection -LocalPort 9333 -State Listen | Select-Object -ExpandProperty OwningProcess -Unique"],
            capture_output=True, text=True, timeout=15).stdout.split()
        pids = {int(x) for x in out if x.strip().isdigit()}
        user32 = ctypes.windll.user32
        EnumWindowsProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        hits = []

        def cb(hwnd, lparam):
            if user32.IsWindowVisible(hwnd):
                n = user32.GetWindowTextLengthW(hwnd)
                if n:
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(hwnd, buf, n + 1)
                    if "cherry" in buf.value.lower():
                        pid = w.DWORD()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        if pid.value in pids:
                            hits.append((hwnd, bool(user32.IsIconic(hwnd))))
            return True

        user32.EnumWindows(EnumWindowsProc(cb), 0)
        if not hits:
            log("[env] dev window not found for 9333 pid — 当前不可判定（继续，由 rAF I7 把关）")
            return {"status": "unknown"}
        restored = []
        for hwnd, iconic in hits:
            if iconic:
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                restored.append(hwnd)
                log(f"[env] dev window {hwnd} was minimized -> SW_RESTORE（rAF 遮挡节流前置门）")
        time.sleep(1.0)
        return {"status": "restored" if restored else "already_visible", "restored": restored}
    except Exception as e:
        log(f"[env] window preflight error (non-fatal): {e}")
        return {"status": "unknown", "err": str(e)[:200]}
