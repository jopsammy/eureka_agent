# 1.0.0-i 搜索默认免费定稿核对 — 证据索引

日期：2026-12-21
变更档：`.trae/documents/20261221_模块i_搜索默认免费定稿核对.md`

## 结论

- 生产代码零修改：UI `DEFAULT_SEARCH_FILES_INPUT.searchProvider = 'free'`；内核 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER = 'free'`；缺失配置/缺失 provider/旧值/未知值均回落 free。
- 打包模板/种子：`.eureka/config_template/` 仅 `.gitkeep`；`public/config_template/` 与 `resources/runtime/public/config_template/` 无 `search_and_files.json`；`before-pack.js` 仅复制 `.eureka/{rules,skills,agents}` 到 templates，不复制 config；全仓源码/脚本无写入 deepseek 默认的种子逻辑。
- 随包镜像 `resources/runtime/modules/模块i_EurekaProkaryon/session/builtin_tools.py` 抽查同为 free 默认。

## 测试日志

| 文件 | 说明 |
|---|---|
| `pytest_baseline.log` | `python -m pytest "modules/模块i_EurekaProkaryon/session/test_web_tools.py" -q` → 84 passed, rc=0 |
| `pytest_final.log` | 同上（新增 2 用例后）→ 86 passed, rc=0 |
| `vitest_baseline.log` | `vitest run --project renderer .../eurekaSearchSettings.test.ts` → 30 passed, rc=0 |
| `vitest_final.log` | 同上（新增 1 用例后）→ 31 passed, rc=0 |

## 测试改动

- `modules/模块i_EurekaProkaryon/session/test_web_tools.py`：新增 `test_default_search_provider_constant_is_free`、`test_new_install_missing_config_defaults_free_even_with_all_keys`。
- `cherry-studio-v1.9/src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts`：新增 `{ search: {} }` 回落 free 用例。
