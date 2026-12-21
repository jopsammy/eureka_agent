---
timestamp: "2026-11-20 12:40:00"
issue_id: "模块0-20261120-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块14_崔判官系统/cui/producer.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_cui_producer.py"
  - "d:/eureka_agent/test_reports/f38/rc_20261119/undo_a/p3/test_producer_prokaryon.py"
  - "d:/eureka_agent/test_reports/f38/rc_20261119/undo_a/p3/probe_real_turn_p3.py"
  - "d:/eureka_agent/.trae/specs/f38-undo-turn-projection/tasks.md"
  - "d:/eureka_agent/.trae/specs/f38-undo-turn-projection/checklist.md"
  - "d:/eureka_agent/.trae/specs/f38-undo-turn-projection/note.md"
affected_modules: ["模块0", "模块14"]
---

# 模块0 · undo A 生产端 prokaryon 适配（CUI checkpoint 生产端）

## 第一章：问题分析

### 问题现象

`u0_cui_producer` / `cui/producer.py` 只识别 opencode 事件形状（`part.type == "tool"` +
`session.idle`），而 dev 桥实际投递 prokaryon 词汇（`tool.call` / `tool.result` /
`session.terminal`）。结果是：真实 eureka 回合已成功 `write` 到
`sandbox/undo_turn_e2e/`，但 CUI `checkpoints.jsonl` 不新增，UI 撤销的 `applied` 分支
结构性不可达（f38 undo A 段 `BLOCKED(real_checkpoint_unreachable)`）。

### 影响范围

- 真实回合的 checkpoint 发布（生产端）；
- UI turn undo 的 `applied` 可达性；
- 不影响共享桥 / 核 / Cherry 本体（本轮零改动）。

### 根因分析（三条，逐条实证）

1. **事件词汇分叉**：`normalize_event` 只处理 opencode tool part 与 `session.idle`。
2. **prokaryon 事件是「执行后」追加**：`session/execution.py:_append_tool` 先
   `dispatch_tool(...)` 再 append `tool.call` / `tool.result`。旧逻辑在 `tool.call`
   时读盘，读到的是 **after image**，随后 `tool.result` 再读仍为 after，得到
   `no_effect_change` ⇒ 变更集为空。**before image 必须重建**，不能读盘。
3. **live 流漏投新 terminal**：桥 session 定向 `/api/event?session_id&after_seq`
   的 replay 段带 `seq`（完整、可校验），但连接后续 live 段的帧**无 `seq`** 且该
   会话的新 `session.terminal` 常不在 live 段出现；单靠 live 无法定窗。
   重放面（同端点 `after_seq`）可读到完整连续序列（实测 198…225，含 terminal 225）。

## 第二章：修复方案

### 方案描述

1. `cui/producer.py`
   - `normalize_event` 原生识别 prokaryon：`tool.call`（status=pending，`pre_exec=False`）、
     `tool.result`（ok/error_code → completed/error）、`session.terminal` / canonical
     `session.status{status=idle|state=terminal}` → `idle`。保留 opencode 形状兼容
     （`pre_exec=True` 仅用于执行前 tool part）。
   - **before image 重建**：`baseline_prefixes` 启动快照 + `_path_after`（上一窗口 after）。
     - `edit`：由磁盘 after 反向应用 `(new→old)` 得确定性 before；
     - 其他（`write`）：上一窗口 after → 启动基线 → 前缀内确认不存在（新建）；
     - 皆不可得 → `pre_image_unavailable` 降级（不伪 complete）。
   - `tool.result` 的写入内容来自同 `call_id` 的 `tool.call`（prokaryon result 无 arguments）。
   - `after == before` 且 before 已知 → 视为**真实 no-op**（不进变更集、不降级 coverage），
     避免同窗无意义重写把整窗拖成 partial。
   - 发布历史追加 `degraded` 列表（可诊断 coverage 降级来源）。
   - `normalizer=` 可注入（红先证用），默认产品归一器。

2. `u0_cui_producer.py`
   - 新增 `--session-id/--after-seq`、`--stop-file`、`--baseline-prefix`、
     `--terminal-poll`、`--backfill-window`、`--backfill-quiet`、`--require-terminal`。
   - **终态补读（不改共享桥）**：session 定向 + poll>0 时，只吃**带 seq 的连续帧**；
     live 全局流的 seq-less 历史回放被忽略。周期性经
     `GET /api/event?session_id&after_seq=<cursor>` 重放面补读；缺洞帧延迟（不喂），
     由下一次 replay 连续补齐；拿到 `session.terminal` 后定窗发布。
   - 桥 replay 面在「无新帧/上游瞬时不可用」返回 503/504 → 记为 `drain_empty`（下一轮
     重试），不算器械错误。
   - `--require-terminal`：未观测 terminal 时**不把 pending 窗口以 partial 发布**
     （空窗/无终态 → 0 checkpoint）。

### 替代方案与否决

- 改 `u0_http_bridge.py` 让 live 段投递新 terminal：**否决**——属共享面，派单禁止先改后报；
  重放面已能可靠补读。
- 测试侧 seed checkpoint 冒充：**否决**——不得伪造。
- 在 producer 侧读内核 `/session/:id/message` 判终态：**否决**——该读模型在本窗口滞后
  （只回历史、缺新消息），不可作为终态真相源；以 seq + replay 为准。

### 风险评估

- 重放 drain 会周期性建立短连接；已限制单会话、单连接串行、`backfill-window` 有界，
  且拿到 terminal 即停（新回合 live 活动再触发）。
- `no_effect_change` 不再降级：仅在 before 已知时生效；未知 before 仍走
  `pre_image_unavailable` 降级。
- 真实回合可能继续执行历史请求（长会话上下文），故 E2E 的 undo 窗口**取自已发布
  checkpoint 的 view**（而非请求的 nonce 文件），文件恢复用 CUI reverse `before_hash` 核对。

## 第三章：实现步骤

- [x] `producer.py`：prokaryon 归一化 + `pre_exec` 语义
- [x] `producer.py`：`baseline_prefixes` 快照 / `_path_after` / edit 反向重建 / no-op 语义 / degraded 留痕
- [x] `u0_cui_producer.py`：session 定向 + after_seq + stop-file + baseline + 终态补读 + require-terminal + 503 归类
- [x] 通道 A 脚本 `p3/test_producer_prokaryon.py`（a–d 红先证 + 器械自检）
- [x] 真实回合 E2E `p3/probe_real_turn_p3.py`（产品入口；窗口取 checkpoint view）
- [x] F40 唯一入口复跑（applied / blocked / channel A / 原回归）
- [x] 锚点追加（tasks §13 / checklist §8 / note §12）

## 第四章：预期效果

### 验证方式（全部经 F40 `test_entry_adapter.py`）

| 用例 | 结果 | 墙 |
|---|---|---|
| 真实回合 applied（`p3-applied-j`） | **PASS**：checkpoint 26/27 均 complete；DOM receipt `applied/complete`；`applied=[sandbox/undo_turn_e2e/rt_p3q435lzal.txt]` ⊆ 本窗；`target.seq=26`（前一 checkpoint）；文件 `v2→v1` 且 sha 等于 reverse `before_hash`；journal `undo_execution status=applied target.seq=26` | 55.9s |
| 空窗 blocked 回归（`p3-blocked-d`） | **PASS**：producer `published=0`；UI `status=noop`（长会话已有 checkpoint、末窗已 undo；不是 blocked），**不 applied、无 undo_execution、无回退** | 41.9s |
| 通道 A（`p3-channel-a-final`） | **PASS**：a/b/c/d 红先证 + 器械自检全绿 | 3.6s |
| 原 producer 回归（`test_cui_producer.py`） | **PASS**：T1–T6 + 私有桥 E2E | 22.8s |

- 资源：applied avail≥13.3GB、probe RSS 61.9MB；orphans=[]；无可见窗。
- 共享栈零重启、零 kill：23336→10508、8770→23188、5232→5160、9392/23392→22648、
  `start_dev.py` 24292 存活；23333 FREE；`builtin_tools.py` sha 未变。

### 回滚方案

- 两处源码文件恢复旧版即可；新参数默认关闭（`--terminal-poll 0`、无 baseline），
  opencode 路径行为保持。
- 证据与锚点为本轮追加，不删除既有历史。

### 残余

- **桥 live 段漏投新 `session.terminal`**（infra）：已用 replay 面补读兜底，未改共享桥；
  若未来桥修复 live 投递，producer 可直接定窗（poll 可关）。
- 重放 drain 偶发 503/504（`drain_empty`），按无新数据重试；不影响终态（最终 forced drain）。
- DOM 收据文本经 CDP 取回偶有中文乱码（D-T2 器械事实）；判据按英文/路径/#seq 结构解析。
- 长会话上下文会让模型继续执行历史请求；E2E 窗口以真实 checkpoint 为准，不依赖特定
  nonce 文件被写入。
