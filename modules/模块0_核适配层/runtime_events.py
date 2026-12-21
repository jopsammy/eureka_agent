# -*- coding: utf-8 -*-
"""运行时事件契约（f43 P0：`eureka-runtime-event/v0.1`）。

定位
----
- 与 `eureka-bringup-event/v0.1`（13 个启动阶段）互补：本契约表达**运行时生命周期**
  （chatbox 可用 / 预热 / 唤起 / ready / hydrated / error），供两步测量与按钮状态消费。
- 单写者、append-only JSONL、纯标准库、fail-open：任何 I/O 异常只在本进程内停写并记 WARN，
  **绝不阻断启动/运行时主流程**。
- 仅 dev 侧草案；权威 schema 落 `public/` 须走 s0601（本模块不写 `public/`）。

契约要点（EXECUTION_GUIDE §4.2）
------------------------------
- `schema = eureka-runtime-event/v0.1`
- 必填：`schema, run_id, seq, ts, elapsed_ms, event, phase_id, status, detail, evidence_ref, terminal`
- `event` 枚举见 `EVENT_TYPES`；`status` 冻结五值 `started/ok/fail/skip/degraded`。
- `seq` 从 1 起严格 +1；`elapsed_ms` 来自单调时钟；`evidence_ref` ≥1 条（缺省补 `runtime:<event>`）。
- `terminal=True` 仅用于 run 收口事件（`event='run'`）。

与 bringup 的关系：两者可共享 `run_id` 口径（`<tag>@<ts>-<pid>`），但各自独立文件与 seq。
"""
from __future__ import annotations

import datetime
import json
import os
import threading
import time

SCHEMA = 'eureka-runtime-event/v0.1'
STATUSES = ('started', 'ok', 'fail', 'skip', 'degraded')

# §4.2 事件枚举（run 为 run 级元事件）。
EVENT_TYPES = (
    'run',
    'chatbox_ready',
    'prewarm_started',
    'prewarm_step',
    'prewarm_done',
    'prewarm_degraded',
    'prewarm_skipped',
    'eureka_engage_started',
    'eureka_step',
    'eureka_ready',
    'eureka_hydrated',
    'eureka_error',
    'eureka_cancelled',
)

REQUIRED_FIELDS = (
    'schema', 'run_id', 'seq', 'ts', 'elapsed_ms',
    'event', 'phase_id', 'status', 'detail', 'evidence_ref', 'terminal',
)

DETAIL_MAX_CHARS = 500


def _now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')


def _safe_run_id(tag, pid, now=None):
    now = now or datetime.datetime.now().astimezone()
    stamp = now.strftime('%Y%m%dT%H%M%S')
    offset = now.strftime('%z') or '+0000'
    safe_tag = ''.join(c if (c.isalnum() or c in '-_.') else '_' for c in str(tag)) or 'dev'
    return '%s@%s%s-%d' % (safe_tag, stamp, offset, int(pid))


def default_runtime_dir(tag):
    """dev 默认落点：userData/runtime/<tag>/（打包）或 runtime/instances/<tag>/runtime/。"""
    user_data = str(os.environ.get('EUREKA_USER_DATA_DIR') or '').strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                            'runtime', str(tag))
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(root, 'runtime', 'instances', tag, 'runtime')


class RuntimeEventWriter(object):
    """单一写者、线程安全、fail-open 的运行时事件写者。"""

    def __init__(self, tag, base_dir=None, events_path=None, log_fn=None,
                 clock=None, current_run=None):
        self.tag = str(tag)
        self._explicit_events_path = events_path
        self._base_dir = (base_dir or os.environ.get('EUREKA_RUNTIME_EVENT_DIR')
                          or default_runtime_dir(self.tag))
        self._log = log_fn
        self._clock = clock or time.monotonic
        self._lock = threading.Lock()
        self._seq = 0
        self._started = False
        self._terminal_sent = False
        self._broken = False
        self._warned = False
        self._t0 = self._clock()
        self._current_run_override = current_run
        self.run_id = None
        self.events_path = None
        self.current_path = None

    # -- 内部 ---------------------------------------------------------------
    def _warn(self, msg):
        if self._warned:
            return
        self._warned = True
        if self._log is not None:
            try:
                self._log('runtime 事件写者停写（fail-open，不阻断）：%s' % msg, 'WARN')
            except Exception:  # noqa: BLE001
                pass

    def _resolve_paths_locked(self):
        if self._explicit_events_path:
            explicit = os.path.abspath(self._explicit_events_path)
            self._base_dir = os.path.dirname(explicit)
            return explicit
        return None

    def _ensure_started_locked(self):
        if self._started:
            return
        pid = os.getpid()
        run_id = self._current_run_override or _safe_run_id(self.tag, pid)
        explicit = self._resolve_paths_locked()
        if explicit:
            events_path = explicit
        else:
            events_path = os.path.join(self._base_dir, run_id + '.jsonl')
        self.run_id = run_id
        self.events_path = events_path
        self.current_path = os.path.join(self._base_dir, 'current.json')
        os.makedirs(os.path.dirname(events_path), exist_ok=True)
        try:
            payload = {
                'schema': SCHEMA,
                'run_id': run_id,
                'tag': self.tag,
                'events': events_path.replace('\\', '/'),
                'producer_pid': pid,
                'created_at': _now_iso(),
            }
            tmp = self.current_path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.current_path)
        except OSError as exc:
            self._warn('current.json 写入失败：%s' % exc)
        self._started = True
        self._seq = 0
        self._seq += 1
        self._write_locked(self._base_event(
            'run', 'run', 'started', 'tag=%s producer_pid=%d' % (self.tag, pid),
            ['producer_pid=%d' % pid], terminal=False))

    def _base_event(self, event, phase_id, status, detail, evidence_ref,
                    error_code=None, degraded=False, degraded_reasons=None,
                    terminal=False, extra=None, elapsed_ms=None):
        if status not in STATUSES:
            raise ValueError('非法 status（冻结五值）：%r' % (status,))
        if event not in EVENT_TYPES:
            raise ValueError('非法 event（冻结枚举）：%r' % (event,))
        if not detail or not str(detail).strip():
            detail = '%s %s' % (event, status)
        detail = str(detail)[:DETAIL_MAX_CHARS]
        refs = [str(r) for r in (evidence_ref or []) if str(r).strip()]
        if not refs:
            refs = ['runtime:%s' % event]
        if elapsed_ms is None:
            elapsed_ms = max(0, int((self._clock() - self._t0) * 1000))
        out = {
            'schema': SCHEMA,
            'run_id': self.run_id,
            'seq': self._seq,
            'ts': _now_iso(),
            'elapsed_ms': max(0, int(elapsed_ms)),
            'event': event,
            'phase_id': str(phase_id),
            'status': status,
            'detail': detail,
            'evidence_ref': refs,
            'terminal': bool(terminal),
        }
        if error_code is not None:
            out['error_code'] = str(error_code)
        if degraded:
            out['degraded'] = True
            if degraded_reasons:
                out['degraded_reasons'] = [str(x) for x in degraded_reasons]
        if extra:
            for k, v in extra.items():
                if k not in out:
                    out[k] = v
        return out

    def _write_locked(self, event):
        try:
            with open(self.events_path, 'a', encoding='utf-8') as fh:
                fh.write(json.dumps(event, ensure_ascii=False) + '\n')
                fh.flush()
        except OSError as exc:
            self._warn('事件写入失败：%s' % exc)
            self._broken = True

    # -- 公开 API -----------------------------------------------------------
    def start_run(self):
        """幂等开始 run（写 `run started` seq=1）。fail-open。"""
        with self._lock:
            try:
                self._ensure_started_locked()
            except Exception as exc:  # noqa: BLE001
                self._warn('%s: %s' % (type(exc).__name__, exc))

    def emit(self, event, phase_id, status, detail, evidence_ref=None,
             error_code=None, degraded=False, degraded_reasons=None,
             terminal=False, extra=None, elapsed_ms=None):
        """写一条运行时事件。fail-open。"""
        with self._lock:
            try:
                self._ensure_started_locked()
                self._seq += 1
                ev = self._base_event(
                    event, phase_id, status, detail, evidence_ref,
                    error_code=error_code, degraded=degraded,
                    degraded_reasons=degraded_reasons, terminal=terminal,
                    extra=extra, elapsed_ms=elapsed_ms)
                self._write_locked(ev)
                return ev
            except Exception as exc:  # noqa: BLE001
                self._warn('%s: %s' % (type(exc).__name__, exc))
                return None

    def chatbox_ready(self, ts_renderer=None, elapsed_ms=None, evidence_ref=None,
                      detail=None, extra=None):
        """记录 chatbox 首屏可交互（honest first-screen probe 信号）。"""
        ex = dict(extra or {})
        if ts_renderer is not None:
            ex['ts_renderer'] = str(ts_renderer)
        return self.emit(
            'chatbox_ready', 'chatbox', 'ok',
            detail or 'chatbox 首屏可交互（honest first-screen probe）',
            evidence_ref or ['probe:first-screen'],
            elapsed_ms=elapsed_ms, extra=ex)

    def finish(self, status, detail, evidence_ref=None, error_code=None,
               degraded=False, degraded_reasons=None):
        """写 run 收口事件（terminal=True）。fail-open、幂等。"""
        with self._lock:
            try:
                self._ensure_started_locked()
                if self._terminal_sent:
                    return None
                self._seq += 1
                ev = self._base_event(
                    'run', 'run', status, detail, evidence_ref,
                    error_code=error_code, degraded=degraded,
                    degraded_reasons=degraded_reasons, terminal=True)
                self._write_locked(ev)
                self._terminal_sent = True
                return ev
            except Exception as exc:  # noqa: BLE001
                self._warn('%s: %s' % (type(exc).__name__, exc))
                return None

    def is_broken(self):
        return self._broken

    def is_terminal_sent(self):
        return self._terminal_sent


def read_runtime_events(path, limit=None):
    """读取 JSONL 运行时事件（只读；坏行跳过不崩）。"""
    events = []
    if not path:
        return events
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return events
    if limit is not None and isinstance(limit, int) and limit >= 0:
        events = events[-limit:] if limit else []
    return events


def validate_runtime_sequence(events):
    """校验 schema/run_id 恒定、seq 从 1 连续 +1、event/status 合法。返回 (ok, problems)。"""
    problems = []
    if not events:
        return False, ['empty']
    run_id = events[0].get('run_id')
    for idx, ev in enumerate(events):
        expected = idx + 1
        if ev.get('schema') != SCHEMA:
            problems.append('schema@%d' % idx)
        if ev.get('run_id') != run_id:
            problems.append('run_id@%d' % idx)
        if ev.get('seq') != expected:
            problems.append('seq@%d:got=%r' % (idx, ev.get('seq')))
        if ev.get('status') not in STATUSES:
            problems.append('status@%d' % idx)
        if ev.get('event') not in EVENT_TYPES:
            problems.append('event@%d' % idx)
        for req in REQUIRED_FIELDS:
            if req not in ev:
                problems.append('missing:%s@%d' % (req, idx))
    return (not problems), problems
