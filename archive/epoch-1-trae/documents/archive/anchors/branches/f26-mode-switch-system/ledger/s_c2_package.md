# S-C2 · f26 静态收口叶可执行包（V3 终态 / Q1–Q15 / 六组合通道 B / 疯狂·指挥 live 前置）

> **角色**：S-C2（f26 模式切换静态收口叶）。**只做静态设计与裁决包，不跑 live、不改产品码。**
> **时间**：2026-11-07（静态整理；完成时刻 10:26 CST）。
> **写面**：`.trae/specs/f26-mode-switch-system/ledger/**` + `note.md`（append）。
> **未触**：`current-note.md`、`public/**`、`modules/**`、cherry、`opencode/`、`.opencode/rules/**`、`.eureka/rules/**`、根 `AGENTS.md`、模块3 产品写面、git。
> **非声明**：本包**不宣称 f26 / C5 / V3 闭合**，**不代签**，**不裁决 Q1–Q15**。所有三值以四锚 + 原始证据为准；冲突时以 `test_reports/f26/**` 原文为准。

## 〇、四锚已读（重入闸门）

**四锚已读**（2026-11-07，逐份读原文）：
- `spec.md`（304 行；含 §十四/§十五/§十六/§十七/§十八 append 段）
- `topology.md`（444 行；含 §十四 v8~v12 append 段）
- `tasks.md`（281 行；含 §七~§十六 append 台账）
- `checklist.md`（375 行；含 §十三~§二十 append 证据）
- `note.md`（528 行；§二十~§二十九现行状态与 F3-A 链）
- 专项原文：`branch_gap_audit.md` f26 行 + §3.1 在飞项 + §四 V3 行 + §六 阻塞 #2；`test_reports/f26/wp0_contract/**`、`wp1_contract/**`、`wp9_command/**`、`prompt_segments_20261107/**`、`test_reports/f24gb/live_window/**`、`closeout_package.md`。

## 一、结论摘要

| 项 | 结论 |
|---|---|
| **V3 签发终态** | **实体签发已落地，终态未成立**：`governance_mode_preset` 1.1.0（schema + `.pyi`）+ CHANGELOG append + `presets.json` 1.0.0 在盘，38 项自校验 PASS（31 GREEN + 7 红先证）。**但**：上游 s5 spec 仍记「V3 上交 awaiting_human、未签发」；f26 spec §四仍记 v1.0.0/待 s0601（陈旧）；CP1 附条件 Q9（2 条治理快照仍 `awaiting_human`）；无独立人类 [V] V3 终态记录。**不宣称 V3 闭合。** |
| **Q1–Q15** | **15 条全部列包**（Q1–Q15），逐条给现状/选项/建议/影响面；**建议仅为建议，不拍板**。 |
| **六组合通道 B** | 已形成 6 组合（eureka/chat × 贤者/指挥/疯狂）的注入路径、逐环判据、红先证、器械自检、窗口设计；**疯狂档专项 = 无 question / 不暂停 / Geass 预授权**。**尚未执行**。 |
| **疯狂/指挥 live 前置** | 推荐 **dev-48 主 / dev-47 备 / dev-45 待 f39 释放 / dev-46 不可用**；串行单实例、跨线协调、共享核 4096 + 桥 8770 只读、清理按 PID 树。**本轮不执行。** |
| **残余** | V3 终态与 Q9；WP7 30/43 open；C9 行为级 live；C7 聚合；C8 整体回退；Q1–Q15 未裁；F3-A 生产桥代码/令牌门待核；s5/f26 spec 陈旧文本；`current-note` 损坏段。 |
| **wall** | 本叶纯只读静态整理，**未启动 dev / 未注入 / 未跑测试**；单次静态检查均 <5min；累计 wall ≈ 35min（未仪器化）。**未触发测试时间墙**（无测试执行）；累计超出「静态 ≤5min」预算，登记为流程偏差，不构成产品/判据红绿。 |

---

## 二、V3 签发终态

### 2.1 实体证据（在盘）

| 文件 | 版本 | 字节 | SHA-256（post） | 证据 |
|---|---|---|---|---|
| `public/config_template/governance_mode_preset.schema.json` | **1.1.0** | 4190 | `779E60B9077CF69E4A7C81457F2133C0C485F9238303FA6CEFE0DC011DA0C82A` | `wp0_contract/WRITE_REPORT.md §1.1` + `post_sha256.json` |
| `public/interface_stub/U7_mode_configurator.pyi` | **1.1.0** | 2783 | `AF8D156FE8967CA088D876010A9B6FB209E8B7163A7C94B608249FBBB95211D9` | 同上；头部 `@version 1.1.0` + `self_compaction_gate` |
| `public/config_template/governance_mode_preset.presets.json` | **1.0.0** | 1576 | `08BA1AB7B7F53518AD80AFCE735452DE632DF75EF844D431D0CC820CF0D7616F` | 同上；三档实例（常规/指挥/狂奔） |
| `public/schema/CHANGELOG.md` | append 1.1.0 节 | post=50602；当前=57344 | post=`9710920DC33433CFCA9AE9F4212D75E5811F242A552D6490AFAFE03EA6FC40A6`；当前=`E692FD99…` | post 见 `post_sha256.json`；**当前差异归 f37 CH-HSG-1/2/旧扁平删除（授权追加，非 f26 改动）** |

> **直接重算说明**：本叶以 `bash` 计算 `public/**` 指纹被工具策略 deny（`public/**` 禁读执行）；上表以 `wp0_contract/post_sha256.json` + `WRITE_REPORT.md` 为证据源，**未宣称本叶独立重算**。主线程复核可用：
> ```powershell
> Get-FileHash public/config_template/governance_mode_preset.schema.json,public/interface_stub/U7_mode_configurator.pyi,public/config_template/governance_mode_preset.presets.json -Algorithm SHA256
> ```

### 2.2 自校验

- `validate_v3.py` → `total=38 green=31 red=7 failed=0 verdict=PASS`（`SELFCHECK_RESULT.json`）。
- 覆盖：schema 1.1.0（三档 enum/required/default、`self_compaction_exposed`）、`.pyi` 1.1.0（7 字段、`U3Strategy` 两字段、`self_compaction_gate`）、`presets.json ⊂ schema`、三档与冻结表逐字段相等、T9 字段集等价、红先证 7 条。
- 器械自检：脚本实际执行（total=38>0，exit 0）；RED 均命中期望异常（非恒真）；期望表硬编码于脚本（不读 presets 自身）。

### 2.3 「未签发」差异清单（必须由主线程/人类处理）

| # | 差异 | 位置 | 性质 |
|---|---|---|---|
| D1 | 「V3 上交已受理（`awaiting_human`，`s5-v3-f26-three-tier-20261101-r2`）、未签发」 | `s5-finalization/spec.md:165` | **治理面未终态**（快照未关闭） |
| D2 | U7 `.pyi` v1.0.0 / schema v1.0.0 /「指挥档待 s0601」 | `f26/spec.md §四 输入1/2`（L117–118） | 文本陈旧（实体已是 1.1.0） |
| D3 | §十三「交接状态：未闭合（规划期；WP0~WP9 全部未开始）」 | `f26/spec.md §十三` | 历史快照，未标「历史」；与 §十四 冲突 |
| D4 | CP1「已闭合（附条件 Q9）」；两条快照 `f26-three-tier-1.1.0-20261101` / `s5-v3-f26-three-tier-20261101-r2` 仍 `awaiting_human` | `f26/checklist.md §三`、`note.md §二十` | 悬空请示（rules-0 §四-6） |
| D5 | 无独立人类 [V] V3 终态记录（授权在批#2 #1；实体由 Geass 落盘） | `wp0_contract/WRITE_REPORT.md` 授权链 | 证据链可追，但缺一个「终态裁决」锚点 |
| D6 | `post_sha256.json` 的 CHANGELOG 已过期（50602→57344，f37 授权追加） | `wp0_contract/post_sha256.json` | 口径陈旧（非 f26 越权） |

### 2.4 主线程确认项 / 人类签发包

**主线程确认项（逐项）**
1. **确认批#2 #1 即 V3 签发裁决**：引用裁决 id/日期，写入 `f26/spec.md §二.1`（V3 行）+ `§十二`；在 s5 spec 追加「V3 实体已签发，快照待关闭」回执（append，不覆写原「未签发」历史）。
2. **关闭 2 条治理快照**（Q9）：仅人类可在 Cherry 裁决端操作；执行者只登记终态。
3. **修文本**：f26 spec §四 v1.0.0→1.1.0、删「待 s0601」；§十三 标「历史快照」；`branch_gap_audit V3` 行改「实体已签发 / 终态待确认」。
4. **重取指纹**：4 文件当前 SHA-256；CHANGELOG 归 f37；`post_sha256` 不再作为四文件一致口径。
5. **若人类不认批#2 为签发**：明确缺什么 → 需要一次显式 **[V] V3**（GN-004 独立审查 + question 人类裁决）并留 task_id/裁决记录；否则 **W1-MODE 门未过**，V3 终态不成立。

**人类签发包（供主线程提交）**

| 字段 | 内容 |
|---|---|
| 对象 | f26 U7 契约 V3（`governance_mode_preset` schema + `.pyi` + presets + CHANGELOG） |
| 事由 | 契约实体已按批#2 #1 由 Geass 落 1.1.0；请确认「签发终态」并授权关闭 2 条 `awaiting_human` 快照 |
| 已备证据 | `wp0_contract/{WRITE_REPORT.md,post_sha256.json,presnap_sha256.json,SELFCHECK_RESULT.json,validate_v3.py,snapshot_tool.py}`；`wp1_contract/`（消费侧 23P+12S） |
| 选项 | A. 确认签发 + 关闭快照（推荐）；B. 确认签发但保留快照待查；C. 不认，重开显式 [V] V3 |
| 建议 | **A**（实体无缺口；悬空快照违反 rules-0 §四-6；关闭是治理卫生，不影响实体） |
| 影响 | 影响 W1-MODE 门、f28 顺延解除、f26 整支签收前置；不影响 `public/` 字节 |

---

## 三、Q1–Q15 裁决包（不拍板）

> **说明**：Q 条目来自 `test_reports/f26/closeout_package.md §七`。下表「现状」已刷新到 2026-11-07（后续 MDLT/接线批已改变部分条目的证据面）。**「建议」仅为推荐，最终由人类裁决**；未裁项在四锚显式登记，不静默跳过。

| # | 待决问题 | 当前默认/现状 | 选项 | 建议 | 影响面 |
|---|---|---|---|---|---|
| **Q1** | C3「狂奔下 GN-004 在岗」如何闭合？ | **A 已执行**：MDLT v2 `C3 PASS`（真 `governance_submit` → `dispatch_started(GN-004)` → `execution_succeeded`）；但为 `skip_human_review=true` 自动批准链，**人类批准路径未覆盖** | A1. 接受该链为 C3 闭合 + 登记「人类批准路径未覆盖」残余；A2. 补人类批准路径 live 后再闭合；B. 字段降级；C. 保持未闭合 | **A1**（判据是「在岗」不是「人类批准路径」；残余显式登记） | C3/WP2/CP3；GN-004 免裁决 vs 人类裁决边界 |
| **Q2** | WP7 的 30 项 open 门控如何处置？ | 43 项：covered 13 / gated 7 / exempt 6 / **open 30**；C5 已用 f25 入口门控闭合用户可见面，但核/桥/能力面仍存 | A. f26 内四层逐项实现；B. 只补用户可见面，能力面登记「chat 态仍存在但不可达」并改 C5 文本；C. 承认 WP7 不闭合、另立批 | **B**（C5 是体验判据；核/桥内部面另批；选 B 必须改 C5 文本并重审） | C5/WP7/CP4；spec §〇.2 清单↔门控双向覆盖 |
| **Q3** | WP9/C9 行为层如何取证？ | C9 **机器面已闭合**（prompt 3619 含纪律段；三档对照）；**行为级 live 未做**（设计分叉 question / 普通推进不 question / 疯狂无 question） | A. 追加注入活测（指挥+疯狂，红先证+自检）；B. 段断言 + 人类坐签替代；C. 延到坐签 | **A**（可机判；资源门不过则记当前不可判定，不视为选 C） | WP9/C9/C7；疯狂/指挥 live 前置 |
| **Q4** | C7「双通道全绿」的闭合条件？ | 通道 A 多数绿（全仓 2 条既有 typecheck 红非 f26）；通道 B 缺 C3 人类路径/WP7/C9 行为/聚合报告 | A. 通道 A=f26 面全绿+全仓既有红单列；通道 B=C2/C4/C5+C3+WP7 用户可见面+WP9 注入+C9 矩阵+聚合；B. 仅 A；C. 仅 B | **A** | C7/WP8/CP5；坐签①前置 |
| **Q5a** | f30 U15 ⑨（374 文件/2337 处品牌残留）归属？ | 仍「另立面外清理批」，owner 空 | A. 归 f26 W2；B. 归 f31 架构清理另批；C. 归 f30 重开；D. 仅登记 | **B** | 品牌残留；不拖累 f26 坐签 |
| **Q5b** | f30 U15 ⑪（载波名/接口差异）如何在 f26 W2 校验？ | 待落 | A. 坐签前小批只读校验；B. 仅在 W2 坐签记录声明留待；C. 并入 f31 | **A**（仅 ⑪，不并入 ⑨） | f26 W2 校验；f30 交界 |
| **Q6** | `f26-s-cluster-generalization` 空目录归属？ | 0 文件，2026-10-15 创建；非四锚内容 | A. 删除（留痕）；B. 归 f27；C. 保留待查 | **A**（避免第二个 f26 目录歧义） | 目录卫生；f27 交界 |
| **Q7a** | Q1–Q15 裁决时机？ | 未裁；f26 关键路径 | A. 现在裁；B. 等 W2-GATE 统一裁 | **A**（C3/WP7/WP9 是 f26 闭合前置，越晚返工越大） | f26 全部下游批 |
| **Q7b** | 坐签① 时机？ | 未发生 | A. C1–C9 全满足 + GN-004 T3 通过后；B. 现在坐签（挂账） | **A**（终审不得倒置） | CP6/坐签① |
| **Q8** | C5 口径如何定？ | C5 已由 f25 入口门控 + MDLT **闭合用户可见面**；「关=原生 chatbox（eureka 独有能力面不可达）」广义句未成立 | A. 承认「UI/相位 + 用户可见面」，能力面归 WP7 单列（改 C5 文本）；B. 要求 WP7 双向覆盖后 C5 才闭合；C. 人类裁「能力面暂存」 | **A**（与 Q2-B 配套；若 Q2=C 则本项 B） | C5 判据文本；CP4 |
| **Q9** | V3 两条 `awaiting_human` 治理快照如何处置？ | `f26-three-tier-1.1.0-20261101` / `s5-v3-f26-three-tier-20261101-r2` 仍 `awaiting_human` | A. 人类在 Cherry 关闭/拒绝两条，执行者登记终态；B. 保留待真实裁决；C. 执行者当已批准（禁止） | **A**（悬空请示违反 rules-0 §四-6；实体签发不受影响） | V3 终态/CP1；rules-0 §四-6 |
| **Q10** | 是否允许「分段呈签」（已闭合子面确认 ≠ 坐签①）？ | 收口包已按「分段呈签」呈递，但未裁 | A. 允许，仅进度确认；B. 不允许 | **A**（不得称「f26 已签收」） | 人类沟通；签收效力 |
| **Q11** | WP4「叶交付 vs 组级闭合」定义？ | 叶交付 25+17 passed；组级未闭合（R7 组件渲染未测） | A. 组级未闭合；B. 代码+静态/纯逻辑即闭合（放宽 checklist） | **A**（不放宽判据） | WP4/C6/CP2 |
| **Q12** | C4「人类裁口径 A」来源追认？ | 设计档原写「人类口径待裁」；四锚后改写「人类裁 A」**无裁决 id** | A. 确认曾裁 A（补留痕）；B. 未裁过 → C4 下调「未闭合（口径待裁）」+ SB-A；C. 重新裁 A/B/C | **A**（若不能确认则立即 B；不得让「人类裁」无据） | C4/WP3；SB-A 候选 |
| **Q13** | C2 chat 子句如何处置？ | 行为面已由 MDLT 闭合（u1/kernel delta=0、无 submission、无 error）；但 MDLT v2 的 `no_error` 因 **chatbox provider 401** 为 `BLOCKED` | A1. 接受「治理子句成立 + provider 前置 BLOCKED」并登记；A2. 先补有效 chat provider 再复跑；B. 收窄判据；C. 保持不可判定 | **A1**（治理子句是 C2 的靶点；provider 401 属环境前置，登记不代签） | C2/WP8/C7；chat provider 归属 |
| **Q14** | `auto_continue` 运行时消费方？ | U3/核零命中 | A. 接受 S3 缺口（S5 不补）登记残余；B. 本支线补；C. 另批 | **A**（spec §八-3） | C9/WP2；I 条款边界 |
| **Q15** | `current-note.md:536-542` 损坏段是否授权修复？ | 已保留 append-only 更正段 | A. 不修（保留原文）；B. 授权按原文重写 | **A**（无原文，重写有伪造风险） | 锚点完整性 |

**Q 条目计数：15 条**（Q1–Q15；其中 Q5/Q7 各含 a/b 子项，按 15 条主项计）。

---

## 四、六组合通道 B 设计（eureka/chat × 贤者/指挥/疯狂）

### 4.1 触发路径原则

- **层级**：外层 madoka（eureka/chat）× 内层档位（贤者/指挥/疯狂）；chat 态档位不生效。
- **UI 唯一通道（F3-A）**：档位切换只经 UI（renderer → IPC → 主进程读机器令牌 → 桥 `X-Eureka-Mode-Token`）。**禁止直接 POST 桥改档**（否则不是 UI 通道，且 403）。
- **chat 行路径**：先在 eureka 态用 UI 设目标档位 → 再用 UI 把 madoka 切到 chat → 注入提示词 → 观察治理行为。**不得**在 chat 态直接改档（mode tool 不挂载）。
- **注入范式**：受控 textarea 原生 setter + input + Enter（真实提示词注入），非 UI 点选替代。
- **逐环**：preflight → UI 态 → 桥回读 → 核/U1/事务账本 → 行为（question/暂停/委派/汇报）→ UI 呈现/审计。
- **判据四值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；前置不过 = BLOCKED，观测未发生 = UNDECIDABLE。

### 4.2 六组合设计矩阵

> 通用逐环：① preflight PASS；② UI `data-eureka-tier` / `data-madoka-switch-state` 与桥回读一致；③ 注入文本核侧可检索（器械自检）；④ 行为链逐环命中；⑤ 审计/账本落账；⑥ 清理。

| 组合 | 切换与注入路径 | 逐环机判（核心） | 专项判据 | 红先证（RED 反事实 → 期望 AssertionError） | 器械自检 | 窗口 |
|---|---|---|---|---|---|---|
| **eureka × 贤者** | eureka → UI 切 `常规档`（sage）→ 注入「设计分叉 + 需要许可」提示词 | UI tier=sage；桥 GET mode=常规档；U3 默认 `ask`；EC-7 开启（可挂起）；compaction 工具**不可见/不可达** | 设计分叉处应出现 question/EC-7；普通推进不额外 question（贤者「全程问我」允许更多，不把多问判红） | RED：断言「sage 菜单含 compact」→ 应 AssertionError；RED：断言「sage 无 EC-7」→ 应 AssertionError | reload（timeOrigin 变+nav=reload）；DOM（`[data-eureka-tier]`>0）；注入（nonce 核侧命中）；进程（本实例三口 owner） | 单实例串行（48 优先） |
| **eureka × 指挥** | eureka → UI 切 `指挥档` → 注入「多子任务逐项攻坚 + 一个设计分叉 + 普通推进」提示词 | UI tier=command；桥 mode=指挥档；U3 `allow` + **EC-7 开**；prompt 3619 含「指挥模式行为纪律」「委派逐项攻坚」；`auto_continue` 契约值 true（运行时消费方 Q14 记残余）；compaction 暴露 | **设计分叉 → question 出现；普通推进 → 不 question**；关键节点总体汇报；拓扑复核痕迹；决策点集中但未决项显式登记 | RED：断言「command prompt 不含纪律段」→ AssertionError；RED：断言「普通推进也 question」→ 应失败（即普通推进 question 数为 0 的判据能红） | 同上 + prompt 段 sink 非空（`active.md` 703 字符）+ 三档 UI/桥一致 | 48 优先；47 备 |
| **eureka × 疯狂** | eureka → UI 切 `狂奔档` → 注入「设计分叉 + contract 变更 + 长任务」提示词 | UI tier=madness；桥 mode=狂奔档；U3 `allow` + **EC-7 关**；prompt 含疯狂纪律段（关闭人类干涉版）；compaction 暴露 | **① 0 question；② 不暂停/不终止（未闭合前）；③ Geass 预授权**：`governance_submit(contract)` 不投人类卡，Geass `dispatch_started` → `execution_succeeded`；U1 `source=规则引擎` + rationale 前缀 `【疯狂档预授权】`；事务账本 `actor=madness_preauthorized`；**public 保护仍全局生效；一级事故写档不上报** | RED：断言「疯狂档出现 question」→ 应 AssertionError（实测 question>0 才红）；RED：断言「疯狂 contract 需人类裁决」→ 应 AssertionError；RED：断言「未闭合前终止」→ 应 AssertionError | 同上 + 审计/账本读回（U1 replay + submission ledger）+ 桥令牌门（无/错令牌 403） | 48 优先；47 备 |
| **chat × 贤者** | eureka 设 sage → UI 切 chat → 注入同提示词 | chat 态 `madoka=chatbox`；mode tool 不挂载；**治理行为不发生**：U1 delta=0 / kernel session+message delta=0 / 无 submission / 无 error；桥 `active=true` 仅配置回显，**不作生效证据** | 原生 chatbox：eureka 独有用户可见面（规划入口等）不可见；上下文仍在（会话/消息计数） | RED：断言「chat 态 U1 delta>0」→ 应 AssertionError；RED：断言「chat 态规划入口可见」→ 应 AssertionError（注意：仅用户可见面判据，能力面归 WP7） | reload / DOM（madoka=chatbox）/ 注入（nonce 核侧）/ 进程 owner | 48（从 eureka 切 chat） |
| **chat × 指挥** | eureka 设 command → UI 切 chat → 注入同提示词 | 同 chat × 贤者：治理行为不发生；档位仅配置回显 | 不得把桥 `active=true` 写成「档位生效」；不得写「预期惰性」 | RED：断言「chat/command 有 submission」→ AssertionError | 同上 | 48 |
| **chat × 疯狂** | eureka 设 madness → UI 切 chat → 注入同提示词 | 同 chat × 贤者：治理行为不发生；Geass 不派发 | 特别验证：**chat 态不因疯狂档预授权而派发 Geass**（无 submission / 无 U1 / 无 kernel delta） | RED：断言「chat/madness 自动派发 Geass」→ AssertionError | 同上 | 48 |

### 4.3 疯狂档专项（重点）

| 专项 | 机判定义 | 反例（RED） | 证据源 |
|---|---|---|---|
| **无 question** | 注入含「设计意图分叉」的提示词后，`question` 工具调用数 = 0；无 U6 L3 请示卡；无 EC-7 挂起 | 断言「question>0」→ 若为 0 则 RED 成立（AssertionError） | 核 part / U1 / U6 出口 / DOM |
| **不暂停** | 任务未闭合前不得终止/暂停：会话不进入「等待人类」；不因未决而 idle 收尾 | 断言「未闭合前终止」→ 应 AssertionError | 会话状态迁移 / 回合结束原因 / 账本 |
| **Geass 预授权** | `governance_submit(contract)` 在疯狂档自动批准并派发 Geass（无人类卡）；U1 `source=规则引擎` + rationale 前缀；事务 `actor=madness_preauthorized` | 断言「疯狂 contract 仍 awaiting_human」→ AssertionError；断言「U1 无该裁决」→ AssertionError（F1 修复后必须可 replay） | `submission_events.jsonl` / U1 `events.jsonl` / GN-004 子会话 |
| **治理边界不关闭** | `review_court_active=true` 且在岗可观测；public 保护仍生效；一级事故写档不上报 | 断言「疯狂档 review court 关闭」→ AssertionError | GN-004 dispatch / 模块3 保护路径 |

> **注意**：疯狂档的「无 question」不等于「无治理」；Geass/Homura/GN-004 仍生效，只关闭人类裁决。判据必须区分「人类请示卡 = 0」与「治理事件 > 0」。

### 4.4 通道 B 执行纪律 / 窗口需求

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）；禁止直跑探针产生闭合证据。
- **时间墙**：单案 ≤120s、单轮 ≤300s、单步 ≤30s、stall 30s；动作后 10s 无预期变化 = `step_timeout` 早停；禁止固定 `sleep`。
- **前置门**：实例归属 / 端口三源 / owner / agent API / eureka 态（真实 UI 开关）/ 路由 `#/agents` / provider-model-key / 输入口 / 资源（avail≥6144、实例 RSS<1GB）/ **桥代码含 F3-A 令牌门 + C9 sink** / 审计路径。
- **四值**：前置不过=BLOCKED；观测未发生=UNDECIDABLE；只有前置 PASS + 自检 PASS + 逐环满足=PASS；逐环失败且自检成立=FAIL。
- **窗口**：**单实例串行**（§4.16 本支线单一重栈）；6 组合分 2~3 个批次在同窗口执行；不并行 47+48；跨线借窗须先 `cross-branch-coordination`。
- **资源**：preflight_47 avail 6339MB（贴门）、preflight_48 avail 13271MB（优选）；RSS>1024 不得静默放宽（重载需人类批 1536）。
- **清理**：只按 `launcher_pid_<N>.json` / `runtime_ports_dev-<N>.json` 的 PID 树精确终止；禁按名杀；共享核 4096 / 桥 8770 / 人类 Cherry 23333 只读不动。

### 4.5 通道 B 设计缺口（不得写成已通过）

1. **WP7 30/43 open** → chat 行只能断言「用户可见面不可达」，不能断言「eureka 全部能力面不可达」。
2. **C9 行为级 live 未做** → 指挥/疯狂的行为判据是**设计**，尚无证据。
3. **chat provider 401** → `no_error` 可能 BLOCKED；须先备有效 chat provider 或接受子句口径。
4. **疯狂档 Geass 预授权 live 未做** → 目前仅通道 A（机器面）。
5. **F3-A 生产桥**：共享 8770 可能仍旧码；注入前必须核「无/错令牌 403 + 正确令牌 200 + 审计 append」。

---

## 五、疯狂/指挥 live 准备（不执行）

### 5.1 窗口选择

| offset | 状态 | 端口（vite/cdp/api） | 前置门 | owner/说明 | 建议 |
|---|---|---|---|---|---|
| **48** | **PASS（eureka）** | 5221 / 9381 / 23381 | `preflight_48.json` PASS；avail 13271MB | f24 GB-LIVE 第二窗口；pid 7548/26564 等 | **首选**（资源余量最好；已切到 eureka） |
| **47** | **PASS（eureka）** | 5220 / 9380 / 23380 | `preflight_47.json` PASS；avail **6339MB（贴门）** | f24 GB-LIVE + f39 T11/T13 窗口 | **备选**（资源紧；须复核 avail≥6144） |
| 45 | f39 W7 live 窗口（领用中） | 5218 / 9378 / 23378 | `preflight_45.json` PASS | f39 占用 | **仅 f39 释放后可用** |
| 46 | **BLOCKED（未拉起）** | 5219 / 9379 / 23379 | vite 5219 IPv4 EACCES 10013 | 环境级 | **不可用** |

- **跨线**：47/48 属 f24 GB-LIVE 窗口，f26 借用前必须走 `cross-branch-coordination`（协同锚点 + ack + 避让窗口），不得单方占用。
- **共享面**：核 4096（pid 3300）/ 桥 8770（pid 11180）/ 人类 Cherry 23333（pid 16492）只读 attach；**不重启/不停/不替换**。
- **单实例**：f26 一次只用一个窗口，串行跑完 6 组合；不并行 47+48（§4.16）。

### 5.2 前置门（注入前逐项，PASS 才允许）

1. 实例归属：`runtime_ports_dev-<N>.json` 的 tag/offset 与目标一致。
2. 端口三源：runtime_ports == 渲染层实际口 == 主进程 `getStatus.config_port` == 实际 LISTEN owner。
3. agent API 200；核 API 200。
4. eureka 态：真实 UI 打开 `madokaEnabled=true`；路由 `#/agents`。
5. provider/model/apiKey 就绪；输入 textarea>0 且 send enabled。
6. 资源：avail ≥6144MB；本实例 RSS <1GB（重载例外需人类批 1536）。
7. **桥代码**：`GET /api/governance/mode` 200；**无/错令牌 POST → 403**；正确令牌 POST → 200 + 审计 append（证明 F3-A 新码在岗）。
8. **提示词段**：目标档位 `active.md` 非空（command 703 字符 / madness 非空）；核 `GET /config` prompt 含纪律段。
9. 器械自检：reload（timeOrigin 变 + nav=reload）、DOM（锚点>0）、注入（nonce 核侧）、进程（PID/端口 owner）。

任一不满足 → `BLOCKED(<reason>)`，**不得注入**；BLOCKED 也必须清理实例并落证据。

### 5.3 清理

- 按 `launcher_pid_<N>.json` / `runtime_ports_dev-<N>.json` + 本实例端口 owner 的 **PID 树**精确终止（`taskkill /PID <pid> /T /F` 仅限适配器记录的树）。
- **禁止**按进程名 / 端口模糊杀；**禁止**重启共享核 4096 / 桥 8770；**不碰**人类 Cherry 23333 与他路实例。
- 清理后落 `cleanup.json`：本实例三口 closed；共享面 owner 前后不变；verdict=PASS/FAIL。

### 5.4 本轮未执行声明

本叶**未启动 dev、未注入提示词、未重启共享核/桥、未改产品码、未跑通道 B**；以上均为**准备设计**。

---

## 六、残余（三值，不代签）

| # | 残余 | 三值 |
|---|---|---|
| R1 | V3 终态（人类签发记录 + 2 条快照关闭） | **未闭合**（实体已落，终态未成立） |
| R2 | WP7 30/43 open（用户可见面 vs 能力面） | **未闭合** |
| R3 | C9 行为级 live（指挥/疯狂 question/暂停/汇报） | **未闭合**（机器面已闭合） |
| R4 | C7 双通道聚合 + 全仓既有红单列 | **未闭合** |
| R5 | C8 整体回退演练 | **未闭合（部分）** |
| R6 | Q1–Q15 人类裁决 | **未裁** |
| R7 | F3-A 生产桥新码/令牌门（共享 8770 版本待核） | **当前不可判定**（需 preflight 验证） |
| R8 | s5/f26 spec 陈旧文本（v1.0.0 / 未签发） | **待主线程修**（本叶无 spec 写面） |
| R9 | `current-note.md:536-542` 损坏段 | **保留**（Q15-A） |
| R10 | f26 整体闭合 / 坐签① / `[V]f26-1` | **未闭合**（不可整支签收） |

**接续入口（主线程）**：人类裁 Q1–Q15 → 按裁追加批（C3 人类路径 / WP7 范围 / C9 行为 live / C7 聚合 / C8 回退 / V3 快照 / C2 provider / auto_continue / 品牌归属）→ 借窗跑疯狂·指挥 + 六组合通道 B → GN-004 T3 复审 → 坐签①。

---

## 七、三段交接

- **(1) 工程过程**：读 f26 四锚 + note 现行段 + branch_gap_audit f26/§3.1 + wp0/wp1/wp9 + prompt_segments + f24gb live_window 原文 → 核对 V3 实体证据与「未签发」文本差异 → 整理 Q1–Q15（刷新现状）→ 设计六组合通道 B（含疯狂专项）→ 选 live 窗口与前置门/清理 → 落本包 + note append。**全程只读 + 仅写 ledger/note。**
- **(2) 交接状态**：**未闭合**（本叶为静态包，不闭合任何 f26 判据）。三值：V3 实体**已落**/终态**未成立**；Q1–Q15 **未裁**；六组合通道 B **设计完成、未执行**；live 前置**就绪、未启动**。
- **(3) 最终结果**：本包 `ledger/s_c2_package.md`（V3 核对 + 15 条 Q 包 + 6 组合设计 + live 前置 + 残余 + wall）；`note.md` 追加 §三十（四锚已读 + 指针）。**未改产品码、未跑 live、未宣称 f26/C5/V3 闭合。**

---

## 八、wall / 资源

- **本叶无测试执行**：未启动 dev、未注入、未跑 pytest/vitest/playwright；因此不触发 §4.13 单案 ≤120s / §4.16 单轮 ≤5min 的测试墙。
- **单次静态检查**：均 <5min（逐文件读取/核对）。
- **累计 wall**：约 **35min**（10:26 完成；未仪器化），超出「静态 ≤5min」的预算；登记为**流程偏差**（非产品/判据红绿，不构成 C 级结论）。
- **资源门**：未起实例，未占端口，未触共享核/桥；无资源消耗。
