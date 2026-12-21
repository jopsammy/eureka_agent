
## R7 终止反馈与状态幂等（2026-10-25）

- 回执：300px 摘要 + 技术详情折叠 + 9s 自动消失；entry 9s TTL。
- 状态：集群终止同帧写父块；terminal fact 全局单调 + sessionStorage 恢复；reload 后不再被 stale block/registry 点亮。
- 汇报：真实 decision/report 优先；终止理由独立；stale authority decision 过滤；未做父消息逐字同一（模型包装）。
- 详情：长文本 >900 字折叠 + 展开全文；抽屉/全屏滚动。
- 速度：API p50 28ms / provisioning 9ms / 首轮 38ms / confirmed→终态 342ms / 后台截断 10ms；无系统性缺陷；请求→confirmed 不可判定。
- 证据：`test_reports/f27/r7/R7_CLOSURE_MATRIX.md`、`live_r7_terminate2.json`、`live_r7_after_fix.json`、`SPEED_REPORT.md`。
- 委派：speed 叶 `ses_e8d05a5d7ffeekF1wUs6iKGUcz`；单叶不建 group lead。
