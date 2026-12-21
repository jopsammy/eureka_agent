"""f46 P5d Windows live 启动日志叶 —— 真实进程真实检测取证。

目标（FC8 / 部分 FC9）：用**未 mock** 的 `system_env_hint` 真实检测，在隔离
进程中产出一行真实启动日志：

    system_hint: enabled=True os=windows chinese=True text='本系统属于 windows 系统，是中文系统。'

档位（按可行性择一，必须如实标注）：

  --mode boot     档 1（优选）：隔离启动 prokaryon `session/server.py`。
                  独立临时目录 + 独立 `EUREKA_TRUTH_DB` + 独立
                  `EUREKA_KERNEL_LOG_PATH` + 随机端口（--port 0）；
                  不设 `EUREKA_SYSTEM_HINT`（默认 on）。
                  `server.main` 在 `build_runtime` **之前**写 system_hint 行，
                  轮询 kernel.log 出现该行即读取，然后**只按自身根 PID 子树**清理
                  （taskkill /T /PID <root>）。
                  读到行即收尾，不等完整 boot。

  --mode bootpath 档 2（降级，如实标注）：隔离进程内调用**真实启动路径函数**
                  `server.setup_kernel_logging(...)` + `server.log_startup_hint(...)`，
                  使用真实 `ExecConfig.from_env()`（不 boot build_runtime）。
                  这是「隔离启动路径调用（真实检测；build_runtime 未 boot）」，
                  **不是**完整实例 boot。

两者都在**全新子进程**中运行真实产品代码；检测走真实 ctypes/locale 路径，
**不是**单测 monkeypatch。若本机非中文/平台非 windows，则**如实记录实测值**，
绝不伪造目标行。

正式取证须经 `test_reports/_harness/test_entry_adapter.py`。脚本内建代码级
deadline + finally 精确清理自身 spawn 的进程；不触碰共享核/桥/他人进程。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
_SESSION = _REPO / "modules" / "模块i_EurekaProkaryon" / "session"
_SERVER = _SESSION / "server.py"
_EVIDENCE = _REPO / "test_reports" / "f46" / "startup_log.txt"

_TARGET_LINE = "system_hint: enabled=True os=windows chinese=True text='本系统属于 windows 系统，是中文系统。'"
_DEADLINE_S = 90.0          # 代码级硬 deadline（适配器单案墙 120s）
_BOOT_LINE_BUDGET_S = 60.0  # 档 1 等日志行预算（<= deadline）
_POLL_INTERVAL_S = 0.2

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _now() -> float:
    return time.monotonic()


def _clean_env() -> dict:
    """复制环境并移除所有会影响“真实检测”的注入 + 共享面连接。"""
    env = dict(os.environ)
    # 保证默认 on + 真实检测：清掉一切 system_hint 覆盖。
    for key in list(env.keys()):
        if key.startswith("EUREKA_SYSTEM_HINT"):
            env.pop(key, None)
    # 隔离共享面：不连外部网关/令牌，强制内联独立网关。
    for key in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN"):
        env.pop(key, None)
    return env


def _taskkill_tree(pid: int) -> dict:
    """只清理给定根 PID 的子树（taskkill /T）。"""
    if not pid:
        return {"pid": pid, "method": "none"}
    try:
        r = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=_CREATE_NO_WINDOW, timeout=20,
        )
        return {"pid": pid, "method": "taskkill_tree", "rc": r.returncode}
    except Exception as exc:  # noqa: BLE001
        return {"pid": pid, "method": "taskkill_failed", "error": f"{type(exc).__name__}: {exc}"}


def _write_case_verdict(status: str, detail: dict) -> None:
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if not path:
        return
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(
            json.dumps({"status": status, "detail": detail}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _write_evidence(mode: str, raw_line: str | None, extra: dict) -> None:
    _EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# f46 P5d Windows live 启动日志证据",
        f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"mode: {mode}",
        f"python: {sys.executable}",
        f"os.name: {os.name}  sys.platform: {sys.platform}",
        "",
        "## 生成方式（真实进程真实检测，非单测 monkeypatch）",
    ]
    lines.extend(extra.get("method_notes", []))
    lines += [
        "",
        "## 原始日志行（kernel.log 逐字）",
        raw_line if raw_line is not None else "<未取得>",
        "",
        "## 进程清理记录（仅自身 spawn 的根 PID 子树）",
    ]
    diag = extra.get("diag", {})
    if extra.get("boot_pid"):
        lines.append(f"spawned_root_pid: {extra.get('boot_pid')}")
    kill = diag.get("kill") or {}
    if kill:
        lines.append(f"kill: {json.dumps(kill, ensure_ascii=False)}")
    if diag.get("server_stdout_tail"):
        lines.append("server_stdout_tail: " + diag.get("server_stdout_tail", "").strip())
    lines += [
        "",
        "## 判定",
        "MATCH_TARGET: " + ("True" if raw_line == _TARGET_LINE else "False"),
        "（若本机非 windows / 非中文，raw_line 与目标不同属如实实测，未伪造。）",
    ]
    _EVIDENCE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _poll_line(log_path: Path, proc: subprocess.Popen, budget_end: float):
    """轮询 kernel.log，返回首个 system_hint 行或 None。"""
    while _now() < budget_end:
        try:
            if log_path.is_file():
                for ln in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    if "system_hint:" in ln:
                        # 差分：行形如 "<ts> [INFO] system_hint: ..."，截取 system_hint 起。
                        idx = ln.find("system_hint:")
                        return ln[idx:].strip()
        except Exception:
            pass
        if proc.poll() is not None:
            # 进程已退出，再读最后一次落盘内容。
            try:
                if log_path.is_file():
                    for ln in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
                        if "system_hint:" in ln:
                            idx = ln.find("system_hint:")
                            return ln[idx:].strip()
            except Exception:
                pass
            return None
        time.sleep(_POLL_INTERVAL_S)
    return None


def _run_boot(temp: Path) -> tuple[str | None, dict]:
    """档 1：隔离启动 server.py，读到 system_hint 行即收尾。"""
    truth = temp / "truth.db"
    klog = temp / "kernel.log"
    out = temp / "server_stdout.log"
    err = temp / "server_stderr.log"
    env = _clean_env()
    env["EUREKA_TRUTH_DB"] = str(truth)
    env["EUREKA_KERNEL_LOG_PATH"] = str(klog)
    env["AEP_MIN"] = "1"
    env["EUREKA_AEP_MIN_SHARDS"] = "1"
    env["AEP_MAX"] = "1"
    env["EUREKA_AEP_MAX_SHARDS"] = "1"
    env["EUREKA_COLD_CONSUMER"] = "0"
    env["EUREKA_INSTANCE_ID"] = "f46-p5d-live-" + str(os.getpid())

    argv = [sys.executable, str(_SERVER), "--host", "127.0.0.1", "--port", "0", "--db", str(truth)]
    note = {
        "method_notes": [
            "档 1（完整实例 boot 启动路径）：subprocess 启动 session/server.py，独立临时 db + kernel.log + 随机 port。",
            f"command: {' '.join(argv)}",
            f"env isolations: EUREKA_TRUTH_DB={truth} ; EUREKA_KERNEL_LOG_PATH={klog} ; AEP_MIN=1 ; AEP_MAX=1 ; EUREKA_COLD_CONSUMER=0 ; EUREKA_SYSTEM_HINT 不设(默认 on)",
            "server.main 在 build_runtime 之前写 system_hint 行；读到行即收尾（不等完整 boot）。",
        ],
    }
    proc = None
    raw_line = None
    kill_info = {"pid": None, "method": "none"}
    try:
        out_f = open(out, "ab")
        err_f = open(err, "ab")
        proc = subprocess.Popen(
            argv, cwd=str(_REPO), env=env,
            stdin=subprocess.DEVNULL, stdout=out_f, stderr=err_f,
            creationflags=_CREATE_NO_WINDOW,
        )
        budget_end = min(_now() + _BOOT_LINE_BUDGET_S, _now() + _DEADLINE_S)
        raw_line = _poll_line(klog, proc, budget_end)
        note["boot_pid"] = proc.pid
    finally:
        if proc is not None:
            kill_info = _taskkill_tree(proc.pid)
            try:
                proc.wait(timeout=10)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        try:
            out_f.close()
            err_f.close()
        except Exception:
            pass
    extra_diag = {
        "kill": kill_info,
        "server_stdout_tail": _tail(out, 1500),
        "server_stderr_tail": _tail(err, 1500),
        "kernel_log_exists": klog.is_file(),
    }
    note["diag"] = extra_diag
    return raw_line, note


def _run_bootpath(temp: Path) -> tuple[str | None, dict]:
    """档 2：隔离进程内调用真实启动路径函数（不 boot build_runtime）。"""
    # 为可复算/可捕获，直接在**本进程**真实调用产品函数（本进程已是适配器新
    # spawn 的独立进程，环境已隔离），并把 logger 输出写入临时文件后读取。
    klog = temp / "kernel.log"
    env = _clean_env()
    env["EUREKA_KERNEL_LOG_PATH"] = str(klog)
    for k, v in env.items():
        os.environ[k] = v
    for key in list(os.environ.keys()):
        if key.startswith("EUREKA_SYSTEM_HINT"):
            os.environ.pop(key, None)

    sys.path.insert(0, str(_SESSION))
    sys.path.insert(0, str(_REPO / "modules" / "模块i_EurekaProkaryon" / "aep"))
    sys.path.insert(0, str(_REPO / "modules" / "模块i_EurekaProkaryon"))

    import server  # noqa: E402
    from config import ExecConfig  # noqa: E402

    cfg = ExecConfig.from_env()
    logger = server.setup_kernel_logging(None)  # 落 EUREKA_KERNEL_LOG_PATH
    server.log_startup_hint(logger, cfg)
    for h in list(logger.handlers):
        try:
            h.flush()
        except Exception:
            pass

    raw_line = None
    try:
        if klog.is_file():
            for ln in klog.read_text(encoding="utf-8", errors="replace").splitlines():
                if "system_hint:" in ln:
                    idx = ln.find("system_hint:")
                    raw_line = ln[idx:].strip()
                    break
    except Exception:
        raw_line = None

    note = {
        "method_notes": [
            "档 2（降级，如实标注）：隔离进程内调用真实启动路径函数 server.setup_kernel_logging(None) + server.log_startup_hint(logger, ExecConfig.from_env())；build_runtime 未 boot。",
            f"env isolations: EUREKA_KERNEL_LOG_PATH={klog} ; EUREKA_SYSTEM_HINT 不设(默认 on) ; 其余 EUREKA_SYSTEM_HINT* 覆盖清除",
            "这是「隔离启动路径调用（真实检测；build_runtime 未 boot）」，不是完整实例 boot。",
            "检测走真实 ctypes/locale 代码路径，非单测 monkeypatch。",
        ],
        "diag": {"kernel_log_exists": klog.is_file()},
    }
    return raw_line, note


def _tail(path: Path, n: int) -> str:
    try:
        data = path.read_text(encoding="utf-8", errors="replace")
        return data[-n:]
    except Exception:
        return ""


def main(argv: list[str]) -> int:
    mode = "boot"
    if "--mode" in argv:
        try:
            mode = argv[argv.index("--mode") + 1]
        except Exception:
            mode = "boot"
    if mode not in ("boot", "bootpath"):
        print(f"unknown mode: {mode}", file=sys.stderr)
        _write_case_verdict("UNDECIDABLE", {"reason": f"unknown_mode:{mode}"})
        return 2

    dead = _now() + _DEADLINE_S
    temp = Path(tempfile.mkdtemp(prefix="f46_p5d_live_"))
    raw_line = None
    note = {}
    try:
        if mode == "boot":
            raw_line, note = _run_boot(temp)
        else:
            raw_line, note = _run_bootpath(temp)
    except Exception as exc:  # noqa: BLE001
        note = {"method_notes": [f"exception: {type(exc).__name__}: {exc}"], "diag": {}}
        raw_line = None
    finally:
        if _now() > dead:
            note.setdefault("method_notes", []).append("DEADLINE_EXCEEDED")
        # 清理本脚本自建的临时目录（只删本进程产物）。
        try:
            shutil.rmtree(temp, ignore_errors=True)
        except Exception:
            pass

    _write_evidence(mode, raw_line, note)

    match = raw_line == _TARGET_LINE
    detail = {"mode": mode, "raw_line": raw_line, "target": _TARGET_LINE, "match": match, "diag": note.get("diag", {})}
    print(f"[f46-p5d] mode={mode} match={match}")
    print(f"[f46-p5d] raw_line={raw_line!r}")
    print(f"[f46-p5d] diag={json.dumps(note.get('diag', {}), ensure_ascii=False)}")

    if match:
        _write_case_verdict("PASS", detail)
        return 0
    # 未命中目标：不能冒充通过。若原始行存在但与本机实测不符 → 仍视为实测记录，
    # 但本叶目标是「本机 Windows+中文产出目标行」，故不命中 = FAIL（如实）。
    _write_case_verdict("FAIL" if raw_line else "UNDECIDABLE", detail)
    return 1 if raw_line else 4


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
