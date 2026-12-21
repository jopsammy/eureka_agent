# F701-a-IS · V4 记录（人类裁决 = A；IS-CP1b 输入）

> **性质**：V4 裁决的**执行侧记录**。裁决权 = 人类；本文件只登记「裁决内容 → 冻结物 → 指纹 → 生效范围」。
> **不声称**：不由本文件宣称 GN-004 已核验；不宣称 SLO 已达标；不宣称增量已证明。
> **生效时间**：`2026-11-15`（人类批准经 PL 转达；本记录生成后对 IS-P1 domain 层生效）。

## 1. 裁决内容（V4 = A）

> **历史（r1 口径）**：本节 N 档含 200、SLO 用 FPS 阈值；**现行以 §8 / §8.1（r2）为准**（200=out_of_scope；SLO 改帧时间口径）。原文保留不删。

| # | 裁决项 | 取值 |
|---|---|---|
| 1 | 对象模型 | **冻结 12 键**（K-1..K-12）+ K-13 语义等价安全网 |
| 2 | N 档位 | `10 / 20 / 50 / 100 / 160 / 200` |
| 3 | 采样数 | 每档 **≥21 个有效样本** |
| 4 | SLO 阈值 | **采用候选阈值**（`spec §7.3`）；执行判读时 `judgement` 由测量给出 |
| 5 | 提交预算 | **采用 P0–P3 候选**（P0 16ms / P1 8ms·64 节点分片 / P2 16ms / P3 16ms） |
| 6 | 底座 | **DOM/SVG iso + `>160` fallback（24 行窗口）**；**不先 WebGL** |
| 7 | IS-CP1b | **可进入 IS-P1 准备**；产品码写面先登记 |
| 8 | 独立核验 | **GN-004 并行补做，不得自批** |
| 9 | 治理不可达 | **不得写 `public/`** |

## 2. 冻结指纹（机器生成）

| 项 | 值 |
|---|---|
| 冻结文件 | `test_reports/f701a/is/v4/v4_freeze.json` |
| 生成器 | `test_reports/f701a/is/v4/make_v4_freeze.py`（只读模型 + 实现，计算 sha256，交叉校验键清单） |
| `keys_version` | `is-keys/1.0.0` |
| `keys_frozen_count` / `key_entries_count` | `12` / `13`（K-13 = 安全网） |
| `n_levels` / `samples_per_level` | `[10,20,50,100,160]` / `21`（`out_of_scope=[200]`；本节为 **r2 现行**） |
| `frozen_artifacts` | 3 个（见下） |

**被冻结产物（sha256 见 `v4_freeze.json.frozen_artifacts`）**：

1. `test_reports/f701a/is/model/object_model.md`（对象/版本/生命周期/提交矩阵/写主）
2. `test_reports/f701a/is/model/keys_spec.md`（12 键 + 不变式 + 反例）
3. `modules/模块12_集群树可视化/src/domain/isObjectModel.ts`（产品键实现）

> **指纹复算 / 校验（r2 生成器）**：
> - 生成：`python test_reports/f701a/is/v4/make_v4_freeze.py`（**r2 口径**；键清单漂移即非 0 退出）。
> - 校验：`python test_reports/f701a/is/v4/make_v4_freeze.py --check`（期望 `CHECK_PASS r2 (no drift)`；**按文档重跑不会降级回 r1**）。
> - 幂等实测（2026-11-15）：连续两次生成，`v4_freeze.json` sha256 不变（`f029345275d8105d…`）。

## 3. 12 键（冻结清单）

| # | 键 | 签名 |
|---|---|---|
| K-1 | `structuralKeyOf` | `(vm) => string` |
| K-2 | `stateKeyOf` | `(vm) => string`（**粗拒绝键**，非 `stateV` 等值） |
| K-3 | `nodeValueEqual` | `(a, b) => boolean` |
| K-4 | `displayKeyOf` | `(node) => string` |
| K-5 | `edgeGeomKeyOf` | `(edge) => string` |
| K-6 | `edgeStateKeyOf` | `(edge) => string` |
| K-7 | `labelPlacementKeyOf` | `(input) => string`（**不含 node.state**） |
| K-8 | `labelStateKeyOf` | `(node, sel) => string` |
| K-9 | `nextCameraV` | `(prevV, prev, next) => number` |
| K-10 | `nextSelectionV` | `(prevV, prev, next) => number` |
| K-11 | `applyTerminalView` | `(snapshot, view) => {snapshot, accepted, reason}` |
| K-12 | `statsKey` | `(stats) => string` |
| K-13 | `clusterTreeValueEqual` | `(prev, next) => boolean`（安全网） |

## 4. SLO / N / 路径（冻结输入；判读仍待测量）

> **历史（r1 口径）**：本节含 N=200 行与 FPS p50/p95 阈值；**现行以 §8.1 与 4_freeze.json r2 为准**（去 200；帧时间 p95≤16.7ms / p99≤33.3ms；裸 FPS 仅诊断）。原文保留不删。

| N | 路径 | 样本 | FPS p50/p95 | long task | 状态-only `D_commit` p95 | label p50 | terminal p50 | camera |
|---|---|---|---|---|---|---|---|---|
| 10 / 20 | iso | ≥21 | ≥55 / ≥45 | 0 | ≤50ms | ≤8ms | <300ms | 状态-only `fit=0` |
| 50 | iso | ≥21 | ≥50 / ≥40 | ≤1 | ≤80ms | ≤12ms | <300ms | 同上 |
| 100 | iso | ≥21 | ≥45 / ≥35 | ≤2 | ≤120ms | ≤20ms | <300ms | 同上 |
| 160 | iso 边界 | ≥21 | ≥30 / ≥25 | ≤3 | ≤200ms | ≤30ms | <450ms | 同上 |
| 200 | **fallback 24 行** | ≥21 | ≥30 / ≥25 | ≤3 | ≤80ms（窗口内） | ≤12ms | <450ms | 同上 |

- **判读纪律**：IS-6 未跑 → 所有"是否达标"结论 = `当前不可判定`；不得把本表当成绩。
- **路径纪律**：每档记录 `data-cluster-iso` / `window-count` / `omitted`；N=200 必须 fallback；不得用 fallback 数据冒充 iso。

## 5. 提交预算（冻结 P0–P3）

| 通道 | 预算 | 分片 | 语义 |
|---|---|---|---|
| P0 终止 | 16ms | 不拆分目标 | 其余降 P2；目标 DOM flip 立即 |
| P1 可见状态/选中/hover | 8ms（p95） | 每片 ≤64 节点 | 按可见集分片 |
| P2 其它状态 | 16ms | — | 队列延后，不丢更新 |
| P3 结构重树 | 16ms | 按受影响子树 | 下一帧继续；保留最小终态 |

## 6. 本记录**不**包含（防越权）

- 不包含 GN-004 结论（状态 `pending`，由独立审查回填）；
- 不包含任何 SLO 实测数据或"达标"结论；
- 不包含 `public/` 契约变更（治理不可达 → 禁止写 `public/`）；
- 不包含视图层（Canvas/Label/Iso/Panel）改动授权（本轮写面不含 `src/view/*`）。

## 7. 交接（三段）

- **(1) 工程过程**：接收 PL 转达的人类 V4=A；将裁决项写入冻结 JSON（脚本生成 sha256）；交叉校验 12 键与 `isObjectModel.ts` 的 `KEY_SPEC`（一致才出指纹）。
- **(2) 交接状态**：V4 记录 = `已登记`；GN-004 = `pending`；IS-CP1b = 见 `cp1b/cp1b_status.md`。
- **(3) 最终结果**：`v4_freeze.json` + 本记录；未证明项 = SLO 未测、N 未扫、视图层未动、native 终止未接。

## 8. N 口径裁决（2026-11-15 人类；append-only）

> 本节为人类原文语义的逐条登记；4_freeze.json 已升 **r2**（原 r1 备份 = 4_freeze_r1_backup.json，**旧文件不删**）。

| # | 裁决 | 落账 |
|---|---|---|
| 1 | **解锁，不设任何硬上限**：MAX_SUBTREE_NODES=64 **不得继续作为产品语义硬上限**；它是 F19 R4b 的 BFS 采集防御界（来源：原常量符号 DEFAULT_SUBTREE_COLLECT_LIMIT（行号会漂移，以符号为准）；变更档 20261006_模块0_F19R4嵌套呈现三缺口.md R4b-1；2026-10-21 GN-004 已指出「真实路径永远到不了 160」） | 代码：DEFAULT_SUBTREE_COLLECT_LIMIT=256（可配置）+ MAX_SUBTREE_NODES 标 @deprecated 且不再是截断依据 |
| 2 | **本阶段实验/验收基线最高 160**：N 档 = 10/20/50/100/160；每档 **21** 样本；**N=200 不做** | 4_freeze.json r2：
_levels / samples_per_level / out_of_scope:[200] |
| 3 | **160 = 产品级阈值设计语义，不是硬上限**：N≤160 时强制 GPU/WebGL 等架构改造收益极其有限；N>160 才可能有明确意义；人类认知带宽下 N>160 更需折叠收纳；160 用于防止无界过度工程与作为基线压测阈值 | path_policy.iso_max_nodes=160 + 
ote（baseline 切换阈值，非产品上限） |
| 4 | **FPS 口径**：60fps = 流畅目标（p95 frame_time ≤16.7ms）；30fps = 不可接受底线（p99 ≤33.3ms + long task/jank）；**不锁 60、不惩罚 >60**；裸 FPS 只作诊断 / ps/refresh | 4_freeze.json r2.slo_fps_semantics |

### 8.1 重写前后对照（V4）

| 项 | r1（旧） | r2（人类裁决后） |
|---|---|---|
| N 档 | 10/20/50/100/160/200 | **10/20/50/100/160**；200 = out_of_scope |
| SLO FPS | FPS p50/p95 阈值（隐含 60Hz） | **帧时间口径**：p95 ≤16.7ms（流畅）/ p99 ≤33.3ms（底线）；裸 FPS 仅诊断（ps/refresh）；不锁 60/不惩罚 >60 |
| 64 语义 | 产品内硬上限（采集界被当产品上限） | **不是产品上限**；采集界 = 可配置安全界（默认 256） |
| 160 语义 | iso 边界（易被读作上限） | **baseline / 压测阈值**；非产品上限；>160 留未来迭代 |
| 路径策略 | iso ≤160，>160 fallback | 同（path_policy），**注明 160 为 baseline 阈值** |

- **不锁 60**：>60fps 不惩罚；p95 frame_time ≤16.7ms 是流畅目标，p99 ≤33.3ms 是不可接受底线。
- 提交预算 P0–P3（16/8/16/16）**保持**。

## 9. r2 清理（A 修；2026-11-15，独立复核后）

> 触发：独立复核判「部分采信」——r2 仍有 r1 残片（decision_scope 含 200、slo[] 含 200 行与旧 FPS 阈值、frozen_at 仍旧时间）。
> 备份：v4_freeze_r2_pre_cleanup.json（清理前 r2 原文保留）。

| # | 项 | before（r2 残片） | after（清理后 r2） |
|---|---|---|---|
| A1 | decision_scope | 含 n-levels-10-20-50-100-160-200 | n-levels-10-20-50-100-160 + **新增 out-of-scope-200** |
| A2 | slo[] | 含 n:"200" 行；每行 fps_p50/fps_p95 阈值 | **删除 200 行**；每行改 frame_time_p95_ms_max=16.7、frame_time_p99_ms_max=33.3；旧 FPS 字段降为 fps_*_legacy {status: deprecated_diagnostic_only}（不参与判定）；slo_judgement 保持 pending-until-measured |
| A3 | frozen_at | 2026-11-15T09:10:52Z（r1 时间） | frozen_at = r2_frozen_at（新时间）；新增 r1_frozen_at=2026-11-15T09:10:52Z；revision=r2 / supersedes=r1 保持 |
| A4 | v4_record.md §1/§4 | 含旧 N/SLO 口径，易被读作现行 | §1/§4 顶部加「**历史（r1）**」标注，**现行以 §8/§8.1 与 v4_freeze.json r2 为准**；补本节「r2 清理」小节 |

**现行口径（r2）**：N=10/20/50/100/160；每档 21 样本；200=out_of_scope；FPS 用帧时间（60fps 流畅目标 / 30fps 底线，不锁 60、不惩罚 >60，裸 FPS 仅诊断）。
