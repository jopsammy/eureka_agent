# W0-INFRA · f36 W7 收口文书（W7 文书 + GN-004 T3 前置包）

> 批次：S5 W0 解门（2026-11-01）· 组级 lead = W0-INFRA。
> 写面：`test_reports/f36/w0/**`（新增）。**未启 dev、未跑 live、未启停共享核/桥、未改产品代码。**
> 性质：**W7 文书（收口台账/证据映射/未闭合登记）**；不是支线闭合声明。**W6 共享面窗口另列，本批不执行。**

---

## 一、一句话现状

**f36 未闭合。** W1~W8 的实现面与通道 A 有实证；**W6 live 端到端 = 当前不可判定**（共享面窗口未开）；**W7 锚点回写未完成**（CHANGELOG 已登记）；**GN-004 审查 T3 = 阻断（有界）**（本批送审结论，见 §八/§十）；C-f36-1 人类 final 未取得。

---

## 二、W1~W8 三值表

| WP | 三值 | 已证实 | 缺口/证据 |
|---|---|---|---|
| **W1 设计与四锚** | **未闭合** | B0 v7 + 四锚 v7；T1/T2 阻断已修正；D15 并入复审（非 T3）= 警示放行 | **审查 T3 未做**（本批送审）；`tasks.md:47` / `note.md` / `checklist.md` 均记「未开始」，与 `tasks.md:26` 旧记「T3=警示放行」**口径冲突**（见 §四-A） |
| **W2 guard + lease** | **未闭合（实现+通道 A 达成）** | guard / lease 唯一写方 / 出生证 / 42 次有界 / 单实例互斥；pytest 32 + 51 + 双进程持锁；`c2_dual` | 缺单一 `C-f36-2` 证据包；`CP-f36-2` 未回写；D5 42 次以 fake clock 覆盖（真机未跑） |
| **W3 启动链** | **未闭合（实现+静态绿）** | attach-only / config reload / start_dev 不注入 per-instance config；B-05/B-07 | **B-04 产物缺失**；`checklist.md:240` 明示「不得称 GREEN」 |
| **W4 契约** | **未闭合（公共落位达成）** | `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0（2759B / md5 `e691af0a…`，Geass success）；**CHANGELOG 已登记**（`public/schema/kernel/CHANGELOG.md` 2026-10-20 条，C-7 授权） | 契约测试缺口（schema 无 if/then 约束、无读取该 schema 的测试）；`asOf` 语义与 freshness 判据冲突（见 §十-P1-2） |
| **W5 双通道** | **未闭合（部分）** | 通道 B 多数 GREEN；A 组 22 项中 16 有证据；B-01/B-02/B-03/B-05/B-06/B-07/B-08/B-09/B-10/B-11/B-12 | **A-21 静态+动态均未执行**；**A-13 / A-18 完整动态面缺**；B-09 K2C 口径收窄为 `target-session`（非全量 K2C=0）；窗口记录未覆盖 A-15/A-16/A-22/B-10/B-12 |
| **W6 集成** | **未闭合** | 静态/逻辑复核通过；目标测试 7 files / 58 passed；全 main 191 files / 2149 passed | **live 端到端 = 当前不可判定**（未重启共享面、未 attach、未 lease 切换）；B-04 缺失 |
| **W7 收口** | **未闭合（本文书=文书面交付）** | 变更档 + pre/post 快照 + 授权登记 + 回滚点 + D15 消费方清单 | **锚点回写未做**（`G6_REPORT.md:102` / `tasks.md:318`）；C-f36-4 未满足 |
| **W8 D15 消费面** | **未闭合（实现+静态达成）** | `start_dev` 单源 / `portSpectrum` lease 优先 / `port_spectrum.json` canonical-first / manager 动态 lease / 桥+U0 消费方；静态扫描改前 1 / 改后 0 | W8 两处 lease 缺失分支为 hermetic 测试（`G6_REPORT.md:64-70`）；C-f36-6~9 运行期证据未因 W8 自动成立 |

---

## 三、C-f36-1~10 证据映射与缺口

| 判据 | 现有证据 | 缺口 | 三值 |
|---|---|---|---|
| C-f36-1 停实例核/桥存活 | `pre/A-12_red.json` + `pre/B-02/B-03_red.json` + `b01_b02_b03_instances.json` | A-12 RED 为**改码后重建旧路径**（流程时序偏差已登记）；`a/` 与 `b/` artifact 目录缺失 | 部分达成 / 待 T3 裁 |
| C-f36-2 guard/lease/freshness/D5 | `w2/*`、`w5a/*`、`c2_dual`、`c3c` | 无单一证据包；D5 真机未跑 | 部分达成 |
| C-f36-3 启动链/端口单源/F4 reload | B-05/B-07 + A-10e 静态 | **B-04 缺失** | 部分达成 |
| C-f36-4 锚点登记 + W1-β | 四锚 v7 + 20261024 变更档 + current-note | **W7 锚点回写未做**；T3 未做 | 未满足 |
| C-f36-5 无回归/会话/资源/无窗 | B-05/B-07/B-08/B-09/A-13 | B-09 K2C 口径收窄；A-13 artifact 缺 | 部分达成 |
| C-f36-6 canonical 优先 | `b10_b12_full`（actualPort=4096 / fallback.used=false） | A-15 artifact 缺；窗口记录缺 | 部分达成 |
| C-f36-7 非核占用回退 | `b10_b12_full`（dummy 占 4096 → 核 4097；4096–4115 全枚举） | 4098 分支未实测；窗口记录缺 | 部分达成 |
| C-f36-8 陈旧租约回收/收养 | `c3c`（阈值 3）+ `b10_b12_full` adopt 4097 | `ours_unhealthy` 真机分支未复现；A-17 artifact 缺 | 部分达成 |
| C-f36-9 投影篡改 | `b11_strict` + `b11_projection_tamper` | `kernel=null` 分支未验证；A-18 artifact 缺 | 部分达成 |
| C-f36-10 单核单 guard | `b10_b12_full`（核数=1）+ `c2_dual` + A-19 a/b/c/d | A-19d 真机（有效 lease 下二核）未做 | 部分达成 |

> 证据目录系统性偏差（T0 包 §2.2）：checklist 要求 `test_reports/f36/a/*` 与 `b/*`，实际证据散落 `w2/`、`w3/`、`w8/`、`w5a/`、`c2_dual/`、`c3c/`、`b10_b12_full/`、`b11_strict/`、`b0*.json`。**证据存在 ≠ 已按判据映射**；T3 无法按 checklist 逐行核销。

---

## 四、口径冲突登记（供 T3 裁定）

| # | 冲突 | 原文位置 | 处理建议 |
|---|---|---|---|
| A | T3 是否已发生 | `tasks.md:26`「B1 已完成…GN-004 T3=警示放行」 vs `tasks.md:47` / `note.md:146` / `checklist.md:110`「T3=未开始」 | 以「T3=未做，本批送审」为准；`tasks.md:26` 旧口径应标为历史 |
| B | note.md 实现进度 | `note.md:39-40` 仍写 B2/B3「未开始」 vs `tasks.md §十一/§十二` 已完成 | `note.md` 未随执行回写（锚点不协调，rules-5） |
| C | checklist §十 vs §十一 | §十「C-f36-1 GREEN / RED 未采 / 未闭合」 vs §十一「C-f36-1 GREEN 双侧」 | §十一 为 W5b 后口径；§十 应标历史，不得并存为现状 |
| D | CP 未回写 | `checklist.md:119` 明示 CP 未按 §十一 回写；CP-f36-2/2b/3/4/5/final 全「未开始」 | T3 后统一回写 |
| E | C-f36-1 作为「产品判据」还是「设计批准」 | `tasks.md:228-233` / `note.md:195-200`：C-f36-1 人类批准 = 设计方案 | 不得把「C-f36-1 批准」当作「C-f36-1 判据闭合」（spec `:28` 的 closure 判据另有其义） |

---

## 五、W7 文书交付面（本批）

| 交付件 | 状态 | 路径 |
|---|---|---|
| 变更档（rules-6） | 已在案（前批） | `.trae/documents/20261024_模块0_f36_W6W7集成收口.md` |
| 改前/改后快照 | 已在案 | `test_reports/f36/w6_w7/**` |
| cherry 三文件授权登记 | 已在案（2026-10-20） | `tasks.md §八` / `note.md ⑤` |
| 回滚点 | 已在案 | 变更档 + 本文件 §七 |
| D15 消费方改动清单 | 已在案 | 变更档 + `tasks.md §十四` |
| **W7 收口台账（本文件）** | **本批新增** | `test_reports/f36/w0/W7_CLOSEOUT.md` |
| **锚点回写（spec/tasks/checklist/note + current-note）** | **未做** | T3 结论 + 人类 final 后统一回写（避免先写后翻） |
| **CHANGELOG 登记** | **已完成（本文件初版误报为「未做」，已更正）** | `public/schema/kernel/CHANGELOG.md`（2026-10-20 `kernel_sidecar` 1.0.0；C-7 授权） |

---

## 六、W6 live 共享面窗口（另列，不在本批执行）

- **为什么另列**：W6 live 需要 attach 共享核 4096 / 桥 8770 并可能触发 lease 切换，属 §4.15 共享面；必须 `cross-branch-coordination` 通告 + ack + 错峰窗口。
- **最小窗口前置**：① B7 稳定门（CPU/append 等）结论或明确豁免；② 共享核/桥 owner 与版本确认；③ offset 实例（非 baseline）；④ B-04 补齐方案（attach 用例）；⑤ 单轮 ≤5min；⑥ 器械自检 + 红先证。
- **本批结论**：**W6 live = 当前不可判定**；不得以 W6 静态/逻辑复核替代。

---

## 七、回滚点

1. 代码回滚 = git 工作树（前批变更档登记）；本批未改产品代码，无需代码回滚。
2. 契约回滚 = `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0 保留（已 Geass 落盘）；如需回退按 s0601。
3. 证据回滚 = 删除 `test_reports/f36/w0/**`（本批新增，无资损）。
4. 锚点回滚 = 本批只增 evidence；未改四锚（T3 后再回写）。

---

## 八、GN-004 审查 T3 回填

| 项 | 值 |
|---|---|
| subagent_type | `GN-004` |
| description | W0-INFRA f36 W7 文书 + 交付前审查 T3 |
| actual agent id（task 工具返回，逐字） | **`ses_e6b36d9e3ffeGSZ62S78GrM7W7`** |
| 结论 | **阻断（有界 BLOCKED）**——W7 文书面诚实，但交付面存在强制闭合结构缺失、事实错误、证据可采纳性未定 |
| 第二落点 | `.trae/documents/20261101_模块0_W0_INFRA_f27f34f36.md` |
| 状态 | 待续接（修后复审） |

## 十、GN-004 T3 发现（本批须修；f36 不得进入人类 final / W1-β 联合收口）

### P0（阻断）

- **P0-1 C-f36-4 未满足**：W7 闭合判据 = 锚点登记 + 加入 W1-β；四锚状态行与 `current-note` 七字段④ 登记均未做（`G6_REPORT.md:102` / `tasks.md:318`）。
- **P0-2 `b10_b12_full` 批次证据可采纳性未定**：`run.log` 显示实际停杀 guard + kernel（`kernelKilled=true` 三次），而指定窗口记录 `test_reports/f36/pre/window.md` **只有 B2-0 一条**且明写「不触碰共享核 4096 / 桥 8770 / guard」；`B0_design.md:715` 规定「无窗口执行 = 流程违规，结果不得采纳」。**须人类二选一裁定**：① 追认 2026-10-21 C-2「直接做」为等价窗口授权；② 不追认 → C-f36-6/7/8/10 证据回退为未闭合、须带窗口复跑。补充事实：共享桥 8770 owner 全程未变（pid 14816）；核已复原 4096。

### P1（须修）

- **P1-1 本文件初版事实错误**：CHANGELOG 实为**已登记**（`public/schema/kernel/CHANGELOG.md`），非「未做」；已在 §二/§五更正。
- **P1-2 `asOf` 契约语义冲突**：`kernel_sidecar.schema.json:51` 把 `asOf` 定为「freshness 判定唯一源」，而 `checklist.md:138` / OB-2 规定 blind 判定唯一源 = guard heartbeat；`lease.asOf` 仅核健康参考（guard 死时 lease 残留 → 假 fresh）。须 s0601 PATCH 或明确「lease.asOf = heartbeat 权威副本」。
- **P1-3 契约可验证性缺口**：CHANGELOG 声明的 `state=ready ⇒ 有效 actualPort + 活 pid` 未编码为 if/then/oneOf；全仓无读取该 schema 的契约测试（rules-3 §五）。
- **P1-4 C-f36-9 判据级 GREEN 超范围**：`b11_strict` 中核始终在 4096，所测为「投影篡改→重启回写 4096」，不是判据要求的「核在回退口 4097 时投影错仍按 lease 连通」；`kernel=null` 分支未测。
- **P1-5 C-f36-1 RED 对象替换未披露**：RED 观测对象 = offset40 实例自有核（pid 32440 / port 4124 / parent electron 26096），不是共享 4096；证明的是机制，对「共享核被杀」只是推断级证据。
- **P1-6 锚点不自洽未修**：`tasks.md:26`「T3=警示放行」残留；`note.md:39-40,47,❺-4` 停在 B0；`B0_design.md:4`「未落代码」。
- **P1-7 B-04 无补齐方案**（仅要素一行）；**P1-8 A-21 静态+动态零证据**；**P1-9 B 组逐案红先证落盘缺失**（O-8）；**P1-10 B-09 K2C 收窄为 target-session 未回写锚点**；**P1-11 `test_reports/f36/a|b` 目录不存在，证据索引与 checklist §六 系统性不对应**。

### GN-004 明示的放行条件（逐项）

1. 四锚状态行 + `current-note` 七字段④ 登记（C-f36-4）；
2. 人类裁定窗口授权（P0-2）→ 追认或回退 C-f36-6/7/8/10；
3. 更正 W7 事实（CHANGELOG）+ 判据三值重述（C-f36-9 降级、C-f36-1 分层标注）；
4. B-04 完整补齐设计（offset / 机判「核数=1」/ artifact / ≤5min）；
5. A-21 静态 + 动态 + 扫描面清单落盘；
6. 契约侧 `asOf` PATCH（s0601）+ 契约测试；
7. W6 live 端到端（共享面窗口协同）；
8. 锚点自洽修正（可与 1 并行）。

> **阻塞范围（GN-004）**：阻塞 **f36 一侧的 W1-β 联合收口**（f27/f34/f36 三方）；**不阻塞** W0 其他包（契约批 / f26/f28/f25/f29）派发。

---

## 九、三段交接

- **(1) 工程过程**：读 f36 spec/topology/tasks/checklist/note + B0 设计 + D15 ledger → 读 W6/W7 代码批（`G6_REPORT.md` / 变更档）→ 读 T0 DOC 前置包 `test_reports/f27/r9/doc/f36_w7_closeout_package.md` → 复核证据路径存在性（只读）→ 产出本 W7 文书 → 送 GN-004 T3。
- **(2) 交接状态**：**W7 文书面交付（本文件）；GN-004 T3 = 阻断（有界）**（`ses_e6b36d9e3ffeGSZ62S78GrM7W7`）；W7 锚点回写 / 人类 final 未完成；**f36 未闭合**。W6 live 另窗。
- **(3) 最终结果**：本批产出 = 本文件 + T3 审查结论（task_id 逐字见 §八）+ T3 发现与放行条件（§十）。**不宣称 f36 闭合、不宣称 W6/W7 完成。**
