# -*- coding: utf-8 -*-
"""F21 R9-3 通道 A 测试：16:33 守护误判复现 + 共享桥严格绑定 + 错口自杀哨。

红先证（两跑制）：本文件对 pre-fix 快照（test_reports/f21/r9/console/presnap/ 三件）
运行 = RED（T1/T2/T5 功能性 FAIL；T3/T4 能力缺失 ERROR）——原始输出存
test_reports/f21/r9/console/red_r93.txt；修复后 GREEN（green_r93.txt）。

方法论 = popper-sword-coding（本批已显式调用）：
- 手法3/真实资源：T3 用真 socket 占口（非 mock）；T4 注入 sleep/exit 观察真实决策与退出码。
- 手法1/时序结构确定性复现：T1/T2 以状态机确定性制造「/healthz 超时 + 端口连接假阴性」
  的 16:33 过载窗口（非 sleep 撞概率）。
- 手法7/变因对照：T1 断言对 pre-fix 为红（cnt==1 = 首失即 spawn 的误判根因）。

窗口/常量标定依据：
- SHARED_MISS_THRESHOLD=3：共享守护 poll 周期 5s ⇒ 判死需 ≥15s 持续探测失败；
  inv 实测单次过载延迟 645~2406ms 为瞬态（洪峰单波远短于 15s）——N=3 对齐派单
  「连续 N≥3 次探测失败」。
- health 超时 5.0s = 实测最坏 2406ms × 2.08 安全裕度；端口探测 2.0s
  （0.3s 在过载下假阴性 = 16:33 respawn 的直接前提）。
- 自杀哨宽限 2.0s（常量 STRICT_EXIT_GRACE_S；仅供事件顺序，不承载正确性时限）。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
_MODULES = os.path.join(_ROOT, 'modules')
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

import bridge_guardian as bg  # noqa: E402
from 模块0_核适配层 import u0_http_bridge as bridge_mod  # noqa: E402
import start_dev  # noqa: E402


def _read(path):
    with open(path, 'r', encoding='utf-8') as fh:
        return fh.read()


class FakeLock:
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

    def terminate(self):
        pass


class BRIDGE_STATE:
    def __init__(self):
        self.healthy = False
        self.listening = False
        self.pid = None


class HealthScript:
    """按调用序号返回预设值（最后一个值重复）；序号可观测（器械自检）。"""

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        i = min(self.calls - 1, len(self.script) - 1)
        return self.script[i]


def read_events(path):
    evs = []
    if not os.path.exists(path):
        return evs
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                evs.append(json.loads(line))
    return evs


def make_supervisor(tmp, *, state, spawn_counter, health_fn=None, **over):
    def spawn_fn():
        spawn_counter[0] += 1
        state.healthy = True
        state.listening = True
        state.pid = 1000 + spawn_counter[0]
        return FakeProc(state.pid)

    kw = dict(
        bridge_port=59999,
        spawn_fn=spawn_fn,
        sidecar_path=os.path.join(tmp, 'bridge_instance.json'),
        events_path=os.path.join(tmp, 'events.log'),
        health_fn=health_fn if health_fn is not None else (
            lambda: ({'data': {'pid': state.pid}} if state.healthy else None)),
        port_listening_fn=lambda: state.listening,
        sleep_fn=lambda d: None,
        lock=FakeLock(),
        poll_interval_s=1.0,
    )
    kw.update(over)
    return bg.SharedBridgeSupervisor(**kw)


# ---- T1 16:33 场景复现：瞬态双探失败（N<3）不得 spawn ---------------------------

def test_t1_transient_probe_failures_do_not_spawn(tmp_path):
    """16:33 形态：8770 活桥在 + 过载窗口内 /healthz 超时 + 端口连接假阴性。

    旧行为（pre-fix 红侧）= 首个失败周期立即 _restart_once → spawn（cnt==1）；
    新行为 = 连续 3 次失败才进入判死路径 ⇒ 整个 2 周期过载窗口零 spawn；
    桥一直活着（恢复即 healthy）。
    """
    st = BRIDGE_STATE()
    st.healthy = True
    st.listening = True
    st.pid = 4232
    cnt = [0]
    sup = make_supervisor(tmp_path, state=st, spawn_counter=cnt)
    assert sup.poll_once() == 'healthy'
    assert cnt[0] == 0

    # 过载窗口：health 探測超时（None）+ 端口连接探測假阴性（False）
    st.healthy = False
    st.listening = False
    assert sup.poll_once() == 'probe_miss', '首失不得判死（应登记 miss 而非重起）'
    # G2 统一不杀：无独立死亡证据的 health miss 达阈值只观察/升级，绝不 spawn/terminate
    outcome = sup.poll_once()
    assert outcome in ('probe_miss', 'unobservable_no_death_evidence'), outcome
    assert cnt[0] == 0, 'health miss ≠ death：无独立死亡证据不得 spawn'
    evs = read_events(str(tmp_path / 'events.log'))
    assert not any(e['event'] == 'respawn' for e in evs), '过载窗口内不得出现 respawn'
    assert not any(e['event'] == 'owned_unhealthy_observed' and e.get('terminateInvoked')
                   for e in evs)

    # 过载恢复：桥自始未死
    st.healthy = True
    st.listening = True
    assert sup.poll_once() == 'healthy'
    assert cnt[0] == 0, '整个瞬态窗口不得产生任何 spawn'


# ---- T2 3 连失后锁内复探：健康→收养（不 spawn）+ sidecar 修正回正口 -------------

def test_t2_lock_confirm_healthy_adopts_and_corrects_sidecar(tmp_path):
    """锁内复探发现期望口健康 → 收养（零 spawn）并把 sidecar 修正回期望口 + 实际 pid
    （healthz data 内层）。health miss 不再作为判死路径（G2）。"""
    st = BRIDGE_STATE()
    st.healthy = False
    st.listening = False
    cnt = [0]
    healthy_body = {'data': {'pid': 4232, 'startedAt': 1}}
    hs = HealthScript([healthy_body])
    sc_path = tmp_path / 'bridge_instance.json'
    with open(sc_path, 'w', encoding='utf-8') as f:
        json.dump({'schemaVersion': '1.0.0', 'ready': True, 'instanceTag': 'dev-x',
                   'pid': 99000, 'bridgeHost': '127.0.0.1', 'bridgePort': 59998}, f)
    sup = make_supervisor(tmp_path, state=st, spawn_counter=cnt, health_fn=hs)

    result = sup._restart_once(reason='watch')
    assert result == 'already_healthy', f'锁内复探健康应收养（得 {result}）'
    assert hs.calls == 1, '锁内复探一次（器械自检）'
    assert cnt[0] == 0, '收养路径严禁 spawn'

    with open(sc_path, encoding='utf-8') as f:
        sc = json.load(f)
    assert sc['bridgePort'] == 59999, 'sidecar 必须被修正回期望口（否则消费方读孤儿口）'
    assert sc['pid'] == 4232, 'sidecar pid 应取 healthz data 内层真实 pid'
    assert sc['ready'] is True

    evs = read_events(str(tmp_path / 'events.log'))
    names = [e['event'] for e in evs]
    assert 'sidecar_corrected' in names
    confirm = next(e for e in evs if e['event'] == 'lock_confirm_healthy')
    assert confirm.get('pid') == 4232, 'lock_confirm_healthy.pid 必须解包 data 外层（非 null）'


# ---- T3 共享严格绑定：期望口忙 → fail-fast（禁扫描回退） ------------------------

def _find_free_adjacent_pair():
    """返回 (srv, port)：srv 占住 port，且 port+1 已核可绑（前置条件可复算）。
    GN-004 收口观察项衍生加固（2026-10-07）：以 bind 探替代 connect 探（覆盖 TIME_WAIT/被占未听态），
    尝试上限 30→100（本机端口高 churn 下 30 次间歇误报「测试不可判定」）。"""
    for _ in range(100):
        srv = socket.socket()
        srv.bind(('127.0.0.1', 0))
        srv.listen(8)
        port = srv.getsockname()[1]
        probe = socket.socket()
        try:
            probe.bind(('127.0.0.1', port + 1))
            probe.close()
            return srv, port
        except OSError:
            probe.close()
            srv.close()
    raise RuntimeError('100 次尝试未找到「相邻口对」空位（环境端口噪声），测试不可判定')


def test_t3_strict_bind_fail_fast_when_expected_port_busy(monkeypatch):
    """严格模式（EUREKA_BRIDGE_BIND_MODE=strict）：期望口被占 → OSError fail-fast，
    绝不动 +1 口（以「+1 口前置已空闲」消除环境噪声，见 _find_free_adjacent_pair）。"""
    srv, port = _find_free_adjacent_pair()
    try:
        monkeypatch.setenv('EUREKA_BRIDGE_BIND_MODE', 'strict')
        with pytest.raises(OSError):
            bridge_mod.create_bridge_server('127.0.0.1', port)
        probe = socket.socket()
        try:
            # bind 探（禁 connect 探：OS 可把源端口选为目的端口触发 TCP self-connect，
            # connect_ex 恒 0 假绿——2026-10-07 实证 laddr=raddr=目标口）
            probe.bind(('127.0.0.1', port + 1))
        except OSError:
            raise AssertionError('严格模式失败后不得有 +1 口被绑（孤儿桥防线）')
        finally:
            probe.close()
    finally:
        srv.close()


def test_t3b_scan_preserved_outside_strict_mode(monkeypatch):
    monkeypatch.delenv('EUREKA_BRIDGE_BIND_MODE', raising=False)
    srv, port = _find_free_adjacent_pair()
    try:
        s2 = bridge_mod._bind_server_with_scan('127.0.0.1', port, scan_limit=3)
        assert s2.server_address[1] == port + 1, '自迭代/非严格模式必须保留 scan+offset 顺延'
        s2.server_close()
    finally:
        srv.close()


# ---- T4 错口自杀哨（双保险） ----------------------------------------------------

def test_t4_strict_port_mismatch_decision(monkeypatch):
    monkeypatch.setenv('EUREKA_BRIDGE_BIND_MODE', 'strict')
    assert bridge_mod.strict_port_mismatch(8770, 8771) is True
    assert bridge_mod.strict_port_mismatch(8770, 8770) is False
    assert bridge_mod.strict_port_mismatch(0, 12345) is False, 'port=0（随机口测试态）不判错口'
    monkeypatch.delenv('EUREKA_BRIDGE_BIND_MODE', raising=False)
    assert bridge_mod.strict_port_mismatch(8770, 8771) is False, '非严格模式不触发'


def test_t4b_enforce_exits_with_code2_after_grace(monkeypatch):
    monkeypatch.setenv('EUREKA_BRIDGE_BIND_MODE', 'strict')
    sleeps = []
    exits = []
    triggered = bridge_mod.enforce_strict_bound_port(
        8770, 8771, sleep_fn=sleeps.append, exit_fn=exits.append)
    assert triggered is True
    assert exits == [2], '错口必须非零退出（exit(2) = 双保险哨）'
    assert sleeps == [bridge_mod.STRICT_EXIT_GRACE_S], '退出前须短宽限（常量单一来源）'
    assert bridge_mod.enforce_strict_bound_port(
        8770, 8770, sleep_fn=sleeps.append, exit_fn=exits.append) is False
    assert len(exits) == 1, '正口不得触发退出'


# ---- T5 共享模式 env 注入 strict（start_dev） ----------------------------------

def test_t5_shared_mode_env_injects_strict_bind(monkeypatch):
    monkeypatch.delenv('EUREKA_BRIDGE_BIND_MODE', raising=False)
    env, ports, tag, offset, _rp_path = start_dev.build_instance_env(False)
    assert env.get('EUREKA_BRIDGE_BIND_MODE') == 'strict', \
        '共享模式必须注入严格绑定（禁扫描回退；16:33 孤儿桥根因）'
    # 负向：strict 注入只应在 shared 分支（自迭代保留 scan+offset）
    src = _read(os.path.join(_ROOT, 'start_dev.py'))
    shared_seg = src.split("if bridge_mode == 'shared':", 1)[1].split("    else:\n", 1)[0]
    assert 'EUREKA_BRIDGE_BIND_MODE' in shared_seg, 'strict 注入应落在 shared 分支内'


# ---- T6 无窗闸门回归（make_spawn_fn + 逐调用审计） -----------------------------

def test_t6_no_window_flags_regression():
    import re
    assert bg._NO_WINDOW == subprocess.CREATE_NO_WINDOW, '桥 spawn 无窗常量必须是 CREATE_NO_WINDOW'
    for name in ('start_dev.py', 'bridge_guardian.py'):
        lines = _read(os.path.join(_ROOT, name)).splitlines()
        hits = 0
        for i, ln in enumerate(lines):
            if re.search(r'subprocess\.(Popen|run)\(', ln):
                hits += 1
                window = "\n".join(lines[i:i + 9])
                assert '_NO_WINDOW' in window, \
                    '%s:%d subprocess 调用缺无窗旗标：%s' % (name, i + 1, window[:120])
        assert hits > 0
