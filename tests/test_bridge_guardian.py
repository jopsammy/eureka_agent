# -*- coding: utf-8 -*-
"""通道 A：桥守护 guardian 机械化测试（T9-H / H.2 落地批，2026-09-28）。

设计档（冻结）：.trae/documents/f13-infra-sweep/evidence/T9H/h1_recon.md §3.1（A1~A5）
变更档：.trae/documents/20260928_模块0_E17桥守护与并发韧性.md
方法论 = popper-sword-coding（本批已显式调用）：
- 手法3 真进程：A1/A2/A4/A5 的被守护对象是真实 python 子进程（非 mock 尸体）；
- 手法4 可控时钟：sleep_fn/now_fn 注入 FakeClock——退避/探活窗口/稳定期零真实等待；
- 手法5 非镜像：A5 假 server = 真实 socket（bind+accept 即 close），钉
  「端口 LISTENING ≠ 健康」契约——guardian 判活必须 http_ok(/healthz)；
  A6（H.3b D5 修复批）health mock 取自 B1 活测实测 /healthz 应答样本——
  真实对端经 u0_http_bridge._send_success 包 {"data":{...}} 外层（:957-964）。

窗口/常量标定依据（h1_recon.md §3，与 F7 D-1 watcher clocks.ts:77-88 同构）：
- 退避 BASE=1s / MAX=30s / 熔断=5：测试注入 B=10ms 放大序列可观测性，
  指数结构与 cap 不变（[B,2B,4B,8B,16B]→ms 即 [10,20,40,80,160]）；
- W_probe_alive=15s / poll=0.5s → 单探活窗口恰 30 次健康轮询（15/0.5=30）；
- stable_s=300s → 以 FakeClock.now += 301 跨越（判据 now-ok_at >= 300）；
- A4 join=10s：stopping 检测 ≤ wait 小步 0.05s + poll sleep 0.5s ≈ 0.7s 底噪 ×14；
- wait_event 轮询 15s：真实 spawn ~0.2s/次 × 若干 < 1s 底噪 ×15；
- A3 复核窗 1s：线程已 join（终态证据），1s 仅防复活的防御性双证据。
"""
from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import bridge_guardian as bg  # noqa: E402


# ---- 测试基建 -----------------------------------------------------------------

class FakeClock:
    """假时钟（手法4）：sleep 只推进虚拟时刻，不真实阻塞。"""

    def __init__(self):
        self.now = 1_000_000.0
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, d):
        self.sleeps.append(d)
        self.now += d


QUICK_SRC = 'import sys\nsys.exit(1)\n'
CRASH_SRC = (
    'import sys\n'
    "sys.stdout.write('BOOT-STDOUT-1\\n')\n"
    "sys.stderr.write('noise-before-crash\\n' * 4)\n"
    "sys.stderr.write('Traceback (most recent call last):\\n')\n"
    "sys.stderr.write('  File \"crash_exit.py\", line 9, in <module>\\n')\n"
    "sys.stderr.write('RuntimeError: boom\\n')\n"
    'sys.stderr.flush()\n'
    'sys.exit(1)\n'
)
SLEEPER_SRC = 'import time\ntime.sleep(300)\n'


def read_events(path):
    evs = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                evs.append(json.loads(line))
    return evs


def wait_event(events_path, name, timeout=15.0):
    """轮询事件文件直至 name 出现（主线程与 guardian 线程的会合点）。

    容忍事件文件尚未创建：guardian 首个事件在初始子进程退出后才落盘
    （真进程启动 ~100ms），主线程首轮读盘可能先行。
    """
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(events_path):
            for e in read_events(events_path):
                if e['event'] == name:
                    return e
        time.sleep(0.05)
    raise AssertionError(f'{timeout}s 内未见 guardian 事件 {name}')


def write_script(tmp_path, name, src):
    p = tmp_path / name
    p.write_text(src, encoding='utf-8')
    return str(p)


def make_quick_guard(tmp_path, clock, events_path=None, health_fn=None,
                     base=0.01, max_backoff=30.0):
    """A1/A3/A5 通用注入：秒退真进程 + 假时钟 + 可注入探活。

    返回 (guardian, respawn_calls, events_path, stderr_path)。初始 bridge 由
    真 spawn 起（手法3），respawn 走带计数包装。
    """
    quick = write_script(tmp_path, 'quick_exit.py', QUICK_SRC)
    stderr_path = str(tmp_path / 'bridge_stderr.log')
    events_path = str(events_path or tmp_path / 'bridge_guardian_events.log')
    spawn = bg.make_spawn_fn(
        cmd=[sys.executable, quick], cwd=str(tmp_path),
        stderr_path=stderr_path, rotate_max_bytes=10 ** 9)
    calls = []

    def respawn():
        calls.append(1)
        return spawn()

    g = bg.BridgeGuardian(
        spawn(), spawn_fn=respawn,
        health_fn=health_fn or (lambda: None),
        events_path=events_path, stderr_path=stderr_path,
        bridge_log_path=str(tmp_path / 'no_bridge.log'),
        sleep_fn=clock.sleep, now_fn=clock.time,
        base_backoff_s=base, max_backoff_s=max_backoff)
    return g, calls, events_path, stderr_path


# ---- A1 秒退重启 + 退避序列（手法3 真进程 + 手法4 假时钟） ----------------------

def test_a1_quick_exit_respawn_backoff_series(tmp_path):
    """连续失败退避 = [B,2B,4B,8B,16B]；cap 生效 = 封顶 MAX；稳定期 300s 后
    失败计数清零、退避回 B 起步；退出码分类（Python 异常 1 vs C 层 0xC0000xxx）。"""
    # ① 纯失败序列：B=10ms → 5 次 respawn 后熔断
    clock = FakeClock()
    g, calls, ev_path, _ = make_quick_guard(tmp_path, clock)
    t = threading.Thread(target=g.run, daemon=True)
    t.start()
    t.join(timeout=30)
    assert not t.is_alive(), '熔断后 guardian 线程必须退出（不得静默悬挂）'
    evs = read_events(ev_path)
    respawns = [e for e in evs if e['event'] == 'respawn']
    assert [e['backoff_ms'] for e in respawns] == [10, 20, 40, 80, 160]
    assert len(calls) == 5
    assert sum(1 for e in evs if e['event'] == 'respawn_fail') == 5
    assert any(e['event'] == 'quiesced' for e in evs)
    deads = [e for e in evs if e['event'] == 'dead']
    assert deads and all(
        d['exit_code'] == 1 and d['exit_code_kind'] == 'python_exception'
        for d in deads)
    # 退出码分类契约（U1 归因依赖）：C 层崩溃与 Python 异常必须可区分
    assert bg.classify_exit_code(0xC0000409) == 'c_crash'
    assert bg.classify_exit_code(0xC00000FD) == 'c_crash'
    assert bg.classify_exit_code(1) == 'python_exception'
    assert bg.classify_exit_code(0) == 'normal'

    # ② cap：MAX 注入 20ms → 序列封顶
    clock2 = FakeClock()
    g2, calls2, ev2, _ = make_quick_guard(
        tmp_path, clock2, events_path=tmp_path / 'ev_cap.log', max_backoff=0.02)
    t2 = threading.Thread(target=g2.run, daemon=True)
    t2.start()
    t2.join(timeout=30)
    assert not t2.is_alive()
    r2 = [e for e in read_events(ev2) if e['event'] == 'respawn']
    assert [e['backoff_ms'] for e in r2] == [10, 20, 20, 20, 20]

    # ③ 稳定期清零：先 2 轮失败(consec=2) → sleeper respawn_ok → 假时钟 +301
    #   跨稳定期 → 真杀 sleeper（手法3）→ consec 清零、退避回 B 起步
    clock3 = FakeClock()
    quick3 = write_script(tmp_path, 'quick3.py', QUICK_SRC)
    sleeper = write_script(tmp_path, 'sleeper.py', SLEEPER_SRC)
    stderr3 = str(tmp_path / 'stderr_stable.log')
    ev3 = str(tmp_path / 'ev_stable.log')

    def _mk(script):
        return bg.make_spawn_fn(
            cmd=[sys.executable, script], cwd=str(tmp_path),
            stderr_path=stderr3, rotate_max_bytes=10 ** 9)

    # respawn 序列：#1 quick(fail) #2 quick(fail) #3 sleeper(ok) #4..#8 quick(fail)
    order = [_mk(quick3), _mk(quick3), _mk(sleeper)] + [_mk(quick3)] * 5
    box = {'i': 0, 'last': None, 'ok_given': False}

    def wheel():
        box['last'] = order[box['i']]()
        box['i'] += 1
        return box['last']

    def health3():
        # 绑 respawn 世代的开关（非调用计数耦合）：第 3 次 respawn（sleeper）首探即活
        if box['i'] == 3 and not box['ok_given']:
            box['ok_given'] = True
            return {'startedAt': 'fake-SA'}
        return None

    g3 = bg.BridgeGuardian(
        _mk(quick3)(), spawn_fn=wheel, health_fn=health3,
        events_path=ev3, stderr_path=stderr3,
        bridge_log_path=str(tmp_path / 'no_bridge.log'),
        sleep_fn=clock3.sleep, now_fn=clock3.time,
        base_backoff_s=0.01, max_backoff_s=30.0)
    t3 = threading.Thread(target=g3.run, daemon=True)
    t3.start()
    ok_ev = wait_event(ev3, 'respawn_ok')
    assert ok_ev['started_at'] == 'fake-SA'
    clock3.now += 301.0          # 跨稳定期（判据 now - ok_at >= 300）
    box['last'].kill()           # 真杀 sleeper（手法3）
    t3.join(timeout=30)
    assert not t3.is_alive()
    evs3 = read_events(ev3)
    r3 = [e for e in evs3 if e['event'] == 'respawn']
    # #1 前 B(consec0)；#3 ok 不计失败；稳定清零后 #4 又从 B 起步
    assert [e['backoff_ms'] for e in r3] == [10, 20, 40, 10, 20, 40, 80, 160]
    assert any(e['event'] == 'stable_reset' for e in evs3)
    assert any(e['event'] == 'quiesced' for e in evs3)
    # 清零后的死亡事件 consec_fail==0（稳定判定先于失败计权）
    assert any(e['event'] == 'dead' and e['consec_fail'] == 0 for e in evs3)


# ---- A2 stderr 捕获（手法3 真进程，D1 反向红） ---------------------------------

def test_a2_stderr_traceback_captured(tmp_path):
    """真子进程向 stderr 写 Traceback 后退出：落盘文件含原文（D1 反向红——改前
    DEVNULL 必无现场）；dead 事件含 exit_code=1 + stderr_tail 指针 + 
    traceback_missing=False；>阈值轮转 .old 且 respawn 后续 append。"""
    # 轮转纯函数契约：>阈值改名 .old（原子覆盖旧备份）；不存在不炸
    rot = str(tmp_path / 'rot_src.log')
    with open(rot, 'w', encoding='utf-8') as f:
        f.write('A' * 120)
    bg.rotate_if_needed(rot, 50)
    assert not os.path.exists(rot)
    with open(rot + '.old', encoding='utf-8') as f:
        assert f.read() == 'A' * 120
    bg.rotate_if_needed(str(tmp_path / 'not_exist.log'), 50)

    crash = write_script(tmp_path, 'crash_exit.py', CRASH_SRC)
    stderr_path = str(tmp_path / 'bridge_stderr.log')
    ev_path = str(tmp_path / 'bridge_guardian_events.log')
    spawn = bg.make_spawn_fn(
        cmd=[sys.executable, crash], cwd=str(tmp_path),
        stderr_path=stderr_path, rotate_max_bytes=50)
    clock = FakeClock()
    g = bg.BridgeGuardian(
        spawn(), spawn_fn=spawn, health_fn=lambda: None,
        events_path=ev_path, stderr_path=stderr_path,
        bridge_log_path=str(tmp_path / 'no_bridge.log'),
        sleep_fn=clock.sleep, now_fn=clock.time,
        base_backoff_s=0.01, max_backoff_s=30.0)
    t = threading.Thread(target=g.run, daemon=True)
    t.start()
    t.join(timeout=30)
    assert not t.is_alive()

    with open(stderr_path, encoding='utf-8') as f:
        content = f.read()
    assert 'Traceback (most recent call last):' in content
    assert 'RuntimeError: boom' in content
    assert 'BOOT-STDOUT-1' in content, 'stdout 必须与 stderr 合流落盘（不分裂）'
    with open(stderr_path + '.old', encoding='utf-8') as f:
        old = f.read()
    assert 'Traceback' in old, 'respawn 前轮转：上一轮崩溃现场转入 .old 备份'

    evs = read_events(ev_path)
    d0 = next(e for e in evs if e['event'] == 'dead')
    assert d0['exit_code'] == 1
    assert d0['traceback_missing'] is False
    assert d0['stderr_tail_path'] == stderr_path
    assert any('Traceback' in ln for ln in d0['stderr_tail'])


# ---- A3 熔断 QUIESCED（手法4：显式失败关闭，静默停止=FAIL 反模式） --------------

def test_a3_quiesced_circuit_breaker(tmp_path):
    """连续 5 次 respawn 失败 → QUIESCED 显式 ERROR 事件 + 停止重启；
    第 6 次 respawn 永不发生。"""
    clock = FakeClock()
    g, calls, ev_path, _ = make_quick_guard(tmp_path, clock)
    t = threading.Thread(target=g.run, daemon=True)
    t.start()
    t.join(timeout=30)
    assert not t.is_alive()
    evs = read_events(ev_path)
    q = [e for e in evs if e['event'] == 'quiesced']
    assert q and q[0]['consec_fail'] == 5
    n = len(calls)
    time.sleep(1.0)   # 复核窗 1s：线程已 join（终态），防复活双证据
    assert len(calls) == n == 5
    assert sum(1 for e in read_events(ev_path) if e['event'] == 'respawn') == 5


# ---- A4 停机语义（手法4+3：stopping 后真杀，无 respawn） ------------------------

def test_a4_stopping_semantics_no_respawn(tmp_path):
    """request_stop() 置位后杀初始子进程：无 respawn 事件、spawn_fn 零调用、
    无 dead 归因链触发（停机优先于守护动作）；进程句柄正确回收。"""
    sleeper = write_script(tmp_path, 'sleeper.py', SLEEPER_SRC)
    stderr_path = str(tmp_path / 'bridge_stderr.log')
    ev_path = str(tmp_path / 'bridge_guardian_events.log')
    spawn = bg.make_spawn_fn(
        cmd=[sys.executable, sleeper], cwd=str(tmp_path),
        stderr_path=stderr_path, rotate_max_bytes=10 ** 9)
    proc0 = spawn()
    calls = []

    def respawn():
        calls.append(1)
        return spawn()

    clock = FakeClock()
    g = bg.BridgeGuardian(
        proc0, spawn_fn=respawn, health_fn=lambda: None,
        events_path=ev_path, stderr_path=stderr_path,
        bridge_log_path=str(tmp_path / 'no_bridge.log'),
        sleep_fn=clock.sleep, now_fn=clock.time,
        base_backoff_s=0.01, max_backoff_s=30.0)
    t = threading.Thread(target=g.run, daemon=True)
    t.start()
    time.sleep(1.0)      # 等 guardian 进入 wait 轮询（poll 0.5s → 1s ≥ 2 轮富余）
    g.request_stop()
    proc0.kill()         # 真杀（手法3）
    t.join(timeout=10)   # 停机检测 ≤0.7s 底噪 ×14（见模块头标定）
    assert not t.is_alive()
    evs = read_events(ev_path)
    assert calls == [], '停机后 spawn_fn 必须零调用（否则与 STARTUP.md §三 竞态）'
    assert not any(e['event'] in ('respawn', 'respawn_ok', 'respawn_fail',
                                  'dead', 'quiesced') for e in evs)
    assert any(e['event'] == 'stopping' for e in evs)
    assert proc0.poll() is not None   # 子进程已终止（句柄可回收）


# ---- A5 探活窗口（手法4+5：真实 socket 假 server，端口≠健康） --------------------

def test_a5_probe_window_requires_http_not_port(tmp_path):
    """假 server（bind+accept 即 close，真实 socket 非镜像）：port_listening=True
    而 /healthz 无 HTTP 应答（假就绪形态）。guardian 15s 探活窗口内必须判死：
    respawn_fail+1、无 respawn_ok（不误判已恢复）、窗口内持续轮询（30 次/窗）。"""
    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen(8)
    port = srv.getsockname()[1]
    stop_flag = threading.Event()

    def closer():
        srv.settimeout(0.2)
        while not stop_flag.is_set():
            try:
                conn, _ = srv.accept()
                conn.close()
            except socket.timeout:
                continue
            except OSError:
                return

    threading.Thread(target=closer, daemon=True).start()
    try:
        def port_alive():
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=0.5):
                    return True
            except OSError:
                return False

        health_calls = []

        def health():
            health_calls.append(1)
            return bg.default_health_fn(
                f'http://127.0.0.1:{port}/healthz', timeout_s=1.0)

        # 形态预置断言（手法5 非镜像证据）：端口可建连 / HTTP 无应答
        assert port_alive() is True
        assert health() is None
        base_n = len(health_calls)

        clock = FakeClock()
        g, calls, ev_path, _ = make_quick_guard(
            tmp_path, clock, health_fn=health,
            events_path=tmp_path / 'ev_a5.log')
        t = threading.Thread(target=g.run, daemon=True)
        t.start()
        t.join(timeout=30)
        assert not t.is_alive()
        evs = read_events(ev_path)
        fails = [e for e in evs if e['event'] == 'respawn_fail']
        assert fails and fails[0]['consec_fail'] == 1
        assert not any(e['event'] == 'respawn_ok' for e in evs), \
            '端口 LISTENING 不得误判已恢复（必须 http_ok(/healthz)）'
        assert len(calls) == 5
        assert any(e['event'] == 'quiesced' for e in evs)
        # 单窗口轮询 15/0.5=30 次 × 5 个 respawn 窗口 = 150（窗口内持续探活）
        assert len(health_calls) - base_n == 5 * 30
    finally:
        stop_flag.set()
        srv.close()


# ---- A6 respawn_ok startedAt 解包（D5 反向红；手法5 真实形态 mock + 手法3+4） ----

# 真实对端形态样本（非镜像实现）：取自 B1 活测实测观测 f13_t9h_b1_raw.json:96-97
# （kill 后恢复的 /healthz 应答，pid 31448 / startedAt 1790599737517）——
# /healthz 经 u0_http_bridge._send_success(:957-964) 包 {"data":{...}} 外层
# （「响应同构」约束，模块 docstring）。D5 根因 = guardian 未解包此外层。
REAL_HEALTHZ_BODY = {
    'data': {'pid': 31448, 'uptimeMs': 290303,
             'version': 'b1-live', 'startedAt': 1790599737517},
}


def _mk_a6_guard(tmp_path, clock, health_fn, tag):
    """A6 通用注入：秒退真进程初始死 → respawn #1 = sleeper（真进程）→
    探活首轮即活 → respawn_ok（确定性触发，非概率）。返回 (guardian, box, ev_path)。"""
    quick = write_script(tmp_path, f'a6_quick_{tag}.py', QUICK_SRC)
    sleeper = write_script(tmp_path, f'a6_sleeper_{tag}.py', SLEEPER_SRC)
    stderr_path = str(tmp_path / f'a6_stderr_{tag}.log')
    ev_path = str(tmp_path / f'a6_ev_{tag}.log')

    def _mk(script):
        return bg.make_spawn_fn(
            cmd=[sys.executable, script], cwd=str(tmp_path),
            stderr_path=stderr_path, rotate_max_bytes=10 ** 9)

    box = {'last': None}

    def wheel():
        box['last'] = _mk(sleeper)()
        return box['last']

    g = bg.BridgeGuardian(
        _mk(quick)(), spawn_fn=wheel, health_fn=health_fn,
        events_path=ev_path, stderr_path=stderr_path,
        bridge_log_path=str(tmp_path / 'no_bridge.log'),
        sleep_fn=clock.sleep, now_fn=clock.time,
        base_backoff_s=0.01, max_backoff_s=30.0)
    return g, box, ev_path


def test_a6_respawn_ok_started_at_unwraps_data_envelope(tmp_path):
    """D5（H.3b，2026-09-28）：health_fn 返回真实对端形态（{"data":{...}} 包装）
    时 respawn_ok.started_at 必须等于内层 startedAt——对账腿不得静默 null
    （E17 判据④ 与 blackbox N1 /healthz 对账的第二证据源）；未包装裸 dict
    形态（A1③ 既有契约）零劣化。

    红形态（改前）= assert None != 1790599737517
    （bridge_guardian.py respawn_ok 消费处 body.get('startedAt') 未解包外层）。
    """
    # 相位一：真实包装形态（b1_raw.json 实测样本）——核心断言
    clock1 = FakeClock()
    g1, box1, ev1 = _mk_a6_guard(
        tmp_path, clock1, lambda: dict(REAL_HEALTHZ_BODY), tag='wrap')
    t1 = threading.Thread(target=g1.run, daemon=True)
    t1.start()
    ok1 = wait_event(ev1, 'respawn_ok')
    assert ok1['started_at'] == REAL_HEALTHZ_BODY['data']['startedAt'], \
        'respawn_ok.started_at 必须取 /healthz 报文内层 startedAt（D5：恒 null=对账腿静默缺失）'
    assert ok1['pid'] == box1['last'].pid
    g1.request_stop()
    box1['last'].kill()
    t1.join(timeout=10)
    assert not t1.is_alive()

    # 相位二：未包装裸 dict（A1③ 形态）——兼容契约，防修复只认包装形态
    clock2 = FakeClock()
    g2, box2, ev2 = _mk_a6_guard(
        tmp_path, clock2, lambda: {'startedAt': 'bare-SA'}, tag='bare')
    t2 = threading.Thread(target=g2.run, daemon=True)
    t2.start()
    ok2 = wait_event(ev2, 'respawn_ok')
    assert ok2['started_at'] == 'bare-SA', '未包装裸 dict 形态必须保持可取（兼容契约）'
    g2.request_stop()
    box2['last'].kill()
    t2.join(timeout=10)
    assert not t2.is_alive()


# ---- E6 sidecar 对账（F14d/SB8·F-1 批4；手法3 真进程 + 手法4 假时钟） --------------

def _mk_e6_guard(tmp_path, clock, tag, mismatched=False):
    """E6 注入：初始秒退真进程（触发死亡清理）→ respawn #1 = sleeper（真进程）+ 写 sidecar。

    `mismatched=True` 时 sidecar.pid 与 sleeper.pid 不一致（对账应报 mismatch）。
    返回 (guardian, box, ev_path, sidecar_path)。
    """
    quick = write_script(tmp_path, f'e6_quick_{tag}.py', QUICK_SRC)
    sleeper = write_script(tmp_path, f'e6_sleeper_{tag}.py', SLEEPER_SRC)
    stderr_path = str(tmp_path / f'e6_stderr_{tag}.log')
    ev_path = str(tmp_path / f'e6_ev_{tag}.log')
    sidecar_path = str(tmp_path / f'e6_sidecar_{tag}.json')
    # 预置**陈旧** sidecar（旧 pid），验证死亡时清理（否则消费方会读旧口）
    with open(sidecar_path, 'w', encoding='utf-8') as f:
        json.dump({'ready': True, 'pid': 999999, 'bridgePort': 1234}, f)

    def _mk(script):
        return bg.make_spawn_fn(cmd=[sys.executable, script], cwd=str(tmp_path),
                                stderr_path=stderr_path, rotate_max_bytes=10 ** 9)

    box = {'last': None}

    def wheel():
        box['last'] = _mk(sleeper)()
        # respawn 后由「桥」写 sidecar（真实 u0_http_bridge 亦在同刻写）；mismatched 模拟错写
        pid = box['last'].pid + (1 if mismatched else 0)
        with open(sidecar_path, 'w', encoding='utf-8') as f:
            json.dump({'ready': True, 'pid': pid, 'bridgePort': 20000}, f)
        return box['last']

    g = bg.BridgeGuardian(
        _mk(quick)(), spawn_fn=wheel, health_fn=lambda: {'startedAt': 'e6'},
        events_path=ev_path, stderr_path=stderr_path,
        bridge_log_path=str(tmp_path / 'no_bridge.log'),
        sleep_fn=clock.sleep, now_fn=clock.time,
        base_backoff_s=0.01, max_backoff_s=30.0, sidecar_path=sidecar_path)
    return g, box, ev_path, sidecar_path


def test_e6_sidecar_reconcile_ok_and_mismatch(tmp_path):
    """E6（F-1 批4）：① 桥死亡 → 清理陈旧 sidecar（防消费方在 respawn 窗口读旧 pid/口）；
    ② respawn 成功后与 sidecar 对账：pid 一致 → sidecar_ok（含 bridgePort）；不一致 → sidecar_mismatch。"""
    # 相位一：pid 一致 → sidecar_ok，且死亡清理陈旧 sidecar 事件在场
    clock1 = FakeClock()
    g1, box1, ev1, sc1 = _mk_e6_guard(tmp_path, clock1, 'ok')
    t1 = threading.Thread(target=g1.run, daemon=True)
    t1.start()
    ok = wait_event(ev1, 'sidecar_ok')
    assert ok['bridge_port'] == 20000
    assert ok['pid'] == box1['last'].pid
    evs = read_events(ev1)
    assert any(e['event'] == 'sidecar_stale_cleared' for e in evs), \
        '桥死亡必须清理陈旧 sidecar（否则消费方在 respawn 窗口读旧口）'
    g1.request_stop()
    box1['last'].kill()
    t1.join(timeout=10)
    assert not t1.is_alive()

    # 相位二：pid 不一致 → sidecar_mismatch（显式 ERROR，不静默当作一致）
    clock2 = FakeClock()
    g2, box2, ev2, _ = _mk_e6_guard(tmp_path, clock2, 'bad', mismatched=True)
    t2 = threading.Thread(target=g2.run, daemon=True)
    t2.start()
    mm = wait_event(ev2, 'sidecar_mismatch')
    assert mm['sidecar_pid'] == box2['last'].pid + 1
    assert mm['pid'] == box2['last'].pid
    assert not any(e['event'] == 'sidecar_ok' for e in read_events(ev2))
    g2.request_stop()
    box2['last'].kill()
    t2.join(timeout=10)
    assert not t2.is_alive()


def test_e6_no_sidecar_path_zero_behavior_change(tmp_path):
    """E6 兼容：未注入 sidecar_path（既有 A1~A6 调用形态）→ 零对账事件（行为零变化）。"""
    clock = FakeClock()
    g, calls, ev_path, _ = make_quick_guard(tmp_path, clock)
    t = threading.Thread(target=g.run, daemon=True)
    t.start()
    t.join(timeout=30)
    evs = read_events(ev_path)
    assert not any(e['event'].startswith('sidecar_') for e in evs)
