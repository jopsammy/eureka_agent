# GB-B2 edge missing probes · design (S-A1 static)

> 状态：**设计/桩，未实现、未执行**。本目录不含任何 PASS 证据；B05-E12/E13/E15 仍为
> `BLOCKED(probe_not_produced)`。下次 live 批次实现后必须补 `selfcheck` + 红先证 + F40 证据。

## B05-E12 · 大文件（P-N3）

- **覆盖点**：`B05-E12`（f24 `new_missing`）。
- **触发路径**：offset 实例 `#/agents` → 真实 textarea 注入「用 write 工具写一个约 N MB 的文本文件到
  `<offset instance dir>/sandbox/big_probe.txt>`」→ agent 调用 write → 核 `part`/permission →
  目标文件 `size` + `SHA-256` → UI 呈现/持久化 → finally 清理。
- **判据（保留原语义）**：等值（文件内容 hash 与期望 hash 一致）、计数（write part 1 条）、
  结构（`permission` 行存在且 action∈{allow,deny} 可解释）、资源（写入期间 RSS/avail 断言）。
- **器械自检**：注入 nonce 核侧命中 >0；目标文件存在且 size>0；实例 pid alive。
- **红先证**：RED = 断言 1 字节不存在于文件（期望 AssertionError）；GREEN = 断言 hash 相等。
- **时间墙**：case ≤120s；step 30s；stall 30s；RSS<1GB；avail≥6144；finally 删除 `<instance>/sandbox/big_probe.txt`。
- **owner**：GB-B lead（下次 live 批）。

## B05-E13 · 账本高频（P-N4）

- **覆盖点**：`B05-E13`。
- **触发路径**：offset 实例内真实注入 N 轮（N 受 ≤120s 约束）→ U1 `events.jsonl` /
  `submission_events.jsonl` 行数增量与 seq 连续 → 无丢行/无重复。
- **判据**：计数（增量 = 预期事件数）、等值（seq 连续、无重复 id）、结构（append-only）、
  资源（RSS/avail）。
- **器械自检**：t0 行数基线 + t1 行数可复算；注入 nonce 命中。
- **红先证**：RED = 期望 seq 断层（AssertionError）；GREEN = seq 连续。
- **时间墙 / 清理**：同上；不触碰共享核/桥；只读账本，不重写。
- **依赖**：`chains/ledger_burst_probe.py` 实现 + 资源窗口；高频负载与共享账本影响需协同。

## B05-E15 · 处置规程（无脚本）

- **覆盖点**：`B05-E15`（registry = 无脚本 / 处置规程）。
- **性质**：不是可执行探针，而是**人工处置判据**：攻击/异常触发后按规程收敛到唯一终态。
- **登记口径**：无可机判 oracle → 执行判定只能 `UNDECIDABLE`（不得判 PASS）；
  人工判据 = 处置步骤逐条留痕 + 终态字段一致 + 无残留副作用。
- **owner**：GB-B lead + 人类终验。
- **不伪造 PASS**：本设计不产生任何执行判定。

## 文件

| 文件 | 用途 | 可执行性 |
|---|---|---|
| `file_big_probe.py` | B05-E12 设计桩；`--design-dump` 只输出设计 JSON，默认 `NOT_IMPLEMENTED` | 未实现（不得作为测试 PASS） |
| `ledger_burst_probe.py` | B05-E13 设计桩；同上 | 未实现 |
| `E15_disposition.md` | B05-E15 人工处置规程 | 无脚本 |
