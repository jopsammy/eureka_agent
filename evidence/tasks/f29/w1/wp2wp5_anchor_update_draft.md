# f29 WP2 + WP5 · 锚点更新草稿（未应用，待 GL 合并）

> 日期：2026-11-02 · 提出者：f29 WP2+WP5 离线执行者
> 状态：**草稿**。按委派书，本轮**不写** `.trae/specs/f29-runtime-config/**`；以下文本供 GL 合并进 `tasks.md` / `checklist.md` / `note.md`（append-only）。
> 三值：WP2 = `未闭合`；FC2 = `未闭合`；WP5 = `未闭合`；FC5 = `未闭合`；通道 B ×2 = `当前不可判定`。

## 一、`tasks.md` 建议追加

### 1.1 §四 台账行替换（两行）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| WP2 | B2 | `general` | 迁移转化编排（离线段：选择面 + 契约 + 通道 A） | §八 WP2 brief | `EurekaMigrationDialog.tsx` + `.eureka/config/{migration.schema,migration.example}.json` + 通道 A 证据 | `test_reports/f29/w1/{wp2_channelA.json,wp2wp5_evidence.md}` | 手工迁移 | 由拉起方回填（执行方未见 task 工具 `task_id`） | 进行中（通道 A 绿 33/33 + 组件 52/52；通道 B `当前不可判定`；UI 未挂载） |
| WP5 | B4 | `general` | 设置开关（离线段：settings 契约 + 24 格期望 + 通道 A） | §八 WP5 brief | `.eureka/config/{settings.schema,settings.example}.json` + `wp5_scenario_matrix.md` + 通道 A 证据 | `test_reports/f29/w1/{wp5_channelA.json,wp2wp5_evidence.md}` | 无开关现状 | 由拉起方回填（执行方未见 task 工具 `task_id`） | 进行中（通道 A 绿 53/53；24 格 0 空格；通道 B `当前不可判定`；V2b 未冻结；UI 未接线） |

### 1.2 §六 追加批（v6 执行记录，append-only）

```markdown
### v6 执行记录（2026-11-02 · WP2 + WP5 离线批，append-only）

- **执行面（WP2）**：`cherry .../components/Eureka/EurekaMigrationDialog.tsx`（六对标物分项多选 + 只读源提示 + 确认/取消；**只输出 `onConfirm(selection)`，不执行迁移**）；`.eureka/config/migration.schema.json`（draft-07，1.0.0，`mode` 恒 `pending`，`source_policy` 恒 `readonly`）+ `migration.example.json`。
- **执行面（WP5）**：`.eureka/config/settings.schema.json`（1.0.0：`scope/eureka/migration/mask/anchor_hotload/naming`；跨字段 `allOf`；**不含治理档位**）+ `settings.example.json`；`test_reports/f29/w1/wp5_scenario_matrix.md`（24 格，可运行 16 / N/A 8，空格 0）。
- **通道 A（WP2）**：汇总 33/33 绿；RED 33/33 抛 `AssertionError`；schema 正例 2/2、反例 10/10；组件纯函数/边界 52/52 绿 + 52/52 反事实；源 `.trae`(4856)/`.opencode`(3882) 树指纹 before==after。证据 `test_reports/f29/w1/wp2_channelA{,_red}.json`、`wp2_dialog_test_{green,red}.json`。
- **通道 A（WP5）**：53/53 绿；RED 53/53 反事实；schema 正例 3/3、反例 15/15；矩阵 24 行/0 空格/完整笛卡尔积；优先级项目>全局>默认且不逐键混合；治理档位结构负向 4/4。证据 `test_reports/f29/w1/wp5_channelA{,_red}.json`。
- **通道 B**：WP2 / WP5 均 **未执行 = `当前不可判定`**（VP2 需 dev + 真实核新会话 + `eureka-migration` 拉起；WP5 需 V2b 冻结 + dev 逐格实跑）。非产品红。
- **静态片**：`typecheck:web` RC=2（仅 2 条他支线既有红，本批文件 0 错误）；本批组件 `oxlint` 0/0。
- **环境干扰自登记**：首次运行见 `.trae/specs/f25-*` 并发写导致源指纹瞬时不等；本批零写源，复跑稳定（详见 `wp2wp5_evidence.md §2.2`）。
- **闸门包**：无新增改核/共享面闸门；UI 挂载与 V2b 属既有执行窗口事项。
- **三值**：WP2 = `未闭合`；FC2 = `未闭合`；WP5 = `未闭合`；FC5 = `未闭合`；f29 = `未闭合`。
- **回退点**：删除 `EurekaMigrationDialog.tsx` 与四个 `.eureka/config/*.{schema,example}.json`；`.eureka/config/settings.json`/`migration.json` 从未创建。
```

## 二、`checklist.md` 建议追加（§十一）

```markdown
## 十一、W1 执行证据（2026-11-02 · WP2 + WP5 离线批，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本批未开 dev、未触核/桥、未执行真实迁移或配置切换。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC2** | WP2 | `EurekaMigrationDialog.tsx`（选择面，不执行）+ `migration.schema.json`/`migration.example.json`；`test_reports/f29/w1/wp2_channelA.json`（33/33 + RED 33/33）、`wp2_dialog_test_{green,red}.json`（52/52 各） | **未闭合** | 通道 B（确认 → 拉起 `eureka-migration` → 六对标物对账）= `当前不可判定`（需 dev + 核新会话；本轮禁）；UI 未挂载 |
| **FC5** | WP5 | `settings.schema.json`/`settings.example.json` + `wp5_scenario_matrix.md`（24 格/0 空格/16 可运行 + 8 N/A）；`test_reports/f29/w1/wp5_channelA.json`（53/53 + RED 53/53） | **未闭合** | 通道 B（24 格逐格实跑 + 开关不改代码可切 + 最小打搅）= `当前不可判定`（V2b 未冻结 + 禁 dev）；UI 接线留 WP5 执行窗口 |
```

## 三、`note.md` 建议追加（§十，三段交接）

```markdown
## 十、WP2 + WP5 离线执行交接（2026-11-02 · 三段）

### 10.1 工程过程（已完成，按序）

1. 读必读面：`AGENTS.md §4.1.1/§4.2.1 D 组/§4.10/§4.13`；f29 四锚 v5（FC6a/FC6b）；`20261101_模块0_W0_PLAN_*` §2.2.3/§2.2.4；`test_reports/f29/w0/W0_DESIGN_CHECKLIST.md §三`；WP1 已建 `EurekaConfigSettings.tsx`（只读）；`eureka-migration/SKILL.md`（只读）。
2. `s0401` 写前闸门：`.eureka/config/**`（白名单）/ D 组列名新组件 / 证据域 / 锚点草稿 = ALLOWED；核心资产零触碰（`s0401_gate_wp2wp5.md`）。
3. WP2：实现对话框（六对多选、只读提示、确认/取消、空选禁用、`onConfirm(selection)`）+ migration schema/example；通道 A 32 项汇总 + 52 项组件断言。
4. WP5：settings schema/example（跨字段约束 + 默认值，无治理档位）+ 24 格期望表；通道 A 53 项。
5. 红先证：两套 RED 全量反事实（33/33、53/53）+ 组件 52/52；GREEN 同量通过。
6. 静态片：`typecheck:web`（2 条他支线既有红，本批 0 错误）+ `oxlint` 0/0。

### 10.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP2 | **`未闭合`** | 通道 A 绿；通道 B `当前不可判定`；UI 未挂载 |
| FC2 | **`未闭合`** | 对账实跑缺环 |
| WP5 | **`未闭合`** | 通道 A 绿；V2b 未冻结 + 通道 B 不可判定 |
| FC5 | **`未闭合`** | 24 格实跑缺环 |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

### 10.3 最终结果 / 接续入口

- 产出物：`EurekaMigrationDialog.tsx`；`.eureka/config/{migration,settings}.{schema,example}.json`；`test_reports/f29/w1/{wp2_channelA.json,wp2_channelA_red.json,wp2_dialog_test_green.json,wp2_dialog_test_red.json,wp2_dialog_channelA.test.ts,wp2_channelA_harness.py,wp5_channelA.json,wp5_channelA_red.json,wp5_channelA_harness.py,wp5_scenario_matrix.md,wp2wp5_evidence.md,s0401_gate_wp2wp5.md,typecheck_web_wp2wp5.log}`。
- 闸门包：无新增；**V2b 冻结** = WP5 执行窗口前置；**UI 挂载** = 执行窗口/集成叶。
- 接续入口：① 执行窗口开 dev（offset 领用）→ 按 `wp2wp5_evidence.md §2.1` 跑 WP2 通道 B；② V2b 冻结后按 `wp5_scenario_matrix.md` 逐格跑通道 B；③ 通过后回填 FC2/FC5。
```

## 四、合并注意

1. **append-only**：不改既有 §一~§五；仅在 `tasks.md §四` 替换两行状态、追加 `§六 v6`；`checklist.md` 追加 `§十一`；`note.md` 追加 `§十`。
2. **task_id**：执行方未见到 `task` 工具返回的 `task_id`，按 `rules-7` 不得自造；由拉起方（GL-S5-W1-PLAN）从拉起结果逐字回填。
3. **不宣称**：WP2/WP5/FC2/FC5/f29/CP2/CP4 均 `未闭合`；本批不触碰 V2b 语义。
4. **spec 无需改**：FC2/FC5 原文判据未变（本批只落契约、选择面与期望表）。
