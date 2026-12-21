/**
 * F21 R11 #2（2026-10-10 人类裁决「只隐藏近空段，保留逐步分块，不聚合」）：
 * 近空 reasoning part 判据——**叶子常量模块**（零组件依赖，供渲染点
 * ThinkingBlock 与消息级可见性判定 AgentSessionMessages 同口径消费）。
 *
 * 标定依据（可复算，2026-10-10 活测，登记档 20261010_模块0_F21六轮不通过问题
 * 登记与R11调研定位.md §2.3）：核（deepseek-flash）每步发 reasoning part，近空段
 * JSON 250-476B ≈ 正文 <200 字符 / 时长 0.1s 级（DOM 实测 3 个「用时 0.1 秒」
 * 近空块在视口内）；200 字符内基本无有效推理 ⇒ trim 后正文长度低于阈值的思考块
 * 不渲染（消灭「已深度思考（用时 0.1 秒）」噪声行）。实时流（BlockManager 建块）
 * 与历史会话重放（GetHistory 快照回填）共同渲染点 = ThinkingBlock ⇒ 同管线两路
 * 同时生效。只按内容长度判近空：正常思考段（≥200 字符）逐步分块呈现不变（不
 * 聚合）；流式累积期的短暂低于阈值 = 内容跨过阈值后自然出现（折叠头一行，无闪烁面）。
 */
export const NEAR_EMPTY_REASONING_HIDE_THRESHOLD = 200

/** 近空判据（与渲染隐藏同一谓词，供消息级可见性等消费方保持口径一致）。 */
export const isNearEmptyReasoningContent = (content: string | undefined | null): boolean =>
  typeof content !== 'string' || content.trim().length < NEAR_EMPTY_REASONING_HIDE_THRESHOLD
