# f37 · B7 对账重构 · 证据面（checklist.md）

> **2026-10-30 升级**：本目录已冻结为 predecessor；活跃计划 = [f37-homura-s-gun](../f37-homura-s-gun/checklist.md)。本文件仅作历史基线，不再新增 W1–W7 工作。

> **状态：已批准基线 v1.2 + 实施进行中（2026-10-29 现状对齐）。** **四锚 v1.2 基线有效；W1–W6 代码/测试已落地、W7-02 SI 绿、W7-03 共享手动 tick 绿；W7 共享真实回合未跑、B7 未闭合。** 本文件是判据↔证据的双向覆盖表；**当前实际三值/证据 = §九**；上方用例表保留 v1.2 基线，不得再据其「未执行」判现状。
>
> **写前闸门（s0401，历史 v1.2 记录）**：目标 = `.trae/specs/f37-b7-reconcile-overhaul/checklist.md`（工程交接锚点）；动作 = 状态对齐编辑；场景 = 工程交接锚点；判定 = **ALLOWED**；历史三值 = 未闭合（v1.2 基线）；**当前三值见 §九**。本次不新建/不删除文件、不动 `public`。
>
> **依据**：`.trae/documents/20261028_模块0_B7裁决与f37基线.md`（Lead 收口档；Lead 同步产出）+ `.trae/documents/20261028_模块0_B7对账重构设计与裁决.md` + `spec.md` / `topology.md` / `tasks.md`。
>
> **锚位**：f37 四锚之「证据面」。定形 = `spec.md`；结构 = `topology.md`；执行 = `tasks.md`。
> **纪律**：每条判据至少一条证据；每个测试至少映射一个判据；**未映射测试不得合入**；红先证 + 器械自检全案强制。

---

## 〇、三段交接

### (1) 工程过程

1. 从 `spec.md §五` 的 C-f37-1~12 反推通道 A / 通道 B 用例。
2. 按「每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例」铺测试，不以数量凑数。
3. 为每案设计红先证（反事实断言必败）与器械自检（观测动作确实发生）；二者缺一，该案只能判「当前不可判定」。
4. 设计 GN-004 时点、人类门、证据路径、三值状态与双向覆盖矩阵。

### (2) 交接状态

- **实施进行中 / B7 未闭合**（2026-10-29）：W1–W6 代码/测试已落地；W7-02 SI 私面绿；W7-03 共享 8770 手动 tick 绿但**共享真实回合未跑**；W7-01/04/05（共享回滚）/06 未闭合。
- **当前阻塞/挂起**：CH-1 `f37-ch1-u1-pyi-1.1.0-20261029` 仍 `awaiting_human`（public 未改）；最终真实回合探针判据尚未改成 B7 trip/watermark；**人类已指令「不要继续」，最终真实回合未执行**。
- 下一接续点：**等待人类指令** → 先改探针判据 → 一次 120s 硬墙真实回合 → 失败即 interrupt/不可判定，不自动重试。
- G-SEM 已闭合（G1-C + G2-A），W4 唯一变体 = W4-CUT；CH-2 暂缓。若语义门/契约变化：更新 §一/§三/§四 对应用例，不删除已有用例。

### (3) 最终结果

- 通道 A 分组、通道 B 用例、GN-004 时点、人类门、证据路径、三值状态、双向覆盖。
- 无测试执行、无证据落盘、无闭合。

---

## 一、闭合判据 ↔ 证据（双向覆盖）

| 判据 | 内容 | 通道 A | 通道 B | 证据路径 | 承载 | 当前状态 |
|---|---|---|---|---|---|---|
| **C-f37-1** | 四锚 + 语义门方案经 GN-004 + 人类批准 | — | — | 本目录 + GN 记录 | 主线程 | **已闭合（人类批准；2026-10-28）**；人类批准记录 = 本文件 v1.2 + Lead 收口档 |
| **C-f37-2** | W1 完整性：manifest/段哈希/守恒/历史一次/审计 12 区间 | A-L0-02、A-L1-01、A-L5-01/02/03/04、A-L7-03、A-L9-02 | B-B4 | `test_reports/f37/w1/**` | W1 | 未执行 |
| **C-f37-3** | W2 读模型：冷建/增量/重建/分区 | A-L2-01/02/03、A-L1-02、A-L7-02 | — | `test_reports/f37/w2/**` | W2 | 未执行 |
| **C-f37-4** | W3 解耦：worker/队列/单活/桥热路径 | A-L3-01/02、A-L6-01/02、A-L8-03 + 静态 grep（桥无 `reconcile_anchors` 调用）+ step.ended 耗时 | B-B1/B-B3/B-B5/B-B6 | `test_reports/f37/w3/**` + `w7/**` | W3/W7 | 未执行 |
| **C-f37-5** | W4 证据幂等：basis/span/解除/第二趟 0 | A-L1-03、A-L3-03、A-L7-01、A-L4-01/02 | B-B1/B-B2 | `test_reports/f37/w4/**` | W4 | 未执行 |
| **C-f37-6** | W4 未决诚实：12 条（G2-A：gauge + span + UNVERIFIED）+ reason_code 四值；`persistentInconsistencies=12`、`supportedCount=0` 显式 | A-L1-04、A-L7-04 | B-B1（gauge） | `test_reports/f37/w4/**` | W4 | 未执行 |
| **C-f37-7** | W5 可观测：healthz/guard/日志/CPU | A-L0-03、A-L8-03/04 | B-B3/B-B6/B-B7 | `test_reports/f37/w5/**` | W5 | 未执行 |
| **C-f37-8** | W6 通道 A 全绿 + 红先证 + 自检 | A-L0..L10 全部 | — | `test_reports/f37/w6/**` | W6 | 未执行 |
| **C-f37-9** | W7 桥稳定门：单趟<2s / 第二趟 append=0 / 一次受控 eureka 回合 CPU 峰值<30% 且 5 分钟内回落 / 0 客户端 CPU<1% / healthz 200（p99<100 ms 为更强附加） | A-L8-01/02 | B-B1/B-B6/B-B7 | `test_reports/f37/w7/**` | W7 | 未执行 |
| **C-f37-10** | 契约合规：8 字段/CH-1 已裁（s0601 未提交）/CH-2 暂缓/public 零直改 | A-L0-01/04、A-L10-01 | — | `test_reports/f37/w2/contract/**` | W2C | 未执行 |
| **C-f37-11** | 回滚演练：legacy/manifest/worker | A-L4-03、A-L10-02 | B-B3/B-B6 | `test_reports/f37/w7/rollback/**` | W7 | 未执行 |
| **C-f37-12** | R9 交接：门证据 + 不代闭合 | — | B-B8 | `test_reports/f37/w7/r9_handoff.md` | W7 | 未执行 |

> **反向覆盖**：§二/§三 每个测试 ID 均在下表挂 C；未挂 C 的测试不得合入。新增 C 必须同步新增测试；新增测试必须挂 C。

### 1.1 测试 → C 映射（反向覆盖）

| 测试 | C | 备注 |
|---|---|---|
| A-L0-01 | C-f37-10 | 8 字段契约 |
| A-L0-02 | C-f37-2 | manifest 格式/守恒 |
| A-L0-03 | C-f37-7 | healthz b7 块传输 |
| A-L0-04 | C-f37-10 | `.pyi` 签名 |
| A-L0-05 | C-f37-3 / C-f37-10 | SQLite schema 版本 |
| A-L1-01 | C-f37-3 | fold 差分 |
| A-L1-02 | C-f37-3 | 冷建/增量/全量一致 |
| A-L1-03 | C-f37-5 | basis key |
| A-L1-04 | C-f37-6 | 12 条 reason_code |
| A-L2-01/02/03 | C-f37-3 | 冷建/内存/可恢复 |
| A-L3-01/02 | C-f37-4 | 队列/第二趟 append |
| A-L3-03 | C-f37-5 | basis 变 1 条 |
| A-L3-04 | C-f37-5 | 解除事件 |
| A-L4-01/02 | C-f37-5 / C-f37-8 | 崩溃/幂等 |
| A-L4-03 | C-f37-11 | legacy 回滚 |
| A-L5-01 | C-f37-2 | 撕裂尾 |
| A-L5-02 | C-f37-2 / C-f37-7 | 段哈希 fail-closed |
| A-L5-03 | C-f37-2 / C-f37-10 | schema 漂移 |
| A-L5-04 | C-f37-2 / C-f37-10 | 坏行 strict |
| A-L5-05 | C-f37-5 | 锚点半写 |
| A-L5-06 | C-f37-3 / C-f37-8 | DB 损坏 |
| A-L5-07 | C-f37-3 | 账本替换 |
| A-L5-08 | C-f37-3 / C-f37-8 | 时钟回拨 |
| A-L6-01 | C-f37-4 | 双 worker 单活 |
| A-L6-02 | C-f37-4 | 读中写 |
| A-L6-03 | C-f37-4 / C-f37-8 | outbox 溢出 |
| A-L7-01 | C-f37-5 | 同输入两跑 |
| A-L7-02 | C-f37-3 | 删 DB 重建 |
| A-L7-03 | C-f37-2 | 历史不重写 |
| A-L7-04 | C-f37-6 | 12 条 gauge |
| A-L8-01/02 | C-f37-9 | 单趟/replay 性能 |
| A-L8-03 | C-f37-4 / C-f37-7 | healthz p99 |
| A-L8-04 | C-f37-7 | worker CPU |
| A-L9-01 | C-f37-3 | 1M 冷建/稳态 |
| A-L9-02 | C-f37-2 | 1M 分段校验 |
| A-L10-01/02 | C-f37-8 / C-f37-11 | 回归/回滚回归 |
| A-L10-03 | C-f37-10 | public/锚点零直改 |
| B-B1 | C-f37-5 / C-f37-9 | 单回合/CPU/append |
| B-B2 | C-f37-5 | 第二回合 |
| B-B3 | C-f37-4 / C-f37-7 / C-f37-11 | kill worker/回滚 |
| B-B4 | C-f37-2 / C-f37-7 | 段损坏 |
| B-B5 | C-f37-4 / C-f37-8 | 突发合并 |
| B-B6 | C-f37-4 / C-f37-7 / C-f37-9 / C-f37-11 | 桥重启/0 客户端 |
| B-B7 | C-f37-7 / C-f37-9 | CPU 回落 |
| B-B8 | C-f37-12 | R9 交接 |

---

## 二、通道 A（机械化，受控环境）

> 分层：L0 静态/契约、L1 差分、L2 冷建、L3 稳态、L4 崩溃、L5 故障、L6 并发、L7 幂等、L8 性能、L9 1M、L10 回归。**每案必做红先证 + 器械自检。**

### A-L0 静态 / 契约

| ID | 用例 | 判据 | 红先证（必须失败） | 器械自检 |
|---|---|---|---|---|
| A-L0-01 | 8 字段事件 schema 冻结 | 合法载荷双通过；非法双拒绝；字段数不变 | 删 1 字段 → 契约测试必红 | schema 文件 SHA 记录；加载成功 |
| A-L0-02 | manifest `format/1` | 字段齐全；`Σ段长+尾长==file_size`；`Σ行数==行数`；5 代 | 改 1 字节/删段 → 守恒必红 | manifest 文件存在；段数>0 |
| A-L0-03 | healthz `b7` 块 | add-only；字段类型/单位/缺省；非法双拒 | 缺字段/错类型 → 契约必红 | healthz 200；JSON 可解析 |
| A-L0-04 | `.pyi` 签名 | CH-1 `replay_fold(ref)` / `watermark()` 存在且签名匹配（`manifest_status` 为可选附加、不作为必需）；CH-2 暂缓 | 改签名/少函数 → 契约必红 | `public/` 未被直改（指纹） |
| A-L0-05 | SQLite schema | `schema_version`；表/列；未知 major 拒绝 | 改版本 → 拒绝/重建必红 | DB 可打开；WAL 模式 |

### A-L1 差分（核心）

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L1-01 | 随机 `(L 前缀, A)` ≥50 组：fold 结果 == 全量 replay | 五字段逐字相等 | 故意丢 1 个 support bit → 必红 | 前缀字节数/锚点数记录；两组输入不同 |
| A-L1-02 | 冷建 vs 增量 vs 全量 | 三者一致；水位单调 | 把水位回退 → 必红 | offset/seq 记录 |
| A-L1-03 | basis_key 同状态重写 | 同 key；不新增注记 | 改 mtime 参与 key → 必红 | 锚点内容指纹前后一致 |
| A-L1-04 | 12 条 reason_code（四值） | 每条的 `R-*` 属 `R-SUPPORTED` / `R-CONTRADICTED` / `R-UNVERIFIED` / `R-NO-CLAIM`；12 条 = `R-UNVERIFIED`；不静默；`supportedCount=0` 显式 | 把 12 条改成「一致」或断言 `supportedCount>0` → 必红 | 12 个 ref 命中；span 存在；evidence_state 列存在 |

### A-L2 冷建

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L2-01 | 10k/100k/1M 冷建 | 0.09/0.85/8.4 s ±50% | 断言 10k<0.01 s → 必红 | 语料行数/大小校验 |
| A-L2-02 | 冷建 RSS | 1M 流式 <500 MB（实测标定） | 断言 <1 MB → 必红 | 进程 RSS 采样 |
| A-L2-03 | 冷建可中断/恢复 | 中断后重建一致 | 删 DB 不重建 → 必红 | DB 文件删除/重建记录 |

### A-L3 稳态

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L3-01 | 100 次 submit | 执行 ≤2 趟；队列 ≤1 | 容量改 100 → 「≤2」必红 | tick 计数；worker 日志 |
| A-L3-02 | 第二趟 append | 0 条 | 强制每趟发射 → 必红 | 账本字节/行数前后 |
| A-L3-03 | basis 变 | 恰好 1 条开放证据 | 不去重 → >1 条必红 | span 计数 |
| A-L3-04 | 解除 | 旧 basis 关闭 + 1 条解除事件 | 不写解除 → 必红 | span.open=false |

### A-L4 崩溃

| ID | 崩溃点 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L4-01 | append 前/后、manifest 前/后、DB 前/后、outbox 前/后、桥提交前后（6+ 点） | 恢复后 I1/I5/I8 成立；无重复注记 | 跳过幂等键 → 重复必红 | 注入点日志；进程 PID |
| A-L4-02 | 重启 worker | 恢复后同结论；lag 回落 | 不恢复 → 必红 | status/lease |
| A-L4-03 | 回滚 legacy | 桥 200；账本只追加 | 回滚删账本 → 必红 | 指纹前后 |

### A-L5 故障

| ID | 故障 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L5-01 | 撕裂尾 | `ok`；以最后完整行为准；不重复 | 把半行当完整 → 必红 | 文件尾字节 |
| A-L5-02 | 位翻转/段哈希不符 | `integrity_failed`；**0 条 consistent** | 关校验 → 输出一致必红 | 段哈希前后 |
| A-L5-03 | schema 漂移 | 对该段重验；不合规 fail-closed | 不重验 → 必红 | schema_sha |
| A-L5-04 | 已登记坏行 | 默认跳过；`STRICT=1` 抛错 | strict 不抛 → 必红 | 坏行登记 |
| A-L5-05 | 锚点半写 | `anchor_unstable`；不发射新结论 | 读半写当完整 → 必红 | 锚点字节/解析 |
| A-L5-06 | DB 损坏 | 旧快照/stale；重建 | 损坏当一致 → 必红 | DB 校验 |
| A-L5-07 | 账本被替换 | 归档旧 DB；重建；manifest 重绑 | 继续用旧 DB → 必红 | dev/ino/size |
| A-L5-08 | 时钟回拨 | 水位用字节；顺序仍 `(ts,seq)` | 用时钟回水位 → 必红 | 时间戳/offset |

### A-L6 并发

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L6-01 | 双 worker | 单活；第二个退出 | 去锁 → 双写必红 | 两个 PID 记录 |
| A-L6-02 | 桥写 + worker 读 | 无撕裂；无死锁 | 去掉事务 → 撕裂必红 | 读/写计数 |
| A-L6-03 | outbox 溢出 | `degraded`；键幂等重发；不永久丢 | 丢键 → 必红 | outbox 行数 |

### A-L7 幂等 / 重建

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L7-01 | 同输入两跑 | 第二跑 append=0 | 不去重 → >0 必红 | 账本 delta |
| A-L7-02 | 删 DB 重建 | 同结论同 span | 依赖本地状态 → 不一致必红 | DB 删除/重建 |
| A-L7-03 | 历史 6,486 行 | 不重写；12 span；审计可复核 | 回写/删除 → 指纹变必红 | 文件指纹 |
| A-L7-04 | 12 条 gauge | 持久 12；不反复写账本 | 每趟 +12 → 必红 | 账本 delta |

### A-L8 性能（负载敏感）

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L8-01 | 单趟 10k/100k/1M | <2 s（10k/100k）；1M 5–15 ms 稳态 | 注入 100 ms 延迟 → 「<2 s」对 1M 必红 | 计时器；≥50 趟 |
| A-L8-02 | `replay` p95 | 10k<50 ms；100k<150 ms；1M<300 ms | 空跑恒真 → 判据无效；注入延迟必红 | 样本数；分布 |
| A-L8-03 | 桥 healthz p99 | worker 满载 <100 ms | 线程饥饿 → 必红 | HTTP 采样 |
| A-L8-04 | worker CPU | 0 客户端 <1%；@1/80s <5%；@1/s <20% | 空跑 0% 但无 worker → 自检失败 | 进程 CPU 采样 |

### A-L9 1M

| ID | 用例 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L9-01 | 1M 冷建/<15 s；稳态 <15 ms；RSS | 达标；无 O(A×M) | 用全量 replay → 超时必红 | 行数 1,000,000；RSS |
| A-L9-02 | 1M 分段校验 | 只在冷启/审计；热路径不扫全段 | 热路径扫全段 → 必红 | 段校验计数 |

### A-L10 回归

| ID | 面 | 判据 | 红先证 | 器械自检 |
|---|---|---|---|---|
| A-L10-01 | U1/U2/桥单测 | 0 新增失败 | 改签名不更新测试 → 必红 | 用例计数 |
| A-L10-02 | F20–F24 / f27 探针 | 0 新增失败；差异逐条归因 | 跳过失败 → 必红 | 回归日志 |
| A-L10-03 | 契约/锚点 | `public/` 零直改；`.anchors` 零直写 | 直改 → 指纹必红 | 前后指纹 |

---

## 三、通道 B（机械活测 MDLT，只设计不执行）

> **核心范式**：机械模拟人类在真实 dev 注入提示词 → 驱动真实系统行为 → 与预期一致。仅 UI 点选 ≠ 活测通过。每案必须先做器械自检；任一项不成立 ⇒ 「当前不可判定」，不报红/绿。

| ID | 用例 | 触发 | 机判判据 | 陷阱规避 |
|---|---|---|---|---|
| **B-B1** | 单回合真实提示词 | 受控 textarea 原生 setter + `input` + Enter；dev 实例（非 baseline） | 单趟 <2s；worker CPU 峰值 <30% 且 5 分钟内回落；0 客户端 CPU <1%；healthz 200（p99<100 ms 附加）；首趟账本 Δ≤12（初始 span），重复趟 Δ=0；lag<10 s | 区分 UI 驱动 vs 直连核注入（R-04#1）；等首趟完成再判第二趟 |
| **B-B2** | 第二回合同输入 | 同 B-B1，重复一次 | 账本 Δ=0；span.count_observed+1；trips+1 | 必须等首趟完成；否则判据不稳 |
| **B-B3** | kill worker | 中途杀自有 worker PID | 桥 200；state=failed→重启；lag 恢复；无重复注记 | 只杀自有 PID；`creationflags` 无窗；不杀桥 |
| **B-B4** | 段损坏（沙箱副本） | 改副本 1 字节 | `integrity_failed`；无一致输出；告警 | 必须副本，不碰真账本 |
| **B-B5** | 100 回合突发 | 连续注入；**每批 ≤20 回合，5 批；每批 ≤5 min** | queueDepth≤1；coalesced 增长；桥 p99 不变 | 单批 ≤5 min；批间留冷却；deadline；不得一批跑完 |
| **B-B6** | 桥重启 / 0 客户端 | 单 PID/standalone 重启；不注入 | 冷启 60 s：CPU<10%、线程 10–12、CLOSE_WAIT 0、healthz 200；0 客户端 CPU <1% | 不碰 baseline；窗口内无 HMR；端口 owner 双栈去重 |
| **B-B7** | 受控 eureka 回合 CPU 回落 | 一次真实回合 | 单趟 <2s；第二趟 append=0；CPU 峰值 <30% 且 5 分钟内回落；0 客户端 CPU <1%；healthz 200；无 100% 单核 | 器械自检：注入内容核侧可检索；PID/端口 |
| **B-B8** | L2 交接 | B7 门证据 → R9 | 单趟<2s；第二趟 append=0；一次受控 eureka 回合 CPU 峰值<30% 且 5 分钟内回落；0 客户端 CPU<1%；healthz 200；R9 不代闭合；**SI 证据不能替代人类签收** | 交接档双签；B7/R9 边界声明；**不覆盖 19:35 CLOSE_WAIT 直因（置信度中）** |

### 3.1 器械自检清单（每案至少取适用项）

| 观测类型 | 自检项 | 不成立时 |
|---|---|---|
| reload 类 | `timeOrigin` 已变 + `nav_type=reload` | 该案「当前不可判定」 |
| DOM 类 | 目标锚点 `querySelector` 命中数 >0 | 不得报「渲染缺陷」 |
| 注入类 | 注入内容在核侧可检索（消息 id/role/created） | 不得报绿 |
| 进程类 | 目标 PID/端口 owner 与预期一致（IPv4/IPv6 双栈全 owner 去重） | 不得报红/绿 |
| 段/账本类 | 目标文件存在、大小/行数/哈希记录 | 不得报完整性红/绿 |
| 日志类 | 目标日志有本轮时间戳/请求 | 不得报「无事件」 |

> **本项目已实证器械假红**：D-B5-1（selector 永不匹配 + 判据混同）、D-3a'（`localhost:517` ≠ `127.0.0.1:5173` → reload 被吞）。**锚点命中数为 0 时不得报渲染缺陷。**

### 3.2 红先证（两跑制，全案强制）

- **RED** = 反事实断言（故意断言错的期望），**期望 `AssertionError`**。
- **GREEN** = 正向断言，**期望通过**。
- 两者同时成立，方判「判据非恒真」；记录复算命令。
- 通道 A 新增用例沿用先红后绿；通道 B 每案先设计红侧预期并留证。
- **已知后果**：D-B5-1 判据从未红先证 → 恒假判据一路走到执行者自行推翻才暴露。

### 3.3 通道 B 执行纪律

- 单次测试/复跑 **≤5 min**；超时拆批或请示；不得以「窗口难等」放行。
- 单实例、单共享 live 窗口；不碰 baseline；offset 领用登记；只连本实例 CDP。
- 无可见窗：`creationflags=0x08000000` / `windowsHide`；历史装置复用前补旗标。
- 不杀他路：只按自有 PID/端口 owner；禁按进程名全局清场；跨线重载先协同。
- live 窗口冻结产品写面；记录 bundle/二进制指纹；HMR/重启即判据作废。

---

## 四、GN-004 时点与人类门

### 4.1 GN-004

| 门 | 时点 | 范围 | 证据 | 状态 |
|---|---|---|---|---|
| **G-F37-0**（可选） | 四锚草案交付 | 拓扑/写面/语义门（G1/G2） | 本目录 + GN 记录 | **r1 = BLOCK；r2 = CAUTION-PASS（无 P0；P1 已修）** —— `ses_e7cf5a35fffeQPfev30XN6lzuX`（历史保留） |
| **G-F37-1** | 人类批准四锚后、任何产品代码前 | 四锚 + 写面 + CH-1/CH-2 + 回退 | 审查记录 | **已闭合（批准门：人类 2026-10-28 批准四锚 + G-F37-0 r2 CAUTION-PASS）** |
| **G-F37-2** | W4-CUT 实施前 | G-SEM + 12 条（W4-CUT 单变体） | 裁决 + 审查 | **未执行（三值未闭合）**；语义门已由**人类裁决 2/3**（G1-C + G2-A）闭合，不构成 W4-CUT 实施前置 |
| **G-F37-3** | W1–W6 完成、W7 前 | 通道 A + 红先证 + 自检 + 回滚 | checklist + 证据 | 未执行 |
| **G-F37-4** | W7 后 | 全证据 + 桥稳定门 + R9 交接 | 审查记录 | 未执行 |

### 4.2 人类门（尽量少）

| 门 | 裁决 | 选项 | 已裁定值（人类 2026-10-28） |
|---|---|---|---|
| **H-F37-1** | 支线命名/边界 + 四锚批准 | A `f37-b7-reconcile-overhaul` / B `f37-ldr-reconcile` / C 留在 f27 | **A 已裁**（独立支线，不与 R9 合并闭合）；四锚已批准（v1.2 基线） |
| **H-F37-2** | 语义门 | G1-A KEEP / G1-B SHADOW / G1-C CUT；G2-A gauge+span / G2-B 逐条裁决 / G2-C scope / G2-D suppress | **G1-C + G2-A 已裁**；KEEP/SHADOW/B/C/D 已否决，不再作为本期执行选项 |
| **H-F37-3** | 契约 | CH-1 MINOR / F9-b 无契约；CH-2 是否一并 | **CH-1 chosen（`.pyi` MINOR，add-only `replay_fold(ref)` / `watermark()`；s0601 未提交）；CH-2 暂缓** |
| **H-F37-4** | live 验收 | 共享 8770 单窗口 / SI 私面替代 / 两者 | **已裁：B7 live 验收 = ① SI 私面功能/性能证据 ② 共享 8770 单窗口验收；SI 证据不能替代人类签收**；共享面不可用仍标「替代覆盖，非共享面执行」 |
| **H-F37-5** | 收口 | 接受 B7 闭合 / 要求修正 / 搁置 | 未发生（收口门 G-F37-4 未执行） |

> **不把机器可验证的功能问题推给人类**；人类只做观感/价值/最终签收。

---

## 五、证据路径与命名

| 工作流 | 证据根 | 关键文件 |
|---|---|---|
| W1 | `test_reports/f37/w1/` | `manifest_format.md`、`audit/report.json`、`pytest.log`、`red_green.jsonl`、`selfcheck.jsonl` |
| W2 | `test_reports/f37/w2/` | `schema.md`、`bench/*.json`、`rebuild/*.json`、`contract/*` |
| W3 | `test_reports/f37/w3/` | `protocol.md`、`worker/*.json`、`bridge/*.json`、`pytest.log` |
| W4 | `test_reports/f37/w4/` | `basis.md`、`history_span/report.json`、`diff/*.json`、`red_green.jsonl` |
| W5 | `test_reports/f37/w5/` | `healthz.md`、`guard/*.json`、`rotation/*.log` |
| W6 | `test_reports/f37/w6/` | `corpus/`、`diff/`、`crash/`、`fault/`、`concurrency/`、`perf/`、`redgreen/`、`regression/` |
| W7 | `test_reports/f37/w7/` | `freeze.md`、`si/*.json`、`shared/*.json`、`r9_handoff.md`、`rollback/*` |
| 摘要 | `test_reports/f27/r9/audit/B7_TOPO.md` | 拓扑摘要（非闭合证据） |

**命名**：`<case_id>_<YYYYMMDD_HHMMSS>_<verdict>.json`；verdict ∈ `{green, red, undecidable, blocked}`；每个 JSON 必带 `self_checks` 与 `red_first` 字段。

---

## 六、三值状态（当前）

| 项 | 状态 | 说明 |
|---|---|---|
| 四锚 | **已批准基线 v1.2 + 实施进行中（2026-10-29）** | 基线有效；W1–W7 主体已落地；B7 未闭合 |
| C-f37-1 | **已闭合（人类批准；2026-10-28）** | 人类批准记录 = 本文件 v1.2 + Lead 收口档 |
| C-f37-2（W1） | **已实现/测试绿；未收口** | 46 passed；审计 10,107 行/6,486 注记/12 区间 |
| C-f37-3（W2） | **已实现/测试绿；未收口** | 42 passed；CH-1 草案最终版在案 |
| C-f37-4（W3） | **已实现/测试绿；未收口** | 159 passed（含 bridge/worker/blackbox） |
| C-f37-5/6（W4） | **已实现/测试绿；未收口** | 49 passed；模块2 222 passed；12/0/74；第二趟 0 |
| C-f37-7（W5） | **已实现/测试绿；未收口** | 68 passed + 40 subtests |
| C-f37-8（W6） | **部分：40 绿 / 1 红 / 2 未执行** | 红 = A-L0-04（CH-1 未落 public）；未执行 = A-L4-03/A-L8-03 |
| C-f37-9（W7 桥稳定门） | **未闭合（部分）** | SI 私面绿；共享手动 tick 绿；**共享真实回合未跑，CPU<30% 未验证** |
| C-f37-10（契约） | **未闭合** | CH-1 `awaiting_human`；public 仍 1.0.0 |
| C-f37-11（回滚） | **部分** | SI legacy 回滚绿；共享回滚未跑 |
| C-f37-12（R9 交接） | **未启动** | R9 L2-LIVE 暂停 |
| W7 修复组 | **已闭合（代码/测试）** | 166 passed + 34 subtests；桥核心 94；adapter 78+14；残余 W1/W5/W6 |
| 通道 A | **部分** | W1–W6 测试绿；W6 矩阵 40/1/2 |
| 通道 B | **部分** | SI 绿 + 共享手动 tick；真实回合未跑 |
| G-SEM | **已闭合（裁决 2/3）** | G1-C + G2-A |
| CH-1/CH-2 | **CH-1 已裁（`.pyi` MINOR）/ `awaiting_human`；CH-2 暂缓** | public 未改；CH-2 不阻塞 W3A |
| R9 关系 | **L2-LIVE 暂停，等 B7 稳定门；R9 不代闭合** | R9 不并行跑 SI 替代；B7 不代 R9 闭合 |
| 资源 | **共享 8770 占用（bridge 10088 / worker 25792）** | 核 4096 未重启；最终真实回合未跑 |

---

## 七、停止条件与上报

任一命中 → 立即停手、不叠加负载、上报：

1. 单次测试/复跑 >5 min（未获人类豁免）。
2. 无界循环 / 无 deadline 装置 / 可见窗。
3. `avail <6144 MB` 或单进程 RSS >1 GB。
4. 双写/双活/账本指纹异常。
5. 契约未批先改 `public/` / 规则 / 锚点。
6. live 窗口内产品写面变动 / HMR / 重启。
7. 红先证失败（判据恒真）或器械自检不成立 → 该案「当前不可判定」，不得报产品红/绿。

---

## 八、修订记录（append-only）

- **v1（2026-10-28）**：四锚草案。通道 A L0–L10、通道 B B1–B8、器械自检、红先证、GN-004 五门、人类五门、证据路径、三值状态、停止条件；未执行、未宣称闭合。
- **v1.1（2026-10-28，GN-004 阻断修复）**：新增 §1.1 测试→C 反向映射；修正 C-f37-2/4/7/11 的通道映射；B-B4 挂 C2/C7、B-B5 改挂 C4/C8 并分批 ≤20×5、B-B8 加「不覆盖 19:35 CLOSE_WAIT 直因」；C-f37-4 补静态 grep/step.ended 耗时/CPU 归因；G-F37-0 r1 = BLOCK → r2 = CAUTION-PASS（无 P0；P1 已修）。GN-004 `ses_e7cf5a35fffeQPfev30XN6lzuX`。
- **v1.2（2026-10-28，人类最终裁决）**：**状态对齐编辑**（不新建/不删除文件、不动 `public/`）；状态 → **已批准基线 v1.2（实施未启动）**；**所有用例仍 `未执行`**。逐条落裁决：
  - ① Tier B 批准 + 独立支线 + **W1–W7 并行**（不是「先 T0 再 T1」串行提交）。
  - ② **G1-C**：GN-004 从 B7 对账语义切掉；`consistent` 改 evidence-based 四值（SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM）；GN-004 留质量层。
  - ③ **G2-A**：12 条 = gauge + span + UNVERIFIED（U1-only）；不做 U3 join/scope/suppress；历史 6,486 行不回写；`persistentInconsistencies=12` 可见；`supportedCount=0` 显式。
  - ④ **CH-1 chosen**（`.pyi` MINOR，add-only `replay_fold(ref)` / `watermark()`；s0601 未提交）；**CH-2 暂缓**。
  - ⑤ **live = SI 私面功能/性能证据 + 共享 8770 单窗口验收（H-F37-4）**；**SI 证据不能替代人类签收**。
  - ⑥ **R9 等 B7 稳定门**（单趟<2s / 第二趟 append=0 / 一次受控 eureka 回合 CPU 峰值<30% 且 5 分钟内回落 / 0 客户端 CPU<1% / healthz 200）；R9 不并行跑 SI 替代，不代 B7 闭合，B7 不代 R9 闭合。
  - ⑦ **工程量表述纪律**：废止以日历或人时单位作为工程量基准；本文件无时间估算。
  - 同步：C-f37-1 → **已闭合（人类批准；2026-10-28）**；G-SEM → **已闭合（裁决 2/3）**；G-F37-1 → 已闭合；G-F37-2/3/4 → 未执行（未闭合）；G-F37-0 r1/r2 历史保留；B-B1/B-B7/B-B8 与 C-f37-9 单窗口判据补全 5 项；A-L0-04/A-L1-04 适配 CH-1 与四值 reason_code。

---

## 九、实施现状证据（2026-10-29 追加）

> 本节为当前实际三值/证据；上方用例表保留 v1.2 基线，不得再据其「未执行」判现状。**B7 未闭合**。

### 9.1 通道 A / 工作流证据

| 项 | 实际结果 | 证据 |
|---|---|---|
| W1 | 46 passed；审计 10,107 行 / 6,486 注记 / 12 区间 | `test_reports/f37/w1/**` |
| W2 | 42 passed；10k/100k/1M 冷建 65.5ms/607.2ms/6756.4ms；1M p95 0.078ms；RSS 53MB | `test_reports/f37/w2/**` |
| W3 | 159 passed（协议 27 / worker 21 / bridge 12 / blackbox 适配）；A-L5-02 fail-closed | `test_reports/f37/w3/**` |
| W4 | 49 passed；模块2 全量 222；真实 86 锚点 12/0/74、发射 12、第二趟 0 | `test_reports/f37/w4/**` |
| W5 | 68 passed + 40 subtests；healthz/guard/log 轮转 | `test_reports/f37/w5/**` |
| W6 | 40 绿 / 1 红 / 2 未执行；红 = A-L0-04（CH-1）；未执行 = A-L4-03/A-L8-03；真实 1M 冷建 8.725s、worker 0.274s | `test_reports/f37/w6/**` |
| W7-02 SI | trip1 175ms/12、trip2 44ms/0；healthz 40/40 200、p99 27.328ms；CPU 0.586%/0.391%；legacy 回滚绿 | `test_reports/f37/w7/si/**` |
| W7-03 共享 | 手动 tick1 347ms/12、tick2 126ms/0；真实回合曾 kernel 21–25s 完成但桥 SSE 无终态、B7 3→3/watermark 0；**最终修复后真实回合未跑** | `test_reports/f37/w7/shared/**` |
| W7 修复组 | 166 passed + 34 subtests；桥核心 94；adapter 78+14；D1–D4/X1/X2/B1/B1.2/W2/W3/W4 已收口 | `test_reports/f37/w7/fix/**` |

### 9.2 通道 B / live

| 项 | 状态 | 说明 |
|---|---|---|
| B-B1/B-B7 真实回合 | **未执行（最终修复后）** | 旧回合 `ses_e788af...` / `ses_e78855...` 是旧代码证据；不可作为修复后绿 |
| SI 私面 | **绿** | W7-02；不能替代共享面/人类签收 |
| 共享手动 tick | **绿** | 功能/第二趟 0；不等同真实回合 |
| 共享真实回合 CPU<30% | **未验证** | 最终探针判据需改为 B7 trip/watermark |
| R9 交接 | **未启动** | L2-LIVE 继续暂停 |

### 9.3 当前现场

- 共享 8770 = bridge `10088` / worker `25792`，新代码已加载；`watermark=0`；无活跃回合。
- 核 4096 未重启；最终 120s 真实回合**未执行**（人类指令「不要继续」）。
- CH-1 = `f37-ch1-u1-pyi-1.1.0-20261029`，`awaiting_human`；public 仍 1.0.0。

### 9.4 修订

- **v1.3（2026-10-29）**：实施现状/证据对齐；W1–W6 已实现测试绿、W7-02 SI 绿、W7-03 部分、B7 未闭合；CH-1 `awaiting_human`；最终真实回合待人类指令。

---

## 十、2026-11-04 B7 五项活测推进（append-only 证据）

> 本节覆盖 §六/§九 的「共享真实回合未跑」历史口径；**B7 仍未最终闭合**（shared 单窗口 3/5 + B7-3/B7-4 当前不可判定）。原始证据不重写。

| 项 | 三值 | 证据 |
|---|---|---|
| B7-1 | 已闭合（shared + private） | `test_reports/f37/b7/run_20261104/items/B7-1.json` |
| B7-2 | 已闭合（shared + private；第二趟非空洞） | `.../items/B7-2.json` |
| B7-3 | 已闭合（私面）；shared 当前不可判定（2 客户端 / idle 20.3%） | `.../items/B7-3.json` |
| B7-4 | 已闭合（私面 0 客户端）；shared 当前不可判定（非 0 客户端） | `.../items/B7-4.json` |
| B7-5 | 已闭合（shared + private） | `.../items/B7-5.json` |
| 红先证 | RED 必败 / GREEN 必过 / 空洞第二趟→当前不可判定 | `.../selftest/redgreen.json` |
| 器械自检 | sessionId / promptStatus / injectionFound / PID stable / tripsGrew / healthz≥5 全成立 | `.../runs/*.json selfcheck` |
| 闸门包 | 共享 0 客户端窗口需 §4.15 协同或人类接受组合证据 | `.../GATE_PACKAGE.json` |

- **f27 CP-V-Value 前置 = 未满足（严格共享单窗口）**；技术面 5/5 私面绿。
- 未改产品代码 / `public/` / cherry；未重启共享 4096/8770/人类 23333；私面桥按 PID 精确清理。

---

## 十一、2026-11-04 共享单窗口五项复跑（append-only 证据 · run_20261104_shared2）

> 本节覆盖 §十「shared 3/5 + B7-3/B7-4 当前不可判定」的**环境前置**；**§十原文保留、不重写**。B7 仍未由本叶自宣最终闭合（收口门见 §四）。

### 11.1 窗口事实（实测）

- 共享桥 8770 = PID **32816**（`createTime=2026-11-04T10:10:58Z`，本地 18:10:58；`kernelChannel=up`；`b7.state=running`）；B7 worker = PID **31632**。
- 核 4096 = PID **25096**；人类 Cherry 23333 = PID **26436**（在场、**未 attach SSE**、未触未杀）；其他 `electron.exe` dev 实例 = **0**。
- preflight = PASS；free ≥8763MB；端口 owner 全程不变。
- **口径注**：任务简报称 17:10 重启，实测 `startedAt` 为 18:10:58 +08；以实测为准。

### 11.2 五项四值（共享单窗口）

| 项 | 四值 | 关键证据 |
|---|---|---|
| B7-1 | **PASS** | 3 跑 trips 107/38、36/40、35/35 ms（`test_reports/f37/b7/run_20261104_shared2/runs/shared_run{1,2,3}.json`） |
| B7-2 | **PASS** | 3 跑第二趟 `emitted=0`、`ledgerDelta=0`，均在真实第二回合后观测（非空洞） |
| B7-3 | **PASS**（1s 滚动窗口径） | 1s 窗 max 1.56/9.36、3.12/3.12、3.12/4.68；静默窗 0.2/0.4、1.0/0.5、0.2/0.6；回合 finish=stop |
| B7-4 | **PASS**（0 客户端连续速率） | 两次 100s 空闲 bridge 0.594/0.375%、worker 0.547/0.672%；6×20s 均值 0.49/0.77，1 窗 1.015%（边际已披露） |
| B7-5 | **PASS** | 3 跑 8/8 200；p99 24.693 / 23.861 / 25.732 ms |

- **单窗口同时 5/5 = 是**（run1、run3 各自同窗口五项全 PASS）。
- 红先证：RED 必败 / 空洞第二趟→当前不可判定 / GREEN 必过（`selftest/redgreen.json`，exit=0）。
- 器械自检：sessionId / promptStatus=200 / turnCompleted / injectionFound / PID 稳定且与 status 一致 / tripsGrew / healthz 8 次，全部成立。
- 辅助口径如实披露：run1 的 0.2s 瞬时 worker 39.0%（同窗口 1s 为 9.36%）；run2 回合后静默窗 bridge=1.0%（专用 0 客户端空闲未复现）。原始分布全在 `items/B7-3.json` / `items/B7-4.json`，供复核推翻。

### 11.3 共享客户端与资源

- 全窗口 `sseClientBusy` 观测点（preflight / 3 跑静默窗 / 空闲复测）**全部为 0**；回合期唯一 SSE 客户端是本探针自身（静默窗前已关闭）。
- 无被动 SSE 客户端 ⇒ 不适用 `UNDECIDABLE(shared_client)`；未杀任何客户端。
- 单跑 73.6–74.7s（≤120s / ≤5min）；无可见窗；探针结束即退出；未起 dev、未登记 offset；8770/4096/23333 owner 与进程 RSS 前后一致。

### 11.4 三段交接

- **(1) 工程过程**：preflight → 红先证 → 共享 run1/run2/run3 → 专用 0 客户端空闲（6×20s + 2×100s）→ 聚合四值。
- **(2) 交接状态**：B7 五项共享窗口 = **PASS（机器证据）**；**B7 整体未闭合**——G-F37-4（GN-004 独立审查）与 H-F37-5（人类）未执行。
- **(3) 最终结果**：f27 CP-V-Value 前置（严格共享单窗口同时 5/5）= **满足（机器证据）**（`f27_cp_v_value_prereq.json`）；**不外推** R9 live V2a/V2b/V3/V4 与人类 `[V]`；`test_reports/f27/closeout_package.md` 不在本叶写面，需上级按本证据更新。
