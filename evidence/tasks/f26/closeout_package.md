# f26 收口准备包 / 闸门包（2026-11-03 · rev.3）

> **性质**：S5 W1 f26 支线（模式与启闭体系）**收口准备叶**产出。判读结论 = **f26 支线整体未闭合，不可整支呈人类签收**；按闸门协议转为**闸门包**（证据 + 选项 + 待决问题），**不自宣闭合、不代人类签收**。
> **rev.3（2026-11-03）**：承 GN-004 复审 **警示放行（CAUTION-PASS）**（`ses_e5e449450ffescmjI30QaLJ057`），按 P1-1~P1-10 修正：C4 改“条件闭合（口径 A 待 Q12 追认）”、C5 相位/上下文措辞收紧、WP4 改“叶交付已产出”、CP2 改“未闭合（就位）”、补 Q12/Q13/Q14、Q9 写清机制、`topology §十四 v8` 指针修正、`tasks §二` 加“以 §七 为准”并废 `wp8_rollback/`、历史段加标、旧证据摘要登记。
> **范围**：只读四锚 + `test_reports/f26/**` + `test_reports/f28/w1/ui_live_20261103/**`（仅借用 f28 的菜单/门控截图与复算脚本，不改 f28 资产）+ `current-note.md` + `public/` 只读指纹。
> **约束遵守**：未起 dev、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333、未改 `public/` / cherry / `opencode/` / `modules/`、未 git 提交、单步 ≤5min。
> **命名口径（重要）**：`ui_live_20261103/README.md` 的 **C1** 是“列表 schema 错误解除 + eureka 行可选中”的 **live 波次前置条件**，**不是** f26 判据 `f26-C1`（U7 编译核心）。本包按 f26 四锚的 `f26-C1~C9` 编号判读；live 波次的 C1 归入“环境前置”单列。

---

## 一、结论摘要

| 项 | 结论 |
|---|---|
| f26 支线整体 | **未闭合**（不可呈人类签收 `[V]f26-1 / 坐签① 模式体验`） |
| 整条判据“已闭合” | **C1、C6 无条件**；**C4 条件闭合（口径 A 待 Q12 追认）**（合计 3/9，其中 1 条附条件） |
| 未闭合（部分 / 拆条） | **C2**（切换/幂等成立；chat 子句当前不可判定）、**C5**（UI 相位面成立；能力面未成立）、**C8**（部分）、**C9**（部分） |
| 未闭合 | **C3**（`review_court_active` 为恒真回显，不构成在岗证据）、**C7**（双通道未全绿） |
| 当前不可判定 | chat 态“档位不生效”子句、`auto_continue` 运行时消费方、启闭失败回滚 live、全仓 `typecheck:web` 2 条既有红 |
| 产品红（f26 本波实测） | **无**。f28 的 revert/fork id 红与 Topics 红已由 f28 后续叶修复；不归 f26 |
| 需人类裁决 | **Q1–Q15**（见 §七），含 C3 口径、WP7 范围、WP9 活测、C7 全绿定义、品牌残留拆分、V3 悬空快照、坐签时机、WP4 叶/组级定义、C4 口径追认、C2 chat 子句、`auto_continue`、current-note 损坏段 |

---

## 二、判据三值表（f26-C1 ~ C9）

> 判据原文 = `.trae/specs/f26-mode-switch-system/spec.md §三` / `checklist.md §一`。三值 = `已闭合` / `未闭合` / `当前不可判定`；附条件的闭合单独标注。

| 判据 | 三值 | 已成立证据 | 证据缺口 / 未闭合原因 |
|---|---|---|---|
| **C1** U7 编译核心 | **已闭合** | WP0：V3 契约 1.1.0 已签发（`wp0_contract/WRITE_REPORT.md`，38 项自校验 31G+7R）；WP1：`pytest.txt` **23 passed + 12 subtests**，红先证 9/9；三档编译 + `self_compaction_gate=False/True/True` + 异常分支 + 签名匹配 `.pyi` | 无（“下游消费”属 C2，已由 WP5/桥回读补绿；不再计 C1 缺口） |
| **C2** 档位×启闭不改代码可切（六组合） | **未闭合（拆条）** | **切换/幂等成立**：`f26_live.json` sage→command→madness→sage 三档 UI `data-eureka-tier` 与桥 GET 回读逐档一致，POST 200、无回滚；`wp8_matrix/channel_b_wp5_wp8_bridge_new.json` 6 键齐、`verdict=green`；`test_u7_mode_runtime.py::test_repeated_apply_is_idempotent` | **“chat 形态下治理档位不生效且不报错”子句当前不可判定**：`wp8_matrix` 中 `chat/command`、`chat/madness` 的桥回读仍 `mode=指挥档/狂奔档、active=true`（`tier.count=0` 只是 UI 未挂载）；`u3_control_plane_gate.py:124-143/313` 的 `_DEFAULT_REPLY` 为模块级全局，对全部 agent 生效。旧“档位惰性（预期）”解释已撤销 |
| **C3** 狂奔下 GN-004 在岗 | **未闭合** | `f26_live.json` 三档桥字段均 `review_court_active=true`；WP2 通道 A `test_u7_mode_runtime.py` 恒真校验 20 passed/2 skipped；模块3 全量回归 353 passed/2 skipped | **字段为恒真回显，无区分力**：`u7_mode_runtime.py:160-162` `is_review_court_active()` 未应用即 True；`:90` apply 时 False 直接拒。GN-004 派发实由 `governance_submit(submission_type=GN-004)` 触发，与档位无耦合。**无 GN-004 派发事件/调度口/日志** ⇒ 不可作在岗证据 |
| **C4** 自压缩门控 + 纪律 | **条件闭合（口径 A 待 Q12 追认）** | UI：sage 菜单仅 `[revert,fork]`，command 菜单 `[revert,compact,fork]`（`f28_menu_sage.png` / `f28_menu_command.png`，f28 证据域只读借用）；接口：`f26_rollback2.json` `summarize_sage=403`，桥字段 `self_compaction_exposed` sage=false / command,madness=true；提示词段 14 passed/3 skipped + 红先证 3 failed；UI 逻辑 `isCompactionMenuVisible` 15 passed | **口径来源待追认**：`20261102_模块0_f26WP3混合手法设计.md:126/155` 原写“人类口径待裁”；f26 四锚 11-02 晚起改写“人类裁 A”，无裁决 id/文档 → **Q12**。**缺口①**：madness UI 菜单未直接观测；**缺口②**：压缩点纪律段仅库级就位，`collect_segments` 全仓无生产调用方。**C4 技术面可由桥+UI 成立**；模型工具形态 = N/A（核未向模型暴露 compact 工具；v2 HTTP 路由存在，桥映射 summarize） |
| **C5** eureka·chat 启闭 | **未闭合** | UI 相位集合：`f26_live.json` leave 出现 `idle/leaving/searching/to-chatbox` + URL `#/`；enter 出现 `engaging/arriving/idle` + URL `#/agents`；截图 `f26_madoka_chatbox.png` / `f26_madoka_eureka.png`；往返后 `sessions=1 / msgs=2`（**会话/消息仍在，未证明序列连续**） | **“关=原生 chatbox（eureka 独有能力面不可达）”未成立**：C5 承载 WP6 + **WP7**；`wp7_capability/SUMMARY.md §二` 明言“核/桥、能力、提示词、上下文面当前均无 madoka 显隐门控（引擎在 chat 态仍全量存在）”，30/43 项 open。**C5 已闭合 与 CP4/WP7 未闭合自相矛盾**，故下调。**证据表述收紧**：`f26_live.py:195,204` 用 `sorted(set(...))`，JSON 相位是**集合**，不能证明时间顺序；上下文仅后置计数，无 before/after 对照 |
| **C6** 拨动机制单一 | **已闭合** | WP4 新增 25 passed + 两态回归 17 passed；静态断言 `components/**/*Toggle*` 仅 `EurekaToggle.tsx`、`THREE_STATE_PHASES` 唯一声明、`madokaCore.ts` 零改动；live DOM 同时命中 `[data-madoka-switch]` 与 `[data-eureka-tier]` | 组件级 React 渲染点击未单测（由 live 替代覆盖） |
| **C7** 双通道全绿 | **未闭合** | 通道 A：各 WP 单测/契约/静态断言多数绿；通道 B：C2 切换/幂等、C4 UI 门控、C5 相位集合、档位回滚已做真实 UI 活测 | ① **通道 A 非“全绿”**：`typecheck:web` 2 条既有测试红（`R2C1DetailSafe.r2c1.test.tsx` → `clusterIso` 导出，非 f26 引入）、`prettier` 顶层不可执行；② **通道 B 缺** C3 审查庭在岗、WP7 chat 态逐项不可达遍历、WP9 指挥行为注入活测、C9 三档行为映射矩阵；③ WP8 无“机制→桥→渲染→核”双通道聚合报告 |
| **C8** 回退可执行 + 契约零未授权改动 | **未闭合（部分）** | 契约：f26 自有三文件与 `wp0_contract/post_sha256.json` 逐字节一致（schema `779E60B9…` / pyi `AF8D156F…` / presets `08BA1AB7…`；**本叶已复算；GN 因工具策略未独立复算**）；档位失败回滚演练绿（`rollback_drill.json` / `f26_rollback2.json`：注入 500 → `visual=error` 约 0.9s、档位/localStorage 不变） | ① **启闭失败回滚 live 不可判定**（engage 走 IPC，无法用 Network 阻断；仅 `madokaCore` error 相位单测在案）；② `public/schema/CHANGELOG.md` 当前 `E692FD99…` / 57344B ≠ `post_sha256` 的 `9710920D…` / 50602B —— **归因 = f37 CH-HSG-1/CH-HSG-2/旧扁平删除**（顶部条目 + 人类授权 + s0601 留痕），**非 f26 未授权改动**；③ **`wp8_rollback/` 目录不存在（GN-004 实测），整体回退演练未做**；④ 整体回退（cherry 渲染 + i18n + 模块7/3）未做 |
| **C9** 指挥档语义与行为纪律 | **未闭合（部分）** | WP1 编译产物：command = `allow / ec7=true / auto=true / review=true / self_compaction=true`（`pytest.txt` T2/T3/T8）；WP9 段库 703 字符、六锚点 + 五触发词 + 三反义约束逐字命中（14 passed/3 skipped，红先证 3 failed）；三档 UI 顺序 `贤者\|指挥\|疯狂` 由 WP4/WP5 单测钉死 | ① **三档行为映射矩阵**（权限/EC-7/续跑/审查庭/自压缩/行为纪律逐列）仍“待 WP8 收口合并”，无独立证据；② **注入活测未做**：设计分叉触发 question / 普通推进不额外 question 的行为层判据缺；③ 段在核侧真实装配链未取证（`collect_segments` 无生产调用方）；④ `auto_continue` 运行时消费方零命中（Q14） |

---

## 三、工作包三值表（WP0 ~ WP9）

| WP | 三值 | 依据 |
|---|---|---|
| **WP0** 契约冻结核查 + [V] V3 | **已闭合（附 Q9）** | `wp0_contract/WRITE_REPORT.md`（V3 签发、38 项自校验）、`post_sha256.json`；f26 自有契约零漂移。**Q9**：两条治理提交仍 `awaiting_human`，待人类裁决关闭。**附**：checklist §二 WP0 的“未走 s0601”复选框为规划期口径，实际已走 s0601，应以 `post_sha256` 三文件核对为准 |
| **WP1** U7 编译核心 | **已闭合** | `wp1_contract/SUMMARY.md`：T1–T9 全绿、23 passed + 12 subtests、红先证 9/9 |
| **WP2** 档位注入治理运行时 | **未闭合** | 通道 A 绿（20 passed/2 skipped + 模块3 353 passed）；**C3 在岗可观测未取证**；`auto_continue` U3/核消费方零命中 → 当前不可判定（Q14） |
| **WP3** 自压缩门控 + 纪律 | **已闭合** | 段库 14 passed/3 skipped + 暴露 hook 10 passed/1 skip；C4 口径 A 由 live 补绿；**段无生产装配方（缺口已登记）**；**旧 `wp3_compaction/SUMMARY.md:6` 仍写“WP3 级 C4 未闭合”，为 11-01 旧态** |
| **WP4** 拨动共享机制 | **叶交付已产出 / 组级未闭合** | 25 passed + 两态 17 passed + 静态无第二套；**其 SUMMARY 首段自述“未闭合”**、R7 组件渲染/点击未取证；组级闭合需渲染面或 lead 收口（Q11） |
| **WP5** 三档 UI 接线 | **已闭合** | 19 passed + 回滚 38 passed；live 三档 POST 200 + UI/回读一致 + 失败回滚。**注**：旧 `SUMMARY.md §八-1` 仍写“U3 生效未闭合”，为 11-02 旧态；后续 `applyTierViaBridge` + 桥 200 已补绿 |
| **WP6** 启闭拨动 | **已闭合（UI/路由面）** | 14 passed + 3 mount 断言；live 相位集合 + 落位 /agents + 往返会话/消息仍在。**能力面（eureka 独有能力不可达）见 WP7/C5，未闭合** |
| **WP7** 构成清单与显隐门控 | **未闭合** | 清单 43 项、covered 13 / gated 7 / exempt 6 / **open 30**；四层（main/renderer/kernel/bridge）不漏层，但 30 项无显隐门控（含 `self-compaction-discipline` / `command-mode-discipline` 仍 MISSING）；无 chat 态 DOM 遍历 live |
| **WP8** 收口一致性 + 双通道 | **未闭合** | 6/6 组合 observed，但无通道 A/B 聚合报告、无幂等断言、无整体回退演练、未对 WP7 未闭合前置做断言；`wp8_rollback/` 不存在 |
| **WP9** 指挥行为纪律 | **未闭合** | 段 + 六锚点断言已交付；注入活测、三档行为映射矩阵未做 |

---

## 四、检查点（checklist §三 + §十三）

| 检查点 | 三值 | 依据 |
|---|---|---|
| CP0 四锚齐备 + GN-004 T1 | **已闭合** | T1 警示放行（2026-10-15 + v5 复审 2026-10-16） |
| CP1 契约冻结 [V] V3 | **已闭合（附条件 Q9）** | 实体 1.1.0 已签发（`wp0_contract/`）；**两条治理快照 `f26-three-tier-1.1.0-20261101` / `s5-v3-f26-three-tier-20261101-r2` 仍 `awaiting_human`**，人类批#2 #1 要求“收尾撤销”未执行 |
| CP2 U7 核心 + 拨动机制 | **未闭合（就位）** | WP1 已闭合；**WP4 组级未闭合**（SUMMARY 自述 + R7） |
| CP3 档位体系贯通 | **未闭合** | WP2（C3）/ WP7（30 open）/ WP9（注入+矩阵）缺口 |
| CP4 启闭体系贯通 | **未闭合** | WP6 绿（UI/路由面）；WP7 未闭合（chat 态能力面 30/43 仍存在） |
| CP5 收口一致性 + 双通道（六组合） | **未闭合** | WP8/C7 |
| CP6 交付前 T3 + 人类坐签 | **未闭合** | T3 复审 = 警示放行（P1 已处置）；坐签① 未发生 |

---

## 五、证据索引（可复算）

### 5.1 契约 / 编译核心
- `test_reports/f26/wp0_contract/{WRITE_REPORT.md,post_sha256.json,presnap_sha256.json,SELFCHECK_RESULT.json}`
- `test_reports/f26/wp1_contract/{SUMMARY.md,pytest.txt,red_first.txt}`
- `public/config_template/governance_mode_preset.schema.json` / `public/interface_stub/U7_mode_configurator.pyi` / `public/config_template/governance_mode_preset.presets.json`（只读）
- 复算指纹（PowerShell）：
  ```powershell
  Get-FileHash public/config_template/governance_mode_preset.schema.json,public/interface_stub/U7_mode_configurator.pyi,public/config_template/governance_mode_preset.presets.json -Algorithm SHA256
  ```
  期望 = `post_sha256.json`：`779E60B9…` / `AF8D156F…` / `08BA1AB7…`（本叶已复算一致；GN 因工具策略未独立复算）

### 5.2 治理 / 自压缩 / 行为纪律
- `test_reports/f26/wp2_governance/{SUMMARY.md,pytest_green.txt,red_first.txt,module3_regression.txt}`
- `test_reports/f26/wp3_compaction/{SUMMARY.md,pytest.txt,red_first.txt,red_first_hook.txt,si_verification.json,si_cleanup.json}`
- `test_reports/f26/wp9_command/{SUMMARY.md,pytest.txt,red_first.txt}`

### 5.3 UI / 启闭 / 六组合
- `test_reports/f26/w1/ui_live_20261103/{README.md,f26_live.json,f26_rollback2.json,reload_check.json,state_probe.json,dom_dump.json,launch.json,dev25_r8_cleanup.json,*.png}`
- `test_reports/f26/wp6_toggle/{SUMMARY.md,pytest.txt,channel_b_wp5_wp6.json}`
- `test_reports/f26/wp5_mode_ui/{SUMMARY.md,channel_b_wp5.json,rollback_drill.json}`
- `test_reports/f26/wp8_matrix/channel_b_wp5_wp8_bridge_new.json`（**`wp8_rollback/` 不存在**）
- f28 证据域（只读借用）：`test_reports/f28/w1/ui_live_20261103/{README.md,check_evidence.py,red_first_RED.txt,green.txt,f28_menu_sage.png,f28_menu_command.png}`

### 5.4 构成清单
- `test_reports/f26/wp7_capability/{SUMMARY.md,madoka_manifest.json,pytest.txt,red_first.txt}`
  - 合计 43；covered 13 / gated 7 / exempt 6 / **open 30**（本叶与 GN-004 独立重算一致）

### 5.5 锚点 / 状态（本包已回填）
- `.trae/specs/f26-mode-switch-system/spec.md` §十四（收口截面）
- `.trae/specs/f26-mode-switch-system/checklist.md` §三（CP 表已改）+ §八（C8 指纹口径）+ §十三（收口截面）
- `.trae/specs/f26-mode-switch-system/tasks.md` §七（台账状态回填；§二 已加“以 §七 为准”）
- `.trae/specs/f26-mode-switch-system/topology.md` §九（旧挂点更正）+ **§十四 v8**（收口截面；结构不变）
- `.trae/specs/f26-mode-switch-system/note.md` §二十（收口截面 / 七字段更新）
- `current-note.md`（2026-11-03 f26 收口截面，append-only；原 536-542 损坏段不改写）

---

## 六、证据缺口 / 环境事实（不得沉默）

1. **C3 审查庭在岗**：仅字段 `review_court_active=true`；**该字段为恒真回显（无区分力）**，**无 GN-004 真实派发事件 / 调度口 / 日志**。这是 f26 唯一“判据级”硬缺口。
2. **C2 chat 子句**：`wp8_matrix` 的 chat/* 桥仍持 `mode=指挥档/狂奔档、active=true`；`u3_control_plane_gate.py:313` 全局 `_DEFAULT_REPLY`。故“chat 态档位不生效”当前不可判定，不得写“预期惰性”（Q13）。
3. **WP7 门控缺口**：30/43 项无显隐门控，清单已显式 `open`，不静默算覆盖；`self-compaction-discipline` / `command-mode-discipline` 的 `gate_note` 原写“WP3/WP9 未落地”与事实不符（段文件已落地）→ 已更正为“门控点缺失（段落在 modules/模块0，非 cherry 门控点）”，open 计数不变。
4. **WP9 / C9 行为层**：只有段文本机械断言；**没有注入指挥档提示词观察“设计分叉→question / 普通推进→不 question”**；三档行为映射矩阵未合并；段在核侧真实装配链缺（`collect_segments` 无调用方）。
5. **C7 全绿口径**：通道 A 的 `typecheck:web` 有 2 条既有红（`R2C1DetailSafe.r2c1.test.tsx`，2026-10-25 他支线资产），`prettier` 顶层不可执行；f26 文件零 TS 错误。**“全绿”只能按“f26 面全绿 + 全仓既有红单列”表述**，不能写“全仓全绿”。
6. **C8 契约指纹口径**：f26 自有 3 文件不变；`public/schema/CHANGELOG.md` 已被 f37 授权追加（当前 `E692FD99…` / 57344B）。**`post_sha256.json` 的“四文件一致”已过期**，须按“3 文件 + CHANGELOG 归 f37”重述。归因有 CHANGELOG 顶部授权链（2026-11-01/02/03）与 F37 台账（`ses_e614f54eaffeFUus3tp1wW9gcI` 等）支撑。**`wp8_rollback/` 不存在**，C8 的“回退演练”证据指针已改指 `wp5_mode_ui/rollback_drill.json`，整体回退单列残余。
7. **C4 口径来源（Q12）**：`20261102_模块0_f26WP3混合手法设计.md:126/155` 原写“人类口径待裁”；f26 四锚 11-02 晚起改写“人类裁 A”，**无裁决 id/文档**。故 C4 记“条件闭合（口径 A 待追认）”；若人类否认曾裁 A，则下调为“未闭合（口径待裁）”并登记 SB-A 候选。
8. **V3 悬空治理快照（Q9）**：`governance_query` 实查 `f26-three-tier-1.1.0-20261101`（updated 2026-11-01T16:52:25）与 `s5-v3-f26-three-tier-20261101-r2`（updated 2026-11-01T17:04:13）均 `status=awaiting_human`；人类批#2 #1 明写“收尾时把待决快照撤销”。**未执行 → 悬空请示（rules-0 §四-6）**。关闭/拒绝只能由人类在 Cherry 裁决端操作，执行者仅登记。
9. **品牌残留（跨支线，Q5a/Q5b）**：f30 U15 ⑨ = **源文件/标识残留 374 文件 / 2337 处**（`@cherrystudio` 等），“另立面外清理批”；f30 U15 ⑪ = **载波名/接口差异**，“转 f26 W2 校验”。二者**不可混为一谈**。f26 执行车道已改 W1-MODE、W2 仅坐签 → ⑨ 的 owner 仍空，⑪ 的 f26 W2 校验待落。
10. **`f26-s-cluster-generalization` 空目录（Q6）**：`0` 文件，创建 2026-10-15 16:58:43；**不构成 f26 四锚/五锚任何内容**，疑为规划期残留或 f27 集群树相关占位。本包不读取、不合并；建议删除或归属确认。
11. **`current-note.md:536-542` 字节损坏**：GN-004 实测该段存在 ASCII `?` 损坏（132/99/81 处等）；**f26 判据以本包为准**；本叶在 `current-note.md` 追加更正段，不改写损坏原文（Q15 可选：授权修复）。
12. **环境事实（非产品缺陷）**：dev-25 `agents.db` 的 eureka 行 `updated_at` 毫秒字符串 → `z.iso.datetime()` 拒绝 → `Not a valid Agents array.`（fixture 已置 ISO，备份 `agents_db_pre_ts_fix_20261103.db`）；Windows 系统代理 `127.0.0.1:7890` 无监听导致主进程 fetch loopback 失败（fixture `proxyMode: system→none`）。均只改 fixture，未改产品代码。
13. **设备偏差（如实登记）**：历史段核 4096 owner 曾 34132→40016/36228 漂移；本波 `launch.json` / `dev25_r8_cleanup.json` 记录 4096=30864、8770=25880、23333=3620 前后不变，dev-25 已按 PID 精确清理。
14. **live 波次 C1 命名碰撞**：`ui_live_20261103/README.md` 的 C1 = “列表 schema 错误解除 + eureka 行可选中”（**前置条件**，根因是 fixture `updated_at` 毫秒字符串），**不是 f26-C1**；上游 `s5-finalization/tasks.md:194` 与 `current-note.md:537` 的 “f26 C1/C3/C4/C5 闭合” 表述已溢出该混淆，本包与回填段已加注区分（s5 tasks 行已改写）。
15. **证据摘要旧态（不改证据域，只登记）**：`wp4_toggle/SUMMARY.md:6` 自述“结论状态：未闭合”；`wp5_mode_ui/SUMMARY.md §八-1` 仍写“UI 拨动→U3 生效 ❌ 未闭合”（11-02 旧态，后续 `applyTierViaBridge` + 桥 200 已补绿）；`wp7_capability/SUMMARY.md` 交接状态与包内冲突；`wp3_compaction/SUMMARY.md:6` 仍写“WP3 级 C4 未闭合”；`ui_live_20261103/README.md:12/14` 写“C3 已闭合（字段级）/ C5 已闭合”、`:30-32` 写“未闭合：无”；`wp8_matrix/channel_b_wp5_wp8_bridge_new.json:261-266` `verdict=green` + “惰性（预期）”。**一律以本包 + 原始证据（pytest/live json）为准**；本叶未改这些摘要（避免污染证据域），在四锚/note 显式登记。
16. **口径精化（O5）**：`f26_live.json` 的 `madoka_leave.samples` / `madoka_enter.samples` 是**有序数组**（leave 实测 leaving→searching→to-chatbox→idle；enter 实测 engaging→arriving→idle）；`f26_live.py:195/204` 的 `sorted(set(...))` 仅用于 step 日志汇总，**不代表 JSON 相位无序**。WP7 的 `covered 13 / gated 7 / exempt 6 / open 30` 为**嵌套关系**（13 = 7 + 6；13 + 30 = 43），不是四个互斥桶。本包 C5 仍保守写“集合”，不改变“能力面未成立”的结论。
17. **GN-004 回执落盘（O6）**：三轮审查的 `task_id` / 结论 / P0-P1 处置见 `test_reports/f26/gn004_closeout_result.md`（本叶新建，独立可核）。

---

## 七、闸门包（待人类裁决 · 单选推荐）

> 说明：以下为**选择题**，每项给出**单一推荐**与理由；未裁决项在 f26 四锚显式登记，不静默跳过。**Q2/Q3/Q5 若选“改范围”项，必须按 rules-5 §4.4 同步改 spec/checklist 并重审 C5，不得以“降级”代替。**

| # | 待决问题 | 选项 | 推荐 |
|---|---|---|---|
| **Q1** | C3“狂奔下 GN-004 在岗”如何闭合？ | A. 追加一轮通道 B 单案（装疯狂档 → 注入**必然触发 `governance_submit(GN-004)`** 的提示词 → 核对 GN-004 派发/事件/日志 + 红先证 + 注入类器械自检，≤5min）；B. 接受字段 `review_court_active=true` 作为降级闭合并登记残余；C. 保持未闭合，转 W2 坐签前补 | **A**（字段为恒真回显，原理上不能作在岗证据；单案成本最低） |
| **Q2** | WP7 的 30 项 open 门控如何处置？ | A. 在 f26 内按四层逐层实现；B. 只对“用户可见面”补门控，核/桥内部能力面登记为“chat 态仍存在但不可达”的残余，并同步改 C5 判据文本；C. 承认 WP7 不闭合，从 f26 支线门槛中拆出另立批 | **B**（C5 的“关=原生 chatbox”应以用户可见面为准；核/桥内部面另批；**选 B 必须改 C5 判据文本并重审**）。若人类要求“能力面也必须不可达”，则改选 C |
| **Q3** | WP9/C9 行为层如何取证？ | A. 追加注入活测（指挥档 → “多子任务逐项攻坚”提示词 → 观察 question 只出现在设计分叉；红先证 + 注入类自检，≤5min）；B. 以段文本断言 + 人类坐签替代，登记行为层为“当前不可判定”；C. 延到 W2 坐签时人类实机体验 | **A**（可机判且符合“机器做可验证部分”）；**资源门不通过时按 C 登记为当前不可判定，不视为选 C** |
| **Q4** | C7“双通道全绿”的闭合条件？ | A. 通道 A = f26 面全绿 + 全仓既有红单列；通道 B = C2/C4/C5 + C3 + WP7 用户可见面 + WP9 注入 + C9 矩阵 + 聚合报告；B. 仅要求通道 A；C. 仅要求通道 B | **A**（B/C 都会漏判；既有 2 条 typecheck 红非 f26 引入，单列即可） |
| **Q5a** | f30 U15 ⑨（374 文件 / 2337 处源文件/标识残留）归属？ | A. 归 f26 W2；B. 归 f31 架构清理另批；C. 归 f30 重开收尾；D. 仅登记，不纳入 S5 关键路径 | **B**（f31 是清理归口；f26 判据不含品牌全量清理；不拖累 f26 坐签） |
| **Q5b** | f30 U15 ⑪（载波名/接口差异）如何在 f26 W2 校验？ | A. 坐签前做小批校验（只读差异清单 + 明确不改项）；B. 只在 W2 坐签记录中声明留待后续；C. 并入 f31 | **A**（⑪ 是 f26 相关差异，小批即可；⑨ 不并入） |
| **Q6** | `f26-s-cluster-generalization` 空目录归属？ | A. 删除（规划期残留，留痕登记）；B. 归 f27 集群树；C. 保留待查 | **A**（0 文件、无锚点内容；保留会产生“第二个 f26 目录”歧义） |
| **Q7a** | Q1–Q15 裁决时机？ | A. 现在裁（本包呈上）；B. 等 W2-GATE 统一裁 | **A**（C3/WP7/WP9 是 f26 闭合前置，越晚裁返工越大） |
| **Q7b** | 坐签① 时机？ | A. 待 C1–C9 全满足 + GN-004 T3 通过后再坐签；B. 现在坐签（接受未闭合项挂账） | **A**（坐签① 是终审体验，不得倒置；未闭合项先经 Q1–Q15 处置） |
| **Q8** | C5 口径如何定？ | A. 承认“仅 UI/相位面”，能力面归 WP7 单列（并改 C5 文本）；B. 要求 WP7 双向覆盖后 C5 才可闭合；C. 人类裁“chat 态能力面可暂存”并收窄 C5 文本 | **A**（与 Q2-B 配套；若 Q2 选 C，则本项选 B） |
| **Q9** | V3 两条 `awaiting_human` 治理快照如何处置？ | A. 由人类在 Cherry 裁决端**关闭/拒绝**两条 submission，执行者仅在 note/台账登记终态；B. 保留待真实裁决；C. 执行者直接当已批准（禁止） | **A**（悬空请示违反 rules-0 §四-6；实体签发不受影响；执行者无权撤销，须人类操作） |
| **Q10** | 是否允许“分段呈签”（已闭合子面确认 ≠ 坐签①）？ | A. 允许，仅作进度确认、不具签收效力；B. 不允许，等 C1–C9 | **A**（便于人类分批知情；但不得称“f26 已签收”） |
| **Q11** | WP4“叶交付 vs 组级闭合”定义？ | A. 组级未闭合（与其 SUMMARY 自述一致）；B. 以“代码 + 静态/纯逻辑”为闭合（需人类明示放宽 checklist §二 WP4） | **A**（不放宽判据；组件渲染/点击由后续渲染面或 live 补） |
| **Q12** | C4“人类裁口径 A”来源追认？ | A. 人类确认曾裁 A，补裁决留痕（C4 保持条件闭合）；B. 未裁过，C4 下调“未闭合（口径待裁）”，按 SB-A 候选登记；C. 现在重新裁 A/B/C | **A**（若人类不能确认，则立即按 B 执行；不得让“人类裁”无据） |
| **Q13** | C2 chat 子句如何处置？ | A. 取证（chat 态注入观察 U3 是否生效 + 桥/核侧证据）；B. 收窄判据文本为“UI 切换 + 桥回读一致”，明确 chat 惰性不属 C2；C. 保持当前不可判定 | **A**（这是真实行为问题，取证成本低；选 B 须改 spec/checklist 并重审） |
| **Q14** | `auto_continue` 运行时消费方？ | A. 接受 S3 缺口（spec §八.3：S5 不补），登记为残余/当前不可判定；B. 本支线补消费方；C. 另批 | **A**（S3 缺口不应由 f26 补；补则需重评 spec/I 条款） |
| **Q15**（可选） | `current-note.md:536-542` 损坏段是否授权修复？ | A. 不修，保留 append-only 更正段（当前做法）；B. 授权按原文重写 | **A**（无原文，重写有伪造风险；更正段已覆盖） |

---

## 八、GN-004 收口审查记录

- **首轮（2026-11-03）= 阻断（BLOCKED）**，`task_id = ses_e5e4e9bb6ffeavmeCms8LXx0cV`。
  - 阻断点：C2 chat 子句过 claim；C5 与 WP7 自述/CP4 自相矛盾；WP4 自述“未闭合”被计为闭合；收口包声明“四锚/current-note 已回填”但实体不存在；`wp8_rollback/` 断链；V3 两条 `awaiting_human` 未登记。
  - 处置：按 P0-1~P0-6 修正本包 + 四锚/note/current-note 回填。
- **复审（2026-11-03）= 警示放行（CAUTION-PASS）**，`task_id = ses_e5e449450ffescmjI30QaLJ057`。
  - 无正式 `[SOFT_BLOCK]`（无闭合 task 实体缺失/为空/测试输出矛盾）；**1 项条件性 SB-A 候选** = C4“人类裁 A”来源未证实（设计档原写“待裁”）→ Q12。
  - 观察项 P1-1~P1-10 已按本轮 rev.3 处置：`topology §十四 v8` 指针、`tasks §二` “以 §七 为准”+废 `wp8_rollback/`、历史段加标、C4 条件闭合 + Q12、WP4/CP2/WP6 措辞、C5 相位/上下文收紧、C8 compact 措辞、Q9 机制 + Q12/Q13/Q14、旧证据摘要登记、GN 回执落盘（`test_reports/f26/gn004_closeout_result.md`）。
- **第三轮（P1 验证，2026-11-03）= 警示放行（CAUTION-PASS）**，`task_id = ses_e5e38ced1ffeDPTjtwtz0tHBRT`；P1-1~P1-10 **全部 PASS**，无正式 `[SOFT_BLOCK]`；观察项 O1~O6（`wp8_rollback` 计划面残留 / P1 枚举口径 / Q1–Q14→Q1–Q15 / checklist 历史段 compact 措辞 / 相位 samples 有序 vs step 集合 / GN 回执未落盘）已按文本级小修与 §六.16–17 登记处置。**本包可作为“f26 未闭合 + 可呈人类裁决 + 分段呈签（非整支签收）”的依据；分段呈签本身是 Q10 待裁项。**
- **结论**：f26 整体 **未闭合、不可整支签收**；可呈人类 = 已闭合子面确认（C1/C6 无条件；C4 条件）+ Q1–Q15 + 残余三值登记。**本包不代签、不宣称闭合。**

---

## 九、收口判定（本叶）

- **f26 支线整体 = 未闭合**。
- **可呈人类的内容**：① 已闭合子面确认（C1/C6 无条件；C4 条件；WP0/1/3/5/6；CP0/CP1 附条件）；② Q1–Q15 裁决包；③ 残余三值登记。
- **不可呈人类的内容**：整支 `[V]f26-1` 签收 / 坐签① 模式体验（CP6 未达）。
- **不做的事**：不代签、不把 WP7 open 算覆盖、不把 C3 字段当在岗、不把 f37 的 CHANGELOG 追加归为 f26 改动、不把 live 波次 C1 当 f26-C1、不把 C2 chat 子句当“预期惰性”、不把 C4“人类裁 A”当已证。

---

## 十、交接状态（三段）

- **(1) 工程过程**：W1-MODE 首批（WP0/1/2/4/5/6/7 通道 A + WP3/9 部分）→ 第二批（挂点核实 + WP5 应用接线 + 通道 B 部分）→ WP3 混合手法 + SI 私面 → 共享桥受控重启 + WP5/WP8 活测（6/6）→ C7 余项（档位回滚 + WP3 UI 逻辑）→ 模型绑定 + 四轮/五轮 live → 激活方案归因（agents 列表校验红）→ dev-25 fixture 修正 → 2026-11-03 UI 活测（C2 切换/C4/C5 相位绿、C3 字段级）→ 本收口准备（三值判读 + 闸门包 + GN-004 首轮阻断 + P0 修正 + 复审 CAUTION-PASS + P1 修正）。
- **(2) 交接状态**：**未闭合**。已闭合判据 3/9（C1/C6 无条件 + C4 条件）；未闭合/部分 6/9；WP 已闭合 5/10（WP0/1/3/5/6，WP4 仅叶级）；CP 已闭合 2/7（CP0/CP1 附条件；CP2 未闭合（就位））。下一断面 = 人类裁 Q1–Q15 → 按裁追加批 → GN-004 T3 复审 → 坐签①。
- **(3) 最终结果**：本包 + f26 四锚/note 状态回填 + `current-note.md` 回填 + GN-004 首轮/复审/三轮记录（回执 = `test_reports/f26/gn004_closeout_result.md`）。证据路径见 §五。
