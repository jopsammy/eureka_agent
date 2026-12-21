# tasks · IDE 面板编辑器/终端全屏按钮（fs1）

> 执行面：批次 / 三值状态 / subagent 台账 / 顺序 / 回退点。
> `actual agent id` = task 工具返回的 `ses_...`（逐字，不采信自述）。

## 一、批次

- **W1（并行宽度 2）**：[P] 叶 A（实现+通道A） ∥ [P] 叶 C（MDLT 装置）。
- **W2（依赖完成后）**：叶 B（独立验收，依赖 A）；叶 D（MDLT 独立执行，依赖 A+C）。B 与 D 无写面重叠，可并行。
- **W3（组 lead 收口）**：整合验收、变更档、MDLT 案卷、残差、回传主线程。

## 二、任务表（三值：已闭合 / 未闭合 / 当前不可判定）

| 阶段标签 | [P]组 | 任务 | 状态 |
|---|---|---|---|
| fs1-A | [P]W1 | 叶 A：红先证→实现→绿→回归→typecheck→build dist | 已闭合（叶自测；待叶 B 独立验收） |
| fs1-C | [P]W1 | 叶 C：MDLT recipe/manifest/driver 装置（不跑 live） | 已闭合（含装置缺陷修复，自检红→绿） |
| fs1-B | W2 | 叶 B：独立验收通道 A（不改产品代码） | 已闭合（PASS） |
| fs1-D | W2 | 叶 D：MDLT 独立执行 P0–P3（隔离实例 offset 322） | 已闭合（主 case PASS；red-control 见残差） |
| fs1-G | W3 | 组 lead：整合/变更档/MDLT 案卷/残差/回传 | 已闭合 |

## 三、subagent 台账

> 字段：阶段标签 / [P]组 / subagent_type / 预期产物 / actual agent id / 第二落点 / 组级包 owner / 失败回退点 / 状态
> 状态取值：待启动 / 进行中 / 已完成 / 失败

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| fs1-A | [P]W1 | general | 实现+测试+dist+red_first+测试输出 | `ses_dbe3ff0f0ffeam4z5oedDc1Zec` | `test_reports/ide_panel_fullscreen/A/**` + `red_first/**` + 四锚 tasks/note | — | fs1 A 开工前（改前代码+旧 dist） | 已完成 |
| fs1-C | [P]W1 | general | recipe/manifest/driver/红对照/时间墙 | `ses_dbe3fa097ffe59aImeCp2LE4Mb` | `test_reports/ide_panel_fullscreen/mdlt/{scripts,manifests}/**` + 四锚 tasks/note | MDLT 装置包（C） | C 迭代装置（D 前冻结） | 已完成 |
| fs1-B | W2 | general | 独立验收四值+证据 | `ses_dbe304e10ffeaIkyUPbwHiZrcy` | `test_reports/ide_panel_fullscreen/verify_B/**` + 四锚 tasks/note | — | 回 fs1-A 修复后重跑 | 已完成（PASS） |
| fs1-D | W2 | general | run-scoped 证据+四值+清理核对 | `ses_dbe2fff36ffeKTgYPlE0Utxb1W`（首跑 BLOCKED → full 隔离 → C 修装置 → 正式跑 PASS） | `test_reports/ide_panel_fullscreen/mdlt/runs/**` + `mdlt/bringup/**` + 四锚 tasks/note | — | 回 fs1-C 修装置 / fs1-A 修产品 | 已完成（主 case PASS） |
| fs1-G | W3 | general | 变更档/案卷/残差/回传 | `ses_dbe42b8c6ffeCe04cubdcMpkbf` | `.trae/documents/20261204_模块8_编辑器终端全屏按钮.md` + `20261204_模块8_全屏按钮MDLT.md` + note | 组级收口包 | — | 已完成 |

> 每次拉起/续接后由组 lead 立即逐字回填 `task_id` 并补写第二落点；嵌套叶沿拉起链登记。

## 四、顺序与依赖

- W1: A ∥ C（无写面重叠）。
- W2: B 等 A；D 等 A+C。B ∥ D 可并行。
- W3: 组 lead 收口。
- 资源不足 → 退化串行 A→B→C→D（实际为 A→（B）→C→D，B 依赖 A），不删除语义层。

## 五、回退点

- A 失败 → 回 A 开工前；B 重跑旧态确认。
- B FAIL → 同一 task_id 续接 A 修复 → 重跑 B。
- C 失败 → D 不启动；C 迭代。
- D FAIL/BLOCKED/UNDECIDABLE → 登记残差；组 lead 决定回 C 或回 A。
- 设计分叉/人类裁决/超墙 → 组 lead 返回闸门包给主线程。

## 六、闭合信号（预定义）

- A：[fs1Fullscreen.test.tsx 存在] + [RED 记录在 red_first/ 且可归因] + [GREEN 全绿] + [回归列表通过] + [typecheck 零新增] + [dist 新 mtime/sha256]。
- B：独立重跑同判据 + 四值结论 + 证据路径。
- C：[recipes.yaml 追加 ide_panel_fullscreen@1.0.0] + [manifest 存在且字段齐] + [driver 红对照/时间墙]。
- D：[run-scoped 证据齐] + [四值] + [red_first.json] + [清理核对 owner 不变]。
- 组 lead：四锚+note 回填 + 变更档 + MDLT 案卷 + 残差登记 + 回传包。
