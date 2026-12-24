# -*- coding: utf-8 -*-
"""F21 R10 W10-5 独立桥看护 launcher 套件（通道 A；红先证两跑制；资源护栏内建）。

变更档：.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md
依据：F21×F20 episode B §10.2-3 共识（(b) 独立桥看护）；复用 bridge_guardian。

钉住的判据：
- S1（红主断言·改前红）：env 消毒——实例偏移族键全剔除、host/port/bind_mode=strict/
  PYTHONPATH 强制、核目标与容量键保留；extra 可回注 sidecar（测试钩子）但不可覆写
  强制键。
- S2：guard pidfile 原子写/读/清（损坏 → None，不伪造；无 .tmp 残留）。
- S3（注入式）：stop_flow——仅 guard pidfile 存在才动作；先 guard 后桥的顺序；
  端口不匹配/ sidecar 缺席均不杀桥（防误杀他栈桥）。
- S4：status_report——guard 存活 + healthz 解包（{"data":{}} 外层）+ sidecar pid 对账。
- S5（隔离真进程冒烟，测试口）：起看护 → 桥就绪（healthz + bridgeCounters）→
  **精确杀桥 PID（非树杀）** → 看护自动重起（sidecar pid 更替）→ --status 对账 →
  --stop 停净（guard/桥双亡 + pidfile 清除）。
- S6：双看护拒绝（已有活 pidfile → run_guard 返回 3，fail-loud 不重复拉起）。
- I7 器械自检：S5 各步以真实 pid/healthz/sidecar 更替为发生性证据；进程类自检含
  「目标 PID 真死/真活」。资源护栏：RSS < 1GB、系统 avail > 6GB，违例立即断言停手。

mock 边界：S1~S4 全注入无副作用；S5 仅用隔离随机口 + 隔离落点（tmp），不碰 8770、
不碰任何现役栈；子进程一律 creationflags=0x08000000。

运行：python -m pytest modules/模块0_核适配层/test_u0_bridge_standalone.py -v
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_bridge_standalone as standalone  # noqa: E402
from 模块0_核适配层 import b7_shared_guard as _b7_shared_guard  # noqa: E402

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # 硬约束：subprocess 必带 CREATE_NO_WINDOW
_B7_GUARD_BEFORE: dict = {}


def setup_module(module):  # noqa: ARG001 - pytest xunit 钩子
    """防回归守卫：本模块会起真实桥（宿主 B7 worker）；清空测试 PID + 快照真实锁（归因感知）。"""
    _b7_shared_guard.module_guard_hooks()[0](_B7_GUARD_BEFORE)


def teardown_module(module):  # noqa: ARG001 - pytest xunit 钩子
    # 外部/产品写入（pid 非本测试登记）记 external 不失败；仅本测试 PID 写入失败。
    _b7_shared_guard.module_guard_hooks()[1](_B7_GUARD_BEFORE)


def _resource_guard(tag: str) -> None:
    """资源护栏（整机重启事故后硬约束）：记录并强制 RSS / 系统 avail 上下限。"""
    if psutil is None:
        return
    rss = psutil.Process(os.getpid()).memory_info().rss
    avail = psutil.virtual_memory().available
    print("[I7-res] %s rssMB=%.1f sysAvailGB=%.2f" % (tag, rss / 1e6, avail / 1e9))
    assert rss < 1e9, "资源护栏：本进程 RSS %.0fMB 超 1GB，停手上报" % (rss / 1e6)
    assert avail > 6e9, "资源护栏：系统 avail %.2fGB < 6GB，停手上报" % (avail / 1e9)


def _free_port() -> int:
    sock = socket.socket()
    try:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]
    finally:
        sock.close()


def _taskkill(pid: int) -> None:
    """精确单 PID 强杀（**不 /T**）——S5 模拟「过渡期精确杀旧桥 PID」。"""
    subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                   capture_output=True, creationflags=_CREATE_NO_WINDOW)


def _healthz(port: int, timeout: float = 3.0):
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:%d/healthz" % port, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 —— 不可达按不健康呈现
        return None
    return None


def _wait_until(pred, timeout_s: float, interval_s: float = 0.25):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            value = pred()
        except Exception:  # noqa: BLE001
            value = None
        if value:
            return value
        time.sleep(interval_s)
    return None


# ---- S1：env 消毒矩阵（红主断言） --------------------------------------------------


class TestS1EnvSanitize(unittest.TestCase):
    def test_s1_strips_instance_family_and_forces_shared_addressing(self) -> None:
        base = {
            "EUREKA_SPECTRUM_OFFSET": "100",
            "EUREKA_INSTANCE_TAG": "dev-100",
            "EUREKA_SELF_ITERATION": "1",
            "EUREKA_BRIDGE_SIDECAR_PATH": "C:/x/inst.json",
            "EUREKA_BRIDGE_LOG_DIR": "C:/x/logs",
            "EUREKA_BRIDGE_STDERR_PATH": "C:/x/err.log",
            "EUREKA_RUNTIME_PORTS_FILE": "C:/x/rp.json",
            "EUREKA_LEDGER_PATH": "C:/x/events.jsonl",
            "EUREKA_SUBMISSION_LEDGER_PATH": "C:/x/subs.jsonl",
            "EUREKA_BRIDGE_BASE_URL": "http://127.0.0.1:8888",
            "EUREKA_BRIDGE_HOST": "0.0.0.0",
            "EUREKA_BRIDGE_PORT": "8888",
            "EUREKA_BRIDGE_BIND_MODE": "scan",
            "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:4096",
            "EUREKA_BRIDGE_MAX_WORKERS": "24",
            "PATH": "C:/Windows",
        }
        env = standalone.sanitize_bridge_env(base, 8770)
        forced_keys = {"EUREKA_BRIDGE_HOST", "EUREKA_BRIDGE_PORT", "EUREKA_BRIDGE_BIND_MODE"}
        for key in standalone.INSTANCE_ENV_KEYS:
            if key in forced_keys:
                continue  # 强制键：原值剔除后以新值回写（下方逐一断言新值）
            self.assertNotIn(key, env, f"S1 红断言：实例族键 {key} 应被剔除")
        self.assertEqual(env["EUREKA_BRIDGE_HOST"], "127.0.0.1", "S1：host 强制回环")
        self.assertEqual(env["EUREKA_BRIDGE_PORT"], "8770", "S1：port 强制为期望口")
        self.assertEqual(env["EUREKA_BRIDGE_BIND_MODE"], "strict",
                         "S1：共享模式强制严格绑定（禁扫描回退）")
        self.assertEqual(env["PYTHONPATH"], standalone._MODULES_DIR,
                         "S1：PYTHONPATH 强制 modules 包根")
        self.assertEqual(env["EUREKA_KERNEL_BASE_URL"], "http://127.0.0.1:4096",
                         "S1：核目标沿用调用者（不前移/不猜测）")
        self.assertEqual(env["EUREKA_BRIDGE_MAX_WORKERS"], "24",
                         "S1：容量族键保留（非实例偏移族）")
        self.assertEqual(env["PATH"], "C:/Windows", "S1：无关键原样保留")
        # I7 器械自检：强制路径为真实 modules 包根与真实桥模块
        self.assertTrue(os.path.isdir(standalone._MODULES_DIR), "I7：modules 包根应存在")
        self.assertTrue(os.path.isfile(os.path.join(standalone._MODULE_DIR, "u0_http_bridge.py")),
                        "I7：桥模块应存在于消毒后 PYTHONPATH 源")

    def test_s1_extra_reinject_allowed_but_forced_keys_win(self) -> None:
        env = standalone.sanitize_bridge_env({}, 8770, extra={
            "EUREKA_BRIDGE_PORT": "9999",
            "EUREKA_BRIDGE_BIND_MODE": "scan",
            "EUREKA_BRIDGE_SIDECAR_PATH": "C:/t/s.json",
            "EUREKA_LEDGER_PATH": "C:/t/events.jsonl",
            "FOO": "1",
        })
        self.assertEqual(env["EUREKA_BRIDGE_PORT"], "8770", "S1：extra 不得覆写强制口")
        self.assertEqual(env["EUREKA_BRIDGE_BIND_MODE"], "strict", "S1：extra 不得覆写绑定模式")
        self.assertEqual(env["EUREKA_BRIDGE_SIDECAR_PATH"], "C:/t/s.json",
                         "S1：extra 可回注隔离 sidecar（测试/运维钩子）")
        self.assertEqual(env["EUREKA_LEDGER_PATH"], "C:/t/events.jsonl",
                         "S1：extra 可回注隔离账本落点")
        self.assertEqual(env["FOO"], "1", "S1：extra 普通键注入")

    def test_s1_resolve_ledger_env_reinjects_only_for_dedicated_bridge(self) -> None:
        """D1（2026-11-28）红断言：剥账本后必须按语义回注（不回落隐式全局）。

        独占桥（full 隔离 / self-iteration）→ 回注本实例账本三键；
        共享桥（默认）→ 不回注（共享作用域=全局，禁把某实例账本交给共享桥）。
        """
        full = {
            "EUREKA_ISOLATION": "full",
            "EUREKA_SUBMISSION_LEDGER_PATH": "D:/inst/dev-150/submission_events.jsonl",
            "EUREKA_LEDGER_PATH": "D:/inst/dev-150/events.jsonl",
            "EUREKA_INSTANCE_TAG": "dev-150",
        }
        out = standalone.resolve_ledger_env(full)
        self.assertEqual(out.get("EUREKA_SUBMISSION_LEDGER_PATH"),
                         "D:/inst/dev-150/submission_events.jsonl",
                         "D1 红断言：full 隔离桥必须回注每实例 submission 账本")
        self.assertEqual(out.get("EUREKA_LEDGER_PATH"), "D:/inst/dev-150/events.jsonl")
        self.assertEqual(out.get("EUREKA_INSTANCE_TAG"), "dev-150")

        shared = {
            "EUREKA_SUBMISSION_LEDGER_PATH": "D:/inst/dev-150/submission_events.jsonl",
            "EUREKA_LEDGER_PATH": "D:/inst/dev-150/events.jsonl",
            "EUREKA_INSTANCE_TAG": "dev-150",
        }
        self.assertEqual(standalone.resolve_ledger_env(shared), {},
                         "D1：共享桥不得把某实例账本回注（共享作用域=全局）")

        self_iter = {"EUREKA_SELF_ITERATION": "1", "EUREKA_LEDGER_PATH": "X/events.jsonl"}
        self.assertEqual(standalone.resolve_ledger_env(self_iter).get("EUREKA_LEDGER_PATH"),
                         "X/events.jsonl", "D1：self-iteration 按独占桥回注")


# ---- S2：guard pidfile -------------------------------------------------------------


class TestS2GuardPidfile(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w10_5_s2_")
        self.path = os.path.join(self.tmp, "guard.json")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_s2_roundtrip_and_cleanup(self) -> None:
        payload = standalone.build_guard_payload(8123, "C:/t/sidecar.json")
        self.assertTrue(standalone.write_guard_record(self.path, payload))
        self.assertFalse(os.path.exists(self.path + ".tmp"), "S2：原子写不得残留 .tmp")
        record = standalone.read_guard_record(self.path)
        self.assertEqual(record["bridgePort"], 8123)
        self.assertEqual(record["sidecarPath"], "C:/t/sidecar.json")
        self.assertEqual(record["kind"], "bridge_standalone_guard")
        self.assertIsInstance(record["pid"], int)
        self.assertTrue(standalone.remove_guard_record(self.path))
        self.assertFalse(standalone.remove_guard_record(self.path), "S2：删除幂等")
        self.assertIsNone(standalone.read_guard_record(self.path), "S2：清除后读 None")

    def test_s2_corrupt_returns_none(self) -> None:
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{not-json")
        self.assertIsNone(standalone.read_guard_record(self.path),
                          "S2：损坏件不伪造（None）")


# ---- S3：stop_flow（注入式，无副作用） ---------------------------------------------


class TestS3StopFlow(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w10_5_s3_")
        self.guard_path = os.path.join(self.tmp, "guard.json")
        self.sidecar_path = os.path.join(self.tmp, "sidecar.json")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, guard_pid=111, bridge_pid=222, port=8770, sc_port=8770, sidecar=True):
        standalone.write_guard_record(self.guard_path, {
            "schemaVersion": "1.0.0", "kind": "bridge_standalone_guard",
            "pid": guard_pid, "bridgePort": port, "sidecarPath": self.sidecar_path,
        })
        if sidecar:
            standalone.write_guard_record(self.sidecar_path, {
                "ready": True, "pid": bridge_pid, "bridgePort": sc_port,
            })

    def test_s3_no_pidfile_no_action(self) -> None:
        calls = []
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: True,
            stop_pid_fn=lambda p: calls.append(p) or True,
        )
        self.assertFalse(report["stopped"])
        self.assertEqual(report["reason"], "no guard pidfile")
        self.assertEqual(calls, [], "S3：无 guard pidfile 不得触发任何 kill（防误杀他栈桥）")

    def test_s3_kills_guard_first_then_its_bridge(self) -> None:
        self._write()
        calls = []
        alive = {111, 222}
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: p in alive,
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True,
        )
        self.assertEqual(calls, [111, 222], "S3：顺序 = 先 guard 后其桥（防重起窗口）")
        self.assertTrue(report["guardKilled"])
        self.assertTrue(report["bridgeKilled"])
        self.assertTrue(report["pidfileRemoved"])
        self.assertIsNone(standalone.read_guard_record(self.guard_path))

    def test_s3_guard_dead_bridge_alive_only_bridge_killed(self) -> None:
        self._write()
        calls = []
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: p == 222,
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True,
        )
        self.assertEqual(calls, [222], "S3：guard 已死则只停其桥")
        self.assertFalse(report["guardKilled"])
        self.assertTrue(report["bridgeKilled"])

    def test_s3_port_mismatch_skips_bridge(self) -> None:
        self._write(port=8770, sc_port=9999)
        calls = []
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: True,
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True,
        )
        self.assertEqual(calls, [111], "S3：sidecar 口不匹配不得杀桥（防拿错件误杀）")
        self.assertFalse(report["bridgeKilled"])

    def test_s3_missing_sidecar_skips_bridge(self) -> None:
        self._write(sidecar=False)
        calls = []
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: True,
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True,
        )
        self.assertEqual(calls, [111], "S3：sidecar 缺席不得杀桥（不猜 pid）")
        self.assertFalse(report["bridgeKilled"])


# ---- S4：status_report（注入式） ---------------------------------------------------


class TestS4Status(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w10_5_s4_")
        self.guard_path = os.path.join(self.tmp, "guard.json")
        self.sidecar_path = os.path.join(self.tmp, "sidecar.json")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_s4_absent(self) -> None:
        report = standalone.status_report(self.guard_path, pid_alive_fn=lambda p: False)
        self.assertFalse(report["guardPresent"])

    def test_s4_alive_and_health_unwrap(self) -> None:
        standalone.write_guard_record(self.guard_path, {
            "pid": 111, "bridgePort": 8770, "sidecarPath": self.sidecar_path,
        })
        standalone.write_guard_record(self.sidecar_path, {
            "ready": True, "pid": 222, "bridgePort": 8770,
        })
        report = standalone.status_report(
            self.guard_path,
            pid_alive_fn=lambda p: p == 111,
            health_fn=lambda: {"data": {"pid": 222, "version": "x"}},
        )
        self.assertTrue(report["guardPresent"])
        self.assertTrue(report["guard"]["alive"])
        self.assertTrue(report["bridge"]["healthy"])
        self.assertEqual(report["bridge"]["healthPid"], 222,
                         "S4：healthz 解包 data 外层后取 pid（与 supervisor 同法）")
        self.assertEqual(report["bridge"]["sidecarPid"], 222)


# ---- S6：双看护拒绝 ----------------------------------------------------------------


class TestS6DuplicateGuard(unittest.TestCase):
    def test_s6_run_guard_refuses_when_guard_alive(self) -> None:
        tmp = tempfile.mkdtemp(prefix="w10_5_s6_")
        try:
            guard_path = os.path.join(tmp, "guard.json")
            standalone.write_guard_record(guard_path, {
                "pid": os.getpid(),  # 本测试进程 = 活 pid
                "bridgePort": _free_port(),
                "sidecarPath": os.path.join(tmp, "s.json"),
            })
            rc = standalone.run_guard(port=8770, guard_path=guard_path,
                                      sidecar_path=os.path.join(tmp, "s.json"))
            self.assertEqual(rc, 3, "S6：已有活看护必须拒绝双看护（fail-loud）")
            self.assertIsNotNone(standalone.read_guard_record(guard_path),
                                 "S6：拒绝路径不得移除他方 guard pidfile")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ---- S5：隔离真进程冒烟（测试口；不碰 8770） ---------------------------------------


class TestS5RealProcessSmoke(unittest.TestCase):
    """真进程链：guard → 桥（隔离口/落点）→ 精确杀桥 → 自动重起 → status → stop。"""

    def test_s5_smoke(self) -> None:
        _resource_guard("S5-before")
        tmp = tempfile.mkdtemp(prefix="w10_5_s5_")
        port = _free_port()
        guard_path = os.path.join(tmp, "guard.json")
        sidecar_path = os.path.join(tmp, "sidecar.json")
        log_dir = os.path.join(tmp, "logs")
        stderr_path = os.path.join(tmp, "bridge_stderr.log")
        events_path = os.path.join(tmp, "guard_events.log")
        # B7 隔离：本用例会拉起真实桥（其会宿主 B7 worker）；必须指向临时目录，
        # 否则会污染模块缺省 data/b7（B7 叶 2026-12-05：跨实例锁事故后强制测试隔离）。
        b7_dir = os.path.join(tmp, "b7")
        # 路径确定性守卫（主判据）：b7 目录必须在本次临时根下、绝不落真实 data/b7
        _b7_shared_guard.assert_isolated(b7_dir, [tmp], label="s5.b7_dir")
        guard_out = open(os.path.join(tmp, "guard_stdout.log"), "w", encoding="utf-8")
        guard_proc = None
        known_pids = []

        def _read_sidecar():
            try:
                with open(sidecar_path, "r", encoding="utf-8") as fh:
                    obj = json.load(fh)
                return obj if isinstance(obj, dict) and obj.get("ready") is True else None
            except (OSError, ValueError):
                return None

        def _launch(*extra_args):
            env = dict(os.environ)
            env["PYTHONPATH"] = standalone._MODULES_DIR + os.pathsep + env.get("PYTHONPATH", "")
            argv = [
                sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                "--port", str(port), "--guard-path", guard_path,
                "--sidecar", sidecar_path, "--log-dir", log_dir,
                "--stderr", stderr_path, "--events", events_path,
                "--b7-dir", b7_dir,
                "--miss-threshold", "1", "--poll-interval", "0.5",
                "--env", "EUREKA_KERNEL_BASE_URL=http://127.0.0.1:9",
                "--env", "EUREKA_LEDGER_PATH=" + os.path.join(tmp, "events.jsonl"),
                "--env", "EUREKA_SUBMISSION_LEDGER_PATH=" + os.path.join(tmp, "subs.jsonl"),
                *extra_args,
            ]
            # 路径确定性守卫：拉起 guard 前断言其 b7 目录隔离
            _b7_shared_guard.assert_spawn_isolated(argv, env, [tmp], label="s5.guard.spawn")
            proc = subprocess.Popen(
                argv,
                cwd=standalone._ROOT, env=env, stdout=guard_out,
                stderr=subprocess.STDOUT, creationflags=_CREATE_NO_WINDOW,
            )
            _b7_shared_guard.record_test_pid(proc.pid)
            return proc

        try:
            guard_proc = _launch()
            known_pids.append(guard_proc.pid)

            # 阶段 1：guard pidfile + sidecar + healthz 就绪（桥真实进程）
            def _ready():
                sc = _read_sidecar()
                body = _healthz(port)
                return sc if (sc and body) else None

            sidecar1 = _wait_until(_ready, 120.0, 0.5)
            self.assertIsNotNone(sidecar1, "I7：120s 内桥未就绪——观测动作未发生")
            pid1 = sidecar1["pid"]
            known_pids.append(pid1)
            _b7_shared_guard.record_test_pid(pid1)
            self.assertTrue(standalone.pid_alive(pid1), "I7：桥进程应真实存活")
            body = _healthz(port)
            data = body.get("data") if isinstance(body, dict) else None
            self.assertIsInstance(data, dict, "S5：healthz 应含 data 外层")
            self.assertEqual(data.get("pid"), pid1, "S5：healthz pid 与 sidecar 对账一致")
            counters = data.get("bridgeCounters")
            self.assertIsInstance(counters, dict, "S5 红断言：桥 healthz 应含 bridgeCounters")

            # B7 传播证据：桥宿主 worker 必须把 status.json 写入**临时** b7（EUREKA_B7_DIR 传播到桥→worker）
            def _worker_status():
                path = os.path.join(b7_dir, "status.json")
                if not os.path.isfile(path):
                    return None
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        obj = json.load(fh)
                except (OSError, ValueError):
                    return None
                return obj if isinstance(obj, dict) else None

            worker_status = _wait_until(_worker_status, 45.0, 0.25)
            self.assertIsNotNone(
                worker_status,
                "S5：桥宿主 B7 worker 必须写入临时 b7 status.json（EUREKA_B7_DIR 传播失败）",
            )
            worker_pid = worker_status.get("pid")
            if isinstance(worker_pid, int) and worker_pid > 0:
                known_pids.append(worker_pid)
                _b7_shared_guard.record_test_pid(worker_pid)
            print("[I7-b7] S5 bridge-hosted worker status in tmp b7: pid=%s dir=%s "
                  "(EUREKA_B7_DIR propagation OK)" % (worker_pid, b7_dir))
            _resource_guard("S5-ready")

            # 阶段 2：精确杀桥 PID（非树杀）→ 看护自动重起（sidecar pid 更替）
            _taskkill(pid1)
            dead = _wait_until(lambda: not standalone.pid_alive(pid1), 15.0, 0.2)
            self.assertTrue(dead, "I7：杀桥后 pid1 应真实死亡（进程类自检）")

            def _restarted():
                sc = _read_sidecar()
                if sc and sc.get("pid") != pid1 and standalone.pid_alive(sc.get("pid")):
                    return sc if _healthz(port) else None
                return None

            sidecar2 = _wait_until(_restarted, 90.0, 0.5)
            self.assertIsNotNone(sidecar2, "S5：看护应在 90s 内互斥重起桥（自动重启链路）")
            pid2 = sidecar2["pid"]
            known_pids.append(pid2)
            _b7_shared_guard.record_test_pid(pid2)
            self.assertNotEqual(pid2, pid1, "S5：重起后应为新桥进程（pid 更替）")
            _resource_guard("S5-restarted")

            # 阶段 3：--status 对账
            env = dict(os.environ)
            env["PYTHONPATH"] = standalone._MODULES_DIR + os.pathsep + env.get("PYTHONPATH", "")
            status = subprocess.run(
                [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                 "--status", "--port", str(port), "--guard-path", guard_path],
                cwd=standalone._ROOT, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=60,
                creationflags=_CREATE_NO_WINDOW)
            report = json.loads(status.stdout.strip().splitlines()[-1])
            self.assertTrue(report["guard"]["alive"], "S5：--status 应报 guard 存活")
            self.assertTrue(report["bridge"]["healthy"], "S5：--status 应报桥健康")
            self.assertEqual(report["bridge"]["healthPid"], pid2,
                             "S5：--status healthPid 应对账重起后的新桥")

            # 阶段 4：--stop 停净（guard + 其桥 + pidfile）
            stop = subprocess.run(
                [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                 "--stop", "--guard-path", guard_path],
                cwd=standalone._ROOT, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=60,
                creationflags=_CREATE_NO_WINDOW)
            stop_report = json.loads(stop.stdout.strip().splitlines()[-1])
            self.assertTrue(stop_report["stopped"], "S5：--stop 应执行停止流")
            self.assertTrue(stop_report["guardKilled"], "S5：--stop 应停 guard")
            self.assertTrue(stop_report["bridgeKilled"], "S5：--stop 应停其桥")
            self.assertIsNone(standalone.read_guard_record(guard_path),
                              "S5：--stop 后 guard pidfile 应清除")
            self.assertTrue(_wait_until(lambda: not standalone.pid_alive(pid2), 15.0, 0.2),
                            "I7：--stop 后桥 pid 应真实死亡")
            self.assertTrue(_wait_until(lambda: not standalone.pid_alive(guard_proc.pid), 15.0, 0.2),
                            "I7：--stop 后 guard pid 应真实死亡")
            _resource_guard("S5-after")
        finally:
            guard_out.close()
            # 收尾保底：幂等 --stop + 记录 pid 的精确击杀（绝不树杀/不碰其他进程）
            try:
                env = dict(os.environ)
                env["PYTHONPATH"] = standalone._MODULES_DIR + os.pathsep + env.get("PYTHONPATH", "")
                subprocess.run(
                    [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                     "--stop", "--guard-path", guard_path],
                    cwd=standalone._ROOT, env=env, capture_output=True,
                    timeout=60, creationflags=_CREATE_NO_WINDOW)
            except Exception:  # noqa: BLE001
                pass
            for pid in list(known_pids):
                try:
                    if pid and standalone.pid_alive(pid):
                        _taskkill(int(pid))
                except Exception:  # noqa: BLE001
                    pass
            # 精确清理桥宿主 worker（从临时 b7 status.json 读 pid；仅杀自身派生 PID）
            try:
                worker_path = os.path.join(b7_dir, "status.json")
                if os.path.isfile(worker_path):
                    with open(worker_path, "r", encoding="utf-8") as fh:
                        wpid = (json.load(fh) or {}).get("pid")
                    if isinstance(wpid, int) and wpid > 0 and standalone.pid_alive(wpid):
                        _taskkill(wpid)
            except Exception:  # noqa: BLE001
                pass
            remaining = _read_sidecar()
            if remaining and remaining.get("pid"):
                try:
                    if standalone.pid_alive(remaining["pid"]):
                        _taskkill(int(remaining["pid"]))
                except Exception:  # noqa: BLE001
                    pass
            if guard_proc is not None:
                try:
                    guard_proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    _taskkill(guard_proc.pid)
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
