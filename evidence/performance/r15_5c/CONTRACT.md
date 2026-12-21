# R15.5c · 组级契约（中层冻结，2026-11-18）

> 角色：R15.5c 新中层（group lead）。本文件 = 组级契约；**不自闭合**，最终验收归上级/人类。
> 纪律：G0（Zero/lelouch，中层参照）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 人类已批准 **Q-L1**（同栈 A/B）与 **Q-L2**（A_clean 仍 ≈350 时允许查/改 commit→DOM flush 路径）。

---

## 1. 组级目标（唯一问题）

**D_DOM（commit→DOM）的 359.5ms 是产品回归，还是污染/仪器放大？**
- 若 A_clean 回落 ~36–71ms ⇒ 污染/仪器主导，**不改产品**，给 R16 分臂要求。
- 若 A_clean 仍 ≈350ms ⇒ 产品路径；定位到代码路径（file:line），先红后绿最小修复。

## 2. 冻结口径（不得漂移）

| 项 | 冻结值 | 来源 |
|---|---|---|
| 分量 | `D_total / A_main / B_render / D_commit / D_DOM / post_idle`（+ `D_abort`） | R15 E14 `probe_r15_e14.py:213-228` |
| D_DOM | `t_ui − t_commit`（renderer epoch） | 同上 |
| A_clean | 新 `agents.db`（sessions 表清空）+ 新 truth DB；1–2 会话；`EUREKA_F02R9B_INSTRUMENT=0`；渲染层 `__eureka_f02_instrument=true`（否则 marks 缺失、D_DOM 不可测） | Q-L1 + f02Probe.ts:32-42 + E14 launcher:177-179 |
| B_storm | dev-64 现状数据（agents.db 199 sessions + E14 truth DB 90 sessions）；`EUREKA_F02R9B_INSTRUMENT=1` | E14 同态复现 |
| 样本 | 每臂 ≥5 valid（先定位，不要求 21）；不 retry | 任务书 |
| 同输入 | `--tier single`；同 harness / viewport / provider（`deepseek:deepseek-flash`） | 任务书 |
| 判据 | A_clean `D_DOM` p50 ∈ [36, 100] ⇒ 污染/仪器；≥300 ⇒ 产品 | §3 两跑制 |

## 3. 红先证（两跑制，每臂必先跑）

- RED：对 **期望值** 断言反事实——A_clean 断言 `p50 > 350`（期望 `AssertionError`）；B_storm 断言 `p50 < 100`（期望 `AssertionError`）。
- GREEN：正向断言实测落区间。
- 器械自检 4 项：DOM 锚点命中、注入核侧可检索、实例端口 owner ∈ 自起 PID 树、观测 raw/stages 非空。

## 4. 资源与写面

| 项 | 值 |
|---|---|
| offset | **65**：vite **5239**（2026-11-18 变更：5238 被第三方 `gsupservice.exe` 以 0.0.0.0:5238 持有、EACCES 10013；只改 vite，不改 offset/tag/其他端口；**不杀第三方**）/ cdp 9398 / api 23398；专属桥 **8775**（2026-11-18 变更：8773 被他支线 `kernel_potential_audit/wave1_baseline` 占用，不动他路）；隔离核 23335（领用前实测全 FREE） |
| 共享面 | 8770 / 23336 / 23333 / 4096 **只读 attach**，不重启不停 |
| 写面 | `test_reports/r15_5c/**`；产品代码**默认只读**（Q-L2 仅限已定位的 commit→DOM 路径，且先写 rules-6 变更档 + 登记文件:line） |
| 禁止 | 改 `public/`（命中即停手回人类）；改 `.trae/w1/e14/**` 证据；按名杀；跨支线清场 |
| 时间墙 | 单案 ≤120s；整轮 ≤300s；step ≤30s；stall ≤30s；F40 唯一入口；无 retry |
| 清理 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；桥 `--stop`；核 `--stop`；共享面 owner 前后同 |

## 5. 交付物（消费者 = 主线程 / 人类 / R16）

| # | 产物 | 落点 | 消费者 |
|---|---|---|---|
| 1 | A/B 数据（逐样本 + p50/p95） | `test_reports/r15_5c/ab_summary.{json,md}` | 主线程 / R16 |
| 2 | D_DOM 机制（3–5 可证伪假设 + file:line） | `test_reports/r15_5c/ddom_mechanism.md` | 主线程 / 修复叶 |
| 3 | 每结论红归因锚三件套 | 同上 | 独立复核 |
| 4 | 修复策略 + 红绿对比（若产品路径） | `test_reports/r15_5c/fix/**` | 主线程 |
| 5 | F40 九件证据 | `test_reports/r15_5c/evidence/**` | 复核 |
| 6 | R15 tasks/checklist/note 增补 | `.trae/specs/r15-stop-scope-identity/**` | 全局 |

## 6. 拓扑（本中层冻结）

```
R15.5c（中层）
├─ L1 静态机制勘察（只读）         → ddom_mechanism.md；与 L2 并行
├─ L2 harness 构建（无测量）        → _harness/** + boot/stop 冒烟；与 L1 并行
├─ L3 A_clean 实测（≤5 valid 样本） → ab_clean/**；L2 完成后串行
└─ L4 B_storm 实测（仅当需分臂量化）→ ab_storm/**；L3 后串行（单重栈纪律）
```

- 单重栈：L3/L4 **不得并行**（§4.16 规则 1）。
- L1 与 L2 并行（只读 + 新建目录，无共享写面）。

## 7. 停手条件

1. A_clean 一轮不能给出可判结论（器械自检不成立 / BLOCKED / UNDECIDABLE）。
2. 预计需要 ≥3 轮实验才能定位干净。
3. `avail < 6144MB` 或本进程 RSS >1GB 且无法降载。
4. 需改 `public/`、需重启共享核/桥、需跨支线清场。
5. 同一失败类别出现 2 次。

## 8. 与 R16 的关系

R16 **不启动**，直到：D_DOM 策略定干净 + 修复/红绿完成（若产品路径）或分臂要求冻结（若污染）。R16 门槛：n≥21、全 7 分量、干净/风暴分臂、`post_idle p95≤100`、HTML report。
