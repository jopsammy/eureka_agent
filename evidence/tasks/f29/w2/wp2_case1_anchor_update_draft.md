# f29 checklist §十五 追加草稿（交 GL，不直接改 spec）

> 状态：**草稿**。按委派要求，本执行者未改 `.trae/specs/f29-runtime-config/**`；是否并入 `checklist.md §十五`（append-only）由 GL 裁定。
> 证据根：`test_reports/f29/w2/wp2_case1_rerun_20261103.json`

## 建议追加行（FC2 表）

| 判据 | 证据（文件） | 三值 | 未闭合原因 |
|---|---|---|---|
| **FC2** | `wp2_real_migration_run_20261103T011950.json`（case-1，37/38，仅 IN-02 红）/ `wp2_real_migration_run_20261103T012257.json`（case-2，38/38 PASS）/ `wp2_real_migration_run_20261103T013125.json`（case-3，38/38 PASS）/ `wp2_case1_rerun_20261103.json`（IN-02 修复后 case-1 复跑：**资源闸门中止，未产出回合证据**） | **未闭合** | case-1 复跑在 preflight/snapshot 阶段 avail 5579MB < 6144MB，按资源纪律停手；**无回合证据、无 38 条断言结论**，判 `当前不可判定`（非产品红）。IN-02 修复面本身已在核侧验证：`GET :4096/skill` 200 / 52 skills / 含 `eureka-migration`。 |

## 建议并入的「本轮复跑记录」段（append-only）

**2026-11-03 02:18-02:22 · case-1 复跑（IN-02 修复后，offset 22）**

- 共享面预检：核 4096 owner 36228（`/global/health` 200）、桥 8770 owner 39560（`/healthz` 200，`kernelChannel=up`）、人类 Cherry 23333 owner 38440；均未重启/未触碰。
- 修复面核验（IN-02）：`GET :4096/skill` = 200，52 条，`has_eureka_migration=true`。
- 环境准备：dev-22 launcher pid 44936；vite 5195 owner 33300；cdp 9355 / api 23355 owner 43964。当前活动 agent 初始为 `cherry-assistant-default`（名称 Eureka Assistant），经真实 UI 下拉切换至 `eureka`（`agent_1792545136720_f52o0exgl`）后 dry-run 八项前置全绿。
- 复跑：`--execute --offset 22 --reset --write --deadline 300`，02:20:17 启动；资源采样 7108 → 6622 → **5579MB**（02:21:49，<6144 硬门）→ 按纪律立即停止，未自动重试。脚本在最终落盘前被终止，**无 `wp2_real_migration_run_*.json`**、无注入/会话/对账/指纹证据。
- 判定：WP2 = `当前不可判定`（资源中止，非产品红；器械自检不完整：注入/会话未发生）；FC2 = `未闭合`。
- 清理：`taskkill /PID 44936 /T /F`，5195/9355/23355 全部 closed；共享面 owner 前后一致；avail 7000 → 9076MB；未写 `OFFSET_REGISTRY`；launcher PID 44936 交 GL 登记。
- 下一入口：avail 余量恢复（建议起 dev 前 ≥10000MB）后重跑 case-1；或人类授权受控放宽单轮资源门。**不得自动重试。**

## 与既有 §十五 的关系

- 既有「D-WP2-1~5 已修 + 红先证」「case-2/case-3 PASS」「FC2 未闭合」结论**不变**。
- 新增的唯一事实：IN-02 的**发现面修复已生效**（核侧 skill 列表可证），但 case-1 的**端到端复跑证据仍缺**（资源中止），故 FC2 不能收口。

---

## 2026-11-03 b 轮 · 三案复跑（offset 22，资源门达标后）

> 本段为第二轮草稿（append-only）。执行者仍未改 `.trae/specs/f29-runtime-config/**`。证据根：`wp2_real_migration_status.json` / `wp2_w2b_runs_index.json` / 各 `wp2_real_migration_run_20261103T03*.json`。

### 建议追加行（FC2 表）

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC2** | WP2 | `wp2_real_migration_run_20261103T031806.json`（case-1 PASS 38/38）/ `…031452.json`（case-3 PASS 38/38）/ `…032604.json`（case-2 FAIL 36/38：RC-07 + RC-09）/ `wp2_w2b_concurrent_writes.json`（RC-09 归因）/ `wp2_w2b_preflight.json` / `dev22_cleanup.json` | **未闭合** | case-1、case-3 已全绿并具备端到端证据（含 IN-02 skill 拉起、六行对账、源指纹）；case-2 因 **RC-07 行为面红**（agent 在 specs 目标额外生成 topology.md/checklist.md、config 合并产出 settings.json，reconcile 未按 `references/批量迁移校验.md §2` 给机读 `extra_attributed`），2/3 带 `--reset` 轮次复现；同轮 RC-09 为**并发器械假红** |

### 三案逐案（本轮）

- **case-1（默认无令牌）**：PASS 38/38。会话 `ses_e624fa111ffevEymRlkKnT3dww`，156.6s；六行 = rules 只读对照 / skills 已迁移（新增 4）/ agents 只读对照 / specs 阻塞 / config 阻塞 / documents 阻塞；IN-02 = skill 拉起 `completed`；fixture V4、真实 `.trae`/`.opencode`/`.eureka` 指纹全等。
- **case-2（--token，`--reset`）**：FAIL 36/38（`ses_e62480095ffekouV3wYmYsmWn6`，134.7s）。RC-07 红：`v3.unattributed` = `specs/{trae,opencode}-spec/{topology,checklist}.md` + `config/settings.json`；RC-09 红 = 并发写入（03:24:02 模块12、03:25:37 f27）。
- **case-3（--expect-failure refuse）**：PASS 38/38。会话 `ses_e6250c73fffe1UOmW8rgtP3VNv`，37.3s；整体拒绝 + 六项 `new_files=0`；IN-02 按负向用例记 N/A。

### 器械缺陷（建议 GL 裁定后并入 `assertions.md` / 脚本）

| 编号 | 现象 | 影响 | 建议修法 |
|---|---|---|---|
| **D-WP2-6** | PF-05/PF-07 无就绪等待与设置步骤：dev 冷启动时 llm/agents store 未水合，且默认活动 agent = `cherry-assistant-default` | case-1 首次尝试判 `当前不可判定`（器械假红） | preflight 增加「providers 非空 + activeAgentId 非空」等待（≤60s）；或把 agent 断言下移到 `turn.session.agent` |
| **D-WP2-7** | RC-09 对真实 `.trae` 全树取摘要，含 `.trae/specs`、`.trae/documents` | 多开并行下系统性假红（本轮 5/8 次；静默窗口两次全绿） | 收窄到 `.trae/{rules,skills,agents}` + `.opencode` 全树 |
| **D-WP2-8** | case-2/3 未强制 `--reset` | case-2 首批 RC-03 假红（skills 已迁移 → `new_files=0`） | 每案强制 `--reset` |
| **D-WP2-9**（行为面，非器械） | agent 间歇在 specs 目标补 `topology.md`/`checklist.md`、config 合并 `settings.json`，且未给机读 `extra_attributed` | case-2 RC-07 红（2/3 复现） | 由 skill 侧决定：要么禁止额外骨架，要么强制写 `files.extra_attributed`（机读） |

### 环境与资源

- 资源门：起 dev 前 avail 7845 → 165s 达 10879.9MB（≥10000）后出手；运行中最低 7041MB，未触 <6144 停手线。
- 共享面：4096 owner 36228（guardian 12420）、8770 owner 39560、23333 owner 38440，前后一致，未重启。
- 清理：`taskkill /PID 23576 /T /F`；5195/9355/23355 全 closed；avail 9093 → 11346MB；未写 `OFFSET_REGISTRY`。

### 下一入口

1. GL 裁定 D-WP2-6/7/8（若采纳，先红先证再改脚本，38 条总数不变）。
2. case-2 待 D-WP2-9（skill 输出契约）定夺：若认定「四锚骨架为越权」，则为产品行为红，需修 skill；若认定「补骨架合法」，则须要求机读 `extra_attributed`。
3. 上述两者闭合后，在静默窗口复跑 case-2 即可判 FC2。
