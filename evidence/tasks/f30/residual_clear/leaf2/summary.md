# F30 残余清除批 · leaf2（面外/配置面）evidence summary

- 日期：2026-10-19
- 范围：任务四（resources/** 及面外 cherry 内容）+ 任务五（三项移除/中性化）
- 写面：`resources/**`、`src/main/services/AppMenuService.ts`、`scripts/**`（涉及项）、`package.json`（scripts 区）、`electron-builder.yml`（releaseInfo 区）、`eslint.config.mjs`/`.oxlintrc.json`（仅 cloudflare ignore 行——任务五「若被配置引用则同步清引用」授权）
- 不启动 dev 栈（静态级验证）；git 只读；未调 question/GN-004。

## 〇. 防卡口径注

按本批操作口径执行（与任务书给的口径一致）：①本叶无起栈类命令；写文件/替换/删除均为单发短动作，无后台长任务；②装置（scan/reference/assert/快照脚本）均为单次执行 + 内置遍历上限（扫描输出截断 20 行/文件）或短超时；③无失败重试路径，全部一次执行并如实记录。与人类原始定义无出入，特此注明。

## 一. 引用核（处置后；全量输出见 `evidence/reference_checks_after.txt`）

| 检索 | 结果 |
|---|---|
| `license.html` | **0 引用**（移除安全） |
| `releases.html` | **0 引用**（移除安全；原 About 页 showReleases 已在早前批次移除） |
| `privacy-zh/en.html` | 1 处 = `PrivacyPopup.tsx:90-91`（**硬编码路径 `resources/cherry-studio/`** → 目录名与文件名必须保持，故 privacy 只能中性化不能移除） |
| `builtin-agents` | 1 处 = `BuiltinAgentProvisioner.ts:57`（读 `agent.json`；`ROLE_TO_TEMPLATE['assistant']='cherry-assistant'` 目录名 = 功能标识 → 目录名保持） |
| `agents-zh/en.json` | 1 处 = `presets/index.ts:60-61`（本地助手预设数据；数据内容扫描 0 品牌命中） |
| `cloudflare-worker` | **0 引用**（两处 eslint/oxlint ignore 已随移除清理） |
| `releaseInfo`（构建配置键） | electron-builder.yml 块已移除；src 中命中均为 updater 代码变量名（D7 处置面，非构建配置） |

## 二. 任务四逐项清点与处置

### 1. `resources/cherry-studio/*.html`

| 文件 | 内容摘要 | 引用链 | 处置 | 类别 |
|---|---|---|---|---|
| `license.html` | AGPLv3 + 「10 人以下企业」附加条款（Cherry 公司法律文本，22 处品牌） | 0 引用 | **移除**（快照保真） | 法律文本→未决（合规裁定） |
| `privacy-en.html` / `privacy-zh.html` | Cherry 公司隐私政策（含品牌、主体声明） | PrivacyPopup（首次启动/版本更新弹窗，硬编码路径） | **中性化**：内容替换为中性构建说明（不适用上游政策、数据本地存储、正式声明待定）；**不改法律条款实质——原文本整体移除而非改写** | 法律文本→未决（入口去留 + 正式声明） |
| `releases.html` | Cherry 发布说明页（`kangfenmao/cherry-studio` releases fetch） | 0 引用 | **移除**（快照保真） | 品牌发布面→已清 |

改前→改后：license 15,039B → 移除；releases 5,965B → 移除；privacy-en 14,876B → 中性化 ~0.8KB；privacy-zh 11,968B → 中性化 ~0.6KB。
目录名 `cherry-studio/` 保持（PrivacyPopup 硬编码路径，改名需动 renderer 写面外）→ **未决**。

### 2. `resources/builtin-agents/cherry-assistant/**`

引用链：`BuiltinAgentProvisioner.ts` 按 `ROLE_TO_TEMPLATE['assistant']='cherry-assistant'` 读 `agent.json`；`.claude/skills` + `plugins.json` 为 agent 技能资产（`plugins.json` 含 size/contentHash 缓存）。

| 项 | 处置 | 说明 |
|---|---|---|
| `agent.json` name/description/instructions（26 处品牌字面） | **替换**：`Cherry Assistant`→`Eureka Assistant`、`Cherry Studio`→`Eureka Agent`、`🍒`→`🤖` | 显示名/描述/提示词 = 品牌字面 |
| `agent.json` `type:"claude-code"` / `skills` 数组 / `accessible_paths`（`CherryStudio` 日志路径） | **保持**（功能标识：类型/技能名/实际数据路径） | 路径未决（随身份批次核证实际 userData 后统一） |
| `.claude/plugins.json` description（2 处） | **替换**（品牌字面） | `filename/sourcePath/name` 保持（功能标识）；**size/contentHash 已按修改后 SKILL.md 重算**（guide 6860B / faq 1134B / issue 1656B / skills-mgr 1632B） |
| `cherry-assistant-guide/SKILL.md` | **品牌替换** + 渠道清理：4 处品牌替换；删除 cherry 官方渠道段（GitHub/社群/官网/邮箱/推荐行）；「Cherry In」改中性「主流聚合服务」（避免替换后失实）；版本更新条注明「本构建无更新源」 | 保留：`name: cherry-assistant-guide`（功能）、Cherry In 服务名与 `open.cherryin.net`、`cherrycss.com`（真实第三方站）、`cherry-studio/`+`CherryStudio` 数据/日志路径（功能） |
| `faq-collector/SKILL.md`（2 处） | **保持**：`.cherry-assistant/faq.md` workspace 路径（功能标识；改则影响存量 FAQ 位置） | → 未决 |
| `issue-reporter/SKILL.md`（6 处） | **保持**：`--repo CherryHQ/cherry-studio` 与渠道引导（真实提交目标；无 eureka 仓库可替代，不发明 URL） | → 未决（提交去向） |
| `skills-manager/SKILL.md`（1 处） | **保持**：`$CHERRY_STUDIO_BUN_PATH`（功能环境变量名；注：src 中已无该变量设置代码，或已失效——见未决） | → 未决 |
| 目录名 `cherry-assistant/` | **保持**（`ROLE_TO_TEMPLATE` 功能标识 + 存量 workspace 兼容） | → 未决（重命名需同步 src 常量与迁移） |

### 3. `resources/data/agents-en.json` / `agents-zh.json`

全文件扫描（1.6MB×2）：**0 品牌命中** → **无需处置**（presets 数据未含 cherry 字样）。

### 4. `resources/skills/**`

| 文件 | 处置 |
|---|---|
| `find-skills/SKILL.md`（8 处） | **替换 3 处品牌字面**；保留 `CHERRY_STUDIO_BUN_PATH`（功能变量，5 处） |
| `skill-creator/SKILL.md`（2 处） | **替换 2 处**（"Cherry Studio workflow"→"Eureka Agent workflow" 等） |
| `skill-creator/**` 其余（LICENSE.txt=AApache/scripts/html 等） | 0 命中，无需处置 |

### 5. `resources/scripts/**`

| 文件 | 命中形态 | 处置 |
|---|---|---|
| `download.js` | 0 | 无需处置 |
| `install-bun.js` / `install-uv.js` / `install-openclaw.js` | `gitcode.com/CherryHQ/...`、`github.com/CherryHQ/...`（**第三方工具真实 URL**） | **保留**（任务准则：第三方真实 URL 保留；不发明新 URL） |
| `install-bun.js` / `install-uv.js` / `install-ovms.js` / `install-openclaw.js` | `~/.cherrystudio/bin`、`%USERPROFILE%\.cherrystudio`（**功能数据目录**，shell-env.ts/rtk.ts/OpenClawService 共用） | **保持** → 未决（数据目录品牌迁移为大工程，涉及存量用户数据） |

### 6. `resources/database/drizzle/**`

全目录扫描：**0 品牌命中** → **无需处置**（迁移 SQL/meta 快照均无品牌）。

### 7. 主进程 macOS 菜单外链（`AppMenuService.ts`）

- 内容：Help 菜单 4 项外链（cherry-ai.com / cherry-ai.com/docs / CherryHQ issues / CherryHQ releases）。
- 引用链：仅 `AppMenuService` 自身（`isMac` 门控，非 mac 不实例化）；`appMenu.help/website/documentation/feedback/releases` i18n 键随之成死键。
- 处置：**移除整个 Help 菜单块**（4 外链 + 菜单本身；无 eureka 对应渠道、不发明 URL）；`shell` import 一并移除。
- 改前→改后：132 行 → 103 行。
- 死键（交上级归口）：`appMenu.help`、`appMenu.website`、`appMenu.documentation`、`appMenu.feedback`、`appMenu.releases`。

## 三. 任务五三项处置

| # | 项 | 引用链 | 处置 | 理由 |
|---|---|---|---|---|
| 1 | `scripts/cloudflare-worker.js`（529 行；cherry 更新服务 worker：R2 `cherrystudio` bucket + GitHub `kangfenmao/cherry-studio` releases 轮询） | 仅 `.oxlintrc.json:17` 与 `eslint.config.mjs:65` 的 ignore 引用（无运行期依赖） | **移除文件 + 同步清两处 ignore 行** | cherry 服务面、无运行期依赖；ignore 行属任务五授权的「被配置引用则同步清引用」 |
| 2 | `package.json` `"publish"` script（`pnpm build:check && pnpm release patch push`） | 无其它引用（`release` script 独立保留，`scripts/version.js` 无品牌字面） | **移除该条 script** | 发布流程命令（cherry 发布语义）；保留 `release` 功能与 `version.js` |
| 3 | `electron-builder.yml` `releaseInfo` 块（42 行：cherry 1.9.13 更新说明含 CherryIN 等品牌文案） | src 无消费方（updater 已禁用，D7）；仅 electron-builder 构建期 | **移除整块**（快照保真） | 更新说明文本属品牌面；updater 禁用后无消费场景 |

## 四. 通道 A（红先证 + 器械自检）

- 断言：`assert_leaf2.py`（27 项，A~H 组；含「允许清单」设计：功能标识保留类用正断言/精确模式，避免误红误绿）。
- **RED**：对 `pre_change/` 快照 → 预期失败（见 `evidence/red_pre_change.txt`）。
- **GREEN**：对实况 → 预期全过（见 `evidence/green_after_change.txt`）。
- typecheck node（AppMenuService 改动）：`evidence/typecheck_node.txt`。
- 器械自检：断言使用「0 命中 vs 正保留」双向判据（如 find-skills 同时断言品牌 0 与 `CHERRY_STUDIO_BUN_PATH` 保留>0），红跑中对快照的命中与绿跑中对实况的保留形成对照，证明判据非恒真非恒假。

## 五. 未决清单（超写面 / 需人类裁决）

1. **法律文本**：license.html 已移除、privacy 已中性化——「合规文本正式处置（自用构建是否需要任何隐私/许可声明）」待人类裁定。
2. **PrivacyPopup 入口**：弹窗仍会展示中性化页面（首次启动）；入口去留（`PrivacyPopup.tsx`、`privacyPolicyVersion`/`PrivacyPolicyUpdateNotice` 逻辑）在写面外 → 未决。
3. **功能标识类品牌残留（保持项）**：`resources/ch…cherry-studio/` 目录名、`cherry-assistant/` 目录名、`.cherry-assistant/` FAQ 路径、`$CHERRY_STUDIO_BUN_PATH`（且 src 已无设置代码，疑似失效）、`accessible_paths` 的 `CherryStudio` 日志路径、`~/.cherrystudio` 数据目录、`issue-reporter` 的 `CherryHQ/cherry-studio` 提交目标——统一迁移需人类裁决（涉及存量数据/兼容）。
4. **面外残留（写面外，`reference_checks_after.txt` §面外清单）**：src/** 374 文件 2,337 命中（多为 `@cherrystudio` 包名、`cherryClaw`、CherryIN provider、`.cherrystudio` 路径、updater 变量名等）；其中点名两处：`src/main/mcpServers/assistant.ts:587`（GitHub cherry-studio releases fetch）与 `src/main/utils/shell-env.ts`（注释含 Cherry Studio；`.cherrystudio/bin` PATH 注入）；`eslint.config.mjs`/`.oxlintrc.json` 其余 cherry 集成 ignore 行（`integration/cherryai/index.js`）。均超本批写面 → 交后续批次。
5. **i18n 死键**（交上级归口，未动 locales）：`appMenu.help/website/documentation/feedback/releases`。
6. `package.json` `@cherrystudio/*` 包名与 `pulish:artifacts` script（带到公共 registry 的发布面）：非本批任务项 → 未决。

## 六. 复算与文件索引

```
snapshot.py            # 处置前字节级快照 + SHA256（18 文件）
scan_brand.py          # 品牌命中扫描（before/mid/after）
apply_brand_replace.py # 品牌字面替换 + plugins.json size/contentHash 重算（幂等）
reference_check.py     # 引用核（关键引用 + 面外残留清单）
assert_leaf2.py        # 通道 A 断言（--root）
pre_change/            # 快照（含 SHA256SUMS.txt）
evidence/brand_scan_before.txt / brand_scan_mid.txt / brand_scan_after.txt
evidence/reference_checks_after.txt
evidence/red_pre_change.txt / green_after_change.txt / typecheck_node.txt
```

复算命令：`python assert_leaf2.py --root <cherry 或 pre_change>`（红=快照 FAIL / 绿=实况 PASS）。
