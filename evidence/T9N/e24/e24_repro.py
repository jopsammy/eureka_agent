# -*- coding: utf-8 -*-
"""E24 复现：两后台子代理并行 → 主会话空闲 → 立即发第二轮指令 → 采样观测面。
判定面：
  (a) 事件循环阻塞 → rendererProbe.longTaskCount/longTaskMaxMs/elDelayP99 显著尖峰，且事件真实时刻连续而投递批量；
  (b) prompt 未送达内核 → 第二轮 turnTrace 长时间无新 turn（无 admitted），核侧 raw 无该轮事件。
产出 evidence/T9N/e24/e24_repro.json
"""
import json, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, r'd:\eureka_agent\test_reports')
from f13_t9n_e29b_cdp import ev  # noqa

OUT = r'd:\eureka_agent\evidence\T9N\e24\e24_repro.json'

NAV_JS = "(() => { if (!location.hash.startsWith('#/agents')) location.hash = '#/agents'; return location.hash; })()"
READY_JS = "(() => ({ nav: !!document.querySelector('.agent-navbar'), shell: !!document.querySelector('[data-testid=agent-session-inputbar-shell]') }))()"

SNAP_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || !bb.getSnapshot) return { err: 'no blackbox api' };
  const r = await bb.getSnapshot(); const s = r.snapshot;
  const rp = s.rendererProbe || {};
  const tt = s.turnTrace || { turns: [] };
  const et = s.eventTail || {};
  return { now: Date.now(), asOfMs: rp.asOfMs, activeSessionId: rp.activeSessionId, messageCount: rp.messageCount,
    longTaskCount: rp.longTaskCount, longTaskMaxMs: rp.longTaskMaxMs, elDelayP50Ms: rp.elDelayP50Ms, elDelayP99Ms: rp.elDelayP99Ms,
    pulseAgeMs: rp.pulseAgeMs, lineState: rp.lineState,
    turns: (tt.turns || []).slice(-6),
    seqCursor: et.seqCursor, channelAlive: et.channelAlive, firstSeq: et.firstSeq,
    droppedCount: et.droppedCount, suppressedCount: et.suppressedCount, aggregatedCount: et.aggregatedCount };
})()"""

SEND_JS = r"""((msg) => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  if (!shell) return { ok:false, why:'no shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok:false, why:'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, msg);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok:true, step:'typed' };
})"""

SEND_CLICK_JS = r"""(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok:false, why:'no ta' };
  const kd = new KeyboardEvent('keydown', { key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true, cancelable:true });
  ta.dispatchEvent(kd);
  return { ok:true, at: Date.now(), via:'enter' };
})()"""

P1 = ("请并行委派两个后台子代理（使用 task 工具，background=true）：子代理A 执行 bash `echo A`；"
      "子代理B 执行 bash `echo B`。两个同时后台运行，然后立即回复我：done")
P2 = "第二轮指令：请只回复四个字：第二轮到。不要调用任何工具。"


def snap():
    return ev(SNAP_JS, timeout=60)


def send(msg):
    t = ev(SEND_JS + '(' + json.dumps(msg, ensure_ascii=False) + ')', timeout=60)
    time.sleep(1.0)
    c = ev(SEND_CLICK_JS, timeout=60)
    return t, c


def active(turns):
    return bool(turns) and turns[-1].get('endedAtMs') is None


def main():
    out = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'samples': []}
    ev(NAV_JS, timeout=30)
    for _ in range(30):
        time.sleep(1)
        r = ev(READY_JS, timeout=30)
        if r and r.get('nav') and r.get('shell'):
            break
    out['ready'] = ev(READY_JS, timeout=30)
    out['before'] = snap()

    # 发 P1
    out['p1'] = send(P1)
    out['p1_at'] = time.time()
    # 等主会话空闲（最后 turn ended）或超时 300s
    t0 = time.time()
    idle_since = None
    while time.time() - t0 < 300:
        time.sleep(4)
        s = snap()
        out['samples'].append({'phase': 'p1_wait', **{k: s.get(k) for k in ('now', 'longTaskCount', 'longTaskMaxMs', 'elDelayP99Ms', 'messageCount', 'seqCursor')}, 'lastTurn': (s.get('turns') or [{}])[-1]})
        turns = s.get('turns') or []
        if turns and turns[-1].get('endedAtMs') is not None:
            idle_since = time.time()
            out['p1_turn'] = turns[-1]
            break
    out['p1_idle_detected'] = idle_since is not None

    # 立即发 P2
    out['p2'] = send(P2)
    out['p2_at'] = time.time()
    t1 = time.time()
    p2_admit_seen = None
    while time.time() - t1 < 150:
        time.sleep(1.5)
        s = snap()
        out['samples'].append({'phase': 'p2_wait', **{k: s.get(k) for k in ('now', 'longTaskCount', 'longTaskMaxMs', 'elDelayP50Ms', 'elDelayP99Ms', 'messageCount', 'seqCursor', 'channelAlive', 'droppedCount')}, 'lastTurn': (s.get('turns') or [{}])[-1]})
        turns = s.get('turns') or []
        if turns and turns[-1].get('promptAdmittedAtMs') is not None and p2_admit_seen is None:
            p2_admit_seen = time.time() - out['p2_at']
        if turns and turns[-1].get('endedAtMs') is not None and (time.time() - t1) > 6:
            out['p2_turn'] = turns[-1]
            break
    out['p2_admit_latency_s'] = p2_admit_seen
    out['after'] = snap()
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({'p1_turn': out.get('p1_turn'), 'p2_turn': out.get('p2_turn'),
                      'p2_admit_latency_s': p2_admit_seen, 'samples': len(out['samples'])}, ensure_ascii=False, indent=1))


main()
