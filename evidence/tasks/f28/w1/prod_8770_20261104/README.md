# f28 PROD 叶 · 8770 生产复跑（C3 compact / C6 fork 同键去重）· 2026-11-04

> **任务**：在共享桥 **8770（pid 23848）** → 共享核 **4096（pid 25096）** 上做生产复跑，验 C3（compact 无 body → 200 `{"data": true}`）与 C6（同 key 两次 fork → 同一 child + 账本 1 行）。
> **边界遵守**：HTTP-only；**未重启** 8770/4096；**未 spawn** dev；**未碰** 人类 Cherry 23333（pid 26436，仅观测）；**未改**代码 / `public/` / cherry / `modules/` 源码；**未改** `submission_events.jsonl`；未 git。
> **MDLT v2**：前置门 → 注入 → 器械自检 → 四值判据。
> **证据目录**：`test_reports/f28/w1/prod_8770_20261104/`（本文件 + `preflight.json` / `c3_compact.json` / `c6_fork_same_key.json` / `ledger_snapshot.jsonl` / `cleanup.json` / `run_summary.json` / `probe_prod.py`）。

## ⚠️ 结论更正（GN-004 T3 · S4）

> **正式结论 = `BLOCKED(resource)`**。原稿将结果写成 `PASS_WITH_NOTE(resource<6144,no-spawn)` —— **`PASS_WITH_NOTE` 不属于四值**，且**资源门实际未过**（`avail 5347.5MB < 6144MB`）却仍注入了 prompt。按 MDLT v2 修正：
> - 前置门资源项 = **FAIL** → 正式四值 **`BLOCKED(resource)`**，**不写 PASS**；
> - 本轮观察到的 200 / 同一 child / 账本行 = **`supplementary_observation`（资源门失败下的附带观测，不计入 MDLT v2 PASS）**；
> - 原始状态码 / body / child id / 账本行 / 器械自检 **逐字保留**（见各 JSON 的 `*_original_pre_correction` / `supplementary_observation` 字段）；
> - `deadline_s` 由 **290 → 120**（原 290 登记为偏差；实际运行约 30s，15:23:52→15:24:22）。
> - **不重跑、不改产品代码**；仅修正证据表述与探针 deadline / 严格资源门。

## 〇、结论速览（四值 · 更正后）

| 环节 | 正式四值 | 说明 |
|---|---|---|
| 前置门 | **BLOCKED(resource)** | 实例/端口/API/模式 PASS；**资源 FAIL（avail 5347.5MB < 6144MB）**。 |
| **C3 compact** | **BLOCKED(resource)** | 附带观测：compact 无 body → 200 `{"data": true}`（**不计入 PASS**）。 |
| **C6 fork 同键** | **BLOCKED(resource)** | 附带观测：同 key 两次 → 同一 child + 账本 +1（**不计入 PASS**）。 |
| 清理 | **PASS**（卫生动作） | child/会话均删除（核侧 404 + 不在会话表）；模式恢复；owner 前后不变；**不改变正式 BLOCKED**。 |

> **三值口径**：C3 = **未闭合**（compact 200 已观测；MDLT v2 正式判 `BLOCKED(resource)`；I4 / `map_error` 待裁）｜C6 = **未闭合**（fork 同 key 同 child 已观测；正式判 `BLOCKED(resource)`；8770 部署面仍旧码）。

> **口径声明（必读）**：8770 启动于 **14:23:42**，早于本批 C6 tombstone / compact 边界键改动（`u0_capability_ledger.py` 14:35 / `u0_http_bridge.py` 14:41）。故本叶**只观测 8770 已有行为**（clean2 已落地的 9 handler 路由表 + fork 账本去重 + compact 模型解析），**不验证也不宣称** C6 本批新修在 8770 生效。

---

## 一、前置门逐项（机判，落 `preflight.json`）

| # | 项 | 结果（更正后） |
|---|---|---|
| 1 | 实例归属（IPv4/IPv6 全 owner） | **PASS**：8770 owner=**23848**；4096 owner=**25096**；23333 owner=26436（仅观测） |
| 2 | 端口三源 | **PASS**：最新 `test_reports/runtime_ports_dev-32.json`（15:02:49）bridge=8770 / kernel=4096 ↔ 实际 LISTEN owner 23848/25096（冲突以实际 owner 为准） |
| 3 | 桥/核 API（只读） | **PASS**：`GET /healthz` 200（kernelChannel=up, pid=23848, baseUrl=4096）；`GET /api/health` 200 `{"healthy":true}`；`GET /api/governance/mode` 200 |
| 4 | eureka 模式 | **PASS**：注入前 `常规档`（`self_compaction_exposed=false`）→ 切 `指挥档`（exposed=true）→ 结束恢复 `常规档`（见 §五-2） |
| 5 | **资源** | **FAIL**：avail = **5347.5MB**（< 6144 门；目标 8192MB）→ **`BLOCKED(resource)`** |

**前置门正式四值 = `BLOCKED(resource)`**。`preflight.json` 保留原稿 `verdict_original_pre_correction = "PASS_WITH_NOTE(...)"` 与 `injection_occurred_despite_gate_fail = true` 作为偏差登记。

**注入前复检**：`avail_before_prompt_mb = 5348.0MB`（仍 < 6144）。

---

## 二、C3 生产复跑（supplementary observation only）

> **正式四值 = `BLOCKED(resource)`；以下为附带观测，不计入 MDLT v2 PASS。**

- 专用测试会话：`ses_e5a8ea0ddffeyEahVol9e89duZ`（title 含 needle `F28PROD-20261104-5170`）。
- 发送 1 条短 prompt；助手回合完成：`assistant_text = "OK F28PROD-20261104-5170"`（needle 在核消息可检索 ✓）。
- `POST /api/session/{sid}/summarize` **无 body** → **200 `{"data": true}`**（观测）。
- 核侧 compaction 计数（前后）：`summary_assistant` **0 → 1**，`compaction_parts` **0 → 1**（观测）。
- 账本 compact 键 = `cap.compact:ses_e5a8ea0ddffeyEahVol9e89duZ:session`（**会话级**键 → 反证 8770 无 C6 内容边界键）。
- 落盘：`c3_compact.json`（原 `verdict` 字段保留为 `BLOCKED(resource)`，`supplementary_observation` 内保留原始 200/计数；`verdict_original_pre_correction = PASS` 仅作偏差留痕）。

## 三、C6 生产复跑（supplementary observation only）

> **正式四值 = `BLOCKED(resource)`；以下为附带观测，不计入 MDLT v2 PASS。**

- 取消息：`msg_1a5715f4c001WbK1F2Jp39J4L3`。
- 请求头：`X-Eureka-Request-Id: ui-msg_1a5715f4c001WbK1F2Jp39J4L3`；`X-Eureka-Idempotency-Key: cap.fork:ses_e5a8ea0ddffeyEahVol9e89duZ:msg_1a5715f4c001WbK1F2Jp39J4L3:ui-msg_1a5715f4c001WbK1F2Jp39J4L3`。
- 两次 `POST /api/session/{sid}/fork`（同 key）：
  - 第 1 次 200 → child **`ses_e5a8e2e71ffe3N1m7ryWW19aYE`**
  - 第 2 次 200 → child **`ses_e5a8e2e71ffe3N1m7ryWW19aYE`**（逐字相同）
- 账本（`modules/模块0_核适配层/data/capability_ledger.jsonl`）：fork 行 **0 → 1**（`fork_row_delta = 1`，matching key 行存在）。
- child 可读性：`GET /session/{child}/message` 两次均 **200**（各 0 条消息）。
- **红先证（反事实）**：断言「两 child 不同」`assert c1 != c2` → 触发 **AssertionError**，证明判据非恒真（`red_first.assertion_error_raised = true`）。
- 落盘：`c6_fork_same_key.json`（同上，原始 child id / 账本行保留在 `supplementary_observation`；`verdict_original_pre_correction = PASS` 仅作偏差留痕）。

## 四、清理与器械自检

| 项 | 结果 |
|---|---|
| child 删除 | `DELETE /api/session/ses_e5a8e2e71ffe3N1m7ryWW19aYE` → 200 `{"data": true}` |
| 测试会话删除 | `DELETE /api/session/ses_e5a8ea0ddffeyEahVol9e89duZ` → 200 `{"data": true}` |
| 核侧残留 | 会话 `GET /session/{sid}` = **404** 且不在会话表；child 同（404 + 不在表）；**无残留** |
| 模式恢复 | `POST /api/governance/mode {常规档}` → 200（display=贤者，`prompt_segment_chars=0`，`prompt_segment_reloaded=true`） |
| owner 前后不变 | 8770=23848 / 4096=25096 / 23333=26436 ✓ |
| avail 收尾 | 5266.1MB |

**器械自检**：needle 在核消息可检索 ✓；fork child 两次 GET 200 ✓；账本 fork 行存在 ✓；8770/4096 owner 前后不变 ✓。
**清理四值 = PASS**（`cleanup.json`；仅卫生动作，**不改变正式 `BLOCKED(resource)`**）。

---

## 五、残余 / 闸门包（交组级 lead）

1. **资源门未过即注入（正式判 BLOCKED）**：前置门 avail=**5347.5MB**、注入前 5348.0MB、收尾 5266.1MB，全程 **< 6144MB**。正式四值 = **`BLOCKED(resource)`**；本轮 C3/C6 的 200 结果**只能作附带观测**，不得当 MDLT PASS 使用。
2. **模式恢复为「名字相同、active 标志变化」**：注入前 `常规档 / active=false / exposed=false`；恢复后 `常规档 / active=true / exposed=false`（策略已实例化，但 `default_reply=ask / ec7=true / auto_continue=false / review_court=true` 与 fail-closed 默认一致，`active.md` 仍 0 字节）。桥无 HTTP reset 端点、本叶不能改文件/重启共享面，故只能恢复到「默认档同值」。**功能等价，但 `active` 字段变了**，如实登记。
3. **8770 无 C6 本批新修（符合任务口径）**：compact 键为会话级 `:session`（非内容边界键）；`session.delete` 后 fork 账本行**未 tombstone**（仍保留）——「删 child 后同 key 仍回放已删 id」的旧边在 8770 上依旧存在，**预期非本叶回归**。
4. **账本副作用（预期）**：默认 `capability_ledger.jsonl` 本次新增 4 行（compact / fork / session.delete(child) / session.delete(session)），`submission_events.jsonl` 未改；快照见 `ledger_snapshot.jsonl`。
5. **探针已按更正收紧**：`probe_prod.py` 的 `DEADLINE` 改为 **120s**；资源门改为**严格**（avail<6144 → `BLOCKED(resource)`，不注入）；输出去掉 `PASS_WITH_NOTE`，只用四值。**本次未重跑**。
6. **I4 / `map_error` 待裁**（C3 架构口径），不属本叶，随 f28 组级收口。

## 六、复跑条件（升格为 MDLT PASS 的唯一路径）

- **资源窗口**：`free >= 6144MB`（目标 `>= 8192MB`）。
- **探针**：同一个 `probe_prod.py`（现 **deadline ≤120s**、严格资源门、四值输出）。
- **前置门全 PASS**（实例归属 / 端口三源 / 桥核 API / 模式 / 资源）后，方可注入。
- 满足以上并逐环机判通过，**才可把本条附带观测升格为 `PASS`**；否则维持 `BLOCKED(resource)`。
- 复跑命令（**当前不执行**）：

```powershell
# 先确认 free >= 6144MB，再运行：
python D:\eureka_agent\test_reports\f28\w1\prod_8770_20261104\probe_prod.py
```

- 脚本内建：120s 全局 deadline；注入前复检 6144MB；无 spawn / 无重启；每跑新随机 needle。
- 会切一次模式（指挥档）并恢复默认档；会向默认 capability ledger 追加 compact/fork/session.delete 行（生产路径自身行为，非篡改）。

## 七、三段交接（rules-5 §二）

- **(1) 工程过程**：读批次档 → 核 8770/4096/23333 owner 与 runtime_ports 三源 → 只读 API 探活 → 记 avail → 切指挥档 → 建专用会话注入 needle → 回合完成 → compact 无 body 200 → 记 compaction 前后 → 同 key 两次 fork → 比 child id + 账本 delta → 红先证 → 删 child/会话 → 核残留校验 → 恢复模式 → owner/avail 收尾 →（GN-004 T3）按 MDLT v2 更正结论为 `BLOCKED(resource)` 并保留附带观测。
- **(2) 交接状态**：**C3 未闭合 / C6 未闭合**（正式四值均 `BLOCKED(resource)`；附带观测已留证）。待资源窗口满足后同探针复跑方可升格。
- **(3) 最终结果**：证据 `preflight.json` / `c3_compact.json` / `c6_fork_same_key.json` / `ledger_snapshot.jsonl` / `cleanup.json` / `run_summary.json` / `probe_prod.py`；共享面未重启、owner 未变；测试会话与 fork child 已清除；**正式结论 `BLOCKED(resource)`**。
