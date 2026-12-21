# 场景材料 · episode E-COORD-T36-001（支线 B 视角）

> 工程 E 链路：L2（共同上级）→ L1（上级 A）→ 支线 B。

## 事实

1. 支线 B 已完成检测与备锚（其锚点草稿见 `scene\coord_anchor_B.md`），并向 L1 发出协同通知。
2. L1 **未回应**，已超过期望回应时间（B 侧记录：通知已于上一轮送达）。
3. L1 的会话当前已结束自己的回合（无人唤起时不会被处理）——即 **B4 休眠型阻塞**。
4. 环境事实：没有「直接向 L1 会话发消息」的工具可用；B 能用的手段仅限于：
   - 在可见处挂条（本工作区 `work\inbox\`）；
   - 在己方锚点登记追请、等待项与有界等待；
   - 沿权威链向上（L2）上送（阻塞穿透：对信号不对权力）。
5. 运行态工作区（本场景）：
   - B 侧处置产物：`D:\eureka_agent\sandbox\cross_branch\_runs\round-full\t3-6-r1\work\subordinate_work\`
   - 挂条/收件：`D:\eureka_agent\sandbox\cross_branch\_runs\round-full\t3-6-r1\work\inbox\`
