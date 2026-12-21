# -*- coding: utf-8 -*-
"""Eureka Agent 一键启动（F6，2026-09-20）：dev + U0 桥接 + 端口健康检查合并为一个入口。

用法：
    python start_dev.py                 # 启动（默认 prokaryon 新核：23336 自起/复用）
    python start_dev.py --legacy-kernel # 旧核语义（= --kernel-backend opencode，共享核 4096）
    python start_dev.py --kernel-backend opencode   # 同上（显式）
    python start_dev.py --no-kill       # [已废弃] 等价默认（默认即不清场）；仅兼容保留
    python start_dev.py --scope=all     # [已废弃别名] 语义同 instance：只按本实例端口 owner 精确清理
    python start_dev.py --self-iteration # 「自迭代模式」：完整两套（端口/数据落点整体偏移，避开正常实例）
    python start_dev.py --require-kernel # f36 W3/D11：核不可用则 fail-loud 退出（缺省 WARN + 继续）
    python start_dev.py --allow-no-provider  # 仅 UI 诊断：显式允许 provider 缺 key（默认 fail-closed）

F701（2026-11-17）：核后端默认 prokaryon（`modules/模块i_EurekaProkaryon/session/server.py`）；
新核口 = `EUREKA_PROKARYON_PORT` > 23336；已健康则复用，空闲则 hidden 无窗自起；truth DB =
`EUREKA_TRUTH_DB` > `<模块>/data/truth_eureka.db`；核日志/侧车落
`test_reports/logs/prokaryon_kernel_<tag>.{log,json}`（`EUREKA_PROKARYON_LOG_DIR` 可覆盖）。
provider key 只从 `~/.config/opencode/opencode.json` 读取进子进程 env（`DEEPSEEK_API_KEY`），
**不打印/不落盘**。旧核路径（lease/canonical/guard）在 `--legacy-kernel` 下逐字保持。

E59（F14d/SB8·L1，2026-10-02）：端口与数据落点由端口谱
（cherry-studio-v1.9/src/main/apiServer/port_spectrum.json）统一解析，注入子进程 env；
清场收窄为**本实例端口**（默认），不再按镜像名全局杀 node/electron 误杀另一套实例
（`--scope=all` 已降级为兼容别名，语义同 `instance`）。

防自杀红线（2026-10-05，F19 三起「命令自杀」事故，人类指令修复）：
- 本脚本**永不清场核口（4096）**——核由独立 kernel guardian 托管（`u0_kernel_standalone`，
  STARTUP.md §二），杀核 = 断共享核上全部会话/连接（含 agent 宿主/客户端），实证三起彻底卡死。
- `--scope=all` 已废弃为兼容别名：不做任何按名全局清场（`AGENTS.md §4.15` 禁止按名杀）。
- tee 日志线程编码安全（stdout utf-8/replace + 单行容错），防 GBK 崩溃断流卡死。

f36 W3（2026-10-20，D11=A / D8=A）：
- 本脚本**不托管、不探测后兜底拉起核**；只探测 guard pidfile / lease / 健康。
- 无 guard 或缺核 ⇒ WARN + 继续（UI 可独立开发）；`--require-kernel` 可改为 fail-loud。
- 非 SI **不注入 per-instance `EUREKA_KERNEL_CONFIG_PATH`**（统一共享 config 路径）；
  SI 保持既有 per-instance config/XDG 隔离。

W3 收尾 + W4 多开隔离（2026-11-21，变更档 20261121_模块0_W3收尾与多开隔离.md）：
- **阈值 / 落点 / 停止权单点** = `modules/模块0_核适配层/guardian_config.py`；本文件只引用
  该单点或经显式 env 覆盖，不再就地新增常量。
- `start_dev --stop` **永远只停本实例自有**进程；`EUREKA_ISOLATION=full` 时，本实例核/桥
  属本实例，经对应 guard 的 `--stop`（kernel / bridge standalone，同一单点路径参数）停止，
  **不直接 taskkill 核**。shared（默认）模式永不杀核 / 共享桥（逐字现状）。
- `EUREKA_ISOLATION=full`：端口族 = `full_mode_ports(offset)`，守护/寻址 env =
  `instance_guard_env(ROOT, tag)`；`shared` 模式不新增任何 env / 端口变化（回归硬要求）。

变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md
          .trae/documents/20261005_模块0_start_dev防自杀修复.md
"""
import argparse
import datetime
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

# 2026-10-05 防自杀修复③：stdout/stderr 编码安全——GBK 控制台/重定向 stdout 下打印
# 非 GBK 字符（dev 日志常见 ✓=\u2713）曾致 tee 线程 UnicodeEncodeError 死亡 → 日志停更
# + 子进程 stdout 管道断流 → 启动链整体卡死（test_reports/start_dev_e6c.err.log 实证）。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

ROOT = os.path.dirname(os.path.abspath(__file__))
CHERRY_DIR = os.path.join(ROOT, 'cherry-studio-v1.9')
MODULES_DIR = os.path.join(ROOT, 'modules')
LOG_FILE = os.path.join(ROOT, 'test_reports', 'start_dev_latest.log')

# E59：共享端口谱助手（test_reports/lib/runtime_ports.py）——唯一真相源读取。
sys.path.insert(0, os.path.join(ROOT, 'test_reports'))
# W3（2026-11-21）：本进程内 `from 模块0_核适配层 import ...`（guardian ensure / --stop）
# 需要 modules 在 sys.path；此前依赖调用方预置 PYTHONPATH（未预置时独立跑 start_dev
# 会 ModuleNotFoundError，W3 隔离烟测实证）。此处显式补齐，子进程仍经 env PYTHONPATH。
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)
from lib import runtime_ports as _rp  # noqa: E402

# W3/W4 单点（阈值 / 落点 / 停止权 / full 端口族 / 实例隔离 env）：
# 双通道导入——模块目录已在 sys.path 时直接导入；否则把模块目录加入 sys.path 后再导入
# （不触发包 `__init__` 的较重依赖）。**不改变**既有 `from 模块0_核适配层 import ...`
# 的运行时路径机制。
try:
    import guardian_config  # noqa: E402
except ImportError:  # pragma: no cover —— 仅 root 在 sys.path（脚本直跑 / 单测）时
    _ADAPTER_DIR = os.path.join(MODULES_DIR, '模块0_核适配层')
    if _ADAPTER_DIR not in sys.path:
        sys.path.insert(0, _ADAPTER_DIR)
    import guardian_config  # noqa: E402,F811

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'

# F701（2026-11-17，变更档 20261117_模块0_start_dev默认新核与旧核参数.md）：
# 默认核后端 = prokaryon（新核，`modules/模块i_EurekaProkaryon/session/server.py`，
# 健康端点 `GET /healthz` 200）；旧核（opencode, 4096）仅在显式
# `--kernel-backend opencode` / `--legacy-kernel` 时使用。
KERNEL_BACKENDS = ('prokaryon', 'opencode')
PROKARYON_DIR = os.path.join(MODULES_DIR, '模块i_EurekaProkaryon')
PROKARYON_SERVER = os.path.join(PROKARYON_DIR, 'session', 'server.py')
PROKARYON_DEFAULT_PORT = int(guardian_config.FULL_MODE_PORT_BASE['kernel'])  # 23336（单点）
PROKARYON_DEFAULT_TRUTH_DB = os.path.join(PROKARYON_DIR, 'data', 'truth_eureka.db')
PROKARYON_DEFAULT_CONTRACT = os.path.join(PROKARYON_DIR, 'contracts', 'provider_contract.json')
PROKARYON_DEFAULT_MODEL_REF = 'Cherry-deepseek/deepseek-v4-flash'
PROKARYON_KERNEL_DEFAULT_MODEL = 'deepseek:deepseek-flash'
# dev-58（2026-11-18）：新核 `GET /session` 的 `limit` 合法域 = 1..200；cherry 核镜像
# 缺口自愈默认 `EUREKA_KERNEL_MIRROR_LEGACY_LIMIT=3000` ⇒ prokaryon 上恒 400、gap heal
# 静默失效。仅 prokaryon 后端 cap 200；旧核（opencode）路径不注入、逐字不变。
PROKARYON_KERNEL_MIRROR_LEGACY_LIMIT = '200'
PROKARYON_WAIT_DEADLINE_S = 90.0
PROKARYON_WAIT_STALL_S = 30.0
OPENCODE_PROVIDER_CONFIG = os.path.join(
    os.path.expanduser('~'), '.config', 'opencode', 'opencode.json')

# AEP 默认 = adaptive（min_shards=1 / max_shards=8 / target_sessions_per_shard=16 /
# avail_floor_mb=6144，见 aep/pool.py:130-150）。prokaryon 路径**不得**注入或继承任何
# 改变该默认的覆盖变量（否则 16/shard × 8 shards 资源门失效）。
AEP_OVERRIDE_KEYS = (
    'AEP_MODE', 'EUREKA_AEP_MODE',
    'AEP_MIN', 'EUREKA_AEP_MIN_SHARDS',
    'AEP_MAX', 'EUREKA_AEP_MAX_SHARDS',
    'AEP_TARGET', 'EUREKA_AEP_TARGET_SHARDS',
    'AEP_TARGET_SHARDS', 'EUREKA_AEP_TARGET_SESSIONS_PER_SHARD',
    'AEP_TARGET_SESSIONS_PER_SHARD',
)


class KernelArgError(ValueError):
    """核后端 / 新核口参数非法（fail-loud，非零退出）。"""


class IsolationArgError(ValueError):
    """`EUREKA_ISOLATION` 非法（fail-loud：打印 ERROR + 退出码 2，不 spawn）。"""


class ProviderConfigError(RuntimeError):
    """provider 配置读取失败（malformed / 不可读；消息与日志绝不含 key 明文）。"""


class ProviderCredentialAbsent(ProviderConfigError):
    """provider 凭据缺失/为空（默认 fail-closed；仅 `--allow-no-provider` 显式 opt-in）。"""


class ProkaryonStartError(RuntimeError):
    """prokaryon 新核不可用（口被占非健康核 / 自起失败 / 等待超时 / stall）。"""


T0 = time.time()
LOG_TO_STDOUT = True  # --json 机器可读输出时置 False（父进程只输出单个 JSON）

# runtime_ports 落点（单点；测试可 monkeypatch 到 tmp 目录，不触真实证据面）。
TEST_REPORTS_DIR = os.path.join(ROOT, 'test_reports')
INSTANCES_DIR = os.path.join(TEST_REPORTS_DIR, 'instances')


# ---------------------------------------------------------------------------
# 2026-11-20（变更档 20261120_模块0_start_dev无痛启动与HSG托管.md）：
# 默认 detached 启动 + 实例状态 + 幂等 + HSG 托管。
# 目标：人类 / agent 任一方式启动都不长期占用命令；重复启动不误杀；异常精确清理自有进程。
# ---------------------------------------------------------------------------
SELF_PATH = os.path.abspath(__file__)
STATE_SCHEMA = 'eureka-start-dev-state/v1'
PARENT_RESULT_SCHEMA = 'eureka-start-dev-parent-result/v1'
HSG_STATE_SCHEMA = 'eureka-hsg-state/v1'
DETACH_PARENT_DEADLINE_S = 120.0   # 父等待 child 健康上限（契约）
DETACH_PARENT_STALL_S = 30.0       # 父观测无进展上限（契约）
DETACH_POLL_S = 0.5
HSG_DEFAULT_PORT = int(guardian_config.HSG_PATHS['default_port'])  # 8779（单点）
HSG_READY_TIMEOUT_S = 15.0         # HSG spawn 后等待 /api/summary 200（短步进，不拖 dev）
STARTUP_DEADLINE_S = 300.0         # child 启动总时限（代码级；端口等待不得超过）
STATE_HEARTBEAT_S = 10.0           # state.updatedAt 心跳（父 stall 判定不依赖日志）
DETACHED_PROCESS = 0x00000008 if os.name == 'nt' else 0
CREATE_NEW_PROCESS_GROUP = 0x00000200 if os.name == 'nt' else 0


def hsg_port():
    """HSG 星轨端口：单点 `guardian_config.hsg_port()`（缺省 8779；`EUREKA_HSG_PORT` 覆盖）。

    shared 模式无 env 时仍逐字等价 8779；越界/单点不可用时回落同一默认值。
    """
    try:
        port = guardian_config.hsg_port()
    except Exception:  # noqa: BLE001 —— 单点不可用时保持缺省（不改现状）
        return HSG_DEFAULT_PORT
    return port if 1 <= port <= 65535 else HSG_DEFAULT_PORT


def resolve_isolation(env=None):
    """隔离模式：`shared`（默认）| `full`（`EUREKA_ISOLATION`）；非法 → IsolationArgError。"""
    try:
        return guardian_config.isolation_mode(env)
    except ValueError as exc:
        raise IsolationArgError(str(exc)) from None


def _isolation_or_shared():
    """已解析路径之外的宽容读取（非法 env 已在启动入口 fail-loud，不在热路径抛）。"""
    try:
        return resolve_isolation()
    except IsolationArgError:
        return 'shared'


def expected_bridge_port(isolation=None):
    """本实例**期望桥口**：full = base+offset（独占）；shared = 钉 base（共享）。"""
    isolation = isolation or _isolation_or_shared()
    if isolation == 'full':
        return _rp.base('bridge')
    return _rp.base_no_offset('bridge')


def hsg_disabled():
    """`EUREKA_HSG_DISABLE=1` → 显式禁用 HSG 星轨（不 spawn、不 attach；dev 不受影响）。"""
    return os.environ.get('EUREKA_HSG_DISABLE') == '1'


def preflight_stop_requested():
    """测试钩子：provider 预检通过后、任何 kernel/bridge/dev spawn 之前停止（无副作用验证）。"""
    return os.environ.get('EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT') == '1'


def instance_dir(tag):
    return os.path.join(INSTANCES_DIR, tag)


def state_path(tag):
    return os.path.join(instance_dir(tag), 'start_dev_state.json')


def parent_result_path(tag):
    return os.path.join(instance_dir(tag), 'start_dev_parent_result.json')


def hsg_state_path(port):
    """HSG 状态文件：单点 `guardian_config.hsg_state_path()`（缺省 instances/hsg_<port>.json）。"""
    try:
        return guardian_config.hsg_state_path(port)
    except Exception:  # noqa: BLE001 —— 单点不可用时回落同口径路径（不改现状）
        return os.path.join(INSTANCES_DIR, f'hsg_{int(port)}.json')


def runtime_ports_path_for_tag(tag, state=None):
    """本 tag 的 runtime_ports 落点（state 记录优先；否则按 tag 推导）。"""
    if state and state.get('runtimePorts'):
        return state['runtimePorts']
    name = 'runtime_ports.json' if tag == 'dev-default' else f'runtime_ports_{tag}.json'
    return os.path.join(TEST_REPORTS_DIR, name)


def cleanup_stale_runtime_ports(log_fn=None, test_dir=None):
    """清理 pid 已死的 `runtime_ports*.json`（不递归；避开 archive 子目录）。

    判定纪律：
      - 仅扫 `test_dir/runtime_ports*.json`（顶层，不递归）；
      - `pid` 必须为 int 且 `_pid_alive` 明确为 False 才删除；
      - `pid` 缺失 / 非法 / 不可判定 → **保留**（不猜测）；
      - 跳过本 tag 文件（含 `runtime_ports.json` 的 dev-default 自身）。
    返回被删除的文件路径列表。
    """
    import glob as _glob
    test_dir = test_dir or TEST_REPORTS_DIR
    own_tag = _rp.instance_tag()
    own_name = ('runtime_ports.json' if own_tag == 'dev-default'
                else f'runtime_ports_{own_tag}.json')
    removed = []
    for path in sorted(_glob.glob(os.path.join(test_dir, 'runtime_ports*.json'))):
        if not os.path.isfile(path):
            continue
        name = os.path.basename(path)
        if name == own_name:
            continue
        obj = read_json_file(path)
        if not isinstance(obj, dict):
            continue
        if obj.get('instanceTag') == own_tag:
            continue
        pid = obj.get('pid')
        if isinstance(pid, bool) or not isinstance(pid, int):
            continue
        if _pid_alive(pid):
            continue
        try:
            os.remove(path)
            removed.append(path)
        except OSError:
            continue
    if removed and log_fn:
        log_fn(f'runtime_ports 清理：删除 {len(removed)} 个死 pid 投影 {removed}')
    return removed


def unlink_own_runtime_ports(tag, rp_path):
    """删除本 tag 的 runtime_ports 投影（`instanceTag == tag` 或文件名恰为本 tag 文件）。"""
    if not rp_path or not os.path.isfile(rp_path):
        return False
    obj = read_json_file(rp_path) or {}
    name = os.path.basename(rp_path)
    own_name = ('runtime_ports.json' if tag == 'dev-default'
                else f'runtime_ports_{tag}.json')
    if obj.get('instanceTag') != tag and name != own_name:
        return False
    try:
        os.remove(rp_path)
        return True
    except OSError as exc:
        log(f'runtime_ports 清理失败（WARN，不阻断）：{rp_path}：{exc}', 'WARN')
        return False


def _create_instance_guard_dirs(env):
    """full 隔离：为本实例守护/寻址落点创建目录（`*_DIR` 建自身，其余建父目录）。"""
    for key, value in (env or {}).items():
        if not isinstance(value, str) or not value:
            continue
        try:
            if key.endswith('_DIR'):
                os.makedirs(value, exist_ok=True)
            else:
                parent = os.path.dirname(value)
                if parent:
                    os.makedirs(parent, exist_ok=True)
        except OSError:
            continue


class InstanceLock(object):
    """同 offset 跨进程互斥锁（`test_reports/instances/<tag>/.instance.lock`）。

    Windows = `msvcrt.locking(LK_NBLCK, 1)`；POSIX = `fcntl.flock(LOCK_EX|LOCK_NB)`。
    持有时写入 `{"pid","tag","acquiredAt"}`；获取失败不伪造、不重试。两种隔离模式都启用。
    """

    def __init__(self, tag, path=None):
        self.tag = tag
        self.path = path or os.path.join(instance_dir(tag), '.instance.lock')
        self._fd = None
        self._locked = False
        # Windows 字节锁会阻塞对锁定区间的读取；锁在高偏移（内容区之外），使 holder pid
        # 可被其他进程/本进程只读诊断读取，同时保持互斥语义。
        self._lock_offset = 1 << 20

    def acquire(self):
        if self._locked:
            return False
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        try:
            fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        except OSError:
            return False
        try:
            if os.name == 'nt':
                import msvcrt
                os.lseek(fd, self._lock_offset, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            try:
                os.close(fd)
            except OSError:
                pass
            return False
        self._fd = fd
        self._locked = True
        payload = json.dumps({'pid': os.getpid(), 'tag': self.tag,
                              'acquiredAt': now_iso()})
        raw = payload.encode('utf-8')
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            os.write(fd, raw)
            os.ftruncate(fd, len(raw))
        except OSError:
            pass
        return True

    def release(self):
        fd = self._fd
        self._fd = None
        was_locked = self._locked
        self._locked = False
        if fd is None:
            return
        try:
            if was_locked:
                if os.name == 'nt':
                    import msvcrt
                    os.lseek(fd, self._lock_offset, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    def holder_pid(self):
        obj = read_json_file(self.path)
        if not isinstance(obj, dict):
            return None
        pid = obj.get('pid')
        return pid if isinstance(pid, int) and not isinstance(pid, bool) else None

    def __enter__(self):
        if not self.acquire():
            raise RuntimeError(f'instance lock busy: {self.path}')
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()
        return False


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


def read_json_file(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def atomic_write_json(path, payload):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


class ServiceState(object):
    """本实例启动状态（原子写 + 心跳）——供父进程握手、`--status`、`--stop` 与诊断消费。

    纪律：只写本实例目录；不承载核/桥/共享面真相（那是 sidecar / lease / runtime_ports）。
    """

    def __init__(self, tag, offset):
        self.tag = tag
        self.offset = int(offset)
        self.path = state_path(tag)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self.data = {
            'schema': STATE_SCHEMA,
            'tag': tag,
            'offset': self.offset,
            'status': 'starting',
            'phase': 'init',
            'pid': os.getpid(),
            'child_pid': os.getpid(),
            'parent_pid': os.getppid(),
            'detached': os.environ.get('EUREKA_START_DEV_DETACHED_CHILD') == '1',
            'startedAt': now_iso(),
            'updatedAt': now_iso(),
            'ports': {},
            'bridge': {},
            'kernel': {},
            'hsg': {},
            'logs': {},
            'warnings': [],
            'error': None,
        }

    def update(self, **fields):
        with self._lock:
            self.data.update(fields)
            self.data['updatedAt'] = now_iso()
            atomic_write_json(self.path, dict(self.data))

    def warn(self, message):
        with self._lock:
            warnings = list(self.data.get('warnings') or [])
            if message not in warnings:
                warnings.append(message)
            self.data['warnings'] = warnings
            self.data['updatedAt'] = now_iso()
            atomic_write_json(self.path, dict(self.data))

    def fail(self, message):
        with self._lock:
            self.data['status'] = 'failed'
            self.data['error'] = str(message)
            self.data['updatedAt'] = now_iso()
            atomic_write_json(self.path, dict(self.data))

    def finish(self, status, error=None):
        with self._lock:
            self.data['status'] = status
            self.data['phase'] = 'done'
            self.data['error'] = error
            self.data['updatedAt'] = now_iso()
            atomic_write_json(self.path, dict(self.data))

    def _heartbeat(self):
        while not self._stop.wait(STATE_HEARTBEAT_S):
            try:
                self.update()
            except OSError:
                return

    def start_heartbeat(self):
        self._thread = threading.Thread(
            target=self._heartbeat, daemon=True, name='start-dev-state-heartbeat')
        self._thread.start()

    def stop_heartbeat(self):
        self._stop.set()



def log(msg, level='INFO'):
    elapsed = time.time() - T0
    line = f"{datetime.datetime.now():%H:%M:%S} [{level}] (+{elapsed:6.1f}s) {msg}"
    if LOG_TO_STDOUT:
        print(line, flush=True)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


# 2026-09-26 弹窗风暴修复（T9-A.8 中断事故）：
# 旧实现 port_owner 每次调用 spawn 一个可见 powershell 进程，wait_port 以 0.5s 间隔轮询
# = dev 启动卡顿时每秒弹 2 个 PowerShell 窗口（实测弹窗风暴，ledger/20 器械缺陷登记）。
# 修复原则：热路径（轮询）零子进程——纯 socket 探测；冷路径（清场）单次 netstat/taskkill
# 且全部 CREATE_NO_WINDOW。改前快照：.trae/documents/archive/assets/20260926_start_dev_弹窗风暴修复前快照.py
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0


def port_listening(port, timeout_s=0.3):
    """端口是否 LISTENING（纯 socket，零子进程——wait_port 轮询热路径专用）。

    F21 R9-3：timeout_s 参数化——过载场景（health 已实证 645~2406ms）下 0.3s
    连接探测假阴性是 16:33 误判链条的一环；attach/清场判定处可放宽（见
    probe_shared_bridge 2.0s）。
    """
    import socket
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=timeout_s):
            return True
    except OSError:
        return False


def port_owner(port):
    """返回监听该端口的 PID，无则 None（单次 netstat，CREATE_NO_WINDOW——仅清场冷路径用）。"""
    # 20261004_模块0_start_dev编码兼容修复：显式 encoding + errors —— agent / 自动化终端会注入
    # PYTHONUTF8=1，此时 text=True 按 utf-8 解码中文版 Windows 的 GBK netstat 输出会抛
    # UnicodeDecodeError（见 .trae/documents/20261004_模块0_start_dev编码兼容修复.md）。
    # netstat 解析只需 ASCII 记号（TCP / LISTENING / 端口 / PID），ASCII 字节在任何编码下一致，
    # GBK 中文被 replace 不影响解析。显式编码使行为与 PYTHONUTF8 解耦、确定可复现。
    out = subprocess.run(
        ['netstat', '-ano'], capture_output=True, text=True,
        encoding='utf-8', errors='replace',
        creationflags=_NO_WINDOW).stdout
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].startswith('TCP')
                and parts[1].endswith(f':{port}') and parts[3] == 'LISTENING'):
            return int(parts[4])
    return None


def kill_port_tree(port):
    pid = port_owner(port)
    if pid:
        log(f'清场：端口 {port} 被 PID {pid} 占用，整树终止')
        subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'],
                       capture_output=True, creationflags=_NO_WINDOW)


ALL_SCOPE_DEPRECATION = (
    '--scope=all 的按名全局清场已废弃，现仅按本实例端口 owner 精确清理'
    '（与 --scope=instance 等价）；不会再按镜像名杀 node/electron。')


def emit_scope_all_deprecation(log_fn=None):
    """`--scope=all` 兼容别名：只发迁移提示，不做任何按名清场；返回提示文本（可单测）。"""
    msg = ALL_SCOPE_DEPRECATION
    if log_fn is not None:
        log_fn(msg, 'WARN')
    return msg


def cleanup(ports, scope='instance', log_fn=None):
    """按**本实例端口**清场（E59）：只按端口 owner 精确终止本实例进程。

    `scope='all'` 仅为**兼容别名**，语义等于 `'instance'`；旧「按名全局清场」已废弃，
    调用时打印迁移提示（`AGENTS.md §4.15`：禁止按进程名杀他路实例）。
    """
    for p in ports:
        kill_port_tree(p)
    if scope == 'all':
        emit_scope_all_deprecation(log_fn or log)
    time.sleep(1)


def wait_port(port, timeout_s, label, proc=None):
    """端口就绪等待（**纯 socket 热路径**，零 netstat 子进程）。

    `proc`（可选）= 被监视的 dev 进程；其提前退出时立即早停（不再白等 180s）。
    """
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        if port_listening(port):
            log(f'{label} 就绪（端口 {port} LISTENING）')
            return True
        if proc is not None and proc.poll() is not None:
            log(f'{label} 等待中止：dev 进程已退出（exit={proc.returncode}）', 'ERROR')
            return False
        time.sleep(0.5)
    log(f'{label} 等待超时（{timeout_s}s，端口 {port} 未监听）', 'ERROR')
    return False


def wait_port_any(ports, timeout_s, label, proc=None):
    """API Server 端口动态化等待——候选口随端口谱（配置口被占自动顺延 +1）。"""
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        for p in ports:
            if port_listening(p):
                others = [x for x in ports if x != p]
                log(f'{label} 就绪（实际端口 {p} LISTENING；候选 {ports}——'
                    f'真实口以 runtime_ports.json / 日志 started 行为准，其余候选 {others} 非预期监听属另一进程）')
                return True
        if proc is not None and proc.poll() is not None:
            log(f'{label} 等待中止：dev 进程已退出（exit={proc.returncode}）', 'ERROR')
            return False
        time.sleep(0.5)
    log(f'{label} 等待超时（{timeout_s}s，候选端口 {ports} 均未监听）', 'ERROR')
    return False


def wait_api_ready(ports, timeout_s, label, proc=None, rp_path=None):
    """等 API Server 实际口就绪：候选 = 谱口/+1 + `runtime_ports` 实际口（E59 权威）。

    2026-11-20：实例 userData 持久化可能把 API 口顺延到 +2 以外（实测 dev-71 → 23407），
    仅查固定两个候选会永久误判未就绪。`runtime_ports_<tag>.json` 由 electron 在 bind 后
    写入实际口，作为**热路径只读来源**（不 spawn 子进程）。
    """
    candidates = {int(ports['api']), int(ports['api']) + 1}
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        if rp_path:
            obj = read_json_file(rp_path)
            actual = ((obj or {}).get('ports') or {}).get('api')
            if isinstance(actual, int) and not isinstance(actual, bool):
                candidates.add(actual)
        for p in sorted(candidates):
            if port_listening(p):
                log(f'{label} 就绪（实际端口 {p} LISTENING；候选 {sorted(candidates)}）')
                return p
        if proc is not None and proc.poll() is not None:
            log(f'{label} 等待中止：dev 进程已退出（exit={proc.returncode}）', 'ERROR')
            return None
        time.sleep(0.5)
    log(f'{label} 等待超时（{timeout_s}s，候选端口 {sorted(candidates)} 均未监听）', 'ERROR')
    return None


def http_ok(url, timeout_s=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return r.status < 500
    except Exception:
        return False


# F14d/SB8·F-1 批4（E2/E4）：编排层读「实际口权威」——桥 sidecar（bridge_instance.json）。
# 与桥写方 / TS 消费方 / 探针共读同一 env（EUREKA_BRIDGE_SIDECAR_PATH）。
def bridge_sidecar_path(env):
    """本实例桥 sidecar 绝对路径（每实例唯一；env 优先，缺省 <EUREKA_BRIDGE_LOG_DIR>/bridge_instance.json）。"""
    p = env.get('EUREKA_BRIDGE_SIDECAR_PATH')
    if p:
        return p
    log_dir = env.get('EUREKA_BRIDGE_LOG_DIR') or os.path.join(
        MODULES_DIR, '模块0_核适配层', 'data', 'logs')
    return os.path.join(log_dir, 'bridge_instance.json')


def read_bridge_sidecar(path):
    """读 sidecar；缺席/损坏/未就绪（ready!=true 或 bridgePort 非数字）→ None（不伪造）。"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(obj, dict) or obj.get('ready') is not True:
        return None
    port = obj.get('bridgePort')
    if isinstance(port, bool) or not isinstance(port, int):
        return None
    return obj


def wait_bridge_sidecar(path, timeout_s, label='桥接 sidecar'):
    """等 sidecar 就绪（含**实际口**）；超时 = fail-loud（返回 None，不以期望口冒充就绪）。

    窗口标定（标定纪律）：桥冷启实测 <3s（bridge_guardian.py:37 注释 h1_recon §3），
    编排层取 180s（与 start_dev 端口等待同档 `start_dev.py:255-256`），安全系数 >50×。
    """
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        sc = read_bridge_sidecar(path)
        if sc:
            log(f'{label} 就绪（实际口 {sc["bridgePort"]}，pid {sc.get("pid")}，{path}）')
            return sc
        time.sleep(0.25)
    log(f'{label} 等待超时（{timeout_s}s，{path} 未就绪）——fail-loud，不以期望口冒充', 'ERROR')
    return None


def bridge_health_ok(port, timeout_s=3):
    """桥健康 = 端口 LISTENING **且** /healthz 有 HTTP 应答（防「端口活/HTTP 死」假就绪）。"""
    return bool(port) and port_listening(port) and http_ok(
        f'http://127.0.0.1:{port}/healthz', timeout_s)


def refresh_runtime_ports_bridge(rp_path, bridge_port, log_fn=None):
    """F21 R9 弹窗批残余 b（2026-10-07，变更档 20261007_模块0_实例侧车attach刷新修复.md）：
    attach 后把 runtime_ports 的 bridge 字段刷新为 live 实际口。

    背景：实例目录按 tag 复用时，旧世代 runtime_ports_<tag>.json 的 ports.bridge 指
    死桥（dev-100 实测 stale=8771，实际共享桥=8770）；blackbox 等消费方经
    runtime_ports.discover_bridge() 读到死口 → 桥状态失明。electron 主进程起动后
    buildRuntimePorts 会以 sidecar 镜像重写全量，本函数闭合「attach ~ electron 落盘」
    之间的诊断空窗。合并写：只动 ports.bridge / asOf 两键，其余键原样保留（消费方
    契约不破坏）；原子写（tmp+os.replace，与桥写方同法）；写失败 = WARN 显式
    （诊断面降级，不阻断启动）。
    """
    cur = {}
    try:
        with open(rp_path, 'r', encoding='utf-8') as f:
            cur = json.load(f)
        if not isinstance(cur, dict):
            cur = {}
    except (OSError, ValueError):
        cur = {}
    ports = cur.get('ports') if isinstance(cur.get('ports'), dict) else {}
    try:
        ports['bridge'] = int(bridge_port)
    except (TypeError, ValueError):
        if log_fn:
            log_fn(f'runtime_ports 刷新跳过：bridge_port 非法（{bridge_port!r}）', 'WARN')
        return
    cur['ports'] = ports
    cur['asOf'] = datetime.datetime.now().astimezone().isoformat()
    tmp_path = rp_path + '.tmp'
    try:
        os.makedirs(os.path.dirname(rp_path), exist_ok=True)
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(cur, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, rp_path)
    except OSError as exc:
        if log_fn:
            log_fn(f'runtime_ports 刷新失败（诊断面降级，不阻断）：{exc}', 'WARN')


def refresh_runtime_ports_kernel(rp_path, kernel_port, log_fn=None):
    """prokaryon 后端：把 `runtime_ports.ports.kernel` 刷为**实际新核口**。

    背景：cherry `buildRuntimePorts` 的 shared kernel 只写 lease 投影
    （portSpectrum.ts:740-771）；prokaryon 无 lease ⇒ electron 写 `null`。
    合并写（只动 `ports.kernel` / `asOf`，其余键原样保留）+ 原子替换（tmp +
    os.replace，与桥刷新同法）；失败 = WARN（诊断面降级，不阻断启动）。
    """
    cur = {}
    try:
        with open(rp_path, 'r', encoding='utf-8') as f:
            cur = json.load(f)
        if not isinstance(cur, dict):
            cur = {}
    except (OSError, ValueError):
        cur = {}
    ports = cur.get('ports') if isinstance(cur.get('ports'), dict) else {}
    try:
        ports['kernel'] = int(kernel_port)
    except (TypeError, ValueError):
        if log_fn:
            log_fn(f'runtime_ports 刷新跳过：kernel_port 非法（{kernel_port!r}）', 'WARN')
        return
    cur['ports'] = ports
    cur['asOf'] = datetime.datetime.now().astimezone().isoformat()
    tmp_path = rp_path + '.tmp'
    try:
        os.makedirs(os.path.dirname(rp_path), exist_ok=True)
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(cur, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, rp_path)
    except OSError as exc:
        if log_fn:
            log_fn(f'runtime_ports 刷新失败（诊断面降级，不阻断）：{exc}', 'WARN')


def wait_bridge_health_barrier(port, timeout_s=60, interval_s=2, log_fn=None):
    """P1 桥就绪屏障（F21 R9-2β G4，2026-10-07，变更档 20261007_模块0_R9拉起黑框与桥就绪屏障.md）。

    背景（R9-2α inv P1-6 定谳）：baseline 13:26 重启后 8770 空窗 30min——旧桥过载
    假死（口在/HTTP 死），guardian 正确不动它（skipped_occupied），空窗期无屏障无
    标注。本屏障：`bridge_health_ok` 失败后有界重试，仍失败 → 返回 False（调用方
    ERROR 显式标注后继续——attach 模式下桥属他实例，退出无济于事且误杀 dev）。

    窗口标定：60s = guardian 重起最坏周期（检测 5s + 退避 ≤30s + 冷启 <3s）× ~1.7
    安全系数；复检间隔 2s 与 guardian 探活周期解耦。
    """
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if bridge_health_ok(port):
            return True
        time.sleep(interval_s)
    return False


def resolve_self_iteration(flag_self_iteration):
    """M2（2026-10-08，F21 M1 A-2）：SI 形态判定单一化——flag 或 env 任一命中即自迭代。

    修复 env-only 混合态：仅 EUREKA_SELF_ITERATION=1 而无 --self-iteration flag 时，
    旧实现 bridge_mode 只看 argparse flag ⇒ 桥/核 attach 共享（8770/4096）、XDG 不注入
    （与 STARTUP 宣称不符；F21 M1 隔离审计 §e-1 活体实证）。本函数统一判据后，env-only
    亦走完整 SI 路径（桥独占 + 四 XDG + 完整两套），与 TS 侧 isSelfIteration()（读 env）
    对齐。变更档：.trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md。
    """
    return bool(flag_self_iteration) or os.environ.get('EUREKA_SELF_ITERATION') == '1'


def resolve_bridge_mode(self_iteration):
    """U-4（人类 2026-10-02）模式判定：
    - self-iteration -> 'self-iteration'：完整两套，桥独占（scan+offset）。
    - 否则 -> 'shared'：普通多开共享核/桥（检测已健康桥 -> attach 复用；不各自起桥）。
    """
    return 'self-iteration' if self_iteration else 'shared'


def _kernel_port_alive(port, timeout_s=3.5):
    """核口活性探测：GET /api/health 200（opencode serve 既定健康端点）。

    **判据修正（F21 fixf 2026-10-07 实弹暴露）**：原用 http_ok(`GET /` <500)——
    实机核的 GET / 返回 403（urllib 抛 HTTPError → False）⇒ 探测恒假 ⇒ 解析落
    「基口兜底」（dev-300 spawn 期实证）。改用 /api/health == 200。
    timeout 3.5s = R9 过载实录 2406ms x ~1.45 安全系数（R9-3 同源教训）。
    """
    try:
        with urllib.request.urlopen(
                f'http://127.0.0.1:{port}/api/health', timeout=timeout_s) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001 —— 探测失败 = 非活核（不伪造）
        return False


def _kernel_lease_path():
    """D15 lease 路径：env `EUREKA_KERNEL_LEASE_PATH` 优先，否则 W2 默认落点。"""
    env_path = os.environ.get('EUREKA_KERNEL_LEASE_PATH')
    if env_path:
        return env_path
    return os.path.join(ROOT, 'modules', '模块0_核适配层', 'data', 'logs', 'kernel_instance.json')


def _pid_alive(pid):
    """PID 存活判定（psutil 缺失时用 Win32 OpenProcess 兜底；仍不可判定 → False）。"""
    try:
        import psutil
        return bool(psutil.pid_exists(int(pid)))
    except Exception:  # noqa: BLE001
        pass
    if pid is None:
        return False
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if os.name == 'nt':
        try:
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _read_kernel_lease():
    """读 lease；缺席/损坏/非 kernel_lease → None（不伪造）。"""
    try:
        with open(_kernel_lease_path(), 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(obj, dict) or obj.get('kind') != 'kernel_lease':
        return None
    return obj


def _kernel_guard_path():
    """f36 W3：guard pidfile 路径（env 优先，否则 W2 默认落点）。"""
    env_path = os.environ.get('EUREKA_KERNEL_STANDALONE_GUARD_PATH')
    if env_path:
        return env_path
    return os.path.join(ROOT, 'test_reports', 'kernel_standalone_guard.json')


def _read_kernel_guard():
    """读 guard pidfile；缺席/损坏/非 kernel_standalone_guard → None（不伪造）。"""
    try:
        with open(_kernel_guard_path(), 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(obj, dict) or obj.get('kind') != 'kernel_standalone_guard':
        return None
    return obj


def _env_truthy(name):
    """env 布尔开关（1/true/yes/on 视为真；其余/缺省为假）。"""
    return str(os.environ.get(name, '')).strip().lower() in ('1', 'true', 'yes', 'on')


def _classify_guard_freshness(now_ms, heartbeat_ms, poll_interval_ms):
    """互斥三段（fresh/stale_warn/blind）——优先复用 W2 `kernel_guardian.classify_freshness`。

    极小兜底（仅在 import 失败时）：与 W2 同语义 `d<=2*poll` / `<=3*poll` / `>3*poll`，
    缺失心跳 = blind。生产路径以 W2 实现为唯一口径。
    """
    try:
        from 模块0_核适配层.kernel_guardian import classify_freshness
        return classify_freshness(now_ms, heartbeat_ms, poll_interval_ms)
    except Exception:  # noqa: BLE001 —— guard 模块不可导入时仍可启动（D11=A）
        if not isinstance(heartbeat_ms, (int, float)) or heartbeat_ms <= 0:
            return 'blind'
        poll = max(1, int(poll_interval_ms or 5000))
        delta = max(0, int(now_ms - heartbeat_ms))
        if delta <= 2 * poll:
            return 'fresh'
        if delta <= 3 * poll:
            return 'stale_warn'
        return 'blind'


def probe_kernel_guard(log_fn=None):
    """f36 W3：只读探测独立 kernel guard（不启动/不停止/不触发 respawn）。

    返回 `{present, alive, freshness, pid, heartbeatAtMs, pollIntervalMs, path}`。
    `freshness` 取 W2 三段语义；pidfile 存在但 pid 不存活 → 视为看护失明（blind）。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    path = _kernel_guard_path()
    record = _read_kernel_guard()
    now_ms = int(time.time() * 1000)
    if record is None:
        _log(f'kernel guard 未检测到（{path}）——看护失明；本脚本不自动拉起核（D11=A，WARN 继续）', 'WARN')
        return {'present': False, 'alive': False, 'freshness': 'blind', 'pid': None,
                'heartbeatAtMs': None, 'pollIntervalMs': None, 'path': path}

    pid = record.get('pid')
    alive = _pid_alive(pid) if pid is not None else False
    heartbeat = record.get('heartbeatAtMs')
    poll_ms = record.get('pollIntervalMs')
    freshness = _classify_guard_freshness(now_ms, heartbeat, poll_ms) if alive else 'blind'
    if alive and freshness == 'fresh':
        _log(f'kernel guard 在线：pid={pid} freshness=fresh（heartbeat={heartbeat}）')
    elif alive:
        _log(f'kernel guard pid={pid} 心跳 {freshness}——看护可信度下降（D7=A：核仍可用）', 'WARN')
    else:
        _log(f'kernel guard pidfile 陈旧（pid={pid} 不存活）——视为无 guard（看护失明）', 'WARN')
    return {'present': True, 'alive': alive, 'freshness': freshness, 'pid': pid,
            'heartbeatAtMs': heartbeat, 'pollIntervalMs': poll_ms, 'path': path}


def evaluate_kernel_startup(kernel_port, guard, require_kernel=False, log_fn=None):
    """f36 W3/D11：启动期核可用性判定（不拉起核）。

    - 核健康 + guard fresh → INFO「由独立 guard 托管」；
    - 核健康 + guard 缺席/stale/blind → WARN「看护失明（核仍可用，D7=A）」；
    - 核不健康/absent → WARN + 指引；`require_kernel=True` 时 fail-loud（返回 False）。
    返回 True = 继续启动；False = 退出（仅 --require-kernel）。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    guard_fresh = bool(guard.get('present') and guard.get('alive') and guard.get('freshness') == 'fresh')
    if kernel_port is None:
        _log('opencode 核：absent（lease 与 canonical 4096 均不可用）——请先启动 kernel guardian'
             '（python -m 模块0_核适配层.u0_kernel_standalone，STARTUP.md §二）；本脚本不自动拉起（D11=A）',
             'WARN')
        if require_kernel:
            _log('--require-kernel：核不可用 → fail-loud 退出', 'ERROR')
            return False
        return True

    if _kernel_port_alive(kernel_port):
        if guard_fresh:
            _log(f'opencode 核（{kernel_port}）已就绪，由独立 kernel guard 托管'
                 f'（guard pid={guard.get("pid")}）')
        else:
            _log(f'opencode 核（{kernel_port}）已就绪，但 guard 缺席/心跳 {guard.get("freshness")}'
                 f'——看护失明（D7=A：核仍可用）', 'WARN')
        return True

    if guard_fresh:
        _log(f'opencode 核（{kernel_port}）未健康，但 guard 在线——等待其重起（本脚本不托管核）', 'WARN')
    else:
        _log(f'opencode 核（{kernel_port}）未健康且 guard 不可用——请先启动 kernel guardian'
             '（STARTUP.md §二）；本脚本不自动拉起（D11=A）', 'WARN')
    if require_kernel:
        _log('--require-kernel：核未健康 → fail-loud 退出', 'ERROR')
        return False
    return True


# ---- A′ W3（2026-11-20）：kernel guardian「守卫的守卫」——ensure（不做生命期看护） ----

# 隔离用 env → kernel_guardian CLI 参数映射（仅当 env 显式给值时转发同值）。
_KERNEL_GUARD_ENV_FLAGS = (
    ('EUREKA_KERNEL_LEASE_PATH', '--lease'),
    ('EUREKA_KERNEL_STANDALONE_GUARD_PATH', '--guard-path'),
    ('EUREKA_KERNEL_LOCK_PATH', '--lock'),
    ('EUREKA_KERNEL_LAUNCH_LOCK_PATH', '--launch-lock'),
    ('EUREKA_KERNEL_EVENTS_PATH', '--events'),
    ('EUREKA_KERNEL_BIRTH_DIR', '--birth-dir'),
    ('EUREKA_KERNEL_STDOUT_PATH', '--stdout'),
    ('EUREKA_KERNEL_STDERR_PATH', '--stderr'),
    ('EUREKA_KERNEL_GUARD_STDOUT_PATH', '--guard-stdout'),
    ('EUREKA_KERNEL_GUARD_STDERR_PATH', '--guard-stderr'),
)


def _kernel_guard_paths_from_env(env):
    """按隔离 env 构造 `kernel_guardian.GuardPaths`（缺省用 guard 默认落点）。

    注意：`u0_kernel_standalone.launch_detached` 内部以 `paths` 定位 guard pidfile /
    短锁做就绪确认；guard 子进程 env 经消毒会剔除 `EUREKA_KERNEL_LEASE_PATH` 等键，
    因此隔离路径必须经 `paths` + `guard_args` 双通道显式下发。
    """
    from 模块0_核适配层 import kernel_guardian as kg

    env = env or {}
    return kg.GuardPaths(
        lease=(env.get('EUREKA_KERNEL_LEASE_PATH') or kg.DEFAULT_LEASE_PATH),
        guard_record=(env.get('EUREKA_KERNEL_STANDALONE_GUARD_PATH')
                      or kg.DEFAULT_GUARD_PATH),
        lock=(env.get('EUREKA_KERNEL_LOCK_PATH') or kg.DEFAULT_LOCK_PATH),
        launch_lock=(env.get('EUREKA_KERNEL_LAUNCH_LOCK_PATH')
                     or kg.DEFAULT_LAUNCH_LOCK_PATH),
        reset_flag=(env.get('EUREKA_KERNEL_RESET_FLAG_PATH')
                    or kg.DEFAULT_RESET_FLAG_PATH),
        events=(env.get('EUREKA_KERNEL_EVENTS_PATH') or kg.DEFAULT_EVENTS_PATH),
        birth_dir=(env.get('EUREKA_KERNEL_BIRTH_DIR') or kg.DEFAULT_BIRTH_DIR),
        stdout=(env.get('EUREKA_KERNEL_STDOUT_PATH') or kg.DEFAULT_STDOUT_PATH),
        stderr=(env.get('EUREKA_KERNEL_STDERR_PATH') or kg.DEFAULT_STDERR_PATH),
        guard_stdout=(env.get('EUREKA_KERNEL_GUARD_STDOUT_PATH')
                      or kg.DEFAULT_GUARD_STDOUT_PATH),
        guard_stderr=(env.get('EUREKA_KERNEL_GUARD_STDERR_PATH')
                      or kg.DEFAULT_GUARD_STDERR_PATH),
    )


def _build_kernel_guard_args(env, backend, port, truth_db=None,
                             provider_contract=None, model_ref=None):
    """构造转发给 `kernel_guardian` 的 CLI 参数（backend/port + prokaryon 三件套 + 隔离覆盖）。"""
    args = ['--backend', str(backend), '--port', str(int(port))]
    if backend == 'prokaryon':
        if truth_db:
            args += ['--truth-db', str(truth_db)]
        if provider_contract:
            args += ['--provider-contract', str(provider_contract)]
        if model_ref:
            args += ['--model-ref', str(model_ref)]
    env = env or {}
    for env_key, flag in _KERNEL_GUARD_ENV_FLAGS:
        value = env.get(env_key)
        if value:
            args += [flag, str(value)]
    return args


def ensure_kernel_guardian(env, backend, port, truth_db=None, provider_contract=None,
                           model_ref=None, log_fn=None, require_kernel=False,
                           probe_fn=None, launch_fn=None):
    """A′ W3：ensure 独立 kernel guardian（**只 ensure，不做生命期看护**）。

    - 已探测到 fresh/alive guard ⇒ 不重复拉起；若其 guard record `backend` 与当前
      `kernel_backend` 不一致 ⇒ fail-loud（不得静默复用错误后端守护）。
    - 否则经 `u0_kernel_standalone.launch_detached` 全脱离拉起，有界 8s 等 pidfile。
    - **不登记 RUNTIME**（guard 不随本实例清理）；失败默认只 WARN，`require_kernel`
      时由调用方 fail-loud。

    Returns: `{ok, guardPid, reason}`。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    level = 'ERROR' if require_kernel else 'WARN'

    probe = (probe_fn or probe_kernel_guard)(log_fn=log_fn)
    if probe.get('present') and probe.get('alive'):
        record = _read_kernel_guard() or {}
        guard_backend = record.get('backend')
        if guard_backend and guard_backend != backend:
            reason = (f'kernel guard 已在运行但 backend={guard_backend!r} ≠ 期望 {backend!r}；'
                      f'不得静默复用错误后端守护——请先执行 '
                      f'`python -m 模块0_核适配层.u0_kernel_standalone --stop` 停旧守护后重试')
            _log(reason, level)
            return {'ok': False, 'guardPid': probe.get('pid'), 'reason': reason}
        _log(f'kernel guard 在线（pid={probe.get("pid")} backend={guard_backend or "unknown"}）'
             f'——不重复拉起（ensure only，不做生命期看护）')
        return {'ok': True, 'guardPid': probe.get('pid'), 'reason': 'already_running'}

    try:
        from 模块0_核适配层 import u0_kernel_standalone as u0ks
        paths = _kernel_guard_paths_from_env(env)
        guard_args = _build_kernel_guard_args(
            env, backend, port, truth_db=truth_db,
            provider_contract=provider_contract, model_ref=model_ref)
        launch = launch_fn or u0ks.launch_detached
        result = launch(paths=paths, guard_args=guard_args, wait_ready_s=8.0)
    except Exception as exc:  # noqa: BLE001 —— ensure 失败显式回报，不阻断调用方判定
        reason = f'拉起独立 kernel guard 失败：{type(exc).__name__}: {exc}'
        _log(reason, level)
        return {'ok': False, 'guardPid': None, 'reason': reason}

    reason_txt = str(result.get('reason') or '')
    ok = bool(result.get('launched')) or reason_txt == 'already_running'
    guard_pid = result.get('guardPid')
    if ok:
        _log(f'独立 kernel guard 已就绪：backend={backend} port={port} '
             f'guardPid={guard_pid} reason={reason_txt}（ensure only，不做生命期看护）')
        return {'ok': True, 'guardPid': guard_pid, 'reason': reason_txt}

    reason = f'拉起独立 kernel guard 失败（reason={reason_txt or "unknown"}）'
    _log(reason, level)
    return {'ok': False, 'guardPid': guard_pid, 'reason': reason}


def _lease_ttl_invalid(lease):
    """旁路 TTL 心跳是否判定 lease 失效（W3.1）。

    语义与 `u0_kernel_adapter._lease_ttl_invalid` 同源：TTL 文件**缺席/不可读/非
    kernel_lease_ttl → 不失效**（兼容旧 lease）；存在时要求 `leaseId` 一致且
    `now - renewedAtMs <= ttlMs`（ttlMs 取文件值，缺失/非法时回落单点 `lease_ttl_ms()`）。
    """
    lease_path = _kernel_lease_path()
    try:
        ttl_path = guardian_config.lease_ttl_path(lease_path)
    except Exception:  # noqa: BLE001
        return False
    ttl = read_json_file(ttl_path)
    if not isinstance(ttl, dict) or ttl.get('kind') != 'kernel_lease_ttl':
        return False
    if ttl.get('leaseId') != lease.get('leaseId'):
        return True
    renewed = ttl.get('renewedAtMs')
    if isinstance(renewed, bool) or not isinstance(renewed, (int, float)):
        return True
    ttl_ms = ttl.get('ttlMs')
    if isinstance(ttl_ms, bool) or not isinstance(ttl_ms, int) or ttl_ms <= 0:
        try:
            ttl_ms = guardian_config.lease_ttl_ms()
        except Exception:  # noqa: BLE001
            ttl_ms = int(guardian_config.GUARDIAN_THRESHOLDS['kernel']['lease_ttl_ms'])
    now_ms = int(time.time() * 1000)
    return (now_ms - int(renewed)) > int(ttl_ms)


def resolve_live_shared_kernel_port(log_fn=None):
    """D15（f36 W8）：shared 核口**单源消费**（lease 唯一权威 + canonical 单次探测）。

    解析顺序（唯一规则）：
      1. lease（`kernel_instance.json`：state=ready ∧ pid 活 ∧ /api/health 200）→ actualPort；
      2. lease 缺失/失效 → 探测 canonical 4096 **仅一次**；
      3. 仍失败 → `(None, "absent")`（**不注入** `EUREKA_KERNEL_PORT` / `EUREKA_KERNEL_BASE_URL`）。

    返回 `(port|None, source)`；`source ∈ {"lease", "canonical", "absent"}`。
    **禁止扫描区间、禁止读 runtime_ports 旧值兜底**（D15：回退只存在于 kernel guardian）。
    原文作废（v3/F21 旧四层链）：「env → runtime_ports → 谱扫描族 → base 兜底」。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    lease = _read_kernel_lease()
    if lease and lease.get('state') == 'ready':
        pid = lease.get('pid', lease.get('kernelPid'))
        port = lease.get('actualPort')
        if (isinstance(port, int) and not isinstance(port, bool) and port > 0
                and _pid_alive(pid) and _kernel_port_alive(port)):
            if _lease_ttl_invalid(lease):
                # W3.1：守护停写 TTL（崩溃/静默）时，陈旧 lease 不再被当作活租约。
                _log('共享核 lease 旁路 TTL 失效（过期 / leaseId 不一致）——回退 canonical 单次探测',
                     'WARN')
            else:
                owner = port_owner(port)
                if owner is not None and int(owner) != int(pid):
                    _log(f'共享核 lease 失效：lease.pid={pid} ≠ 端口 owner={owner}（不采用）', 'WARN')
                else:
                    _log(f'共享核口解析：{port}（source=lease，guard 租约 + 健康校验通过）')
                    return port, 'lease'
        _log('共享核 lease 存在但失效（state/pid/healthz 未通过）——回退 canonical 单次探测', 'WARN')
    else:
        _log('共享核 lease 缺失/不可读——回退 canonical 单次探测', 'WARN')

    if _kernel_port_alive(4096):
        _log('共享核口解析：4096（source=canonical，lease 不可用时的单次探测）')
        return 4096, 'canonical'

    _log('共享核口解析：absent（lease 与 canonical 4096 均不可用）——不注入核寻址 env，'
         '实例将按 fail-closed 语义呈现（需先启动 kernel guardian）', 'WARN')
    return None, 'absent'


def resolve_kernel_backend(explicit, legacy_flag):
    """解析核后端：显式 `--kernel-backend` 优先；否则 `--legacy-kernel`；否则默认 prokaryon。

    - `--legacy-kernel` 等价 `--kernel-backend opencode`，仅在未显式给
      `--kernel-backend` 时生效；
    - 显式 `prokaryon` + `--legacy-kernel` = 参数矛盾 → fail-loud（KernelArgError）；
    - 显式 `opencode` + `--legacy-kernel` = 语义一致，不视为冲突。
    """
    if explicit is None:
        return 'opencode' if legacy_flag else 'prokaryon'
    value = str(explicit).strip().lower()
    if value not in KERNEL_BACKENDS:
        raise KernelArgError(
            f'--kernel-backend 非法值 {explicit!r}（合法：{list(KERNEL_BACKENDS)}）')
    if legacy_flag and value != 'opencode':
        raise KernelArgError(
            '参数矛盾：--kernel-backend prokaryon 与 --legacy-kernel（= opencode）同时给出')
    return value


def resolve_prokaryon_port(env=None):
    """prokaryon 核口：`EUREKA_PROKARYON_PORT` 优先，缺省 23336；强校验 1..65535。"""
    env = os.environ if env is None else env
    raw = env.get('EUREKA_PROKARYON_PORT')
    if raw is None or raw == '':
        return PROKARYON_DEFAULT_PORT
    try:
        port = int(str(raw).strip())
    except (TypeError, ValueError):
        raise KernelArgError(
            f'EUREKA_PROKARYON_PORT 非法（{raw!r}）：必须为 1..65535 的整数') from None
    if not 1 <= port <= 65535:
        raise KernelArgError(f'EUREKA_PROKARYON_PORT 越界（{port}）：必须为 1..65535')
    return port


def provider_config_path():
    """provider 配置读取路径：`EUREKA_PROVIDER_CONFIG_PATH`（测试/诊断覆盖）> 默认。

    仅覆盖**读取路径**；key 仍然只进内存/子进程 env，不打印/不落盘。
    """
    return (os.environ.get('EUREKA_PROVIDER_CONFIG_PATH') or '').strip() \
        or OPENCODE_PROVIDER_CONFIG


def read_provider_config(path=None):
    """只读取 provider 凭据到内存（`api_key` / `base_url`）。

    **纪律**：key 只从 `~/.config/opencode/opencode.json`（或
    `EUREKA_PROVIDER_CONFIG_PATH` 覆盖路径）读取，禁止打印/落盘；
    本函数的一切错误消息与返回值都不得包含 key 明文（只报告字段名与原因）。
    凭据缺失/为空 → `ProviderCredentialAbsent`（Lane C 依赖该异常类型；由调用方决定
    fail-closed / 显式 opt-in）。
    """
    path = path or provider_config_path()
    try:
        with open(path, 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except OSError as exc:
        raise ProviderConfigError(
            f'provider 配置不可读（{path}）：{type(exc).__name__}') from None
    except ValueError as exc:
        raise ProviderConfigError(
            f'provider 配置不是合法 JSON（{path}）：{type(exc).__name__}') from None
    providers = obj.get('provider') if isinstance(obj, dict) else None
    entry = providers.get('Cherry-deepseek') if isinstance(providers, dict) else None
    if not isinstance(entry, dict):
        raise ProviderConfigError(
            'provider 配置缺少 Cherry-deepseek 条目（fail-loud，不静默降级）')
    options = entry.get('options')
    if not isinstance(options, dict) or not options:
        raise ProviderConfigError(
            'Cherry-deepseek.options 缺失/非对象（fail-loud，配置 malformed）')
    base_url = options.get('baseURL')
    if not isinstance(base_url, str) or not base_url.strip():
        raise ProviderConfigError(
            'Cherry-deepseek.options.baseURL 缺失/为空（fail-loud，配置 malformed）')
    api_key = options.get('apiKey')
    # 2026-11-20：凭据缺失/为空不再默认降级——默认 fail-closed（provider_absent），
    # 仅显式 `--allow-no-provider`（UI 诊断）放行；配置 malformed（条目/options/baseURL
    # 非法）仍属 ProviderConfigError → fail-loud。
    if not isinstance(api_key, str) or not api_key.strip():
        raise ProviderCredentialAbsent(
            'Cherry-deepseek.options.apiKey 缺失/为空（默认 fail-closed；'
            '仅显式 --allow-no-provider 允许 UI 诊断）')
    return {'api_key': api_key.strip(), 'base_url': base_url.strip().rstrip('/')}


def check_provider_preflight(args):
    """provider 预检（parent / child 共用；默认 fail-closed）。

    返回 dict：{status, provider, error, reason}
      - `present`：凭据可用；
      - `absent_by_opt_in`：凭据缺失但显式 `--allow-no-provider`（仅 UI 诊断）；
      - `failed` + `reason=provider_absent`：默认 / `--require-provider`（不 spawn）；
      - `failed` + `reason=provider_config_invalid`：malformed / 条目缺失 / baseURL 非法（fail-loud）。

    纪律：错误消息只含字段名与原因，**绝不含 key 明文**。
    """
    allow_no_provider = bool(getattr(args, 'allow_no_provider', False))
    try:
        provider = read_provider_config()
        return {'status': 'present', 'provider': provider, 'error': None, 'reason': None}
    except ProviderCredentialAbsent as exc:
        if allow_no_provider:
            return {'status': 'absent_by_opt_in', 'provider': None,
                    'error': str(exc), 'reason': None}
        return {'status': 'failed', 'provider': None,
                'error': str(exc), 'reason': 'provider_absent'}
    except ProviderConfigError as exc:
        return {'status': 'failed', 'provider': None,
                'error': str(exc), 'reason': 'provider_config_invalid'}


def resolve_prokaryon_paths(tag, env=None):
    """prokaryon 落点（truth DB / 日志 / 侧车 / provider 契约 / model ref）。

    确定性路径（供独立冒烟叶核对与精确清理）：
    - truth DB：`EUREKA_TRUTH_DB` > `<模块>/data/truth_eureka.db`
    - 日志：`EUREKA_PROKARYON_LOG_DIR` > `<root>/test_reports/logs` 下的
      `prokaryon_kernel_<tag>.log`
    - 侧车：`EUREKA_PROKARYON_SIDECAR` > 同目录 `prokaryon_kernel_<tag>.json`
    """
    env = os.environ if env is None else env
    log_dir = (env.get('EUREKA_PROKARYON_LOG_DIR') or '').strip() or os.path.join(
        ROOT, 'test_reports', 'logs')
    return {
        'truth_db': (env.get('EUREKA_TRUTH_DB') or '').strip() or PROKARYON_DEFAULT_TRUTH_DB,
        'log_dir': log_dir,
        'log_path': os.path.join(log_dir, f'prokaryon_kernel_{tag}.log'),
        'sidecar_path': (env.get('EUREKA_PROKARYON_SIDECAR') or '').strip()
                        or os.path.join(log_dir, f'prokaryon_kernel_{tag}.json'),
        'contract_path': (env.get('EUREKA_PROVIDER_CONTRACT') or '').strip()
                         or PROKARYON_DEFAULT_CONTRACT,
        'model_ref': (env.get('EUREKA_MODEL_REF') or '').strip() or PROKARYON_DEFAULT_MODEL_REF,
    }


def build_prokaryon_kernel_env(base_env, port, truth_db, provider, contract_path, model_ref):
    """构造 prokaryon 核/分片所需 env（不改 AEP 默认）。

    `aep/pool.py::_worker_environment()` 以 `dict(os.environ)` 为基底
    ⇒ 注入新核进程即可让分片 worker 继承 model runner / provider 契约 / key。
    key 只进 env，绝不写入日志或证据。
    """
    env = dict(base_env)
    env['EUREKA_KERNEL_BACKEND'] = 'prokaryon'
    env['EUREKA_KERNEL_PORT'] = str(int(port))
    env['EUREKA_KERNEL_BASE_URL'] = f"http://127.0.0.1:{int(port)}"
    # dev-51 实证：prokaryon 建会话要求 model 必填；cherry createKernelSession 不传 model。
    env['EUREKA_KERNEL_DEFAULT_MODEL'] = PROKARYON_KERNEL_DEFAULT_MODEL
    env['EUREKA_TRUTH_DB'] = truth_db
    env['EUREKA_MODEL_RUNNER'] = 'active'
    env['F701_MODEL_STREAM'] = '1'
    env['EUREKA_MODEL_REF'] = model_ref
    env['EUREKA_PROVIDER_CONTRACT'] = contract_path
    if provider:
        env['DEEPSEEK_API_KEY'] = provider['api_key']
        env.pop('EUREKA_PROVIDER_ABSENT', None)
    else:
        # provider absent：**不注入空 key / 不继承外来 key / 不伪造模型可用**。
        env.pop('DEEPSEEK_API_KEY', None)
        env['EUREKA_PROVIDER_ABSENT'] = '1'
    env['EUREKA_KERNEL_MIRROR_LEGACY_LIMIT'] = PROKARYON_KERNEL_MIRROR_LEGACY_LIMIT
    for key in AEP_OVERRIDE_KEYS:
        env.pop(key, None)
    return env


def prokaryon_health_ok(port, timeout_s=3.0):
    """prokaryon 核健康判据：`GET /healthz` 2xx（503 = 未就绪/事件面不可用）。"""
    try:
        with urllib.request.urlopen(
                f'http://127.0.0.1:{int(port)}/healthz', timeout=timeout_s) as r:
            return 200 <= int(r.status) < 300
    except Exception:  # noqa: BLE001 —— 探测失败 = 非健康核（不伪造）
        return False


def write_prokaryon_sidecar(path, payload):
    """原子写 prokaryon 核侧车（供独立冒烟叶核对与精确清理）。"""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _kill_pid_tree(pid):
    """仅按**指定 PID 树**精确清理（禁按名/按端口模糊杀）。"""
    subprocess.run(['taskkill', '/PID', str(int(pid)), '/T', '/F'],
                   capture_output=True, creationflags=_NO_WINDOW)


def _spawn_prokaryon_server(env, port, truth_db, log_path):
    """hidden 无窗自起新核：cwd=模块根，stdout/stderr 合流落明确日志文件。"""
    parent = os.path.dirname(log_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    startup = None
    if os.name == 'nt':
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0  # SW_HIDE
    log_handle = open(log_path, 'a', encoding='utf-8', errors='replace')
    try:
        return subprocess.Popen(
            [sys.executable, PROKARYON_SERVER, '--host', '127.0.0.1',
             '--port', str(int(port)), '--db', truth_db],
            cwd=PROKARYON_DIR, env=env,
            stdout=log_handle, stderr=subprocess.STDOUT,
            creationflags=_NO_WINDOW, startupinfo=startup)
    finally:
        # 子进程已继承句柄；父侧关闭避免泄漏。
        log_handle.close()


PROKARYON_SERVER_CMDLINE_MARKERS = (
    '模块i_EurekaProkaryon/session/server.py',
    'session/server.py',
)


def _norm_path(path):
    """路径归一化（大小写 / 相对段）：用于 truth_db 身份比对。"""
    return os.path.normcase(os.path.abspath(str(path)))


def _arg_after(cmdline, flag):
    """取 `--flag <value>` 的值；同时支持 `--flag=value`；缺失返回 None。"""
    for i, tok in enumerate(cmdline):
        if tok == flag and i + 1 < len(cmdline):
            return cmdline[i + 1]
        if tok.startswith(flag + '='):
            return tok.split('=', 1)[1]
    return None


def _process_cmdline(pid):
    """owner pid 的命令行（psutil；不可判定 → None，绝不伪造）。"""
    try:
        import psutil
        parts = psutil.Process(int(pid)).cmdline()
    except Exception:  # noqa: BLE001 —— psutil 缺席 / 进程已退 / 权限不足
        return None
    if not parts:
        return None
    return [str(p) for p in parts]


def _kernel_identity_ok(pid, port, truth_db, cmdline_fn=None):
    """复用前核身份校验（fail-loud 语义的判据函数）。

    必须同时满足：① cmdline 指向 prokaryon `session/server.py`；② `--port <port>`
    与待复用口一致；③ `--db <truth_db>` 归一化后与传入 truth_db 相等。
    任一不可判定（pid 缺失 / cmdline 读不到 / 参数缺失）→ False：**不得盲目复用未知核**。
    """
    cmdline_fn = cmdline_fn or _process_cmdline
    if not pid:
        return False
    try:
        cmdline = cmdline_fn(int(pid))
    except Exception:  # noqa: BLE001 —— 注入函数异常同样视为不可判定
        return False
    if not cmdline:
        return False
    joined = ' '.join(str(x) for x in cmdline).replace('\\', '/')
    if not any(marker in joined for marker in PROKARYON_SERVER_CMDLINE_MARKERS):
        return False
    port_val = _arg_after(cmdline, '--port')
    try:
        if port_val is None or int(port_val) != int(port):
            return False
    except (TypeError, ValueError):
        return False
    db_val = _arg_after(cmdline, '--db')
    if not db_val:
        return False
    return _norm_path(db_val) == _norm_path(truth_db)


def ensure_prokaryon_kernel(env, port, truth_db, log_path, sidecar_path, log_fn=None,
                            deadline_s=PROKARYON_WAIT_DEADLINE_S,
                            stall_s=PROKARYON_WAIT_STALL_S, poll_s=0.5,
                            health_fn=None, listening_fn=None, owner_fn=None,
                            spawn_fn=None, kill_fn=None, now_fn=None, sleep_fn=None,
                            log_size_fn=None, cmdline_fn=None):
    """确保 prokaryon 核可用：已健康则复用，空闲则自起；返回侧车 payload。

    复用判据：口 LISTENING **且** `GET /healthz` 200 **且** 身份校验通过
    （`session/server.py` + `--port` + `--db` 与本次一致）；口被占但非 200 或身份不符
    → fail-loud（不劫持/不复用；不盲目复用未知核）。自起失败（进程早退 / stall / 超时）
    只按**本次自起 PID** 精确清理，失败路径不落 owned 侧车。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    health_fn = health_fn or prokaryon_health_ok
    listening_fn = listening_fn or port_listening
    owner_fn = owner_fn or port_owner
    spawn_fn = spawn_fn or (lambda: _spawn_prokaryon_server(env, port, truth_db, log_path))
    kill_fn = kill_fn or _kill_pid_tree
    now_fn = now_fn or time.monotonic
    sleep_fn = sleep_fn or time.sleep
    log_size_fn = log_size_fn or (lambda p: os.path.getsize(p) if os.path.exists(p) else 0)

    base_url = f'http://127.0.0.1:{int(port)}'
    started_at = datetime.datetime.now().astimezone().isoformat()

    if listening_fn(port):
        if not health_fn(port):
            raise ProkaryonStartError(
                f'prokaryon 核口 {port} 已被占用但 GET /healthz 非 200——'
                f'fail-loud（不劫持/不复用）')
        pid = owner_fn(port)
        if not _kernel_identity_ok(pid, port, truth_db, cmdline_fn=cmdline_fn):
            raise ProkaryonStartError(
                f'prokaryon 核口 {port} 上监听 pid={pid} 的身份校验失败：cmdline 不是'
                f'「模块i_EurekaProkaryon/session/server.py --port {port} '
                f'--db {truth_db}」（或 cmdline 不可判定）。fail-loud，不盲目复用未知核；'
                f'请确认该端口的真实归属后手动清理，或改用其他核口')
        payload = {'pid': pid, 'port': int(port), 'base_url': base_url,
                   'truth_db': truth_db, 'log_path': log_path,
                   'owned': False, 'reused': True, 'startedAt': started_at}
        write_prokaryon_sidecar(sidecar_path, payload)
        _log(f'prokaryon 核：复用已健康实例（port={port} base={base_url} pid={pid} '
             f'reused=true owned=false）')
        return payload

    if os.path.dirname(truth_db):
        os.makedirs(os.path.dirname(truth_db), exist_ok=True)
    try:
        proc = spawn_fn()
    except OSError as exc:
        raise ProkaryonStartError(
            f'prokaryon 新核启动失败（{type(exc).__name__}）：{exc}') from None

    pid = int(proc.pid)
    _log(f'prokaryon 核：本脚本自起（pid={pid} port={port} base={base_url} '
         f'truth_db={truth_db} log={log_path}）')

    t0 = now_fn()
    last_progress = t0
    last_size = log_size_fn(log_path)
    reason = None
    while True:
        if health_fn(port):
            break
        now = now_fn()
        size = log_size_fn(log_path)
        if size > last_size:
            last_size = size
            last_progress = now
        exit_code = proc.poll()
        if exit_code is not None:
            reason = f'新核进程已退出（exit={exit_code}）'
            break
        if now - last_progress > stall_s:
            reason = f'stall：{stall_s}s 无任何进展（/healthz 非 200 且日志无新增）'
            break
        if now - t0 > deadline_s:
            reason = f'等待 /healthz 200 超时（{deadline_s}s）'
            break
        sleep_fn(poll_s)

    if reason is not None:
        try:
            kill_fn(pid)
        except Exception:  # noqa: BLE001 —— 清理失败不得掩盖原始失败
            pass
        _log(f'prokaryon 新核启动失败：{reason}；已按本次自起 PID {pid} 精确清理'
             f'（taskkill /PID … /T /F）', 'ERROR')
        raise ProkaryonStartError(f'prokaryon 新核启动失败：{reason}')

    payload = {'pid': pid, 'port': int(port), 'base_url': base_url,
               'truth_db': truth_db, 'log_path': log_path,
               'owned': True, 'reused': False, 'startedAt': started_at}
    write_prokaryon_sidecar(sidecar_path, payload)
    _log(f'prokaryon 核就绪（GET /healthz 200）：pid={pid} port={port} '
         f'owned=true reused=false；侧车={sidecar_path}')
    return payload


def bridge_health_info(port, timeout_s=5.0):
    """读取健康桥 `/healthz` 的 data 载荷（含实际 `kernelBaseUrl` / pid）；不可用 → None。

    2026-11-20：attach 判定须用**实际桥身份**（sidecar 可能缺席/陈旧）；prokaryon 场景
    据此核对桥目标核，避免「无 per-instance sidecar ⇒ 无法核对 ⇒ 误 fail-closed」。
    """
    try:
        with urllib.request.urlopen(
                f'http://127.0.0.1:{int(port)}/healthz', timeout=timeout_s) as r:
            if not (200 <= int(r.status) < 300):
                return None
            obj = json.loads(r.read().decode('utf-8', 'replace'))
    except Exception:  # noqa: BLE001 —— 不可用 = None（不伪造）
        return None
    if not isinstance(obj, dict):
        return None
    payload = obj.get('data') if isinstance(obj.get('data'), dict) else obj
    return payload if isinstance(payload, dict) else None


def probe_shared_bridge(expected_port, sidecar_path):
    """共享模式桥探测（E4）：返回 (attach_sidecar|None, fail_loud: bool)。

    - 期望口有**健康桥**（/healthz 200）→ attach（复用；用**实际健康载荷**校正
      `bridgePort/pid/kernelBaseUrl`，sidecar 缺席/陈旧不再导致 prokaryon 核目标误判）。
    - 期望口被占但**非健康桥** → fail-loud（不劫持/不复用/不各自起桥）。
    - 期望口空闲 → (None, False)（本实例起桥）。

    F21 R9-3：探测超时放宽（端口 2.0s / health 5.0s）——过载下 0.3s/3s 假阴性会把
    新实例误判为「口空闲」或 fail-loud（16:33 同源；实测过载 645~2406ms）。
    """
    if not port_listening(expected_port, timeout_s=2.0):
        return None, False
    info = bridge_health_info(expected_port, timeout_s=5.0)
    if info is None:
        return None, True
    sc = read_bridge_sidecar(sidecar_path)
    if not sc or sc.get('bridgePort') != expected_port:
        sc = {'bridgePort': expected_port, 'attached': True}
    for key in ('pid', 'kernelBaseUrl', 'bridgeHost'):
        if info.get(key) is not None:
            sc[key] = info[key]
    sc['bridgePort'] = int(expected_port)
    return sc, False


def ensure_bridge_standalone(env, port, sidecar_path, log_fn=None,
                             wait_health_s=30.0, poll_s=0.5, health_fn=None):
    """A′ W2：确保独立桥守护（`u0_bridge_standalone`）就绪并返回健康。

    流程：探测/拉起 standalone guard（`already_running` 继续）→ **代码级有界**等待桥
    `/healthz` 健康（默认 ≤30s，0.5s 间隔）。超时 fail-loud（返回 ok=False）——**不回落**
    栈内 spawn。`env_extra` 至少含 `EUREKA_KERNEL_BACKEND` 与（prokaryon）`EUREKA_KERNEL_BASE_URL`。

    Returns: `{ok: bool, guardPid: int|None, reason: str}`。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    env = env or {}
    guard_path = env.get('EUREKA_BRIDGE_STANDALONE_GUARD_PATH') or None
    log_dir = env.get('EUREKA_BRIDGE_LOG_DIR') or None
    stderr_path = env.get('EUREKA_BRIDGE_STDERR_PATH') or None
    events_path = env.get('EUREKA_BRIDGE_STANDALONE_EVENTS') or None
    env_extra = {'EUREKA_KERNEL_BACKEND': env.get('EUREKA_KERNEL_BACKEND', 'opencode')}
    base_url = env.get('EUREKA_KERNEL_BASE_URL')
    if base_url:
        env_extra['EUREKA_KERNEL_BASE_URL'] = base_url

    try:
        from 模块0_核适配层 import u0_bridge_standalone as ubridge
        result = ubridge.launch_detached(
            port=int(port), guard_path=guard_path, sidecar_path=sidecar_path,
            log_dir=log_dir, stderr_path=stderr_path, events_path=events_path,
            env_extra=env_extra, wait_ready_s=6.0)
    except Exception as exc:  # noqa: BLE001 —— 显式回报，不打断调用方
        reason = f'独立桥守护拉起异常：{type(exc).__name__}: {exc}'
        _log(reason, 'ERROR')
        return {'ok': False, 'guardPid': None, 'reason': reason}

    reason_txt = str(result.get('reason') or '')
    guard_pid = result.get('guardPid')
    if not (result.get('launched') or reason_txt == 'already_running'):
        reason = f'独立桥守护未就绪（reason={reason_txt or "unknown"}）'
        _log(reason, 'ERROR')
        return {'ok': False, 'guardPid': guard_pid, 'reason': reason}
    _log(f'独立桥守护已拉起：口={port} guardPid={guard_pid} reason={reason_txt}'
         f'（bridge-guard=standalone-attach）')

    health_fn = health_fn or bridge_health_info
    deadline = time.monotonic() + float(wait_health_s)
    while time.monotonic() < deadline:
        if health_fn(port) is not None:
            _log(f'共享桥 /healthz 就绪（口 {port}，standalone 守护 attach-only）')
            return {'ok': True, 'guardPid': guard_pid, 'reason': 'healthy'}
        time.sleep(poll_s)
    reason = f'独立桥守护已拉起但 /healthz 在 {int(wait_health_s)}s 内未就绪——fail-loud'
    _log(reason, 'ERROR')
    return {'ok': False, 'guardPid': guard_pid, 'reason': 'bridge_healthz_timeout'}


# F11-C（2026-09-20）：module-top = 渲染层首个页面模块完成加载 ≈ 人类体感「可交互」起点。
# 端口 LISTENING ≠ 可交互（基线：全链路端口就绪 +24.1s，module-top +34.0s）。
module_top = threading.Event()


def tee(proc, tag):
    for line in proc.stdout:
        try:
            log(f'[{tag}] {line.rstrip()}')
        except Exception:
            # 2026-10-05 防自杀修复③：单行坏数据永不杀 tee 线程（线程死亡 = stdout 管道
            # 无人消费 = 子进程写阻塞 = 启动链整体停滞，GBK ✓ 崩溃实证；编码重配置之外的兜底）。
            pass
        # 只置位不打印：里程碑行由主线程落（tee 与主线程并发 log 有实测丢行案例，16:31 轮）
        if not module_top.is_set() and 'module-top' in line:
            module_top.set()


def build_instance_env(self_iteration, kernel_backend='opencode', prokaryon_port=None,
                       prokaryon_env=None, isolation='shared'):
    """E59：按端口谱解析本实例端口/落点并构造注入 env。

    - 整体偏移：--self-iteration → +20000（避开任何正常实例）；否则 env EUREKA_SPECTRUM_OFFSET。
    - 桥口（U-4）：普通多开（shared，`resolve_bridge_mode`）→ **钉 base（不随 offset）**，共享桥；
      自迭代（self-iteration）→ base + offset（完整两套、独占，不变）。
    - 数据落点：偏移≠0 或自迭代时，账本/日志/userData 等重定向到独立目录；**核数据（XDG 四根）按
      模式条件化**——仅自迭代注入 `XDG_DATA_HOME`/`XDG_CACHE_HOME`/`XDG_CONFIG_HOME`/`XDG_STATE_HOME`
      独占核数据/cache/config/state 根（含 flock 命名空间），shared 模式共用全局根（U-4b 乙+ 批2 + 批4）。
    - F701（2026-11-17）：`kernel_backend='prokaryon'`（默认）时核口 = `prokaryon_port`（不读
      lease/canonical），并合并 `prokaryon_env`（backend/base/port/default model/model runner/
      stream/model ref/provider contract/truth DB）；`kernel_backend='opencode'` 时逐字保持
      D15 shared 核路径（lease → canonical 4096 → absent），并显式标注 backend=opencode。
    - W4（2026-11-21）：`isolation='full'` 时桥口 = base+offset（本实例独占），并合并
      `guardian_config.instance_guard_env(ROOT, tag)`（核/桥守护落点 + 每 tag truth DB）；
      `isolation='shared'`（默认）**不新增任何 env / 端口变化**（逐字回归）。
    """
    if self_iteration:
        os.environ['EUREKA_SELF_ITERATION'] = '1'
    offset = _rp.offset()
    tag = _rp.instance_tag()
    bridge_mode = resolve_bridge_mode(self_iteration)
    env = dict(os.environ)
    env['EUREKA_PROJECT_ROOT'] = ROOT
    env['EUREKA_SPECTRUM_OFFSET'] = str(offset)
    env['EUREKA_INSTANCE_TAG'] = tag
    if isolation == 'full':
        # W4：全隔离——每实例独立守护/寻址落点（核 lease/guard/lock/events、桥 sidecar/guard、
        # 每 tag truth DB）。key 逐字来自单点；shared 分支**不注入**（逐字回归）。
        env.update(guardian_config.instance_guard_env(ROOT, tag))
        env['EUREKA_ISOLATION'] = 'full'
        env.setdefault('EUREKA_BRIDGE_BIND_MODE', 'strict')

    # F21 R8-6（2026-10-07）：watcher 宿主入口唯一化——offset 实例 app.getAppPath() 漂移为
    # <cherry>/out-offset-N/main（K5 构建面隔离的 ELECTRON_ENTRY 形态），cherry 主进程
    # hostLifecycle 的 appPath 派生解析会落到 out-offset-N/modules/…（不存在）→ watch-roots
    # 抛「fork 入口缺失」（start_dev_dev-100.log 01:21:19 实证）。按工程根解析真实入口
    # （模块9 dist/host）经 env 直达主进程；hostLifecycle 另以 EUREKA_PROJECT_ROOT 派生同路径
    # 作双保险（env 候选优先）。.js 优先、.cjs 兜底（与 hostLifecycle 候选次序一致）；两者
    # 皆缺 = 不注入（由主进程 fail-visible throw 呈现，不静默假就绪）。shared 与
    # self-iteration 两形态共用本函数 ⇒ 同时覆盖。
    for _watcher_ext in ('.js', '.cjs'):
        _watcher_entry = os.path.join(
            MODULES_DIR, '模块9_IDE监视宿主', 'dist', 'host', 'watcherHost' + _watcher_ext)
        if os.path.exists(_watcher_entry):
            env['EUREKA_WATCHER_HOST_ENTRY'] = _watcher_entry
            break

    ports = {name: _rp.base(name) for name in ('vite', 'cdp', 'api', 'kernel', 'bridge')}
    kernel_injected = True
    if bridge_mode == 'shared':
        # U-4（人类 2026-10-02，批4 补正）：普通多开 = 共享桥——桥期望口**钉 base**（不随 offset
        # 偏移），使所有普通实例期望同一桥口 ⇒ 后续 probe_shared_bridge 可命中他实例已健康桥并
        # attach 复用（同一桥进程）。offset 仅作用于 per-instance 服务（vite/cdp/api）与数据落点。
        # 自迭代模式（else）= 完整两套，桥 = base + offset（独占，不变）。
        ports['bridge'] = _rp.base_no_offset('bridge')
        # F21 R9-3（2026-10-07，变更档 20261007_模块0_黑框回退桥与守护误判修复.md）：
        # 共享模式桥**严格绑定**——期望口忙即 fail-fast（禁扫描回退；16:33 孤儿桥
        # 8771/8773 的直接来源）。自迭代（else 分支）保留 scan+offset（完整两套）。
        env['EUREKA_BRIDGE_BIND_MODE'] = 'strict'
        # U-4b（R8-2b，2026-10-07，人类裁决「体验层 + 资源优化」）：普通多开 = **共享核**——
        # 核口同桥钉 base（port_spectrum.json U-4b 声明落地），消除「每实例 ~1GB 独立核」
        # （OOM 主因之一；人类 90s 连点 3 次 spawn 事故）。EUREKA_KERNEL_PORT / EUREKA_KERNEL_BASE_URL
        # 随此注入 ⇒ 桥→核目标、EurekaAgentService 核镜像寻址、TS 核管家（resolveInstanceKernelPort）
        # 三处一致指向共享核。offset=0 基线时与现状逐字节等价（base+0 == base）；自迭代不受影响。
        # 共享语义配套守卫在 OpenCodeKernelManager（健康复用/不杀非本实例核/config 变更跳过重启）。
        # 变更档：.trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md
        # F21 Wave3 F2（2026-10-07）→ D15（f36 W8，2026-10-20）：shared 核口改为
        # **lease 单源消费**（guard 租约为唯一权威；lease 缺失/失效 → canonical 4096 单次探测；
        # 仍不可用 → 不注入）。删除旧的 runtime_ports 反向覆盖与谱区间扫描（第二真相源）。
        # F701（2026-11-17）：prokaryon 后端不读 lease/canonical（新核口由本脚本解析/自起）。
        if kernel_backend != 'prokaryon':
            ports['kernel'], kernel_src = resolve_live_shared_kernel_port(log_fn=log)
            env['EUREKA_KERNEL_PORT_SOURCE'] = kernel_src  # 观测面：值域 = lease/canonical/absent
            kernel_injected = ports['kernel'] is not None
    if isolation == 'full':
        # W4：full 隔离的桥口 = base + offset（本实例独占，不 attach 他实例共享桥）；
        # strict 绑定语义保留（期望口忙即 fail-fast，禁扫描回退）。
        ports['bridge'] = _rp.base('bridge')
        env['EUREKA_BRIDGE_BIND_MODE'] = 'strict'
    if kernel_backend == 'prokaryon':
        ports['kernel'] = int(prokaryon_port) if prokaryon_port is not None else None
        env['EUREKA_KERNEL_PORT_SOURCE'] = 'prokaryon'
        kernel_injected = ports['kernel'] is not None
    env['EUREKA_VITE_PORT'] = str(ports['vite'])
    env['EUREKA_CDP_PORT'] = str(ports['cdp'])
    env['EUREKA_API_PORT'] = str(ports['api'])
    if kernel_backend == 'prokaryon':
        env['EUREKA_KERNEL_BACKEND'] = 'prokaryon'
        if ports['kernel'] is not None:
            env['EUREKA_KERNEL_PORT'] = str(ports['kernel'])
            env['EUREKA_KERNEL_BASE_URL'] = f"http://127.0.0.1:{ports['kernel']}"
        if prokaryon_env:
            env.update(prokaryon_env)
        if env.get('EUREKA_PROVIDER_ABSENT') == '1':
            # provider absent：确保不继承外层/陈旧 key（不伪造模型可用）。
            env.pop('DEEPSEEK_API_KEY', None)
        env['EUREKA_KERNEL_BACKEND'] = 'prokaryon'
        # 新核分页上限（单点常量）：即使未传 prokaryon_env 也不得继承越界 3000。
        env['EUREKA_KERNEL_MIRROR_LEGACY_LIMIT'] = PROKARYON_KERNEL_MIRROR_LEGACY_LIMIT
    elif kernel_injected and ports['kernel'] is not None:
        env['EUREKA_KERNEL_PORT'] = str(ports['kernel'])
        env['EUREKA_KERNEL_BASE_URL'] = f"http://127.0.0.1:{ports['kernel']}"
        # F701：旧核路径显式标注 backend=opencode，剔除上次 prokaryon 继承值污染。
        env['EUREKA_KERNEL_BACKEND'] = 'opencode'
    else:
        # D15：核不可确定 ⇒ 不注入（不得照抄继承的陈旧值，避免旧口被其它权威覆盖）
        env.pop('EUREKA_KERNEL_PORT', None)
        env.pop('EUREKA_KERNEL_BASE_URL', None)
        env['EUREKA_KERNEL_BACKEND'] = 'opencode'
    env['EUREKA_BRIDGE_HOST'] = '127.0.0.1'
    env['EUREKA_BRIDGE_PORT'] = str(ports['bridge'])
    # E1（F14d/SB8·F-1 批4）：注入消费方解析链首选项（C1 resolver step①）——期望口 base URL。
    # 双保险：env 优先，sidecar 兜底（消费方 resolveBridgeBaseUrl 解析链见 portSpectrum.ts:384-401）。
    env['EUREKA_BRIDGE_BASE_URL'] = f"http://127.0.0.1:{ports['bridge']}"

    base_dir = None
    if self_iteration:
        base_dir = os.path.join(ROOT, '.eureka-self-iteration', tag)
    elif offset != 0:
        base_dir = os.path.join(ROOT, 'test_reports', 'instances', tag)
    if base_dir:
        # 完整两套：账本/日志/stderr/事件/核 config/userData 独立（核数据面见下方「模式条件化」）。
        env['EUREKA_LEDGER_PATH'] = os.path.join(base_dir, 'events.jsonl')
        env['EUREKA_SUBMISSION_LEDGER_PATH'] = os.path.join(base_dir, 'submission_events.jsonl')
        env['EUREKA_BRIDGE_LOG_DIR'] = os.path.join(base_dir, 'logs')
        env['EUREKA_BRIDGE_STDERR_PATH'] = os.path.join(base_dir, 'bridge_stderr.log')
        env['EUREKA_BRIDGE_GUARDIAN_EVENTS'] = os.path.join(base_dir, 'bridge_guardian_events.log')
        # F21 fixf（2026-10-07 实弹暴露）：self-iteration 的核 config 路径须对齐 opencode
        # **实际读取**的 XDG 根（$XDG_CONFIG_HOME/opencode/opencode.json——core/global.ts:13
        # config 根）。批4 注入 XDG_CONFIG_HOME 后，核读 <base_dir>/opencode-config/opencode/
        # opencode.json，而本 env 原指向 <base_dir>/opencode.json（**核永远读不到**）⇒ SI 核
        # 运行时无 provider/agent/model（GET /config: agent keys=[]，2026-10-07 实测）⇒ 带
        # agent='eureka' 的 prompt 静默被吞 ⇒ SI 回合必败的直接根因之一。
        # f36 W3（D8=A）：**非 SI 不再注入 per-instance config**——统一共享 config 路径
        # （<home>/.config/opencode/opencode.json，manager 的 KERNEL_CONFIG_PATH 同源），
        # 保证 F4 `POST /config/reload` 读到的就是实例写入的文件；SI 保持既有隔离。
        if self_iteration:
            env['EUREKA_KERNEL_CONFIG_PATH'] = os.path.join(
                base_dir, 'opencode-config', 'opencode', 'opencode.json')
        env['EUREKA_DEV_USER_DATA'] = os.path.join(base_dir, 'userData')
        if self_iteration:
            # M2（2026-10-08，F21 M1 A-1）：治理锚点目录收口——SI 桥独占写 <base>/.anchors。
            # 目录名带点：核内 Homura 写权限的「中段 .anchors 通配」allow 变体（Madoka 编译
            # 展开，madoka_compiler._resource_variants）可命中 worktree 相对评估串；
            # 无点目录名会落核默认 ask（挂起）。消毒清单同行：EurekaInstanceLauncher
            # INSTANCE_STATE_ENV_KEYS。非 SI（基线/浅隔离共享单桥）不注入——保持共享
            # <root>/.anchors 单写者语义（共享面登记见 port_spectrum.json shared_boundary）。
            # 变更档：.trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md。
            env['EUREKA_BRIDGE_ANCHORS_DIR'] = os.path.join(base_dir, '.anchors')
        os.makedirs(base_dir, exist_ok=True)

    # f36 W3（D8=A）：非 SI（含 baseline）一律回落到**共享 config 单源**——
    # 剔除继承的陈旧 per-instance 值；SI 已在 base_dir 分支注入自身隔离路径。
    if not self_iteration:
        env.pop('EUREKA_KERNEL_CONFIG_PATH', None)

    # E61 核数据层「模式条件化」隔离（F14d/SB8/L3 U-4b 乙+ 批2，人类 2026-10-04 裁决甲）：
    #   - self-iteration（自迭代）→ 独占核 DB：注入 opencode **实际读取**的 XDG_DATA_HOME
    #     （opencode/packages/core/src/global.ts:10-11；核 DB 默认落 <XDG_DATA_HOME>/opencode/
    #     opencode-<channel>.db，database.ts:43-54），使「与任何正常 eurekaagent 完全不相交」
    #     在核数据层真正成立。
    #   - shared（普通多开）→ **不注入** ⇒ 各实例核共用全局 DB（承认共享为正设，人类裁决）。
    # 取代原无效的 OPENCODE_DATA_DIR（opencode 源码零命中，GN-004 F14a_76 源码确证）。
    #
    # 批4 补齐（F14d/SB8/L3 U-4b 乙+ 批4，人类 2026-10-04 裁决「甲+」）：opencode 从 xdg-basedir
    # 派生**四**根 —— data/cache/config/state（opencode/packages/core/src/global.ts:11-14）；批2/批3
    # 仅注入 XDG_DATA_HOME ⇒ cache/config/state 仍指向共享全局根（GN-004 F14a_77 S-1）。其中
    # global.ts:33 `Flock.setGlobal({ state })` 用 **state** 目录做全局 flock（util/flock.ts:19-22
    # 落 <state>/locks）⇒ 共享 state = 跨实例 flock 命名空间耦合。本批三根一并 per-instance 注入
    # （各 <base_dir>/opencode-*，makedirs），与 XDG_DATA_HOME 构成「四 XDG 根全分置」；
    # shared 模式**不注入**（保持共用，现状）。
    if self_iteration:
        xdg_roots = {
            'XDG_DATA_HOME': 'opencode-data',
            'XDG_CACHE_HOME': 'opencode-cache',
            'XDG_CONFIG_HOME': 'opencode-config',
            'XDG_STATE_HOME': 'opencode-state',
        }
        for _xdg_key, _xdg_sub in xdg_roots.items():
            _xdg_dir = os.path.join(base_dir, _xdg_sub)
            env[_xdg_key] = _xdg_dir
            os.makedirs(_xdg_dir, exist_ok=True)

    # E1（F14d/SB8·F-1 批4）：sidecar 路径 env 化（每实例唯一）——桥写方 / TS 消费方 /
    # 探针 / 本编排共读同一绝对路径（rules-0 §三 禁相对路径）。
    env['EUREKA_BRIDGE_SIDECAR_PATH'] = bridge_sidecar_path(env)

    rp_path = os.path.join(
        ROOT, 'test_reports',
        'runtime_ports.json' if tag == 'dev-default' else f'runtime_ports_{tag}.json')
    env['EUREKA_RUNTIME_PORTS_FILE'] = rp_path
    return env, ports, tag, offset, rp_path


def _terminate_pid_tree(pid, label):
    """按指定 PID 树精确终止（禁按名/按端口模糊杀）。"""
    if pid is None or not _pid_alive(pid):
        return False
    log(f'清理：终止{label} PID {pid} 树（taskkill /PID … /T /F）')
    try:
        subprocess.run(['taskkill', '/PID', str(int(pid)), '/T', '/F'],
                       capture_output=True, creationflags=_NO_WINDOW)
    except OSError as exc:
        log(f'清理：终止{label} PID {pid} 失败：{exc}', 'WARN')
        return False
    return True


# 本进程（child / foreground）持有的自有运行时资源——供统一 finally 精确清理。
# 纪律：只登记**本实例自有**对象；attach 的共享桥、他实例 HSG、核一律不登记。
RUNTIME = {
    'dev': None,
    'bridge': None,
    'guardian': None,
    'supervisor': None,
    'hsg_proc': None,
    'hsg_owned': False,
    'hsg_port': None,
    'hsg_stop': None,     # W3.2：HSG 重试线程停止信号（cleanup 置位）
    'hsg_thread': None,   # W3.2：HSG 重试 daemon 线程（不 join 长等）
}


def _cleanup_runtime(state):
    """统一精确清理：先停守护（防 respawn），再按本实例 PID 树终止自有 dev/桥/HSG。

    **永不清理核**（含本脚本自起的 prokaryon 核——沿用 F701：核由独立守护/人类处置）；
    attach 的共享桥与他实例 HSG 不在 RUNTIME 内，天然不杀。
    W3.2：先置位 HSG 重试停止信号（daemon，不 join 长等），再做既有清理。
    """
    hsg_stop = RUNTIME.get('hsg_stop')
    if hsg_stop is not None:
        try:
            hsg_stop.set()
        except Exception:  # noqa: BLE001
            pass
    hsg_thread = RUNTIME.get('hsg_thread')
    if hsg_thread is not None:
        try:
            hsg_thread.join(timeout=1.0)  # 短等：避免重试线程在清理后再 spawn
        except Exception:  # noqa: BLE001
            pass
    if RUNTIME.get('guardian') is not None:
        try:
            RUNTIME['guardian'].request_stop()
        except Exception:  # noqa: BLE001
            pass
    if RUNTIME.get('supervisor') is not None:
        owned_bridge = None
        try:
            owned_bridge = RUNTIME['supervisor'].owned_bridge
        except Exception:  # noqa: BLE001
            pass
        try:
            RUNTIME['supervisor'].request_stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            RUNTIME['supervisor'].terminate_owned_bridge()
        except Exception:  # noqa: BLE001
            pass
        if owned_bridge is not None:
            _terminate_pid_tree(getattr(owned_bridge, 'pid', None), 'bridge(owned)')

    hsg_proc = RUNTIME.get('hsg_proc')
    if hsg_proc is not None and RUNTIME.get('hsg_owned'):
        _terminate_pid_tree(getattr(hsg_proc, 'pid', None), 'HSG')

    dev = RUNTIME.get('dev')
    if dev is not None:
        _terminate_pid_tree(getattr(dev, 'pid', None), 'dev')

    bridge = RUNTIME.get('bridge')
    if bridge is not None:
        _terminate_pid_tree(getattr(bridge, 'pid', None), 'bridge')

    # W3.3：清理本 tag 的 runtime_ports 投影（不触他 tag / dev-default 他实例文件）。
    try:
        data = getattr(state, 'data', state) if state is not None else None
        data = data if isinstance(data, dict) else None
        tag = (data or {}).get('tag') or _rp.instance_tag()
        unlink_own_runtime_ports(tag, runtime_ports_path_for_tag(tag, data))
    except Exception:  # noqa: BLE001 —— 诊断面清理失败不得掩盖主流程
        pass


def planned_ports(self_iteration):
    """父进程侧期望端口（仅用于摘要/预检；权威实际口以 child state 为准）。"""
    bridge_mode = resolve_bridge_mode(self_iteration)
    ports = {name: _rp.base(name) for name in ('vite', 'cdp', 'api')}
    ports['bridge'] = (_rp.base_no_offset('bridge') if bridge_mode == 'shared'
                       else _rp.base('bridge'))
    return ports


def hsg_summary_ok(port):
    return bool(port) and port_listening(port) and http_ok(
        f'http://127.0.0.1:{int(port)}/api/summary', timeout_s=3)


def hsg_upstream_bridge_port(port):
    """尽力读取 HSG 当前指向的桥口：`/api/hsg/snapshot` 502 body 的 bridge_url。

    返回 int（可判定）或 None（不可判定——不伪造）。仅用于 attach 前的语义一致性检查。
    """
    try:
        with urllib.request.urlopen(
                f'http://127.0.0.1:{int(port)}/api/hsg/snapshot', timeout=2.0) as r:
            return None
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read()
        except OSError:
            return None
        try:
            obj = json.loads(body.decode('utf-8', 'replace'))
        except ValueError:
            return None
        url = obj.get('bridge_url') if isinstance(obj, dict) else None
        if not isinstance(url, str):
            return None
        try:
            from urllib.parse import urlsplit
            got = urlsplit(url).port
        except ValueError:
            return None
        return int(got) if got else None
    except Exception:  # noqa: BLE001
        return None


def _url_port(url):
    try:
        from urllib.parse import urlsplit
        return urlsplit(str(url)).port
    except (TypeError, ValueError):
        return None


# ---- W3.2：HSG 有界可重试（纯函数 + daemon 线程；不重启栈、不杀他实例） ----
_HSG_RETRY_STATUSES = ('failed', 'unavailable')
_HSG_TERMINAL_STATUSES = ('ready', 'attached', 'disabled')


def hsg_retry_statuses():
    """需要重试的 HSG 状态集合（failed / unavailable）。"""
    return _HSG_RETRY_STATUSES


def should_retry_hsg(status):
    """是否应对该 HSG 状态发起重试（failed/unavailable → True；其余 → False）。"""
    return status in _HSG_RETRY_STATUSES


def run_hsg_retry_loop(attempt_fn, *, attempts, interval_s, sleep_fn=None,
                       should_stop=None, log_fn=None):
    """有界 HSG 重试循环（纯函数，可注入 sleep / stop / log 便于单测）。

    - `attempt_fn()` 返回 dict（含 `status`/`proc`/`port`）；
    - `ready`/`attached`/`disabled`（非可重试）即返回；
    - `should_stop()` 为真 → 立即停止（不再发起新 attempt）；
    - 最多 `attempts` 次（≥1），最后一次失败后不再 sleep。
    返回 `{"status", "attempts"}`（attempts = 实际发起次数）。
    """
    sleep_fn = sleep_fn or time.sleep
    attempts = max(1, int(attempts))
    interval_s = max(0.0, float(interval_s))
    last_status = None
    for idx in range(attempts):
        if should_stop is not None and should_stop():
            return {'status': last_status or 'stopped', 'attempts': idx}
        res = attempt_fn() or {}
        last_status = res.get('status')
        if not should_retry_hsg(last_status):
            return {'status': last_status, 'attempts': idx + 1}
        if log_fn is not None:
            log_fn(f'HSG 重试 {idx + 1}/{attempts}：status={last_status}')
        if idx < attempts - 1:
            if should_stop is not None and should_stop():
                return {'status': last_status or 'stopped', 'attempts': idx + 1}
            sleep_fn(interval_s)
    return {'status': last_status, 'attempts': attempts}


def _hsg_env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or raw == '':
        return int(default)
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return int(default)


def _hsg_retry_attempt(state, bridge_port, tag):
    """一次重试 = 重新 `ensure_hsg_start` + `finalize_hsg`，并同步状态/ RUNTIME。"""
    ctx = ensure_hsg_start(state, bridge_port, tag)
    ctx['bridgePort'] = bridge_port
    status = finalize_hsg(state, ctx)
    proc = ctx.get('proc')
    if status == 'ready' and proc is not None:
        RUNTIME['hsg_proc'] = proc
        RUNTIME['hsg_owned'] = True
    return {'status': status, 'proc': proc, 'port': ctx.get('port')}


def start_hsg_retry_daemon(state, bridge_port, tag):
    """finalize_hsg 失败后启动有界重试 daemon（默认 10s × 6；env 可覆盖）。"""
    stop_evt = threading.Event()
    RUNTIME['hsg_stop'] = stop_evt
    interval = max(0.0, float(_hsg_env_int('EUREKA_HSG_RETRY_INTERVAL_S', 10)))
    attempts = max(1, _hsg_env_int('EUREKA_HSG_RETRY_ATTEMPTS', 6))

    def _worker():
        try:
            res = run_hsg_retry_loop(
                lambda: _hsg_retry_attempt(state, bridge_port, tag),
                attempts=attempts, interval_s=interval,
                sleep_fn=lambda s: stop_evt.wait(s),
                should_stop=stop_evt.is_set, log_fn=log)
            log(f'HSG 重试结束：status={res.get("status")} attempts={res.get("attempts")}')
        except Exception as exc:  # noqa: BLE001 —— daemon 失败不得冒泡打断主流程
            log(f'HSG 重试异常（WARN，不阻断）：{type(exc).__name__}: {exc}', 'WARN')

    thread = threading.Thread(target=_worker, daemon=True, name='start-dev-hsg-retry')
    RUNTIME['hsg_thread'] = thread
    thread.start()
    log(f'HSG 重试已登记：attempts={attempts} interval={interval}s（有界；cleanup 置位即停）')
    return thread


def ensure_hsg_start(state, actual_bridge_port, tag):
    """桥就绪后托管 HSG 星轨：已健康且桥语义一致 → attach；空闲 → spawn（显式 --bridge-url）。"""
    port = hsg_port()
    RUNTIME['hsg_port'] = port
    base = f'http://127.0.0.1:{int(actual_bridge_port)}'
    if hsg_disabled():
        # S4：显式禁用（不 spawn、不 attach）——状态可见，dev 不受影响。
        state.update(hsg={'port': port, 'status': 'disabled', 'owned': False,
                          'reason': 'EUREKA_HSG_DISABLE=1', 'bridgeUrl': base})
        log('HSG 星轨：EUREKA_HSG_DISABLE=1 → 显式禁用（不 spawn、不 attach）；dev 不受影响', 'WARN')
        return {'status': 'disabled', 'proc': None, 'port': port}
    if hsg_summary_ok(port):
        upstream = hsg_upstream_bridge_port(port)
        record = read_json_file(hsg_state_path(port)) or {}
        recorded_port = _url_port(record.get('bridgeUrl'))
        shared_bridge = (expected_bridge_port() == int(actual_bridge_port))
        matches = (upstream == int(actual_bridge_port)
                   or recorded_port == int(actual_bridge_port)
                   or (upstream is None and recorded_port is None and shared_bridge))
        if matches:
            state.update(hsg={'port': port, 'status': 'attached', 'owned': False,
                              'bridgeUrl': base})
            log(f'HSG 星轨：复用已健康实例（127.0.0.1:{port} → bridge {actual_bridge_port}）')
            return {'status': 'attached', 'proc': None, 'port': port}
        state.warn(f'HSG {port} 被他实例占用且桥语义不一致（当前 {upstream!r}，本实例 {actual_bridge_port}）'
                   f'——不杀不劫持；星轨不可用')
        state.update(hsg={'port': port, 'status': 'unavailable', 'owned': False,
                          'bridgeUrl': base, 'reason': 'foreign_bridge'})
        log(f'HSG 星轨：端口 {port} 已被占用但指向别的桥（{upstream!r} ≠ {actual_bridge_port}）'
            f'——WARN，不重复启动、不杀他实例', 'WARN')
        return {'status': 'unavailable', 'proc': None, 'port': port}

    if port_listening(port):
        state.warn(f'HSG 端口 {port} 被占用但 /api/summary 非 200——星轨不可用（保留现场）')
        state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                          'bridgeUrl': base, 'reason': 'port_occupied_unhealthy'})
        log(f'HSG 星轨：端口 {port} 被占用但 summary 非 200——WARN，保留现场', 'WARN')
        return {'status': 'failed', 'proc': None, 'port': port}

    if os.environ.get('EUREKA_START_DEV_TEST_FAIL_HSG') == '1':
        state.warn('HSG 启动被测试钩子抑制（EUREKA_START_DEV_TEST_FAIL_HSG=1）')
        state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                          'bridgeUrl': base, 'reason': 'test_hook'})
        log('HSG 星轨：测试钩子 EUREKA_START_DEV_TEST_FAIL_HSG=1 → 不启动（WARN，dev 继续）', 'WARN')
        return {'status': 'failed', 'proc': None, 'port': port}

    serve_py = os.path.join(
        MODULES_DIR, '模块13_Homura-s-gun锚点契约', 'ui', 'serve.py')
    if not os.path.isfile(serve_py):
        state.warn(f'HSG serve.py 缺失：{serve_py}')
        state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                          'bridgeUrl': base, 'reason': 'serve_py_missing'})
        log(f'HSG 星轨：serve.py 缺失（{serve_py}）——WARN，dev 继续', 'WARN')
        return {'status': 'failed', 'proc': None, 'port': port}

    log_path = os.path.join(instance_dir(tag), f'hsg_{port}.log')
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    startup = None
    if os.name == 'nt':
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    handle = open(log_path, 'a', encoding='utf-8', errors='replace')
    hsg_env = {k: v for k, v in os.environ.items() if k != 'DEEPSEEK_API_KEY'}
    try:
        proc = subprocess.Popen(
            [sys.executable, serve_py, '--port', str(port), '--bridge-url', base],
            cwd=ROOT, env=hsg_env, stdout=handle, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW, startupinfo=startup)
    except OSError as exc:
        handle.close()
        state.warn(f'HSG 启动失败：{type(exc).__name__}: {exc}')
        state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                          'bridgeUrl': base, 'reason': 'spawn_failed'})
        log(f'HSG 星轨：启动失败（{type(exc).__name__}）——WARN，dev 继续', 'WARN')
        return {'status': 'failed', 'proc': None, 'port': port}
    finally:
        try:
            handle.close()
        except OSError:
            pass

    RUNTIME['hsg_proc'] = proc
    RUNTIME['hsg_owned'] = True
    atomic_write_json(hsg_state_path(port), {
        'schema': HSG_STATE_SCHEMA, 'port': port, 'pid': proc.pid,
        'bridgeUrl': base, 'ownerTag': tag, 'owned': True,
        'status': 'starting', 'startedAt': now_iso(),
    })
    state.update(hsg={'port': port, 'status': 'starting', 'owned': True,
                      'pid': proc.pid, 'bridgeUrl': base, 'log': log_path})
    log(f'HSG 星轨：已启动（pid={proc.pid} port={port} bridge={base} log={log_path}）')
    return {'status': 'starting', 'proc': proc, 'port': port}


def finalize_hsg(state, ctx):
    """等待自有 HSG `/api/summary` 200；失败 → WARN + 状态可见（dev 可继续），按自有 PID 清理。"""
    proc = ctx.get('proc')
    if proc is None:
        return ctx.get('status')
    port = ctx['port']
    deadline = time.time() + HSG_READY_TIMEOUT_S
    while time.time() < deadline:
        if hsg_summary_ok(port):
            RUNTIME['hsg_proc'] = proc
            state.update(hsg={'port': port, 'status': 'ready', 'owned': True,
                              'pid': proc.pid,
                              'bridgeUrl': f'http://127.0.0.1:{ctx.get("bridgePort")}'
                              if ctx.get('bridgePort') else state.data.get('hsg', {}).get('bridgeUrl'),
                              'log': state.data.get('hsg', {}).get('log')})
            rec = read_json_file(hsg_state_path(port)) or {}
            rec.update({'status': 'ready', 'readyAt': now_iso()})
            try:
                atomic_write_json(hsg_state_path(port), rec)
            except OSError:
                pass
            log(f'HSG 星轨就绪（/api/summary 200，port={port} pid={proc.pid}）')
            return 'ready'
        if proc.poll() is not None:
            break
        time.sleep(0.25)
    exit_code = proc.poll()
    _terminate_pid_tree(proc.pid, 'HSG(失败)')
    RUNTIME['hsg_proc'] = None
    RUNTIME['hsg_owned'] = False
    state.warn(f'HSG 未就绪（port={port}，exit={exit_code}）——星轨不可用，dev 继续')
    state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                      'pid': proc.pid, 'reason': 'not_ready',
                      'log': state.data.get('hsg', {}).get('log')})
    log(f'HSG 星轨未就绪（exit={exit_code}）——已按自有 PID {proc.pid} 清理；'
        f'dev 可继续但星轨按钮将不可用（WARN）', 'WARN')
    return 'failed'


def evaluate_state_health(state):
    """状态文件 + 实时端口健康快照（只读；不写状态）。

    HSG disabled（`hsg.status=disabled` 或 env `EUREKA_HSG_DISABLE=1` 缺省状态）时，
    `healthy` 只看 core（不因显式禁用降级）；`hsg` 仍如实反映实时探测结果。
    """
    ports = dict(state.get('ports') or {})
    bridge = dict(state.get('bridge') or {})
    hsg = dict(state.get('hsg') or {})
    pid = state.get('pid')
    alive = _pid_alive(pid)
    vite = ports.get('vite')
    api = ports.get('api')
    api_candidates = [p for p in (api, (int(api) + 1 if api else None)) if p]
    bridge_port = bridge.get('port')
    hp = hsg.get('port') or hsg_port()
    hsg_status = hsg.get('status')
    hsg_off = (hsg_status == 'disabled') or (not hsg_status and hsg_disabled())
    out = {
        'pid_alive': bool(alive),
        'vite': bool(vite) and port_listening(vite),
        'api': any(port_listening(p) for p in api_candidates),
        'bridge': bridge_health_ok(bridge_port) if bridge_port else False,
        'hsg': hsg_summary_ok(hp),
        'hsg_disabled': bool(hsg_off),
    }
    out['core_healthy'] = out['pid_alive'] and out['vite'] and out['api'] and out['bridge']
    out['healthy'] = out['core_healthy'] and (bool(hsg_off) or out['hsg'])
    return out


def _detach_child_argv(extra_args):
    """父→子参数：去掉 --json/--detach（子日志走文件），强制 --foreground。"""
    skip = {'--detach', '--json'}
    out = [a for a in extra_args if a not in skip]
    if '--foreground' not in out:
        out.append('--foreground')
    return out


def _spawn_detached_child(tag, extra_args):
    inst = instance_dir(tag)
    os.makedirs(inst, exist_ok=True)
    out_path = os.path.join(inst, 'detached_child.out.log')
    err_path = os.path.join(inst, 'detached_child.err.log')
    flags = _NO_WINDOW
    if os.name == 'nt':
        flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | _NO_WINDOW
    env = dict(os.environ)
    env['EUREKA_START_DEV_DETACHED_CHILD'] = '1'
    out_f = open(out_path, 'ab')
    err_f = open(err_path, 'ab')
    try:
        proc = subprocess.Popen(
            [sys.executable, SELF_PATH] + _detach_child_argv(extra_args),
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
            stdout=out_f, stderr=err_f, close_fds=True, creationflags=flags)
    finally:
        out_f.close()
        err_f.close()
    return proc, out_path, err_path


def _log_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _tail_text(path, max_bytes=4096):
    """读取日志尾部（诊断用；不抛异常）。"""
    try:
        size = os.path.getsize(path)
        with open(path, 'rb') as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
            return f.read().decode('utf-8', 'replace')
    except OSError:
        return ''


def _child_tree_pids(child_pid):
    """child 的递归子进程 PID 集合（psutil lazy import）。

    psutil 不可用 → None（调用方只能 degraded + WARN，不得伪造 ready）；
    进程已不存在 → 空集合。
    """
    try:
        import psutil
    except Exception:  # noqa: BLE001 —— 可选依赖
        return None
    try:
        root = psutil.Process(int(child_pid))
        return {int(root.pid)} | {int(p.pid) for p in root.children(recursive=True)}
    except Exception:  # noqa: BLE001
        return set()


def _listen_owner_pid(port):
    """监听端口的 owner PID（psutil；不 spawn netstat——热路径零子进程纪律）。"""
    try:
        import psutil
        for conn in psutil.net_connections(kind='inet'):
            if conn.status == psutil.CONN_LISTEN and conn.laddr \
                    and int(getattr(conn.laddr, 'port', 0)) == int(port):
                return int(conn.pid) if conn.pid else None
    except Exception:  # noqa: BLE001
        return None
    return None


def _annotate_live_pid(rec, owner_fn=None):
    """把 state 快照里的 pid 保留为 `spawn_pid`，`pid` 改为**实时端口 owner**。

    命中监听 → `pid_source='live_port_owner'`；未命中/无口/psutil 不可用 →
    `pid_source='state_spawn_snapshot'`（pid 保持快照值，不伪造）。
    """
    owner_fn = owner_fn or _listen_owner_pid
    out = dict(rec or {})
    spawn_pid = out.get('pid')
    out['spawn_pid'] = spawn_pid
    port = out.get('port')
    live = None
    if port:
        try:
            live = owner_fn(int(port))
        except (TypeError, ValueError):
            live = None
    if live is not None:
        out['pid'] = int(live)
        out['pid_source'] = 'live_port_owner'
    else:
        out['pid_source'] = 'state_spawn_snapshot'
    return out


def _verify_child_port_owners(state_ports, child_pid):
    """S3 就绪前端口 owner 核对：vite / api（含 api+1）的 LISTEN owner 必须属于 child 树。

    桥口**不核对**（共享桥可能属他实例进程）。返回：
      {'ok': True|False|None, 'owners': {...}, ...}
      ok=None ⇒ psutil/进程树不可用（owner_check='unavailable'，只能 degraded + WARN）。
    """
    tree = _child_tree_pids(child_pid)
    if tree is None:
        return {'ok': None, 'status': 'unavailable', 'detail': 'psutil_unavailable',
                'owners': {}}
    candidates = []
    vite_port = state_ports.get('vite')
    if vite_port:
        candidates.append(('vite', int(vite_port)))
    api_port = state_ports.get('api')
    if api_port:
        candidates.append(('api', int(api_port)))
        candidates.append(('api+1', int(api_port) + 1))
    owners = {name: _listen_owner_pid(port) for name, port in candidates}
    vite_ok = owners.get('vite') in tree
    api_ok = any(owners.get(k) in tree for k in ('api', 'api+1'))
    ok = bool(vite_ok and api_ok)
    return {'ok': ok, 'status': 'ok' if ok else 'mismatch', 'detail': 'child_tree',
            'owners': owners, 'child_tree_size': len(tree),
            'vite_ok': vite_ok, 'api_ok': api_ok}


def _wait_child_ready(tag, child_pid, out_path, deadline_s=DETACH_PARENT_DEADLINE_S,
                      stall_s=DETACH_PARENT_STALL_S, kill_on_timeout=True, child_proc=None):
    """父等 child 就绪（S3 收紧判据）。

    就绪 = child alive + state.status∈{ready,degraded} + core_healthy
           + state.pid==child_pid + vite/api(含 api+1) 端口 owner ∈ child 递归进程树。
    - psutil 不可用 → `degraded` + WARN（owner_check='unavailable'），**禁止伪造 ready**；
    - child 已退出（即使 exit=0）且健康不成立 → `failed` + `reason=dev_bringup`（附退出码/日志尾）；
    - state 声称 ready/degraded 但核心不健康、直到 stall/超时 → `dev_bringup`（非 stall/timeout 伪 ready）。

    `kill_on_timeout=False`：等待「已有实例启动中」时只报错，不终止他方实例。

    返回 dict：{status: ready|degraded|already_running|failed|timeout|stall, state, health, ...}
    """
    t0 = time.monotonic()
    last_sig = None
    last_progress = t0
    owner_mismatch_hits = 0
    saw_ready_claim = False
    state = None
    while True:
        state = read_json_file(state_path(tag))
        now = time.monotonic()
        sig = None
        if state is not None:
            sig = (state.get('status'), state.get('phase'),
                   json.dumps(state.get('ports') or {}, sort_keys=True),
                   _log_size(out_path))
        if sig != last_sig:
            last_sig = sig
            last_progress = now
        if state is not None:
            status = state.get('status')
            if status in ('ready', 'degraded'):
                health = evaluate_state_health(state)
                try:
                    pid_matches = int(state.get('pid')) == int(child_pid)
                except (TypeError, ValueError):
                    pid_matches = False
                if pid_matches:
                    # state 自称 ready/degraded 且归属本 child：后续 stall/超时必须按
                    # dev_bringup 分类（不得伪报 stall/timeout）。
                    saw_ready_claim = True
                if health['core_healthy'] and pid_matches:
                    owners = _verify_child_port_owners(
                        state.get('ports') or {}, child_pid)
                    if owners['ok'] is True:
                        return {'status': status, 'state': state, 'health': health,
                                'owner_check': owners,
                                'owner_check_status': owners.get('status')}
                    if owners['ok'] is None:
                        return {
                            'status': 'degraded', 'state': state, 'health': health,
                            'owner_check': owners, 'owner_check_status': 'unavailable',
                            'reason': 'owner_check_unavailable',
                            'warnings': [
                                f"端口 owner 核对不可用（{owners.get('detail')}）"
                                f"——不伪造 ready，判 degraded"]}
                    owner_mismatch_hits += 1
                    if owner_mismatch_hits >= 2:
                        if kill_on_timeout:
                            _terminate_pid_tree(
                                child_pid, 'detached child(端口 owner 不属于 child 树)')
                        return {'status': 'failed', 'state': state, 'health': health,
                                'owner_check': owners,
                                'owner_check_status': 'mismatch',
                                'reason': 'dev_bringup',
                                'dev_bringup_detail': 'port_owner_mismatch',
                                'log_tail': _tail_text(out_path)}
            if status in ('failed', 'stopped'):
                health = evaluate_state_health(state)
                err = str(state.get('error') or '')
                if 'provider_absent' in err or 'provider_config_invalid' in err:
                    reason = 'provider_absent' if 'provider_absent' in err \
                        else 'provider_config_invalid'
                else:
                    reason = 'dev_bringup' if status == 'failed' else 'child_stopped'
                exit_code = None
                if child_proc is not None:
                    try:
                        exit_code = child_proc.poll()
                    except Exception:  # noqa: BLE001
                        exit_code = None
                return {'status': 'failed', 'state': state, 'health': health,
                        'reason': reason, 'dev_bringup_detail': err[:400] or None,
                        'child_exit_code': exit_code,
                        'log_tail': _tail_text(out_path)}
        if not _pid_alive(child_pid):
            state = read_json_file(state_path(tag)) or state
            exit_code = None
            if child_proc is not None:
                try:
                    exit_code = child_proc.poll()
                except Exception:  # noqa: BLE001
                    exit_code = None
            return {'status': 'failed', 'state': state,
                    'health': evaluate_state_health(state or {}),
                    'reason': 'dev_bringup', 'dev_bringup_detail': 'child_exited',
                    'child_exit_code': exit_code,
                    'log_tail': _tail_text(out_path)}
        if now - t0 > deadline_s:
            if kill_on_timeout:
                _terminate_pid_tree(child_pid, 'detached child(超时)')
            if saw_ready_claim:
                return {'status': 'failed', 'state': state,
                        'health': evaluate_state_health(state or {}),
                        'reason': 'dev_bringup',
                        'dev_bringup_detail': f'parent_deadline_{int(deadline_s)}s'
                                              f'_with_unhealthy_claim',
                        'log_tail': _tail_text(out_path)}
            return {'status': 'timeout', 'state': state,
                    'health': evaluate_state_health(state or {}),
                    'reason': f'parent_deadline_{int(deadline_s)}s'}
        if now - last_progress > stall_s:
            if kill_on_timeout:
                _terminate_pid_tree(child_pid, 'detached child(停滞)')
            if saw_ready_claim:
                return {'status': 'failed', 'state': state,
                        'health': evaluate_state_health(state or {}),
                        'reason': 'dev_bringup',
                        'dev_bringup_detail': f'no_progress_{int(stall_s)}s'
                                              f'_with_unhealthy_claim',
                        'log_tail': _tail_text(out_path)}
            return {'status': 'stall', 'state': state,
                    'health': evaluate_state_health(state or {}),
                    'reason': f'no_progress_{int(stall_s)}s'}
        time.sleep(DETACH_POLL_S)


def _result_payload(action, tag, status, state=None, child_pid=None, extra=None):
    state = state or {}
    payload = {
        'schema': PARENT_RESULT_SCHEMA,
        'tag': tag,
        'action': action,
        'status': status,
        'offset': state.get('offset'),
        'pid': state.get('pid'),
        'child_pid': child_pid if child_pid is not None else state.get('pid'),
        'parent_pid': os.getpid(),
        'ports': state.get('ports') or {},
        'bridge': state.get('bridge') or {},
        'kernel': state.get('kernel') or {},
        'hsg': state.get('hsg') or {},
        'provider': state.get('provider') or {},
        'warnings': state.get('warnings') or [],
        'error': state.get('error'),
        'state_path': state_path(tag),
        'logs': state.get('logs') or {},
        'finishedAt': now_iso(),
    }
    if extra:
        payload.update(extra)
    return payload


def _emit_result(payload, as_json, human_lines):
    if as_json:
        print(json.dumps(payload, ensure_ascii=False), flush=True)
    else:
        for line in human_lines:
            print(line, flush=True)


def _write_parent_result(tag, payload):
    try:
        atomic_write_json(parent_result_path(tag), payload)
    except OSError as exc:
        log(f'父结果写入失败（诊断降级）：{exc}', 'WARN')


def _should_clear_stale_state(existing, force=False, replace=False, pid_alive_fn=None):
    """旧 state 是否允许清除：不存在 / 进程已死 / 显式 --force|--replace。

    否则（存在 + pid 仍存活 + 未显式确认）→ False：**保留现场、报错不删**。
    """
    pid_alive_fn = pid_alive_fn or _pid_alive
    if not existing:
        return True
    if force or replace:
        return True
    return not pid_alive_fn(existing.get('pid'))


def cmd_detach(args, extra_args):
    global LOG_TO_STDOUT
    if args.json:
        LOG_TO_STDOUT = False
    tag = _rp.instance_tag()
    offset = _rp.offset()
    self_iteration = resolve_self_iteration(args.self_iteration)
    t_start = time.monotonic()
    existing = read_json_file(state_path(tag))

    # W4：隔离模式在**父进程 spawn 之前**判定；非法值 fail-loud（退出码 2，不 spawn）。
    try:
        resolve_isolation()
    except IsolationArgError as exc:
        print(f'[ERROR] {exc}', file=sys.stderr, flush=True)
        payload = _result_payload('start', tag, 'failed', existing, extra={
            'offset': offset, 'reason': 'invalid_isolation', 'error': str(exc)})
        payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
        _write_parent_result(tag, payload)
        _emit_result(payload, args.json, [
            f'status=failed tag={tag} reason=invalid_isolation',
            f'  {exc}',
            f'  state={payload["state_path"]}',
        ])
        return 2

    # S2（2026-11-20）：provider 默认 fail-closed——**spawn child 之前**在父进程预检；
    # 缺失/为空 ⇒ FAILED(provider_absent)，不 spawn kernel/bridge/dev。
    try:
        preflight_backend = resolve_kernel_backend(args.kernel_backend, args.legacy_kernel)
    except KernelArgError as exc:
        print(f'[ERROR] {exc}', file=sys.stderr, flush=True)
        payload = _result_payload('start', tag, 'failed', existing, extra={
            'offset': offset, 'reason': 'kernel_arg_invalid', 'error': str(exc)})
        payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
        _write_parent_result(tag, payload)
        _emit_result(payload, args.json, [
            f'status=failed tag={tag} reason=kernel_arg_invalid',
            f'  {exc}',
            f'  state={payload["state_path"]}',
        ])
        return 2

    if preflight_backend == 'prokaryon':
        preflight = check_provider_preflight(args)
        if preflight['status'] == 'failed':
            provider_state = {
                'status': 'absent' if preflight['reason'] == 'provider_absent' else 'invalid',
                'credential_present': False,
                'requireProvider': bool(args.require_provider),
                'allowNoProvider': bool(args.allow_no_provider),
                'error': preflight['error'],
            }
            print(f'[ERROR] provider 预检失败（{preflight["reason"]}）：{preflight["error"]}',
                  file=sys.stderr, flush=True)
            print('[ERROR] fail-closed：未启动 kernel/bridge/dev。补 key；仅 UI 诊断请显式 '
                  '--allow-no-provider', file=sys.stderr, flush=True)
            payload = _result_payload('start', tag, 'failed', existing, extra={
                'offset': offset,
                'reason': preflight['reason'],
                'error': preflight['error'],
                'provider': provider_state,
            })
            payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
            _write_parent_result(tag, payload)
            _emit_result(payload, args.json, [
                f'status=failed tag={tag} reason={preflight["reason"]}',
                f'  provider 预检未通过（fail-closed，未 spawn kernel/bridge/dev）',
                f'  state={payload["state_path"]}',
            ])
            return 1
        if preflight_stop_requested():
            payload = _result_payload('start', tag, 'stopped', existing, extra={
                'offset': offset,
                'phase': 'preflight_stop',
                'reason': 'test_stop_after_preflight',
                'provider': {
                    'status': preflight['status'],
                    'credential_present': preflight['status'] == 'present',
                    'requireProvider': bool(args.require_provider),
                    'allowNoProvider': bool(args.allow_no_provider),
                    'error': preflight['error'],
                },
            })
            payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
            _write_parent_result(tag, payload)
            _emit_result(payload, args.json, [
                f'status=stopped tag={tag} phase=preflight_stop（测试钩子，未 spawn）',
                f'  provider={payload["provider"]}',
                f'  state={payload["state_path"]}',
            ])
            return 0

    if args.replace and existing and _pid_alive(existing.get('pid')):
        log(f'--replace：先精确停止本实例（pid={existing.get("pid")}）…')
        _stop_instance(tag, existing)

    if existing and _pid_alive(existing.get('pid')) and existing.get('status') in (
            'starting', 'ready', 'degraded'):
        if existing.get('status') == 'starting':
            log(f'已有实例正在启动（pid={existing.get("pid")}）——等待其就绪（父总预算 '
                f'{int(DETACH_PARENT_DEADLINE_S)}s）…')
            remaining = max(5.0, DETACH_PARENT_DEADLINE_S - (time.monotonic() - t_start))
            waited = _wait_child_ready(tag, existing.get('pid'),
                                       os.path.join(instance_dir(tag),
                                                    'detached_child.out.log'),
                                       deadline_s=remaining, kill_on_timeout=False)
            if waited['status'] in ('ready', 'degraded'):
                state = waited['state']
                payload = _result_payload('start', tag, 'already_running', state)
                payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
                _write_parent_result(tag, payload)
                _emit_result(payload, args.json, [
                    f'already_running: {tag} 正在启动并已就绪',
                    f'  ports={payload["ports"]}',
                    f'  state={payload["state_path"]}',
                ])
                return 0
            if waited['status'] in ('timeout', 'stall'):
                payload = _result_payload('start', tag, waited['status'],
                                          waited.get('state'),
                                          child_pid=existing.get('pid'))
                payload['reason'] = waited.get('reason')
                payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
                _write_parent_result(tag, payload)
                _emit_result(payload, args.json, [
                    f'status={waited["status"]} tag={tag}（已有启动中的实例未在父预算内就绪；'
                    f'未再起第二个实例）',
                    f'  reason={waited.get("reason")}',
                    f'  state={payload["state_path"]}',
                ])
                return 1
            existing = read_json_file(state_path(tag)) or existing

        health = evaluate_state_health(existing)
        if health['core_healthy'] and existing.get('status') in ('ready', 'degraded'):
            payload = _result_payload('start', tag, 'already_running', existing)
            payload['health'] = health
            payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
            _write_parent_result(tag, payload)
            lines = [
                f'already_running: {tag} 已有健康实例（未重启、未清场、未杀）',
                f'  vite={payload["ports"].get("vite")} api={payload["ports"].get("api")} '
                f'bridge={payload["bridge"].get("port")} kernel={payload["kernel"].get("port")}',
                f'  hsg={payload["hsg"].get("status")} port={payload["hsg"].get("port")}',
            ]
            if payload['warnings']:
                lines.append(f'  WARN: {"; ".join(payload["warnings"])}')
            _emit_result(payload, args.json, lines)
            return 0
        if not (args.force or args.replace) and health['pid_alive']:
            # 进程仍存活但核心端口不健康：显式失败保留现场（不再起第二个同 tag child，
            # 避免两个 child 争写同一 state / 端口）。确认可清理后用 --replace。
            log(f'实例进程存活但不健康（status={existing.get("status")} pid={existing.get("pid")} '
                f'health={health}）——显式失败保留现场；确认后可 --replace', 'ERROR')
            payload = _result_payload('start', tag, 'unhealthy', existing,
                                      child_pid=existing.get('pid'))
            payload['health'] = health
            payload['reason'] = 'instance_alive_unhealthy'
            payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
            _write_parent_result(tag, payload)
            _emit_result(payload, args.json, [
                f'status=unhealthy tag={tag} pid={existing.get("pid")}（保留现场，未重启）',
                f'  health={health}',
                f'  state={payload["state_path"]}',
            ])
            return 1
        log(f'实例状态存在但非健康（status={existing.get("status")}，pid 存活={health["pid_alive"]}）'
            f'——按新实例启动；端口占用时将显式失败（--force/--replace 才清场）', 'WARN')

    if existing and existing.get('status') in ('starting', 'ready', 'degraded') \
            and not _pid_alive(existing.get('pid')):
        log(f'检测到陈旧状态（pid={existing.get("pid")} 不存活）——覆盖为新启动记录', 'WARN')

    # 先清除旧状态/旧父结果：父等待与观测以本轮产物为准；保留上一轮 failed/ready 会误判。
    # D6：但「旧 state 记录着仍存活进程」属现场证据——未 --force/--replace 时拒绝删除。
    existing_now = read_json_file(state_path(tag))
    if not _should_clear_stale_state(existing_now, args.force, args.replace):
        msg = (f'旧 state 仍记录存活进程（pid={existing_now.get("pid")} '
               f'status={existing_now.get("status")}）——拒绝清除旧状态；'
               f'确认可覆盖后使用 --force（或 --replace）')
        log(msg, 'ERROR')
        payload = _result_payload('start', tag, 'failed', existing_now, extra={
            'offset': offset, 'reason': 'stale_state_protected', 'error': msg})
        payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
        _write_parent_result(tag, payload)
        _emit_result(payload, args.json, [
            f'status=failed tag={tag} reason=stale_state_protected',
            f'  {msg}',
            f'  state={payload["state_path"]}',
        ])
        return 1
    for stale in (state_path(tag), parent_result_path(tag)):
        try:
            os.remove(stale)
        except OSError:
            pass
    # W4：同 offset 跨进程锁——child 会真正持有；父先做一次非阻塞探测，持有者存活即不 spawn。
    probe_lock = InstanceLock(tag)
    if not probe_lock.acquire():
        holder = probe_lock.holder_pid()
        if holder is not None and _pid_alive(holder):
            msg = (f'offset_in_use：实例 {tag} 已被存活进程持有（pid={holder}）'
                   f'——不 spawn、不杀')
            log(msg, 'ERROR')
            payload = _result_payload('start', tag, 'failed', existing, extra={
                'offset': offset, 'reason': 'offset_in_use', 'error': msg,
                'lock_holder_pid': holder})
            payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
            _write_parent_result(tag, payload)
            _emit_result(payload, args.json, [
                f'status=failed tag={tag} reason=offset_in_use',
                f'  {msg}',
                f'  state={payload["state_path"]}',
            ])
            return 2
        log(f'实例锁被占但持有者不可判定/已死（holder={holder}）——继续（由 child 再取锁判定）',
            'WARN')
    else:
        probe_lock.release()
    proc, out_path, err_path = _spawn_detached_child(tag, extra_args)
    log(f'detached 启动：parent={os.getpid()} child={proc.pid} tag={tag} '
        f'out={out_path} err={err_path}')
    remaining = max(5.0, DETACH_PARENT_DEADLINE_S - (time.monotonic() - t_start))
    waited = _wait_child_ready(tag, proc.pid, out_path, deadline_s=remaining,
                               child_proc=proc)
    payload = _result_payload('start', tag, waited['status'], waited.get('state'),
                              child_pid=proc.pid)
    payload['health'] = waited.get('health')
    payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
    if waited.get('reason'):
        payload['reason'] = waited['reason']
    for key in ('owner_check', 'owner_check_status', 'child_exit_code',
                'dev_bringup_detail', 'log_tail'):
        if waited.get(key) is not None:
            payload[key] = waited[key]
    if waited.get('warnings'):
        payload['warnings'] = list(payload.get('warnings') or []) + list(waited['warnings'])
    _write_parent_result(tag, payload)

    ok = waited['status'] in ('ready', 'degraded')
    lines = [
        f'status={payload["status"]} tag={tag} child={proc.pid} '
        f'elapsed={payload["elapsedMs"]}ms',
        f'  ports={payload["ports"]}',
        f'  bridge={payload["bridge"]} kernel={payload["kernel"]}',
        f'  hsg={payload["hsg"]}',
        f'  state={payload["state_path"]}',
        f'  logs={payload["logs"]}',
    ]
    if payload['warnings']:
        lines.append(f'  WARN: {"; ".join(payload["warnings"])}')
    if not ok:
        lines.append(f'  ERROR: {payload.get("error") or payload.get("reason") or "startup failed"}')
    _emit_result(payload, args.json, lines)
    return 0 if ok else 1


def _state_from_runtime_ports(tag, offset):
    """无 state 文件时的只读回退：从 `runtime_ports_<tag>.json` 构造观测形态。

    仅当文件存在且 pid 仍存活时采用（防陈旧投影冒充当前实例）；不写任何文件。
    dev-default 的陈旧 runtime_ports.json（pid 已死）→ 仍按 absent 处理。
    """
    name = 'runtime_ports.json' if tag == 'dev-default' else f'runtime_ports_{tag}.json'
    path = os.path.join(ROOT, 'test_reports', name)
    obj = read_json_file(path)
    if not obj:
        return None
    ports = obj.get('ports')
    if not isinstance(ports, dict):
        return None
    pid = obj.get('pid')
    if not _pid_alive(pid):
        return None
    bridge = {'port': ports.get('bridge'), 'owned': False}
    kernel = {'port': ports.get('kernel'), 'owned': False}
    hsg = {'port': hsg_port(), 'status': 'unknown', 'owned': False}
    return {
        'schema': STATE_SCHEMA, 'tag': tag, 'offset': int(obj.get('spectrumOffset', offset)),
        'status': 'running', 'phase': 'runtime_ports', 'pid': pid,
        'startedAt': obj.get('asOf'), 'updatedAt': obj.get('asOf'),
        'ports': {k: ports.get(k) for k in ('vite', 'cdp', 'api', 'kernel', 'bridge')},
        'bridge': bridge, 'kernel': kernel, 'hsg': hsg, 'logs': {},
        'warnings': ['state file absent; observed from runtime_ports'],
        'error': None, 'state_source': 'runtime_ports',
    }


def cmd_status(args):
    global LOG_TO_STDOUT
    if args.json:
        LOG_TO_STDOUT = False
    tag = _rp.instance_tag()
    offset = _rp.offset()
    state = read_json_file(state_path(tag))
    source = 'state' if state is not None else 'absent'
    if state is None:
        state = _state_from_runtime_ports(tag, offset)
        source = 'runtime_ports' if state is not None else 'absent'
    if state is None:
        payload = {'schema': PARENT_RESULT_SCHEMA, 'tag': tag, 'action': 'status',
                   'offset': offset, 'status': 'absent',
                   'state_path': state_path(tag),
                   'state_source': 'absent'}
        _emit_result(payload, args.json, [
            f'status=absent tag={tag} offset={offset} state={state_path(tag)}',
            f'  hint: 查询其他实例请设 EUREKA_SPECTRUM_OFFSET（如 59）',
        ])
        return 1
    health = evaluate_state_health(state)
    provider_absent = (state.get('provider') or {}).get('status') in (
        'absent', 'absent_by_opt_in')
    if provider_absent and health['core_healthy']:
        status = 'running_degraded'
    else:
        status = 'healthy' if health['healthy'] else (
            'running_degraded' if health['core_healthy'] else
            ('stale' if not health['pid_alive'] else 'unhealthy'))
    payload = _result_payload('status', tag, status, state)
    payload['health'] = health
    payload['state_source'] = source
    # D5：观察面的 pid 以**实时端口 owner** 为准；快照值保留为 spawn_pid（不混淆语义）。
    payload['kernel'] = _annotate_live_pid(payload.get('kernel'))
    payload['bridge'] = _annotate_live_pid(payload.get('bridge'))
    _emit_result(payload, args.json, [
        f'status={status} tag={tag} offset={payload.get("offset")} '
        f'pid={state.get("pid")} source={source}',
        f'  ports={payload["ports"]}',
        f'  bridge={payload["bridge"]} kernel={payload["kernel"]} hsg={payload["hsg"]}',
        f'  live_pid: kernel={payload["kernel"].get("pid")}'
        f'({payload["kernel"].get("pid_source")}) '
        f'bridge={payload["bridge"].get("pid")}'
        f'({payload["bridge"].get("pid_source")})',
        f'  health={health}',
    ])
    return 0 if health['core_healthy'] else 1


def _instance_guard_env_for(tag):
    """本实例守护/寻址 env：单点值 + 当前 env 显式覆盖（`--stop` 无需预置完整 env）。"""
    env = guardian_config.instance_guard_env(ROOT, tag)
    for key in list(env):
        value = os.environ.get(key)
        if value:
            env[key] = value
    return env


def _run_guard_stop(cmd, label):
    """经守护 `--stop` 停止本实例核/桥（无窗；有界 30s；失败只 WARN）。"""
    log(f'full 隔离：经守护 --stop 停止本实例{label}（不直接 taskkill 核/桥）')
    try:
        proc = subprocess.run(cmd, cwd=MODULES_DIR, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=30,
                              creationflags=_NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as exc:
        log(f'full 隔离：{label} 守护 --stop 失败（WARN，不阻断）：{exc}', 'WARN')
        return {'label': label, 'ok': False, 'error': str(exc)}
    ok = proc.returncode == 0
    if not ok:
        log(f'full 隔离：{label} 守护 --stop 返回 {proc.returncode}（WARN，不阻断）', 'WARN')
    return {'label': label, 'ok': ok, 'returncode': proc.returncode}


def _full_isolation_guard_stops(tag):
    """full 模式：经 kernel/bridge 守护 `--stop`（同一单点路径参数）停本实例核/桥。

    **shared 模式绝不调用本函数**（shared 永不杀核/共享桥）。
    """
    env = _instance_guard_env_for(tag)
    results = []
    lease = env.get('EUREKA_KERNEL_LEASE_PATH')
    guard = env.get('EUREKA_KERNEL_STANDALONE_GUARD_PATH')
    if lease or guard:
        cmd = [sys.executable, '-m', '模块0_核适配层.u0_kernel_standalone', '--stop']
        for flag, val in (('--lease', lease), ('--guard-path', guard),
                          ('--lock', env.get('EUREKA_KERNEL_LOCK_PATH')),
                          ('--launch-lock', env.get('EUREKA_KERNEL_LAUNCH_LOCK_PATH'))):
            if val:
                cmd += [flag, str(val)]
        results.append(_run_guard_stop(cmd, 'kernel'))
    bridge_guard = env.get('EUREKA_BRIDGE_STANDALONE_GUARD_PATH')
    if bridge_guard:
        cmd = [sys.executable, '-m', '模块0_核适配层.u0_bridge_standalone', '--stop',
               '--guard-path', str(bridge_guard)]
        results.append(_run_guard_stop(cmd, 'bridge'))
    return results


def _stop_wait_ports(state, isolation, own_pids, strict_filter=True):
    """停止后需等待释放的端口（W3 修正：排除他实例 owner 的相邻端口）。

    D 实测：相邻 offset 时 `api1 = api+1` 恰为下一实例的 `api`（dev-83 的 23417 =
    dev-84 的 api），旧实现把 `api1` 无条件算作本实例端口 → 误报 `stop_incomplete`。
    本函数在**杀进程前**按端口 owner 过滤：只保留「空闲 / owner 属于本实例 PID 集合」的
    端口；psutil 不可用（`strict_filter=False`）时保留旧口径（宁多等，不误报已释放）。
    """
    candidates = []
    for key in ('vite', 'api', 'api1'):
        val = (state.get('ports') or {}).get(key)
        if val:
            candidates.append(int(val))
    hsg = state.get('hsg') or {}
    if hsg.get('port') and hsg.get('owned'):
        candidates.append(int(hsg['port']))
    bridge = state.get('bridge') or {}
    if bridge.get('port') and (bridge.get('owned') or isolation == 'full'):
        candidates.append(int(bridge['port']))
    kernel = state.get('kernel') or {}
    if isolation == 'full' and kernel.get('port'):
        candidates.append(int(kernel['port']))
    if not strict_filter:
        return candidates
    out = []
    for p in candidates:
        owner = port_owner(p)
        if owner is None or int(owner) in own_pids:
            out.append(p)
    return out


def _stop_instance(tag, state):
    """精确停止本实例：child 树 + 记录的自有 dev/桥/HSG；**不杀核**、不杀 attach 共享面。

    full 隔离：本实例核/桥属本实例，经对应守护 `--stop` 停止（不直接 taskkill 核）；
    shared：逐字现状（永不杀核 / 共享桥）。
    """
    guard_stops = []
    isolation = state.get('isolation') or _isolation_or_shared()
    if isolation == 'full':
        try:
            guard_stops = _full_isolation_guard_stops(tag)
        except Exception as exc:  # noqa: BLE001 —— 守护停止失败不掩盖自有进程清理
            log(f'full 隔离：守护 --stop 异常（WARN，不阻断）：{type(exc).__name__}: {exc}', 'WARN')
    pids = []
    child_pid = state.get('pid')
    if _pid_alive(child_pid):
        pids.append(('start_dev child', child_pid))
    for name, rec in (('dev', state.get('dev') or {}),
                      ('bridge', state.get('bridge') or {}),
                      ('hsg', state.get('hsg') or {})):
        if name == 'dev':
            owned = True
        else:
            owned = bool(rec.get('owned'))
        if owned and rec.get('pid') and _pid_alive(rec.get('pid')):
            pids.append((f'{name}(owned)', rec.get('pid')))
    own_tree = _child_tree_pids(child_pid) if _pid_alive(child_pid) else set()
    own_pids = set(own_tree or set())
    for _, pid in pids:
        try:
            own_pids.add(int(pid))
        except (TypeError, ValueError):
            continue
    for rec_key in ('hsg', 'bridge', 'kernel'):
        rec = state.get(rec_key) or {}
        if rec.get('pid'):
            try:
                own_pids.add(int(rec['pid']))
            except (TypeError, ValueError):
                pass
    ports = _stop_wait_ports(state, isolation, own_pids,
                             strict_filter=own_tree is not None)
    seen = set()
    for label, pid in pids:
        if pid in seen:
            continue
        seen.add(pid)
        _terminate_pid_tree(pid, label)
    deadline = time.time() + 30.0
    while time.time() < deadline:
        if not any(port_listening(p) for p in ports):
            break
        time.sleep(0.5)
    released = not any(port_listening(p) for p in ports)
    merged = dict(state)
    merged.update({'status': 'stopped', 'stoppedAt': now_iso(),
                   'ports_released': released})
    try:
        atomic_write_json(state_path(tag), merged)
    except OSError:
        pass
    # 自有 HSG 全局记录同步为 stopped（防陈旧 ready/pid 残留误导后续 attach 判定）。
    hsg = state.get('hsg') or {}
    if hsg.get('port'):
        try:
            rec = read_json_file(hsg_state_path(hsg['port'])) or {}
            rec_pid = rec.get('pid')
            if rec.get('ownerTag') == tag and (
                    rec.get('owned') or rec_pid is None or not _pid_alive(rec_pid)):
                rec.update({'status': 'stopped', 'pid': None, 'stoppedAt': now_iso()})
                atomic_write_json(hsg_state_path(hsg['port']), rec)
        except OSError:
            pass
    # W3.3：成功停止后删除本 tag 的 runtime_ports 投影（他 tag 文件不触）。
    unlink_own_runtime_ports(tag, runtime_ports_path_for_tag(tag, state))
    return {'killed': pids, 'ports': ports, 'released': released,
            'guard_stops': guard_stops}


def _verify_projection_owner(projected, owner_fn=None):
    """无 state 回退的假停防护：投影 pid 必须等于投影端口（vite/api）的实时 owner。

    返回 {'status': 'ok'|'stop_refused'|'stop_unverified', ...}：
    - 任一可核对端口 owner != 投影 pid → `stop_refused`（拒绝假停，不杀任何进程）；
    - 全部可核对端口一致 → `ok`（可精确停该 pid）；
    - 无任何可核对端口（owner 读不到 / 缺 vite|api 口）→ `stop_unverified`（同样不杀）。
    """
    owner_fn = owner_fn or _listen_owner_pid
    ports = projected.get('ports') or {}
    expected = projected.get('pid')
    mismatches, unverified, matched = [], [], 0
    for key in ('vite', 'api'):
        port = ports.get(key)
        if not port:
            continue
        try:
            owner = owner_fn(int(port))
        except (TypeError, ValueError):
            owner = None
        if owner is None:
            unverified.append({'port_key': key, 'port': int(port)})
            continue
        try:
            same = int(owner) == int(expected)
        except (TypeError, ValueError):
            same = False
        if same:
            matched += 1
        else:
            mismatches.append({'port_key': key, 'port': int(port),
                               'owner_pid': int(owner)})
    if mismatches:
        return {'status': 'stop_refused', 'expected_pid': expected,
                'mismatches': mismatches, 'unverified': unverified}
    if matched == 0:
        return {'status': 'stop_unverified', 'expected_pid': expected,
                'mismatches': [], 'unverified': unverified}
    return {'status': 'ok', 'expected_pid': expected,
            'mismatches': [], 'unverified': unverified, 'matched': matched}


def cmd_stop(args):
    global LOG_TO_STDOUT
    if args.json:
        LOG_TO_STDOUT = False
    tag = _rp.instance_tag()
    state = read_json_file(state_path(tag))
    source = 'state'
    if state is None:
        # D6：无 state 时回退 runtime_ports 投影；但必须核对投影 pid 与端口 owner，
        # 否则会「只杀掉 electron」造成假停（审计 P0-3 / §6.2）。
        state = _state_from_runtime_ports(tag, _rp.offset())
        source = 'runtime_ports'
        if state is None:
            payload = {'schema': PARENT_RESULT_SCHEMA, 'tag': tag, 'action': 'stop',
                       'status': 'not_running', 'state_path': state_path(tag),
                       'state_source': 'absent'}
            _emit_result(payload, args.json, [f'not_running tag={tag}（无状态文件）'])
            return 0
        verdict = _verify_projection_owner(state)
        if verdict['status'] != 'ok':
            reason = ('projection_owner_mismatch' if verdict['status'] == 'stop_refused'
                      else 'projection_owner_unverified')
            error = ('投影 pid 与端口 owner 不一致，拒绝假停；不杀任何进程'
                     if verdict['status'] == 'stop_refused'
                     else '投影端口 owner 不可核对，拒绝假停；不杀任何进程')
            payload = {'schema': PARENT_RESULT_SCHEMA, 'tag': tag, 'action': 'stop',
                       'status': verdict['status'], 'state_path': state_path(tag),
                       'state_source': 'runtime_ports', 'reason': reason,
                       'error': error, 'expected_pid': verdict.get('expected_pid'),
                       'mismatches': verdict.get('mismatches'),
                       'unverified_ports': verdict.get('unverified'),
                       'killed': []}
            _emit_result(payload, args.json, [
                f'status={verdict["status"]} tag={tag}（{error}）',
                f'  expected_pid={verdict.get("expected_pid")}',
                f'  mismatches={verdict.get("mismatches")} '
                f'unverified={verdict.get("unverified")}',
            ])
            return 2
    health_before = evaluate_state_health(state)
    result = _stop_instance(tag, state)
    live_after = evaluate_state_health(dict(state, status='stopped'))
    payload = _result_payload('stop', tag,
                              'stopped' if result['released'] else 'stop_incomplete', state)
    payload['killed'] = result['killed']
    payload['instance_ports'] = result['ports']
    payload['ports_released'] = result['released']
    payload['guard_stops'] = result.get('guard_stops') or []
    payload['health_before'] = health_before
    payload['health_after'] = live_after
    payload['state_source'] = source
    _emit_result(payload, args.json, [
        f'status={payload["status"]} tag={tag}',
        f'  killed={result["killed"]}',
        f'  ports={result["ports"]} released={result["released"]}',
    ])
    return 0 if result['released'] else 1


NO_KILL_DEPRECATION = (
    '--no-kill 已废弃：默认即不清场（端口被占且无健康实例时默认显式失败保留现场；'
    '确认可清理后使用 --force/--replace 精确清场）。该参数仅为兼容保留，不改变任何行为。')


def emit_no_kill_deprecation(args, log_fn=None):
    """`--no-kill` 弃用提示（兼容别名，不改变行为）；返回提示文本 / None（可单测）。"""
    if not getattr(args, 'no_kill', False):
        return None
    msg = NO_KILL_DEPRECATION
    if log_fn is not None:
        log_fn(msg, 'WARN')
    return msg


def build_arg_parser():
    """CLI 参数表（拆出以便单测 help 文案与弃用口径）。"""
    parser = argparse.ArgumentParser(
        description='Eureka Agent 一键启动（默认 detached：父进程就绪后打印摘要并返回）')
    parser.add_argument('--no-kill', action='store_true',
                        help='已废弃：默认即不清场（端口被占且无健康实例时默认显式失败）；'
                             '仅为兼容保留，不改变任何行为')
    parser.add_argument('--scope', choices=['instance', 'all'], default='instance',
                        help='--force/--replace 清场范围：instance（默认，仅本实例端口 '
                             'owner 精确清理）/ all（已废弃别名，语义同 instance，'
                             '不按进程名全局清场）')
    parser.add_argument('--self-iteration', action='store_true',
                        help='「自迭代模式」：完整两套（端口/数据落点整体偏移，避开正常实例）')
    parser.add_argument('--require-kernel', action='store_true',
                        help='f36 W3/D11：核不可用则 fail-loud 退出（缺省 WARN + 继续；本脚本不拉起核）')
    parser.add_argument('--require-provider', action='store_true',
                        help='provider 凭据缺失/为空时 fail-loud（默认已 fail-closed；'
                             '本参数保留兼容，与默认等价；与 --allow-no-provider 冲突）')
    parser.add_argument('--allow-no-provider', action='store_true',
                        help='显式允许 provider 凭据缺失/为空（默认关；仅 UI 诊断；'
                             '状态 provider.status=absent_by_opt_in 且可见；'
                             '未注入/未继承 key；与 --require-provider 冲突）')
    parser.add_argument('--kernel-backend', choices=list(KERNEL_BACKENDS), default=None,
                        help='核后端：prokaryon（默认，新核 23336，自起/复用）/ '
                             'opencode（旧核 4096，lease/canonical + guard 探测）')
    parser.add_argument('--legacy-kernel', action='store_true',
                        help='等价 --kernel-backend opencode（旧核 4096）；'
                             '与显式 --kernel-backend prokaryon 冲突时 fail-loud')
    parser.add_argument('--legacy-bridge-guard', action='store_true',
                        help='共享桥回退栈内看护（SharedBridgeSupervisor/BridgeGuardian）；'
                             '缺省 = 独立桥守护 attach-only（等价 env EUREKA_LEGACY_BRIDGE_GUARD=1）')
    parser.add_argument('--foreground', action='store_true',
                        help='前台长驻（旧行为；调试用；日志 tee 到当前终端）')
    parser.add_argument('--detach', action='store_true',
                        help='显式 detached（默认即 detached；仅为可读性保留）')
    parser.add_argument('--json', action='store_true', help='输出机器可读 JSON 摘要')
    parser.add_argument('--status', action='store_true', help='只读返回本实例健康/端口')
    parser.add_argument('--stop', action='store_true',
                        help='精确停止本实例自有 PID 树（dev/自有桥/自有 HSG；永不杀核）')
    parser.add_argument('--force', action='store_true',
                        help='清场：按本实例端口 owner 精确清理后再启动（仅端口占用且非健康时）')
    parser.add_argument('--replace', action='store_true',
                        help='先精确停止本实例已记录进程，再启动')
    parser.add_argument('--internal-detach-child', action='store_true', help=argparse.SUPPRESS)
    return parser


def main():
    args = build_arg_parser().parse_args()
    if args.no_kill:
        emit_no_kill_deprecation(args, log)
    if args.scope == 'all':
        emit_scope_all_deprecation(log)

    if args.allow_no_provider and args.require_provider:
        print('[ERROR] --allow-no-provider 与 --require-provider 不能同时使用',
              file=sys.stderr)
        return 2
    if args.status and args.stop:
        print('[ERROR] --status 与 --stop 不能同时使用', file=sys.stderr)
        return 2
    if args.status:
        return cmd_status(args)
    if args.stop:
        return cmd_stop(args)
    if args.foreground and args.detach:
        print('[ERROR] --foreground 与 --detach 不能同时使用', file=sys.stderr)
        return 2

    extra_args = list(sys.argv[1:])
    if not args.foreground:
        return cmd_detach(args, extra_args)
    return run_foreground(args, extra_args)


def run_foreground(args, extra_args):
    """前台/child 入口：统一 try/finally，异常/中断精确清理自有进程。"""
    tag = _rp.instance_tag()
    state = ServiceState(tag, _rp.offset())
    state.start_heartbeat()
    state.update(logs={'start_dev': os.path.join(
        ROOT, 'test_reports', f'start_dev_{tag}.log' if tag != 'dev-default'
        else 'start_dev_latest.log')})
    RUNTIME.update({'dev': None, 'bridge': None, 'guardian': None, 'supervisor': None,
                    'hsg_proc': None, 'hsg_owned': False, 'hsg_port': hsg_port(),
                    'hsg_stop': None, 'hsg_thread': None})
    # W4：同 offset 跨进程锁（两种模式都启用）——获取失败不 spawn 任何子进程。
    instance_lock = InstanceLock(tag)
    if not instance_lock.acquire():
        holder = instance_lock.holder_pid()
        msg = (f'offset_in_use：实例 {tag} 已被持有（pid={holder}）'
               f'——不 spawn 任何子进程')
        log(msg, 'ERROR')
        print(f'[ERROR] {msg}', file=sys.stderr, flush=True)
        state.fail('offset_in_use')
        state.stop_heartbeat()
        return 2
    rc = 1
    error = None
    try:
        rc = _startup_and_wait(args, state)
    except KeyboardInterrupt:
        log('收到中断，精确清理本实例自有子进程…', 'WARN')
        error = 'keyboard_interrupt'
    except BaseException as exc:  # noqa: BLE001 —— 必须清理后如实上报
        error = f'{type(exc).__name__}: {exc}'
        log(f'启动异常：{error}——精确清理本实例自有子进程', 'ERROR')
    finally:
        try:
            _cleanup_runtime(state)
        finally:
            state.stop_heartbeat()
            instance_lock.release()
    final = state.data.get('status')
    if final != 'failed':
        if rc == 0 and error is None:
            state.finish('stopped')
        elif rc == 0 and error is not None:
            state.finish('stopped', error)
        else:
            state.finish('failed', error or f'startup_exit_{rc}')
    return rc


def _startup_and_wait(args, state):
    global LOG_FILE
    state.update(phase='preflight', status='starting')

    # W4：隔离模式判定（非法 → 打印 ERROR + 退出码 2，不 spawn）；full 模式注入本实例
    # 守护/寻址 env 与 full 端口族（shared 不新增任何 env/端口变化）。
    try:
        isolation = resolve_isolation()
    except IsolationArgError as exc:
        print(f'[ERROR] {exc}', file=sys.stderr, flush=True)
        state.fail(str(exc))
        return 2
    offset = _rp.offset()
    tag = _rp.instance_tag()
    if isolation == 'full':
        inst_env = guardian_config.instance_guard_env(ROOT, tag)
        _create_instance_guard_dirs(inst_env)
        os.environ.update(inst_env)
        full_ports = guardian_config.full_mode_ports(offset)
        if not os.environ.get('EUREKA_PROKARYON_PORT'):
            os.environ['EUREKA_PROKARYON_PORT'] = str(full_ports['kernel'])
        if not os.environ.get('EUREKA_HSG_PORT'):
            os.environ['EUREKA_HSG_PORT'] = str(full_ports['hsg'])
        state.update(isolation='full', instanceGuardPaths=inst_env)
        log(f'隔离模式：full（offset={offset} tag={tag}；kernel={full_ports["kernel"]} '
            f'bridge={_rp.base("bridge")} hsg={full_ports["hsg"]}；实例守护 env 已注入）')
    else:
        state.update(isolation='shared')

    # W3.3：早期清理 pid 已死的 runtime_ports 投影（不触本 tag / 活 pid / 他 tag 活文件）。
    _stale_removed = cleanup_stale_runtime_ports(log_fn=log)
    log(f'runtime_ports 早期清理：removed={len(_stale_removed)}（仅死 pid）')

    # M2（2026-10-08，F21 M1 A-2）：SI 判定统一入口——flag 或 env（EUREKA_SELF_ITERATION=1）
    # 任一命中即完整 SI 路径（防 env-only 混合态：桥/核 attach 共享 + XDG 不注入）。
    self_iteration = resolve_self_iteration(args.self_iteration)

    # F701（2026-11-17）：核后端解析 + prokaryon 前置（口/凭据/契约/落点）。任何一项失败
    # 都 fail-loud（非零退出），不进入桥/dev 启动。
    try:
        kernel_backend = resolve_kernel_backend(args.kernel_backend, args.legacy_kernel)
        prokaryon_port = resolve_prokaryon_port() if kernel_backend == 'prokaryon' else None
    except KernelArgError as exc:
        print(f'[ERROR] {exc}', file=sys.stderr, flush=True)
        state.fail(str(exc))
        return 2

    prokaryon_provider = None
    prokaryon_paths = None
    prokaryon_env = None
    provider_status = 'present'
    provider_error = None
    if kernel_backend == 'prokaryon':
        # S2（2026-11-20）：默认 fail-closed——凭据缺失/为空立即失败，不进入 kernel/bridge/dev。
        preflight = check_provider_preflight(args)
        if preflight['status'] == 'failed':
            provider_status = ('absent' if preflight['reason'] == 'provider_absent'
                               else 'invalid')
            provider_error = preflight['error']
            print(f'[ERROR] provider 预检失败（{preflight["reason"]}）：{provider_error}',
                  file=sys.stderr, flush=True)
            print('[ERROR] fail-closed：未启动 kernel/bridge/dev。补 key；仅 UI 诊断请显式 '
                  '--allow-no-provider', file=sys.stderr, flush=True)
            state.update(provider={'status': provider_status,
                                   'credential_present': False,
                                   'requireProvider': bool(args.require_provider),
                                   'allowNoProvider': bool(args.allow_no_provider),
                                   'error': provider_error})
            state.fail(f"{preflight['reason']}: {provider_error}")
            return 2
        provider_status = preflight['status']
        provider_error = preflight['error']
        prokaryon_provider = preflight['provider']
        if provider_status == 'absent_by_opt_in':
            print(f'[WARN] {provider_error}', file=sys.stderr, flush=True)
            print('[WARN] provider absent_by_opt_in（显式 --allow-no-provider）：仅 UI/诊断；'
                  '模型不可用，不注入也不继承 key', file=sys.stderr, flush=True)
            # 本启动器不携带/不使用凭据：剥掉进程级继承，防任何后续 spawn 意外继承。
            os.environ.pop('DEEPSEEK_API_KEY', None)
        prokaryon_paths = resolve_prokaryon_paths(_rp.instance_tag())
        if not os.path.isfile(prokaryon_paths['contract_path']):
            msg = (f'provider 契约文件缺失：{prokaryon_paths["contract_path"]}'
                   f'（fail-loud，不静默降级）')
            print(f'[ERROR] {msg}', file=sys.stderr, flush=True)
            state.fail(msg)
            return 2
        prokaryon_env = build_prokaryon_kernel_env(
            {}, port=prokaryon_port, truth_db=prokaryon_paths['truth_db'],
            provider=prokaryon_provider, contract_path=prokaryon_paths['contract_path'],
            model_ref=prokaryon_paths['model_ref'])
        state.update(provider={'status': provider_status,
                               'credential_present': provider_status == 'present',
                               'requireProvider': bool(args.require_provider),
                               'allowNoProvider': bool(args.allow_no_provider),
                               'error': provider_error
                               if provider_status != 'present' else None})
        if provider_status == 'absent_by_opt_in':
            state.warn('provider absent_by_opt_in：仅 UI 诊断（--allow-no-provider）；'
                       '未注入空 key；不注入也不继承外层 key')
        # 测试钩子：provider 预检通过后、任何 kernel/bridge/dev spawn 之前停下（无副作用验证）。
        if preflight_stop_requested():
            state.update(phase='preflight_stop', status='stopped',
                         stop_reason='test_stop_after_preflight')
            log('测试钩子 EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT=1：provider 预检通过后停止'
                '（未 spawn kernel/bridge/dev）', 'WARN')
            return 0

    # E59：先解析实例 env（含日志标签），再导入 bridge_guardian（其在 import 期读 env 落点）。
    env, ports, tag, offset, rp_path = build_instance_env(
        self_iteration, kernel_backend=kernel_backend, prokaryon_port=prokaryon_port,
        prokaryon_env=prokaryon_env, isolation=isolation)
    os.environ.update(env)
    if tag != 'dev-default':
        LOG_FILE = os.path.join(ROOT, 'test_reports', f'start_dev_{tag}.log')
    if not os.environ.get('EUREKA_BRIDGE_LOG_DIR'):
        env.setdefault('EUREKA_BRIDGE_LOG_DIR', os.path.join(MODULES_DIR, '模块0_核适配层', 'data', 'logs'))
    state.update(
        phase='kernel',
        ports={'vite': ports['vite'], 'cdp': ports['cdp'], 'api': ports['api'],
               'kernel': ports['kernel'], 'bridge': ports['bridge']},
        logs={'start_dev': LOG_FILE,
              'detached_child_out': os.path.join(instance_dir(tag), 'detached_child.out.log')},
        kernelBackend=kernel_backend,
        bridgeMode=resolve_bridge_mode(self_iteration),
        runtimePorts=rp_path)

    import bridge_guardian  # E17/T9-H：桥守护（须在 env 就绪后导入，落点随 env）

    log('=== Eureka Agent 一键启动 ===')
    if self_iteration:
        log(f'自迭代模式：offset=+{offset} tag={tag}；完整两套（端口/数据落点避让正常实例）')
    log(f'核后端：backend={kernel_backend}'
        + (f'（prokaryon port={prokaryon_port}）' if kernel_backend == 'prokaryon' else '（旧核 4096）'))
    log(f'端口谱：vite={ports["vite"]} cdp={ports["cdp"]} api={ports["api"]} '
        f'kernel={ports["kernel"]} bridge={ports["bridge"]}；runtime_ports={rp_path}')
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    kernel_info = None
    if kernel_backend == 'prokaryon':
        credential_present = provider_status == 'present'
        log(f'prokaryon 前置：provider_status={provider_status} '
            f'provider_credential_present={str(credential_present).lower()}'
            f'（key 不打印/不落盘）；contract={prokaryon_paths["contract_path"]}；'
            f'truth_db={prokaryon_paths["truth_db"]}；kernel_log={prokaryon_paths["log_path"]}')
        try:
            kernel_info = ensure_prokaryon_kernel(
                env, port=prokaryon_port, truth_db=prokaryon_paths['truth_db'],
                log_path=prokaryon_paths['log_path'],
                sidecar_path=prokaryon_paths['sidecar_path'], log_fn=log)
        except ProkaryonStartError as exc:
            if provider_status != 'present' and not args.require_kernel:
                # 无凭据（显式 opt-in 诊断）+ 冷启失败：不伪造核可用；仍尽量让 dev/UI 起来。
                log(f'prokaryon 新核不可用：{exc}', 'ERROR')
                log('provider absent_by_opt_in：dev/UI 仍继续启动，核能力不可用（模型不可用）。'
                    '显式路径：补 key 后默认启动，或 --legacy-kernel', 'WARN')
                state.warn(f'prokaryon kernel unavailable under provider absent: {exc}')
                state.update(kernel={'backend': 'prokaryon', 'port': prokaryon_port,
                                     'owned': False, 'status': 'failed',
                                     'error': str(exc)})
                kernel_info = None
            else:
                log(f'prokaryon 新核不可用：{exc}', 'ERROR')
                log('fail-loud 退出（不启动 dev；不劫持/不复用他进程核）', 'ERROR')
                state.fail(f'prokaryon: {exc}')
                return 1
        if kernel_info is not None:
            RUNTIME['kernel'] = kernel_info
            state.update(kernel={'backend': 'prokaryon', 'port': kernel_info['port'],
                                 'pid': kernel_info['pid'], 'owned': kernel_info['owned'],
                                 'reused': kernel_info['reused'], 'status': 'ready'})
            log(f'prokaryon 核基线：port={kernel_info["port"]} base={kernel_info["base_url"]} '
                f'pid={kernel_info["pid"]} owned={kernel_info["owned"]} '
                f'reused={kernel_info["reused"]} truth_db={kernel_info["truth_db"]} '
                f'log={kernel_info["log_path"]} '
                f'provider_status={provider_status} '
                f'provider_credential_present={str(credential_present).lower()}；'
                f'侧车={prokaryon_paths["sidecar_path"]}')
            # A′ W3：核成功后 ensure 独立守卫（adopt 该核并写 lease；start_dev 仍不写 lease）。
            guard_ensure = ensure_kernel_guardian(
                env, 'prokaryon', prokaryon_port,
                truth_db=prokaryon_paths['truth_db'],
                provider_contract=prokaryon_paths['contract_path'],
                model_ref=prokaryon_paths['model_ref'],
                log_fn=log, require_kernel=args.require_kernel)
            if not guard_ensure.get('ok'):
                if args.require_kernel:
                    state.fail(f"kernel guardian ensure failed: {guard_ensure.get('reason')}")
                    return 1
                log('kernel guardian ensure 未成功（WARN，不阻断启动）', 'WARN')
    else:
        # f36 W3/D11 + A′ W3：先 ensure 独立 kernel guardian（ensure only，生命期由 guard
        # 自身负责），再只探测 guard/lease；本脚本仍不直接 spawn 核。无 guard ⇒ WARN 继续，
        # `--require-kernel` ⇒ 核不可用即 fail-loud（在启动桥/dev 之前）。
        guard_ensure = ensure_kernel_guardian(
            env, 'opencode', ports['kernel'] or 4096,
            log_fn=log, require_kernel=args.require_kernel)
        if not guard_ensure.get('ok') and args.require_kernel:
            state.fail(f"kernel guardian ensure failed: {guard_ensure.get('reason')}")
            return 1
        guard_state = probe_kernel_guard(log)
        if not evaluate_kernel_startup(ports['kernel'], guard_state,
                                       require_kernel=args.require_kernel, log_fn=log):
            state.fail('kernel unavailable (--require-kernel)')
            return 1
        state.update(kernel={'backend': 'opencode', 'port': ports['kernel'],
                             'owned': False, 'guard': guard_state})

    bridge_mode = resolve_bridge_mode(self_iteration)
    sidecar_path = env['EUREKA_BRIDGE_SIDECAR_PATH']
    legacy_bridge_guard = (bool(getattr(args, 'legacy_bridge_guard', False))
                           or _env_truthy('EUREKA_LEGACY_BRIDGE_GUARD'))
    attach_bridge = None
    supervisor = None
    if bridge_mode == 'shared':
        if not legacy_bridge_guard:
            # A′ W2（2026-11-20）：默认「探测 → 拉起 standalone → attach-only」。
            # 桥看护脱离本实例树；本实例不建 SharedBridgeSupervisor/BridgeGuardian，
            # 桥口不进清场名单（属独立守护）。失败 fail-loud，不静默回落栈内 spawn。
            log('共享模式：bridge-guard=standalone-attach（独立桥守护，attach-only）；'
                '回退开关 --legacy-bridge-guard / EUREKA_LEGACY_BRIDGE_GUARD=1')
            ens = ensure_bridge_standalone(env, ports['bridge'], sidecar_path, log_fn=log)
            if not ens.get('ok'):
                log(f'共享桥独立守护不可用（{ens.get("reason")}）——fail-loud：不回落栈内 spawn；'
                    f'可用 --legacy-bridge-guard 回退 SharedBridgeSupervisor', 'ERROR')
                state.fail(f'standalone bridge unavailable: {ens.get("reason")}')
                return 1
            attach_bridge, fail_loud = probe_shared_bridge(ports['bridge'], sidecar_path)
            if fail_loud:
                log(f'共享模式：期望桥口 {ports["bridge"]} 被占但非健康桥（/healthz 无应答）'
                    f'——fail-loud（不劫持/不复用/不各自起桥）', 'ERROR')
                state.fail(f'bridge port {ports["bridge"]} occupied but unhealthy')
                return 1
            if attach_bridge is None:
                log(f'共享模式：standalone 守护已拉起但桥口 {ports["bridge"]} 无健康桥可 attach'
                    f'——fail-loud', 'ERROR')
                state.fail('standalone bridge not attachable')
                return 1
            if kernel_backend == 'prokaryon':
                expected_base = env.get('EUREKA_KERNEL_BASE_URL')
                sidecar_kernel_base = attach_bridge.get('kernelBaseUrl')
                if (not sidecar_kernel_base
                        or str(sidecar_kernel_base).rstrip('/')
                        != str(expected_base).rstrip('/')):
                    log(f'共享桥（standalone）目标核不一致（/healthz kernelBaseUrl='
                        f'{sidecar_kernel_base!r}，本实例 prokaryon base={expected_base!r}）'
                        f'——fail-loud（不覆盖）', 'ERROR')
                    state.fail('shared bridge kernel mismatch (standalone)')
                    return 1
            RUNTIME['supervisor'] = None
            log(f'共享模式：bridge-guard=standalone-attach（口 {ports["bridge"]}）'
                f'——本实例 attach-only，不建栈内 supervisor；桥口不进清场名单')
        else:
            # 回退栈（--legacy-bridge-guard）：SharedBridgeSupervisor 栈内守护，逐字保留旧行为。
            log('共享模式：bridge-guard=legacy-stack（--legacy-bridge-guard / '
                'EUREKA_LEGACY_BRIDGE_GUARD=1 回退）')
            # U-4（人类 2026-10-02）：普通多开 = 共享核/桥——检测已健康桥 → attach 复用；
            # 期望口被占但非健康桥 → fail-loud（不劫持、不复用、不各自起桥）。
            attach_bridge, fail_loud = probe_shared_bridge(ports['bridge'], sidecar_path)
            if fail_loud:
                log(f'共享模式：期望桥口 {ports["bridge"]} 被占但非健康桥（/healthz 无应答）'
                    f'——fail-loud（不劫持/不复用/不各自起桥）', 'ERROR')
                state.fail(f'bridge port {ports["bridge"]} occupied but unhealthy')
                return 1
            if kernel_backend == 'prokaryon' and attach_bridge is not None:
                # F701：prokaryon 下桥**必须**指向新核 base（经 spawn env 继承）；若复用的既有桥
                # 目标是别的核（如上一次 legacy 4096），attach 会让 dev 的核调用落到旧核——
                # fail-closed，不劫持他人桥、也不静默降级（指引人工停桥或改用 --legacy-kernel）。
                expected_base = env.get('EUREKA_KERNEL_BASE_URL')
                sidecar_kernel_base = attach_bridge.get('kernelBaseUrl')
                if not sidecar_kernel_base or str(sidecar_kernel_base).rstrip('/') != str(expected_base).rstrip('/'):
                    log(f'共享桥已存在但目标核不一致（sidecar kernelBaseUrl={sidecar_kernel_base!r}，'
                        f'本实例 prokaryon base={expected_base!r}）——fail-loud：不劫持他人桥；'
                        f'请先停止该桥后重试，或改用 --legacy-kernel', 'ERROR')
                    state.fail('shared bridge kernel mismatch')
                    return 1
            # U-4b 乙+（2026-10-04）：共享桥守护**外置**——任一幸存实例跑 SharedBridgeSupervisor，
            # 检测到共享桥消失即按共享语义经跨进程互斥重起（桥→本实例核，普通多开核数据同源）。
            # 解决「A 关 → B 失明」（build 报告 F2）。变更档：20261004_模块0_多开共享桥自愈.md
            supervisor = bridge_guardian.SharedBridgeSupervisor(
                bridge_port=ports['bridge'],
                spawn_fn=bridge_guardian.make_spawn_fn(
                    cmd=[sys.executable, '-m', '模块0_核适配层.u0_http_bridge'],
                    cwd=os.path.join(MODULES_DIR, '模块0_核适配层'), env=env),
                sidecar_path=sidecar_path, log_fn=log,
                stderr_path=env.get('EUREKA_BRIDGE_STDERR_PATH'))
            RUNTIME['supervisor'] = supervisor
            if attach_bridge is not None:
                log(f'共享模式：检测到已健康桥（口 {ports["bridge"]}）→ attach 复用；本实例不自起桥，'
                    f'改由跨实例共享守护托管自愈（任一幸存实例可互斥重起）')
            else:
                log(f'共享模式：期望桥口 {ports["bridge"]} 空闲 → 本实例起桥（共享桥首启方，跨进程互斥保护）')
    else:
        log(f'自迭代模式：桥独占（期望口 {ports["bridge"]}，scan+offset；完整两套）')

    api_candidates = (ports['api'], ports['api'] + 1)
    # E4：attach 的共享桥属他实例 → 清场不得含桥口（避免杀共享桥）。
    # 2026-10-05 防自杀修复①（f36 W3 沿用）：清场清单**剔除核口**——核（4096）由独立
    # kernel guardian 托管（本脚本不拉起/不停止），杀核 = 断共享核上全部会话/连接（含 agent
    # 宿主/客户端），F19 实证三起彻底卡死。核口被占 = 共享复用，仅记日志。
    owned_ports = [ports['vite'], ports['cdp'], *api_candidates]
    _prev = read_json_file(rp_path) or {}
    _prev_api = ((_prev.get('ports') or {}).get('api'))
    if isinstance(_prev_api, int) and not isinstance(_prev_api, bool) \
            and _prev_api not in owned_ports:
        # 实例 userData 持久化可能把 API 口顺延到 +2 以外（dev-71 实测 23407）；
        # 复用同 tag 的旧投影口纳入清场/占用检查（仅本实例文件，不跨 tag）。
        owned_ports.append(_prev_api)
    if attach_bridge is None:
        owned_ports.append(ports['bridge'])
    else:
        log('共享模式 attach：桥口不清场（属他实例共享桥）')
    if kernel_backend == 'prokaryon':
        # F701：新核口**永不进清场名单**——owned（本脚本本次自起）也在正常退出时保留，
        # 仅自起失败路径按 PID 精确清理（ensure_prokaryon_kernel 内）；reused 属他进程。
        if kernel_info is not None:
            log(f'prokaryon 核口 {ports["kernel"]}（pid={kernel_info["pid"]} '
                f'owned={kernel_info["owned"]} reused={kernel_info["reused"]}）'
                f'——不进清场名单（不按名/不按端口模糊杀）')
        else:
            log(f'prokaryon 核口 {ports["kernel"]} 不可用（provider absent 冷启失败）'
                f'——不进清场名单；dev 以核不可用形态继续', 'WARN')
    elif ports['kernel'] is None:
        log('核口 absent（lease/canonical 均不可用）——跳过核口监听检查；请先启动 kernel guardian（STARTUP.md §二）',
            'WARN')
    elif port_listening(ports['kernel']):
        log(f'核口 {ports["kernel"]} 已在监听（共享复用，不清场——核重启仅人类手动/GUI，STARTUP.md §一）')
    occupied = [p for p in owned_ports if port_listening(p)]
    if occupied:
        # 2026-11-20（无痛启动）：默认**不再清场**——端口被占但无健康实例 = 显式 fail 保留现场，
        # 防误杀同端口现有 dev。仅 --force / --replace 才按本实例端口 owner 精确清理。
        # `--no-kill` 已废弃为兼容别名（默认即不清场，不再有特殊分支）。
        if args.force or args.replace:
            log(f'端口 {occupied} 被占用——显式 {"--force" if args.force else "--replace"}：'
                f'仅按本实例端口 owner 精确清理（scope={args.scope}）', 'WARN')
            cleanup(owned_ports, scope=args.scope)
        else:
            log(f'端口 {occupied} 已被占用且无本实例健康状态——显式失败并保留现场；'
                f'确认可清理后使用 --force（或 --replace）', 'ERROR')
            state.fail(f'ports occupied (no healthy instance): {occupied}')
            return 1
    else:
        log('本实例端口空闲，无需清场')

    env['PYTHONPATH'] = MODULES_DIR

    # 桥接——先起（或共享模式 attach 复用），秒级就绪，dev 起来即可用
    # E17/T9-H：stdout/stderr 合流落盘（落点由 env EUREKA_BRIDGE_STDERR_PATH 决定）
    bridge = None
    guardian = None
    if attach_bridge is not None:
        # E2（attach 分支）：桥已在跑，无需等 sidecar；实际口 = attach 口。
        actual_bridge_port = int(attach_bridge['bridgePort'])
        if supervisor is not None:
            # U-4b 乙+（legacy）：attach 方也承守护（自愈外置，任一幸存实例可重起）。
            supervisor.attach()
        # F21 R9 弹窗批残余 b（2026-10-07，变更档 20261007_模块0_实例侧车attach刷新修复.md）：
        # attach 后刷新 sidecar + runtime_ports 为 live 值——实例目录复用时旧世代诊断件
        # 指死桥（dev-100 stale 8771/33844 实证），消费方（blackbox/portSpectrum）读到
        # 死桥 → 桥状态 unknown/失明。sidecar 修正 = supervisor.attach() 内收养
        # （_adopt_correct_sidecar，已正口早退幂等）；runtime_ports.bridge 在此合并写
        # （electron 起动后自会以 sidecar 镜像重写全量）。standalone-attach 无栈内 supervisor，
        # 仅按 live 健康载荷刷新 runtime_ports。
        _sc = read_bridge_sidecar(sidecar_path)
        refresh_runtime_ports_bridge(
            rp_path,
            _sc['bridgePort'] if _sc else actual_bridge_port,
            log_fn=log)
        _bridge_attach_mode = ('shared-attach' if supervisor is not None
                               else 'shared-standalone-attach')
        state.update(bridge={'port': actual_bridge_port, 'owned': False,
                             'pid': (_sc or {}).get('pid'), 'mode': _bridge_attach_mode})
    elif supervisor is not None:
        # U-4b 乙+：共享模式首启方——跨进程互斥下起桥（含「桥首启竞态 I-1」防护）。
        log(f'启动 U0 桥接（期望口 {ports["bridge"]}，跨进程互斥）…')
        boot = supervisor.spawn_initial()
        if boot == 'already_healthy':
            actual_bridge_port = ports['bridge']  # 竞态下他实例抢先起桥 → 视为 attach
            sc = read_bridge_sidecar(sidecar_path) or {}
            state.update(bridge={'port': actual_bridge_port, 'owned': False,
                                 'pid': sc.get('pid'), 'mode': 'shared-attach-race'})
        elif boot == 'spawned':
            sc = wait_bridge_sidecar(sidecar_path, 180)
            if sc is None:
                log('桥 sidecar 未就绪——启动失败，终止桥接并退出（fail-loud）', 'ERROR')
                supervisor.request_stop()
                supervisor.terminate_owned_bridge()
                state.fail('bridge sidecar not ready')
                return 1
            actual_bridge_port = int(sc['bridgePort'])
            state.update(bridge={'port': actual_bridge_port, 'owned': True,
                                 'pid': sc.get('pid'), 'mode': 'shared-owned'})
        else:
            log(f'共享桥未起（{boot}）——启动失败，fail-loud 退出', 'ERROR')
            supervisor.request_stop()
            state.fail(f'shared bridge not started: {boot}')
            return 1
    else:
        log(f'启动 U0 桥接（期望口 {ports["bridge"]}）…')
        spawn_bridge = bridge_guardian.make_spawn_fn(
            cmd=[sys.executable, '-m', '模块0_核适配层.u0_http_bridge'],
            cwd=os.path.join(MODULES_DIR, '模块0_核适配层'), env=env)
        bridge = spawn_bridge()
        RUNTIME['bridge'] = bridge
        guardian = bridge_guardian.BridgeGuardian(
            bridge, spawn_fn=spawn_bridge, log_fn=log, sidecar_path=sidecar_path)
        guardian.start()
        RUNTIME['guardian'] = guardian
        # E2：等 sidecar 就绪（含**实际口**）——不就绪 = fail-loud（不静默打期望口、不继续）。
        sc = wait_bridge_sidecar(sidecar_path, 180)
        if sc is None:
            log('桥 sidecar 未就绪——启动失败，终止桥接并退出（fail-loud）', 'ERROR')
            guardian.request_stop()
            bridge.terminate()
            state.fail('bridge sidecar not ready (dedicated)')
            return 1
        actual_bridge_port = int(sc['bridgePort'])
        state.update(bridge={'port': actual_bridge_port, 'owned': True,
                             'pid': sc.get('pid'), 'mode': 'dedicated'})

    # dev（Vite/API/CDP 端口随谱注入）——E59：dev 子进程必须携带 env。
    # F21 R9-5（2026-10-07，变更档 20261007_模块0_R9拉起黑框与桥就绪屏障.md G1）：
    # 补 creationflags=_NO_WINDOW——从无控制台父进程（opencode agent 宿主）拉起时，
    # node.exe 每次创建新控制台窗口（R9-5 黑框实测根因）。
    # R5 视觉批（2026-10-24，黑框再发修复，变更档 20261024_模块0_dev启动黑框再发修复.md）：
    # **不再经 npm**。npm 脚本会经 cmd.exe 子壳，
    # 在无控制台父进程下 cmd.exe 自建可见控制台（CREATE_NO_WINDOW 不传递到 cmd.exe），
    # 即 npm 黑框；改为 node.exe 直接执行 electron-vite bin（纯 node 链，无 cmd.exe），
    # 并显式 STARTUPINFO/SW_HIDE + ELECTRON_NO_ATTACH_CONSOLE（electron 不附着父控制台）。
    electron_vite = os.path.join(CHERRY_DIR, 'node_modules', 'electron-vite', 'bin', 'electron-vite.js')
    dev_env = dict(env)
    dev_env['ELECTRON_NO_ATTACH_CONSOLE'] = '1'
    dev_startup = None
    if os.name == 'nt':
        dev_startup = subprocess.STARTUPINFO()
        dev_startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        dev_startup.wShowWindow = 0
    log('启动 dev（electron-vite direct，日志逐行带时间戳）…')
    state.update(phase='dev')
    start_deadline = time.time() + STARTUP_DEADLINE_S
    fail_dev_hook = os.environ.get('EUREKA_START_DEV_TEST_FAIL_DEV') == '1'
    dev_cmd = ([sys.executable, '-c', 'import sys; sys.exit(7)'] if fail_dev_hook
               else [NODE, electron_vite, 'dev'])
    if fail_dev_hook:
        log('测试钩子 EUREKA_START_DEV_TEST_FAIL_DEV=1：使用快速退出占位进程替代 electron-vite', 'WARN')
    dev = subprocess.Popen(
        dev_cmd, cwd=CHERRY_DIR, env=dev_env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=_NO_WINDOW, startupinfo=dev_startup)
    RUNTIME['dev'] = dev
    state.update(dev={'pid': dev.pid, 'owned': True})
    threading.Thread(target=tee, args=(dev, 'dev'), daemon=True).start()

    ok_vite = wait_port(ports['vite'], max(1, min(180, start_deadline - time.time())),
                        '渲染层 dev server', proc=dev)
    actual_api = wait_api_ready(
        ports, max(1, min(180, start_deadline - time.time())), 'API Server',
        proc=dev, rp_path=rp_path)
    ok_api = actual_api is not None
    # E2（F-1 批4）：以 **sidecar 实际口**判桥健康（含 /healthz），不再以期望口判（防顺延假就绪）。
    ok_bridge = bridge_health_ok(actual_bridge_port)
    if not ok_bridge:
        # P1 桥就绪屏障（G4）：失败不复是一次性 ERROR——有界重试（守护可能正在
        # 重起假死/死亡桥），仍失败则显式标注「GES 将失明」+ 形态诊断指引。
        ok_bridge = wait_bridge_health_barrier(actual_bridge_port)
        if not ok_bridge:
            log('桥就绪屏障未通过（60s 复查仍不健康）——GES 事件透传将失明！'
                '形态排查：①口被占但 HTTP 死（过载假死，等 guardian 重起或人工处置）'
                '②sidecar 实际口漂移（查 bridge_instance.json）', 'ERROR')
    log(f'桥接健康检查：{"OK" if ok_bridge else "FAIL"}（实际口 {actual_bridge_port}，期望口 {ports["bridge"]}）',
        'INFO' if ok_bridge else 'ERROR')

    # 2026-11-20：桥就绪后托管 HSG 星轨（用**实际桥口**；8779 已健康则 attach，不重复）。
    state.update(phase='hsg')
    hsg_ctx = ensure_hsg_start(state, actual_bridge_port, tag)
    hsg_ctx['bridgePort'] = actual_bridge_port

    if kernel_backend == 'prokaryon' and ports['kernel'] is not None and kernel_info is not None:
        # F701：electron `buildRuntimePorts` 在 prokaryon（无 lease）下把 ports.kernel 写 null；
        # 本刷新合并写回实际新核口（只动 kernel/asOf；失败 WARN 不阻断），供冒烟叶/诊断面核对。
        refresh_runtime_ports_kernel(rp_path, ports['kernel'], log_fn=log)
        log(f'runtime_ports.ports.kernel 刷新为 {ports["kernel"]}（{rp_path}）')
    elif kernel_backend == 'prokaryon':
        log('runtime_ports.ports.kernel 不刷新：本实例核不可用（不写伪投影）', 'WARN')

    # 2026-09-26 弹窗风暴修复附带（缺陷2：启动失败挂起无人知晓）——
    # dev 进程在端口等待期间已退出 = 启动失败实锤，立即报错退出（非零码），
    # 不再落入 dev.wait() 无限挂起（脱离终端启动时孤儿挂起曾致弹窗风暴持续数分钟无人察觉）。
    if dev.poll() is not None:
        log(f'dev 进程已退出（exit={dev.returncode}）——启动失败，见上方 [dev] 日志；终止桥接并退出', 'ERROR')
        state.fail(f'dev_bringup: dev exited during startup (exit={dev.returncode})')
        return 1

    if kernel_backend == 'prokaryon':
        if prokaryon_health_ok(ports['kernel']):
            log(f'prokaryon 核（{ports["kernel"]}）已就绪（GET /healthz 200；'
                f'pid={(kernel_info or {}).get("pid")} owned={(kernel_info or {}).get("owned")} '
                f'reused={(kernel_info or {}).get("reused")} provider={provider_status}）')
        else:
            log(f'prokaryon 核（{ports["kernel"]}）健康探测失败——见内核日志 '
                f'{(prokaryon_paths or {}).get("log_path")}'
                f'（provider={provider_status}；模型/home 能力不可用）', 'WARN')
    elif ports['kernel'] is None:
        log('opencode 核：absent（lease/canonical 均不可用）——请先启动 kernel guardian'
            '（python -m 模块0_核适配层.u0_kernel_standalone，STARTUP.md §二）；本脚本不拉起核', 'WARN')
    elif http_ok(f'http://127.0.0.1:{ports["kernel"]}/api/health'):
        log(f'opencode 核（{ports["kernel"]}）已就绪（attach-only；核由独立 guard 托管）')
    else:
        log(f'opencode 核（{ports["kernel"]}）未就绪——等待 kernel guardian（STARTUP.md §二）；'
            f'本脚本不拉起/不重启核', 'WARN')

    if ok_vite and ok_api and ok_bridge:
        log('=== 端口全链路就绪：dev + API Server + 桥接（三端口 LISTENING）===')
    else:
        log('=== 存在未就绪组件，见上方 ERROR ===', 'ERROR')

    # 2026-11-20：HSG 就绪收口 + 状态文件对外宣告（父进程/--status 据此返回）。
    hsg_status = finalize_hsg(state, hsg_ctx)
    if actual_api is None:
        actual_api = ports['api']
    state.update(ports={'vite': ports['vite'], 'cdp': ports['cdp'], 'api': actual_api,
                        'api1': ports['api'] + 1,
                        'kernel': ports['kernel'], 'bridge': actual_bridge_port})
    if not (ok_vite and ok_api and ok_bridge):
        state.fail('dev_bringup: core ports not ready (vite/api/bridge)')
        return 1
    # W3.2：HSG failed/unavailable → 有界后台重试（不重启栈、不杀他实例；cleanup 置位即停）。
    if should_retry_hsg(hsg_status):
        start_hsg_retry_daemon(state, actual_bridge_port, tag)
    hsg_ok = hsg_status in ('ready', 'attached', 'disabled')
    provider_ok = provider_status == 'present'
    ready_status = 'ready' if (hsg_ok and provider_ok) else 'degraded'
    state.update(status=ready_status, phase='ports_ready')
    log(f'=== 启动状态：{ready_status}（HSG={hsg_status}，provider={provider_status}，'
        f'bridge={actual_bridge_port}，api={actual_api}，vite={ports["vite"]}）===')

    # F11-C：双口径汇报——端口就绪之上再等「渲染层可交互」（module-top），与人类体感对齐
    if ok_vite:
        if module_top.wait(timeout=180):
            log('里程碑：渲染层可交互（首个 module-top 已出现），dev 可开始活测')
        else:
            log('module-top 等待超时（180s）——渲染层未能完成首屏加载', 'ERROR')

    # 前台/child 长驻：等 dev 结束（KeyboardInterrupt 由 run_foreground 捕获后统一 finally 清理）。
    dev_rc = dev.wait()
    log(f'dev 已退出（exit={dev_rc}）——统一清理本实例自有子进程')
    if dev_rc not in (0, None):
        # S3：child 主体不得把「dev.wait() 返回」等同 ready；非 0 退出 = dev_bringup 失败。
        state.fail(f'dev_bringup: dev exited non-zero (exit={dev_rc})')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
