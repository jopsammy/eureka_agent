# BP7D-MODEL · BP-8 7d 原生消息 `model` 补源（叶证据报告）

> 叶：`BP7D-MODEL`（F701-a W16）。日期：2026-11-16。角色：叶，**未自闭合**。
> 变更档：`.trae/documents/20261116_模块0_BP8_7d_model补源.md`。
> 写面：`u0_http_bridge.py`（仅 `_bp2_compat_messages_with_seq`）+ 对应 bridge 测试 + 本证据目录。

## 〇、契约与缺口

- 7d：旧消费者 Cherry 读兼容数组 `record.model.id`（`EurekaAgentService.ts:2542-2549`）。
- 原生 source：readmodel `query.py:212,223`（`data` 列）→ `projector.py:1119`（`data.model`，assistant 为 str）→ `test_readmodel.py:796`。
- 缺口：`_bp2_compat_messages_with_seq`（`u0_http_bridge.py:3300+`）投影后未搬运 `data.model` → 兼容条目无 `model`。

## 一、实现

`modules/模块0_核适配层/u0_http_bridge.py:3333-3344`（additive）：

- `str`（非空）→ `{"id": model}`；
- `dict` → 原样；
- 缺失 / 空串 / 非 `str|dict` → 不写（不伪造、不猜 provider）；
- 只读 `raw["data"]["model"]`，不读顶层 `model`。

## 二、红先证（两跑制）

| 项 | 值 |
|---|---|
| RED run_id | `20261116T155453Z_14556` |
| RED status | `FAIL`（case 3.632s；exit 1） |
| RED 缺陷栈 | `AssertionError: {'id': 'deepseek-flash'} != None`（`test_u0_bridge_compat_reconcile.py:727`；dict 用例 `:755` 同型） |
| RED 状态快照 | pre-fix 条目键集 `[content,id,role,seq,time,type]`，无 `model` |
| 归因论证 | 缺口在 `_bp2_compat_messages_with_seq` 投影后段（`:3330-3344`）；同 fixture 的 legacy / 四键用例 PASS，排除测试自身写坏 |
| GREEN run_id | `20261116T155508Z_18872`（compat 套件）/ `20261116T155641Z_5840`（5 case 合并回归） |
| GREEN 计数 | compat `green=25` / `red=18`；`red_non_tautological=true`（新增 4 条红非恒真均 AssertionError） |

## 三、回归（F40 唯一入口）

| case | 结果 | wall |
|---|---|---|
| BP7D-COMPAT-RECONCILE | PASS | 3.651s |
| BP7D-BP2-ROUTES-REG | PASS | 4.128s |
| BP7D-BP3-PROJECTION-REG | PASS | 4.160s |
| BP7D-BRIDGE-REGRESSION | PASS | 34.001s |
| BP7D-ROUTES-PROBE | PASS | 0.536s |

- 路由计数实测：`_ROUTES=42` / `_BP2_NATIVE_ROUTES=2`（`probe_routes.json`）。
- 墙：case 120s / whole 300s / step 30s / stall 30s；whole=300 带 `--approved-overrun --approval-ref BP7D-W16-20261116-whole300`。

## 四、指纹

| 文件 | 改前 | 改后 |
|---|---|---|
| `u0_http_bridge.py` | 362086 B / `DDEA35E4…F141F` | 362888 B / `5EDF4381D67AF8EB877D162D0AB26DF37DA2C5FCBF309E9A5646474ABF0BEEDA` |
| `u0_kernel_adapter.py`（只读） | 190132 B / `3515F59F…DCD3C` | 未改 |

## 五、器械自检 / 测试缺陷登记

- fake 核请求记录：`/session/{sid}/message`（after_seq=-1, limit=200）真实发生；`/session/status`、`/event`、`/session/{sid}/state` 均见（`bp78_assertions.json.instrument_self_check` 全 true）。
- 静态扫描目标确为桥文件（`scan_target_has_message_cache=true`）。
- 测试缺陷（`D-T2` 器械）：`run_reg_01` 的 `BP7D-ROUTES-PROBE` 首跑 FAIL 因 probe `sys.path` 未含 `modules/`（ModuleNotFoundError），修 probe 后在 `run_reg_02` / `run_reg_03` PASS；该 FAIL 为器械缺陷，**不判产品红**。

## 六、残余 / 未自闭合

- 未跑 live；真实核消息 `model` 端到端（provider 语义、真实 Cherry 渲染 `record.model.id`）→ INT / 通道 B。
- BP 子支线 / BP-8 整体 / F701-a = **未闭合**；本报告不构成自闭合。
