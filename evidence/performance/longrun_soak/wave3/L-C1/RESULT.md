# L-C1 RESULT — 复算与证据索引

> 状态：**审计完成，含 1 项低风险缺陷修复（U1 manifest 同进程并发）；其余为设计级残差，未改产品语义。不宣称全局闭合。**

## 1. 复算命令

```powershell
# 环境（仅临时数据；PYTHONPATH 指向 modules）
cd D:\eureka_agent
$env:PYTHONIOENCODING="utf-8"; $env:PYTHONPATH="D:\eureka_agent\modules"

# U1/U2/U3/U5p 度量（合成 + tempfile；manifest 并发段会记录丢失/隔离）
python test_reports\longrun_soak\wave3\L-C1\audit_harness.py > test_reports\longrun_soak\wave3\L-C1\audit_run1.json

# U2 修正版（状态_标注）+ U3 大账本 O(n) append
python test_reports\longrun_soak\wave3\L-C1\audit_harness2.py > test_reports\longrun_soak\wave3\L-C1\audit_run2.json

# U1 多进程同账本丢行确认（manifest ON/OFF 隔离）
python test_reports\longrun_soak\wave3\L-C1\mp_confirm.py

# 修复 RED（原版 .orig 探针）
#   见 RED.log（加载 u1_ledger_manifest.py.orig 后 4 线程×60）

# 修复 GREEN + 回归
python -m pytest modules\模块1_治理事件日志\test_u1_manifest_concurrency.py ^
  modules\模块1_治理事件日志\test_u1_manifest.py ^
  modules\模块1_治理事件日志\test_u1_read_side.py ^
  modules\模块1_治理事件日志\test_u1_ch1.py ^
  modules\模块1_治理事件日志\test_u1.py -q
# → 47 passed

python -m pytest modules\模块0_核适配层\test_u0_subagent_state.py ^
  modules\模块3_控制面闸门\test_submission_store.py ^
  modules\模块3_控制面闸门\test_submission_store_robustness.py -q
# → 42 passed
```

## 2. 关键复算值

| 指标 | 值 | 来源 |
|---|---|---|
| U1 真实账本 | 12,208 行 / 6,280,045 B / 1318 refs | `data/events.jsonl` 只读计数 |
| U1 manifest 侧车代际 | 5 文件（`+.1..4`）各 1365 B | `data/events.manifest.json*` |
| U1 replay（800→1600 行）| 6.64ms → 14.72ms（≈2.2x，O(n)） | `audit_run1.json` |
| U1 多进程丢行（manifest ON/OFF）| 74 / 147（expected 900） | `mp_confirm.log` |
| U2 同 ref 10k / 500 ref / +10k | size = 1 / 501 / 501 | `audit_run2.json` |
| U3 projection（300 提交）| size=300，awaiting=100，recover 移除=0 | `audit_run1.json` |
| U3 append（2k→16k 行）| 10.9ms → 80.7ms（7.42x） | `audit_run2.json` |
| U3 find_by_session_id（2k→16k）| 16.6ms → 183.3ms（11x） | `audit_run2.json` |
| U3 真实账本 | 4534 事件 / 1023 submissions | `data/submission_events.jsonl` 只读计数 |
| U5p 终态记录 | 2000 全留，reconcile 淘汰 0 | `audit_run1.json` |
| U5p 生产接线 | `reconcile_stale`/`forget_session` 仅 `__all__`，无调用点 | 静态扫描 |

## 3. 修复清单（已落地）

| 文件 | 改动 |
|---|---|
| `modules/模块1_治理事件日志/u1_ledger_manifest.py` | +`threading`/`uuid`；`_UPDATE_LOCK` RLock；`update_after_append` 持锁 wrapper + `_update_after_append_impl`；唯一临时名 |
| `modules/模块1_治理事件日志/test_u1_manifest_concurrency.py`（新） | 并发更新回归（errors=0 + validate ok + 5 代封顶） |
| `.trae/documents/20261205_模块1_manifest并发更新安全.md`（新） | rules-6 变更档 |
| `modules/模块1_治理事件日志/u1_ledger_manifest.py.orig`（备份） | 回退开关 |

RED→GREEN：原版 4 线程→4 错误 + manifest 损坏；修复后 0 错误 + manifest 有效；pytest 47 passed（U1 套件 46 + 新 1）。

## 4. 未闭合 / 残差（设计级，呈上层裁决）

1. **U1 账本物理无界**：append-only 设计；无物理轮转。长跑 replay/watermark O(n) 全扫。
2. **U1 同账本多进程丢行**：win32 非原子追加；支持拓扑=每实例独立账本单写者（`start_dev.py:3539`）。方案：进程间文件锁（对齐 `_interprocess_write_lock`）或硬约束文档化。
3. **U3 `_projection` 无终态淘汰 / awaiting_human 无超时 / `_durable_tail` O(账本)/写**：保留期与淘汰默认态需治理裁决。
4. **U5p 子会话状态无淘汰 + 陈旧 run 无周期清扫**：`reconcile_stale`/`forget_session` 未接生产；淘汰默认投影态需裁决。
5. 低危：`_PENDING_ASK` 无 TTL（重启清空）；`reconcile_all` O(refs×行) 后台渐进成本。

## 5. 器械与资源

- 未触碰共享栈/共享 DB（详见 `cleanup.json`；AUDIT §7）。
- 临时目录（`wave3/L-C1/tmp/*`）已删除；`mp_confirm.py` 的系统临时目录 OS 管理（未指向共享面）。
- 证据文件：`audit_run1.json` / `audit_run2.json` / `RED.log` / `GREEN.log` / `mp_confirm.log` / `pytest_u1.log` / `pytest_u0_u3.log`。
