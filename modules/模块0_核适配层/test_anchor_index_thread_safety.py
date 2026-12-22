# -*- coding: utf-8 -*-
"""Thread-safety red-first tests for the persistent anchor index (HSG snapshot).

Real-machine feedback (2026-12-22): ``GET /api/hsg/snapshot`` surfaced

    ProgrammingError: SQLite objects created in a thread can only be used in
    that same thread

because ``ShardedIndex`` opened its SQLite connections in the init thread while
the bridge HTTP handler thread calls ``rows()`` and the governance consumer
thread calls ``upsert()`` / ``delete()``.

RED (pre-fix) evidence is recorded in the change document
``archive/epoch-1-trae/documents/20261222_模块0_HSG索引跨线程修复.md``:
before the fix the cross-thread test failed with the ProgrammingError above and
the snapshot test degraded to 503 with that error in ``coverage.index.last_error``.

Run directly (unittest):
    python test_anchor_index_thread_safety.py
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_anchor_index as idx  # noqa: E402

WALL_S = 120.0
_STARTED = time.monotonic()

_ENV_KEYS = (
    "EUREKA_ANCHOR_PENDING",
    "EUREKA_ANCHOR_INDEX_DIR",
    "EUREKA_HSG_LEAF_PROVIDER",
    "EUREKA_ANCHOR_D2",
)


def _clamp() -> None:
    elapsed = time.monotonic() - _STARTED
    if elapsed > WALL_S:
        raise AssertionError("code-level wall exceeded (%.1fs >= %.0fs)" % (elapsed, WALL_S))


def _row(name: str, *, body: str = "body", status: str = "declared") -> dict:
    anchor_id = "thread_safety::%s" % name
    path = "docs/thread_safety_%s.md" % name
    digest = hashlib.sha256(("%s:%s" % (body, name)).encode("utf-8")).hexdigest()
    return {
        "anchor_id": anchor_id,
        "path": path,
        "scope": "unscoped",
        "claim_type": "custom",
        "status": status,
        "body_hash": "sha256:" + digest,
        "content_oid": None,
        "generation": 1,
        "origin": "declared",
        "source_state": "FRESH",
    }


def _call_in_thread(fn, timeout: float = 20.0) -> dict:
    box: dict = {}

    def target() -> None:
        try:
            box["result"] = fn()
        except BaseException as exc:  # noqa: BLE001 — surfaced by the test assertion
            box["error"] = exc

    worker = threading.Thread(target=target, daemon=True, name="anchor-index-worker")
    worker.start()
    worker.join(timeout)
    if worker.is_alive():
        raise AssertionError("worker thread did not finish within %.1fs" % timeout)
    return box


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        _clamp()
        self._env_backup = {key: os.environ.get(key) for key in _ENV_KEYS}
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        with bridge._ANCHOR_INDEX_LOCK:
            self._state_backup = dict(bridge._ANCHOR_INDEX_STATE)
            bridge._ANCHOR_INDEX_STATE.clear()
            bridge._ANCHOR_INDEX_STATE.update(
                {"enabled": True, "degraded": False, "last_error": None}
            )
        self._backend_backup = bridge._ANCHOR_INDEX_BACKEND
        self._adapter_backup = bridge._ANCHOR_INDEX_ADAPTER
        self._leaf_backup = bridge._HSG_LEAF_PROVIDER_STATUS
        self._d2_backup = bridge._get_anchor_d2
        self._tmpdirs: list[str] = []
        self._backends: list[object] = []

    def tearDown(self) -> None:
        for key, value in self._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        bridge._ANCHOR_INDEX_BACKEND = self._backend_backup
        bridge._ANCHOR_INDEX_ADAPTER = self._adapter_backup
        bridge._HSG_LEAF_PROVIDER_STATUS = self._leaf_backup
        bridge._get_anchor_d2 = self._d2_backup
        with bridge._ANCHOR_INDEX_LOCK:
            bridge._ANCHOR_INDEX_STATE.clear()
            bridge._ANCHOR_INDEX_STATE.update(self._state_backup)
        for backend in self._backends:
            close = getattr(backend, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:  # noqa: BLE001 — cleanup must not mask the verdict
                    pass
        for tmpdir in self._tmpdirs:
            shutil.rmtree(tmpdir, ignore_errors=True)
        _clamp()

    def _new_backend(self, **kwargs):
        tmpdir = tempfile.mkdtemp(prefix="anchor_index_threads_")
        self._tmpdirs.append(tmpdir)
        backend = idx.open_index(idx.CACHE_LIMIT_DEFAULT + 1, tmpdir, **kwargs)
        self._backends.append(backend)
        return backend


class TestCrossThreadBackend(_Base):
    def test_rows_upsert_delete_from_other_thread(self) -> None:
        backend = self._new_backend()
        main_row = _row("main")
        backend.upsert(main_row)  # created + written on the init thread

        def worker() -> dict:
            seen_before = backend.rows()
            backend.upsert(_row("worker"))
            removed = backend.delete(main_row["anchor_id"])
            seen_after = backend.rows()
            return {
                "seen_before": seen_before,
                "removed": removed,
                "seen_after": seen_after,
                "total": len(backend),
            }

        box = _call_in_thread(worker)
        self.assertNotIn(
            "error", box,
            "cross-thread backend access raised: %r" % (box.get("error"),),
        )
        result = box["result"]
        self.assertNotIn(
            "ProgrammingError", repr(result),
            "result should carry rows, not an embedded sqlite error",
        )
        self.assertEqual([row["anchor_id"] for row in result["seen_before"]],
                         [main_row["anchor_id"]])
        self.assertTrue(result["removed"])
        self.assertEqual([row["anchor_id"] for row in result["seen_after"]],
                         ["thread_safety::worker"])
        self.assertEqual(result["total"], 1)
        # The init thread can still read after the worker used the same connections.
        self.assertEqual(len(backend.rows()), 1)

    def test_snapshot_from_other_thread_uses_index(self) -> None:
        backend = self._new_backend()
        bridge._install_anchor_index_runtime(backend)
        bridge._get_anchor_d2 = lambda: None
        adapter = bridge._ANCHOR_INDEX_ADAPTER
        adapter.upsert(_row("main"))

        def worker():
            adapter.upsert(_row("worker"))
            return bridge.hsg_snapshot_payload({"session_id": "ses_thread"})

        box = _call_in_thread(worker)
        self.assertNotIn(
            "error", box,
            "snapshot worker raised: %r" % (box.get("error"),),
        )
        status, payload = box["result"]
        coverage = payload.get("coverage") or {}
        index_block = coverage.get("index") or {}
        self.assertEqual(status, 200, "snapshot degraded: %r" % (payload,))
        self.assertEqual(payload.get("source"), "index")
        self.assertEqual(payload.get("session_id"), "ses_thread")
        self.assertEqual(len(payload.get("anchors") or []), 2)
        self.assertFalse(bool(index_block.get("last_error")),
                         "coverage.index.last_error must be empty: %r" % (index_block,))
        self.assertFalse(bool(index_block.get("degraded")))
        self.assertFalse(bool((payload.get("status") or {}).get("index_degraded")))
        status_block = bridge.anchor_index_status()
        self.assertFalse(bool(status_block.get("degraded")))
        self.assertFalse(bool(status_block.get("last_error")))


class TestConcurrentStress(_Base):
    def test_concurrent_upsert_rows_delete(self) -> None:
        workers = 8
        updates_per_worker = 4
        base_rows = 40
        delete_rows = workers
        backend = self._new_backend(shards=4)

        for i in range(base_rows):
            backend.upsert(_row("base_%02d" % i))
        delete_ids = []
        for t in range(workers):
            delete_row = _row("del_%02d" % t)
            delete_ids.append(delete_row["anchor_id"])
            backend.upsert(delete_row)

        deadline = time.monotonic() + 60.0
        errors: list[tuple[int, BaseException]] = []
        outcomes: list[dict] = [{} for _ in range(workers)]
        errors_lock = threading.Lock()

        def run(worker_id: int) -> None:
            ops = 0
            try:
                for k in range(updates_per_worker):
                    if time.monotonic() > deadline:
                        raise AssertionError("stress deadline exceeded")
                    backend.upsert(_row("upd_%d_%d" % (worker_id, k), body="v%d" % k))
                    ops += 1
                if time.monotonic() > deadline:
                    raise AssertionError("stress deadline exceeded")
                fetched = backend.get_anchor("thread_safety::upd_%d_0" % worker_id)
                ops += 1
                if time.monotonic() > deadline:
                    raise AssertionError("stress deadline exceeded")
                all_rows = backend.rows()
                ops += 1
                if time.monotonic() > deadline:
                    raise AssertionError("stress deadline exceeded")
                root = backend.root_hash()
                ops += 1
                if time.monotonic() > deadline:
                    raise AssertionError("stress deadline exceeded")
                removed = backend.delete(delete_ids[worker_id])
                ops += 1
                outcomes[worker_id] = {
                    "ops": ops,
                    "fetched": fetched,
                    "row_count": len(all_rows),
                    "root": root,
                    "removed": removed,
                }
            except BaseException as exc:  # noqa: BLE001 — collected for assertion
                with errors_lock:
                    errors.append((worker_id, exc))

        threads = [
            threading.Thread(target=run, args=(t,), daemon=True,
                             name="anchor-stress-%d" % t)
            for t in range(workers)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(max(0.1, deadline - time.monotonic()))
        alive = [thread.name for thread in threads if thread.is_alive()]
        self.assertEqual(alive, [], "stress threads still alive past deadline: %r" % (alive,))
        self.assertEqual(
            errors, [],
            "concurrent ops raised: %r" % [(w, repr(e)) for w, e in errors],
        )

        total_ops = sum(item.get("ops", 0) for item in outcomes)
        self.assertLessEqual(total_ops, 100)
        self.assertEqual(total_ops, workers * (updates_per_worker + 4))
        for t, item in enumerate(outcomes):
            self.assertTrue(item["removed"], "worker %d delete did not remove" % t)
            self.assertIsNotNone(item["fetched"], "worker %d get_anchor lost row" % t)
            self.assertTrue(str(item["root"]).startswith("sha256:"))

        expected_rows = base_rows + workers * updates_per_worker
        final_rows = backend.rows()
        final_ids = {row["anchor_id"] for row in final_rows}
        self.assertEqual(len(final_rows), expected_rows)
        self.assertEqual(len(final_ids), expected_rows)
        self.assertEqual(len(backend), expected_rows)
        for t in range(workers):
            self.assertNotIn(delete_ids[t], final_ids)
            for k in range(updates_per_worker):
                self.assertIn("thread_safety::upd_%d_%d" % (t, k), final_ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
