# f42 · 7F-1 执行结果（构建 + 受控重启 + 就绪验证）

- 时间：2026-11-27 17:40–17:55 +08:00
- 角色：f42 支线 7F-1 叶｜协调方：本 session 主线程
- 协同通告：`test_reports/f42/wiring/BRIDGE_RESTART_NOTICE.md`（17:40:46）

## 四值：**BLOCKED**（8770 生产重启被“既有账本分叉”阻断）
> 说明：**新代码与重建后的 TUI 本身验证 PASS**（见 §3）；8770 无法起来的唯一原因是**仓库既有数据缺陷**，不属本叶可写面（只写 `test_reports/f42/wiring/**`），需授权后修复再重启。

## 1) 构建（step2）—— PASS
- cargo `build --release --bin eureka-tui`（Python subprocess，deadline 包裹，48.76s）
- release：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`
  - 旧：size 2,414,080 / mtime 02:12
  - 新：size **2,550,784** / mtime **17:42:01**
  - sha256 **f609979e9a0ef7c8f24d5f5a2f4f84de448d657889c9c049d0e858f1bd0e4118**
- 证据：`7f1/build_result.json`

## 2) 受控重启 8770（step3）—— BLOCKED
- 旧状态：bridge pid **28544**（`/api/session`=404），guard dev-11 **2444**、guard default **35388**（两守护同口竞态：35388 长期 `detect_occupied_no_health`）。
- 按 `u0_bridge_standalone --stop`（自有机制、仅精确单 PID、guard 先于 bridge）停：
  - dev11 → guard 2444 killed + bridge 28544 killed ✅
  - default → guard 35388 killed（bridge 已死）✅
- 7770 排空后启动新 guard（canonical default 配置，新代码 `u0_http_bridge.py`）→ **首启即崩**：
  ```
  u0_http_bridge.py:10068 run_bridge -> governance_settle_recovery()
  u0_governance_consumer.py:1642 settle_recovery_required_submissions -> _submission_store()
  modules/模块3_控制面闸门/submission_store.py:293 _apply
  SubmissionStoreError: 事件序列不连续: gn004-prokaryon-lease-heartbeat-20261127-01
  ```
- **根因（实测）**：共享账本 `modules/模块3_控制面闸门/data/submission_events.jsonl` 对同一 submission 出现**重复 sequence=6**：
  - L4279 `recovery_required`（madoka, 00:45:54）——重启误标的待恢复态
  - L4303 `execution_succeeded`（governance_agent, 00:52:13）——**真实终态**
  - 旧桥 28544 于昨日 17:24 启动，早于 00:52 的损坏写入，内存态未重载故未暴露；**新代码启动即 `_submission_store()` 全量重放，必崩**。
- 回退说明：旧代码不可恢复（`git` 无任何 commit；文件 untracked 且已被新代码覆盖，`.pyc` 亦为新码 16:34）。按“同命令重启”只会再触发同崩溃 → 诚实报 BLOCKED，未谎称 PASS。

## 3) 新代码 / 新 TUI 在“去分叉账本副本”上的忠实验证 —— PASS（隔离端口 8774，不触碰 8770/真账本）
- 红/绿：真账本 load **RAISED**；去掉 L4279 后整本 **load OK**，该事务投影 = `execution_succeeded` v6（证明唯一缺陷即此重复行）。
- 端点（新码）：
  - `GET /api/session` → **200**，`data.sessions` 为数组，count=13，source=`kernel:/session`
  - `GET /api/session/active` → **200**
  - `GET /api/capability/semantics` → **200**，count=12
- TUI（**重建后的 release 二进制**）ConPTY 注 `/sessions`：弹窗出现、**无错误标记**，按 PID 关闭（exit 1）。
- 证据：`7f1/verify_dedupe_20261127_175230/`（result.json / frames / api_*.json / dedupe_proof.json）
- 隔离实例已按精确 PID 清理（tui 42956 / bridge 41612 / guard 19848），8774 已释放。

## 4) 停机/恢复时长 · pid 变迁
- 旧 bridge **28544** → 停于 **≈17:46:53**；此后 8770 **持续无服务（BLOCKED，未恢复）**。
- 恢复时长：**未恢复**（需授权修复账本后重启）。
- 新 guard 27536 首启崩溃退出；无遗留。

## 5) 他路影响
- 共享核 23336 **未动**（kernel_guardian 14020 正常）。
- 另一支线实例（`start_dev.py --foreground` pid 20152，17:49 起）自有隔离桥 **8850/pid 2672 未受影响**（我全程未触碰，仅共享 8770 动过）。
- 真账本**未修改**；未留任何分叉/影子账本运行。

## 6) 待人类授权的最小修复（推荐）
删除真账本 **L4279**（被 L4303 `execution_succeeded` 取代的重复 `recovery_required` seq6），随后重跑受控重启即可让 8770 以新代码上线。该行删除已被“整本 load OK + 目标终态正确”实证。
> 此操作落在 `modules/模块3_控制面闸门/data/**`（治理审计账本），**超出本叶写面**，故未擅自执行。
