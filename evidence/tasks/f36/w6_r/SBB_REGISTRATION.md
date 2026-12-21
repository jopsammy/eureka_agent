# f36 · SB-B（测试纪律缺陷）登记与补正

> 触发：人类裁决 **C-01**（测试纪律红线；有缺陷就修、补登记、补红先证并重跑，不得豁免）。
> 性质：**判据/测试纪律补正记录**。不是产品红/绿结论；不改任何共享核/桥/端口；不跑 live。
> 日期：2026-11-09。执行：EXEC-A。

---

## 一、缺陷事实（原文保真，不隐藏首跑 FAIL）

| 项 | 事实 |
|---|---|
| **首跑** | `f40/verify/verify/stdout.log`，`started_at=2026-11-08T08:51:15+08:00`，`verdict=MISMATCH` |
| **首跑原因** | `mismatches = ["R2 measured but no successful restore evidence"]` |
| **随后修改** | `verify_evidence.py` 在 08:51:20 前后被修改：把 `R2` 从「必须自带 restore」的轮次集合中移除（原集合含 R2） |
| **二次跑** | `f40/verify2/verify/stdout.log`，`08:51:23`，`verdict=CONSISTENT` |
| **原 brief 问题** | `w6_r_live_brief.md §2.1` 只引用 `verify2`，**未登记首跑 FAIL、未登记 verifier 修改、未补红先证** |

**缺陷定性（D-T1 oracle 缺陷 + 测试纪律缺陷）**：
1. 首跑判据对「派生轮」错误地强制要求自带 restore —— 属 oracle（判据）过严，是 `D-T1`。
2. 发现首跑 FAIL 后修改 verifier 使之为绿，但**未留痕、未红先证、未重跑全链** —— 属测试纪律缺陷（本 SB-B 的核心）。

---

## 二、修改是否成立：事实依据（不是"改绿"）

R2 是 R6 同一窗口 fallback 态的**派生观测**（`R6.r2_ref` 指向 R2 文件），R2 本身不执行复原；
复原由 **R6 的 finally** 承担。实际数据（只读复算）：

| 字段 | R2（`detail.state.lease`） | R6（`detail.fallback.lease`） | 一致 |
|---|---|---|---|
| leaseId | `2e04d7aa-02a1-40f4-a966-9d64010084c7` | `2e04d7aa-02a1-40f4-a966-9d64010084c7` | ✅ |
| pid | `24412` | `24412` | ✅ |
| actualPort | `4097` | `4097` | ✅ |
| restore | **无**（派生轮） | `restored=true` / `after.ok=true` | 由 R6 覆盖 |

⇒ 原判据「R2 也需要自带 restore」是**事实错误**；修改为「R2 不单独要求 restore，但必须与 R6 同 leaseId/pid/actualPort」是**更强且正确**的判据，不是删条件凑绿。

---

## 三、判据修正内容（`verify_evidence.py`）

1. 抽出纯判据 `evaluate(data)`（便于红先证复用，不写盘、不读时钟）。
2. `RESTORE_REQUIRED = (R3,R4,R5,R5b,R6,R7)` —— R2 不在列。
3. **新增 R2↔R6 同态校验**：leaseId / pid / actualPort 任一不一致即 MISMATCH
   （`R2/R6 ... mismatch (R2 restore not covered by R6)`）。
4. 新增 `--red-first-proof` 模式：
   - `RED-1`：破坏 R6 restore → 断言必抛 `AssertionError`，且命中 `R6 measured but no successful restore evidence`；
   - `RED-2`：破坏 R2↔R6 lease 同态（leaseId 分叉）→ 断言必抛 `AssertionError`，且命中 `R2/R6 leaseId mismatch`；
   - `GREEN`：真实数据断言无 mismatch；`GREEN-2`：真实数据复检无污染。
   两跑制的 RED 侧均**故意断言"无 mismatch"并要求其抛 `AssertionError`**，证明判据非恒真。

---

## 四、补跑证据（全部经 F40 唯一入口）

| 执行 | F40 run | 结果 | 证据 |
|---|---|---|---|
| 红先证 | `20261108T162402Z_11608` | **PASS**（4/4 step ok；RED-1/RED-2 均 raised+intended_hit；GREEN ok） | `f40/verify_redfirst/**` + `verify_redfirst.json` |
| 全链复跑 | `20261108T162405Z_24092` | **PASS**（exit 0） | `f40/verify3/**` + `verify_evidence.json`（`verdict=CONSISTENT`，`mismatches=[]`，`missing=[]`） |

- 两 case `wall_actual` 均 ≈0.54s / 0.56s，≤120s 墙；无 live/无核桥/无浏览器。
- 首跑 `f40/verify/**` 与 `f40/verify2/**` **原样保留**（不删除历史证据），作为缺陷留痕。

---

## 五、诚实边界 / 未完成（不伪造）

1. **本 SB-B 补正 ≠ 产品绿**：它只修复「独立复算判据 + 测试纪律」；f36 是否闭合仍由 GN-004 T3 / 人类 final 决定。
2. **形式 ack 仍缺**（C-01 原文）：`f27 R9` / `f34 T2/T3` / 桥 owner / `f37` 无在飞动作的**书面 ack** 本叶未具备，**不冒充已具备**；需人类或对应 owner 补齐/书面豁免。
3. **独立审查未在本叶执行**：EXEC-A 为执行叶；GN-004 复审包见 `GN004_REVIEW_PACKET_C01.md`。GN-004/人类最终裁决不由本登记宣称。
4. 首跑的 verifier 修改版本未保存字节级 diff（修改发生在 08:51:20，无历史快照）；本登记依据**首跑原始输出**（`f40/verify/.../stdout.log` 的 `mismatches` 字段）重建修改前后差异，**不声称有原始 diff**。

---

## 六、回退

- 判据修正回退：将 `verify_evidence.py` 恢复为「R2 也从属于 RESTORE_REQUIRED」并移除 R2↔R6 校验与 `--red-first-proof`；
  但该回退会重现 D-T1 误判，不建议。
- 证据为 append-only；不删除 `f40/verify`、`f40/verify2`。
