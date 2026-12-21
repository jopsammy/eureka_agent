# -*- coding: utf-8 -*-
"""U1 共享账本跨进程锁回归（Wave 5 · L-U1，2026-12-05）。

覆盖：
    1. 跨进程 6×150 append → 0 丢行、无坏行、manifest 与账本一致（默认共享写）。
    2. 锁等待超时 → 显式 `LedgerLockTimeoutError`（非静默）；释放后可再获取。
    3. 持锁进程被终止 → OS 释放 advisory 锁，无死锁。
    4. `EUREKA_LEDGER_SHARED_WRITE=0` → 回退旧行为（不创建锁文件）。
    5. 锁文件默认同目录 + `EUREKA_LEDGER_LOCK_PATH` 覆盖。

仅用 tempfile 临时目录 / 独立子进程；预注入 bridge 桩阻断 `touch_unit` 真实上报，不触共享栈。
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
_FIXTURES_DIR = os.path.join(_REPO_ROOT, "tests", "fixtures", "longrun_soak", "L-U1")

sys.path.insert(0, _MODULE_DIR)

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _stub_bridge() -> None:
    """阻断 touch_unit 真实跨进程上报（不触共享栈）。"""
    pkg_name = "模块0_核适配层"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = []
        sys.modules[pkg_name] = pkg
    stub_name = "模块0_核适配层.u0_http_bridge"
    if stub_name not in sys.modules:
        stub = types.ModuleType(stub_name)
        stub.touch_unit = lambda unit_id: None  # noqa: E731
        sys.modules[stub_name] = stub


_stub_bridge()
import u1_governance_ledger as u1  # noqa: E402


def _run_probe(script_name: str, extra_args=None, timeout: float = 180.0, env_extra=None):
    script = os.path.join(_FIXTURES_DIR, script_name)
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = os.path.join(_REPO_ROOT, "modules") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    if env_extra:
        env.update(env_extra)
    args = [sys.executable, script] + list(extra_args or [])
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=timeout,
        creationflags=NO_WINDOW,
    )


class SharedWriteLockTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ledger = os.path.join(self._tmp.name, "events.jsonl")

    def tearDown(self) -> None:
        # 清理本用例可能导出的环境变量，避免串扰
        for key in (
            "EUREKA_LEDGER_SHARED_WRITE",
            "EUREKA_LEDGER_LOCK_PATH",
            "EUREKA_LEDGER_LOCK_WAIT_S",
        ):
            os.environ.pop(key, None)
        self._tmp.cleanup()

    # ---- 1. 跨进程 0 丢行（GREEN 主判据）----
    def test_cross_process_no_line_loss(self) -> None:
        result = _run_probe(
            "u1_mp_soak.py",
            ["driver", "--procs", "6", "--per-proc", "150", "--shared-write", "1"],
            timeout=180.0,
        )
        self.assertEqual(result.returncode, 0, msg=result.stdout + "\n" + result.stderr)
        summary = json.loads(result.stdout.strip().splitlines()[-1])

        self.assertEqual(summary["expected"], 900)
        self.assertEqual(summary["lost"], 0, msg=json.dumps(summary, ensure_ascii=False))
        self.assertEqual(summary["invalid_lines"], 0, msg=json.dumps(summary, ensure_ascii=False))
        self.assertEqual(summary["distinct_ids"], 900)
        self.assertTrue(summary["manifest_consistent"], msg=json.dumps(summary, ensure_ascii=False))
        self.assertTrue(summary["invariant_ok"])

        # 器械自检：必须是真正多进程写入（6 个不同 worker pid，各自计数 150）
        self.assertEqual(summary["distinct_worker_pids"], 6, msg=json.dumps(summary["workers"], ensure_ascii=False))
        self.assertEqual(
            sorted(w["wrote"] for w in summary["workers"]), [150] * 6
        )

    # ---- 2+3. 超时显式错误 + 崩溃释放（同一 selfcheck 探针）----
    def test_lock_timeout_and_crash_release(self) -> None:
        result = _run_probe("u1_lock_probes.py", ["selfcheck"], timeout=120.0)
        self.assertEqual(result.returncode, 0, msg=result.stdout + "\n" + result.stderr)
        summary = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertTrue(summary["lock_path_default_suffix_ok"], msg=summary)
        self.assertTrue(summary["timeout_holder_acquired"], msg=summary)
        self.assertTrue(summary["timeout_raised"], msg=summary)
        self.assertIsNotNone(summary["timeout_error"])
        self.assertTrue(summary["recovered_after_release"], msg=summary)
        self.assertTrue(summary["crash_released"], msg=summary)
        # 崩溃后应立即（远短于 5s 有界等待）可获取，证明锁已随进程释放
        self.assertIsNotNone(summary["crash_elapsed_s"])
        self.assertLess(summary["crash_elapsed_s"], 5.0, msg=summary)

    # ---- 4. 回退开关：=0 旧行为（不创建锁文件）----
    def test_env_off_falls_back_without_lock_file(self) -> None:
        os.environ["EUREKA_LEDGER_SHARED_WRITE"] = "0"
        u1._append(_event(), self.ledger, update_manifest=False)

        with open(self.ledger, "r", encoding="utf-8") as f:
            lines = [ln for ln in f if ln.strip()]
        self.assertEqual(len(lines), 1)
        self.assertFalse(
            os.path.exists(self.ledger + ".lock"),
            "回退旧行为（SHARED_WRITE=0）不应创建锁文件",
        )

    # ---- 5. 锁路径默认同目录 + env 覆盖 ----
    def test_lock_path_default_and_override(self) -> None:
        os.environ.pop("EUREKA_LEDGER_LOCK_PATH", None)
        self.assertEqual(u1._lock_path_for(self.ledger), self.ledger + ".lock")

        override = os.path.join(self._tmp.name, "custom.lock")
        os.environ["EUREKA_LEDGER_LOCK_PATH"] = override
        self.assertEqual(u1._lock_path_for(self.ledger), override)
        os.environ.pop("EUREKA_LEDGER_LOCK_PATH", None)

    # ---- 默认值与等待解析 ----
    def test_defaults(self) -> None:
        os.environ.pop("EUREKA_LEDGER_SHARED_WRITE", None)
        os.environ.pop("EUREKA_LEDGER_LOCK_WAIT_S", None)
        self.assertTrue(u1._shared_write_enabled(), "默认应开启跨进程锁")
        self.assertEqual(u1._lock_wait_seconds(), 10.0)

        os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "abc"
        self.assertEqual(u1._lock_wait_seconds(), 10.0, "非法值应退默认")
        os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "-3"
        self.assertEqual(u1._lock_wait_seconds(), 10.0, "负值应退默认")
        os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "2.5"
        self.assertEqual(u1._lock_wait_seconds(), 2.5)


def _event() -> dict:
    import uuid
    from datetime import datetime, timezone

    return {
        "event_type": "permission_裁决",
        "checkpoint_ref": "u1-wave5-unit",
        "decision": "allow",
        "rationale": "wave5 L-U1 unit",
        "source": "规则引擎",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


if __name__ == "__main__":
    unittest.main()
