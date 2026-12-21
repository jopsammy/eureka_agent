# R9 主线程复核（2026-10-27，T0/T1 收口）

> 目的：补 GN-004 指出的“109/109 / tsc=0 未被报告支撑”——本文件是主线程亲跑记录，不是子代理自述。

## 1. module12 全量 typecheck

```powershell
python -c "import subprocess; cwd=r'D:\eureka_agent\modules\模块12_集群树可视化'; p=subprocess.run(['node.exe', r'node_modules\typescript\bin\tsc','--noEmit'],cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=0x08000000); print((p.stdout or '')+(p.stderr or '')); print('RC',p.returncode)"
```

- 结果：**RC 0**（无输出）。
- 修前基线：RC 2 / 23 errors（survey）。
- 修复项：`clusterIsoLayout` 窄 shim + 本地签名；`clusterIso` 窄 barrel；`GovernanceDock` `family: GovernanceFamily`。
- 说明：该 `tsc` 是 module12 自己的 `tsconfig.json`（不是 cherry 全仓 `typecheck:web`）；不宣称 cherry 全仓 typecheck 绿。

## 2. module12 测试（domain parity + turnTimeline + usage + clusterTree/Iso）

```powershell
python -c "import subprocess; cwd=r'D:\eureka_agent\modules\模块12_集群树可视化'; cmd=['pnpm.cmd','vitest','run','src/__tests__/domainParity.r9.test.ts','src/__tests__/turnTimelineWorkTime.r9.test.ts','src/__tests__/usageInstances.r9.test.ts','src/__tests__/clusterTree.test.ts','src/__tests__/clusterIso.test.ts']; p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=0x08000000); print((p.stdout or '')[-4000:]); print('RC',p.returncode)"
```

- 结果：**5 files / 109 tests passed / RC 0 / 2.46s**。
- 分项：domainParity 41、turnTimelineWorkTime 22、usageInstances 8、clusterTree 35、clusterIso 3。
- 说明：`tsc=0` 与 109/109 均为**修 shim 后**的复跑；R_T 报告中的 2×TS2308 是修前记录，已在主线程修复。

## 3. dist 冻结校验

```powershell
python -c "import hashlib,pathlib; p=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js'); print(p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())"
```

- 结果：474,121 B / `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f`（= RECOVERY_LOCK）。

## 4. 边界

- 本文件不宣称 R9 闭合、不宣称 P0 live 闭合、不宣称 cherry 全仓 typecheck 绿。
- CP-V 的 P1-1~P1-4 需在 P-1 派发前定稿（见 GN-004 `ses_e85bc837cffe1aEDq2iXapNiC3`）。
