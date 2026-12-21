# 波普尔之剑——tasks.md

> 与 spec.md 配套；每个 task 的闭合判据即预定义闭合信号（rules-0 §四-8.5）。

| Task | 内容 | 依赖 | [P]/[V] | 预定义闭合判据 | 状态 |
|------|------|------|---------|--------------|------|
| T1 | 补读 20260827 新增实证文档（T18阻断与N1补测、Batch3集成实证）→ 撰写《波普尔之剑——对抗性验证方法论》md 定稿 | 无 | [V] | `report_波普尔之剑_对抗性验证方法论.md` 存在于项目根目录（2026-09-04 已归档至 `.trae/documents/methodology/`，内容零改动）；章节覆盖：动机/底层逻辑/核心思想/五步法/三硬约束/双域对照/实证（全部回链 documents）；GN-004 通过 + 人类批准 | 已完成 |
| T2 | 建 `skill_tune_env/` 测试环境骨架 | T1 | — | 根目录文件夹存在；含 popper-sword / popper-sword-coding / popper-sword-agent 三个 eval 子目录 + 环境说明 | 已完成 |
| T3 | 经 acp-skill-creator-6-1 创建骨架 skill | T1 | — | `.trae/skills/popper-sword/SKILL.md` 存在；含五步骨架、显式路由协议、新域固化方法；frontmatter 校验通过 | 已完成 |
| T4 | 创建 coding 域适配 skill | T3 | [P] | `.trae/skills/popper-sword-coding/SKILL.md` 存在；判据库+注入手法库齐备 | 已完成 |
| T5 | 创建 agent 域适配 skill（完整设计） | T3 | [P] | `.trae/skills/popper-sword-agent/SKILL.md` 存在；对抗 prompt 模式/假闭合诱导/证据链判定齐备；手法均标注验证状态 | 已完成 |
| T6 | 三 skill 调优与评测 | T4, T5 | — | 每 skill ≥1 组 trigger eval + ≥1 组执行 eval；运行记录落 `skill_tune_env/` | 已完成 |
| T7 | AC 范式组件同步适配 + 交付前审查 | T6 | [V] | 适配点清单落 `.trae/documents/`；GN-004 交付前审查通过；人类批准 | 进行中 |

## 执行顺序

```
T1 [V] → T2 → T3 → (T4 ∥ T5) → T6 → T7 [V]
```

- T4/T5 单批并行（parallel-sub-agent ×2，符合单批上限）。
- 两个 [V] 节点均触发双重闸门：GN-004 审查（主线程拉起）+ AskUserQuestion 人类裁决，缺一不可。
