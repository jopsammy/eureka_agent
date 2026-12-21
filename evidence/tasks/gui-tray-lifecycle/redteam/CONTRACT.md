# f48 红队 + 孤儿/泄露验证 —— 组级契约（group lead 冻结）

- 组 lead：f48 redteam 组（中层），召回块已显式加载 G0 + mdlt-machinery。
- 日期：2026-12-04（+08:00）
- 权威（只读）：`.eureka/.anchors/specs/f48-gui-tray-lifecycle/`（J1–J10 / FC1–FC14 / topology §六 / checklist 红先证）
- 人类真关注：① 退出语义与意图一致 ② 无孤儿进程 ③ 无内存/CPU/硬件泄露。logo 次要。

## 交付物
`test_reports/gui-tray-lifecycle/redteam/` 下：CONTRACT.md / P1 代码级结果 / P2 三轮回 orphan+leak 数据 / P3 红队边缘 / P4 语义一致性 / FINAL.md（总裁决）。
消费者：主线程 + 人类（f48 二次确认）。验收：每块有可复算证据 + 诚实判定（有就报有/无就报无）；不越级宣称 f48 全局闭合。

## 环境纪律（硬）
- 外部并行栈/测试 **不碰不杀不占口**：`start_dev --target chatbox` PID 28100 / PID 1132 系；`leafW3_live.py --offset 236` PID 20360。
- 只用自起隔离实例：fresh offset（本轮 = **330**）+ `--self-iteration` + `EUREKA_ISOLATION=full`（独占 kernel 23666 / bridge 9100 / hsg 9109 / vite 5503 / cdp 9663 / api 23663）。
- 清理只按自己记录的 PID/端口精确执行；**禁按名 kill**；结束必精确清理。
- 资源门：spawn 前 avail≥6144MB；单轮≤5min；禁无界循环。
- 不写代码 / public / .eureka / current-note。

## 拓扑
- lead 持 live 设备窗口（P2 + P3 live a/b/c/d/e 串行，单实例串行窗口）。
- P1 代码级 + P3 静态/单元（g/e/f 静态部分）→ 独立叶（无设备窗口，可并行）。
- P4 语义综合 → lead 收口。

## 失败回退 / 判定四值
- BLOCKED（前置/能力缺失，未进入被测路径）/ UNDECIDABLE（观测未发生/器械自检不成立）/ PASS / FAIL，不压扁。
- 退出路径能力缺失（如 4096 disposeOwned）→ BLOCKED 诚实，绝不按名兜底。
- 器械自检：报结论前须证观测确实发生（PID/端口 owner 一致、日志锚点命中）。
