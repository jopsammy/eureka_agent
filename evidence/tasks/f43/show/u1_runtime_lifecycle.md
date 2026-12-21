# f43 · U1 生命周期实测（真实窗口，pythonw 无控制台）

> 环境：Windows / Python 3.13.5 / Tk 8.6；全部为 MOCK 事件流（窗口内标注“MOCK 演示”）。
> 目的：验证「就绪自动关闭 / 失败常驻 / 降级停留 / 单实例不叠加 / 无残留进程」。

| 检查 | 命令要点 | 观测结果 | 判定 |
|---|---|---|---|
| 就绪自动关闭（无控制台） | `pythonw run.py --mock-events ok --step-ms 10 --grace-ms 300` | 进程退出 rc=0；observation `state=READY_CLOSING auto_closed=true renders=36` | PASS |
| 失败常驻 | `pythonw run.py --mock-events fail --step-ms 10` | 3s 后进程仍存活（未自动关闭）；由测试方按自身 PID 终止 | PASS |
| 降级停留后关闭 | `pythonw run.py --mock-events degraded --step-ms 10 --degraded-dwell-ms 300` | 进程退出 rc=0 | PASS |
| 单实例不叠加 | 同时两次 `--mock-events fail --tag f43-si-test` | 第二个进程 rc=2（拒绝启动），第一个窗口保持 | PASS |
| 残留进程 | 测试后按 `pythonw/python + startup_ui` 查询 | 0 个残留 | PASS |
| 用户关窗不杀 dev | 代码层：UI 从不持有/停止 dev 句柄 | 关窗只销毁 UI 进程 | PASS（结构性） |

观测件：`_runs/pythonw_ok.json`、`_runs/pythonw_fail.json`、`_runs/pythonw_degraded.json`、`_runs/window_ok.json`。

## 说明

- 失败窗口常驻是有意设计：`FAILED_HOLD` 永不自动绿关；人类可手动关闭，失败信息仍留在事件/日志。
- UI 不启动、不停止、不杀 dev/核/桥；窗口与 dev 生命周期解耦。
- 以上均为 MOCK 演示；真实 dev 事件链路由发射器组落地后再切换到同一消费端。
