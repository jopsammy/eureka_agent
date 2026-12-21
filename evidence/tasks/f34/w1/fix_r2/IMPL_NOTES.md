# f34 核 id → Cherry 会话 id 映射 · 实现说明（IMPL_NOTES）

- 叶：GL-S5-W1-INFRA / f34
- 变更档：`.trae/documents/20261103_模块0_f34_核id映射.md`（issue_id `模块0-20261103-04`）
- 改前 SHA256（`f34_eureka_guard.py`）：`A2657435A4FFCD3DD4DA9F2A0B4DED7C98AD9AD3CF93270F475C6F2749DDB702`

## 一、映射实现

### 文件：`modules/模块0_核适配层/f34_session_mapping.py`（新增）

| 位置 | 内容 |
|---|---|
| `f34_session_mapping.py:48` | `is_kernel_session_id`（仅接受 `ses_*` 且非空/无空白） |
| `f34_session_mapping.py:59` | `is_cherry_session_id`（仅接受 `session_*`，拒绝核 id） |
| `f34_session_mapping.py:104` | `discover_agents_db_paths`（`EUREKA_AGENTS_DB` + `test_reports/instances/*/userData/Data/agents.db`，有界、按 mtime 倒序） |
| `f34_session_mapping.py:132` | `KernelSessionMapping`（核 id / Cherry id / Cherry 父 id / source / parentRejected） |
| `f34_session_mapping.py:154` | `MappingResolution`（`ok` + `mapping_missing:<reason>` + 候选数 + 明细） |
| `f34_session_mapping.py:176` | `SessionMapper`（只读查询、正/负缓存、失败语义） |

### 数据源

Cherry 登记簿 `agents.db` → `sessions` 表：

```sql
SELECT id, parent_session_id
FROM sessions
WHERE agent_session_id = ?
ORDER BY COALESCE(updated_at, '') DESC
```

- `id` = Cherry 会话 id（`session_*`）
- `agent_session_id` = 核会话 id（`ses_*`）
- `parent_session_id` = Cherry 父会话 id（根会话可为 NULL）

### 只读保证

- `sqlite3.connect("file:<path>?mode=ro", uri=True, timeout=...)`
- `PRAGMA query_only=ON`
- 不创建/不写入/不迁移登记簿；单测以 SHA256 前后相等钉死。

### 失败语义（不猜、不伪造）

| 情形 | 返回 |
|---|---|
| 非 `ses_*` / 空 / 含空白 | `ok=False`，`mapping_missing:invalid_kernel_id` |
| 未配置且未发现候选 | `ok=False`，`mapping_missing:no_source` |
| 可读库中无该 `agent_session_id` | `ok=False`，`mapping_missing:not_found` |
| 同一核 id 命中多个不同 Cherry id | `ok=False`，`mapping_missing:ambiguous` |
| 库不可读 / 无 `sessions` 表 / SQL 失败 | `ok=False`，`mapping_missing:db_error` |
| `parent_session_id` 不是 `session_*` | 父 id 置 `None` + `parentRejected=True`（不猜） |

## 二、守卫接入

### 文件：`modules/模块0_核适配层/f34_eureka_guard.py`

| 位置 | 内容 |
|---|---|
| `:157-163` | `EurekaConfig` 新增 `session_mapping_enabled` / `agents_db_paths` / `agents_db_auto_discover` / `session_mapping_miss_ttl_s` |
| `:751` | `_build_session_mapper`：仅显式配置/显式自动发现时构造；未配置 = 既有行为 |
| `:771` | `_resolve_main_action_targets`：核 `ses_*` → (Cherry 目标 id, Cherry actor id, mapping, resolution) |
| `:800` | `_register_mapping_failure`：`stats.mapping_missing += 1` + 逐会话登记（reason/source/candidates/detail） |
| `:824` | `_mapping_failure_fields`：`mappingMissing` / `mappingReason` / `mappingSource` / `mappingCandidates` |
| `:1263` | `terminate_session`：映射成功 → 主行动接收 Cherry id；映射失败 → 跳过主行动、核直连兜底 |
| `:986` / `:1042` | 父级投影事件携带 `mappingMissing` + `honestPath=mapping_missing` |
| `:693` | `arbitration(terminated).result` 同口径登记映射失败字段 |
| `:1494` | heartbeat 暴露 `sessionMappingEnabled` / `agentsDbPaths` |
| `:1580-1610` | CLI：`--agents-db`（可重复/逗号分隔）、`--agents-db-auto`、`--no-session-mapping` |

### 行为矩阵

| 场景 | 主行动入参 | record | 父级信号 |
|---|---|---|---|
| 映射命中（子） | `sessionId=cherry child`, `actorSessionId=cherry parent` | 主进程可生成 | 结构化投影，可求值 |
| 映射命中（根） | `sessionId=cherry root`, `actorSessionId=cherry root`（无父时回退目标自身） | 主进程可生成 | 根续跑路径 |
| 映射失败 | **不调用主行动** | 无（核直连回执无 record） | `parent_notification_skipped` + `recordAbsent=true` / `parentState=unknown` + `mappingMissing=true`；**零父/根 prompt** |
| 未配置映射源 | 既有：核 id 直传 | 既有语义 | 既有语义（向后兼容） |

## 三、live 前置（GL 排程）

`config_from_args` 默认开启**有界自动发现**（`EUREKA_AGENTS_DB` +
`test_reports/instances/*/userData/Data/agents.db`，唯一命中才接受；跨库不同 Cherry id 判 ambiguous）。
因此既有启动命令无需改参即可生效；需要固定源时显式传：

```powershell
--agents-db D:\eureka_agent\test_reports\instances\dev-<offset>\userData\Data\agents.db
# 或关闭自动发现：--no-agents-db-auto（此时必须给 --agents-db）
# 或完全关闭映射：--no-session-mapping
```

建议显式 `--agents-db`（避免多实例候选扫描）。其余参数与 `w1_live/guard_fix_20261103/guard_case.py` 保持一致；
判据不放宽。预期变化：

- `main_action_attempt.sessionId` / `actorSessionId` 变为 `session_*`；
- `arbitration.result.terminal` / `terminalAttribution` 可求值（record 由 Cherry 生成）；
- 目标渲染层终态帧可投递（T2-5 / T3-4 前置）；
- 映射失败时 `main_action_mapping_missing` + `parent_notification_skipped.mappingMissing` 可机判。

## 四、是否命中闸门

**否**。映射完全在 `modules/模块0_核适配层/**` 内实现，未改 cherry / 核 / public / 契约。
若 live 发现 Cherry `agents.db` 的 `parent_session_id` 并非 Cherry id 或登记簿路径不可达，
则再按任务书返回闸门包（精确路径 + 最小改法 + 备选：由主进程暴露只读查询接口）。

## 五、残余与建议

- 映射负缓存默认 5s（`session_mapping_miss_ttl_s`），防止同一失败在短窗内反复扫描；如需 live 更快感知登记，可显式调小。
- `agents.db` 候选默认最多 32 个（有界）；`--agents-db-auto` 时建议单实例环境使用。
- 本轮未跑 live；T2-4 / T2-5 / T3-4 三值仍为 **未闭合 / 当前不可判定**，待 GL 单窗复验。
