# f28 · F28-COORD · 共享桥 8770 部署 W4-M2 · 协同准备 brief

> **角色**：F28-COORD 协同准备叶（纯静态/只读；不重启共享桥、不启 dev、不跑 live、不碰 23333）。
> **叶 task_id**：主线程内联（未拉子代理；无自报 `task_id`；由拉起方捕获/登记）。**非声明**：本 brief 不宣称 f28 / C3 / C5 / C6 / C7 / C8 闭合，不宣称部署完成，不宣称任何产品 PASS。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文 `spec.md / topology.md / tasks.md / checklist.md` + `note.md`；另读 `ledger/{w4m2_impl_brief,w5_live_brief}.md`、`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md`（f28/Q3/Q5/Q6、W4-M2/TK-6 段）、`test_reports/f28/w5/8770_deploy_and_session_cleanup.json`、`ledger/s_c3_package.md §四`。

---

## 〇、首屏结论

| 项 | 结论 |
|---|---|
| 协同锚点 | `.trae/specs/s5-finalization/ledger/decision_reconciliation/coord_8770_deploy.md`（已建 v0） |
| 只读证据 | `test_reports/f28/coord_8770/evidence/preflight_readonly.json` |
| 是否执行重启 | **否**（本叶零重启/零停止/零 spawn/零 live） |
| 设计分叉/阻塞 | **无硬阻塞**；登记 **DF-1**（Q6 启动迁移不可逆 tombstone 4 键）+ **DF-2**（无 pre-W4M2 字节基线）两项待人类/owner 处置 |
| 人类待裁 | 窗口授权选择题 A/B/C/D（锚点 §九） |

## 一、核心事实（只读实测 2026-11-08 10:20）

- 共享桥 8770：PID **24132**，start **2026-11-08 06:27:21**；healthz 200、kernelChannel up、kernelBaseUrl `http://127.0.0.1:4096`、instanceTag `dev-default`。
- 共享核 4096：PID **29888**，start **08:48:40**（他线重启，非本叶）；`/api/health` 200。
- 源码 head：`u0_http_bridge.py` mtime **06:55:30**（289567 B，sha256 `69217D94…`）；`u0_capability_ledger.py` mtime **06:55:28**（15843 B，sha256 `15825DB8…`）→ **均晚于进程 start** ⇒ 运行态不含 W4-M2。
- 运行态已含：I4 consumer（`GET /api/capability/semantics` 200/12、1.0.0/1.1.0）、F3-A、capability 路由表 → **重启增量 = 仅 W4-M2**。
- 账本：50 行；旧格式 compact **4**、v2 compact **0**、tombstone **0** ⇒ Q6 启动迁移一次性 tombstone **4** 条（有界、不可逆）。
- madoka：`madoka_state.json` enabled **true** / phase **eureka** / rev 10（10:18:05）⇒ 重启后 eureka 态门控通过；chat 态能力调用将 503 `madoka_inactive`。
- git：`u0_http_bridge.py` / `u0_capability_ledger.py`（及测试）= **未跟踪 ??**、无历史、无 `pre/` 快照 ⇒ **无字节级回滚基线**。

## 二、变更内容（桥侧 = 两文件）

- **Q3**：`_capability_error_payload` 消费 `map_error`，错误载荷语义化（`code/category/retryable/message` + `internal`），保留内部码。
- **Q6**：compact 键 `content-v2-<count>-<sha1(id+parts)[:16]>-<provider>_<model|nomodel>`；`interprocess_key_lock`（目录锁 + stale + 有界等待降级）；`migrate_legacy_compact_keys`（启动 tombstone 旧键）。
- **madoka**：`_forward_capability` 前置 `is_madoka_enabled()`，chat 态 503。
- （**Q5** 属 cherry 渲染层，不在桥重启范围；**Q7** 证据/治理。）

## 三、受影响清单（ack）

f26（madoka 门控）/ f27（B7 5/5，重启=0 客户端窗口）/ f29（U0 区段）/ f34（投影 live）/ f36（共享面纪律）/ f37（B7 对账）/ f39（终止桥）/ f24-B2（活测）/ 人类 Cherry 23333。逐条 ack 见锚点 §八.2。

## 四、建议窗口 / 前置 / 回滚

- **窗口**：避开在飞 live（本叶观测 10:16–10:18 有 madoka UI 开关活动）；资源 free≥6144MB（目标 8192）；单实例串行；核 4096 不重启。
- **前置**：复核 8770 owner/start；核 4096 health；无在飞 live + 各 owner ack；只读快照 head 两文件 + 账本；记录旧键数=4；确认 madoka 状态；资源门；不按名/端口模糊杀。
- **回归**：healthz 200/kernelChannel up；semantics 200/12；Q3 语义载荷；Q6 键/回放/迁移计数；madoka chat 503。
- **回滚**：R0 同 head 再重启（确定性）；R1 按变更档反向改码 + 重测（非字节恢复）；R2 tombstone 不可逆（4 行，有界）。**DF-2**：无字节基线 → 建议先补 pre-W4M2 基线（人类选项 C）。

## 五、人类选择题（锚点 §九）

A 授权窗口重启 / B 暂缓 / C 先补基线再部署 / D 仅部署 Q3+madoka、延后 Q6。

## 六、边界

未重启/停止/替换 4096 或 8770；未碰 23333；未起 dev；未跑 live；未写 `public/` / `current-note.md` / `DECISION_SHEET.md` / 产品码 / 四锚正文。只写：本 brief + 协同锚点 + `test_reports/f28/coord_8770/**`。
