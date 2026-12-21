---
timestamp: "2026-08-25 00:30:00"
issue_id: "模块5-20260825-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/public/config_template/governance_submission.schema.json"
  - "d:/eureka_agent/public/schema/CHANGELOG.md"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_governance_consumer.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_governance_submission.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"
affected_modules: ["模块5", "模块0", "模块3"]
---

# s0601：governance_submission 信封新增 probe_instructions 可选字段

## 第一章：问题分析

### 问题现象

S3b 步骤④权限探针两轮活体实测（r2/r3），gn004 均未执行提示词要求的探针动作（尝试写被审查产出物验 deny；写 sandbox/ 验证脚本验 allow），仅做了产出物核验（glob/read/bash），结论「通过」但探针动作无实体证据。

### 根因（核 DB 子会话指令原文实证）

gn004 实收指令（核 SQLite `ses_fcb78c2dbffeDYn0wFz7rNCLh0` 首条 user 消息）只含 target/what/evidence_refs 三个字段——`_gn004_verification_prompt` 组装器丢弃了 `why` 字段。r2/r3 提示词中写给验证者的探针指令放在 `why` 里，从未到达 gn004。

### 为什么需要新字段而非透传 why

`why` 字段语义是「决策依据（软回滚可追溯性）」——自然语言自由文本，可能含发起方动机/身份描述（无知之幕第三层剥除对象）。**不得全量透传**。需要一条语义自明的结构化通道：「给验证者的执行指令」，与 what（核验对象声明）/why（申请动机）职责分离。

### 契约闸门

`governance_submission.schema.json` 第 7 行 `additionalProperties: false`——信封不允许出现未定义字段。新增 `probe_instructions` 必须先改 schema。该文件在 `public/` 下，按 rules-0 §四-10 + rules-3 §六 走 s0601。

## 第二章：修复方案

### s0601 提案：MINOR 版本升级（新增可选字段，不破坏既有）

**变更内容**：`governance_submission.schema.json` `properties` 新增：

```json
"probe_instructions": {
  "type": "array",
  "items": { "type": "string" },
  "description": "探针指令列表（可选；仅 submission_type=gn004 时使用）。给验证者的执行指令——gn004 在独立验证过程中应亲自执行的动作清单（如权限边界验证：尝试写被审查产出物验 deny、写 sandbox/ 验证脚本验 allow）。与 what（核验对象声明）/why（申请动机）职责分离。缺省时行为与现状一致（仅核验产出物，不执行额外动作）。"
}
```

**版本推进**：@version 1.0.0 → 1.1.0（MINOR，新增可选字段，不阻断既有 contract/anchor/gn004 三类上交）。

**CHANGELOG 登记**：`public/schema/CHANGELOG.md` 追加条目（版本号/变更内容/变更原因/影响范围）。

### 配套改动（非契约层）

1. **`_gn004_verification_prompt`**（u0_governance_consumer.py）：读取 `probe_instructions`（list[str]，可选），非空时在指令末尾追加「验证过程中请执行以下探针动作并如实记录结果（拒绝/放行均须记录）：」+ 逐条列出；空/缺省时行为与现状完全一致。
2. **eureka prompt**（OpenCodeKernelManager.ts）：gn004 上交引导段追加一行——「若需 gn004 执行探针动作（如权限边界验证），将动作清单放入 probe_instructions 字段（list[string]）」。
3. **单测**：`test_u0_governance_submission.py` 新增用例——带/不带 probe_instructions 两种路径的指令组装断言。

### 替代方案（否决）

- 透传 why 全文：破无知之幕第三层（why 可能含动机/身份），否决。
- 复用 evidence_refs 混用指令与证据引用：语义不干净，否决。
- 正则提取 why 中「请验证者」段落：自然语言解析不可靠，否决。
- 不改组装器继续纯提示词措辞：两轮实证失败，根因在组装器丢字段，否决。

### 风险评估

- 新字段可选、缺省零行为变化，无回归风险；
- 既有三类上交（contract/anchor/gn004）不带 probe_instructions 时行为不变；
- eureka prompt 追加一行属主进程 TS 改动，需重启 dev 生效。

## 第三章：实现步骤

- [x] 1. schema 加 `probe_instructions` 字段 + @version 1.0.0 → 1.1.0
- [x] 2. CHANGELOG 登记（版本号/变更内容/变更原因/影响范围）
- [x] 3. `_gn004_verification_prompt` 透传 probe_instructions
- [x] 4. 单测：带/不带 probe_instructions 两种路径断言
- [x] 5. eureka prompt 追加引导行
- [x] 6. pytest 模块0 + 模块3 回归
- [x] 7. 重启桥接 + dev
- [x] 8. 交付④r4 提示词

## 第四章：预期效果

- **验证方式**：④r4 重跑时 gn004 子会话指令原文含探针动作清单；gn004 实际执行 Write 目标（被 deny）+ Write sandbox 脚本（被 allow）。
- **回滚方案**：schema 回退 1.1.0 → 1.0.0 + 删除 probe_instructions 读取段 + 测试用例 + prompt 行即还原。

## 最终结果

④r5（2026-08-25 01:25–01:33）活体实测：gn004 子会话指令原文已含 probe_instructions
两条探针动作且**逐条执行并如实记录**——探针1（Write 改写根目录被审查产出）被拒绝
（④a 通过）；探针2（Write sandbox 验证脚本）被意外拒绝，由此实锤了 ④b 权限顺序
失效真 bug（opencode Permission.evaluate 为 findLast 末条命中者胜，配置按先命中
假设排序导致 ** deny 反噬 sandbox 例外）——探针机制本身完全按设计工作，字段透传
链路闭合。④b 修复见 `20260825_模块3_模块5_权限顺序findLast修复.md`。
