# R15.5d · F2 修复轮 · 组级契约（冻结）

> 角色：**R15.5d F2 修复中层**（group lead）。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 人类授权：**Q-L2** 已批准（允许查 / 改 commit→DOM flush 路径）。本轮**只做 F2**，不启动 R16，不碰 E4b / IS / 共享面。
> 上游：`test_reports/r15_5c/R15_5C_REPORT.md`（机制定位 H4）、`test_reports/r15_5c/fix/README.md`（F2 设计草案）。

---

## 1. 本轮目标（单一）

把终态事件触发的 **fan-out（多条 store/事件通知 → 多轮整树渲染+布局）合并为单批**：
- 一次 `setFacts` / 一次 notify / 一次 render；
- 保留 f39 / V2 语义（completed/unknown 不合并、过期不调小、run 门不变）。

**不改**：`public/`、主进程、module12 dist、产品默认开关值（F1 的 nplus 默认不变）。

---

## 2. 冻结环境（与 R15.5c 逐字一致，禁止漂移）

| 项 | 值 |
|---|---|
| offset / tag | **65** / `dev-65` |
| 实例端口 | vite **5239** / cdp **9398** / api **23398** |
| 专属桥 / 隔离核 | **8775** / **23335** |
| 共享面（只读 attach，绝不重启） | **8770 / 23336 / 23333 / 4096** |
| 证据根 | `test_reports/r15_5d/**`（harness 副本已把 `r15_5c` 路径改为 `r15_5d`） |
| arm | `clean`（sessions 0 + 新 truth DB + `EUREKA_F02R9B_INSTRUMENT=0`） |
| 渲染层仪器 | `EUREKA_F02_INSTRUMENT=on`（marks 必需） |
| 模型 | `deepseek:deepseek-flash`（v47 纪律，禁止换） |
| 墙 | 单案 ≤120s / `--cases` 批 ≤215s / step ≤30s / stall ≤30s；无 retry 同号 |
| 清理 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；桥 `--stop`；核 `--stop`（仅实际占 23335 的记录 PID） |

---

## 3. 判据（红 / 绿）

```yaml
pre_fix_red:
  arm: clean（fresh provision，sessions=0）
  n_min: 6 valid                      # 下限 3；因分布双峰、n=3 的 p50 不稳定（harness 判 n_lt_5），实际取 n≥6
  assert: "D_DOM p50 > 300"          # 红先证：判据必须能红
  note: "R15.5c 同码实测 p50=441.1(n=7)/415.5(n=6)，本轮重证"

post_fix_green:
  arm: clean（fresh provision，sessions=0，同输入同档）
  n_min: 3 valid
  assert_all:
    - "D_DOM p50 <= 100"
    - "D_commit p50 不劣化（<= max(red D_commit p50, red D_commit p95)）"
    - "post_idle 不劣化（clean 臂 F02R9B=0 ⇒ 天然 null，记 null_reason，不作绿证；不得伪造 0）"
    - "attr_term / attr_state 仍为终态；completed/unknown 不得合并；过期值不得调小"
  器械自检_每案:
    - "DOM 锚点命中 > 0"
    - "注入 needle 核侧可检索"
    - "端口 owner ∈ 自起树"
    - "raw/stages 非空（或五分量齐）"
```

**四值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`。前置不满足 → `BLOCKED`；观测未发生 → `UNDECIDABLE`。**不得把 BLOCKED/UNDECIDABLE 写成产品红/绿**。

**停手条件（冻结）**：F2 后 `D_DOM p50` 仍 `>300`，或需要跨契约 / 产品默认值 / module12 dist 改动 ⇒ 停手汇报，**不启动 R16**。

---

## 4. 写面（唯一授权，逐文件）

| 文件 | 允许区段 | 授权 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts` | 终态收口调用序（:260-373）——批处理边界 | R15 行（本轮补登记） |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts` | `notify` 批处理原语区段（add-only：`runFactsBatch`） | R15 行（f39 K 组已列，R15 取区段） |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts` | 旧 per-hook `onTerminal` 的 `apply()` 区段（:527-607） | R15 行（f39 K 组已列，R15 取区段） |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | 仅在 F2 必须改时；否则**不改** | R15 行（f27 B 组 / f39 K 组已列；R15 取 terminalFacts 消费区段） |
| `cherry-write-surface.md` | 追 R15 行 | 本轮任务明确要求 |
| 测试文件（同目录 `__tests__`） | 仅 R15 断言区段 | 见 R15 行 |

**禁止**：`public/`、主进程、module12 dist、产品默认开关（nplus / facts-store / flushSync 默认值）、`current-note.md`。

> **更正（GN-004 #7）**：串行回退路径（`EUREKA_TERMINAL_FRAME_SERIAL=on`）为**行为等价**而非逐字保留——`matched` 扫描前移、`import()` 先发起后 `await`；persist 顺序 / settle / clear 位置不变。

---

## 5. 回滚

- 两仓无 VCS commit ⇒ **改前备份**：`test_reports/r15_5d/backup/<file>.bak` + sha256 留痕。
- 回滚 = 备份覆盖原文件；禁止把 A/B 标志写进产品默认值。

---

## 6. 委派台账

| 节点 | 角色 | subagent_type | task_id | 交付 |
|---|---|---|---|---|
| D1 机制/扇出只读分析 | 叶 | `general` | 待回填 | `r15_5d/analysis/f2_fanout.md` |
| M1 红测（A_clean ≥3 valid） | 叶 | `general` | 待回填 | `r15_5d/arms/clean/**` + `red/` 汇总 |
| I1 F2 实现 | 叶 | `general` | 待回填 | 两文件改动 + 回归 + 备份 |
| G1 绿测（A_clean ≥3 valid） | 叶 | `general` | 待回填 | `green/` 汇总 |
| V1 独立复核 | 独立 | `GN-004` 或 `general` | 待回填 | `r15_5d/review/` |

> 拓扑复核：M1 与 D1 并行（M1 重装置、D1 纯只读）；I1 依赖 D1 设计 + M1 红证；G1 依赖 I1；V1 依赖 G1。M1→I1→G1 串行（同一重栈，§4.16）。
