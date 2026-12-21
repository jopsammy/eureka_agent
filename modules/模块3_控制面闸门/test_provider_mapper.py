# -*- coding: utf-8 -*-
"""
provider_mapper 自测脚本（Task 2 闭合判据验证）
================================================

覆盖闭合判据：
1. endpointType 枚举判定正确（3 种类型 → 对应 npm 包）
2. 5 字段映射表全部正确
3. 动态 key ``Cherry-{providerName}`` 拼装正确
4. opencode.json 备份→注入→恢复链路完整
5. 不引用任何 CodeToolsService.run() / spawn 路径（模块内无 spawn 导入/调用）

运行：`python test_provider_mapper.py`（标准库 unittest，无需第三方依赖）
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

# 2026-08-26：flat import 需要本文件目录在 sys.path。直跑 `python test_provider_mapper.py`
# 没问题，但 `pytest modules/` 全量收集时 pytest 按包链只插入 modules/ 会收集失败。
# 显式插入本目录，两种跑法都成立。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import provider_mapper as pm

# 三种 endpointType 的示例 Cherry provider（覆盖闭合判据 1）
SAMPLE_ANTHROPIC = {
    "id": "anthropic",
    "apiKey": "sk-ant-demo-key",
    "apiHost": "https://api.anthropic.com",
    "type": "anthropic",
    "adapterFamily": "anthropic",
}
SAMPLE_OPENAI_RESPONSE = {
    "id": "openai",
    "apiKey": "sk-openai-demo-key",
    "apiHost": "https://api.openai.com/v1",
    "type": "openai-response",  # 1.9.13 单数取值（不带 s）
    "adapterFamily": "openai",
}
SAMPLE_OPENAI_COMPATIBLE = {
    "id": "deepseek",
    "apiKey": "sk-deepseek-demo-key",
    "apiHost": "https://api.deepseek.com/v1",
    "type": "openai-compatible",
    "adapterFamily": "openai-compatible",
}


class TestEndpointTypeNpmMapping(unittest.TestCase):
    """闭合判据 1：endpointType 枚举 → npm 包映射。"""

    def test_anthropic_maps_to_ai_sdk_anthropic(self) -> None:
        mapped = pm.map_provider(SAMPLE_ANTHROPIC)
        self.assertEqual(mapped["endpointType"], "anthropic")
        self.assertEqual(mapped["npm"], "@ai-sdk/anthropic")

    def test_openai_response_singular_maps_to_ai_sdk_openai(self) -> None:
        # 关键：1.9.13 取值为单数 openai-response（不带 s），不得误配复数
        mapped = pm.map_provider(SAMPLE_OPENAI_RESPONSE)
        self.assertEqual(mapped["endpointType"], "openai-response")
        self.assertEqual(mapped["npm"], "@ai-sdk/openai")

    def test_openai_compatible_maps_to_ai_sdk_openai_compatible(self) -> None:
        mapped = pm.map_provider(SAMPLE_OPENAI_COMPATIBLE)
        self.assertEqual(mapped["endpointType"], "openai-compatible")
        self.assertEqual(mapped["npm"], "@ai-sdk/openai-compatible")

    def test_missing_type_falls_back_to_default(self) -> None:
        provider = dict(SAMPLE_OPENAI_COMPATIBLE)
        del provider["type"]
        mapped = pm.map_provider(provider)
        self.assertEqual(mapped["endpointType"], "openai-compatible")
        self.assertEqual(mapped["npm"], "@ai-sdk/openai-compatible")

    def test_unknown_type_falls_back_to_default(self) -> None:
        provider = dict(SAMPLE_OPENAI_COMPATIBLE)
        provider["type"] = "weird-unknown"
        mapped = pm.map_provider(provider)
        self.assertEqual(mapped["endpointType"], "openai-compatible")
        self.assertEqual(mapped["npm"], "@ai-sdk/openai-compatible")

    def test_type_case_and_whitespace_normalized(self) -> None:
        provider = dict(SAMPLE_OPENAI_RESPONSE)
        provider["type"] = "  OpenAI-Response  "
        mapped = pm.map_provider(provider)
        self.assertEqual(mapped["endpointType"], "openai-response")
        self.assertEqual(mapped["npm"], "@ai-sdk/openai")


class TestFiveFieldMapping(unittest.TestCase):
    """闭合判据 2：5 字段映射表全部正确。"""

    def test_full_five_field_mapping(self) -> None:
        mapped = pm.map_provider(SAMPLE_OPENAI_COMPATIBLE)
        # id → providerID（透传）
        self.assertEqual(mapped["providerID"], "deepseek")
        # apiKey → apiKey（透传）
        self.assertEqual(mapped["apiKey"], "sk-deepseek-demo-key")
        # apiHost → baseUrl（透传）
        self.assertEqual(mapped["baseUrl"], "https://api.deepseek.com/v1")
        # type → endpointType（枚举映射）
        self.assertEqual(mapped["endpointType"], "openai-compatible")
        # adapterFamily → adapterFamily（透传）
        self.assertEqual(mapped["adapterFamily"], "openai-compatible")

    def test_mapping_entries_match_schema(self) -> None:
        # 映射表常量应与 schema 默认 mapping 的五条 source_field 一一对应
        self.assertEqual(
            [e["source_field"] for e in pm.MAPPING_ENTRIES],
            ["id", "apiKey", "apiHost", "type", "adapterFamily"],
        )
        self.assertEqual(
            [e["target_field"] for e in pm.MAPPING_ENTRIES],
            ["providerID", "apiKey", "baseUrl", "endpointType", "adapterFamily"],
        )

    def test_missing_optional_fields_default_to_empty(self) -> None:
        provider = {"id": "minimal"}
        mapped = pm.map_provider(provider)
        self.assertEqual(mapped["apiKey"], "")
        self.assertEqual(mapped["baseUrl"], "")
        self.assertEqual(mapped["adapterFamily"], "")

    def test_missing_id_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            pm.map_provider({"apiKey": "sk-x", "type": "openai-compatible"})


class TestDynamicKey(unittest.TestCase):
    """闭合判据 3：动态 key ``Cherry-{providerName}`` 拼装正确。"""

    def test_dynamic_key_uses_provider_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config_path = str(Path(tmp) / "opencode.json")
            result = pm.build_opencode_config([SAMPLE_ANTHROPIC], config_path)
            # provider 挂载 key = Cherry-{id}
            self.assertIn("Cherry-anthropic", result["provider"])
            # provider 内部 name 同样为 Cherry-{id}
            self.assertEqual(result["provider"]["Cherry-anthropic"]["name"], "Cherry-anthropic")

    def test_env_var_key_derivation(self) -> None:
        mapped = pm.map_provider({"id": "my-provider.v2", "apiKey": "k", "type": "anthropic"})
        # OPENCODE_API_KEY_ + NAME 大写 + -/. → _
        self.assertEqual(mapped["env_var_key"], "OPENCODE_API_KEY_MY_PROVIDER_V2")

    def test_options_api_key_uses_env_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config_path = str(Path(tmp) / "opencode.json")
            result = pm.build_opencode_config([SAMPLE_ANTHROPIC], config_path)
            entry = result["provider"]["Cherry-anthropic"]
            self.assertEqual(entry["options"]["apiKey"], "{env:OPENCODE_API_KEY_ANTHROPIC}")
            self.assertEqual(entry["options"]["baseURL"], "https://api.anthropic.com")
            # 实际 apiKey 值写入顶层 env（自包含，无 spawn 环境注入）
            self.assertEqual(result["env"]["OPENCODE_API_KEY_ANTHROPIC"], "sk-ant-demo-key")


class TestBackupRestoreRollback(unittest.TestCase):
    """闭合判据 4：opencode.json 备份→注入→恢复链路完整。"""

    def _write_old_config(self, path: Path) -> None:
        old_config = {
            "$schema": "https://opencode.ai/config.json",
            "provider": {
                "builtin-kept": {"npm": "custom", "name": "kept", "options": {"apiKey": "k", "baseURL": "u"}},
                "Cherry-stale": {"npm": "old", "name": "Cherry-stale", "options": {"apiKey": "old", "baseURL": "u"}},
            },
            "model": "gpt-4o",
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(old_config, ensure_ascii=False, indent=2), encoding="utf-8")

    def test_backup_strips_cherry_providers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            self._write_old_config(path)
            backup = pm.backup_config(str(path))
            self.assertIsNotNone(backup)
            parsed = json.loads(backup)
            self.assertIn("builtin-kept", parsed["provider"])
            self.assertNotIn("Cherry-stale", parsed["provider"])
            self.assertEqual(parsed["model"], "gpt-4o")

    def test_backup_nonexistent_file_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(pm.backup_config(str(Path(tmp) / "opencode.json")))

    def test_restore_restores_backup_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            self._write_old_config(path)
            backup = pm.backup_config(str(path))
            # 篡改后恢复
            path.write_text('{"broken": true}', encoding="utf-8")
            pm.restore_config(str(path), backup)
            parsed = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("builtin-kept", parsed["provider"])

    def test_restore_none_deletes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            path.write_text("{}", encoding="utf-8")
            pm.restore_config(str(path), None)
            self.assertFalse(path.exists())

    def test_build_merges_preserves_and_replaces(self) -> None:
        """注入后：保留非 Cherry provider 与顶层字段，旧 Cherry-* 被替换不残留。"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            self._write_old_config(path)
            pm.build_opencode_config([SAMPLE_ANTHROPIC], str(path))
            result = json.loads(path.read_text(encoding="utf-8"))
            providers = result["provider"]
            self.assertIn("builtin-kept", providers)      # 非 Cherry provider 保留
            self.assertNotIn("Cherry-stale", providers)   # 旧 Cherry-* 不残留
            self.assertIn("Cherry-anthropic", providers)  # 新 Cherry-* 挂载
            self.assertEqual(result["model"], "gpt-4o")   # 其他顶层字段保留
            self.assertEqual(result["$schema"], "https://opencode.ai/config.json")

    def test_build_is_idempotent_no_accumulation(self) -> None:
        """二次 build 不累积 Cherry-* provider。"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            pm.build_opencode_config([SAMPLE_ANTHROPIC, SAMPLE_OPENAI_RESPONSE], str(path))
            pm.build_opencode_config([SAMPLE_ANTHROPIC], str(path))
            result = json.loads(path.read_text(encoding="utf-8"))
            cherry_keys = [k for k in result["provider"] if k.startswith("Cherry-")]
            self.assertEqual(sorted(cherry_keys), ["Cherry-anthropic"])

    def test_build_rolls_back_on_failure(self) -> None:
        """映射/注入失败时自动回滚到备份状态。"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            self._write_old_config(path)
            before = path.read_text(encoding="utf-8")
            with self.assertRaises(ValueError):
                pm.build_opencode_config([SAMPLE_ANTHROPIC, "not-a-dict"], str(path))
            # 文件恢复为备份前的剥离内容（Cherry-stale 被剥离是备份语义，非 Cherry 内容保留）
            after = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("builtin-kept", after["provider"])
            self.assertNotIn("Cherry-anthropic", after["provider"])
            self.assertEqual(after["model"], "gpt-4o")
            self.assertNotEqual(after, json.loads(before))  # 备份剥离了 Cherry-stale，内容与原始不同属预期

    def test_build_rolls_back_when_input_not_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            self._write_old_config(path)
            with self.assertRaises(ValueError):
                pm.build_opencode_config(SAMPLE_ANTHROPIC, str(path))  # 非 list
            after = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("builtin-kept", after["provider"])


class TestValidate(unittest.TestCase):
    def test_valid_config_passes(self) -> None:
        ok, issues = pm.validate_opencode_config(
            {"provider": {"Cherry-x": {"npm": "n", "name": "Cherry-x",
                                       "options": {"apiKey": "{env:K}", "baseURL": "u"}}}}
        )
        self.assertTrue(ok, issues)

    def test_invalid_structure_fails(self) -> None:
        ok, issues = pm.validate_opencode_config({"provider": {"Cherry-x": {"npm": "n"}}})
        self.assertFalse(ok)
        self.assertTrue(any("options" in i for i in issues))

    def test_non_dict_config_fails(self) -> None:
        ok, _ = pm.validate_opencode_config(["not", "a", "dict"])
        self.assertFalse(ok)


class TestMisc(unittest.TestCase):
    def test_default_config_path_is_configurable_not_hardcoded(self) -> None:
        default = pm.get_default_config_path()
        self.assertTrue(default.endswith("opencode.json"))
        self.assertIn(".config", default)

    def test_no_spawn_imports_in_module(self) -> None:
        """闭合判据 5：模块不引用 spawn/子进程路径。"""
        import inspect

        source = inspect.getsource(pm)
        for banned in ("subprocess", "spawn(", "os.system", "Popen"):
            self.assertNotIn(banned, source)
        # 仅声明"不在本模块范围"的说明性注释允许存在
        self.assertIn("CodeToolsService.run()", source)  # 仅注释提及边界，非调用


if __name__ == "__main__":
    unittest.main(verbosity=2)
