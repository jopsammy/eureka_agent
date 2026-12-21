# F1 · S2 H1/H2 session reachability — run summary (BLOCKED)

> run-scoped dir: `test_reports/f702/f/f1/run-20261126T145804Z/`
> owner: 面-E 测量执行叶 (F702/face-E/F1) · channel = MDLT (channel B) · offset = 13
> adapter run: `adapter_run3/` (run_id 20261126T151725Z_10284) — unique entry `test_entry_adapter.py`

## 四值（grounded, not self-green)

**VERDICT = `BLOCKED(ui_unreachable)`**

- F1 目标：20→21 样本首字/完成**可见**可达率 21/21（硬）。
- 实测：`reachable 0 / 21`（早期确证 3 turn 后按「不硬凑」停手；未跑满 21 死轮）。
- **kernel 每一被驱动 turn 都成功交付**：`message.user → message.assistant(http 200) → part.text(非空) → session.terminal(run_completed)`。
- **renderer 未可靠呈现 assistant 完成**（"完成可见"不成立）：见下 evidence。
- 依据 prereg field 4 `unlock_gate`（含「面-D 渲染 UI 可达」）**未满足** ⇒ prereg 明示「现全不满足 ⇒ 至多 BLOCKED」。故 BLOCKED，不写 PASS、不硬凑。

## G1 门（prereg.mtime < P1 采样 start）

- `prereg.json` mtime = 2026-11-26T14:58:25Z（写于 dev boot 之前）。
- P1 首次采样 start ≈ 2026-11-26T15:17:30Z（adapter_run3）。
- ⇒ G1 门成立。

## per-turn evidence（adapter_run3 / RUN p1_drive.json）

| turn | kernel delivered | render first_visible | render done | render state |
|---|---|---|---|---|
| 1 | ✅ part.text+terminal(http200) | 2740.8ms（assistant 文本出现 77 chars） | ✗（cap 内 loading 仍 True，未 settle 为 success） | 部分可见，未完成可见 |
| 2 | ✗ needle_found=False（上一 turn 仍在 streaming 时注入被吞） | – | – | prompt 未达核 |
| 3 | ✅ part.text+terminal | ✗（totalAsstText 未再增长；新增消息无 assistant 文本） | ✗ | 消息数增至 4 但无新可见 assistant 文本 |

另外（更早 calibration，另一个 fresh session）：assistant 消息 block `type="unknown"`、content 空（kernel part.text 有真实文本）——new-kernel `part.text` 未被 renderer 映射为 `main_text`。

## 关键 nuance（诚实披露，供 leader / GN-004 判）

1. **不是"绝对读不到会话"**：session 列表 / activeAgentId / 用户消息文本 / 输入口全部可用；缺的是**assistant 完成的可靠可见**。
2. **路径/时序依赖**：app 启动时自动创建的 **default session** 早前曾把一次 assistant 回复渲染为 `main_text "ok"`；而通过「添加会话」新建的 fresh session 表现不稳定（unknown 空 block / 部分文本 / 完成不 settle / 新会话 SSE 订阅竞态丢 prompt）。
3. 因此 **0/21 含驱动与产品两因素**：驱动侧「未等 settle 即注入下一 turn」会吞 prompt（turn2）；产品侧「new-kernel part.text→render block 映射 + 新会话订阅」未稳（代表性 unknown/空 block、completion 不 settle）。
4. **不建议**把本结果读成产品 PASS；也**不应**仅凭 3 turn 的 0/21 断言产品全红——须 face-D 修复后按 settle-aware 重跑满 21。

## 替代判读（若 leader/GN-004 不同裁定）

- 若严格按四值「selfcheck 成立 + 某环不满足 ⇒ FAIL」而非 prereg unlock_gate 的「至多 BLOCKED」，本仓证据同样支持 `FAIL`（ring = assistant 完成可见）。叶**不自行裁green**，四值倾向 BLOCKED（因 face-D unlock 门未满足）；最终由 leader / 独立复核裁定。

## red_first

- RED：`assert reachable==20`（真值 0/21）→ 抛 `AssertionError` ✅（red_first.json red.threw=true）。
- GREEN：`assert reachable==21 and blocked==0` → 失败（非 PASS 属预期）；red_first.all_ok=false（与 BLOCKED 自洽）。

## selfcheck（观测确实发生）

- `fill` 回读 match=true（注入确实发生）；`kernel needle` 命中（核对侧可检索）；madoka=true；page #/agents。
- selfcheck.json.ok = true。

## 建议（face-D / G20）

1. 修 new-kernel `part.text` / `message.assistant` → renderer block 映射（当前出现 block `type="unknown"` 空内容；见 current-note B5 G20 H1/H2）。
2. 新会话 SSE 订阅建立时序（新建 session 后立即注入会丢事件/prompt）。
3. 之后 F1 以 settle-aware 串行注入（等每 turn `loading=false` + assistant `status=success`）重跑 n=21 取 p50/p95；S1 1914.4ms 仅记录、不跨窗硬比。

## 三段交接

- **(1) 工程过程**：领 offset 13（全隔离）→ boot dev-13（kernel 23349 / bridge 8783 / HSG 8792 / 独立 truth DB）→ 冻结 prereg（14:58Z）→ diag 校准 → adapter 正式跑（run3）→ 观察到 kernel 交付正常 / render 完成不可靠 → 提前停手。
- **(2) 交接状态**：F1 = **BLOCKED(ui_unreachable)**；证据齐（本目录 + adapter_run3）；dev-13 待 P3 精确清理 + offset RELEASED（见 cleanup）。
- **(3) 最终结果**：可达率 0/21（早期 3-turn 确证，未硬凑）；非 PASS；需 face-D/G20 修复后 settle-aware 重跑。
