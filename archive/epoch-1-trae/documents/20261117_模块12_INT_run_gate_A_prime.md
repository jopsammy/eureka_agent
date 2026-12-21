---
timestamp: "2026-11-17 08:15:00"
issue_id: "模块12-20261117-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/domain/runGate.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/domain/terminalViewFact.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/domain/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts"
affected_modules: ["模块12", "桌面表现层(cherry)"]
---

# INT V2 TerminalView run 维度门（1C + 2A + A′）

## 第一章：问题分析

- **问题现象**：V2 confirmed TerminalView fact 在 cherry hook 中持久合并后，`{...baseFacts, ...v2Facts}` 无门覆盖；同一 cherry childSessionId 被重新委派新 run 时，旧 run fact 仍显示“已终止”（P3 缺陷）。
- **影响范围**：模块12 集群树/详情/活动投影；cherry `useClusterTerminalFacts` 消费面；INT 的 V2→f39 fact 合并。
- **根因**：
  1. D1：V2 fact 无 run 归属（`runStartedAt/runId=null`；契约原无 run 字段）。
  2. D2：覆盖点裸合并，绕过 f39 `isTerminalFactActiveForRun`。

## 第二章：修复方案

- 人类 W17 裁决：**I-1=1C `run_start_seq`**、**I-2=2A 模块12 domain 纯函数**、**I-3=B completed withheld**、**I-4=A′**。
- 模块12 新增 `decideV2FactRunGate`：以 `fact.seq` vs `run_start_seq` 为主门；`null` → unknown（不得当 0）；`fact.seq < run_start_seq` → stale；`/state=running|stopping` → stale；同轮复确认/newer terminal/runId 相等 → active；A′ 下 unknown 仅在有当前 run 正证据时 withheld，无证据保留历史展示。
- cherry hook：替换裸合并为门控合并；`readRunStartSeq` 区分“顶层 key 缺失”与“显式 null”；stale/unknown 不删历史、不回写 running；completed 保持 `fact_withheld`。

## 第三章：实现步骤

- [x] 模块12 `src/domain/runGate.ts` 纯函数 + 类型。
- [x] `terminalViewFact.ts` 透传 `seq`/`run_start_seq`；completed B 注释锁定。
- [x] `src/domain/index.ts` 导出。
- [x] cherry `useClusterTerminalFacts.ts` 门控合并 + `readRunStartSeq`。
- [x] 测试：P3/P5/P6/P8/P12/null/completed B + 反事实红。

## 第四章：预期效果与验证

- **验证**：domain RED `20261116T233454Z_7120` → GREEN `233500Z_27560` 17/17；host RED `233521Z_32228` → GREEN `233529Z_20500` 11/11；SOFT 后 host GREEN `20261117T000614Z_34172` 13/13；module12 11/11、v2key 11/11、f39 31/31；tsc/tsgo PASS。
- **红先证**：P3/5/8/12/null/completed 均经反事实 red（`RUN_GATE_IMPL=bad` / `V2_GATE_IMPL=bad` / `RUNSEQ_FALLBACK_IMPL=bad` / `COMPLETED_MAP_IMPL=bad`），cmd.json 记录注入 env。
- **回滚**：还原模块12 domain 与 cherry hook 至 W16 版本；删除新增 runGate 测试/导出；不删历史。

## 结果

- **已完成（未全局闭合）**：消费侧 1C 门、A′、completed B 锁定已实现。
- **残余**：生产端 `run_start_seq` 填充由 BP-RUNSEQ 另叶；真实 live/通道 B 未跑；A′ 重叠 run/迟到旧 fact、shared 模式 f39 证据订阅缺口、`v2Facts` 无上限仍登记。
- **不得宣称**：INT/F701-a/FC5/R14 闭合。
