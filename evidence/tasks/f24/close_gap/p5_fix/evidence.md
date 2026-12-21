# f24 · P5 修复批证据（2026-10-19）

> 范围：P5「Homura 锚点闸门合规倒挂」+ 分级锚点闸门（人类裁定 EC-7 ③=A / ④=分级）。
> 运行环境：Windows / Python 3.13 / pytest 9.0.2；`PYTHONIOENCODING=utf-8`。
> 单次测试均 ≤5min（module0 全目录 256s）。

## 一、红先证（改前 / 反事实）

### 1.1 改前红跑（新用例对旧实现）

```text
python -m pytest modules/模块2_状态投影引擎/test_u2_anchor_gate_tiers.py \
                 modules/模块0_核适配层/test_u0_p5_anchor_support.py -q
=> 19 failed, 2 passed in 0.97s
```

失败原因 = 判据确实依赖本次修复：
- `KeyError: 'exit'`（旧 `WriteBeforeDecision` 无 tier/exit，分级闸门未实现）；
- `TypeError: _record_submission_decision() got an unexpected keyword argument 'actor'`
  （旧实现无来源区分，锚点域事件未实现）；
- `_governance_record_supports` 仍把 `系统自动` 当支撑（R6 自掩蔽）。

### 1.2 反事实两跑（RED+GREEN，判据非恒真）

```text
python test_reports/f24/close_gap/p5_fix/red_counterfactual.py
=> RED-OK / GREEN-OK x5：T0 对齐可写、T1 无支撑 escalate、
   T2 关键级 must_human、B7 排除系统自动、来源如实记（madoka→规则引擎）
=> ALL RED+GREEN pairs passed：5/5 判据具备区分力
```

原始输出：`red_counterfactual_result.txt`。

## 二、改后绿跑

| 套件 | 结果 |
|---|---|
| `modules/模块2_状态投影引擎/test_u2_anchor_gate_tiers.py` + `test_u0_p5_anchor_support.py` | **22 passed** |
| `modules/模块2_状态投影引擎`（全目录） | **164 passed** |
| `modules/模块3_控制面闸门`（全目录） | **333 passed** |
| module0 治理相关（submission / consumer / p5 / e22 advisory） | **99 passed** |
| module3 提示词/闸门（geass_config / s3a_e2e / homura_boundary / e22 routing） | **82 passed** |

### 2.1 module0 全目录（含已知环境族）

```text
python -m pytest modules/模块0_核适配层 -q
=> 3 failed, 504 passed, 14 subtests passed in 256.47s
```

3 项失败 = **既有 reanchor×共享核假阳性族**（f24 ledger A-CG-03/A-CG-04 已归因）：
`test_u0_bridge_errors::test_g2_kernel_unreachable_maps_502`、
`test_u0_http_bridge::test_kernel_unreachable_maps_502`、
`test_u0_http_bridge::test_sse_kernel_unreachable_returns_500`。
失败形态 = `httpx.ReadTimeout`（死口被产品 reanchor 到在场共享核 4096）。
**非本批回归**；隔离窗口（`EUREKA_SELF_ITERATION=1`，无活核）下 ledger 记录 59/59 绿。

## 三、变更后语义钉定（关键判据）

```text
produce_write_before_decision(ref, claimed) ->
  {supported(是否有同源证据), decision(通过=exit allow), tier(T0/T1/T2),
   direction(align/diverge), exit(allow/deny/escalate), must_human, rationale}

anchor allow（human） -> 锚点域事件 checkpoint_ref=target, closure=handover_status, source=人类裁决
anchor allow（madoka）-> 同上，source=规则引擎
anchor deny / contract  -> 不产生锚点域支撑事件（allow-only）
replay 读回失败 -> 返回 False + ERROR 日志（不静默放行）
```

## 四、二轮复审修复证据（2026-10-20，GN-004 首轮阻断后）

> 首轮 GN-004（`ses_eaadf49cdffeC7uaFGlXSh3prW`）= 阻断：H1 deny 可作支撑 / H2 提交键与锚点键重合 / H3 解离不可达。
> 本轮修复：H1 肯定性裁决白名单（N2 收紧）、H2 `submission:<id>` 命名空间 + `_replay_events` 隔离、H3-A 账本事实判定；S1/S3 提示词同步（md5 `EFB92B6ED07AD399DF594A9E454AB0C5`）；S2 readback 传播 + 无账本显式失败。

### 4.1 命令与结果

```text
python -m pytest modules/模块2_状态投影引擎/test_u2_anchor_gate_tiers.py \
                 modules/模块2_状态投影引擎/test_u2_write_before_decision.py \
                 modules/模块0_核适配层/test_u0_p5_anchor_support.py -q
=> 45 passed

python -m pytest modules/模块2_状态投影引擎 modules/模块3_控制面闸门 -q
=> 503 passed（N2 收紧后复跑 = 504 passed）

python -m pytest modules/模块0_核适配层/test_u0_governance_submission.py \
                 modules/模块0_核适配层/test_u0_governance_consumer.py \
                 modules/模块0_核适配层/test_u0_p5_anchor_support.py \
                 modules/模块0_核适配层/test_e22_consumer_advisory.py -q
=> 102 passed

python -m pytest modules/模块0_核适配层 -q
=> 3 failed, 509 passed, 14 subtests passed in 206.71s
   3F = 既有 reanchor×共享核假阳性族（A-CG-03/04，httpx.ReadTimeout），非本批回归

python test_reports/f24/close_gap/p5_fix/red_counterfactual.py
=> ALL RED+GREEN pairs passed：8/8（H1/H2/H3 已纳入）
   原始输出（UTF-8）= red_counterfactual_result_r2.txt
```

### 4.2 H3-A 生产可达性（GN-004 独立探针复算）

```text
[1] anchor 上交(handover=已闭合) + human allow
    => 锚点文件已闭合；账本：submission:<id> / <ref> 各一条 allow+已闭合
[2] produce_write_before_decision(ref, '未闭合')
    => T1 / diverge / deny（解离：无支撑撤销账本已闭合事实）
[3] _write_checkpoint_anchor(ref, '未闭合') => 拒绝写入，文件保持已闭合
[4] 同一 ref 再提交 anchor(handover=未闭合) + human allow
    => diverge / allow / supported=True；文件变为未闭合
```

### 4.3 已知残余（二轮登记）

- R3（字段双语义）/ R5（结算不看闸门）/ R9（拒绝原因不进终态）：未修，登记于 `close_gap_ledger.md §13.5`。
- N1 历史裸 submission 键（真实账本 18 条）：命名空间仅对新写入生效；是否加锚点域标记/历史过滤待人类裁。
- N3 事实语义：当前为「曾经闭合」（存在性）；是否改为「最近一次显式裁决」待人类裁。
- N5：`_write_checkpoint_anchor` 在投影不可用时对非「已闭合」状态仍写（保守退化，已登记）。
- S5：首轮「改前 19F/2P」缺 u2 改前快照，不可独立复算。
