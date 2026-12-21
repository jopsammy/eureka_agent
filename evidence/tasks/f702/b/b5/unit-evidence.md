# F702 面-C · B5（深度契约）单元证据

- 写者：面-C Leaf①（内建工具支线）
- 目标文件：`D:\eureka_agent\modules\模块i_EurekaProkaryon\session\builtin_tools.py`
- 判据来源：面-C 变更档 §2.2「深度契约」+ `test_reports/f702/red/cases.md` RED-B5-01（gate=`live`）
- 契约真相源：`public/config_template/subagent_limits.schema.json` → `defaults.maxDepth`（`0 = 不设上限`）
- 时间：2026-11-26

## 一、改了什么（B5）

| 项 | 旧 | 新 |
|---|---|---|
| 有效 maxDepth 解析 | 仅 `EUREKA_TASK_MAX_DEPTH`（isdigit）；否则常量 `DEFAULT_TASK_MAX_DEPTH=None` | 优先级：`EUREKA_TASK_MAX_DEPTH`（存在且为数字，含 0）> public `defaults.maxDepth`（缺省 0）> 无上限 |
| 0 语义 | 旧常量 None=无上限；0 需靠 env | **0 = 不设上限**（env=0 或契约=0 均无上限） |
| 超限行为 | typed `task_depth_exceeded`（仅显式 env 时） | 仍 **fail-loud** typed `task_depth_exceeded`，不静默截断；超限时不创建 child |
| 新增函数 | — | `_env_max_depth_override()` / `_contract_max_depth()` / `_effective_max_depth()`；契约路径常量 `SUBAGENT_LIMITS_SCHEMA_PATH` |

## 二、命令与原文输出（通道 A）

```powershell
python -m pytest test_task_bash.py -q
```

```text
.........................                                                [100%]
25 passed in 5.73s
```

新增用例：
- `test_task_depth_contract_defaults_max_depth_fails_loud`：契约 `maxDepth=1`、父 depth=1 → child depth=2 超限 → `task_depth_exceeded` 且未创建 child。
- `test_task_env_max_depth_overrides_contract`：契约=1 被 env=5 覆写 → depth=2 放行（`arm="async"`）。
- `test_task_env_zero_depth_means_unlimited`：env=0 优先于契约=1 → depth=6 放行（0=无上限）。
- `test_task_contract_zero_depth_means_unlimited`：真实契约 `defaults.maxDepth=0` → depth=6 放行。

## 三、红先证（反事实 RED → GREEN）

```powershell
python "C:\Users\jopsa\AppData\Local\Temp\opencode\red_first_f702c.py"
```

原文（B5 段）：

```text
RED   B5 silent-allow-claim(over-limit ok True): AssertionError (expected) :: depth over-limit was silently allowed
GREEN B5: contract defaults.maxDepth=1 enforced, typed task_depth_exceeded
```

- RED 反事实：「超限仍静默放行（ok=True）」断言不成立（证明 fail-loud，而非静默截断）。
- GREEN：`error_code=task_depth_exceeded`。

## 四、逐点三值

| 通道 | 状态 | 说明 |
|---|---|---|
| 通道 A（单元） | **已闭合** | env 数字 > 契约 > 无上限；0=无上限；超限 fail-loud typed error |
| 通道 B（live MDLT，RED-B5-01） | **BLOCKED(pending kernel window)** | 无运行栈；未自起栈；未写 PASS |

### 通道 B 后续 live 步骤（未执行）
1. P0：实例/端口/路由前置（当前无栈 → `BLOCKED`）。
2. P1：注入 3 层嵌套 task 提示词（契约 maxDepth=3 场景）。
3. P2/P3：核对 `measured_depth == contract_max_depth`、`depth_drift == 0`、账本记录深度；第 4 层触发 `task_depth_exceeded`（fail-loud）。

## 五、口径说明

- 「参考系实现参数，非设计原则」：`defaults.maxDepth` 现为 0（无上限）；本实现按契约解释，**不引入「核默认 2」隐式上限**。
- `SUBAGENT_LIMITS_SCHEMA_PATH` 由 `REPO_ROOT` 派生；测试可注入临时契约路径（不触碰真实 `public/`）。

---
> **2026-11-26 补记（leader 集成后，覆盖本文件旧通道B口径）**：本点已随面-C 推进闭合——B2 public 保护按**人类 2026-11-26 裁决**改为工具层拒绝+引导「经 Geass(s0601)」（非 OS 硬只读），write 非 Geass 写 public → path_not_allowed+引导（单测 	est_public_write_rejected_guides_to_geass 覆盖 eureka/general/GN-004/Homura）；B4/B5/B6 已经 	est_entry_adapter.py 机制级 live PASS。旧文「通道 B BLOCKED / OS 拒绝」口径作废，权威以面锚点包 face-tasks §三（v3）与变更档 §五为准。

