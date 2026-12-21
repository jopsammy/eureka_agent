# 搜索方案与工具可用性 · Runtime 叶证据

日期：2026-12-19
范围：`modules/模块i_EurekaProkaryon/session/builtin_tools.py` + `test_web_tools.py`（未触碰 UI / public / dist / current-note 等）

## 改动文件与行

| 文件 | 行 | 内容 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | 52-60 | 文件头联网工具说明更新（free/deepseek、免费选路、webfetch UA/403 重试） |
| 同上 | 776-790 | `websearch` 工具 description 更新（保留 `Invoke-WebRequest` / `quota` 兼容性） |
| 同上 | 6920-6961 | 常量：`ENV_PROVIDER_KEYS_PATH` / `ENV_PROJECT_ROOT` / `FREE_SEARCH_PROVIDER` / `DEFAULT_SEARCH_PROVIDER="free"` / 浏览器 UA、按 format Accept、Accept-Language |
| 同上 | 6973-7012 | `_provider_keys_overlay`（每次重读、坏 JSON fail-open）/ `_provider_api_key` / `_deepseek_api_key`（env 优先 + overlay 同名 key） |
| 同上 | 7015-7044 | `_search_config_candidates`（CURRENT_REPO_ROOT → REPO_ROOT → EUREKA_PROJECT_ROOT）/ `_load_search_and_files_config`（第一个实际存在配置文件，缺失/坏 JSON → `{}`，无缓存） |
| 同上 | 7083-7135 | `_section_search_provider_raw` / `_normalize_search_provider`（deepseek 保留，其余 → free）/ `_free_search_provider`（UTF-16LE code units FNV-1a 32-bit，偶→exa 奇→parallel，无 session→exa）/ `_resolve_search_provider`（env 显式 exa/parallel 兼容；deepseek 需 key；缺 key → `deepseek_api_key_missing`） |
| 同上 | 7413-7454 | `_mcp_search`：接受 `free` 并落实际 exa/parallel；EXA/PARALLEL key 走 `_provider_api_key`（含 overlay） |
| 同上 | 7470-7525 | `_run_websearch`：`actual_provider` 记账，`content.provider` 报实际 exa / parallel / deepseek |
| 同上 | 7592-7604 | `_run_webfetch` direct：浏览器 UA + 按 format Accept + Accept-Language；status=403 用 UA `opencode` 重试一次 |
| 同上 | 7396-7471 | `_parse_text_search_blocks`：Exa 公共 MCP 纯文本多块结果解析（仅 `---` 且下一非空行 `Title:` 切块；提取 Title/URL/Published/Author/Highlights；`N/A` → date None / site_name 回退 URL hostname） |
| 同上 | 7473-7491 | `_parse_mcp_results`：JSON/列表解析保持；JSON 失败且有 Title 块 → 多结构化条目；无 Title 块 → 旧 `[{"snippet": stripped}]`；空白 → None |
| `modules/模块i_EurekaProkaryon/session/test_web_tools.py` | 25-66 | 清理环境变量集合增 `EUREKA_PROVIDER_KEYS_PATH`/`EUREKA_PROJECT_ROOT`；`_ctx`/`_dot` 支持 session_id |
| 同上 | 97-194 | provider 矩阵用例更新/扩展（默认 free、旧值归一、env 显式 exa/parallel、deepseek key） |
| 同上 | 689-757 | free FNV 向量、exa/parallel 无 key 与带 key MCP URL/请求形状、overlay EXA key |
| 同上 | 759-830 | DeepSeek key overlay（env 优先、文件重读、坏 JSON fail-open、缺 key detail、webfetch deepseek overlay） |
| 同上 | 831-888 | 配置根优先级（CURRENT_REPO_ROOT > REPO_ROOT > EUREKA_PROJECT_ROOT > 默认）与每次重读无缓存 |
| 同上 | 889-952 | webfetch direct 每 format 请求头、403 重试一次 UA=`opencode`、二次仍 403 不再重试 |
| 同上 | 759-855 | Exa 纯文本 3 块解析（含 `N/A`、正文 markdown `---` 不误切）、长 Highlights 仅按 snippet 截断、JSON/纯文本 fallback/空白既有语义保持 |

## 命令与结果

- 命令：`python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`（workdir=`D:\eureka_agent`，`PYTHONUTF8=1`）
- rc：`0`
- passed：`69` / failed：`0`
- 完整输出：`test_reports/release_1_0_0_e/search_group/runtime/pytest_runtime.txt`

## 真实联网探针（续接轮）

- 入口：清空 `EXA_API_KEY` / `PARALLEL_API_KEY` / `DEEPSEEK_API_KEY` / `EUREKA_DEEPSEEK_API_KEY` / `EUREKA_SEARCH_PROVIDER` / `EUREKA_PROVIDER_KEYS_PATH` / `EUREKA_PROJECT_ROOT` / `EUREKA_DEEPSEEK_BASE_URL` / `F701_MODEL_BASE` / `EUREKA_FETCH_PROVIDER` 的子进程，`dispatch_tool("websearch", {"query": "opencode websearch exa parallel"}, ctx(session_id="ses_probe_20261219_b"))`。
- 结果：`ok=true`，`provider=exa`，`elapsed_s=0.64`，`count=8`，8 条 title / url 均非空，`site_name` 合理（opencode.ai / github.com / David），每条 `snippet_len=500`（长 Highlights 按契约截断故 `truncated=true`）。
- 证据：`test_reports/release_1_0_0_e/search_group/runtime/live_probe_exa.txt`（未打印任何 key）。

## FNV 选路交叉核对（与 opencode `encode.ts` checksum 对拍）

- Node 侧 `checksum` 对 `ses_demo` → `exa`、`ses_abc` → `parallel`、`😀x` → `exa`；Python `_free_search_provider` 同结论。
- 代理对反例：`😀` 按 UTF-16 code units 为偶数 → `exa`；按 code point 朴素迭代会得 `parallel`，测试锁死 UTF-16 语义。

## 残余 / 风险

- 单元测试网络调用均 mock；续接轮补充的 live probe 仅对真实公共 Exa MCP 跑了一次（`ses_probe_20261219_b`，0.64s，count=8）；Parallel 本轮未重跑真实探针（主线程此前实测 0.9s / 3 条正常），DeepSeek 未做真实联网。
- Exa 每条 Highlights 超过 500 字符时按既有 snippet 上限截断，故 `truncated=true` 属预期；如需更长片段需另行调整 `SEARCH_SNIPPET_MAX_CHARS`（本次未改）。
- 旧配置文件 `search.provider` 的 `exa|parallel|auto` 按冻结契约归一为 `free`；env `EUREKA_SEARCH_PROVIDER` 显式 `exa|parallel` 保留兼容。
- `EUREKA_PROJECT_ROOT` 回退仅在单测覆盖，未在真实打包运行态核验（归属 UI/启动链路范围）。
- UI 设置页为共享契约另一叶产物，本叶未修改；`deepseek_api_key_missing` detail 由工具层返回，UI 提示文案由 UI 叶承担。
- 本叶仅完成分配单元，不宣称整体发布闭合。
