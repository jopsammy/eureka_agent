# F701 主策略官指令 v2（standalone · eureka prokaryon）

> **身份**：主策略官（规划/分析/判定，不执行）。执行由隔壁主负责 agent 承接。
> **纠正**：F701 = **只构筑 eureka prokaryon**。F34 继续是 F34 的事，**不在 F701 范围**。
> **F34 增强**（A_main/B_render/U1+U2+U4/R11）→ `.trae/specs/f34-subagent-hang-guard/ledger/F34_ENHANCEMENT_BACKLOG.md`（防蒸发）。
> **旧草案**：`.eureka/specs/eureka-prokaryon/` 为被取代草案；新 spec = `.eureka/specs/F701_eureka-prokaryon/`。旧件保留追溯，不删除。

---

## 0. 一句话

F701 以 opencode 为蓝本/兼容接口，构筑 **clean-room 新核 eureka prokaryon**；用 **最小架构 → 预注册实验 → 反馈 → 修架构 → 再实验** 的迭代环，直到 **语义/意图对齐 + 四指标超越 opencode**，再 **全量构筑 + 接线**。**F34 不在 F701 范围内**；F34 的消费面只作实验夹具。

---

## 1. 范围（硬边界）

**In**：双原核（执行面 / 真相热面 / 真相冷面 / 读模型）、opencode 兼容接口、改名、四指标验证、迭代架构、最终全量构筑 + 接线。
**Out**：F34 继续、A_main/B_render 修复、R-U1/R-U2/R-U4、R11、Canvas/GPU、>1000。它们属于 F34/R11，不属于 F701。

---

## 2. 迭代环（F701 的主线）

```
A0 最小架构
  → E0 预注册实验（opencode 基线 vs A0）
  → F0 反馈（差距/根因/架构修订）
  → A1 修架构
  → E1 再实验
  → F1 …
  → GN（语义/意图对齐 + 四指标超越）
  → FULL 全量构筑 + 接线
```

- 每轮 A/E/F 都有**独立闭合判据**；E 必须**预注册**；F 必须产出**架构修订**。
- **不等到 FULL 才验证**；每轮最小可测。
- 迭代终止条件：语义/意图对齐 **且** 四指标超越 opencode；否则继续。

---

## 3. 实验预注册（每个实验前必填）

字段：假设（可证伪）、基线（opencode 原型/指纹）、处理（A_n）、四指标（A_main_kernel / 100 会话吞吐/队列 / 每会话内存 / 崩溃隔离恢复）、验收阈值、样本量、时间墙（case/whole/step/stall）、证据落点、红先证、go/no-go、停止条件。
**未预注册不得跑实验。**

---

## 4. 拓扑原则（进度最大化）

- **并行工作流**：架构/契约、执行面、真相热面、真相冷面、读模型、实验夹具/基线、兼容/改名、性能指标、迭代反馈。
- **反馈边**：E→F→A；A→E；不是线性瀑布。
- **Group lead** 协调；每个工作流独立闭合；实验边界设 gate。
- **关键路径**：A0→E0→F0→A1→…→GN→FULL。
- **进度最大化**：独立工作流并行；原型/实验早跑；反馈环紧；不等待全量。

---

## 5. 新 Spec 必须体现

1. 标题/目录含 **F701**（可搜索）。
2. 迭代环 A/E/F + 终止条件。
3. 预注册模板 + 每轮实验登记。
4. 拓扑图/工作图含**反馈边 + 并行宽度 + gate + 关键路径**。
5. F34 明确 **out of scope**；F34 增强指向 backlog。
6. 四指标、红先证、`[UNMEASURED]` 诚实边界。
7. 权威层级、契约/改名、永久账单、禁区。
8. X4 九步 + popper 六步 + lelouch 八节点记录。

---

## 6. 交付

- `.eureka/specs/F701_eureka-prokaryon/{spec.md,topology.md,tasks.md,checklist.md,note.md}`。
- 实验预注册模板 + 第一轮 E0 登记。
- 旧 `.eureka/specs/eureka-prokaryon/` 标记 superseded（不删）。

---

## 7. F34 增强（不属于 F701）

见 `F34_ENHANCEMENT_BACKLOG.md`：A_main（事件驱动 stop 确证）、B_render（170ms React 提交）、R-U1/R-U2/R-U4、R11；顺序 = F701 完成+接线 → F34 解冻 → A_main → R-U1/R-U2/R-U4 → R11。
