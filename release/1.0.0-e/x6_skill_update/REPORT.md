# X6 打包 skill 1.0.0-e 更新自证

- 维护叶：X6 打包 skill 维护叶（general 新会话）
- 日期：2026-12-20
- 写面：仅 `.opencode/skills/X6-eureka-packaging-intent/SKILL.md`、`.trae/documents/20261215_模块0_打包意图skill.md`、本证据目录。
- 边界：未运行构建 / 测试 / 安装；未改动其它文件；未问询。

## 1. 行数

- `SKILL.md` 最终行数：**496**（限制 ≤500）。
- 为控行数：压缩顶部/章节空行，把 I-22 并入 §1 末段前（旧事实零删改）；追加 1.0.0-e 维护记录（I-22 / A36 / §3 段 / §4.4 item 16 / P-50 / changelog 行）。

## 2. 自证 grep（SKILL.md 命中计数）

| 关键词 | 命中数 |
|---|---|
| `1.0.0-e` | 15 |
| `no_provider_key` | 6 |
| `7za` | 12 |
| `Can't allocate required memory` | 5 |
| `free` | 13 |
| `Exa` | 13 |

## 3. 1.0.0-e 事实依据（只读引用）

- 独立复核：`test_reports/release_1_0_0_e/final_verify/REPORT.md`（本复核范围 PASS；完整发布未闭合：安装/首启/UI 实机/干净机/签名未验）。
- setup：`806,425,957` B / mtime `2026-12-20 00:14:24` / sha256 `347bab12583410f543220f3bb7f124c07ba4c8482139219b99824667595e2575` / VersionInfo `1.0.0-e`；preflight 332/0/0；dist 顶层 3 项；旧 d 归档 `dist_1.0.0-d_archive`。
- `app.asar`：`72ff6cae…bd54d` 含设置页 UI 标签 / radio data attr / 三语文案。
- `builtin_tools.py`：sha256 `5fd363a9…84b59`（源与 win-unpacked 一致），含 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`、`_free_search_provider`、`_parse_text_search_blocks`、`_provider_keys_overlay`、`DIRECT_RETRY_USER_AGENT = "opencode"`、`_search_config_candidates`。
- 打包坑：attempt1 NSIS `7za a -mx=9` 失败 `Exit code 8 / ERROR: Can't allocate required memory!`（当时物理可用 13GB；非源码/配置错误）；半成品归档 `dist_failed_attempt1_7za_memory`；clean dist/preflight 重试一次成功（attempt2 rc=0 / 309.46s）。

## 4. 沉淀的验证方法

- 打包后除 preflight 外，必须用 win-unpacked Python 清空全部 `EUREKA_*` / `EXA_API_KEY` / `PARALLEL_API_KEY` / `DEEPSEEK_API_KEY` / `PYTHONPATH` / `PYTHONHOME` 且 `REPO_ROOT` 指向空目录，做 live free 搜索（`session_id` 偶→exa、奇→parallel 均出现；Exa 文本解析后 title/url 非空）+ webfetch 探针。
- 核对 asar/bundle 含设置页文案与 radio `data-eureka-search-provider-option`。
- 独立复核 `release_1_0_0_e/final_verify/REPORT.md` PASS；目标机安装/首启/UI 仍未验，不宣称完整发布闭合。
