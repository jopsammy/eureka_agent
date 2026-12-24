# -*- coding: utf-8 -*-
"""F21 R10 W10-2 桥容量参数化套件（W8 桥测试套件族的容量扩展；通道 A；红先证两跑制）。

变更档：.trae/documents/20261008_模块0_桥容量参数化增强.md
预算口径：test_reports/f21/r10/w10_1/budget.json（W10-1 实测；单点定义见
        modules/模块0_核适配层/u0_capacity_params.py）。

钉住的消费方契约：
- C1（红主断言·改前红）：三容量参数缺省（无 env 覆盖）= workers 24 / SSE 池 48 /
  HTTP 池 32——改前 16 / 32 / 20。
- C2（红主断言·改前红）：统一新 env（EUREKA_BRIDGE_SSE_MAX_CONNECTIONS /
  EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS）可覆盖对应池；改前忽略新名。
- C3a（兼容钉·新旧同绿）：旧 env（U0_SSE_MAX_CONNECTIONS / U0_HTTP_MAX_CONNECTIONS）
  保留兼容读取。
- C3b（红主断言·改前红）：两代 env 并存时新名优先；改前只见旧名。
- C4（关系钉·新旧同绿）：默认路径 SSE 池 = 2 x worker（W8 容量口径）。
- C5（回归钉·新旧同绿，真实 TCP）：worker 槽位耗尽 = 排队（不拒绝、不 5xx）——
  容量耗尽行为不回归（W8 超时语义码 SSE_POOL_TIMEOUT 由 W8 套件另行覆盖）。
- I7 器械自检：每案证明观测动作发生（子进程实导入路径核验 / 槽位占用与排队时序/
  真实 Limits 实例），判据非恒真（红轮对旧码预登记失败集）。

mock 手法：env 生效面走子进程独立导入（env 于导入期解析，进程内 monkeypatch 不适用）；
队列语义走桥 server 类直测（本地回环 + 自定义 handler）。全程不碰真实核/桥。
运行：python -m pytest modules/模块0_核适配层/test_u0_bridge_capacity_params.py -v
"""

import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import httpx  # noqa: E402

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # 硬约束：subprocess 必带 CREATE_NO_WINDOW


# ---- C1：容量缺省值（红主断言） -----------------------------------------------------


class TestC1Defaults(unittest.TestCase):
    """C1：三容量参数缺省（无 env 覆盖时）。"""

    def test_worker_default_is_24(self) -> None:
        self.assertIsInstance(bridge.BRIDGE_MAX_WORKERS, int, "I7：worker 参数应可观测")
        self.assertEqual(
            bridge.BRIDGE_MAX_WORKERS, 24,
            "C1 红断言：worker 缺省应为 24（W10-1 预算；改前 16）",
        )

    def test_sse_pool_default_is_48(self) -> None:
        limits = kernel.KERNEL_SSE_LIMITS
        # I7 器械自检：观测对象是真实 httpx.Limits 实例（非缺省回退桩）
        self.assertIsInstance(limits, httpx.Limits, "I7：应观察到真实 Limits 实例")
        self.assertEqual(
            limits.max_connections, 48,
            "C1 红断言：SSE 池缺省应为 48（= 2 x worker 24；改前 32）",
        )

    def test_http_pool_default_is_32(self) -> None:
        limits = kernel.KERNEL_HTTP_LIMITS
        self.assertIsInstance(limits, httpx.Limits, "I7：应观察到真实 Limits 实例")
        self.assertEqual(
            limits.max_connections, 32,
            "C1 红断言：HTTP 池缺省应为 32（W10-1 预算；改前 20）",
        )


# ---- C4：SSE 池 = 2 x worker 关系（关系钉） ----------------------------------------


class TestC4Relation(unittest.TestCase):
    def test_sse_pool_default_is_2x_worker(self) -> None:
        self.assertEqual(
            kernel.KERNEL_SSE_LIMITS.max_connections,
            2 * bridge.BRIDGE_MAX_WORKERS,
            "C4：默认路径 SSE 池 = 2 x worker（W8 口径；防池反成新瓶颈）",
        )


# ---- C2/C3：env 覆盖矩阵（子进程独立导入——env 于导入期解析） ------------------------


class TestEnvOverride(unittest.TestCase):
    """C2/C3：env 生效面（子进程独立导入）。"""

    _tmp: str = ""
    _child: str = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.mkdtemp(prefix="w10_2_capacity_")
        cls._child = os.path.join(cls._tmp, "capacity_child.py")
        with open(cls._child, "w", encoding="utf-8") as fh:
            fh.write(
                "import json, os, sys\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import 模块0_核适配层.u0_http_bridge as b\n"
                "import 模块0_核适配层.u0_kernel_adapter as k\n"
                "print(json.dumps({\n"
                "    'w': b.BRIDGE_MAX_WORKERS,\n"
                "    'sse': k.KERNEL_SSE_LIMITS.max_connections,\n"
                "    'http': k.KERNEL_HTTP_LIMITS.max_connections,\n"
                "    'mod': os.path.dirname(os.path.abspath(b.__file__)),\n"
                "}, ensure_ascii=True))\n"
            )

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def _run_child(self, extra_env: dict) -> dict:
        env = dict(os.environ)
        for name in (
            "EUREKA_BRIDGE_MAX_WORKERS",
            "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS",
            "EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS",
            "U0_SSE_MAX_CONNECTIONS",
            "U0_HTTP_MAX_CONNECTIONS",
        ):
            env.pop(name, None)
        env.update(extra_env)
        proc = subprocess.run(
            [sys.executable, self._child, _PACKAGE_ROOT],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=env, timeout=180, creationflags=_CREATE_NO_WINDOW,
        )
        self.assertEqual(proc.returncode, 0, f"子进程导入失败：{proc.stderr[-800:]}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        # I7 器械自检：子进程实导入路径 = 本测试同源包根（观测动作发生，非伪绿）
        self.assertEqual(
            os.path.normcase(os.path.dirname(payload["mod"])),
            os.path.normcase(_PACKAGE_ROOT),
            f"I7：子进程导入来源应为本测试同源包根；实得 {payload['mod']}",
        )
        return payload

    def test_new_env_names_override_pools(self) -> None:
        """C2 红断言：统一新 env 名可覆盖（改前忽略新名 -> 保持 32/20）。"""
        out = self._run_child({
            "EUREKA_BRIDGE_MAX_WORKERS": "30",
            "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS": "60",
            "EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS": "40",
        })
        self.assertEqual(out["w"], 30)
        self.assertEqual(out["sse"], 60,
                         "C2 红断言：新名 EUREKA_BRIDGE_SSE_MAX_CONNECTIONS 应生效")
        self.assertEqual(out["http"], 40,
                         "C2 红断言：新名 EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS 应生效")

    def test_legacy_env_names_still_honored(self) -> None:
        """C3a 兼容钉：旧名 U0_* 保留兼容读取（新旧同绿）。"""
        out = self._run_child({
            "U0_SSE_MAX_CONNECTIONS": "44",
            "U0_HTTP_MAX_CONNECTIONS": "24",
        })
        self.assertEqual(out["sse"], 44, "C3a：旧名 U0_SSE_MAX_CONNECTIONS 应保留兼容")
        self.assertEqual(out["http"], 24, "C3a：旧名 U0_HTTP_MAX_CONNECTIONS 应保留兼容")

    def test_new_env_precedence_over_legacy(self) -> None:
        """C3b 红断言：新名优先（改前只见旧名 -> 44/24 != 60/40）。"""
        out = self._run_child({
            "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS": "60",
            "U0_SSE_MAX_CONNECTIONS": "44",
            "EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS": "40",
            "U0_HTTP_MAX_CONNECTIONS": "24",
        })
        self.assertEqual(out["sse"], 60, "C3b 红断言：并存时新名应优先")
        self.assertEqual(out["http"], 40, "C3b 红断言：并存时新名应优先")


# ---- C5：worker 槽位耗尽 = 排队（回归钉·真实 TCP） ----------------------------------


class TestC5WorkerExhaustionQueues(unittest.TestCase):
    def test_worker_slot_exhaustion_queues_not_rejects(self) -> None:
        old_workers = bridge.BRIDGE_MAX_WORKERS
        bridge.BRIDGE_MAX_WORKERS = 1  # 最小化：1 槽 + 2 请求
        release = threading.Event()
        entered = threading.Event()

        class _SlowHandler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):  # noqa: N802
                entered.set()
                release.wait(10)
                body = b"ok"
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):  # 静默
                pass

        server = bridge._BoundedThreadingHTTPServer(("127.0.0.1", 0), _SlowHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        r1: dict = {}
        r2: dict = {}
        try:
            def _req1() -> None:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                conn.request("GET", "/")
                resp = conn.getresponse()
                r1["status"] = resp.status
                resp.read()
                conn.close()

            t1 = threading.Thread(target=_req1, daemon=True)
            t1.start()
            # I7 器械自检：请求 1 已进入 handler = 唯一槽位确被占用（观测动作发生）
            self.assertTrue(entered.wait(5.0), "I7：请求 1 未进入 handler——观测动作未发生")

            started2 = time.monotonic()

            def _req2() -> None:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                conn.request("GET", "/")
                resp = conn.getresponse()
                r2["status"] = resp.status
                resp.read()
                conn.close()

            t2 = threading.Thread(target=_req2, daemon=True)
            t2.start()
            time.sleep(0.6)
            # C5 钉子：槽位耗尽时请求 2 仍在等待（排队语义）——拒绝实现会在此前已失败
            self.assertTrue(t2.is_alive(), "C5：worker 槽满时请求 2 应排队等待（非拒绝）")
            self.assertNotIn("status", r2, "C5：排队窗口内不得已返回响应")
            release.set()
            t1.join(15)
            t2.join(15)
            self.assertEqual(r1.get("status"), 200, "C5：请求 1 应正常完成")
            self.assertEqual(r2.get("status"), 200,
                             "C5：排队后请求 2 必须被服务（不拒绝/不 5xx）")
            self.assertGreaterEqual(
                time.monotonic() - started2, 0.6,
                "C5：请求 2 完成必须晚于排队窗口（确认其确实经历过等待）",
            )
        finally:
            release.set()
            server.shutdown()
            server.server_close()
            bridge.BRIDGE_MAX_WORKERS = old_workers


if __name__ == "__main__":
    unittest.main(verbosity=2)
