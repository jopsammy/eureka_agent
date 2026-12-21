# f29 CP4 复核材料包（收口准备版 · 供 GN-004 复核）

> **性质**：GN-004 取证用**复核包**，不是闭合声明。**CP4 = `未闭合`**（[V] 双重闸门：GN-004 独立审查已完成首轮、人类收口裁决仍未发生）。
> **与旧包关系**：本包是 `test_reports/f29/cp4_review_package.md`（sha256 `271ce13e6ddca93dcf7299bdb425fcd70118b0ef1e197c24d74dbf65604d8217` / 18296B）的**追加式更新版**。旧包 bytes 与 sha256 **原样保留不动**；旧包被改写的行以**引文形式**保留于本包 §0.2／§4。
> **取证时点**：2026-11-03（证据文件本轮**未重写**；§1.3 哈希沿用旧包并抽查复算）。
> **记录时点（W-5/W-6 口径）**：**起草 = 2026-11-03 21:18:09（本文件创建 mtime）；定稿 / 末次修正 = 以本文件 mtime 为准**。**不预填未来时点**（旧包记「21:40」即 W-5 的预填错误，旧值引文见 §4 W-5；本轮首稿曾写「21:25」在复核时点尚未到达，已按 W-6 改为 mtime 口径）。
> **上游裁决**：人类 2026-11-03（会话内）签收 **WP2/FC2 = `已闭合`**（H-1=A；记录 `checklist.md §二十四` 末行、`note.md §二十二` 末行）。**H-3=A 为对齐 `cp2_gn004_result.md §5` 选项 A 的推论标注，非人类逐字**（O-3）。
> **本轮约束**：不起 dev、不碰共享核 4096 / 桥 8770 / guardian、不改 `public/` / cherry / 核源码、不 git 提交、不做真实模型回合、单步 ≤5min。
> **纪律**：包内结论均可在原证据文件复算；本包不新增判据、不改任何证据、不把已登记边界写成「已消除」。

---

## 〇、本包相对旧包的变更（逐项）

### 0.1 变更总表

| # | 项 | 旧包状态 | 本包状态 | 依据 |
|---|---|---|---|---|
| 1 | **B-1**（`{WP2,WP4}→WP5` 前置） | **阻断**（WP2/FC2 `未闭合`） | **已消除** | WP2/FC2 人类签收 `已闭合` + WP4 已闭合（§三） |
| 2 | **W-1**（台账过期） | 未处置 | **已更正**（锚点台账，非证据） | `tasks.md §四` WP2/WP4/WP5 三行 + `v19`（§四） |
| 3 | **W-2**（通道 B 层面边界） | 未登记于 CP4 包 | **已登记边界** | §4 W-2 |
| 4 | **W-3**（guardian 无全局层回退） | 未登记于 CP4 包 | **已登记边界** | §4 W-3 |
| 5 | **W-4**（五态证据时点/字段缺口） | 未处置 | **已登记边界（未补五态读回）** | §4 W-4 |
| 6 | **W-5**（记录时点错） | 未处置 | **已更正**（真实时点；变更档 frontmatter 同步） | §4 W-5 |
| 7 | **O-1/O-2**（观察项） | 未处置 | **已登记** | §4 O-1/O-2 |
| 8 | **B-2**（人类收口裁决） | 阻断 | **仍阻断（未变）** | §六 |
| 9 | **CP4 三值** | `未闭合` | **`未闭合`（未变）** | §二 |

### 0.2 旧包原文引文（保留，供回溯）

旧包头部原文：

> **取证时点**：2026-11-03（本包 sha256 计算时点）。
> **记录时点**：2026-11-03 21:40（+08:00）。

旧包三值行原文（§二）：

> | **CP4** | **`未闭合`** | 本包 | **仍待 GN-004 独立审查 + 人类裁决收口**；不得因上四项已闭合而自动闭合 |

旧包 §四-4.4 阻断点 7 原文：

> | 7 | 把 WP2 case-2 / WP9 未启动算作 CP4 缺口 | **警示（越界）** | 按 §三 归回 CP2 / CP3，不并入 CP4 |

---

## 一、判据与证据索引

### 1.1 CP4 的定义（沿用旧包 §1.1）

| 项 | 内容 | 锚点 |
|---|---|---|
| **CP4** | **[V] V2b 迁移模型 / 场景穷举冻结 + W4 收口（WP5）** | `checklist.md §三` 检查点表（原文行保留于 `§13.1`） |
| **V2b** | 迁移模型与场景穷举语义冻结（探测→转化→屏蔽/双投影 + 开关；不迁移 = 兼容边界） | `spec.md §2.2`、`§八`、`§13.1` |
| **V2b 裁决结果** | **已批准（2026-11-02，人类 S4，24 格冻结）** | `spec.md §十三` |
| **WP5** | 场景矩阵逐格可运行且结果正确 + 开关不改代码可切 + V2b 冻结记录 | `checklist.md §一` FC5 行、`§二` WP5 行 |
| **FC5** | 设置开关（场景穷举闭环）；V2b 语义冻结通过 | `spec.md §四` FC5 行 |

### 1.2 判据 → 独立证据映射（沿用旧包 §1.2）

| 判据 | 承载 | 独立证据 | 锚点 |
|---|---|---|---|
| **V2b** | WP5 收口前置门 | 人类 S4 批准记录 + 24 格矩阵期望表 + 通道 B 逐格实跑 | `spec.md §十三`、`test_reports/f29/w1/wp5_scenario_matrix.md §一/§六` |
| **WP5** | 场景穷举闭环 | 24 格（16 可运行 + 8 N/A，0 空格）+ 逐格 `checks` 全 true + 红先证两跑 + 器械自检 | `checklist.md §十二`、`§十八` |
| **FC5** | WP5 | 24 格 + V2b + **WP4/FC4 双证** | `checklist.md §十八` |
| **WP4** | FC4 承载 | 核侧 spawn 注入（mask / dual / compat / invalid / restore 五态）+ eureka 侧消费 | `checklist.md §十六`、`§十七`、`§十九` |
| **CP4** | V2b + WP5 | 以上全部 + GN-004 审查（首轮已发生）+ 人类裁决（**未发生**） | 本包 |

### 1.3 证据路径与 sha256（沿用旧包 §1.5，本轮抽查复算）

**FC5 证据（12 项）**

| # | 路径 | sha256 | bytes |
|---|---|---|---|
| 1 | `test_reports/f29/w1/wp5_scenario_matrix.md` | `e348d81ea61f9670c638142f0d3e5b1aadfc26dc1d8f293d96c7fb583f3e6dd2` | 7365 |
| 2 | `test_reports/f29/w2/wp5_channelB_01_08.json` | `35baf0883c4aa45058d7e1a51804b3143656e4778d0ef8f4f27a8b0a682c6f81` | 48324 |
| 3 | `test_reports/f29/w2/wp5_channelB_13_20.json` | `8a9e04517808bd55591ee3b6a6e2e0d880df65fd424d3bd0fa68917ad6329e59` | 51172 |
| 4 | `test_reports/f29/w2/wp5_channelB_09_12_21_24.json` | `f1e3e8e1809d1d5fe82064587e48ff1f11da208d5860d2a667e1603bda2abb60` | 41162 |
| 5 | `test_reports/f29/w2/wp5_redgreen_01_08.json` | `ddec246e5bb6fd2bc3153b818e1437e57e0a02d13099f9fcc4f8b6803715a931` | 1633 |
| 6 | `test_reports/f29/w2/wp5_redgreen_13_20.json` | `ddec246e5bb6fd2bc3153b818e1437e57e0a02d13099f9fcc4f8b6803715a931` | 1633 |
| 7 | `test_reports/f29/w2/wp5_redgreen_09_12_21_24.json` | `3e437730d8e77cb36b41d05b0af74696d839f43dc292cc88e25af23792df6b5f` | 793 |
| 8 | `test_reports/f29/w2/wp5_machinery_01_08.json` | `faf6077107763bc868776ab3fb0157d7aa46c0f7ee4e26adfa8d9ce103b509f6` | 654 |
| 9 | `test_reports/f29/w2/wp5_machinery_13_20.json` | `faf6077107763bc868776ab3fb0157d7aa46c0f7ee4e26adfa8d9ce103b509f6` | 654 |
| 10 | `test_reports/f29/w2/wp5_machinery_09_12_21_24.json` | `faf6077107763bc868776ab3fb0157d7aa46c0f7ee4e26adfa8d9ce103b509f6` | 654 |
| 11 | `test_reports/f29/w2/wp5_settings_channelA_green.json` | `97a4c71f3a28f429f0e9e7e625a568ec1bccba4378f73d3612b7f46eebe9c2b9` | 217 |
| 12 | `test_reports/f29/w2/wp5_settings_channelA_red.json` | `086bfe652216a793de42e085997c4b6dd9d4b890dd5c8170c5208c7c98f79611` | 206 |

**WP4 支撑证据（7 项）**

| # | 路径 | sha256 | bytes |
|---|---|---|---|
| 13 | `test_reports/f29/w2/wp4_guardian_restart_verify.json` | `51d86c0cbc0ce63ad1cc7a7a620bdc25e5938a9571bcd37dff0dfe570a4bc20f` | 18492 |
| 14 | `test_reports/f29/w2/wp4_dual_channelA_green.json` | `452c63b57fcf858aa2712183562f3b111b74a4a36cc6fe5d61bf67d48278a7e7` | 210 |
| 15 | `test_reports/f29/w2/wp4_dual_channelA_red.json` | `8dbd109bfb89820f2b78b3727d8e41d83cbb8c6a2b4c08517c1eab9862058028` | 216 |
| 16 | `test_reports/f29/w2/wp4_marker_fallback_green.json` | `fb3d66b5944bbdfe9413a0f2e2fadca9e6d708fea75c9cf1dc8a17dc8cd13875` | 214 |
| 17 | `test_reports/f29/w2/wp4_marker_fallback_red.json` | `6644e189773b8d4be34747bf38db12fea9e5cc710d8d1f265a56a3ee3a2852a7` | 220 |
| 18 | `test_reports/f29/w2/wp4_channelA_green.json` | `ae1f94f8631c438b5635319d02bae4599db5d792c58ce82655e24b6c3b17e6e5` | 294 |
| 19 | `test_reports/f29/w2/wp4_channelA_red.json` | `79ca89670c69c5b6196b86c3525265309f9a94dd232fb4acdf393680d431d954` | 299 |

**复算留痕**：执行叶抽查 5 项命中（#1 `e348d81e…6dd2` / #2 `35baf088…6f81` / #13 `51d86c0c…c20f` / #14 `452c63b5…a7e7` / #17 `6644e189…52a7`）；**GN-004 第 2 轮全表 19/19 sha256 + bytes 双命中**（见 `cp4_final_gn004_result.md §9`）。**证据文件 mtime 未变**（#13 = 2026-11-03 02:15:12，与 W-4 时点声明一致）。

复算命令见 §七。

### 1.4 场景矩阵基线（沿用旧包 §1.3）

| 项 | 值 | 锚点 |
|---|---|---|
| 总格数 / 可运行 / N/A / 空格 | **24 / 16 / 8 / 0** | `wp5_scenario_matrix.md §二` |
| 轴覆盖 | `.eureka` 2 × 迁移 2 × 范围 2 × 屏蔽三态 3 = 24 | 同上 |
| 不迁移 = 兼容 | 格 07/08/19/20 = compat；格 09–12、21–24 = schema 跨字段拒绝的 N/A | `wp5_scenario_matrix.md §一` |
| 通道 B 逐格实跑 | 16 可运行格 PASS + 8 N/A 格 PASS | `wp5_channelB_{01_08,13_20,09_12_21_24}.json` |
| token 方向断言 | 224 < 735、85 < 595、224 < 735、85 < 595（mask < compat，四组） | `checklist.md §十二` |
| 人类 S4 批准 | 24 格冻结（2026-11-02） | `spec.md §十三` |

### 1.5 WP4 双证（沿用旧包 §1.4，附 O-2 更正）

| 态 | `spawn.maskEnvKeys` | `GET /config.instructions` | 结论 |
|---|---|---|---|
| **mask** | `OPENCODE_DISABLE_PROJECT_CONFIG` | `null` | 源配置被排除 |
| **dual_projection** | `OPENCODE_DISABLE_PROJECT_CONFIG` + `EUREKA_MASK_MODE` + `EUREKA_MASK_SOURCES_READONLY` | `null` | 排除 + 标记注入 |
| **compat** | `[]`（**O-2 更正**：旧包记作 `""`，实际 JSON 为 `[]`） | `[".opencode/rules/*.md"]` | 不屏蔽（对照） |
| **invalid**（schema 跨字段矛盾） | `OPENCODE_DISABLE_PROJECT_CONFIG` | `null` | fail-closed 按 mask 处理 |
| **restore**（删除 settings） | `[]` | `[".opencode/rules/*.md"]` | 恢复 compat |

**消费侧**：`wp4_dual_channelA_green.json` 8 passed / `_red.json` 4 passed；`wp4_marker_fallback_green.json` 5 / `_red.json` 5。

**诚实边界（必须随结论引用）**：只读投影是 **manifest 层呈现语义**；核侧排除源配置由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证；**未改核源码**。`.trae` 不是核加载面，其 `masked` 标记为声明性 no-op。**W-4 边界见 §4**。

---

## 二、三值（严格口径）

| 项 | 三值 | 依据 | 说明 |
|---|---|---|---|
| **`[V] V2b`** | **`已闭合`** | `spec.md §十三`（人类 S4，24 格冻结） | 语义冻结已完成 |
| **FC5** | **`已闭合`** | `checklist.md §十八` | 24 格 + V2b + WP4/FC4 双证 |
| **WP4 / FC4** | **`已闭合`** | `checklist.md §十七` / `§十九` | eureka 侧消费 + 核侧 spawn 双证；D-WP4-1 已闭合 |
| **WP5** | **`已闭合`** | `checklist.md §十八` | 逐格可运行、0 空格、开关不改代码可切 |
| **WP2 / FC2** | **`已闭合`** | `checklist.md §二十四` 末行（人类 2026-11-03 签收） | 三案 38/38 + GN-004 A1–A12（`cp2_gn004_result.md`） |
| **CP2（W2 收口）** | **`未闭合`** | `checklist.md §三`（CP2 = WP2/WP7/WP8） | WP7/WP8 `未开始`；人类 H-2=A 保持 |
| **CP3（W3 收口）** | **`未闭合`** | `checklist.md §三` | WP9 未启动 |
| **CP4** | **`未闭合`** | 本包 | **唯一阻断 = B-2（人类收口裁决未发生）**；B-1 已消除 |
| **f29** | **`未闭合`** | — | 不越级宣称（CP3/CP6 另计） |

> **严格口径说明**：CP4 是 **[V] 双重闸门**检查点。首轮 GN-004 已完成；人类对 CP4 的收口裁决**仍未发生** → CP4 保持 `未闭合`。WP2/FC2 的闭合**不自动闭合 CP2/CP4/f29**。

---

## 三、B-1 消除（专项）

### 3.1 B-1 原文（引文，来自 `cp4_gn004_result.md §3`）

> ### B-1（SC-2 顺序约束）· WP5 严格依赖 WP2 的口径未闭合
> - **锚点原文**：`topology.md:140/159/201`（`{WP2,WP4}→WP5` 严格依赖、阻断性门禁）、`tasks.md:57`（WP5 依赖 WP2, WP4）。
> - **事实**：WP4 已闭合；**WP2/FC2 仍 `未闭合`**（`checklist §二十二`、`note §21.2`）。…
> - **处理二选一**：**(a)** 显式重划…；**(b)** WP5/FC5 回退 `未闭合` 待 WP2 前置满足。
> - **边界**：不得把 WP2 case-2 行为红本身并入 CP4。

### 3.2 消除证据链（逐环可复算）

| # | 环节 | 证据 | 结论 |
|---|---|---|---|
| 1 | CP2 GN-004 对 WP2/FC2 独立复核 | `test_reports/f29/cp2_gn004_result.md`（`task_id = ses_e60bc958bffeXHD54vBV8BnTy5`，2026-11-03 10:36–10:39） | A1–A12 全通过；CAUTION-PASS；无阻断；WP2/FC2 建议 `已闭合` |
| 2 | 人类签收 H-1=A | `checklist.md §二十四` 末行「人类签收（2026-11-03，会话内）」；`note.md §二十二` 末行 | **WP2/FC2 = `已闭合`（人类批准）** |
| 3 | **H-3=A（推论标注）** | 同上（H-1=A）+ `cp2_gn004_result.md §5` H-3 选项 A；**未见人类逐字 H-3 裁决行**（O-3） | 「WP2 签收即视为前置满足、B-1 消除」 |
| 4 | WP4 前置 | `checklist.md §十七` / `§十九` | WP4 / FC4 = `已闭合` |
| 5 | 依赖边现状 | `tasks.md §五`「内部严格链」`{WP2,WP4} → WP5` | 两个前置均 `已闭合` → 该边**事实满足** |

### 3.3 结论

- **`{WP2,WP4}→WP5` 从严依赖的两个前置（WP2、WP4）均已 `已闭合`** → **B-1 消除**。
- **R1 精确口径（GN-004 复核指出，必须随结论引用）**：WP5 证据 asOf = 2026-11-02 23:00–23:01，**早于 WP2 闭合时点**（2026-11-03 10:36–10:39）→ 该边的满足是**事后接受**（依据人类 H-3=A「WP2 签收即视为前置满足」），**不是时序自然满足**；表述上不得写成「执行时已满足」。
- **O-3 标注**：`checklist §二十四` 末行 / `note §二十二` 末行逐字记录的是 **H-1=A / H-2=A + 后果**；**H-3=A 为对齐 `cp2_gn004_result.md §5` 选项 A 的推论标注**（未见逐字裁决行），须按推论读取，不得当作人类逐字原文。
- 按 H-3=A，**无需**再走 B-1 选项 (a) 的「显式重划」（重划是为了给「前置未满足」开口子；现前置已满足，无口可开），也**不触发**选项 (b)（WP5/FC5 不回退）。
- 落锚：`tasks.md §六 v19` 记录该边「事实满足（事后接受）、不重划」；`checklist.md §二十五` 记录 B-1 消除。
- **边界不变**：WP2 case-2 的行为红已由 CP2 线自证修复（B8 生效）；`case2_rerun_20261103/` **仍不作为 CP4 证据采入**，CP4 的证据面仍是 V2b + WP5 + WP4。

---

## 四、W 项处置（含 O 项）

| # | 项 | 处置 | 落点 | 对 CP4 结论的影响 |
|---|---|---|---|---|
| **W-1** | 台账过期（WP2/WP4/WP5 状态、`actual agent id`、第二落点） | **已更正**（只改锚点台账，不改证据） | `tasks.md §四` 三行 + `tasks.md §六 v19` | 无（可追溯性改善） |
| **W-2** | 24 格通道 B = manifest/resolver 层 + 夹具，非真实 masked kernel 逐格端到端 | **已登记边界** | 本节 + `checklist.md §二十五` | 不阻断；**不据此宣称真实内核逐格端到端** |
| **W-3** | guardian 只读工程根 `settings.json`，无全局层回退；global 格（04-06/16-18）核启动侧 mask 无对应实现 | **已登记边界** | 本节 + `checklist.md §二十五` | 不阻断；该 8 格以 manifest/解析器语义为准，**不据此宣称 global 真屏蔽** |
| **W-4** | 五态 spawn 证据（02:14–02:15）早于 `opencode.eureka.json`（02:17:10）；`maskEnvKeys` 不含 `OPENCODE_CONFIG` | **已登记边界；未补五态读回**（如实） | 本节 + `checklist.md §二十五` | 不阻断；五态证据只覆盖 `maskEnvKeys` 注入语义（mask/dual/compat/invalid/restore），**不覆盖** v11 新增的 `OPENCODE_CONFIG` 注入；**不得据此宣称「当前 guardian 行为」已全量覆盖**；建议下轮补一次含 `OPENCODE_CONFIG` 的五态读回 |
| **W-5** | 记录时点错（旧包 21:40 / mtime 05:43；变更档 frontmatter `进行中` vs 正文 `已完成`） | **已更正** | 本包头部记真实时点；`.trae/documents/20261103_模块0_CP4材料与V4缺项.md` frontmatter → `已完成` + 真实时点 | 无 |
| **O-1** | `wp5_redgreen_01_08` 与 `_13_20` sha256 相同；三份 machinery sha256 相同 | **已登记**（生成器确定性采样：同一首格/同一快照，**非复制**） | 本节 | 无；建议后续红先证/器械文件加 `batch`/`timeOrigin` 指纹 |
| **O-2** | 旧包 §1.4 compat `maskEnvKeys` 记 `""（空）`，实际 JSON 为 `[]` | **已更正**（§1.5 表） | 本包 §1.5 | 无（记法瑕疵） |

**W-5 旧值引文（保留）**：

> 旧包：「**记录时点**：2026-11-03 21:40（+08:00）。」
> 旧变更档 frontmatter：「`timestamp: "2026-11-03 21:40:00"` / `status: "进行中"`」

### 4.1 本轮 GN-004 复核发现并已修（SB-B / W-6~W-9）

> 首轮复核（`cp4_final_gn004_result.md`，`task_id = ses_e5e6fb201ffeembpdpRu3fIxy5`）判 **CAUTION-PASS + [SOFT_BLOCK] SB-B**：本轮首稿在**审查发生前**已把「GN-004 复核结论」预写进锚点，且签收单文件尚未落地。四项已按下表修正：

| # | 项 | 首轮发现 | 本轮修正 |
|---|---|---|---|
| **SB-B** | 复核结论预写（`tasks v19` / `note §23.1,§23.3` / `s5 f29 行` 在审查前宣称结论） | 审查可证伪性被污染 | 全部改为**引用本轮真实结果文件 + 真实 `task_id`**；SB-B 本身登记于 `cp4_final_gn004_result.md §3` 与 `checklist §25.4` |
| **W-6** | 记录时点再次预填（包 21:25 / mtime 21:18；变更档 21:20 / mtime 21:17） | 与 W-5 同类 | 改为 **mtime 口径**（起草 / 定稿两值），不填未来时点 |
| **W-7** | 宣称产出 `cp4_signoff_sheet.md` 但文件不存在 | 呈送材料虚指 | **已补实体** `test_reports/f29/cp4_signoff_sheet.md` |
| **W-8** | GN-004 结论 / `task_id` 载体缺失 | 预写 | **已落盘** `test_reports/f29/cp4_final_gn004_result.md`（真实结果 + `task_id`） |
| **W-9** | 本批变更档 `status` 仍 `修复中`、第五章空 | rules-6 未收尾 | frontmatter → `已完成`；第五章回填执行结果 |

**第 2 轮复核（`ses_e5e683733ffeU3zqH4xIRcqKqP`）残留（已修）**：

| # | 项 | 修正 |
|---|---|---|
| W-a | 3 处仍把「21:25」当真实时点（本包 §7.2 R3 / `checklist §25.2` / `tasks v19`） | 全部改 **mtime 口径**（起草 21:18:09 / 定稿以 mtime 为准） |
| W-b | H-3=A 在 5 处仍以「已记录」呈现 | 全部标 **「推论标注」** |
| W-c | `s5-finalization/tasks.md` f29 行未引结果文件 | 已补结果文件路径 |
| W-d | 签收单「无待办」过强 | 已按残留更新（新增 W-a~W-d 行 + H-CP4-4） |
| O-a | 变更档步骤未勾选 | 已勾选 |

> **O-5 自纠**：本包 §六 原句「文书侧已无待办」过度（被 W-6~W-9 否定）→ 已改为「证据侧无待办；文书侧以 §4.1 修正后状态为准」。
> **O-7 登记**：`ses_e63c24171ffeDaJqtmjzYkhax5` 在 v6 同时承载 WP2/WP5 两行（历史写法，非缺陷）。

---

## 五、A1–A12（首轮结论沿用 + 本包复核）

| # | 断言 | 首轮 GN-004 | 本包复核 | 关键证据 |
|---|---|---|---|---|
| A1 | 24 格无空格 | 通过 | **不变** | `wp5_scenario_matrix.md` 24 行；`^\| \d\d \|`=24、`\| N/A \|`=8 |
| A2 | 轴覆盖 2×2×2×3=24 | 通过 | **不变** | 三份 channelB 合并 cell id = 01..24 无缺 |
| A3 | 通道 B 逐格全 true | 通过 | **不变** | 三份 `summary.cells[*].verdict` 全 `PASS`；`machinery=PASS`；`dom_hits={root_inputs:1, apply_buttons:1}` |
| A4 | 红先证非恒真 | 通过 | **不变** | 三份 redgreen：`criteria_count` 7/7/3；`red=AssertionError`、`green=PASS` |
| A5 | 器械自检成立 | 通过（附口径） | **不变** | 三份 machinery `checks` 6/6 true；owners 非空；DOM 1/1。口径 = 「端口有 owner」非固定 PID |
| A6 | mask < compat 方向 | 通过 | **不变** | 224<735、85<595、224<735、85<595 |
| A7 | dual spawn 有 markers | 通过 | **不变** | `states[dual_projection].spawn.record.maskEnvKeys` 含三项 |
| A8 | compat 保留 instructions | 通过 | **不变** | `config.instructions=[".opencode/rules/*.md"]` |
| A9 | invalid fail-closed | 通过 | **不变** | `schemaErrors=["migration/mode: 'migrated' was expected"]`；env 含 `OPENCODE_DISABLE_PROJECT_CONFIG`；instructions=null |
| A10 | 消费侧非恒真 | 通过 | **不变** | 8/4/5/5；全量 37/17/45 全绿 |
| A11 | V2b 有人类裁决记录 | 通过（附映射） | **不变** | `spec.md §13.1`「已批准（2026-11-02，人类 S4，24 格冻结）」 |
| A12 | 本包三值无越级 | 通过 | **通过** | §二 CP4 = `未闭合`；§〇/§六同 |

**§4.4 八点扫描**：1/2/3/4/5/6/7 未触发；**8 触发（阻断）= 人类收口裁决缺失（B-2）**。

---

## 六、残余与唯一门

| # | 项 | 状态 | 性质 | 依据 |
|---|---|---|---|---|
| 1 | **B-2 人类收口裁决** | **未发生** | **唯一阻断** | `cp4_gn004_result.md §3`；[V] 双重闸门 |
| 2 | B-1 依赖口径 | **已消除** | — | §三 |
| 3 | W-1 / W-5 | **已更正** | 文书项 | §四 |
| 4 | W-2 / W-3 / W-4 | **已登记边界** | 证据强度边界（不阻断） | §四（W-4 = 未补五态读回） |
| 5 | O-1 / O-2 | **已登记** | 观察项 | §四 |
| 6 | WP2 case-2（RC-07） | **已由 CP2 线闭合**（B8 生效） | **不并入 CP4** | `checklist §二十四`、`cp2_gn004_result.md §4` |
| 7 | WP9 未启动 → CP3 `未闭合` | 不变 | **不阻塞 CP4**，阻塞 f29 CP6 | `checklist §三` |

> **一句话**：CP4 的证据侧已无待办；文书侧以 §4.1 修正后状态为准；**只剩 B-2 —— 人类对 CP4 收口的裁决**（另需人类对 SB-B 登记项知悉）。

---

## 七、GN-004 复核清单

### 7.1 应读文件（独立读取，不接受摘要）

| # | 路径 | 读什么 |
|---|---|---|
| 1 | `.trae/specs/f29-runtime-config/spec.md` | §2.2、§四、§八、§十三 |
| 2 | `.trae/specs/f29-runtime-config/checklist.md` | §一/§二/§三/§十二/§十三/§十七/§十八/§十九/§二十四/**§二十五（本轮）** |
| 3 | `.trae/specs/f29-runtime-config/tasks.md` | §四（**W-1 更正后**）、§五（依赖）、§六 v19（本轮） |
| 4 | `.trae/specs/f29-runtime-config/note.md` | §二十/§二十二/**§二十三（本轮）** |
| 5 | `test_reports/f29/cp4_review_package.md`（旧包，不动） | §一/§二/§三 |
| 6 | `test_reports/f29/cp4_gn004_result.md` | §3 B-1 原文、§4 W-1~W-5、§5 O-1/O-2 |
| 7 | `test_reports/f29/cp2_gn004_result.md` | §0 结论、§2 三值、§4 B-1 边界、§5 H-1/H-3 |
| 8 | `test_reports/f29/w1/wp5_scenario_matrix.md`、`test_reports/f29/w2/wp5_*.json`、`wp4_*.json` | 逐项复算 |
| 9 | `test_reports/f29/cp4_final_package.md`（本包） | §〇/§三/§四/§六 |

### 7.2 应验断言

| # | 断言 | 判据 | 失败后果 |
|---|---|---|---|
| R1 | **B-1 已消除** | WP2/FC2 = `已闭合`（人类签收）+ WP4 = `已闭合` → `{WP2,WP4}→WP5` 前置满足 | 阻断（B-1 未消） |
| R2 | **W-1 已更正** | `tasks.md §四` WP2/WP4/WP5 行有状态 + `actual agent id`（或缺失说明）+ 第二落点 | 警示 |
| R3 | **W-5 / W-6 已更正** | 本包时点按 **mtime 口径**（起草 21:18:09 / 定稿以 mtime 为准，无未来时点）；旧变更档 frontmatter = `已完成` | 警示 |
| R4 | **W-2/W-3/W-4 已登记边界** | §四 明载；W-4 = 「未补五态读回」 | 警示 |
| R5 | **CP4 = `未闭合`** | §二 / §〇 / §六 三处一致；无越级宣称 | 阻断 |
| R6 | A1–A12 不回归 | §五 逐条可复算 | 阻断 |
| R7 | 证据未重写 | §1.3 抽查 sha256 命中；mtime 未变 | 警示（判「证据被重写」） |
| R8 | 边界未越界 | 不把 WP2 case-2 / WP9 算 CP4 缺口 | 警示（越界） |

### 7.3 复算命令（cwd = `D:\eureka_agent`）

```powershell
Get-FileHash -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/wp5_channelB_01_08.json" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/wp4_guardian_restart_verify.json" -Algorithm SHA256

(Select-String -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Pattern '^\| \d\d \|').Count
(Select-String -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Pattern '\| N/A \|').Count

$j = Get-Content -Raw -LiteralPath "test_reports/f29/w2/wp4_guardian_restart_verify.json" | ConvertFrom-Json
$j.states | Select-Object state, @{n='maskEnvKeys';e={$_.spawn.record.maskEnvKeys}}, @{n='instructions';e={($_.config.instructions -join ',')}}

$env:PYTHONIOENCODING='utf-8'
python -c "import json,glob; [print(p, len(d['summary']['cells']), sorted({c['verdict'] for c in d['summary']['cells']}), d['summary']['machinery']) for p in glob.glob('test_reports/f29/w2/wp5_channelB_*.json') for d in [json.load(open(p,encoding='utf-8'))]]"
```

### 7.4 GN-004 输出建议结构

- B-1 是否消除（R1）
- W-1/W-5 文书更正是否到位（R2/R3）
- W-2/W-3/W-4 边界登记是否充分（R4）
- A1–A12 是否回归（R6）
- CP4 三值建议（应仍为 `未闭合`，唯一门 = B-2）
- 人类裁决点：**仅 CP4 收口（B-2）**

---

## 八、本包边界

1. 本包**只做索引、更正与登记**，不新增判据、不改任何证据、不改任何三值（CP4 仍 `未闭合`）。
2. 旧包 `cp4_review_package.md` **bytes 与 sha256 原样保留**（`271ce13e…8217` / 18296B）。
3. 本轮未起 dev、未触共享核 4096 / 桥 8770 / guardian、未触任何 offset、未做真实模型回合、未改 `public/` / cherry / 核源码、未 git 提交。
4. 回退点：删除本包 + `cp4_signoff_sheet.md` + cp4 相关锚点追加段（§二十五 / §二十三 / v19 / s5 f29 行追加）+ 恢复旧变更档 frontmatter；旧包与既有证据不动。
