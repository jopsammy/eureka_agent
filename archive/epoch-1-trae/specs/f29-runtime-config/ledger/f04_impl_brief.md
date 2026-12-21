# F-04 IMPL · 会话命名打通与索引投影（实现 brief）

> **作者**：F04-IMPL
> **日期**：2026-11-09
> **上游裁决**：F-04 已裁 → **G1=A**（主进程补索引投影，授权/接线）、**G2=B**（提示词+校验器；API 可用时失败重试直至合规，仅 API 通讯不可用才降级并登记；强化纪律强度/原则/可操作性）、**G3**（治理子会话命名与普通 subagent 同构，仅保留治理族最小特殊标识；不另立第二套规则）。
> **四锚已读**：`.trae/specs/f29-runtime-config/{spec,topology,tasks,checklist}.md` + `note.md`（2026-11-09）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> **同读**：`ledger/F04_REUSE_ANALYSIS.md`、`ledger/f29_wp0_wp8_brief.md`、`s5-finalization/ledger/decision_reconciliation/PRE_LIVE_DESIGN_FORKS.md` F-04、cherry 命名链/主进程索引源码、opencode title/task、治理三族 config、F40 README。
> **task_id**：本叶由主线程派发；未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造；由拉起方回填。
> **边界**：**不碰** `public/` / `current-note.md` / `DECISION_SHEET.md` / 人类 Cherry 23333；**共享核 4096 / 桥 8770 未重启**；**未宣称 f29 / G1 / G2 / G3 闭合**。

---

## 〇、首屏结论

| 项 | 状态 | 说明 |
|---|---|---|
| **G1=A 索引投影** | **实现完成（通道 A 绿）** | 改名 / 子会话父子 / 核镜像出生均 append-only 回写 `sessions.index.jsonl`；幂等去重；不整表重建 |
| **G2=B 命名纪律** | **实现完成（通道 A 绿）** | 校验器 + 有界重试 + 仅通讯不可用/耗尽降级并登记；prompt 强化 |
| **G3 治理同构** | **实现完成（通道 A 绿）** | 治理子会话 name = 任务摘要 + `（族）`；handleSubagentStart 透传 task；三族 prompt/config 不需改 |
| **通道 A（F40）** | **PASS** | 静态 24/24 green + 24/24 red；vitest 27/27 + 16/16；回归 61/61 |
| **通道 B（live）** | **未执行（当前不可判定）** | offset45 三口 FREE / avail 19.1GB；真实模型子代理回合未跑（自行不启 dev，免扰共享面） |
| **f29 / FC8 / FC9** | **`未闭合`** | live 缺口；不越级宣称 |

---

## 一、G1=A · 主进程索引投影

### 1.1 改动

| 文件 | 区段 | 改动 |
|---|---|---|
| `workspaceSessionIndex.ts` | 新增 `appendWorkspaceSessionIndexIfChanged` | 语义等价比较（忽略 `updated_at`/`instanceTag`），未变不写；追加仍 `appendFileSync`（**无 writeFileSync / 无 truncate**） |
| `SessionService.ts` | `updateSession` | `nameChanged && !workspaceMoved && newWorkspaceKey` → 追加 last-wins 生效行（原写者仅 workspaceMoved 才写） |
| `SessionService.ts` | `registerChildSession` | 父仓键（`workspace_key` ?? accessible_paths 归一化）；**新插入后 append 子行（含 `parent_session_id`）**；幂等命中缺锚 heal 分支回写索引 |
| `SessionService.ts` | `registerKernelMirrorSession` | 「出生登记」插入后 append（含 parent）；覆盖冷启动差集回填 / task 子会话零登记 |

**约束落实**：append-only；last-wins/半行容错沿用既有读侧；`appendLine` 失败 warn 容忍（DB 为真相，不阻断主流程）；不重建整表。

### 1.2 证据

- `vitest main`（F40）：`workspaceSessionIndex.test.ts` 13 + `SessionService.e62.test.ts` 14（含新增 F-04 三项）= **27/27 PASS**。
  - 新增：改名 append / 治理子会话索引含 parent + G3 名 / 镜像出生 append / 幂等不写放大。
- `test_reports/f29/f04_impl/f40_vitest/`（result/时间墙/preflight/stdout 等 10 件/case）。

---

## 二、G2=B · 命名 prompt + 校验器 + 重试/降级

### 2.1 改动

| 文件 | 改动 |
|---|---|
| `renderer/src/services/sessionNaming.ts`（新） | `validateSessionName`（4–40，硬顶 48；单行/控制符；泛名/核默认名/时间戳/纯标点/emoji 过载）+ `normalizeSessionName` + `fallbackSessionName` + `resolveValidatedSessionName`（**有界重试**，默认 3；非法→纠正提示重试；**仅通讯不可用/耗尽→降级**，`onDegrade` 必登记）+ `defaultIsApiUnavailable` |
| `ApiService.fetchMessagesSummary` | 新增可选 `promptSuffix`（仅重试注入，不改单次语义） |
| `useTopic.autoRenameTopic` | 改用 `resolveValidatedSessionName`；chat topic 降级兜底仍为首消息截断名 |
| `messageThunk.renameAgentSessionIfNeeded` | 改用 `resolveValidatedSessionName`；降级兜底 `父任务: 子任务 N` |
| `.eureka/config/naming-prompt.md` | 纪律强化：原则（人机双向定位）+ 规则（长度/动作+对象/禁泛名/子会话/治理同构/禁噪声）+ **失败处置（重试直至合规；仅通讯不可用或耗尽才降级并登记）** |

**语义要点**：`no_response`（模型空回复）不判通讯不可用 → 重试；`no_api_key`/网络/超时/中止/5xx → 降级并登记；重试耗尽 → `validator_exhausted` 降级并登记（**非静默**）。

### 2.2 证据

- `vitest renderer`（F40）：`sessionNaming.test.ts` **16/16 PASS**（含 RED 反事实两条：坏命名必被拒、API 不可用不重试 3 次）。
- 静态 red：24/24 反事实可红（判据非恒真）。

---

## 三、G3 · 治理子会话命名同构

### 3.1 改动

- `SessionService.registerChildSession`：治理路径 name = `governanceDisplayName(family, taskSummary)` → `任务（GN-004/Geass/Homura）`；无 taskSummary 回落族名（向后兼容）；未知 governanceType 不加后缀（不伪造治理身份）。
- `EurekaAgentService.handleSubagentStart`：治理 subagent-start 带 `task` 时透传 `{ kind:'governance', taskSummary: task }`（**仅此登记调用区段**）。
- **三族 prompt/config：不改**（`Geass_prompt.md` / `Homura_prompt.md` / `GN-004_config.json`）。理由：治理命名发生在机械登记层（`registerChildSession`），不依赖模型自觉；在 prompt 里写命名纪律是死指令、且弱于机械约束。**符合「不另立第二套规则」「最小特殊标识」。**

### 3.2 证据

- `SessionService.e62.test.ts` F-04 用例：治理子行 name 含任务主体 + `（Homura）`、parent 正确、重复登记幂等。
- 回归 `EurekaAgentService.governance.test.ts` + `kernelMirror.test.ts` PASS。

---

## 四、写面（TK-1，已记录）

- `cherry-write-surface.md` 新增 **P 组（f29 F-04，2026-11-09 人类授权 TK-1）**，逐文件列名：SessionService / workspaceSessionIndex / EurekaAgentService（仅 handleSubagentStart 调用区段）/ sessionNaming（新）/ useTopic / messageThunk / ApiService（promptSuffix）/ 三个测试文件。
- `.eureka/config/naming-prompt.md` 属 §4.1.1 f29 config 写面，不在 cherry 表内。

---

## 五、证据汇总（经 F40 唯一入口）

| case | 结果 | 证据 |
|---|---|---|
| static-green / static-red | **PASS / PASS**（24 + 24） | `f40_static/`，wall 1.075s |
| vitest-main | **PASS**（27/27） | `f40_vitest/vitest-main/`，wall 4.152s |
| vitest-renderer | **PASS**（16/16） | `f40_vitest/vitest-renderer/`，wall 4.163s |
| regression-main | **PASS**（61/61） | `f40_regression/regression-main/`，wall 3.641s |

- typecheck：`tsconfig.node.json` **rc=0** / `tsconfig.web.json` **rc=0**（`test_reports/f29/f04_impl/typecheck_{node,web}.log`；经 Python subprocess 调 node + tsgo）。

- vitest 首跑 `BLOCKED(resource_rss_high)`（>1024MB）；按 §4.13 重载测试运行器例外，以 `--rss-limit-mb 1536 --approval-ref F04-IMPL-20261109-human-authorized-small-tests` 复跑 PASS；avail ≥19GB。
- 单轮均 ≤5min；无窗口（`no_window=true`）；所有 node 经 Python subprocess。

## 六、通道 B（live）与残余

- **未执行**：offset45 = vite 5218 / cdp 9378 / api 23378 三口 FREE；avail 19126.9MB；共享核 4096 owner 21340 / 桥 8770 owner 7544（未触）/ 23333 FREE。真实命名/索引 MDLT 需起 dev + 真实模型子代理回合；本轮不启栈，以免扰动共享面。
- **四值口径**：通道 B = **`当前不可判定`（未执行）**，不写成产品红/绿。
- 残余：① live 未跑；② 命名 prompt 尚未自动注入 `topicNamingPrompt`（WP9 既有接线缺口；校验器已保证纪律）；③ `EurekaAgentService.ts` 共享文件（已登记区段，未动 f34/f39 终止区段）。

## 七、三段交接

- **(1) 工程过程**：读四锚 + 复用分析 + WP8 设计 + F-04 裁决 → 读 cherry 命名链/索引/opencode title/task/治理 config → 实现 G1 投影、G2 校验器与接线、G3 同构命名 → 补测试（纯逻辑 + 真 SQLite e62）→ 经 F40 跑静态 green/red + vitest + 回归 → 记录写面 → 写变更档与四锚记录。
- **(2) 交接状态（三值）**：G1 = `未闭合`（实现 + 通道 A 绿；live 未跑）；G2 = `未闭合`（同上）；G3 = `未闭合`（同上）；通道 A = PASS；通道 B = `当前不可判定`；f29 = `未闭合`。
- **(3) 最终结果 / 接续入口**：实现与静态/单测证据成立；**接续** = 资源窗口内按 `f29_wp0_wp8_brief §6.2` 在 offset45 跑主/子/深嵌套命名 + 索引对账 + 失败降级 live，再交 GN-004。
