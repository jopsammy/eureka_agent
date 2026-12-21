# -*- coding: utf-8 -*-
"""Eureka Agent 一键启动（F6，2026-09-20）：dev + U0 桥接 + 端口健康检查合并为一个入口。

用法：
    python start_dev.py                 # 启动（若本实例端口被占会先清场再起）
    python start_dev.py --no-kill       # 不清场，仅在端口空闲时启动
    python start_dev.py --scope=all     # 清场范围扩至全局（node/electron/opencode 残留）
    python start_dev.py --self-iteration # 「自迭代模式」：完整两套（端口/数据落点整体偏移，避开正常实例）

E59（F14d/SB8·L1，2026-10-02）：端口与数据落点由端口谱
（cherry-studio-v1.9/src/main/apiServer/port_spectrum.json）统一解析，注入子进程 env；
清场收窄为**本实例端口**（默认），不再全局 `taskkill /IM` 误杀另一套实例。

防自杀红线（2026-10-05，F19 三起「命令自杀」事故，人类指令修复）：
- 本脚本**永不清场核口（4096）**——核由人类经 Cherry GUI/手动拉起（STARTUP.md §一），
  杀核 = 断共享核上全部会话/连接（含 agent 宿主/客户端），实证三起彻底卡死。
- `--scope=all` **永不按名杀 opencode.exe**（agent 宿主进程族）。
- tee 日志线程编码安全（stdout utf-8/replace + 单行容错），防 GBK 崩溃断流卡死。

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
import time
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
from lib import runtime_ports as _rp  # noqa: E402

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'

T0 = time.time()


def log(msg, level='INFO'):
    elapsed = time.time() - T0
    line = f"{datetime.datetime.now():%H:%M:%S} [{level}] (+{elapsed:6.1f}s) {msg}"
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


def cleanup(ports, scope='instance'):
    """按**本实例端口**清场（E59：默认不再全局 /IM 误杀另一套）；scope=all 保留旧全局行为。"""
    for p in ports:
        kill_port_tree(p)
    if scope == 'all':
        # 兼容旧行为（STARTUP.md §三 第 2 步）：清 node/electron 残留。
        # 2026-10-05 防自杀修复②：永久剔除 opencode.exe——按名杀 opencode = 杀 agent
        # 宿主进程族（F19 三起「命令自杀」事故根因之一，人类指令修复）。
        for image in ('node.exe', 'electron.exe'):
            subprocess.run(['taskkill', '/F', '/IM', image],
                           capture_output=True, creationflags=_NO_WINDOW)
        log('scope=all：按名清场 node.exe/electron.exe；opencode.exe 已永久剔除（防杀 agent 宿主）')
    time.sleep(1)


def wait_port(port, timeout_s, label):
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        if port_owner(port):
            log(f'{label} 就绪（端口 {port} LISTENING）')
            return True
        time.sleep(0.5)
    log(f'{label} 等待超时（{timeout_s}s，端口 {port} 未监听）', 'ERROR')
    return False


def wait_port_any(ports, timeout_s, label):
    """API Server 端口动态化等待——候选口随端口谱（配置口被占自动顺延 +1）。"""
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        for p in ports:
            if port_owner(p):
                others = [x for x in ports if x != p]
                log(f'{label} 就绪（实际端口 {p} LISTENING；候选 {ports}——'
                    f'真实口以 runtime_ports.json / 日志 started 行为准，其余候选 {others} 非预期监听属另一进程）')
                return True
        time.sleep(0.5)
    log(f'{label} 等待超时（{timeout_s}s，候选端口 {ports} 均未监听）', 'ERROR')
    return False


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
    """PID 存活判定（psutil 缺失/异常 = 不可判定 → 不采用 lease）。"""
    try:
        import psutil
        return bool(psutil.pid_exists(int(pid)))
    except Exception:  # noqa: BLE001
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


def probe_shared_bridge(expected_port, sidecar_path):
    """共享模式桥探测（E4）：返回 (attach_sidecar|None, fail_loud: bool)。

    - 期望口有**健康桥**（/healthz 200）→ attach（复用；sidecar 就绪则取其归属，否则记期望口）。
    - 期望口被占但**非健康桥** → fail-loud（不劫持/不复用/不各自起桥）。
    - 期望口空闲 → (None, False)（本实例起桥）。

    F21 R9-3：探测超时放宽（端口 2.0s / health 5.0s）——过载下 0.3s/3s 假阴性会把
    新实例误判为「口空闲」或 fail-loud（16:33 同源；实测过载 645~2406ms）。
    """
    if not port_listening(expected_port, timeout_s=2.0):
        return None, False
    if not bridge_health_ok(expected_port, timeout_s=5.0):
        return None, True
    sc = read_bridge_sidecar(sidecar_path)
    if not sc or sc.get('bridgePort') != expected_port:
        sc = {'bridgePort': expected_port, 'pid': None, 'attached': True}
    return sc, False


import threading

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


def build_instance_env(self_iteration):
    """E59：按端口谱解析本实例端口/落点并构造注入 env。

    - 整体偏移：--self-iteration → +20000（避开任何正常实例）；否则 env EUREKA_SPECTRUM_OFFSET。
    - 桥口（U-4）：普通多开（shared，`resolve_bridge_mode`）→ **钉 base（不随 offset）**，共享桥；
      自迭代（self-iteration）→ base + offset（完整两套、独占，不变）。
    - 数据落点：偏移≠0 或自迭代时，账本/日志/userData 等重定向到独立目录；**核数据（XDG 四根）按
      模式条件化**——仅自迭代注入 `XDG_DATA_HOME`/`XDG_CACHE_HOME`/`XDG_CONFIG_HOME`/`XDG_STATE_HOME`
      独占核数据/cache/config/state 根（含 flock 命名空间），shared 模式共用全局根（U-4b 乙+ 批2 + 批4）。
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
        ports['kernel'], kernel_src = resolve_live_shared_kernel_port(log_fn=log)
        env['EUREKA_KERNEL_PORT_SOURCE'] = kernel_src  # 观测面：值域 = lease/canonical/absent
        kernel_injected = ports['kernel'] is not None
    env['EUREKA_VITE_PORT'] = str(ports['vite'])
    env['EUREKA_CDP_PORT'] = str(ports['cdp'])
    env['EUREKA_API_PORT'] = str(ports['api'])
    if kernel_injected and ports['kernel'] is not None:
        env['EUREKA_KERNEL_PORT'] = str(ports['kernel'])
        env['EUREKA_KERNEL_BASE_URL'] = f"http://127.0.0.1:{ports['kernel']}"
    else:
        # D15：解析不确定 ⇒ 不注入（并剔除继承的陈旧值，防旧口被当作权威）。
        env.pop('EUREKA_KERNEL_PORT', None)
        env.pop('EUREKA_KERNEL_BASE_URL', None)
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
        # agent='eureka' 的 prompt 静默被吞 ⇒ SI 回合必败的直接根因之一。shared 分支保持
        # 现状（共享核读全局 config，由 baseline sync 承载）。
        if self_iteration:
            env['EUREKA_KERNEL_CONFIG_PATH'] = os.path.join(
                base_dir, 'opencode-config', 'opencode', 'opencode.json')
        else:
            env['EUREKA_KERNEL_CONFIG_PATH'] = os.path.join(base_dir, 'opencode.json')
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


def main():
    global LOG_FILE
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-kill', action='store_true', help='不清场（端口被占则报错退出）')
    parser.add_argument('--scope', choices=['instance', 'all'], default='instance',
                        help='清场范围：instance（默认，仅本实例端口）/ all（含全局 /IM）')
    parser.add_argument('--self-iteration', action='store_true',
                        help='「自迭代模式」：完整两套（端口/数据落点整体偏移，避开正常实例）')
    args = parser.parse_args()

    # M2（2026-10-08，F21 M1 A-2）：SI 判定统一入口——flag 或 env（EUREKA_SELF_ITERATION=1）
    # 任一命中即完整 SI 路径（防 env-only 混合态：桥/核 attach 共享 + XDG 不注入）。
    self_iteration = resolve_self_iteration(args.self_iteration)

    # E59：先解析实例 env（含日志标签），再导入 bridge_guardian（其在 import 期读 env 落点）。
    env, ports, tag, offset, rp_path = build_instance_env(self_iteration)
    os.environ.update(env)
    if tag != 'dev-default':
        LOG_FILE = os.path.join(ROOT, 'test_reports', f'start_dev_{tag}.log')
    if not os.environ.get('EUREKA_BRIDGE_LOG_DIR'):
        env.setdefault('EUREKA_BRIDGE_LOG_DIR', os.path.join(MODULES_DIR, '模块0_核适配层', 'data', 'logs'))

    import bridge_guardian  # E17/T9-H：桥守护（须在 env 就绪后导入，落点随 env）

    log('=== Eureka Agent 一键启动 ===')
    if self_iteration:
        log(f'自迭代模式：offset=+{offset} tag={tag}；完整两套（端口/数据落点避让正常实例）')
    log(f'端口谱：vite={ports["vite"]} cdp={ports["cdp"]} api={ports["api"]} '
        f'kernel={ports["kernel"]} bridge={ports["bridge"]}；runtime_ports={rp_path}')
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    bridge_mode = resolve_bridge_mode(self_iteration)
    sidecar_path = env['EUREKA_BRIDGE_SIDECAR_PATH']
    attach_bridge = None
    supervisor = None
    if bridge_mode == 'shared':
        # U-4（人类 2026-10-02）：普通多开 = 共享核/桥——检测已健康桥 → attach 复用；
        # 期望口被占但非健康桥 → fail-loud（不劫持、不复用、不各自起桥）。
        attach_bridge, fail_loud = probe_shared_bridge(ports['bridge'], sidecar_path)
        if fail_loud:
            log(f'共享模式：期望桥口 {ports["bridge"]} 被占但非健康桥（/healthz 无应答）'
                f'——fail-loud（不劫持/不复用/不各自起桥）', 'ERROR')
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
        if attach_bridge is not None:
            log(f'共享模式：检测到已健康桥（口 {ports["bridge"]}）→ attach 复用；本实例不自起桥，'
                f'改由跨实例共享守护托管自愈（任一幸存实例可互斥重起）')
        else:
            log(f'共享模式：期望桥口 {ports["bridge"]} 空闲 → 本实例起桥（共享桥首启方，跨进程互斥保护）')
    else:
        log(f'自迭代模式：桥独占（期望口 {ports["bridge"]}，scan+offset；完整两套）')

    api_candidates = (ports['api'], ports['api'] + 1)
    # E4：attach 的共享桥属他实例 → 清场不得含桥口（避免杀共享桥）。
    # 2026-10-05 防自杀修复①：清场清单**剔除核口**——核（4096）非本脚本拉起组件（仅
    # 下方健康检查 + 提示人类 GUI 拉起），杀核 = 断共享核上全部会话/连接（含 agent 宿主/
    # 客户端），F19 实证三起彻底卡死。核口被占 = 共享复用，仅记日志。
    owned_ports = [ports['vite'], ports['cdp'], *api_candidates]
    if attach_bridge is None:
        owned_ports.append(ports['bridge'])
    else:
        log('共享模式 attach：桥口不清场（属他实例共享桥）')
    if ports['kernel'] is None:
        log('核口 absent（lease/canonical 均不可用）——跳过核口监听检查；请先启动 kernel guardian（STARTUP.md §二）',
            'WARN')
    elif port_listening(ports['kernel']):
        log(f'核口 {ports["kernel"]} 已在监听（共享复用，不清场——核重启仅人类手动/GUI，STARTUP.md §一）')
    occupied = [p for p in owned_ports if port_listening(p)]
    if occupied:
        if args.no_kill:
            log(f'端口 {occupied} 已被占用且指定 --no-kill，退出', 'ERROR')
            return 1
        cleanup(owned_ports, scope=args.scope)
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
        supervisor.attach()  # U-4b 乙+：attach 方也承守护（自愈外置，任一幸存实例可重起）
        # F21 R9 弹窗批残余 b（2026-10-07，变更档 20261007_模块0_实例侧车attach刷新修复.md）：
        # attach 后刷新 sidecar + runtime_ports 为 live 值——实例目录复用时旧世代诊断件
        # 指死桥（dev-100 stale 8771/33844 实证），消费方（blackbox/portSpectrum）读到
        # 死桥 → 桥状态 unknown/失明。sidecar 修正 = supervisor.attach() 内收养
        # （_adopt_correct_sidecar，已正口早退幂等）；runtime_ports.bridge 在此合并写
        # （electron 起动后自会以 sidecar 镜像重写全量）。
        _sc = read_bridge_sidecar(sidecar_path)
        refresh_runtime_ports_bridge(
            rp_path,
            _sc['bridgePort'] if _sc else actual_bridge_port,
            log_fn=log)
    elif supervisor is not None:
        # U-4b 乙+：共享模式首启方——跨进程互斥下起桥（含「桥首启竞态 I-1」防护）。
        log(f'启动 U0 桥接（期望口 {ports["bridge"]}，跨进程互斥）…')
        boot = supervisor.spawn_initial()
        if boot == 'already_healthy':
            actual_bridge_port = ports['bridge']  # 竞态下他实例抢先起桥 → 视为 attach
        elif boot == 'spawned':
            sc = wait_bridge_sidecar(sidecar_path, 180)
            if sc is None:
                log('桥 sidecar 未就绪——启动失败，终止桥接并退出（fail-loud）', 'ERROR')
                supervisor.request_stop()
                supervisor.terminate_owned_bridge()
                return 1
            actual_bridge_port = int(sc['bridgePort'])
        else:
            log(f'共享桥未起（{boot}）——启动失败，fail-loud 退出', 'ERROR')
            supervisor.request_stop()
            return 1
    else:
        log(f'启动 U0 桥接（期望口 {ports["bridge"]}）…')
        spawn_bridge = bridge_guardian.make_spawn_fn(
            cmd=[sys.executable, '-m', '模块0_核适配层.u0_http_bridge'],
            cwd=os.path.join(MODULES_DIR, '模块0_核适配层'), env=env)
        bridge = spawn_bridge()
        guardian = bridge_guardian.BridgeGuardian(
            bridge, spawn_fn=spawn_bridge, log_fn=log, sidecar_path=sidecar_path)
        guardian.start()
        # E2：等 sidecar 就绪（含**实际口**）——不就绪 = fail-loud（不静默打期望口、不继续）。
        sc = wait_bridge_sidecar(sidecar_path, 180)
        if sc is None:
            log('桥 sidecar 未就绪——启动失败，终止桥接并退出（fail-loud）', 'ERROR')
            guardian.request_stop()
            bridge.terminate()
            return 1
        actual_bridge_port = int(sc['bridgePort'])

    # dev（Vite/API/CDP 端口随谱注入）——E59：dev 子进程必须携带 env。
    # F21 R9-5（2026-10-07，变更档 20261007_模块0_R9拉起黑框与桥就绪屏障.md G1）：
    # 补 creationflags=_NO_WINDOW——从无控制台父进程（opencode agent 宿主）拉起时，
    # node.exe 每次创建新控制台窗口（R9-5 黑框实测根因）；npm→node→electron-vite 链
    # 在 CREATE_NO_WINDOW 下继承无窗口属性（electron 为 GUI 进程不建控制台），一处补齐
    # 全链闭合。
    log('启动 dev（electron-vite，日志逐行带时间戳）…')
    dev = subprocess.Popen(
        [NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY_DIR, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=_NO_WINDOW)
    threading.Thread(target=tee, args=(dev, 'dev'), daemon=True).start()

    ok_vite = wait_port(ports['vite'], 180, '渲染层 dev server')
    ok_api = wait_port_any(api_candidates, 180, 'API Server')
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

    # 2026-09-26 弹窗风暴修复附带（缺陷2：启动失败挂起无人知晓）——
    # dev 进程在端口等待期间已退出 = 启动失败实锤，立即报错退出（非零码），
    # 不再落入 dev.wait() 无限挂起（脱离终端启动时孤儿挂起曾致弹窗风暴持续数分钟无人察觉）。
    if dev.poll() is not None:
        log(f'dev 进程已退出（exit={dev.returncode}）——启动失败，见上方 [dev] 日志；终止桥接并退出', 'ERROR')
        if guardian is not None:
            guardian.request_stop()  # E17：先停守护，防 terminate 后被 respawn 拉回（幽灵进程）
        if supervisor is not None:
            supervisor.request_stop()
            supervisor.terminate_owned_bridge()
        if bridge is not None:
            bridge.terminate()
        return 1

    if ports['kernel'] is None:
        log('opencode 核：absent（lease/canonical 均不可用）——请先启动 kernel guardian（STARTUP.md §二）', 'WARN')
    elif http_ok(f'http://127.0.0.1:{ports["kernel"]}/api/health'):
        log(f'opencode 核（{ports["kernel"]}）已就绪')
    else:
        log(f'opencode 核（{ports["kernel"]}）未就绪——请先启动 kernel guardian（STARTUP.md §二）')

    if ok_vite and ok_api and ok_bridge:
        log('=== 端口全链路就绪：dev + API Server + 桥接（三端口 LISTENING）===')
    else:
        log('=== 存在未就绪组件，见上方 ERROR ===', 'ERROR')

    # F11-C：双口径汇报——端口就绪之上再等「渲染层可交互」（module-top），与人类体感对齐
    if ok_vite:
        if module_top.wait(timeout=180):
            log('里程碑：渲染层可交互（首个 module-top 已出现），dev 可开始活测')
        else:
            log('module-top 等待超时（180s）——渲染层未能完成首屏加载', 'ERROR')

    try:
        dev.wait()
    except KeyboardInterrupt:
        log('收到中断，终止子进程…')
    if guardian is not None:
        guardian.request_stop()
    if supervisor is not None:
        # U-4b 乙+：先停守护（不再重起），再终止**本实例自起**的桥；attach 方不杀共享桥。
        supervisor.request_stop()
        supervisor.terminate_owned_bridge()
    for p in (dev, bridge):
        if p is None:  # E4：共享模式 attach 时本实例未起桥（bridge=None）
            continue
        try:
            p.terminate()
        except Exception:
            pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
