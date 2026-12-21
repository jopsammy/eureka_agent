# -*- coding: utf-8 -*-
"""f29 WP6 · U0 reload 的 `directory` 透传（通道 A）。

背景：WP6 通道 B 需要在本机共享核上对**临时目录**做 reload / dispose 观测，
不得处置工程目录实例（会波及其他支线）。本测试钉定：
- 不传 `directory` 时请求 URL **不含** `directory` 查询参数（默认行为不变）；
- 传 `directory` 时 `/config/reload`、`/instance/dispose`、`/skill` 均携带同一目录。

运行：`python test_u0_reload_directory.py`（可在任意 cwd）。
"""

import asyncio
import os
import sys
import unittest

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


class _Recorder:
    def __init__(self):
        self.calls = []

    def transport(self, handler_extra=None):
        def handler(request: httpx.Request) -> httpx.Response:
            self.calls.append({"method": request.method, "path": request.url.path, "query": str(request.url.query)})
            if handler_extra is not None:
                return handler_extra(request)
            if request.url.path == "/skill":
                return httpx.Response(200, json=[{"name": "skills"}])
            return httpx.Response(200, json={"ok": True})

        return httpx.MockTransport(handler)


def _run(coro):
    return asyncio.run(coro)


class ReloadDirectoryTest(unittest.TestCase):
    def setUp(self):
        self.rec = _Recorder()
        self._orig = kernel.KERNEL_TRANSPORT
        kernel.KERNEL_TRANSPORT = self.rec.transport()
        kernel._client_cache.clear()

    def tearDown(self):
        kernel.KERNEL_TRANSPORT = self._orig
        kernel._client_cache.clear()

    def test_default_has_no_directory_query(self):
        _run(kernel.reload_config_light())
        self.assertEqual(self.rec.calls[-1]["path"], "/config/reload")
        self.assertNotIn("directory", self.rec.calls[-1]["query"])

    def test_light_forwards_directory(self):
        _run(kernel.reload_config_light(directory=r"D:\tmp\f29-wp6"))
        self.assertEqual(self.rec.calls[-1]["path"], "/config/reload")
        self.assertIn("directory", self.rec.calls[-1]["query"])

    def test_heavy_forwards_same_directory_to_dispose(self):
        _run(kernel.reload_config_heavy(directory=r"D:\tmp\f29-wp6"))
        paths = [(c["method"], c["path"]) for c in self.rec.calls]
        self.assertEqual(paths, [("POST", "/config/reload"), ("POST", "/instance/dispose")])
        for call in self.rec.calls:
            self.assertIn("directory", call["query"])

    def test_list_skills_forwards_directory(self):
        _run(kernel.list_skills(directory=r"D:\tmp\f29-wp6"))
        self.assertEqual(self.rec.calls[-1]["path"], "/skill")
        self.assertIn("directory", self.rec.calls[-1]["query"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
