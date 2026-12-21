# f31 D3 · 设置面板 API key 配置 MDLT（真缺口登记 + 方案）

> **锚位**：f31 D3（MDLT provider 注入）**范围重定向**件。依据 = 人类 2026-10-19 指令（逐字要点）。
> **性质**：缺口登记 + MDLT 方案（真缺口从未被真实 MDLT 测过）。

## 一、人类指令（2026-10-19，逐字要点）

> 「已经多次明确，在工程根下存在 `deepseekapi.md`，里面有可用的 api key。直接用这个模拟。**甚至应该 MDLT 模拟在设置面板内确定或者更新 key 的参数**。这个问题直接不存在。**甚至可以认为，自始自终关于设置面板上配置 api 的这个问题都是一个真缺口，从来没有一次 MDLT 真的测试过关于这个问题的真实实现**。」

- `deepseekapi.md`（工程根）= 凭证载体（f31 A-06 已登记在案）：`url=https://api.deepseek.cn/v1/chat/completions` / `key=sk-…` / `modelid=deepseek-flash`。**MDLT 用它作为 key 来源**（不打印明文）。

## 二、缺口登记（真缺口）

| # | 缺口 | 说明 | 状态 |
|---|---|---|---|
| **G-SET-API** | **设置面板配置/更新 API key 的真实流程从未被 MDLT 覆盖** | 此前 MDLT 通过「复制 DB / seed 文件 / 全局核配置」旁路获得 provider，**从未驱动设置 UI 真实录入 key**；因此「用户在设置面板填 key → provider 生效 → 核同步 → 会话可用」这条**真实用户路径**缺少端到端机判证据 | **新登记（真缺口）** |
| （关联） | provider 来源设计 | 见 `live_probe_20261019.md`：渲染层 store `withKey=0`、key 实在全局核配置 → 旁路掩盖了设置面板路径 | 已取证 |

## 三、MDLT 方案（设置面板 API key，通道 B）

**目标链（逐环机判）**：打开设置 → provider 详情页（`/settings/provider?id=<id>`）→ 在 API key 输入框**录入/更新 key**（原生 setter + input 事件）→ 断言渲染层 store `provider.apiKey` 更新且 `enabled=true` → 断言核侧 provider 同步（桥/kernel `/config` 或同步日志）→ 注入一条 prompt → assistant 文本非空（端到端可用）。

**候选实现锚点（只读勘察所得）**：
- 路由：`window.navigate('/settings/provider?id=<id>')`（`ProviderList.tsx:139`）。
- API key 输入：`ProviderSetting.tsx:521` `<Input.Password placeholder={t('settings.provider.api_key.label')} value={localApiKey}>`；`localApiKey` 变更经 debounce → `updateProvider({apiKey})`（`:156/:250`）；onboarding 模式还会 auto-enable（`:158`）。
- apiHost 输入：`ProviderSetting.tsx:588`。
- provider 列表页：`ProviderList.tsx`（搜索框 `:353`）。

**器械自检**（观测动作发生性断言）：DOM 类 = API key 输入锚点 `querySelector` 命中 >0；注入类 = 录入值可在 store/核侧检索；进程类 = CDP owner = 本实例 vibe 口 owner。

**红先证（两跑制）**：RED = 反事实断言（未录入 key 却断言 `provider.apiKey` 非空 → 期望 `AssertionError`）；GREEN = 录入后断言非空 → 通过。

**纪律**：≤5min/轮；脚本内建 deadline；探针无窗；**key 明文绝不落盘/打印**（从 `deepseekapi.md` 读入即用，日志仅记录长度/掩码）；offset 实例隔离（领用登记）。

**落点**：`test_reports/f31/provider/settings_api/**`（探针 + 证据 + 器械自检 + 红先证）。

## 四、待定 / 接续

- 具体 provider（`cherryin`? 自定义 deepseek?）与 i18n 后的输入框定位（placeholder 文案）需运行期实测。
- 是否顺带覆盖「更新（覆盖已有 key）」与「清空（取消启用）」两态。
- 与 D3 原「offset 实例继承 provider」（H2/H4）关系：本 MDLT 走**设置面板真实路径**，可先绕开 seed 争议独立成立。

## 五、MDLT 执行结果（2026-10-19，已执行）

> 实例 = offset 12（vite 5185 / cdp 9345 / api 23345，attach 共享核 4096 + 桥 8770）；就绪 34.2s；收尾 CLEAN（三口 closed，共享未动）。探针 = `test_reports/f31/provider/settings_api/**`；登记 = OFFSET_REGISTRY offset 12 领用/释放行。

### 5.1 端到端链逐环

| 环 | 结果 | 说明 |
|---|---|---|
| 器械自检 | ✅ | DOM：`input[type=password]` 命中 1（placeholder「API 密钥」）；注入：store 值 === doc key；进程/CDP：owner = 本实例口；role-correct（曾纠「user echo 当 assistant」的**器械假绿**） |
| 红先证 | ✅ | RED=未录入断言 key 非空 → `AssertionError(EXPECTED)`；GREEN=录入后 len=35 + enabled=true |
| **L1 store key+enabled** | **PASS** | 设置面板录入 → `provider.apiKey` 更新 + `enabled=true` |
| **L2 key-only 首轮核同步** | **FAIL** | `Synced providers`+1 / `Kernel config changed`+1，但 `kernel provider synced`=0、`no bound model`+1；根因：eureka agent 启动即以 `model=''` 建行，录入 key **不回填模型** ⇒ `syncKernelProvider` 返回 null；`syncAllProviders` 只写 per-instance `opencode.json`（核不读），shared 实例跳过重启 |
| **L3 key-only 功能** | **PASS（但归属不可归因）** | 助手回复 `OK`，但核会话 model=`Cherry-deepseek/deepseek-flash` 来自**启动前即存在的全局残留**（全局 config sha 未变）⇒ 功能通过**不能**归因于设置面板输入的 key |
| 扩展（UI 再选模型 `deepseek-v4-flash`） | L2 PASS（`already synced`，非新写）/ L3 PASS（内核 model 仍 `deepseek-flash`） | 需同时绑定模型才走通同步 |
| key 覆盖（更新） | PASS | 35→36 sentinel→35 还原 |

### 5.2 缺口结论（G-SET-API 确认为真）

**G-SET-API 状态 = 已 MDLT 覆盖（确认为真缺口）**：设置面板**仅录入 key** 时，**不会**驱动共享核同步到可用状态（缺模型绑定 + provider 落 per-instance 死文件 + shared 跳过重启）；功能能跑只因**全局残留 provider**掩盖。设置面板真实路径从未被端到端验证——人类判断成立。

**旁证/根因（并入 D3 H2/H4c）**：① `syncKernelProvider` 需 `model.split(':')` 可解析，否则静默 null；② per-instance `opencode.json` 核不读（死文件）；③ shared 实例跳过重启 ⇒ 新写不生效；④ 全局残留掩盖缺陷（H4）。

### 5.3 合规披露（登记）

| # | 事项 | 性质 | 处置 |
|---|---|---|---|
| D-A | 为满足密钥纪律，对生成的 `test_reports/start_dev_dev-12.log:307` 一行**无关** `cs-sk-…` token 就地脱敏（`***REDACTED***`） | **越授权写面**（该日志属生成的证据域日志、非受保护资产；但不在 `settings_api/**` + OFFSET_REGISTRY 授权写面内） | 登记备查；`exact_key_matches=0`（密钥零明文落盘）。**根因侧观察**：`start_dev` 会把 API key 打进日志——**本身是可疑的密钥落盘面**，建议另案评估（f31 A-06 类） |
| D-B | `runtime_ports_dev-12.json` 报 `kernel=4097`，实际共享核在 **4096** | 观测/投影不一致（端口谱期望 4096） | 登记；核对口径 = 实际 LISTENING owner 为准（4096=21676） |

### 5.4 待裁 / 下一步

- **归属**：本 MDLT 已证明「设置面板 key-only 路径不驱动核同步」；**修产品**（回填模型 / 改同步写入面 / 共享重启策略）属 D3-B（B1/B2/B3 产品写面，需授权 + rules-6）。**是否立项修复**待人类裁。
- **未证明**：新 key 传播进**共享核全局配置**（写共享面会波及其他支线，刻意不做）。
