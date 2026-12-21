
# Skill Creator

创建新技能、修改和改进现有技能，并测量技能性能。

## 目录结构

```
skill-creator/
├── SKILL.md              # 主技能文件
├── README.md             # 本文件
├── LICENSE.txt           # 许可证
├── frozen-examples/      # 冻结压测范例（实战验证）
│   ├── 任务01_需求梳理/   # 需求闭合结构化场景（空项目需求碎片化；目标组件 = S0-requirement-closure-structuring〔f23 E6 已落位〕）
│   │   ├── task.md
│   │   └── context/project/
│   └── 任务09_界面验证/   # S5-multi-evidence-closure标杆场景（UI变更系统验证）
│       ├── task.md
│       └── context/project/
├── agents/               # 专业评估子Agent
│   ├── grader.md         # 评测agent
│   ├── comparator.md     # 盲比较agent
│   └── analyzer.md       # 分析agent
├── assets/               # 辅助模板
│   └── eval_review.html  # 评估集编辑页面
├── config/               # 配置文件目录
│   ├── backend.json      # 后端配置（评测脚本用）
│   └── README.md         # 配置说明
├── eval-viewer/          # 可视化反馈界面
│   ├── generate_review.py
│   └── viewer.html
├── references/           # 参考文档
│   ├── tool-usage-guide.md               # 工具使用指南
│   ├── workflow-details.md               # 详细工作流程
│   ├── eval-layers.md                    # 评测分层定义
│   ├── schemas.md                        # JSON结构定义
│   ├── description-four-factor-guide.md  # description 四因子设计技巧
│   └── stress-test-environment-guide.md  # 压测环境构筑引导
└── scripts/              # 核心自动化工具
    ├── quick_validate.py
    ├── model_runner.py
    ├── run_eval.py
    ├── run_loop.py
    ├── improve_description.py
    ├── package_skill.py
    ├── aggregate_benchmark.py
    ├── generate_report.py
    └── utils.py
```

## 首次使用（eureka / opencode）

无需额外初始化——并行子代理经 `task` 工具直接可用（`subagent_type=general`）；本技能脚本为 Python，随取随用。

## LLM配置

如需修改LLM的url、key，请编辑 `config/backend.json` 文件。

eureka / opencode 环境用 `openai_compatible` 后端（见 `config/README.md`）。

## 快速开始

### 创建新Skill

1. 理解用户需求并确认
2. 调研 Github/skills.sh 上的相关 skill
3. 创建 skill-canvas.md（先填 Canvas 再动手）
4. 编写 SKILL.md（含 frontmatter 和 description，参照 `references/description-four-factor-guide.md` 的四因子模型）
5. 创建测试用例
6. 运行评测并迭代
7. GN-004 独立审查（如可用）
8. 打包交付

### 修改现有Skill

1. 读取现有skill文件
2. 理解改进需求
3. 按上述流程迭代

## 参考文档

- `references/tool-usage-guide.md` - 工具使用指南
- `references/workflow-details.md` - 详细工作流程
- `references/eval-layers.md` - 评测分层定义
- `references/schemas.md` - JSON结构定义
- `references/description-four-factor-guide.md` - description 四因子设计技巧
- `references/stress-test-environment-guide.md` - 压测环境构筑引导
- `frozen-examples/任务01_需求梳理/` - 实战压测范例：需求碎片化场景

