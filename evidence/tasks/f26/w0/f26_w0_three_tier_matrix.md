# f26 · WP0 准备证据：三档语义基线与六组合验收矩阵

- **批次**：S5 W0 解门批 · W0-MODE 组级 lead · f26 WP0（只读准备）
- **时间**：2026-11-01（CST）
- **性质**：只读静态准备；**未写 `public/`、未写 `modules/模块3`、未改核、未启 dev、未动共享核/桥**
- **结论状态**：**未闭合**（WP0 仅产出核查结论与矩阵草案；契约变更与 V3 门未过）
- **上游依据**：`f26-mode-switch-system/spec.md` v6 / `tasks.md` v6 / `topology.md`；S5 `topology.md` §15.2–§15.4；`20261101_模块0_S5全局拓扑调优提案.md` §六 D4=A

> 本文件是 WP0 的执行证据，不是闭合声明。任何“应”字句均为目标判据，不代表已实现或已验证。

---

## 一、档位标识与命名映射（先钉死，避免双源漂移）

现状存在两套称呼：产品/UI 侧为 **贤者 / 指挥 / 疯狂**，契约侧为 **常规档 / 狂奔档**（`governance_mode_preset.schema.json` 现行枚举），f26 spec 的实现判据又写作 **常规 / 指挥 / 狂奔**。若不在 WP0 钉死映射，WP1/WP5/WP9 会各自解释。

**建议基线（待 V3 冻结）**：

| 产品/UI 显示 | 契约 canonical `mode_name` | U7 `preset_name` | 说明 |
|---|---|---|---|
| 贤者 | `常规档` | `常规档` | 保持现行契约键不变（最小改动） |
| 指挥 | `指挥档` | `指挥档` | **本次 s0601 MINOR 新增** |
| 疯狂 | `狂奔档` | `狂奔档` | 保持现行契约键不变 |

- UI 显示名与契约键的映射表**只允许存在于 `modules/模块7_档位配置器/` 一处**（建议常量 `DISPLAY_TO_PRESET`），不得在渲染层再写第二套映射。
- 不建议把 schema 键直接改成“贤者/疯狂”：会扩大 s0601 影响面且与既有 `常规档/狂奔档` 消费者冲突。
- **开放项**：若人类希望 schema 键即产品词，须在 V3 前改口径；本批不擅自决定。

---

## 二、三档语义基线（字段级）

> 字段来源：`public/interface_stub/U7_mode_configurator.pyi` 的 `RulesetPreset` + `public/config_template/governance_mode_preset.schema.json` 的 `mode_preset`。

| 字段 | 贤者（常规档） | 指挥（指挥档，新增） | 疯狂（狂奔档） |
|---|---|---|---|
| `mode_name` | `常规档` | `指挥档` | `狂奔档` |
| `ec7_enabled` | `true` | `true` | `false` |
| `permission_default` | `ask` | `allow` | `allow` |
| `auto_continue` | `false` | `true` | `true` |
| `review_court_active` | `true` | `true` | `true` |
| `self_compaction_gate`（拟新增） | `false` | `true` | `true` |
| 人类介入姿态 | 全程问 | 自主执行；**设计意图分叉必须请示**；关键节点总体汇报；决策点集中化 | 无提呈直冲闭合；裁决权预委托规则 |
| GN-004 | 在岗 | 在岗（I12） | 在岗（I1；疯狂≠治理关闭） |
| 自压缩工具 | 不暴露 | 暴露 | 暴露 |

**编译产物基线（f26-C9）**：

- 贤者 → `U3Strategy{default_reply:"ask", ec7_enabled:true}`；`self_compaction_gate("常规档") == false`
- 指挥 → `U3Strategy{default_reply:"allow", ec7_enabled:true}` 且 `auto_continue=true`、`review_court_active=true`；`self_compaction_gate("指挥档") == true`
- 疯狂 → `U3Strategy{default_reply:"allow", ec7_enabled:false}` 且 `auto_continue=true`、`review_court_active=true`；`self_compaction_gate("狂奔档") == true`

**不可协商边界**：`review_court_active` 三档恒 `true`（I1/I12）；`ec7_enabled=false` 只关 EC-7 提呈，不关审查庭。

---

## 三、六组合验收矩阵（三档 × eureka 启闭）

> 外层 = madoka 启闭；内层 = 档位。**chat 形态下档位不生效且不报错**（I3/§〇.1）。
> 判据落点：`test_reports/f26/wp8_matrix/`（收口），各单点证据落各自 WP。

| # | 外层 | 内层 | UI 期望 | U3 默认裁决 | EC-7 | 自压缩暴露 | GN-004 | 上下文 | 不报错 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | chat | 贤者 | 原生 chatbox；eureka 独有入口不可达 | 不适用（档位惰性） | 不适用 | 不适用 | 不适用 | 同一会话连续 | 必须 |
| 2 | chat | 指挥 | 同上 | 不适用 | 不适用 | 不适用 | 不适用 | 同上 | 必须 |
| 3 | chat | 疯狂 | 同上（不得出现“治理已关闭”暗示） | 不适用 | 不适用 | 不适用 | 不适用 | 同上 | 必须 |
| 4 | eureka | 贤者 | 三档拨动指向贤者；eureka 满血 | `ask` | 开 | 隐藏 | 在岗 | 同一会话连续 | 必须 |
| 5 | eureka | 指挥 | 三档拨动指向指挥；eureka 满血 | `allow` | 开（设计分叉仍可 question） | 可见 | 在岗 | 同上 | 必须 |
| 6 | eureka | 疯狂 | 三档拨动指向疯狂；eureka 满血 | `allow` | 关 | 可见 | 在岗 | 同上 | 必须 |

**切换幂等断言**：同一组合重复切换 N 次，最终状态一致；组合间切换不产生重复会话/重复自压缩/重复治理事件。

**启闭侧单独判据（f26-C5）**：

- 关 → 原生 chatbox：eureka 独有 DOM 锚点不命中（需先做器械自检：`querySelector` 命中数 > 0 才算观测动作发生）。
- 开 → 启动演出（bringup）+ eureka 满血。
- 切换前后**会话 id 与消息序列连续**（I6）。

---

## 四、WP0 字段对位表与契约缺口

| 字段/能力 | 现行 `.pyi` / schema | 现行 U3 对位 | 缺口 | 建议动作 |
|---|---|---|---|---|
| `permission_default` | 有（allow/ask/deny） | U3 默认裁决存在 | 无 | 直接用 |
| `ec7_enabled` | 有 | `madoka_orchestrator` / U6 EC-7 门存在 | 需确认指挥档“EC-7 开但自主续跑”的求值顺序 | WP2 刺探 |
| `auto_continue` | 有 | 需确认运行时对位 | S3 是否已有“自主续跑”实现未知 | WP2 刺探；缺口则 L3 上报 |
| `review_court_active` | 有 | GN-004 调度口存在 | 需确认档位切换不关审查庭 | WP2 活测 |
| `self_compaction_gate` | **`.pyi` 未定义** | 无 | **契约缺口** | s0601 MINOR 补函数签名后 V3 |
| 「指挥档」 | **schema 未定义** | 无 | **契约缺口** | s0601 MINOR：`modes` 增 `指挥档` + `defaults.active_mode` 枚举增项 |
| 第二轴（行动/工作台） | `.pyi` 注释含 | 不在 f26 范围 | 轴差异 | 仅登记，不实现（启闭≠U7 第二轴） |

**第二轴差异登记（沿用 spec §四 F5a）**：启闭 = madoka 抽象层开关（渲染层 / cherry 主进程 / 核配置 / U0 桥四层门控），**不是 U7 preset**，不写入 `governance_mode_preset.schema.json`。

### 契约指纹说明

本批**未采集** `public/` 文件指纹：当前执行环境对 `public/**` 的 shell 路径有硬拦截（读取可用，`Get-FileHash` 路径命令被拒）。因此：

- `f26-C8` 的“逐字节未变”**当前不可判定**；
- 待 V3 授权通道（Geass/人类）采集基线并留档后再补；
- 本批**未对 `public/` 做任何写入**，这一点可由文件 mtime/后续指纹核对复核。

---

## 五、V3 停点（明确的“能做/不能做”边界）

| 阶段 | 内容 | 本批状态 |
|---|---|---|
| A. 只读核查 | 读 `.pyi` / schema / U3 现状；产出字段对位表、缺口、三档语义、矩阵 | **已完成（本文件）** |
| B. 契约变更 | 走 s0601 MINOR：`指挥档` + `self_compaction_gate` + `active_mode` 枚举 | **停：未授权，不得写 `public/`** |
| C. V3 门 | GN-004 独立审查 + 人类裁决（主线程拉起，subagent 不自拉） | **停：待人类批量#1** |
| D. 实装 | WP1（模块7）对着冻结契约实现 | **停：依赖 C** |

**结论**：WP0 的准备产出可以先行；**契约冻结未完成前，WP1 不得开工**。`self_compaction_gate` 的签名/语义在 V3 前不存在唯一依据，任何实现都属假想。

---

## 六、待人类/后续确认的开放项

1. 档位 canonical 键是否维持 `常规档/指挥档/狂奔档`（推荐），还是改用产品词。
2. `auto_continue` 在现行 U3/核侧是否有对位实现（若无 = S3 缺口，按 spec §十 L3 上报，不在 S5 补）。
3. `self_compaction_gate` 的精确签名：`(mode_name: str) -> bool` 还是 `(preset: RulesetPreset) -> bool`；本批建议前者（与 `load_preset` 的 `preset_name` 口径一致）。
4. 六组合中“chat 形态下档位惰性”的机判锚点需在 WP8 前冻结（避免判据漂移）。
