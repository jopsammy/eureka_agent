# f31 P1 3 探针执行结果（A-068 / A-075 / B-098）

> **人类裁决**：P1 3 探针不挂起，执行审查。
> **执行时间**：2026-10-21 09:56–10:14（本地）
> **执行范围**：只写证据；不改产品代码 / f31 四锚 / `product_P1_summary.md`。
> **实例**：offset 13，tag `dev-13-p1`，计划端口 vite 5186 / cdp 9346 / api 23346；共享核 4096 + 共享桥 8770（attach，未重启/未杀）。

## 一、总判定

| ID | 对象 | 最终判定 | 判据落点 |
|---|---|---|---|
| P1-A-068 | `opencode/packages/codemode`（tool id = `execute`） | **可切 K-CUT-2** | `codemode_hits=0`；同轮 `read` 工具 part 可检索；事件流 part 采样成立；`execute` 不在 tool ids 且 MCP 为空 |
| P1-A-075 | `opencode/packages/effect-sqlite-node` | **可切 K-CUT-1** | 三通道全 0（bundle / 启动日志 / 进程模块）；正对照 `bun:sqlite` 命中 12、`node:sqlite` 5；live DB 可读 |
| P1-B-098 | `UpdateAppButton`（渲染层） | **可切**（组件移除 / 已无对象候选；非入口移除） | `#/` 全按钮扫描 0 更新语义命中；器械自检成立；f30 C-U 工作级已闭合 |

## 二、环境与器械自检

- 启动前 preflight：5186/9346/23346 全 closed；4096/8770 OPEN；avail 12558MB ≥ 6144MB。
- 启动后：vite 5186 / cdp 9346 / api 23346 全 OPEN；`runtime_ports_dev-13-p1.json` = `{vite:5186, cdp:9346, api:23346, kernel:4096, bridge:8770, instanceTag:dev-13-p1}`；renderer store ready；launcher PID 7156；dev PID 23284。
- 无窗/脱离：`DETACHED_PROCESS | NEW_GROUP | CREATE_NO_WINDOW`，stdout/stderr 重定向，`close_fds=True`。
- 共享面：4096 owner 3924（清理前后均 LISTEN）、8770 owner 14816（清理前后均 LISTEN）；未执行任何共享面重启/终止。
- 器械假红/假绿防护：每案先做 RED 反事实断言（期望 `AssertionError`）+ GREEN 正向断言；本批 3/3 案 RED/GREEN 均成立。

## 三、P1-A-068 code-mode 探针

**最终判定：可切 K-CUT-2。**

- **触发路径**：共享桥 8770 → `POST /api/session`（agent=eureka）→ `POST /api/session/{sid}/prompt`（产品 prompt_async 路径）→ 核 `/event`（legacy part 流）+ `/api/event`（V2）SSE 采样；未用 UI 点选替代行为链。
- **模型适配（环境修复，不改共享配置）**：默认 `Cherry-deepseek/deepseek-flash` 首跑 provider 401（全局配置 key 含前导空格；见 §六）。随后把**本探针会话**模型切换为 `opencode-go/minimax-m3.1-flash-free`（free / toolcall=true，`POST /api/session/{sid}/model` = 204），未修改全局 `opencode.json`，未重启核/桥。
- **注入标记**：`A068-100908`；在核 sqlite `part` 与 legacy messages 均可检索 → 注入自检成立。
- **code-mode 命中**：`codemode_hits = 0`。
  - `/experimental/tool/ids` 不含 `execute`；`GET /mcp` = `{}`；工具注册面无 code-mode 暴露。
  - 会话内模型明确说明“工具列表中没有 `execute`”，按指示回退 `read`。
- **同轮工具 part 自检**：`read` ×1 逻辑调用（legacy 行 + sqlite 行各 1，跨存储原始计数 2）；sqlite `part` 表 `type=tool / tool=read / status=completed`；`/event` 97 帧（其中本会话 81 帧），结构化工具有 part `read` 三态 `pending/running/completed` → 采样动作确实发生。
- **RED/GREEN**：RED-A（含 execute part 的 fixture 不得判 CUT）→ `AssertionError`；RED-B（零工具 part 的 fixture 不得判 CUT）→ `AssertionError`；GREEN（0 execute + ≥1 tool part + marker）通过。
- **证据**：
  - `test_reports/f31/p1_probes/a068/a068_probe.json`（完整判定、tool parts、event summaries、static gate）
  - `test_reports/f31/p1_probes/a068/a068_events.json`（SSE 原始帧与结构化工具 part）
  - `test_reports/f31/p1_probes/a068/a068_selfcheck.json`（注入/采样/逻辑调用归一）
  - `test_reports/f31/p1_probes/a068/a068_env_default_model_401.json`（默认模型 401 环境证据）
  - `a068/red.txt` / `a068/green.txt`
- **备注**：本探针验证的是“会话是否实际行使 code-mode 工具”；当前运行时该工具未注册（无 MCP、实验开关未开），0 命中属能力面不暴露，与 K-CUT-2 口径一致。

## 四、P1-A-075 effect-sqlite-node 探针

**最终判定：可切 K-CUT-1。**

| 通道 | 观测 | 命中 |
|---|---|---|
| 核启动后 DB 驱动装载日志 | kernel lease startedAt=2026-10-21T09:03:52.439+08:00；扫描该时刻后 **9788 行**（UTC 归一），排除 agent 工具回显 1444 行 | `effect-sqlite-node` / `NodeSqliteClient` / `DatabaseSync` / sqlite load-driver 行 = **0** |
| 进程模块句柄 | kernel PID 3924；`Get-Process Modules` 48 个模块 | sqlite 模块 = **0** |
| bundle 依赖/字符串扫描 | `opencode.exe` 176,394,240 B，sha256 `9750b7ae…f034` | `effect-sqlite-node`=0 / `NodeSqliteClient`=0 / `@opencode-ai/effect-sqlite-node`=0 |
| **正对照** | 同 bundle 已知 sqlite 驱动 | `bun:sqlite`=**12**、`node:sqlite`=**5**；live DB `opencode-dev.db` 653MB / 3350 sessions / 40819 parts 可读，`/api/health` healthy |
| **器械自检** | 日志扫描行数 >0、模块枚举 >0、正对照 >0 | **成立** |

- **RED/GREEN**：RED-A（已知驱动 `bun:sqlite` 计数==0 的反事实）→ `AssertionError`；RED-B（`effect-sqlite-node` 计数>0 的反事实）→ `AssertionError`；GREEN（effect 三标识 0 + 已知驱动 12 + 正对照 ok）通过。
- **证据**：`test_reports/f31/p1_probes/a075/a075_scan.json`、`a075_scan.txt`、`red.txt`、`green.txt`。
- **备注**：Bun 将 SQLite 静态链接，进程模块无 sqlite DLL 属预期；bundle 字符串 + live DB 正对照共同证明扫描器非恒假。

## 五、P1-B-098 UpdateAppButton 探针

**最终判定：可切（组件移除 / 已无对象候选；不沿用“入口移除”标签）。**

- **CDP**：`http://127.0.0.1:9346`，目标 `http://127.0.0.1:5186/`；导航 `#/` 后 `hash=#/`、`title=Eureka Agent`。
- **器械自检**：`performance.timeOrigin` 已捕获（1792547781157.9）；`buttons_total=25` + `role=button` 13；枚举非空 → 成立。
- **更新语义匹配**：正则 `(更新|新版本|升级|下载|update|upgrade|download|new version|new-version)` 对 text/aria/testid/title 全扫描 → **0 命中**。
- **静态全树**：`UpdateAppButton` 仅 2 文件 3 处——自身组件文件（2）与 `blackboxHost.ts` 注释（1），**无 import / 无挂载**。
- **f30 C-U**：D7 / D7·追加 已完成（`UPDATES_DISABLED` 门控、publish 移除、更新入口移除、网络观测 red-green、通道 A 17/17 + 25/25）；f30 整体仍处 H1 收尾/待人类终裁（formal CP2 未闭合）→ 本探针按 **工作级已闭合** 判可切，落地标签需 f30 协同确认。
- **RED/GREEN**：RED-A（含“发现新版本，立即更新”按钮的 fixture 不得判 CUT）→ `AssertionError`；RED-B（零按钮 fixture 不得判 CUT）→ `AssertionError`；GREEN（0 命中 + 自检成立 + f30 C-U 工作级闭合）通过。
- **证据**：`test_reports/f31/p1_probes/b098/b098_dom.json`、`b098_dom.txt`、`red.txt`、`green.txt`。

## 六、环境发现（未改共享面，登记）

- 共享核全局 `~/.config/opencode/opencode.json` 的 `Cherry-deepseek` `apiKey` 含**前导空格**（长度 36；去掉空格后对 `https://api.deepseek.com/v1/models` 请求 HTTP 200，原样请求 401）。首跑 A-068 因此 `session.next.step.failed`，无工具 part。
- 本批**未修改**该全局配置（遵循“只写证据/不改产品代码/不重启共享面”）；A-068 改用会话级免费模型完成。该前导空格属环境配置缺陷，建议后续 f31/f36 配置面修复时处理。

## 七、清理回执

- 自起 launcher PID **7156** 按 `/T` 受控终止；dev/child 树随终止。
- 三口：5186 **closed** / 9346 **closed** / 23346 **closed**。
- 共享面：4096 **LISTEN**（owner 3924）/ 8770 **LISTEN**（owner 14816）——未重启/未杀。
- 资源：清理后 avail **13048MB** ≥ 6144MB。
- 证据：`test_reports/f31/p1_probes/cleanup.json`（verdict=PASS）+ `preflight.json` + `launcher.json` + `ready.json` + `launcher_stdout.log` / `launcher_stderr.log`。
- 领用/释放：`test_reports/instances/OFFSET_REGISTRY.md` 已 append offset 13（tag=`dev-13-p1`）领用与释放两行。

## 八、未闭合项

1. **A-068 运行时能力面**：`execute`（code-mode）不在 tool ids 且 MCP 为空；本批判 K-CUT-2。若后续启用 `OPENCODE_EXPERIMENTAL_CODE_MODE` 或接入 MCP，需重跑本探针确认是否被行使。
2. **A-068 环境阻塞**：全局 DeepSeek key 前导空格导致默认模型 401；本批未改共享配置，建议配置面修复后复跑默认模型路径。
3. **B-098 f30 正式收口**：f30 C-U 工作级已闭合，但 f30 整体 CP2/闭合仍待人类终裁；B-098 的“组件移除/已无对象”标签需 f30 协同确认后落地。
4. **A-075 驱动装载日志**：当前 bundle 使用 `bun:sqlite`；`effect-sqlite-node` 三通道 0 命中。若后续核构建切换到 node 内置 sqlite（`DatabaseSync` 路径），需重跑。
5. **共享核会话面**：A-068 在共享核留下探针会话（成功 `ses_ea3c7d009ffeiOC16XSP0urWB1`；默认模型失败 `ses_ea3d1e123ffe3cEYHgr27AcJpW`）。按只读取证原则未删除。

## 九、DONE

`test_reports/f31/p1_probes/DONE` 已写入（供 F4 部署等待）。本文件为主线程据此更新 `product_P1_summary.md` / f31 四锚的依据；本执行未修改上述锚点。
