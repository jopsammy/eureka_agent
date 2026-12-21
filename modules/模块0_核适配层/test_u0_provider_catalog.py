# -*- coding: utf-8 -*-
"""f45 P4：provider 契约唯一写者单测（FC14）。

覆盖：
1. 契约形状：providers.<p>.{base_url, api_key_env, models, variants,
   default_variant}；list / dict 两种目录输入形态；
2. 路径解析：显式 > ``EUREKA_PROVIDER_CONTRACT`` > 模块i 缺省；
3. 原子写：唯一 temp + ``os.fsync`` + ``os.replace``，无 temp 残留；
4. 非法内容不改原文件：校验 / 序列化失败前零落盘 IO；
5. 绝不落密钥：provider 级 api_key/apiKey/token 被忽略、variant 密钥选项被剔除；
   ``api_key_env`` 必须是 env 名（密钥值冒充会被拒且异常不回显）；
6. 并发写：多线程 / 跨进程锁串行，最终文件始终是完整合法 JSON。

运行：``python modules/模块0_核适配层/test_u0_provider_catalog.py``（或 pytest）。
"""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import u0_provider_catalog as catalog_mod  # noqa: E402

SECRET = "sk-REDACTED"


def _valid_catalog(name="deepseek"):
    return {
        "providers": {
            name: {
                "base_url": "https://api.deepseek.com/v1",
                "api_key_env": "DEEPSEEK_API_KEY",
                "models": {"deepseek-v4-flash": "deepseek-flash"},
                "variants": {"high": {"reasoning_effort": "high"}},
                "default_variant": "high",
            }
        }
    }


def _read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


class ShapeAndPathTests(unittest.TestCase):
    def test_normalize_exact_contract_shape(self):
        contract = catalog_mod.normalize_catalog(_valid_catalog())
        self.assertEqual(set(contract), {"providers"})
        entry = contract["providers"]["deepseek"]
        self.assertEqual(set(entry), {
            "base_url", "api_key_env", "models", "variants", "default_variant"})
        self.assertEqual(entry["base_url"], "https://api.deepseek.com/v1")
        self.assertEqual(entry["api_key_env"], "DEEPSEEK_API_KEY")
        self.assertEqual(entry["models"],
                         {"deepseek-v4-flash": "deepseek-flash"})
        self.assertEqual(entry["variants"],
                         {"high": {"reasoning_effort": "high"}})
        self.assertEqual(entry["default_variant"], "high")

    def test_list_form_models_and_variants(self):
        catalog = {
            "providers": [{
                "name": "P",
                "apiHost": "https://api.example.com/v1",
                "apiKeyEnv": "P_KEY",
                "models": ["m1", {"ref": "m2", "providerModel": "m2-real"}],
                "variants": [
                    "plain",
                    {"name": "fast", "temperature": 0.2},
                    {"id": "max", "options": {"max_tokens": 4096}},
                ],
            }]
        }
        entry = catalog_mod.normalize_catalog(catalog)["providers"]["P"]
        self.assertEqual(entry["base_url"], "https://api.example.com/v1")
        self.assertEqual(entry["api_key_env"], "P_KEY")
        self.assertEqual(entry["models"], {"m1": "m1", "m2": "m2-real"})
        self.assertEqual(entry["variants"], {
            "plain": {},
            "fast": {"temperature": 0.2},
            "max": {"max_tokens": 4096},
        })
        self.assertIsNone(entry["default_variant"])

    def test_default_path_and_env_override(self):
        default = catalog_mod.default_contract_path()
        self.assertTrue(default.endswith(os.path.join(
            "模块i_EurekaProkaryon", "contracts", "provider_contract.json")))

        self.assertEqual(catalog_mod.resolve_contract_path(env={}), default)

        custom = os.path.join(tempfile.gettempdir(), "f45pc_custom.json")
        self.assertEqual(
            catalog_mod.resolve_contract_path(
                env={"EUREKA_PROVIDER_CONTRACT": custom}),
            os.path.abspath(custom))

        explicit = os.path.join(tempfile.gettempdir(), "f45pc_explicit.json")
        self.assertEqual(
            catalog_mod.resolve_contract_path(
                explicit=explicit,
                env={"EUREKA_PROVIDER_CONTRACT": custom}),
            os.path.abspath(explicit))

    def test_json_string_input_supported(self):
        contract = catalog_mod.normalize_catalog(json.dumps(_valid_catalog()))
        self.assertIn("deepseek", contract["providers"])


class AtomicWriteTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.target = os.path.join(self._tmp.name, "provider_contract.json")

    def test_write_is_atomic_and_leaves_no_temp(self):
        real_replace = catalog_mod._replace_with_retry
        real_fsync = os.fsync
        with mock.patch.object(catalog_mod, "_replace_with_retry",
                               wraps=real_replace) as replace, \
                mock.patch.object(catalog_mod.os, "fsync",
                                  wraps=real_fsync) as fsync:
            returned = catalog_mod.write_provider_contract(
                _valid_catalog(), path=self.target)

        self.assertEqual(returned, os.path.abspath(self.target))
        self.assertEqual(replace.call_count, 1)
        src, dst = replace.call_args[0]
        self.assertEqual(dst, os.path.abspath(self.target))
        self.assertNotEqual(src, dst)
        self.assertIn(".tmp", os.path.basename(src))
        self.assertGreaterEqual(fsync.call_count, 1)

        on_disk = _read_json(self.target)
        self.assertEqual(on_disk, catalog_mod.normalize_catalog(_valid_catalog()))
        leftovers = [name for name in os.listdir(self._tmp.name)
                     if name.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_invalid_content_never_touches_original(self):
        catalog_mod.write_provider_contract(_valid_catalog(), path=self.target)
        original = _read_bytes(self.target)

        invalid_cases = [
            {"providers": [{"name": "P", "api_key_env": "K",
                            "models": {"a": "a"}}]},  # 缺 base_url
            {"providers": [{"name": "P", "base_url": "https://x",
                            "api_key_env": "bad env", "models": {"a": "a"}}]},
            {"providers": [{"name": "P", "base_url": "https://x",
                            "api_key_env": "K", "models": {}}]},
            {"providers": [{"name": "P", "base_url": "https://x",
                            "api_key_env": "K", "models": {"a": "a"},
                            "variants": {"v": {}},
                            "default_variant": "missing"}]},
            {"providers": [
                {"name": "P", "base_url": "https://x", "api_key_env": "K",
                 "models": {"a": "a"}},
                {"name": "P", "base_url": "https://y", "api_key_env": "K",
                 "models": {"b": "b"}},
            ]},
            "{not-json",
        ]
        for catalog in invalid_cases:
            with self.assertRaises(catalog_mod.ProviderCatalogError):
                catalog_mod.write_provider_contract(catalog, path=self.target)
            self.assertEqual(_read_bytes(self.target), original,
                             "非法内容不得改动原文件")

    def test_invalid_write_to_missing_path_creates_nothing(self):
        fresh = os.path.join(self._tmp.name, "never.json")
        with self.assertRaises(catalog_mod.ProviderCatalogError):
            catalog_mod.write_provider_contract(
                {"providers": [{"name": "P"}]}, path=fresh)
        self.assertFalse(os.path.exists(fresh))
        self.assertFalse(os.path.exists(fresh + ".lock"))

    def test_non_serializable_options_never_touch_original(self):
        catalog_mod.write_provider_contract(_valid_catalog(), path=self.target)
        original = _read_bytes(self.target)
        bad = _valid_catalog()
        bad["providers"]["deepseek"]["variants"]["high"] = {
            "reasoning_effort": object()}
        with self.assertRaises(catalog_mod.ProviderCatalogError) as ctx:
            catalog_mod.write_provider_contract(bad, path=self.target)
        self.assertEqual(ctx.exception.code,
                         "provider_catalog_not_serializable")
        self.assertEqual(_read_bytes(self.target), original)

    def test_load_provider_contract_round_trip(self):
        catalog_mod.write_provider_contract(_valid_catalog(), path=self.target)
        self.assertEqual(catalog_mod.load_provider_contract(path=self.target),
                         catalog_mod.normalize_catalog(_valid_catalog()))


class NoSecretTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.target = os.path.join(self._tmp.name, "provider_contract.json")

    def test_provider_and_variant_secrets_are_never_written(self):
        catalog = {
            "providers": [{
                "name": "P",
                "base_url": "https://api.example.com/v1",
                "api_key_env": "P_KEY",
                "api_key": SECRET,
                "apiKey": SECRET,
                "token": SECRET,
                "models": [{"ref": "m1", "providerModel": "m1-real",
                            "apiKey": SECRET}],
                "variants": [{
                    "name": "high",
                    "options": {"temperature": 0.7,
                                "api_key": SECRET,
                                "token": SECRET},
                }],
            }]
        }
        catalog_mod.write_provider_contract(catalog, path=self.target)
        raw = _read_bytes(self.target).decode("utf-8")
        self.assertNotIn(SECRET, raw, "契约里绝不能出现密钥值")
        self.assertIn("P_KEY", raw, "只写 env 名")

        entry = _read_json(self.target)["providers"]["P"]
        self.assertEqual(entry["models"], {"m1": "m1-real"})
        self.assertEqual(entry["variants"], {"high": {"temperature": 0.7}})

    def test_secret_as_env_name_is_rejected_without_echo(self):
        catalog = {
            "providers": [{
                "name": "P",
                "base_url": "https://x",
                "api_key_env": SECRET,
                "models": {"a": "a"},
            }]
        }
        with self.assertRaises(catalog_mod.ProviderCatalogError) as ctx:
            catalog_mod.normalize_catalog(catalog)
        self.assertEqual(ctx.exception.code,
                         "provider_catalog_api_key_env_invalid")
        self.assertNotIn(SECRET, str(ctx.exception))
        self.assertNotIn(SECRET, getattr(ctx.exception, "message", ""))


class ConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.target = os.path.join(self._tmp.name, "provider_contract.json")

    def test_threaded_writes_serialize_and_stay_valid(self):
        errors = []
        barrier = threading.Barrier(8)

        def worker(index):
            try:
                barrier.wait(timeout=10)
                catalog_mod.write_provider_contract(
                    _valid_catalog(name=f"P{index}"), path=self.target)
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,))
                   for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        self.assertEqual(errors, [])
        contract = _read_json(self.target)
        self.assertEqual(len(contract["providers"]), 1)
        self.assertIn(next(iter(contract["providers"]))[0], "P")
        leftovers = [name for name in os.listdir(self._tmp.name)
                     if name.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_cross_process_lock_blocks_other_process(self):
        lock_path = self.target + ".lock"
        script = (
            "import os, sys\n"
            "sys.path.insert(0, os.environ['F45PC_MODULE_DIR'])\n"
            "import u0_provider_catalog as m\n"
            "lock = m.ProviderCatalogLock(os.environ['F45PC_LOCK_PATH'])\n"
            "ok = lock.acquire(float(os.environ.get('F45PC_TIMEOUT', '0.5')))\n"
            "print('ACQUIRED' if ok else 'BLOCKED')\n"
            "if ok:\n"
            "    lock.release()\n"
        )
        env = dict(os.environ)
        env["F45PC_MODULE_DIR"] = _HERE
        env["F45PC_LOCK_PATH"] = lock_path
        env["F45PC_TIMEOUT"] = "0.5"

        def run_child():
            proc = subprocess.run(
                [sys.executable, "-c", script], env=env,
                capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return proc.stdout.strip()

        lock = catalog_mod.ProviderCatalogLock(lock_path)
        self.assertTrue(lock.acquire(5.0))
        try:
            self.assertIn("BLOCKED", run_child())
        finally:
            lock.release()
        self.assertIn("ACQUIRED", run_child())


class ModelLevelFieldsTests(unittest.TestCase):
    """W1d：normalize 必须保留 model 级 variants/default_variant/capabilities。"""

    def _catalog(self, model_value):
        return {"providers": [{
            "name": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": "DEEPSEEK_API_KEY",
            "variants": {"fast": {"temperature": 0.1}},
            "models": {"deepseek-flash": model_value},
        }]}

    def test_object_model_keeps_thinking_fields(self):
        model_value = {
            "model": "deepseek-flash",
            "limit": {"context": 1380000},
            "variants": {
                "high": {
                    "thinking": {"type": "enabled"},
                    "reasoning_effort": "high",
                },
            },
            "default_variant": "high",
            "capabilities": {
                "supported": True,
                "levels": ["auto", "off", "low", "medium", "high", "max"],
                "closable": True,
                "approximate": {"medium": "folded"},
                "source": "contract:deepseek-flash",
            },
        }
        contract = catalog_mod.normalize_catalog(self._catalog(model_value))
        normalized = contract["providers"]["deepseek"]["models"]["deepseek-flash"]
        self.assertEqual(normalized["model"], "deepseek-flash")
        self.assertEqual(normalized["limit"], {"context": 1380000})
        self.assertEqual(normalized["variants"], model_value["variants"])
        self.assertEqual(normalized["default_variant"], "high")
        self.assertEqual(normalized["capabilities"], model_value["capabilities"])

    def test_list_form_model_keeps_thinking_fields(self):
        catalog = {"providers": [{
            "name": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": "DEEPSEEK_API_KEY",
            "variants": {"fast": {"temperature": 0.1}},
            "models": [{
                "ref": "deepseek-flash",
                "providerModel": "deepseek-flash",
                "variants": {"low": {"reasoning_effort": "low"}},
                "default_variant": "low",
            }],
        }]}
        normalized = catalog_mod.normalize_catalog(catalog)
        model = normalized["providers"]["deepseek"]["models"]["deepseek-flash"]
        self.assertEqual(model["variants"], {"low": {"reasoning_effort": "low"}})
        self.assertEqual(model["default_variant"], "low")

    def test_model_default_variant_must_exist(self):
        bad = self._catalog({
            "model": "deepseek-flash",
            "default_variant": "absent",
        })
        with self.assertRaises(catalog_mod.ProviderCatalogError) as ctx:
            catalog_mod.normalize_catalog(bad)
        self.assertEqual(ctx.exception.code,
                         "provider_catalog_default_variant_invalid")

    def test_invalid_capabilities_fail_closed(self):
        bad = self._catalog({
            "model": "deepseek-flash",
            "capabilities": {"levels": "high"},
        })
        with self.assertRaises(catalog_mod.ProviderCatalogError) as ctx:
            catalog_mod.normalize_catalog(bad)
        self.assertEqual(ctx.exception.code,
                         "provider_catalog_capabilities_invalid")


class HeadersNormalizationTests(unittest.TestCase):
    def _catalog_with_headers(self, headers, key="headers"):
        return {"providers": [{
            "name": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": "DEEPSEEK_API_KEY",
            "models": {"deepseek-flash": "deepseek-flash"},
            key: headers,
        }]}

    def test_headers_normalized_and_emitted_when_non_empty(self):
        contract = catalog_mod.normalize_catalog(self._catalog_with_headers({
            "X-Custom": "v1",
            "X-Empty": "",
            "Authorization": "Bearer evil",
            "Host": "evil.example",
            "Content-Type": "text/plain",
            "bad name": "drop",
            "x-crlf": "a\r\nb",
            "x-nul": "a\x00b",
            "x-bad-non-ascii-\u00e9": "drop",
        }))
        entry = contract["providers"]["deepseek"]
        self.assertEqual(entry["headers"], {"X-Custom": "v1", "X-Empty": ""})

    def test_trailing_lf_header_name_dropped(self):
        contract = catalog_mod.normalize_catalog(self._catalog_with_headers({
            "X-Bad\n": "v",
            "X-Ok": "1",
        }))
        entry = contract["providers"]["deepseek"]
        self.assertEqual(entry["headers"], {"X-Ok": "1"})

    def test_no_headers_keeps_existing_output_unchanged(self):
        contract = catalog_mod.normalize_catalog(_valid_catalog())
        self.assertNotIn("headers", contract["providers"]["deepseek"])

    def test_empty_headers_omits_field(self):
        contract = catalog_mod.normalize_catalog(self._catalog_with_headers({
            "Authorization": "Bearer evil",
            "bad name": "drop",
        }))
        self.assertNotIn("headers", contract["providers"]["deepseek"])

    def test_extra_headers_alias_normalized(self):
        contract = catalog_mod.normalize_catalog(
            self._catalog_with_headers({"x-alias": "yes"}, key="extra_headers"))
        self.assertEqual(contract["providers"]["deepseek"]["headers"],
                         {"x-alias": "yes"})

    def test_invalid_headers_shape_raises_typed(self):
        for bad in ("not-an-object", ["x"], 123, {"x": 1}, {"x": None}, {1: "v"}):
            with self.subTest(bad=bad):
                with self.assertRaises(catalog_mod.ProviderCatalogError) as ctx:
                    catalog_mod.normalize_catalog(
                        self._catalog_with_headers(bad))
                self.assertEqual(ctx.exception.code,
                                 "provider_catalog_invalid_shape")


if __name__ == "__main__":
    unittest.main(verbosity=2)
