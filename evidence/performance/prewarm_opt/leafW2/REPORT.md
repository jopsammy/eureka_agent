# 叶 W2 报告：bridge `/healthz` 与 prewarm 解耦

> 基线：`.trae/documents/20261204_模块0_prewarm暖机加速.md` 第六章 §6.1 W2 / §6.2 / §6.3 / §6.4 / §6.5 / §6.6（R-4-b 反转，人类 2026-11-26 明确签收）。
> 角色：叶（独立闭合单元）。不声称通道 B / 人类活测通过。

## 一、改了什么

### 1.1 代码（`modules/模块0_核适配层/u0_http_bridge.py`）

仅 `/healthz` prewarm 闸门窄区段（原 8759–8781 注释+try 块）。

**删除**（旧有界等待）：
- `_pw_state = _kernel_cfg.prewarm_state()` / `_pw_status`
- `if _pw_status == "warming" or (_pw_status == "idle" and _BRIDGE_PREWARM_KICKED):`
  - `_pw_wait_ms = min(max(0, int(_kernel_cfg.prewarm_wait_ms())), _HEALTHZ_PREWARM_MAX_MS)`
  - `_kernel_cfg.wait_prewarm_ready(_pw_wait_ms)`

**保留/新增**：只即时读回 `prewarm_healthz_block()`（add-only），异常兜底仍为 200 + error 块。

```python
        # R-4-b 反转（2026-12-04，人类签收；见 prewarm暖机加速 §6.6）：`/healthz` **不再**
        # 同步等待启动预热完成。... 现在只即时读回 `prewarm_healthz_block()`（add-only）——
        # `prewarm_incomplete` 仍可观测，消费方可自行读该块判断预热就绪。...
        try:
            payload["prewarm"] = _kernel_cfg.prewarm_healthz_block()
        except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不使 healthz 变 5xx
            payload["prewarm"] = {
                "status": "error",
                "complete": False,
                "incomplete": True,
                "prewarm_incomplete": True,
                "error": f"{type(exc).__name__}: {exc}"[:200],
            }
```

未动：后台 `_prewarm_shared_client` 线程；健康语义（N1 = 桥自身死活）；其余 healthz 观测块（b7/kernel_backend/kernel_timing/anchorD2/hsg/governance）。

### 1.2 测试（新增 `modules/模块0_核适配层/test_w2_healthz_prewarm_decouple.py`）

5 用例：
1. `test_healthz_does_not_call_wait_for_warming_prewarm` —— warming 时不调用 `wait_prewarm_ready`。
2. `test_healthz_warming_returns_within_immediate_budget` —— 预热在途时 healthz 立即返回（<0.5s）。
3. `test_healthz_prewarm_block_still_exposed_when_warming` —— prewarm 块仍可观测。
4. `test_healthz_complete_prewarm_reports_complete` —— 完成态可读回。
5. `test_healthz_prewarm_exception_keeps_200_and_error_block` —— 异常不 5xx。

## 二、红先证（两跑制）

命令：
```
python -m pytest modules/模块0_核适配层/test_w2_healthz_prewarm_decouple.py -q
```

| 跑 | 证据 | 结果 |
|---|---|---|
| RED（旧实现，未改代码） | `01_red_old_impl.txt` | **2 failed, 3 passed**：wait 被调用 `[1800]`；elapsed `1.500s` |
| GREEN（解耦实现） | `02_green_new_impl.txt` | **5 passed** |

RED 归因：旧闸门在 warming 时 `min(prewarm_wait_ms, _HEALTHZ_PREWARM_MAX_MS)` → 1800ms 有界等待，
与「生产 strict prewarm ≈2250ms > 1800ms，只净增 ≈1.8s 就绪延迟」一致。

## 三、回归（通道 A）

| 命令 | 证据 | 结果 |
|---|---|---|
| pytest `test_f702_yellow_bridge_semantics.py test_u0_blackbox.py test_b7_bridge_integration.py test_f37_bridge_liveness.py` | `03_regression_healthz_subset.txt` | 89 passed, **1 failed（与 W2 无关，见 §五）** |
| 同上 `-k "not test_d2_send_prompt_registers_turn_after_kernel_200"` | `04_regression_healthz_clean.txt` | **89 passed, 1 deselected, RC=0** |

`u0_http_bridge.py` `python -m py_compile` → RC=0。

## 四、消费方核查（是否依赖「等到 complete」）

结论：**无消费方依赖 `/healthz` 等到预热完成**，无需写面外改动。

| 消费方 | 读什么 | 依赖 prewarm? |
|---|---|---|
| `BridgeRuntimeProvider.checkHealth/waitHealth`（`cherry-studio-v1.9/src/main/services/BridgeRuntimeProvider.ts:501-547`） | `status === 200` + body 为对象 + `pid` 数字（可 expectedPid 比对） | 否 |
| `start_dev.py::bridge_health_ok`（1386-1389） | 端口 LISTENING 且 `/healthz` HTTP ok | 否 |
| `EurekaBackendHealthService`（:342/:354） | 任一 `/healthz` 2xx → orange | 否 |
| `EurekaFilesService`（:344） | `/healthz` 可达性 | 否 |
| blackbox executors（registry 端点 `GET :8770/healthz`） | HTTP status | 否 |
| 全仓 `prewarm_incomplete` / `.prewarm` 读点扫描 | 仅 renderer `PrewarmIndicator`（读 runtime manager 状态，非 healthz）与 `index.ts` `flags.prewarm`（配置） | 否 |

## 五、残差与风险

1. **无关失败（预存在，非 W2 引入）**：`test_f37_bridge_liveness.py::test_d2_send_prompt_registers_turn_after_kernel_200`
   报 `_fake_send_prompt() got an unexpected keyword argument 'location'`。根因 = 产品侧 W6-A2
   `location` 透传（`u0_http_bridge.py:7195` `send_prompt(..., location=location)`）与测试替身签名漂移。
   与本改动（`_handle_healthz`）无交集；建议由该测试 owner 修替身签名。未擅自修改（写面外）。
2. **遗留常量未清（写面外，仅登记）**：因窄区段限制，未删除现无读者的
   `_HEALTHZ_PREWARM_MAX_MS`（:4148）、`_BRIDGE_PREWARM_KICKED` / `_mark_prewarm_kicked`（:4154-:4159）
   及其调用（`run_bridge` 内 `_mark_prewarm_kicked()`）。均无副作用，属死代码清理项，
   建议后续以扩写面单批清理（`wait_prewarm_ready` 仍在 adapter 提供，供其他潜在调用方，未删）。
3. **未做 live/通道 B**：本叶只做通道 A。语义反转的就绪收益（−≈1.8s）需由独立验证叶在隔离 offset 盲测。
4. 未重启/未杀共享核 23336 / 共享桥 8770；未做任何 live 实例操作。
