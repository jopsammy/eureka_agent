# S5 残余支线现状审计 · 串并行派活矩阵（2026-11-12）

> **性质**：只读 / 静态现状审计 + 派活矩阵。**不含任何闭合声明**。三值以各支线四锚 / note 原文为准。
> **机器可读同源**：`matrix.json`（本目录）。
> **审计 wall**：起始未打点（器械缺口 D-T2）→ **wall 未测量**，不宣称 ≤300s。仅写盘阶段可证。
> **task_id**：本节点 `task_id` 由拉起方从 task 工具结果逐字捕获回填；本文件不编造。

---

## 〇、环境快照（决定性约束）

| 项 | 实测 |
|---|---|
| 核 4096 | **LISTEN** pid=29028 `opencode`（他方 owner） |
| 4097 | FREE |
| 桥 8770 | **FREE = DOWN** |
| Cherry 23333 | LISTEN pid=32184 |
| vite 5173 | FREE |
| avail | **8514 MB**（total 28357） |
| 硬门 / 软目标 | 6144 / 8192 MB |
| 单 dev 实例 | ≈2600MB，启动峰值 ≈2900MB |

**结论**：起 1 套 dev 后 avail ≈ 5.6–5.9GB → **破 6144 硬门**；且桥 8770 DOWN。⇒ **当前所有 live 面一律 `BLOCKED`**（资源 + 共享面），静态面不受限。

---

## 一、逐项矩阵

> 状态列：`未闭合` / `当前不可判定` / `已闭合`（本审计无新闭合项）。

### 1. f24-B07b — 通道 B 覆盖扩张
| 项 | 内容 |
|---|---|
| 状态 | **未闭合**（残余挂账） |
| 事实 | 设计面 136/136；执行面 28/136 无红；108 条 = 102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path；B-07b 独立批、不阻塞 R-05 |
| 机器 / 人类 | 部分 / 无（T-2 已裁）；restricted 5 条改判需人类 |
| 依赖 | dev offset + 核 4096 + 桥（部分案）；资源当前 BLOCKED |
| owner | 叶（f24 group lead 下） |
| 宽度 | 静态 4 / live 1（片 ≤5min） |
| 串行 | 静态三值登记 → 环境解阻 → live 分组串行 → 汇总红先证 |
| 停手 | avail<6144 / 桥 DOWN 且需桥 / 单案>120s / 整片>300s / preflight 任一不满足 |
| 证据 | `.trae/specs/f24-dual-channel-suite/{note,spec,tasks,checklist}.md`；`test_reports/f24/channelB/**` |

### 2. f24-B03-D10 — 补发（委派组，e28）
| 项 | 内容 |
|---|---|
| 状态 | **未闭合**（待执行） |
| 事实 | `close_gap_ledger §2.3`：B03-D10 待执行（类 a，复用 e28）；同组 D02–D09/D11 同待 |
| 机器 / 人类 | 是 / 无 |
| 依赖 | 同 B-07b 实例 |
| owner | 叶（并入 B-07b 组片） |
| 宽度 | 1 |
| 停手 | 同 B-07b；e28 前置探针缺失 → 判 D-T2 器械缺陷，不改判产品红/绿 |

### 3. f24-P5 R3 / R5 / R9
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | R3 `closure_status` 双语义（彻底分离须 schema/s0601）；R5 效果结算只看文件存在+MD5（`u0:806-835`）；R9 拒绝理由丢失（`u0:813-814`）；EC-7 ③④ 待人类裁 |
| 机器 / 人类 | R5/R9 是；R3 部分 → 人类（schema） |
| 依赖 | 无共享栈（单测级） |
| owner | 叶（R5/R9）；R3 = 主线程经 s0601 → Geass |
| 宽度 | **3**（互不冲突） |
| 停手 | 涉 `public/**` → s0601；改 tool.failed 语义须 GN-004 复核；判据改动须重新红先证 |

### 4. f36 — final / GN-004 / 形式 ack
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | W7 未闭合（P0-1 四锚状态行 + current-note 七字段④ 未做，属主线程写面）；W6 未闭合（live 当前不可判定，窗口未开）；C-f36-1 未闭合（人类 A/B/C/D 待裁）；D5 第二段授权未获；P-1 B7 稳定门 0/5、CPU 峰值 43.7%>30%；内核独立仅到 L1+L2+L3，L4 未达成 |
| 机器 / 人类 | 极小（P0-1）/ **是（几乎全门）** |
| 依赖 | **共享核 4096 停机窗口（4 次停机）+ 协同 ack**；offset 24/26；当前 avail 开窗即破门 |
| owner | 主线程（P0-1 + 呈裁）；W6 执行 = 中层 |
| 宽度 | 1 |
| 串行 | P0-1 → 呈裁 H1–H4 → 开窗（先写 `pre/window.md`）→ 执行 R0→R0b→R1→R4→R5→R6→R2→R3→R7→R8 → GN-004 T3 |
| 停手 | 无 D5/P-1 豁免不得开窗；核重启未取 ack 不得动；lease 失败按申请单 §5 复原 |
| 证据 | `f36/note.md §⑤/§⑩`；`ledger/s_b4_w7_package.md`；`test_reports/f36/w1/WINDOW_REQUEST.md` |

### 5. f38 — fixtures / live / V1
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | registry 84；fixture-ready **26**（O-1 14 / O-2 11 / O-2b 1 / O-3 0）；PASS 25 / FAIL 1 / UNDECIDABLE 58 / BLOCKED 0；RT-H0-04 仍真实 FAIL 未改判；live 注入执行器未接线；550k 未授权；V1 待人类 |
| 机器 / 人类 | fixtures **是（纯静态）** / V1 + 550k **是** |
| 依赖 | fixtures 无栈；live 需 dev |
| owner | 叶（fixtures，可立即 4 并行）；中层（live + V1 呈裁） |
| 宽度 | **4**（写面 `evidence/oracle/<case>/` 隔离） |
| 停手 | 不得把 probe 写成 fixture；UNDECIDABLE 只写 `_probes/`；不得为涨 PASS 改判 RT-H0-04 |
| 证据 | `f38/note.md`（W2-D7 段）；`ledger/w2d7_oracle_fixture4.md`；`test_reports/f38/w2d7_fixture4_20261108_a/summary.json` |

### 6. f29 — WP8（命名打通）
| 项 | 内容 |
|---|---|
| 状态 | **未闭合**（执行 BLOCKED） |
| 事实 | 静态设计已完成（`title_chain_manifest.json` + `check_wp8_static.py`）；**未发现必须改核的区段 → 存在零核改动路径 F-WP8-1（未裁）**；阻塞 = V2 留痕 / WP0 核查表 / TK-10 核令牌 / TK-3 U0 title 区段 / cherry D 组写权；命名链不在 §4.1.1 `.eureka` 写面 |
| 机器 / 人类 | 分叉材料 是 / **V2 + F-WP8-1 + F-WP8-4 + WP9 接线点 = 是** |
| 依赖 | cherry dev + 核（title 区段）；核装置错峰；单实例破门风险 |
| owner | 中层（f29 分支 N）；材料 = 叶；授权 = 主线程 |
| 宽度 | 1（当前全阻塞）→ 解阻后 2 |
| 串行 | 人类裁 → cherry `useTopic.ts`+`sessionNaming.ts`+U0 title → 通道 A → 通道 B（三轨迹 + 索引回填）→ FC8/CP2 |
| 停手 | 无 V2 不得触核；核令牌被持 → 排队；写面越界 → 停；通道 B 未跑不得宣称 FC8 闭合 |

### 7. URSL — 静态 / live
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | P0 规划面 = 完成候选；U1 = 候选；U2–U12 未闭合；P1–P5 未开始；GN-004 T1 = R1–R16 阻断 / R17 警示放行；P2a-1 实现+叶自测 = 已闭合（叶范围）；V-URSL-1 待呈递、H-1~H-6 待裁；F38 双腿接线完成、真实 F28 session executor/传输宿主/统一 receipt store 未接 |
| 机器 / 人类 | 静态 是 / V-URSL-1 + H-1~H-6 = 是 |
| 依赖 | live 需 dev + F38 runtime；静态零碰共享核/桥 |
| owner | 中层（URSL owner）；静态片 = 叶 |
| 宽度 | 2（静态 P3 ∥ P4）/ live 1 |
| 停手 | 契约变更 → s0601；F28/F38 锚点只读；不得把 OUT_OF_SCOPE 混入 partial |

### 8. X-M4 — 真实跨线
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | skill 双侧同文 + 60/60 召回 + GN-004 警示放行；**B2-05 验收第 3 项（一次真实跨线实践，与 RT-01 共用）未执行**；60 组只测召回，不证明执行一般性 |
| 机器 / 人类 | **否**（本质跨线协同 episode）/ **是**（协同通告 + 对方 ack + 人类裁决点） |
| 依赖 | 跨支线共享面；多实例（当前 avail 不支持 ≥2 实例） |
| owner | 中层（GL-M4：父中层主持 → 权威代表 → 石心十人召回 → 共识 → 独立修复拓扑 → 复测） |
| 宽度 | 1（协商串行；修复拓扑另立并行） |
| 停手 | 对方未 ack / 无显式共识 → 不得推进（沉默≠同意）；需人类裁 → 返闸门包 |

### 9. F35 — 听感 / UI
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | V4 已批准全冻结；代码级接线完成（catalog 22 全指 V4、question_asked、settings v2+212、root_pacing 三段）；F40 桥/guard/vitest 33/33 PASS；**W4-P4-T 双通道（A1–A10 + B1–B11）未开始**；live/发音/W9 未执行；typecheck BLOCKED(resource)；**F34-E guard 未运行 → root_pacing 生产者缺位**；V4 运行态 UI 未起 |
| 机器 / 人类 | 是 / 听感 = **是** |
| 依赖 | dev + F34-E guard + 核；typecheck 1536 档 |
| owner | 中层（W4-P4-T）；听感 = 人类 |
| 宽度 | 1（实例 + guard 单份；typecheck 后串） |
| 串行 | 拉起 guard → dev + V4 UI → 通道 A → 通道 B（真实起搏+发音）→ typecheck → 人类听感 → GN-004 |
| 停手 | guard 未起 → BLOCKED（不得把"无音"写成产品红）；RSS>1GB / avail<6144 → 停 |

### 10. f27 — CP-V-Value
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | CP1 缺 WP-D 真实终止 live + GN-004 T2；CP2 缺开树/点进/呼吸 live + GN-004 T2；R4/R5 V10.3 视觉基线未纳入；16 条行级漂移 + 9 条 ERRATA（E-01~E-09）已备但 **owner 未追加**；public 契约已 2.0.0 而 f27 四锚仍 1.2.0；B7 严格共享 8770 = 3/5，B7-3/4 当前不可判定（私面 5/5 不可替代共享） |
| 机器 / 人类 | ERRATA 追加 + CP1/CP2 通道 A 是 / **B7 A/B/C、CP-V-Value、CP4 等效性 = 是** |
| 依赖 | **共享桥 8770（DOWN）** + dev + 核 |
| owner | 中层（f27 owner / W1-β）；呈裁 = 主线程 |
| 宽度 | 2（静态 ERRATA ∥ 通道 A 复核）/ live 1 |
| 停手 | 桥 DOWN 或无单窗 ack → B7 严格判 BLOCKED，不得私面冒充共享；不得以本批 40/40 当 R4 基线；CP5/CP6 不得宣称闭合 |

### 11. f31 — CP6 残余 59
| 项 | 内容 |
|---|---|
| 状态 | **未闭合** |
| 事实 | 剩余 59 = 54 核侧 + 5 渲染侧；真问题 1（B-091）/ 历史残留 56 / 重复过期 2 / 需架构裁决 0；**可就地机械修复 = 0**（核侧触 `opencode/**`；B-082/086/089/098 触 G-f31-1+未列写面+跨支线；B-091 触 `run()` L950 永久红线）；SD-2 待裁；F40 静态 GREEN 6/6 / RED 4/4 |
| 机器 / 人类 | 极小（静态复核）/ **是（SD-2）** |
| 依赖 | 无栈 |
| owner | 中层（f31 owner）；呈裁 = 主线程 |
| 宽度 | 1 |
| 停手 | 触 `run()` → 永久禁；未列名 cherry / `opencode/**` → 无授权停；不得宣称 CP6/P1 67 闭合 |

### 12. f39 — T10 main runId parity
| 项 | 内容 |
|---|---|
| 状态 | **main runId parity 子项 = PASS；T10 整条 = 当前不可判定** |
| 事实 | `adapter_t10_parity_r1` 29.379s，**4 samples exact**，`mismatches=[]`，值 `run:session_1793978118441_d9mfzv4eu:1794000867528:2`，红先证 non-tautological；run-state/重激活子项 PASS；**旧 record 查询 = 当前不可判定**（`terminalRecordStore` 在 cherry/src 与 modules/ 均 0，属 WP8-R/W5-R）；重采样仅 1 sample → D-T4 UNDECIDABLE（非产品红） |
| 机器 / 人类 | 是 / **JOINT-F34 + AUTH-CH + [V] = 是** |
| 依赖 | dev offset 45 + 核（重采样） |
| owner | 叶（WP8-R/W5-R 实现）；令牌 = 主线程 + f34 owner 联合 |
| 宽度 | 1 |
| 串行 | 取 JOINT-F34/AUTH-CH → 落 `terminalRecordStore`（(sessionId,runId)、get/list/getByFrameId、retention 256 + history 8）→ 旧 record 断言 → 稳定采样（≥4、B run ≥15s、全适配器）→ T10 整条 |
| 停手 | 无 JOINT-F34 不得改 `EurekaAgentService.ts` f34 交错段；仍 1 sample → UNDECIDABLE 不得回写 PASS；直跑探针禁止（卡死前科） |

### 13. F701 — 条件项（仅登记，不重复支线）
| 项 | 内容 |
|---|---|
| 状态 | **当前不可判定**（条件未满足） |
| 事实 | V6 有条件批准；条件 = ① V2 5 件 public 落盘（均 `awaiting_human`、G-6 未提交、治理服务不可达）② 完整 renderer typecheck（1024/1536 均 BLOCKED(resource)）③ 真实 Electron/Cherry 运行期（人类活测）；F34 保持冻结 |
| owner | 主线程（呈裁/落盘协调） |
| 宽度 | 1 |
| 停手 | 治理不可达 → BLOCKED，不得绕写 public/；typecheck 越 1536 → BLOCKED；Electron 不得机判代替人类 |

---

## 二、最优先 5 项

1. **ENV-UNBLOCK（桥 8770 恢复 + 内存腾挪/错峰 + 共享核窗口排期）** —— 主线程 + 跨线协同；**非人类门但需 ack**。不做这个，f24/f39/f27/F35/URSL 的 live 全部空转。
2. **f36 人类门打包**（C-f36-1 A/B/C/D + D5 第二段 + P-1 豁免 + 窗口 ack）—— 主线程呈裁；P0-1 可先落。
3. **f29 WP8**（V2 + F-WP8-1 一次裁决解锁整链，并连带 WP4/WP6 授权面）。
4. **f38 fixtures 扩张**（26/84，纯静态、现在就能推进）。
5. **f24 B-07b 静态切片**（108 条三值登记，不占栈）。

## 三、可立即并行项（无栈、无人类门）

| 项 | 宽度 | 写面隔离 |
|---|---|---|
| f38 fixtures 扩张 | 4 | `evidence/oracle/<case>/` |
| f24 B-07b 静态三值 + 分片清单 | 1 | `test_reports/f24/**` |
| f31 残余 59 静态复核/台账复算 | 1 | `test_reports/f31/f31rem/**` |
| f39 WP8-R/W5-R 设计材料（实现待令） | 1 | `ledger/**` |
| f36 P0-1（current-note 七字段④ + 四锚状态行） | 1（主线程） | `current-note.md`（主线程专属） |
| URSL P3–P5 静态设计（语义边界先行） | 2 | `test_reports/` + 支线目录 |

> **合计可并行宽度 = 4**（受"静态写面互斥 + 主线程注意力"约束，不是资源约束）。

## 四、需人类项（清单）

f36 四门 · f29 V2/F-WP8-1/F-WP8-4/WP9 接线点 · f38 V1 + 550k · URSL V-URSL-1 + H-1~H-6 · X-M4 真实跨线 episode（含对方 ack）· F35 听感 · f27 B7 A/B/C + CP-V-Value + CP4 等效性 · f31 SD-2 · f39 JOINT-F34/AUTH-CH/[V] · f24 P5 EC-7 ③④ 与 R3 是否 s0601 · F701 V2 落盘 + Electron 活测。

## 五、需共享面的项

| 项 | 共享面 |
|---|---|
| f24 B-07b / B03-D10 | dev offset + 核 4096 + 桥 8770（部分案） |
| f39 T10 重采样 | dev offset 45 + 核 |
| f27 CP live / B7 严格 | dev + 核 + **桥 8770 单窗口** |
| F35 W4-P4-T | dev + F34-E guard + 核（root_pacing） |
| URSL live | dev + F38 session executor + 传输宿主 |
| f36 W6 | **共享核 4096 停机窗口（4 次）** + 协同 ack（桥 0 次） |
| X-M4 | 跨支线共享面（任一交叠） |
| F701 typecheck | 1536 资源档（争 avail，非共享栈） |

## 六、全局串行骨架

```
S0 静态并行（宽度 4，无栈）
S1 人类门批次（主线程统一呈裁，可批量打包）
S2 环境解阻（桥恢复 + 内存腾挪 + 共享核窗口排期；跨线协同）
S3 live 串行（单实例、≤5min/片）：f24(B-07b+D10) → f39 T10 重采样 → f27 CP live → F35 双通道 → URSL live
S4 收口：GN-004 复审 + 人类 [V] + G2（主线程）
```

## 七、全局停手条件

- `avail < 6144MB` 或预测破门 → 不得 spawn 新实例 / 叠加负载。
- 共享核 / 桥重启或替换未走 `cross-branch-coordination`（未取 ack）→ 停手。
- 任何测试 / 探针绕过 `test_entry_adapter`、或超 300s 未获该轮授权 → **第一等工程事故**，停手上报。
- `public/**` 需变 → s0601，禁止直写。
- **不得以"接受 / 知悉"替代"闭合"；不得以 private / SI 结果冒充共享面验收。**

---

## 八、审计声明

- 本次为**只读 / 静态**：未跑 live、未起 dev、未碰共享核 4096 / 桥 8770 / 人类 Cherry、未改产品代码或 `public/**`。
- 唯一写入 = 本目录 `matrix.json` + `MATRIX.md`。
- **不宣称任何支线闭合**；本矩阵只描述现状与可派活结构。
- **wall 未测量**（起始未打点，D-T2 器械缺口）——不宣称满足 ≤300s。
