# f37-anchor-discovery · Checklist（证据面：闭合判据 ↔ 独立证据 / 双通道 / 硬闸门 / 停手条件）

- 日期：2026-11-13
- 作者：PRE 批四锚叶 SPEC（general，叶角色）
- 性质：**执行前证据锚点**。本批不跑 dev/live；**本文件不产生任何 PASS**。
- 口径：每条判据必须能回答「独立证据在哪 / 谁能复算 / 若未测该写什么四值」。缺一项即「未闭合」。

---

## 0. 使用规则（先读）

1. **不得预填 PASS**：未跑 / 前置不满足 / 观测面缺失 ⇒ 分别写 `未测` / `BLOCKED(reason)` / `UNDECIDABLE(reason)`。
2. **超时 ≠ 空**：`timeout` 不得写成 `0 条` / `False` / `[]`（AGENTS §4.13 v46）。
3. **判据先红后绿**：新增/修改判据必须先证明能红（RED 反事实抛 `AssertionError`），再证明能绿；两跑成立才判「非恒真」。
4. **器械自检**：每案先证明观测动作确实发生（锚点命中数 >0 / 注入可检索 / PID/端口一致 / reload `timeOrigin` 变化），否则只能 `UNDECIDABLE`。
5. **唯一测试入口**：一切正式执行/复跑/取证经 `test_reports/_harness/test_entry_adapter.py`；证据九件套齐全方可 PASS。
6. **诚实边界**：实测 / 外推 / 不可达必须分列；1e8 不得写「实测」。

---

## 1. 闭合判据 ↔ 独立证据映射

> **口径注（2026-11-16）**：§1 = **PRE 基线**（判据定义与 PRE 证据）；**LAND 现行状态以 §11 为准**。§1「当前状态」列已就 LAND 已执行项补注，但仍保留 PRE 基线口径；两者冲突时以 §11 为现行。

| 判据 ID | 断言（可机判） | 独立证据（真实路径 / 期望落点） | 复算方式 | 当前状态 |
|---|---|---|---|---|
| **PRE-F1** | ROOT 32B 翻转 1B 后重开 ⇒ 显式错误或 `state != ready`；不得 `ready/verify ok` | `prebatch/evidence/runs/20261113_prebatchFIX_g6_131948/root_mismatch/**` + `probe_results/root_mismatch/root_mismatch.json` | 独立核验叶复跑；观测 `attach_error_code/state/verify.ok` | **修复已落 + F40 PASS**（`CUI-E-213`；写回后 ready + verify ok）；**独立核验 PASS（G-1 残留）**；**GN-004 第三轮 PASS** |
| **PRE-F2** | 删 `object_oid` blob ⇒ `verify.ok=False` + `missing_content`；写回复原 | `.../cas_missing/**` + `probe_results/cas_missing/cas_missing.json` | 复跑 + CAS 事实核对 | **修复已落 + F40 PASS**（`ok=false, missing_content=["a0.md"]`）；**独立核验 PASS（G-5 低风险残留）**；**GN-004 第三轮 PASS** |
| **PRE-F3** | ghost root ⇒ 非 ready/显式错误；registry 删除 ⇒ 回退 journal head（root/seq 一致）或 UNKNOWN；**禁止 seq=0** | `.../checkpoint_bad/**` + `probe_results/checkpoint_bad/checkpoint_bad.json` | 复跑 + registry/journal 对照 | **修复已落 + F40 PASS**（ghost→`CUI-E-304`；journal head seq=2，新 ckpt seq=3）；**G-2 已独立闭合**；**GN-004 第三轮 PASS** |
| **PRE-F4** | partial（`coverage=partial`；半片 `ShardManifest` 归 WP-06）⇒ 读侧 `not_ready=True`；complete ⇒ `False`；`read_entries()` 受 guard（partial→`CUI-E-900`、无 checkpoint→`CUI-E-901`、complete 放行）；`tree.entries` 保持 f38 兼容 | `.../reader_not_ready/**` + `probe_results/reader_not_ready/reader_not_ready.json` | 复跑 + 三态对照（partial/complete/no-checkpoint）+ guarded 读入口 | **修复已落 + F40 PASS**；**G-3 受 guard 入口已独立闭合**（余量：`tree.entries` 可绕过）；**G-4 留待 WP-06**；**GN-004 第三轮 PASS** |
| **PRE-F5** | f38 定向回归不破既有正常路径 | `runs/20261113_f38regression_g6_132012/f38_regression/result.json`；独立 `prebatch/verify/runs/verify_f38_g6/**` | 复跑同 pytest 子集 | **F40 PASS**（`103 passed, 37 subtests passed in 25.54s`，exit 0，`orphans=[]`）；**独立核验 PASS**（27.73s）；**GN-004 第三轮 PASS** |
| **PRE-G2** | registry+journal 双丢、ROOT 保留 ⇒ 不得 `ready+seq=0`；须显式非 ready + reason（`root_pointer.stale`）；写回 registry 复原 | `.../checkpoint_double_loss/**` + `probe_results/checkpoint_double_loss/checkpoint_double_loss.json` | 独立复跑 + 消融（打桩回修复前坏态） | **修复已落 + F40 PASS**（`degraded, seq=0, reasons=["checkpoint_registry_unresolved"]`）；**独立核验闭合（含消融承重）**；**GN-004 第三轮 PASS** |
| **PRE-G6** | registry 最新行缺 root/manifest：journal 完好 ⇒ 重建 head（ready seq/root 一致）；journal 也删且 ROOT 在 ⇒ `degraded` + reason；写回复原 | `.../checkpoint_registry_rootless/**` + `probe_results/checkpoint_registry_rootless/checkpoint_registry_rootless.json`；独立 `prebatch/verify/runs/verify_g6_special/**` | 独立复跑两注入（A journal 完好 / B journal 也删）+ 消融（修复前坏态重现） | **修复已落 + F40 PASS + 独立核验闭合（含消融）**（A：seq=2/root 一致；B：`degraded` + `checkpoint_registry_unresolved`）；**GN-004 第三轮 PASS** |
| **C-AD-1** | 任意路径（非注册前缀、非 `.md`、`.eureka/` 类）声明锚点可发现；5 份 F701 回归 | WP-03/04 证据目录 + 语料对照 | recall 表 + 前后对照 | **LAND：PASS（WP-04/03/02/06）**（现行见 §11） |
| **C-AD-2** | 稳态检测 O(1)；范围诊断 O(log A+k)；1e5 无 O(N) 热路径 | WP-03 `result.json` + `EXPLAIN` 输出 | fullscan/indexed 比 >5 两跑；`SEARCH ... USING INDEX` | 未测 |
| **C-AD-3** | 改一个文件只处理 Δ（可观测计数） | WP-03 Δ 计数 | `processed == Δ` | 未测 |
| **C-AD-4** | 回绕/降级/失联显式四值；无静默 FRESH | WP-05 四值矩阵 | 状态×case 表 | 未测 |
| **C-AD-5** | 发现只产候选；无 Homura 正式化不影响闭合 | WP-04/08 pending→preflight | pending 引用即拒绝 | 未测 |
| **C-AD-6** | MMR 追加 O(log A)；1e3 不再 6s 级 | WP-03 MMR 对照 | 5000 叶 ms 级 + 旧 Merkle 对照 | 未测（原型实验已 PASS，产品未落） |
| **C-AD-7** | 索引可删重建；O(N) 且断点续读 | WP-06 resume 证据 | `final==unique==N`、`dup==0` | 未测 |
| **C-AD-8** | Homura 停摆时 A2/A3 仍发现（覆盖率降级但不为零），标 DEGRADED | WP-05/08 停摆注入 | 候选 >0 + 状态 DEGRADED | **LAND：PASS（状态层）**；停摆注入 / D1–D8 真实检测与恢复 → WP-08（现行见 §11） |
| **C-AD-9** | 8 态 + 40 合法 / 16 非法；表外拒绝且不写状态 | WP-01/05 迁移执行器单测 | 56 有序对表驱动 | **LAND：PASS（状态层；WP-05 strict）**（现行见 §11） |
| **C-AD-10** | `not_ready` 五值契约：半片 ≠ 完整；超时 ≠ 空 | WP-03/06 三对照 | 红先证（半片当完整必红） | 未测 |
| **C-AD-11** | watcher-only 永不 FRESH；停机窗口 STALE/DEGRADED | WP-05 四值矩阵 | 停机 50 变更 case | 未测 |
| **C-AD-12** | D1–D8 每类闭环；PRE-F1..F4 销号 | WP-05/08 8 案 + PRE 证据 | 检测→隔离→来源→状态→恢复 | **LAND：PASS（状态层）**；D1–D8 真实检测 / 恢复 → WP-08（现行见 §11） |
| **C-AD-13** | 非 Homura 的 `.anchors` 写 = 0；三条直写路径退役 | WP-04/08 审计 | 代码扫描 + 审计断言 | **PARTIAL**（D2 `.anchors`=0；三条直写路径未全证） |
| **C-AD-14** | 让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 四指标探针 | 四项同时成立才可声明 | **PASS（product I/O；人类 2026-11-16 确认；preempt 0.62–0.69ms/slice 24–27ms/RSS 82–102MB/ratio 0.93–1.07；CPU-spin 2.06–2.64 残差）**；[V] 显式接受 CPU-spin 残差；SOFT_BLOCK 以本裁决关闭 |
| **C-AD-15** | 多写者零静默丢写（单写者/CAS 调用方；非无条件）：`accepted==applied+explicitly_rejected`（幂等重复单列） | WP-07 两写者 + naive RMW 反例 | 计数等式 + 反例红先证 | **PASS（判据；GN-004 R4）** |
| **C-AD-16** | 可观测 8 态全覆盖（含 INITIALIZING/DRAINING）；healthz O(1) | WP-08 状态表 + healthz 耗时 | 表覆盖 + 计时 | **LAND：PARTIAL（4/8 producer）**；healthz O(1) PASS；INITIALIZING/DRAINING 等无内部 producer（现行见 §11） |
| **C-AD-17** | 1e6 硬 / 1e7 best-effort / 1e8 本机不可达；标注诚实 | WP-03/06 实测/外推分列 | 分列表 + 1e8 禁止「实测」 | **LAND：PARTIAL**；1e6 仅 WP-03；WP-06/08/09 未跑；1e8 不可达（现行见 §11） |
| **C-AD-19** | 顺序两实例+锁关闭反事实（W-VERIFY-1）：GREEN=开锁+reload、A close 后 B open，持久 `mmr_state.leaf_count`==并集（空库 **40** / seed **41**）、root/行真值一致；RED=lock off+reload off、A/B 均先 open 后写，seed=**21**；CONTROL=仅 reload 开=**41**（GREEN 承重）；开锁第二写者 busy（`IDX-E-BUSY`/`CUI-E-206`，构造即取写锁、无只读并发实例）；不承诺真实并发多写者；R4 跨片 2PC 残差 | WP-07/08 | 两实例 RED/GREEN + CONTROL + busy + 独立核验（`impl/wp07/cad19/**`） | **PASS（判据；GN-004 R4 CAUTION-PASS；待人类 [V]）** |
| **C-AD-18** | ROOT↔journal digest 不一致 ⇒ 非 ready / 显式 `stale`；未实现前不得宣称「registry 缺失 + ROOT 篡改」组合 fail-closed | WP-08 注入 case（G-7）+ `root_pointer.stale` + 消融 | 注入 + 观察 + 反事实 | **LAND：PASS（非 ready）**；`root_pointer.stale=null` 残差（G-7 经 WP-08 注入达非 ready；现行见 §11） |

> 说明：C-AD-6 的 **MMR 原型**已有 E4 PASS（`experiments.md` §1），但**产品实现尚未落地**，故产品判据仍为「未测」。
> PRE 行口径：实现侧 6 案证据已落（F40 `PASS`）；**独立核验三轮均已通过**（原 4 案 + G-2/G-3/G-6 独立闭合，G-6 含消融）；**GN-004 第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**——仍不据此写「整体闭合」；人类 [V]/WP-01 未开。
> 〔旧态引文 ①〕2026-11-13 12:35 四行状态均为「**待取证**（`prebatch/evidence/` 目录未出现）」；该表述已作废，保留引文以回溯。
> 〔旧态引文 ②〕2026-11-13 12:49 本表为 4 案（`run_id=20261113T044425Z_41076`）；后补 G-2/G-6 形成 6 案最终轮 `20261113T051949Z_28508`，保留引文以回溯。

---

## 2. 通道 A：过饱和机械化测试（设计；本批不执行）

### 2.1 分层覆盖（L0–L5）

| 层 | 对象 | 设计用例（落地 WP） |
|---|---|---|
| L0 静态契约 | `public/schema` 5 类契约 | 合法/非法载荷双通过/双拒绝；同 fixture 双喂等价；`op` 非法拒绝；`rename` 缺 `from` 拒绝；`delete` 缺 `before_hash` 拒绝 |
| L1 进程内逻辑 | 状态机 `transition()` | 56 有序对表驱动；`STALE→FRESH` 必拒；`DRAINING→FRESH` 必拒；`QUARANTINED` 无授权迁出必拒；`torn_tail` → DEGRADED、`corrupt` → QUARANTINED |
| L1 | 幂等/去重 | 同 payload 二次提交只落一次；异 payload `CUI-E-303`；rename 不改幂等键 |
| L2 跨进程契约 | 桥 ↔ CUI ↔ HTM1 | `ChangeRecord` 映射等价；`(path, content_oid)` 连接键；双投影水位差 |
| L3 真实进程集成 | CUI runtime / sqlite | WAL/NORMAL/批提交；reverse 分段 256KB；崩溃恢复 `integrity_check=ok`；半片 `not_ready` |
| L4 全栈黄金路径 | 变更→索引→注入 | 1e4：改 1 文件 → 可注入 ≤100ms；recall=1.0；delete 消失；5 份 F701 可见 |
| L5 故障注入 | D1–D8 | 8 类灾难各 ≥1 案（RED+GREEN+恢复+器械自检）；overflow `count==0`；registry 丢失；CAS 缺失 |
| L5 | 并发/资源 | 两写者 20/20；naive RMW 反例必红；RSS<1GB / avail≥6144MB 断言 |

### 2.2 红先证与器械自检（每案必填）

- 每案记录：`red_ok`（反事实断言必 `AssertionError`）、`green_ok`（正向通过）、`judge_discriminating`、`machinery`（动作发生证据）。
- **严格口径**：`redfirst_all_non_tautological` 需 RED+GREEN **同时成立**；仅 RED 成立时写「red-only 有区分力」，**不得写「判据非恒真」**（修正 `VERIFY_LIFE` D4 #11）。
- 已知历史口径：8 案 `judge_discriminating=8/8`，严格两跑 `6/8`（`root_mismatch`/`checkpoint_bad` 因产品红无 GREEN 侧）。

### 2.3 执行纪律

- 唯一入口 F40；`case ≤120s`、`whole ≤300s`（>120s ≤300s 需 `--approved-overrun --approval-ref`；>300s 需人类特定轮授权）、`step/stall 30s`、`RSS<1GB`、`avail≥6144MB`、finally 清理。
- 无窗（`creationflags=0x08000000` / `windowsHide`）；禁直跑 vitest/playwright/探针。

---

## 3. 通道 B：机械活测（MDLT）——本批 `BLOCKED(no_dev_live_boundary)`

> **明确结论：本批不跑 dev/live；通道 B 状态 = `BLOCKED(no_dev_live_boundary)`，不得写成 PASS，也不得写成 FAIL（产品未被观测）。**

### 3.1 为什么本批不能跑

- PRE 批铁律：不跑 dev/live、不重启共享核/桥、不弹窗（组契约 §0/§1.2）。
- 本四锚为**执行前锚点**，通道 B 属落地后的行为验证面。

### 3.2 落地后的触发路径（设计）

| # | 触发 | 前置（机判） | 断言链（逐环机判） |
|---|---|---|---|
| B-1 | 注入提示词触发「锚点发现」查询 | 实例归属/端口三源/agent API 200/madoka=true/`#/agents`/provider=deepseek-flash/textarea>0/free≥6144MB/RSS<1GB | 提示词 → 注入段含目标 anchor_id → 会话响应引用正确 path → 注入段版本头 `coverage=complete` |
| B-2 | 改一个文件后再次注入 | 同上 + 基线 FRESH | `processed==Δ` 计数；注入段仅该锚点变化；`q_event≥q_write≥q_effect` |
| B-3 | 关 watcher / 模拟停机窗口 | 同上 | 状态显示 `DEGRADED` 或 `STALE`；注入面标「可能不完整」；**不得显示 FRESH** |
| B-4 | 半片冷启动中途注入 | 同上 + manifest `partial` | 注入面表达「第 N 片未就绪」；**不得表达「没有锚点」** |
| B-5 | Homura 停摆注入 | 同上 | 候选入 pending；闭合 preflight 拒绝引用非 FRESH；无 `.anchors` 直写 |

### 3.3 机判判据（禁开放描述）

- **等值**：注入段 `anchor_id` 集合 == 预期集合（逐 id）。
- **计数**：`not_ready_count` / `timeout_count` / `processed` / `pending` / `quarantine` 精确计数。
- **结构**：状态字符串 ∈ 8 态；manifest `status` ∈ 5 值。
- **不得**使用「看起来正确」「基本一致」类判据。

### 3.4 器械自检（通道 B 恢复时必填）

- 注入类：注入内容在核侧可检索；DOM 锚点命中数 >0；reload 类 `timeOrigin` 变化 + `nav_type=reload`；进程类 PID/端口 owner 一致（IPv4/IPv6 双栈全 owner 去重）。
- 任一自检不成立 ⇒ `UNDECIDABLE`，不得报产品红/绿。

---

## 4. 硬闸门（任一未过 = 不得闭合）

| 闸门 | 条件 | 判据 |
|---|---|---|
| **G-PRE** | PRE-F1..F4 + G-2/G-6 全销号 | 红先证 + 恢复 + 器械自检 + f38 回归；证据在 `prebatch/evidence/**`。**当前：6 案实现侧 F40 PASS + 独立核验 PASS（G-2/G-3/G-6 闭合，含消融）；GN-004 第三轮 PASS ⇒ 技术+治理门已过；人类 [V]/WP-01 契约门未开** |
| **G-CONTRACT** | WP-01 契约经 s0601 MINOR 冻结；**启动前补齐 F-7（独立集推导）与 F-8（WP-03..08 点级 brief）** | 合法/非法双通过双拒绝；双喂等价；CHANGELOG；F-7/F-8 产物可复核 |
| **G-STATE** | 8 态 + 40/16 迁移 + I-1..I-10 可机判 | 表驱动 + 迁移执行器单测；I-4 盖章字段存在 |
| **G-NOFAKE** | 无静默 FRESH / 无直写 `.anchors` / 无 BLOCKED→PASS | 审计断言 + 代码扫描 |
| **G-TEST** | 双通道设计完整；本批通道 B 显式 BLOCKED | 本文件 §2/§3 |
| **G-GN004** | 四锚 + 证据经 GN-004 完整读取 | **通过（第三轮 PASS；HARD=0 / SOFT_BLOCK=0）**；观察项已处置 |
| **G-HUMAN** | 人类 `[V]`（16 项裁决 + 启动判定） | 选择题裁决记录 |
| **G-G2** | 主线程 G2 closeout（允许断面） | `current-note.md` 七字段同步；本批 N/A |

---

## 5. 独立核验 / 盲审

| 项 | 要求 |
|---|---|
| 独立核验叶 | 不采信实现叶自述；只读代码 + 独立复跑；四值结论；写 `prebatch/verify/**` |
| 复算输入 | 给独立方最小上下文 + 可复算输入（case 命令/语料/期望映射），**不预告知结论** |
| GN-004 | 完整读取四锚 + `.trae/documents/` + note，不得限读；限读即触发执行者合规告警 |
| 人类活测 | 只做机器不可替代部分（观感/体感/价值裁决），不重复机器可验证功能 |

---

## 6. 停手条件（任一触发即停）

1. 任何无代码级时间墙的测试、或未获批超墙（>5min）——**第一等工程事故（P0）**：立即停手、保留 partial 证据、上报，不得报红/绿。
2. 资源：本进程 RSS >1GB 或系统 avail <6144MB → 停手，不叠加负载。
3. 观测动作未发生（器械自检失败）→ `UNDECIDABLE`，不得判产品红/绿。
4. 发现「半片被当完整」「超时被当空」「BLOCKED 被写成 PASS」→ 立即停并登记红线。
5. 需要改 `public/**` / `.anchors/**` / `.eureka/**` / 根 `AGENTS.md` / `current-note.md` 而无授权 → 停手请示。
6. 契约字段缺口 → 回 WP-01 走 s0601，**不得就地在实现里加字段**。
7. 跨支线共享面冲突（核/桥/端口/写面）→ 按 `cross-branch-coordination` 协同，不得单方强推。

---

## 7. 不得写成 PASS 的清单（本批）

| 项 | 只能是 |
|---|---|
| PRE 行（GN-004 第三轮 PASS） | `修复已落 + F40 PASS + 独立核验 + GN-004 PASS`（不得写「整体闭合 / 已启动落地」；人类 [V]/WP-01 未开） |
| 通道 B（MDLT） | `BLOCKED(no_dev_live_boundary)` |
| 1e8 真实文件全量基线 | `不可达`（仅外推/外部语料） |
| PRE-F4 的 `not_ready` 产品面（无契约时） | `UNDECIDABLE` |
| 未实现的 `integrity_check` / per-shard manifest / 持久 pending | `BLOCKED` / `DESIGN-ONLY` |
| 「设计已定形」 | 不得写成「已实现」 |
| 「两个失败案 RED 成立」 | 不得写成「判据非恒真（两跑）」 |

---

## 8. 逐项验收表（执行时勾选；当前一律未勾）

### 8.1 四锚自身（本批）

- [x] `spec.md` 保留原设计 + §13 实现定形（8 态/40·16/not_ready/D1–D8/C-AD/PRE/16 裁决）
- [x] `topology.md` 含工作图/点级矩阵/写面/冲突/独立集/委派/窗口/回退
- [x] `tasks.md` 含 PRE + WP 任务、三值状态、台账、PRE-G2-CLOSEOUT=N/A
- [x] `checklist.md` 含判据↔证据、双通道、硬闸门、停手条件
- [x] `note.md` 三段交接 + 七字段 + 四锚已读 + ADR + 残差
- [x] 全部文件中文、日期 2026-11-13、`[设计建议]` 与「现状事实」分离
- [x] 写面自证：仅 `.trae/specs/f37-anchor-discovery/**`

### 8.2 落地前（PRE 门）

> 当前状态：PRE-F1..F5 + G-2/G-6 已取得 F40 `PASS`；**独立核验已闭合**（G-2/G-3/G-6，G-6 含消融）；**GN-004 第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**；技术+治理门已过。**人类 [V] / WP-01 契约门未开**，最后一项不勾。

- [x] PRE-F1 红先证 + 恢复 + 器械自检 + f38 回归（独立核验闭合；GN-004 PASS）
- [x] PRE-F2 同上（独立核验闭合；GN-004 PASS）
- [x] PRE-F3 同上（独立核验闭合；GN-004 PASS）
- [x] PRE-F4 同上（含 `not_ready` 三态对照 + `read_entries()` guard；独立核验闭合；GN-004 PASS）
- [x] PRE-F5 f38 回归（103/37，四轮可复现；独立核验闭合；GN-004 PASS）
- [x] PRE-G2 双丢 fail-closed + 恢复（独立核验闭合；GN-004 PASS）
- [x] PRE-G6 rootless 两注入 + 恢复（独立核验闭合（含消融）；GN-004 PASS）
- [x] VERIFY 独立复跑（不采信自述；已闭合）
- [x] GN-004 第三轮通过（PASS）+ 第一/二轮观察项处置（F-1..F-15；F-7/F-8 标 WP-01 前补齐）
- [ ] 人类判定「是否可启动 Homura's Gun 落地」= 是 + 理由（**未开**）

### 8.3 落地段（已执行；LAND 审查完成（[V] 已接受））

> 落地已执行（WP-01..09）；以下勾选代表**全包闭合**，尚未满足（**人类 [V] 已接受（带残差）；LAND-G2 done；不可全包闭合**，见 §11 / `tasks.md §7`）。

- [ ] WP-01..08 各自验收（见 `checklist.md §1` 与 `tasks.md §2`）
- [ ] LAND-VERIFY + LAND-GN004 + 人类 `[V]` + LAND-G2

---

## 9. GATE-200MB R4.2（2026-11-15，独立升级 + quiet 门修订；WP-03）

> 来源：`landing/GL_B/WP03/GATE_200MB/{GATE_200MB_REPORT.md,gate_proposal.json,checklist_addendum.md}`；GN-004 **round 7 PASS**（R4 BLOCK → R4.1 修正 → R4.2 定稿）；OPEN-1/OPEN-7 关闭；旧 `RSS<200MB` / `5ms` 原文保留为历史，不静默改写。
> **性质**：quiet 门是**测量门**；产品门 Stage 2 8.0 / D1/D2/per-shard/raw/cold **一字未动**。

| ID | 指标 | 门 | quiet 8 跑实测 | 说明 |
|---|---|---:|---:|---|
| G-1 | D1 shard row store | ≤215MB | **207.211** | +3.76%；cross 208.02 |
| G-1b | D2 total data_dir | ≤300MB | **289.98** | +3.46%；cross 294.30 ⇒ OPEN-13（1.94%） |
| G-2 | per-shard working set | ≤27MB | **25.992** | +3.88%；cross 26.09 |
| G-3 | raw hot RSS | ≤235MB | **207.54** | +13.23%；cross 214.46 |
| G-4 | cold working set | ≤200MB | **49.72** | cross 56.25 |
| G-5 | Δ100 mixed（`delta`） | Stage 1 ≤5 / Stage 2 ≤8.0 | **median 5.831**；run-median max **7.312**；sample max 8.33（尾刺） | **Stage 1 FAIL（历史）**；**Stage 2 PASS** |
| G-6 | query / segment | ≤100µs / ≤5ms | 33.0µs / 0.64ms | cross 35.4µs / 0.690ms |
| G-9 | router 直测 | Σfiles == D2 ±1% | **PASS**：27 文件、0.0%、absent=[] | 禁 D2−D1 残差 |

### 9.1 quiet 测量门（R4.2；D-T5）

| | 旧 | 新 |
|---|---|---|
| 判据 | `build <35s`（墙钟） | **CPU pre/post <20% ∧ build ≤70s ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活** |
| 性质 | 环境准入 | 环境准入（**产品门未动**） |

- 依据：build 进程 CPU **33.9s**；历史 25.5–34.75s；8 跑 CPU pre **12.5–19.0%**、build **52.8–68.8s**；磁盘 405/540/590MB/s（构建 523）；真实写 **1.14GB**（3.8GB 为 system-wide）。
- **未归因**：墙钟 1.5–2.5× 历史；差值未单独归因。
- **M17**：G-1..G-6 门输入取 M15-admissible quiet 跑；非 quiet 只作 cross-check。
- **接受集**：8 跑（7 跑严格 M15；r1 post 24.7% ⇒ OPEN-15）；median **5.831**（7 跑 5.914）/ run-max 7.312 均过 8.0。

### 9.2 Stage 2 / 闭合前置

- **Stage 2 8.0 PASS**：8 跑 CPU-quiet soft-on，median **5.831**、run-median max **7.312**；sample max 8.33 单列不入；独立 6.580 cross-check。
- **运行包线**：仅 CPU-quiet；争用窗 8.300/8.864 >8.0 ⇒ **R-WP03-LOAD**。
- **闭合前置（缺一不得闭合）**：① 残差入记录（COMPACT / LOAD / OPEN-13 / OPEN-15 / OPEN-16 / 历史门）；② **OPEN-13 处置**（D2 按 ≥3 quiet 跑 289.98；2% 规则适用性）；③ 通道 B **`BLOCKED(no_dev_live_boundary)`**；④ **不得写 Stage 1 5ms 达标**。
- **G-8**：soft on/off 1e6 mixed **8.300 vs 11.948（−31%）**；delete-only **−59%**；独立核验。
- **Stage 3**：二次呈裁；不得把「接受红」写成闭合。
- **已闭合（2026-11-15，Stage 2）**：`ledger=closed_stage2`；残差 COMPACT/LOAD/OPEN-13/15/16 已入；通道 B `BLOCKED`；Stage 1 5ms 历史 fail；**WP-07 gate allowed**。

### 9.3 WP-09（pack on）

| 判据 | 证据 | 状态 |
|---|---|---|
| 1e4 Δ100 median ≤50 | R3 5/5 **38.9494/43.6423/43.5048/41.4107/49.6005**；rerun **47.5483**（1/6 >50） | **PASS（判据）** |
| V3 pack off | 56.9–71.1 >50 | 非产品门 / scope 残差 |
| f38 / crash | 103/37；1000/1000、seq1、integrity ok | PASS |
| 闭合 | GN-004 汇总 + 人类 [V] | **未闭合；`can_close=false`** |

---

## 11. LAND 状态（2026-11-16，现行；§1 为 PRE 基线）

| C-AD | 状态 | 备注 |
|---|---|---|
| C-AD-1..7 | PASS | WP-04/03/02/06；WP-02 持久化口径 |
| C-AD-8/9/11/12 | PASS（状态层） | WP-05 strict；D1–D8 真实检测/恢复 → WP-08 |
| C-AD-10 | PASS | WP-03/06 not_ready |
| C-AD-13 | PARTIAL | D2 `.anchors`=0；三条直写路径未全证 |
| C-AD-14 | PASS（product I/O，人类 2026-11-16 确认） | CPU-spin 2.06–2.64 残差；[V] 显式接受；SOFT_BLOCK 以本裁决关闭 |
| C-AD-15 | PASS（单写者/CAS） | 非无条件多写者 |
| C-AD-16 | PARTIAL（4/8） | WP-08 |
| C-AD-17 | PARTIAL | 1e6 仅 WP-03；06/08/09 未跑 |
| C-AD-18 | PASS（非 ready） | `stale=null` 残差 |
| C-AD-19 | PASS | 顺序两实例+锁关闭 |

> C-AD-14：人类 **2026-11-16** 明确确认 during=产品 I/O；CPU-spin 2.06–2.64 为接受残差；LAND-GN004 SOFT_BLOCK 以本裁决关闭。
>
> **LAND-HUMAN**：2026-11-16 [V] 已接受（带残差）；**LAND-G2 = done**；`current-note` 已同步；不宣称全包闭合。
