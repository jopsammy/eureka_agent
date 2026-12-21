# Leaf A 证据索引（自定义请求头透传 · Cherry main 契约同步侧）

生成时间：2026-12-16（leaf A）

## 1. 改动文件
- `D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\prokaryonProviderContract.ts`
  - `ProkaryonProviderEntry` 新增 `headers?: Record<string, string>`（空时不写）。
  - `ProkaryonProviderInput` 新增 `extra_headers?: unknown`。
  - 新增 `HEADER_NAME_PATTERN` / `RESERVED_HEADER_NAMES` / `normalizeCustomHeaders`：仅 string→string、RFC token 名校验、大小写不敏感保留头过滤、值含 CR/LF/NUL 丢弃、非 plain object 视为空。
  - `buildProkaryonProviderEntry` 从 `provider.extra_headers` 生成 `entry.headers`（空省略）。
  - `mergeProviderIntoContract`：entry 带非空 headers 时覆盖；entry 不带（或空对象）时 `delete nextEntry.headers`。
- `D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\__tests__\prokaryonProviderContract.test.ts`
  - 新增「provider 自定义请求头 —— extra_headers 规范化与契约透传」「syncProkaryonProviderContract —— headers 写盘与幂等」两组测试；`ProviderLike` 增 `extra_headers?: unknown`。
- `prokaryonProviderContract.reasoning.test.ts` 未修改（回归通过）。

## 2. 测试（均经 `test_reports/_harness/test_entry_adapter.py`）
- RED：`red_adapter/`，`red_vitest.txt`（adapter_status=FAIL，rc=1）
  - 尾行：`Test Files 1 failed (1)` / `Tests 5 failed | 46 passed (51)` / `Duration 523ms`（adapter total_wall=2.682s）
- GREEN（main 主测试）：`green_adapter/`，`green_vitest.txt`（adapter_status=PASS，rc=0）
  - 尾行：`Test Files 1 passed (1)` / `Tests 51 passed (51)` / `Duration 389ms`（adapter total_wall=2.124s）
- GREEN（reasoning 回归）：`green_reasoning_adapter/`，`green_reasoning_vitest.txt`（adapter_status=PASS，rc=0）
  - 尾行：`Test Files 1 passed (1)` / `Tests 5 passed (5)` / `Duration 381ms`（adapter total_wall=2.147s）

## 3. out 重建
- runner：`run_build_startdev_style.py`（stdout=file handle、pop NODE_OPTIONS、avail≥6144MB 门、代码级 deadline 180s、CREATE_NO_WINDOW、按自身 PID 树清理）
- 日志：`build_startdev_style.txt`
- 结果：`rc=0`，`TIMED_OUT=False`，`ELAPSED_S=15.60`（built in 9.42s）
- 起止：`STARTED_AT=2026-12-16T16:09:22.074265+08:00`，`FINISHED_AT=2026-12-16T16:09:37.671385+08:00`
- 资源：`AVAIL_BEFORE_MB=10561.1`，`AVAIL_MIN_MB=6728.4`，`AVAIL_AFTER_MB=10273.6`，`CHILD_TREE_RSS_MAX_MB=3586.6`，`CHILD_TREE_CPU_MAX_S=56.1`
- 产物：`D:\eureka_agent\cherry-studio-v1.9\out\main\index.js`，mtime `2026-12-16 16:09:27.528`，size `27223869`
- grep 证据：`out_grep_evidence.txt`
  - L150703 `HEADER_NAME_PATTERN = /^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/;`
  - L150704–L150715 `RESERVED_HEADER_NAMES = new Set(["authorization","proxy-authorization","host","content-length","content-type","transfer-encoding","connection","upgrade","te","trailer"]);`
  - L150465 `const headers$2 = normalizeCustomHeaders(provider$12.extra_headers);`
  - L150490–L150491 `const entryHeaders = entry.headers; if (!(isPlainRecord$2(entryHeaders) && Object.keys(entryHeaders).length > 0)) delete nextEntry.headers;`

## 4. 残差 / 约束遵守
- 未重启/终止任何进程；未触碰真实 `provider_contract.json`、Cherry 持久化存储、`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`opencode/**`。
- 仅修改上述 2 个源文件并重建 `cherry-studio-v1.9/out/`。
- 未做全量 typecheck（不在本叶可写面/证据需求内）；vitest 经 esbuild/rolldown 转译通过。

## 5. 最小复算命令
- RED/GREEN 复跑（示例 main 主测试）：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_a/run_vitest.py --script-arg src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts --script-arg main --script-arg <abs_out.txt> --script-arg 100 --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120`
- reasoning 回归：同命令替换测试路径为 `.../prokaryonProviderContract.reasoning.test.ts`。
- 重建 out：`python test_reports/provider_headers_20261216/leaf_a/run_build_startdev_style.py`
- grep 复核：读取 `out/main/index.js` L150465/L150490-491/L150703-715（或 `out_grep_evidence.txt`）。
