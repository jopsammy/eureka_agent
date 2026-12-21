---
task: r16_5-termination-causal-gate
type: topology（结构面：工作图/点级矩阵/冲突图/独立集/委派/调度/回退）
created: "2026-11-19"
---

# R16.5 · topology

## 1. 工作图

```
N0 四锚 + 组级契约（group lead，自持）
      │
      ├── N1 共享基础设施：启动共享核 23336 / 桥 8770；owner 记录；offset 领用登记（lead 自持，单动作）
      ├── N2 器械改造叶：C3 三度量 + commit seq/longtask/layout_hash/label_count/notify 计数 + C4 replay + 红先证 + selftest
      │       写面：test_reports/r16_5/_harness/**（可写）
      ├── N3 臂可行性叶：C1/C2 只读勘察「是否可仅用已有 test-only 钩子/已授权区段实现」；需未授权产品代码 ⇒ 判 UNDECIDABLE 并回闸门包
      │       写面：只读优先；module12/已授权 cherry 区段 default-OFF 开关（逐文件登记）
      │
      ▼（N1 完成 + N2 redfirst/selftest 绿 → 采样门）
N4 采样叶（单实例串行，不可并行）：
      C0 clean 21（交错）→ C1 clean 21（若可用）→ C2 clean 21（若可用）→ storm C0 21 → storm 最终候选 21 → C4 n=9
      写面：test_reports/r16_5/arms/**、runs/**
      │
      ▼
N5 分析/交付叶：BASELINE.csv/.md、CAUSAL.md、GATE.json、REPORT.md/.html、实施记录（.trae/documents）
      │
      ▼
N6 GN-004 独立观察（不作闭合前提）
```

## 2. 点级矩阵

| 节点 | 角色 | 闭合判据 | 消费者 | 时间墙 | 失败回退 |
|---|---|---|---|---|---|
| N0 | 中层（不自闭合） | 四锚五件存在且与指导书一致；G1–G5 记录 | 全组 | — | 回指导书重读 |
| N1 | 中层 | 23336/8770 LISTEN + owner pid 记录；offset 登记行 | N4 | 单步 ≤30s，整段 ≤300s | 启动失败 = `BLOCKED`，不伪造 |
| N2 | 叶 | redfirst（RED=AssertionError + GREEN 通过）全绿；selftest 通过；三度量缺失必须 `null+null_reason`（禁 fail-open） | N4/N5 | 单案 ≤120s / 整批 ≤300s | 器械缺陷标 D-T1/T2，修器械重跑红先证 |
| N3 | 叶 | 结论三值：可实现（列文件）+ 不可实现（列禁写面 file:line）+ UNDECIDABLE | N4/N5 | ≤300s | 回闸门包 |
| N4 | 叶 | 每池 attempted/valid；交错 order_index；owner 不变；无 retry | N5 | 单案 ≤120s / 单批 ≤300s | `BLOCKED` 清场上报；不转写产品红/绿 |
| N5 | 叶 | CSV 逐样本 + 分布双峰 + 离群双报；GATE schema 合规；不变量逐项 | lead / 人类 | ≤300s/批 | 缺证据 → `UNDECIDABLE`，不得补造 |
| N6 | GN-004 | 只读观察，反馈非闸门 | lead | — | — |

## 3. 冲突图 / 写面隔离

| 写面 | 写者 | 冲突处理 |
|---|---|---|
| `test_reports/r16_5/_harness/**` | N2 | N4 只读；N4 不修改器械 |
| `test_reports/r16_5/arms/**`、`runs/**` | N4 | N5 只读；N2 不写 |
| `test_reports/r16_5/R16_5_*.{md,html,csv,json}` | N5 | lead 复核 |
| `modules/模块12_集群树可视化/src/**`、已授权 cherry 区段 | N3（default-OFF 开关） | **采样开始后冻结**；N4 期间不得改代码 |
| 共享核 23336 / 桥 8770 | N1（启动）/ 之后全员只读 | 采样期 owner 漂移 ⇒ `BLOCKED` |
| `public/**`、主进程、桥/核代码、`current-note.md` | **无人** | 禁写；需要 ⇒ 闸门包 |

## 4. 独立集与调度

- 第一波并行：**N1 ∥ N2 ∥ N3**（N1 端口/owner；N2 harness；N3 只读勘察 + 授权面开关；三者写面不相交）
- 第二波（串行）：**N4**（单重栈、单实例、同一 owner，禁止并行争用装置窗口）
- 第三波：**N5**（依赖 N4 产物）→ **N6**（独立观察）

> 采样不可并行：同栈 paired 要求同实例/同 owner；并行第二个 dev 会污染 avail/RSS 与 SSE 负载。

## 5. 回退点

| 检查点 | 回退 |
|---|---|
| N1 失败 | 回 N0；标 `BLOCKED(startup)`；不进入 N4 |
| N2 redfirst 红不成立 | 回 N2 修 oracle；不得绿 |
| N3 判需未授权写 | 该臂降级 `UNDECIDABLE`；GATE 记 human_decisions_required |
| N4 中途 BLOCKED | 保留已完成样本；清场；不 retry 同号 |
| 语义不变量失败 | `FAIL(semantic)` 停手，性能数字不算 |
| 单轮 >5min 未获批 | P0 违规：停手、保留 partial、上报 |

## 6. 组级契约（冻结）

- 交付：Q1 基线、Q2 因果、Q3 GATE、REPORT、arms 九件套、harness、实施记录。
- 消费者：人类（R17 决策）+ 后续 R17 线程。
- 验收：指导书 §11 验收清单逐项。
- 基线 v0：口径 = 指导书 §1；不变量集 = 指导书 §3.1-3。
- 成本/窗口：单实例，串行；每批 ≤300s。
