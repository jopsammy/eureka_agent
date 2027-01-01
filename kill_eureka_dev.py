#!/usr/bin/env python3
"""kill_eureka_dev.py

dev 环境一键杀干净 eureka 相关进程（鲁棒 / 幂等 / 精确识别，不按进程名全局误杀；跨平台）。

识别口径（精确，解释器/启动器 + 本仓路径/模块令牌；端口仅辅助）:
  仅解释器/启动器族（python*/node*/electron*/bun*/deno*/esbuild*/cherry*）
  且 cmd/exe 命中本仓 eureka 路径（<ROOT>/modules、<ROOT>/start_dev.py）
  或 ASCII 模块令牌（u0_http_bridge / kernel_guardian / b7_worker / electron-vite ...）。
  cherry 桌面基座按 exe/cmd 含 cherry-studio-v1.9 识别。
  端口: 5173 9333 23333 23334 8770 8779 23336 仅作辅助（owner 仍须为解释器/eureka）。

抑制误杀:
  shell/包装器（cmd / powershell / pwsh / conhost / WindowsTerminal / wsl / bash / zsh / sh / git ...）
  永不作为 seed、也不进入杀集；子树扩展跳过 shell 与受保护进程、不穿越。
  杀法为逐 PID 精确终止（Windows: `taskkill /PID <pid> /F`；POSIX: SIGTERM → SIGKILL，
  不再 /T，避免越过 shell 过滤连带拖杀）。
  测试哨兵排除：cmd 含 pytest / eureka_test_ 者永不作为候选。

实现提示:
  Windows：toolhelp 快照 / CIM 查询 / psutil 回退。
  POSIX（macOS/Linux）：psutil 全量枚举；psutil 缺席回退 `ps -axww -o pid=,ppid=,args=`；
  监听端口 owner 走 psutil.net_connections → lsof 回退。

鲁棒性:
  多轮扫描-杀(guardian 优先)-复核，有界(默认 6 轮 / 总 60s)，应对 guardian 自动重生；
  幂等(无进程时返回 0)。

测试专用安全开关（默认关闭，无副作用）:
  --sandbox-only --sandbox-token <TOKEN>
  仅可能杀 cmd/exe 含该 TOKEN 的进程（逐 PID 复核，缺失即跳过），并强制跳过 graceful_stop，
  逻辑上无法触达无 TOKEN 的 live 共享栈（AGENTS §4.15）。

用法:
  python kill_eureka_dev.py             # 杀干净并复核（graceful 默认关闭）
  python kill_eureka_dev.py --dry-run   # 只列出将杀对象
  python kill_eureka_dev.py --json      # 机器可读结果（含 kill_failures）
  python kill_eureka_dev.py --graceful --max-rounds 8 --timeout-s 90  # opt-in 优雅预清
  python kill_eureka_dev.py --no-graceful   # 兼容占位（=默认，无副作用）
"""

import os
import sys
import json
import time
import argparse
import subprocess
from collections import defaultdict

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

NO_WINDOW = 0x08000000 if os.name == "nt" else 0

EUREKA_PORTS = [5173, 9333, 23333, 23334, 8770, 8779, 23336]

ROOT = os.path.dirname(os.path.abspath(__file__))


def _norm(s):
    return (s or "").lower().replace("/", "\\")


# 本仓路径特征（由 ROOT 派生，随仓移动自适应；ASCII 路径，规避 PowerShell 中文乱码）
_REPO_MODULES = _norm(os.path.join(ROOT, "modules"))
_REPO_START_DEV = _norm(os.path.join(ROOT, "start_dev.py"))

# ASCII 模块令牌（不含中文，规避编码问题；中文模块名已由 _REPO_MODULES 覆盖）
MODULE_TOKENS = [
    "u0_http_bridge",
    "u0_kernel_standalone",
    "u0_bridge_standalone",
    "u0_hsg_standalone",
    "u0_cui",
    "kernel_guardian",
    "bridge_guardian",
    "b7_worker",
    "aep.shard_worker",
    "startup_ui",
    "f34_eureka_guard",
    "electron-vite",
    "homura-s-gun",
    "cherry-studio-v1.9",
]
SUPERVISOR_MARKERS = ["kernel_guardian", "bridge_guardian", "start_dev.py", "u0_kernel_standalone", "u0_http_bridge"]

PROTECT_NAMES = {
    "system", "idle", "registry", "memory compression", "csrss.exe", "wininit.exe",
    "services.exe", "lsass.exe", "winlogon.exe", "explorer.exe", "smss.exe",
    "fontdrvhost.exe", "dwm.exe", "svchost.exe",
    # POSIX（macOS/Linux）系统进程保护
    "launchd", "kernel_task", "windowserver", "loginwindow", "init", "systemd",
    "systemd-user", "sshd", "logind", "opencode",
}

# shell / 包装器：永不作为 seed、也不进入杀集
SHELL_WRAPPERS = {
    "cmd.exe", "powershell.exe", "pwsh.exe", "conhost.exe", "windowsterminal.exe",
    "wt.exe", "openconsole.exe", "wsl.exe", "wslhost.exe", "bash.exe", "git.exe",
    "ssh.exe", "winpty.exe",
    # POSIX shells / launchers（macOS/Linux）
    "sh", "bash", "zsh", "dash", "fish", "ksh", "csh", "tcsh", "sudo", "login",
    "tmux", "screen", "env", "xargs",
}

# 测试哨兵：cmd 含之者永不作为候选（保护正在运行的测试）
EXCLUDE_TOKENS = ["pytest", "eureka_test_"]


def _run(cmd, timeout=20):
    try:
        return subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW, timeout=timeout,
        )
    except Exception:
        return None


def _list_procs_toolhelp():
    """Windows CreateToolhelp32Snapshot：一次快照取回全部 pid/ppid/name（≈15ms，完整父子树）；
    再仅对解释器子集用 psutil 定向取 exe/cmdline（≈3ms）。缺 psutil 则返回 None 走回退。"""
    if os.name != "nt":
        return None
    try:
        import ctypes
        import ctypes.wintypes as w
        import psutil  # type: ignore  # 需要它定向取 exe/cmdline
    except Exception:
        return None

    TH32CS_SNAPPROCESS = 0x00000002
    INVALID = ctypes.c_void_p(-1).value

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", w.DWORD),
            ("cntUsage", w.DWORD),
            ("th32ProcessID", w.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", w.DWORD),
            ("cntThreads", w.DWORD),
            ("th32ParentProcessID", w.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", w.DWORD),
            ("szExeFile", w.WCHAR * 260),
        ]

    try:
        k = ctypes.windll.kernel32
        k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
        k.CreateToolhelp32Snapshot.restype = w.HANDLE
        k.Process32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32FirstW.restype = w.BOOL
        k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32NextW.restype = w.BOOL
        k.CloseHandle.argtypes = [w.HANDLE]

        snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snap or snap == INVALID:
            return None
        procs = {}
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(pe)
        ok = k.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            pid = int(pe.th32ProcessID)
            procs[pid] = {
                "pid": pid, "ppid": int(pe.th32ParentProcessID),
                "name": pe.szExeFile or "", "exe": "", "cmd": "",
            }
            ok = k.Process32NextW(snap, ctypes.byref(pe))
        k.CloseHandle(snap)
    except Exception:
        return None

    # 仅对解释器/启动器子集定向取 exe/cmdline（惰性，避免全量昂贵枚举）
    for pid, p in procs.items():
        if _is_interp(p["name"]):
            try:
                pr = psutil.Process(pid)
                p["exe"] = pr.exe() or ""
                p["cmd"] = " ".join(pr.cmdline() or [])
            except Exception:
                pass
    return procs or None


def _list_procs_cim():
    """单次 WMI/CIM 查询：一次取回 pid/ppid/name/exe/cmdline（含完整父子树）。"""
    ps = ("Get-CimInstance Win32_Process | "
          "Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine | "
          "ConvertTo-Json -Compress")
    cp = _run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=30)
    if not cp or not (cp.stdout or "").strip():
        return None
    try:
        data = json.loads(cp.stdout)
    except Exception:
        return None
    if isinstance(data, dict):
        data = [data]
    procs = {}
    for d in data:
        pid = d.get("ProcessId")
        if pid is None:
            continue
        try:
            pid = int(pid)
        except Exception:
            continue
        procs[pid] = {
            "pid": pid,
            "ppid": int(d.get("ParentProcessId") or 0),
            "name": d.get("Name") or "",
            "exe": d.get("ExecutablePath") or "",
            "cmd": d.get("CommandLine") or "",
        }
    return procs or None


def _list_procs_psutil():
    try:
        import psutil  # type: ignore
        procs = {}
        for pr in psutil.process_iter(["pid", "ppid", "name", "exe", "cmdline"]):
            try:
                info = pr.info
            except Exception:
                continue
            pid = info.get("pid")
            if pid is None:
                continue
            procs[pid] = {
                "pid": pid, "ppid": info.get("ppid") or 0,
                "name": info.get("name") or "", "exe": info.get("exe") or "",
                "cmd": " ".join(info.get("cmdline") or []),
            }
        return procs or None
    except Exception:
        return None


def _list_procs_ps():
    """POSIX 回退（psutil 缺席时）：`ps -axww -o pid=,ppid=,args=` 全量枚举。

    name 取 args 首个 token 的 basename；cmd 为完整 args（含模块令牌/本仓路径）。
    """
    if os.name == "nt":
        return None
    cp = _run(["ps", "-axww", "-o", "pid=,ppid=,args="], timeout=20)
    if not cp or not (cp.stdout or "").strip():
        return None
    procs = {}
    for line in cp.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        try:
            pid = int(parts[0])
            ppid = int(parts[1])
        except Exception:
            continue
        cmd = parts[2]
        first = cmd.split(None, 1)[0]
        name = os.path.basename(first) if first else ""
        exe = first if first.startswith("/") else ""
        procs[pid] = {"pid": pid, "ppid": ppid, "name": name, "exe": exe, "cmd": cmd}
    return procs or None


def list_procs():
    """Windows：toolhelp 快照 → CIM → psutil；POSIX：psutil → ps 回退。"""
    if os.name != "nt":
        procs = _list_procs_psutil()
        if procs:
            return procs
        return _list_procs_ps() or {}
    procs = _list_procs_toolhelp()
    if procs:
        return procs
    procs = _list_procs_cim()
    if procs:
        return procs
    procs = _list_procs_psutil()
    return procs or {}


def port_owners(ports):
    owners = {}
    if os.name != "nt":
        # POSIX：psutil（枚举失败/权限受限 → lsof -F pcn 回退；端口仅作辅助）。
        try:
            import psutil  # type: ignore
            for conn in psutil.net_connections(kind="inet"):
                if conn.status != psutil.CONN_LISTEN or not conn.laddr or not conn.pid:
                    continue
                try:
                    port = int(conn.laddr.port)
                except Exception:
                    continue
                if port in ports:
                    owners.setdefault(int(conn.pid), set()).add(port)
            covered = {p for ps in owners.values() for p in ps}
            if ports and covered >= set(ports):
                return owners
        except Exception:
            pass
        # psutil 缺席/权限受限/只枚举到部分端口 → 并入 lsof 结果补齐
        cp = _run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-F", "pcn"], timeout=20)
        cur_pid = None
        for line in (cp.stdout or "").splitlines() if cp else []:
            if line.startswith("p"):
                try:
                    cur_pid = int(line[1:])
                except Exception:
                    cur_pid = None
            elif line.startswith("n") and cur_pid is not None:
                try:
                    port = int(line.rsplit(":", 1)[1])
                except Exception:
                    continue
                if port in ports:
                    owners.setdefault(cur_pid, set()).add(port)
        return owners
    cp = _run(["netstat", "-ano", "-p", "tcp"], timeout=20)
    for line in (cp.stdout or "").splitlines() if cp else []:
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        if parts[3].upper() != "LISTENING":
            continue
        try:
            port = int(parts[1].rsplit(":", 1)[1])
            pid = int(parts[4])
        except Exception:
            continue
        if port in ports:
            owners.setdefault(pid, set()).add(port)
    return owners


def self_ancestor_pids():
    pids = {os.getpid()}
    try:
        import psutil  # type: ignore
        p = psutil.Process(os.getpid())
        for _ in range(6):
            p = p.parent()
            if p is None:
                break
            pids.add(p.pid)
    except Exception:
        pids.add(os.getppid())
    return pids


def _is_interp(name):
    name = (name or "").lower()
    return (
        name.startswith(("python", "node", "electron", "bun", "deno", "esbuild"))
        or name in ("py.exe", "pyw.exe")
        or "cherry" in name
    )


def _is_shell(name):
    return (name or "").lower() in SHELL_WRAPPERS


def is_excluded(p):
    cmd = _norm(p.get("cmd", ""))
    return any(tok in cmd for tok in EXCLUDE_TOKENS)


def is_eureka(p):
    name = (p["name"] or "").lower()
    if name in PROTECT_NAMES or _is_shell(name):
        return False
    if is_excluded(p):
        return False
    cmd = _norm(p["cmd"])
    exe = _norm(p["exe"])
    if _is_interp(name):
        if any(tok in cmd for tok in MODULE_TOKENS):
            return True
        if _REPO_MODULES and _REPO_MODULES in cmd:
            return True
        if _REPO_MODULES and _REPO_MODULES in exe:
            return True
        if _REPO_START_DEV and _REPO_START_DEV in cmd:
            return True
        return False
    # cherry 桌面基座（electron 应用，exe/路径含 cherry-studio-v1.9）
    if "cherry-studio-v1.9" in exe or "cherry-studio-v1.9" in cmd:
        return True
    return False


def _sandbox_ok(p, token):
    if token is None:
        return True
    t = token.lower()
    return t in _norm(p.get("cmd", "")) or t in _norm(p.get("exe", ""))


def _enrich_cmd(p):
    """按需取单个进程的 exe/cmdline（仅当枚举时未取，如同非解释器后代）。
    仅用于 sandbox TOKEN 复核场景，保持严格 TOKEN 屏障；生产路径无此开销。"""
    if p.get("cmd") or p.get("exe"):
        return
    try:
        import psutil  # type: ignore
        pr = psutil.Process(p["pid"])
        p["exe"] = pr.exe() or ""
        p["cmd"] = " ".join(pr.cmdline() or [])
    except Exception:
        pass


def expand_subtree(seed, procs, self_pids, sb_ok, sandbox_token=None):
    """从 seed 向下扩子树：跳过 shell / 受保护 / 测试哨兵；只纳入 eureka 或解释器子进程。"""
    children = defaultdict(list)
    for pid, p in procs.items():
        children[p["ppid"]].append(pid)
    kill = set(seed)
    stack = list(seed)
    while stack:
        x = stack.pop()
        for c in children.get(x, []):
            if c in kill or c in self_pids or c <= 4:
                continue
            cp = procs.get(c)
            if not cp:
                continue
            if sandbox_token is not None and not (cp.get("cmd") or cp.get("exe")):
                _enrich_cmd(cp)
            if not sb_ok(cp):
                continue
            cn = (cp["name"] or "").lower()
            if cn in PROTECT_NAMES or _is_shell(cn):
                continue
            if is_excluded(cp):
                continue
            # 已确认 eureka seed 的后代：除 shell/受保护/测试哨兵外一律纳入杀集
            # （恢复 /T 等价子树完整性；shell/harness/pytest 仍在上方被跳过且不穿越）
            kill.add(c)
            stack.append(c)
    return kill


def rank(p):
    cmd = (p["cmd"] or "").lower()
    for i, m in enumerate(SUPERVISOR_MARKERS):
        if m in cmd:
            return i
    return 99


def compute_candidates(ports, self_pids, sandbox_token=None):
    """返回 (candidates, owners, procs)。candidates 为将杀对象列表（已含子树、跳过 shell）。"""
    procs = list_procs()
    owners = port_owners(ports)

    def sb_ok(p):
        return _sandbox_ok(p, sandbox_token)

    seeds = {}
    for pid, p in procs.items():
        if pid in self_pids or pid <= 4:
            continue
        if not sb_ok(p):
            continue
        if is_eureka(p):
            seeds[pid] = "eureka"

    # 端口 owner 仅作辅助：仍须为解释器/eureka，且非 shell/受保护/哨兵
    for pid, ps in owners.items():
        if pid in self_pids or pid <= 4:
            continue
        p = procs.get(pid)
        if not p:
            continue
        if sandbox_token is not None and not (p.get("cmd") or p.get("exe")):
            _enrich_cmd(p)
        if not sb_ok(p):
            continue
        name = (p["name"] or "").lower()
        if name in PROTECT_NAMES or _is_shell(name):
            continue
        if is_excluded(p):
            continue
        if pid in seeds:
            continue
        if _is_interp(name) or "cherry" in name or is_eureka(p):
            seeds[pid] = "port:" + ",".join(str(x) for x in sorted(ps))

    expanded = expand_subtree(seeds, procs, self_pids, sb_ok, sandbox_token) if seeds else set()
    matched = dict((pid, "eureka") for pid in seeds)
    for pid in expanded:
        if pid not in matched:
            matched[pid] = "child"

    result = []
    for pid in matched:
        p = procs.get(pid)
        if not p:
            continue
        result.append({
            "pid": pid, "ppid": p["ppid"], "name": p["name"],
            "ports": sorted(owners.get(pid, set())) or None,
            "reason": matched[pid], "cmd": (p["cmd"] or "")[:160],
        })
    result.sort(key=lambda r: (rank({"cmd": r["cmd"]}), r["pid"]))
    return result, owners, procs


def _pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        import psutil  # type: ignore
    except ImportError:
        psutil = None
    if psutil is not None:
        try:
            pr = psutil.Process(pid)
            return bool(pr.is_running() and pr.status() != psutil.STATUS_ZOMBIE)
        except Exception as exc:  # noqa: BLE001 —— NoSuchProcess/ZombieProcess → 死
            if type(exc).__name__ in ("NoSuchProcess", "ZombieProcess"):
                return False
            # AccessDenied 等不可查 → 回退 os.kill(0)
    if os.name == "nt":
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except Exception:
        return False


def _kill_pid_posix(pid):
    """POSIX 逐 PID：SIGTERM → 有界等待 → 仍存活者 SIGKILL。"""
    import signal as _signal
    res = {"pid": pid, "taskkill_rc": None, "taskkill_stderr": "", "fallback": None}
    if pid <= 0 or pid == os.getpid():
        res["fallback"] = "skip_self"
        res["success"] = False
        return res
    # 幂等：候选来自快照；父进程被终止后 Electron helper 等子进程可能已随之退出，
    # 此时“目标已不存在”属成功（已干净），不是杀失败。
    if not _pid_alive(pid):
        res["fallback"] = "already_gone"
        res["success"] = True
        return res
    sent = []
    try:
        os.kill(pid, _signal.SIGTERM)
        sent.append("SIGTERM")
        res["fallback"] = "SIGTERM"
    except ProcessLookupError:
        res["fallback"] = "already_gone"
        res["success"] = True
        return res
    except OSError as exc:
        res["taskkill_stderr"] = f"SIGTERM failed: {type(exc).__name__}: {exc}"[:300]
    deadline = time.time() + 2.0
    while time.time() < deadline:
        if not _pid_alive(pid):
            res["success"] = True
            return res
        time.sleep(0.05)
    if _pid_alive(pid):
        try:
            os.kill(pid, _signal.SIGKILL)
            sent.append("SIGKILL")
        except ProcessLookupError:
            pass
        except OSError as exc:
            res["taskkill_stderr"] = (res["taskkill_stderr"] + f" SIGKILL failed: {type(exc).__name__}").strip()[:300]
        res["fallback"] = "+".join(sent) if sent else None
        deadline = time.time() + 1.0
        while time.time() < deadline:
            if not _pid_alive(pid):
                break
            time.sleep(0.05)
    res["success"] = not _pid_alive(pid)
    return res


def kill_pid(pid):
    """逐 PID 精确杀（不带 /T）。Windows：taskkill → psutil 回退；POSIX：SIGTERM → SIGKILL。
    返回 {pid, taskkill_rc, taskkill_stderr, fallback, success}——绝不静默吞掉失败。"""
    if os.name != "nt":
        return _kill_pid_posix(pid)
    res = {"pid": pid, "taskkill_rc": None, "taskkill_stderr": "", "fallback": None}
    cp = _run(["taskkill", "/PID", str(pid), "/F"], timeout=15)
    if cp is not None:
        res["taskkill_rc"] = cp.returncode
        err = ((cp.stderr or "") + " " + (cp.stdout or "")).strip()
        res["taskkill_stderr"] = err[:300]
        if cp.returncode == 0:
            res["success"] = True
            return res
    # 回退：psutil kill → terminate
    try:
        import psutil  # type: ignore
        pr = psutil.Process(pid)
        try:
            pr.kill()
            res["fallback"] = "psutil.kill"
        except Exception:
            pr.terminate()
            res["fallback"] = "psutil.terminate"
        try:
            pr.wait(timeout=2)
        except Exception:
            pass
    except Exception as exc:
        res["fallback"] = "psutil_failed:" + type(exc).__name__
    res["success"] = not _pid_alive(pid)
    return res


def _poll_gone(pids, cap_s=1.6, step_s=0.06, deadline=None):
    """有界小步轮询：直到本批 PID 全部消失或达 cap_s / 整体 deadline（捕获 teardown/guardian 重生，不无限等）。"""
    pids = list(pids)
    if not pids:
        return
    end = time.time() + cap_s
    if deadline is not None:
        end = min(end, deadline)
    while time.time() < end:
        if not any(_pid_alive(p) for p in pids):
            return
        time.sleep(step_s)


def graceful_stop():
    sd = os.path.join(ROOT, "start_dev.py")
    if not os.path.exists(sd):
        return
    try:
        py = sys.executable or "python"
        subprocess.run([py, sd, "--stop", "--json"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace",
                       creationflags=NO_WINDOW, timeout=25)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(description="dev 一键杀干净 eureka 相关进程（鲁棒/幂等/精确识别）")
    ap.add_argument("--dry-run", action="store_true", help="只列出将杀对象，不执行")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    ap.add_argument("--graceful", action="store_true",
                    help="opt-in：先调用 start_dev.py --stop 优雅预清（较慢；默认关闭）")
    ap.add_argument("--no-graceful", action="store_true",
                    help="兼容占位：显式跳过 graceful（等同默认，无副作用）")
    ap.add_argument("--no-pause", action="store_true", help="兼容占位，无副作用")
    ap.add_argument("--max-rounds", type=int, default=6, help="最大扫描-杀循环轮数（默认 6）")
    ap.add_argument("--timeout-s", type=float, default=60.0, help="整体期限秒（默认 60）")
    ap.add_argument("--sandbox-only", action="store_true",
                    help="测试专用：只杀含 --sandbox-token 的进程（跳过 graceful）")
    ap.add_argument("--sandbox-token", default=None,
                    help="测试专用 TOKEN（与 --sandbox-only 配合；给 TOKEN 即自动启用 sandbox）")
    args = ap.parse_args()

    # 安全归一：给 TOKEN 即自动进入 sandbox；sandbox 无 TOKEN 则拒绝
    if args.sandbox_token and not args.sandbox_only:
        args.sandbox_only = True
    if args.sandbox_only and not args.sandbox_token:
        msg = "--sandbox-only 需要 --sandbox-token <TOKEN>"
        print(json.dumps({"ok": False, "reason": msg}, ensure_ascii=False) if args.json else "[ERROR] " + msg)
        return 2

    sandbox_token = args.sandbox_token if args.sandbox_only else None

    self_pids = self_ancestor_pids()
    started = time.time()
    rounds_log = []

    # A：graceful 默认关闭、opt-in；dry-run / sandbox 永不触发
    run_graceful = bool(args.graceful and not args.no_graceful
                        and not args.sandbox_only and not args.dry_run)
    if run_graceful:
        graceful_stop()

    initial, initial_owners, initial_procs = compute_candidates(EUREKA_PORTS, self_pids, sandbox_token)

    if args.dry_run:
        report = {
            "ok": True, "dry_run": True, "sandbox_only": bool(args.sandbox_only),
            "would_kill": initial, "ports": EUREKA_PORTS,
            "listening": sorted(initial_owners.keys()),
            "elapsed_s": round(time.time() - started, 3),
        }
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"[dry-run] 端口 {EUREKA_PORTS}")
            if not initial:
                print("[dry-run] 无匹配的 eureka 进程（已干净）")
            for r in initial:
                pr = (" ports=" + ",".join(map(str, r["ports"]))) if r["ports"] else ""
                print(f"  would kill pid={r['pid']} {r['name']}{pr} [{r['reason']}] {r['cmd']}")
        return 0

    if not initial:
        report = {
            "ok": True, "initial_count": 0, "rounds": [], "remaining_procs": [],
            "graceful": run_graceful, "kill_failures": [],
            "listening_ports": sorted(initial_owners.keys()),
            "elapsed_s": round(time.time() - started, 3),
        }
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"[完成] 已干净：无 eureka 进程（无需清理）。"
                  f"（非 eureka 监听端口: {report['listening_ports'] or '无'}）")
        return 0

    max_rounds = max(1, args.max_rounds)
    kill_log = {}  # pid -> 最后一轮 kill 结果
    overall_deadline = started + args.timeout_s
    for rd in range(1, max_rounds + 1):
        cand, owners, procs = compute_candidates(EUREKA_PORTS, self_pids, sandbox_token)
        if not cand:
            rounds_log.append({"round": rd, "killed": [], "remaining": 0})
            break
        killed = []
        attempted = []
        for r in cand:
            pid = r["pid"]
            # sandbox 硬复核：逐 PID 复核 TOKEN，缺失即跳过（逻辑上无法触碰 live 栈）
            if sandbox_token is not None:
                p = procs.get(pid)
                if p is not None and not (p.get("cmd") or p.get("exe")):
                    _enrich_cmd(p)
                if not p or not _sandbox_ok(p, sandbox_token):
                    continue
            res = kill_pid(pid)
            kill_log[pid] = res
            attempted.append(pid)
            if res["success"]:
                killed.append({"pid": pid, "name": r["name"], "ports": r["ports"], "reason": r["reason"]})
        failed_now = [p for p in attempted if not kill_log.get(p, {}).get("success")]
        rounds_log.append({"round": rd, "killed": killed, "remaining": len(cand),
                           "attempted": len(attempted), "failed": failed_now})
        if not args.json:
            print(f"[round {rd}] 尝试 {len(attempted)}，杀 {len(killed)}，失败 {len(failed_now)}")
            for k in killed:
                pr = (" ports=" + ",".join(map(str, k["ports"]))) if k["ports"] else ""
                print(f"  kill pid={k['pid']} {k['name']}{pr}")
            for pid in failed_now:
                fr = kill_log[pid]
                print(f"  [杀失败] pid={pid} taskkill_rc={fr.get('taskkill_rc')} "
                      f"fallback={fr.get('fallback')} err={fr.get('taskkill_stderr', '')[:120]}")
        # C：有界小步轮询（捕获 teardown / guardian 重生），不无限等
        _poll_gone(attempted, cap_s=1.6, step_s=0.06, deadline=overall_deadline)
        if time.time() > overall_deadline:
            break

    final, final_owners, _ = compute_candidates(EUREKA_PORTS, self_pids, sandbox_token)
    listening = sorted(final_owners.keys())
    cleaned = not final
    # D：每个残留附上「上轮 taskkill 结果 / 回退结果」，使“为何没杀掉”可见（绝不静默）
    for r in final:
        lk = kill_log.get(r["pid"])
        if lk:
            r["last_kill"] = {k: lk.get(k) for k in ("taskkill_rc", "taskkill_stderr", "fallback", "success")}
    kill_failures = [
        {"pid": pid, "taskkill_rc": res.get("taskkill_rc"),
         "taskkill_stderr": res.get("taskkill_stderr"), "fallback": res.get("fallback")}
        for pid, res in kill_log.items() if not res.get("success")
    ]
    report = {
        "ok": cleaned,
        "sandbox_only": bool(args.sandbox_only),
        "graceful": bool(run_graceful),
        "initial_count": len(initial),
        "rounds": rounds_log,
        "kill_failures": kill_failures,
        "remaining_procs": final,
        "listening_ports": listening,
        "elapsed_s": round(time.time() - started, 3),
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        if cleaned:
            print(f"\n[完成] 已杀干净：无残留 eureka 进程。"
                  f"（非 eureka 监听端口: {listening or '无'}；耗时 {report['elapsed_s']}s；graceful={run_graceful}）")
        else:
            print("\n[注意] 未完全清理干净：")
            if kill_failures:
                print(f"  杀失败 {len(kill_failures)} 个（taskkill rc!=0 且回退仍活）：")
                for f in kill_failures:
                    print(f"    pid={f['pid']} rc={f['taskkill_rc']} fallback={f['fallback']} "
                          f"err={str(f['taskkill_stderr'])[:120]}")
            for r in final:
                lk = r.get("last_kill", {})
                print(f"  残留 pid={r['pid']} {r['name']} [{r['reason']}] last_kill={lk} {r['cmd']}")
    return 0 if cleaned else 2


if __name__ == "__main__":
    sys.exit(main())
