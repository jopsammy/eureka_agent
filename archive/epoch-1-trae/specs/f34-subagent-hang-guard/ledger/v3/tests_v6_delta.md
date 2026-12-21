# f34 · `tests.md` v6 修订（期望同步；供实施期落盘）

> **性质**：`ledger/v3/tests.md` 的 **v6 期望修订清单**（五审 B-2 指出 tests.md 未随 v5 同步）。实施期须据本清单**实际改写 `tests.md`**（并重跑），本清单为对照源。

## 一、期望值改写（graceMs）

- **A-05（多级嵌套）/ B-D**：终止 L 后，M **不自被终止时刻起算窗口**，而是自**一次性「仲裁过渡窗」`graceMs`（默认 30s）结束**起算。→ 期望 `decision(M)` ≈ `t(L终止) + graceMs + window(M)`；`root.wait_released_at` 相应顺延。**须以 v6 语义重写绝对窗期望**。
- **`graceMs` 出处**：可并入 `subagent_limits`（s0601）；测试经 env/实例覆盖（≤5min 内分层）。

## 二、新增用例

- **A-03b（⑰ 静默长工具）**：合法但 >15min 无事件的脚本 → **触发终止**；并断言终止反馈中**携带「疑似静默长工具误杀」语义 + 委派指引**（豁免特批 / 优化脚本 / 引入过程反馈；「逾 15min 无反馈 = 失败委派指引」）。
- **A-07b（awaiting_human）**：`awaiting_human` 的**自身与其祖先**均**不仲裁**（含「根→中→叶(awaiting)」形态：叶与中均不被终止）。
- **tie-break**：同深度多个静默兄弟 → 终止选择**确定**（depth desc → last_activity asc → session_id asc）。
- **root 严格判据 / 温柔续跑**：根卡死 → 提示 + 自动终止 + **起搏（释放等待 + 内注续跑信号，不重放 prompt，上下文无损）**；起搏成功→提示消失、模型续跑；失败→持续起搏（上限 **42 次**）+ 持续提示。**断言：根不被「普通」级误杀；起搏不产生重复副作用；上下文保留（session/message 未被销毁）。**
- **unknown 后代**：后代未播种/未登记 → **祖先不进入仲裁**。
- **awaiting 源不可达**：`GET /permission`/`/question` 或 `/session/status` 不可达 → `undecidable`（**decisions==0**，fail-closed）。

## 三、口径统一

- **A-01 `mode`**：**P1 仅接受 `mode:"subtree"`**；`self`/`node` ⇒ 400（`node` = 旧 `self` 换名，非递归属 Phase-2）。
- **A-11 结构化原因**：`part.metadata` 统一**单一 `cancelReason` schema**（`{reason, sessionId, silenceMs, owner, source:'arbiter'|'engine'|'interrupted'}`），四处一致（B0 §4.1 / 本 tests / U0 消费 / 契约）。
- **编号分域**：**改核项 = `K-1~K-11`**（原 A-1~A-11）；**测试项保留 `A-01~A-16`**，消除撞名。

## 四、签字

- 修订后 `tests.md` 须：新 mtime + 含 `graceMs` 断言 + A-03b/A-07b/tie-break/root/unknown/fail-closed 用例；红先证双向 + 器械自检。

---

## 五、N6 / N7 验收用例（七审 BLK-6 补）

- **A-N6（retry 计无活动）**：构造 provider 长 `retry`（`session.status=retry`、无 part 输出）≥ window → **触发终止**（人类裁 N6=A）。
  - 红先证：未修复（把 `retry` 计活动）→ 期望 `AssertionError`（不触发）；修复后 → 触发。器械自检：观测到 `status=retry` 帧。
- **A-N7（特批自填 + 审计留痕）**：以 `hangWindow=60min` 委派长任务 → **15min 不被杀**（A-N7a）；且 **U1 账本落审计字段**（`hangWindow` 值 + 会话/树根 + 时间）（A-N7b，机判 = 账本可检索）。
  - 红先证：无审计字段 → 断言失败（红）。
- **入 checklist §三 / tests.md（实施期据本 delta 机判化）。**

---

*文件：`ledger/v3/tests_v6_delta.md`｜2026-10-19｜对照源 = `B0_design.md` v7*
