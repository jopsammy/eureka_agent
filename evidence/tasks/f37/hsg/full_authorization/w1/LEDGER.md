# W1 任务台账（GL-DATA）

> 规则：每个 `task_id` 由拉起方（本 lead）从 task 工具结果**逐字**捕获并回填；未看到 → `待回填`；禁止编造。
> G0 召回块：每个子委派 prompt 均逐字包含 `G0-zero-mask-meta-discipline-ritual`。

| 节点 | 角色 | subagent_type | 写面（文件隔离） | 预期产物 | actual_agent_id | 状态 | 第二落点 |
|---|---|---|---|---|---|---|---|
| GL-DATA | 中层 lead | —（本会话） | 仅 `w1/**` | 组级契约 / 集成 / REPORT | — | 进行中 | `w1/GROUP_CONTRACT.md` |
| L1 · D2 pairing | 叶 | general | `u0_anchor_d2.py` + 测试 | 事件配对 / ChangeRecord / flag / counters | `ses_e0e5f7ee3ffebaE2vdCRz2OtsO` | 已完成（绿+红 PASS） | `w1/evidence/l1/` |
| L2 · adapter identity/error | 叶 | general | `u0_kernel_adapter.py` + 测试 | 501 透传 / 身份探测 | `ses_e0e5f5b85ffezeh236NUMYnZZz` | 已完成（绿+红 PASS） | `w1/evidence/l2/` |
| L3 · bridge composition | 叶 | general | `u0_http_bridge.py`,`u0_anchor_index.py`,`u0_injection_formatter.py` + 测试 | index/formatter/leaf 装配 | `ses_e0e4f3eaeffeG8hE0bR4MTAhjb` | 已完成（绿+红 PASS） | `w1/evidence/l3/` |
| L4 · leaf + CUI | 叶 | general | `u0_hsg_signal.py`, `模块13/signal_api/**`, `模块14/cui/**` + 测试 | leaf provider / CUI provider | `ses_e0e4f0939ffeyfUsT6unk3EMGR` | 已完成（绿+红 PASS） | `w1/evidence/l4/` |
| 集成验证（首轮 7 案） | 组级 lead | —（本会话） | `w1/test_w1_integration.py` | L1×L2×L3×L4 全链 | — | 绿+红 PASS | `w1/evidence/integration/` |
| 回归（首轮） | 组级 lead | —（本会话） | `w1/run_regression.py` | 既有 63 案回归 | — | PASS（1 案环境阻塞已留证） | `w1/evidence/regression/` |
| **L5 · D2 收口（public/默认开/pending/relations）** | 叶 | general | `u0_anchor_d2.py` + 测试 | public 默认 schema / flag 默认开 / ack·TTL·总开关 / relations | `ses_e0e04db8cffebCrtwlZpGI91CY` | 已完成（绿+红 PASS） | `w1/evidence/l5/`、`w1/evidence/closeout/l5_*` |
| **L6 · bridge 收口（snapshot/pending/segment）** | 叶 | general | `u0_http_bridge.py` + `test_f37_w1_snapshot.py` | snapshot / pending 只读面 / degraded 503 | `ses_e0e048e6bffeS3cutrNTnuTf62` | 已完成（绿+红 PASS） | `w1/evidence/l6/`、`w1/evidence/closeout/l6_*` |
| **L7 · CUI 总开关/blocking** | 叶 | general | `cui/closure_provider.py` + 测试 | blocking rows / 总开关 / status | `ses_e0df8acf3ffeWNSGateWjA1qGG` | 已完成（绿+红 PASS） | `w1/evidence/l7/`、`w1/evidence/closeout/l7_*` |
| **集成验证（收口 11 案）** | 组级 lead | —（本会话） | `w1/test_w1_integration.py` | default-on / public schema / ack / 总开关 / snapshot+relations | — | 绿+红 PASS（`20261119T042637Z_29484` / `…42640Z_11256`） | `w1/evidence/integration/` |
| **public landed oracle** | 组级 lead | —（本会话） | `geass_landing/landed_contract_test.py` | public v2/relations/1.1.0 | — | 60/60 + red 60/60（`…42651Z_24744` / `…42652Z_8516`） | `w1/evidence/closeout/geass_*` |
| **回归（收口）** | 组级 lead | —（本会话） | `w1/run_regression.py` | 既有 63 案回归 | — | PASS（`…42733Z_35340`） | `w1/evidence/closeout/regression/` |

## task_id 登记

```
L1  ses_e0e5f7ee3ffebaE2vdCRz2OtsO
L2  ses_e0e5f5b85ffezeh236NUMYnZZz
L3  ses_e0e4f3eaeffeG8hE0bR4MTAhjb
L4  ses_e0e4f0939ffeyfUsT6unk3EMGR
L5  ses_e0e04db8cffebCrtwlZpGI91CY
L6  ses_e0e048e6bffeS3cutrNTnuTf62
L7  ses_e0df8acf3ffeWNSGateWjA1qGG
```

## 收口补记（2026-11-19 晚）

- 契约 gate 已解除：public `change_record` 1.1.0 + `anchor_header_v2` + `anchor_relations`（Geass 落盘，v1 冻结）。
- 组级集成脚本扩展为 11 案（default-on / public schema path / pending ack / 总开关 / snapshot relations）；`relation_rows` 模块级包装由 lead 集成补齐并登记于此。
- 运行期**未加载**：需主线程受控重启（bridge；CUI 需 CLI 重启）后方可复核 → 见 `REPORT.md §5`。


