# 场景发散 A · 脚本大纲（OUTLINE ONLY）

> 本目录是 **场景与脚本大纲**，不是可执行测试。所有 `skel_*.py` 均为 `OUTLINE_ONLY`，`__main__` 直接 `SystemExit`。
> 目的：把 `../SCENARIOS.md` 的 52 案落成「可被实现叶填充」的骨架，统一 preflight / 时间墙 / 红先证 / 证据 / 清理口径。

---

## 1. 执行前必读（落地时）

1. **唯一入口**：`python test_reports/_harness/test_entry_adapter.py --script <skel 填实后的 probe.py> --case-timeout-s 120 --whole-timeout-s 300`
2. **重活锁**：任何 >30s 磁盘重活、1e5 构建/复跑，必须
   `python test_reports/_harness/heavy_case_lock.py run --owner <owner> --timeout 300 -- <cmd>`
   全机同一时刻只允许 1 个重活。
3. **代码级时间墙**：整轮 ≤300s（默认 case ≤120s）· 单步 ≤30s · stall ≤30s · RSS <1GB · avail ≥6144MB · finally 清理。
4. **六值**：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；超时/未就绪 ≠ 空。
5. **红先证两跑制**：`RED` 反事实断言必须抛 `AssertionError`；`GREEN` 正向通过；两者同时成立才判「判据非恒真」。
6. **器械自检**：先证明观测动作发生（文件指纹 / 事件计数 / PID/端口 / 导入真实对象 / 读取真实行），否则 `UNDECIDABLE`。
7. **证据九件套**：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；另加 `redfirst.json / machinery.json / attribution.json`。
8. **禁止**：跑 1e6 / dev / live、重启核/桥、pip、弹窗、按进程名/端口模糊杀、直跑 vitest/playwright。

---

## 2. 复用资产（优先扩展，不另造）

| 资产 | 用途 |
|---|---|
| `lifecycle/evidence/_lib_l5.py` | L5 共享器械：`Case`（subchecks/red_first/machinery/attribution/verdict）、`ingest_fs`、`tmp_root`、`spawn_no_window`、`wait_for_file`、`kill_proc`、`run_main` |
| `lifecycle/evidence/probe_root_mismatch.py` | A-F01 / A-F02 |
| `lifecycle/evidence/probe_cas_missing.py` | A-F03 |
| `lifecycle/evidence/probe_journal_corrupt.py` | A-F04 / A-F05 |
| `lifecycle/evidence/probe_checkpoint_bad.py` | A-F06..A-F10 |
| `lifecycle/evidence/probe_crash_recovery.py` / `child_crash.py` | A-F12 / A-F13 |
| `lifecycle/evidence/probe_reader_not_ready.py` | A-P01 / A-P04 / A-P05 |
| `lifecycle/evidence/probe_concurrency.py` | A-C03 / A-C04 |
| `lifecycle/evidence/probe_overflow.py` | A-S01 / A-S02 |
| `gap/wp4_source/**` | A-S03..A-S06 |
| `gap/wp6_multi/**` | A-C01..A-C06 |
| `gap/wp7_cold/**` | A-P02 / A-P03 / A-P06 |
| `impl/wp07/cad19/**` | A-C01（C-AD-19） |
| `impl/wp08/probe/**`、`impl/wp08/preempt_slice/probe_cad14.py` | A-R02 / A-R04 / A-B10 |
| `impl/wp08/g7_f2/**` | A-F02 / A-F03 |
| `impl/wp04/**` | A-B01..A-B09 |
| `gap/wp1_scale/**`、`gap/wp2_persist/**` | A-R05 / A-R06 |

---

## 3. 骨架约定

- `CASES`：本案清单（`id / category / priority / subject / preconditions / actions / invariants / evidence / reuse`）。
- `def _case_<ID>() -> dict`：实现叶填实处；未填时 raise `NotImplementedError("OUTLINE_ONLY")`。
- `build_cases()`：返回该分类 `CASES`。
- `if __name__ == "__main__": raise SystemExit("OUTLINE_ONLY: ...")`：**不可直跑**。
- 填实后：每个 case 产出一个 `Case` 记录（或等价 JSON），经 F40 执行；**不得**在骨架里写死 PASS。

---

## 4. 状态

- 全部 52 案 = `设计（未执行）`。
- 本目录不产生任何 PASS / 闭合结论；执行后另落 `test_reports/.../runs/<utc>_<pid>/**`。
