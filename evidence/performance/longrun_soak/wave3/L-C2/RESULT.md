# L-C2 RESULT —— Wave 3 叶（F34 / 多实例 / 打包 / 安全）

- 断面：2026-12-05
- 状态：**叶内闭合（不自称全局闭合）**
- 逐项：F34 **PASS（1 已修）** / 多实例 **PASS** / packaged **PASS（1 高危缺口给方案）** / 安全 **PASS**

## 交付物清单（`test_reports/longrun_soak/wave3/L-C2/`）

| 文件 | 内容 |
|---|---|
| `AUDIT.md` | 逐项 file:line / 判定 / 证据 / 修复 / 残差 |
| `security.md` | 安全风险清单（脱敏） |
| `RED.log` | 缺陷 RED（改前：25 行 not_found 审计 → 断言失败） |
| `GREEN.log` | 缺陷 GREEN（改后：1 passed） |
| `pytest.log` | 回归 110 passed / 1 skipped |
| `isolation_probe.log` | 多实例隔离探针 PASS（44 disjoint keys） |
| `probe_isolation.py` | 隔离探针可复算脚本（纯函数，无栈无写） |
| `orig/time_wall_grant.py.orig` | 修复前文件备份（回退用） |
| `cleanup.json` | 资源/共享栈/孤儿/secret 自检 |

变更档：`.trae/documents/20261205_模块0_时间墙豁免审计防无界增长.md`

## 逐项判定表

| # | 覆盖项 | 判定 | 关键 file:line | 修复 | RED→GREEN | 残差 |
|---|---|---|---|---|---|---|
| 1 | F34 guard/time wall 超长会话 | **PASS（1 已修）** | `time_wall_grant.py:320`；`f34_hang_guard.py:176,1891-1904`；`builtin_tools.py:1536,1776` | not_found 审计无界增长 → 不落审计 | ✅ RED 25 行失败 → GREEN 1 passed；回归 110 passed | 墙钟漂移（H35，设计级给方案）；JSONL 无轮转（低危） |
| 2 | 多实例 B7/HSG/CUI/DB | **PASS** | `guardian_config.py:500-593`；`b7_shared_guard.py`；`b7_protocol` | 无需修 | 探针 PASS；B7 套件 31 passed | 共享模式多开=单共享栈（预期语义） |
| 3 | packaged vs dev 静态 | **PASS（1 高危缺口）** | `before-pack.js:172-183`；`u0_http_bridge.py:11165-11166`；`runtimePaths.ts` | 给方案（打包 defer，非本叶就地修域） | 静态 | 模块5 未随包（桥启动崩）；f34 默认证据在安装目录；安装侧模板拷贝 defer；win-only |
| 4 | 安全只读审计 | **PASS** | `EurekaLocalModelService.ts:189`；`event/gateway.py:206-211`；`u0_provider_catalog.py:162-177` | 无需修 | 只读 | llama-server 无 auth 但回环+临时端口（低危） |

## 改动文件（仅 2 个 + 变更档 + 证据）

- 修：`modules/模块0_核适配层/time_wall_grant.py`（`consume_grant` not_found 分支不再落审计）
- 测：`modules/模块0_核适配层/test_time_wall_grant.py`（新增 `test_not_found_miss_not_audited`，RED→GREEN）
- 档：`.trae/documents/20261205_模块0_时间墙豁免审计防无界增长.md`
- 证据：本目录全部文件

## 测试

- `pytest.log`：`test_time_wall_grant.py test_u0_governance_exemption.py test_f34_hang_guard_logic.py test_f34_eureka_guard.py test_f34_subagent_limits_timeouts.py test_f34_stream_ready_semantics.py` → **110 passed, 1 skipped**。
- B7：`test_b7_lock_contention.py test_b7_worker.py` → **31 passed**。

## 共享栈 / 资源 / secret

- 共享栈 **零触碰**：23336=37500 / 8770=27576 / 8779=39180（前后一致）。
- 共享运行期 DB **零写入**（单测 temp dir）。
- avail 8756→8974MB（>6144）；无常驻 spawn；探针端口全无监听；无孤儿。
- **未打印任何 secret 明文**。

## 未闭合 / 交上层

1. **打包缺口（高危，给方案）**：`模块5_独立评测调度` 未入 `RUNTIME_MODULES`，但 `u0_http_bridge.py:11166` 裸导入 → 打包桥启动 `ModuleNotFoundError`。修复 = 加一行 `'模块5_独立评测调度'`（或 try+降级）；属打包批 / F44-E、cherry 受控写面，需人类/打包批确认。
2. **F34 墙钟漂移（H35，设计级）**：给「时钟跳变检测 + seeded/activity 平移」方案，涉跨重启语义，需 s0601/人类裁决。
3. **f34 JSONL / log 无轮转（低危）**：建议接 `u0_log_rotation`。
4. **打包 f34 证据默认路径在安装目录**：共享/打包启动须注入 `f34_paths` 到可写目录（full 隔离已正确）。
