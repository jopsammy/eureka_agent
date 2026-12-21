# 运行命令与结果（原文）

全部命令在 `D:\eureka_agent\modules\模块0_核适配层` 下执行；
`$env:PYTHONIOENCODING="utf-8"`；证据目录 = 本目录。

## 0. 环境

```
avail_mb=8909   (>=6144 资源门通过)
Python 3.13.5 / pytest 9.0.2
```

## 1. RED（修复前，新判据必须先能红）

```
python -m pytest test_f701a_g1_lease_reclaim_consumer.py -q
=> F.FF  ... 3 failed, 1 passed in 0.92s   EXIT=1
```
失败点（原文）：
- `test_lease_expired_reason_preserved_by_adapter`：`assert None == 'lease_expired'`
  （`{'sessionID': 'ses_lease', 'status': 'idle'}`）
- `test_lease_expired_frame_is_forwarded_and_terminal_for_consumers`：wire reason `None`
- `test_busy_status_remains_non_terminal_and_keeps_reason_additive`：reason `None`
- 通过项 = `test_plain_idle_has_no_reason_key`（反侧守卫：普通 idle 形状不变）

## 2. GREEN（修复后）

```
python -m pytest test_f701a_g1_lease_reclaim_consumer.py -q
=> .... 4 passed in 0.65s   EXIT=0
```

## 3. 回归（开发迭代直跑，隔离提交账本）

```
$env:EUREKA_SUBMISSION_LEDGER_PATH="<本目录>\isolated_submission_events.jsonl"   # 空文件
python -m pytest test_f37_terminal_fallback.py test_f37_bridge_liveness.py test_u0.py \
  test_r15_native_terminal.py test_u0_terminal_mapping.py test_u0_identity_passthrough.py \
  test_u0_terminal_consumer_contract.py -q
=> 192 passed, 14 subtests passed in 14.86s   EXIT=0
```

### 3.1 未隔离账本时的 12 个失败 = 既有环境债（非本改动引入）

```
python -m pytest <同一组> -q   # 不设置 EUREKA_SUBMISSION_LEDGER_PATH
=> 12 failed, 180 passed, 14 subtests passed in 11.62s   EXIT=1
```
根因：生产账本 `modules/模块3_控制面闸门/data/submission_events.jsonl` 中
`gn004-prokaryon-lease-heartbeat-20261127-01` 存在 **重复 sequence=6**
（line 4279 `recovery_required` / line 4303 `execution_succeeded`），
`SubmissionStore._load` 抛 `事件序列不连续`。取证 → `preexisting_ledger_anomaly.json`。
该路径不经过 `_map_v1_event`，与本次改动无关。

## 4. 证据级（适配器唯一入口，3 case）

```
python test_reports/_harness/test_entry_adapter.py \
  --script python --script-arg -m --script-arg pytest \
  --script-arg test_f701a_g1_lease_reclaim_consumer.py --script-arg -q \
  --script python --script-arg -m --script-arg pytest \
  --script-arg test_f37_terminal_fallback.py --script-arg -q \
  --script python --script-arg -m --script-arg pytest \
  --script-arg test_f37_bridge_liveness.py --script-arg -q \
  --cwd D:\eureka_agent\modules\模块0_核适配层 \
  --evidence-dir <本目录>\adapter_20261127T0620Z \
  --json-out <本目录>\adapter_20261127T0620Z\summary.json \
  --whole-timeout-s 120 --no-window
=> counts={'PASS': 3, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0}
   total_wall=13.365s   EXIT=0
```

（首次尝试 `adapter_run/` 因 whole_timeout_s=300>120 被 `approval_required` 预检 BLOCKED；
改用 `--whole-timeout-s 120` 后通过。该被拒绝的预检不构成产品结论。）
