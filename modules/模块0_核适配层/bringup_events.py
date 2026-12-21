# -*- coding: utf-8 -*-
"""bringup 事件发射器（f43 / U0 契约 `eureka-bringup-event/v0.1`）。

定位
----
- 生产侧（dev = `start_dev.py`；未来打包 = launcher）**唯一写者**，纯标准库、append-only JSONL。
- 消费侧（独立启动窗口 / 诊断导出 / 端到端校验器）一律**只读**。
- fail-open：任何 I/O 异常只在本进程内停写并记一条 WARN，**绝不阻断启动主流程**。

契约要点（与 `test_reports/f43/design/U0_bringup_ui_design.md §2` 对齐）
------------------------------------------------------------------
- 文件布局：`<base_dir>/current.json`（指针）+ `<run_id>.jsonl`（本 run 事件）。
- `schema = eureka-bringup-event/v0.1`；`status` 冻结四值 `started / ok / fail / skip`。
- `seq` 从 1 起严格 +1（排序/缺口语义唯一依据）；`elapsed_ms` 来自单调时钟。
- `phase_id` 枚举见 `PHASE_ORDER`（13 个真实阶段 + `run` 元事件）。
- `detail` 不得为空、不得含凭据；`evidence_ref` ≥1 条。
- `run` 级事件（`phase_id=run`）仅 `terminal=True` 的收口事件。

本模块**不写 public/**（V4 未裁；权威 schema 待走 s0601）。
"""
from __future__ import annotations

import datetime
import json
import os
import threading
import time

SCHEMA = 'eureka-bringup-event/v0.1'
RUN_SCHEMA = 'eureka-bringup-run/v0.1'

STATUSES = ('started', 'ok', 'fail', 'skip')

# 13 个真实阶段（顺序 = U0 §2.7 映射表；`run` 为 run 级元事件，不在 phase_order 内）。
PHASE_ORDER = (
    'boot',
    'config_seed',
    'preflight',
    'disk_gate',
    'kernel',
    'bridge',
    'dev_spawn',
    'vite',
    'api',
    'runtime_ports',
    'hsg',
    'ports_ready',
    'renderer_interactive',
)

# f43 robustness2：prebuilt 自动构建阶段（仅 chatbox+prebuilt 的 run 动态注入，
# 不改动全局 13 相序——dev/full 默认分母/行为不变）。
PREBUILT_BUILD_PHASE = 'prebuilt_build'


def phase_order_for(prebuilt=False):
    """返回本次 run 的 phase_order 列表（默认全局 13 相序）。

    `prebuilt=True` 时在 `dev_spawn` 之前插入 `prebuilt_build`；其余情形返回全局相序副本。
    """
    order = list(PHASE_ORDER)
    if prebuilt and PREBUILT_BUILD_PHASE not in order:
        try:
            idx = order.index('dev_spawn')
        except ValueError:  # pragma: no cover - 相序常量缺失时退回尾部
            idx = len(order)
        order.insert(idx, PREBUILT_BUILD_PHASE)
    return order


DETAIL_MAX_CHARS = 500


def _now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')


def _safe_run_id(tag, pid, now=None):
    """run_id 形如 `<tag>@<YYYYMMDDTHHMMSS±HHMM>-<pid>`，文件名安全（无 `:` `#`）。"""
    now = now or datetime.datetime.now().astimezone()
    stamp = now.strftime('%Y%m%dT%H%M%S')
    offset = now.strftime('%z') or '+0000'
    safe_tag = ''.join(c if (c.isalnum() or c in '-_.') else '_' for c in str(tag)) or 'dev'
    return '%s@%s%s-%d' % (safe_tag, stamp, offset, int(pid))


def default_bringup_dir(tag):
    """dev 默认落点：userData/bringup/<tag>/（打包）或 runtime/instances/<tag>/bringup/。"""
    user_data = str(os.environ.get('EUREKA_USER_DATA_DIR') or '').strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                            'bringup', str(tag))
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(root, 'runtime', 'instances', tag, 'bringup')


class BoundedEventRing(object):
    """内存有界环（供多消费者 FIFO 读取；与 JSONL 全量文件互为兄弟）。"""

    def __init__(self, capacity=256):
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity <= 0:
            raise ValueError('capacity 必须为正整数')
        self.capacity = int(capacity)
        self._items = []
        self._lock = threading.Lock()

    def push(self, event):
        with self._lock:
            self._items.append(event)
            if len(self._items) > self.capacity:
                del self._items[:len(self._items) - self.capacity]

    def snapshot(self):
        with self._lock:
            return list(self._items)

    def __len__(self):
        with self._lock:
            return len(self._items)


class BringupEmitter(object):
    """单一写者、线程安全、fail-open 的 bringup 事件发射器。"""

    def __init__(self, tag, offset=0, producer_kind='start_dev', base_dir=None,
                 events_path=None, phase_order=None, log_fn=None,
                 clock=None, ring_capacity=256, current_run=None):
        self.tag = str(tag)
        self.offset = int(offset)
        self.producer_kind = str(producer_kind)
        self._explicit_events_path = events_path
        self._base_dir = (base_dir or os.environ.get('EUREKA_BRINGUP_DIR')
                          or default_bringup_dir(self.tag))
        self.phase_order = tuple(phase_order or PHASE_ORDER)
        self._log = log_fn
        self._clock = clock or time.monotonic
        self.ring = BoundedEventRing(ring_capacity)
        self._lock = threading.Lock()
        self._seq = 0
        self._started = False
        self._terminal_sent = False
        self._broken = False
        self._warned = False
        self._t0 = self._clock()
        self.run_id = None
        self.events_path = None
        self.current_path = None
        self._run_meta = {}
        self._current_run_override = current_run

    # -- 内部 ---------------------------------------------------------------
    def _warn(self, msg):
        if self._warned:
            return
        self._warned = True
        if self._log is not None:
            try:
                self._log('bringup 事件发射器停写（fail-open，不阻断启动）：%s' % msg, 'WARN')
            except Exception:  # noqa: BLE001
                pass

    def _resolve_paths(self):
        if self._explicit_events_path:
            path = os.path.abspath(self._explicit_events_path)
            self._base_dir = os.path.dirname(path)
            return path
        return None

    def _start_run_locked(self, run_meta=None):
        """幂等：解析路径、写 current.json 指针、写 `run started`(seq=1)。须在锁内调用。"""
        if self._started:
            return
        pid = os.getpid()
        self.run_id = _safe_run_id(self.tag, pid)
        explicit = self._resolve_paths()
        if explicit:
            events_path = explicit
        else:
            events_path = os.path.join(self._base_dir, self.run_id + '.jsonl')
        self.events_path = events_path
        self.current_path = os.path.join(self._base_dir, 'current.json')
        os.makedirs(os.path.dirname(events_path), exist_ok=True)
        # 指针文件先指向新 run（尽量原子）。
        try:
            payload = {
                'schema': RUN_SCHEMA,
                'run_id': self.run_id,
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
        meta = dict(run_meta or {})
        meta.setdefault('tag', self.tag)
        meta.setdefault('offset', self.offset)
        meta.setdefault('producer_kind', self.producer_kind)
        meta.setdefault('producer_pid', int(pid))
        meta.setdefault('phase_order', list(self.phase_order))
        self._run_meta = dict(meta)
        self._started = True
        self._seq = 0
        self._seq += 1
        event = self._base_event(
            'run', 'started',
            'tag=%s offset=%s producer=%s' % (self.tag, self.offset, self.producer_kind),
            ['producer_pid=%d' % meta['producer_pid']],
            terminal=False, run=meta)
        self._write_locked(event)

    def _base_event(self, phase_id, status, detail, evidence_ref, error_code=None,
                    degraded=False, degraded_reasons=None, terminal=False,
                    attempt=None, fatal=None, run=None):
        if status not in STATUSES:
            raise ValueError('非法 status（冻结四值）：%r' % (status,))
        if not detail or not str(detail).strip():
            detail = '%s %s' % (phase_id, status)
        detail = str(detail)[:DETAIL_MAX_CHARS]
        refs = [str(r) for r in (evidence_ref or []) if str(r).strip()]
        if not refs:
            refs = ['phase:%s' % phase_id]
        esc = error_code
        if status == 'fail' and not esc:
            esc = 'internal_error'
        event = {
            'schema': SCHEMA,
            'run_id': self.run_id,
            'seq': self._seq,
            'ts': _now_iso(),
            'elapsed_ms': max(0, int((self._clock() - self._t0) * 1000)),
            'phase_id': phase_id,
            'status': status,
            'detail': detail,
            'evidence_ref': refs,
            'error_code': esc,
            'degraded': bool(degraded),
            'terminal': bool(terminal),
        }
        if degraded and degraded_reasons:
            event['degraded_reasons'] = [str(x) for x in degraded_reasons]
        if fatal is not None:
            event['fatal'] = bool(fatal)
        if attempt is not None:
            event['attempt'] = int(attempt)
        if run is not None:
            event['run'] = run
        return event

    def _write_locked(self, event):
        try:
            with open(self.events_path, 'a', encoding='utf-8') as fh:
                fh.write(json.dumps(event, ensure_ascii=False) + '\n')
                fh.flush()
        except OSError as exc:
            self._warn('事件写入失败：%s' % exc)
            self._broken = True
        self.ring.push(event)

    # -- 公开 API -----------------------------------------------------------
    def start_run(self, producer_pid=None, isolation=None, kernel_backend=None):
        """幂等开始 run 并写 `run started`（seq=1）。fail-open。"""
        with self._lock:
            try:
                meta = {
                    'tag': self.tag,
                    'offset': self.offset,
                    'producer_kind': self.producer_kind,
                    'producer_pid': int(producer_pid or os.getpid()),
                    'phase_order': list(self.phase_order),
                }
                if isolation:
                    meta['isolation'] = str(isolation)
                if kernel_backend:
                    meta['kernel_backend'] = str(kernel_backend)
                self._start_run_locked(run_meta=meta)
            except Exception as exc:  # noqa: BLE001 —— fail-open
                self._warn('%s: %s' % (type(exc).__name__, exc))

    def emit(self, phase_id, status, detail, evidence_ref=None, error_code=None,
             degraded=False, degraded_reasons=None, attempt=None, fatal=None):
        """写一条阶段事件；`phase_id=run` 且 terminal 收口请用 `finish`。fail-open。"""
        with self._lock:
            try:
                self._start_run_locked()
                self._seq += 1
                event = self._base_event(
                    phase_id, status, detail, evidence_ref, error_code=error_code,
                    degraded=degraded, degraded_reasons=degraded_reasons,
                    terminal=False, attempt=attempt, fatal=fatal)
                self._write_locked(event)
                return event
            except Exception as exc:  # noqa: BLE001
                self._warn('%s: %s' % (type(exc).__name__, exc))
                return None

    def finish(self, status, detail, evidence_ref=None, error_code=None,
               degraded=False, degraded_reasons=None, run_status=None):
        """写 `run terminal` 收口事件（`phase_id=run`, `terminal=True`）。fail-open。"""
        with self._lock:
            try:
                self._start_run_locked()
                if self._terminal_sent:
                    return None
                self._seq += 1
                run = dict(self._run_meta) if self._run_meta else {
                    'tag': self.tag,
                    'offset': self.offset,
                    'producer_kind': self.producer_kind,
                    'producer_pid': os.getpid(),
                }
                if run_status:
                    run['status'] = str(run_status)
                event = self._base_event(
                    'run', status, detail, evidence_ref, error_code=error_code,
                    degraded=degraded, degraded_reasons=degraded_reasons,
                    terminal=True, run=run)
                self._write_locked(event)
                self._terminal_sent = True
                return event
            except Exception as exc:  # noqa: BLE001
                self._warn('%s: %s' % (type(exc).__name__, exc))
                return None

    def is_broken(self):
        return self._broken

    def is_terminal_sent(self):
        return self._terminal_sent


def read_events(path, limit=None):
    """读取 JSONL 事件（只读；坏行跳过不崩）。返回 list（按文件顺序）。"""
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


def tail_events(path, capacity=64):
    """有界 FIFO 读取（最近 capacity 条）；与 `read_events` 全量互为正交视角。"""
    return read_events(path, limit=capacity)


def validate_sequence(events):
    """校验 seq 从 1 连续单调 +1、run_id 恒定、schema 一致。返回 (ok, problems)。"""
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
    return (not problems), problems
