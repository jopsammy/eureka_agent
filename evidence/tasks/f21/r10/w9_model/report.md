# F21 R10 W9 报告 —— 全新实例 eureka agent 模型空（建会话 400）+ UI 发送内容空（400）修复

> 批：F21 R10 / W9（静态先行；机器静默期——未 spawn 实例/核/桥/Electron、未 kill 进程、未用真实核；live 延后至 W7）
> 立案：`.trae/documents/20261008_模块0_F21五轮不通过问题登记与R10策略.md` W9；双证 = W2 `w2_report.md` §六-5 + W3 `w3_terminal/report.md` §四-1/四-2。
> 变更档：`.trae/documents/20261008_模块0_全新实例agent模型与发送400修复.md`
> 证据落点：`test_reports/f21/r10/w9_model/`（本报告 + presnap/ + red/ + green/ + scripts/ + SHA256）。
> 生成：2026-10-08 ~03:0x（+08）。

---

## 一、结论摘要（两案根因与修复要点）

### A：全新实例 eureka agent `model=''` → 建会话 400「Model is required」

**根因（两条路径不对称 + 设计残差）**：
1. `initEurekaAgent`（`AgentService.ts:402-436`）按 F3 设计刻意建行 `model: ''`（空绑定 → 核默认路径）；R4-B seed 只迁渲染层 llm slice，覆盖不到 agents.db 行（且自迭代/历史实例无 seed）；`BuiltinAgentBootstrap` 不绑定模型。⇒ 全新实例 eureka 行恒空。
2. **直接阻断**：会话建行 schema `CreateSessionRequestSchema`（`types/agent.ts:551-553` 修前 546-548）`model: z.string().min(1)` **未对齐** `CreateAgentRequestSchema`（:524-540）已存在的 eureka 豁免 ⇒ UI「新建会话」（`useCreateDefaultSession` 展开 agent，model='') POST 被 400 拒绝 → toast + null → 「点了半天不给反应」。
3. **非 R9-S5 同源**：R9-S5 修的是核 config 顶层 `model` 缺失（invoke 侧默认模型确定性）；本缺陷在 Cherry API 建会话校验层，属另一路径（改前去前已核对该修复在位，dev-140 仍 400）。

**修复**：
- **A1（API 边界豁免）**：`sessionCreatableSchema.model → z.string()`——eureka 语义（核驱动空绑定合法）从 agent schema 对齐到 session schema。非 eureka 空 model 仍被下游 `BaseService.validateAgentModels → validateModelId('')` 拒绝为 400（拒绝语义不回归）。
- **A2（确定性默认）**：`initEurekaAgent` 新增 `resolveEurekaDefaultModel()`：`modelsService.getModels({limit:1})` 首个可用模型 → 建行绑定；无可用模型/查询异常 → 保持 `''`（降级不阻断，F3 核默认路径保留）。
- **存量语义**：既有 `model=''` 行不强制回填（避免改变既有会话核模型选择语义；会话层已可空绑定，invoke 走核默认）。

### B：UI 发送路径 400「Content must be a valid string」（content 空）

**根因（发送管线结构性弱点，实证充分）**：
- dev-140 两次复现（01:32:54 / 01:38:03）：POST `/v1/agents/{id}/sessions/{sid}/messages` **body content 为空串**（`start_dev_dev-140.log` 行 3847/9321；错误体 path=content 落盘 `instances/dev-140/userData/logs/app.2026-10-08.log` 行 2555/4271），而同刻 DOM textarea 全文 107 字符（`w3_prefix_result.json` inject_a/inject_b value_len=107，trusted 键盘 154 事件）。
- 链路弱点：`fetchAndProcessAgentResponseImpl` **以 store 回合内回读为唯一内容来源**（`messageThunk.ts:1151-1153`；`getMainTextContent` 经 messageBlocks slice），回读落空时 **fail-open 至空串** → 静默空提交 → 400 错误卡（人类观感「没反应」）；而发送方手里本就有权威内容（`sendMessage` thunk 的 `userMessageBlocks` 参数同作用域）。
- store 回读落空的**精确触发时点**（DOM 有全文而回读为空）在机器静默期**当前不可判定**（候选：回合内状态 REPLACE/清空交叉、HMR 模块代际等——见 §五）；**故障模式**由证据链坐实，修复对触发点不作依赖。
- **与 A 的关系：独立缺陷、同链路伴生**（A=建会话校验层；B=发送内容回读层）。两链修复后「多开实例后发起任务没反应」的两个端点均闭环。

**修复**：
- `AgentStreamParams` 增 `userContentFallback`；`sendMessage` thunk 发送点从 `userMessageBlocks` 提取 MAIN_TEXT 内容快照（`collectMainTextContent`），传入发送管线；F17 R5 requeue 重入透传同一快照。
- `fetchAndProcessAgentResponseImpl`：store 回读优先（行为恒等）→ 快照回退 → **两者皆空抛显式错误**（经既有 `callbacks.onError` 呈现可行动错误；不再空提交/不再误导性 400）。

## 二、证据链

- **A**：`w3_debug_agent.json`（model:''）；`w3_debug_mk.json`（建会话 400 Model is required）；`w3_patch_model.json`（PATCH 后 201 自愈）；`w2_report.md:107`（dev-120 同态）。
- **B**：`test_reports/start_dev_dev-140.log` 行 3847（01:32:54 POST 400）、3862+（MessageThunk 错误 + stack 指向 messageThunk）与 9321/9333（01:38:03 二次复现）；dev-140 应用日志 2555/4271（API 校验错误体原文）；`w3_prefix_result.json:130-157`（注入实况：value_len=107 / 两次 301s 无 tab）。
- **代码锚**：`types/agent.ts:546-560`（修后）；`AgentService.ts:413-456`（修后）；`messageThunk.ts:858-880 / 1043-1056 / 1151-1175 / 1552-1576`（修后）。
- **回归锚**：`green/green_main_w9model.txt`（10/10）、`green/green_main_regression.txt`（65/65）、`green/green_renderer_regression.txt`（12 files 76 passed / 3 skipped）。

## 三、通道 A（机械化测试）——红先证两跑 + 反事实 + 回归

| 项 | 数字 | 证据 |
|---|---|---|
| RED 第一跑：A main（`AgentService.w9model.test.ts`，改前码） | **1 failed / 3 passed**（失败 = 期望绑定首模型，实得 ''） | `red/red_main_w9model.txt` |
| RED 第一跑：schema（`agent.w9session.test.ts`，改前码） | **1 failed / 2 passed**（失败 = 空 model 未通过） | `red/red_renderer_schema.txt` |
| RED 第一跑：B（`messageThunk.w9send.test.ts`，改前码） | **2 failed / 2**（①期望快照内容实得 `''`；②期望不发 POST 实得发 `{"content":""}`——与 live 实况逐字同型） | `red/red_renderer_send.txt` |
| GREEN：A main（新 4 + 既有 AgentService 6） | **10/10** | `green/green_main_w9model.txt` |
| GREEN：schema + B | **5/5**（3+2） | `green/green_renderer_schema_send.txt` |
| 反事实（红先证，修复码上断言旧行为应 AssertionError） | **AssertionError 按设计举起**（`expected 'W9 typed content' to be ''`） | `red/redfirst_counterfactual_w9send.txt` |
| 回归 main（SessionService 38 + e62 11 + BaseService 14 + sessions 路由 2） | **65/65** | `green/green_main_regression.txt` |
| 回归 renderer（agent.test + thunk 全族 12 文件） | **76 passed / 3 skipped / 0 failed** | `green/green_renderer_regression.txt` |
| typecheck:node / typecheck:web | **rc=0 / rc=0** | `green/typecheck_node.txt` / `green/typecheck_web.txt` |

**器械自检（§4.13）**：① 观测动作发生性——RED 跑为「测试对改前码实际执行」：断言失败值即实测值（`''`、`fetch` 被调且 body `{"content":""}`）；② 反事实跑证明判据非恒真（旧行为断言在修复码上必红）；③ 计数自洽（RED 失败数 = 设计失败项数）；④ 全程零进程态操作（无 spawn/kill；`git` 无仓，SHA256 双时点留档）。

## 四、通道 B（机械活测 MDLT）——设计就绪，执行态 = 待 W7（机器静默）

- **触发路径**：隔离实例（offset-1xx，`--no-kill`）→ 跳过引导 → UI「新建会话」（期望 201 且无错误 toast）→ `textarea` 真键盘注入（单行提示词；多行陷阱见 W2 登记）→ 回合行为链。
- **机判判据**：建会话响应 201；消息 POST body `content` 非空（网层捕获）；`validation_error` 计数 0；核 session 出生 + 回合收口。
- **已知陷阱规避**：显式注入 API 端口（W3 §4-3）；`Network.setCacheDisabled`（W3 §4-5）；不扰 baseline/dev-100。
- **未执行原因**：机器静默中且 F17 gate_wait 候窗（任务硬约束）；本报告不冒充 live 结论。

## 五、残余 / 当前不可判定

1. **B 的 store 回读落空触发点**：当前不可判定（无 live 复现窗口）。已消除其后果（快照回退 + 空内容阻断），触发点定位建议随 W7 live 复验（判据：若再现实况，修复后 POST 应非空且回合推进）。
2. **存量 `model=''` 行**：不自动回填（设计取舍见变更档 §2.3）；会话建行已不阻断、核默认路径确定性由 R9-S5 保证。若人类期望 UI 显示绑定，可在 W7 后再评估「存量自愈」（对齐 R9-S5 归一化先例）。
3. **HMR 模块代际假说**：未直接取证（W3 §4-5 已登记 HMR/缓存陷阱族）；若 W7 live 复现，优先核查 store 模块单例与 `getMainTextContent` 读面一致性。

## 六、新发现（登记）

1. **会话 schema 与 agent schema 的 eureka 豁免不对称**（本批修复对象）：这正是「核驱动 agent 空绑定」设计在两个边界漂移的实例；建议后续新增 eureka 相关 schema 时以「豁免单点」定义（登记为设计一致性提示，非缺陷）。
2. **发送管线「内容回读依赖」类问题**：`fetchAndProcessAgentResponseImpl` 之外，`setupChannelStream`/IM 路径是否也存在同类「内容经 store 回读」面，建议 F17/F19 域后续排查（本批未扩面）。
3. **测试注入面**：新增的 `messageThunk.w9send.test.ts` 以「message.blocks 指向未 upsert 块」构造回读落空——可作复用形态（store 异常仿真），供后续同类红先证使用。

## 七、变更清单与留痕

| 文件 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/types/agent.ts` | `7BD53771779F5468A0B96D32323B34F57A1DD35058A44A659DCCA56058136622` | `020394F9362810F4D9AF3A5A26226223BBA775A0828A6FD0D1D4D4E78C338954` |
| `cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts` | `E9D310A7A3F737F2C58269F08262A55D59C4BF363C0CB9EB1E529D821A949C84` | `99B06D0EF72A72AEF7EEF3D93293E9D3105373481EEED973396AC378712A96B8` |
| `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts` | `0A1011EB8BD398457F136D864AC6D42C05A1E0A6065B189828950B966D3679D9` | `33BBE0616D48D9781E127EAF198FAA1CB2F195341B4DD10B383F4468E7366F44` |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/AgentService.test.ts` | `FBF810D9EC7F02695250ED5C1C33C8E9C0FC0CA6001AB026031182B4AB04FE30` | `29E1728BF17DB66858403E7828D1949763500FCAB478D28E5C93643FF729A6E5` |
| 新增 `AgentService.w9model.test.ts` / `agent.w9session.test.ts` / `messageThunk.w9send.test.ts` | — | 见 `postfix_sha256.json` |

- 改前快照：`presnap/`（4 件，逐字节拷贝）；SHA 双时点：`presnap/presnap_sha256.json` + `postfix_sha256.json`。
- **s0401 验证记录**：`验证对象`=s0401-safe-file-writing；`场景归类`=工程交接锚点（`.trae/documents/`，格式合规）+ 免检通行区（cherry `src/**`、`test_reports/**`，F21 工程内改造面）；`闸门结果`=**ALLOWED**；`是否误触发`=否（普通研发面未被升级请示）；`总体结论`=已闭合；`证据与备注`=本报告 + 变更档；无 `public/`/rules/AGENTS.md/current-note 触碰。
- public/ 零触碰；s0601 不需要（无契约变更）。
