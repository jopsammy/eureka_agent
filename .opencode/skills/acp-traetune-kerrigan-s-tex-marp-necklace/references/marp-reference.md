---
marp: true
theme: default
paginate: true
backgroundColor: #FFFFFF
style: |
  :root {
    --color-bg: #FFFFFF;
    --color-text: #334155;
    --color-brand: #0D5C75;
    --color-accent: #14B8A6;
    --font-system: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  }
  section {
    background-color: var(--color-bg);
    color: var(--color-text);
    font-family: var(--font-system);
    font-size: 32px;
    padding: 80px 100px;
    line-height: 1.6;
  }
  h1, h2, h3, h4, h5, h6 {
    color: var(--color-brand);
    margin-top: 0;
    font-weight: bold;
  }
  h1 { font-size: 2.5em; letter-spacing: -0.02em; margin-bottom: 0.6em; }
  h2 { font-size: 1.8em; margin-bottom: 0.8em; }
  h3 {
    font-size: 1.3em;
    color: var(--color-text);
    border-left: 6px solid var(--color-accent);
    padding-left: 15px;
  }
  strong { color: var(--color-brand); font-weight: 800; }
  em { color: var(--color-accent); font-style: normal; font-weight: bold; }
  ul { padding-left: 1.2em; }
  li { margin-bottom: 0.8em; }
  section.center-statement {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
  }
  section.center-statement h1 { font-size: 3em; line-height: 1.2; }
  section.center-statement p { font-size: 1.5em; color: var(--color-text); opacity: 0.8; }
---

<!-- _class: center-statement -->

# AC范式与长程实践

从"单次能力"到"连续推进"

---

## 前置概念

### 智能体
感知-行动-反馈闭环。智能是智能体运作方式的总称，不存在独立于智能体之外的抽象智能。

### 实践
智能体与环境的交换环节。智能与实践是同一活动的两个相位，不存在独立中介。

### 目的
排他性目标状态。必然局部 → 通用智能是伪命题（缺少排他性则不构成目的）。

### 元完备性
穷举式完备（枚举已知需求）vs 生成式完备（有限根概念 + 组合规则覆盖无限空间）。长程实践空间开放，必须走生成式。

---

<!-- _class: center-statement -->

# 长程实践

整体闭合无法由**单次局部闭环**完成

本质 = 存在**不可预计算**的顺序依赖链

---

### 四种不可预计算来源

#### 认知缺口
不执行到那一步就不知道那一步的真实反馈。

#### 媒介强制
执行载体存在不可绕开的物理上限（context window、注意力带宽）。

#### 决策分叉
中间决策改变后续路径空间，后果无法在决策前完全预判。

#### 外部漂移
外部环境在实践过程中独立变化，使已验证假设失效。

---

## 构筑与执行

### 核心定义
构筑与执行不是两种本体不同的活动。它们是**同一长程实践在不同观察尺度上的名称**。

### 执行
在当前约束下推动一个检查点闭合。

---

## 构筑与执行的区分

### 构筑
在推动当前检查点闭合的同时，生产未来还能继续执行的结构（架构、契约、文档、工具链、规则）。

### 区分的唯一依据是产出目标
产出业务数据与功能 → 执行；产出"供下一轮执行使用的契约、状态或规则" → 构筑。

---

## 结构同构性

构筑与执行共享同一形式结构：**拆解 → 委派 → 执行 → 验证 → 修正**。

不是不同的引擎，而是同一引擎运行在不同产出模式上。

---

### 推论1：V6无需两套引擎
只要Harness允许智能单元的输出对象不仅是代码，还能是自身的 Rule / Context / Contract，系统就天然具备**"边执行边构筑"**的元能力。

---

### 推论2：AC范式天然兼容二者
无论构筑还是执行，都需要同样的组织架构（检查点、状态传递、价值复核）。区别仅在观察尺度和产出类型。

### 推论3：分形递归
构筑本身也是执行的一种形式（它在当前检查点内闭合，产出下一层级的结构）→ 检查点体系可递归应用 → 这是AC范式能承载开放空间的结构性原因。

---

## Claude Code：自然实践的收敛（上）

CC在其工程实践中已验证了长程实践理论的多项核心条件——**不是因为它读了AC理论，而是因为这些条件是长程实践的客观结构需求**：

* **状态传递三层结构**（内容 + 语义标注 + 压缩后传递）↔ 条件5 [HC-3]
* **检查点多粒度分解**（Plan / Task / Todo / Subagent）↔ 条件3 [HC-2]

---

## Claude Code：自然实践的收敛（下）

* **权限与隔离进入主循环**（PermissionContext + Sandbox）↔ 补偿2 [EC-2]
* **恢复的分层设计**（会话级 / 跨session / 文件级 / 语义层）↔ 补偿1 [EC-1]

---

## Claude Code：结构性缺失（上）

CC的四个结构性缺失——这些恰好画出了AC范式v6必须覆盖的下限：

* **价值闭合节点缺失**：Permission系统只覆盖操作授权，不覆盖"方向对不对"
* **未闭合标记未系统强制**：依靠agent自述 TodoWrite completed = completed，无独立假闭合检测

---

## Claude Code：结构性缺失（下）

* **机向人解释无工程协议**：解释是对话的副产品，无"何时必须解释、解释到什么程度"的结构化协议
* **机向人请示无硬触发条件**：缺少非技术价值取舍 / 判断力边界 / 静默漂移 / 不可逆路径的四类硬触发规则

---

## AC范式v6：核文件设计

### 思想文件（~250行）
回答 *"AC范式是什么、为什么"*。
本体定义 + 三个方法论承诺 + 6条必要条件 + 7条补偿条件 + 5个诊断维度 + 运载前提与边界声明。

---

### 能力锁文件（~300行）
回答 *"如何组织以满足、如何在特定实践域执行"*。
三层架构（元约束层 / 域适配层 / 执行层）+ 状态机 + 评估器模式 + Skill组织逻辑 + 人机权责。

**两层已充分且必要**：v5.3的L2（公共规则库）内容已被能力锁各层吸收，作为独立核文件已拆除。

---

### 6条逻辑必要条件

| 条件 | 断裂类型 | 核心判据 |
|------|----------|---------|
| [HC-1] 目的闭合 | 硬断裂 | 不知道何时算做完 |
| [SC-1] 价值闭合 | 软断裂 | 方向可能错误，推进不中断 |
| [HC-2] 检查点分解 | 硬断裂 | 无法分段，退化为单轮赌博 |
| [SC-2] 顺序约束 | 软断裂 | 可能走错顺序需返工 |
| [HC-3] 状态传递 | 硬断裂 | 下步初始条件缺失，接不上 |
| [SC-3] 未闭合标记 | 软断裂 | 在错误基座上推进 |

---

### 7条工程补偿

[EC-1] 恢复与回滚 · [EC-2] 隔离与边界 · [EC-3] 独立评测
[EC-4] 指令遵循补偿 · [EC-5] 能力缺失升级
[EC-6] 机向人主动充分解释 · [EC-7] 机向人主动充分请示与对齐

---

### 评估器模式（独立评测的工程实现）

三个触发点：

**计划审查** → GN-004审视plan/spec
**关键检查点审查** → GN-004审视闭合真实性
**交付前闭合审查** → GN-004审视最终交付物

---

## 运载前提：两个硬边界

### 硬边界1：指令遵循阈限
AC的补偿机制依靠"更清晰的契约、更严格的评测、更频繁的复核"——但这些补偿本身也依赖LLM遵循补偿指令。低于最低指令遵循阈限时，AC补偿层**递归失效**。不是"补偿不够"，而是"不应使用"。

### 硬边界2：Context Window作为媒介强制
每个检查点必须在单次context window内闭合——这是物理上限，不是理论选择。一个模型单轮能力再强，context超限时也无法在单检查点内完成。

---

## 单次能力盲区

所有benchmark测的是"单轮产出质量"。但benchmark不测：

* 跨轮次是否能保持契约对齐（而非方向悄悄漂移）
* 在context接近上限时的指令衰减模式
* 状态传递中的语义标注准确度
* 遇到未定义边界时是请示还是自行填充

---

<!-- _class: center-statement -->

# 单次能力 ≠ 长程能力

单次能力强<br>
**≠** 单检查点可完成<br>
*（context window超出高效区，单次强也没用）*

单检查点可完成<br>
**≠** 长程实践强<br>
*（跨检查点还需状态传递、顺序约束、价值对齐——benchmark完全不测）*

---

<!-- _class: center-statement -->

# 长程 ≠ benchmark

长程实践强<br>
**≠** benchmark高分

*前者是多轮稳定跟随能力<br>后者是单轮爆发能力*

---

## DS为何远超预期

**DS在单轮能力基准上并非最突出，但在多轮稳定跟随、跨检查点保持契约对齐、在context压力下不自行填充边界——这些维度恰好是长程实践的实际瓶颈。**

当其他模型在第三、四个检查点开始悄悄漂移时，DS仍在契约约束内。

---

<!-- _class: center-statement -->

# 长程实践的评价体系
# 与单次能力的评价体系
# 是两套不同的游戏

---

<!-- _class: center-statement -->

# 结语

AC范式追求的不是通用智能

而是对长程实践这一类实践
具有**足够的一般性**

可度量 · 可纠错 · 可持续推进
