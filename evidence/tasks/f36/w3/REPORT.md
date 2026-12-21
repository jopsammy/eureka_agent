# f36 · B2 · W3 执行报告（启动链 attach-only）

> 执行叶：W3（f36 B2）。**本报告不声称闭合**；只覆盖 W3 写面、通道 A 证据与红先证。
> 依据：`ledger/B0_design.md` §4.2~§4.6（生命周期/职责/attach-only/config 单源）、
> `ledger/D15_canonical_lease_ports.md` §2.4/§2.7、`topology.md` W3/W6、
> `checklist.md` C-f36-1/C-f36-3、`STARTUP.md`、`AGENTS.md §4.15`。
> 前置：W2（guard+lease）与 W8（端口消费面）已交付；人类已批准 C-f36-1。
> 时间：2026-10-20。

## 一、改动文件

| 文件 | 性质 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` | 改 | **所有非 SI（含 baseline offset=0）attach-only**：`ensureRunning` 只读 lease（W8）/健康校验/attach；不 spawn/kill。lease 缺失/失效 → 有界等待 guard（15s）→ 可行动错误（提示先启 guard），不兜底 spawn。config 变更（`ensureReady`/`restart`）→ F4 `POST /config/reload`，不 kill+spawn。SI 保持既有 kill+spawn（D12=A）。`spawnKernel`/`killExisting` 保留但仅 SI 路径触发。 |
| `start_dev.py` | 改 | 非 SI **不再注入 per-instance `EUREKA_KERNEL_CONFIG_PATH`**，并剔除继承的陈旧值（D8=A 共享 config 单源）；SI 保持既有 per-instance 路径。新增只读 `probe_kernel_guard()`（pidfile/心跳/pid 存活）+ `evaluate_kernel_startup()`（D11=A：无 guard WARN + 继续）；新增 `--require-kernel` fail-loud。不托管/不探测后兜底拉起核。 |
| `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.u4b.test.ts` | 改 | 旧 baseline kill+spawn / 首起共享核期望随 W3 作废；新增 attach-only（零 spawn/kill、fail-loud）、config reload 不 kill、SI 消融对照、动态红先证。 |
| `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.test.ts` | 改（测试） | T-10 并发单飞用例固定在 SI（非 SI config 变更已不走 restart，否则用例失去被测路径）。 |
| `tests/test_start_dev_live_kernel_port.py` | 改（测试） | 该文件原钉定 F21 F2 四层链（env > runtime_ports > scan > base），已由 D15 作废（W8 遗留）；改为 lease → canonical 单次 → absent / 投影不反哺权威。 |
| `test_reports/f36/w3/**` | 新增 | 本报告、红先证、静态扫描、改前快照、diff、测试日志。 |

未修改：`public/**`、`kernel_guardian.py`、`u0_kernel_standalone.py`、`portSpectrum.ts`、`port_spectrum.json`、opencode、桥核心协议；未实现 W4；未构建；未 commit。

## 二、行为口径（实现）

```text
非 SI（baseline 与 offset 同一语义）
  ensureReady → sync providers
      ├─ config changed → apply madoka → POST /config/reload → ensureRunning（不 kill/spawn）
      └─ unchanged      → ensureRunning
  ensureRunning → health?
      ├─ 健康 → attach（零 spawn / 零 kill）
      └─ 未健康 → 每 250ms 清口缓存重读 lease，有界等待 15s
                   └─ 仍失败 → 可行动错误：先启 kernel guardian（attach-only，不兜底 spawn）

SI（D12=A，不变）
  ensureRunning 未健康 → spawnKernel；config changed/restart → killExisting + spawnKernel
```

- **lease 缺失/失效**：manager 不自己拉起核；错误信息包含 `python -m 模块0_核适配层.u0_kernel_standalone` 与 `STARTUP.md §二`。
- **config 单源（D8=A）**：`KERNEL_CONFIG_PATH` 保持 shared 路径；start_dev 非 SI 不再写 per-instance 路径，故 F4 reload 读到的就是实例写入的文件。
- **start_dev**：只读 guard pidfile（`kernel_standalone_guard.json`，env `EUREKA_KERNEL_STANDALONE_GUARD_PATH` 可覆盖）+ lease 探测；guard 缺席/心跳 stale/blind → WARN 继续（D7=A：核仍可用）；`--require-kernel` → 核不可用即退出 1。清场清单仍永不含核口。

## 三、命令与精确计数

```powershell
# TS 类型检查（经 Python subprocess 调 node.exe；AGENTS 工具链约束）
python -c "... tsgo.js --noEmit -p tsconfig.node.json --composite false ..."
# 结果：TYPECHECK_EXIT=0（tsgo_typecheck.log）

# 目标 vitest（main project，4 个 OCM 测试文件）
# 结果：4 files passed / 31 tests passed（vitest_w3_target.log）

# 红先证过滤
# 结果：1 passed / 18 skipped（vitest_w3_redfirst.log）

# 全 main project（回归）
# 结果：186 files passed / 1998 passed / 8 skipped（2006）（vitest_main_full.log）

# Python W3 通道 A
python -m pytest test_reports/f36/w3/test_w3_attach_only.py -v
# 结果：17 passed（pytest_w3.log）

# Python 邻接回归（W8 + W3 + start_dev 既有三件）
python -m pytest test_reports/f36/w8/test_w8_lease_ports.py test_reports/f36/w3/test_w3_attach_only.py \
  tests/test_start_dev_live_kernel_port.py tests/test_start_dev_r95.py tests/test_start_dev_r9b_sidecar.py -q
# 结果：52 passed（pytest_w3_neighbors.log）
```

## 四、红先证（两跑制）

### 4.1 静态两跑（改前快照 vs 当前文件）

`static_scan_w3.txt`：

```text
ts_old_baseline_spawn_hits=1
ts_current_baseline_spawn_hits=0
ts_old_isSharedOffsetInstance_hits=5
ts_current_isSharedOffsetInstance_hits=0
ts_current_ensureAttachedSharedKernel_hits=2
start_dev_old_per_instance_config_hits=1
start_dev_current_per_instance_config_hits=0
start_dev_current_pop_config_on_non_si=1
start_dev_range_scan_hits=0
start_dev_scan_limit_hits=0
start_dev_base_fallback_hits=0
start_dev_source_scan_hits=0
```

- 改前快照：`pre_change_OpenCodeKernelManager.ts` / `pre_change_start_dev.py`（原文保真）。
- 差异：`diff_OpenCodeKernelManager.patch` / `diff_start_dev.patch`。
- 结论：**改前命中 1（旧 baseline spawn / 旧 per-instance config）→ 改后命中 0**，判据非恒真；W8 的 O-1 三 token 零命中保持。

### 4.2 动态红先证（反事实 + 正向）

`vitest_w3_redfirst.log`：

- RED（反事实）：attach-only 场景下断言旧行为 `spawn` 1 次 → **期望 AssertionError 并确实抛出**。
- GREEN：`spawn=0` / `taskkill=0`，错误信息含 `kernel guardian` 与 `attach-only`。
- 器械自检：先断言 `fetch`（健康探测）确被调用，再断言 spawn/kill 零发生（观测动作发生性）。

## 五、器械自检 / 资源

- 全部 TS 测试 mock `node:child_process` 与 `fetch`；Python 测试 monkeypatch 健康/pid/gard 文件，使用临时目录与临时 lease。
- **未启动/停止真实核、桥或 guard；未绑定 4096/8770；未 kill 任何真实进程；未构建；未 commit。**
- 单次测试时长：目标 vitest ≈1.8s；全 main ≈2min；Python W3 ≈0.25s；邻接 ≈1.1s（均 ≤5min）。
- 无窗：测试仅运行 node/python，未 spawn 可见窗口；未引入周期性装置。

## 六、偏差 / 未决（不声称闭合）

1. **未做真机动态取证**：C-f36-1 的「停 offset 实例 → 核 owner/进程不变」与 B-02/B-03 属 W5 真机通道；本叶按纪律**不触碰真实 4096/8770 进程**，只交付通道 A 与静态/单测证据。
2. **rules-6 变更档未建**：W3 写面未含 `.trae/documents/`；由 B2 主责 / W7 收口补齐（同 W8 口径）。
3. **`restarted` 返回语义**：非 SI config 变更成功 reload 时返回 `{restarted:false, providers:changed}`（进程未重启）；当前仓内无消费者使用该字段（仅 preload 类型声明）。
4. **`--require-kernel` 仅 CLI**：未提供 env 等价项；仅在启动桥/dev 前判定（fail-fast）。
5. **guard freshness 复用方式**：`start_dev._classify_guard_freshness` 优先 import W2 `kernel_guardian.classify_freshness`；仅 import 失败时使用同语义小兜底（2×/3×/blind），避免 guard 模块不可导入导致 UI 无法启动。
6. **测试文件改动超出两源文件**：`tests/test_start_dev_live_kernel_port.py` 为 W8/D15 语义对齐所需（旧四层链断言已作废）；`OpenCodeKernelManager.test.ts` 为 W3 语义变化下保持并发用例有效所需；均已在 §一 登记。
7. **未验证项**：W6（GUI/U0/桥/F4 集成可见性）与 W5（22+12 双通道）尚未执行；本叶不代宣称 C-f36-1/C-f36-3 闭合。
8. **W8 遗留未收紧**：`resolveSharedKernelPort()` 仍为预览回退（lease 不可用 → canonical 期望口 + WARN）；W3 未改 launcher。

## 七、接续入口

- 下一步（B2）：W4 lease 公共契约（`public/schema/kernel/kernel_sidecar.schema.json`，s0601 + Geass + 人类）→ W5 双通道（A 22 / B 12）→ W6 集成可见性。
- 真机联调顺序：先启 `u0_kernel_standalone`（guard）→ 确认 `kernel_instance.json` ready → 起桥/实例；实例 `ensureReady` 应 attach 而非 spawn。
- 复跑入口：`test_reports/f36/w3/**`（`vitest_*.log`、`pytest_w3*.log`、`red_first.json`、`static_scan_w3.txt`）。
