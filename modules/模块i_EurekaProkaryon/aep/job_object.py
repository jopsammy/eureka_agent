"""Windows Job Object 封装：`KILL_ON_JOB_CLOSE` —— 持句柄的父进程死亡即杀子进程。

用途（AEP shard 孤儿根治）：核进程创建**一个** job 句柄并持有；每个 shard 子进程
spawn 后 `AssignProcessToJobObject` 到该 job。核被强杀 / 崩溃（无优雅路径）时，
OS 关闭核持有的 job 句柄 → 触发 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` → job 内
shard 全部随死。这是**根因修复**，`pool.shutdown()` 仍保留为优雅路径。

设计约束（与组级契约一致）：
- 任一 ctypes 调用失败都**不向上抛**：返回 `None` / `False` 并由调用方记录。
  spawn 不得因 job 失败而中断（fail-open spawn + fail-closed 计数）。
- Windows：Win32 Job Object（`KILL_ON_JOB_CLOSE`），原设计。
- POSIX（Linux/macOS，2026-12-29 补；同日 review #43 修正口径）：**不是** OS 级等价物——
  只是「显式 `close_job` 时对登记 PID 的 best-effort 兜底」：
  - `create_kill_on_close_job()` 返回 `_PosixJobHandle`（内存 set，记录 assign 的 pid）；
  - `assign_process(job, proc)` 只把 pid 记入集合（**不**设进程组——`pool.py` 的 Popen 没有
    `preexec_fn`/`start_new_session`，原注释「setpgrp 已等同」不属实，已删）；
  - `close_job(job)`：对登记集合中仍存活的 PID 逐发 `SIGTERM` → 短暂等待 → `SIGKILL`。
  - **覆盖边界（如实）**：核被 SIGKILL/崩溃时 `close_job` 根本不执行（恰是 Job Object
    要解决的根因）；只杀登记的直接 shard pid，不覆盖孙进程。
  - `is_supported()` 在 POSIX 返回 **False**（保留 Windows-only 语义，避免调用方误以为有
    OS 级兜底）；需要判断有无 POSIX 兜底请用 `has_posix_fallback()`（True）。
- job 句柄默认**不可继承**（`CreateJobObjectW` 的 `lpJobAttributes=NULL`）：
  子进程不会持有 job 句柄，避免「父死但子持句柄 → job 不关 → 不杀」的循环。

Job 嵌套：核若已在某 job 内，其子进程继承该祖先 job。Windows 8+ 支持**嵌套 job**，
`AssignProcessToJobObject` 正常成功（把子进程纳入本 job 形成嵌套）。若仍返回
`ERROR_ACCESS_DENIED`（旧系统 / 祖先 job 禁止），本模块的降级策略是：
1. 对**本 job** 追加 `JOB_OBJECT_LIMIT_BREAKAWAY_OK` 后重试 assign 一次；
2. 仍失败 → 返回 `False`，由 pool 记 `job_assign_failures`，spawn 继续（降级）。
   **不**在 Popen 上加 `CREATE_BREAKAWAY_FROM_JOB`：若祖先 job 不允许 breakaway，
   该 creationflag 会让 CreateProcess 失败，从而把「缺保护」升级成「起不来」——
   违背 fail-open spawn 约束。
"""

from __future__ import annotations

import logging
import os

_LOG = logging.getLogger("eureka.aep.job_object")
if not _LOG.handlers:
    _LOG.addHandler(logging.NullHandler())

_ENABLED = os.name == "nt"
_POSIX = not _ENABLED

# --- Win32 常量 -------------------------------------------------------------
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JOB_OBJECT_LIMIT_BREAKAWAY_OK = 0x00000800
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
ERROR_ACCESS_DENIED = 5
# 供调用方 / 文档参考；本模块默认不注入该 creationflag（见模块 docstring）。
CREATE_BREAKAWAY_FROM_JOB = 0x01000000

# 赋予 AssignProcessToJobObject 所需的进程访问权（MSDN：SET_QUOTA + TERMINATE）。
_PROCESS_SET_QUOTA = 0x0100
_PROCESS_TERMINATE = 0x0001


if _ENABLED:  # pragma: no cover - Windows-only, exercised via subprocess helper
    import ctypes
    from ctypes import wintypes

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", wintypes.LARGE_INTEGER),
            ("PerJobUserTimeLimit", wintypes.LARGE_INTEGER),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_ulonglong),
            ("WriteOperationCount", ctypes.c_ulonglong),
            ("OtherOperationCount", ctypes.c_ulonglong),
            ("ReadTransferCount", ctypes.c_ulonglong),
            ("WriteTransferCount", ctypes.c_ulonglong),
            ("OtherTransferCount", ctypes.c_ulonglong),
        ]

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    def _kernel32():
        return ctypes.WinDLL("kernel32", use_last_error=True)

    def _set_limit_flags(kernel32, handle, *, flags: int) -> tuple[bool, int]:
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = flags
        kernel32.SetInformationJobObject.argtypes = [
            wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
        ]
        kernel32.SetInformationJobObject.restype = wintypes.BOOL
        ok = kernel32.SetInformationJobObject(
            handle,
            JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            ctypes.byref(info),
            ctypes.sizeof(info),
        )
        return bool(ok), (0 if ok else ctypes.get_last_error())

    def _create_job(flags: int):
        """返回 (raw_handle, err)；失败 handle 为 None。"""
        kernel32 = _kernel32()
        kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        handle = kernel32.CreateJobObjectW(None, None)
        if not handle:
            return None, ctypes.get_last_error()
        ok, err = _set_limit_flags(kernel32, handle, flags=flags)
        if not ok:
            kernel32.CloseHandle(handle)
            return None, err
        return handle, 0

    def _assign_raw(handle, pid: int) -> tuple[bool, int]:
        kernel32 = _kernel32()
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        hproc = kernel32.OpenProcess(
            _PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, int(pid)
        )
        if not hproc:
            return False, ctypes.get_last_error()
        try:
            kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
            kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
            ok = kernel32.AssignProcessToJobObject(handle, hproc)
            return bool(ok), (0 if ok else ctypes.get_last_error())
        finally:
            kernel32.CloseHandle(hproc)

    def _close_raw(handle) -> None:
        try:
            _kernel32().CloseHandle(handle)
        except Exception:  # noqa: BLE001 - 关句柄失败不得上抛
            pass


class JobHandle:
    """已创建的 job 句柄包装（仅 Windows；非 Windows 不会产生实例）。"""

    __slots__ = ("_handle", "breakaway", "last_error")

    def __init__(self, handle, *, breakaway: bool = False) -> None:
        self._handle = handle
        self.breakaway = bool(breakaway)
        self.last_error = 0

    @property
    def raw(self):
        return self._handle

    def __bool__(self) -> bool:
        return self._handle is not None


class _PosixJobHandle:
    """POSIX 等价 job 句柄：记录已 assign 的 pid 集合；close 时逐 PID TERM→KILL。"""

    __slots__ = ("_pids", "breakaway", "last_error")

    def __init__(self) -> None:
        self._pids: set[int] = set()
        self.breakaway = False
        self.last_error = 0

    @property
    def raw(self):
        return self._pids

    def __bool__(self) -> bool:
        return True


def is_supported() -> bool:
    """当前平台是否支持本模块的 job 语义（OS 级）：仅 Windows。POSIX 见 `has_posix_fallback()`。"""
    return _ENABLED


def has_posix_fallback() -> bool:
    """POSIX 上是否有 best-effort 的显式 close_job 兜底（非 OS 级；见模块 docstring 的覆盖边界）。"""
    return _POSIX


def create_kill_on_close_job():
    """创建 `KILL_ON_JOB_CLOSE` job。Windows 返回 `JobHandle`；POSIX 返回 `_PosixJobHandle`（等价物）。"""
    if _POSIX:
        return _PosixJobHandle()
    if not _ENABLED:
        return None
    try:
        handle, err = _create_job(JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        if handle is None:
            _LOG.warning("create_kill_on_close_job failed err=%s", err)
            return None
        return JobHandle(handle)
    except Exception as exc:  # noqa: BLE001 - 任何 ctypes 异常都降级
        _LOG.warning("create_kill_on_close_job exception: %r", exc)
        return None


def _coerce_pid(target) -> int | None:
    if target is None:
        return None
    if isinstance(target, int):
        return target
    pid = getattr(target, "pid", None)
    if pid is None:
        return None
    try:
        return int(pid)
    except (TypeError, ValueError):
        return None


def assign_process(job, target) -> bool:
    """把子进程纳入 job。`target` 可为 pid(int) 或带 `.pid` 的对象（Popen）。

    成功返回 True；失败 / 非 Windows / 无 job 返回 False（不抛）。失败时
    `job.last_error` 记录 Win32 错误码供调用方记录降级。
    """
    if _POSIX:
        if job is None:
            return False
        pid = _coerce_pid(target)
        if pid is None or pid <= 0:
            return False
        try:
            job.raw.add(int(pid))  # type: ignore[union-attr]
            return True
        except Exception:  # noqa: BLE001 - 降级不抛
            return False
    if not _ENABLED or job is None:
        return False
    pid = _coerce_pid(target)
    if pid is None or pid <= 0:
        return False
    handle = getattr(job, "raw", job)
    if handle is None:
        return False
    try:
        ok, err = _assign_raw(handle, pid)
        if ok:
            return True
        # 嵌套 job 降级：本 job 追加 BREAKAWAY_OK 后重试一次（best-effort）。
        if err == ERROR_ACCESS_DENIED and hasattr(job, "breakaway"):
            ok2, err2 = _set_limit_flags(
                _kernel32(), handle,
                flags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK,
            )
            if ok2:
                ok3, err3 = _assign_raw(handle, pid)
                if ok3:
                    job.breakaway = True
                    return True
                err = err3
            else:
                err = err2
        try:
            job.last_error = int(err)
        except Exception:  # noqa: BLE001
            pass
        _LOG.warning("assign_process pid=%s failed err=%s", pid, err)
        return False
    except Exception as exc:  # noqa: BLE001 - 降级不抛
        _LOG.warning("assign_process pid=%s exception: %r", pid, exc)
        return False


def close_job(job) -> None:
    """关闭 job 句柄。关闭会触发 KILL_ON_JOB_CLOSE（杀 job 内仍存活进程）。

    幂等：重复调用 / None / 非 Windows 均安全。调用方应在**确实不再复用**
    pool 时（优雅 shutdown 末尾）调用，避免误杀仍在服务中的 shard。
    """
    if _POSIX:
        if job is None:
            return
        pids = getattr(job, "_pids", None)
        if not pids:
            return
        import signal
        import time as _time

        targets = sorted(int(x) for x in pids)
        for pid in targets:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
        deadline = _time.time() + 1.0
        while _time.time() < deadline:
            alive = []
            for pid in targets:
                try:
                    os.kill(pid, 0)
                    alive.append(pid)
                except OSError:
                    pass
            if not alive:
                break
            _time.sleep(0.05)
        for pid in targets:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        try:
            pids.clear()
        except Exception:  # noqa: BLE001
            pass
        return
    if not _ENABLED or job is None:
        return
    handle = getattr(job, "raw", job)
    if handle is None:
        return
    try:
        _close_raw(handle)
    finally:
        try:
            job._handle = None
        except Exception:  # noqa: BLE001
            pass
