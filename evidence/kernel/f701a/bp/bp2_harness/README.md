# BP-2 harness（离线；不写产品）

> **定位**：BP-2 落地前的**可执行形状闸**。全部离线、只读样本、不启动 dev/核/桥。
> **重要边界**：harness 绿 = **"给定样本形状合规"**；**不等于**"字段不丢 / 兼容不破 / 运行期正确"。

## 文件

| 文件 | 作用 | self-test |
|---|---|---|
| `check_native_state.py` | `/state`（TX schema + 桥面不变量）、`/active`、`/event`、`/message` 形状 | GREEN 4 类 + RED 4 类 |
| `check_compat_parity.py` | compat/native 同一 terminal 事实逐字段同源（event_id/seq/confirmed_at/terminal_id/reason）+ `fencing_token=null` 必须带 reason | GREEN 2（confirmed / fencing-null+reason）+ RED 2（seq 漂移 / 缺 reason） |
| `check_sse_replay.py` | SSE 帧 `id:`/`event:`/`data:`、seq 严格递增与无空洞、`Last-Event-ID` 不重复 | GREEN 1 + RED 3（缺 id / seq 重复回退 41,41 / 真空洞 41,43） |
| `audit_second_truth.py` | AD-3 静态扫描：写核表/第二库/自建 terminal 表/硬编码 confirmed/`busy_sessions` | `--red` 合成样本自检；默认扫两产品文件 |

> **审计扫描范围（重要）**：`audit_second_truth.py` 默认**只扫** `u0_kernel_adapter.py` + `u0_http_bridge.py`（BP 写面边界内两文件）。
> 同一套规则扫**其他模块**会有命中（例如 `modules/模块0_核适配层/f34_hang_guard.py` 含 `"confirmed": True` 字面）——那些**不在 BP 写面**，需由各自 owner 裁定；本脚本**不**宣称全库无第二真相。传 `--file` 可扩大范围。
| `_common.py` | TX 校验器复用、结果 JSON、ASCII 输出、RED/GREEN 收口 | — |
| `samples/` | 离线样本（active / message legacy+native / SSE green+red / compat fencing-null） | — |
| `GATES.md` | G-A..G-E 门（判据 + 命令 + 状态 + 谁解） | — |

## 用法

```powershell
# 单个脚本自检（GREEN + RED）
python test_reports/f701a/bp/bp2_harness/check_native_state.py
python test_reports/f701a/bp/bp2_harness/check_compat_parity.py
python test_reports/f701a/bp/bp2_harness/check_sse_replay.py
python test_reports/f701a/bp/bp2_harness/audit_second_truth.py --red
python test_reports/f701a/bp/bp2_harness/audit_second_truth.py        # 静态扫描

# 正式执行（唯一入口；120/120/30/30）
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f701a/bp/bp2_harness/check_native_state.py ^
  --case-id BP2-HARNESS-NATIVE ^
  --evidence-dir test_reports/f701a/bp/bp2_harness/evidence/BP2-HARNESS-NATIVE ^
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

## 结果文件

每个脚本在**自身目录**写 `<name>_result.json`（UTF-8，含 green/red 错误列表）；stdout 只输出 ASCII 一行摘要（避免 Windows 重定向编码干扰）。

## 已知缺陷/缺口（harness 会报红，属预期）

| 现象 | 归属 |
|---|---|
| SSE 帧缺 `id:` | 当前桥只写 `data:`（`u0_http_bridge.py:4800/4825`）→ BP-4 修 |
| 原生 message 缺 `seq` | B-3（V2 无 message/part 契约） |
| `fencing_token=null` 无 reason | 违反 D-1/V3-D2 |
| 静态审计 hard 命中 >0 | 疑似第二真相 → 停手 |
