# f36 · B2 · W8 执行报告（D15 端口消费面）

> 执行叶：W8（f36 B2）。**本报告不声称闭合**；只覆盖 W8 写面、通道 A 证据与红先证。
> 依据：`ledger/D15_canonical_lease_ports.md` §2.2/§2.4/§2.7、`ledger/B0_design.md` §4.6/§4.6.1/§4.9、
> `topology.md` W8 行、`checklist.md` A-10a~A-10f。
> 时间：2026-10-20。人类已批准 C-f36-1 与 W1-β 独立推进；W2 lease 已交付（32 单测绿）。

## 一、改动文件

| 文件 | 性质 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts` | 改 | 新增 lease 读取/健康校验/owner 校验；`resolveInstanceKernelPort()`（含 baseline）lease 优先 → canonical 单次；`resolveSharedKernelPort()` 改为 lease 优先的**预览**解析（不再直读 runtime_ports）；`buildRuntimePorts().ports.kernel` = lease 投影（缺失 ⇒ `null` + WARN）；新增 `KernelAddressResolutionError` / `KernelResolveDeps`。 |
| `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` | 改 | kernel 声明改为 canonical-first：`base/canonical=4096`、`mode/preferred="canonical"`、`fallback{order:"ascending", from:4096, to:4115, scan_limit:20, only_when:"canonical_occupied_by_non_kernel", owner:"kernel_guardian"}`；**不再声明 free_scan**。 |
| `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` | 改 | 删除模块级 `KERNEL_PORT`/`KERNEL_BASE_URL` const → 实例首次使用时解析并缓存（lease → canonical 单次 → fail-loud）；新增 `deps.resolveKernelPort` 测试注入；不实现 W3 attach-only。 |
| `start_dev.py` | 改 | `resolve_live_shared_kernel_port()` 降级为 lease 单源：删 `range(base, base+scan_limit)` 扫描、删 runtime_ports 反向覆盖；lease 失效 → canonical 4096 单次 → `absent`；`EUREKA_KERNEL_PORT_SOURCE ∈ {lease, canonical, absent}`；absent 时不注入 `EUREKA_KERNEL_PORT/BASE_URL`。 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 改 | 新增 lease 路径/读取/健康校验；启动锚 = lease → canonical 单次 → absent；`_runtime_kernel_port()` shared = lease 单源（SI 保持自身 runtime_ports 投影）；`candidate_kernel_ports()` shared 只返回 lease 口 + canonical 4096（不再枚举区间）。 |
| `modules/模块0_核适配层/u0_http_bridge.py` | 改 | 核锚 sidecar/启动日志取 `_kernel_cfg.KERNEL_BASE_URL`（lease 解析结果），删除 `http://localhost:4096` 字面默认。 |
| `modules/模块0_核适配层/u0_bridge_standalone.py` | 改 | 新增 `resolve_kernel_endpoint()`：显式活口 → lease → canonical 单次 → absent；向桥子进程注入解析结果；absent 不注入、不扫描。 |
| `STARTUP.md` | 改 | 新增「共享核独立看护（f36 D15）」runbook：guard → 核由 guard 起 → 桥/实例只读 lease；状态/停止命令；`EUREKA_KERNEL_PORT_SOURCE` 值域；W3 attach-only 说明。 |
| `cherry-studio-v1.9/src/main/apiServer/__tests__/portSpectrum.r8c.test.ts` | 改 | 旧 4097 runtime_ports 期望随 D15 作废；改为 lease 优先 / canonical 单次 / 篡改投影不影响 / SI 不变。 |
| `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.u4b.test.ts` | 改 | 旧 4097 期望改为 lease/canonical；新增 `resolveKernelPort` 注入；保留 shared 不杀/不 spawn 守卫用例。 |
| `test_reports/f36/w8/test_w8_lease_ports.py` | 新增 | Python 侧通道 A：start_dev 单源 / adapter lease 优先 / bridge standalone 解析 / 静态判据 + 改前红先证。 |
| `test_reports/f36/w8/**` | 新增 | 本报告、日志、红先证与静态扫描证据。 |
| `modules/模块0_核适配层/test_u0_kernel_reanchor.py` | 改（测试） | D15 后候选 = lease + canonical 单次；删除旧「扫描族含 4115」期望。 |
| `modules/模块0_核适配层/test_u0_http_bridge.py` / `test_u0_bridge_errors.py` | 改（测试） | 「核不可达」夹具隔离：patch `candidate_kernel_ports` 只保留死口，避免重锚到本机真实 canonical 核（不改产品语义）。 |

未修改：`public/**`、`kernel_guardian.py`、`u0_kernel_standalone.py`、`bridge_guardian.py`、opencode、桥核心协议；未实现 W3/W4；未构建；未 commit。

## 二、D15 消费方行为（实现口径）

```text
lease（kind="kernel_lease" ∧ state="ready" ∧ pid 活 ∧ [owner 可观则 pid==owner] ∧ GET /api/health 200）
  → actualPort
  └─ lease 缺失/失效 → canonical 4096 单次探测（TS：出生证 exePath 身份谓词）
       ├─ 命中 → 4096（临时地址；由 guardian 归位）
       ├─ 健康但身份不可判定 → 不采用（fail-closed）
       └─ 失败 → 显式错误 / null（不扫描、不读 runtime_ports 旧值）
```

- **baseline 与 offset 同一入口**：`resolveInstanceKernelPort()` 不再特判 offset；SI 保持旧语义（`base+offset` 起 free_scan 独占，不接 lease/guard）。
- **`resolveSharedKernelPort()`**：lease 优先 + 健康校验；lease 不可用 → 返回 canonical 期望口并 WARN，**仅供 `EurekaInstanceLauncher` 预览/展示**（D15 W-2；不寻址）。寻址权威 = `resolveInstanceKernelPort()`（失败即 `KernelAddressResolutionError`）。
- **`buildRuntimePorts()`**：shared 的 `ports.kernel` 只写 lease 投影；lease 不可用 ⇒ `null` + WARN；SI 保持谱值。
- **start_dev absent 语义**：lease 与 canonical 均不可用 ⇒ 不注入 `EUREKA_KERNEL_PORT`/`EUREKA_KERNEL_BASE_URL`，并剔除继承的陈旧值；`EUREKA_KERNEL_PORT_SOURCE=absent`。
- **桥/U0**：启动锚由 lease 决定；重锚候选 = lease 口 + canonical 4096（不枚举区间）；SI 分支保持原扫描族（独占核）。

## 三、命令与精确计数

```powershell
# TS 类型检查（经 Python subprocess 调 node.exe；AGENTS 工具链约束）
python -c "import subprocess; r=subprocess.run([r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe', r'D:\eureka_agent\cherry-studio-v1.9\node_modules\@typescript\native-preview\bin\tsgo.js','--noEmit','-p','tsconfig.node.json','--composite','false'], cwd=r'D:\eureka_agent\cherry-studio-v1.9'); print(r.returncode)"
# 结果：TYPECHECK_EXIT=0（tsgo_typecheck.log）

# 目标 vitest（main project）
python -c "... vitest.mjs run --project main <两个目标测试文件>"
# 结果：2 files passed / 28 tests passed（vitest_w8_two_files.log）

# 全 main project（回归）
python -c "... vitest.mjs run --project main"
# 结果：186 files passed / 1993 passed / 8 skipped（2001）（vitest_main_full.log）

# Python W8 测试
python -m pytest "D:\eureka_agent\test_reports\f36\w8\test_w8_lease_ports.py" -q --tb=short
# 结果：17 passed（pytest_w8.log；含 A-10e 注入面 lease/canonical/absent 三态）

# Python 邻接回归（adapter/bridge/guardian/reanchor/standalone）
python -m pytest test_u0.py test_u0_bridge_errors.py test_u0_bridge_sse_pool.py \
  test_u0_connection_pool_limits.py test_u0_kernel_guardian.py \
  test_u0_kernel_reanchor.py test_u0_bridge_standalone.py test_w8_lease_ports.py -q
# 结果：161 passed, 14 subtests passed（pytest_neighbor_suite.log；另 test_u0_http_bridge.py 59 passed）
```

## 四、红先证（两跑制）

### 4.1 lease 优先 / runtime_ports 篡改不传导

- 文件：`vitest_w8_redfirst.log`（`-t 红先证`）。
- 结果：**2 passed / 26 skipped** —— 两个 red-first 用例分别覆盖：
  1. `portSpectrum.r8c.test.ts`：投影写 4097、lease.actualPort=4096；RED = 断言解析 4097（期望 `AssertionError`），GREEN = 解析 4096。
  2. `OpenCodeKernelManager.u4b.test.ts`：lease 4097 / 4096 对照；RED = 把 lease 4097 当 4096（期望 `AssertionError`），GREEN = lease 4096。
- `buildRuntimePorts` 另有两组 GREEN：lease ready ⇒ `ports.kernel == lease.actualPort`；lease 不可用 ⇒ `null`（不回落 canonical）；篡改 runtime_ports（4097/null）⇒ 仍为 lease 值。

### 4.2 start_dev 静态判据（O-1）

`static_scan_start_dev.txt`：

```text
regex_current_hits=0          # range(base, base + scan_limit)
regex_presnap_hits=1          # start_dev_presnap_excerpt.txt（改前 :357 原文）
scan_limit_hits=0
base_fallback_hits=0
source=scan_hits=0
```

改前片段 = `start_dev_presnap_excerpt.txt`（来自改前只读勘察 `start_dev.py:357`；原文保真）。
`test_static_judgement_red_first_presnap_hits_one` 与 `test_static_judgement_zero_forbidden_tokens` 均绿。

## 五、器械自检 / 资源

- 全部测试使用 fake lease + 临时端口（`bind(0)` 后立即 close，不监听）+ monkeypatch 健康探测；
  **未启动真实核/桥、未 kill/spawn 任何真实进程、未绑定真实 4096/8770、未构建、未 commit**。
- `test_reports/f36/w8/` 证据由 pytest/vitest 直接落盘；跑测进程无窗（Python subprocess / vitest node 无 `windowsHide` 弹窗）。
- 单次测试时长：目标 vitest <1s；全 main ≈119s；Python 邻接 ≈51s；test_u0_http_bridge ≈50s（均 ≤5min）。
- 观察：本机测试期间 canonical 4096 有真实核监听（只读 `/api/health` 探测可见）；未对其做任何写/杀/重启。

## 六、偏差 / 未决（不声称闭合）

1. **`resolveSharedKernelPort()` 预览回退**：lease 不可用时返回 canonical 期望口（WARN），不抛错、不做 canonical 健康/身份探测——为保持 `EurekaInstanceLauncher` 的 `previewSpawn/getInstanceInfo` 展示可用（W8 未授权改 launcher）。该值**仅供预览**；寻址权威 `resolveInstanceKernelPort()` 仍 fail-loud。W3/W6 可收紧。
2. **TS canonical 身份谓词为 W-6 子集**：仅取 W2 出生证 `exePath`（F1）比对；出生证缺失/不可读 ⇒ 不可判定 ⇒ 不采用（fail-closed）。完整 F1/F2/F3 三态矩阵仍在 W2 guard（B0 §4.9）；W4 契约落位后可再对齐。
3. **Python 侧 lease owner 校验**：`start_dev` 已加 `lease.pid == port_owner`（owner 可观时）；`u0_kernel_adapter` 仅 `state/pid/health`（未枚举连接 owner），如需与 TS 同强可后续补。
4. **桥冷启动顺序**：桥启动时解析 lease；若 guard 晚于桥启动，需按 STARTUP「guard → 桥」顺序。运行期重锚依赖连接失败触发（旧口被外来进程持续接受连接时可能不重锚）——完整发现链/新鲜度属 W4/W6。
5. **测试文件改动超出字面写面**：`test_u0_kernel_reanchor.py` / `test_u0_http_bridge.py` / `test_u0_bridge_errors.py` 为 D15 语义对齐与「真实 canonical 核在场」夹具隔离所必需；已在 §一 登记。
6. **rules-6 变更档未建**：按 W8 任务写面（未含 `.trae/documents/`）由 B2 主责 / W7 收口补齐；本叶不代宣称。
7. **未验证项**：C-f36-6~9 的端到端真机（guard + 核 + 桥 + 实例）联调属 W5/B3；本 WP 仅交付消费面与通道 A。W3 attach-only、W4 公共契约未启动。
8. **`port_spectrum.json` 新增 `pick:"canonical"`**：`resolveServicePort()` 对未知 pick 走 sequential（返回 base/offset），已由 typecheck + 本套件覆盖；W4 契约审查时可确认枚举扩展。

## 七、接续入口

- 下一步（B2 后续）：W3 attach-only（manager 不 spawn/kill；start_dev 探测/不注入 per-instance config）→ W4 lease 公共契约（`public/schema/kernel/kernel_sidecar.schema.json`，s0601 + Geass + 人类）。
- 联调前置：先启动 `u0_kernel_standalone`（guard），确认 `kernel_instance.json` ready，再起桥/实例；对照 `test_reports/f36/w8/static_scan_start_dev.txt` 与 `vitest_w8_redfirst.log`。
