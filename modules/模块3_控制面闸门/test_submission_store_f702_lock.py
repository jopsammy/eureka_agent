# -*- coding: utf-8 -*-
"""F702 D2 叶C：submission 账本跨进程写锁红先证。

红先证两跑：
- 例1（反事实/红线）：把 `_interprocess_write_lock` 换成 no-op，多个独立 store
  并发推进同一 submission ⇒ 预期出现重复 sequence（未复现则如实 skip）。
- 例2（真锁 GREEN）：同负载下 sequence 严格 1..N 连续唯一，最终状态合法。
- 例3（跨进程）：两个 python 子进程各推进同一账本；RED 臂（no-op）尝试复现，
  GREEN 臂（真锁）断言无 dup/gap；跨进程 RED 难稳定复现时如实记录。
- 例4（幂等）：并发重复 submit 同 content_hash 只落 1 条 accepted；不同 hash 抛错。
"""

import contextlib
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

_MODULE_DIR = Path(__file__).resolve().parent
_ROOT = _MODULE_DIR.parent.parent
for _entry in (str(_ROOT), str(_MODULE_DIR.parent)):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

from 模块3_控制面闸门.submission_store import SubmissionStore, SubmissionStoreError  # noqa: E402

_JOIN_TIMEOUT = 60.0
_CHILD_TIMEOUT = 120.0


def _payload(submission_id: str, **overrides):
    payload = {
        "submission_id": submission_id,
        "submission_type": "contract",
        "target": "sandbox/public/example.json",
        "what": "写入测试内容",
    }
    payload.update(overrides)
    return payload


def _noop_lock(self):
    return contextlib.nullcontext()


def _seed_decision_approved(events_path: str, submission_id: str) -> None:
    store = SubmissionStore(events_path)
    store.submit(_payload(submission_id))
    store.ask_question(submission_id)
    store.decide(submission_id, "allow", "ok")


def _ledger_sequences(events_path: str, submission_id: str):
    sequences = []
    with open(events_path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except (ValueError, TypeError):
                continue
            if not isinstance(event, dict):
                continue
            if event.get("submission_id") == submission_id and isinstance(event.get("sequence"), int):
                sequences.append(event["sequence"])
    return sequences


def _accepted_lines(events_path: str, submission_id: str):
    count = 0
    with open(events_path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("submission_id") == submission_id and event.get("event_type") == "accepted":
                count += 1
    return count


class _Racer:
    def __init__(self, store, action, results):
        self.store = store
        self.action = action
        self.results = results

    def __call__(self):
        try:
            self.action(self.store)
            self.results.append("ok")
        except SubmissionStoreError as exc:
            self.results.append("err:%s" % exc)
        except Exception as exc:  # 不静默：非预期异常如实计数
            self.results.append("unexpected:%r" % exc)


def _run_racers(racers):
    results = []
    barrier = threading.Barrier(len(racers), timeout=10)
    threads = []

    def _wrap(racer):
        barrier.wait()
        racer()

    for racer in racers:
        thread = threading.Thread(target=_wrap, args=(racer,), daemon=True)
        threads.append(thread)

    for thread in threads:
        thread.start()
    deadline = time.time() + _JOIN_TIMEOUT
    for thread in threads:
        remaining = max(0.0, deadline - time.time())
        thread.join(timeout=remaining)
        if thread.is_alive():
            raise AssertionError("并发线程未在 %ss 内结束（可能在锁上挂死）" % _JOIN_TIMEOUT)
    for thread in threads:
        assert thread.ident is not None
    return results


class InProcessLockTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.events_path = str(Path(self.temp_dir.name) / "submission_events.jsonl")
        self.sid = "f702-inproc"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_noop_lock_reproduces_duplicate_sequence(self):
        """例1 RED：无跨进程锁时并发 dispatch ⇒ 出现重复 sequence。"""
        observed_dups = None
        for attempt in range(3):
            sid = "%s-%d" % (self.sid, attempt)
            _seed_decision_approved(self.events_path, sid)
            stores = [SubmissionStore(self.events_path) for _ in range(8)]
            actions = [
                _Racer(store, lambda s, target=sid: s.dispatch_started(target, "geass", "child"), [])
                for store in stores
            ]
            with mock.patch.object(SubmissionStore, "_interprocess_write_lock", new=_noop_lock):
                results = _run_racers(actions)
            sequences = _ledger_sequences(self.events_path, sid)
            duplicates = len(sequences) - len(set(sequences))
            print("[RED] attempt=%d sequences=%r duplicates=%d results=%r"
                  % (attempt, sequences, duplicates, results))
            if duplicates > 0:
                observed_dups = (sid, sequences)
                break
        if observed_dups is None:
            self.skipTest("无锁臂在 3 次尝试内未复现 dup（如实记录，不伪造）")
        sequences = observed_dups[1]
        self.assertGreater(len(sequences), len(set(sequences)))
        self.assertNotEqual(sequences, list(range(1, len(sequences) + 1)))

    def test_02_real_lock_keeps_sequence_contiguous_and_unique(self):
        """例2 GREEN：真锁下 sequence 严格 1..N 连续唯一，最终状态合法。"""
        _seed_decision_approved(self.events_path, self.sid)
        self.assertEqual(_ledger_sequences(self.events_path, self.sid), [1, 2, 3])

        stores = [SubmissionStore(self.events_path) for _ in range(8)]
        _run_racers([
            _Racer(store, lambda s: s.dispatch_started(self.sid, "geass", "child"), [])
            for store in stores
        ])
        self.assertEqual(_ledger_sequences(self.events_path, self.sid), [1, 2, 3, 4])

        _run_racers([
            _Racer(store, lambda s: s.execution_started(self.sid), [])
            for store in stores
        ])
        self.assertEqual(_ledger_sequences(self.events_path, self.sid), [1, 2, 3, 4, 5])

        _run_racers([
            _Racer(store, lambda s: s.report_execution(self.sid, True, ["md5:ok"]), [])
            for store in stores
        ])
        sequences = _ledger_sequences(self.events_path, self.sid)
        self.assertEqual(sequences, [1, 2, 3, 4, 5, 6])
        self.assertEqual(len(sequences), len(set(sequences)))

        restored = SubmissionStore(self.events_path)
        snapshot = restored.snapshot(self.sid)
        self.assertEqual(snapshot["status"], "execution_succeeded")
        self.assertEqual(snapshot["version"], 6)
        self.assertEqual(restored.load_report["repairs"], 0)

    def test_04_idempotent_concurrent_submit(self):
        """例4：并发重复 submit 同 hash 只落 1 条 accepted；不同 hash 抛错。"""
        stores = [SubmissionStore(self.events_path) for _ in range(6)]
        payload = _payload("f702-idem")
        _run_racers([
            _Racer(store, lambda s: s.submit(dict(payload)), [])
            for store in stores
        ])
        self.assertEqual(_accepted_lines(self.events_path, "f702-idem"), 1)
        sequences = _ledger_sequences(self.events_path, "f702-idem")
        self.assertEqual(sequences, [1])
        self.assertEqual(SubmissionStore(self.events_path).snapshot("f702-idem")["version"], 1)

        conflicting = SubmissionStore(self.events_path)
        with self.assertRaises(SubmissionStoreError):
            conflicting.submit(_payload("f702-idem", what="不同内容"))
        self.assertEqual(_accepted_lines(self.events_path, "f702-idem"), 1)
        self.assertEqual(_ledger_sequences(self.events_path, "f702-idem"), [1])


_CHILD_SCRIPT = textwrap.dedent(
    """
    import contextlib
    import json
    import os
    import sys
    import time

    sys.path.insert(0, sys.argv[5])
    if os.environ.get("F702_NOOP_LOCK") == "1":
        import submission_store
        submission_store.SubmissionStore._interprocess_write_lock = (
            lambda self: contextlib.nullcontext()
        )
    from submission_store import SubmissionStore, SubmissionStoreError

    ledger = sys.argv[1]
    attempts = int(sys.argv[2])
    marker = sys.argv[3]
    sid = sys.argv[4]

    NEXT = {
        "decision_approved": lambda store: store.dispatch_started(sid, "geass", "child_x"),
        "dispatching": lambda store: store.execution_started(sid),
        "executing": lambda store: store.report_execution(sid, True, ["md5:ok"]),
    }

    print("ready", flush=True)
    while not os.path.exists(marker):
        time.sleep(0.002)

    written = 0
    skipped = 0
    errors = 0
    for _ in range(attempts):
        store = SubmissionStore(ledger)
        try:
            status = store.snapshot(sid)["status"]
        except SubmissionStoreError:
            skipped += 1
            continue
        action = NEXT.get(status)
        if action is None:
            skipped += 1
            continue
        try:
            action(store)
            written += 1
        except SubmissionStoreError:
            errors += 1
    print(json.dumps({"written": written, "skipped": skipped, "errors": errors}), flush=True)
    """
)


class CrossProcessLockTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.events_path = str(self.base / "submission_events.jsonl")
        self.marker = str(self.base / "go.marker")
        self.script_path = self.base / "f702_child.py"
        self.script_path.write_text(_CHILD_SCRIPT, encoding="utf-8")
        self.created = []

    def tearDown(self):
        for proc in self.created:
            if proc.poll() is None:
                proc.kill()
        self.temp_dir.cleanup()

    def _spawn(self, sid, attempts, noop):
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        if noop:
            env["F702_NOOP_LOCK"] = "1"
        proc = subprocess.Popen(
            [
                sys.executable,
                str(self.script_path),
                self.events_path,
                str(attempts),
                self.marker,
                sid,
                str(_MODULE_DIR),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.created.append(proc)
        return proc

    @staticmethod
    def _wait_ready(proc, timeout):
        box = {}

        def _read():
            try:
                box["line"] = proc.stdout.readline()
            finally:
                box["done"] = True

        thread = threading.Thread(target=_read, daemon=True)
        thread.start()
        deadline = time.time() + timeout
        while not box.get("done") and time.time() < deadline:
            time.sleep(0.01)
        if not box.get("done"):
            proc.kill()
            raise AssertionError("子进程未在 %ss 内输出 ready" % timeout)
        if box.get("line", "").strip() != "ready":
            stderr = proc.stderr.read()
            raise AssertionError("子进程启动失败: %r stderr=%r" % (box.get("line"), stderr))

    def _run_children(self, sid, attempts, children, noop):
        procs = [self._spawn(sid, attempts, noop) for _ in range(children)]
        for proc in procs:
            self._wait_ready(proc, _CHILD_TIMEOUT)
        Path(self.marker).write_text("go", encoding="utf-8")
        results = []
        for proc in procs:
            try:
                out, err = proc.communicate(timeout=_CHILD_TIMEOUT)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise AssertionError("子进程未在 %ss 内结束" % _CHILD_TIMEOUT)
            if proc.returncode != 0:
                raise AssertionError("子进程退出码 %s: %s" % (proc.returncode, err))
            lines = [line for line in out.splitlines() if line.strip()]
            results.append(json.loads(lines[-1]))
        return results

    def test_03_cross_process_real_lock_no_dup_no_gap(self):
        """例3 GREEN：两进程并发推进同一 submission，真锁下无 dup/gap。"""
        sid = "f702-xproc"
        _seed_decision_approved(self.events_path, sid)
        results = self._run_children(sid, attempts=5, children=2, noop=False)
        print("[GREEN xproc] results=%r" % (results,))
        sequences = _ledger_sequences(self.events_path, sid)
        self.assertEqual(sequences, [1, 2, 3, 4, 5, 6])
        self.assertEqual(len(sequences), len(set(sequences)))
        self.assertEqual(SubmissionStore(self.events_path).snapshot(sid)["status"], "execution_succeeded")

    def test_03b_cross_process_noop_lock_reports_honestly(self):
        """例3 RED（跨进程）：no-op 锁臂尝试复现 dup；未复现如实 skip。"""
        sid = "f702-xproc-noop"
        _seed_decision_approved(self.events_path, sid)
        results = self._run_children(sid, attempts=5, children=3, noop=True)
        sequences = _ledger_sequences(self.events_path, sid)
        duplicates = len(sequences) - len(set(sequences))
        print("[RED xproc] sequences=%r duplicates=%d results=%r"
              % (sequences, duplicates, results))
        if duplicates == 0:
            self.skipTest("跨进程无锁臂未复现 dup（如实记录，不伪造）")
        self.assertGreater(duplicates, 0)


if __name__ == "__main__":
    unittest.main()
