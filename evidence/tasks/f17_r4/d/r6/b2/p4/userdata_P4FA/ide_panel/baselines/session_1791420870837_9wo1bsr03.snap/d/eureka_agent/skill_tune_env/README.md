# skill_tune_env——波普尔之剑三 skill 独立调优测试环境

> 本目录是 popper-sword 系列 skill 的**调优与评测专用环境**，与正式 skill 目录 `.trae/skills/` 物理隔离：评测过程不污染正式产物。属「波普尔之剑」支线（spec：`.trae/specs/popper-sword/`），与主线工程零交互。

## 目录结构

```
skill_tune_env/
├── popper-sword/         # 骨架 skill 的 eval（trigger eval + 执行 eval）
├── popper-sword-coding/  # coding 域适配 skill 的 eval
├── popper-sword-agent/   # agent 域适配 skill 的 eval
└── runs/                 # 评测运行记录落盘（每次运行一档）
```

## 使用纪律

1. eval 用例先写在本目录对应子目录，跑通后运行记录落 `runs/`。
2. 正式 skill 的写入只发生在 `.trae/skills/popper-sword*/`，且必须经 acp-skill-creator-6-1 流程。
3. 每 skill 至少 1 组 trigger eval（该触发时触发/不该触发时不触发）+ 1 组执行 eval（按其流程产出合格结果）。
