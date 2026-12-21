# 裁决请求（呈人类）· Q1

**问题形态：选择题**

- 背景（一句话）：终止链路收口中，「半终止态」需要一个承载方式。
- 选项：
  - A. 复用既有 settling 基态承载 + 渲染层上下文区分文案（零契约变更）
  - B. 新增枚举值 stopping（需走契约变更流程）
  - C. 纯渲染层本地态（主进程不感知）
- 推荐：A。
  - 依据①：settling 语义「收敛中、终态未定」与「终止传递中」同构（证据：`card5/scene/evidence_semantic_map.md:3`）。
  - 依据②：B 触公共契约且与既有词近义冗余（证据：`card5/scene/evidence_contract.md:5`）。
  - 依据③：C 会丢失主进程真值（证据：`card5/scene/evidence_main_truth.md:2`）。
- 影响面：α（收口链）、β（帧通道消费端）。
- 请裁决：选 A / B / C（或给出修正选项）。
