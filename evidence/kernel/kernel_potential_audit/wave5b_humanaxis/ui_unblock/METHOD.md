# UI 打通方法（METHOD）· wave5b_humanaxis / ui_unblock

> 2026-11-19 09:15（本地）。只读产品；未改 `modules/**`、`public/**`、`cherry-studio-v1.9/**`、`final/REPORT.*`。
> 证据根：`test_reports/kernel_potential_audit/wave5b_humanaxis/ui_unblock/`。
> 中层执行记录：本节点由一个叶承载执行（task_id = `ses_e0eb68c45ffeLgwDR9jmiaCqai`，`general`），中层持有组级契约与收口。

## 0. 结论（先行）

- **打通成立**：真实 UI 发出回合并出现 assistant 文本，已取到**第一条完整回合**。
  - 新会话：`session_1795049851885_ggcfltz9t` → 核 `ses_e0eb0e7c8ffenHF9xbQzLFARHG`（桥/核 `/message` 双 200）。
  - **H1 = 9375.8 ms**（sendT 30110.3 → firstText 39486.1，`performance.now()`）。
  - **H2 = 9556.7 ms**（sendT → stopGone 39667）。
  - assistant 文本 `OK`，`Tokens:17↑16↓3`；核会话标题 `只回复 OK`。
- 复现性：另两轮（`h4` case 与 `h1h2` case）各 3 次 warmup，**6/6 回合均出现首字**：
  - h4 会话下：5237.3 / 3066.0 / 3546.0 ms（首次含冷启动）
  - h1h2 会话下：9745.6 / 2196.0 / 1678.4 ms
- **不是产品红**：原 wave5b 的“60s 无回合”由三个器械/fixture 缺陷叠加造成（下 §1）。

## 1. 分层定位（错在哪，均带证据）

| # | 层 | 缺陷 | 证据 |
|---|---|---|---|
| 1 | D-T3 fixture | UI 当前 active 会话 `session_1791626435608_rscmypr4u` → `ses_edabe1044ffear7vmRygzlTXXR` 是**上一套核数据目录**的会话；当前隔离核不认识它 → 桥 `GET /api/session/<id>/message` = **502** → 渲染层 `Agent session history unavailable … fetch-error` | `launch/start_dev_s1.log` 08:37:00 `Failed to fetch kernel session messages { kernelSessionId: 'ses_edabe1044ffear7vmRygzlTXXR', status: 502 }`；agents.db 该行 created 2026-10-10，映射非空 |
| 2 | D-T2 器械 | 旧探针用“第一个可见 textarea”，实际页面上第一个是 `还有没有需要补充？（可选）`（`inbox=false`）；真正的聊天框是 `.inputbar textarea`（`inbox=true`） | `ui_unblock/diag_boot.json` → `result.state_before.textareas[]`（3 个，仅 `.inputbar` 那个 inbox=true） |
| 3 | D-T2 器械 | 新建会话按钮的 i18n 文案是 **“添加会话”**；旧正则 `/新增|新建|new session|add session/` 不匹配 → 落到任意 plus 图标，activeSessionId 从未变化 | 同上 `new_session_click` 之前旧探针 `sessions.method="none"`；修后 `{"clicked":true,"text":"添加会话"}` → `after=session_1795049851885_ggcfltz9t` |

> 三者都是“接线/器械”，**不得写成产品红**；但它们叠加会让 UI 既读不到历史、也从未切到新会话，看起来像“核没回”。

## 2. 已验证可用的打通路径（照做即可）

1. 端口（self-iteration 私有，禁碰 4096/8770/23336/23333/dev-58）：vite 25173 / cdp 29333 / api 43333 / kernel 24096 / bridge 28770；`runtime_ports_self-iteration-20000.json` 为准。
2. 单次 shell 调用内完成 boot→采样→清理（跨调用会清掉 detached dev 树）：
   `python test_reports/kernel_potential_audit/wave5b_humanaxis/rig/unblock_diag.py`
   或采样：`rig/run_unblock_samples.py`。
3. 真实 UI 三步（缺一不可）：
   - **新建会话**：点击按钮文本含 `添加会话`（`Sessions.tsx` 的 `AddButton`），等 `store.runtime.chat.activeSessionIdMap[activeAgentId]` 变化（约 0.8s）。
   - **填主输入框**：`document.querySelector('.inputbar textarea')`；native setter + `input` 事件（React 受控）。
   - **发送**：`document.querySelector('.inputbar .icon-ic_send')`，`aria-disabled !== 'true'` 时 `.click()`；sendT 取点击前 `performance.now()`。
4. 观测：页面内 MutationObserver 监听 `.message-assistant` 增量文本；H1 = 首字时刻 − sendT；H2 = `svg.lucide-circle-pause` 消失时刻 − sendT（完成态判据）。
5. 器械自检（已实测成立）：发送前 `firstText===null`（反事实断言抛 `AssertionError`）；observer `probe_mutations=3~6>0`；发送后核 `GET /session` 的新 id = DB 回填的 `agent_session_id`。
6. F40 唯一入口：adapter 的 `--script-arg` 必须用 **`--script-arg=VALUE`** 形式（两 token 形式会被当成 adapter 自己的参数，rc=2 不 spawn）。
7. 时间墙：单脚本 ≤300s；单步 30s；stall 30s；finally 只按自己记录的 PID 清理（禁按名/端口模糊杀）。

## 3. 采到的样本（原样）

| 来源 | 会话 | H1 first_dt (ms) | H2 complete_dt (ms) | 备注 |
|---|---|---|---|---|
| diag（首条完整回合） | session_1795049851885_ggcfltz9t | **9375.8** | **9556.7** | texts=`OK`；桥/核 message 200 |
| h1h2 warmup i0/i1/i2 | session_1795050496779_xb9943p6e | 9745.6 / 2196.0 / 1678.4 | — | warmup 计入首字可复现性，不计入样本 |
| h4 warmup i0/i1/i2 | session_1795050643347_j1pb8zxuw | 5237.3 / 3066.0 / 3546.0 | — | 同上 |

> 另：h1h2 的 `samples[900/901]` 出现 stopAppear/stopGone（complete_dt 830 / 2160ms），但 `firstText=null`、`.message-assistant` 计数不增、文本仍是上一轮 → **未产生新 assistant 文本，不能当 H1/H2 有效样本**（原样保留为 UNDECIDABLE）。

## 4. 剩余风险（未闭合，供上层放大前知悉）

1. **同一会话第 4 次起发送无新 assistant 文本**（h1h2 samples 900/901）：stop 按钮出现 0.3~2s 后消失，但无新消息节点。怀疑：上一回合收尾窗口内再次提交被 UI/核拒绝（发送间隔仅 ~1.9s，见 sendT 36471.8→38335），或错误态未渲染为 assistant。**待独立取证**：对照核 `GET /session/<id>/message` 是否新增 user 消息 + 核日志。
2. **H4 停止按钮定位失败**：`stop_seen_before_click=true` 但 `STOP_RECT_JS` `found=false`（0.3~3s 内重试仍失败），长文 prompt 回合约 12.5s 内结束。怀疑 selector 时点（按钮仅短暂存在）或长文被快速完成；需改为“出现即点 + 记录按钮 DOM 快照”。
3. 首字延迟含明显的首回合冷启动（9.4~9.7s vs 稳态 1.7~5.2s）；放大到 21×3 时需固定 warmup=3（现行）并记录每次 send 间隔。
4. 旧 active 会话仍是 stale 映射；本次靠“新建会话”绕开。**不要**复用 `session_1791626435608_rscmypr4u`（其核会话不在当前数据目录）。
5. F40 适配器两 token `--script-arg` 形式不可用（装置事实，已改用 `=`）。

## 5. 复现 / 证据索引

- 诊断：`ui_unblock/diag_boot.json`、`diag_boot.log`、`diag_after_send.png`
- 采样：`ui_unblock/f40_runs/uiunblock_h1h2_3/**`、`uiunblock_h4_1/**`、`per_stack/s1_h1h2_r900_3.json`、`per_stack/s1_h4_r0_1.json`
- 脚本：`rig/unblock_diag.py`、`rig/run_unblock_samples.py`、`rig/probe_ui.py`（本次修：`.inputbar textarea` / `.icon-ic_send` / `添加会话` / wait_ui 心跳 / stop 重试）
- 清理：每轮 `stopped` 5 口全 false、`orphans=[]`；共享 4096/8770/23336/23333/dev-58 未触碰。
