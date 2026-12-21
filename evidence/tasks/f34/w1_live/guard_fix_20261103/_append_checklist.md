
## 十五、2026-11-03 守卫三项修复后 · T2/T3 单窗单目标 live 复验（append-only）

> 执行：GL-S5-W1-INFRA / f34 叶；证据全文：`test_reports/f34/w1_live/guard_fix_20261103/SUMMARY.md`。
> 结论：**T2 = 未闭合（5/7 环绿；T2-4 / T2-5 红）**；**T3 = 未闭合（6/7 环绿；T3-4 红）**。
> 共享核 4096 owner 36228 / 桥 8770 owner 39560 全程不变（只 attach，未重启/停机/替换）。

### 一、七环逐条

| 环 | T2 实测 | T2 三值 | T3 实测 | T3 三值 |
|---|---|---|---|---|
| T1 活动 | activity_events=491 | 已闭合 | 217 | 已闭合 |
| T2 stream | connected / frames=1058 / lease | 已闭合 | 672 / lease | 已闭合 |
| T3 仲裁 | terminated + confirmed=true | 已闭合 | terminated + confirmed=true | 已闭合 |
| T4 帧一致 | `result.terminal=null`；真实 record `trm_bf10857b-…` | **未闭合（不可求值）** | `result.terminal=null`；真实 record `trm_c938e4ef-…` | **未闭合** |
| T5 渲染层 | 目标 `running/running/false`（+25s 及数分钟后仍 running） | **未闭合（产品红候选）** | 后代 succeeded（T3-5 绿）；目标仍 running | T3-5 已闭合 |
| T6 零父根 user | parent 0 / root 0；skipped=1 / fallback=0 / prompt=0 | 已闭合 | 同 | 已闭合 |
| T7 器械自检 | 8/8 True | 已闭合 | 8/8 True | 已闭合 |

### 二、归因核对
- `result.terminal` 与 `terminalAttribution` **两案均缺失**，`parent_notification_skipped.reason=terminal_record_absent`。
- 真实核 record 存在：T2 `trm_bf10857b-…` / T3 `trm_c938e4ef-…`，均为 `human/cancelled/human_terminated`。
- 因投影未生成，**无法表达 mismatch**；未伪造一致、也未伪造 mismatch → **未闭合**。

### 三、根因（产品红候选，本轮只验证未改码）
- 守卫把核 `ses_*` id 作为 `sessionId` 发给 Cherry 主进程 action；`terminateClusterNode` 生成 record 的分支
  需要解析 Cherry 父会话，核 id 解析不到 ⇒ 返回 `{ok:true,state:'cancelled',scope}`（**无 record**）。
- 同一 id 空间边界导致目标渲染层节点长期停留 `running`（T2-5 / T3 目标）。
- 修复① live 成立（零父 user）；修复② live 未成立（投影无锚点）；修复③ 本轮未触发（无 timeout）。

### 四、资源 / 清理 / 核异常
- 资源门：spawn 前 13544MB；全轮最低 **7796MB**；未触发 <6144。单案 64.5s / 85.8s。
- 清理：自有 guard 与 dev 均按精确 PID 停止；5197/9357/23357 FREE；OFFSET_REGISTRY 已 append 领用+释放。
- 核异常：**未触发**（4096=36228 health 200；8770=39560 前后不变）。
