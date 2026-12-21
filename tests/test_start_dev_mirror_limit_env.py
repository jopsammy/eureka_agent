# -*- coding: utf-8 -*-
"""start_dev prokaryon 镜像分页上限 env 断言。

背景：new core `GET /session?limit=3000` 400（prokaryon 合法域 1..200），
cherry 核镜像缺口自愈默认 `EUREKA_KERNEL_MIRROR_LEGACY_LIMIT=3000` ⇒ gap heal 静默失效。

契约：
- `build_prokaryon_kernel_env` 注入 `EUREKA_KERNEL_MIRROR_LEGACY_LIMIT=200`；
- `build_instance_env(kernel_backend='prokaryon')` 合并后同样为 200；
- `kernel_backend='opencode'` 路径不新增该键（旧核路径逐字不变）。
"""

import os
import sys
import unittest
from unittest import mock

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import start_dev  # noqa: E402

KEY = "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT"


def _prokaryon_env(base_env=None):
    return start_dev.build_prokaryon_kernel_env(
        {} if base_env is None else base_env,
        port=23336,
        truth_db="D:/tmp/truth_eureka.db",
        provider={"api_key": "unit-test-key"},
        contract_path="D:/tmp/provider_contract.json",
        model_ref="Cherry-deepseek/deepseek-v4-flash",
    )


class TestProkaryonMirrorLimitEnv(unittest.TestCase):
    def test_prokaryon_kernel_env_sets_limit_200(self) -> None:
        env = _prokaryon_env()
        self.assertEqual(env.get(KEY), "200")

    def test_prokaryon_kernel_env_does_not_mutate_base(self) -> None:
        base = {"KEEP": "1"}
        env = _prokaryon_env(base)
        self.assertEqual(env.get(KEY), "200")
        self.assertNotIn(KEY, base, "不得原地修改调用方 base_env")

    def test_prokaryon_instance_env_merges_limit_200(self) -> None:
        kenv = _prokaryon_env()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(KEY, None)
            env, ports, _tag, _offset, _rp_path = start_dev.build_instance_env(
                False, kernel_backend="prokaryon", prokaryon_port=23336,
                prokaryon_env=kenv)
        self.assertEqual(ports["kernel"], 23336)
        self.assertEqual(env.get(KEY), "200")

    def test_opencode_path_does_not_set_limit(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(KEY, None)
            with mock.patch.object(start_dev, "resolve_live_shared_kernel_port",
                                   return_value=(4096, "canonical")):
                env, _ports, _tag, _offset, _rp_path = start_dev.build_instance_env(
                    False, kernel_backend="opencode")
        self.assertNotIn(KEY, env, "旧核路径不得新增镜像分页上限")


if __name__ == "__main__":
    unittest.main(verbosity=2)
