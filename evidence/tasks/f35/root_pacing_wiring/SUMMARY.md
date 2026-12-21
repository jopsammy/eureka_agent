# F35 root_pacing 接线——测试证据索引

> 入口：全部经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。
> 日期：2026-11-09。共享桥 8770 / 核 4096 / Cherry 23333 **未触碰、未重启**。

## 结果总表

| 证据目录 | 内容 | 状态 |
|---|---|---|
| `py_bridge_route_final/` | 桥新路由 `TestBridgeU6SignalRoute` 最终态复跑（7 用例） | PASS (exit 0) |
| `py_bridge_route/` | 桥新路由首跑（6 用例：注入/令牌/白名单/必填/待投） | PASS (exit 0) |
| `py_bridge_full/` | `test_u0_http_bridge.py` 全文件回归 | PASS (exit 0) |
| `py_f34_publish_final/` | F34 新增 4 用例最终态复跑 | PASS (exit 0) |
| `py_f34_publish/` | F34 新增 4 用例（client publish / 无令牌 / http_error / guard delivered-only） | PASS (exit 0) |
| `py_f34_regression/` | F34 既有起搏 3 用例回归（delivered / 耗尽 / synthetic） | PASS (exit 0) |
| `vitest_f35_final/` | soundscape vitest 全量（含 adapters root_pacing 新用例，47 tests） | PASS (exit 0) |
| `tsgo_core/` | `tsconfig.soundscape.json` typecheck | PASS (exit 0) |
| `tsgo_tests_final/` | `tsconfig.soundscape-tests.json` typecheck | PASS (exit 0) |

（`vitest_f35/`、`tsgo_tests/` 为首次运行；`*_final` 为代码最终态复跑，均为 PASS。）

## 关键判据

- 桥路由：仅 `notification + payload.kind=root_pacing` 白名单；`X-Eureka-Mode-Token`
  缺失/错误 → 403；非白名单 / 缺字段 → 400；无订阅时进每会话待投队列（既有语义）。
- guard：仅 `root_repacing_result.delivered=true` 时发布；失败 / 重试不发布；
  发布异常不影响起搏返回 True（`root_pacing_signal_failed` 计数）。
- 渲染层：`payload.kind==='root_pacing'` 才 emit；同 signal_id 不双响；
  回放（created_at 早于安装）不响；非该 kind 不响。
- toast：信号 payload **无 content**；`U6SignalPresenter` 已跳过无 content 的
  notification（无需改 presenter）。

## 部署口径

代码级完成；**桥为新增长驻路由，需重启共享桥才生效**。重启 = 影响全部支线，
须走跨支线协同窗口（本轮未执行，见 `../coord_root_pacing.md` §5）。
