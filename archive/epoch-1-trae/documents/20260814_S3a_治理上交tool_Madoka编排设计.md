# 20260814 S3a 治理上交 Tool + Madoka 编排设计

> 触发：S3a 人类闭合审查暴露「bash 直写绕过 / 拒绝无信息 / 被动高频拦截」三大缺口。
> 人类裁决（2026-08-14 多轮）：重构为「agent 主动上交 → Madoka 编排 → 双拒绝语义 →
> 治理代理实质执行」的统一治理提交流程，覆盖契约（Geass）与锚点（Homura）两类。

## 一、核心模型：三态 + 统一信封 + 双拒绝

### 1. 三态模型（根治"到处卡点"）

```
草稿态 draft ──上交──▶ 半冻结态 submitted ──人类裁决──▶ 冻结态 frozen
（sandbox/工作区         （进入裁决队列）          （治理代理实质写入）
  自由改，零干预）
```

- 从「被动高频拦截」转「主动低频提交」：卡点频率从"每次编辑"降到"每个价值节点"。
- 两道闸门协作：**上交是正道**（低频、主动），**边界 deny 是硬拒绝兜底**（防绕过）。

### 2. 双拒绝语义（人类裁决 2026-08-14）

| 类型 | 触发 | 语义 | 反馈 |
|------|------|------|------|
| **硬拒绝**（机械） | agent 直接 write/edit public/** 绕过上交 | "你不能直接写，要走上交机制" | 边界 deny + 下一步指引（走上交 tool） |
| **软拒绝**（人类带理由） | 上交后人类裁决 deny | "人类认为没对齐意图" | 带理由返回主线程，agent 知道为什么被拒 |

### 3. 统一信封 + 分类 payload

```jsonc
{
  // 统一信封（Madoka 编排依据）
  "submission_type": "contract" | "anchor",
  "submission_id": "sub_xxx",
  "initiator": "eureka",
  "target": "public/schema/xxx.json",     // contract=文件路径 / anchor=checkpoint_ref
  "trace_id": "S3a:步1",
  "timestamp": "ISO8601",                  // 系统推导
  "status": "submitted",                   // 系统维护

  // 核心必填（agent 手填 3 个，防流于形式）
  "what": "...",
  "why": "...",
  "excluded_alternatives": ["方案A：否决，因为..."],

  // 分类 payload
  "contract": { "semver": "1.0.0→1.1.0", "impact": "...", "changelog": "..." },
  "anchor": {
    "handover_status": "已闭合|未闭合|当前不可判定",
    "closed_items": [], "open_items": [], "undecided_items": [],
    "next_steps": "...", "fallback_points": [],
    "closure_criteria": {}, "evidence_refs": []
  }
}
```

字段分级：核心 3 字段 agent 手填（必须思考表达），其余系统推导（timestamp/contract_version/
content_fingerprint/trace_id），分类字段按类型必填——**完备覆盖锚点 16 字段 + 契约变更信息，但
agent 手填量最小**。

## 二、两个独立工具（工具调用形态，独立事件类型）

1. **`governance_submit`**（上交 tool）：agent 主动发起，携带信封+payload。
2. **`governance_question`**（特殊 question tool）：Madoka 发起的人类请示，**独立于常规
   AskUserQuestion**（原理同 question，独立事件类型）。

## 三、Madoka 编排（单一调度点）

```
governance_submit 收到 ─▶ 校验信封 ─▶ 组装 governance_question
  ├─ 人类 deny  ─▶ 软拒绝：理由返回主线程（不直调治理代理）
  └─ 人类 allow ─▶ Madoka 直调 Geass（contract）/ Homura（anchor）实质执行 + 落账 U1
```

## 四、与现有机制关系（迁移，不推倒）

| 现有 | 目标 | 处理 |
|------|------|------|
| `request_checkpoint_anchor`（3 字符串参数） | 统一 anchor 上交信封 | 升级为 anchor 型 payload |
| 契约 write/edit 拦截 → ask | 边界 deny = 硬拒绝兜底 | 保留，语义改"走机制" |
| `_dispatch_geass_after_approval` 自动调度 | Madoka 直调 | 调度点移到 submit 处理 |
| EC-7 question 复用 + origin | 独立 `governance_question` 事件 | 新增独立 tool |

## 五、系统提示词引导

eureka 契约变更引导更新为：被硬拒绝说明要走机制 → 发起 `governance_submit` 上交 →
等待 `governance_question` 人类裁决 → 批准后治理代理执行；软拒绝带理由可据此调整再交。

## 六、落地范围（Task 11）

1. 统一信封 schema（public/config_template/governance_submission.schema.json，新增）
2. Madoka 编排模块（模块3 `madoka_orchestrator.py`：submit 接收 → question 组装 → 双拒绝 → 直调）
3. 桥接端点（POST /api/governance/submit）+ 独立 question 事件注入
4. 渲染层：上交工具卡 + 特殊 question 卡（独立于 AskUserQuestion）
5. 系统提示词引导更新
6. 边界 deny 硬拒绝语义（反馈模板更新为"走上交机制"）
7. 测试：信封校验 / 双拒绝分流 / Madoka 直调 / E2E

## 七、实现证据（2026-08-14 接口级验证）

### 7.1 自定义 tool 注册（方案B 定案）

- 工具文件：`~/.config/opencode/tool/governance_submit.ts`（Zod `args` + `execute` 调
  `POST /api/governance/submit`，`governance_submit` = 特种 question，对标 question.ts）。
- 注册机制：opencode registry 扫描 `~/.config/opencode/tool/*.ts`，凡导出
  `{args, description, execute}` 即注册。
- **实测证据**：`GET /experimental/tool/ids` 返回包含 `governance_submit`。

### 7.2 渲染层（TS）

- `EurekaAgentService.ts`：`CONTROL_EVENT_TYPES` 加 `governance_question.v2.asked`；
  `renderGovernanceQuestionCard`（`gq_${submissionId}` toolCallId + 复用
  `AskUserQuestionCard`，2 选项「批准直调 / 拒绝带理由」）；
  `resolveGovernanceQuestionResponse`（label 含「批准」→allow，否则 deny）。
- `ipc.ts`：`AgentToolPermission_Response` handler 加 `gq_` 前缀分支 → 调
  `resolveGovernanceQuestionResponse` 闭环。
- TS 零诊断。

### 7.3 接口级全链路（Python urllib 实测）

| 调用 | 返回 | 语义 |
|------|------|------|
| `POST /api/governance/submit` | `{"ok":true,"submission_id":"sub_test1"}` | 上交受理，进入裁决队列 |
| `POST /api/governance/submission/sub_test1/reply` `{"decision":"deny"}` | `{"ok":true,"verdict":"reject","reason":"没对齐意图"}` | 软拒绝带理由返回 |
| `submit` → `reply` `{"decision":"allow"}` | `{"ok":true,"verdict":"dispatch","agent":"geass"}` | 批准直调 Geass |

### 7.4 待人类 GUI 实测

接口级链路已通；请示卡实际渲染 + 点击「批准/拒绝」闭环需在 Cherry GUI 中实测（TS
渲染层无法脱离 GUI 验证）。实测路径：触发「修改 sandbox/public/ 契约」→ 观察弹「治理
上交请示」卡（2 选项）→ 点批准/拒绝 → 观察直调 Geass / 软拒绝带理由返回。

### 7.5 冒烟测试代表性补齐（2026-08-14 二次确认）

二次确认暴露「冒烟测试只测旧被动拦截 + Madoka 纯逻辑，编排接线零覆盖」的盲区，
据此补齐三层（对齐最新意图「主动上交 → 裁决 → 直调」，非简单连通）：

| 补测 | 文件 | 覆盖行为 | 结果 |
|------|------|---------|------|
| 模块0 编排接线集成 | `modules/模块0_核适配层/test_u0_governance_submission.py` | 三态流转（submitted→approved/rejected）/ 硬拒绝无副作用 / 软拒绝带理由不拉起 / contract→Geass 直调 / anchor→Homura 直调 / 未知 id | 8 passed |
| 最新意图 E2E | `modules/模块3_控制面闸门/test_s3a_e2e_submission.py` | 硬拒绝兜底→上交→governance_question 注入→allow 直调 / deny 软拒绝闭环（跨模块3 a3/rc + madoka + 模块0 编排） | 4 passed |
| 闭合判据纳入 Task10/11 | `tests/s3a_task_closure_summary.py` | 证据链完整性检查扩展到 Task 1-11，并明确定位非行为验证 | Task 1-11 全 PASS |

- 全量回归：`pytest modules` **557 passed + 14 subtests**（无回归）。
- 测试口径转型：`test_s3a_e2e_gates.py`（34）= 旧八门槛被动拦截；`test_s3a_e2e_submission.py`
  （4）= 最新意图主动提交。两者互补，不重复。
