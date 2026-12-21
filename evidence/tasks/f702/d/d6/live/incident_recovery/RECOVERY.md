# F702 面-D · 共享核 23336 INCIDENT 与恢复记录

> 时间：2026-11-26（D6 live 真测收尾窗口）
> 授权：人类 2026-11-26 裁决 A「修缺陷 + 协调重启共享核」
> 角色：面-D leader（lelouch）执行共享核恢复；D6 live 叶遵 §4.15 未擅自重启/改核代码

## 一、现象

- 共享核 prokaryon `23336` DOWN：`GET :23336/healthz` 不可达；`kernel_standalone --status`：`guard.pid=9380 alive=false`、`lease.pid=6460 state=ready`（stale）、`kernelHealthy=false`、`freshness=blind`。
- 桥 `8770`：`kernelChannel="down"`、`kernelBaseUrl="http://127.0.0.1:23336"`。
- 基线 dev `5173` / API `23333` 仍 200（eureka 侧不可用）。

## 二、根因（既有缺陷，非 D6 叶代码）

`modules/模块i_EurekaProkaryon/cold/service.py:415`：

```python
return min(self._error_backoff_ms * (2 ** exponent), self._max_error_backoff_ms)
```

`_error_backoff_ms` 为 float（默认 200.0）；`2 ** exponent` 在 `exponent` 极大时是超出 float 表示范围的大整数，`float * int` 抛 `OverflowError: int too large to convert to float`，且 `min` 在乘法之后已无效 ⇒ 触发器 crash-loop ⇒ guardian 死。核日志有 1 次实证。

## 三、修复（最小补丁）

```python
def _error_backoff(self, consecutive: int) -> float:
    exponent = max(0, int(consecutive) - 1)
    exponent = min(exponent, 30)   # F702 事故修复：封顶，避免大整数 × float 溢出
    return min(self._error_backoff_ms * (2 ** exponent), self._max_error_backoff_ms)
```

红先证（`restart_prokaryon.py` 同目录表达式复算）：
- BEFORE(2000) → `OverflowError: int too large to convert to float`（缺陷可复现）
- AFTER(2000) → `5000.0`（取 max 上限）
- 正常路径不变：AFTER(1)=200.0 / AFTER(5)=3200.0 / AFTER(30)=5000.0

## 四、恢复

1. `u0_kernel_standalone --stop`（清 stale lease；结果 `leaseRemoved=true`）。
2. ⚠️ 首次误起 `/`（`--backend` 缺省=opencode@4096）→ 已 `--stop` 清除（guardKilled/kernelKilled=true）。
3. 正确起 prokaryon：
   ```
   python -m 模块0_核适配层.u0_kernel_standalone --backend prokaryon --port 23336 \
     --truth-db modules/模块i_EurekaProkaryon/data/truth_eureka.db \
     --provider-contract modules/模块i_EurekaProkaryon/contracts/provider_contract.json \
     --model-ref Cherry-deepseek/deepseek-v4-flash
   ```
4. 验证：`--status` backend=prokaryon / actualPort=23336 / kernelHealthy=true / freshness=fresh；`:23336/healthz` 200；桥 `8770` `kernelChannel=up`。

## 五、与 D6 live 真测的关系（事实陈述，不臆断单一归因）

- D6 live 叶在共享核上跑了 heavy live 负载（会话/子会话/`/state`/truth DB 写）；可能是触发源之一，但缺陷为既有结构性问题（任意持续 error 累积到 exponent 极大即触发）。
- 共享核 23336 非 dev-30 自起（`kernel.reused=true / owned=false`）；`dev-30 --stop` 的 killed 列表未针对 23336。
- D6 live 正式证据在核 DOWN 前已采集完成（见 `run-20261126T141152Z__d6_live/`）。

## 六、清理

- dev-30 自身已停（`5203/9363/23363/23364` ALL FREE）。
- 共享桥 8770 / HSG 8779 owner 前后不变（未重启/未替换）。
- 恢复后的共享核 = 新 guardian（prokaryon@23336），非面-D 私有实例。

## 七、残留（高危 · 活跃错误环，GN-004 全量审漏 2026-11-26 22:41 复核）

- **事实**：`test_reports/kernel_stdout.log` 持续输出
  `[cold] event=error count=<N> error="ColdStoreError('COLD_TERMINAL_DUPLICATE: aggregate already has a terminal event in cold ledger')" backoff_ms=5000`，
  count 已 217→228（每 ~5s 一次，mtime 22:41:53）。
- **性质**：这是 `_error_backoff` 的**真实触发源**，但**不是 `_error_backoff` 的错**——根因是**冷面消费者重复投递同一终态事件**（cold ledger 已有 terminal），属冷面幂等/游标既有缺陷。
- **本次修复边界**：`_error_backoff` cap=30 只**封顶防崩溃**（backoff_ms=5000 生效、未再 overflow）；**未解** `COLD_TERMINAL_DUPLICATE` 触发源。
- **结论修正**：共享核 = **可达性恢复**（`healthz=200`、桥 `kernelChannel=up`），**非「冷面完全恢复」**；冷面每 ~5s 仍有重复终态错误环。
- **影响面**：共享核 23336 被多支线 attach；错误环持续但核稳定（未 crash-loop）。触发源属核冷面（`cold/consumer`/游标幂等），**超出面-D 写面**，须核 owner / 另立工单修；本面不擅自改冷面逻辑。
- **建议**：① 另立工单追 `COLD_TERMINAL_DUPLICATE`（冷面终态幂等/游标）；② 修前共享核稳定可继续使用；③ 全 e2e 复验建议用独立专用核（见 R-D6-LIVE-1）。

> 注（2026-11-26 续）：`COLD_TERMINAL_DUPLICATE` 已于本日由「核冷面修复组」以终态幂等修复（见 `.trae/documents/20261126_模块i_cold_terminal_duplicate幂等修复.md`）；重启后 `COLD_TERMINAL_DUPLICATE=0`。

---

## 八、provider 恢复（2026-11-26 续，核冷面修复组）

- **现象**：D7 补齐组 preflight 共享核 23336 见 `model_credential_missing`（无 `DEEPSEEK_API_KEY` / `EUREKA_MODEL_RUNNER`）。根因：此前「冷面修复」重启共享核时用 `u0_kernel_standalone` 只传了 `--provider-contract` / `--model-ref`，而启动 shell 无 `DEEPSEEK_API_KEY`（实证 `DEEPSEEK_API_KEY_present=False`），未注入 provider 凭据 → 核内 model runner 无 key。
- **修复（密钥只读注入，不打印/落盘/进日志）**：
  - 经 `start_dev.read_provider_config()` 从 `~/.config/opencode/opencode.json` 只读取到 `api_key_present=True` / `base_url=https://api.deepseek.com/v1`；
  - 经 `start_dev.build_prokaryon_kernel_env(...)` 构造核 env（含 `DEEPSEEK_API_KEY` / `EUREKA_MODEL_RUNNER=active` / `F701_MODEL_STREAM=1` / `EUREKA_PROVIDER_CONTRACT` / `EUREKA_MODEL_REF` / `EUREKA_KERNEL_DEFAULT_MODEL`），以 **env 继承**注入（launcher→guardian→kernel，key 绝不经 CLI/日志/落盘）；
  - `u0_kernel_standalone --stop` 后以**绝对** `--truth-db`/`--provider-contract` 重启 prokaryon@23336。
- **验证**：`:23336/healthz=200`；两次极小的真实调用（`POST /session` + `POST /session/{id}/prompt` "Reply with exactly: OK"）均返回 assistant 文本 **"OK"** + `terminal_reason=completed`、`terminal_error_code=None`（无 `model_credential_missing`）；桥 `:8770` `kernelChannel=up`；`COLD_TERMINAL_DUPLICATE=0`。⇒ provider 绑定成立。
- **密钥安全**：仅进程 env；未打印、未落盘、未进日志（证据脚本对 key 只打布尔）。

## 九、pid 漂移说明（2026-11-26 续，非 provider）

- **现象**：共享核 pid 在窗口内漂移（1932→27952→29196→…；guard event `respawn_ok pid=…`）。
- **根因（经日志核实，非 provider）**：`kernel_guardian_events.log` 显示每次 respawn 前均为 `half_dead:event_append_lag_ms_exceeded`（连续 3 次 probe miss）。而 prokaryon `event/gateway.py:281-285` 的 `event_append_lag_ms` = **`now - last_append_at_ms`（距上次落账的时长，空闲也会增长）**——prokaryon 侧 `test_event_append_lag_ms_null_then_grows_when_idle` 明确要求「grows when idle」。guardian `write_plane_ok`（`kernel_guardian.py:1382-1395`）仅凭 `lag>30s` 判 half_dead，**未区分「空闲」与「写平面卡死」** ⇒ 空闲的共享核（F702 专用实例测试期，共享核常空闲）被反复 respawn。另：`queue_depth` 计数器实测**滞留 1**（不随空闲归零，另有可疑），不宜作「在途」判据。
- **本次处置（官方 env 旋钮，可回退）**：随 provider 重启一并注入 `EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000`（30min）。**实测**：注入后 75s 纯空闲 **pid 稳定、无 half_dead/respawn**（修前 ~50s 空闲必 respawn）。`accept_health(ok/ready)` 与 `truth_db_writable` 仍照常生效（真实就绪/可写故障仍兜底）。**回退**：去掉该 env 即恢复默认 30s。
- **未解（呈人类裁决，§4.11 架构级）**：正确修法应为「仅在写平面**确有在途 append 且该 append 已挂起 >阈值**时判 half_dead」——需 gateway 侧 per-append 计时或可靠 busy 信号；因涉及 prokaryon metric 契约（现有 test 明确 grows-when-idle）与 guardian 共享 liveness 策略，本组**不静默改**（曾尝试 `queue_depth` 门控，因 depth 滞留 1 不成立，已回退，`git diff` 零残留）。
- **provider 与漂移的关系**：provider 绑定**不受**漂移影响——key 在 guardian env，每次 respawn 的核子进程均继承；已实证两次调用均 provider-bound。
- 证据：`test_reports/f702/d/d6/live/incident_recovery/provider_restore/**`；协同通告 `provider_restore/NOTICE.md`。

## 八、pid 多值说明（避免多处 pid 被误读，2026-11-26）

- **pid 多值说明**：15960/6460 为事故前旧 lease/guardian；5208/32688 为恢复中间态；10728 为当前 prokaryon 核；桥 8777=28544 全程未变。
- **口径提示**：本注为事后权威口径；与 §一 / §六 记录的旧 pid（如 guard 9380、dev-30 5203/9363/23363/23364）及桥端口 `8770` 存在数值/端口差异处，以运行期 owner 实况为准，待事故 owner 最终核对（本面不臆断）。
