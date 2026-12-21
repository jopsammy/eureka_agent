# 组级基线契约 v1 —— 看护机制考古与覆盖度审计

> 中层（group lead）冻结。所有叶必须按本文件的词表与表结构产出，便于中层收口拼接。
> 冻结时间：2026-11-20。只读审计，不改代码/配置/锚点/进程。

## 0. 任务目标（人类原话）

> 「看护问题我记得很早之前桥和核的问题我都裁决过，桥和核都应该有机制可以自己复活的鲁棒性。但时间太久了我已经忘了到底是在脚本里看护的，还是桥核自身的机制自看护的复活机制。但现在桥和核实际上都是新的。你的建议是什么？」

必须回答：① 原始裁决原文（谁/何时/裁了什么/落在哪）；② 裁决指定哪一层承载复活；③ 今天的「新核 / 新桥」是否仍在该机制覆盖内。

## 1. 复活机制的四层词表（冻结，不得自造第五层）

| 层代号 | 名称 | 定义 |
|---|---|---|
| **L-SCRIPT** | 脚本看护 | 由 `start_dev.py`（或其拉起的 supervisor 类）在**启动编排进程内**负责发现与重启 |
| **L-GUARD** | 独立 guardian 进程 | 独立常驻进程（`*_standalone.py` / `*_guardian.py`），脱离 dev 栈生命期，经 lease/sidecar 唯一写权看护 |
| **L-INNER** | 组件内置自愈 | 组件自身内部实现（如核的 supervisor / 自重启线程 / systemd 式机制），外部无 guardian |
| **L-ATTACH** | 消费方 attach-only（非复活层） | 只读 lease/sidecar 做寻址，**不承担**发现与重启；用于标注「误以为是看护其实只是寻址」 |

> 重要区分：`L-ATTACH` 不是复活机制。凡结论说「X 由 lease 覆盖」，必须明确 lease 的**写方**是谁（写方才可能有 L-GUARD 能力）。

## 2. 覆盖对象清单（冻结 id）

| id | 对象 | 默认端点/形态 |
|---|---|---|
| `OBJ-KERNEL-OPENCODE` | opencode serve 核（旧核路径） | canonical 4096，回退 4096..4115 |
| `OBJ-KERNEL-PROKARYON` | prokaryon 核（新核，2026-11-17 起默认） | `modules/模块i_EurekaProkaryon/session/server.py --port 23336` |
| `OBJ-BRIDGE` | U0 桥 | 8770 |
| `OBJ-HSG` | HSG（`ensure_hsg_start`） | 见 start_dev |
| `OBJ-HANG` | 挂起守卫对象（f34） | 见 f34 |

## 3. 复活链四环节（冻结，缺任一即「链路不完整」）

对每个覆盖对象，必须逐环节给出证据，缺环明确写 `缺`：

1. **发现 detect** —— 谁、以什么周期/事件发现「不在了/不健康」；
2. **判定 judge / ownership 判据** —— 凭什么认定「这是我该管的那个进程」：进程名 / cmdline 子串 / 端口 owner / lease pid / 指纹；**必须逐字引用谓词代码或原文**；
3. **动作 restart** —— 具体命令/函数，重启后是否重新登记；
4. **登记 register** —— lease（`kernel_instance.json`）/ sidecar（`bridge_instance.json`）/ 日志 / 台账路径。

## 4. 证据分级（强制标注）

- 【已证实】= 附 `file:line` 或逐字原文引用 + 路径；
- 【推断】= 由已证实事实推出但无直接证据；
- 【当前不可判定】= 观测未发生 / 器械不成立 / 证据缺失。
禁止把推断写成已证实；禁止用「应该 / 大概」充当证据。

## 5. 叶产出表结构（冻结）

叶-1（历史）：
```
| # | 裁决日期 | 裁决人/批准人 | 原文关键句（逐字） | 落点文件:行 | 指定承载层(L-SCRIPT/L-GUARD/L-INNER) | 覆盖对象 |
```
附：每条裁决的「原文上下文摘录」（≥3 行原文，证明不是断章取义）。

叶-2/叶-3（实现）：
```
| 机制文件 | 覆盖对象 | 发现方式 | ownership 判据（逐字） | 重启动作 | 登记落点 | 是否支持 prokaryon | 备注 |
```
另需单列：**文件内的「盲区声明」**（代码自身写的 TODO/已知不覆盖，逐字引用）。

叶-4（运行态）：
```
| 对象 | 监听端口 | 端口 owner PID | 进程 cmdline 摘要 | 是否有对应 guardian 进程 | lease/sidecar 文件内容摘要 | 结论 |
```

## 6. 边界（硬）

- 只读。**禁止** kill / 启动 / 重启 / 改任何文件（除非在自己的 `test_reports/guardian_audit/leafN_*.md` 产物内）。
- 允许的只读命令：`Get-Process` / `Get-CimInstance Win32_Process` / `Get-NetTCPConnection` / `netstat -ano` / `Get-Content` / 读文件。**禁止** `Stop-Process` / `taskkill` / 任何写操作到工程文件。
- 脚本 timeout ≤120s，禁无界循环，禁 `sleep N` 长循环。
- **中文编码注意**：PowerShell 控制台输出可能是 GBK 乱码；读中文内容一律用 Read 工具（不要用 `Select-String` 后打印中文行）。

## 7. 关键待答问题 → 叶映射

| 问题 | 归属叶 |
|---|---|
| A1「核自我复活」原始裁决是 f36 D15 还是更早？原文/批准人 | 叶-1 |
| A2「桥自我复活」原始裁决 = W10-5 / episode B 方案 (b)？原文/时间 | 叶-1 |
| A3 两次裁决分别指定哪一层承载 | 叶-1 |
| B4 `kernel_guardian.py` ownership 判据？认不认 prokaryon 23336 | 叶-2 |
| B5 `u0_kernel_standalone.py` 给哪个核用？有无 `--backend` | 叶-2 |
| B6 `u0_bridge_standalone.py` / `bridge_guardian.py` 复活机制；是否在运行 | 叶-3（机制）+ 叶-4（在跑否） |
| B7 `start_dev.py` 的 `BridgeGuardian`/`SharedBridgeSupervisor` 与 standalone 是同一套还是两套？会否打架 | 叶-3 |
| B8 `f34_hang_guard_standalone.py` 覆盖什么、判据是什么 | 叶-2 |
| C9 prokaryon 23336 / 8770 分别被哪条覆盖；缺口（发现→判定→重启→登记） | 中层汇总（叶-2/3/4 供证） |
| C10 假覆盖（只认 opencode / standalone 未启用 / 只看端口不看写平面） | 叶-2 + 叶-3 + 叶-4 |

## 8. 交付

每个叶写自己的 `test_reports/guardian_audit/leafN_<topic>.md`，并在最终回复中给出 ≤40 行摘要（含表 + 关键 file:line）。
