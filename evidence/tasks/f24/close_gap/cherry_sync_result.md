# f24 包圆攻坚批 · cherry 主进程测试面同步结果（W5 + W8 + P1）

> 执行者：f24 包圆攻坚批 W5+W8+P1 执行者（cherry 主进程测试面）
> 日期：2026-10-19
> 授权：人类已授权写面；变更档 = `.trae/documents/20261018_模块0_f24B类测试资产同步批.md` + `.trae/documents/20261018_模块0_P1_provider读取失败failclose.md`
> 纪律：node/pnpm 一律经 Python subprocess；单次命令 ≤5min；无窗；未重启/杀共享核/桥/dev；未调用 question/GN-004。

## 0. 总览

| 项 | 文件 | 改前 | 改后 | 最终 SHA256 |
|---|---|---|---|---|
| W5 | `cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts` | 1 failed \| 23 passed (24) | **24 passed (24)** | `973f3200cc72b9b3547e135bd1bc764a7519d0882c954038b55aa4b18675df95` |
| W8 | `cherry-studio-v1.9/vitest.config.ts` | include 81 路径 / 1 幽灵 | **80 路径 / 0 幽灵** | `8c3db65b5c5672fb8092652ad830efd4403d26d036d610332e824bc684e6cf05` |
| P1 | `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts` | 1 failed \| 1 passed (2) | **2 passed (2)** | `2d0f64269dd1c4043f96beedbac7da742541a7f733a48abcf923962ce36db9c1` |

改前快照：`test_reports/f24/close_gap/presnap/`（MANIFEST 内 W5 `9d9f67a5…` / W8 `85c65b88…` / P1 `abfc98d4…`，均为 SHA256）。三文件改前快照与 MANIFEST 逐字一致。

## 1. W5 · EurekaInstanceLauncher.r8.test.ts

**问题**：L487-494 断言 `start_dev.py` 旧字面 `ports['kernel'] = _rp.base_no_offset('kernel')`；实现已演进为 `resolve_live_shared_kernel_port()`（`start_dev.py:466`，R8-2c，语义仍为 shared 核钉 base）。

**diff 摘要**（presnap → current，495→499 行）：
- describe 标题改为「shared 模式 kernel 钉共享核口（U-4b/R8-2c 对齐）」；
- 正向断言改为调用面：`expect(src).toMatch(/resolve_live_shared_kernel_port/)`；
- 保留反向断言：`expect(src).not.toMatch(/ports\['kernel'\]\s*=\s*_rp\.base_no_offset\('kernel'\)/)`，并注释注明 R8-2c；
- 文件其余 480+ 行零改动。

**复跑**：
- 改前（`_w5_baseline.txt`）：Test Files 1 failed (1) · Tests **1 failed | 23 passed (24)**（失败点 L493 旧字面）。
- 改后（`_w5_after.txt`）：Test Files 1 passed (1) · Tests **24 passed (24)**，duration 982ms。

**判据红先证（非侵入，`_w5_redfirst.txt`）**：以合成 pre-R8-2c 旧实现样本作反事实——
- RED：新正则 `resolve_live_shared_kernel_port` 在旧样本命中 **0**（可失败，非恒真）；
- GREEN：在真实 `start_dev.py` 命中 **2**；
- 反向断言：旧字面正则在旧样本命中 1（`not.toMatch` 可失败），在真实文件命中 0。
- 结论：判据有区分力（非恒真）。

## 2. W8 · vitest.config.ts

**问题**：renderer-browser include 的 L194 幽灵条目 `GovernanceQuestionCard.test.tsx`（磁盘不存在）。

**diff 摘要**（presnap → current，402→401 行）：仅删除该 1 行；L195 注释（S4.5 T7）与下一文件 `U6QuestionCard.test.tsx` 条目保留，其余零改动。

**静态校验**（`_w8_static_check.py`）：
- 行数 **402 → 401**；
- 显式 test 路径 include **81 → 80**（delta −1）；
- 幽灵存在：presnap `True` → current `False`；
- 下一文件注释 `S4.5 T7` = `True`；下一文件 `U6QuestionCard.test.tsx` = `True`。
- 配置语法/运行期有效性：改后 W5 与 P1 的主进程 vitest 运行均成功加载该配置（vitest 解析全量 projects 后执行）。

**备注（非本次回归）**：`biome check` 对 `vitest.config.ts` 报 formatter 错误，唯一原因为整文件 CRLF（presnap 402 CRLF / current 401 CRLF，biome 期望 LF）——改前即存在，本次未改变行尾风格；两个测试文件 `biome check` 通过。

## 3. P1 · OpenCodeKernelManager.providersReadFailure.test.ts

**产品事实复核**：产品源码**已 fail-close**——`src/main/apiServer/utils/index.ts:60-72` catch 抛
`Provider 配置暂时不可读，请重试 (provider config temporarily unreadable): …`。本轮产品源码零改动。

**实际根因（比变更档第二章更完整）**：主进程 vitest project 在 `vitest.config.ts:49` 已把
`@main/apiServer/utils` 直钉替身 `tests/__mocks__/apiServerUtils.ts`（AGENTS §4.9 / F20 批 3 实证），
该替身的 `getAvailableProviders` 恒返回 `[]`。因此除 `vi.mock('@main/services/ReduxService')` 别名拦截失效外，
**manager 拿到的是替身而非真实 utils 链**，Redux 是否抛错都无法到达 fail-close 分支。

**修复（双缝收敛，仅测试文件）**：
1. 保留配置级替身，但把替身导出的 `getAvailableProviders` 经 `mockImplementation` 转发到
   **相对路径加载的真实实现** `../../apiServer/utils`（不经别名）；
2. 移除 `vi.mock('@main/services/ReduxService')` 与 `vi.mock('@main/services/CacheService')`；
   `beforeEach` 中 `vi.clearAllMocks()` 后：
   - `vi.spyOn(reduxService, 'select')`（真实模块对象方法替换）；
   - `vi.spyOn(CacheService, 'get').mockReturnValue(undefined)` / `set` 空实现（防真实缓存混入）。
3. 保留 Logger/formatter/shared 三个上游 `vi.mock`；两用例语义不变。

**diff 摘要**：90→102 行；移除 `vi.hoisted(selectMock)` 与两个别名 `vi.mock`；新增真实模块 import、
替身转发缝 `wireRealProvidersChain()`、`selectSpy`/Cache spy 注入；头部注释补充根因与注入方式。

**复跑数字**：
- 改前（`_p1_baseline.txt`）：Test Files 1 failed (1) · Tests **1 failed | 1 passed (2)**；
  失败 = `promise resolved "{restarted:false, providers:0}" instead of rejecting`。
- 改后（`_p1_after1.txt` / 恢复后 `_p1_after2.txt`）：Test Files 1 passed (1) · Tests **2 passed (2)**；
  失败关闭用例命中 `/配置暂时不可读|temporarily unreadable/i`，空列表情形 resolve `{restarted:false,providers:0}`。
- 同类回归（`_p1_regression.txt`，5 文件：`.test`/`.siConfig`/`.r92b`/`.u4b`/`.providersReadFailure`）：
  Test Files **5 passed (5)** · Tests **28 passed (28)**。

**红先证（`_p1_redfirst.txt`）**：第一用例 spy 反事实改为 `selectSpy.mockResolvedValue([])` →
`AssertionError: promise resolved "{ restarted: false, providers: +0 }" instead of rejecting`（exit=1）；
随后恢复 `mockRejectedValue(new Error('Timeout waiting for Redux store to be ready'))` 并重跑 → 2 passed。

## 4. 复算命令（全部经 Python subprocess；单次均 <5min）

```powershell
# W5（改前/改后）
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f13_run_suite.py vitest run --project main src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts --out D:\eureka_agent\test_reports\f24\close_gap\_w5_baseline.txt
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f13_run_suite.py vitest run --project main src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts --out D:\eureka_agent\test_reports\f24\close_gap\_w5_after.txt

# W5 判据红先证（非侵入反事实）
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f24\close_gap\_w5_redfirst.py

# W8 静态校验
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f24\close_gap\_w8_static_check.py

# P1（改前 / 改后 / 红先证 / 恢复后 / 同类回归）
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f13_run_suite.py vitest run --project main src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts --out D:\eureka_agent\test_reports\f24\close_gap\_p1_baseline.txt
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f13_run_suite.py vitest run --project main src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts --out D:\eureka_agent\test_reports\f24\close_gap\_p1_redfirst.txt
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f13_run_suite.py vitest run --project main src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts --out D:\eureka_agent\test_reports\f24\close_gap\_p1_after2.txt
D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f13_run_suite.py vitest run --project main src/main/services/__tests__/OpenCodeKernelManager.test.ts src/main/services/__tests__/OpenCodeKernelManager.siConfig.test.ts src/main/services/__tests__/OpenCodeKernelManager.r92b.test.ts src/main/services/__tests__/OpenCodeKernelManager.u4b.test.ts src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts --out D:\eureka_agent\test_reports\f24\close_gap\_p1_regression.txt

# 最终哈希复算
D:\miniconda3\python.exe -X utf8 -c "import hashlib; [print(p, hashlib.sha256(open(p,'rb').read()).hexdigest()) for p in [r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\__tests__\EurekaInstanceLauncher.r8.test.ts', r'D:\eureka_agent\cherry-studio-v1.9\vitest.config.ts', r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\__tests__\OpenCodeKernelManager.providersReadFailure.test.ts']]"
```

## 5. 产物与证据清单

| 产物 | 路径 |
|---|---|
| 本结果档 | `test_reports/f24/close_gap/cherry_sync_result.md` |
| W5 改前/改后输出 | `test_reports/f24/close_gap/_w5_baseline.txt` / `_w5_after.txt` |
| W5 判据红先证 | `test_reports/f24/close_gap/_w5_redfirst.py` / `_w5_redfirst.txt` |
| W8 静态校验 | `test_reports/f24/close_gap/_w8_static_check.py` |
| P1 改前/改后/红先证/回归 | `_p1_baseline.txt` / `_p1_after1.txt` / `_p1_after2.txt` / `_p1_redfirst.txt` / `_p1_regression.txt`（同目录） |
| 改前快照 | `test_reports/f24/close_gap/presnap/` + `MANIFEST.txt` |

## 6. 未闭合项 / 接续说明

- 本轮未调用 GN-004（按任务指令）；三文件均只涉及测试/测试配置，未改产品源码。
- W8 仅做 include 清理；renderer-browser 全量套件不在本子集复跑范围（配置已被主进程 vitest 成功加载，语法有效）。
- 变更档回填：P1 档状态 → `已完成`（非 `已关闭`，待 GN-004/人类闭合）；f24 B 类批档仅勾选 W5/W8 并指向本结果档，其余 W1-W4/W6/W7 由对应执行者回填。
