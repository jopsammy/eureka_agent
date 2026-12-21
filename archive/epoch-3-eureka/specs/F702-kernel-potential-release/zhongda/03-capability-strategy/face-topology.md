# 面-C · 能力内建与子代理面 · face-topology（结构面，派生）

> **派生**：派生自 F702 v2.2 topology §一（L2-2）/§三（B2/B4/B5/B6/B7 矩阵）/§四（冲突图）/§六（令牌）。

## 一、面内工作图

```mermaid
flowchart TD
  B1IN["← B1 安全阀基线（面-B 接口）"] --> B2["B2 开放 shell"]
  B2 --> B4["B4 孤儿"]
  B4 --> B5["B5 深度"]
  B4 --> B6["B6 异步"]
  B5 --> B6
  B6 --> B7["B7 身份"]
  B5 -.-> B8OUT["→ 面-B B8（消费深度/异步）"]
```

- **实线=严格/顺序依赖；虚线=接口（跨面仅接口，无写面共享）。**

## 二、点级矩阵（面内）

| 点 | 写面 | 装置 | 依赖 | 独立闭合判据 |
|---|---|---|---|---|
| B2 | builtin_tools + governance（审计） | ISO-KB | 门；B1（面-B 接口）；V3 | 任意命令无审批门 + public 写 OS 拒绝 |
| B4 | builtin_tools（_safe_interrupt） | ISO-KB | B2 | 异常分支 child interrupt；孤儿=0 |
| B5 | builtin_tools + public limits(若) | ISO-KB | B4 | 实际深度=契约；maxDepth 漂移消除 |
| B6 | builtin_tools + u0_subagent_batch | ISO-KB | B4/B5；V4 | 默认臂父释放/fan-out>1；同步开关臂一致；迁移/回滚证据 |
| B7 | synth + builtin + capability_ledger | ISO-KB | B6 | parentID 结构化；四类入账 |

## 三、冲突图 + 独立集

- **同文件串行边（面内）**：T-builtin：B2→B4→B5→B6→B7；T-batch（B6）/ T-synth（B7）分属 u0 模块0文件，与 builtin 文件级隔离但 B6/B7 同属子代理链串行。
- **面内独立集**：`{B2}` 起手；其后 B4→B5→B6→B7 单链（builtin 同文件串行 + 子代理链）。**本面不含 execution.py**，无跨面写面。
- **装置**：ISO-KB 可共存。

## 四、锚点支线树（面内委派）

```
面-C leader（Stream B）
├─ ①内建工具支线（B2→B4→B5）        [可交子代理；T-builtin 串行]
└─ ②子代理治理支线（B6→B7）          [可交子代理；batch/synth 串行]
```

## 五、调度

- **W3 面内**：B2→B4→B5（T-builtin）与 B6→B7（T-batch/T-synth）在 builtin 文件上串行（B5→B6）。
- **令牌**：T-builtin / T-batch / T-synth / T-govern；**本面不持 T-exec**（execution.py 归面-B）。
- **资源**：ISO-KB 可共存；与面-B 仅接口依赖（B1 安全阀基线）。

## 六、回退点

| 点 | 回退 |
|---|---|
| B2 | 事故暂停 shell（需人类确认）；public 只读仍 OS |
| B5 | 默认值 |
| B6 | 默认臂异常切同步开关 |
| B7 | title 正则兜底 |

## 七、三段交接（强制）

- **(1) 工程过程**：派生自 topology §一/三/四/六。
- **(2) 交接状态**：**门 OPEN（2026-11-25）**；2026-11-26 v3——两叶 + 两 live 叶实现/取证完成；B2/B4/B5/B6/B7 `已闭合（全栈 live PASS）`；无 execution.py 写面。
- **(3) 最终结果**：面内 DAG+矩阵+冲突/独立集+支线树+调度+回退在案；无 execution.py。

## 八、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——execution 段移出至面-B；本面 = builtin_tools + 子代理（B2/B4/B5/B6/B7），文件级与面-B 不相交。
> v2（2026-11-26）：执行拓扑复核——按文件级写面不相交拆两叶并行：叶①（`builtin_tools.py` 串行 B2→B4→B5→B6）、叶②（`synth`+`ledger` B7）。原记 B6 属支线②，实因 B6 落在 builtin 写面（`_run_task` 异步臂）而归叶①；B7 依赖的 `parentID` metadata 既有，builtin 侧无需新增，故叶②可独立并行。仍单链语义不变（无阶段嵌套）。
