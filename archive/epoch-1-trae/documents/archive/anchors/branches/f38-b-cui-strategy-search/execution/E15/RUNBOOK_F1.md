# RUNBOOK · F1-v2 / B4 运行与回退（W99）

> 面向运维/人类操作者的**操作手册**。只讲「怎么做 + 看哪里」，不讲研究结论。
> 适用范围：`start_dev` 拉起的 CUI checkpoint producer（`u0_cui_producer`）+ B4 独立学习进程。
> 纪律：不重启共享核/桥；只按自身 PID 树清理；单次操作 ≤5min。三值：已确认 / 未闭合 / 当前不可判定。

---

## 0 默认状态（先确认你在什么档）

| 项 | 默认 | 说明 |
|---|---|---|
| producer | **拉起** | `start_dev` 默认 `--arm F1-v2 --f1-arch b4` |
| 学习架构 | **b4** | 独立学习进程；b4 起不来自动降 b3（线程） |
| 臂 | **F1-v2** | Hawkes 信号层，稀疏打点；固定点（五时点 + turn_start）不减 |
| fail-closed | **开** | 快照缺失/损坏/版本不符 / 学习器死且 q 过期 → 回 S0 |

确认命令（PowerShell，替换 `<instance>`）：

```powershell
python D:\eureka_agent\start_dev.py --status --tag <instance>
Get-Content "D:\eureka_agent\test_reports\instances\<instance>\cui\f1_status.json"
Get-Content "D:\eureka_agent\test_reports\instances\<instance>\cui\f1_arm_state.json"
```

`f1_status.json` 关键字段：`arm`（当前真实臂）、`f1_arch`、`disabled`、`f1_learner.dropped/restarts/snapshot_version/stale`、`recent_alerts`。

---

## 1 开关总表（在哪一层生效）

| 开关 | 归属 | 生效时机 | 作用 |
|---|---|---|---|
| `EUREKA_F1_DISABLE=1` | env | producer 启动时 | **仍拉起 producer，但自降 S0**（记 `f1_disabled_by_env`） |
| `start_dev --no-cui` | start_dev | 启动 | **完全不拉起 producer** |
| `start_dev --cui-arm S0` | start_dev | 启动 | producer 以 S0 启动（干净回退） |
| `start_dev --cui-arm F1-v2` | start_dev | 启动 | 指定臂 |
| `start_dev --cui-arch b4\|b3\|inline` | start_dev | 启动 | 学习架构（b4 独立进程 / b3 线程 / inline 同步） |
| `start_dev --cui-snapshot <path>` | start_dev | 启动 | 指定 F1 快照（传 `--f1-snapshot`） |
| `--arm <S0\|F1-v2\|...>` | `u0_cui_producer` | 启动 | 直接指定臂（start_dev 下由 `--cui-arm` 映射） |
| `--f1-arch b4\|b3\|inline` | `u0_cui_producer` | 启动 | 直接指定架构（start_dev 下由 `--cui-arch` 映射） |
| `EUREKA_F1_ARCH` / `EUREKA_CUI_F1_ARCH` | env | producer 启动 | 架构；`EUREKA_CUI_F1_ARCH` 优先 |
| `EUREKA_B4_STALE_MAX_S` | env | learner 启动 | 陈旧 q 上界（秒）；非法值回落派生默认 |

> **回退不是热生效**：以上均在 producer/stack 启动时读取。改 env/flag 后需重启**本实例** producer（或整栈）。当前无热切通道（登记项，见 RUN_GAP_W99 §3）。

---

## 2 禁用 F1（三档，按力度）

```powershell
# A. 只关 F1、继续产 S0 打点（推荐；保留 checkpoint 能力）
$env:EUREKA_F1_DISABLE="1"; python D:\eureka_agent\start_dev.py --tag <instance> --replace

# B. 指定臂回 S0（等价于 A 的启动期形态，不依赖 env）
python D:\eureka_agent\start_dev.py --tag <instance> --cui-arm S0 --replace

# C. 完全不拉起 producer（彻底不产 checkpoint）
python D:\eureka_agent\start_dev.py --tag <instance> --no-cui --replace
```

回退后验证：`f1_status.json` 的 `arm` 应为 `S0`；`f1_events.jsonl` 若来自 A 档应含 `f1_disabled_by_env`。

---

## 3 切 B3 / inline / 换快照

```powershell
# 切 b3（进程内线程，无独立学习进程）
python D:\eureka_agent\start_dev.py --tag <instance> --cui-arch b3 --replace

# 切 inline（同步学习，无解耦；低风险路径）
python D:\eureka_agent\start_dev.py --tag <instance> --cui-arch inline --replace

# 换快照（默认用 cui/f1/snapshots/cold_start_v2.json）
python D:\eureka_agent\start_dev.py --tag <instance> --cui-snapshot D:\path\to\snapshot.json --replace
```

快照必须与 `F1PolicyV2.VERSION` 和 `BUCKET_SPEC` 一致，否则 fail-closed 到 S0（见 §4 坏快照）。

---

## 4 常见故障处置

| 症状 | 观测 | 处置 |
|---|---|---|
| **学习进程死** | `f1_status.json.f1_learner.alive=false`、`restarts` 增长；`f1_events.jsonl` 含 `f1_learner_started` / `f1_b4_start_failed` | 自动重启至 `max_restarts`(默认 3)；用尽后 `f1_b4_failclosed` → S0。检查 `cui_producer.log`；必要时 `--cui-arch b3` 兜底 |
| **陈旧 q（f1_stale_q）** | `f1_events.jsonl` 有 `f1_stale_q`；`f1_status.json.f1_learner.stale=true`、`staleness_s≥stale_max_s` | 已自动降 S0（不服务冻结 q）；确认学习器能否重启；长冻结可下调 `EUREKA_B4_STALE_MAX_S`（代价：假降级率上升，见 HARDENING_W92 §4） |
| **坏快照** | `f1_events.jsonl` 有 `f1_b4_snapshot_quarantined` / `f1_load_failed`；`checkpoint_bad_path` 指向 `.bad` | 坏文件已隔离为 `<path>.bad` 并冷启动基线；确认后删除 `.bad` 或换 `--cui-snapshot` |
| **环满（dropped 增长）** | `f1_status.json.f1_learner.dropped>0` | 学习器跟不上决策速率；通常无害（丢观测，不丢 checkpoint）。持续增长则降载/切 b3/inline |
| **学习器反复崩溃** | `restarts` 到 3 且 `dead=true` | 不循环（有上限）。修复后重启本实例；排查 `cui_producer.log` |
| **provider 挂** | 无新回合 → 无 checkpoint；F1 本身不直接依赖 provider | 恢复 provider；F1 在无事件时静默（S0 idle 边界仍可产） |
| **桥/代理挂（HSG flap）** | producer `exit_reason=eof` 后进程退出；`cui_producer.log` 见连接错误 | **当前 producer 无自动重连/看护**（登记项）：重启本实例 producer/栈；不要重启共享核/桥 |
| **producer 未拉起** | `start_dev` 日志 `CUI producer 拉起失败（WARN...）`；无 `f1_arm_state.json` | 看 WARN 原因（多为 PYTHONPATH/模块路径）；修复后 `--replace` |

### 4.1 清理（只清自身）

```powershell
# 停本实例（精确按本实例 PID 树；永不杀核）
python D:\eureka_agent\start_dev.py --tag <instance> --stop

# 清本实例 CUI 数据（确认无回滚需求后；只删本实例目录）
Remove-Item -Recurse -Force "D:\eureka_agent\test_reports\instances\<instance>\cui"
```

**禁止**：按进程名全局杀、杀共享核/桥、删他人实例目录。

---

## 5 观测文件速查

每实例目录 `test_reports/instances/<instance>/`：

| 文件 | 谁写 | 何时 | 看什么 |
|---|---|---|---|
| `cui/f1_arm_state.json` | producer 启动 | 启动即写 | arm/arch/disabled/f1_version |
| `cui/f1_status.json` | W99 producer | **每 ~10s + 退出** | arm、learner 健康、dropped、restarts、snapshot_version、recent_alerts |
| `cui/f1_events.jsonl` | W99 producer | **告警发生即 append** | `f1_stale_q` / `f1_load_failed` / `f1_b4_failclosed` / `f1_b4_snapshot_quarantined` / `f1_disabled_by_env` |
| `cui/checkpoints.jsonl` | CUI runtime | 每 checkpoint | seq/root/arm_id/decision_rule；`verified/counted=null` 是占位 |
| `cui/attestations.jsonl` | producer 发布后 | 每次发布 | 权威 verified/counted（按 `trigger_id` join） |
| `cui/b4_learner_snapshot.json` | b4 学习器 | 周期/退出 | snapshot_version、计数 |
| `cui_producer.log` | start_dev | 持续 | producer stdout/stderr |
| `cui_producer_report.json` | producer 退出 | 正常退出 | `producer.history` 全量 + `f1_learner` 终态 |

常用查询：

```powershell
$d = "D:\eureka_agent\test_reports\instances\<instance>\cui"
Get-Content "$d\f1_status.json"
Select-String -Path "$d\f1_events.jsonl" -Pattern "f1_stale_q|f1_load_failed|f1_b4_failclosed"
Select-String -Path "$d\checkpoints.jsonl" -Pattern '"arm_id": "F1-v2"' | Select-Object -Last 5
```

---

## 6 敏感信息与权限

- 默认日志**不含密钥/聊天全文**：`turn_start` 只记 `message_id/role`；发布记录只记哈希/长度。
- `--capture-raw <file>` 会原样落 **SSE 原始帧（含聊天全文）**，**仅调试用，生产禁用**；`start_dev` 不传该参数。
- CUI `data_dir` 含 **checkpoint 内容 blob**（撤销功能所需，可能含 agent 写入的文件内容）。多用户机器请对该目录收紧 ACL；默认继承父目录权限（无显式 chmod/umask，登记项）。

---

## 7 红旗（立即停手）

- `avail < 6144MB` 或本进程 RSS >1GB → 停手，不上新负载。
- 共享核/桥异常 → **不重启共享面**，按跨支线协同（TSL）通告，改重启本实例。
- 任何「按名杀 / 杀共享面」的冲动 → 停，改按本实例 PID 树。
