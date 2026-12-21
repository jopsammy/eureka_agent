# F20 R1 — 停止链路六环节分段表（实测真值）

> run = `r1_abort_replay.py` v3（needle `F20R1-1791205770`，2026-10-05 21:09:30–21:11:35，主线程内联执行）
> 场景 = 新建 eureka 会话 → 注入三步 task 指令（2×background + 1×fg）→ 核侧 needle 落地闸门过 → 3 子会话全 busy + 暂停钮在场 → playwright 真实点击暂停（21:10:07）。
> 证据源：`test_reports/f20_live/r1/summary.json`（脚本全量）+ 核日志 `~/.local/share/opencode/log/opencode.log`（13:09:52–13:10:08Z 窗）+ 桥日志 `modules/模块0_核适配层/data/logs/bridge.log`（21:09–21:11 窗）+ agents.db 直查。
> 三值口径：`accepted`（真值已钉）/ `unknown`（观测面缺失）/ `失败`（链路断）。

| 段 | 入口（file:line） | 输入 id 形态 | 期望（spec） | 实测真值 | 采集方式 | 是否达核 | 判定 |
|---|---|---|---|---|---|---|---|
| **S1 渲染** | `AgentChat.tsx:439-462` / `AgentSessionInputbar.tsx:391-439`（停止对象 `:395-397`） | Cherry id | 停止对象=委派块枚举∩running；点击可达 | 点击命中（click_rect_of found=true @21:10:07，锚点 `svg.lucide-circle-pause`）；I8-RFB 红先证通过（反事实「钮缺席」被证伪）；点击后 30s 内按钮消失（pause_gone） | playwright DOM + I7/I8 双跑 | —（经下层达核） | **accepted**（点击面真值钉死；「级联面=委派块枚举」口径被 S6 推翻，见下） |
| **S2 IPC** | `sessionStreamIpc.ts:68-81`（`ok=status.state==='failed'` `:77`） | Cherry id | `ok` 与 `status.state` 对账 | IPC 面可达且返回结构化 `{ok:bool}`（FI-1/FI-2 共 6 次调用全有返回）；`ok` 布尔将「解析失败/桥死/无上交记录」一律折叠为 `false`——语义粗粒度（E2-② 修复面确认存在） | `window.api.agentSessionStream.interruptGovernanceChild` 返回值直采 | 部分 | **accepted**（链路真值钉死；`ok` 语义缺陷登记为 E2 修复项） |
| **S3 服务** | `EurekaAgentService.ts:3075-3096`（interrupt 确认）+ `resolveGovernanceChildId`（id 归一） | Cherry id → 核 `ses_` id | 解析不到须失败关闭（FI-1） | **现状已失败关闭**：fake id（无 `ses_` 前缀且无 DB 映射）→ `{ok:false}`，**无桥 POST**（桥日志零记录）、**无核幽灵状态条目**（`/session/status` 无该 id）——与 spec §二#3「原样透传」**不符（口径过时，已更正登记）**；`ses_` 前缀直通（FI-2 v2 实证：POST 达桥达核） | IPC 返回 + 桥日志反查 + 核状态反查 | 解析失败时**不达核**（正确） | **accepted**（S3 真值 = fail-close；spec §二#3 更正） |
| **S4 协调器** | `ChildSessionCoordinator.ts:166-223` | 核 `ses_` id | 落 `failed(human_aborted)`/`unknown`、unknown 可重试 | **本轮未观测到协调器参与级联**（子会话零 interrupt 经协调器/桥治理端点）；停后确认轮询存在（桥日志 `GET /api/governance/child/{082ed,088bc}/status` @21:10:40-57，仅两子——轮询名单来源待 E2 对账）；`unknown` 可重试语义因对象缺失（须有上交记录的治理子会话）**未验证** | 桥日志 + 主进程日志（该窗口主进程 winston 仅 14 行，info 级未见 P1/P2/P3 落盘——**观测面缺席登记**） | 否（协调器未向核发任何子向 interrupt） | **unknown**（协调器角色真值未钉：观测面缺失 + 对象缺失） |
| **S5 桥** | `u0_http_bridge.py:1324-1355`（治理 interrupt）+ `/api/session/{id}/interrupt`（会话流） | 核 `ses_` id | interrupt 达核 + busy 轮询 + 事务结算 | 治理端点语义钉死：**先打核 `/abort`（200）再查上交记录结算；无记录 → `{ok:false,"message":"未找到子会话对应的上交记录"}`**（FI-2 v2 三次实证，21:17:15/21:18:24 桥日志）——**task 子会话不可经此路径 interrupt（无上交记录）**；会话流端点正常（主会话 prompt @21:09:57 → 200；abort 转发 @21:10:08.375 → 核 200）；FI-2 桥死注入：interrupt `{ok:false}` 不假成功 | 桥日志直读 + curl 直打端点 | 是（治理与会话流两端点均实证达核） | **accepted**（S5 真值钉死；「治理 interrupt=上交记录门」为新架构事实） |
| **S6 核** | `u0_kernel_adapter.py:488-502` → 内核 `handlers/session.ts:232-235` + `run-state.ts:77-86` | 核 `ses_` id | abort 后核端 idle（真停） | **核原生 task 子树级联实证**：21:10:07.846-861 内核日志 `message=cancel` ×4（主+3 子，15ms 内）+ `error=Aborted` ×4；**子会话停止不经任何 cherry 侧 interrupt**（桥零子向 POST）；abort 后 `/session/status` **条目直接消失**（absence≠idle——观测陷阱登记，与「`getStatus` 未注册 key 默认 idle」叠加）；FI-5（API 建 parentID 树）abort 父 → 子 C=busy 孙 G=busy **不级联**——**task 树级联 / parentID 树不级联的机制分界钉死** | 核日志窗 + `/session/status` 时间线 + FI-5 受控树 | 是 | **accepted**（S6 真值钉死，含机制分界） |

## 首跳传输悬置项（E2 对账待钉）

核侧四连 cancel（21:10:07.846）**早于**桥转发的 abort（21:10:08.375）约 0.5s ⇒ 主 abort 首跳存在**桥外直连通道**（候选：cherry 主进程直打核 HTTP）。本轮未定位该通道 file:line，登记为 E2 首项对账任务。

## 主进程日志观测面缺席（S4 根因）

21:09–21:11 窗主进程 winston 日志仅 14 行、零 interrupt/stop 关键词；P1/P2/P3 级插桩行未落盘。两种解释未分辨：① 日志级别过滤（info 未写文件）② 轮转切割（当日已 .108 号文件）。**级联真值本轮全部由核侧证据承载（不依赖主进程日志）**；S4 协调器细节对账需先修观测面（E2-附）。
