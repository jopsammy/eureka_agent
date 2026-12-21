# F701-a-IS · IS-CP1b 判据表（2026-11-15）

> **口径**：逐条 `PASS / 未过 / 当前不可判定`。**IS-CP1b 整体 = `未闭合（V4 已过；GN-004 pending）`**——不得自称已闭合；但按 PL 指示可进入 **IS-P1 准备（domain 层）**。
> **依据**：人类 V4 = A（经 PL 转达）+ `test_reports/f701a/is/v4/v4_record.md` + `v4_freeze.json`。

## 1. 逐条状态

| # | 判据 | 状态 | 证据 | 说明 |
|---|---|---|---|---|
| 1 | 对象模型冻结（8 类对象 / 版本 / 生命周期 / 写主 / 提交矩阵） | **PASS** | `v4_freeze.json.frozen_artifacts[0]`（sha256）+ `model/object_model.md` | 人类 V4=A 明确冻结 |
| 2 | 12 键清单 + 签名落账 | **PASS** | `v4_freeze.json.keys`（13 项 = 12 键 + K-13 安全网）；与 `isObjectModel.ts` `KEY_SPEC` 交叉校验一致 | 脚本校验，漂移即失败 |
| 3 | N 档位 `10/20/50/100/160/200` | **PASS** | `v4_freeze.json.n_levels` | 人类裁决 |
| 4 | 每档 ≥21 有效样本 | **PASS（计划冻结）** | `v4_freeze.json.samples_per_level = 21` | **样本尚未采集**（IS-6 未启动）→ 采集结果另判 |
| 5 | SLO 阈值冻结 | **PASS（阈值冻结；判读待测）** | `v4_freeze.json.slo`、`slo_judgement="pending-until-measured"` | 不得把冻结阈值当"已达标" |
| 6 | 提交预算 P0–P3 | **PASS** | `v4_freeze.json.budgets`；`isDelta.COMMIT_BUDGETS` 与之一致（测试 B-5 钉住） | — |
| 7 | 路径策略（iso ≤160 / fallback 24 / 不先 WebGL） | **PASS** | `v4_freeze.json.path_policy` | WebGL 需 M4 + 人类批准 |
| 8 | 产品码写面登记 | **PASS** | `cp1b/write_surface_registration.md` | 逐文件列名；`src/view/*` 与 cherry 未授权 |
| 9 | GN-004 独立核验 | **pending（未闭合）** | 见 `checklist.md` 回填 | **不得自批**；HARD 则修正后完整复审 |

## 2. 允许 / 禁止（本轮）

| 允许 | 禁止 |
|---|---|
| `src/domain/isObjectModel.ts`（新） | `src/view/*`（LabelLayer/Canvas/Iso/Panel/r13PanelMemo） |
| `src/domain/isDelta.ts`（新） | `src/index*` |
| `src/domain/structureState.ts`（仅追加；**本轮未使用**） | `cherry-studio-v1.9/**` |
| `src/domain/clusterTree.ts`（仅 add-only；**本轮未使用**） | `public/**`（治理不可达） |
| `src/__tests__/is*.test.ts(x)` | `.eureka/.anchors/**`、`current-note.md`、主锚 |
| `test_reports/f701a/is/**` | WebGL / 乐观终止 / memo 当增量证据 |

## 3. 未过 / 不可判定项

| 项 | 状态 | 原因 |
|---|---|---|
| GN-004 结论 | `pending` | 独立审查进行中；不由执行者填写 |
| SLO 是否达标 | `当前不可判定` | IS-6 未跑；无 live/dev |
| N 扫描样本 | `未开始` | 依赖 IS-3/4/5 与装置窗口 |
| 视图层增量（IS-3/4/5 产品码） | `未授权` | 需 IS-2 通过 + PL 令牌 |

## 4. 交接（三段）

- **(1) 工程过程**：V4 裁决 → 冻结 JSON（脚本 sha256）→ CP1b 逐条核对 → 写面登记。
- **(2) 交接状态**：IS-CP1b = `未闭合（V4 已过；GN-004 pending）`；可进入 IS-P1 **准备**（domain 层）。
- **(3) 最终结果**：8 条 PASS、1 条 pending；无自批闭合。
