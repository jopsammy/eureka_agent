# -*- coding: utf-8 -*-
"""start_dev 本地降级 provider sidecar 路径下发（红先证，2026-12-04）。

背景（主线程已实证根因链）：eureka 态发本地 qwen 无响应，truth DB 会话
`cause=provider_contract_base_missing`。根因是 Cherry 主进程按
`EUREKA_INSTANCE_TAG=dev-default` 写 `<tempfile.gettempdir()>/eureka-local-model-dev-default.json`，
但核（prokaryon）由独立 kernel guardian 拉起，`sanitize_guard_env` /
`ProkaryonBackendStrategy.prepare_env` 均剔除 `EUREKA_INSTANCE_TAG`（`INSTANCE_ENV_KEYS`），
核侧 `local_model_sidecar.sidecar_path` 只能回落 `eureka-local-model-default.json`（不存在）
→ overlay 不注入 `EUREKA_LOCAL_PORT` → `provider_contract_base_missing`。

修复：显式把 sidecar 绝对路径 `EUREKA_LOCAL_MODEL_SIDECAR` 经 start_dev 下发，使能穿过
guard 两轮消毒（该键不在 `INSTANCE_ENV_KEYS`），核侧 `sidecar_path` 已优先读该 key。

契约（覆盖）：
1. `build_prokaryon_kernel_env` 由 base env 的 tag 解析 sidecar 绝对路径并 setdefault；
2. 既有 `EUREKA_LOCAL_MODEL_SIDECAR` override 不被覆盖；
3. `_build_kernel_guard_args` 在有该键时追加 `--env KEY=VALUE`，无该键时不追加；
4. 端到端 env 链：build → sanitize_guard_env → ProkaryonBackendStrategy.prepare_env
   后核 env 保留 sidecar；INSTANCE_TAG 被剔除；
5. 反事实：无 sidecar 注入时，经同一链路核 env 不含该键。
"""

import os
import sys
import tempfile
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES_DIR = os.path.join(_REPO_ROOT, 'modules')
for _p in (_REPO_ROOT, _MODULES_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402

SIDECAR_KEY = 'EUREKA_LOCAL_MODEL_SIDECAR'


def _prokaryon_env(base_env=None):
    return start_dev.build_prokaryon_kernel_env(
        {} if base_env is None else base_env,
        port=23336,
        truth_db='D:/tmp/truth_eureka.db',
        provider={'api_key': 'unit-test-key'},
        contract_path='D:/tmp/provider_contract.json',
        model_ref='Cherry-deepseek/deepseek-v4-flash',
    )


def _build_strategy():
    from 模块0_核适配层 import kernel_guardian as kg

    return kg.ProkaryonBackendStrategy(
        canonical_port=kg.PROKARYON_CANONICAL_PORT,
        port_range_end=kg.PORT_RANGE_END,
        paths=kg.GuardPaths(),
        kernel_bin=None,
        config_path=None,
        truth_db=None,
        provider_contract=None,
        model_ref=None,
    )


def _run_env_chain(base_env):
    """模拟真实链路：start_dev 构造 → guard 消毒 → 核 env prepare。"""
    from 模块0_核适配层 import u0_kernel_standalone as u0ks

    kernel_env = _prokaryon_env(base_env)
    sanitized = u0ks.sanitize_guard_env(kernel_env)
    final_env = _build_strategy().prepare_env(sanitized, 23336)
    return kernel_env, sanitized, final_env


class TestProkaryonLocalSidecarEnv(unittest.TestCase):
    def test_kernel_env_injects_sidecar_from_tag(self) -> None:
        base = {'EUREKA_INSTANCE_TAG': 'dev-default'}
        env = _prokaryon_env(base)
        self.assertIn(SIDECAR_KEY, env)
        self.assertTrue(
            env[SIDECAR_KEY].endswith('eureka-local-model-dev-default.json'),
            env.get(SIDECAR_KEY))
        self.assertNotIn(
            SIDECAR_KEY, base, '不得原地修改调用方 base_env')

    def test_kernel_env_default_tag_when_absent(self) -> None:
        env = _prokaryon_env({})
        self.assertIn(SIDECAR_KEY, env)
        self.assertTrue(
            env[SIDECAR_KEY].endswith('eureka-local-model-default.json'),
            env.get(SIDECAR_KEY))

    def test_sidecar_override_respected(self) -> None:
        override = 'D:/x/custom-eureka-local-model.json'
        env = _prokaryon_env({SIDECAR_KEY: override})
        self.assertEqual(env.get(SIDECAR_KEY), override,
                         '既有 override 不得被覆盖（setdefault 语义）')

    def test_guard_args_forward_sidecar_env(self) -> None:
        path = 'D:/x/eureka-local-model-dev-default.json'
        args = start_dev._build_kernel_guard_args(
            {SIDECAR_KEY: path}, 'prokaryon', 23336)
        pair = ['--env', f'{SIDECAR_KEY}={path}']
        found = any(args[i:i + 2] == pair for i in range(len(args) - 1))
        self.assertTrue(found, f'缺少 --env 转发：{args}')

    def test_guard_args_omit_sidecar_env_when_absent(self) -> None:
        args = start_dev._build_kernel_guard_args({}, 'prokaryon', 23336)
        self.assertNotIn('--env', args, '无 sidecar 时不得追加 --env')

    def test_end_to_end_env_chain_preserves_sidecar(self) -> None:
        kernel_env, _sanitized, final_env = _run_env_chain(
            {'EUREKA_INSTANCE_TAG': 'dev-default'})
        expected = kernel_env.get(SIDECAR_KEY)
        self.assertIsNotNone(expected, '前置：build 必须注入 sidecar')
        self.assertEqual(final_env.get(SIDECAR_KEY), expected,
                         'sidecar 路径必须穿过 guard 两轮消毒进入核 env')
        self.assertNotIn('EUREKA_INSTANCE_TAG', final_env,
                         'INSTANCE_TAG 仍应被剔除（剥离语义不变）')

    def test_counterfactual_no_sidecar_absent_from_kernel_env(self) -> None:
        """无注入（旧行为）时，链路后核 env 不含 sidecar（红灯可复现）。"""
        from 模块0_核适配层 import u0_kernel_standalone as u0ks

        sanitized = u0ks.sanitize_guard_env(
            {'EUREKA_INSTANCE_TAG': 'dev-default', 'KEEP': '1'})
        final_env = _build_strategy().prepare_env(sanitized, 23336)
        self.assertNotIn(SIDECAR_KEY, final_env)

    def test_guard_args_defensive_recompute_default_fallback(self) -> None:
        """有 tag 且 sidecar 是 `-default` 回落值 → 按 tag 重解析再转发。"""
        fallback = os.path.join(
            tempfile.gettempdir(), 'eureka-local-model-default.json')
        expected = os.path.join(
            tempfile.gettempdir(), 'eureka-local-model-dev-default.json')
        args = start_dev._build_kernel_guard_args(
            {'EUREKA_INSTANCE_TAG': 'dev-default',
             SIDECAR_KEY: fallback}, 'prokaryon', 23336)
        pair = ['--env', f'{SIDECAR_KEY}={expected}']
        found = any(args[i:i + 2] == pair for i in range(len(args) - 1))
        self.assertTrue(
            found, f'防御纵深未生效，未按 tag 重解析 default 回落值：{args}')

    def test_guard_args_explicit_non_default_untouched(self) -> None:
        """显式 override 成非 default 路径时，原样转发，绝不覆盖。"""
        explicit = 'D:/x/eureka-local-model-dev-268.json'
        args = start_dev._build_kernel_guard_args(
            {'EUREKA_INSTANCE_TAG': 'dev-default',
             SIDECAR_KEY: explicit}, 'prokaryon', 23336)
        pair = ['--env', f'{SIDECAR_KEY}={explicit}']
        found = any(args[i:i + 2] == pair for i in range(len(args) - 1))
        self.assertTrue(found, f'显式非 default override 被篡改：{args}')
        # 且不得出现被 tag 重解析后的 dev-default 版本
        mutated = [f'{SIDECAR_KEY}={os.path.join(tempfile.gettempdir(), "eureka-local-model-dev-default.json")}']
        self.assertFalse(any(m in args for m in mutated),
                         '显式非 default 值不得被改成 dev-default')

    def test_call_site_passes_instance_tag(self) -> None:
        """调用点契约测试（原始源码字符串断言）：真实调用首参须含实例 tag。"""
        with open(start_dev.__file__, 'r', encoding='utf-8') as f:
            src = f.read()
        needle = 'prokaryon_env = build_prokaryon_kernel_env('
        idx = src.find(needle)
        self.assertGreaterEqual(idx, 0, '未找到 prokaryon_env 构造调用点')
        paren = src.index('(', idx)
        depth = 0
        call_text = ''
        for i in range(paren, len(src)):
            ch = src[i]
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    call_text = src[paren + 1:i]
                    break
        first_arg = call_text.split(',', 1)[0]
        self.assertIn('EUREKA_INSTANCE_TAG', first_arg,
                      f'真实调用点首参必须含实例 tag（防回归成 {{}}）：{first_arg!r}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
