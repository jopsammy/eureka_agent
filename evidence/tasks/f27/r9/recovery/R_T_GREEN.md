# R9 T1 · REC/R-T 绿侧证据（GREEN）

- 日期：2026-10-27
- 叶：R9 T1 REC/R-T（`general`）
- 被测文件：`src/__tests__/domainParity.r9.test.ts`（41）、`src/__tests__/turnTimelineWorkTime.r9.test.ts`（22）
- 仲裁者：`modules/模块12_集群树可视化/dist/index.js`（冻结基线，**未触碰**）

## 一、基线核对（跑前 / 跑后）

| 项 | 期望（RECOVERY_LOCK.md） | 实测 |
|---|---|---|
| `dist/index.js` 字节 | 474,121 | **474,121** |
| `dist/index.js` SHA-256 | `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f` | **同值** |
| `dist/` 文件数 | 44 | **44** |

## 二、GREEN 实跑

```powershell
$env:PYTHONIOENCODING="utf-8"
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" `
  exec vitest run src/__tests__/domainParity.r9.test.ts src/__tests__/turnTimelineWorkTime.r9.test.ts `
  --reporter=default --reporter=json --outputFile=C:\Users\jopsa\AppData\Local\Temp\opencode\rt_green.json
```

| 项 | 值 |
|---|---|
| rc | **0** |
| 套件 | 2 passed |
| 用例 | **63 passed / 63**（domainParity 41 + turnTimelineWorkTime 22） |
| 墙钟 | **2.28s**（transform 458ms / collect 826ms / tests 48ms / environment 1.46s） |
| project | `module12-cluster-tree`（module12 自带 vitest config，jsdom） |

> 运行方式说明：任务给定的 `--dir "modules/模块12_集群树可视化" --project module12-cluster-tree` 形式中，`--dir` 是 pnpm 参数、须置于 `exec` 之前；`--project` 亦无 workspace 定义。故按 P-2 已验证的等价命令执行（`pnpm --dir <module> exec vitest run <files>`）。

## 三、差分结论

- **逐函数差分：0 差分**（全部 parity 判据返回空数组）。
- 覆盖函数 25 项（详见 `R_T_REPORT.md` §三），含任务要求的全部 21 项 + `spanElapsedMs` / `computeWorkBreakdown` / `selectRootTurnBoundaries` / `createTurnSnapshot`。
- 导出面：`dist/domain/index.d.ts` 的 **114 个值名在本地 barrel 全部存在**；本地相对 dist **仅多 2 个已知值** `visualMarkOf` / `colorForRole`（survey §1.2 #8 / R_A W-1）。
- `layoutClusterIso`：本地由窄 shim 提供，`typeof === 'function'`；**几何差分未做**（后置批，见 §四-2）。

## 四、绿侧边界（不得读成"domain 全恢复"）

1. 本文件只证明 **R9 子集 16/18 的 domain 行为 parity + 跨回合工时口径**；**不**证明 `tsc=0`、不证明 `build`、不证明 UI/宿主接线。
2. `layoutClusterIso` 仅存在性；几何/标签预算差分属后置批（survey §5-6 / RECOVERY_LOCK 规则 6）。
3. 定向 `tsc`（两个测试文件 + 其依赖）：**本叶 2 文件 0 error**；仍报 2 条 `src/domain/index.ts` 的 `TS2308`（`ClusterIsoLayout` / `ClusterIsoLabelPlacement` 由 `clusterIsoLayout` 窄 shim 与 `clusterIsoGeometry` 重复导出）——**非本叶写面**，见报告 §五。
