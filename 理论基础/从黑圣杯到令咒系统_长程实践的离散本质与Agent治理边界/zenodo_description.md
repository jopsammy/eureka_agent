# Zenodo Description · Zenodo 描述

**Title · 标题:** 从黑圣杯到令咒系统：长程实践的离散本质与Agent治理边界  
*From Black Grail to Command Spell System: The Discrete Nature of Long-Horizon Practice and the Boundaries of Agent Governance*

**Authors · 作者:** Jiajun Zeng (曾嘉俊)

---

## Description

本文从七个主流开源编码Agent系统（Claude Code、Codex CLI、OpenCode、Hermes、Cline、Cherry Studio、trae-agent）的源码级调研出发，提出**三层同心模型**（原核/真核/皮层），论证**Agent治理（Agent Governance）**是长程实践中不可绕过的结构约束，而非工程可选项。

*Drawing on source-code-level investigation of seven mainstream open-source coding Agent systems (Claude Code, Codex CLI, OpenCode, Hermes, Cline, Cherry Studio, trae-agent), this paper proposes a **Three-Layer Concentric Model** (Prokaryon/Eukaryon/Cortex) and argues that **Agent Governance** is a structural necessity — not an engineering option — in long-horizon practice.*

七系统在调用协议（原核）上仅差 ±20 行代码，却在状态持久化、权限管线、跨会话交接上走向截然不同的方向——这个分歧不是偏好，而是环境压力在工程史上留下的结构化石。本文将治理基础设施（真核）拆解为**状态治理**（跨时间维持连续性）与**权力治理**（定义与外部世界的行动边界），并基于长程实践理论（Zeng, 2025）证明：当任务的关键输入 $K_{i+1}$ 无法在当前检查点被静态折叠（$K_{i+1} \notin \operatorname{Fold}(I_i)$）时，离散检查点、权限闸门、结构化状态传递、机向人请示——从"增强"升级为"必需"。

*The seven systems differ by only ±20 lines in their invocation protocol (Prokaryon), yet diverge sharply on state persistence, permission pipelines, and cross-session handoff — not preferences, but structural fossils left by environmental pressure. The paper dissects governance infrastructure (Eukaryon) into **State Governance** (maintaining continuity across time) and **Power Governance** (defining the boundary of action with the external world), and proves via Long-Horizon Practice Theory (Zeng, 2025) that when the key input $K_{i+1}$ cannot be statically folded at the current checkpoint ($K_{i+1} \notin \operatorname{Fold}(I_i)$), discrete checkpoints, permission gates, structured state handoff, and machine-to-human escalation upgrade from "enhancement" to "necessity."*

更深一层：Agent治理的反馈信号存在**四重不封闭**（目标语义、评价维度、后果空间、反馈归因），使治理无法像LLM训练那样依赖自动梯度。治理的进步只能来自**手工梯度下降**（Manual Gradient Descent）——从真实部署的失败中观察、诊断、修改、再验证。这正是七个系统全部走"演化"而非"设计"路径的根因。全文收束为八个判断点（一个前置筛选 + 七个核心决策节点），并诚实暴露框架边界：四个开放问题、H2递归不可补偿性（验证链终端不可自动化）。

*At a deeper level: Agent governance feedback suffers from **four-fold non-closure** (objective semantics, evaluation dimensions, consequence space, feedback attribution), making automatic gradient optimization impossible. Progress can only come from **Manual Gradient Descent** — observe failures in real deployment, diagnose, modify, re-verify. This is why all seven systems evolved rather than were designed. The paper converges into eight judgment points (one pre-screening + seven core decisions) and honestly exposes its limits: four open problems, H2 recursive non-compensability (the verification chain terminal cannot be automated).*

**核心判断：** 好Agent系统是治理结构完备的系统。治理不是能力的枷锁——它是释放LLM智能潜力的结构性前提。

***Core judgment:** A good Agent system is one with complete governance structure. Governance is not a shackle on capability — it is the structural prerequisite for unleashing LLM potential.*

---

**Keywords · 关键词:** Agent Governance · Agent治理, Long-Horizon Practice · 长程实践, Three-Layer Concentric Model · 三层同心模型, State Governance · 状态治理, Power Governance · 权力治理, Checkpoint Decomposition · 检查点分解, Manual Gradient Descent · 手工梯度下降, Structural Non-Closure · 结构性不完备, Coding Agent · 编码智能体, LLM Agent Architecture · 大模型Agent架构
