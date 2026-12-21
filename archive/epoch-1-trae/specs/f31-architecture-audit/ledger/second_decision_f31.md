# f31 · 二次裁决卷 SD-1：code / openclaw 外部 agent 形态的去留（second_decision_f31.md）

> **锚位**：f31 追加批 **W3-G 调查**产出的**唯一独立呈裁卷**（对应 `w3g_p1_67_triage.md §4.4`；`DECISION_ALIGNMENT.md §六`条件升级触发 = "调查发现架构/契约级取舍且不能就地机械修复"）。
> **性质**：**独立呈裁（SD）卷，不是裁决结果**。本卷只把"判断所需的信息、选项、代价、后果"摊平，供人类做选择题；**不代替人类裁决、不宣称任何闭合、不执行任何删除/移动/路由改动**。
> **对象**：P1 67 项中的 **8 项**——`code` 外部 CLI 簇 4（P1-B-011 / B-016 / B-037 / B-056）+ `openclaw` 第三方网关簇 4（P1-B-012 / B-025 / B-039 / B-057）。附：`P1-B-091`（claude-code 选项）随本裁决消解（见 §五.9）。
> **依据**：`AGENTS §4.2`（claudecode 彻底铲除）/ `§4.4`（CLI spawn = 已知歧路，不得采用）/ `§4.11`（奠基性构筑权衡须人类裁决）/ `§5.4`（Madoka = eureka 差异总和）；`product_P1_summary.md §三.3.1 / §七.2`；`DECISION_SHEET.md` f31 P1 67 行；`volume_01_alignment.md:336`。
> **写面**：仅 `.trae/specs/f31-architecture-audit/ledger/second_decision_f31.md`。**未写** `current-note.md` / `public/**` / `DECISION_SHEET.md` / 产品码 / rules / 其它支线文件。
> **纪律**：不跑 live、不启 dev、不碰核/桥、不改 `cherry-studio-v1.9/**`（未列入 f31 写面）、不改 `opencode/**`（§4.2 零改动）。
> **时间**：2026-11-08。

---

## 〇、一句话

`/code` 与 `/openclaw` 是 **Cherry 上游遗留的两种"外部 agent 形态"**（外部 CLI 工具 / 第三方 gateway）。它们**当前仍 live、仍可从侧栏与启动台进入**，与 Eureka「核为唯一 agent runtime、Madoka 治理一切」的奠基假设**直接冲突**。这不是"删几行死代码"，而是"Eureka 要不要保留外部 agent 入口"的**架构取舍**——须人类裁决。

---

## 一、背景（为什么会卡在这里）

1. **eureka 的奠基承诺**（`AGENTS §〇 / §5.4`）：Madoka = "罩着 eureka 的一切"；agent 只在核（opencode）+ 治理层约束下行动。`§4.2` 已把 claudecode 与 Skill（claude 系）**彻底铲除**，`§4.4` 明定 CLI 终端 spawn 是"已知歧路，不得采用"。
2. **Cherry 上游历史**：Cherry Studio 1.9 自带 `/code`（CodeTools：claude-code / codex 等**外部 CLI** + bun 安装 + 终端）与 `/openclaw`（**第三方 gateway**：`docs.openclaw.ai`、gateway 启停健康检查）。这两个页面属于**纯 chatbox 时代的能力**，不是 eureka 规划内的东西。
3. **现状（本批核验）**：两簇 **8 项全部在盘且 live**——`Router.tsx:66,67` 注册路由、`Sidebar.tsx:145/146,157/159` 有入口、`LaunchpadPage.tsx:57-68` 有卡片、`pages/code/**`、`pages/openclaw/**` 有实现。即：**用户现在就能点进去并触发外部 CLI/gateway**。
4. **冲突点**：
   - 外部 CLI（claude-code 等）绕过核，是**未受 Madoka 治理的 agent**；
   - openclaw gateway 是**第三方 agent 接入面**；与"核为唯一 runtime"冲突；
   - `§4.2` 已裁决 claudecode 铲除，但 CodeTools 仍保留安装/启动 claude-code 的分支（`CodeToolsService.ts:89-113` 等）——**铲除不彻底**（衍生项 B-091）。
5. **为什么 f31 不能自己修**：① 这些是 `cherry-studio-v1.9/**` 文件，**多数未列入 `cherry-write-surface.md`**（CodeTools/OpenClaw/Router/Launchpad 均未列名；Sidebar 仅授权 `:74` 门槛语义，不含 145-159 行）⇒ **f31 无写权**；② 删除路由/页面是**产品形态取舍**（`§4.11` 不可逆/奠基性），不是审计叶可自裁的机械清理。

---

## 二、核心问题（人类的判断题）

> **Eureka 发布版要不要保留"外部 CLI / 第三方网关"这两类 agent 入口？**
>
> 三选一（或混合）：
> - **A 移除**：删两簇（路由 + 页面 + 侧栏/启动台入口）。
> - **B 保留并 eureka 化**：保留能力，但纳入 Madoka 治理/权限/审计。
> - **C 隐藏/禁用**：保留代码，路由与入口默认关闭（flag / guard），不可达。
>
> 这不是"哪个代码更干净"，而是"**Eureka 是什么**"：纯 Madoka 治理的 agent 运行时？还是带外部工具入口的增强 chatbox？

---

## 三、选项详述（含比喻、代价、后果）

### 选项 A · 移除（routes + pages + entries 同批）

- **做什么**：删 `Router.tsx:66-67` 两路由、`pages/code/**`、`pages/openclaw/**`、`Sidebar.tsx` 两入口、`LaunchpadPage.tsx` 两卡片；衍生删 `CodeToolsPage` 的 claude-code 选项（B-091）。
- **比喻**：**把地下室那两台不属于本宅的旧机器搬走**——它们确实能转，但接的不是本宅的电（治理），留着只会让人误接。
- **优点**：彻底对齐"核为唯一 runtime"；消除未治理 agent 入口（安全/治理面收敛）；减少 bundle 与维护面；claudecode 铲除闭环。
- **代价/风险**：**删除代码（近不可逆，需快照）**；若未来需要"外部 CLI 工具"能力，要重加；`CodeToolsService.run()`（L950 spawn，**禁止触碰**）会变成无 UI 的孤儿服务（可保留不动，或另批处置——但**不得改 run()**）。
- **前置**：人类裁决 + cherry 写面授权（新增列名或一次性授权）+ 改前快照 + G-f31-1；跨线通告（f30/D2 相关）。
- **验收**：`/code`、`/openclaw` 路由与入口 0 可达；构建绿；相关测试更新；B-091 选项消失。

### 选项 B · 保留并 eureka 化

- **做什么**：保留 `code`/`openclaw`，把外部 CLI/gateway 纳入 Madoka 权限/审批/事件日志，作为"受治理的外部工具能力"。
- **比喻**：**给旧机器装上本宅的断路器与电表**——机器留下，但每一度电都过闸。
- **优点**：保留能力（若人类确实需要 code CLI 或 openclaw gateway）；不删代码。
- **代价/风险**：**与 `§4.4` CLI spawn 禁止直接冲突**（要保留就得重开该裁决）；治理适配量大（权限/审批/审计/终止）；openclaw 是第三方依赖面（供应链/安全）；可能重新引入"第二 agent runtime"。
- **前置**：人类须先**撤销/修订 §4.4 与 claudecode 铲除裁决**（这本身是更大的架构分叉）+ 设计治理接入 + 双通道测试。
- **验收**：外部 CLI/gateway 全程受 Madoka 约束（deny/ask 可观测、事件落账、可终止）；与核 agent 的权限边界清晰。

### 选项 C · 隐藏/禁用（保留代码，不可达）

- **做什么**：保留文件，但路由加 guard / 从侧栏与启动台移除入口 / 默认 flag-off，使普通用户**不可达**；代码留作以后。
- **比喻**：**把旧机器锁进储藏室、拔掉门口指示牌**——不占客厅，但也没扔。
- **优点**：**可逆、低风险**；不删代码；立即消除"可达的未治理入口"。
- **代价/风险**：留技术债（死路由/死代码）；若只藏入口不加路由 guard，**直连 URL 仍可达**（必须同时加 guard）；`§4.13` 测试需覆盖"不可达"。
- **前置**：人类裁决 + cherry 写面授权 + 路由 guard + 入口移除 + 快照。
- **验收**：UI 无入口；直连 `#/code`、`#/openclaw` 被 guard 拦截（或重定向）；构建绿。

> **混合**：可"移 code 簇（A）+ 留 openclaw（C）"或反之——但**每一簇须一致**（不能只删路由留入口，形成"单切一处留死入口"）。本卷把两簇**并列呈裁**，允许人类分别裁决。

---

## 四、推荐

> **推荐 A（移除两簇）**，理由按优先级：
> 1. **对齐奠基承诺**：Eureka 的核心卖点是"核 + Madoka 治理"，外部 CLI/gateway 是未治理的第二 agent 面，与 `§〇/§4.2/§4.4/§5.4` 一致的方向是移除；
> 2. **claudecode 铲除闭环**：`§4.2` 已裁 claudecode 彻底铲除，A 让 B-091 自然消解；
> 3. **安全/治理面收敛**：消除"用户可点进未治理外部 agent"的入口；
> 4. **可逆性可保障**：用改前快照 + git 历史兜底，删除并非真正不可逆。
>
> **若人类认为"外部 CLI 能力仍有价值"** → 推荐 **C（先隐藏/禁用，保留代码）** 作为**过渡**，避免立即删除，同时消除可达风险；待需要时再决定 B 或 A。
>
> **不推荐 B**（至少现在）：它要求重开 `§4.4` CLI spawn 禁令与 claudecode 铲除裁决，属更大的架构分叉，收益/成本比不清晰。

---

## 五、逐项独立说明（8 项 + 衍生 1）

> 每项：对象 / 现状证据 / 在 A/B/C 下的变化 / 独立注意点。

1. **P1-B-011 `Router.tsx:66` `/code` 路由**
   - 现状：`<Route path="/code" element={<CodeToolsPage />} />`（live）。
   - A：删该行；B：保留并加治理包裹；C：改/加 guard 使不可达。
   - 注意：删路由后 `CodeToolsPage` 变孤儿（再删页面或保留死代码）。

2. **P1-B-016 `pages/code/**`（CodeToolsPage 实现）**
   - 现状：`pages/code/CodeToolsPage.tsx`（外部 CLI 选择/安装/终端）、`index.ts`、`__tests__`。
   - A：整目录移除（含测试）；B：改造为受治理工具；C：保留但路由不可达。
   - 注意：内含 claude-code/codex 等 CLI 选项与 bun 安装逻辑（与 `§4.4` 冲突）；`CodeToolsService.run()`（L950，**禁止触碰**）与此页配套。

3. **P1-B-037 `Sidebar.tsx:145,157` code_tools 入口**
   - 现状：侧栏图标 + 路径映射 `code_tools: '/code'`。
   - A/C：删入口项；B：保留。
   - 注意：`cherry-write-surface.md` 对 `Sidebar.tsx` 仅授权 `:74` 门槛语义，**145-159 行不在 f31 授权内** → 三选项都需**新授权**。

4. **P1-B-056 `LaunchpadPage.tsx:57-62` code 卡片**
   - 现状：启动台 code 卡片（`path: '/code'`）。
   - A/C：删卡片；B：保留。

5. **P1-B-012 `Router.tsx:67` `/openclaw` 路由**
   - 现状：`<Route path="/openclaw" element={<OpenClawPage />} />`（live）。
   - A：删；B：保留并治理；C：guard 不可达。

6. **P1-B-025 `pages/openclaw/**`（OpenClawPage 实现）**
   - 现状：第三方 gateway UI（`docs.openclaw.ai`、gateway 状态/启停）。
   - A：整目录移除；B：保留并纳入治理/权限；C：保留但不可达。
   - 注意：第三方供应链面；与"核为唯一 runtime"冲突最直接。

7. **P1-B-039 `Sidebar.tsx:146,159` openclaw 入口**
   - 现状：侧栏图标 + `openclaw: '/openclaw'`。
   - A/C：删入口；B：保留。注意同 B-037 的写权限制。

8. **P1-B-057 `LaunchpadPage.tsx:63-68` openclaw 卡片**
   - 现状：启动台 openclaw 卡片（`path: '/openclaw'`）。
   - A/C：删卡片；B：保留。

9. **（衍生）P1-B-091 `CodeToolsPage.tsx:85` claude-code 选项**
   - 现状：`selectedCliTool === codeTools.claudeCode` 分支；`store/codeTools.ts` 含 `'claude-code'`；`CodeToolsService.ts` 仍含安装/运行分支。
   - **在 A 下自动消解**（整页移除）；**在 C 下**：若保留 code 页代码，必须**单独移除该选项**（否则仍违反 `§4.2` claudecode 铲除）。
   - **在 B 下**：直接与 `§4.2` 冲突——B 必须先解决"claudecode 铲除裁决"是否被推翻。

---

## 六、影响面 / 前置 / 验收 / 回退

| 维度 | 内容 |
|---|---|
| **牵连项** | 8 主项 + B-091；`CodeToolsService.ts run()`（L950，禁止触碰）建议保留不动或另批处置 |
| **写面** | `cherry-studio-v1.9/src/renderer/src/{Router.tsx,pages/code/**,pages/openclaw/**,components/app/Sidebar.tsx:145-159,pages/launchpad/LaunchpadPage.tsx}`——**均需人类授权**（多数未列 `cherry-write-surface.md`） |
| **跨线** | f30（品牌/上游清理）、D2（cherry 路由/引导）、f26（权限模式）协同通告（`§4.15` / `cross-branch-coordination`） |
| **前置** | ① 人类裁决（A/B/C，可两簇分别选）；② cherry 写面授权（新增列名 / 一次性授权）；③ 改前快照（`test_reports/f31/snapshots/`）；④ G-f31-1（破坏性）+ G-f31-3（跨线）+ G-f31-4（若触及受保护面）；⑤ 若选 B：先修订 `§4.4/§4.2` |
| **验收** | A：路由/入口 0 可达 + 构建绿 + B-091 消解；C：UI 0 入口 + 直连被 guard 拦 + 构建绿；B：外部 CLI/gateway 全程受治理（deny/ask 可观测、事件落账、可终止） |
| **回退** | 改前快照 + git；任一选项失败 = 恢复快照（`§4.11`/f31 I2「不做清理=保留现状」） |
| **不可逆性** | A 为删除（近不可逆，快照兜底）；C 可逆；B 需重开裁决 |

---

## 七、不宣称

- 本卷**不是裁决结果**，**不宣称**任何选项已被采纳、**不宣称**任何项已修复/闭合。
- 未改任何产品码 / 路由 / 入口；未跑 live；未碰核/桥；未写 `current-note.md` / `public/**` / `DECISION_SHEET.md`。
- **接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态**。
