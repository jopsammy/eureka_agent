---
timestamp: "2026-11-26 02:16:00"
issue_id: "模块i-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_run_revival.py"
  - "d:/eureka_agent/test_reports/f702/b/b3/run-20261125T173546Z/"
  - "d:/eureka_agent/test_reports/f702/b/b3/run-20261125T181410Z/"
  - "d:/eureka_agent/test_reports/f702/b/b3/VERDICT.md"
affected_modules: ["模块i"]
---

# F702 · B3（G09）终态租约释放与 fencing-first 口径

> 支线：F702 面-B ⑥执行引擎 **B3（G09 lease 终态释放）**，T-exec 唯一写者。
> 本档据人类裁决（2026-11-26，B3-G09-GATE-1 选 A）落定；实现证据 = `test_reports/f702/b/b3/run-20261125T173546Z/`（RED→GREEN）+ `run-20261125T181410Z/`（改后期望码 + 回归）。

## 第一章 问题分析

### 问题现象
- 会话进入终态（completed / failed / interrupted）后，`aep_lease.state` 仍为 `active`——即「**terminal 但 lease active**」。B3 判据要求终态 lease `active→released`（231/231 无 active）。
- 改前取证（`run-20261125T173546Z/p0/forensics.json` + `p1/red`）：正常完成、安全阀终止、interrupt、adopt 已关闭会话四条路径，terminal 后 `lease_state` 均 = `active`。

### 影响范围
- 资源：终态会话长期占用 active lease（经 TTL 才过期）；E12 过期回收只处理「busy+过期」，不处理终态泄漏。
- 死分片恢复：`router._recover` 本已「先写 terminal 再 release」（合规）；但 `adopt_session` 接手已关闭会话时 `_acquire_lease` 后不 release（泄漏）。

### 根因
1. **执行面终态路径从不 release**：`execution.py` 原先唯一 `release` 点是 `create_session` 出生失败清理（`_release_lease_quietly`）；`_terminate_locked`（唯一 durable 终态写路）不释放 lease。
2. **adopt-closed 不释放**：`adopt_session` 对「账本最新=terminal」会话仍 `_acquire_lease`。
3. **口径冲突（store 判定顺序）**：`EventStore.append` **step 3 fencing 先判**（`store.py:497` `_assert_lease_active`）→ 之后才判 terminal-once（`:529`）；`FakeEventPort` 同序（先 lease 门）。因此一旦终态释放 lease，**同 run 迟到写入先命中 lease 门**，返回 `EUREKA_FENCING_STALE`，而不再走到 `EUREKA_SESSION_TERMINAL`。既有 R15 e2e 用例 `test_run_revival_after_terminal:142` 硬钉旧码。

## 第二章 修复方案

### 方案描述（人类裁决 A：fencing-first）
1. **终态即释放 lease**：`_terminate_locked` 在 `request_terminal(...)` 返回（终态已 durable）之后调用 `_release_lease_on_terminal_locked`，lease `active→released`。满足「release 发生在最后一条 durable 事实之后」。
2. **终态 + release 与续租/重开互斥**：`_terminate_locked` 全程持 `sess.lock`（RLock 可重入），用与终态一致的 token 释放；`_maybe_renew_locked` 增终态守卫（`if sess.state == _TERMINAL: return`），release 后不误续租。
3. **adopt-closed 释放**：`adopt_session` 对已关闭会话在 `_acquire_lease` 后立即 `_release_lease_quietly`（死分片恢复 / 迁移 replay 不残留 active lease）。
4. **E12 不动**：`reclaim_expired_leases`/`_reclaim_*` 保持原样，只处理 busy+过期（接管→idle），与终态释放互不夺权。
5. **接受 fencing-first**：迟到写入返回 `EUREKA_FENCING_STALE`（更强封口）；`test_run_revival_after_terminal:142` 期望码同步改为 `EUREKA_FENCING_STALE`（不放宽为双码、不跳过）。

### 替代方案（已否决）
- 保留 `SESSION_TERMINAL`：B3 回退「仅保留 E12」，m1/m2/m3 不成立（人类裁决未选）。
- 调整 append 判定顺序（terminal-once 先于 fencing）：改 store/契约，超出本叶写面，且人类裁决明确“不走 s0601、store 判定顺序属模块内实现”。

### 风险评估
- 迟到写入拒绝码变化：下游若有按 `EUREKA_SESSION_TERMINAL` 分支者需同步（见第四章 影响面）。
- release 为一次额外 gateway 调用（在 interrupt/finish 终态路径）；失败被探针记录、不回退终态。

## 第三章 实现步骤

- [x] P0 取证：生命周期全分支 + active-but-terminal 实证 + fencing/`FENCING_STALE` 触发条件 + sha256 快照（`run-20261125T173546Z/p0`）。
- [x] 红先证 RED（改前 `p1/red`：m1/m2/m3/madopt=FAIL，均 terminal 但 lease=active）。
- [x] `execution.py`：+`_release_lease_on_terminal_locked`（566-584）；`_maybe_renew_locked` 终态守卫（700）；`_terminate_locked` 全段锁 + 末尾 release（1332-1365）；`adopt_session` closed 释放（1813-1819）。
- [x] GREEN（改后 `p3/green` 5/5 PASS；`run-20261125T173546Z`）。
- [x] 人类裁决 A → 改 `test_run_revival.py:142` 期望码为 `EUREKA_FENCING_STALE` + fencing-first 注释。
- [x] `test_run_revival.py` 全套 6 passed（run2 复活已验证，`second_prompt.json status=204`）。
- [x] 58 套件回归 = 58 passed（`run-20261125T181410Z/p3`）。

## 第四章 预期效果

### 验证方式
- B3 判据 m1–m6：见 `test_reports/f702/b/b3/VERDICT.md`（三值 `已闭合`，机制级）。
- 58 套件：e12 8 + exec 26 + txfence 8 + r15 16 = **58 passed**；`test_run_revival.py` 全套 6 passed。

### 影响面（下游按旧码分支处需同步）
- 任何以 `EUREKA_SESSION_TERMINAL` 判定「终态后迟到写入」的代码/测试，应改为 `EUREKA_FENCING_STALE`（lease 门先于 terminal-once）。
- `EUREKA_SESSION_TERMINAL` 语义仍保留于：同一 run 内**未经 release 的路径**（如会话未达终态的 run 内封口判定的其他分支）/ 账本 terminal-once 冲突；本次仅改变“终态已释放 lease 后的迟到写入”这一条。

### 回滚方案
- 移除 `_terminate_locked` 末尾 `_release_lease_on_terminal_locked` 调用与 `adopt_session` closed 释放段（保留 `_maybe_renew_locked` 守卫），并把 `test_run_revival.py:142` 期望码改回 `EUREKA_SESSION_TERMINAL` → 回到「仅 E12」。
