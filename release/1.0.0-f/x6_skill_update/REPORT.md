# X6 skill 更新证据 · 1.0.0-f（2026-12-20）

## 授权写面（仅此二项 + 本证据目录）
- `.opencode/skills/X6-eureka-packaging-intent/SKILL.md`
- `.trae/documents/20261215_模块0_打包意图skill.md`
- `test_reports/release_1_0_0_f/x6_skill_update/REPORT.md`（本文件）

## 更新内容
- `SKILL.md`：§1 新增 **I-23**；§2 新增 **A37**；§3 追加 2026-12-20 02:12 1.0.0-f 实况条；§4.4 新增 item 17；§5 新增 **P-51**；§6.2 追加 changelog 行；压缩旧空行控行数（旧事实零删改）。
- `.trae/documents/20261215_模块0_打包意图skill.md`：追加「维护记录（2026-12-20 02:12 · 1.0.0-f DeepSeek 搜索 key 同步/回退 / 出包 / 验证沉淀）」。

## 事实摘要
- 1.0.0-e 实机：free 默认成功 provider=parallel，但选 DeepSeek 搜索后稳定 `search_provider_unavailable`/`deepseek_api_key_missing`（用户已在模型服务配好 key）；根因：主进程只同步当前会话模型 provider 的 key overlay，非当前 DeepSeek provider key 不进 `provider_keys.json`；运行时只读 env/DEEPSEEK_API_KEY、单 contract deepseek 条目，不按 contract `api_key_env` 读自定义 id 官方 DeepSeek；缺 key 无回退。
- 修复：主进程 `isDeepSeekSearchProvider`（id deepseek 或 host deepseek.com/*；排除 minimax/opencode-go）+ `syncProkaryonSearchProviderKeys` 每次 prokaryon invoke 同步所有官方 DeepSeek provider 契约+key（即使非当前模型）；运行时 overlay env→userData→temp、contract 多官方条目优先选有 key 的、base 去 `/v1` 防 `/v1/v1`、search/webfetch 共用；显式 deepseek 无 key 透明回退 free + `content.fallback={from:deepseek,reason:deepseek_api_key_missing}`；顶部 Chatbox 搜索设置加提示块+跳转 `/settings/eureka`（state `focusSection=eureka-search`）+ Eureka 搜索区 id 滚动，三语。
- 产物：setup `806,528,771B` / mtime `2026-12-20 02:12:55` / sha256 `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46`；VersionInfo 1.0.0-f；preflight 332/0/0；attempt1 rc0 274.86s（无 7za 错误）；旧 e 归档 `dist_1.0.0-e_archive`；`app.asar` `76ab6f93…de1d7a` 含提示/跳转文案与 main sync 标记；`builtin_tools` sha `a0061eb9…f49cac2f`。
- 验证沉淀：独立复核 84+70+36 tests；打包态 live 要隔离 `EUREKA_INSTANCE_TAG`/清 `EUREKA_USER_DATA_DIR` 等避免宿主 temp `eureka-provider-keys-default.json` 假命中（本次确实遇到宿主 temp key 使首次 fallback probe 返回 deepseek）；temp project config `provider=deepseek`+无 key 复现目标场景应回退 free 且 `content.fallback`；temp contract（默认无 key deepseek + 自定义 `my-ds` deepseek.com + overlay `EUREKA_PKEY_MY_DS` fake key）验证多条目选有 key 不发真实 HTTP；独立 `release_1_0_0_f/final_verify/REPORT.md` PASS；目标机安装/首启/UI/真实 DS Key 联网未验。

## 自证
- `SKILL.md` 最终行数：**491**（≤500，旧事实零删改）。
- grep 命中（均存在）：`1.0.0-f`、`deepseek_api_key_missing`、`syncProkaryonSearchProviderKeys`、`fallback`、`eureka-search`。
- 边界：未运行构建/测试；未改授权外文件；未调用 question。
