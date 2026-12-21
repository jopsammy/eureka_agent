# 打包态辅助守护 cwd 保留名修复 · 报告

- 任务：打包态 HSG/CUI 守护 `spawn python.exe ENOENT`（cwd 使用 Windows 保留设备名 `aux`）
- 范围：`EurekaAuxServices.ts`、`EurekaAuxServices.test.ts`、变更档、本报告目录
- 证据目录：`test_reports/release_1_0_0_h/aux_cwd/`

## 三值结论

**已闭合**（本叶代码修复 + 单测 + 静态扫描范围）。

- 已闭合：打包态 aux 共享 cwd 由 `<userData>/eureka/aux` 改为 `<userData>/eureka/auxiliary`（常量 `PACKAGED_AUX_CWD_SUBDIR`）；`mkdirSync` 作用于新目录；HSG / CUI 共用；CUI `--data-dir` 仍为安全的 `<userData>/eureka/cui`；dev 路径、spawn 参数/环境、守护语义未改；旧 `aux` 不删除/不迁移。
- 未闭合项：无（本叶范围内）。
- 残余：未打包、未安装、未真机启动验证（按任务约束，仅单测 + 静态检查）；旧 `<userData>/eureka/aux` 内既有数据未迁移（按契约保留）。

## 修改清单

| 文件 | 行 | 修改 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts` | 86-87 | 新增 `PACKAGED_AUX_CWD_SUBDIR = 'auxiliary'` 常量 |
| `cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts` | 229-233 | 打包态 cwd 改用 `resolveEurekaDataSubdir(e, [PACKAGED_AUX_CWD_SUBDIR], getUserDataDir())`；注释说明保留名规避与 HSG/CUI 共用 |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaAuxServices.test.ts` | 83-88 | 新增 `windowsReservedSegments` 检查器（con/prn/aux/nul/com1-9/lpt1-9） |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaAuxServices.test.ts` | 172, 188-223 | 断言更新为 `eureka/auxiliary`；断言旧路径可被检查器命中、新 cwd 无保留目录段、HSG/CUI 共用且 mkdirSync 创建新目录、CUI data dir 为安全 `cui` |

## 测试证据

### 目标 vitest

- 工作目录：`D:\eureka_agent\cherry-studio-v1.9`
- 环境：`EUREKA_PROJECT_ROOT=D:\eureka_agent`
- 命令：

```powershell
& 'D:\eureka_agent\cherry-studio-v1.9\node_modules\.bin\vitest.cmd' run 'src/main/services/__tests__/EurekaAuxServices.test.ts' --project main
```

- 真实结果：`rc=0`
- 汇总：`Test Files 1 passed (1)` / `Tests 14 passed (14)`
- 日志：`test_reports/release_1_0_0_h/aux_cwd/vitest_EurekaAuxServices.log`

### 静态扫描

- 扫描 `cherry-studio-v1.9/src` 下 `.ts`（排除 `__tests__`，共 1016 文件）中的旧 `aux` 打包 cwd 模式：`OLD_AUX_CWD_HITS=0`
- 新 `auxiliary` 命中 3 处：常量定义、注释、`resolveEurekaDataSubdir` 调用
- 日志：`test_reports/release_1_0_0_h/aux_cwd/static_scan.log`
- 范围内其他 `aux` 命中为函数名 / `dispose` 键 / 注释，不是打包运行 cwd 路径；未改范围外文件。

## 可选方案记录

未在 packaged 下追加 CUI data dir 的 `ensureWritableDir`：`<userData>/eureka/cui` 本身不含 Windows 保留目录段，CUI 守护负责其数据/报告落点；按最小改动保持既有 spawn 调用序列。若后续真机发现守护要求父目录预创建，可在 `ensureCui` 内追加 packaged-only `ensureWritableDir(dataDir, mkdirSyncFn)`，不改本次 cwd 修复。

## 回退点

仅回退上述两个源码/测试文件与变更档即可；未触碰 `public/`、`package.json`、版本号、`EurekaInstanceLauncher`、blackbox、dev 启动链。
