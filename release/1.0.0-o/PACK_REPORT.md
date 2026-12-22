# Eureka Agent 1.0.0-o 打包报告（PACK_REPORT）

- **日期**：2026-12-22
- **版本**：`1.0.0-o`
- **版本变更**：`cherry-studio-v1.9/package.json` 的 `version` 由 `1.0.0-n` 改为 `1.0.0-o`（仅此字段；本叶未改业务源码逻辑）
- **旧 dist 归档**：原 `cherry-studio-v1.9/dist`（`1.0.0-n` 构建，2,449 files / 3,228,499,116 bytes，setup `806,608,458 bytes` / sha256 `066d5ee2db8c2489d3eee7703a22077bee480c2416ca9f52aa5bb1bda6f72f1f`）已整目录移动至 `D:\eureka_agent_archive_20261222\external\cherry-artifacts\dist-1.0.0-n-20261222\`；源路径已不存在，归档 setup 保留且 sha256 一致。

## 实机反馈三项与根因

1. **anya 防呆健康面不可直接观测**：桥 `/healthz` 只有内部函数 `anyforger_provider_status()`，未注入 HTTP 读面，版本/阈值版本不可见；核 `/healthz` 无独立 anya 读面，且 `comm.transport_health=abnormal/no_transport_sample`（核本地 comm registry 无旁路采样）被误读为 anya/模块17 不可用。
2. **HSG 持久锚点索引跨线程 SQLite 异常**：`ShardedIndex` 的 SQLite 连接在 `__init__` 线程创建（未 `check_same_thread=False`）且无实例锁；桥 HTTP handler 线程（snapshot/segment）与治理消费线程（`_PersistentD2Index.upsert/delete`）共用后端，触发 `SQLite objects created in a thread can only be used in that same thread`；`_PersistentD2Index` 本地镜像亦无锁。
3. **CUI F1 心跳健康口径矛盾**：`ProcessLearner._last_hb_at` 只在 `_ensure_alive()`/`_spawn()` 刷新，空闲但持续心跳的活进程 `staleness_s` 随墙钟虚假增长；`health()` 与 `is_stale()` 各自调用 `proc.is_alive()`，进程状态翻转时产生 `alive=true` 且 `stale=true`。

## 修复摘要

### 1. anya 健康面可观测补全（add-only，fail-soft）

- 桥 `u0_http_bridge.py`：新增 `_anyaforger_public_metadata()`（动态只读 `anyaforger_public.__version__` / `DEFAULT_THRESHOLD_VERSION`）；`anyforger_provider_status()` 保留既有 `provider_ready/source/import_error` 键并补充 `version/threshold_version/available`；`_handle_healthz_impl` 注入 `payload["anyforger"]`，异常降级为结构化不可用块且不改变 `/healthz` 200 与既有字段。
- 核 `session/config.py`：新增 `anyaforger_status(config=None)` 只读公开入口（`public_api_loaded/provider_ready/version/threshold_version/threshold_source/import_error`）；`threshold_version` 取 config 单源，`threshold_source` 取 `ExecConfig`（env 覆盖可见）；不 import 私有 `state_envelope`。
- 核 `session/http_api.py`：新增 `COMM_TRANSPORT_HEALTH_SCOPE` 与 `_apply_comm_block` add-only 注入 `comm.transport_health_scope`（说明 `bridge_to_kernel` 传输旁路由桥进程采样、核 comm registry 为进程本地，不改变 `comm.transport_health` 既有值）；新增 `_apply_anyforger_block` 在 `/healthz` 注入 `body["anyforger"]`，异常 fail-soft 不使 `/healthz` 5xx。

### 2. HSG 持久锚点索引跨线程修复

- `u0_anchor_index.py`：`ShardedIndex.__init__` 最早处创建实例级 `threading.RLock()`；`_connect()` 增加 `check_same_thread=False`；新增可重入 `_serialized` 装饰器覆盖全部公共读写方法（内部调用如 `rows -> range_query` 依赖 RLock 重入）；WP-07 文件锁、`BEGIN IMMEDIATE`、CAS `row_version`、schema 校验与结果语义保持不变。
- `u0_http_bridge.py`：`_PersistentD2Index` 增加实例级 `threading.RLock()` 与 `_d2_index_locked` 装饰器覆盖全部公共方法；构造期预载 `backend.rows()` 同样在锁内；backend 调用与本地镜像更新整体串行。

### 3. CUI F1 心跳健康口径修复

- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py`：新增 `_refresh_heartbeat()`（无重启/无 IO 副作用，仅活进程且共享心跳推进时刷新 `_last_hb`/`_last_hb_at`）与 `_is_stale_snapshot(alive, published, now=None)` 单一判据；`health()` 先刷新心跳并以同一次 `alive` 快照计算 `alive`/`stale`/`staleness_s`，add-only 新增 `heartbeat_age_s`；`is_stale()` 复用同一判据，`is_ready()`/`_ensure_alive()`/`_ensure_readable()` 契约不变。

### 4. 1.0.0-n 基座保留

- `1.0.0-n` 幽灵会话根治（root kernel mirror 门禁、ghost tombstone/隐藏/拒绝、fork 字段全链路、桥默认名 `未命名` 与 `agent_id` 统一空）与 `1.0.0-m` 会话/工作仓/404/空态 shell 修复继续随包保留。

## 独立复核结论（按记录实写）

记录来源：`archive/epoch-1-trae/documents/20261222_模块0_anya健康面可观测补全.md`、`20261222_模块0_HSG索引跨线程修复.md`、`20261222_模块14_CUI_F1心跳健康口径修复.md`、`20261222_模块0_幽灵会话根治.md`。

- 可打包 `o`：三项修复源码、测试与变更档齐备并进入 staged runtime。
- HSG：`test_anchor_index_thread_safety.py` **3 passed**；`test_f37_w1_snapshot.py --mode green` **12 passed**（`VERDICT GREEN_OK`）；`test_f37_w1_bridge_composition.py` **17 passed**（`VERDICT GREEN_OK`）。
- CUI F1：B4 相关套件累计 **34 passed**（心跳健康 4 + w81 11 + w85 8 + w99 4 + w92 7）。
- anya 健康面：桥侧 `40 passed` + 另跑 `47 passed`；核侧 `37 passed` + 合跑 `58 passed`。
- 本叶未重新执行上述测试，以上数字引用实现/主线程复核记录，不冒充本叶独立测试结果。

## Preflight（`node.exe scripts/packaging-preflight.js`，cwd `cherry-studio-v1.9`）

- 执行方式：Python subprocess（`creationflags=0x08000000`，timeout 600s）
- 结果：`rc=0`，耗时 `2.28s`
- 汇总：**PASS=329 WARN=3 FAIL=0**（与预期一致，无新告警）
- WARN（均为过滤断言源不存在提示，非阻断）：
  - `modules/模块0_核适配层/data/cui/ROOT`
  - `modules/模块14_崔判官系统/cui/native/target/release/deps`
  - `modules/模块17_anyaforger-system/.pytest_cache/v/cache/lastfailed`
- 完整日志：`release/1.0.0-o/preflight.log`（32,151 bytes）

## 打包

- 方式：`python run_pnpm.py pack:win:x64`（仓库根；标准路径一次成功，未使用 `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 降级，未重试）
- 返回码：`PACK_RC=0`（日志含 `EXIT_CODE = 0`）
- 耗时：`313.67s`
- 日志：`release/1.0.0-o/pack.log`（14,391 bytes；无 7za / timeout 失败记录）

## 产物验证

- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-o-x64-setup.exe`
- 大小：`806,609,840 bytes`
- mtime：`2026-12-22T18:08:26.8916773+08:00`
- sha256：`6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`
- VersionInfo：`FileVersion=1.0.0-o`、`ProductVersion=1.0.0-o`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`
- `dist` 顶层：`Eureka-Agent-1.0.0-o-x64-setup.exe`、`builder-debug.yml`（18,013 bytes）、`win-unpacked`；共 2,447 files / 3,228,444,220 bytes
- `win-unpacked/Eureka Agent.exe`：FileVersion `1.0.0-o`、ProductVersion `1.0.0.0`、大小 `222,939,136 bytes`
- 旧归档校验：`dist-1.0.0-n-20261222/Eureka-Agent-1.0.0-n-x64-setup.exe` 保留，sha256 `066d5ee2db8c2489d3eee7703a22077bee480c2416ca9f52aa5bb1bda6f72f1f`

## out / staged runtime / app.asar 核对

- `cherry-studio-v1.9/out/main/index.js`：`27,410,592 bytes`，mtime `2026-12-22T18:03:21+08:00`，sha256 `dd1ae44162ccc51726ba837f2e22e64024535e091d4161363829860a258811dc`
  - 命中 `1.0.0-n` 轮幽灵会话根治标记：`healGhostMirrorSessionsOnce`(2)、`isForkSessionTitle`(5)、`isForkMirrorSignal`(3)、`isForkConfigurationSignal`(5)、`excludeGhostRootMirrorSql`(2)、`chooseDuplicateKeeperId`(2)、`convergeLocalSessionIdToKeeper`(6)
  - 本次新标记为 Python runtime 源码（`anyforger`/`_d2_index_locked`/`_serialized` 的锁实现不在 JS main bundle；`out/main/index.js` 中 `_serialized` 仅命中无关的 `_serialized_start_time`）；`out/` 扫描无字面 `1.0.0-n` / `1.0.0-o`（版本字符串在 package.json / app.asar）
- `cherry-studio-v1.9/out/renderer/assets/AgentChat-BANIrL_4.js`：`308,023 bytes`，sha256 `8ea9558a7c05a924e1fc78db44412f819012d31075b2af046ff591125a0f9986`，命中 `agent-chat-empty-session`(1)
- **staged 与 dist `resources/runtime/manifest.json`** 同 sha256 `4a01de1ffe7b64a288897bc120973f3cfb43175864f87108f7fb3e04780db825`，`generatedAt=2026-12-22T10:03:48.016Z`（本地 18:03:48，before-pack 刷新）：`bridge_guardian=1.0.0-o`、`templates=1.0.0-o`、`modules=1.0.0-o`、`public=1.0.0-o`；`modulesMirror` 20 模块 / 920 文件 / 31,362,393 bytes
- **staged runtime 关键文件**（`dist/win-unpacked/resources/runtime/modules/...`）：
  - `模块0_核适配层/u0_http_bridge.py`（711,439 bytes）：`"anyforger"`(2)、`payload["anyforger"]`(2)、`_d2_index_locked`(9)、`def _anyaforger_public_metadata`(1)、`provider_ready`(4)、`threshold_version`(19)
  - `模块0_核适配层/u0_anchor_index.py`（81,857 bytes）：`def _serialized`(1)、`check_same_thread=False`(2)、`self._lock = threading.RLock()`(1)
  - `模块i_EurekaProkaryon/session/config.py`（26,567 bytes）：`def anyaforger_status`(1)、`threshold_source`(11)、`THRESHOLD_SOURCE_MODULE17`(4)
  - `模块i_EurekaProkaryon/session/http_api.py`（140,887 bytes）：`transport_health_scope`(2)、`COMM_TRANSPORT_HEALTH_SCOPE`(2)、`_apply_anyforger_block`(2)、`anyaforger_status`(2)
  - `模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py`（23,333 bytes）：`def _refresh_heartbeat`(1)、`def _is_stale_snapshot`(1)、`heartbeat_age_s`(1)
- `dist/win-unpacked/resources/app.asar`：`224,278,663 bytes`，sha256 `43300f7530ebefc8e0dde9811102c6950edc58fd51778fe7427795bc42d256c1`
  - 命中 `1.0.0-o`(1)；`1.0.0-n` 字面(0，因包版本已升为 `1.0.0-o`)；`1.0.0-n` 轮根治标记 `healGhostMirrorSessionsOnce`(2)、`isForkSessionTitle`(5)、`excludeGhostRootMirrorSql`(2)、`chooseDuplicateKeeperId`(2)、`isGhostRootMirrorLocalRow`(5)、`agent-chat-empty-session`(1)

## 包内 Python 运行验证（只读，不改包）

- 解释器：`dist/win-unpacked/resources/runtime/python/python.exe`（Python `3.13.5`），sys.path 指向包内 `resources/runtime/modules/模块17_anyaforger-system`
- 实际输出：
  - `anyaforger_public.__version__` = `1.0.0`
  - `DEFAULT_THRESHOLD_VERSION` = `anyaforger-thresholds/1`
  - `create_provider({}).map_transport_health({"bridge_to_kernel":"normal"})` = `{'channel_id': 'bridge_to_kernel', 'state': 'normal', 'reason': None, 'channels': {'bridge_to_kernel': 'normal'}}`
  - `get_thresholds()` 键数 = `9`（dict）

## 仓库状态 / 边界

- `cherry-studio-v1.9/dist/`、`out/`、`resources/runtime/` 均为 ignored，无构建产物跟踪；未 commit / push。
- `git status --short` 包含：本次三项修复源码/测试（`u0_http_bridge.py`、`u0_anchor_index.py`、`test_u0_module17_wiring.py`、`test_anchor_index_thread_safety.py`、核 `session/config.py`、`session/http_api.py`、`session/test_mod17_r1_wiring.py`、模块14 `process_learner.py`、`tests/test_f38b_b4_heartbeat_health.py`）、`cherry-studio-v1.9/package.json`、变更档 `archive/epoch-1-trae/documents/20261222_模块0_版本号1.0.0-o.md`（及同轮三份修复档）、`release/1.0.0-o/`；无构建产物/密钥。
- **`test_reports/` 核对**：仅 `.gitkeep`（tracked、未修改）与既有 ignored `instances/`；`git status --short -- test_reports` 为空，本次打包未新增/修改 `test_reports/` 文件。
- 无关脏改动保留未动：`.eureka/config/mode_switch.jsonl`、`modules/模块i_EurekaProkaryon/contracts/provider_contract.json`、`.eureka/documents/20261222_模块0_修复本机opencode启动与桌面批处理.md`、`evidence/README.md`、`evidence/_preserved_raw_20261222/`（另有 `README.md`、`archive/README.md`、`理论基础/` 等既有工作区改动未触碰）；未触碰 `public/` 与 `.eureka/` 源，未杀/重启 dev / 核 / 桥。
- 密钥扫描：`release/1.0.0-o/preflight.log` 与 `pack.log` 候选密钥模式命中 0。

## 残余 / 待人类

- HSG 索引当前为方法级串行锁：单方法调用原子，但跨多个方法组合（如 snapshot 多次读）不提供跨调用一致性快照；若需全局一致快照需另行设计事务/版本读取。
- 模块17 启动期若公开单源 `anyaforger_public` 导入缺失会先以既有启动期路径失败（healthz 读面仅在运行期 fail-soft 降级，不掩盖启动失败）。
- 实机待验路径：桥 `/healthz.anyforger`、核 `/healthz.anyforger` 与 `comm.transport_health_scope` 读法、HSG `/api/hsg/snapshot` 跨线程无 `last_error`、CUI `f1_status.json` 空闲期 `alive=true/stale=false` 与心跳年龄。
- 目标机安装 `1.0.0-o`、首启、干净机、签名信任链待人类执行；未 commit/push。
