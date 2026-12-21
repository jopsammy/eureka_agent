# f29 WP1 · 通道 A 与静态证据（E1 探测核心 + init 骨架）

> 日期：2026-11-01 · 执行者：f29-WP1
> 三值：**未闭合**（通道 A 绿；通道 B 因挂点缺口 `当前不可判定`，见 `channel_B_status.md`）
> 红先证：**两跑成立**（`probe_core` 72/72 + `probe_realfs` 17/17 = **89/89** 反事实抛 `AssertionError`；GREEN 89/89 通过）

## 一、被测对象与指纹

| 对象 | 路径 | SHA256 |
|---|---|---|
| 探测核心 + hook（产品文件） | `cherry-studio-v1.9/src/renderer/src/hooks/agents/useEurekaProbe.ts` | `BF99EBB2B47F3FED7AFB1FB4A38D6DC1951C574D51FAC775DDBF4ABA007BBF8C` |
| 轻量入口组件（产品文件） | `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaProbeButton.tsx` | `A01E0F6DEC4D6CCDB2FFB3251B90641FB242A43BACFC62956C3C2FAAF6BB7C13` |
| 通道 A 测试（假适配器） | `test_reports/f29/w1/probe_core.test.ts` | `54DC1A1C5897CE7709955D530052672DEE7A0CDBBFE8AE837ACD88BDE01D5C49` |
| 通道 A 附层（真实 fs 回放） | `test_reports/f29/w1/probe_realfs.test.ts` | `2ED4F5A592257363213C20D38BA2F7BA47365316EFC4F0143B59D7828D6085A4` |

- 测试以**相对路径直接 import 产品文件**（不是副本），导入链见 `probe_core.test.ts:11-20`。

## 二、通道 A 结果

| 项 | GREEN | RED（反事实） |
|---|---|---|
| 断言数（`probe_core`，假适配器） | 72 | 72 |
| 断言数（`probe_realfs`，真实 fs 回放） | 17 | 17 |
| 合计 | **89** | **89** |
| 失败数 | 0 | 0 |
| 结论 | 全通过 | **89/89 反事实均抛 `AssertionError`（无恒真判据）** |
| 证据 | `probe_core_green.json` / `probe_realfs_green.json` | `probe_core_red.json` / `probe_realfs_red.json` |

### 2.1 真实 fs 回放（通道 A 附层，**不是**通道 B）

`probe_realfs.test.ts` 用**真实 `node:fs`**（语义镜像主进程 `FileStorage.getFile`：`existsSync -> null`、`statSync -> 元数据`、异常 -> throw）验证：

| 用例 | 断言内容 | 结果 |
|---|---|---|
| `real.*` | 工程根真实现状：`exists` / 六对标物 / legacy 两项 / `root` **与独立 `existsSync` 取证逐项一致** | 绿 |
| `empty-eureka.*` | 真实建临时根 + 空 `.eureka` -> `exists=true` 且六对标物全 false、legacy 全 false | 绿 |
| `ghost-root.*` | 根不存在 -> `degraded:'permission'` 且 `isEurekaMissing=false`（fail-closed） | 绿 |
| `slow.*` | 真实延迟适配器 + `timeoutMs=10` -> `timedOut=true` / `degraded:'timeout'` / 不判缺失 | 绿 |

- 临时目录 `.scratch_probe_root` / `.scratch_missing_root` 用例后即删（无残留，`Get-ChildItem` 复核为空）。

运行方式（`node.exe` 经 Python `subprocess`，单跑 < 10s，远低于 5min 上限）：

```powershell
python C:\Users\jopsa\AppData\Local\Temp\opencode\run_probe_tests.py green
python C:\Users\jopsa\AppData\Local\Temp\opencode\run_probe_tests.py red
python C:\Users\jopsa\AppData\Local\Temp\opencode\run_probe_realfs.py green
python C:\Users\jopsa\AppData\Local\Temp\opencode\run_probe_realfs.py red
```

（两 runner 均为 `subprocess.run([node.exe, tsx/cli.mjs, <test>], cwd=cherry-studio-v1.9)`，env 注入 `EUREKA_PROBE_TEST_MODE` / `EUREKA_PROBE_TEST_OUT`；单跑均 < 10s。）

## 三、覆盖矩阵（判据 -> 用例 -> 结果）

| 判据（f29 FC1 / 委派书 §4） | 用例 | GREEN | RED |
|---|---|---|---|
| 有 `.eureka` -> `exists=true` + 六对标物齐 | `all-present.*` / `real.*` | 通过 | 抛 AssertionError |
| 无 `.eureka`（根可达）-> 明确缺失 | `eureka-missing.*` | 通过 | 抛 AssertionError |
| **六对标物逐项独立断言** | `pair-matrix.{rules,skills,agents,specs,config,documents}`（6 例 x 2 断言） | 通过 | 抛 AssertionError |
| legacy 两目录独立 | `legacy-trea-only.*` | 通过 | 抛 AssertionError |
| **timeout 负例 -> `degraded:'timeout'` 且不误判缺失** | `timeout.*`（含 `isMissing=false`） | 通过 | 抛 AssertionError |
| **permission 负例（`.eureka` / 单对标物 / 工程根）** | `permission-eureka.*` / `permission-pair.*` / `permission-root.*` | 通过 | 抛 AssertionError |
| init 骨架规划（8 目录 + `.gitkeep`） | `skeleton.*` | 通过 | 抛 AssertionError |
| init **不建 `specs`/`documents`**（f25 双写防护） | `skeleton.excludes-specs-documents` | 通过 | 抛 AssertionError |
| init dryRun 零写 | `init-dryrun.*` | 通过 | 抛 AssertionError |
| init 真实写（8 mkdir + 8 write） | `init-writes.*` | 通过 | 抛 AssertionError |
| **拒绝路径零落盘**（`..` 遍历 / 相对路径 / 无写适配器） | `init-refuse-*` / `init-no-write-adapter.*` | 通过 | 抛 AssertionError |
| 部分失败如实登记（不假成功） | `init-partial.*` | 通过 | 抛 AssertionError |
| `isEurekaMissing` 真值表 | `isMissing.*`（4 例） | 通过 | 抛 AssertionError |

## 四、器械自检（观测动作确实发生）

| 自检项 | 证据 |
|---|---|
| 被测模块真实导入 | 测试 import 产品文件相对路径；类型/导出一致（`EUREKA_PAIR_KEYS` 等） |
| **探测动作确实发生**（非空跑） | `eureka-missing.probesEurekaPath` = true：断言适配器 `stat` 调用列表含 `<root>/.eureka` |
| 调用次数可机判 | `init-writes.mkdirCalls=8`、`init-writes.writeCalls=8`、`init-refuse-*.mkdirCalls=0` |
| 判据非恒真 | RED 跑 89/89 反事实抛 `AssertionError`；`red.not-red` 清单为空（`probe_core_red.json` + `probe_realfs_red.json`） |
| 真实磁盘一致性（独立取证） | `real.pairs` 的期望值由**另一条独立路径**（`existsSync('.eureka/<key>')`）算出，与 `probeEureka` 结果逐项比对；非同一来源自证 |
| 计时观测 | `timeout.elapsed-bounded < 1500ms`（实测约 10-20ms 量级；判据只给上界，非性能断言） |

## 五、L0 静态片（typecheck:web）

- 命令：`node tsgo.js --noEmit -p tsconfig.web.json --composite false`（cwd = `cherry-studio-v1.9`；经 Python `subprocess`；单腿 < 300s）。
- 结果：`RC=2`，**总错误 2 条，均与 WP1 无关**（他支线测试文件）：
  - `src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx(17,10)` — `clusterIso` 无导出 `ISO_DEPTH_FACTOR`
  - 同上 `(17,28)` — 无导出 `ISO_SLOT_FACTOR`
- **本 WP1 两文件错误数 = 0**（`grep "useEurekaProbe|EurekaProbeButton"` 命中 0）。
- 全量日志：`test_reports/f29/w1/typecheck_web.log`。
- 归因声明：该 2 条为**他支线（`clusterIso` 消费方）既有红**，非本批引入；本批不修改该文件（不在写面）。
- 附加 lint（本批两文件）：`oxlint <两文件>` = **0 warnings / 0 errors**（102 rules，1.5s；经 Python -> node 调 `oxlint` 入口）。

## 六、产品侧落盘（init 骨架，本仓实测）

| 目录 | 内容 | `.gitkeep` 字节 |
|---|---|---|
| `.eureka/config/` | `.gitkeep` | 0 |
| `.eureka/schema/` | `.gitkeep` | 0 |
| `.eureka/interface_stub/` | `.gitkeep` | 0 |
| `.eureka/config_template/` | `.gitkeep` | 0 |
| `.eureka/pre_generated_mock/` | `.gitkeep` | 0 |
| `.eureka/global_mock/` | `.gitkeep` | 0 |
| `.eureka/dependencies/` | `.gitkeep` | 0 |
| `.eureka/test_cases/` | `.gitkeep` | 0 |

- `.eureka/config/settings.json` **不存在**（本批不写配置实体；settings 归 WP5）。
- **未创建** `.eureka/specs` / `.eureka/documents`（f25 并行在建）：目录创建时间取证 —
  本批 8 目录 `CreationTime = 2026-11-01 20:50:07`；`specs = 20:39:29`（早于本批）、`documents = 21:21:08`（晚于本批）→ **归属可区分，无双写**。
- 证据：`test_reports/f29/w1/skeleton_manifest.md`。

## 七、未闭合项

1. **通道 B 未执行**（挂点缺口）→ `当前不可判定`（`channel_B_status.md`）。
2. **工程根解析通道缺失**（gap audit G-1）→ `root` 只能由宿主注入。
3. **`file.get` 无法区分 ENOENT 与父目录 EACCES**（gap audit G-2）→ 已用「根可达性 + `.eureka` 双层」+ `degraded` 兜底；真机 permission 场景未活测（不伪造）。
