# f30 residual-clear · leaf1（文案/令牌面）收口小结

> 执行：2026-10-19（续接批）。裁定原文：「现在切。不应该到收口再做。因为还存在后续整体视觉的统一。现在不切，就会带来传递性污染决策」。
> 写面：`src/renderer/src/**`（i18n + onboarding 组件）+ `test_reports/f30/**`。**未启动 dev**（静态/脚本级验证）。
> 快照：`pre_change/`（15 文件 + `SNAPSHOT_MANIFEST.txt`）；收口 `post_change_manifest.txt`。

## ① 任务一：提供商品牌面字面清理（逐项处置）

### 1.1 已处置（改前 → 改后）

| # | file:line（改前） | 载体/语境 | 改前 | 改后 | 类别 |
|---|---|---|---|---|---|
| 1 | `pages/onboarding/components/WelcomePage.tsx:82-90` | onboarding 首屏 CherryIN 登录按钮（推广位） | `<Button onClick={handleCherryInLogin}>{t('onboarding.welcome.login_cherryin')}</Button>`（"登录 CherryIN"） | **整块去除** | 去除 |
| 2 | 同文件 `:17` `:30-63` | CherryIN OAuth 登录链路 | `CHERRYIN_OAUTH_SERVER` + `handleCherryInLogin`（oauthWithCherryIn→fetchModels→toast connected→setStep） | **整链去除**（含 `useProvider('cherryin')`/`fetchModels`/logger/toast 引用） | 去除 |
| 3 | 同文件 `:92-94` | 登录块分隔线 | `<Divider>or_continue_with</Divider>` | **去除**（登录块删后无对照项） | 去除 |
| 4 | 同文件 `:21` `:24` | 登录态 prop | `setCherryInLoggedIn` prop + 状态回传 | **去除**；`OnboardingPage.tsx:32` 状态与 `:59-61` 传参同步去除 | 去除（联动） |
| 5 | `OnboardingPage.tsx:59-61` / `components/SelectModelPage.tsx:10,15,24` | 登录态消费 | `cherryInLoggedIn` prop + `{!cherryInLoggedIn && <BackButton/>}` | prop 去除；返回按钮**常显**（行为等价：登录块移除后状态恒 false） | 去除（联动） |
| 6 | i18n `onboarding.welcome.subtitle`（zh-cn L3079） | 欢迎页副标题 | "使用 CherryIN 服务商可畅享顶级 AI 服务"（12 语言均含 CherryIN） | **中性化去品牌**（12 文件）：如 zh-cn「畅享顶级 AI 服务」/ en「Enjoy top-tier AI services」 | 中性化 |
| 7 | i18n `onboarding.welcome.login_cherryin`（zh-cn L3080） | 登录按钮文案 | "登录 CherryIN" | **删除**（12 文件 = 12 key-instances） | 去除（专属键） |
| 8 | i18n `onboarding.toast.connected`（zh-cn L3077） | 登录成功 toast | "成功连接 CherryIN" | **删除**（12 文件） | 去除（专属键） |
| 9 | i18n `onboarding.welcome.or_continue_with`（zh-cn L3081） | 分隔线文案 | "或" / "or continue with" | **删除**（12 文件） | 去除（专属键） |
| 10 | i18n `settings.provider.oauth.cherryIn`（zh-cn L5596；子键 description/logged_in/login_button/logout_button/title） | 死键（0 引用；CherryIN 字面） | 「使用 OAuth 2.0 登录 CherryIN」等 5 子键 | **整对象删除**（12 文件 = 60 key-instances） | 去除（死键） |
| 11 | i18n `onboarding.welcome.other_provider` | 保留按钮（现为唯一 CTA） | "选择其他服务商"/"Choose Other Providers"（「其他」原相对于 CherryIN 登录） | **中性化**："选择服务商"/"Choose a Provider"（12 文件） | 中性化（UI 联动） |

- 布局补偿：welcom 页唯一主操作「选择提供商」按钮升为 `type="primary"`（记录，可被后续视觉收敛段覆盖）；副标题保留（去品牌）以避免标题区视觉空缺——按裁定「去除致布局空缺→改中性化」的兜底分支。
- 件数：**3 个组件文件 + 12 个 i18n 文件**；i18n **删除 48 路径实例 = 96 key-instances**（含 `oauth.cherryIn` 5 子键展开）+ **中性化 24**（subtitle + other_provider）；脚本 `apply_leaf1_i18n.py`（120 ops = 12 文件 × 10 顶层操作，dry→exec 两跑留痕）+ `neutralize_other_provider.py`（12 ops）。

### 1.2 保守保留（按裁定「保守可留服务真实名但去 cherry 品牌修饰」；未改动，逐项留痕）

| # | file:line | 内容 | 判据 |
|---|---|---|---|
| K1 | `config/providers.ts:70-79` | `CHERRYAI_PROVIDER`（id `cherryai` / name `CherryAI` / apiHost `api.cherry-ai.com` / models） | provider registry 功能本体（不改，避免配置断裂） |
| K2 | `config/providers.ts:82-92` | `cherryin` provider 条目（id/name/apiHost `open.cherryin.net`） | 同上 |
| K3 | `config/providers.ts:748` | `PROVIDER_LOGO_MAP.cherryin → cherryin.png` | 服务图标（红色 "IN" 字标，非 cherry 图形）；服务标识 |
| K4 | `config/providers.ts:836-846` | `PROVIDER_URLS.cherryin`（official/apiKey/docs/models → open.cherryin.net） | 官网/服务链接（服务标识） |
| K5 | i18n `provider.cherryin`（12 文件；`i18n/label.ts:38` 消费） | provider 列表显示名 "CherryIN" | **服务真名**（保守保留） |
| K6 | `pages/settings/ProviderSettings/CherryINSettings.tsx:12-23` | API host 选择（加速域名/国际域名） | provider 功能设置（实为服务功能面板） |
| K7 | `pages/settings/ProviderSettings/CherryINOAuth.tsx:15-16,190,192-198` | OAuth 登录/余额/充值面板（logo + open.cherryin.net + 服务文案） | provider 功能面登录面板；服务身份（注：OAuth 回调受 B1 scheme 变更影响 = 观察项②，功能缺陷非本叶） |
| K8 | `pages/settings/ProviderSettings/ProviderSetting.tsx:119,403,481,582-583` | `isCherryIN` 分支接线 | 功能接线 |
| K9 | `pages/settings/ProviderSettings/AddProviderPopup.tsx:262` | 类型选项 label `CherryIN` | provider 类型真名 |
| K10 | `pages/home/components/SelectModelButton.tsx:54-61` | **home「Qwen｜CherryAI」载体**：输入栏模型选择按钮（通用「模型 \| 提供商」展示）；providerName 取自 `getProviderName(model)` → registry `name: 'CherryAI'` | **provider 事实标签** → 保守留名（改需动 registry name/默认模型 provider = 功能面） |
| K11 | `store/mcp.ts:99,130,144,153,166,175,187,200,209,223,232` + `utils/mcp-tools.ts:72` | 内置 MCP 服务 `provider: 'CherryAI'` 归属字段 | 功能数据标识 |
| K12 | `config/models/default.ts:6` | 默认模型 provider `cherryai` | 功能默认值 |
| K13 | `services/ErrorDiagnosisService.ts:34,43` | CherryAI free-model 回退 | 功能逻辑 |
| K14 | `utils/export.ts:704,726` | UA `'CherryAI'` | 外联标识头（U12 族） |
| K15 | `aiCore/**`（`providerConfig.ts:125,269` 等）、`hooks/useProvider.ts:53,83`、`utils/oauth.ts`、`store/migrate.ts` | cherryai/cherryin 功能实现/迁移 | 功能实现，保留 |
| K16 | `components/FreeTrialModelTag.tsx:21-33,53,64` + `components/Popups/SelectModelPopup/base-popup.tsx:131,149,214` + `agent-model-popup.tsx:87` | 免费试用模型的「Powered by CherryIN / CherryIN ↗」归属标记（浏览模型时的出处标签 + 跳设置） | provider 归属事实标签（服务真名；底层 `provider.cherryin`）→ 保守保留 |
| K17 | `pages/code/CodeToolsPage.tsx:81`、`pages/code/index.ts:42,44`（provider 支持面清单） | provider id 功能判断 | 功能实现，保留 |
| K18 | `aiCore/utils/__tests__/options.test.ts` 等 | 'cherryin' id 测试 | 指示：测试勿动 |

- 结论：**用户可见字面归零处置完成**（onboarding 推广/登录块去除 + 文案中性化）；服务功能本体按裁定保守保留，逐项记录。
- **全量对账**：`remaining_cherry_refs.md`（282 行命中，25 类）——除「测试（勿动）」外全部为 provider 功能面/服务真名（保守保留）；**`pages/onboarding/` 分组 = 0（清理面归零）**。扫描起点工具说明：本机无 `rg`，以 Grep/Python 等价扫描（`cherryin|cherryai` 大小写不敏感）完成同一清点。

## ② 任务二：死键 13 项删除（逐项计数）

先复核引用（`key_ref_audit.py`，renderer+main 全 src，4 种引用形态）：**13/13 = DEAD（0 引用）** → `refs_before.json`。全删（3 主 + 9 translate）：

| # | key 路径 | 形态 | 12 文件命中→删除 |
|---|---|---|---|
| 1 | `settings.about.checkUpdate.available` | 单键 | 12 → 0（并入父 `checkUpdate` 整删） |
| 2 | `settings.about.checkUpdate.label` | 单键 | 12 → 0（同上） |
| 3 | `settings.about.downloading` | 单键 | 12 → 0 |
| 4 | `settings.about.updateAvailable` | 单键 | 12 → 0 |
| 5 | `settings.general.auto_check_update.title` | 单键 | 12 → 0（并入父 `auto_check_update` 整删） |
| 6 | `settings.general.test_plan.title` | 单键 | 12 → 0（并入父 `test_plan` 整删） |
| 7 | `settings.general.test_plan.tooltip` | 单键 | 12 → 0 |
| 8 | `settings.general.test_plan.version_options` | 单键 | 12 → 0 |
| 9 | `settings.general.test_plan.rc_version` | 单键 | 12 → 0 |
| 10 | `settings.general.test_plan.rc_version_tooltip` | 单键 | 12 → 0 |
| 11 | `settings.general.test_plan.beta_version` | 单键 | 12 → 0 |
| 12 | `settings.general.test_plan.beta_version_tooltip` | 单键 | 12 → 0 |
| 13 | `settings.general.test_plan.version_channel_not_match` | 单键 | 12 → 0 |

- 合计 **156 key-instances（13 × 12）删除**；RED 断言实测旧态 present=156 → GREEN present=0。
- 未删（按指示）：`settings.about.updateError` / `settings.about.updateNotAvailable`（仍被 `hooks/useUpdateHandler.ts` 引用）；`update.*`（`UpdateDialogPopup` 用）；store 字段不动。

## ③ 任务三：i18n:check 历史失败修复

**基线（改前）**：`pnpm i18n:check` = **exit 1**（首错 zh-cn 排序）。独立审计全集：
- 排序违例：zh-cn **3**（root `eureka` 块、`agent.session.delegated`、`agent.u6`）；en-us **4**（+`agent.idePanel`）；zh-tw **4**（+`message.subagent`）；
- zh-tw **缺 10 键**（`agent.idePanel.watcher*`×4 + `agent.session.delegated.*`×5 + `message.subagent.omittedHint`）。

**根因**：
1. 键**插入位置**未按 JS 字典序（UTF-16 码元比较）——D5b 顶层 `eureka` 块、f8/f14/f21 等历史批新增键直接追加/插入（`back`/`minimize`/`searchNoRoot`/`task` 等位置错）；zh-cn 静态模板违规导致 check 在首错即抛。
2. zh-tw 漏同步 10 键（历史批只改主模板/部分 locale）。

**改法**：
1. 3 主 locale **深度稳定排序**（复刻 `scripts/check-i18n.ts` 的 `sortedObjectByKeys` + `lexicalSort`；用 UTF-16-BE 字节序精确等价 JS 码元比较）——仅 3/4/5 个对象实际重排（报告 `i18n_check_fix_report.json` 逐对象列出 before/sorted）。
2. zh-tw 按 zh-cn 释义**繁体化补齐 10 键**（术语对齐既有 zh-tw：恢復/失敗/展開/已中止/已完成；如 `watcherQuiesced`=「watcher 子行程不可用（已熔斷，等待人工恢復）」、`execFailed`=「執行失敗」）。
3. 只修 `locales/`（check-i18n 的检查面）；translate 9 文件不参与该检查（排序/缺键检查不覆盖），未动。

**终态**：`pnpm i18n:check` → **exit 0「i18n 检查已通过」**（`after_i18n_check.txt`；`other_provider` 中性化后**最终态复跑仍 exit 0**）；sort_audit ×3 = SORTED；parity_audit en-us/zh-tw = PARITY-OK。
**前后违例差**：排序违例 11 对象（3+4+4）→ **0**；zh-tw 缺键 10 → **0**。无未决、无假绿。

## ④ 通道 A（红先证 + 器械自检）与其余复跑

| 项 | 结果 | 证据 |
|---|---|---|
| 断言 RED（对 `pre_change` 快照） | **exit 1 / AssertionError**（T2 旧态 present=156；T1 旧态 present=48；subtitle 12 文件含 CherryIN；i18n 残留；onboarding 组件命中） | `assert_red.txt` |
| 断言 GREEN（对当前树） | **exit 0 / 8/8 PASS**（死键 0、删除键 0、subtitle 中性、保守保留在、字面归零、组件 0、check 证据 exit 0） | `assert_green.txt` |
| `scan_brand.py --surface b5` | **Δ = 0**：301 / 57 whitelisted / **244** unwhitelisted（与上一批收口一致）。说明：扫描器 4 模式（cherry-studio/CherryHQ/cherry-ai/kangfenmao）**不覆盖 CherryIN/CherryAI 字面**——本叶字面归零由断言 E/F（专属扫描）与 i18n 键审计证实 | `closing_scan.json` / `closing_scan_console.txt` |
| `pnpm i18n:hardcoded:strict` | 基线 **236**（Renderer 82 / Main 154, exit 1）→ 收口 **236**（同集合**逐条 diff = 0 增 0 减**） | `baseline_i18n_hardcoded.txt` / `after_i18n_hardcoded.txt` |
| `typecheck:web`（tsgo） | **RC0** | `typecheck_web_after.txt` |
| eslint（3 组件） | **exit 0** | `eslint_touched.txt` |
| 测试引用审计 | onboarding 组件 / 删除键 → **0 测试引用**（无测试断裂） | 见报告 ④ 附注 |

## ⑤ 未决项

1. **CherryIN provider 功能本体**（registry/名称/logo/URLs/OAuth 面板/settings 面板）按裁定保守保留。若人类要求连服务标识一并去除 → 需功能决策（provider id/apiHost/域名/OAuth 外部注册同步），超出本叶。
2. **home「Qwen｜CherryAI」** = provider 事实标签（默认模型 Qwen 由 cherryai provider 提供；载体 SelectModelButton 通用「模型 | 提供商」模式）→ 保守留名。如需去除，需改 provider registry `name`/默认模型 provider（功能面）。
3. **CherryIN OAuth 回调断**（B1 scheme 变更观察项②）仍存在——需外部注册同步；非本叶。
4. 白名单未新增；translate 9 文件不参与 `i18n:check`（其排序未修，若未来检查面扩展需另批）。

## ⑥ 防卡口径注

本叶严格按指示三原则执行，与原定义一致：① **无起栈**（本叶静态/脚本级，未启动 dev）；长动作（`i18n:check` / `i18n:hardcoded` / `typecheck:web`）一律 **后台隐藏启动 + 输出落盘 + 定时轮询**（3–5s 间隔、轮询上限 50/60 次，超时即停弃并如实回报）；② 所有子进程**内建 timeout**（`bg_run.py` 480s / runner 600s）+ 迭代上限，无无界循环；③ 未发生失败重试（硬编码检查等一次通过，仅 `i18n:check` 基线按预期红、修后绿）。

---

### 附：关键件数速览

- 任务一：改 15 文件；删除 i18n **96 key-instances**（48 路径实例；含 `oauth.cherryIn` 子树 5 子键 ×12）+ 中性化 **24**（subtitle/other_provider）= **120 key-instances 变动**；保守保留 18 项类别（逐项在表）。
- 任务二：**156 key-instances** 删除（13 × 12）。
- 任务三：排序修 11 对象 + zh-tw 补 **10 键**；`i18n:check` **1 → 0**。

---

## ⓪ 追加节（微叶：AppMenu Help 块移除后的新死键收口，2026-10-19）

**背景**：并行叶 leaf2 已移除 `src/main/services/AppMenuService.ts` 的 Help 菜单块（4 外链：website/documentation/feedback/releases + help 块标签），其 i18n 键疑成死键；本微叶收口。

### A. 引用复核（appMenu 命名簇全量）

- 工具：`audit_appmenu.py`（property access `appMenu.<key>` + quoted 形式；动态拼接探测 `appMenu[` / `appMenu.${` / `translation.appMenu` = **0**）。
- 结果：`appMenu` 键 **33**：**LIVE 28 / DEAD 5**。
- **DEAD（删除）**：`appMenu.help` / `appMenu.website` / `appMenu.documentation` / `appMenu.feedback` / `appMenu.releases`（0 引用）。
- **LIVE（保留）**：about, close, copy, cut, delete, edit, file, forceReload, front, hide, hideOthers, minimize, paste, quit, redo, reload, resetZoom, selectAll, services, toggleDevTools, toggleFullscreen, undo, unhide, view, window, zoom, zoomIn, zoomOut（28 键，均被现行 `AppMenuService.ts` property access 引用）。
- 相邻键核验：题述 `about`/`toggleDevPanel` 一类的“牵连”判定——`about` 仍 LIVE（L36）；无 `toggleDevPanel` 键（实际为 `toggleDevTools`，LIVE L78）。**无其它被同块牵连键**。
- 证据：`appmenu_audit.json`；`appMenu` 对象剩余 28 键/文件（非空，父对象保留）。

### B. 删除逐键计数（3 主 + 9 translate）

| key | 改前（12 文件） | 改后 |
|---|---|---|
| `appMenu.help` | 12 | **0** |
| `appMenu.website` | 12 | **0** |
| `appMenu.documentation` | 12 | **0** |
| `appMenu.feedback` | 12 | **0** |
| `appMenu.releases` | 12 | **0** |
| 合计 | **60 key-instances** | **0** |

- 脚本 `apply_appmenu_cleanup.py`（dry→exec 两跑留痕 `appmenu_apply_{dry,exec}.txt`；`appmenu_cleanup_report.json`）；排序/结构审计：三主 locale SORTED + PARITY-OK。

### C. 快速死键审计（leaf2 其它改动面）

| 面 | 结论 | 证据 |
|---|---|---|
| ① appMenu.* 命名簇全量 | 见 A：5 死键已删；28 存活键保留；无动态拼接 | `appmenu_audit.json` |
| ② PrivacyPopup 相关键 | **仍在用**：组件未移除（leaf2 仅中性化 HTML）；运行时键 `privacy_policy.title`（L56）/`common.decline`（L117）/`common.i_know`（L121）均存在 → 与处置一致，无死键 | `PrivacyPopup.tsx` + 断言 D2 PASS |
| ③ builtin-agents/skills | **不涉 i18n**：builtin agent 由 `src/main/services/agents/services/builtin/BuiltinAgentProvisioner.ts` 读 `resources/builtin-agents`（ID 在 `BuiltinAgentIds.ts`）；i18n 12 文件对 `cherry-assistant`/`builtin-agent` **0 命中** → 资源面替换无 i18n 连带 | grep 审计（0 hit） |

- 附带观察（非本叶写面）：`resources/builtin-agents/cherry-assistant/` 目录名与 `CHERRY_ASSISTANT_AGENT_ID='cherry-assistant-default'` 仍在（资源/主进程面）；`PrivacyPopup` 资源路径仍为 `resources/cherry-studio/`（HTML 已中性化）。→ 归后续资源/主进程面批次。

### D. 终态与通道 A

- **`i18n:check` 终态：exit 0「i18n 检查已通过」**（删除后复跑；后台+日志+轮询）。
- 断言更新：`assert_leaf1.py` 新增 `APPMENU-dead` 组 + D2（appMenu 存活键 spot / PrivacyPopup 键面）。
  - **RED**（`--base pre_change_appmenu`，pre-deletion 快照）：**exit 1 / AssertionError**，唯一失败 = `APPMENU-dead`（present=60 = 5×12）→ `assert_red_appmenu.txt`；
  - **GREEN**（当前树）：**exit 0 / 11/11 PASS** → `assert_green_appmenu.txt`。
- 快照：`pre_change_appmenu/`（12 文件 + manifest）；收口 `post_change_manifest.txt` 已更新。

### E. 未决

- 无（本微叶 5 死键全删；无仍被引用的 appMenu 键；无新未决）。
