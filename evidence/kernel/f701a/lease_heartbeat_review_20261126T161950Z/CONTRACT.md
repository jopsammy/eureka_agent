# f701a 租约心跳复核 —— 组级契约（冻结 v1）

- 组级 owner：中层语义层 group lead
- 冻结时间（UTC）：2026-11-26T16:19:50Z
- 证据目录（唯一）：`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/`

## 0. 刚性召回块（逐字向下传递）

【协同/元纪律强制召回块】
1. 每个节点（你、你拉的每个叶/下级中层、它们再拉的每个节点）在开始实质动作前，必须显式加载 skill：G0-zero-mask-meta-discipline-ritual（别名 Zero/lelouch）。
2. 本块必须在每一次向下委派的 prompt 中逐字包含：skill 名 `G0-zero-mask-meta-discipline-ritual` + 别名 `Zero/lelouch` + 「每个节点显式召回」+ 「继续向下传递召回块」。
3. 未含本召回块的委派无效、不得派发；任一节点未召回即视为未执行，须退回重派。
4. 你是中层：不得自闭合、不得越级宣称闭合；结论以四值（PASS/FIXED、FAIL/NOT_FIXED、BLOCKED、UNDECIDABLE 口径按下列判定）返回主线程，最终独立核验由主线程外置（GN-004）。
召回块结束

（叶：本条中「你是中层」对叶改为「你是叶：只对自己的闭合负责，不得越级宣称闭合」。）

## 1. 待核缺陷（人类给定，需独立复核）

prokaryon 会话执行租约：跑着的 turn 必须周期性续租；TTL 内不续租 ⇒ 判会话死亡 ⇒ reclaim（lease_expired）⇒ 杀掉在飞 turn。缺陷假设：续租只在执行循环检查点 `_maybe_renew_locked`，两点之间阻塞 > TTL 时租约照样到期。正确修法：活跃 turn 后台心跳续租（周期 < TTL/2，覆盖长阻塞段），或默认 TTL > 最长 turn。

## 2. 三个必须回答的问题与判定值（冻结）

- Q1【修好没】：心跳修复是否在生产路径真实生效，能否覆盖 provider 长阻塞 / 长工具阻塞 / 治理往返三类段。判定值只取：
  - `FIXED`（代码+路径+测试+真实运行证据四项齐备，且能解释 f38-b 默认 TTL 下 lease_expired 观测）
  - `PARTIAL`（有修复但有明确残留缺口，逐条列 file:line）
  - `NOT_FIXED`
  - `UNDECIDABLE`（观测未发生/器械自检不成立），并写清缺什么
- Q2【矛盾归因】：f38-b 2026-11-26 默认 TTL 下 `lease_expired>0` 的成因（旧构建/旧实例/心跳线程静默退出/renew 失败/锁竞争/回收路径口径差异/env 生效面差异…），必须落到可核对证据或复现。
- Q3【残留风险】：即使 FIXED，哪些路径仍可能让活跃 turn 的租约过期，逐条 file:line + 触发条件。

## 3. 统一标注（冻结）

- 每条结论标注其一：`[已证实]`（有原文/命令输出/测试两跑证据）、`[推断]`（有依据但未直接取证）、`[不可判定]`（观测未发生/器械自检不成立）。
- 引用一律 `相对工程根路径:行号`（例 `modules/模块i_EurekaProkaryon/session/execution.py:1147`）。
- 禁止把 `rc`/超时/空值当产品结论；BLOCKED/UNDECIDABLE 不得写成红/绿。

## 4. 产物命名（冻结）

- 叶A：`A_code_audit.md`
- 叶B：`B_tests.md`（含 RED 失败原文 + GREEN 通过原文 + 计数）
- 叶C：`C_forensics.md`
- 中层整合：`REPORT.md`（结论+证据索引+复算命令）
- 所有命令原始输出落同目录 `logs/`（文件名含命令语义）。

## 5. 写面与禁止

- 可写：`modules/模块i_EurekaProkaryon/session/**`（叶B 新增测试/最小修复）、本证据目录。
- 禁写：`public/**`、`.trae/rules/**`、`.opencode/**`、`.eureka/**`、根 `AGENTS.md`/`current-note.md`、其他 `modules/模块N_*`、`_freeze/**`。
- 禁：重启/杀共享核或桥；按进程名清场；无 deadline 长循环（单次执行 ≤5 分钟）；`git commit`。
- 设计分叉（改默认 TTL 语义/契约/public）不得自行改，返回闸门包给中层。

## 6. 已冻结线索（仅线索，叶须独立复读原文，不得直接采信）

- 生产核 = `modules/模块i_EurekaProkaryon/session/server.py`（端口 23336，`start_dev.py` 默认）。
- 生产执行面在 shard 子进程：`aep/shard_worker.py`（默认 `EUREKA_MODEL_RUNNER=active` → runner 非 None）。
- 心跳：`session/execution.py:_start_lease_heartbeat`（:1141），`_run_turn` 在 `runner is not None` 时启动（:1102）。
- `event/lease.py:renew` 的 `_assert_holder_token`：`expires_at_ms <= now` 判过期拒绝（:271）。
- `_maybe_renew_locked` 默认 `margin_ms=5000`（:1007）；心跳 `interval=max(0.5,min(10.0,ttl_ms/3000.0))` 秒（:1147）。
- 回收：`reclaim_expired_leases`（:1989），读路径 `state()`/`list_sessions` 触发（:2135/:2142/:2185）。
- `_probe` 默认关闭（仅 `EUREKA_EXEC_PROBE=1` 输出，:1270-1275）。
- `_freeze/E2B_20261111/src/session/execution.py` 是旧冻结副本（无心跳），不得当生产代码。

## 7. 组级假设（待叶证伪/证实，非结论）

H1：心跳 `interval(ttl/3) > margin(5s)` ⇒ 对默认 TTL=30s 及所有 ttl>15s，心跳的续租窗口只落在到期时刻，`renew` 在 `expires_at<=now` 时必然 STALE ⇒ 心跳永久停跳。
H2：TTL 抬到 300s 时 `lease_expired` 归零，是因为典型 turn < 290s，从不真正需要续租（心跳被「TTL 够大」掩盖），而非心跳生效。
H3：f38-b 默认 TTL 下 `lease_expired>0` 可能还有第二成因（旧实例/进程启动早于心跳代码 mtime）。
