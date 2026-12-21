# G2 · 搜索与文件设置 + 核侧配置优先级 · RESULT

> 角色：叶（实现 + 自测）。范围：设置页「搜索与文件」区段 + `.eureka/config/search_and_files.json` 读写 + 核侧配置优先级。
> 契约 revision 1，**不含密钥**（密钥由 env：`EXA_API_KEY` / `PARALLEL_API_KEY` / `DEEPSEEK_API_KEY`）。

## 1. 配置文件契约（冻结）

路径：`<项目根>/.eureka/config/search_and_files.json`

```json
{
  "version": 1,
  "search": {"enabled": true, "provider": "auto|exa|parallel|deepseek", "max_results": 8},
  "fetch": {"enabled": true, "provider": "auto|direct|deepseek"},
  "files": {"enabled": true, "default_purpose": "text_recognition|rich_layout_recognition|user_data", "max_attachments": 20}
}
```

- 缺失文件 = 全默认；非法值 = 逐字段回落默认（不崩）。
- 写回按契约重建（丢弃未知字段），**不写任何密钥**。

## 2. 改动清单

### A. 核侧 `modules/模块i_EurekaProkaryon/session/builtin_tools.py`
- 新增 `_load_search_and_files_config()`（**每次调用重读文件**，无跨 turn 缓存）+ `_section_bool/_section_int/_section_provider` 逐字段解析。
- `_resolve_search_provider(cfg)` / `_resolve_fetch_provider(cfg)`：**env > 文件 > 默认**（逐字段独立）。
- `websearch`：`search.enabled=false` → `{"ok":false,"error_code":"tool_disabled","name":"websearch"}`；`search.max_results` 作 `numResults` 缺省（仍夹取 1..20）。
- `webfetch`：`fetch.enabled=false` → `tool_disabled`；`fetch.provider` 作 `EUREKA_FETCH_PROVIDER` 的文件层来源（env 优先）。

### B. 设置页 `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx`
- 新增 `<SettingGroup>`「搜索与文件」（只追加，不动既有 3 组）：联网搜索开关 / 搜索 provider / 结果数(1–20) / 网页抓取开关 / 抓取 provider / 文件输入开关 / 默认解析方式 / 附件上限(1–20) / 只读密钥提示 / 保存 + 刷新。
- 复用既有 `readJsonIfExists` / `writeJson` / `joinPath`；读写 `<root>/.eureka/config/search_and_files.json`。
- 读取失败/字段非法 → 显示默认值 + hint 区提示。
- 纯函数（导出）：`buildSearchFilesDraft` / `validateSearchFilesInput` / `serializeSearchFilesConfig` / `parseSearchFilesConfig`（另导出类型与 `DEFAULT_SEARCH_FILES_INPUT`）。
- 机判锚：`data-eureka-search-*` / `data-eureka-fetch-*` / `data-eureka-files-*` / `data-eureka-search-files-{save,reload,status,error,warnings}`。

### C. i18n（三语言只追加，key 相同、值本地化）
- `settings.eureka.search.*` ×14
- `settings.eureka.files.*` ×10
- `inputbar.attachments.*` ×7
- **合计 31 key × 3 语言 = 93 条**；未改动任何既有 key。

### D. 测试
- 新增 `.../pages/settings/__tests__/eurekaSearchSettings.test.ts`（纯逻辑 → jsdom `renderer` project，AGENTS §4.8 例外）。
- `test_web_tools.py` 追加 5 例（非法回落 / 文件 max_results+fetch.provider / env 覆盖文件 / search disabled / fetch disabled）。

## 3. 验证（真实数字）

| 项 | 命令 | 结果 |
|---|---|---|
| 核侧 web 工具 | `python -m pytest test_web_tools.py` | **40 passed**（含 5 新例） |
| 核侧 builtin_tools 回归面 | 6 个相关测试文件 | **187 passed** |
| 纯函数单测 | `vitest run --project renderer eurekaSearchSettings.test.ts` | **8 passed** |
| 既有组件回归（浏览器） | `vitest run --project renderer-browser SemGuiEurekaConfigSettings.f702.test.tsx` | **10 passed**（无回归） |
| Web typecheck（tsgo） | 全量 web | 我未引入错误；仅 4 条**既有**无关错误（`traceAggregator.ts`、3 个 SemGui 测试文件） |

## 4. 残余风险

1. **设置生效时机**：核**每次工具调用**重读配置文件（非进程内缓存），故改配置后**下一次 `websearch`/`webfetch` 调用即生效**，无需重启。但 UI 写入的是「用户输入的项目根」，而核读取的是模块上溯 4 层的 `REPO_ROOT`——**两者须指向同一工程根**，否则设置不生效（当前未做强一致校验）。
2. `files.enabled` / `default_purpose` / `max_attachments` 已入库并由 UI 读写，但**核侧目前尚无文件输入消费方**（契约 A 只要求 search/fetch 工具门控）；属为后续文件输入能力预留。
3. `inputbar.attachments.*` 7 个 i18n key 已就位，但**暂无消费组件**（预留）。
4. 浏览器测试环境无 i18n provider，`useTranslation` 触发 `react-i18next` 警告（仅告警，不影响断言与运行期）。
5. 未做真实 GUI 端到端点选活测（本叶仅纯函数单测 + 既有组件回归），端到端保存/读回未由本叶见证。
6. Web typecheck 的 4 条错误为既有历史项，与本次改动无关。
