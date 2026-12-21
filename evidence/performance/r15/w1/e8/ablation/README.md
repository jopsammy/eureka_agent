# 消融证据（变因对照，popper-sword 手法 7）

目的：证明 RED 用的是**与 GREEN 完全同一份 fixture**，且 RED 的红来自「terminal 分支不存在」这一单一变因。

## 时间线（UTC，2026-11-18）

| 时间 | 动作 | 结果 |
|---|---|---|
| 04:23:02 | 首次 adapter 调用（`--whole-timeout-s 300`，无 overrun 审批） | `BLOCKED(approval_required)`，未 spawn（exit 2） |
| 04:23:04 | RED run1（断言消息含中文 → 证据 GBK 乱码） | FAIL，3 failures（`f40/red/_run1_gbk_messages/`） |
| 04:23:31 | RED run2（断言消息改 ASCII） | FAIL，3 failures（`f40/red/_run2_before_fixture_fix/`） |
| 04:23:45 | GREEN run1 | 1 failure：`only_frame_terminal` fixture 缺 `data.sessionID`（D-T3 fixture 缺陷，非产品/判据缺陷）→ `f40/green/_run1_fixture_defect/` |
| — | 修 fixture：`ONLY_FRAME_TERMINAL` 增 `"data": {"sessionID": SID}` | — |
| 04:24:05 | **消融 RED**：临时关闭 `sse_frame_decision` 的 `"terminal"` 分支（`return None`），fixture = 最终版 | FAIL，3 failures（`f40/red/RED-sidecar-whitelist/`） |
| 04:24:08 | 恢复分支；`SHA256(trace_sidecar.py)` 与消融前备份**逐字一致** | `708C3FDAFDC19A1EE01BAEC67F7D19A3D0BCF949DC90254AD7402B9E143C52B8` == 备份同值 |
| 04:24:11 | GREEN run2（恢复后） | PASS 5/5 |
| 04:24:39 | 仅修一行 docstring（补 `"terminal"` 说明）后 GREEN | PASS 5/5，sidecar 终态 SHA256 `3B0AC66D82AD3FDD37CFA0C2DE26E938AA0403CA585DD09047493DFB90DCDFF6` |
| 04:25:43 | 删除未使用的 `_sse_rows` 辅助函数后 **GREEN 终版** | PASS 5/5，`test_r15_sidecar_whitelist.py` 终态 SHA256 `1D2C4A36C6ABAD7A50E22660253CBC962A667AAE76E6A2314320EDA5669CDD76` |

## 文件

| 文件 | 说明 |
|---|---|
| `trace_sidecar.before_ablation.py` | 消融前（= 恢复后）版本，SHA256 `708C3FDA…52B8` |
| `trace_sidecar.final.py` | 终态版本，SHA256 `3B0AC66D…DFF6` |
| `test_r15_sidecar_whitelist.final.py` | 终态单测，SHA256 `1D2C4A36…CDD76` |

> 消融改动**未留在**被测文件里：`f40/green/GREEN-sidecar-whitelist/` 的 PASS 即对终态文件跑的。
