# D10（B6-i18n）· 侧边栏命名面（`agent.sidebar_title` / `common.agent_one`）—— 证据小结

> 执行：f30 收尾批 i18n 令牌链第三段（2026-10-19）。写面 = `src/renderer/src/i18n/**`（12 文件）。
> 依据：V5c（A 全切）+ D5b 实施后形态（`test_reports/f30/b6_sidebar/`）；用面清单 = `b6_sidebar/evidence_refs.md` 表 D。

## 1. 新值与理由

| key | 使用面（D5b 后） | 新值（3 主 locale） | 理由 |
|---|---|---|---|
| `agent.sidebar_title` | 顶栏 **agents tab 标题**（`TabContainer.tsx:170 → label.ts:158 getTitleLabel`；图标 = EurekaMarkMini）；左栏 tooltip 映射与 `Agents.tsx` 按钮为死面 | **`Eureka`** | 短品牌 token，与 D5b `eureka.madoka.*`（「Eureka 已开启…」）同形；tab 标题面取短形 |
| `common.agent_one` | **AgentPage 状态条中央标题**（`AgentPage.tsx:143`，空态/未启用态）；AgentSettings 名称占位（`NameSetting.tsx:66/69`） | **`Eureka Agent`** | 单数 agent 名词面 = 产品全名（V5 终值）；状态条标题取全称 |

- 理由记录（按使用面定）：tab 标题空间小 → 短形「Eureka」；状态条/名称面为「单个 agent/产品」自称 → 全名「Eureka Agent」。
- 未动：`common.agent_other`（0 引用、非本批令牌面）；`eureka.madoka.*`（D5b 键，避让）。

## 2. 落值（12 文件）

| locale | agent.sidebar_title 前 → 后 | common.agent_one 前 → 后 |
|---|---|---|
| zh-cn | 智能体 → **Eureka** | 智能体 → **Eureka Agent** |
| en-us | Agents → **Eureka** | Agent → **Eureka Agent** |
| zh-tw | Agents → **Eureka** | 智能體 → **Eureka Agent** |
| de-de | Agenten → **Eureka** | Agent → **Eureka Agent** |
| el-gr | Πράκτορες → **Eureka** | Πράκτορας → **Eureka Agent** |
| es-es | Agentes → **Eureka** | Agente → **Eureka Agent** |
| fr-fr | Agents → **Eureka** | Agent → **Eureka Agent** |
| ja-jp | エージェント → **Eureka** | エージェント → **Eureka Agent** |
| pt-pt | Agentes → **Eureka** | Agente → **Eureka Agent** |
| ro-ro | Agenți → **Eureka** | Agent → **Eureka Agent** |
| ru-ru | Агенты → **Eureka** | Агент → **Eureka Agent** |
| vi-vn | Đại lý → **Eureka** | Đại lý → **Eureka Agent** |

- translate 9 机翻同步 = 品牌值不翻译（拉丁品牌形直接镜像）；落地由 `../d9/apply_i18n_edits.py` 的 `C-d10` 操作（24 实例）。
- 判别证据：`grep -n "sidebar_title\|agent_one"` + `apply_report.json`；文件级 byte 变更见 `../d9/pre_change/` 快照对照。

## 3. 注意（观察，非阻塞）

- `NameSetting` 占位拼接 = `t('common.agent_one') + t('common.name')` → 新值为「Eureka Agent名称」（en: `Eureka AgentName`）。拼接空白为上游既有形态（原为「智能体名称」/`AgentName`），本批未改拼接逻辑；如人类观感不适，建议后续批改为模板串。
- D10 文本面（「智能体」字样移除）会改变 D5b 期「文本判据假红」前提（`b6_sidebar/D5a_plan.md §5.2` 特别规定）——后续 dev 批的通道 B DOM 文本核对可按新值断言。
