# E2 · module16 Rust TUI control client — notes（FC12 主承载 / FC10 横切）

> 工作包：f48 `gui-tray-lifecycle` · E2（leaf）
> 日期：2026-12-04 · 三值：**未闭合**
> 依据：`spec.md §三 FC10/FC12 · §附录A.5`；`topology.md §三 E2 · §九 E2 brief`；`checklist.md §6.1`；`EurekaControlEndpoint.ts`（E3 契约）

## 1. 做了什么（写面，严格逐文件）

| 文件 | 类型 | 内容 |
|---|---|---|
| `modules/模块16_TUI终端面/src/main.rs` | 改（**仅 1 行**） | 顶部加 `mod control;` |
| `modules/模块16_TUI终端面/src/control/mod.rs` | 新增 | 模块导出 |
| `modules/模块16_TUI终端面/src/control/client.rs` | 新增 | control client + 单测 |

未写：command.rs / app.rs / modal.rs（E1/W3）、Cargo.toml（无新增依赖，复用既有 `ureq="2"` + serde_json）、其它任何文件。

## 2. 接口 / 契约对齐（E3 `EurekaControlEndpoint.ts`）

- 路径：`POST /control/system-quit`（`CONTROL_SYSTEM_QUIT_PATH`）。
- 鉴权：`Authorization: Bearer <token>`（`auth_header_value` 构造）。
- descriptor：schema `eureka-tui-control/v1`，字段 `{baseUrl, token, instanceTag, pid, schema}`。
- env：`EUREKA_CONTROL_BASE_URL` / `EUREKA_CONTROL_TOKEN` / `EUREKA_INSTANCE_TAG`（`resolve_from_env` / `from_process_env`）。
- 失败诚实返回：`ControlError{BadRequest|BadDescriptor|Unauthorized|NotFound|Unavailable|Status|Transport}`；**绝不 kill、绝不假成功**（FC12）。

纯函数拆分（便于单测、不触网）：`join_system_quit_url` / `build_system_quit_request` / `auth_header_value` / `parse_descriptor` / `resolve_from_env`；`request_system_quit` 承担真实 POST。

## 3. 测试结果（cargo test，Python subprocess 调 cargo）

### GREEN（`cargo test --quiet control::`）
- RC = **0**；13 passed / 0 failed。
- 覆盖：缺 baseUrl→错误(不联网)、**缺 token→错误(不构造/不发送)**、URL 拼接（带/不带尾 `/`）、descriptor 合法解析、非法 JSON/缺字段/错 schema→错误、Bearer 头构造、env 解析、端点不可达→Transport/Unavailable 不 panic、本地 401 桩→Unauthorized 分类。
- 日志：`test_reports/gui-tray-lifecycle/fc12/E2_GREEN.log`

### RED（`EUREKA_E2_RED=1 cargo test --quiet control::`）
- RC = **101**；12 passed / **1 failed**（`red_counterfactual_missing_token_should_be_allowed`）。
- 语义：反事实断言「无 token 应允许构造请求成功」**失败** → 证明 GREEN 的「无 token → BadRequest」非恒真。红先证两跑成立。
- 日志：`test_reports/gui-tray-lifecycle/fc12/E2_RED.log`

### 全 crate 存量失败（与本点无关，如实登记）
- `cargo test --quiet` 全量：RC=101，443 passed / 1 failed。
- 失败：`ui::cjk::tests::layout_chrome_avoids_ambiguous_width_glyphs`（`src/ui/cjk.rs:186`，因 `layout.rs` 含 U+2192 `→`）。
- 归因：E2 未触碰 `ui/layout.rs` 或 `ui/cjk.rs`，为**既有存量问题**，非 E2 引入。

## 4. 三值与未闭合项

- **三值 = 未闭合**：E2 client 单测完成 ≠ FC10/FC12 端到端。
- 未闭合：
  1. E1/W3 命令/UI 二选一接线（E2 仅提供 `request_system_quit` 供其调用）；
  2. live 故障注入（停真实控制端点 + 后端 PID 不变断言）属后续 VB-TUI live；
  3. 成功路径 200 真实端点收件 live 验证（单测仅以本地 401 桩验证分类）。
- 阻塞：无（cargo 未触 5min 时间墙，编译走既有 target 缓存，~3s）。

## 5. 复算命令

```
python -c "import subprocess; d=r'D:\eureka_agent\modules\模块16_TUI终端面'; p=subprocess.run(['cargo','test','--quiet','control::'],cwd=d,capture_output=True,timeout=290,encoding='utf-8',errors='replace'); print('RC',p.returncode); print((p.stdout or '')[-4000:])"

# RED
python -c "import subprocess,os; d=r'D:\eureka_agent\modules\模块16_TUI终端面'; env={**os.environ,'EUREKA_E2_RED':'1'}; p=subprocess.run(['cargo','test','--quiet','control::'],cwd=d,capture_output=True,timeout=290,encoding='utf-8',errors='replace',env=env); print('RC',p.returncode); print((p.stdout or '')[-4000:])"
```
