# D9（B5/C-T）· 收口小结 —— cherry 文案/链接/反馈清理（i18n 令牌链第二段）

> 执行：f30 收尾批（2026-10-19）。判据 = 残留扫描清单逐项闭合（依白名单）+ i18n 校验。
> 工具：扫描器 `../scan_brand.py`（未改）· 白名单 `../brand_whitelist.json`（未改，无新增条目）· 编辑脚本 `apply_i18n_edits.py`。

## 1. 红基线 vs 收口扫描（by_pattern 对账）

| 指标 | 红基线（`red_baseline.json`） | 收口（`closing_scan.json`） | Δ |
|---|---|---|---|
| total hits | 493 | 301 | −192 |
| whitelisted | 57 | 57 | 0 |
| **unwhitelisted** | **436** | **244** | **−192** |
| name（cherry studio 系） | 332 | 158 | −174 |
| hq（CherryHQ） | 84 | 79 | −5 |
| domain（cherry-ai） | 20 | 7 | −13 |
| author（kangfenmao） | 0 | 0 | 0 |

**逐项对账（436 = 闭合 192 + 分类残余 244）：**

- **清理闭合 192**：
  - i18n 160 = locales 40（43→3）+ translate 120（129→9）→ 剩余 12 = ovms 功能路径（分类残余）；
  - 组件/工具 32 = AboutSettings 16 + WelcomePage 3 + SelectionAssistantSettings 2 + NotionSettings 1 + S3Settings 1 + SiyuanSettings 1 + BuiltinMCPServerList 1 + InstallNpxUv 1 + ImportAssistantPresetPopup 1 + NewApiPage 1 + SelectionActionSearchModal 1 + utils/export.ts 1 + ObsidianExportDialog 1 + store/mcp.ts 1。
  - 全部闭合项可复算：`closing_scan.json` 中上述文件 unwhitelisted=0（i18n 文件仅余 ovms 行）。
- **白名单 57（不变）**：W-DEP-SCOPE / W-LICENSE / W-DEP-PATH（依存命名空间/合规署名）；**本批未新增白名单条目**（无需要保留的应清理项被掩盖）。
- **分类残余 244**：逐项归因 → `residual_inventory.md`（15 类；表见 §5）。

## 2. 清理明细（i18n，292 ops × 12 文件）

| 操作 | 数量 | 内容 |
|---|---|---|
| A-brand | 93 | BRAND_KEYS 9 键内 “Cherry Studio”→ “Eureka Agent”（3 主 + 9 translate；zh-tw 含 node_missing） |
| B-placeholder | 24 | S3 root 例 `/cherry-studio`→`/eureka-agent`；思源 root 例 `/CherryStudio`→`/EurekaAgent` |
| C-d10 | 24 | 见 `../d10/summary.md` |
| D-lan | 43 | 局域网传输 4 键中性化（3 主 locale 显式新值 + translate 逐语言；peer/移动端 → 「设备」表述，不发明品牌） |
| E-del | 108 | 死键删除：`docs` + `settings.about.{careers,contact,enterprise,feedback,releases,website,checkingUpdate}` + `message.upgrade`（9 路径 × 12 文件） |

**translate 同步统计（9 机翻文件，219 ops）**：A-brand 68（“Cherry Studio”→ “Eureka Agent”，品牌 token 不翻译直镜像）＋ B-placeholder 18＋ C-d10 18＋ D-lan 34（逐语言中性值）＋ E-del 81（9 路径 × 9 文件，被删 key 同步移除）；主 locale 侧 73 ops（= 292 − 219）。`apply_report.json` 含逐文件计数；`apply_dry_run.txt` / `apply_exec_run.txt` 为两跑留痕。

- 组件侧处置：
  - **AboutSettings**：移除 7 链区（docs/releases/website/feedback/enterprise/contact/careers 整行）+ 标题 GitHub 链 + Avatar/版本 Tag 点击链；清理孤儿函数/导入；保留 debug 行与更新区（闸门项 A）。
  - **WelcomePage**：import 标识与 alt → EurekaAgent（logo.png 本体置换归 B3/D6，未动）。
  - **SelectionAssistantSettings**：移除 “FAQ & Feedback” 外链按钮。
  - **Notion/S3/Siyuan Settings**：帮助图标 → 保留 tooltip、移除 cherry 文档点击（置空）+ 清理孤儿导入。
  - **BuiltinMCPServerList**：`requiresConfig` Tag 去 `<a>` 包裹（保留 Tag）。
  - **InstallNpxUv / ImportAssistantPresetPopup**：移除“安装帮助/订阅帮助”外链按钮。
  - **NewApiPage**：docs fallback 中的 `docs.newapi.pro/apps/cherry-studio/` 移除（不得发明新 URL → 置空回退）。
  - **SelectionActionSearchModal**：测试样例查询 `‘cherry studio’`→`‘eureka’`。
  - **utils/export.ts + ObsidianExportDialog**：导出产物 `source` 归属 `‘Cherry Studio’`→`‘Eureka Agent’`。
  - **store/mcp.ts**：mcpAutoInstall 的 cherry 文档 `reference` 行移除（类型 optional，安全）。

## 3. i18n 校验（基线 vs 收口；历史失败分账）

| 检查 | 改前（基线） | 改后（收口） | 结论 |
|---|---|---|---|
| `pnpm i18n:check` | **RED**（exit 1） | **RED**（exit 1） | **同因历史失败，本批未引入新失败**（见下分账） |
| `pnpm i18n:hardcoded:strict` | **RED**：236 处（Renderer 82 / Main 154） | **RED**：236 处（同集合逐条 diff = 0 增 0 减） | 同上（eureka 模块既有硬编码中文，与本批无关） |
| typecheck web（tsgo） | 未跑（本批新增） | **RC0** | ✅ |

**`i18n:check` 分账（均非本批引入，且不因本批扩大）：**

1. 3 主 locale **键序违例**（`check-i18n` 字典序检验）：
   - 顶层 `eureka` 键位 = **D5b 引入**（D5b 证据快照对照：其 pre_change 无此违例）；
   - `agent.*`（`session.delegated` / `u6` / `idePanel`）+ `message.subagent` 键位 = **历史批次遗留**（D5b pre_change 快照已含）。
2. **zh-tw 缺 10 键**（`agent.idePanel.watcher*` / `agent.session.delegated.*` / `message.subagent.omittedHint`）= 历史批次遗留。
3. 本批复核手段：`sort_audit.py` + `parity_audit.py` 前后对照 —— **违例集合逐条一致**（排序违例 3/4/4；zh-tw 缺键 10），证明本批编辑（值替换 + 键删除）未引入新违例、未破坏结构奇偶。
4. 建议：D5b 验收或后续批跑官方 `pnpm i18n:sync`（会补 `[to be translated]` 占位与人审路，**本批不擅自**）统一修复；修复后本批 12 文件内容可直接通过。

## 4. 器械与纪律

- 扫描器/白名单 **未改动**；脚本内建 deadline/资源护栏沿用 D2 产物；单步 ≤5min（扫描 1.2s / 编辑秒级 / i18n:check ~40s / hardcoded ~3min / tsgo ~2min）。
- 快照：`pre_change/`（24 文件 + sha256 前 16）+ 收口 `post_change_manifest.txt`（26 文件）。
- 红先证：编辑脚本 `--dry` 预跑（`apply_dry_run.txt`）→ 执行（`apply_exec_run.txt`）两跑对照；存量红（红基线）→ 收口绿/残余逐项归因。

## 5. 分类残余汇总（244）

| 类别 | 数 | 建议 |
|---|---|---|
| upstream-header-comment（上游维护注释） | 152 | 后续批统一清理或白名单化（**需人审 U7**） |
| code-comment（注释/文档） | 21 | 后续批低优先清理 |
| test-fixture | 12 | 保持（与功能代码同步） |
| backup-filename-compat | 13 | 保持（数据兼容）；如改名需迁移设计 |
| provider-config | 10 | U12 族批决策（不得擅改） |
| i18n-functional-path（ovms） | 12 | 随 HOME_CHERRY_DIR 决策联动 |
| storage-path-compat | 5 | 保持/迁移决策 |
| http-header-identifier | 4 | U12 族批 |
| model-prompt | 5 | U12 族批 |
| oauth-functional | 4 | 外部注册同步（B1 观察项） |
| trace-identifier | 2 | U12 族批 |
| db-name-compat / path-detector / resource-path / export-default-path | 各 1–2 | 数据/资源兼容，单点决策 |

详见 `residual_inventory.md`（逐文件逐行）。

**扫描面外观察（本批顺带核查，未动）：**

- `resources/cherry-studio/`（privacy-zh/en.html、license.html、releases.html）— **用户可见页面内容仍为 cherry**；`PrivacyPopup.tsx` 仍加载之（路径引用=残余表内）。归资源面/后续批。
- `resources/builtin-agents/cherry-assistant/`（内置 agent/技能）— 用户可见，资源面。
- `src/main/services/AppMenuService.ts`（macOS 菜单 website/docs/feedback/releases → cherry 域名）— `src/main` 不在本批写面。
- CherryIN 服务面（`onboarding.welcome.login_cherryin`、`open.cherryin.net`、provider `cherryin`）与 `‘CherryAI’` UA（export.ts L704/726）— 功能第三方面（扫描模式未覆盖的 cherry-family 字样）。

## 6. 未闭合 / 闸门包

| # | 项 | 类型 | 建议 |
|---|---|---|---|
| A | **About 页更新区仍挂载**（检查更新/自动更新/测试计划/更新弹窗）→ C-U 渲染侧未完全闭合 | 结构决策（超本批写面） | 上级裁决：D7 追加移除 or 后续批（见 `../d8/summary.md §4`） |
| B | `resources/**` 用户可见 cherry 内容（隐私页/内置 agent） | 资源面（写面外） | 归 D6/B3 或专批 |
| C | `i18n:check` 历史失败（排序 + zh-tw 缺键） | 历史分账 | `pnpm i18n:sync`（含人审路）或专批修复 |
| D | `UpdateAppButton.tsx` 死件（无挂载、仍引用 `button.update_available`） | D7 遗留 | 后续清理批删件 |
| E | 白名单人审（U7；本批未新增条目） | 流程 | B5 收口人审时一并确认 |
