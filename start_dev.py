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
`runtime/logs/prokaryon_kernel_<tag>.{log,json}`（`EUREKA_PROKARYON_LOG_DIR` 可覆盖）。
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
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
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
RUNTIME_DIR = os.path.join(ROOT, 'runtime')
LOG_FILE = os.path.join(RUNTIME_DIR, 'start_dev_latest.log')

# E59：共享端口谱助手（tools/runtime_ports.py）——唯一真相源读取。
sys.path.insert(0, ROOT)
# W3（2026-11-21）：本进程内 `from 模块0_核适配层 import ...`（guardian ensure / --stop）
# 需要 modules 在 sys.path；此前依赖调用方预置 PYTHONPATH（未预置时独立跑 start_dev
# 会 ModuleNotFoundError，W3 隔离烟测实证）。此处显式补齐，子进程仍经 env PYTHONPATH。
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)
from tools import runtime_ports as _rp  # noqa: E402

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

# 系统 node（跨平台）：优先 EUREKA_NODE 显式覆盖，其次 PATH 上的 node（shutil.which），
# 不再硬编码 Windows 用户目录路径（macOS/Linux 直接调用系统 node）。
NODE = ((os.environ.get('EUREKA_NODE') or '').strip()
        or shutil.which('node')
        or ('node.exe' if os.name == 'nt' else 'node'))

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
PROKARYON_DEFAULT_MODEL_REF = 'deepseek/deepseek-v4-flash'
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
# 兼容别名（旧名；语义 = runtime 根）
TEST_REPORTS_DIR = RUNTIME_DIR
INSTANCES_DIR = os.path.join(RUNTIME_DIR, 'instances')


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
    return os.path.join(RUNTIME_DIR, name)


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
    test_dir = test_dir or RUNTIME_DIR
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
    """同 offset 跨进程互斥锁（`runtime/instances/<tag>/.instance.lock`）。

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



# ---------------------------------------------------------------------------
# F1（2026-11-23）：start_dev 日志零轮转修复——写前按大小轮转（与
# `modules/模块0_核适配层/u0_log_rotation.py` 同一语义，不另造一套）。
# 缺省 200MB × 保留 5 代（`<name>.1..5`）；env 可覆盖，缺省不报错。
# 只改文件不重启：活动实例加载的旧代码不受影响。
# ---------------------------------------------------------------------------
DEV_LOG_MAX_BYTES_ENV = 'EUREKA_DEV_LOG_MAX_BYTES'
DEV_LOG_BACKUP_COUNT_ENV = 'EUREKA_DEV_LOG_BACKUP_COUNT'
# f43 S5（2026-12-02）：默认上限 200MB -> 20MB。200MB 曾使单文件涨到 168MB（掩盖诊断、I/O 成本高）；
# 20MB × 5 代有界（env `EUREKA_DEV_LOG_MAX_BYTES` 仍可覆盖）。
DEV_LOG_DEFAULT_MAX_BYTES = 20 * 1024 * 1024
DEV_LOG_DEFAULT_BACKUP_COUNT = 5


def _env_int(name, default, minimum):
    """读正整数 env（缺省/非法/越界一律回落 default，不抛错）。"""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == '':
        return default
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return value if value >= minimum else default


def _load_log_rotation_module():
    """取 `u0_log_rotation`（adapter 目录未在 sys.path 时临时补齐）；不可用返回 None。"""
    try:
        import u0_log_rotation  # noqa: F401
        return u0_log_rotation
    except Exception:  # noqa: BLE001 —— helper 缺失只降级为无轮转，不阻断启动/日志
        pass
    adapter_dir = os.path.join(MODULES_DIR, '模块0_核适配层')
    if adapter_dir not in sys.path:
        sys.path.insert(0, adapter_dir)
    try:
        import u0_log_rotation  # noqa: F401
        return u0_log_rotation
    except Exception:  # noqa: BLE001
        return None


def dev_log_rotation_policy():
    """start_dev 日志轮转策略（env 覆盖；helper 不可用时返回 None）。"""
    module = _load_log_rotation_module()
    if module is None:
        return None
    return module.RotationPolicy(
        max_bytes=_env_int(DEV_LOG_MAX_BYTES_ENV, DEV_LOG_DEFAULT_MAX_BYTES, 1),
        backup_count=_env_int(DEV_LOG_BACKUP_COUNT_ENV, DEV_LOG_DEFAULT_BACKUP_COUNT, 0),
    )


def _open_dev_log_append(path):
    """打开日志追加句柄：写前按当前大小轮转（helper 不可用时退回普通 append）。"""
    module = _load_log_rotation_module()
    policy = dev_log_rotation_policy() if module is not None else None
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if module is not None and policy is not None:
        return module.open_rotated_append(path, policy)
    return open(path, 'a', encoding='utf-8')


def _append_dev_log_line(path, line):
    """追加一行（必要时先轮转）；任何轮转/IO 异常都降级为普通追加，不打断启动。"""
    module = _load_log_rotation_module()
    policy = dev_log_rotation_policy() if module is not None else None
    if module is not None and policy is not None:
        try:
            module.append_line(path, line, policy)
            return
        except OSError:
            pass
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, 'a', encoding='utf-8') as f:
            f.write(line if line.endswith('\n') else line + '\n')
    except OSError:
        pass


# ---------------------------------------------------------------------------
# F1-R1（2026-11-23）：detached 子进程 stdout/stderr 运行期轮转。
# `_open_dev_log_append` 只在 **open 时** 判大小；detached 子进程长跑期间直写继承
# 的文件句柄，单次运行内仍可无界增长（200MB 场景）。父进程 pump 不可行——父进程
# spawn 后即退出，pump 线程消失，子进程阻塞在满管道。故在 **子进程内** 自管：
# 每次 write 前检查活动文件大小，超阈值即 rename 为 `.1..N` 并重开，语义复用
# `u0_log_rotation.RotationPolicy` / `rotate_if_needed`，不另造一套。
# ---------------------------------------------------------------------------
DETACHED_CHILD_ENV = 'EUREKA_START_DEV_DETACHED_CHILD'
DETACHED_CHILD_OUT_NAME = 'detached_child.out.log'
DETACHED_CHILD_ERR_NAME = 'detached_child.err.log'


def detached_child_log_paths(tag):
    """detached 子进程 stdout/stderr 落点（父 spawn 与子自管轮转共用同一点）。"""
    inst = instance_dir(tag)
    return (os.path.join(inst, DETACHED_CHILD_OUT_NAME),
            os.path.join(inst, DETACHED_CHILD_ERR_NAME))


def _open_log_fd(path):
    """以追加方式打开日志 fd（无缓冲，供 _RotatingFdStream / 子进程 1/2 复用）。"""
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, 'O_BINARY'):
        flags |= os.O_BINARY
    return os.open(path, flags, 0o666)


class _RotatingFdStream(object):
    """写前按大小轮转的 fd 文本流（替换 detached 子进程的 sys.stdout/sys.stderr）。

    属于子进程自管：父进程 spawn 后即退出，无 pump 可用（继承句柄直写会无界增长）。
    每次 write 前判定活动文件 `size + 本次字节 > max_bytes` → 关闭 fd →
    `rotate_if_needed(force=True)`（`.1..N` 让位、最旧入 `archive/`）→ 重开。

    关键：Windows 下**任一未关闭句柄都会使 rename 失败**，故安装时用 `os.dup2` 把
    父进程继承的 1/2 换成自有 fd（继承句柄随之关闭），轮转前再关闭自有 fd。
    `bind_fd` 非空 = 固定绑定到该 fd（1/2），轮转后 `dup2` 回同一号，避免被别处抢占。
    helper 不可用时降级为普通追加（与 `_open_dev_log_append` 同口径，不阻断日志）。
    """

    def __init__(self, path, policy=None, fd=None):
        self.path = os.path.abspath(path)
        self.policy = policy
        self._module = _load_log_rotation_module() if policy is not None else None
        self._lock = threading.Lock()
        self.encoding = 'utf-8'
        self.errors = 'replace'
        self._bind_fd = fd
        self._fd = fd if fd is not None else _open_log_fd(self.path)

    def _should_rotate(self, pending_bytes):
        if self._module is None or self.policy is None:
            return False
        try:
            size = os.fstat(self._fd).st_size
        except OSError:
            size = 0
        return size > 0 and size + pending_bytes > self.policy.max_bytes

    def _restore_fd_locked(self):
        new_fd = _open_log_fd(self.path)
        if self._bind_fd is None:
            self._fd = new_fd
            return
        os.dup2(new_fd, self._bind_fd)
        if new_fd != self._bind_fd:
            os.close(new_fd)
        self._fd = self._bind_fd

    def _rotate_locked(self):
        """关闭 → 轮转 → 重开；轮转异常降级为普通追加（不打断启动）。"""
        fd = self._fd
        self._fd = None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            self._module.rotate_if_needed(self.path, self.policy, force=True)
        except Exception:  # noqa: BLE001 —— 日志有界是信号，任何轮转异常都降级为普通追加
            pass
        finally:
            self._restore_fd_locked()

    def _write_all_locked(self, payload):
        view = memoryview(payload)
        while view:
            written = os.write(self._fd, view)
            if written <= 0:
                raise OSError('日志 fd 写入失败（written=%r）' % (written,))
            view = view[written:]

    def write(self, data):
        if not isinstance(data, str):
            data = str(data)
        if not data:
            return 0
        payload = data.encode(self.encoding, self.errors)
        with self._lock:
            if self._fd is None:
                self._restore_fd_locked()
            if self._should_rotate(len(payload)):
                self._rotate_locked()
            self._write_all_locked(payload)
        return len(data)

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    def flush(self):
        # 无缓冲 fd 写入：flush 为语义 no-op（保留接口供 print(flush=True)/shutdown）。
        return None

    def close(self):
        fd = self._fd
        self._fd = None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def isatty(self):
        return False

    def fileno(self):
        if self._fd is None:
            raise ValueError('I/O operation on closed log stream')
        return self._fd

    @property
    def closed(self):
        return self._fd is None

    def writable(self):
        return True

    def readable(self):
        return False

    def seekable(self):
        return False

    def reconfigure(self, **kwargs):
        """兼容 `sys.stdout.reconfigure(...)`：编码/换行固定（日志行格式不得漂移）。"""
        errors = kwargs.get('errors')
        if errors:
            self.errors = errors
        return None


def make_rotating_log_stream(path, policy=None):
    """构造写前轮转 fd 流（自开 fd，不绑定 1/2）；helper 不可用 → 普通追加。"""
    return _RotatingFdStream(path, policy)


def install_child_rotating_streams(tag=None, out_path=None, err_path=None):
    """detached 子进程入口：把 sys.stdout/sys.stderr 换成写前轮转的流。

    仅当父进程注入 `EUREKA_START_DEV_DETACHED_CHILD=1` 时生效——直接
    `--foreground` 到终端不替换（终端不是长跑日志文件，且替换会吞掉终端输出）。

    ① 先 flush 旧流（保证切换不丢行）；② 以自有追加 fd `dup2` 到 1/2（同时关闭
    父进程继承的句柄，Windows 下这是运行期 rename 轮转成立的前提）；③ 绑定 1/2
    的轮转流。返回 (out_stream, err_stream)；未安装/helper 不可用返回 None。
    """
    if os.environ.get(DETACHED_CHILD_ENV) != '1':
        return None
    if isinstance(sys.stdout, _RotatingFdStream) and isinstance(sys.stderr, _RotatingFdStream):
        return (sys.stdout, sys.stderr)
    policy = dev_log_rotation_policy()
    if policy is None:
        return None
    if out_path is None or err_path is None:
        default_out, default_err = detached_child_log_paths(tag or _rp.instance_tag())
        out_path = out_path or default_out
        err_path = err_path or default_err
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError):
            pass
    out_fd = _open_log_fd(out_path)
    err_fd = _open_log_fd(err_path)
    os.dup2(out_fd, 1)
    if out_fd != 1:
        os.close(out_fd)
    os.dup2(err_fd, 2)
    if err_fd != 2:
        os.close(err_fd)
    sys.stdout = _RotatingFdStream(out_path, policy, fd=1)
    sys.stderr = _RotatingFdStream(err_path, policy, fd=2)
    return (sys.stdout, sys.stderr)


# ---------------------------------------------------------------------------
# F5（2026-11-23）：磁盘水位门——对称于内存门（aep avail_floor_mb=6144）。
# spawn 前检查工程盘剩余：WARN < 8192MB、REFUSE < 2048MB（env 可覆盖）。
# 缺省值保证 16GB+ 剩余不阻塞正常开发。
# ---------------------------------------------------------------------------
DISK_WARN_MB_ENV = 'EUREKA_DISK_WARN_MB'
DISK_HARD_MB_ENV = 'EUREKA_DISK_HARD_MB'
DISK_DEFAULT_WARN_MB = 8192
DISK_DEFAULT_HARD_MB = 2048


def evaluate_disk_gate(path=None):
    """工程盘剩余空间判定：{'status': ok|warn|refuse|unknown, 'free_mb', ...}。"""
    target = os.path.abspath(path or ROOT)
    warn_mb = _env_int(DISK_WARN_MB_ENV, DISK_DEFAULT_WARN_MB, 0)
    hard_mb = _env_int(DISK_HARD_MB_ENV, DISK_DEFAULT_HARD_MB, 0)
    try:
        usage = shutil.disk_usage(target)
    except OSError as exc:
        return {'status': 'unknown', 'free_mb': None, 'warn_mb': warn_mb,
                'hard_mb': hard_mb, 'path': target, 'error': str(exc)}
    free_mb = int(usage.free // (1024 * 1024))
    if free_mb < hard_mb:
        status = 'refuse'
    elif free_mb < warn_mb:
        status = 'warn'
    else:
        status = 'ok'
    return {'status': status, 'free_mb': free_mb, 'warn_mb': warn_mb,
            'hard_mb': hard_mb, 'path': target}


def disk_gate_refusal_message(gate):
    """REFUSE 的可行动错误（说明可回收项与命令提示），不得静默失败。"""
    return (
        f'磁盘余量不足：工程盘 {gate.get("path")} 可用 {gate.get("free_mb")}MB '
        f'< 硬门 {gate.get("hard_mb")}MB（EUREKA_DISK_HARD_MB 可调）。'
        f'可回收项：runtime/ 历史实例日志（start_dev_*.log / '
        f'instances/*/detached_child.*.log）、runtime/archive/、构建缓存；'
        f'示例：Get-ChildItem runtime -Recurse -File | '
        f'Where-Object {{ $_.Length -gt 200MB }} | Sort-Object Length -Descending。'
        f'释放到 ≥{gate.get("hard_mb")}MB 后重试。'
    )


def log_disk_gate(gate, log_fn=None):
    """按磁盘门 status 记录 WARN/ERROR；返回是否 REFUSE（供调用方决定停手）。"""
    log_fn = log_fn or log
    if gate['status'] == 'refuse':
        log_fn(disk_gate_refusal_message(gate), 'ERROR')
        return True
    if gate['status'] == 'warn':
        log_fn(f'磁盘余量偏低：工程盘 {gate.get("path")} 可用 {gate.get("free_mb")}MB '
               f'< WARN {gate.get("warn_mb")}MB（未阻断；建议清理 runtime/ 历史日志）',
               'WARN')
    return False


def log(msg, level='INFO'):
    elapsed = time.time() - T0
    line = f"{datetime.datetime.now():%H:%M:%S} [{level}] (+{elapsed:6.1f}s) {msg}"
    if LOG_TO_STDOUT:
        print(line, flush=True)
    _append_dev_log_line(LOG_FILE, line)


# 2026-09-26 弹窗风暴修复（T9-A.8 中断事故）：
# 旧实现 port_owner 每次调用 spawn 一个可见 powershell 进程，wait_port 以 0.5s 间隔轮询
# = dev 启动卡顿时每秒弹 2 个 PowerShell 窗口（实测弹窗风暴，ledger/20 器械缺陷登记）。
# 修复原则：热路径（轮询）零子进程——纯 socket 探测；冷路径（清场）单次 netstat/taskkill
# 且全部 CREATE_NO_WINDOW。改前快照：.trae/documents/archive/assets/20260926_start_dev_弹窗风暴修复前快照.py
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

# 任务2（2026-11-23）：spawn 前 baselines 自清理（fail-open；代码级自动机制）。
RECLAIM_ON_START_ENV = 'EUREKA_RECLAIM_ON_START'
RECLAIM_SUBPROCESS_TIMEOUT_S = 30


def _extract_kv_int(text, key):
    for token in str(text).split():
        if token.startswith(key + '='):
            try:
                return int(token.split('=', 1)[1])
            except (TypeError, ValueError):
                return None
    return None


def reclaim_userdata_baselines_on_start(env=None, log_fn=None):
    """回收历史 ide_panel/baselines（spawn 前置；任何失败只 WARN，不阻断启动）。

    活动实例目录由工具端 `--protect-active` 跳过；`EUREKA_RECLAIM_ON_START=0` 可关。
    返回 dict（ran/ok/freed_bytes/skipped/elapsed_s/...），便于单测与诊断。
    """
    env = os.environ if env is None else env
    log_fn = log_fn or log
    raw = str(env.get(RECLAIM_ON_START_ENV, '1')).strip().lower()
    if raw in ('0', 'false', 'no', 'off', 'disabled'):
        log_fn('baselines 自清理：已关闭（%s=%s）' % (RECLAIM_ON_START_ENV, raw))
        return {'ran': False, 'ok': None, 'reason': 'disabled', 'elapsed_s': 0.0}
    script = os.path.join(MODULES_DIR, '模块0_核适配层', 'u0_reclaim_userdata_archives.py')
    if not os.path.isfile(script):
        log_fn('baselines 自清理：跳过（工具不存在：%s）' % script, 'WARN')
        return {'ran': False, 'ok': None, 'reason': 'tool_missing', 'elapsed_s': 0.0}
    cmd = [sys.executable, script, '--apply', '--keep', '1', '--baselines',
           '--deadline', '20', '--protect-active']
    t0 = time.time()
    res = {'ran': True, 'ok': False, 'returncode': None, 'freed_bytes': None,
           'skipped': None, 'elapsed_s': 0.0, 'reason': ''}
    try:
        proc = subprocess.run(
            cmd, cwd=ROOT, capture_output=True, text=True,
            encoding='utf-8', errors='replace',
            timeout=RECLAIM_SUBPROCESS_TIMEOUT_S,
            creationflags=_NO_WINDOW)
    except Exception as exc:  # noqa: BLE001 —— fail-open，绝不阻断启动
        res['elapsed_s'] = round(time.time() - t0, 2)
        res['reason'] = '%s: %s' % (type(exc).__name__, exc)
        log_fn('baselines 自清理失败（WARN，不阻断启动）：%s' % res['reason'], 'WARN')
        return res
    res['elapsed_s'] = round(time.time() - t0, 2)
    res['returncode'] = proc.returncode
    info = None
    for line in (proc.stdout or '').splitlines():
        if line.startswith('[reclaim]'):
            info = line
    if info is not None:
        res['freed_bytes'] = _extract_kv_int(info, 'freed_bytes')
        res['skipped'] = _extract_kv_int(info, 'skipped')
    res['ok'] = proc.returncode in (0, 2) and info is not None
    if res['ok']:
        log_fn('baselines 自清理：freed_bytes=%s elapsed=%.1fs skipped=%s rc=%s'
               % (res['freed_bytes'], res['elapsed_s'], res['skipped'],
                  proc.returncode))
    else:
        res['reason'] = (proc.stderr or '').strip()[:200] or 'no [reclaim] summary'
        log_fn('baselines 自清理未完成（WARN，不阻断启动）：rc=%s %s'
               % (proc.returncode, res['reason']), 'WARN')
    return res



# f43 S2（2026-12-02）：baselines 自清理移出关键路径——后台线程执行，前台硬上限 ≤2s。
# f43 S3（2026-12-02）：前台上限归零——线程启动即返回（完全后台）；磁盘水位门独立生效。
BASELINES_FOREGROUND_CAP_S = 0.0


def reclaim_userdata_baselines_on_start_async(env=None, log_fn=None, emitter=None,
                                              join_timeout_s=BASELINES_FOREGROUND_CAP_S):
    """后台执行 baselines 自清理；前台最多等 `join_timeout_s`（默认 ≤2s），不阻断启动。

    返回 dict：`background=True` 表示前台超时后仍在后台跑；否则携带
    `reclaim_userdata_baselines_on_start` 的结果。fail-open：任何异常只 WARN + 事件。
    """
    log_fn = log_fn or log
    holder = {}

    def _work():
        try:
            holder['res'] = reclaim_userdata_baselines_on_start(env, log_fn)
        except Exception as exc:  # noqa: BLE001 —— fail-open
            holder['err'] = '%s: %s' % (type(exc).__name__, exc)

    t0 = time.time()
    try:
        worker = threading.Thread(target=_work, daemon=True, name='baselines-reclaim')
        worker.start()
        worker.join(timeout=max(0.0, float(join_timeout_s)))
    except Exception as exc:  # noqa: BLE001
        log_fn('baselines 自清理启动失败（WARN，不阻断启动）：%s' % exc, 'WARN')
        return {'ran': False, 'ok': None, 'reason': 'start_failed',
                'elapsed_s': round(time.time() - t0, 2)}
    elapsed = round(time.time() - t0, 2)
    if worker.is_alive():
        log_fn('baselines 自清理后台运行（前台已等 %.1fs；不阻断启动）'
               % join_timeout_s)
        # f43 S3：前台上限=0（纯后台）时不再发 degraded 事件——这是正常后台形态，非降级；
        # 只有显式设置了正向前台窗口且确实等超时才标记 degraded（保留可观测性）。
        if emitter is not None and float(join_timeout_s) > 0:
            try:
                emitter.emit('disk_gate', 'skip',
                             'baselines 自清理转后台（前台已等 %.1fs）' % join_timeout_s,
                             ['baselines:background'], degraded=True,
                             degraded_reasons=['baselines_background'])
            except Exception:  # noqa: BLE001
                pass
        return {'ran': True, 'ok': None, 'background': True, 'elapsed_s': elapsed}
    res = holder.get('res')
    if res is None:
        reason = holder.get('err') or 'no_result'
        log_fn('baselines 自清理无结果（WARN，不阻断启动）：%s' % reason, 'WARN')
        return {'ran': False, 'ok': None, 'reason': reason, 'elapsed_s': elapsed}
    res = dict(res)
    res['elapsed_s'] = elapsed
    res.setdefault('background', False)
    return res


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
    """返回监听该端口的 PID，无则 None（Windows: netstat -ano；POSIX: psutil / lsof）。"""
    if os.name != 'nt':
        try:
            import psutil
            for conn in psutil.net_connections(kind='inet'):
                if (conn.status == psutil.CONN_LISTEN and conn.laddr
                        and conn.laddr.port == int(port) and conn.pid):
                    return int(conn.pid)
        except Exception:  # noqa: BLE001 —— psutil 缺席/权限不足 → 走 lsof
            pass
        try:
            out = subprocess.run(
                ['lsof', '-nP', f'-iTCP:{int(port)}', '-sTCP:LISTEN', '-t'],
                capture_output=True, text=True,
                encoding='utf-8', errors='replace').stdout
            for line in out.splitlines():
                line = line.strip()
                if line.isdigit():
                    return int(line)
        except Exception:  # noqa: BLE001
            pass
        return None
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


def kill_port_tree(port, allowed_pids=None):
    """按端口 owner 精确终止——**仅当 owner ∈ 本实例已核验 PID 集**。

    f43（2026-12-02）：旧实现按端口 owner 直接 `taskkill /T /F`，`--force/--replace`
    时可能误杀外部 Cherry（pid 22768）或他实例。新增归属闸门：`allowed_pids is None`
    时退化为 `{os.getpid()}`（绝不按端口 owner 直接杀外部进程）。
    返回 dict（killed/reason/owner），便于单测与诊断。
    """
    pid = port_owner(port)
    if not pid:
        return {'killed': False, 'reason': 'no_owner', 'port': port, 'owner': None}
    if allowed_pids is None:
        allowed_pids = {os.getpid()}
    if pid not in allowed_pids:
        log(f'清场拒绝：端口 {port} owner PID {pid} 不属本实例已核验 PID 集'
            f'——拒绝 taskkill（外部/他实例进程）', 'WARN')
        return {'killed': False, 'reason': 'external_owner', 'port': port, 'owner': pid}
    log(f'清场：端口 {port} 被本实例已核验 PID {pid} 占用，整树终止')
    _kill_pid(pid, tree=True)
    return {'killed': True, 'reason': 'self_owned', 'port': port, 'owner': pid}


# f43：端口归属分类（纯函数，便于单测；不 spawn、不写文件）。
PORT_ROLE_VITE_CDP = ('vite', 'cdp')
PORT_ROLE_API = ('api', 'api+1')


def _pid_from_owner(owner):
    try:
        return int(owner)
    except (TypeError, ValueError):
        return None


def _self_instance_pid_set(state=None, extra_pids=None, tag=None):
    """本实例「已核验 PID」集合：本进程 + state pid/child + RUNTIME 自有进程 + 本 tag 投影 pid。"""
    pids = set()
    try:
        pids.add(int(os.getpid()))
    except Exception:  # noqa: BLE001
        pass
    data = getattr(state, 'data', state) if state is not None else None
    if isinstance(data, dict):
        for key in ('pid', 'child_pid'):
            v = data.get(key)
            if isinstance(v, int) and not isinstance(v, bool):
                pids.add(v)
    for key in ('dev', 'bridge', 'guardian', 'supervisor'):
        obj = RUNTIME.get(key)
        pid = getattr(obj, 'pid', None) if obj is not None else None
        if isinstance(pid, int) and not isinstance(pid, bool):
            pids.add(pid)
    try:
        _tag = tag or _rp.instance_tag()
        _p = runtime_ports_path_for_tag(_tag, data if isinstance(data, dict) else None)
        obj = read_json_file(_p) or {}
        v = obj.get('pid')
        if isinstance(v, int) and not isinstance(v, bool):
            pids.add(v)
    except Exception:  # noqa: BLE001
        pass
    for p in (extra_pids or ()):
        if isinstance(p, int) and not isinstance(p, bool):
            pids.add(p)
    return pids


def classify_port(port, self_pid_set=None, listening_fn=None, owner_fn=None):
    """单端口归属分类：FREE / SELF / EXTERNAL / UNVERIFIED / INVALID。"""
    listening_fn = listening_fn or port_listening
    owner_fn = owner_fn or port_owner
    self_pid_set = set(self_pid_set or ())
    try:
        port = int(port)
    except (TypeError, ValueError):
        return {'port': port, 'state': 'INVALID', 'owner': None}
    if not listening_fn(port):
        return {'port': port, 'state': 'FREE', 'owner': None}
    owner = _pid_from_owner(owner_fn(port))
    if owner is None:
        return {'port': port, 'state': 'UNVERIFIED', 'owner': None}
    if owner in self_pid_set:
        return {'port': port, 'state': 'SELF', 'owner': owner}
    return {'port': port, 'state': 'EXTERNAL', 'owner': owner}


def classify_ports(port_map, self_pid_set=None, listening_fn=None, owner_fn=None):
    return {name: classify_port(port, self_pid_set, listening_fn, owner_fn)
            for name, port in (port_map or {}).items()}


def decide_preflight_ports(port_map, self_pid_set=None, force=False, replace=False,
                           listening_fn=None, owner_fn=None):
    """端口预检决策（纯函数）：vite/cdp 外部占用 fail-fast；api 外部占用不 fatal。

    返回 {decision, classifications, fatal, nonfatal, cleanup_ports, cleanup_pids}。
    - `vite/cdp`：EXTERNAL/UNVERIFIED → fatal；SELF 陈旧 → 仅 --force/--replace 清场，否则 fatal。
    - `api/api+1`：任何占用 → nonfatal（交 Cherry +1..+20 顺延 + runtime_ports 实口）；
      SELF 陈旧且 --force/--replace → 纳入清场候选。
    """
    cls = classify_ports(port_map, self_pid_set, listening_fn, owner_fn)
    fatal, nonfatal = [], []
    cleanup_ports, cleanup_pids = [], []
    for name, info in cls.items():
        state = info['state']
        if state in ('FREE', 'INVALID'):
            continue
        if name in PORT_ROLE_API:
            nonfatal.append({'name': name, 'port': info['port'], 'owner': info['owner'],
                             'state': state,
                             'reason': 'self_api_stale' if state == 'SELF'
                             else 'external_api_fallback'})
            if state == 'SELF' and (force or replace):
                cleanup_ports.append(info['port'])
                if info['owner'] is not None:
                    cleanup_pids.append(info['owner'])
        elif name in PORT_ROLE_VITE_CDP:
            if state == 'SELF':
                if force or replace:
                    cleanup_ports.append(info['port'])
                    if info['owner'] is not None:
                        cleanup_pids.append(info['owner'])
                else:
                    fatal.append({'name': name, 'port': info['port'], 'owner': info['owner'],
                                  'state': state, 'reason': 'self_stale_requires_force'})
            else:
                fatal.append({'name': name, 'port': info['port'], 'owner': info['owner'],
                              'state': state,
                              'reason': 'external_vite_cdp_fail_fast'
                              if state == 'EXTERNAL' else 'owner_unverified_fail_fast'})
        else:
            # kernel/bridge 等由既有语义（attach/reuse/fail-loud）处理，不在本闸门 fatal。
            nonfatal.append({'name': name, 'port': info['port'], 'owner': info['owner'],
                             'state': state, 'reason': 'delegated_to_existing'})
    return {
        'decision': 'fail' if fatal else 'proceed',
        'classifications': cls,
        'fatal': fatal,
        'nonfatal': nonfatal,
        'cleanup_ports': cleanup_ports,
        'cleanup_pids': cleanup_pids,
    }


def preflight_ports_gate(args, state, ports, log_fn=None, exclude_roles=()):
    """spawn 前端口归属预检（fail-fast）：只决策 + 记录，不 spawn、不写文件。

    调用点必须在 baselines / kernel / bridge / dev 任何 spawn **之前**。
    返回 decide_preflight_ports 的结果；调用方据 decision 决定 fail/清场。

    `exclude_roles`：本模式不会 bind 的角色（如 prebuilt 壳不 bind vite），
    从预检中排除，避免旧 vite 占用被误判 fatal。
    """
    log_fn = log_fn or log
    self_pids = _self_instance_pid_set(state)
    api = ports.get('api')
    port_map = {
        'vite': ports.get('vite'),
        'cdp': ports.get('cdp'),
        'api': api,
        'api+1': (int(api) + 1) if api is not None else None,
    }
    for _role in (exclude_roles or ()):
        port_map.pop(_role, None)
    decision = decide_preflight_ports(
        port_map, self_pids,
        force=bool(getattr(args, 'force', False)),
        replace=bool(getattr(args, 'replace', False)))
    for item in decision['nonfatal']:
        if item['name'] in PORT_ROLE_API:
            log_fn(f"端口 {item['name']}={item['port']} 被占用"
                   f"（owner={item['owner']}, state={item['state']}）——不 fatal："
                   f"交 Cherry 原生 +1..+20 顺延 + runtime_ports 实口", 'WARN')
    for item in decision['fatal']:
        owner = item['owner']
        owner_desc = f'pid={owner}' if owner else 'pid=未知（无法核验归属）'
        log_fn(f"端口 [{item['port']}]（{item['name']}）被占用（{owner_desc}, state={item['state']}）"
               f"——fail-fast（核/桥/dev 尚未拉起）；建议：释放该端口或改用 "
               f"EUREKA_SPECTRUM_OFFSET=N 换 offset", 'ERROR')
    return decision


ALL_SCOPE_DEPRECATION = (
    '--scope=all 的按名全局清场已废弃，现仅按本实例端口 owner 精确清理'
    '（与 --scope=instance 等价）；不会再按镜像名杀 node/electron。')


def emit_scope_all_deprecation(log_fn=None):
    """`--scope=all` 兼容别名：只发迁移提示，不做任何按名清场；返回提示文本（可单测）。"""
    msg = ALL_SCOPE_DEPRECATION
    if log_fn is not None:
        log_fn(msg, 'WARN')
    return msg


def cleanup(ports, scope='instance', log_fn=None, allowed_pids=None):
    """按**本实例端口**清场（E59）：只杀 owner ∈ 本实例已核验 PID 集的进程。

    f43：新增 `allowed_pids` 归属闸门（None → `{os.getpid()}`），
    绝不按端口 owner 直接 `taskkill` 外部进程。`scope='all'` 仅为兼容别名。
    """
    if allowed_pids is None:
        allowed_pids = {os.getpid()}
    allowed_pids = set(allowed_pids)
    results = []
    for p in ports:
        results.append(kill_port_tree(p, allowed_pids=allowed_pids))
    if scope == 'all':
        emit_scope_all_deprecation(log_fn or log)
    time.sleep(1)
    return results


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
        # f43 R1：api 外占非 fatal —— 但**外部 owner 的监听不能当本实例 API 就绪**。
        # 事故实证（2026-12-02）：外部 Cherry 占 23333，旧逻辑直接返回 23333 → 父进程
        # owner 核对判 dev_bringup。此处仅采纳 owner ∈ child 树 的候选；psutil 不可用
        # （tree=None）时回退旧行为并 WARN（不伪造，交由父 owner 核对兜底）。
        tree = _child_tree_pids(proc.pid) if proc is not None else None
        for p in sorted(candidates):
            if not port_listening(p):
                continue
            if proc is not None and tree is not None:
                owner = _listen_owner_pid(p)
                if owner not in tree:
                    log(f'{label} 候选端口 {p} 被外部/非本实例进程监听'
                        f'（owner={owner}，不属 dev child 树）——跳过，继续等待顺延口', 'WARN')
                    continue
            log(f'{label} 就绪（实际端口 {p} LISTENING；候选 {sorted(candidates)}）')
            return p
        if proc is not None and proc.poll() is not None:
            log(f'{label} 等待中止：dev 进程已退出（exit={proc.returncode}）', 'ERROR')
            return None
        time.sleep(0.5)
    log(f'{label} 等待超时（{timeout_s}s，候选端口 {sorted(candidates)} 均无本实例监听）', 'ERROR')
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


def _descendant_pids_fallback(root_pid):
    """POSIX 无 psutil 时的子进程收集：`ps -axww -o pid=,ppid=` 建树后 BFS。"""
    try:
        cp = subprocess.run(['ps', '-axww', '-o', 'pid=,ppid='],
                            capture_output=True, text=True, timeout=5)
    except Exception:  # noqa: BLE001 —— ps 不可用 → 仅根 PID 自身
        return []
    children = {}
    for line in (cp.stdout or '').splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        try:
            p = int(parts[0])
            pp = int(parts[1])
        except ValueError:
            continue
        children.setdefault(pp, []).append(p)
    out = []
    seen = {int(root_pid)}
    stack = [int(root_pid)]
    while stack:
        cur = stack.pop()
        for child in children.get(cur, []):
            if child not in seen:
                seen.add(child)
                out.append(child)
                stack.append(child)
    return out


def _kill_pid(pid, *, tree=False, grace_s=3.0):
    """跨平台精确终止指定 PID（禁按名/按端口模糊杀）。

    Windows：`taskkill /PID <pid> /F`（tree=True 追加 `/T`）。
    POSIX：`psutil`（缺席回退 `ps` 建树）收集递归子进程 → `SIGTERM` → 有界等待
    grace_s → 仍存活者 `SIGKILL`。
    返回 True 表示已发出终止动作（调用方自行用 `_pid_alive` 核验是否已消失）。
    """
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or pid == os.getpid():
        return False
    if os.name == 'nt':
        cmd = ['taskkill', '/PID', str(pid), '/F'] + (['/T'] if tree else [])
        try:
            subprocess.run(cmd, capture_output=True, creationflags=_NO_WINDOW)
        except OSError as exc:
            log(f'清理：终止 PID {pid} 失败：{exc}', 'WARN')
            return False
        return True
    pids = [pid]
    if tree:
        children = None
        try:
            import psutil
            try:
                children = [int(c.pid) for c in psutil.Process(pid).children(recursive=True)]
            except Exception:  # noqa: BLE001 —— 已退出/权限不足 → 再试 ps 回退
                children = None
        except Exception:  # noqa: BLE001 —— psutil 缺席
            children = None
        if children is None:
            children = _descendant_pids_fallback(pid)
        seen = {pid}
        for cpid in children:
            if cpid not in seen:
                seen.add(cpid)
                pids.append(cpid)

    def _gone(target):
        if not _pid_alive(target):
            return True
        try:
            import psutil
            return psutil.Process(target).status() == psutil.STATUS_ZOMBIE
        except Exception:  # noqa: BLE001 —— 不可判定 → 以 _pid_alive 为准
            return not _pid_alive(target)

    # 子树先于父发 SIGTERM（子进程先退，避免父先死使其被 init 收编成孤儿；仍在 pids 中覆盖）
    for target in reversed(pids):
        try:
            os.kill(target, signal.SIGTERM)
        except OSError:
            pass
    deadline = time.time() + max(0.0, float(grace_s))
    while time.time() < deadline:
        if not any(not _gone(p) for p in pids):
            return True
        time.sleep(0.1)
    for target in pids:
        if not _gone(target):
            try:
                os.kill(target, signal.SIGKILL)
            except OSError:
                pass
    return True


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
    return os.path.join(RUNTIME_DIR, 'kernel_standalone_guard.json')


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
    # 本地降级 provider sidecar 绝对路径：经 guard `--env` 显式注入核 env（不在
    # INSTANCE_ENV_KEYS，可穿过两轮消毒；核侧 sidecar_path 优先读该键）。
    # 防御纵深（防未来调用点回归）：若本 env 含实例 tag，而 sidecar 为空、或仍是未按
    # tag 解析的 `eureka-local-model-default.json` 回落值，则按 tag 重解析后再转发；
    # 已显式 override 成非 default 路径时原样保留，绝不覆盖。
    sidecar = env.get('EUREKA_LOCAL_MODEL_SIDECAR')
    sidecar_tag = str(env.get('EUREKA_INSTANCE_TAG') or '').strip()
    if sidecar_tag and (not sidecar
                        or os.path.basename(str(sidecar))
                        == 'eureka-local-model-default.json'):
        sidecar = os.path.join(tempfile.gettempdir(),
                               f'eureka-local-model-{sidecar_tag}.json')
    if sidecar:
        args += ['--env', f'EUREKA_LOCAL_MODEL_SIDECAR={sidecar}']
    # provider key 覆盖文件绝对路径同样经 guard `--env` 显式下发（与 sidecar 同理，
    # 确保穿过 guard 两轮 env 消毒直达核 env；app 按同一 tag 写文件）。
    provider_keys_path = env.get('EUREKA_PROVIDER_KEYS_PATH')
    if provider_keys_path:
        args += ['--env', f'EUREKA_PROVIDER_KEYS_PATH={provider_keys_path}']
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
    # 优先原生 `deepseek`；回退 legacy `Cherry-deepseek`（兼容旧 opencode.json）。
    entry = None
    provider_key = None
    if isinstance(providers, dict):
        for candidate in ('deepseek', 'Cherry-deepseek'):
            candidate_entry = providers.get(candidate)
            if isinstance(candidate_entry, dict):
                entry = candidate_entry
                provider_key = candidate
                break
    if not isinstance(entry, dict):
        raise ProviderConfigError(
            'provider 配置缺少 deepseek 条目（原生 deepseek 或 legacy Cherry-deepseek；'
            'fail-loud，不静默降级）')
    options = entry.get('options')
    if not isinstance(options, dict) or not options:
        raise ProviderConfigError(
            f'{provider_key}.options 缺失/非对象（fail-loud，配置 malformed）')
    base_url = options.get('baseURL')
    if not isinstance(base_url, str) or not base_url.strip():
        raise ProviderConfigError(
            f'{provider_key}.options.baseURL 缺失/为空（fail-loud，配置 malformed）')
    api_key = options.get('apiKey')
    # 2026-11-20：凭据缺失/为空不再默认降级——默认 fail-closed（provider_absent），
    # 仅显式 `--allow-no-provider`（UI 诊断）放行；配置 malformed（条目/options/baseURL
    # 非法）仍属 ProviderConfigError → fail-loud。
    if not isinstance(api_key, str) or not api_key.strip():
        raise ProviderCredentialAbsent(
            f'{provider_key}.options.apiKey 缺失/为空（默认 fail-closed；'
            '仅显式 --allow-no-provider 允许 UI 诊断）')
    return {'api_key': api_key.strip(), 'base_url': base_url.strip().rstrip('/')}


# ---- 实例配置 seed（F41，2026-11-21）--------------------------------------------------------
# 与产品 UI spawn 同语义：多开 / 全新 userData 实例首启拿不到 llm provider 配置 ⇒ UI
# 「未绑定模型」。产品侧通道（EurekaInstanceLauncher.spawnInstance:726-781 +
# 渲染层 ConfigSeedService.buildSeedPayload）在 spawn **前**把白名单 llm 配置写成
# `<实例 userData>/eureka_config_seed.json`，新实例首启经 EurekaInstance_ReadSeed
# 一次性读取并**即删**（同文件 :455-490 / :898-918）。
#
# CLI 没有父实例渲染层 store，唯一同源可取的配置 = 本脚本已在用的 provider 配置
# （`provider_config_path()`：`~/.config/opencode/opencode.json`，与核 env 注入同源）。
# 映射规则（单一来源 + 确定性映射，变更档 20261121_模块0_dev实例seed与历史加载.md +
# 20261201_模块0_多开供应商配置seed修复.md）：
#   **遍历全局核 config `provider` 段中所有 provider**（原生 id 优先；兼容 legacy
#   `Cherry-*`、回退使用），逐条：`<id>` / `Cherry-<id>` → seed provider.id = `<id>`（核侧
#   同步按原生 `<id>` 写入契约，prokaryon 不再加 `Cherry-` 前缀；不新增共享 config 条目）；
#   `npm` → type（anthropic /
#   openai-response / 其余 openai）；`options.baseURL` → apiHost；`options.apiKey` →
#   apiKey（原样，不打印）；`models` 键 → models[].id（name 保序）；顶层 `model` =
#   `<id>/<modelId>`（兼容 `Cherry-<id>/<modelId>`）→ defaultModel/quickModel/
#   translateModel/topicNamingModel（解析失败取首个可用 provider 的首个 model）。
#   无 key 的 provider 跳过并记入 meta。
# 纪律：key 只从既有配置读入并原样写入目标 seed；不打印、不进日志、不进 state。
CONFIG_SEED_FILENAME = 'eureka_config_seed.json'
CONFIG_SEED_SCHEMA_VERSION = 1
CONFIG_SEED_PROVIDER_PREFIX = 'Cherry-'  # legacy 前缀；仅用于兼容识别旧条目，不再生成该命名


def _native_provider_id(config_key):
    """config provider key → 原生 provider id（去 legacy `Cherry-` 前缀；原生 id 原样）。"""
    if config_key.startswith(CONFIG_SEED_PROVIDER_PREFIX):
        return config_key[len(CONFIG_SEED_PROVIDER_PREFIX):]
    return config_key


def _seed_provider_type(npm):
    """核侧 npm 包名 → Cherry ProviderType（与产品 Provider.type 取值域一致）。"""
    npm = (npm or '').strip()
    if 'anthropic' in npm:
        return 'anthropic'
    if npm == '@ai-sdk/openai':
        return 'openai-response'
    return 'openai'


def _seed_initial_llm_settings():
    """llm.settings 初值（对齐渲染层 store/llm.ts initialState；seed 导入按 Object.assign
    整体覆盖该键，缺键会把它置空 ⇒ 必须补齐，不能省略）。"""
    return {
        'ollama': {'keepAliveTime': 0},
        'lmstudio': {'keepAliveTime': 0},
        'gpustack': {'keepAliveTime': 0},
        'vertexai': {'serviceAccount': {'privateKey': '', 'clientEmail': ''},
                     'projectId': '', 'location': ''},
        'awsBedrock': {'authType': 'iam', 'accessKeyId': '', 'secretAccessKey': '',
                       'apiKey': '', 'region': ''},
        'cherryIn': {'accessToken': '', 'refreshToken': ''},
    }


def _seed_provider_usable(entry):
    """provider 条目是否可用于 seed：options.baseURL 与 options.apiKey 均非空字符串。

    无 key / 无 baseURL 的条目不进 seed（由调用方计入 meta.skipped_providers）。
    """
    if not isinstance(entry, dict):
        return False
    options = entry.get('options')
    if not isinstance(options, dict) or not options:
        return False
    base_url = options.get('baseURL')
    api_key = options.get('apiKey')
    if not isinstance(base_url, str) or not base_url.strip():
        return False
    if not isinstance(api_key, str) or not api_key.strip():
        return False
    return True


def _build_seed_provider(config_key, entry):
    """provider 条目（原生 id 或 legacy `Cherry-<id>`）→ (seed provider dict, models list)；不读取/不打印 key。"""
    provider_id = _native_provider_id(config_key)
    models_src = entry.get('models') if isinstance(entry.get('models'), dict) else {}
    models = []
    for mid in sorted(models_src.keys()):
        name = (models_src.get(mid) or {}).get('name') or mid
        models.append({'id': mid, 'name': name, 'provider': provider_id, 'group': ''})
    options = entry['options']
    provider = {
        'id': provider_id,
        'type': _seed_provider_type(entry.get('npm')),
        'name': entry.get('name') or provider_id,
        'apiKey': options['apiKey'].strip(),
        'apiHost': options['baseURL'].strip().rstrip('/'),
        'models': models,
        'enabled': True,
    }
    return provider, models


def build_config_seed_payload(path=None):
    """按产品 seed 形状构造实例配置 payload（**遍历全局核 config 全部 provider**）。

    返回 `(payload, meta)`；meta 只含 id / 计数 / 键名 / 模型名，**绝不含 key**。
    失败抛 `ProviderConfigError`（由调用方判定 fail-open）：
      - 配置不可读 / 非法 JSON / 缺 `provider` 段；
      - **无任何可用 provider**（有 key + baseURL）或其均无 models。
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
    providers_src = obj.get('provider') if isinstance(obj, dict) else None
    if not isinstance(providers_src, dict):
        raise ProviderConfigError('provider 配置缺少 provider 段（seed 不生成）')

    # 原生 key 优先：同一原生 id 同时存在原生与 legacy `Cherry-<id>` 时，原生胜出；
    # legacy 仅在无原生对应时回退使用。绝不生成 `Cherry-` 命名。
    selected_keys = {}
    skipped = []
    for key in sorted(k for k in providers_src if isinstance(k, str)):
        native_id = _native_provider_id(key)
        if native_id in selected_keys:
            if key == native_id:
                # 原生 key 后到（sorted 中 `Cherry-` 在原生之前）→ 覆盖 legacy
                selected_keys[native_id] = key
            else:
                # legacy 重复 → 跳过（原生优先）
                skipped.append(key)
            continue
        selected_keys[native_id] = key

    seed_providers = []
    for native_id in sorted(selected_keys):
        key = selected_keys[native_id]
        entry = providers_src.get(key)
        if not _seed_provider_usable(entry):
            skipped.append(key)
            continue
        provider, _models = _build_seed_provider(key, entry)
        seed_providers.append(provider)
    if not seed_providers:
        raise ProviderConfigError(
            '未找到任何可用 provider（有 key + baseURL；seed 不生成）')

    # 顶层 `model` = `<id>/<modelId>`（兼容 `Cherry-<id>/<modelId>`）解析；
    # 解析失败回落首个可用 provider 的首个 model。
    chosen = None
    model_ref = obj.get('model')
    if isinstance(model_ref, str) and '/' in model_ref:
        ref_key, ref_model = model_ref.rsplit('/', 1)
        ref_provider_id = _native_provider_id(ref_key)
        for provider in seed_providers:
            if provider['id'] != ref_provider_id:
                continue
            chosen = next((m for m in provider['models'] if m['id'] == ref_model), None)
            break
    if chosen is None:
        for provider in seed_providers:
            if provider['models']:
                chosen = provider['models'][0]
                break
    if chosen is None:
        raise ProviderConfigError('可用的 provider 均无 models（seed 不生成）')

    payload = {
        'schemaVersion': CONFIG_SEED_SCHEMA_VERSION,
        'llm': {
            'providers': seed_providers,
            'defaultModel': chosen,
            'quickModel': chosen,
            'translateModel': chosen,
            'topicNamingModel': chosen,
            'quickAssistantId': '',
            'settings': _seed_initial_llm_settings(),
        },
        'onboardingCompleted': True,
    }
    meta = {
        'source': 'provider_config_path',
        'provider_ids': [p['id'] for p in seed_providers],
        'providers_total': len(seed_providers),
        'models_total': sum(len(p['models']) for p in seed_providers),
        'target_model': chosen['id'],
        'target_provider': chosen['provider'],
        'skipped_providers': skipped,
        'has_key': all(bool(p['apiKey']) for p in seed_providers),
    }
    return payload, meta


def write_config_seed(user_data_dir, payload):
    """写 `<userData>/eureka_config_seed.json`（原子写；先于 dev spawn，零时序竞态）。"""
    os.makedirs(user_data_dir, exist_ok=True)
    target = os.path.join(user_data_dir, CONFIG_SEED_FILENAME)
    tmp = target + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, target)
    return target


def check_provider_preflight(args):
    """provider 预检（parent / child 共用；默认 fail-closed）。

    返回 dict：{status, provider, error, reason}
      - `present`：凭据可用；
      - `absent_by_opt_in`：显式 `--allow-no-provider`（仅 UI 诊断；**跳过配置读取与校验**）；
      - `failed` + `reason=provider_absent`：默认 / `--require-provider`（不 spawn）；
      - `failed` + `reason=provider_config_invalid`：malformed / 条目缺失 / baseURL 非法（fail-loud）。

    纪律：错误消息只含字段名与原因，**绝不含 key 明文**。
    """
    if bool(getattr(args, 'allow_no_provider', False)):
        # 显式 --allow-no-provider：完全跳过 provider 配置检查（不读文件、不校验 schema/key）。
        return {
            'status': 'absent_by_opt_in',
            'provider': None,
            'error': 'provider 预检已跳过（--allow-no-provider；未读取配置）',
            'reason': None,
        }
    try:
        provider = read_provider_config()
        return {'status': 'present', 'provider': provider, 'error': None, 'reason': None}
    except ProviderCredentialAbsent as exc:
        return {'status': 'failed', 'provider': None,
                'error': str(exc), 'reason': 'provider_absent'}
    except ProviderConfigError as exc:
        return {'status': 'failed', 'provider': None,
                'error': str(exc), 'reason': 'provider_config_invalid'}


def resolve_prokaryon_paths(tag, env=None):
    """prokaryon 落点（truth DB / 日志 / 侧车 / provider 契约 / model ref）。

    确定性路径（供独立冒烟叶核对与精确清理）：
    - truth DB：`EUREKA_TRUTH_DB` > `<模块>/data/truth_eureka.db`
    - 日志：`EUREKA_PROKARYON_LOG_DIR` > `<root>/runtime/logs` 下的
      `prokaryon_kernel_<tag>.log`
    - 侧车：`EUREKA_PROKARYON_SIDECAR` > 同目录 `prokaryon_kernel_<tag>.json`
    """
    env = os.environ if env is None else env
    log_dir = (env.get('EUREKA_PROKARYON_LOG_DIR') or '').strip() or os.path.join(
        RUNTIME_DIR, 'logs')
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
    # 本地兜底 provider 的凭证：本地 llama 忽略 Authorization，但核的凭证门要求非空
    # key。缺失时补 dummy（不覆盖既有 env）；「无任何标准 provider」场景下 DEEPSEEK key
    # 可能缺席，此时本地兜底仍需可调用。端口由 EUREKA_LOCAL_PORT/EUREKA_LOCAL_BASE_URL
    # 注入（契约 base_url 用占位符，不写死端口）。
    env.setdefault('EUREKA_LOCAL_API_KEY', 'dummy')
    # 本地降级 provider sidecar 绝对路径显式下发：guard/核 env 消毒会剔除
    # `EUREKA_INSTANCE_TAG`（`kernel_guardian.INSTANCE_ENV_KEYS`），核侧仅凭 tag 会
    # 回落 `eureka-local-model-default.json`（非本实例）⇒ overlay 不注入本地口 ⇒
    # `provider_contract_base_missing`。该键不在消毒名单，可穿过 guard 两轮消毒直达核 env
    # （核侧 `local_model_sidecar.sidecar_path` 已优先读该键）。尊重既有 override。
    _sidecar_tag = str((base_env or {}).get('EUREKA_INSTANCE_TAG') or '').strip() or 'default'
    env.setdefault(
        'EUREKA_LOCAL_MODEL_SIDECAR',
        os.path.join(tempfile.gettempdir(),
                     f'eureka-local-model-{_sidecar_tag}.json'))
    # provider key 覆盖文件绝对路径：与 sidecar 同理，guard/核 env 消毒会剔除
    # `EUREKA_INSTANCE_TAG`，核侧仅凭 tag 会回落 `default` 而与 app 的实例 tag 不匹配。
    # 该键不在消毒名单，可直达核 env；app 运行时按同一 tag 写文件，改 key 后热生效。
    env.setdefault(
        'EUREKA_PROVIDER_KEYS_PATH',
        os.path.join(tempfile.gettempdir(),
                     f'eureka-provider-keys-{_sidecar_tag}.json'))
    if provider:
        env['DEEPSEEK_API_KEY'] = provider['api_key']
        env.pop('EUREKA_PROVIDER_ABSENT', None)
    else:
        # provider absent：**不注入空 key / 不继承外来 key / 不伪造模型可用**。
        env.pop('DEEPSEEK_API_KEY', None)
        env['EUREKA_PROVIDER_ABSENT'] = '1'
    env['EUREKA_KERNEL_MIRROR_LEGACY_LIMIT'] = PROKARYON_KERNEL_MIRROR_LEGACY_LIMIT
    # 分片 worker 以 `-m 模块i_EurekaProkaryon.aep.shard_worker` 启动（cwd=模块根），
    # 需 modules 在 PYTHONPATH 才能解析顶级包；与 kernel_guardian.ProkaryonBackendStrategy
    # 的核 env（PYTHONPATH/PYTHONUTF8/NO_PROXY）保持一致。
    env['PYTHONPATH'] = MODULES_DIR
    env['PYTHONUTF8'] = '1'
    env['NO_PROXY'] = '*'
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
    _kill_pid(pid, tree=True)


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


# ---------------------------------------------------------------------------
# W76：CUI checkpoint producer（模块14 生产端）由产品栈默认拉起。
#   - 默认 on（arm=F1-v2）；`--no-cui` 关闭；`EUREKA_F1_DISABLE=1` 令 producer 跑 S0。
#   - 无窗 spawn（CREATE_NO_WINDOW + STARTUPINFO SW_HIDE）；按自身 PID 树精确清理。
#   - 不新增端口：producer 只消费共享/本实例桥的 SSE，写进独立 CUI data dir。
# ---------------------------------------------------------------------------
CUI_PRODUCER_MODULE = '模块0_核适配层.u0_cui_producer'
CUI_PRODUCER_LOG_NAME = 'cui_producer.log'
CUI_PRODUCER_REPORT_NAME = 'cui_producer_report.json'
CUI_DEFAULT_ARM = 'F1-v2'
# W81: default live-learner architecture = B4 (independent learner process); the
# child is spawned by the producer (hidden) and reaped with the producer's own PID
# tree. ``--cui-arch b3|inline`` / ``EUREKA_F1_ARCH`` switch; b4 requires F1-v2.
CUI_DEFAULT_ARCH = 'b4'
# W79：producer 必须知道「启动基线覆盖目录」，否则 prokaryon post-exec 帧
# （``pre_exec=False``）对首次写入无法重建 before image → ``pre_image_unavailable``
# → F1-v2 不产生 step 打点。``sandbox/`` 是本仓默认的 agent 可写工作区（gitignore
# ``/sandbox/``）；`EUREKA_CUI_BASELINE_PREFIXES`（`;`/`,` 分隔，工作区相对路径）可覆盖。
CUI_DEFAULT_BASELINE_PREFIXES = ('sandbox',)


def _resolve_cui_baseline_prefixes(env):
    """producer ``--baseline-prefix`` 列表（工作区相对路径）。

    优先 ``EUREKA_CUI_BASELINE_PREFIXES``（`;` 或 `,` 分隔）；未设则回落
    ``CUI_DEFAULT_BASELINE_PREFIXES``（``sandbox``）。该前缀决定 producer 启动快照
    范围：前缀内「启动时不存在」的写视为新建（before=None），可产 step 决策。
    """
    raw = (env.get('EUREKA_CUI_BASELINE_PREFIXES')
           or os.environ.get('EUREKA_CUI_BASELINE_PREFIXES') or '').strip()
    if raw:
        parts = []
        for chunk in raw.replace(';', ',').split(','):
            item = chunk.strip().replace('\\', '/').strip('/')
            if item:
                parts.append(item)
        if parts:
            return parts
    return list(CUI_DEFAULT_BASELINE_PREFIXES)


def _resolve_cui_data_dir(env, tag, offset, isolation='shared'):
    """CUI 数据目录（2026-12-04 改共享）：shared → 共享缺省；full → 按实例派生。

    单点 = `guardian_config.cui_data_dir`；显式 `EUREKA_CUI_DATA_DIR` 若指向旧的
    实例私有目录（test_reports/instances/），shared 模式下忽略（避免误当共享目录）。
    """
    try:
        data_dir = guardian_config.cui_data_dir(
            env, tag=tag, offset=offset, isolation=isolation)
    except Exception:  # noqa: BLE001 —— 配置异常时退回实例私有目录（不阻断启动）
        data_dir = os.path.join(instance_dir(tag), 'cui')
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def cui_producer_report_path(tag):
    return os.path.join(instance_dir(tag), CUI_PRODUCER_REPORT_NAME)


def _resolve_cui_arch(env=None):
    """producer 的 ``--f1-arch``（W81）：``EUREKA_CUI_F1_ARCH`` > ``EUREKA_F1_ARCH``
    > 默认 ``b4``。仅接受 ``b4`` / ``b3`` / ``inline``；其他值回落默认并保留原样。"""
    source = env if env is not None else os.environ
    raw = (source.get('EUREKA_CUI_F1_ARCH')
           or source.get('EUREKA_F1_ARCH') or '').strip().lower()
    if raw in ('b4', 'b3', 'inline'):
        return raw
    return CUI_DEFAULT_ARCH


def _spawn_cui_producer(env, bridge_url, data_dir, log_path, *, arm=CUI_DEFAULT_ARM,
                        snapshot='', seed=0, baseline_prefixes=None,
                        f1_arch=CUI_DEFAULT_ARCH):
    """hidden 起 CUI producer（默认 F1-v2）；不新增端口，生命周期由本实例 PID 树管。

    长驻：``--timeout 86400``（24h 硬墙，远超单实例寿命）+ ``--idle-timeout 86400``
    （空闲不断连）；退出时写 ``--report`` 供取证。任何参数缺省均不影响 S0 路径。

    W79：``baseline_prefixes``（工作区相对路径列表）透传为 ``--baseline-prefix``（可重复）。
    ``None`` → 走 :func:`_resolve_cui_baseline_prefixes`（env 覆盖否则 ``sandbox``）；
    ``[]`` 显式清空 = 不传（复现「无基线 → 无 step 打点」的 RED 对照）。
    """
    if baseline_prefixes is None:
        baseline_prefixes = _resolve_cui_baseline_prefixes(env)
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
        argv = [
            sys.executable, '-m', CUI_PRODUCER_MODULE,
            '--bridge-url', bridge_url,
            '--workspace', ROOT,
            '--data-dir', data_dir,
            '--arm', str(arm),
            '--f1-arch', str(f1_arch or CUI_DEFAULT_ARCH),
            '--timeout', '86400',
            '--idle-timeout', '86400',
            '--report', cui_producer_report_path(os.path.basename(os.path.dirname(log_path))),
        ]
        for prefix in baseline_prefixes:
            prefix = str(prefix or '').strip().replace('\\', '/').strip('/')
            if prefix:
                argv += ['--baseline-prefix', prefix]
        if snapshot:
            argv += ['--f1-snapshot', str(snapshot)]
        if seed:
            argv += ['--seed', str(int(seed))]
        return subprocess.Popen(
            argv, cwd=ROOT, env=env,
            stdout=log_handle, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=_NO_WINDOW, startupinfo=startup)
    finally:
        log_handle.close()


def _cui_standalone_enabled():
    """默认走共享守护（2026-12-04）；`EUREKA_CUI_LEGACY_SPAWN=1` 回退旧实例内 producer。"""
    return os.environ.get('EUREKA_CUI_LEGACY_SPAWN') != '1'


def ensure_cui_standalone(env, bridge_url, data_dir, *, arm, arch,
                          snapshot='', stop_file='', kernel_url=None,
                          baseline_prefixes=None, seed=0, report=''):
    """CUI 共享守护：detached 拉起/attach；ward（producer）由守护拥有。

    与旧 `_spawn_cui_producer` 全参对齐：`baseline_prefixes` / `seed` / `report`
    必须透传（否则 `EUREKA_CUI_BASELINE_PREFIXES`、`EUREKA_CUI_SEED`、退出报告回退）。
    共享 data dir 与桥同源；失败返回 `{'launched': False, 'reason': ...}`（调用方 WARN）。
    """
    try:
        from 模块0_核适配层 import u0_cui_standalone as cui_guard
        return cui_guard.launch_guardian(
            bridge_url=bridge_url,
            data_dir=data_dir,
            workspace=ROOT,
            kernel_url=kernel_url,
            arm=arm,
            f1_arch=arch,
            f1_snapshot=snapshot,
            stop_file=stop_file,
            baseline_prefixes=baseline_prefixes,
            seed=int(seed or 0),
            report=report,
            wait_ready_s=0.0,
        )
    except Exception as exc:  # noqa: BLE001 —— 守护不可用不得阻断 dev
        return {'launched': False, 'reason': 'spawn_error:%r' % (exc,),
                'guardPid': None}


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
    """owner pid 的命令行（psutil；POSIX 无 psutil → `ps` 回退；不可判定 → None，绝不伪造）。"""
    try:
        import psutil
        parts = psutil.Process(int(pid)).cmdline()
        if parts:
            return [str(p) for p in parts]
        return None
    except Exception:  # noqa: BLE001 —— psutil 缺席 / 进程已退 / 权限不足 → POSIX 走 ps
        pass
    if os.name != 'nt':
        try:
            out = subprocess.run(
                ['ps', '-p', str(int(pid)), '-ww', '-o', 'command='],
                capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=5).stdout
        except Exception:  # noqa: BLE001 —— ps 不可用 → 不可判定
            return None
        line = out.strip()
        if not line:
            return None
        try:
            import shlex
            parts = shlex.split(line)
        except Exception:  # noqa: BLE001 —— 引号不闭合等 → 退化为按空白切分
            parts = line.split()
        return [str(p) for p in parts] if parts else None
    return None


# f43 R1/R3（2026-12-02）：PID 复用保护——state.pid 仅当可核验为本实例进程链才视为存活。
# 事故现场：state 记 pid=4588（已死/被无关进程复用），旧逻辑仅 `_pid_alive` 即判「存活」，
# 进 `stale_state_protected` 阻断启动；`--replace/--stop` 还可能按该 pid 精确杀外部进程。
INSTANCE_CMDLINE_MARKERS = (
    'start_dev.py',
    'electron-vite',
    'u0_http_bridge',
    'u0_bridge_standalone',
    'u0_kernel_standalone',
    '模块0_核适配层',
)


def _cmdline_matches_instance(cmdline, tag=None):
    """cmdline 是否属于本工程启动/dev 进程链（start_dev / electron-vite / U0 模块）。"""
    if not cmdline:
        return False
    joined = ' '.join(str(x) for x in cmdline).replace('\\', '/').lower()
    for marker in INSTANCE_CMDLINE_MARKERS:
        if marker.replace('\\', '/').lower() in joined:
            return True
    for base in (_norm_path(CHERRY_DIR), _norm_path(MODULES_DIR)):
        b = base.replace('\\', '/').lower()
        if b and b in joined:
            return True
    if tag:
        t = str(tag).lower()
        if t and t not in ('dev-default', 'dev-0') and t in joined:
            return True
    return False


def _pid_verified_instance(pid, tag=None, cmdline_fn=None, alive_fn=None):
    """pid 存活 **且** cmdline 可核验为本实例进程链 → True；否则 False（不可核验按陈旧处理）。"""
    alive_fn = alive_fn or _pid_alive
    if pid is None:
        return False
    try:
        if not alive_fn(pid):
            return False
    except Exception:  # noqa: BLE001 —— 不可判定按「非本实例」处理（不杀）
        return False
    cmdline_fn = cmdline_fn or _process_cmdline
    try:
        cmdline = cmdline_fn(int(pid))
    except Exception:  # noqa: BLE001
        return False
    return _cmdline_matches_instance(cmdline, tag)


def _record_pid_reuse_guard(tag, stale_pid, cmdline, reason, action='treated_stale'):
    """记录「state pid 存活但不可核验为本实例」事件（append-only JSONL + WARN）。"""
    rec = {
        'ts': now_iso(),
        'tag': tag,
        'stale_pid': stale_pid,
        'reason': reason,
        'action': action,
        'cmdline': ' '.join(str(x) for x in (cmdline or []))[:300],
    }
    try:
        path = os.path.join(instance_dir(tag), 'pid_reuse_guard.jsonl')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except OSError as exc:
        log('pid_reuse_guard 记录失败（不阻断）：%s' % exc, 'WARN')
    log('PID 复用保护：state 记录 pid=%s 存活但不可核验为本实例进程（reason=%s）'
        '——视为陈旧、不杀该 pid、清/覆盖 state（action=%s）'
        % (stale_pid, reason, action), 'WARN')
    return rec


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
        # D1（2026-11-28）：独占桥（EUREKA_ISOLATION=full / self-iteration）按隔离语义
        # 回注本实例账本到 env_extra——剥账本后必须回注（不回落隐式全局坏账本）；共享桥
        # 不回注（共享作用域=全局）。与 kernel 两键同通道（--env 透传到桥子进程）。
        env_extra.update(ubridge.resolve_ledger_env(env))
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
        info = health_fn(port)
        if info is not None:
            _log(f'共享桥 /healthz 就绪（口 {port}，standalone 守护 attach-only）')
            # f43 S3 终局提速（2026-12-02）：复用本次已轮询到的 /healthz 载荷，供调用方
            # 直接构造 attach，避免下方再调 probe_shared_bridge 重复端口/健康探测。
            return {'ok': True, 'guardPid': guard_pid, 'reason': 'healthy', 'health': info}
        time.sleep(poll_s)
    reason = f'独立桥守护已拉起但 /healthz 在 {int(wait_health_s)}s 内未就绪——fail-loud'
    _log(reason, 'ERROR')
    return {'ok': False, 'guardPid': guard_pid, 'reason': 'bridge_healthz_timeout'}


# ---- WP-A（f34-product-wiring）：f34_e 独立守卫 ensure（ensure-only，不做生命期看护） ----


def _env_int_or_none(env, key):
    """读 env 正整数；缺失 / 空 / 非法 → None（不改变产品默认）。"""
    raw = (env or {}).get(key)
    if raw is None or str(raw).strip() == '':
        return None
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def _f34_window_override(env, window_ms=None, tick_ms=None):
    """MDLT 短窗测试旋钮：env 优先，未设保持守卫默认（900000/5000）。"""
    if window_ms is None:
        window_ms = _env_int_or_none(env, 'EUREKA_F34_WINDOW_MS')
    if tick_ms is None:
        tick_ms = _env_int_or_none(env, 'EUREKA_F34_TICK_MS')
    return window_ms, tick_ms


# f34 RSS 自停的禁用哨兵：守卫判据是 `rss > limit_mb`，0 无特殊语义 →
# 用远超真实 RSS 的大值实现「0 = 禁用」（不改 f34 本体）。
F34_RSS_DISABLED_MB = 2_000_000_000


def _f34_env_int_nonneg(env, key):
    """读 env 非负整数；缺失 / 空 / 非法 / 负数 → None（0 合法，表示禁用）。"""
    raw = (env or {}).get(key)
    if raw is None or str(raw).strip() == '':
        return None
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


def _f34_resource_limits_from_env(env):
    """测试旋钮：`EUREKA_F34_MIN_AVAIL_MB` / `EUREKA_F34_RSS_LIMIT_MB`（未设不变）。"""
    env = env or {}
    min_avail = _f34_env_int_nonneg(env, 'EUREKA_F34_MIN_AVAIL_MB')
    rss = _f34_env_int_nonneg(env, 'EUREKA_F34_RSS_LIMIT_MB')
    if rss == 0:
        rss = F34_RSS_DISABLED_MB
    return min_avail, rss


def _f34_agents_db_from_env(env):
    """从 env 读取显式 agents.db（逗号分隔，去重保序；未配置返回空）。

    优先级：`EUREKA_F34_AGENTS_DB`（full 隔离每实例派生）优先于通用
    `EUREKA_AGENTS_DB`，避免把实例路径与人类/generic 覆盖混在一起。
    """
    env = env or {}
    source = env.get('EUREKA_F34_AGENTS_DB') or env.get('EUREKA_AGENTS_DB')
    if not source:
        return ()
    seen, out = set(), []
    for chunk in str(source).split(','):
        path = chunk.strip()
        if path and path not in seen:
            seen.add(path)
            out.append(path)
    return tuple(out)


def _build_hang_guard_args(env, *, kernel_port=None, kernel_protocol=None,
                           scope_directory=None, window_ms=None, tick_ms=None,
                           agents_db=None):
    """按隔离 env 构造 f34_e launcher Namespace（路径/端口/协议/作用域）。

    shared：使用全局默认落点；full：`guardian_config.f34_paths(env)` 已由
    `instance_guard_env` 派生为每实例路径，故本函数只做单点消费，不另写常量。
    """
    from 模块0_核适配层 import f34_eureka_guard_standalone as f34e

    env = env or {}
    paths = guardian_config.f34_paths(env)
    lease = env.get('EUREKA_KERNEL_LEASE_PATH') or f34e.base.DEFAULT_LEASE_PATH
    bridge_sidecar = (env.get('EUREKA_BRIDGE_SIDECAR_PATH')
                      or f34e.guard_mod.DEFAULT_BRIDGE_SIDECAR_PATH)
    canonical_port = (int(kernel_port) if kernel_port is not None
                      else f34e.base.CANONICAL_PORT)
    explicit_agents_db = agents_db if agents_db is not None else _f34_agents_db_from_env(env)
    overrides = {
        'lease': lease,
        'pidfile': paths['pidfile'],
        'heartbeat': paths['heartbeat'],
        'events': paths['events'],
        'log': paths['log'],
        'shared_lock': paths['shared_lock'],
        'bridge_sidecar': bridge_sidecar,
        'canonical_port': canonical_port,
        'scope': scope_directory or ROOT,
        'agents_db': list(explicit_agents_db) if explicit_agents_db else None,
    }
    if kernel_protocol:
        overrides['kernel_protocol'] = str(kernel_protocol)
    if explicit_agents_db:
        # full 隔离：显式 agents.db 时**关闭 auto-discovery**，避免扫到人类/他实例库。
        overrides['no_agents_db_auto'] = True
    if window_ms is not None:
        overrides['window_ms'] = int(window_ms)
    if tick_ms is not None:
        overrides['tick_ms'] = int(tick_ms)
    min_avail_mb, rss_limit_mb = _f34_resource_limits_from_env(env)
    if min_avail_mb is not None:
        overrides['min_avail_mb'] = int(min_avail_mb)
    if rss_limit_mb is not None:
        overrides['rss_limit_mb'] = int(rss_limit_mb)
    max_sessions = _env_int_or_none(env, 'EUREKA_F34_MAX_SESSIONS')
    if max_sessions is not None:
        overrides['max_sessions'] = int(max_sessions)
    return f34e.make_args(**overrides)


def _probe_f34_guard(paths):
    """探测 f34_e 守卫：pidfile 存在 + pid 存活。"""
    pidfile = read_json_file(paths.get('pidfile'))
    pid = pidfile.get('pid') if isinstance(pidfile, dict) else None
    alive = bool(pid is not None and _pid_alive(pid))
    return {'present': bool(pidfile), 'alive': alive, 'pid': pid,
            'pidfile': paths.get('pidfile')}


def ensure_hang_guard(env, *, kernel_port=None, kernel_protocol=None, agents_db=None,
                      scope_directory=None, window_ms=None, tick_ms=None, log_fn=None,
                      launch_fn=None, probe_fn=None, readiness_fn=None, require=False,
                      wait_ready_s=30.0):
    """WP-A2：ensure 独立 f34_e 守卫（**只 ensure，不做生命期看护**）。

    - 已有活守卫（pidfile pid alive）⇒ 不重复拉起；
    - 否则经 `f34_eureka_guard_standalone.launch_detached`（默认 supervisor）拉起，
      以 **pidfile pid alive + heartbeat fresh** 独立复核就绪（不是 trust launch）；
    - `spawned_detached_not_ready` / `lock_held_no_pidfile` ⇒ `ok=False`（不假绿）；
    - **不登记 RUNTIME**（shared 不随本实例清理；full 由 `--stop` 精确 pidfile 停）。

    Returns: `{ok, guardPid, reason}`。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    level = 'ERROR' if require else 'WARN'
    env = env or {}
    window_ms, tick_ms = _f34_window_override(env, window_ms, tick_ms)
    paths = guardian_config.f34_paths(env)
    probe = (probe_fn or _probe_f34_guard)(paths)
    if probe.get('present') and probe.get('alive'):
        _log(f'f34_e 守卫在线（pid={probe.get("pid")}）——不重复拉起'
             f'（ensure only，不做生命期看护）')
        return {'ok': True, 'guardPid': probe.get('pid'), 'reason': 'already_running'}

    try:
        from 模块0_核适配层 import f34_eureka_guard_standalone as f34e
        args = _build_hang_guard_args(
            env, kernel_port=kernel_port, kernel_protocol=kernel_protocol,
            scope_directory=scope_directory, window_ms=window_ms, tick_ms=tick_ms,
            agents_db=agents_db)
        launch = launch_fn or f34e.launch_detached
    except Exception as exc:  # noqa: BLE001 —— 组装/导入失败显式回报，不阻断调用方判定
        reason = f'拉起 f34_e 守卫失败：{type(exc).__name__}: {exc}'
        _log(reason, level)
        return {'ok': False, 'guardPid': None, 'reason': reason}

    require_sup = not bool(getattr(args, 'no_watch', False))

    def _ready(timeout_s):
        if readiness_fn is not None:
            return bool(readiness_fn(paths, timeout_s=float(timeout_s)))
        return bool(f34e.wait_guard_ready(
            paths, timeout_s=float(timeout_s), require_supervisor=require_sup))

    # 首启就绪竞态：允许一次内部短重试（首轮 wait_ready_s=30，次轮 ≤5s，总 ≤35s）。
    last_reason = None
    guard_pid = None
    for attempt in range(2):
        per_wait = float(wait_ready_s) if attempt == 0 else min(5.0, float(wait_ready_s))
        try:
            result = launch(args, wait_ready_s=per_wait, python=sys.executable)
        except Exception as exc:  # noqa: BLE001
            reason = f'拉起 f34_e 守卫失败：{type(exc).__name__}: {exc}'
            _log(reason, level)
            return {'ok': False, 'guardPid': guard_pid, 'reason': reason}

        reason_txt = str(result.get('reason') or '')
        guard_pid = result.get('pid') or result.get('guardPid') or guard_pid
        launched = bool(result.get('launched'))
        ready = bool(result.get('ready')) or reason_txt == 'ready'
        if launched and ready:
            _log(f'f34_e 守卫已就绪：pid={guard_pid} reason=ready'
                 f'（ensure only，不随本实例清理）')
            return {'ok': True, 'guardPid': guard_pid, 'reason': 'ready'}

        if reason_txt == 'already_running':
            # supervisor 已起但 guard 可能仍在启动：轮询就绪后才能算 ok。
            if _ready(per_wait):
                probe2 = (probe_fn or _probe_f34_guard)(paths)
                return {'ok': True, 'guardPid': (probe2 or {}).get('pid') or guard_pid,
                        'reason': 'already_running'}
            last_reason = 'already_running_not_ready'
        elif reason_txt == 'lock_held_no_pidfile':
            last_reason = 'lock_held_no_pidfile'
            break  # fail-loud，不重试
        elif launched:
            # launch 已等满本轮到点仍未就绪：先 probe 并发赢家，再决定是否短重试。
            probe2 = (probe_fn or _probe_f34_guard)(paths)
            if probe2.get('present') and probe2.get('alive'):
                return {'ok': True, 'guardPid': probe2.get('pid'),
                        'reason': 'already_running'}
            last_reason = reason_txt or 'spawned_detached_not_ready'
        else:
            last_reason = reason_txt or 'launch_failed'
            break

    msg = f'拉起 f34_e 守卫失败（reason={last_reason}）'
    _log(msg, level)
    return {'ok': False, 'guardPid': guard_pid, 'reason': last_reason}


def _wire_hang_guard(args, env, *, kernel_port, kernel_backend, log_fn=None,
                     ensure_fn=None):
    """W2 main 调用点：开关 + 失败策略（默认 WARN；`--require-f34-guard` 致命）。

    Returns: `{ok, skipped, fatal, guardPid, reason}`。不登记 RUNTIME。
    """
    def _log(msg, level='INFO'):
        if log_fn:
            log_fn(msg, level)

    if getattr(args, 'no_f34_guard', False):
        _log('f34_e 守卫接线已关闭（--no-f34-guard）')
        return {'ok': True, 'skipped': True, 'fatal': False, 'reason': 'disabled'}

    require = bool(getattr(args, 'require_f34_guard', False))
    window_ms, tick_ms = _f34_window_override(env)
    ensure = (ensure_fn or ensure_hang_guard)(
        env, kernel_port=kernel_port, kernel_protocol=kernel_backend,
        window_ms=window_ms, tick_ms=tick_ms,
        log_fn=log_fn, require=require)
    if ensure.get('ok'):
        return {'ok': True, 'skipped': False, 'fatal': False,
                'guardPid': ensure.get('guardPid'), 'reason': ensure.get('reason')}

    reason = str(ensure.get('reason') or 'unknown')
    _log(f'f34_e 守卫 ensure 未成功（{"ERROR" if require else "WARN"}，'
         f'{"fail-loud" if require else "不阻断启动"}）：{reason}',
         'ERROR' if require else 'WARN')
    return {'ok': False, 'skipped': False, 'fatal': require,
            'guardPid': ensure.get('guardPid'), 'reason': reason}


def _f34_guard_state(wire):
    """把 `_wire_hang_guard` 结果映射为实例状态可见块（absent ≠ 静默）。"""
    wire = wire or {}
    if wire.get('skipped'):
        status = 'disabled'
    elif wire.get('ok'):
        status = 'ready'
    else:
        status = 'absent'
    return {
        'status': status,
        'ok': bool(wire.get('ok')),
        'skipped': bool(wire.get('skipped')),
        'fatal': bool(wire.get('fatal')),
        'guardPid': wire.get('guardPid'),
        'reason': wire.get('reason'),
    }


# F11-C（2026-09-20）：module-top = 渲染层首个页面模块完成加载 ≈ 人类体感「可交互」起点。
# 端口 LISTENING ≠ 可交互（基线：全链路端口就绪 +24.1s，module-top +34.0s）。
# f43 S3（2026-12-02）：module-top 现由「真实首屏 shell/navbar 挂载 + 无长任务静默窗」探针发出；
# 若首屏在 15s 内持续被阻塞/未挂载，探针发 renderer-interactive-blocked（不含 module-top）→ 快速失败。
module_top = threading.Event()
renderer_interactive_blocked = threading.Event()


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
        if not renderer_interactive_blocked.is_set() and 'renderer-interactive-blocked' in line:
            renderer_interactive_blocked.set()


def _watch_first_screen_via_cdp(cdp_port, module_top_ev, blocked_ev, deadline, tag='',
                                allow_file=False):
    """f43 P0b：CDP 旁路观测 renderer 真实首屏（读 window.__EUREKA_FIRST_SCREEN__.ready）。

    与主进程日志管线解耦：主进程启动期被 DB/回放阻塞时，renderer 已就绪的事实仍可及
    时被捕获。命中置 module_top（与 stdout 通道先到先得）；CDP 不可用则静默回落 stdout。
    只读、无副作用；EUREKA_FIRST_SCREEN_CDP=0 可整体关闭。

    `allow_file`：f43 Track S prebuilt 壳从 `file://…/out/renderer/index.html` 加载
    （无 dev server），需接受 file:// 页面作为观测目标；dev 仍只认 127.0.0.1。
    """
    try:
        import asyncio as _asyncio
        import json as _json
        import requests as _requests
        import websockets as _ws
    except Exception:
        return
    base = 'http://127.0.0.1:%d' % int(cdp_port)
    expr = ("(()=>{const s=window.__EUREKA_FIRST_SCREEN__;"
            "return s?{ready:!!s.ready,reason:String(s.reason||'')}:null})()")

    async def _run():
        ws = None
        while (time.time() < deadline and not module_top_ev.is_set()
               and not (blocked_ev is not None and blocked_ev.is_set())):
            try:
                if ws is None:
                    url = None
                    try:
                        targets = _requests.get(base + '/json/list', timeout=1.0).json()
                        for t in targets:
                            u = t.get('url') or ''
                            if t.get('type') != 'page' or 'devtools' in u:
                                continue
                            if '127.0.0.1:' in u:
                                url = t.get('webSocketDebuggerUrl')
                                break
                            if allow_file and u.startswith('file:') and u.endswith('.html'):
                                url = t.get('webSocketDebuggerUrl')
                                break
                    except Exception:
                        url = None
                    if not url:
                        await _asyncio.sleep(0.4)
                        continue
                    ws = await _ws.connect(url, max_size=8 * 1024 * 1024)
                await ws.send(_json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                           'params': {'expression': expr, 'returnByValue': True}}))
                raw = await _asyncio.wait_for(ws.recv(), 2.0)
                msg = _json.loads(raw)
                val = (msg.get('result') or {}).get('result', {}).get('value')
                if isinstance(val, dict) and val.get('ready'):
                    try:
                        RUNTIME['first_screen_source'] = 'cdp:%s' % val.get('reason', '')
                    except Exception:
                        pass
                    module_top_ev.set()
                    return
            except Exception:
                try:
                    if ws is not None:
                        await ws.close()
                except Exception:
                    pass
                ws = None
                await _asyncio.sleep(0.4)
                continue
            await _asyncio.sleep(0.4)
        try:
            if ws is not None:
                await ws.close()
        except Exception:
            pass

    try:
        _asyncio.run(_run())
    except Exception:
        pass


# f43 P3（2026-12-03）：prebuilt 第二观测源——tail app 日志里的 strict 首屏门。
# WHY：prebuilt = electron-vite preview（NODE_ENV=production）⇒ CDP 开关 / LoggerService
# console 输出 / start_dev 的 ELECTRON_NO_ATTACH_CONSOLE 全部把既有两条观测切断；但同一
# strict 首屏门（App.tsx installFirstScreenProbe）仍写 app 日志：
#   `[bb-probe] module-top {"marker":"first-screen-interactive", ...,"strict":true}`
# 本条作为第三观测源与 stdout/CDP **先到先得**；仍以真实首屏可交互为准，失败/缺失 → 不置位。
APP_LOG_FIRST_SCREEN_MARKER = 'first-screen-interactive'
APP_LOG_MODULE_TOP_TAG = '[bb-probe] module-top'


def app_log_dirs(env=None):
    """本实例可能落 app 日志的目录（去重；override > dev-userData > 平台默认 userData/logs）。"""
    env = os.environ if env is None else env
    dirs = []
    override = (env.get('EUREKA_APP_LOG_DIR') or '').strip()
    if override:
        dirs.append(override)
    dev_user_data = (env.get('EUREKA_DEV_USER_DATA') or '').strip()
    if dev_user_data:
        dirs.append(os.path.join(dev_user_data, 'logs'))
    # Electron 默认 userData 根：Windows %APPDATA% / macOS ~/Library/Application Support / Linux ~/.config
    if os.name == 'nt':
        base = (env.get('APPDATA') or '').strip()
    else:
        home = (env.get('HOME') or '').strip() or os.path.expanduser('~')
        if sys.platform == 'darwin':
            base = os.path.join(home, 'Library', 'Application Support')
        else:
            base = os.path.join(home, '.config')
    if base:
        dirs.append(os.path.join(base, 'EurekaAgent', 'logs'))
        dirs.append(os.path.join(base, 'EurekaAgentDev', 'logs'))
    out = []
    for path in dirs:
        norm = os.path.normcase(os.path.normpath(path))
        if norm not in [os.path.normcase(os.path.normpath(p)) for p in out]:
            out.append(path)
    return out


def snapshot_app_log_offsets(dirs):
    """spawn 前快照各 app.*.log 的末尾 offset；只扫描 spawn 后新增字节（防旧日志冒充）。"""
    offsets = {}
    for directory in dirs or ():
        try:
            names = os.listdir(directory)
        except OSError:
            continue
        for name in names:
            if not (name.startswith('app.') and name.endswith('.log')):
                continue
            path = os.path.join(directory, name)
            try:
                offsets[path] = os.path.getsize(path)
            except OSError:
                offsets[path] = 0
    return offsets


def _parse_bb_probe_line(line):
    """解析一行 app 日志；仅返回 [bb-probe] module-top / renderer-interactive-blocked 事件。"""
    line = (line or '').strip()
    if not line.startswith('{') or '[bb-probe]' not in line:
        return None
    try:
        obj = json.loads(line)
    except ValueError:
        return None
    msg = str(obj.get('message') or '')
    if APP_LOG_MODULE_TOP_TAG in msg:
        kind = 'ready'
    elif '[bb-probe] renderer-interactive-blocked' in msg:
        kind = 'blocked'
    else:
        return None
    try:
        payload = json.loads(msg[msg.index('{'):msg.rindex('}') + 1])
    except (ValueError, IndexError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    if kind == 'ready':
        if payload.get('marker') != APP_LOG_FIRST_SCREEN_MARKER:
            return None
        if payload.get('reason') != APP_LOG_FIRST_SCREEN_MARKER:
            return None
        if not payload.get('hasInput'):
            return None
        if payload.get('strict') is not True:
            return None
        long_task = payload.get('recentLongTaskMs')
        try:
            if long_task is not None and float(long_task) >= 50:
                return None
        except (TypeError, ValueError):
            return None
    return {'kind': kind, 'payload': payload, 'timestamp': str(obj.get('timestamp') or '')}


def _is_fresh_log_ts(ts, launch_epoch, tolerance_s=3.0):
    if not ts:
        return True
    try:
        return time.mktime(time.strptime(ts, '%Y-%m-%d %H:%M:%S')) >= launch_epoch - tolerance_s
    except (ValueError, OverflowError):
        return True


def scan_app_logs_for_first_screen(dirs, offsets, launch_epoch):
    """只读新增字节；命中 ready/blocked 返回事件并推进 offsets（可重复轮询）。"""
    for directory in dirs or ():
        try:
            names = sorted(os.listdir(directory))
        except OSError:
            continue
        for name in names:
            if not (name.startswith('app.') and name.endswith('.log')):
                continue
            path = os.path.join(directory, name)
            start = int(offsets.get(path, 0) or 0)
            try:
                with open(path, 'r', encoding='utf-8', errors='replace') as fh:
                    fh.seek(0, os.SEEK_END)
                    end = fh.tell()
                    if end <= start:
                        continue
                    fh.seek(start)
                    segment = fh.read(end - start)
                offsets[path] = end
            except OSError:
                continue
            for line in segment.splitlines():
                event = _parse_bb_probe_line(line)
                if not event:
                    continue
                if not _is_fresh_log_ts(event.get('timestamp'), launch_epoch):
                    continue
                return event
    return None


def _watch_first_screen_via_app_log(dirs, offsets, launch_epoch, module_top_ev,
                                    blocked_ev, deadline, tag=''):
    """prebuilt 第三观测源线程：命中 strict 首屏置 module_top；blocked 置 blocked。"""
    while (time.time() < deadline and not module_top_ev.is_set()
           and not (blocked_ev is not None and blocked_ev.is_set())):
        try:
            event = scan_app_logs_for_first_screen(dirs, offsets, launch_epoch)
        except Exception:  # noqa: BLE001 —— 观测线程绝不杀启动
            event = None
        if event:
            if event['kind'] == 'ready':
                try:
                    RUNTIME['first_screen_source'] = 'app-log:strict'
                except Exception:  # noqa: BLE001
                    pass
                module_top_ev.set()
                return
            try:
                RUNTIME['first_screen_source'] = 'app-log:blocked'
            except Exception:  # noqa: BLE001
                pass
            if blocked_ev is not None:
                blocked_ev.set()
            return
        time.sleep(0.25)


def _seed_full_isolation_madoka_state(env):
    """full 隔离起栈：seed 本实例 madoka state（不改全局；shared 不调用）。

    全局 state 若 enabled 则复制；否则写 enabled 初始 state。读全局路径时取
    **调用前的** `os.environ`（此时尚未 `os.environ.update(env)`）。
    """
    if not env:
        return {'seeded': False, 'reason': 'no_env'}
    inst_path = env.get(guardian_config.MADOKA_STATE_ENV)
    if not inst_path:
        return {'seeded': False, 'reason': 'no_instance_state_path'}
    global_path = (os.environ.get(guardian_config.MADOKA_STATE_ENV)
                   or guardian_config.DEFAULT_MADOKA_STATE_PATH)
    return guardian_config.seed_instance_madoka_state(inst_path, global_path)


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
    # W76：CUI 数据目录单点——producer（--data-dir）与桥 rollback 面同源；
    # 2026-12-04：shared → 共享缺省；full → 按实例派生（不再每实例私有）。
    env['EUREKA_CUI_DATA_DIR'] = _resolve_cui_data_dir(
        env, tag, offset, isolation=isolation)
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
        base_dir = os.path.join(RUNTIME_DIR, 'instances', tag)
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
        RUNTIME_DIR,
        'runtime_ports.json' if tag == 'dev-default' else f'runtime_ports_{tag}.json')
    env['EUREKA_RUNTIME_PORTS_FILE'] = rp_path
    return env, ports, tag, offset, rp_path


def _terminate_pid_tree(pid, label):
    """按指定 PID 树精确终止（禁按名/按端口模糊杀）。"""
    if pid is None or not _pid_alive(pid):
        return False
    log(f'清理：终止{label} PID {pid} 树（Windows: taskkill /PID … /T /F；POSIX: SIGTERM→SIGKILL）')
    try:
        if not _kill_pid(pid, tree=True):
            log(f'清理：终止{label} PID {pid} 失败', 'WARN')
            return False
    except Exception as exc:  # noqa: BLE001
        log(f'清理：终止{label} PID {pid} 失败：{exc}', 'WARN')
        return False
    return True


def _orphan_mp_children(parent_pid):
    """返回「父进程为 ``parent_pid`` 且疑似 multiprocessing 子进程」的 PID 列表。

    Windows 下 producer 被硬杀时不会回收其 daemon 化的 B4 learner 子进程，
    这些孤儿仍以（已死的）producer pid 作为父 pid。这里只匹配：ppid == 本
    producer 的 pid **且** cmdline 带 multiprocessing/spawn_main —— 不是按全局
    进程名杀，覆盖范围严格限定在「本实例自己的 producer 的直接子进程」。
    """
    pids = []
    try:
        import psutil
    except Exception:  # noqa: BLE001 —— psutil 缺席 → 不可判定，不伪造
        return pids
    try:
        for proc in psutil.process_iter(['pid', 'ppid', 'cmdline']):
            info = proc.info
            try:
                if int(info.get('ppid')) != int(parent_pid):
                    continue
            except (TypeError, ValueError):
                continue
            joined = ' '.join(info.get('cmdline') or []).lower()
            if 'multiprocessing' not in joined and 'spawn_main' not in joined:
                continue
            try:
                pids.append(int(info['pid']))
            except (TypeError, ValueError, KeyError):
                continue
    except Exception:  # noqa: BLE001 —— 枚举失败不阻断重启
        return pids
    return pids


def _reap_orphan_producer_children(parent_pid):
    """精确收割已退出 producer 遗留的 multiprocessing 子进程（自身作用域）。"""
    killed = []
    for pid in _orphan_mp_children(parent_pid):
        try:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'],
                               capture_output=True, creationflags=_NO_WINDOW)
            else:
                os.kill(pid, signal.SIGTERM)
            killed.append(pid)
        except Exception:  # noqa: BLE001
            continue
    if killed:
        log(f'清理：收割 CUI producer 孤儿学习子进程 {killed}')
    return killed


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
    'cui_producer': None,  # W76：CUI producer 子进程（本实例自有，按 PID 树精确清理）
    'cui_watchdog': None,  # W100：CUI producer 有界重启看护（本实例自有）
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

    # W100：先停 CUI producer 看护（防其在本清理期间再次重启），再按 PID 树清
    # 生产者本体。看护持有的当前进程可能已不同于 RUNTIME 初值（重启过），故两处都清。
    cui_watchdog = RUNTIME.get('cui_watchdog')
    if cui_watchdog is not None:
        try:
            cui_watchdog.stop(join_timeout=2.0)
        except Exception:  # noqa: BLE001
            pass
        try:
            current = cui_watchdog.current_proc()
            if current is not None and current is not RUNTIME.get('cui_producer'):
                _terminate_pid_tree(getattr(current, 'pid', None), 'CUI producer(watchdog)')
        except Exception:  # noqa: BLE001
            pass

    # W76：CUI producer 本实例自有——按自身 PID 树精确清理（禁按名）。
    cui_proc = RUNTIME.get('cui_producer')
    if cui_proc is not None:
        _terminate_pid_tree(getattr(cui_proc, 'pid', None), 'CUI producer')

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


def _hsg_standalone_enabled():
    """默认走共享守护（2026-12-04）；`EUREKA_HSG_LEGACY_SPAWN=1` 回退旧实例内 spawn。"""
    return os.environ.get('EUREKA_HSG_LEGACY_SPAWN') != '1'


def _aux_kernel_url():
    """给 aux 守护的核 base（守护 detached env 会剔实例键，故显式传参）。"""
    base = (os.environ.get('EUREKA_KERNEL_BASE_URL') or '').strip()
    if base:
        return base.rstrip('/')
    port = (os.environ.get('EUREKA_KERNEL_PORT') or '').strip()
    if port:
        return f'http://127.0.0.1:{int(port)}'
    return None


def ensure_hsg_standalone(state, actual_bridge_port, tag):
    """HSG 共享守护（2026-12-04）：detached 拉起/attach；ward 由守护拥有。

    - 守护单实例（共享 HSG 各 1 份）；已有活守护 → attach，不重复起；
    - 无自有 proc：`RUNTIME['hsg_proc']=None` ⇒ dev cleanup 不再直接杀 ward；
    - 失败 WARN 不阻断 dev（沿用旧语义）。
    """
    port = hsg_port()
    RUNTIME['hsg_port'] = port
    base = f'http://127.0.0.1:{int(actual_bridge_port)}'
    if hsg_disabled():
        state.update(hsg={'port': port, 'status': 'disabled', 'owned': False,
                          'reason': 'EUREKA_HSG_DISABLE=1', 'bridgeUrl': base})
        log('HSG 星轨：EUREKA_HSG_DISABLE=1 → 显式禁用（不 spawn、不 attach）；dev 不受影响', 'WARN')
        return {'status': 'disabled', 'proc': None, 'port': port, 'guardian': None}
    try:
        from 模块0_核适配层 import u0_hsg_standalone as hsg_guard
        res = hsg_guard.launch_guardian(
            port=port, bridge_url=base, kernel_url=_aux_kernel_url(),
            wait_ready_s=0.0)
    except Exception as exc:  # noqa: BLE001 —— 守护不可用不得阻断 dev
        state.warn(f'HSG 共享守护拉起失败：{type(exc).__name__}: {exc}')
        state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                          'bridgeUrl': base, 'reason': 'guardian_spawn_failed'})
        log(f'HSG 星轨：共享守护拉起失败（{type(exc).__name__}）——WARN，dev 继续', 'WARN')
        return {'status': 'failed', 'proc': None, 'port': port, 'guardian': None}
    launched = bool(res.get('launched'))
    reason = res.get('reason')
    guard_pid = res.get('guardPid')
    if not launched and reason in ('already_running', 'launch_in_progress'):
        state.update(hsg={'port': port, 'status': 'attached', 'owned': False,
                          'guardianPid': guard_pid, 'bridgeUrl': base,
                          'guardianPath': res.get('guardPath')})
        log(f'HSG 星轨：attach 已存在共享守护（{reason} guardPid={guard_pid}）')
        return {'status': 'attached', 'proc': None, 'port': port,
                'guardian': res, 'ownedByGuardian': True}
    if not launched:
        state.warn(f'HSG 共享守护未拉起（{reason}）')
        state.update(hsg={'port': port, 'status': 'failed', 'owned': False,
                          'bridgeUrl': base, 'reason': str(reason),
                          'guardianPid': guard_pid})
        log(f'HSG 星轨：共享守护未拉起（{reason}）——WARN，dev 继续', 'WARN')
        return {'status': 'failed', 'proc': None, 'port': port, 'guardian': res}
    state.update(hsg={'port': port, 'status': 'starting', 'owned': False,
                      'guardianPid': guard_pid, 'bridgeUrl': base,
                      'guardianPath': res.get('guardPath'),
                      'ownedByGuardian': True})
    log(f'HSG 星轨：共享守护已拉起（guardPid={guard_pid} port={port} bridge={base}）')
    return {'status': 'starting', 'proc': None, 'port': port,
            'guardian': res, 'ownedByGuardian': True}


def ensure_hsg_start(state, actual_bridge_port, tag):
    """HSG 托管入口：默认共享守护；`EUREKA_HSG_LEGACY_SPAWN=1` 回退旧实例内 spawn。"""
    if _hsg_standalone_enabled():
        return ensure_hsg_standalone(state, actual_bridge_port, tag)
    return _ensure_hsg_start_legacy(state, actual_bridge_port, tag)


def _ensure_hsg_start_legacy(state, actual_bridge_port, tag):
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


def _finalize_hsg_standalone(state, ctx):
    """等待共享守护把 HSG 拉起（`/api/summary` 200）；不杀任何进程。"""
    status = ctx.get('status')
    if status in ('disabled', 'unavailable', 'failed'):
        return status
    if status == 'attached':
        return 'attached'
    port = ctx.get('port') or hsg_port()
    deadline = time.time() + HSG_READY_TIMEOUT_S
    while time.time() < deadline:
        if hsg_summary_ok(port):
            hsg = dict(state.data.get('hsg') or {})
            hsg.update({'port': port, 'status': 'ready', 'owned': False})
            state.update(hsg=hsg)
            rec = read_json_file(hsg_state_path(port)) or {}
            rec.update({'status': 'ready', 'readyAt': now_iso()})
            try:
                atomic_write_json(hsg_state_path(port), rec)
            except OSError:
                pass
            log(f'HSG 星轨就绪（共享守护，/api/summary 200，port={port}）')
            return 'ready'
        time.sleep(0.25)
    state.warn(f'HSG 共享守护未在 {HSG_READY_TIMEOUT_S}s 内就绪（port={port}）——星轨不可用，dev 继续')
    hsg = dict(state.data.get('hsg') or {})
    hsg.update({'status': 'failed', 'owned': False, 'reason': 'not_ready'})
    state.update(hsg=hsg)
    log(f'HSG 星轨未就绪（共享守护，port={port}）——WARN，dev 可继续但星轨按钮将不可用', 'WARN')
    return 'failed'


def finalize_hsg(state, ctx):
    """等待自有 HSG `/api/summary` 200；失败 → WARN + 状态可见（dev 可继续），按自有 PID 清理。"""
    if isinstance(ctx, dict) and (ctx.get('ownedByGuardian')
                                  or ctx.get('guardian') is not None):
        return _finalize_hsg_standalone(state, ctx)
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
        'cdp': bool(ports.get('cdp')) and port_listening(ports.get('cdp')),
        'api': any(port_listening(p) for p in api_candidates),
        'bridge': bridge_health_ok(bridge_port) if bridge_port else False,
        'hsg': hsg_summary_ok(hp),
        'hsg_disabled': bool(hsg_off),
    }
    out['core_healthy'] = out['pid_alive'] and out['vite'] and out['api'] and out['bridge']
    out['healthy'] = out['core_healthy'] and (bool(hsg_off) or out['hsg'])
    return out


def _evaluate_chatbox_health(state):
    """f43 P0：chatbox 目标健康快照——只要求 pid alive + 渲染层入口。
    f43 Track S：dev 用 vite 口；prebuilt 无 vite，改看 CDP 口（同一渲染层活性面）。
    对齐 EXECUTION_GUIDE J1：`chatbox_ready` 不得依赖核/桥/HSG。
    """
    out = evaluate_state_health(state)
    renderer = str(state.get('renderer') or 'dev').lower()
    out['renderer'] = renderer
    if renderer == 'prebuilt':
        # f43 P3：production prebuilt 无 vite 且关闭 CDP（dev 门控）⇒ 没有可核对的渲染层监听口。
        # 诚实锚点 = child 自己基于 strict 首屏门写入的 phase=chatbox_ready（仅真实可交互后置位）；
        # 若 CDP 恰好可用则仍以它为强证据。**不以窗口存在/动画冒充**。
        out['chatbox_ready_claimed'] = state.get('phase') == 'chatbox_ready'
        out['chatbox_healthy'] = bool(
            out['pid_alive'] and (out['cdp'] or out['chatbox_ready_claimed']))
    else:
        out['chatbox_healthy'] = bool(out['pid_alive'] and out['vite'])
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
    # F1-R1：落点与子进程侧自管轮转共用同一点（detached_child_log_paths）。
    out_path, err_path = detached_child_log_paths(tag)
    flags = _NO_WINDOW
    if os.name == 'nt':
        flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | _NO_WINDOW
    env = dict(os.environ)
    env['EUREKA_START_DEV_DETACHED_CHILD'] = '1'
    out_f = _open_dev_log_append(out_path)
    err_f = _open_dev_log_append(err_path)
    try:
        proc = subprocess.Popen(
            [sys.executable, SELF_PATH] + _detach_child_argv(extra_args),
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
            stdout=out_f, stderr=err_f, close_fds=True,
            creationflags=flags | _NO_WINDOW)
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
    """监听端口的 owner PID（psutil；POSIX 无 psutil → `lsof` 回退；不可判定 → None）。

    不 spawn netstat——热路径零子进程纪律；`lsof` 仅在 POSIX 且 psutil 不可用时启用。
    """
    try:
        import psutil
        for conn in psutil.net_connections(kind='inet'):
            if conn.status == psutil.CONN_LISTEN and conn.laddr \
                    and int(getattr(conn.laddr, 'port', 0)) == int(port):
                return int(conn.pid) if conn.pid else None
        return None
    except Exception:  # noqa: BLE001 —— psutil 缺席/权限不足 → POSIX 走 lsof
        pass
    if os.name != 'nt':
        try:
            out = subprocess.run(
                ['lsof', '-nP', f'-iTCP:{int(port)}', '-sTCP:LISTEN', '-t'],
                capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=10).stdout
            for line in out.splitlines():
                line = line.strip()
                if line.isdigit():
                    return int(line)
        except Exception:  # noqa: BLE001
            pass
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


def _verify_child_port_owners(state_ports, child_pid, require_api=True, renderer='dev',
                              first_screen_ready=False):
    """S3 就绪前端口 owner 核对：vite / api（含 api+1）的 LISTEN owner 必须属于 child 树。

    f43 Track S：prebuilt 壳无 vite dev server——改核对 **CDP** 口 owner（electron 的
    remote-debugging-port），仍属同一 truth「监听口 owner ∈ child 进程树」。

    桥口**不核对**（共享桥可能属他实例进程）。返回：
      {'ok': True|False|None, 'owners': {...}, ...}
      ok=None ⇒ psutil/进程树不可用（owner_check='unavailable'，只能 degraded + WARN）。
    """
    tree = _child_tree_pids(child_pid)
    if tree is None:
        return {'ok': None, 'status': 'unavailable', 'detail': 'psutil_unavailable',
                'owners': {}}
    prebuilt = str(renderer or 'dev').lower() == 'prebuilt'
    candidates = []
    if prebuilt:
        cdp_port = state_ports.get('cdp')
        if cdp_port:
            candidates.append(('cdp', int(cdp_port)))
    else:
        vite_port = state_ports.get('vite')
        if vite_port:
            candidates.append(('vite', int(vite_port)))
    api_port = state_ports.get('api')
    if api_port:
        candidates.append(('api', int(api_port)))
        candidates.append(('api+1', int(api_port) + 1))
    owners = {name: _listen_owner_pid(port) for name, port in candidates}
    if prebuilt:
        listen_ok = owners.get('cdp') in tree
        listen_name = 'cdp'
        # f43 P3：production prebuilt 无 CDP（无监听口可核对）但 child 已凭 strict 首屏门声明
        # phase=chatbox_ready。此时 owner 核对**不适用** → 返回 unavailable（调用方判 degraded，
        # 不伪造 ready，也不当作 mismatch 去杀本实例）。
        if not listen_ok and first_screen_ready and not state_ports.get('vite'):
            return {'ok': None, 'status': 'unavailable',
                    'detail': 'prebuilt_no_cdp_first_screen_ready',
                    'owners': owners, 'child_tree_size': len(tree),
                    'cdp_ok': False, 'listen_role': 'cdp', 'api_ok': True}
    else:
        listen_ok = owners.get('vite') in tree
        listen_name = 'vite'
    # f43 P0：chatbox 目标不要求 api（不 eager 起全栈）——只核对 vite/cdp owner。
    api_ok = True if not require_api else any(owners.get(k) in tree for k in ('api', 'api+1'))
    ok = bool(listen_ok and api_ok)
    return {'ok': ok, 'status': 'ok' if ok else 'mismatch', 'detail': 'child_tree',
            'owners': owners, 'child_tree_size': len(tree),
            '%s_ok' % listen_name: listen_ok, 'listen_role': listen_name,
            'api_ok': api_ok}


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
            if state.get('target') == 'chatbox':
                # f43 P0：chatbox 首屏可能 >30s；用 state 心跳 updatedAt 作活性信号，
                # 避免长首屏被误判 stall。full 模式 sig 保持原样（默认行为不变）。
                sig = sig + (state.get('updatedAt'),)
        if sig != last_sig:
            last_sig = sig
            last_progress = now
        if state is not None:
            status = state.get('status')
            if status in ('ready', 'degraded'):
                is_chatbox = state.get('target') == 'chatbox'
                health = _evaluate_chatbox_health(state) if is_chatbox \
                    else evaluate_state_health(state)
                core_ok = health.get('chatbox_healthy') if is_chatbox \
                    else health['core_healthy']
                try:
                    pid_matches = int(state.get('pid')) == int(child_pid)
                except (TypeError, ValueError):
                    pid_matches = False
                if pid_matches:
                    # state 自称 ready/degraded 且归属本 child：后续 stall/超时必须按
                    # dev_bringup 分类（不得伪报 stall/timeout）。
                    saw_ready_claim = True
                if core_ok and pid_matches:
                    owners = _verify_child_port_owners(
                        state.get('ports') or {}, child_pid,
                        require_api=not is_chatbox,
                        renderer=state.get('renderer'),
                        first_screen_ready=(is_chatbox
                                            and state.get('phase') == 'chatbox_ready'))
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


def _should_clear_stale_state(existing, force=False, replace=False, pid_alive_fn=None,
                              pid_verified_fn=None):
    """旧 state 是否允许清除：不存在 / 进程已死 / pid 存活但不可核验 / 显式 --force|--replace。

    f43：`pid_verified_fn` 提供后，只有「存活且可核验为本实例进程链」才算保护；
    pid 存活但不可核验（PID 复用）→ 视为陈旧可清（**不杀该 pid**）。
    缺省（未提供 `pid_verified_fn`）保持旧语义，兼容既有调用与单测。
    """
    pid_alive_fn = pid_alive_fn or _pid_alive
    if not existing:
        return True
    if force or replace:
        return True
    pid = existing.get('pid')
    if not pid_alive_fn(pid):
        return True
    if pid_verified_fn is not None:
        try:
            return not bool(pid_verified_fn(pid))
        except Exception:  # noqa: BLE001 —— 不可核验按陈旧处理，不杀
            return True
    return False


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
        _emit_parent_early_failure(tag, offset, 'preflight', str(exc), 'invalid_isolation')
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
        _emit_parent_early_failure(tag, offset, 'preflight', str(exc), 'kernel_arg_invalid')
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
            _emit_parent_early_failure(tag, offset, 'preflight',
                                       f"{preflight['reason']}: {preflight['error']}",
                                       preflight['reason'])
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

    # F5：磁盘水位门（spawn 前；对称内存门）。REFUSE = 可行动错误 + 不 spawn。
    disk_gate = evaluate_disk_gate()
    if log_disk_gate(disk_gate):
        msg = disk_gate_refusal_message(disk_gate)
        print(f'[ERROR] {msg}', file=sys.stderr, flush=True)
        _emit_parent_early_failure(tag, offset, 'disk_gate', msg, 'disk_full')
        payload = _result_payload('start', tag, 'failed', existing, extra={
            'offset': offset, 'reason': 'disk_full', 'error': msg, 'disk': disk_gate})
        payload['elapsedMs'] = int((time.monotonic() - t_start) * 1000)
        _write_parent_result(tag, payload)
        _emit_result(payload, args.json, [
            f'status=failed tag={tag} reason=disk_full',
            f'  {msg}',
            f'  state={payload["state_path"]}',
        ])
        return 1

    # f43 PID 复用保护：state 记录 pid 存活但 cmdline 不可核验为本实例 → 视为陈旧，
    # **不杀该 pid**、清/覆盖 state 并记录事件（不再 `stale_state_protected` 阻断启动）。
    _existing_pid = existing.get('pid') if existing else None
    _existing_verified = bool(_pid_verified_instance(_existing_pid, tag)) if existing else False
    if existing and _pid_alive(_existing_pid) and not _existing_verified:
        _record_pid_reuse_guard(tag, _existing_pid, _process_cmdline(_existing_pid),
                                reason='state_pid_unverified', action='cleared_and_proceed')
        existing = None

    if args.replace and existing and _existing_verified:
        log(f'--replace：先精确停止本实例（pid={_existing_pid}）…')
        _stop_instance(tag, existing)

    if existing and _existing_verified and existing.get('status') in (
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
            and not _existing_verified:
        log(f'检测到陈旧状态（pid={existing.get("pid")} 不存活或不可核验为本实例）'
            f'——覆盖为新启动记录', 'WARN')

    # 先清除旧状态/旧父结果：父等待与观测以本轮产物为准；保留上一轮 failed/ready 会误判。
    # D6：但「旧 state 记录着仍存活进程」属现场证据——未 --force/--replace 时拒绝删除。
    existing_now = read_json_file(state_path(tag))
    if not _should_clear_stale_state(
            existing_now, args.force, args.replace,
            pid_verified_fn=lambda p: _pid_verified_instance(p, tag)):
        msg = (f'旧 state 仍记录存活进程（pid={existing_now.get("pid")} '
               f'status={existing_now.get("status")}）——拒绝清除旧状态；'
               f'确认可覆盖后使用 --force（或 --replace）')
        log(msg, 'ERROR')
        _emit_parent_early_failure(tag, offset, 'boot', msg, 'stale_state_protected')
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
            _emit_parent_early_failure(tag, offset, 'boot', msg, 'offset_in_use')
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
    path = os.path.join(RUNTIME_DIR, name)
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
    # WP-A3：f34_e 守卫按本实例 pidfile 精确停（shared 永不进本函数）。
    f34_pidfile = env.get('EUREKA_F34_GUARD_PIDFILE_PATH')
    if f34_pidfile and os.path.exists(str(f34_pidfile)):
        cmd = [sys.executable, '-m', '模块0_核适配层.f34_eureka_guard_standalone',
               '--stop', '--pidfile', str(f34_pidfile)]
        results.append(_run_guard_stop(cmd, 'f34'))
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


def _aep_shard_parent_dead_reason(ppid, child_create_time,
                                  pid_exists_fn=None, create_time_fn=None):
    """判定 aep shard 的父进程是否已死（防 PID 复用误杀）。

    返回 'parent_missing'（ppid 不存在）/ 'parent_pid_reused'（父 create_time
    晚于子 → ppid 已被复用）/ None（活父，绝不动）。不可核验一律按活父保守处理。
    """
    if pid_exists_fn is None:
        try:
            import psutil
            pid_exists_fn = psutil.pid_exists
        except Exception:  # noqa: BLE001 —— psutil 缺席 → 不可核验，按活父保守处理
            return None
    try:
        ppid = int(ppid)
    except (TypeError, ValueError):
        return 'parent_missing'
    if ppid <= 0 or not pid_exists_fn(ppid):
        return 'parent_missing'
    if create_time_fn is None:
        try:
            import psutil
            create_time_fn = lambda p: psutil.Process(int(p)).create_time()  # noqa: E731
        except Exception:  # noqa: BLE001
            return None
    try:
        parent_ct = float(create_time_fn(ppid))
    except Exception:  # noqa: BLE001 —— 父存在但读不到 → 复核；仍不可读则保守视为活父
        try:
            if not pid_exists_fn(ppid):
                return 'parent_missing'
        except Exception:  # noqa: BLE001
            pass
        return None
    try:
        cct = float(child_create_time or 0.0)
    except (TypeError, ValueError):
        cct = 0.0
    if cct > 0 and parent_ct > 0 and parent_ct > cct:
        return 'parent_pid_reused'
    return None


def sweep_dead_parent_aep_shards():
    """清理「父进程已死」的 aep.shard_worker 孤儿（start_dev --stop 安全网）。

    双条件匹配：cmdline 含 `aep.shard_worker`（或 `aep/shard_worker.py`）**且**
    父进程已死（ppid 不存在，或父 create_time 晚于子 = ppid 复用）。活父 shard
    一律不动。按单 PID 精确 taskkill，失败 WARN 继续；psutil 缺席 → 返回空并 WARN
    （不伪造）。返回清理清单 list[dict{pid, ppid, reason}]。
    """
    swept = []
    try:
        import psutil
    except Exception:  # noqa: BLE001 —— 可选依赖；缺席不伪造
        log('sweep_dead_parent_aep_shards：psutil 缺席（WARN，跳过，不伪造）', 'WARN')
        return swept
    try:
        procs = list(psutil.process_iter(['pid', 'ppid', 'cmdline', 'create_time']))
    except Exception as exc:  # noqa: BLE001
        log(f'sweep_dead_parent_aep_shards：枚举进程失败（WARN，跳过）：{exc}', 'WARN')
        return swept
    for proc in procs:
        info = proc.info
        joined = ' '.join(info.get('cmdline') or []).replace('\\', '/').lower()
        if 'aep.shard_worker' not in joined and 'aep/shard_worker.py' not in joined:
            continue
        try:
            pid = int(info['pid'])
            ppid = int(info['ppid'])
        except (TypeError, ValueError, KeyError):
            continue
        try:
            child_ct = float(info.get('create_time') or 0.0)
        except (TypeError, ValueError):
            child_ct = 0.0
        reason = _aep_shard_parent_dead_reason(
            ppid, child_ct,
            create_time_fn=lambda p: psutil.Process(int(p)).create_time())
        if reason is None:
            continue  # 活父：绝不动
        try:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'],
                               capture_output=True, creationflags=_NO_WINDOW)
            else:
                os.kill(pid, signal.SIGTERM)
        except Exception as exc:  # noqa: BLE001 —— 失败 WARN 继续
            log(f'sweep：清理死父孤儿 shard PID {pid} 失败（WARN，继续）：{exc}', 'WARN')
            continue
        swept.append({'pid': pid, 'ppid': ppid, 'reason': reason})
        log(f'sweep：清理死父孤儿 shard PID {pid}（ppid={ppid}, reason={reason}）')
    if swept:
        log(f'sweep_dead_parent_aep_shards：清理 {len(swept)} 个死父孤儿 shard')
    else:
        log('sweep_dead_parent_aep_shards：无死父孤儿 shard')
    return swept


def _stop_instance(tag, state, exclude_pids=None):
    """精确停止本实例：child 树 + 记录的自有 dev/桥/HSG；**不杀核**、不杀 attach 共享面。

    full 隔离：本实例核/桥属本实例，经对应守护 `--stop` 停止（不直接 taskkill 核）；
    shared：逐字现状（永不杀核 / 共享桥）。

    f48 C3 `exclude_pids`：本次停止**不终止**的 PID 集合（及其自身子树），用于让发起退出
    的 Electron 在 `start_dev --stop` 期间存活（由它自行 app.quit）。排除在
    `_terminate_pid_tree` 之前生效：直接根 PID 从终止集剔除；若某待终止根的子树含排除
    PID，则改为逐 PID（不带 `/T`）精确终止子树内**非排除**进程，以免 `/T` 连带杀掉排除
    PID 及其子树（实现口径「不杀 excluded 及其自身」）。缺省 `None` → 行为与改前逐字一致。
    """
    exclude = set()
    for raw in (exclude_pids or []):
        try:
            val = int(raw)
        except (TypeError, ValueError):
            continue
        if val > 0:
            exclude.add(val)
    guard_stops = []
    isolation = state.get('isolation') or _isolation_or_shared()
    if isolation == 'full':
        try:
            guard_stops = _full_isolation_guard_stops(tag)
        except Exception as exc:  # noqa: BLE001 —— 守护停止失败不掩盖自有进程清理
            log(f'full 隔离：守护 --stop 异常（WARN，不阻断）：{type(exc).__name__}: {exc}', 'WARN')
    pids = []
    child_pid = state.get('pid')
    # f43 PID 复用保护：只有可核验为本实例进程链的 pid 才允许终止；不可核验 → 拒绝、不杀。
    child_verified = bool(_pid_verified_instance(child_pid, tag))
    if child_verified:
        pids.append(('start_dev child', child_pid))
    elif _pid_alive(child_pid):
        _record_pid_reuse_guard(tag, child_pid, _process_cmdline(child_pid),
                                reason='stop_state_pid_unverified', action='stop_refused')
    for name, rec in (('dev', state.get('dev') or {}),
                      ('bridge', state.get('bridge') or {}),
                      ('hsg', state.get('hsg') or {})):
        if name == 'dev':
            owned = True
        else:
            owned = bool(rec.get('owned'))
        rec_pid = rec.get('pid')
        if not (owned and rec_pid):
            continue
        if _pid_verified_instance(rec_pid, tag):
            pids.append((f'{name}(owned)', rec_pid))
        elif _pid_alive(rec_pid):
            _record_pid_reuse_guard(tag, rec_pid, _process_cmdline(rec_pid),
                                    reason=f'stop_{name}_pid_unverified',
                                    action='stop_refused')
    own_tree = _child_tree_pids(child_pid) if child_verified else set()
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
    # f48 C3：排除集闭包 = 排除 PID + 其自身子树（终止前一次性算出，避免 /T 连带杀）。
    excluded_closure = set(exclude)
    if exclude:
        try:
            import psutil
            for ep in list(exclude):
                try:
                    excluded_closure |= {int(c.pid) for c in
                                         psutil.Process(ep).children(recursive=True)}
                except Exception:  # noqa: BLE001 —— 已退出/不可读 → 仅排除该 PID 本身
                    continue
        except Exception:  # noqa: BLE001 —— psutil 缺席 → 仅排除显式 PID 本身
            pass
    seen = set()
    for label, pid in pids:
        if pid in seen:
            continue
        seen.add(pid)
        try:
            pid_int = int(pid)
        except (TypeError, ValueError):
            continue
        if pid_int in excluded_closure:
            log(f'清理：跳过排除 PID {pid_int}（{label}，--exclude-pid）')
            continue
        tree = _child_tree_pids(pid_int)
        if exclude and tree and (set(int(t) for t in tree) & excluded_closure):
            # 子树含排除 PID：逐 PID（不带 /T）精确终止，跳过排除闭包，保住 excluded 及其自身。
            log(f'清理：终止{label} PID {pid_int} 子树（--exclude-pid 生效，逐 PID 精确）')
            for target in (int(t) for t in tree if int(t) not in excluded_closure):
                try:
                    if not _kill_pid(target, tree=False):
                        log(f'清理：终止 PID {target} 失败', 'WARN')
                except Exception as exc:  # noqa: BLE001
                    log(f'清理：终止 PID {target} 失败：{exc}', 'WARN')
        else:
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
            'guard_stops': guard_stops, 'excluded_pids': sorted(exclude)}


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
            # 无 state 也要扫死父孤儿（核崩溃常无 state）；sweep 仅动死父，安全幂等。
            try:
                swept_orphan_shards = sweep_dead_parent_aep_shards()
            except Exception as exc:  # noqa: BLE001 —— 不阻断、不影响退出码
                log(f'sweep_dead_parent_aep_shards 异常（WARN，不阻断）：'
                    f'{type(exc).__name__}: {exc}', 'WARN')
                swept_orphan_shards = []
            payload = {'schema': PARENT_RESULT_SCHEMA, 'tag': tag, 'action': 'stop',
                       'status': 'not_running', 'state_path': state_path(tag),
                       'state_source': 'absent',
                       'swept_orphan_shards': swept_orphan_shards}
            _emit_result(payload, args.json, [
                f'not_running tag={tag}（无状态文件）',
                f'  swept_orphan_shards={len(swept_orphan_shards)}',
            ])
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
                       'killed': [],
                       'swept_orphan_shards': []}
            _emit_result(payload, args.json, [
                f'status={verdict["status"]} tag={tag}（{error}）',
                f'  expected_pid={verdict.get("expected_pid")}',
                f'  mismatches={verdict.get("mismatches")} '
                f'unverified={verdict.get("unverified")}',
            ])
            return 2
    health_before = evaluate_state_health(state)
    exclude_pids = getattr(args, 'exclude_pid', None) or []
    result = _stop_instance(tag, state, exclude_pids=exclude_pids)
    # 停核之后（_stop_instance 内已停本实例核/守护）再扫死父 shard：覆盖本实例产生的孤儿。
    try:
        swept_orphan_shards = sweep_dead_parent_aep_shards()
    except Exception as exc:  # noqa: BLE001 —— 不阻断、不影响退出码
        log(f'sweep_dead_parent_aep_shards 异常（WARN，不阻断）：'
            f'{type(exc).__name__}: {exc}', 'WARN')
        swept_orphan_shards = []
    live_after = evaluate_state_health(dict(state, status='stopped'))
    payload = _result_payload('stop', tag,
                              'stopped' if result['released'] else 'stop_incomplete', state)
    payload['killed'] = result['killed']
    payload['instance_ports'] = result['ports']
    payload['ports_released'] = result['released']
    payload['guard_stops'] = result.get('guard_stops') or []
    payload['excluded_pids'] = result.get('excluded_pids') or []
    payload['health_before'] = health_before
    payload['health_after'] = live_after
    payload['state_source'] = source
    payload['swept_orphan_shards'] = swept_orphan_shards
    _emit_result(payload, args.json, [
        f'status={payload["status"]} tag={tag}',
        f'  killed={result["killed"]}',
        f'  ports={result["ports"]} released={result["released"]}',
        f'  swept_orphan_shards={len(swept_orphan_shards)}',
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


TARGETS = ('chatbox', 'eureka', 'full')

# f43 Track S：渲染层来源。`dev` = electron-vite dev（Vite 现场转译 + HMR，默认）；
# `prebuilt` = electron-vite preview --skipBuild（读已构建 out/，opt-in，仅 chatbox）。
RENDERER_MODES = ('dev', 'prebuilt')


def resolve_target(cli_value, env=None):
    """解析启动目标（f43 P0，opt-in）：`--target` > `EUREKA_TARGET` > 默认 `full`。

    `full` = 现有一步全栈（默认，行为不变）；`chatbox` = 只起 dev(vite/renderer)，
    **不 eager 起 kernel/bridge/HSG/CUI**；`eureka` 暂等同 `full`（P1 再细分）。
    """
    env = os.environ if env is None else env
    raw = cli_value or env.get('EUREKA_TARGET') or 'full'
    val = str(raw).strip().lower()
    if val not in TARGETS:
        raise ValueError('非法 --target/EUREKA_TARGET：%r（允许 %s）'
                         % (raw, '/'.join(TARGETS)))
    return 'full' if val == 'eureka' else val


def resolve_renderer(cli_value, env=None):
    """解析渲染层来源（f43 Track S）：`--renderer` > `EUREKA_RENDERER` > 默认 `dev`。

    默认 `dev` = 现有 `electron-vite dev`（HMR），**行为不变**；
    `prebuilt` = `electron-vite preview --skipBuild` 读已构建 `out/`（人类 bat 用）。
    仅 `--target chatbox` 生效；`eureka/full` 强制 dev（HMR）。
    """
    env = os.environ if env is None else env
    raw = cli_value or env.get('EUREKA_RENDERER') or 'dev'
    val = str(raw).strip().lower()
    if val not in RENDERER_MODES:
        raise ValueError('非法 --renderer/EUREKA_RENDERER：%r（允许 %s）'
                         % (raw, '/'.join(RENDERER_MODES)))
    return val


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
    parser.add_argument('--target', choices=list(TARGETS), default=None,
                        help='f43 P0 启动目标（opt-in）：chatbox=只起 dev(vite/renderer)，'
                             '不 eager 起 kernel/bridge/HSG；full=现有一步全栈（默认）；'
                             '缺省读 EUREKA_TARGET，再缺省 full（默认行为不变）。'
                             '回退 EUREKA_TARGET=full')
    parser.add_argument('--renderer', choices=list(RENDERER_MODES), default=None,
                        help='f43 Track S 渲染层来源（opt-in）：dev=electron-vite dev '
                             '（现场转译 + HMR，默认）；prebuilt=electron-vite preview '
                             '--skipBuild 读已构建 out/（仅 chatbox）；缺省读 EUREKA_RENDERER，'
                             '再缺省 dev（默认行为不变）。')
    parser.add_argument('--require-kernel', action='store_true',
                        help='f36 W3/D11：核不可用则 fail-loud 退出（缺省 WARN + 继续；本脚本不拉起核）')
    parser.add_argument('--require-provider', action='store_true',
                        help='provider 凭据缺失/为空时 fail-loud（默认已 fail-closed；'
                             '本参数保留兼容，与默认等价；与 --allow-no-provider 冲突）')
    parser.add_argument('--allow-no-provider', action='store_true',
                        help='显式跳过 provider 配置检查（默认关；仅 UI 诊断；不读配置/不校验；'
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
    parser.add_argument('--no-f34-guard', action='store_true',
                        help='W2：不接线 f34_e eureka 挂起守卫（默认开启 ensure-only）')
    parser.add_argument('--require-f34-guard', action='store_true',
                        help='W2：f34_e 守卫 ensure 失败即 fail-loud 退出（默认 WARN + 继续）')
    parser.add_argument('--foreground', action='store_true',
                        help='前台长驻（旧行为；调试用；日志 tee 到当前终端）')
    parser.add_argument('--detach', action='store_true',
                        help='显式 detached（默认即 detached；仅为可读性保留）')
    parser.add_argument('--json', action='store_true', help='输出机器可读 JSON 摘要')
    parser.add_argument('--status', action='store_true', help='只读返回本实例健康/端口')
    parser.add_argument('--stop', action='store_true',
                        help='精确停止本实例自有 PID 树（dev/自有桥/自有 HSG；永不杀核）')
    parser.add_argument('--exclude-pid', dest='exclude_pid', type=int, action='append',
                        default=None, metavar='PID',
                        help='f48 C3：--stop 时排除的 PID（可重复）。本实例精确停止时'
                             '不终止该 PID 及其自身子树（用于让发起退出的 Electron 存活，'
                             '由它自行 app.quit）；缺省行为不变。')
    parser.add_argument('--force', action='store_true',
                        help='清场：按本实例端口 owner 精确清理后再启动（仅端口占用且非健康时）')
    parser.add_argument('--replace', action='store_true',
                        help='先精确停止本实例已记录进程，再启动')
    parser.add_argument('--no-cui', action='store_true',
                        help='W76：不拉起 CUI checkpoint producer（默认拉起，arm=F1-v2）')
    parser.add_argument('--cui-arm', default=None,
                        help='W76：CUI producer 臂（默认 F1-v2；可 S0/S2/S3/F1-v1）')
    parser.add_argument('--cui-arch', default=None, choices=['b4', 'b3', 'inline'],
                        help='W81：CUI producer 学习架构（默认 b4 独立学习进程；b3 线程；inline 同步）')
    parser.add_argument('--cui-snapshot', default=None,
                        help='W76：F1 快照路径（缺省用 F1-v2 冷启动快照；缺失/损坏→producer 回 S0）')
    parser.add_argument('--internal-detach-child', action='store_true', help=argparse.SUPPRESS)
    return parser


def main():
    args = build_arg_parser().parse_args()
    os.makedirs(RUNTIME_DIR, exist_ok=True)
    # 2026-12-15 多开修复：--self-iteration flag 在任何 cmd_status/cmd_stop/cmd_detach/
    # run_foreground 之前自设 env（否则 _rp.instance_tag()/_rp.offset() 误判 dev-default/0）。
    if getattr(args, 'self_iteration', False):
        os.environ['EUREKA_SELF_ITERATION'] = '1'
    try:
        args.target = resolve_target(getattr(args, 'target', None))
        args.renderer = resolve_renderer(getattr(args, 'renderer', None))
    except ValueError as exc:
        print('[ERROR] %s' % exc, file=sys.stderr)
        return 2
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


class _NullEmitter(object):
    """bringup 发射器不可用时的空实现（fail-open：不阻断启动）。"""

    def start_run(self, *args, **kwargs):
        return None

    def emit(self, *args, **kwargs):
        return None

    def finish(self, *args, **kwargs):
        return None

    def is_broken(self):
        return False

    def is_terminal_sent(self):
        return True


def _make_bringup_emitter(tag, offset, include_prebuilt_build=False):
    """构造 bringup 发射器（纯 stdlib、fail-open）；失败只 WARN，返回空实现。

    `include_prebuilt_build=True` 时本次 run 的 phase_order 额外含 `prebuilt_build`
    （仅 chatbox+prebuilt 使用；dev/full 默认 13 相序不变）。
    """
    try:
        import bringup_events as _be
        base_dir = os.environ.get('EUREKA_BRINGUP_DIR') or _be.default_bringup_dir(tag)
        phase_order = _be.phase_order_for(prebuilt=include_prebuilt_build)
        return _be.BringupEmitter(tag=tag, offset=offset, producer_kind='start_dev',
                                  base_dir=base_dir, phase_order=phase_order, log_fn=log)
    except Exception as exc:  # noqa: BLE001 —— fail-open，绝不阻断启动
        log(f'bringup 事件发射器不可用（fail-open，继续启动）：{exc}', 'WARN')
        return _NullEmitter()


class _NullRuntimeWriter(object):
    """runtime 事件写者不可用时的空实现（fail-open）。"""

    def start_run(self, *a, **k):
        return None

    def emit(self, *a, **k):
        return None

    def chatbox_ready(self, *a, **k):
        return None

    def finish(self, *a, **k):
        return None

    def is_terminal_sent(self):
        return True


def _make_runtime_writer(tag):
    """构造 runtime 事件写者（纯 stdlib、fail-open）；失败只 WARN。"""
    try:
        import runtime_events as _re
        base_dir = (os.environ.get('EUREKA_RUNTIME_EVENT_DIR')
                    or _re.default_runtime_dir(tag))
        return _re.RuntimeEventWriter(tag=tag, base_dir=base_dir, log_fn=log)
    except Exception as exc:  # noqa: BLE001 —— fail-open
        log(f'runtime 事件写者不可用（fail-open，继续启动）：{exc}', 'WARN')
        return _NullRuntimeWriter()


def _emit_phase(emitter, phase_id, status, detail, evidence_ref=None, **kwargs):
    """安全发射一条阶段事件（异常吞掉，不阻断启动）。"""
    if emitter is None:
        return
    try:
        emitter.emit(phase_id, status, detail, evidence_ref, **kwargs)
    except Exception:  # noqa: BLE001
        pass


def _emit_parent_early_failure(tag, offset, phase_id, detail, error_code, evidence_ref=None):
    """父进程 spawn 前失败：写一个完整 fail run（run started→phase fail→run terminal fail），
    让启动窗口常驻可行动（否则 UI 停在等待、无终态）。fail-open，绝不阻断失败路径。"""
    try:
        em = _make_bringup_emitter(tag, offset)
        em.start_run()
        _emit_phase(em, phase_id, 'fail', detail, evidence_ref or ['parent_preflight'],
                    error_code=error_code)
        em.finish('fail', detail, evidence_ref or ['parent_preflight'],
                  error_code=error_code)
    except Exception:  # noqa: BLE001 —— fail-open
        pass


def run_foreground(args, extra_args):
    """前台/child 入口：统一 try/finally，异常/中断精确清理自有进程。"""
    # F1-R1：detached 子进程内自管 stdout/stderr 轮转（父进程已退出，无 pump 可用）。
    try:
        install_child_rotating_streams()
    except Exception:  # noqa: BLE001 —— 信号是"日志有界"，不得因日志安装失败阻断启动
        pass
    tag = _rp.instance_tag()
    _prebuilt_run = (str(getattr(args, 'target', 'full')).lower() == 'chatbox'
                     and str(getattr(args, 'renderer', 'dev')).lower() == 'prebuilt')
    emitter = _make_bringup_emitter(tag, _rp.offset(), include_prebuilt_build=_prebuilt_run)
    state = ServiceState(tag, _rp.offset())
    state.start_heartbeat()
    state.update(logs={'start_dev': os.path.join(
        RUNTIME_DIR, f'start_dev_{tag}.log' if tag != 'dev-default'
        else 'start_dev_latest.log')})
    RUNTIME.update({'dev': None, 'bridge': None, 'guardian': None, 'supervisor': None,
                    'hsg_proc': None, 'hsg_owned': False, 'hsg_port': hsg_port(),
                    'hsg_stop': None, 'hsg_thread': None,
                    'cui_watchdog': None})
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
        try:
            emitter.finish('fail', msg, ['instance_lock'],
                           error_code='offset_in_use')
        except Exception:  # noqa: BLE001
            pass
        return 2
    rc = 1
    error = None
    try:
        rc = _startup_and_wait(args, state, emitter)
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
    # f43：terminal 兜底——happy path 已在 renderer_interactive 后发 ok；此处只在早退/失败时补收口。
    terminal_status = state.data.get('status')
    try:
        if not emitter.is_terminal_sent():
            if terminal_status == 'failed' or (rc not in (0, None) and terminal_status != 'stopped'):
                emitter.finish('fail',
                               state.data.get('error') or error or f'startup_exit_{rc}',
                               ['state.status=%s' % terminal_status],
                               error_code='startup_failed')
            else:
                emitter.finish('ok', 'startup finished status=%s' % terminal_status,
                               ['state.status=%s' % terminal_status])
    except Exception:  # noqa: BLE001
        pass
    return rc


def _startup_and_wait(args, state, emitter=None):
    global LOG_FILE
    emitter = emitter if emitter is not None else _NullEmitter()
    state.update(phase='preflight', status='starting')
    _emit_phase(emitter, 'boot', 'started', 'start_dev 唤醒（解析隔离/端口谱）',
                ['pid=%d' % os.getpid()])

    # M2（2026-10-08，F21 M1 A-2）：SI 判定统一入口——flag 或 env（EUREKA_SELF_ITERATION=1）
    # 任一命中即完整 SI 路径（防 env-only 混合态：桥/核 attach 共享 + XDG 不注入）。
    self_iteration = resolve_self_iteration(args.self_iteration)

    # W4：隔离模式判定（非法 → 打印 ERROR + 退出码 2，不 spawn）；full 模式注入本实例
    # 守护/寻址 env 与 full 端口族（shared 不新增任何 env/端口变化）。
    try:
        isolation = resolve_isolation()
    except IsolationArgError as exc:
        print(f'[ERROR] {exc}', file=sys.stderr, flush=True)
        state.fail(str(exc))
        return 2
    if self_iteration and isolation != 'full':
        log(f'自迭代模式强制 full 隔离（原 EUREKA_ISOLATION={isolation} 被覆盖）', 'WARN')
        isolation = 'full'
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
    _emit_phase(emitter, 'boot', 'ok',
                'tag=%s offset=%s isolation=%s' % (tag, offset, isolation),
                ['pid=%d' % os.getpid(), 'isolation=%s' % isolation])

    # W3.3：早期清理 pid 已死的 runtime_ports 投影（不触本 tag / 活 pid / 他 tag 活文件）。
    _stale_removed = cleanup_stale_runtime_ports(log_fn=log)
    log(f'runtime_ports 早期清理：removed={len(_stale_removed)}（仅死 pid）')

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
    _emit_phase(emitter, 'preflight', 'started', '检查 provider 凭据/契约（不打印 key）',
                ['pid=%d' % os.getpid()])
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
            _emit_phase(emitter, 'preflight', 'fail',
                        'provider 预检失败：%s' % preflight['reason'],
                        ['state.provider.status=%s' % provider_status],
                        error_code=preflight['reason'])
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
            _emit_phase(emitter, 'preflight', 'fail', msg,
                        ['contract_path'], error_code='kernel_contract_missing')
            return 2
        prokaryon_env = build_prokaryon_kernel_env(
            {'EUREKA_INSTANCE_TAG': _rp.instance_tag()},
            port=prokaryon_port, truth_db=prokaryon_paths['truth_db'],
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
            _emit_phase(emitter, 'preflight', 'ok',
                        'provider 预检通过（测试钩子：preflight 后停止）',
                        ['state.provider.status=%s' % provider_status],
                        degraded=(provider_status != 'present'),
                        degraded_reasons=(['provider_absent_by_opt_in']
                                          if provider_status == 'absent_by_opt_in' else None))
            return 0

    _emit_phase(emitter, 'preflight', 'ok',
                'provider 预检通过 status=%s' % provider_status,
                ['state.provider.status=%s' % provider_status],
                degraded=(provider_status != 'present'),
                degraded_reasons=(['provider_absent_by_opt_in']
                                  if provider_status == 'absent_by_opt_in' else None))

    # E59：先解析实例 env（含日志标签），再导入 bridge_guardian（其在 import 期读 env 落点）。
    env, ports, tag, offset, rp_path = build_instance_env(
        self_iteration, kernel_backend=kernel_backend, prokaryon_port=prokaryon_port,
        prokaryon_env=prokaryon_env, isolation=isolation)
    if isolation == 'full':
        # W3 长墙 B：隔离实例的 madoka 状态必须与 eureka 对齐（不改全局 state）。
        _madoka_seed = _seed_full_isolation_madoka_state(env)
        if _madoka_seed.get('seeded'):
            log(f"full 隔离：madoka state seeded（source={_madoka_seed.get('source')}）"
                f"→ {env.get(guardian_config.MADOKA_STATE_ENV)}")
        else:
            log(f"full 隔离：madoka state 未 seed（{_madoka_seed.get('reason')}）", 'WARN')
    os.environ.update(env)
    if tag != 'dev-default':
        LOG_FILE = os.path.join(RUNTIME_DIR, f'start_dev_{tag}.log')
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

    # F41（2026-11-21）：多开 / SI 全新 userData 首启前播种 llm 配置（与产品 UI spawn 同语义）。
    # 基线（dev-default）不注入 EUREKA_DEV_USER_DATA ⇒ 天然跳过（沿用人类已配置的 userData）。
    # 位置：日志落点切换之后（播种记录进本实例 start_dev_<tag>.log）；仍先于一切 dev/kernel spawn。
    _seed_user_data = (env.get('EUREKA_DEV_USER_DATA') or '').strip()
    _emit_phase(emitter, 'config_seed', 'started', '播种 llm 配置（首启 userData）',
                ['userData=%s' % (_seed_user_data or '-')])
    if _seed_user_data:
        try:
            _seed_payload, _seed_meta = build_config_seed_payload()
            _seed_path = write_config_seed(_seed_user_data, _seed_payload)
            log('配置 seed 已播种：path=%s providers=%s (total=%d) models=%d '
                'target_model=%s has_key=%s（来源=%s；单向一次性，首启读后即删）'
                % (_seed_path, ','.join(_seed_meta['provider_ids']) or '-',
                   _seed_meta['providers_total'], _seed_meta['models_total'],
                   _seed_meta['target_model'],
                   str(bool(_seed_meta['has_key'])).lower(), _seed_meta['source']))
            if _seed_meta['skipped_providers']:
                log('配置 seed 跳过无凭据 provider：%s'
                    % ','.join(_seed_meta['skipped_providers']), 'WARN')
            state.update(configSeed={'path': _seed_path,
                                     'providerIds': _seed_meta['provider_ids'],
                                     'providersTotal': _seed_meta['providers_total'],
                                     'modelsTotal': _seed_meta['models_total'],
                                     'targetModel': _seed_meta['target_model'],
                                     'hasKey': bool(_seed_meta['has_key']),
                                     'source': _seed_meta['source']})
            _emit_phase(emitter, 'config_seed', 'ok',
                        'config seed 已播种 providers=%s models=%d has_key=%s'
                        % (','.join(_seed_meta['provider_ids']) or '-',
                           _seed_meta['models_total'],
                           str(bool(_seed_meta['has_key'])).lower()),
                        ['state.configSeed.path=%s' % _seed_path])
        except (ProviderConfigError, OSError) as exc:
            # fail-open（与产品 launcher 写 seed 失败同语义）：不阻断启动，显式告警。
            log('配置 seed 未播种（fail-open）：%s' % exc, 'WARN')
            state.warn('config seed skipped: %s' % type(exc).__name__)
            _emit_phase(emitter, 'config_seed', 'skip',
                        'config seed 未播种（fail-open）：%s' % type(exc).__name__,
                        ['state.warnings'], error_code='config_seed_skipped',
                        degraded=True, degraded_reasons=['config_seed_skipped'])
    else:
        _emit_phase(emitter, 'config_seed', 'skip', '基线/dev-default 无需播种（沿用人类 userData）',
                    ['env:EUREKA_DEV_USER_DATA absent'],
                    degraded=True, degraded_reasons=['config_seed_skipped'])

    import bridge_guardian  # E17/T9-H：桥守护（须在 env 就绪后导入，落点随 env）

    log('=== Eureka Agent 一键启动 ===')
    if self_iteration:
        log(f'自迭代模式：offset=+{offset} tag={tag}；完整两套（端口/数据落点避让正常实例）')
    log(f'核后端：backend={kernel_backend}'
        + (f'（prokaryon port={prokaryon_port}）' if kernel_backend == 'prokaryon' else '（旧核 4096）'))
    log(f'端口谱：vite={ports["vite"]} cdp={ports["cdp"]} api={ports["api"]} '
        f'kernel={ports["kernel"]} bridge={ports["bridge"]}；runtime_ports={rp_path}')
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    # 任务2（2026-11-23）：spawn 前置 baselines 自清理（fail-open；EUREKA_RECLAIM_ON_START=0 关）。
    # f43 S2（2026-12-02）：改为后台执行 + 前台硬上限 ≤2s，移出关键路径（原同步阻塞 30s）。
    reclaim_userdata_baselines_on_start_async(os.environ, log, emitter=emitter)

    # f43 R1（2026-12-02）：端口归属预检**前置**到任何 kernel/bridge/dev spawn 之前。
    # vite/cdp 外部占用 fail-fast；api 外部占用不 fatal（交 Cherry +1..+20 + runtime_ports 实口）。
    # f43 Track S：prebuilt 壳不 bind vite（无 dev server），预检排除 vite，避免误判 fatal。
    _target = getattr(args, 'target', 'full')
    _renderer = getattr(args, 'renderer', 'dev')
    if _target != 'chatbox' and _renderer == 'prebuilt':
        log('renderer=prebuilt 仅支持 --target chatbox；full/eureka 强制 dev+HMR（HMR 保留）', 'WARN')
        _renderer = 'dev'
        try:
            args.renderer = 'dev'
        except Exception:  # noqa: BLE001
            pass
    _port_exclude = ('vite',) if (_target == 'chatbox' and _renderer == 'prebuilt') else ()
    _port_decision = preflight_ports_gate(args, state, ports, log_fn=log,
                                          exclude_roles=_port_exclude)
    if _port_decision['decision'] == 'fail':
        detail = '; '.join('%s:%s(owner=%s,state=%s)' % (
            item['name'], item['port'], item['owner'], item['state'])
            for item in _port_decision['fatal'])
        msg = 'ports_occupied_external (fail-fast before spawn): ' + detail
        state.fail(msg)
        _emit_phase(emitter, 'preflight', 'fail', msg,
                    ['user:release-port-or-change-offset'],
                    error_code='ports_occupied_external')
        return 1
    if _port_decision['cleanup_ports']:
        log('预检：本实例陈旧端口 %s 属已核验自有 PID，按 --force/--replace 受控清场'
            % _port_decision['cleanup_ports'], 'WARN')
        cleanup(_port_decision['cleanup_ports'], scope=args.scope,
                allowed_pids=set(_port_decision['cleanup_pids']))

    # F5：磁盘水位门（child 自身 spawn 前；覆盖 --foreground 直启与父进程漏检）。
    _emit_phase(emitter, 'disk_gate', 'started', '检查磁盘余量', ['evaluate_disk_gate'])
    disk_gate = evaluate_disk_gate()
    if log_disk_gate(disk_gate):
        msg = disk_gate_refusal_message(disk_gate)
        print(f'[ERROR] {msg}', file=sys.stderr, flush=True)
        state.fail(f'disk_full: {msg}')
        _emit_phase(emitter, 'disk_gate', 'fail', msg,
                    ['state.disk'], error_code='disk_full')
        return 1
    _emit_phase(emitter, 'disk_gate', 'ok',
                '磁盘余量检查通过 status=%s free=%sMB' % (
                    disk_gate.get('status'), disk_gate.get('free_mb')),
                ['state.disk.free_mb=%s' % disk_gate.get('free_mb')],
                degraded=(disk_gate.get('status') == 'warn'),
                degraded_reasons=(['disk_warn'] if disk_gate.get('status') == 'warn' else None))

    # f43 P0：chatbox 目标——不 eager 起 kernel/bridge/HSG/CUI，只起 dev(vite/renderer)。
    if getattr(args, 'target', 'full') == 'chatbox':
        return _startup_chatbox(args, state, emitter, env, ports, tag, rp_path,
                                provider_status, renderer=getattr(args, 'renderer', 'dev'))

    kernel_info = None
    _emit_phase(emitter, 'kernel', 'started', '唤醒/复用内核 backend=%s' % kernel_backend,
                ['kernel_port=%s' % ports.get('kernel')])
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
                _emit_phase(emitter, 'kernel', 'fail', 'prokaryon 新核不可用：%s' % exc,
                            ['state.kernel'], error_code='kernel_unavailable')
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

    if kernel_info is not None:
        _emit_phase(emitter, 'kernel', 'ok',
                    '核就绪 backend=prokaryon port=%s pid=%s owned=%s reused=%s'
                    % (kernel_info['port'], kernel_info['pid'],
                       kernel_info['owned'], kernel_info['reused']),
                    ['state.kernel.status=ready'])
    else:
        _emit_phase(emitter, 'kernel', 'ok',
                    '核形态 backend=%s port=%s（opencode attach / probe 完成）'
                    % (kernel_backend, ports.get('kernel')),
                    ['state.kernel'], degraded=(ports.get('kernel') is None),
                    degraded_reasons=(['kernel_unavailable']
                                      if ports.get('kernel') is None else None))
    _emit_phase(emitter, 'bridge', 'started', '接通/复用 U0 桥',
                ['bridge_port=%s' % ports.get('bridge')])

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
            # f43 S3 终局提速（2026-12-02）：复用 ensure 已轮询到的 /healthz 载荷构造 attach，
            # 不再调 probe_shared_bridge 做重复的 port_listening + health 探测（热路径省 ~0.3-0.5s）。
            health = ens.get('health') or {}
            if not health:
                log(f'共享模式：standalone 守护已拉起但未取到桥 /healthz 载荷'
                    f'（口 {ports["bridge"]}）——fail-loud', 'ERROR')
                state.fail('standalone bridge health payload missing')
                return 1
            attach_bridge = read_bridge_sidecar(sidecar_path)
            if not attach_bridge or attach_bridge.get('bridgePort') != ports['bridge']:
                attach_bridge = {'bridgePort': int(ports['bridge']), 'attached': True}
            for _key in ('pid', 'kernelBaseUrl', 'bridgeHost'):
                if health.get(_key) is not None:
                    attach_bridge[_key] = health[_key]
            attach_bridge['bridgePort'] = int(ports['bridge'])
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
    # f43 R1/R3（2026-12-02）：清场/fatal **只针对 vite/cdp**——api 外占不 fatal
    # （交 Cherry 原生 +1..+20 顺延 + runtime_ports 实口；wait_api_ready 已支持）。
    owned_ports = [ports['vite'], ports['cdp']]
    _prev = read_json_file(rp_path) or {}
    _prev_api = ((_prev.get('ports') or {}).get('api'))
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
    # api 占用仅诊断（非 fatal）。
    for _ap in sorted({p for p in (api_candidates[0], api_candidates[1], _prev_api)
                       if isinstance(p, int) and not isinstance(p, bool)}):
        if port_listening(_ap):
            _ap_owner = port_owner(_ap)
            log(f'API 口 {_ap} 已监听（owner={_ap_owner}）——不 fatal：'
                f'交 Cherry 原生 +1..+20 顺延 + runtime_ports 实口', 'WARN')
    occupied = [p for p in owned_ports if port_listening(p)]
    if occupied:
        # 2026-11-20（无痛启动）：默认**不再清场**——端口被占但无健康实例 = 显式 fail 保留现场，
        # 防误杀同端口现有 dev。仅 --force / --replace 才按本实例已核验 PID 精确清理。
        _self_pids = _self_instance_pid_set(state)
        if args.force or args.replace:
            log(f'端口 {occupied} 被占用——显式 {"--force" if args.force else "--replace"}：'
                f'仅按本实例已核验 PID 精确清理（scope={args.scope}）', 'WARN')
            cleanup(occupied, scope=args.scope, allowed_pids=_self_pids)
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
            bridge, spawn_fn=spawn_bridge, log_fn=log, sidecar_path=sidecar_path,
            health_poll_interval_s=bridge_guardian.SHARED_POLL_INTERVAL_S,
            miss_threshold=bridge_guardian.SHARED_MISS_THRESHOLD)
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

    # W2（f34-product-wiring）：桥就绪后 ensure f34_e eureka 挂起守卫（ensure-only）。
    # shared：全局 1 个、不登记 RUNTIME、不随本实例清理；full：每实例路径（--stop 精确停）。
    # 默认开启；失败 = 响亮 WARN 不阻断（对齐 kernel_guardian）；--require-f34-guard 致命。
    _f34_kernel_port = (
        (kernel_info.get('port') if isinstance(kernel_info, dict) else None)
        or ports.get('kernel'))
    _f34_wire = _wire_hang_guard(
        args, env, kernel_port=_f34_kernel_port, kernel_backend=kernel_backend,
        log_fn=log)
    if _f34_wire.get('fatal'):
        state.fail(f"f34 guard ensure failed: {_f34_wire.get('reason')}")
        return 1
    _f34_visibility = _f34_guard_state(_f34_wire)
    state.update(f34_guard=_f34_visibility)
    if not _f34_wire.get('ok') and not _f34_wire.get('skipped'):
        state.warn(f"f34_e guard absent (degraded, no root pacing): {_f34_wire.get('reason')}")
        log(f"f34_e 守卫缺席——DEGRADED：本实例无根起搏；"
            f"核守护已启用时由其 ensure 兜底（reason={_f34_wire.get('reason')}）", 'WARN')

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
    _emit_phase(emitter, 'bridge', 'ok',
                '桥就绪 actual_port=%s mode=%s' % (
                    actual_bridge_port,
                    (state.data.get('bridge') or {}).get('mode')),
                ['state.bridge.port=%s' % actual_bridge_port])
    _emit_phase(emitter, 'dev_spawn', 'started', '拉起 dev（electron-vite direct）',
                ['cmd=electron-vite'])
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
    _emit_phase(emitter, 'dev_spawn', 'ok', 'dev 已拉起 pid=%d' % dev.pid,
                ['state.dev.pid=%d' % dev.pid])

    _emit_phase(emitter, 'vite', 'started', '等待渲染层 dev server 端口 %s' % ports['vite'],
                ['port=%s' % ports['vite']])
    ok_vite = wait_port(ports['vite'], max(1, min(180, start_deadline - time.time())),
                        '渲染层 dev server', proc=dev)
    _emit_phase(emitter, 'vite', 'ok' if ok_vite else 'fail',
                'dev server %s' % ('就绪' if ok_vite else '未就绪/超时'),
                ['port=%s' % ports['vite']],
                error_code=None if ok_vite else 'vite_timeout')
    _emit_phase(emitter, 'api', 'started', '等待 API Server 实际口（runtime_ports 权威）',
                ['candidates=%s,%s' % (ports['api'], ports['api'] + 1)])
    actual_api = wait_api_ready(
        ports, max(1, min(180, start_deadline - time.time())), 'API Server',
        proc=dev, rp_path=rp_path)
    ok_api = actual_api is not None
    _emit_phase(emitter, 'api', 'ok' if ok_api else 'fail',
                'API Server 实际口=%s' % (actual_api if ok_api else '未就绪'),
                ['state.ports.api=%s' % actual_api],
                error_code=None if ok_api else 'api_timeout')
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
    _emit_phase(emitter, 'hsg', 'started', '托管 HSG 星轨（实际桥口 %s）' % actual_bridge_port,
                ['bridge_port=%s' % actual_bridge_port])
    state.update(phase='hsg')
    hsg_ctx = ensure_hsg_start(state, actual_bridge_port, tag)
    hsg_ctx['bridgePort'] = actual_bridge_port

    if kernel_backend == 'prokaryon' and ports['kernel'] is not None and kernel_info is not None:
        # F701：electron `buildRuntimePorts` 在 prokaryon（无 lease）下把 ports.kernel 写 null；
        # 本刷新合并写回实际新核口（只动 kernel/asOf；失败 WARN 不阻断），供冒烟叶/诊断面核对。
        refresh_runtime_ports_kernel(rp_path, ports['kernel'], log_fn=log)
        log(f'runtime_ports.ports.kernel 刷新为 {ports["kernel"]}（{rp_path}）')
        _emit_phase(emitter, 'runtime_ports', 'ok',
                    'runtime_ports.kernel 刷新为 %s' % ports['kernel'],
                    ['runtime_ports=%s' % rp_path])
    elif kernel_backend == 'prokaryon':
        log('runtime_ports.ports.kernel 不刷新：本实例核不可用（不写伪投影）', 'WARN')
        _emit_phase(emitter, 'runtime_ports', 'ok',
                    'runtime_ports 不刷新 kernel（本实例核不可用）',
                    ['runtime_ports=%s' % rp_path], degraded=True,
                    degraded_reasons=['kernel_unavailable'])
    else:
        _emit_phase(emitter, 'runtime_ports', 'ok', 'runtime_ports 已对齐',
                    ['runtime_ports=%s' % rp_path])

    # 2026-09-26 弹窗风暴修复附带（缺陷2：启动失败挂起无人知晓）——
    # dev 进程在端口等待期间已退出 = 启动失败实锤，立即报错退出（非零码），
    # 不再落入 dev.wait() 无限挂起（脱离终端启动时孤儿挂起曾致弹窗风暴持续数分钟无人察觉）。
    if dev.poll() is not None:
        log(f'dev 进程已退出（exit={dev.returncode}）——启动失败，见上方 [dev] 日志；终止桥接并退出', 'ERROR')
        state.fail(f'dev_bringup: dev exited during startup (exit={dev.returncode})')
        return 1

    # W76：产品栈默认拉起 CUI checkpoint producer（arm=F1-v2）。`--no-cui` 关闭；
    # `EUREKA_F1_DISABLE=1` 仍拉起但 producer 自降 S0（一键关，非静默）。桥已就绪即可消费 SSE。
    if not getattr(args, 'no_cui', False):
        try:
            cui_arm = (getattr(args, 'cui_arm', None) or CUI_DEFAULT_ARM)
            cui_arch = (getattr(args, 'cui_arch', None) or _resolve_cui_arch(env))
            cui_snapshot = getattr(args, 'cui_snapshot', None) or ''
            cui_data_dir = _resolve_cui_data_dir(env, tag, offset, isolation=isolation)
            env['EUREKA_CUI_DATA_DIR'] = cui_data_dir
            cui_log = os.path.join(instance_dir(tag), CUI_PRODUCER_LOG_NAME)
            try:
                cui_seed = int(os.environ.get('EUREKA_CUI_SEED', '0') or 0)
            except (TypeError, ValueError):
                cui_seed = 0
            cui_baseline = _resolve_cui_baseline_prefixes(env)
            cui_bridge_url = f'http://127.0.0.1:{actual_bridge_port}'
            if _cui_standalone_enabled():
                # 2026-12-04：共享守护（ward=producer 由守护拥有；dev cleanup 不杀 ward）。
                cui_stop_file = os.path.join(cui_data_dir, 'cui_ward.stop')
                res = ensure_cui_standalone(
                    env, cui_bridge_url, cui_data_dir, arm=cui_arm,
                    arch=cui_arch, snapshot=cui_snapshot,
                    stop_file=cui_stop_file, kernel_url=_aux_kernel_url(),
                    baseline_prefixes=cui_baseline, seed=cui_seed,
                    report=cui_producer_report_path(tag))
                launched = bool(res.get('launched'))
                state.update(cui={
                    'arm': cui_arm, 'arch': cui_arch, 'data_dir': cui_data_dir,
                    'log': cui_log, 'report': cui_producer_report_path(tag),
                    'baseline_prefixes': cui_baseline,
                    'disabled': os.environ.get('EUREKA_F1_DISABLE'),
                    'watchdog': False, 'ownedByGuardian': True,
                    'guardianPid': res.get('guardPid'),
                    'guardianLaunched': launched,
                    'guardianReason': res.get('reason'),
                    'guardianPath': res.get('guardPath'),
                })
                if launched or res.get('reason') in ('already_running',
                                                     'launch_in_progress'):
                    log(f'CUI producer：共享守护已就绪（launched={launched} '
                        f'reason={res.get("reason")} guardPid={res.get("guardPid")} '
                        f'bridge={actual_bridge_port} data={cui_data_dir}）')
                else:
                    state.warn(f'cui_standalone_not_launched: {res.get("reason")}')
                    log(f'CUI producer：共享守护未拉起（{res.get("reason")}）'
                        f'——WARN，dev 继续', 'WARN')
            else:
                def _spawn_producer_once():
                    return _spawn_cui_producer(
                        env, cui_bridge_url, cui_data_dir, cui_log,
                        arm=cui_arm, snapshot=cui_snapshot, seed=cui_seed,
                        baseline_prefixes=cui_baseline, f1_arch=cui_arch)

                cui_proc = _spawn_producer_once()
                RUNTIME['cui_producer'] = cui_proc
                # W100：有界重启看护——producer 退出（桥 flap/EOF/强杀/24h 墙）后按
                # 指数退避重启（1/2/4/8s，1h 内 ≤5 次），超限写 f1_producer_restart_exhausted
                # 后停止重试；重启前收割孤儿 B4 学习子进程。看护失败不阻断 dev。
                watchdog_ok = False
                try:
                    from 模块0_核适配层.u0_cui_producer_watchdog import (
                        ProducerWatchdog, append_alert)
                    cui_status = os.path.join(cui_data_dir, 'f1_status.json')
                    cui_events = os.path.join(cui_data_dir, 'f1_events.jsonl')
                    watchdog = ProducerWatchdog(
                        spawn_fn=_spawn_producer_once,
                        terminate_fn=lambda pid: _terminate_pid_tree(pid, 'CUI producer'),
                        reap_fn=_reap_orphan_producer_children,
                        status_path=cui_status,
                        alert_fn=(lambda kind, fields:
                                  append_alert(cui_events, kind, fields)),
                    )
                    watchdog.start_thread(cui_proc)
                    RUNTIME['cui_watchdog'] = watchdog
                    watchdog_ok = True
                    log('CUI producer 看护已启用（退避 1/2/4/8s，1h 上限 5 次）')
                except Exception as exc:  # noqa: BLE001 —— 看护失败不得阻断 dev
                    log(f'CUI producer 看护启用失败（WARN，producer 仍运行但无重启）：'
                        f'{type(exc).__name__}: {exc}', 'WARN')
                    state.warn(f'cui_watchdog_start_failed: {type(exc).__name__}: {exc}')
                state.update(cui={
                    'pid': cui_proc.pid, 'arm': cui_arm, 'arch': cui_arch,
                    'data_dir': cui_data_dir, 'log': cui_log,
                    'report': cui_producer_report_path(tag),
                    'baseline_prefixes': cui_baseline,
                    'disabled': os.environ.get('EUREKA_F1_DISABLE'),
                    'watchdog': watchdog_ok, 'ownedByGuardian': False,
                })
                log(f'CUI producer 已拉起（pid={cui_proc.pid} arm={cui_arm} arch={cui_arch} '
                    f'baseline={cui_baseline} bridge={actual_bridge_port} data={cui_data_dir}）')
        except Exception as exc:  # noqa: BLE001 —— producer 失败不得阻断 dev
            log(f'CUI producer 拉起失败（WARN，不阻断 dev）：{type(exc).__name__}: {exc}', 'WARN')
            state.warn(f'cui_producer_spawn_failed: {type(exc).__name__}: {exc}')
    else:
        log('CUI producer：--no-cui 已关闭（不拉起）', 'WARN')
        state.update(cui={'disabled': 'no-cui'})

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
    _emit_phase(emitter, 'hsg', 'skip' if hsg_status == 'disabled' else 'ok',
                'HSG status=%s' % hsg_status, ['state.hsg.status=%s' % hsg_status],
                error_code='hsg_disabled' if hsg_status == 'disabled' else None,
                degraded=(hsg_status in ('disabled', 'failed', 'unavailable')),
                degraded_reasons=(['hsg_disabled'] if hsg_status == 'disabled'
                                  else (['hsg_unavailable'] if hsg_status in ('failed', 'unavailable')
                                        else None)))
    if actual_api is None:
        actual_api = ports['api']
    state.update(ports={'vite': ports['vite'], 'cdp': ports['cdp'], 'api': actual_api,
                        'api1': ports['api'] + 1,
                        'kernel': ports['kernel'], 'bridge': actual_bridge_port})
    if not (ok_vite and ok_api and ok_bridge):
        state.fail('dev_bringup: core ports not ready (vite/api/bridge)')
        _emit_phase(emitter, 'ports_ready', 'fail',
                    '核心端口未全就绪 vite=%s api=%s bridge=%s'
                    % (ok_vite, ok_api, ok_bridge),
                    ['state.ports'], error_code='ports_not_ready')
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
    _emit_phase(emitter, 'ports_ready', 'ok',
                '三端口贯通 vite=%s api=%s bridge=%s' % (
                    ports['vite'], actual_api, actual_bridge_port),
                ['state.ports.vite=%s' % ports['vite'],
                 'state.ports.api=%s' % actual_api,
                 'state.bridge.port=%s' % actual_bridge_port],
                degraded=(ready_status == 'degraded'),
                degraded_reasons=(['provider_absent_by_opt_in']
                                  if provider_status == 'absent_by_opt_in' else None))

    # F11-C：双口径汇报——端口就绪之上再等「渲染层可交互」（真实首屏 shell），与人类体感对齐
    _renderer_ok = False
    if ok_vite:
        _emit_phase(emitter, 'renderer_interactive', 'started',
                    '等待渲染层真实首屏 shell 可交互', ['probe:first-screen'])
        # f43 S3：二选一等待——module-top(真实 shell 可交互) 或 renderer-interactive-blocked(阻塞)。
        # 每 0.5s 复查 blocked，避免被长任务阻塞时白等 180s。
        _renderer_deadline = time.time() + 180
        while time.time() < _renderer_deadline:
            if module_top.wait(timeout=0.5):
                break
            if renderer_interactive_blocked.is_set():
                break
        if module_top.is_set():
            _renderer_ok = True
            log('里程碑：渲染层真实首屏可交互（shell/navbar 已挂载且无长任务阻塞），dev 可开始活测')
        elif renderer_interactive_blocked.is_set():
            log('渲染层首屏不可交互（15s 内持续被长任务阻塞或 shell 未挂载）——fail-visible', 'ERROR')
            _emit_phase(emitter, 'renderer_interactive', 'fail',
                        'renderer_interactive_blocked（首屏未达真实可交互）',
                        ['probe:first-screen'],
                        error_code='renderer_interactive_blocked')
        else:
            log('渲染层首屏等待超时（180s）——渲染层未能完成首屏可交互', 'ERROR')
            _emit_phase(emitter, 'renderer_interactive', 'fail',
                        '渲染层首屏等待超时（180s）', ['probe:first-screen'],
                        error_code='renderer_interactive_timeout')
    else:
        _emit_phase(emitter, 'renderer_interactive', 'skip',
                    'vite 未就绪，跳过渲染层可交互等待', ['port=vite'],
                    error_code='vite_timeout', degraded=True,
                    degraded_reasons=['vite_timeout'])
    if _renderer_ok:
        _emit_phase(emitter, 'renderer_interactive', 'ok',
                    '渲染层真实首屏可交互', ['probe:first-screen'])
    # f43：run 收口 ok/degraded（必须晚于 renderer_interactive ok；ports_ready 不是关闭信号）。
    try:
        _run_degraded = (ready_status == 'degraded') or (not _renderer_ok)
        _run_reasons = []
        if not _renderer_ok:
            _run_reasons.append('renderer_interactive_not_ready')
        if provider_status == 'absent_by_opt_in':
            _run_reasons.append('provider_absent_by_opt_in')
        if hsg_status in ('disabled', 'failed', 'unavailable'):
            _run_reasons.append('hsg_disabled' if hsg_status == 'disabled' else 'hsg_unavailable')
        emitter.finish('ok',
                       '启动完成：端口就绪 + %s' % ('渲染层可交互' if _renderer_ok
                                                     else '渲染层未及可交互（降级）'),
                       ['state.status=%s' % ready_status],
                       degraded=_run_degraded,
                       degraded_reasons=(_run_reasons or None))
    except Exception:  # noqa: BLE001
        pass

    # 前台/child 长驻：等 dev 结束（KeyboardInterrupt 由 run_foreground 捕获后统一 finally 清理）。
    dev_rc = dev.wait()
    log(f'dev 已退出（exit={dev_rc}）——统一清理本实例自有子进程')
    if dev_rc not in (0, None):
        # S3：child 主体不得把「dev.wait() 返回」等同 ready；非 0 退出 = dev_bringup 失败。
        state.fail(f'dev_bringup: dev exited non-zero (exit={dev_rc})')
        return 1
    return 0


# f43 Track S：prebuilt 壳产物与 staleness 判定。
PREBUILT_REQUIRED_REL = (
    os.path.join('main', 'index.js'),
    os.path.join('preload', 'index.js'),
    os.path.join('renderer', 'index.html'),
)
PREBUILT_STALENESS_MODES = ('block', 'warn', 'off')
_PREBUILT_STALE_TOLERANCE_S = 2.0
# f43 chatbox 启动提速：构建需求不得落在首屏关键路径上。
# auto = stale 时先用现有产物启动、后台重建（默认）；block = 旧行为（stale 也阻塞重建）；
# off = 不重建（stale 直接启动，missing 报错）。
PREBUILT_BUILD_MODES = ('auto', 'block', 'off')
PREBUILT_BUILD_MARKER_NAME = '.eureka_prebuilt_build_in_progress'


def resolve_prebuilt_out_dir(offset):
    """镜像 `scripts/instanceBuildPlane.ts`：offset 0/缺省 → `out/`；offset N → `out-offset-N/`。"""
    try:
        off = int(offset or 0)
    except (TypeError, ValueError):
        off = 0
    if off:
        return os.path.join(CHERRY_DIR, 'out-offset-%d' % off)
    return os.path.join(CHERRY_DIR, 'out')


def resolve_prebuilt_staleness(env=None):
    """prebuilt 陈旧策略：`block`（默认，拒绝旧 UI）/ `warn`（大声告警后放行）/ `off`。"""
    env = os.environ if env is None else env
    raw = str(env.get('EUREKA_PREBUILT_STALENESS') or 'block').strip().lower()
    return raw if raw in PREBUILT_STALENESS_MODES else 'block'


def resolve_prebuilt_build_mode(env=None):
    """prebuilt 构建时机策略：`auto`（默认，stale 后台重建）/ `block`（旧行为）/ `off`（不重建）。"""
    env = os.environ if env is None else env
    raw = str(env.get('EUREKA_PREBUILT_BUILD_MODE') or 'auto').strip().lower()
    return raw if raw in PREBUILT_BUILD_MODES else 'auto'


def prebuilt_source_roots():
    """renderer/main/preload 构建输入（用于 staleness，覆盖构建实际依赖）。

    纳入 `src/`（renderer + main + preload）、`packages/shared`、`packages/mcp-trace`
    （存在时）与构建配置；此前只扫 `src/renderer` 会漏掉 main/preload 变更。
    """
    roots = [
        os.path.join(CHERRY_DIR, 'src'),  # 覆盖 src/renderer + src/main + src/preload
        os.path.join(CHERRY_DIR, 'electron.vite.config.ts'),
        os.path.join(CHERRY_DIR, 'package.json'),
        os.path.join(CHERRY_DIR, 'pnpm-lock.yaml'),
        os.path.join(CHERRY_DIR, 'tsconfig.json'),
        os.path.join(CHERRY_DIR, 'tsconfig.node.json'),
        os.path.join(CHERRY_DIR, 'tsconfig.web.json'),
    ]
    for shared in (
        os.path.join(CHERRY_DIR, 'packages', 'shared'),
        os.path.join(CHERRY_DIR, 'packages', 'mcp-trace'),
    ):
        if os.path.exists(shared):
            roots.append(shared)
    for alias in (
        os.path.join(ROOT, 'modules', '模块8_IDE协同面', 'dist'),
        os.path.join(ROOT, 'modules', '模块10_黑盒真相感知', 'dist'),
        os.path.join(ROOT, 'modules', '模块12_集群树可视化', 'src'),
        # GN2（2026-12-08）：同时纳入 hsg-ui 源（ui/react/src）与产物（ui/dist）；此前只扫
        # ui/dist → 改了 ui/react/src 但未重建库时不被判 stale。cherry/src 已覆盖 main/renderer/preload。
        os.path.join(ROOT, 'modules', '模块13_Homura-s-gun锚点契约', 'ui', 'react', 'src'),
        os.path.join(ROOT, 'modules', '模块13_Homura-s-gun锚点契约', 'ui', 'dist'),
        os.path.join(ROOT, 'modules', '模块15_音景资产', 'assets', 'audio'),
    ):
        if os.path.exists(alias):
            roots.append(alias)
    return [r for r in roots if os.path.exists(r)]


def _is_renderer_test_artifact(path):
    parts = path.replace('\\', '/').lower().split('/')
    if '__tests__' in parts or '__mocks__' in parts:
        return True
    name = parts[-1] if parts else ''
    return ('.test.' in name or '.spec.' in name or '.browser.' in name
            or '.bench.' in name or name.endswith('.snap'))


def _newest_renderer_source_mtime(roots):
    """扫描 renderer 输入的最新 mtime（排除 node_modules/.git/测试文件），返回 (mtime, path)。"""
    newest, newest_path = 0.0, None
    skip_dirs = {'node_modules', '.git', '__pycache__', '.vite', 'dist-electron'}
    for root in roots:
        if os.path.isfile(root):
            try:
                mt = os.path.getmtime(root)
            except OSError:
                continue
            if mt > newest:
                newest, newest_path = mt, root
            continue
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip_dirs]
            for name in filenames:
                fp = os.path.join(dirpath, name)
                # 传完整路径：仅传文件名会丢失 `__tests__` / `__mocks__` 目录段，
                # 使无 .test./.spec. 后缀的测试文件（如 *.browser.tsx）被误判为源 → 假 stale。
                if _is_renderer_test_artifact(fp):
                    continue
                try:
                    mt = os.path.getmtime(fp)
                except OSError:
                    continue
                if mt > newest:
                    newest, newest_path = mt, fp
    return newest, newest_path


def evaluate_prebuilt_bundle(out_dir, policy='block'):
    """判定 prebuilt 产物可用性 + 是否比 renderer 源旧（诚实，不拿旧 UI 冒充新 UI）。

    返回 dict：ok / status(fresh|stale|missing|off) / error_code / message / 各 mtime。
    `policy='off'` 只跳过「陈旧」判定，**仍**要求必需产物存在。
    """
    missing = []
    for rel in PREBUILT_REQUIRED_REL:
        if not os.path.isfile(os.path.join(out_dir, rel)):
            missing.append(rel.replace('\\', '/'))
    result = {'ok': False, 'status': 'missing', 'error_code': 'prebuilt_missing',
              'out_dir': out_dir, 'missing': missing,
              'renderer_out_mtime': None, 'source_mtime': None,
              'source_path': None, 'stale_by_s': None, 'message': ''}
    if missing:
        result['message'] = ('预构建产物缺失（%s）：请先构建 renderer/main/preload'
                             '（在 cherry-studio-v1.9 执行 electron-vite build，本波不自动构建）'
                             % ', '.join(missing))
        return result
    renderer_index = os.path.join(out_dir, 'renderer', 'index.html')
    try:
        result['renderer_out_mtime'] = os.path.getmtime(renderer_index)
    except OSError:
        result['renderer_out_mtime'] = None
    source_mtime, source_path = _newest_renderer_source_mtime(prebuilt_source_roots())
    result['source_mtime'] = source_mtime or None
    result['source_path'] = source_path
    if policy == 'off':
        result['error_code'] = None
        result.update(ok=True, status='off',
                      message='staleness 检查关闭（EUREKA_PREBUILT_STALENESS=off）')
        return result
    out_mtime = result['renderer_out_mtime'] or 0.0
    if source_mtime and out_mtime and source_mtime > out_mtime + _PREBUILT_STALE_TOLERANCE_S:
        stale_by = source_mtime - out_mtime
        result['stale_by_s'] = round(stale_by, 1)
        result['error_code'] = 'prebuilt_stale'
        if policy == 'warn':
            result.update(ok=True, status='stale',
                          message=('预构建 renderer 比源旧 %.1fs（source=%s，out/renderer=%s）；'
                                   '按 EUREKA_PREBUILT_STALENESS=warn 放行（旧 UI 风险自负）'
                                   % (stale_by, source_path, renderer_index)))
            return result
        result.update(ok=False, status='stale',
                      message=('预构建 renderer 比源旧 %.1fs（source=%s）；拒绝用旧 UI 冒充新 UI。'
                               '请先构建（electron-vite build，待 dev-307 结束后执行），或显式设 '
                               'EUREKA_PREBUILT_STALENESS=warn 仅做旧包冒烟'
                               % (stale_by, source_path)))
        return result
    result['error_code'] = None
    result.update(ok=True, status='fresh',
                  message='预构建产物存在且不旧于 renderer 源（source=%s）' % (source_path or '-'))
    return result


def _ensure_chatbox_hsg(state, tag, bridge_port):
    """chatbox 目标非阻塞托管 HSG 星轨（8779 serve.py）。

    f43 J1 保持：仅在 dispatch 到渲染层前触发 ensure，**绝不 join / 不阻塞**——有自有
    proc 时把 finalize_hsg 放到 daemon 线程后台等待就绪，`chatbox_ready` 判定不依赖 HSG。
    复用 ensure_hsg_start 既有语义（EUREKA_HSG_DISABLE 禁用 / 已健康 attach / 他实例
    占用不劫持）；任何异常只 WARN，绝不让 chatbox 启动失败。
    """
    try:
        ctx = ensure_hsg_start(state, bridge_port, tag)
    except Exception as exc:  # noqa: BLE001 —— HSG 托管失败不得阻断 chatbox
        msg = f'chatbox HSG 托管异常（WARN，不阻断 chatbox）：{type(exc).__name__}: {exc}'
        try:
            state.warn(msg)
        except Exception:  # noqa: BLE001
            pass
        log(msg, 'WARN')
        return None
    if not isinstance(ctx, dict) or (ctx.get('proc') is None
                                     and not ctx.get('ownedByGuardian')):
        # disabled / attached(纯attach) / failed / unavailable：无自有 proc 且无守护收口需要。
        return ctx
    try:
        ctx['bridgePort'] = bridge_port
        threading.Thread(
            target=finalize_hsg, args=(state, ctx),
            daemon=True, name='chatbox-hsg-finalize').start()
    except Exception as exc:  # noqa: BLE001 —— 线程/收口异常不得阻断 chatbox
        msg = f'chatbox HSG 后台收口异常（WARN，不阻断 chatbox）：{type(exc).__name__}: {exc}'
        try:
            state.warn(msg)
        except Exception:  # noqa: BLE001
            pass
        log(msg, 'WARN')
    return ctx


def _chatbox_kernel_port(env, ports=None, backend=None):
    env = env if isinstance(env, dict) else {}
    ports = ports if isinstance(ports, dict) else {}
    backend = str(backend or env.get('EUREKA_KERNEL_BACKEND')
                  or 'prokaryon').strip().lower()
    if backend == 'opencode':
        cand = (ports.get('kernel') or env.get('EUREKA_KERNEL_PORT') or 4096)
    else:
        cand = (ports.get('kernel') or env.get('EUREKA_PROKARYON_PORT')
                or PROKARYON_DEFAULT_PORT)
    try:
        return int(cand)
    except (TypeError, ValueError):
        return int(PROKARYON_DEFAULT_PORT if backend == 'prokaryon' else 4096)


def _chatbox_probe_kernel_present(env, ports=None, log_fn=None):
    """chatbox 形态外部托管核检测（只读；不启动/不重启核）。"""
    backend = str((env or {}).get('EUREKA_KERNEL_BACKEND') or 'prokaryon').strip().lower()
    port = _chatbox_kernel_port(env, ports, backend)
    try:
        guard = probe_kernel_guard(log_fn=None)
        if guard.get('present') and guard.get('alive'):
            return True
    except Exception:  # noqa: BLE001
        pass
    try:
        lease = _read_kernel_lease()
        if isinstance(lease, dict) and lease.get('state') == 'ready':
            pid = lease.get('pid', lease.get('kernelPid'))
            actual_port = lease.get('actualPort')
            if _pid_alive(pid) and (not actual_port
                                    or _kernel_port_alive(int(actual_port), timeout_s=1.0)):
                return True
    except Exception:  # noqa: BLE001
        pass
    try:
        return bool(port and _kernel_port_alive(port, timeout_s=1.0))
    except Exception:  # noqa: BLE001
        return False


def _chatbox_probe_f34_external(env, log_fn=None):
    """chatbox 形态外部 f34 守卫托管检测（读 pidfile + pid 存活；只读）。"""
    try:
        from 模块0_核适配层 import guardian_config as _gcfg
        paths = _gcfg.f34_paths(env if isinstance(env, dict) else {})
    except Exception:  # noqa: BLE001
        paths = {}
    pidfile = paths.get('pidfile') if isinstance(paths, dict) else None
    record = read_json_file(pidfile) if pidfile else None
    pid = record.get('pid') if isinstance(record, dict) else None
    try:
        alive = bool(pid and _pid_alive(pid))
    except Exception:  # noqa: BLE001
        alive = False
    return {'present': bool(record), 'alive': alive, 'pid': pid}


def _ensure_chatbox_guardian_coverage(state, env, ports, log_fn=None, *,
                                      probe_kernel_present_fn=None,
                                      probe_f34_external_fn=None,
                                      ensure_kernel_fn=None,
                                      ensure_f34_fn=None):
    """chatbox 形态看护覆盖：显式检测外部托管并 ensure 核/f34 守护，不静默空窗。

    - 核外部在线（guardian/lease/健康）→ ensure kernel guardian（ensure-only）+ f34；
    - 核未在线（lazy chatbox）→ 不 eager 拉起；覆盖块显式 `lazy_deferred` + WARN；
    - 既有外部 f34 守卫存活 → 记录 `external_managed`，不重复 ensure。
    返回 `{kernel: {...}, f34: {...}}` 并写 `state.guardian_coverage`。
    """
    env = env if isinstance(env, dict) else {}
    ports = ports if isinstance(ports, dict) else {}
    lf = log_fn or globals().get('log')
    backend = str(env.get('EUREKA_KERNEL_BACKEND') or 'prokaryon').strip().lower()
    kernel_port = _chatbox_kernel_port(env, ports, backend)
    kernel_probe = probe_kernel_present_fn or _chatbox_probe_kernel_present
    f34_probe = probe_f34_external_fn or _chatbox_probe_f34_external

    try:
        kernel_present = bool(kernel_probe(env, ports))
    except Exception:  # noqa: BLE001
        kernel_present = False

    coverage = {'kernel': {}, 'f34': {}}
    unmanaged_reasons = []

    if kernel_present:
        fn = ensure_kernel_fn or ensure_kernel_guardian
        try:
            kres = fn(env, backend, kernel_port, log_fn=lf) or {}
        except Exception as exc:  # noqa: BLE001
            kres = {'ok': False, 'reason': '%s: %s' % (type(exc).__name__, exc)}
        if kres.get('ok'):
            coverage['kernel'] = {
                'status': 'managed', 'managed': True,
                'guardPid': kres.get('guardPid'),
                'reason': kres.get('reason') or 'already_running',
                'externalHosting': True,
            }
        else:
            coverage['kernel'] = {
                'status': 'degraded', 'managed': False,
                'guardPid': kres.get('guardPid'),
                'reason': kres.get('reason') or 'ensure_failed',
                'externalHosting': True,
            }
            unmanaged_reasons.append('kernel:%s' % coverage['kernel']['reason'])
    else:
        coverage['kernel'] = {
            'status': 'lazy_deferred', 'managed': False,
            'externalHosting': False,
            'reason': 'kernel_not_present_lazy_chatbox',
        }
        unmanaged_reasons.append('kernel:lazy_deferred')

    # f34 覆盖：先看外部托管；外部核在线且无外部 f34 时 ensure-only。
    external_f34 = {}
    try:
        external_f34 = f34_probe(env) or {}
    except Exception:  # noqa: BLE001
        external_f34 = {}
    if external_f34.get('present') and external_f34.get('alive'):
        coverage['f34'] = {
            'status': 'external_managed', 'managed': True,
            'pid': external_f34.get('pid'),
            'reason': 'external_pidfile_alive',
        }
    elif kernel_present:
        f34_fn = ensure_f34_fn
        if f34_fn is None:
            def f34_fn(env_arg, *a, **k):
                args = argparse.Namespace(no_f34_guard=False, require_f34_guard=False)
                return _wire_hang_guard(
                    args, env_arg, kernel_port=kernel_port,
                    kernel_backend=backend, log_fn=lf)
        try:
            fres = f34_fn(env, kernel_port=kernel_port, kernel_backend=backend) or {}
        except Exception as exc:  # noqa: BLE001
            fres = {'ok': False, 'reason': '%s: %s' % (type(exc).__name__, exc)}
        if fres.get('ok'):
            coverage['f34'] = {
                'status': 'managed', 'managed': True,
                'guardPid': fres.get('guardPid'),
                'reason': fres.get('reason') or 'ensured',
            }
        else:
            coverage['f34'] = {
                'status': 'degraded', 'managed': False,
                'guardPid': fres.get('guardPid'),
                'reason': fres.get('reason') or 'ensure_failed',
            }
            unmanaged_reasons.append('f34:%s' % coverage['f34']['reason'])
    else:
        coverage['f34'] = {
            'status': 'lazy_deferred', 'managed': False,
            'reason': 'kernel_not_present_lazy_chatbox',
        }
        unmanaged_reasons.append('f34:lazy_deferred')

    try:
        state.update(guardian_coverage=coverage)
    except Exception:  # noqa: BLE001
        pass
    if unmanaged_reasons:
        msg = ('chatbox guardian_coverage_unmanaged: ' + ', '.join(unmanaged_reasons)
               + '（核未在线时 lazy 不拉起；外部托管请先起 kernel/f34 guardian）')
        if lf:
            try:
                lf(msg, 'WARN')
            except Exception:  # noqa: BLE001
                pass
        try:
            state.warn(msg)
        except Exception:  # noqa: BLE001
            pass
    return coverage


CHATBOX_BRIDGE_ENSURE_WAIT_S = 20.0


def _normalize_kernel_base(value):
    return str(value or '').strip().rstrip('/')


def _chatbox_bridge_degrade(state, reason, log_fn=None, detail=None):
    """chatbox 桥 standalone 失败降级：不设 external（保持旧行为）+ 显式登记警告。"""
    msg = f'chatbox 桥独立守护不可用，降级为旧行为（不设 EUREKA_BRIDGE_EXTERNAL）：{reason}'
    if detail:
        msg += f'（{detail}）'
    lf = log_fn or globals().get('log')
    if lf:
        try:
            lf(msg, 'WARN')
        except Exception:  # noqa: BLE001
            pass
    try:
        state.warn(f'bridge_standalone_unavailable: {reason}')
    except Exception:  # noqa: BLE001
        pass
    return {'ok': False, 'external': False, 'reason': reason}


def _ensure_chatbox_bridge_standalone(state, env, ports, log_fn=None,
                                      ensure_fn=None, expected_kernel_base=None,
                                      wait_health_s=None):
    """chatbox/lazy 形态：在 spawn electron 前 scoped ensure 桥独立守护（A′ 契约扩展）。

    - 仅 ensure **桥**（不 eager 起 kernel/HSG/CUI，保持 lazy）；
    - 成功且 `/healthz`/sidecar 的 `kernelBaseUrl` == 本栈期望核 → 注入
      `EUREKA_BRIDGE_EXTERNAL=1`（Cherry provider 只 attach、不双起）；
    - 失败 / 核不匹配 → WARN 降级：不设 external（保持旧行为）+ `state.warn`
      显式登记 `bridge_standalone_unavailable`；不劫持/不覆盖已有桥。
    - 空 env 夹具（既有 chatbox_hsg 单测传 env={}）→ 不触发任何拉起（行为零变化）。
    """
    env = env if isinstance(env, dict) else {}
    ports = ports if isinstance(ports, dict) else {}
    bridge_port = ports.get('bridge') or expected_bridge_port()
    sidecar_path = env.get('EUREKA_BRIDGE_SIDECAR_PATH') or ''
    if not env or (not sidecar_path and not env.get('EUREKA_KERNEL_BASE_URL')):
        return {'ok': False, 'external': False, 'reason': 'chatbox_env_not_ready'}
    if not sidecar_path:
        return _chatbox_bridge_degrade(state, 'sidecar_path_missing', log_fn=log_fn)
    expected = expected_kernel_base or env.get('EUREKA_KERNEL_BASE_URL')
    if not expected and env.get('EUREKA_KERNEL_PORT'):
        expected = 'http://127.0.0.1:%s' % env.get('EUREKA_KERNEL_PORT')
    if not expected and ports.get('kernel') is not None:
        expected = 'http://127.0.0.1:%s' % ports.get('kernel')
    expected_norm = _normalize_kernel_base(expected)
    if wait_health_s is None:
        wait_health_s = CHATBOX_BRIDGE_ENSURE_WAIT_S
    fn = ensure_fn or ensure_bridge_standalone
    try:
        result = fn(env, int(bridge_port), sidecar_path, log_fn=log_fn,
                    wait_health_s=float(wait_health_s))
    except Exception as exc:  # noqa: BLE001 —— 降级不阻断 chatbox
        reason = 'ensure_exception:%s:%s' % (type(exc).__name__, exc)
        return _chatbox_bridge_degrade(state, reason, log_fn=log_fn)
    result = result if isinstance(result, dict) else {}
    if not result.get('ok'):
        reason = str(result.get('reason') or 'ensure_failed')
        return _chatbox_bridge_degrade(state, reason, log_fn=log_fn)
    health = result.get('health') or {}
    if isinstance(health, dict) and isinstance(health.get('data'), dict):
        health = health['data']
    actual = health.get('kernelBaseUrl') if isinstance(health, dict) else ''
    if not actual:
        sc = read_bridge_sidecar(sidecar_path)
        if isinstance(sc, dict):
            actual = sc.get('kernelBaseUrl') or ''
    if not expected_norm or _normalize_kernel_base(actual) != expected_norm:
        msg = ('chatbox 桥目标核不匹配（kernelBaseUrl=%r，本栈期望 %r）——fail-loud 不劫持'
               % (actual, expected_norm))
        lf = log_fn or globals().get('log')
        if lf:
            try:
                lf(msg, 'ERROR')
            except Exception:  # noqa: BLE001
                pass
        try:
            state.warn('bridge_standalone_unavailable: bridge_kernel_mismatch')
        except Exception:  # noqa: BLE001
            pass
        return {'ok': False, 'external': False, 'reason': 'bridge_kernel_mismatch',
                'expectedKernelBaseUrl': expected_norm,
                'actualKernelBaseUrl': actual}
    env['EUREKA_BRIDGE_EXTERNAL'] = '1'
    lf = log_fn or globals().get('log')
    if lf:
        try:
            lf('chatbox 桥独立守护就绪（口 %s）——注入 EUREKA_BRIDGE_EXTERNAL=1'
               '（Cherry provider attach-only，不双起）' % bridge_port, 'INFO')
        except Exception:  # noqa: BLE001
            pass
    return {'ok': True, 'external': True, 'reason': 'healthy',
            'guardPid': result.get('guardPid'), 'health': health}


def _startup_chatbox(args, state, emitter, env, ports, tag, rp_path, provider_status,
                     renderer='dev'):
    """f43 P0：chatbox-only 启动——只起渲染层，不 eager 起 kernel/HSG/CUI。
    2026-12-15 G2：守护覆盖显式化——外部核/守护在线时 ensure 核守护+f34（ensure-only），
    核未在线时覆盖块显式 `lazy_deferred` + WARN（不留看护空窗/降级静默）；桥仍 ensure 独立守护。

    就绪判据（J1）：渲染层真实首屏可交互（honest first-screen probe：module-top），不要求
    kernel/bridge/HSG。写 `eureka-runtime-event/v0.1` 的 `chatbox_ready`（dev 侧观察者）。

    f43 Track S：`renderer='dev'`（默认）= electron-vite dev（HMR）；`'prebuilt'` =
    electron-vite preview --skipBuild 读已构建 out/（无 vite dev server；staleness 诚实门）。
    """
    renderer = str(renderer or 'dev').lower()
    if renderer not in RENDERER_MODES:
        renderer = 'dev'
    runtime = _make_runtime_writer(tag)
    runtime.start_run()
    # f43 robustness3：chatbox 目标本脚本不 eager 起核/桥，冷机需由 Cherry prewarm 冷启；
    # 仅透传 allowColdStart 开关（env 已存在则不覆盖）。默认 lazy/prewarm 仍由 bat/env 决定。
    env.setdefault('EUREKA_KERNEL_ALLOW_COLD_START', '1')
    env.setdefault('EUREKA_BRIDGE_ALLOW_COLD_START', '1')
    state.update(target='chatbox', phase='chatbox', renderer=renderer)
    # f43 J1 保持：HSG 托管在渲染层 dispatch 之前触发，但仅后台收口，绝不阻塞 chatbox_ready。
    # 2026-12-04 回归修复：chatbox 目标不启动 eureka 侧 HSG（曾导致 chatbox 拖慢/误入 eureka）；
    # HSG/CUI 统一由 eureka engage 时 EurekaAuxServices 拉起（EUREKA_TARGET=chatbox 不触发）。
    # chatbox 目标强制主进程 madoka 默认关闭；用户点击 eureka 时渲染层 override=true 仍可进入。
    env.setdefault('EUREKA_MADOKA_ENABLED', '0')
    _bridge_port = ports.get('bridge') or expected_bridge_port()
    # 2026-12-15 G2：chatbox 形态显式检测外部托管并 ensure 核/f34 守护（核未在线则
    # lazy_deferred + WARN，不留看护空窗/降级静默）；随后 ensure 独立桥守护。
    _coverage = _ensure_chatbox_guardian_coverage(state, env, ports, log_fn=log) or {}
    # 2026-12-15：chatbox/lazy 形态也 ensure 独立桥守护（仅桥；不 eager 起 kernel/HSG/CUI）。
    # 成功 → 注入 EUREKA_BRIDGE_EXTERNAL=1（Cherry provider attach-only）；失败 → WARN 降级不阻断。
    _bridge_ensure = _ensure_chatbox_bridge_standalone(state, env, ports, log_fn=log) or {}
    try:
        _coverage = dict(_coverage)
        _coverage['bridge'] = {
            'status': 'external_managed' if _bridge_ensure.get('external') else 'degraded',
            'managed': bool(_bridge_ensure.get('ok')),
            'external': bool(_bridge_ensure.get('external')),
            'reason': _bridge_ensure.get('reason'),
            'guardPid': _bridge_ensure.get('guardPid'),
        }
        state.update(guardian_coverage=_coverage)
    except Exception:  # noqa: BLE001
        pass
    if renderer == 'prebuilt':
        return _run_chatbox_prebuilt(args, state, emitter, env, ports, tag, runtime,
                                     provider_status)
    return _run_chatbox_dev(args, state, emitter, env, ports, tag, runtime,
                            provider_status)


def _run_chatbox_dev(args, state, emitter, env, ports, tag, runtime, provider_status,
                     degraded_reason=None, degrade_detail=None):
    """chatbox dev+HMR 渲染层启动（也可作为 prebuilt 构建失败后的降级路径）。"""
    state.update(renderer='dev')
    if degrade_detail:
        log(degrade_detail, 'WARN')
        try:
            state.warn(degrade_detail)
        except Exception:  # noqa: BLE001
            pass
    _emit_phase(emitter, 'dev_spawn', 'started',
                'chatbox：拉起 dev（electron-vite direct，无核/桥）', ['target=chatbox'])
    electron_vite = os.path.join(CHERRY_DIR, 'node_modules', 'electron-vite', 'bin',
                                 'electron-vite.js')
    dev_env = dict(env)
    dev_env['ELECTRON_NO_ATTACH_CONSOLE'] = '1'
    dev_env['EUREKA_TARGET'] = 'chatbox'
    # 降级路径必须强制 HMR：bat 可能把 EUREKA_RENDERER=prebuilt 留在进程 env 里。
    dev_env['EUREKA_RENDERER'] = 'dev'
    dev_env.setdefault(
        'EUREKA_RUNTIME_EVENT_DIR',
        os.environ.get('EUREKA_RUNTIME_EVENT_DIR')
        or os.path.join(RUNTIME_DIR, 'instances', tag, 'runtime'))
    dev_startup = None
    if os.name == 'nt':
        dev_startup = subprocess.STARTUPINFO()
        dev_startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        dev_startup.wShowWindow = 0
    dev = subprocess.Popen(
        [NODE, electron_vite, 'dev'], cwd=CHERRY_DIR, env=dev_env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=_NO_WINDOW, startupinfo=dev_startup)
    RUNTIME['dev'] = dev
    state.update(dev={'pid': dev.pid, 'owned': True},
                 ports={'vite': ports['vite'], 'cdp': ports['cdp']})
    threading.Thread(target=tee, args=(dev, 'dev'), daemon=True).start()
    _emit_phase(emitter, 'dev_spawn', 'ok', 'chatbox dev 已拉起 pid=%d' % dev.pid,
                ['state.dev.pid=%d' % dev.pid])
    _emit_phase(emitter, 'vite', 'started',
                'chatbox：等待渲染层 dev server %s' % ports['vite'],
                ['port=%s' % ports['vite']])
    start_deadline = time.time() + STARTUP_DEADLINE_S
    ok_vite = wait_port(ports['vite'], max(1, min(180, start_deadline - time.time())),
                        '渲染层 dev server', proc=dev)
    _emit_phase(emitter, 'vite', 'ok' if ok_vite else 'fail',
                'chatbox dev server %s' % ('就绪' if ok_vite else '未就绪/超时'),
                ['port=%s' % ports['vite']],
                error_code=None if ok_vite else 'vite_timeout')
    if not ok_vite:
        state.fail('chatbox_bringup: vite not ready')
        runtime.finish('fail', 'chatbox：vite 未就绪', ['port=vite'],
                       error_code='vite_timeout')
        return 1
    if dev.poll() is not None:
        log('chatbox：dev 进程已退出（exit=%s）' % dev.returncode, 'ERROR')
        state.fail('chatbox_bringup: dev exited (exit=%s)' % dev.returncode)
        runtime.finish('fail', 'chatbox：dev 已退出', ['state.dev'],
                       error_code='dev_exited')
        return 1

    state.update(status='starting', phase='chatbox_wait_first_screen')
    _emit_phase(emitter, 'renderer_interactive', 'started',
                'chatbox：等待渲染层真实首屏 shell 可交互', ['probe:first-screen'])
    # f43 P0b：CDP 旁路观测（默认开；EUREKA_FIRST_SCREEN_CDP=0 关闭）。与 stdout 先到先得。
    try:
        RUNTIME['first_screen_source'] = 'stdout'
    except Exception:
        pass
    if (os.environ.get('EUREKA_FIRST_SCREEN_CDP') or '1') != '0' and ports.get('cdp'):
        try:
            _cdp_deadline = time.time() + 180
            threading.Thread(
                target=_watch_first_screen_via_cdp,
                args=(ports['cdp'], module_top, renderer_interactive_blocked, _cdp_deadline, tag),
                daemon=True, name='f43-first-screen-cdp').start()
        except Exception:
            pass
    _deadline = time.time() + 180
    while time.time() < _deadline:
        if module_top.wait(timeout=0.5):
            break
        if renderer_interactive_blocked.is_set():
            break
    if module_top.is_set():
        _src = RUNTIME.get('first_screen_source', 'stdout') if isinstance(RUNTIME, dict) else 'stdout'
        _emit_phase(emitter, 'renderer_interactive', 'ok',
                    'chatbox 渲染层真实首屏可交互（source=%s）' % _src, ['probe:first-screen'])
        runtime.chatbox_ready(
            evidence_ref=['probe:first-screen', 'source=%s' % _src],
            detail='chatbox 首屏可交互（§4.2 honest first-screen probe；source=%s；target=chatbox）' % _src)
        ready_status = 'ready' if provider_status == 'present' else 'degraded'
        _run_status = 'degraded' if degraded_reason else ready_status
        state.update(status=_run_status, phase='chatbox_ready')
        _dev_reasons = []
        if provider_status == 'absent_by_opt_in':
            _dev_reasons.append('provider_absent_by_opt_in')
        if degraded_reason:
            _dev_reasons.append(degraded_reason)
        runtime.finish('ok', 'chatbox 就绪：首屏可交互（未起核/桥/HSG）',
                       ['state.phase=chatbox_ready'],
                       degraded=(ready_status == 'degraded' or bool(degraded_reason)),
                       degraded_reasons=(_dev_reasons or None))
        _emit_phase(emitter, 'ports_ready', 'skip',
                    'chatbox 目标：无核/桥/api 三端口就绪语义（J1）',
                    ['target=chatbox'], error_code='chatbox_no_ports',
                    degraded=True, degraded_reasons=['chatbox_mode'])
    elif renderer_interactive_blocked.is_set():
        state.fail('chatbox_bringup: renderer_interactive_blocked')
        _emit_phase(emitter, 'renderer_interactive', 'fail',
                    'chatbox 首屏不可交互（blocked）', ['probe:first-screen'],
                    error_code='renderer_interactive_blocked')
        runtime.finish('fail', 'chatbox 首屏不可交互', ['probe:first-screen'],
                       error_code='renderer_interactive_blocked')
        return 1
    else:
        state.fail('chatbox_bringup: renderer first-screen timeout')
        _emit_phase(emitter, 'renderer_interactive', 'fail',
                    'chatbox 首屏等待超时', ['probe:first-screen'],
                    error_code='renderer_interactive_timeout')
        runtime.finish('fail', 'chatbox 首屏等待超时', ['probe:first-screen'],
                       error_code='renderer_interactive_timeout')
        return 1
    dev_rc = dev.wait()
    log('chatbox dev 已退出（exit=%s）——统一清理本实例自有子进程' % dev_rc)
    return 0 if dev_rc in (0, None) else 1


PREBUILT_BUILD_TIMEOUT_S = 180
PREBUILT_BUILD_LOG_DIR = os.path.join(RUNTIME_DIR, 'logs', 'prebuilt')


def _prebuilt_auto_build_enabled(env=None):
    """`EUREKA_PREBUILT_AUTO_BUILD` 默认开；'0'/'false'/'off'/'no' 关闭。"""
    env = os.environ if env is None else env
    raw = str(env.get('EUREKA_PREBUILT_AUTO_BUILD') or '1').strip().lower()
    return raw not in ('0', 'false', 'off', 'no')


def _prebuilt_recovery_decision(check, auto_build_enabled, build_mode='auto'):
    """纯决策：产物可用性 + 构建时机策略 → 启动动作。

    返回：
    - `launch`：直接用现有产物启动（不构建）。
    - `build`：**启动前**阻塞同步构建（首次缺失 / auto+stale 方案A / block 旧行为 / 中断标记兜底）。
    - `launch_background_build`：**仅作历史兼容常量保留**——auto 模式不再产生它。
    - `error`：不可启动（缺产物且不允许构建等）。

    方案A（2026-12-09，人类裁决）：auto 模式下 `stale` 现走 `build`（同步，消除「旧产物在
    运行 + 后台重建清空 out/ 旧 hash chunk」竞态；此前后台构建会删掉正在运行的旧 chunk，
    触发 `failed to fetch dynamically imported module`）。`auto_build_enabled=False` 且
    stale 时仍只能 `launch`（不允许构建）。

    `EUREKA_PREBUILT_BUILD_MODE`：auto（默认）/ block（旧行为）/ off（不重建）；
    `EUREKA_PREBUILT_AUTO_BUILD=0` 仍可关闭一切自动/后台构建（兼容）。
    """
    status = check.get('status')
    if check.get('ok'):
        return 'launch'
    if build_mode == 'off':
        # 不重建：stale 仍可用旧产物启动；missing 等缺失不可启动。
        return 'launch' if status == 'stale' else 'error'
    if build_mode == 'block':
        if status in ('missing', 'stale') and auto_build_enabled:
            return 'build'
        return 'error'
    # auto：stale 走启动前同步构建（方案A），避免后台重建清空旧 chunk 的竞态。
    if status == 'stale':
        return 'build' if auto_build_enabled else 'launch'
    if status == 'missing':
        return 'build' if auto_build_enabled else 'error'
    return 'error'


def _prebuilt_build_command():
    """默认 `node electron-vite.js build`；测试可用 `EUREKA_PREBUILT_BUILD_CMD` 覆盖（shell 字符串）。"""
    override = os.environ.get('EUREKA_PREBUILT_BUILD_CMD')
    if override:
        return override
    return [NODE, os.path.join(CHERRY_DIR, 'node_modules', 'electron-vite', 'bin',
                               'electron-vite.js'), 'build']


def _run_prebuilt_build(out_dir, tag, emitter, policy='block'):
    """真实执行 prebuilt 构建（代码级 deadline ≤180s），返回并落盘真实退出码/耗时/日志。

    成功判据 = 未超时 + 退出码 0 + 重新 `evaluate_prebuilt_bundle` 为 ok（防 rc=0 但产物仍旧）。
    """
    started = time.time()
    try:
        timeout_s = int(os.environ.get('EUREKA_PREBUILT_BUILD_TIMEOUT_S') or PREBUILT_BUILD_TIMEOUT_S)
    except (TypeError, ValueError):
        timeout_s = PREBUILT_BUILD_TIMEOUT_S
    try:
        os.makedirs(PREBUILT_BUILD_LOG_DIR, exist_ok=True)
    except OSError:
        pass
    stamp = time.strftime('%Y%m%dT%H%M%S')
    log_path = os.path.join(PREBUILT_BUILD_LOG_DIR, 'prebuilt_build_%s_%s.log' % (tag, stamp))
    cmd = _prebuilt_build_command()
    use_shell = isinstance(cmd, str)
    _emit_phase(emitter, 'prebuilt_build', 'started',
                '正在准备预构建 UI（electron-vite build，deadline %ds）…' % timeout_s,
                ['renderer=prebuilt', 'out=%s' % out_dir, 'build_log=%s' % log_path])
    log('prebuilt 自动构建开始：cmd=%r（deadline %ds，日志 %s）' % (cmd, timeout_s, log_path))
    rc = None
    timed_out = False
    proc = None
    startupinfo = None
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0
    try:
        with open(log_path, 'w', encoding='utf-8', errors='replace') as logfh:
            proc = subprocess.Popen(
                cmd, cwd=CHERRY_DIR, env=dict(os.environ),
                stdout=logfh, stderr=subprocess.STDOUT, shell=use_shell,
                creationflags=_NO_WINDOW, startupinfo=startupinfo)
            deadline = time.time() + timeout_s
            while True:
                rc = proc.poll()
                if rc is not None:
                    break
                if time.time() >= deadline:
                    timed_out = True
                    break
                time.sleep(0.5)
            if timed_out:
                try:
                    proc.kill()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    rc = proc.wait(timeout=10)
                except Exception:  # noqa: BLE001
                    rc = None
    except Exception as exc:  # noqa: BLE001 —— 构建无法启动按失败降级，不假绿
        duration = time.time() - started
        _emit_phase(emitter, 'prebuilt_build', 'fail',
                    'prebuilt 构建无法启动：%s' % exc,
                    ['renderer=prebuilt', 'build_log=%s' % log_path],
                    error_code='prebuilt_build_failed', fatal=False,
                    degraded=True, degraded_reasons=['prebuilt_build_failed'])
        log('prebuilt 构建无法启动：%s' % exc, 'ERROR')
        return {'ok': False, 'rc': None, 'timed_out': False,
                'duration_s': round(duration, 1), 'log_path': log_path,
                'error_code': 'prebuilt_build_failed', 'error': str(exc)}
    duration = time.time() - started
    post = evaluate_prebuilt_bundle(out_dir, policy)
    ok = (not timed_out) and rc == 0 and bool(post.get('ok'))
    if ok:
        _emit_phase(emitter, 'prebuilt_build', 'ok',
                    '预构建 UI 已就绪（耗时 %.1fs，exit=0）' % duration,
                    ['renderer=prebuilt', 'out=%s' % out_dir, 'build_log=%s' % log_path,
                     'duration_s=%.1f' % duration])
        log('prebuilt 自动构建成功：%.1fs（exit=0）；out 重新判定=%s'
            % (duration, post.get('status')))
        return {'ok': True, 'rc': rc, 'timed_out': False,
                'duration_s': round(duration, 1), 'log_path': log_path,
                'error_code': None, 'error': None}
    if timed_out:
        reason = 'timeout>%ds' % timeout_s
        code = 'prebuilt_build_timeout'
    elif rc == 0 and not post.get('ok'):
        reason = 'built_but_%s' % post.get('status')
        code = 'prebuilt_build_failed'
    else:
        reason = 'exit_%s' % rc
        code = 'prebuilt_build_failed'
    _emit_phase(emitter, 'prebuilt_build', 'fail',
                'prebuilt 构建失败（%s，耗时 %.1fs）' % (reason, duration),
                ['renderer=prebuilt', 'build_log=%s' % log_path,
                 'exit=%s' % rc, 'duration_s=%.1f' % duration],
                error_code=code, fatal=False, degraded=True, degraded_reasons=[code])
    log('prebuilt 自动构建失败：%s（耗时 %.1fs，exit=%s，日志 %s）'
        % (reason, duration, rc, log_path), 'ERROR')
    return {'ok': False, 'rc': rc, 'timed_out': timed_out,
            'duration_s': round(duration, 1), 'log_path': log_path,
            'error_code': code, 'error': reason}


def _prebuilt_build_marker_path(out_dir):
    return os.path.join(out_dir, PREBUILT_BUILD_MARKER_NAME)


def prebuilt_background_build_interrupted(out_dir):
    """上次后台重建是否未正常收尾（中断标记残留 → 产物可能半成品，需重建）。"""
    try:
        return os.path.isfile(_prebuilt_build_marker_path(out_dir))
    except OSError:
        return False


def _clear_prebuilt_build_marker(out_dir):
    try:
        os.remove(_prebuilt_build_marker_path(out_dir))
    except OSError:
        pass


def _run_prebuilt_background_build(out_dir, tag, policy='block'):
    """daemon 后台重建：不阻塞本次 chatbox 首屏，产物供**下次**启动使用。

    稳定性取舍：调用方在首屏 ready 后才拉起本线程，避免构建清空 `out/` 时 Electron 仍在加载。
    中断标记：构建前写入、**仅成功时**删除——进程在构建中被杀/构建失败留下标记，
    下次启动识别为 `missing` 并强制重建，防止写了一半的产物被误判 fresh 冒充可用 UI。
    daemon 线程、`_run_prebuilt_build` 内建代码级 deadline ≤180s、无窗；日志落
    `runtime/logs/prebuilt/`。emitter 传 None——不向启动阶段气泡追加 ready 后事件。
    """
    marker = _prebuilt_build_marker_path(out_dir)
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(marker, 'w', encoding='utf-8') as fh:
            fh.write('%s %s' % (os.getpid(), time.time()))
    except OSError:
        pass
    ok = False
    try:
        result = _run_prebuilt_build(out_dir, '%s-bg' % tag, None, policy)
        ok = bool(result.get('ok'))
    except Exception as exc:  # noqa: BLE001 —— 后台构建异常不得影响当前 chatbox
        result = {'ok': False, 'duration_s': None,
                  'error_code': 'prebuilt_background_build_exception',
                  'error': '%s: %s' % (type(exc).__name__, exc)}
    finally:
        if ok:
            _clear_prebuilt_build_marker(out_dir)
    if ok:
        log('prebuilt 后台重建完成（供下次启动；本次 chatbox 不受影响）：%.1fs'
            % (result.get('duration_s') or 0.0))
    else:
        log('prebuilt 后台重建失败（本次 chatbox 不受影响；下次启动按策略重建）：%s'
            % (result.get('error') or result.get('error_code')), 'WARN')
    return result


def _run_chatbox_prebuilt(args, state, emitter, env, ports, tag, runtime, provider_status):
    """f43 Track S：chatbox 预构建壳——`electron-vite preview --skipBuild` 读已构建 out/。

    - 无 vite dev server；就绪仍以真实首屏探针（stdout / CDP file:// 旁路）为准，写
      `runtime.chatbox_ready`，不以窗口出现/动画完成冒充 ready。
    - staleness 诚实：产物缺失或比 renderer 源旧默认拒绝（旧 UI 不得冒充新 UI）。
    """
    policy = resolve_prebuilt_staleness(os.environ)
    build_mode = resolve_prebuilt_build_mode(os.environ)
    out_dir = resolve_prebuilt_out_dir(_rp.offset())
    # 上次后台重建未正常收尾（进程被杀/构建失败留下半成品）→ 视作 missing 强制重建，
    # 防止写了一半的产物被误判 fresh 冒充可用 UI。检测到即清标记，避免反复阻塞。
    interrupted = prebuilt_background_build_interrupted(out_dir)
    if interrupted:
        _clear_prebuilt_build_marker(out_dir)
    check = evaluate_prebuilt_bundle(out_dir, policy)
    if interrupted and not check.get('ok'):
        check = dict(check, ok=False, status='missing',
                     error_code='prebuilt_build_interrupted',
                     message=('上次后台构建未正常收尾（中断标记残留），产物可能不完整；'
                              '本次强制重建以保证可用 UI'))
        log('prebuilt 检测到上次后台构建中断标记：按 missing 处理并重建', 'WARN')
    auto_build = _prebuilt_auto_build_enabled(os.environ)
    decision = _prebuilt_recovery_decision(check, auto_build, build_mode)
    background_build = decision == 'launch_background_build'
    if decision == 'build':
        log('prebuilt 产物不可用/过期（status=%s）：阻塞构建（build_mode=%s, auto_build=%s）'
            % (check.get('status'), build_mode, '1' if auto_build else '0'), 'WARN')
        log('prebuilt 构建前判定：%s' % check.get('message'))
        build = _run_prebuilt_build(out_dir, tag, emitter, policy)
        check = evaluate_prebuilt_bundle(out_dir, policy)
        if not (build.get('ok') and check.get('ok')):
            reason = build.get('error_code') or 'prebuilt_build_failed'
            degrade_detail = ('prebuilt 构建失败，已降级 dev（较慢）：%s；构建日志 %s'
                              % (build.get('error'), build.get('log_path')))
            return _run_chatbox_dev(args, state, emitter, env, ports, tag, runtime,
                                    provider_status, degraded_reason=reason,
                                    degrade_detail=degrade_detail)
    elif decision == 'error':
        detail = check['message']
        if not auto_build:
            detail += ('；可设 EUREKA_PREBUILT_AUTO_BUILD=1 允许自动构建，或在 '
                       'cherry-studio-v1.9 执行 '
                       '`node node_modules/electron-vite/bin/electron-vite.js build`')
        elif build_mode == 'off':
            detail += ('；EUREKA_PREBUILT_BUILD_MODE=off 不重建；可设 =auto/block 允许启动时构建，或在 '
                       'cherry-studio-v1.9 执行 '
                       '`node node_modules/electron-vite/bin/electron-vite.js build`')
        log('prebuilt 不可用：%s' % detail, 'ERROR')
        state.fail('prebuilt_unavailable: %s' % detail)
        _emit_phase(emitter, 'dev_spawn', 'fail', detail,
                    ['out_dir=%s' % out_dir], error_code=check['error_code'])
        _emit_phase(emitter, 'vite', 'skip', 'prebuilt：无 vite dev server',
                    ['renderer=prebuilt'])
        runtime.finish('fail', detail, ['prebuilt_bundle'], error_code=check['error_code'])
        return 1
    if background_build:
        # 方案A（2026-12-09）：auto 模式 stale 已改为启动前同步构建，此分支不再产生
        # （launch_background_build 仅作兼容常量保留）。保留结构以防外部直调。
        log('prebuilt 产物陈旧（status=%s）：已用现有产物启动，后台重建中'
            '（兼容保留；方案A：stale 已改为启动前同步构建）' % check.get('status'), 'WARN')
        try:
            state.warn('prebuilt_stale_background_build: %s' % check.get('message'))
        except Exception:  # noqa: BLE001
            pass
    elif check.get('status') == 'stale':
        log('prebuilt 陈旧告警：%s' % check['message'], 'WARN')
        state.warn('prebuilt_stale: %s' % check['message'])
    log('prebuilt 检查通过：%s（out=%s, source=%s）'
        % (check['status'], out_dir, check.get('source_path')))
    _emit_phase(emitter, 'dev_spawn', 'started',
                'chatbox：预构建壳（electron-vite preview --skipBuild）',
                ['renderer=prebuilt', 'out=%s' % out_dir])

    electron_vite = os.path.join(CHERRY_DIR, 'node_modules', 'electron-vite', 'bin',
                                 'electron-vite.js')
    dev_env = dict(env)
    dev_env['ELECTRON_NO_ATTACH_CONSOLE'] = '1'
    dev_env['EUREKA_TARGET'] = 'chatbox'
    dev_env['EUREKA_RENDERER'] = 'prebuilt'
    # f43 P3：spawn 前快照 app 日志末尾，供第二观测源只读新增字节（防旧日志冒充）。
    _app_log_dirs = app_log_dirs(os.environ)
    _app_log_offsets = snapshot_app_log_offsets(_app_log_dirs)
    _app_log_launch_epoch = time.time()
    _app_log_deadline = _app_log_launch_epoch + 180
    dev_env.setdefault(
        'EUREKA_RUNTIME_EVENT_DIR',
        os.environ.get('EUREKA_RUNTIME_EVENT_DIR')
        or os.path.join(RUNTIME_DIR, 'instances', tag, 'runtime'))
    dev_startup = None
    if os.name == 'nt':
        dev_startup = subprocess.STARTUPINFO()
        dev_startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        dev_startup.wShowWindow = 0
    dev = subprocess.Popen(
        [NODE, electron_vite, 'preview', '--skipBuild'], cwd=CHERRY_DIR, env=dev_env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=_NO_WINDOW, startupinfo=dev_startup)
    RUNTIME['dev'] = dev
    state.update(dev={'pid': dev.pid, 'owned': True},
                 ports={'cdp': ports['cdp'], 'api': ports['api']})
    threading.Thread(target=tee, args=(dev, 'dev'), daemon=True).start()
    _emit_phase(emitter, 'dev_spawn', 'ok', 'chatbox prebuilt 已拉起 pid=%d' % dev.pid,
                ['state.dev.pid=%d' % dev.pid])
    _emit_phase(emitter, 'vite', 'skip',
                'prebuilt：无 vite dev server；直接加载 out/renderer/index.html',
                ['renderer=prebuilt'])

    state.update(status='starting', phase='chatbox_wait_first_screen')
    _emit_phase(emitter, 'renderer_interactive', 'started',
                'chatbox：等待预构建渲染层真实首屏可交互',
                ['probe:first-screen', 'renderer=prebuilt'])
    try:
        RUNTIME['first_screen_source'] = 'stdout'
    except Exception:  # noqa: BLE001
        pass
    if (os.environ.get('EUREKA_FIRST_SCREEN_CDP') or '1') != '0' and ports.get('cdp'):
        try:
            _cdp_deadline = time.time() + 180
            threading.Thread(
                target=_watch_first_screen_via_cdp,
                args=(ports['cdp'], module_top, renderer_interactive_blocked,
                      _cdp_deadline, tag),
                kwargs={'allow_file': True},
                daemon=True, name='f43-first-screen-cdp').start()
        except Exception:  # noqa: BLE001
            pass
    # f43 P3：第三观测源——app 日志 strict 首屏门（prebuilt 下 stdout/CDP 被 dev 门控切断）。
    # 与另两源先到先得；失败/缺失 → 不置位（超时即诚实失败，不假绿）。
    try:
        threading.Thread(
            target=_watch_first_screen_via_app_log,
            args=(_app_log_dirs, _app_log_offsets, _app_log_launch_epoch,
                  module_top, renderer_interactive_blocked, _app_log_deadline, tag),
            daemon=True, name='f43-first-screen-applog').start()
    except Exception:  # noqa: BLE001
        pass
    _deadline = time.time() + 180
    _early_exit = None
    while time.time() < _deadline:
        if module_top.wait(timeout=0.5):
            break
        if renderer_interactive_blocked.is_set():
            break
        if dev.poll() is not None:
            _early_exit = dev.returncode
            break
    if _early_exit is not None and not module_top.is_set():
        log('chatbox prebuilt：preview 进程已退出（exit=%s）' % _early_exit, 'ERROR')
        state.fail('chatbox_bringup: preview exited (exit=%s)' % _early_exit)
        _emit_phase(emitter, 'renderer_interactive', 'fail',
                    'chatbox prebuilt 进程提前退出', ['state.dev'],
                    error_code='dev_exited')
        runtime.finish('fail', 'chatbox：prebuilt 进程已退出', ['state.dev'],
                       error_code='dev_exited')
        return 1
    if module_top.is_set():
        _src = RUNTIME.get('first_screen_source', 'stdout') if isinstance(RUNTIME, dict) else 'stdout'
        _emit_phase(emitter, 'renderer_interactive', 'ok',
                    'chatbox 预构建渲染层真实首屏可交互（source=%s）' % _src,
                    ['probe:first-screen', 'renderer=prebuilt'])
        runtime.chatbox_ready(
            evidence_ref=['probe:first-screen', 'renderer=prebuilt', 'source=%s' % _src],
            detail='chatbox 首屏可交互（§4.2 honest first-screen probe；renderer=prebuilt；'
                   'source=%s；target=chatbox）' % _src)
        ready_status = 'ready' if provider_status == 'present' else 'degraded'
        state.update(status=ready_status, phase='chatbox_ready')
        runtime.finish('ok', 'chatbox 就绪：预构建首屏可交互（未起核/桥/HSG）',
                       ['state.phase=chatbox_ready'],
                       degraded=(ready_status == 'degraded'),
                       degraded_reasons=(['provider_absent_by_opt_in']
                                         if provider_status == 'absent_by_opt_in' else None))
        _emit_phase(emitter, 'ports_ready', 'skip',
                    'chatbox 目标：无核/桥/api 三端口就绪语义（J1；prebuilt 无 vite）',
                    ['target=chatbox', 'renderer=prebuilt'], error_code='chatbox_no_ports',
                    degraded=True, degraded_reasons=['chatbox_mode'])
        # chatbox 启动提速：stale 时首屏已就绪，才后台重建（避免构建清空 out/ 时仍在加载）。
        # 「下次启动使用」——本次 chatbox_ready 不等待构建；daemon 线程，进程退出即终止。
        if background_build:
            try:
                threading.Thread(
                    target=_run_prebuilt_background_build,
                    args=(out_dir, tag, policy),
                    daemon=True, name='prebuilt-bg-build').start()
                log('prebuilt 后台重建已拉起（daemon，不阻塞本次 chatbox_ready）')
            except Exception as exc:  # noqa: BLE001 —— 后台线程拉起失败不影响本次启动
                log('prebuilt 后台重建线程拉起失败（WARN，不影响本次 chatbox）：%s' % exc, 'WARN')
    elif renderer_interactive_blocked.is_set():
        state.fail('chatbox_bringup: renderer_interactive_blocked')
        _emit_phase(emitter, 'renderer_interactive', 'fail',
                    'chatbox 首屏不可交互（blocked）', ['probe:first-screen'],
                    error_code='renderer_interactive_blocked')
        runtime.finish('fail', 'chatbox 首屏不可交互', ['probe:first-screen'],
                       error_code='renderer_interactive_blocked')
        return 1
    else:
        state.fail('chatbox_bringup: renderer first-screen timeout')
        _emit_phase(emitter, 'renderer_interactive', 'fail',
                    'chatbox 首屏等待超时', ['probe:first-screen'],
                    error_code='renderer_interactive_timeout')
        runtime.finish('fail', 'chatbox 首屏等待超时', ['probe:first-screen'],
                       error_code='renderer_interactive_timeout')
        return 1
    dev_rc = dev.wait()
    log('chatbox prebuilt 已退出（exit=%s）——统一清理本实例自有子进程' % dev_rc)
    return 0 if dev_rc in (0, None) else 1


if __name__ == '__main__':
    sys.exit(main())
