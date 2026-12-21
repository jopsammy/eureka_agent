# soak Wave2a · L-BM 交付与复算（RESULT）

状态：**叶内闭合（局部）**；不宣称全局闭合。所有“真无界”项均有实测 RED→GREEN；B7/模块10 为实证“非无界/前提不成立”。

## 一、复算命令

### 1) 定向 RED/GREEN（Python：bridge / AEP）
```powershell
# 当前代码 = 修后 => GREEN（期望 0 failed）
python "test_reports\longrun_soak\wave1\L-BM\test_soak_bound.py"

# 复现 RED（对照修前）：用 .orig 临时替换 4 个文件后重跑，再还原
python -c "import shutil; shutil.copy2(r'modules\模块0_核适配层\u0_http_bridge.py', r'test_reports\longrun_soak\wave1\L-BM\u0_http_bridge.py.fixed')"
# … 依次以 .orig 覆盖 u0_http_bridge.py / controller.py / pool.py 后运行上面的 test_soak_bound.py 观察 5 项失败
# … 之后用 .fixed 还原
```
> 本叶实际 RED 输出见 `RED.log`（5 failed：600>512 / 过期键未删 / 1100>256 / 1100>1024 / 1001>512），GREEN 见 `GREEN.log`（0 failed）。

### 2) AEP 回归
```powershell
python -m pytest "modules/模块i_EurekaProkaryon/aep/test_aep.py" "modules/模块i_EurekaProkaryon/aep/test_autoscaler.py" "modules/模块i_EurekaProkaryon/aep/test_capacity.py" -q
# 实际：37 passed（pytest_aep.log）
```

### 3) 桥 / B7 回归
```powershell
python -m pytest "modules/模块0_核适配层/test_b7_readmodel.py" "modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py" "modules/模块0_核适配层/test_u0_bridge_coalesce.py" "modules/模块0_核适配层/test_u0_bridge_sse_pool.py" -q
# 实际：92 passed（pytest.log）

python -m pytest "modules/模块0_核适配层/test_u0_http_bridge.py" "modules/模块0_核适配层/test_u0_bridge_errors.py" "modules/模块0_核适配层/test_u0_bridge_terminal_routes.py" "modules/模块0_核适配层/test_u0_bridge_run_start_seq.py" -q
# 实际：123 passed, 1 pre-existing failed（见下，非本叶引入；pytest_bridge_extra.log）
```

### 4) 前端纯逻辑（TS）
```powershell
# L-BM 定向（node 经 python subprocess 调，无窗）
python -c "import subprocess; subprocess.run(['node', r'modules\模块12_集群树可视化\node_modules\vitest\vitest.mjs','run','--root', r'D:\eureka_agent','--config', r'D:\eureka_agent\test_reports\longrun_soak\wave1\L-BM\vitest.lbm.config.mjs'], cwd=r'D:\eureka_agent')"
# RED_ts.log: expected 1500 <= 1000 FAIL；GREEN_ts.log: 2 passed

# 模块12 回归（触碰 forest 的用例）
python -c "import subprocess; subprocess.run(['node', r'modules\模块12_集群树可视化\node_modules\vitest\vitest.mjs','run','clusterTree','domainParity','--config', r'modules\模块12_集群树可视化\vitest.config.ts'], cwd=r'modules\模块12_集群树可视化')"
# 实际：86 passed（vitest_m12.log，RC0）

# 模块10 无周期定时器审计（证明 item #4 前提不成立）
python -c "import subprocess; subprocess.run(['node', r'modules\模块10_黑盒真相感知\node_modules\vitest\vitest.mjs','run','noPeriodicTimer','--config', r'modules\模块10_黑盒真相感知\vitest.config.ts'], cwd=r'modules\模块10_黑盒真相感知')"
# 实际：RC0（vitest_m10.log）
```

## 二、B7 `full_replay` 量化方案（设计级，未硬改，待裁决）
- 现状：`list(iter_ledger_records())` 单次物化全账本 → O(N) 瞬时内存 + O(N) 时延；仅测试/oracle（`full_replay`、`F9bLedgerView.replay_fold`）使用，生产 `replay_fold` 走 DB fold。
- 方案 A：`fold_events` 改为消费迭代器（去 `list`），峰值内存 O(ref 数×状态) 而非 O(全事件行)。
- 方案 B：按 `checkpoint_ref` 建索引/分页，`replay_fold(ref)` 只读相关区间。
- 方案 C：冷热分层缓存 + 阈值门控（超阈走流式）。
- 建议：优先 A（最小语义改动、可保持“全量重放”结果一致），需人类批准后实施并补 oracle 等价测试。

## 三、产物清单（本目录）
- `AUDIT.md`（逐项判定/证据/修复/残差）
- `RESULT.md`（本文件）
- `RED.log` / `GREEN.log`（Python 定向两跑）
- `RED_ts.log` / `GREEN_ts.log`（TS 定向两跑）
- `pytest.log`（桥/B7 回归 92 passed）
- `pytest_aep.log`（AEP 回归 37 passed）
- `pytest_bridge_extra.log`（桥扩展回归，123 passed + 1 pre-existing fail）
- `vitest_m12.log`（模块12 clusterTree+domainParity 86 passed，RC0）
- `vitest_m10.log`（模块10 noPeriodicTimer，RC0）
- `test_soak_bound.py`（Python RED/GREEN 测试）
- `forestAuditBound.test.ts` + `vitest.lbm.config.mjs`（TS RED/GREEN 测试）
- `*.orig`（4 个被改文件原始备份）、`*.fixed`（修后快照，供 RED 复现换回）
- `applied.diff`（4 文件完整补丁）

## 四、进程/资源/共享面声明
- 未启动全栈；未重启/未触碰共享核 23336、桥 8770、HSG 8779、Cherry、外部 dev 栈。
- 所有 node 子进程经 python `subprocess` + `creationflags=0x08000000`（无窗）；vitest 有 timeout=180s。
- 运行期无自起常驻进程；无共享 DB 写入（B7 仅静态核对，未实例化运行期库）。
- 生效需重启的进程：桥（`u0_http_bridge`）、EurekaProkaryon exec（aep controller/pool）、Cherry 渲染层（forest 需重建 dist）——**本叶均未执行重启**。

## 五、未闭合 / 残差
- B7 `full_replay` 全量 O(N) 瞬时（设计级；方案见上，待人类裁决）。
- AEP `_migrations` 超窗口（1024）的极旧 handoff 重试不再幂等（可接受；如需可调大常量）。
- `test_u0_bridge_terminal_routes::test_green_no_bridge_aggregation_or_aep` **pre-existing 失败**（`.orig` 基线复跑同样失败，与本次改动无关）。
- 全栈活测（真实重启后 soak 观察 RSS 曲线）留 Wave 2。
