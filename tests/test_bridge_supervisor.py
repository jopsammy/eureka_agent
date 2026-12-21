# -*- coding: utf-8 -*-
"""通道 A：共享桥守护 SharedBridgeSupervisor 机械化测试（U-4b 乙+，2026-10-04）。

方法论 = popper-sword-coding（本批已显式调用）：
- 手法 3 真进程：`test_cross_process_lock_mutual_exclusion` 用**真子进程**持有真文件锁，
  钉「跨进程互斥 + 崩溃自动释放」契约（非 mock）。
- 手法 4 可控时钟：sleep_fn/now_fn 注入 FakeClock——守护循环零真实等待。
- 手法 1 双路并发（跨进程互斥的对象）：脑裂用例在集成器械（batch1_controller）以真进程承担。

覆盖：互斥锁 / 陈旧 sidecar 重起前清理 / attach 不自起 / 首启 spawn / 输者退避 / fail-loud。
窗口常量标定：probe_window_s=15s（同 BridgeGuardian，h1_recon §3），本测试注入 fake 时钟。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import bridge_guardian as bg  # noqa: E402


class FakeClock:
    def __init__(self):
        self.now = 1_000_000.0
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, d):
        self.sleeps.append(d)
        self.now += d


class FakeLock:
    """可控锁：busy=True 时 acquire 失败（模拟输者）。"""
    def __init__(self):
        self.busy = False
        self.acquired = 0
        self.released = 0

    def acquire(self):
        if self.busy:
            return False
        self.acquired += 1
        return True

    def release(self):
        self.released += 1


class FakeProc:
    def __init__(self, pid):
        self.pid = pid
        self.terminated = False

    def terminate(self):
        self.terminated = True


class BRIDGE_STATE:
    def __init__(self):
        self.healthy = False
        self.listening = False
        self.pid = None


def read_events(path):
    evs = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                evs.append(json.loads(line))
    return evs


def make_supervisor(tmp, *, state, spawn_counter, lock=None, **over):
    def spawn_fn():
        spawn_counter[0] += 1
        state.healthy = True
        state.listening = True
        state.pid = 1000 + spawn_counter[0]
        return FakeProc(state.pid)

    clock = FakeClock()
    kw = dict(
        bridge_port=59999,
        spawn_fn=spawn_fn,
        sidecar_path=os.path.join(tmp, 'bridge_instance.json'),
        events_path=os.path.join(tmp, 'events.log'),
        health_fn=lambda: ({'pid': state.pid} if state.healthy else None),
        port_listening_fn=lambda: state.listening,
        sleep_fn=clock.sleep, now_fn=clock.time,
        lock=lock if lock is not None else FakeLock(),
        poll_interval_s=1.0,
    )
    kw.update(over)
    return bg.SharedBridgeSupervisor(**kw)


def test_cross_process_lock_mutual_exclusion():
    """真子进程持真文件锁：父进程 acquire=False；子进程 kill 后 acquire=True（崩溃自动释放）。"""
    with tempfile.TemporaryDirectory() as d:
        lock_path = os.path.join(d, 'shared.lock')
        child_src = (
            "import sys,time; sys.path.insert(0, r'%s'); import bridge_guardian as bg; "
            "l=bg.CrossProcessLock(r'%s'); print('ACQ', l.acquire(), flush=True); "
            "time.sleep(30)" % (_ROOT, lock_path)
        )
        child = subprocess.Popen([sys.executable, '-c', child_src],
                                 stdout=subprocess.PIPE, text=True, creationflags=(0x08000000 if os.name == "nt" else 0))
        line = child.stdout.readline().strip()
        assert line == 'ACQ True', f'子进程未获锁: {line!r}'
        parent = bg.CrossProcessLock(lock_path)
        assert parent.acquire() is False, '持锁期间父进程不应获得锁（互斥失效）'
        child.kill()
        child.wait()
        time.sleep(0.3)
        assert parent.acquire() is True, '持锁者崩溃后锁应自动释放'
        parent.release()
        # 释放后可再次获取
        assert parent.acquire() is True
        parent.release()


def test_attach_does_not_spawn():
    with tempfile.TemporaryDirectory() as d:
        st = BRIDGE_STATE()
        st.healthy = True
        st.pid = 42
        cnt = [0]
        sup = make_supervisor(d, state=st, spawn_counter=cnt)
        assert sup.poll_once() == 'healthy'
        assert cnt[0] == 0, 'attach（桥健康）时不得起桥'


def test_spawn_initial_when_free():
    with tempfile.TemporaryDirectory() as d:
        st = BRIDGE_STATE()
        cnt = [0]
        sup = make_supervisor(d, state=st, spawn_counter=cnt)
        assert sup.spawn_initial() == 'spawned'
        assert cnt[0] == 1, '空闲口首启应起一次桥'
        assert sup._thread is not None and sup._thread.is_alive()
        sup.request_stop()
        sup._thread.join(timeout=5)


def test_fail_loud_when_occupied_no_health():
    with tempfile.TemporaryDirectory() as d:
        st = BRIDGE_STATE()
        st.listening = True          # 口被占，healthz 不可达
        cnt = [0]
        sup = make_supervisor(d, state=st, spawn_counter=cnt)
        assert sup.spawn_initial() == 'fail_loud'
        assert cnt[0] == 0, 'fail-loud 时不得起桥'


def test_lock_busy_loser_backoff_no_spawn():
    with tempfile.TemporaryDirectory() as d:
        st = BRIDGE_STATE()
        cnt = [0]
        lock = FakeLock()
        lock.busy = True
        sup = make_supervisor(d, state=st, spawn_counter=cnt, lock=lock)
        # F21 R9-3（连带更新，见 20261007_模块0_黑框回退桥与守护误判修复.md §结果）：
        # 误判硬化——连续 3 次探活失败才进入互斥重起；前 2 次为 probe_miss。
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'lock_busy'
        assert cnt[0] == 0, '未获锁（输者）不得起桥'


def test_stale_sidecar_cleared_before_restart():
    """陈旧 sidecar（ready:true 但其口 healthz 不可达）应在重起前被清理。"""
    with tempfile.TemporaryDirectory() as d:
        sc_path = os.path.join(d, 'bridge_instance.json')
        with open(sc_path, 'w', encoding='utf-8') as f:
            json.dump({'ready': True, 'pid': 999999, 'bridgePort': 59998}, f)
        st = BRIDGE_STATE()
        cnt = [0]
        sup = make_supervisor(d, state=st, spawn_counter=cnt)
        # F21 R9-3：3 连失门槛（probe_miss ×2 → 第 3 次进入重起路径）
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'restarted'
        assert not os.path.exists(sc_path), '陈旧 sidecar 应已被清理（healthz 不符即清）'
        evs = [e['event'] for e in read_events(os.path.join(d, 'events.log'))]
        assert 'sidecar_stale_cleared' in evs
        assert 'respawn' in evs and 'respawn_ok' in evs
        sup.request_stop()


def test_restart_after_down_when_port_free():
    """桥先健康 → 消失（口释放）→ 3 连失后 poll_once 重起；口被占但 HTTP 死则保守不动。"""
    with tempfile.TemporaryDirectory() as d:
        st = BRIDGE_STATE()
        cnt = [0]
        sup = make_supervisor(d, state=st, spawn_counter=cnt)
        # 先模拟桥健康
        st.healthy = True
        st.listening = True
        st.pid = 7
        assert sup.poll_once() == 'healthy'
        # 桥消失：口释放（F21 R9-3：3 连失门槛——前 2 次 probe_miss，第 3 次重起）
        st.healthy = False
        st.listening = False
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'restarted'
        assert cnt[0] == 1
        # 口被占但 HTTP 死 → 保守不动（防 scan 顺延出第二桥）
        st.healthy = False
        st.listening = True
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'probe_miss'
        assert sup.poll_once() == 'skipped_occupied'
        assert cnt[0] == 1, '端口占用但 HTTP 死时不得起第二桥'
        sup.request_stop()


# ---- F21 R9 弹窗批残余 b（2026-10-07）：attach 收养刷新 stale sidecar ----------------
# 变更档：20261007_模块0_实例侧车attach刷新修复.md
# 红形态（改前）= attach() 只起守护线程，实例目录复用残留的 stale sidecar（dev-100
# 实测 8771/pid 33844，实际共享桥 8770/pid 4232）不刷新 → 消费方（portSpectrum.
# resolveBridgeActualBase / 模块10 blackbox）读死桥 → 桥状态 unknown/失明。
# health_fn 取真实 /healthz 包装形态 {"data":{pid,...}}（u0_http_bridge._send_success
# 外层；test_bridge_guardian.REAL_HEALTHZ_BODY 同源，手法5 非镜像）。

R9B_HEALTHZ = {'data': {'pid': 4232, 'uptimeMs': 290303,
                        'version': 'r9b-test', 'startedAt': 1791000000000}}


def _mk_r9b_sup(tmp, sidecar_path, health_fn, events_path=None):
    """R9-b 注入：纯 attach 场景（桥健康、口在、FakeLock）——spawn 若被调用即红。

    sleep_fn 用真实 time.sleep（poll_interval 3600s → 守护线程首拍后 park，
    非 FakeClock 假睡——假睡在 run() 线程内 = 热循环）。"""
    def spawn_fn():
        raise AssertionError('attach 路径不得 spawn')

    clock = FakeClock()
    return bg.SharedBridgeSupervisor(
        bridge_port=8770,
        spawn_fn=spawn_fn,
        sidecar_path=sidecar_path,
        events_path=events_path or os.path.join(tmp, 'r9b_events.log'),
        health_fn=health_fn,
        port_listening_fn=lambda: True,
        lock=FakeLock(),
        sleep_fn=time.sleep, now_fn=clock.time,
        poll_interval_s=3600.0)


def test_attach_refreshes_stale_sidecar_r9b():
    """attach 即收养：stale sidecar（死 pid/错口）必须被修正为 live 期望口+pid，
    事件 sidecar_corrected(reason=attach) 在场；已正口则幂等早退；探活失败不伪造。"""
    with tempfile.TemporaryDirectory() as d:
        # 相位一：stale（错口 8771 + 死 pid 33844，dev-100 现场形态）→ 修正
        sc_path = os.path.join(d, 'bridge_instance.json')
        with open(sc_path, 'w', encoding='utf-8') as f:
            json.dump({'schemaVersion': '1.0.0', 'ready': True, 'instanceTag': 'dev-100',
                       'pid': 33844, 'bridgeHost': '127.0.0.1', 'bridgePort': 8771,
                       'kernelBaseUrl': 'http://127.0.0.1:4096', 'spectrumOffset': '100',
                       'asOf': '2026-10-07T16:33:08.673790+08:00'}, f)
        sup = _mk_r9b_sup(d, sc_path, lambda: dict(R9B_HEALTHZ))
        sup.attach()
        sup.request_stop()
        with open(sc_path, encoding='utf-8') as f:
            sc = json.load(f)
        assert sc['ready'] is True and sc['bridgePort'] == 8770 and sc['pid'] == 4232, \
            'stale sidecar 必须收养修正为 live 口/pid（红形态：仍 8771/33844）'
        assert sc['instanceTag'] == 'dev-100' and sc['kernelBaseUrl'] == 'http://127.0.0.1:4096', \
            '修正不得破坏既有字段（消费方契约：portSpectrum/模块10 读同字段）'
        assert sc['asOf'] != '2026-10-07T16:33:08.673790+08:00'
        evs = [e for e in read_events(sup.events_path) if e['event'] == 'sidecar_corrected']
        assert evs and evs[0]['reason'] == 'attach' and evs[0]['previous_port'] == 8771

        # 相位二：已正口且 pid 一致 → 幂等早退（不再写、不再发事件；零事件时
        # 事件文件合法缺席——read_events 前须判存在）
        ev2 = os.path.join(d, 'ev2.log')
        sup2 = _mk_r9b_sup(d, sc_path, lambda: dict(R9B_HEALTHZ), events_path=ev2)
        sup2.attach()
        sup2.request_stop()
        with open(sc_path, encoding='utf-8') as f:
            sc2 = json.load(f)
        assert sc2 == sc, '已正口且 pid 一致时不得重写（幂等）'
        assert not (os.path.exists(ev2) and any(
            e['event'] == 'sidecar_corrected' for e in read_events(ev2)))

        # 相位三：探活失败（桥刚死窗口）→ 不伪造（文件原样；守护线程接管自愈路径）
        ev3 = os.path.join(d, 'ev3.log')
        sup3 = _mk_r9b_sup(d, sc_path, lambda: None, events_path=ev3)
        sup3.attach()
        sup3.request_stop()
        with open(sc_path, encoding='utf-8') as f:
            sc3 = json.load(f)
        assert sc3 == sc, '探活失败不得写 sidecar（不伪造；respawn/收养路径自会写）'
        assert not (os.path.exists(ev3) and any(
            e['event'] == 'sidecar_corrected' for e in read_events(ev3)))
