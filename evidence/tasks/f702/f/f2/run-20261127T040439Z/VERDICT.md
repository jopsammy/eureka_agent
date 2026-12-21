# 面-E · F2 八段计时 — VERDICT

> run-scoped: `test_reports/f702/f/f2/run-20261127T040439Z/`
> 判据：child-stop 场景八段（click→main→bridge→kernel→terminal→store→commit→DOM）Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`
> **四值：`UNDECIDABLE`**（八段不可得 / 观测未成立；按 prereg fallback 归 UNDECIDABLE，不写 PASS/FAIL）

## 一、为什么不判 PASS/FAIL（取证）

现有全部实证装置（R18 / r17add child-stop harness）只提供下列时间点：
- `click`（t_stop / t_decide）✓
- `DOM`（t_ui）✓
- `kernel terminal`（DECOMP `A_kernel` 段边界）✓
- `renderer eureka:cluster-terminal event`（t_event；仅 root arm 有 `B_bridge`）✓

**缺**：`main(click→main)`、`bridge-recv`、`kernel-recv`、`store-update`、`commit`（8 段中缺 5 段）。

- R18 `DECOMP.json` 的分段是 **3 段**（`A_kernel` / `B_bridge` / `C_render`），其 `D_total = A_kernel+B_bridge+C_render` 由构造恒等——**不是**题述 8 段 Σ，用它当 Σ 属**伪造通过**，禁止。
- child-stop `samples.jsonl` 关键字段：`t_stop/t_ui/D_total/identity_ms`（`A_ker/B_render` 部分行 null）——同样不含 store/commit/bridge-recv。

证据：`instrument_audit.json`（逐字段核对：R18_FIX_ROOT / R18_FIX_CHILD2 samples schema + DECOMP.json + stop_pilot_unfixed_r18.py + f702_f2 manifest）。

## 二、四值归并

- 前置（dev-16 full 隔离 healthy）成立；
- 观测动作（8 段计时）**无法发生**（器械缺段）⇒ 器械自检不成立 ⇒ **`UNDECIDABLE`**。
- 不写 PASS（无 8 段 Σ）；不写 FAIL（未证明超门）；不写 BLOCKED（前置/资源并非阻塞主因，主因是器械缺口）。

## 三、解锁路径（供后续轮）

1. 在 child-stop 路径补齐 5 个缺失时间戳探针：main 进程收到 confirm、bridge 收/发、kernel 收 prompt、renderer store 合并完成、commit（DOM commit 时刻）。
2. 以真实 child-stop 采样（n 由 P0 冻结），逐样本算 8 段 Σ 与 D_total，按 `max(20ms,5%)` 判门 + 红先证两跑。
3. 器械补齐前，F2 不得判绿（本叶如实 `UNDECIDABLE`）。

## 四、三段交接

- **(1) 工程过程**：冻结 F2 prereg → 审计全部既有实证装置的分段 schema → 确认 8 段中缺 5 段 → 归 UNDECIDABLE。
- **(2) 交接状态**：F2 = UNDECIDABLE（器械缺口）；未跑重 child-stop 采样（无意义，输出不解 8 段判据）。
- **(3) 最终结果**：`instrument_audit.json` 在案；判据缺口 = 5 个时间戳；解锁 = 补探针后重跑。
