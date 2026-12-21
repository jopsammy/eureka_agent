# 叶 D（面-B 残差收尾）· RETURN

> run: `test_reports/f702/residual/laneD/run-20261126T094441Z/` · 2026-11-26
> 角色：残差收尾叶 D；对象 = R-3-wiring / R-5 / R-12（按序串行）；人类指令「面-B 残差全部搞完」。
> 召回块：已加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch），各节点显式召回；本叶未再向下委派。

## 1) R-3-wiring（端到端 `start=`）— **达成交接**（机制等价；真核 live 未跑，非阻塞）
- 接线：`http_api.GET /session` 解析 `start` → `RouterService.list_sessions_start`（源开关 `EUREKA_SESSION_LIST_SOURCE`，默认 `readmodel`、`core`=旧后端）；`ExecutionService.list_sessions_start` 同步。
- 不带 `start`：`list_sessions` **原样未改**（签名 3 参），HTTP 响应 == 历史 `list_sessions`（测试断言）。
- `limit≤200` 不变；排序 `created DESC/session_id ASC` 不变；越界/非法 start → 400。
- **fail-closed**：读模型不可用/异常 → 内存定向收窄（仍带 start，绝不返回 <start 行）。
- **收窄证据**：230 会话，`?limit=200&start=updated[150]` → 两臂均 **200→80 行**（core 52863→21233B / readmodel 52863→22913B），无重叠/无空洞、排序不变（`r3/r3_start_rowcount.json` PASS）。
- 证据：`r3/R3_WIRING_DIFF.md`、`r3/r3_start_rowcount.{py,json}`、`r3/pytest_r3_wiring.txt`（19 passed）、`meta/sha256_{before,after}.txt`。

## 2) R-5（A5 观测脚本适配）— **达成**（PASS）
- 两处 `kernel_instrumented.py` 更新为 `install()`：同时观测 `_refresh_global_round`（入口，additive `refresh_entry_*`）与 `_refresh_global_round_locked`（无锁体）；规范事件打在**最深体**，所有真实轮恰计一次。
- 新旧对照（K=7 poller + M=3 冷启动）：旧=**7（漏 3）**、新=**10（7+3）**、冷启动=**3**、入口=**7** → `r5/r5_obs_diff.json` **PASS**。
- 证据：`r5/R5_OBS_ADAPT.md`、`r5/r5_obs_diff.{py,json}`、`meta/sha256_{before,after}.txt`（脚本 sha 已变，产品零改）。

## 3) R-12（drift → 可判定）— **drift 已可判定；产品收口未闭合（FAIL，需 adapter owner）**
- 新增故障注入（fake kernel）：数组 / 映射条目非 dict / **缺 state** / **类型错**（int/list/null）/ 良性 busy·idle·terminal·多未知键。
- **`fetch_session_state`（canonical）5/5 fail-closed**（`TX_UNAVAILABLE`）。
- **`fetch_session_busy` 4 处 fail-open**：缺 state / state=int/list/null → **静默返回 False**（当 idle），未抛 `KernelShapeError`（仅数组、映射条目非 dict 两类 fail-closed）。
- ⇒ drift 状态：`UNDECIDABLE → DECIDABLE(mechanism-level)`；但 `fetch_session_busy` 真缺陷未收口。
- **未自行改** `u0_kernel_adapter.py`（`T-adapter` 仅测试用；纪律只许写 exec/router/http 三产品文件）。随附**最小 fail-closed patch**（`r12/R12_PROPOSED_PATCH.md`）。
- **请裁决（闸门包）**：① 授权 adapter owner 应用该 patch（动 busy 谓词错误分类，§4.11 安全相关，建议 GN-004）；或 ② 接受为已登记残余。应用后本 probe 期望转 PASS。
- 证据：`r12/r12_drift_inject.{py,json}`、`r12/R12_VERDICT.md`、`r12/R12_PROPOSED_PATCH.md`。

## 4) 回归（全绿）
- `test_a1_model.py` **41** · `test_execution.py` **20** · `test_r15_e12_lease_reclaim.py` **8** · `test_healthz_counters.py` **2** · `test_compat_opencode.py` **19** · `test_r3_list_start_wiring.py` **19** · `readmodel/test_readmodel.py` **21** · C1 busy probe green **rc=0**。
- 记录：`regression.txt`。

## 5) 未触碰
`public/**`（93 文件）/ `EurekaAgentService.ts` / `u0_http_bridge.py` / `u0_kernel_adapter.py` / `builtin_tools.py` mtime 均早于 run 起点 → 未写（`meta/untouched_sha256.txt`、`meta/process_state.md`）。

## 6) BLOCK-1
- `submission_events.jsonl` 重复 sequence（v18）仍在；窗口内其 mtime 被**外部**消费者推进（非本叶）。本叶三腿均未走 bridge/治理消费 → **未因 BLOCK-1 失败**；未绕改账本。R-13/A6 全栈 live 仍受其阻（非本叶范围）。

## 点级三值（不越级宣称闭合）
- **R-3-wiring = 已交付**（机制级达标 + 接线完整；真核 live 待集成窗口；待独立复核）。
- **R-5 = 已交付**（新旧计数差异实证；待独立复核）。
- **R-12 = 未闭合**（drift 已可判定；`fetch_session_busy` fail-open 缺口待 adapter owner 授权修复）。
