# -*- coding: utf-8 -*-
"""桥进程守护（E17 / T9-H·H.2 落地批，2026-09-28）——start_dev.py 的桥 spawn 配套模块。

设计档（冻结）：.trae/documents/f13-infra-sweep/evidence/T9H/h1_recon.md §2.2
变更档：.trae/documents/20260928_模块0_E17桥守护与并发韧性.md

职责（对齐 E17 判据①②④）：
1. 桥 stdout/stderr 合流落盘 runtime/bridge_stderr.log（append；>5MB 改名
   .old 单备份轮转）——D1（崩溃 traceback 进 DEVNULL 丢失）闭合。
2. guardian 线程：poll 桥退出 → 退出码+归因锚采集（stderr 末 200 行 + bridge.log
   末 100 行 → 事件文件）→ 退避重启 min(BASE*2^n, MAX)（F7 D-1 watcher 同构，
   clocks.ts:77-88）→ 15s 探活窗口（必须 http_ok(/healthz)，非 port_listening
   ——A5 钉死）→ 连续 5 次 respawn 失败 QUIESCED 熔断（显式 ERROR，非静默）→
   稳定 300s 后 consec_fail 清零；EUREKA_BRIDGE_GUARDIAN=0 人工禁用口——D2 闭合。
3. 停机语义：request_stop() 置 stopping 后不再 respawn；daemon 线程随宿主退出。

测试（通道 A，tests/test_bridge_guardian.py，A1~A5）：sleep_fn/now_fn/spawn_fn/
health_fn 全注入（手法4 可控时钟前提），常量模块级可注入。
"""
from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))

# 单点定义（W3 收尾）：阈值 / 事件落点只从 guardian_config 取（bridge_guardian 位于工程根，
# 先把模块 0 目录加入 sys.path，再按双通道范式导入）。
try:
    from . import guardian_config as _gc
except ImportError:  # 以顶层模块 / 脚本方式导入时的兜底
    _CFG_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")
    if _CFG_DIR not in sys.path:
        sys.path.insert(0, _CFG_DIR)
    import guardian_config as _gc  # type: ignore

# F2（2026-11-23）：事件日志有界轮转——复用模块 0 的 u0_log_rotation helper
# （与 bridge.log 同构：`.1..N` 让位 + 溢出归档）。导入范式同 guardian_config。
try:
    from . import u0_log_rotation as _log_rotation
except ImportError:  # 以顶层模块 / 脚本方式导入时的兜底
    _CFG_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")
    if _CFG_DIR not in sys.path:
        sys.path.insert(0, _CFG_DIR)
    import u0_log_rotation as _log_rotation  # type: ignore

# F21 R9-2β G2（2026-10-07，变更档 20261007_模块0_R9拉起黑框与桥就绪屏障.md）：
# 桥 spawn 无窗——从无控制台父进程（opencode agent 宿主）拉起时，python.exe 会
# 每次创建新控制台窗口（黑框）。与 start_dev.py 2026-09-26 弹窗风暴修复同款常量。
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

# ---- 常量（模块级可注入；标定依据 h1_recon.md §3） ------------------------------
# 退避 BASE=1s/MAX=30s/熔断=5：与 F7 D-1 watcher 同构（clocks.ts:77-88 实证形态）；
# 退避无对应单点键（属重起工艺参数，非看护判死阈值），保持就地定义。
BASE_BACKOFF_S = 1.0
MAX_BACKOFF_S = 30.0
QUIESCE_THRESHOLD = _gc.GUARDIAN_THRESHOLDS["bridge"]["quiesce_threshold"]  # 连续 respawn 失败 → 熔断
# W_probe_alive=15s = 退避 1s + 桥冷启动 <3s + blackbox pulse 0.5s + spawn ~1s
#                    ≈ 5s 底噪 ×3 安全系数（h1_recon §3 算式）
PROBE_WINDOW_S = 15.0
STABLE_S = 300.0              # respawn_ok 后稳定运行 300s → consec_fail 清零
POLL_INTERVAL_S = 0.5         # wait 轮询 / 探活轮询间隔（假时钟下由 sleep_fn 推进）
_WAIT_STEP_S = 0.05           # proc.wait 小步（真实时间；stopping 检测延迟上限）
STDERR_ROTATE_BYTES = 5 * 1024 * 1024
STDERR_BACKUP_COUNT = 3       # F3：stderr 多代备份 `.old.1..N`（默认 3，env 可覆盖）
STDERR_TAIL_LINES = 200       # 归因锚：stderr 末 200 行（h1_recon §2.2(3)）
BRIDGE_LOG_TAIL_LINES = 100   # 归因锚：bridge.log 末 100 行

# F2/F3/F4 有界轮转参数（env 可覆盖；缺省 = 新默认）。缺 env 不报错（向后兼容）。
_EVENTS_MAX_DEFAULT = 8 * 1024 * 1024   # F2：事件日志 8 MiB
_EVENTS_BACKUP_DEFAULT = 5              # F2：事件日志 5 代
_STDERR_BACKUP_DEFAULT = STDERR_BACKUP_COUNT
_EVENTS_MAX_ENV = 'EUREKA_BRIDGE_LOG_MAX_BYTES'
_BACKUP_ENV = 'EUREKA_BRIDGE_LOG_BACKUP_COUNT'


def _env_int(name, default):
    """读整数 env（缺失/空/非法 → 默认值；缺 env 绝不报错）。"""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == '':
        return int(default)
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return int(default)


def _events_policy():
    """事件日志轮转策略（每次调用读 env，便于运行期/测试覆盖）。"""
    return _log_rotation.RotationPolicy(
        max_bytes=max(1, _env_int(_EVENTS_MAX_ENV, _EVENTS_MAX_DEFAULT)),
        backup_count=max(0, _env_int(_BACKUP_ENV, _EVENTS_BACKUP_DEFAULT)))


def _stderr_max_bytes():
    return max(1, _env_int(_EVENTS_MAX_ENV, STDERR_ROTATE_BYTES))


def _stderr_backup_count():
    return max(1, _env_int(_BACKUP_ENV, _STDERR_BACKUP_DEFAULT))


def _append_event_line(path, line):
    """F2：事件行有界写入（复用 u0_log_rotation：`.1..N` 轮转 + 溢出归档）。"""
    _log_rotation.append_line(path, line, _events_policy())

# E59（F14d/SB8·L1）：守护落点 env 化——多实例各写各自 stderr/事件/桥日志，避免互覆。
STDERR_PATH = os.environ.get(
    'EUREKA_BRIDGE_STDERR_PATH') or os.path.join(ROOT, 'runtime', 'bridge_stderr.log')
EVENTS_PATH = os.environ.get(
    'EUREKA_BRIDGE_GUARDIAN_EVENTS') or _gc.bridge_paths()['events']
_BRIDGE_LOG_DIR_ENV = os.environ.get('EUREKA_BRIDGE_LOG_DIR')
BRIDGE_LOG_PATH = (
    os.path.join(_BRIDGE_LOG_DIR_ENV, 'bridge.log') if _BRIDGE_LOG_DIR_ENV
    else os.path.join(ROOT, 'modules', '模块0_核适配层', 'data', 'logs', 'bridge.log'))


def classify_exit_code(code):
    """退出码分类：Windows C 层崩溃（0xC0000xxx）与 Python 异常（1）区分记录（U1）。"""
    if code is None:
        return 'unknown'
    if code == 0:
        return 'normal'
    if code == 1:
        return 'python_exception'
    u = code & 0xFFFFFFFF
    if 0xC0000000 <= u <= 0xC0000000 + 0xFFFF:   # 0xC0000409/0xC00000FD 等
        return 'c_crash'
    if code < 0:
        return 'signal'
    return 'other'


def tail_lines(path, n):
    """读文件末 n 行——归因锚绝不因采集失败而丢死亡事件（容忍不存在/读失败）。"""
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            return f.readlines()[-n:]
    except OSError:
        return []


def rotate_if_needed(path, max_bytes=STDERR_ROTATE_BYTES):
    """>max_bytes → 改名 path.old（os.replace 原子覆盖旧备份，单备份零新依赖）。"""
    try:
        if os.path.exists(path) and os.path.getsize(path) > max_bytes:
            os.replace(path, path + '.old')
    except OSError:
        pass


# ---- E6（F14d/SB8·F-1 批4）：与桥 sidecar 对账 -----------------------------------
def read_sidecar(path):
    """读桥 sidecar；缺席/损坏/非对象 → None（不伪造）。"""
    if not path:
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def remove_sidecar(path):
    """清理陈旧 sidecar（桥死亡到 respawn 窗口内防消费方读旧 pid/口的 ready:true 件）。"""
    if not path:
        return False
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


# ---- F3（2026-11-23）：stderr 写入路径内的多代轮转 ------------------------------
def _normalize_legacy_old(path):
    """兼容既有单层 `.old`：首次迁移为 `.old.1`（`.old.1` 已存在则不覆盖）。"""
    legacy = path + '.old'
    first = path + '.old.1'
    try:
        if os.path.exists(legacy) and not os.path.exists(first):
            os.replace(legacy, first)
    except OSError:
        pass


def _rotate_stderr_generations(path, backup_count):
    """保留 N 代 `.old.1..N` 的轮转：最新一代 = `.old.1`，`.old.N` 为最旧（被顶替）。

    顺序：先迁移既有 `.old` → `.old.1`，再把 `.old.{i}` 上移一位腾出 `.old.1`，
    最后把活动文件移到 `.old.1`。有界（N 代），不归档（与 stderr 契约一致）。
    """
    try:
        if not os.path.exists(path):
            return
        n = max(1, int(backup_count))
        _normalize_legacy_old(path)
        for i in range(n, 1, -1):
            src = '%s.old.%d' % (path, i - 1)
            dst = '%s.old.%d' % (path, i)
            if os.path.exists(src):
                os.replace(src, dst)
        os.replace(path, path + '.old.1')
    except OSError:
        pass


def _append_rotating_bytes(path, data, max_bytes, backup_count):
    """写入路径内按需轮转：写前按当前大小判定，超阈即轮转（`.old.1..N`）再追加。

    单次数据超过阈值时切片写入（每片不超过阈值），确保活动文件有界。
    """
    if not data:
        return
    max_bytes = max(1, int(max_bytes))
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    view = memoryview(data)
    while len(view):
        size = os.path.getsize(path) if os.path.isfile(path) else 0
        if size > 0 and size + len(view) > max_bytes:
            _rotate_stderr_generations(path, backup_count)
            size = 0
        room = max_bytes - size
        if room <= 0:
            _rotate_stderr_generations(path, backup_count)
            room = max_bytes
        chunk = bytes(view[:room])
        with open(path, 'ab') as fh:
            fh.write(chunk)
        view = view[room:]


class _StderrRotatingPump(threading.Thread):
    """把子进程 stdout/stderr（合流管道）按需轮转写入文件。

    Windows 无法 rename 一个被打开的活动文件（子进程持有继承句柄），故旧实现只能在
    spawn 前判一次轮转，运行期直写、无界增长。改为父进程泵 + 逐批
    open/append/close：每批写前按大小判定并轮转（`.old.1..N`），实现写入路径内
    按需轮转，且不持有长期句柄（rename 安全）。
    """

    def __init__(self, stream, path, max_bytes, backup_count):
        super().__init__(daemon=True, name='eureka-bridge-stderr-pump')
        self._stream = stream
        self._path = path
        self._max_bytes = max(1, int(max_bytes))
        self._backup_count = max(1, int(backup_count))

    def run(self):
        try:
            while True:
                chunk = self._stream.read(65536)
                if not chunk:
                    break
                try:
                    _append_rotating_bytes(self._path, chunk,
                                           self._max_bytes, self._backup_count)
                except OSError:
                    pass
        except (OSError, ValueError):
            pass
        finally:
            try:
                self._stream.close()
            except OSError:
                pass


def make_spawn_fn(cmd, cwd, env=None, stderr_path=None,
                  rotate_max_bytes=None, rotate_backup_count=None):
    """生产/测试共用的桥 spawn 构造器（stdout/stderr 合流落盘）。

    两种模式：
    - **生产缺省**（`rotate_max_bytes is None`）：父进程泵 + 写入路径内按需轮转
      （`.old.1..N`，N 默认 3；阈值默认 5 MiB；均可用 env 覆盖）。修复 F3 的
      「仅 spawn 时判轮转 / 运行期无界」缺陷。
    - **兼容既有显式 `rotate_max_bytes` 调用**（测试，未给 `rotate_backup_count`）：
      保留旧语义（spawn 前单层 `.old` 轮转 + 文件句柄直写），不改变既有契约。

    stdout 与 stderr 合流写同一文件——traceback 与 print 同源不分裂
    （h1_recon §2.2(1)）。
    """
    stderr_path = stderr_path or STDERR_PATH

    def _legacy_spawn():
        rotate_if_needed(stderr_path, rotate_max_bytes)
        f = open(stderr_path, 'a', encoding='utf-8')
        try:
            return subprocess.Popen(
                cmd, cwd=cwd, env=env,
                stdin=subprocess.DEVNULL,   # U-4b 乙+：桥不读 stdin——不得继承父 stdin
                stdout=f, stderr=subprocess.STDOUT,
                creationflags=_NO_WINDOW)   # G2：无窗（防 agent 宿主拉起时黑框）
        finally:
            f.close()

    def _rotating_spawn():
        max_bytes = (_stderr_max_bytes() if rotate_max_bytes is None
                     else int(rotate_max_bytes))
        backup_count = (_stderr_backup_count() if rotate_backup_count is None
                        else max(1, int(rotate_backup_count)))
        os.makedirs(os.path.dirname(os.path.abspath(stderr_path)), exist_ok=True)
        _normalize_legacy_old(stderr_path)  # 兼容既有单层 `.old`（首次迁移为 `.old.1`）
        try:  # 保持既有「spawn 后日志文件即存在」行为
            with open(stderr_path, 'a', encoding='utf-8'):
                pass
        except OSError:
            pass
        proc = subprocess.Popen(
            cmd, cwd=cwd, env=env,
            stdin=subprocess.DEVNULL,   # U-4b 乙+：桥不读 stdin——不得继承父 stdin
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=_NO_WINDOW)   # G2：无窗（防 agent 宿主拉起时黑框）
        pump = _StderrRotatingPump(proc.stdout, stderr_path, max_bytes, backup_count)
        try:  # 持有引用防被回收（守护线程随宿主退出）
            proc._eureka_stderr_pump = pump
        except Exception:  # noqa: BLE001 —— 属性不可写也不影响泵运行
            pass
        pump.start()
        return proc

    def spawn():
        if rotate_max_bytes is None or rotate_backup_count is not None:
            return _rotating_spawn()
        return _legacy_spawn()
    return spawn



def _pid_alive_os(pid):
    """外部进程存活判定（sidecar 独立死亡证据用；未知/解析失败 → False）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == 'nt':
        import ctypes
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(ok) and code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _proc_is_alive(proc):
    """owned 进程存活判定（保守：poll/is_alive 可用时采信；未知对象视为存活由调用方身份约束兜底）。"""
    if proc is None:
        return False
    fn = getattr(proc, 'poll', None)
    if callable(fn):
        try:
            return fn() is None
        except Exception:  # noqa: BLE001 —— poll 异常 = 不可判定 → 保守不判死
            return False
    fn = getattr(proc, 'is_alive', None)
    if callable(fn):
        try:
            return bool(fn())
        except Exception:  # noqa: BLE001
            return False
    return True


def _terminate_proc(proc, wait_timeout_s=2.0):
    """精确终止单进程（仅调用方已确认语义归属的 proc 句柄；绝不按端口/名杀）。"""
    if proc is None:
        return False
    try:
        proc.terminate()
    except Exception:  # noqa: BLE001
        return False
    wait = getattr(proc, 'wait', None)
    if callable(wait):
        try:
            wait(timeout=wait_timeout_s)
        except Exception:  # noqa: BLE001 —— 超时/替身不阻塞
            pass
    return True


def default_health_fn(url=None, timeout_s=3.0):
    """http 探活：GET /healthz，2xx-4xx 视为健康并返回 body dict，否则 None。

    必须以 HTTP 应答判定而非端口 LISTENING——「端口活/HTTP 死」的假就绪形态由
    tests/test_bridge_guardian.py A5（真实 socket 假 server）钉死。
    E59（F14d/SB8·L1）：URL 端口随 EUREKA_BRIDGE_PORT（桥挪口后守护探活随之）。
    """
    if url is None:
        url = f"http://127.0.0.1:{os.environ.get('EUREKA_BRIDGE_PORT', '8770')}/healthz"
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            if 200 <= r.status < 500:
                try:
                    body = json.loads(r.read().decode('utf-8', 'replace') or '{}')
                except ValueError:
                    body = {}
                return body if isinstance(body, dict) else {}
    except Exception:
        pass
    return None


class BridgeGuardian:
    """桥进程守护线程（add-only；常量/依赖全注入供通道 A 假时钟测试）。"""

    def __init__(self, bridge, spawn_fn,
                 health_fn=None, events_path=EVENTS_PATH,
                 stderr_path=STDERR_PATH, bridge_log_path=BRIDGE_LOG_PATH,
                 log_fn=None, sleep_fn=time.sleep, now_fn=time.time,
                 env_get_fn=os.environ.get,
                 base_backoff_s=BASE_BACKOFF_S, max_backoff_s=MAX_BACKOFF_S,
                 quiesce_threshold=QUIESCE_THRESHOLD,
                 probe_window_s=PROBE_WINDOW_S, stable_s=STABLE_S,
                 poll_interval_s=POLL_INTERVAL_S, sidecar_path=None,
                 health_poll_interval_s=None, miss_threshold=None):
        self.bridge = bridge
        self.spawn_fn = spawn_fn
        self.health_fn = health_fn or default_health_fn
        self.events_path = events_path
        self.stderr_path = stderr_path
        self.bridge_log_path = bridge_log_path
        self.log_fn = log_fn
        self.sleep_fn = sleep_fn
        self.now_fn = now_fn
        self.env_get_fn = env_get_fn
        self.base_backoff_s = base_backoff_s
        self.max_backoff_s = max_backoff_s
        self.quiesce_threshold = quiesce_threshold
        self.probe_window_s = probe_window_s
        self.stable_s = stable_s
        self.poll_interval_s = poll_interval_s
        # 周期健康探测（opt-in：None/<=0 不启用）：miss 仅观察/升级，不 terminate 存活桥。
        self.health_poll_interval_s = health_poll_interval_s
        self.miss_threshold = int(
            _gc.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]
            if miss_threshold is None else miss_threshold)
        self._consec_health_miss = 0
        self._next_health_probe_at = None
        self.owned_hung_count = 0
        self.owned_unhealthy_count = 0
        # E6（F-1 批4）：桥 sidecar 路径（与桥写方/消费方共读）。缺省 None = 不做对账
        # （既有测试 A1~A6 未注入 → 行为零变化）。
        self.sidecar_path = sidecar_path
        self.stopping = False
        self.consec_fail = 0
        self.generation = 0
        self.last_ok_at = None
        self._thread = None

    def start(self):
        self._thread = threading.Thread(
            target=self.run, daemon=True, name='bridge-guardian')
        self._thread.start()
        return self._thread

    def request_stop(self):
        """停机语义：置位后不再 respawn（start_dev 停机/启动失败路径先调本方法）。"""
        self.stopping = True

    def _emit(self, event, level='INFO', **fields):
        rec = {'ts': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S,%f')[:-3],
               'event': event}
        rec.update(fields)
        line = json.dumps(rec, ensure_ascii=False)
        try:
            _append_event_line(self.events_path, line)  # F2：有界轮转（`.1..N` + 归档）
        except OSError:
            pass
        if self.log_fn:
            try:
                self.log_fn(f'[guardian] {line}', level)
            except Exception:
                pass

    def probe_health_once(self, proc):
        """单次健康探测判定（周期探测用）：连续 miss 达阈值 → True（观察升级点）。

        遵守「health miss ≠ 死亡」：单次 miss 只记 WARN；达阈值只标记观察/升级点，
        **绝不终止存活进程**；仅 proc.wait() 返回（进程真实退出）才走 respawn。
        """
        body = self.health_fn()
        if body is not None:
            self._consec_health_miss = 0
            return False
        self._consec_health_miss += 1
        self._emit('probe_miss', level='WARN',
                   consec_miss=self._consec_health_miss,
                   threshold=self.miss_threshold,
                   pid=getattr(proc, 'pid', None))
        if self._consec_health_miss < self.miss_threshold:
            return False
        return _proc_is_alive(proc)

    def _wait_proc(self, proc):
        """等待桥退出（poll 小步循环）；stopping 置位时返回 None（不打断不归因）。

        可选周期健康探测（health_poll_interval_s 显式配置时启用）：进程存活但 /healthz
        连续 miss 达阈值 → 只发 `owned_unhealthy_observed` 观察/升级（EC-6/L2 等待人类），
        **不 terminate、不重启**；只有 proc.wait() 返回退出码（独立死亡证据）才 respawn。
        """
        while True:
            if self.stopping:
                return None
            try:
                return proc.wait(timeout=_WAIT_STEP_S)
            except subprocess.TimeoutExpired:
                if self.health_poll_interval_s and self.health_poll_interval_s > 0:
                    now = self.now_fn()
                    if self._next_health_probe_at is None:
                        self._next_health_probe_at = now + float(self.health_poll_interval_s)
                    elif now >= self._next_health_probe_at:
                        self._next_health_probe_at = now + float(self.health_poll_interval_s)
                        if self.stopping:
                            return None
                        if self.probe_health_once(proc):
                            self.owned_unhealthy_count += 1
                            self._emit(
                                'owned_unhealthy_observed', level='WARN',
                                pid=getattr(proc, 'pid', None),
                                consec_miss=self._consec_health_miss,
                                threshold=self.miss_threshold,
                                generation=self.generation,
                                reason='health_miss_alive_not_dead',
                                awaitingHumanDecision=True,
                                humanDecisionState='awaiting_human_arbitration',
                                terminateInvoked=False,
                                terminalWritten=False,
                                note=('health miss != death; process alive -> observe/escalate, '
                                      'never terminate live bridge'),
                            )
                            self._consec_health_miss = 0
                self.sleep_fn(self.poll_interval_s)

    def _probe_alive(self):
        """respawn 后探活窗口：http_ok(/healthz) 才算活（A5：端口活≠健康）。"""
        deadline = self.now_fn() + self.probe_window_s
        while not self.stopping:
            if self.now_fn() >= deadline:
                return None
            body = self.health_fn()
            if body is not None:
                return body if isinstance(body, dict) else {}
            self.sleep_fn(self.poll_interval_s)
        return None

    def _clear_stale_sidecar(self):
        """E6（F-1 批4）：桥死亡后清理陈旧 sidecar——消费方在 respawn 窗口内不得读旧 pid/口。"""
        if not self.sidecar_path:
            return
        if remove_sidecar(self.sidecar_path):
            self._emit('sidecar_stale_cleared', path=self.sidecar_path)

    def _reconcile_sidecar(self, proc):
        """E6（F-1 批4）：respawn 成功后与 sidecar 对账（新 pid/口）。

        - sidecar 缺失 → `sidecar_missing` ERROR（桥已活但真相源未落，消费方将 fail-loud）；
        - `pid != proc.pid` → `sidecar_mismatch` ERROR（陈旧/错写 sidecar）；
        - 一致 → `sidecar_ok`（含 bridgePort，供第二证据源对账）。
        """
        if not self.sidecar_path:
            return
        sc = read_sidecar(self.sidecar_path)
        if sc is None:
            self._emit('sidecar_missing', level='ERROR',
                       path=self.sidecar_path, pid=proc.pid)
            return
        if sc.get('pid') != proc.pid:
            self._emit('sidecar_mismatch', level='ERROR',
                       path=self.sidecar_path, sidecar_pid=sc.get('pid'), pid=proc.pid)
            return
        self._emit('sidecar_ok', path=self.sidecar_path, pid=proc.pid,
                   bridge_port=sc.get('bridgePort'))

    def run(self):
        proc = self.bridge
        while not self.stopping:
            code = self._wait_proc(proc)
            # 停机语义（设计档 §2.2(2) 伪码 `if stopping: break`）：wait 循环内
            # 打断（None）或返回真实退出码后置位 stopping，均不发归因链、不重启
            if code is None or self.stopping:
                self._emit('stopping')
                return
            now = self.now_fn()
            # 稳定期判定：距上次 respawn_ok >= stable_s → 失败计数清零（先于计权）。
            # 清零后必须失效 last_ok_at：否则 crash-loop 中每次死亡都再触发清零，
            # consec_fail 永远在 {0,1} 振荡、熔断不可达（A1③ 红实证，gen 9000+ 空转）。
            if (self.last_ok_at is not None
                    and now - self.last_ok_at >= self.stable_s
                    and self.consec_fail):
                self.consec_fail = 0
                self.last_ok_at = None
                self._emit('stable_reset', consec_fail=0)
            # ---- 死亡事件 + 归因锚四件采集（h1_recon §2.2(3)） ----
            stderr_tail = tail_lines(self.stderr_path, STDERR_TAIL_LINES)
            bridge_log_tail = tail_lines(self.bridge_log_path, BRIDGE_LOG_TAIL_LINES)
            has_tb = any('Traceback' in ln for ln in stderr_tail)
            tb_missing = (code != 0) and not has_tb
            self._emit('dead', level='ERROR',
                       dead_at=round(now, 3), exit_code=code,
                       exit_code_kind=classify_exit_code(code),
                       generation=self.generation,
                       consec_fail=self.consec_fail,
                       stderr_tail_path=self.stderr_path,
                       stderr_tail=stderr_tail,
                       bridge_log_tail_path=self.bridge_log_path,
                       bridge_log_tail=bridge_log_tail,
                       traceback_missing=tb_missing)
            # E6（F-1 批4）：桥已死 → 清理陈旧 sidecar（respawn 窗口内消费方 fail-loud，
            # 不读旧 pid/口）；respawn 成功后桥重写新 sidecar（B5）。
            self._clear_stale_sidecar()
            # 人工禁用口（调试需桥保持死亡）
            if self.env_get_fn('EUREKA_BRIDGE_GUARDIAN', '') == '0':
                self._emit('guardian_disabled')
                return
            # 熔断：连续失败达阈值 → 显式 ERROR 停止重启（失败关闭，非静默）
            if self.consec_fail >= self.quiesce_threshold:
                self._emit('quiesced', level='ERROR',
                           consec_fail=self.consec_fail,
                           generation=self.generation)
                return
            backoff = min(self.base_backoff_s * (2 ** self.consec_fail),
                          self.max_backoff_s)
            self.sleep_fn(backoff)
            if self.stopping:
                self._emit('stopping')
                return
            self.generation += 1
            try:
                proc = self.spawn_fn()
            except Exception as exc:
                # spawn 本身失败（如句柄/权限）：计失败走正常退避/熔断路径，
                # 不让异常杀死 guardian（静默失败）。proc 仍为旧尸体 → 下一轮
                # wait 立即返回 → 正常 dead→退避→熔断链。
                self.consec_fail += 1
                self._emit('respawn_spawn_error', level='ERROR',
                           error=repr(exc),
                           generation=self.generation,
                           consec_fail=self.consec_fail)
                continue
            self._consec_health_miss = 0
            self._next_health_probe_at = None
            self._emit('respawn', generation=self.generation,
                       pid=proc.pid, backoff_ms=int(backoff * 1000))
            body = self._probe_alive()
            if self.stopping:
                self._emit('stopping')
                return
            if body is not None:
                # respawn_ok：记新 pid/startedAt（与 blackbox N1 /healthz 对账的
                # 第二证据源；blackbox 恢复闭环零改动——h1_recon §2.2(4)）。
                # D5 修复（2026-09-28 H.3b）：真实 /healthz 应答经 _send_success 包
                # {"data":{...}} 外层（u0_http_bridge.py:957-964「响应同构」），须解包
                # 内层再取 startedAt；兼容未包装裸 dict 形态（A1③/A6 相位二钉死）。
                # data 非法（非 dict）时回落外层——畸形形态不得炸掉守护线程。
                payload = body.get('data')
                if not isinstance(payload, dict):
                    payload = body
                self._emit('respawn_ok', pid=proc.pid,
                           started_at=payload.get('startedAt'))
                self.last_ok_at = self.now_fn()
                # E6（F-1 批4）：与 sidecar 对账（新 pid/口）——不一致/缺失显式 ERROR。
                self._reconcile_sidecar(proc)
            else:
                self.consec_fail += 1
                self._emit('respawn_fail', level='ERROR',
                           consec_fail=self.consec_fail,
                           generation=self.generation, pid=proc.pid)


# ==== U-4b 乙+（2026-10-04）：跨实例共享桥守护（自愈外置） =========================
# 背景：多开共享模式下，桥归首启方 A 的**进程内**守护（BridgeGuardian 为 A 进程 daemon 线程，
# start_dev.py:364-366）；A 关（整树退）→ 桥随 A 死、无守护复活 → B 失明（F14d/SB8/L3 局面
# 报告 F2 实证：B 请求 WinError 10061，无重起）。
# 乙+：把守护从「起桥方进程内」外置为「任一幸存实例都可承担」——**health-based 检测 +
# 跨进程互斥重起 + 陈旧 sidecar 校验清理**。桥→核目标 = 重起方**本实例核**（普通多开核数据
# 同源：opencode 共享全局 DB，会话不丢，语义等价透明）。
# 变更档：.trae/documents/20261004_模块0_多开共享桥自愈.md
# F21 R9-2β F6（2026-10-07）：探活周期 1.0s → 5.0s——标定：守护语义 = 有界时延内检出
# 桥死亡（自愈总时延 = 检出 + 重起退避 ≤30s ⇒ 旧值检出时延占比 <15%；5s 后仍 <20%，
# 人类不可感）；而三实例共享下 1s×N healthz 是桥请求洪水的显著组成（R9-2α inv §H5：
# guardian 17.3/s 贡献 + 本批修复把桥从过载中解放后仍应守住观测流量下限）。守护
# 线程行为零变化（仅周期），测试全注入式不受默认值影响。
SHARED_POLL_INTERVAL_S = _gc.GUARDIAN_THRESHOLDS["bridge"]["poll_interval_s"]  # 共享桥探活周期
SHARED_BACKOFF_BASE_S = 1.0      # 输者（未得锁）退避基数
SHARED_BACKOFF_MAX_S = 30.0      # 输者退避上限

# F21 R9-3（2026-10-07，变更档 20261007_模块0_黑框回退桥与守护误判修复.md）——16:33 误判硬化：
# 旧行为：单次 /healthz 失败即进入判死路径；G2 统一退役后 health miss 只观察/升级，
# 永不 terminate 存活桥；仅独立死亡证据（owned 进程退出 / sidecar 进程已死）才重起。
SHARED_MISS_THRESHOLD = _gc.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]  # health miss 观察/升级阈值（单源=模块17）
# 标定：poll 周期 5s ⇒ 观察升级需 ≥10s 持续失败（W3 收敛为单点 2；原就地值 3 = 人类派单 N≥3，
# 现以 guardian_config.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"] 为准）。
SHARED_HEALTH_TIMEOUT_S = 5.0    # 单次 /healthz 超时 = 实测最坏 2406ms × 2.08 安全裕度。
SHARED_PORT_PROBE_TIMEOUT_S = 2.0  # 端口连接探测超时（0.3s 在过载下假阴性 = 16:33 直接前提）。


def default_port_listening_fn(port, timeout_s=0.3):
    """端口是否 LISTENING（纯 socket，零子进程）——共享桥顺延/占用判定用。"""
    import socket
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=timeout_s):
            return True
    except OSError:
        return False


def resolve_shared_bridge_lock_path(bridge_port):
    """跨进程互斥锁文件路径（**instance-independent**：所有共享实例须解析到同一路径）。

    env `EUREKA_BRIDGE_SHARED_LOCK` 优先（测试/多环境）；缺省 = 项目根下按**共享桥口**
    派生的确定路径（各普通实例 ROOT 相同 ⇒ 同一锁文件）。
    """
    env_path = os.environ.get('EUREKA_BRIDGE_SHARED_LOCK')
    if env_path:
        return env_path
    return os.path.join(ROOT, 'runtime', f'bridge_shared_{bridge_port}.lock')


def emit_event(events_path, log_fn, event, level='INFO', **fields):
    """共享守护事件落盘（与 BridgeGuardian._emit 同格式；供 supervisor 复用）。"""
    rec = {'ts': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S,%f')[:-3],
           'event': event}
    rec.update(fields)
    line = json.dumps(rec, ensure_ascii=False)
    try:
        _append_event_line(events_path, line)  # F2：有界轮转（`.1..N` + 归档）
    except OSError:
        pass
    if log_fn:
        try:
            log_fn(f'[shared-guardian] {line}', level)
        except Exception:
            pass


class CrossProcessLock:
    """跨进程互斥（文件锁）：Windows `msvcrt.locking` / POSIX `fcntl.flock`。

    - 进程崩溃 / 句柄关闭 → OS 级自动释放，**无陈旧锁**（设计去风险实证：持锁者被 kill
      后，另一进程立即可获锁）。
    - `acquire()` 非阻塞：失败即返回 False（调用方退避），不阻塞守护线程。
    """

    def __init__(self, path):
        self.path = path
        self._fd = None

    def acquire(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
        except OSError:
            pass
        try:
            fd = os.open(self.path, os.O_RDWR | os.O_CREAT)
        except OSError:
            return False
        try:
            if os.name == 'nt':
                import msvcrt
                if os.fstat(fd).st_size == 0:      # 锁区须有字节可锁
                    os.write(fd, b'\0')
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def release(self):
        if self._fd is None:
            return
        fd, self._fd = self._fd, None
        try:
            if os.name == 'nt':
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            try:
                os.close(fd)
            except OSError:
                pass


class SharedBridgeSupervisor:
    """跨实例共享桥守护（乙+ 自愈外置；health-based、跨进程互斥）。

    与 `BridgeGuardian` 的分工：`BridgeGuardian` 为**自迭代/独占**桥的进程内守护（handle-based
    `proc.wait` 感知自己 spawn 的桥死亡）；本类为**普通多开共享桥**的守护——不持有他实例桥的
    句柄，故以 `/healthz` 探活感知「共享桥消失」，**任一幸存实例**都能承担；重起经**跨进程
    文件锁 + healthz 二次确认**，多实例同时检测时只起一个桥（防脑裂）。

    桥→核目标规则：spawn 用**本实例 env**（`EUREKA_KERNEL_BASE_URL` = 本实例核）——「谁重起，
    桥即指向谁的核」；普通多开核数据同源（共享持久化），会话数据不丢。
    """

    def __init__(self, *, bridge_port, spawn_fn, sidecar_path,
                 lock=None, lock_path=None, health_fn=None, port_listening_fn=None,
                 events_path=EVENTS_PATH, log_fn=None, sleep_fn=time.sleep,
                 now_fn=time.time, poll_interval_s=SHARED_POLL_INTERVAL_S,
                 backoff_base_s=SHARED_BACKOFF_BASE_S, backoff_max_s=SHARED_BACKOFF_MAX_S,
                 probe_window_s=PROBE_WINDOW_S, stderr_path=None,
                 miss_threshold=SHARED_MISS_THRESHOLD,
                 env_get_fn=os.environ.get):
        self.bridge_port = int(bridge_port)
        self.spawn_fn = spawn_fn
        self.sidecar_path = sidecar_path
        self.stderr_path = stderr_path
        self.lock = lock if lock is not None else CrossProcessLock(
            lock_path or resolve_shared_bridge_lock_path(bridge_port))
        self.health_fn = health_fn or (
            lambda: default_health_fn(
                f"http://127.0.0.1:{self.bridge_port}/healthz",
                timeout_s=SHARED_HEALTH_TIMEOUT_S))
        self.port_listening_fn = port_listening_fn or (
            lambda: default_port_listening_fn(
                self.bridge_port, timeout_s=SHARED_PORT_PROBE_TIMEOUT_S))
        self.events_path = events_path
        self.log_fn = log_fn
        self.sleep_fn = sleep_fn
        self.now_fn = now_fn
        self.poll_interval_s = poll_interval_s
        self.backoff_base_s = backoff_base_s
        self.backoff_max_s = backoff_max_s
        self.probe_window_s = probe_window_s
        self.miss_threshold = int(miss_threshold)
        self.env_get_fn = env_get_fn
        self.stopping = False
        self.generation = 0
        self.consec_fail = 0
        self._consec_miss = 0
        self._owned_bridge = None
        self._lock_lost = 0
        self.owned_hung_count = 0
        self.owned_unhealthy_count = 0
        self._thread = None

    # ---- 事件 / 观测 ----------------------------------------------------------
    def _emit(self, event, level='INFO', **fields):
        emit_event(self.events_path, self.log_fn, event, level, **fields)

    @property
    def owned_bridge(self):
        """本实例自起的桥进程（attach 方为 None）——供停机清理判别归属。"""
        return self._owned_bridge

    # ---- 独立死亡证据判定 / 处置（health miss 永不判死） -----------------------
    def _independent_death_evidence(self):
        """独立死亡证据：仅进程退出 / sidecar 进程确认已死；health miss 不算。

        返回 (kind|None, proc|None, sidecar_pid)。无独立证据 → (None, ...) 只观察/升级。
        """
        sc = read_sidecar(self.sidecar_path) if self.sidecar_path else None
        sidecar_pid = sc.get('pid') if isinstance(sc, dict) else None
        proc = self._owned_bridge
        if proc is not None:
            if not _proc_is_alive(proc):
                return 'owned_process_exited', proc, sidecar_pid
            return None, proc, sidecar_pid
        if (isinstance(sidecar_pid, int) and not isinstance(sidecar_pid, bool)
                and sidecar_pid > 0 and not _pid_alive_os(sidecar_pid)):
            return 'sidecar_process_dead', None, sidecar_pid
        return None, None, sidecar_pid

    def _clear_owned_hung_sidecar(self, proc):
        """独立死亡证据确认 owned 进程退出：仅清理 pid 匹配该 owned 的 stale sidecar。"""
        if not self.sidecar_path:
            return
        sc = read_sidecar(self.sidecar_path)
        if not isinstance(sc, dict) or sc.get('pid') != getattr(proc, 'pid', None):
            return
        if remove_sidecar(self.sidecar_path):
            self._emit('sidecar_stale_cleared', path=self.sidecar_path,
                       sidecar_pid=sc.get('pid'), sidecar_port=sc.get('bridgePort'),
                       reason='owned_hung')

    # ---- sidecar 校验/清理/对账 ----------------------------------------------
    def _clear_stale_sidecar(self):
        """重起前校验并清理**陈旧 sidecar**（G-7）：sidecar 声称 ready 但其口 /healthz
        不可达 ⇒ 陈旧（A 关时 guardian 与桥同死，清理逻辑未及执行）→ 删除，防「冒充就绪」。
        """
        sc = read_sidecar(self.sidecar_path)
        if sc is None or sc.get('ready') is not True:
            return
        port = sc.get('bridgePort')
        if isinstance(port, bool) or not isinstance(port, int):
            port = self.bridge_port
        if default_health_fn(f"http://127.0.0.1:{port}/healthz") is not None:
            return                                   # sidecar 描述的桥仍健康 → 非陈旧
        if remove_sidecar(self.sidecar_path):
            self._emit('sidecar_stale_cleared', path=self.sidecar_path,
                       sidecar_pid=sc.get('pid'), sidecar_port=port)

    def _reconcile_sidecar(self, proc):
        """respawn 后与 sidecar 对账（新 pid/口）——与 BridgeGuardian._reconcile_sidecar 同构。"""
        if not self.sidecar_path:
            return
        sc = read_sidecar(self.sidecar_path)
        if sc is None:
            self._emit('sidecar_missing', level='ERROR', path=self.sidecar_path, pid=proc.pid)
            return
        if sc.get('pid') != proc.pid:
            self._emit('sidecar_mismatch', level='ERROR', path=self.sidecar_path,
                       sidecar_pid=sc.get('pid'), pid=proc.pid)
            return
        self._emit('sidecar_ok', path=self.sidecar_path, pid=proc.pid,
                   bridge_port=sc.get('bridgePort'))

    # ---- F21 R9-3：收养时的 sidecar 修正（错口归正） --------------------------
    def _derive_instance_tag(self):
        """env 推导实例标签（与 u0_http_bridge._resolve_instance_tag / runtime_ports 同构）。"""
        tag = self.env_get_fn('EUREKA_INSTANCE_TAG')
        if tag:
            return tag
        if self.env_get_fn('EUREKA_SELF_ITERATION', '') == '1':
            offset = self.env_get_fn('EUREKA_SPECTRUM_OFFSET') or '20000'
            return f'self-iteration-{offset}'
        offset = self.env_get_fn('EUREKA_SPECTRUM_OFFSET')
        if offset and offset not in ('', '0'):
            return f'dev-{offset}'
        return 'dev-default'

    def _adopt_correct_sidecar(self, body, reason='adopt'):
        """锁内复探健康（收养）时，把 sidecar 修正回**期望口** + 实际 pid（原子写）。

        16:33 定谳：误判 respawn 的孤儿桥把本实例 sidecar 写成 8771，消费方被引到
        错口；收养路径以期望口（=实际健康口）覆盖修正。schema 字段与
        u0_http_bridge.write_bridge_instance_sidecar 九字段同构（单一真相源纪律：
        此处为修正写方，字段集不得漂移）。
        F21 R9 弹窗批残余 b（2026-10-07）：reason 形参区分收养来源（adopt/attach）。
        """
        if not self.sidecar_path:
            return
        payload = body.get('data') if isinstance(body, dict) and isinstance(
            body.get('data'), dict) else (body if isinstance(body, dict) else {})
        pid = payload.get('pid')
        sc = read_sidecar(self.sidecar_path)
        prev_port = sc.get('bridgePort') if isinstance(sc, dict) else None
        if (isinstance(sc, dict) and sc.get('ready') is True
                and prev_port == self.bridge_port
                and (pid is None or sc.get('pid') == pid)):
            return                               # 已正口且 pid 一致 → 无需修正
        obj = dict(sc) if isinstance(sc, dict) else {}
        obj.update({
            'schemaVersion': '1.0.0',
            'ready': True,
            'instanceTag': obj.get('instanceTag') or self._derive_instance_tag(),
            'pid': pid if pid is not None else obj.get('pid'),
            'bridgeHost': obj.get('bridgeHost') or self.env_get_fn(
                'EUREKA_BRIDGE_HOST', '127.0.0.1'),
            'bridgePort': self.bridge_port,
            'boundAtMs': int(self.now_fn() * 1000),
            'kernelBaseUrl': obj.get('kernelBaseUrl') or self.env_get_fn(
                'EUREKA_KERNEL_BASE_URL', 'http://localhost:4096'),
            'runtimePortsFile': obj.get('runtimePortsFile') or self.env_get_fn(
                'EUREKA_RUNTIME_PORTS_FILE', ''),
            'spectrumOffset': obj.get('spectrumOffset') or self.env_get_fn(
                'EUREKA_SPECTRUM_OFFSET', '0'),
            'selfIteration': obj.get(
                'selfIteration', self.env_get_fn('EUREKA_SELF_ITERATION', '') == '1'),
            'asOf': datetime.datetime.now().astimezone().isoformat(),
        })
        tmp_path = self.sidecar_path + '.tmp'
        try:
            os.makedirs(os.path.dirname(self.sidecar_path), exist_ok=True)
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(obj, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.sidecar_path)   # 原子替换（与桥写方同法）
            self._emit('sidecar_corrected', path=self.sidecar_path,
                       bridge_port=self.bridge_port, pid=obj.get('pid'),
                       previous_port=prev_port, reason=reason)
        except OSError as exc:
            self._emit('sidecar_correct_failed', level='ERROR',
                       path=self.sidecar_path, error=repr(exc))

    def _probe_alive(self):
        """respawn 后探活窗口：/healthz 可达才算活（端口活≠健康，A5 同构）。"""
        deadline = self.now_fn() + self.probe_window_s
        while not self.stopping:
            if self.now_fn() >= deadline:
                return None
            body = self.health_fn()
            if body is not None:
                return body if isinstance(body, dict) else {}
            self.sleep_fn(0.1)
        return None

    # ---- 互斥重起 -------------------------------------------------------------
    def _restart_once(self, reason='watch'):
        """单次互斥重起尝试。返回 'restarted'|'already_healthy'|'lock_busy'|
        'skipped_occupied'|'spawn_failed'|'stopping'。

        互斥协议：取**跨进程文件锁**（非阻塞，失败 ⇒ 'lock_busy' 输者退避）→ **healthz 二次
        确认**（他实例已重起 ⇒ 'already_healthy'，不重复起）→ 清陈旧 sidecar → 口被占但 HTTP
        死 ⇒ 'skipped_occupied'（保守不动，防 scan 顺延出第二桥）→ spawn → 探活 → 对账。
        """
        if self.stopping:
            return 'stopping'
        if not self.lock.acquire():
            self._emit('lock_busy', reason=reason)
            return 'lock_busy'
        try:
            if self.stopping:
                return 'stopping'
            body = self.health_fn()
            if body is not None:                     # healthz 二次确认：他实例已重起/过载恢复
                # F21 R9-3：pid 须解包 {"data":{...}} 外层（旧代码 body.get('pid') 恒 null，
                # live 实录 16:56 lock_confirm_healthy pid:null）。
                payload = body.get('data') if isinstance(body.get('data'), dict) else body
                pid = payload.get('pid') if isinstance(payload, dict) else None
                self._emit('lock_confirm_healthy', reason=reason, pid=pid)
                self._consec_miss = 0                # 收养：误判窗口清零
                self._adopt_correct_sidecar(body)    # 收养时把 sidecar 修正回期望口
                return 'already_healthy'
            self._clear_stale_sidecar()              # 确认桥缺失后再清陈旧 sidecar
            if self.port_listening_fn():
                # 口仍被占但 HTTP 死：不判死、不终止、不双起（防误杀/双起他桥）。
                self._emit('lock_confirm_occupied', level='WARN', reason=reason,
                           port=self.bridge_port)
                return 'skipped_occupied'
            self.generation += 1
            try:
                proc = self.spawn_fn()
            except Exception as exc:                 # spawn 失败：计失败，不杀守护线程
                self.consec_fail += 1
                self._emit('respawn_spawn_error', level='ERROR', error=repr(exc),
                           generation=self.generation, consec_fail=self.consec_fail)
                return 'spawn_failed'
            self._owned_bridge = proc
            self._emit('respawn', generation=self.generation, pid=proc.pid, reason=reason)
            _t_spawn = self.now_fn()
            body2 = self._probe_alive()
            _probe_s = round(self.now_fn() - _t_spawn, 3)
            if self.stopping:
                return 'stopping'
            if body2 is not None:
                payload = body2.get('data')
                if not isinstance(payload, dict):
                    payload = body2
                self.consec_fail = 0
                self._consec_miss = 0
                self._emit('respawn_ok', pid=proc.pid, started_at=payload.get('startedAt'),
                           reason=reason, probe_elapsed_s=_probe_s)
                self._reconcile_sidecar(proc)
                return 'restarted'
            self.consec_fail += 1
            # 归因锚：失败桥的退出码 + stderr 尾（供「端口活/HTTP 死」的根因判定）
            try:
                exit_code = proc.poll()
            except Exception:
                exit_code = None
            tail = tail_lines(self.stderr_path, 40) if self.stderr_path else []
            self._emit('respawn_fail', level='ERROR', consec_fail=self.consec_fail,
                       generation=self.generation, pid=proc.pid, exit_code=exit_code,
                       stderr_tail=tail)
            # 探活窗口内未起 → 终止该失败桥（防其残余占口，令下一轮 scan 顺延出第二桥）
            try:
                proc.terminate()
            except Exception:
                pass
            if self._owned_bridge is proc:
                self._owned_bridge = None
            return 'spawn_failed'
        finally:
            self.lock.release()

    # ---- 生命周期入口 ---------------------------------------------------------
    def spawn_initial(self):
        """首启方（期望口空闲/他实例抢先竞态）互斥起桥，成功后启动守护线程。

        返回 'spawned'|'already_healthy'|'fail_loud'|'spawn_failed'。
        """
        if self.port_listening_fn() and self.health_fn() is None:
            self._emit('fail_loud', level='ERROR', port=self.bridge_port)
            return 'fail_loud'                       # 期望口被占但非健康桥（不劫持/不复用）
        outcome = self._restart_once(reason='bootstrap')
        if outcome == 'restarted':
            self._start_thread()
            return 'spawned'
        if outcome == 'already_healthy':
            self._start_thread()
            return 'already_healthy'
        if outcome == 'lock_busy':
            # 输给并发首启方：有界等待其桥起来 → 视为 attach（消除桥首启竞态 I-1）
            deadline = self.now_fn() + self.probe_window_s
            while self.now_fn() < deadline and not self.stopping:
                if self.health_fn() is not None:
                    self._start_thread()
                    return 'already_healthy'
                self.sleep_fn(0.2)
            return 'spawn_failed'
        return 'spawn_failed'

    def attach(self):
        """复用他实例已健康桥：不 spawn，仅启动守护线程（任一幸存实例接管自愈）。

        F21 R9 弹窗批残余 b（2026-10-07，变更档 20261007_模块0_实例侧车attach刷新
        修复.md）：attach 即「已健康，收养」——与 spawn_initial→already_healthy 收养
        路径（_restart_once 锁内 lock_confirm_healthy → _adopt_correct_sidecar，:695）
        对齐。实例目录按 tag 复用时，旧世代 sidecar（死 pid/错口；dev-100 实测
        8771/pid 33844，实际共享桥 8770/pid 4232）若不刷新，消费方
        （portSpectrum.resolveBridgeActualBase / 模块10 blackbox）读到死桥 → 桥状态
        unknown/失明。已正口且 pid 一致 → 早退幂等；探活失败 → 不伪造（守护线程
        接管，respawn/收养路径自会写）。
        """
        body = self.health_fn()
        if body is not None:
            self._adopt_correct_sidecar(body, reason='attach')
        self._start_thread()

    def _start_thread(self):
        if self._thread is not None:
            return self._thread
        self._thread = threading.Thread(
            target=self.run, daemon=True, name='shared-bridge-supervisor')
        self._thread.start()
        return self._thread

    def request_stop(self):
        self.stopping = True

    def terminate_owned_bridge(self):
        """停机：仅终止**本实例自起**的桥；attach 方不得杀他实例共享桥。"""
        proc = self._owned_bridge
        if proc is None:
            return
        self._owned_bridge = None
        try:
            proc.terminate()
        except Exception:
            pass

    # ---- 守护循环 -------------------------------------------------------------
    def poll_once(self):
        """单次守护循环（可被单测定点调用）：探活 → 观察/升级；仅独立死亡证据才重起。

        规则（模块17 G-1 A / 统一不杀）：
        - health miss ≠ death：只观测/升级（`owned_unhealthy_observed` / `probe_miss`），
          永不 terminate 存活桥；
        - 仅独立死亡证据（owned 进程退出 / sidecar 进程已死且端口未监听）才互斥重起；
        - 外来占口 / 身份不匹配：保守 `skipped_occupied`，永不杀。
        """
        if self.stopping:
            return 'stopping'
        if self.health_fn() is not None:
            self._consec_miss = 0
            return 'healthy'

        # 1) 独立死亡证据优先：进程退出即重启（不再依赖 miss 阈值 / terminate）。
        death_kind, proc, sidecar_pid = self._independent_death_evidence()
        if death_kind == 'sidecar_process_dead' and self.port_listening_fn():
            # 端口仍被占且非 owned 句柄：不能凭 sidecar pid 已死就判死/劫持他进程。
            death_kind = None
        if death_kind is not None:
            if self.port_listening_fn():
                self._emit('detect_occupied_no_health', level='WARN', port=self.bridge_port,
                           consec_miss=self._consec_miss,
                           owned=proc is not None,
                           owned_pid=getattr(proc, 'pid', None),
                           sidecar_pid=sidecar_pid,
                           death_evidence=death_kind,
                           reason='death_evidence_but_port_listening')
                return 'skipped_occupied'
            self.owned_hung_count += 1
            self._emit('owned_death_detected', level='WARN',
                       pid=getattr(proc, 'pid', None) if proc is not None else sidecar_pid,
                       sidecar_pid=sidecar_pid,
                       port=self.bridge_port,
                       reason=death_kind,
                       deathEvidence=death_kind,
                       terminating=False)
            if proc is not None:
                self._clear_owned_hung_sidecar(proc)
                if self._owned_bridge is proc:
                    self._owned_bridge = None
            else:
                self._clear_stale_sidecar()
            self._consec_miss = 0
            return self._restart_once(reason=death_kind)

        # 2) health miss：只观察/升级，绝不 terminate 存活桥。
        self._consec_miss += 1
        if self._consec_miss < self.miss_threshold:
            self._emit('probe_miss', level='WARN', consec_miss=self._consec_miss,
                       threshold=self.miss_threshold, port=self.bridge_port)
            return 'probe_miss'
        if self.port_listening_fn():
            if self._owned_bridge is not None:
                owned_pid = getattr(self._owned_bridge, 'pid', None)
                if isinstance(sidecar_pid, int) and not isinstance(sidecar_pid, bool) \
                        and sidecar_pid != owned_pid:
                    # sidecar 身份不匹配：严格身份不成立 → 保守跳过，永不杀。
                    self._emit('detect_occupied_no_health', level='WARN',
                               port=self.bridge_port,
                               consec_miss=self._consec_miss,
                               owned=False, owned_pid=owned_pid,
                               sidecar_pid=sidecar_pid,
                               reason='owned_pid_mismatch')
                    return 'skipped_occupied'
                self.owned_unhealthy_count += 1
                self._emit('owned_unhealthy_observed', level='WARN',
                           pid=owned_pid,
                           sidecar_pid=sidecar_pid,
                           port=self.bridge_port,
                           consec_miss=self._consec_miss,
                           threshold=self.miss_threshold,
                           reason='health_miss_alive_not_dead',
                           awaitingHumanDecision=True,
                           humanDecisionState='awaiting_human_arbitration',
                           terminateInvoked=False,
                           terminalWritten=False,
                           note=('health miss != death; owned bridge alive -> observe/escalate, '
                                 'never terminate live bridge'))
                self._consec_miss = 0
                return 'owned_unhealthy_observed'
            # 外来占口 / 无 owned 身份：保守跳过 + 显式事件，永不杀。
            self._emit('detect_occupied_no_health', level='WARN', port=self.bridge_port,
                       consec_miss=self._consec_miss,
                       owned=False,
                       owned_pid=None,
                       sidecar_pid=sidecar_pid,
                       reason='foreign_occupied')
            return 'skipped_occupied'
        if self._owned_bridge is not None:
            # owned 进程存活但端口未监听：仍是 health miss，不得杀活进程。
            self.owned_unhealthy_count += 1
            self._emit('owned_unhealthy_observed', level='WARN',
                       pid=getattr(self._owned_bridge, 'pid', None),
                       sidecar_pid=sidecar_pid,
                       port=self.bridge_port,
                       consec_miss=self._consec_miss,
                       threshold=self.miss_threshold,
                       reason='health_miss_port_not_listening_alive_not_dead',
                       awaitingHumanDecision=True,
                       humanDecisionState='awaiting_human_arbitration',
                       terminateInvoked=False,
                       terminalWritten=False)
            self._consec_miss = 0
            return 'owned_unhealthy_observed'
        # 无独立死亡证据且无 owned 句柄：不可观测 → 显式升级，不臆测死亡/不重启。
        self._emit('bridge_unobservable_no_death_evidence', level='WARN',
                   port=self.bridge_port, consec_miss=self._consec_miss,
                   sidecar_pid=sidecar_pid,
                   awaitingHumanDecision=True,
                   humanDecisionState='awaiting_human_arbitration',
                   terminateInvoked=False)
        return 'unobservable_no_death_evidence'

    def run(self):
        while not self.stopping:
            outcome = self.poll_once()
            if self.stopping:
                break
            if outcome == 'lock_busy':               # 输者退避（指数，封顶）
                self._lock_lost += 1
                self.sleep_fn(min(self.backoff_base_s * (2 ** (self._lock_lost - 1)),
                                  self.backoff_max_s))
            else:
                self._lock_lost = 0
                self.sleep_fn(self.poll_interval_s)
        self._emit('stopping')
