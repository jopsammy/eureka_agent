# GROUP_CONTRACT V2 — startup 无痛启动 + R17 启动器（2026-11-20）

> 组 lead：`startup-remediation-middle-2`（单一写权，仅 Lane A 的 `start_dev.py`）。
> 本契约冻结组级基线、文件所有权、共享路径契约、失败回退与验收；叶按此消费，
> **叶不得自签闭合**；独立复核（Lane D）只读。
> 变更档：`.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`

## 1. 冻结基线（开工前实测，2026-11-20）

| 文件 | bytes | sha256 |
|---|---|---|
| `start_dev.py` | 128795 | `2904B74F4595ADE76A522854663E284E19470764DE23E1A2DC62BEE52796CD8F` |
| `test_reports/r17/_harness/launch_dev70_r17.py` | 14516 | `949E588973723C354805BE8732F341771D3EE258C985452324A73E5A826FFB2C` |
| `test_reports/r17/_harness/provision_arm_r17.py` | 19116 | `4520511BC707BB10936B98104033666421684A0E6C23B94C1197B3005CCF573E` |
| `test_reports/r17/_harness/run_r17.py` | 98892 | `24FF5BC47FB4E837B4F9A71E8C450CB71875E2303EA14E7FB2DB19BB50F89777` |
| `test_reports/r17/_harness/shared_infra_r17.py` | 5709 | `144CD90DE041B5FD9CBDCD2A064529B5FB70439E7352D122AEA3CF2349564C53` |

- `start_dev.py` 冻结包：`test_reports/start_dev/w4/freeze/FREEZE.json` +
  `start_dev.2904...py`。**唯一写者 = 本组 lead**；Lane A 叶在 lead 授权下写，改后必须更新
  FREEZE.json（新 hash/bytes/owner）。发现他者写入或 hash 漂移 → STOP。
- 旧中层 `ses_e0905cf40ffeCmzJqHedHw02R8` 已 cancelled，无写权。
- provider `~/.config/opencode/opencode.json` 的 `Cherry-deepseek.options.apiKey` 实测 len=0；
  **不得伪造**。真实 dev 启动预期 `BLOCKED(provider_absent)`（除非 key 真实存在）。

## 2. 拓扑与串并行

```
group lead (contract/integration/acceptance)
├─ Lane A  start-dev-owner      [P] 单写 start_dev.py / STARTUP.md / FREEZE
├─ Lane B  launcher-owner       [P] 单写 launch_dev70_r17.py（+专属测试/文档）
├─ Lane C  harness-owner        [P] provision/run/shared_infra/kernel_launcher + harness 数据路径
└─ Lane D  independent-verifier [S] A/B/C 完成后只读盲复核
```

- A/B/C 文件互斥，可并行；B 消费 A 的 `--foreground / --require-provider`（当前已存在，
  契约保证保留），C 消费 B 的 userData/kernel-data 路径契约（本契约 §4 冻结）。
- D 在 A/B/C 报告齐备后启动；D 不写产品/启动器。
- 任一步失败 → 只清理本任务自起 PID 树；不重启共享核/桥/HSG/Cherry。

## 3. 文件所有权（严格，不混写）

| Lane | 可写 | 禁止 |
|---|---|---|
| A | `start_dev.py`、`STARTUP.md`、`test_reports/start_dev/w4/freeze/**`、A 专属探针/证据 | 其余一切（尤其 R17 harness、public/、current-note） |
| B | `test_reports/r17/_harness/launch_dev70_r17.py`、B 专属测试/文档/证据 | `start_dev.py`、A/C 文件、共享面 |
| C | `test_reports/r17/_harness/{provision_arm_r17.py,run_r17.py,shared_infra_r17.py,kernel_launcher_r17.py}`、harness userData/ports/disk/log 专属文件 | `start_dev.py`、`launch_dev70_r17.py` 代码（可提契约要求）、共享面启停 |
| D | 只读；独立报告落 `test_reports/start_dev/w4/INDEPENDENT_REVIEW_V2.md` | 一切产品/启动器代码 |

## 4. 共享路径契约（冻结，A/B/C 共同遵守）

1. **per-offset userData**：`test_reports/r17/arms/<arm>/userData-<offset>`（canonical）。
2. **per-offset kernel-data**：`test_reports/r17/arms/<arm>/kernel-data-<offset>`（避免并行
   offset 共用 truth DB/settings）。`R17_KERNEL_DATA` 可覆盖。
3. **实例链接**：`test_reports/instances/<tag>/userData` → junction →
   `arms/<arm>/userData-<offset>`；provision 与 launcher 使用**同一公式**。
4. **api cache**：`<userData>/api-server-config-cache.json` 的 `port/host` 必须等于目标
   `api` 端口 / `127.0.0.1`；其余字段（含 apiKey）逐字保留、不打印。provision 为 provision
   时权威写者；launcher 在 gate 前可做「校验/必要时重写」并记录 `cache_repair`。
5. **端口**：offset 75 → vite 5248 / cdp 9408 / api 23408 / api+1 23409；
   offset 76 → 5249 / 9409 / 23409 / 23410。R17 dedicated bridge/kernel 默认 8781/23342，
   env `R17_BRIDGE_PORT / R17_KERNEL_PORT` 可覆盖；并行 offset 必须各用一组（如 76 用
   8782/23343）。**禁止使用 offset 74 / 23407**。
6. **tag**：`dev-<offset>`（`R17_INSTANCE_TAG` 可覆盖）。
7. **证据落点**：`arms/<arm>/gate/launch_preflight_<offset>.json`、
   `launch_blocked_<offset>.json`（并保留 `launch_blocked.json` 最新）；
   `test_reports/start_dev/w4/evidence/**` 用于 A。

## 5. 语义基线（V2 覆盖 V1）

1. **provider fail-closed（默认）**：空 key → `FAILED(provider_absent)`，**不 spawn**；
   `--allow-no-provider` 显式 opt-in（默认关，仅 UI 诊断，状态 `absent_by_opt_in` 可见）；
   R17 用 `--require-provider`。配置 malformed 仍 fail-loud。
   旧 V1「默认降级」条款 **作废**（原文见 `GROUP_CONTRACT.md`，保留回溯）。
2. **detached 就绪判据**：`child alive + state ready/degraded + vite/api/bridge 健康 +
   端口 owner 属于 child 树 + 无 child 退出`；child 退出（即使 exit=0）且不健康 →
   `FAILED(dev_bringup)`；child 主体不得 `dev.wait() → return 0 == ready`。
3. **HSG**：默认 8779；占用 attach 或显式 `unavailable/failed`；`EUREKA_HSG_DISABLE=1` →
   `disabled`；HSG 失败不阻断 dev、不隐藏、不改写为 dev failed。
4. **R17 launch 进程模型**：`start_dev.py --foreground --require-provider --no-kill`
   （不用 `DETACHED_PROCESS`），记录真实 start_dev/dev PID 与 owner；cleanup 只用记录 PID 树。
5. **四值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；`exit=0` ≠ PASS；分类
   `provider_absent / port_occupied / singleton_lock / dev_not_ready / infra_absent`。
6. **既有安全红线**：永不杀核、永不启停共享桥/共享核/共享 HSG/Cherry、不按名/端口模糊杀。

## 6. 子代理调度台账（本组）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| A-start-dev | P1 | general | start_dev.py + STARTUP.md + freeze + A 证据 | 待回填 | `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md` + `test_reports/start_dev/w4/**` | 待启动 |
| B-launcher | P1 | general | launch_dev70_r17.py + B 证据 | 待回填 | 同变更档 + `test_reports/r17/_harness/**` | 待启动 |
| C-harness | P1 | general | provision/run/shared_infra/kernel + 路径契约 + C 证据 | 待回填 | 同变更档 + `test_reports/r17/**` | 待启动 |
| D-verify | S1 | general（只读） | 独立复核报告 | 待回填 | `test_reports/start_dev/w4/INDEPENDENT_REVIEW_V2.md` | 待启动 |

## 7. 验收（组级）

- 静态：四文件 `py_compile` OK；hash 记录；`--help` 含新参数。
- A：provider fail-closed（空 key → FAILED、无 spawn）、`--allow-no-provider` 显式、
  exit0-unhealthy → FAILED(dev_bringup)、HSG 占用/失败/disable 可见。
- B/C：offset 75/76 preflight（cache 对齐、userData 独立、五口 owner、23407 只读）+
  provider 缺失时真实 dev → `BLOCKED(provider_absent)`；reconcile 20/10 生效；
  dedicated infra 未起 → `BLOCKED(infra_absent)` 且证据完整。
- 红先证 ≥6 条（provider / exit0-unhealthy / cache-mismatch / per-offset-userData /
  port-occupied / reconcile=20/10）：先红后绿，含复算命令。
- F40 唯一入口；single ≤120s / whole ≤300s / step/stall 30s / RSS ≤1GB / avail ≥6144MB。
- 当前 dev-59（5232/9392/23392）、8770(23188)、23336(10508)、8779(11108)、23333 前后
  owner 不变（逐项证据）。
- Lane D 盲复核；lead 不自签；最终人类/主线程裁决。

## 8. 失败回退

- A 失败 → `start_dev.py` 回滚到 freeze 快照 `start_dev.2904...py`，同步 FREEZE.json。
- B 失败 → 回滚 launcher 到 §1 hash；不起 dev、不动共享面。
- C 失败 → 回滚对应 harness 文件到 §1 hash；新 offset 数据目录仅清理本任务自建部分。
- 任何失败：只按自起 PID 树清理；保留 partial 证据；如实 `BLOCKED/UNDECIDABLE`，不报 PASS。

## 9. 资源与窗口

- 单实例 ≈2.6GB；spawn 前 `avail ≥6144MB`（目标 8192），本机实测 avail ≈10.4GB。
- `D:` free 当前 ≈2993MB：C 先归档/压缩 691MB 旧日志（保 zip + hash，不删证据），
  使 free ≥3072MB；不足则 `BLOCKED(disk_low)`。
- 不自起 8781/23342 时，launcher preflight 判 `BLOCKED(infra_absent)`，不得为此启动共享面。
