# review/C 可判读结论（PL 判读版）

> **对象**：`test_reports/f701a/tx/review/C/`（V2 落账 + C-1 锁的两跑探针）。
> **证据**：`evidence/TX1-REVIEW-C-PROBES/out/c1_c2.json`（RED 30 / GREEN 52、自检 4 项）、`evidence/TX1-REVIEW-C-RERUN/out/red_green.json`（契约套件复跑 14/21）。
> **结论**：`PASS（契约层，不含运行期主张）`。**未写 public、未冻结契约。**

## 一、它到底证明了什么（逐条）

| 裁决 | 探针（合法边界 / 非法越界） | 观测到的判定 | 证明了什么 |
|---|---|---|---|
| **D1=256** | req set 256 → accept；set 257 → reject（`/scope`） | ✅ / ✅ | 上限已生效，且**只作用于 set** |
| **D1 不误伤 subtree** | txn subtree `resolved_targets=300` → **accept**；txn set 300 → reject | ✅ / ✅ | 上限没有把 subtree 的解析结果误伤（这是关键的口径正确性） |
| **D2 关闭 best_effort** | `on_missing=fail_closed` → accept；`best_effort` → reject（`/cascade/on_missing`，msg `'best_effort' is not one of ['fail_closed']`） | ✅ / ✅ | 关闭是**可机判**的，不是文档声明 |
| **D3=600000** | 600000 → accept；600001 → reject（`/deadline_ms`） | ✅ / ✅ | 边界精确（含端点） |
| **D5 全字段 required + 显式 null** | 5 对象各 1 组合法（显式 null）/ 1 组缺字段 → reject（如 `'cause' is a required property`） | 10/10 | 五对象都真的 required；不是只改了 request |
| **D6 targets required** | view 带 targets → accept；缺 → reject（`/scope`）；**state 内嵌**缺 → reject（`/terminal/scope`） | ✅ / ✅ | 内嵌视图经 `$ref` 继承了同一约束（无副本漂移） |
| **D7 不加新成功码** | `TX_ACCEPTED` 单发 → accept；`TX_ACCEPTED + state=confirmed` → reject（`/state` + `/code`）；`TX_ACCEPTED + confirmed` 字段 → reject（additionalProperties） | ✅ / ✅ | "受理不得被读成终止"是**结构强制**的 |
| **C-1 锁** | kernel + 仅 `idle_confirm` → `C1_IDLE_CONFIRM_FORBIDDEN`；kernel + `kernel_terminal`（带 `terminal_event_id`）→ accept；compat + `confirmedAt` → `C1_COMPAT_CONFIRMED_FORBIDDEN`；kernel + `kernel_terminal` 但**缺 id** → 仍拒 | 4/4 | "idle 不得作 native confirmed"可执行；且**不是名字匹配**（有 kind 无 id 仍拒） |

## 二、口径是否与 V2 决策一致

**一致**，逐条对应（不是"差不多"）：

- D1 只限 set，subtree 大目标集仍合法 → 与决策"set 上限 256"吻合，未外溢。
- D2 用 `enum=['fail_closed']` + `x-reserved-values=['best_effort']` → 决策"关闭"的最强可机判形态（而非"允许但默认关"）。
- D3 端点值 600000 被接受、600001 被拒 → 与"上限"语义一致（`maximum` 是闭区间）。
- D7 未新增任何成功码（目录仍 20 条）→ 与"不加新成功码"一致。
- C-1 的三条分支（native 需核证据 / compat 不得 confirmed / 未知 source 拒）与 Q3=B 一致。

## 三、是否恒真（判据是否有区分力）

**不恒真**，三条证据：

1. **双向反事实**：accept 用例的 RED 断言 `not is_valid(...)`（若判据恒真则不会抛 → RED 失败）；reject 用例的 RED 断言 `is_valid(...)`（同理）。30/30 命中。
2. **拒点断言**：reject 用例不仅要求"被拒"，还要求拒在**预期指针/消息**（如 `/cascade/on_missing` + `'best_effort' is not one of ['fail_closed']`）——排除"被别的约束误伤"导致的假绿。
3. **器械自检**（4 项）：registry 7 资源可解析（含跨文件 `$id`）、`{}` 被 7 个 schema 全拒、meta-schema 拒绝伪 schema、C-1 校验器可调用 → 证明"校验动作确实发生"。

## 四、不可由本批主张的部分（残余，必须显式）

| # | 未被证明 | 原因 |
|---|---|---|
| 1 | **运行期**是否真的按这套契约写/读 | 本批只验 schema + validator；TX-2 两跑见 `tx/tx2/evidence/TX2-TWO-RUN-02` |
| 2 | C-1 能识别**伪造的核证据** | validator 只能验形状；真伪需 INT 用核 `terminal_event_id` 反查（第二证据源） |
| 3 | 下游 BP/IS 是否**真的调用** `validate_contract` | 契约义务已写入 `consumer_matrix §四 0`；是否执行属 BP/IS 验收项 |
| 4 | 与真实核 `/state` 字段一致性 | 待 MB-3 探针 + TX-3 实现 |

## 五、给 PL 的一句话

C 批的价值不是"又一个 PASS"，而是：**把 6 条裁决从"文档里写了"变成"越界必被拒、且拒在正确关键字上"，并证明 D1 没有误伤 subtree**；它不覆盖运行期，运行期由 TX-2 两跑单独举证。
