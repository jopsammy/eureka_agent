# GL-PRE 组级契约（CUI 鲁棒性前置批）

- 日期：2026-11-13
- 角色：GL-PRE（前置批组级 lead；中层语义层，不代替叶做深度攻坚）
- 性质：**只做组级契约 / 调度 / 整合 / 验收 / 残差**；不自行宣称整体闭合；最终验收归 GN-004 / 人类
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md,lifecycle-plan.md}`；`test_reports/f37/drift/anchor-discovery/{lifecycle, gap}/**`
- 授权：人类已批准生命周期方案为基线；本批只修 3 个产品 FAIL + `reader_not_ready`，补四锚，过 GN-004；**通过后才启动 Homura's Gun 正式落地**
- 基线冻结：生命周期方案 = `lifecycle-plan.md`（8 态 / 40 合法迁移 / 16 非法 / 10 类场景 / D1–D8 / §15 Q1–Q16）
- 铁律：本批**不启动 Homura's Gun 落地**；不跑 dev/live；不重启共享核/桥；不 pip 安装；无窗；代码级时间墙

---

## 【强制召回块 · 逐字向下传递】

> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

---

## 0. 组级交付物与消费者

| 交付物 | 路径 | 生产者 | 消费者 | 验收 |
|---|---|---|---|---|
| 4 项修复 + G-2/G-6 补修 | `modules/模块14_崔判官系统/cui/**`（最小文件） | 修复叶（general） | f38 / f37 后续 | 6 案红先证 + 恢复证据 + 器械自检；f38 回归通过 |
| 修复证据 | `test_reports/f37/drift/anchor-discovery/prebatch/evidence/**` | 修复叶 | 独立核验叶 / GN-004 / 人类 | 每案 ≥1 红先证（RED AssertionError + GREEN 通过）+ 恢复 + 器械自检；经 F40 唯一入口 |
| f37 四锚 + note | `.trae/specs/f37-anchor-discovery/{spec.md,topology.md,tasks.md,checklist.md,note.md}` | 四锚叶（general） | 后续落地批 / GN-004 / 人类 | 吸收 3 FAIL/not_ready、gap-plan、lifecycle-plan 8 态/场景、16 项裁决推荐、验收/回退；三段交接完整 |
| 变更档 | `.trae/documents/20261113_模块14_CUI鲁棒性前置批.md` | GL-PRE（组级）+ 修复叶回填结果 | rules-6 / GN-004 | 元数据 + 四章 + 结果；命名合规 |
| 独立核验 | `test_reports/f37/drift/anchor-discovery/prebatch/verify/**` | 独立核验叶（general，popper-sword-coding） | GL-PRE / GN-004 | 不采信实现叶自述；独立复跑 + 代码事实核对；四值结论 |
| GN-004 结论 | 本文件 §6 台账 + 会话返回 | GN-004（`subagent_type='GN-004'`） | GL-PRE / 人类 | 通过 / 警示放行且已处理 / 阻断（修到通过） |

---

## 1. 冻结基线（所有叶必须引用，不得自行改口径）

### 1.1 四项修复的契约（本批最高优先）

| ID | 注入 | 必须观测到 | 禁止 |
|---|---|---|---|
| **PRE-F1 root_mismatch** | ROOT 指针 32B 翻转 1B 后重开 | 检测 → 显式错误（CUI-E-213/201/304/506）或 `state != ready`；不得 `ready/verify ok` | 静默 ready；把超时/异常当空 |
| **PRE-F2 cas_missing** | 删除 entry 的 `object_oid` blob | `runtime.verify()` 显式 `ok=False`（内容可达性纳入 verify）；恢复 blob 后复原 | 只比工作区 hash、不查 CAS |
| **PRE-F3 checkpoint_bad** | registry 最新 root 改为 ghost；registry 删除 | ghost → 显式非 ready / 错误；registry 删除 → 回退 journal head（root/seq 一致）或显式 UNKNOWN；不得 seq=0 重来 | 静默 ready；seq 回退 |
| **PRE-F4 reader_not_ready** | partial checkpoint + 半片 fixture（本批以 `coverage=partial` 表达；per-shard manifest 归 WP-06） | 读侧可区分：`not_ready=True`（partial/undecidable）vs `False`（complete）；受 guard 的 `read_entries()` 未就绪拒读；未就绪不得等价完整 | 半片当完整；只有 coverage 元数据无读侧语义 |

### 1.2 修改纪律

1. 最小改动：只改 4 项所需的最小文件；不重构、不改公共契约、不改 f38 契约语义。
2. fail-closed：一切不可判定/损坏路径必须显式状态或 typed error，不得静默。
3. 不降低既有正常路径：正常 attach / checkpoint / verify / rollback / f38 测试必须保持通过。
4. 若必须改 f38 契约：先登记并走对应流程（s0601），**不得静默改语义**；本批默认不改契约。
5. 代码级时间墙：单案 ≤120s、整轮 ≤300s、单步 ≤30s、stall ≤30s、RSS<1GB、avail≥6144MB、finally 清理自有 PID/临时目录。
6. 一切正式测试/取证经 `test_reports/_harness/test_entry_adapter.py` 唯一入口；无窗。

---

## 2. 拓扑与写面（本批）

```
GL-PRE（组级 lead：契约 / 调度 / 整合 / 验收 / 残差）
├─ [并行] 修复叶 FIX（general）
│   ├─ 4 项产品修复（modules/模块14_崔判官系统/cui/** 最小文件）
│   ├─ prebatch/evidence/** 新红先证探针 + F40 执行
│   └─ f38 定向回归（pytest 子集）
├─ [并行] 四锚叶 SPEC（general）
│   └─ .trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}
├─ [收口后] 独立核验叶 VERIFY（general，popper-sword-coding；只读代码 + 独立复跑）
│   └─ prebatch/verify/**
└─ [最后] GN-004（subagent_type='GN-004'；审四锚 + 修复证据，完整读取）
```

**写面隔离（硬）**：

| 角色 | 允许写 | 禁写 |
|---|---|---|
| GL-PRE | `prebatch/**`（契约/整合）、`.trae/documents/20261113_模块14_CUI鲁棒性前置批.md` | 产品代码；四锚正文（由 SPEC 叶写，GL-PRE 只做收口校对） |
| FIX 叶 | `modules/模块14_崔判官系统/cui/**`（仅 4 项所需最小文件）、`prebatch/evidence/**`、变更档「实施结果」区段 | `public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**` |
| SPEC 叶 | `.trae/specs/f37-anchor-discovery/**` | 产品代码、`prebatch/**`、`public/**`、`.eureka/**`、`.anchors/**`、`f37-homura-s-gun/**`、`f37-drift-repair/**`、`f38-cui-panguan-system/**` |
| VERIFY 叶 | `prebatch/verify/**` | 产品代码、四锚、`prebatch/evidence/**`（只读） |
| GN-004 | 无（只读审查，结论回传） | 一切写面 |

**全批禁写**：`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/f37-homura-s-gun/**`、`.trae/specs/f37-drift-repair/**`、`.trae/specs/f38-cui-panguan-system/**`（只读）。

**跨写面冲突裁决**：FIX 与 SPEC 写面不相交，可并行；VERIFY 在 FIX + SPEC 收口后启动；GN-004 最后。

---

## 3. 串并行与调度

| 波次 | 节点 | 并行 | 依赖 | 说明 |
|---|---|---|---|---|
| P0 | 变更档（GL-PRE） | — | 人类授权 | rules-6：先写文档再改代码 |
| P1 | FIX 叶 ∥ SPEC 叶 | 是 | P0 / 基线 | 写面不相交 |
| P2 | GL-PRE 整合 + 四锚校对 | — | P1 | 收口包：修复摘要 + 证据索引 + 四锚状态 |
| P3 | VERIFY 叶 | — | P2 | 独立核验（不采信自述） |
| P4 | GN-004 | — | P3 | 审四锚 + 修复证据；阻断则修到通过/警示放行 |
| P5 | GL-PRE 返回人类 | — | P4 | 8 项返回；G2=N/A（禁写 current-note） |

**失败回退**：FIX 叶失败 → 按其契约回退到最近稳定点（不改代码或回滚该最小改动），保留 partial 证据并上报；SPEC 叶失败 → 用现有 spec + lifecycle-plan 重新派叶；VERIFY 报红 → FIX 叶按同一 `task_id` 续接修复后复审；GN-004 阻断 → 修到通过。

---

## 4. 组级验收（收口前逐项）

- [ ] 4 项修复均有：代码最小改动 + ≥1 红先证（RED AssertionError + GREEN 通过）+ 恢复证据 + 器械自检；
- [ ] G-2（registry+journal 双丢且 ROOT 仍在）必须显式 UNKNOWN/非 ready，不得 seq=0 静默 ready；
- [ ] PRE-F4 的 `not_ready` 为读侧契约（`readiness()` / `read_guard()` / `read_entries()`）；per-shard manifest 归后续 WP-06，不在本批冒充已实现；
- [ ] 4 项修复均经 F40 唯一入口执行，证据九件套齐全、无窗、无 orphan、墙内；
- [ ] f38 定向回归通过；无既有正常路径回退（正常 attach/checkpoint/verify/rollback）；
- [ ] 四锚 + note 齐备（spec/topology/tasks/checklist/note），吸收本批四项 + gap-plan + lifecycle-plan 8 态/场景 + 16 项裁决推荐 + 验收/回退；
- [ ] 变更档符合 rules-6（命名 / 元数据 / 四章 / 结果）；
- [ ] 独立核验叶结论独立给出（代码事实 + 复跑，不采信实现叶自述）；
- [ ] GN-004 结论 = 通过 / 警示放行且已处理；`task_id` 逐字回填 §6；
- [ ] 未闭合项/风险显式登记，不以 BLOCKED/UNDECIDABLE 冒充绿；
- [ ] 是否可启动 Homura's Gun 落地：是/否 + 理由。

---

## 5. 风险与回退

| 风险 | 缓解 | 回退 |
|---|---|---|
| 改坏既有正常路径 | 最小改动 + f38 定向回归 + 只加校验不删路径 | 回滚该最小改动，保留证据 |
| 红先证恒真/器械假绿 | 两跑制：RED 断言「坏态」必须 AssertionError，GREEN 断言「好态」通过；器械自检（动作发生/命中数>0） | 标 UNDECIDABLE，不报绿 |
| ROOT 校验与 f38 fake storage 冲突 | 仅当记录含 digest 且 ROOT 存在时校验；无 digest 的测试替身不触发 | 降级为只校验长度并登记 |
| CAS 可达性使 verify 变慢 | 仅对 verify 目标条目 stat/get；不引入热路径；必要时按路径范围 | 保持 ok 但标注成本，另立性能批 |
| registry 删除回退 journal 误用 | 只采信 `checkpoint_root/checkpoint_seq`；无则显式 UNKNOWN | 不回退，报显式状态 |
| **G-7（GN-004 F-1）**：registry 缺失 + ROOT 被篡改（32B）时，journal 重建 head 后仍 ready，ROOT 不参与判定 | 已登记为残留；journal 帧尚无 `checkpoint_digest`，交叉校验归 WP-08（新增字段 + 探针 + C-AD-18） | 未注入验证，不判产品红；WP-08 前不得宣称该双故障组合 fail-closed |
| **F-2**：`cui/compat.py` 的 `verify()` 不消费 `missing_content`（仓内无生产消费者） | 归 WP-08（或显式接受「无生产消费者」）；不得写成已闭合 | 若后续出现 compat 消费者，先接 `missing_content` 再启用 |
| 四锚与实现漂移 | SPEC 叶以生命周期方案为基线；GL-PRE 收口校对 + GN-004 审查 | 按 rules-5 更新锚点并留痕 |

---

## 6. task_id 台账（GL-PRE 逐字回填）

| 节点 | subagent_type | task_id（逐字） | 状态 | 第二落点 |
|---|---|---|---|---|
| FIX 叶 | general | `ses_e2cd68008ffe3Bx7BfYmfwpiaV` | 已完成（6 案 PASS + f38 103 passed） | 本文件 + `prebatch/evidence/**` |
| SPEC 叶 | general | `ses_e2cd63ef0ffe0o7cgrbLf44t1Y` | 已完成（四锚 + note；G-6 最终状态待本轮同步） | 本文件 + `.trae/specs/f37-anchor-discovery/note.md` |
| VERIFY 叶 | general | `ses_e2cbff84fffeMT7azAUURv3vlM` | 已完成（独立复跑 6 案 + G-2/G-6 消融 + f38） | 本文件 + `prebatch/verify/**` |
| GN-004 | GN-004 | `ses_e2c9a4449ffegg1YHmr1rftYJ8` | **通过（第三轮 PASS）**：HARD=0 / SOFT_BLOCK=0；F-12..F-15 已处置 | 本文件 + 人类返回 |

> 父子关系：以上均由 GL-PRE（集群根代理）拉起；若叶内再嵌套，则链式登记其自报 `task_id`。

---

## 7. 写面自证（GL-PRE）

- 已写：`test_reports/f37/drift/anchor-discovery/prebatch/GL_PRE_GROUP_CONTRACT.md`；`.trae/documents/20261113_模块14_CUI鲁棒性前置批.md`
- 未写：`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、产品代码、四锚正文、`f37-homura-s-gun/**`、`f37-drift-repair/**`、`f38-cui-panguan-system/**`
- 未执行：未跑 dev/live；未重启共享核/桥；未 pip 安装；未弹窗
