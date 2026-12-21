# F701 wiring fix · R13.5 A0-wiring 收口

> 目标：只做接线与可观测性，不跑 R13.5 性能臂、不做 N++ 优化。修好后只重跑 A0-wiring + 最小 smoke。
> 结论：**A0-wiring = PASS（pre WIRING_FAIL → post PASS）**；端到端 turn 未跑通（模型 provider/凭据），属能力面残余。

## 1. 架构（独立实例，不碰共享面）

```
cherry dev-51 (EUREKA_BRIDGE_PORT=8771, EUREKA_KERNEL_BACKEND=prokaryon, base=23336)
  → U0 bridge 8771 (独立实例；strict；backend=prokaryon；default_model)
    → F701 prokaryon 23336 (server.py；inline gateway + 1 shard)
  旧核 4096 仍在运行，但不承载本路径会话（新会话在 4096=404）
  共享桥 8770 / 人类 Cherry 23333 未触
```

## 2. 九项逐项

| # | 项 | 结果 | 证据 |
|---|---|---|---|
| 1 | prokaryon 启动/接入 | **PASS** | 23336 pid 18760，`/api/health` 200，ready/shard 活 |
| 2 | `/api/health` 兼容别名（`/healthz` 不变） | **PASS** | `http_api.py`；两路径 200 |
| 3 | 显式 backend/flag 读回 | **PASS** | bridge `/healthz.kernel_backend` = backend=prokaryon / base=23336 / source=explicit / strict=true / default_model=deepseek:deepseek-flash |
| 4 | lease/guardian 选择（不回落 4096） | **PASS** | U0 strict 分支零触 lease/canonical（代码）；cherry `ensureReady` backend 门 skip（dev log：「skip opencode kernel spawn/attach/health probe」） |
| 5 | U0/cherry-main 路由 | **PASS** | cherry 新会话 `ses_rk3xndlgekdwnyeiw4z2n5xf` 在 23336=200、4096=404；dev log `kernelSessionId` + `bridge=8771` |
| 6 | 两点 reply 路由（fail-closed） | **PASS** | permission/question 均 501 `EUREKA_CAPABILITY_MISSING`；独立叶验证状态未变 |
| 7 | compat 字段/会话映射 | **PASS（附边界）** | event envelope / session.id / status / model 双形状 / message 对象→数组投影；proposed schemas 只读；message part 投影有最小集边界 |
| 8 | A_main_kernel 与 F34 A_main 分开 | **PASS（n=1）** | bridge `kernel_timing.metric=A_main_kernel`，count=1，字段 t_interrupt_request/ack/idle、confirm_source=status_poll；未混 F34 A_main |
| 9 | 证据 audit FAIL→PASS / 无进程不 PASS / 清理 | **PASS** | `wiring_audit.json`=WIRING_FAIL → `wiring_audit_post.json`=PASS（五条）；cleanup PASS（23336/8771/dev 口 FREE；4096/8770/23333 不变） |

## 3. 改动文件（三位叶 + lead）

- P1：`modules/模块i_EurekaProkaryon/session/http_api.py`（`/api/health`、opencode 别名、reply 501、model 输入双形状）+ `test_compat_opencode.py`
- P2：`modules/模块0_核适配层/u0_kernel_adapter.py`（strict backend、A_main_kernel、message 投影、默认模型注入）、`u0_http_bridge.py`（healthz add-only）、`u0_bridge_standalone.py`、测试
- P3：`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（prokaryon backend 门：不 spawn/attach/探测 4096）+ 测试
- lead：`r13_5/wiring_fix/**`（smoke、cherry path probe、pre/post audit、cleanup、本报告）

## 4. 验证

- F40（唯一入口）：`smoke_bridge` PASS（exit 0，0.55s）；`cherry_path` PASS（exit 0，10.5s / 14.2s）。
- 红先证：P1/P2/P3 各自 RED→GREEN（见各叶报告）；lead 侧 pre audit `WIRING_FAIL` → post `PASS`；检查器合成 fixture 能红能绿（非恒真）。
- 独立复核叶（`ses_e2d9de8cbffeovkISrW1iZUUTh`）：`WIRING_PASS_CONFIRMED`（会话/核 base 路径），并点名两项残余（见 §5）。

## 5. 残余（必须随 PASS 一起读）

1. **端到端 turn 未跑通**：cherry 报 `Eureka model provider not found { providerId:'Cherry-deepseek' }`；smoke 用 dummy 模型 base（`127.0.0.1:9`）避免外呼。**A0-wiring 只证接线，不证能力。**
2. **sidecar `kernelBaseUrl` 仍为 4096**（`test_reports/instances/dev-51/logs/bridge_instance.json`，guardian 写；无消费方寻址，属第二证据源陷阱）。
3. **A_main_kernel n=1**：代码级逐次实算 + 核侧 `accepted_at_ms` 差 1ms 交叉锚；无多样本统计。
4. **compat 边界**：prokaryon 无 `step-finish` part（消费方走 idle+assistant 回退）；message 摘要字段未使用。
5. **旧核 4096 仍运行**（其他支线/共享面）；本路径不承载其会话。未重启共享核/桥。

## 6. 结论

**A0-wiring = PASS**；可以解除 wiring 门进入 R13.5 性能臂设计；但 R13.5 结论仍由 GN-004/人类复核，且不得把本 PASS 外推为「F701 能力达标」或「f34 闭合」。
