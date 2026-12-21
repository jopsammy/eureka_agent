# 思考档位与方言映射 · 证据面（checklist.md）

> 修订 **v8 收口**（2026-12-10）：执行证据已填；整体仍 **未闭合**（W5b BLOCKED / W5d 人类活测未发生 / 1 项 cargo 既有失败）。

## 一、判据 → 独立证据（执行态）

| 判据 | 证据 | 结果 |
|---|---|---|
| R1 方言表 | `test_provider_dialects.py`（主线程复跑） | ✅ 8 族 + UUID 兜底 + 未知降级 |
| R2 四层优先级 | `test_provider_runner_pool.py` | ✅ model>provider>dialect>空 |
| R2b 契约写者保留 | `test_u0_provider_catalog.py` | ✅ normalize 保留 model 级字段 |
| R2c Cherry 保留 | `prokaryonProviderContract.reasoning.test.ts` | ✅ 保留 model/provider 级 |
| R3 auto/default/strict/fallback | `test_provider_runner_pool.py` | ✅ 显式 auto 空、空走 default、strict 抛错 |
| R3b 三来源 + lock | 只读核对（W2=N/A） | ✅ 现网已支持，未改 |
| R4a 核 catalog | `test_provider_catalog.py` | ✅ 只出档位名 + capabilities |
| R4b 桥 catalog | `test_u0_provider_catalog_route.py` | ✅ 代理核 + 503 |
| R5a–R5e GUI | cherry 3 测试 **43 passed** | ✅（组件挂载测试未建，纯逻辑覆盖） |
| R6a–R6d TUI | cargo **527 passed**（1 既有失败） | ✅ 命令/下发/状态行/catalog |

## 二、双通道

- **通道 A**：pytest 133 / vitest 43 / cargo 527+1fail —— 已跑，见 tasks。
- **通道 B**：**BLOCKED**（无真实 key；MDLT 未执行），不得写 PASS。

## 三、硬闸门（执行核对）

- [x] 未改 `public/`
- [x] eureka agent 路径无 JS 方言表副本（生产代码 grep 0；测试 fixture 不算）
- [x] 两契约写者保留 model 级字段（测试覆盖）
- [x] 契约不主动写盘（内核惰性补齐；W3a 只保留不删除）
- [x] 旧字符串形可读（兼容测试）
- [x] 未知 provider `supported=false`（测试）
- [x] UI 只渲染 catalog 合法档 + 近似/不可关闭标注；非法档拒绝
- [x] catalog 不可达 → 控件隐藏/仅 auto（GUI 与 TUI）
- [x] 显式 auto 发 `'auto'`；未设置不携带（两用例）
- [x] strict 显式失败；fallback 留痕
- [x] capabilities 生产者唯一（模块i pool）；桥只代理
- [x] 单次测试 ≤5min

## 四、停手/未闭合

- 真实核/桥不可用 → **BLOCKED**（未伪造）。
- 组件挂载测试需 `vitest.config.ts`（A 组 token）→ **停手未建**，登记为残差。
- cherry 既有 renderer-browser collect 失败（`messageThunk` 导出/浏览器 ESM，既有环境）→ 非本次。
- cargo `portsel_query_budget_large_index_red_first` 失败：FileIndex 50k debug 30ms 预算，completion 不引用命令表，隔离亦失败 → **环境敏感/既有**，不宣称全绿。

## 五、GN-004

- v1–v6 HARD 8/3/1/3/1/1 → v7 **CAUTION-PASS（HARD=0）**。
- 执行后未重复强制观察；按需可二次观察。

## 六、人类验收（W5d，待发生）

- GUI：重启加载新构建 → 进 agent 会话 → 灯泡选档（含 auto/近似/不可关闭）→ 发送 → 核生效 → 重挂载恢复。
- TUI：`/think high` → 状态行 `think:high` → 发 prompt → 核接收 variant；catalog 不可达时 `/think high` 被拒。
