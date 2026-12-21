# F21 B2 K5 终局复测报告 —— 首启 DB 迁移修复验证（2026-10-06 00:12–00:25）

> 复测标的：`utils/index.ts:7-28` getResourcePath 祖先上溯修复（`ELECTRON_ENTRY=out-offset-N/main` 下 resources/database/drizzle journal 可达）。预算 1 次真 spawn，已用，不重试。
> 证据根：`d:\eureka_agent\test_reports\f21\live\b2final\`。

## 三值终局结论：**未达成**（api 23433 未就位）；**但本次修复标的（DB 迁移）= 修复有效，已实证闭环**

### 判据全表

| 判据面 | 结果 | 证据 |
|---|---|---|
| I8 红先证（四口反事实） | ✅ raised（缺 [5273,9433,23433,4196]） | `k5_result.json` i8.red |
| I7 入口 + 弹层预览谱 | ✅ spawnBtn=1；预览「dev-100（offset 100）5273/9433/23433/4196；桥共享 8770」 | `k5_button_anchor.png` / `k5_confirm_popover.png` |
| trusted 确认 → 真 spawn | ✅ toast「已拉起 dev-100（pid 29912）」（00:15:38） | `k5_toast.json` |
| vite 5273 / cdp 9433 就位 | ✅ +10.1s / +15.6s（electron 完整引导） | `k5_spawn_poll.json` + 实例日志 |
| **DB 迁移生效实证（修复标的）** | ✅ **MigrationService 找到 journal → v0→v8 九迁移全 completed（「All migrations completed successfully」00:15:55）+ 8 data migrations 全跑；sqlite 直查新实例 `userData\Data\agents.db`：12 表，`scheduled_tasks` 存在**；上轮 `no such table: scheduled_tasks` ERROR 消失 | `start_dev_dev-100.log` 00:15:54–55 段 + `k5_final_evidence.json` db_tables |
| **api 23433 就位（核心判据）** | ❌ 420s 未就位。**第二层根因（本轮暴露，与本次修复无关）**：`MainEntry API server config: { enabled: false, port: 23433 }`（00:16:05）——`Redux store not ready → fallback defaults → enabled=false` → ApiServer 从不启动（`isRunning hasServer:false` 刷至 kill 点）→ start_dev 等待器 180s 超时「候选端口 (23433, 23434) 均未监听」 | 实例日志 00:16:05 / 00:18:49 段 |
| userData 完整性 | ✅ 2164 文件（electron 全套产物） | `k5_final_evidence.json` userdata |
| runtime_ports 一致 | ✅ tag/offset/vite/cdp/kernel 全等值；api=null（与 enabled=false 诚实落盘一致）；bridge=null（attach 共享语义） | `k5_final_evidence.json` runtime_ports |
| **基线连坐存活** | ✅ **24 采样点全程 alive、owner 恒定**（21044/28180/20568/28036） | `k5_result.json` baseline |
| 受控关闭 + 零残留 | ✅ kill_tree(29912)；四口空；`out-offset-100/`+`.vite-offset-100/`+实例目录+runtime_ports 全清核对 | `k5_artifact_cleanup.json` + `k5_final_evidence.json`（residue_clean=true） |
| kernel 4196 | — 懒拉起语义（非缺陷） | 日志「请在 Cherry GUI 一键拉起」 |

### 分层归因（红先证纪律：逐层实证）

- **L1（上轮红项，本轮修复标的）：首启 DB 无 schema 迁移 → ✅ 已修复生效**（journal 可达、九迁移全绿、scheduled_tasks 表实证存在、原 SQLITE_ERROR 消失）。
- **L2（本轮暴露的下游独立缺陷）：新实例首启 ApiServer 默认 `enabled=false`**——`Failed to get providers from Redux store` → `ApiServerConfig source:'defaults'`（enabled:false）→ ApiServer 不启动。对照：基线 api 能起（23334，人类在基线配置里开过）。**该缺陷在 L1 修复前被 SQLITE_ERROR 掩盖**（check/start 先撞表错误），属首启配置默认值问题，建议立项（如：多开/自迭代实例首启注入 `apiServer.enabled=true` 默认，或 MainEntry 对谱内实例强制启用）。
- kernel mirror WARN 流 = kernel 懒拉起语义衍生，非缺陷。

### 异常/器械登记

- E1：本棒前两轮脚本弹层超时（8s/40s）——根因 = **blackbox panel 遮挡 spawn 按钮**（上轮 K6 脚本点开 panel 后未 Esc 关闭的我的 UI 残留；`elementFromPoint` 实证按钮中心命中遮挡 DIV）。已 Esc 关闭 + 前置闸吸入器械（`k5_final.py` pre_gate）。非产品缺陷；spawn 未发生、零现场。
- E2：基线 kernel 4096 owner 换血 27220→20568（懒拉起语义下基线 kernel 重启过；本轮 S0 以新值 20568 为基准，全程恒定）。
- E3：基线 api 在 23334（23333 占用回退，主线程登记）——与本案无关，未触碰。
- E4：spawn 走产品按钮（非手动 start_dev.py）；关闭 PID 精确 taskkill /T /F；基线四口全程未被触碰。

### 产出物

`k5_final.py` / `k5_evidence.py` / `diag_click.py` / `close_panel.py` + k5_result.json / k5_toast.json / k5_spawn_poll.json / k5_artifact_cleanup.json / k5_final_evidence.json / k5_button_anchor.png / k5_confirm_popover.png / diag_page_state.png + `start_dev_dev-100.log`（三轮 append，本轮 00:15:38 起 1177 行）。
