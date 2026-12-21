# -*- coding: utf-8 -*-
"""W2 器械自检：证明「观测动作确实发生」，并记录护栏量级。

自检项：
1. pytest 日志中确实出现 `32 passed`（测试真的跑了，不是空跑/未收集）；
2. 红先证 JSON `allOk=true`（3 条关键判据各 RED + GREEN 两跑均成立）；
3. 测试源码静态计数：0 socket / 0 subprocess.Popen / 0 urlopen / 0 http.server，
   证明单元测试没有触真实端口或真实核；
4. guard 源码没有写 `runtime_ports`（lease 唯一写方；投影归 W8）；
5. 资源量级（运行后 RSS / 系统可用内存）。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODULE_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")

PYTEST_LOG = os.path.join(HERE, "pytest_verbose.log")
RED_JSON = os.path.join(HERE, "red_first.json")
GUARD_SRC = os.path.join(MODULE_DIR, "kernel_guardian.py")
LAUNCHER_SRC = os.path.join(MODULE_DIR, "u0_kernel_standalone.py")
TEST_SRC = os.path.join(MODULE_DIR, "test_u0_kernel_guardian.py")


def _read(path: str) -> str:
    with open(path, "rb") as fh:
        data = fh.read()
    if data.startswith(b"\xff\xfe"):
        return data.decode("utf-16-le", errors="replace")
    if data.startswith(b"\xfe\xff"):
        return data.decode("utf-16-be", errors="replace")
    return data.decode("utf-8", errors="replace")


def _count(pattern: str, text: str, flags: int = 0) -> int:
    return len(re.findall(pattern, text, flags))


def main() -> int:
    checks = []

    pytest_text = _read(PYTEST_LOG) if os.path.exists(PYTEST_LOG) else ""
    m = re.search(r"(\d+) passed in ([\d.]+)s", pytest_text)
    passed = int(m.group(1)) if m else None
    elapsed = float(m.group(2)) if m else None
    checks.append({
        "id": "pytest_ran",
        "ok": passed == 32,
        "observed": {"passed": passed, "elapsedS": elapsed,
                     "log": PYTEST_LOG},
    })

    red = json.loads(_read(RED_JSON)) if os.path.exists(RED_JSON) else {}
    red_cases = sorted({r["case"] for r in red.get("results", [])})
    checks.append({
        "id": "red_first_two_run",
        "ok": bool(red.get("allOk")) and red_cases == [
            "canonical_first", "d5_42_quiesce", "non_kernel_fallback"],
        "observed": {"allOk": red.get("allOk"), "cases": red_cases,
                     "log": os.path.join(HERE, "red_first.log")},
    })

    test_text = _read(TEST_SRC)
    static = {
        "test_defs": _count(r"^def test_", test_text, re.M),
        "pytest_raises_assertion": _count(r"pytest\.raises\(AssertionError\)", test_text),
        "socket_calls": _count(r"socket\.", test_text),
        "subprocess_popen": _count(r"subprocess\.Popen", test_text),
        "urlopen": _count(r"urlopen", test_text),
        "http_server": _count(r"http\.server|HTTPServer", test_text),
        "default_health_or_scan": _count(r"default_kernel_health_fn|default_port_scan", test_text),
    }
    checks.append({
        "id": "tests_do_not_touch_real_ports_or_kernel",
        "ok": (static["socket_calls"] == 0 and static["subprocess_popen"] == 0
               and static["urlopen"] == 0 and static["http_server"] == 0
               and static["default_health_or_scan"] == 0),
        "observed": static,
    })

    guard_text = _read(GUARD_SRC)
    # 只允许注释/文档里提到 runtime_ports；不得出现写入调用
    runtime_write = _count(r"atomic_write_json\([^)]*runtime_ports", guard_text)
    checks.append({
        "id": "lease_is_only_writer_no_runtime_ports_write",
        "ok": runtime_write == 0,
        "observed": {"runtime_ports_write_calls": runtime_write,
                     "guard_lines": len(guard_text.splitlines()),
                     "launcher_lines": len(_read(LAUNCHER_SRC).splitlines()),
                     "test_lines": len(test_text.splitlines())},
    })

    # 所有权谓词真机自检：对本进程读 F1(exe) / F3(create_time)（不碰端口）
    sys.path.insert(0, MODULE_DIR)
    import kernel_guardian as kg  # noqa: E402

    own_tmp = tempfile.mkdtemp(prefix="w2_own_", dir=HERE)
    try:
        pid = os.getpid()
        ctime = kg.get_process_create_time(pid)
        kg.atomic_write_json(os.path.join(own_tmp, "%s.json" % pid), {
            "pid": pid,
            "createdAtMs": int(ctime * 1000) if ctime else 0,
            "configPath": os.path.abspath(__file__),
        })
        predicate = kg.OwnershipPredicate(
            expected_exe=sys.executable,
            config_path=os.path.abspath(__file__),
            birth_dir=own_tmp,
            pid_alive_fn=kg.pid_alive,
        )
        result = predicate.evaluate(pid)
        checks.append({
            "id": "ownership_predicate_real_process",
            "ok": (result.fields.get("F1") == "+"
                   and result.fields.get("F3") in ("+", "?")
                   and result.verdict in (kg.OWNER_OURS, kg.OWNER_UNDECIDABLE)),
            "observed": {"fields": result.fields, "verdict": result.verdict,
                         "exePath": result.exe_path,
                         "createTimeReadable": ctime is not None},
        })
    finally:
        shutil.rmtree(own_tmp, ignore_errors=True)

    # CLI 入口冒烟（只读 --status；临时落点；不启核/不绑端口）
    cli_tmp = tempfile.mkdtemp(prefix="w2_cli_", dir=HERE)
    try:
        cli_env = dict(os.environ)
        cli_env["PYTHONPATH"] = os.path.dirname(MODULE_DIR)  # modules/（包父目录）
        cli_env["PYTHONUTF8"] = "1"
        cli_env["PYTHONIOENCODING"] = "utf-8"
        cli_cmd = [
            sys.executable, "-m", "模块0_核适配层.kernel_guardian", "--status",
            "--lease", os.path.join(cli_tmp, "lease.json"),
            "--guard-path", os.path.join(cli_tmp, "guard.json"),
            "--lock", os.path.join(cli_tmp, "k.lock"),
            "--events", os.path.join(cli_tmp, "ev.log"),
            "--birth-dir", os.path.join(cli_tmp, "birth"),
            "--stdout", os.path.join(cli_tmp, "out.log"),
            "--stderr", os.path.join(cli_tmp, "err.log"),
        ]
        proc = subprocess.run(cli_cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=30, env=cli_env)
        cli_ok = (proc.returncode == 0
                  and '"guardPresent": false' in (proc.stdout or ""))
        with open(os.path.join(HERE, "cli_status.log"), "w", encoding="utf-8") as fh:
            fh.write("CMD: %r\nEXIT: %s\nSTDOUT: %s\nSTDERR: %s\n" % (
                cli_cmd, proc.returncode, proc.stdout, proc.stderr))
        checks.append({
            "id": "cli_status_entry_runs",
            "ok": cli_ok,
            "observed": {"returncode": proc.returncode,
                         "stdout": (proc.stdout or "").strip()[:300],
                         "log": os.path.join(HERE, "cli_status.log")},
        })
    finally:
        shutil.rmtree(cli_tmp, ignore_errors=True)

    avails = None
    rss = None
    try:
        import psutil  # type: ignore
        avails = int(psutil.virtual_memory().available // (1024 * 1024))
        rss = int(psutil.Process(os.getpid()).memory_info().rss // (1024 * 1024))
    except Exception:
        pass
    checks.append({
        "id": "resource_guardrails",
        "ok": (avails is None or avails >= 6144) and (rss is None or rss <= 1024),
        "observed": {"selfcheckRssMB": rss, "systemAvailMB": avails,
                     "limits": {"rssMaxMB": 1024, "availMinMB": 6144}},
    })

    payload = {
        "schemaVersion": "1.0.0",
        "kind": "f36_w2_instrumentation_selfcheck",
        "observationActions": [
            "pytest 收集并执行 32 个用例（日志逐条 PASSED）",
            "red_first_proof.py 执行 3 条关键判据的 RED + GREEN 两跑",
            "静态计数测试源码中真实端口/真实 spawn 调用（应为 0）",
            "静态检查 guard 未写 runtime_ports（lease 唯一写方）",
        ],
        "checks": checks,
        "selfcheckOk": all(c["ok"] for c in checks),
    }
    out = os.path.join(HERE, "instrumentation_selfcheck.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    lines = ["W2 器械自检", ""]
    for c in checks:
        lines.append("[%s] %s" % ("OK" if c["ok"] else "FAIL", c["id"]))
        lines.append("      " + json.dumps(c["observed"], ensure_ascii=False))
    lines += ["", "SELFCHECK OK = %s" % payload["selfcheckOk"]]
    with open(os.path.join(HERE, "instrumentation_selfcheck.log"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if payload["selfcheckOk"] else 1


if __name__ == "__main__":
    sys.exit(main())
