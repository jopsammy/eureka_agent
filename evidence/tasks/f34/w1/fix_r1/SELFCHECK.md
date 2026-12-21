# f34 守卫三项修复 · 器械自检（SELFCHECK）

> 依据 AGENTS §4.13「器械自检纪律」：报红/绿前先证明观测动作确实发生。
> 全部为离线 fake（`red_first.py` / `green_check.py` / `test_f34_eureka_guard.py`），
> 未起 dev、未连 CDP、未触碰共享核 4096 / 桥 8770。

## 一、观测动作发生性

| 案 | 观测动作 | RED 实测 | GREEN 实测 | 自检结论 |
|---|---|---|---|---|
| ① | 调用 `_post_terminate` 后统计 bridge prompt 数 | 1（真实文本含 `[F34-E 卡死仲裁]`） | 0 | 观测发生，非空集合 |
| ② | 调用 `_construct_cancel_reason` 后读取 terminal | terminal 存在且 actor=human | terminal 存在且 actor=guard | 观测发生，非空 |
| ③ | 主行动 timeout 后统计父消息调用 | 1 | 0 | 观测发生（首次 terminate 确实调用） |

## 二、器械假红/假绿排除

- **不是「锚点命中数 0」**：① 的 RED 明确打印了完整注入文本；② 打印了完整
  cancelReason；③ 打印了完整 `terminate_session` 结果。
- **不是恒真判据**：同一脚本改前 3/3 AssertionError、改后 3/3 通过（同断言）。
- **不是环境吞掉**：脚本使用内存/临时目录 fake，不依赖网络/端口；每次运行均创建
  新的 `TemporaryDirectory`，事件与 pidfile 不串场。
- **③ 的 timeout 确实发生**：`StubMainAction` 第一次调用返回
  `{"ok": False, "cause": "timeout"}`（RED 结果中 `terminate_calls=1`，未进入重取）；
  GREEN 时调用 2 次（首调 + 同 key 重取），事件 `main_action_reconciled` 出现。

## 三、pytest 观测

| 文件 | 结果 | 墙钟 |
|---|---|---|
| `test_f34_hang_guard_logic.py` | 29 passed | 0.83s |
| `test_f34_hang_guard_integration.py` | 8 passed | 9.82s |
| `test_f34_eureka_guard.py` | 23 passed | 39.92s |
| 合计 | **60 passed** | 约 48s |

日志：`pytest_test_f34_hang_guard_logic.log`、`pytest_test_f34_hang_guard_integration.log`、
`pytest_test_f34_eureka_guard.log`、`pytest_all_f34.log`。

## 四、复算命令

```powershell
cd D:\eureka_agent\test_reports\f34\w1\fix_r1
python -X utf8 red_first.py      # 改前：rc=1，3/3 RED
python -X utf8 green_check.py    # 改后：rc=0，3/3 GREEN

cd D:\eureka_agent\modules\模块0_核适配层
python -X utf8 -m pytest test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py test_f34_eureka_guard.py -q
```
