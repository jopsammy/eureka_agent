# Phase B 组级契约（红队 lead 冻结 v1）

- 冻结代码：`modules/模块i_EurekaProkaryon/session/execution.py` sha256=`D6B34A1C1737CFFC8BD549A80B70A4C4E12EB6C26A48F4CB4D0DB49733CC9A57`（每 arm 启动前复验；不等 ⇒ `code_moved` 停手）。
- 证据根：`test_reports/f701a/lease_redteam_20261127T114213Z/phaseB/`
- 每 arm 一目录：`phaseB/<arm>/`，必含 `cmd.json`、`result.json`、`verdict.json`、`timing.log`、`events.jsonl`、`lease.json`、`sha_before_after.json`；故障注入臂另存 `stderr_probes.log`。
- 四值：`PASS`(修复可抵御) / `FAIL`(打穿，缺陷) / `BLOCKED(理由)` / `UNDECIDABLE`。每判据必须有反事实或阴性对照，否则 `UNDECIDABLE`。不得把 rc=0 / 过程码当判定，不得把超时写成 PASS。

## 端口分配（互不重叠；启动前 FREE 复验）

| 归属 | 端口 |
|---|---|
| Leaf A（B1/B5） | 专用核 23554；fake provider 23555（仅 B5 备用） |
| Leaf B（B2/B3/B4） | shard 23556；独立 WriteGateway 23557；故障 proxy 23558；fake provider 23559 |
| Leaf C（B6 dev offset21） | vite 5194 / cdp 9354 / api 23354-23355；专用核 23560 / bridge 8871 / HSG 8872（若 start_dev 自选则以其运行时为准） |

## 全局硬边界

- 共享面 **绝不触碰**：核 23336（当前 owner 4556）、bridge 8770（28544）、HSG 8779（27472）、human Cherry 23333（32644）；只在开始/结束核对 owner，变化只如实记录。
- 只按自身 PID 树清理（`taskkill /PID <pid> /T /F`）；子进程无窗 `0x08000000`；`avail≥6144MB`；单次执行 ≤5min；并发实例 ≤2。
- 只读生产源码；消融/故障只能作用在证据目录内的副本或外部进程，**禁写 `modules/**`、`.trae/**`、`public/**`**。
- 真模型：模型 ID 固定 `deepseek-flash`（经 `EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash` + 生产 `contracts/provider_contract.json`）；密钥用 `start_dev.read_provider_config()` 进程内注入，**不打印、不落盘、不进 cmd.json**。禁用其它模型。

## Arm 判据摘要

- **B1** 真 provider 单回合单段阻塞 35–45s（bash `ping -n 40 127.0.0.1`），n≥2：`terminal.completed`、tool.call/tool.result 成对、`part.text` 有内容、`lease_expired=0`、lease span>30000；阴性对照 = 同核一个短回合正常完成。
- **B2** 对执行进程（shard）做可控暂停 > TTL 再恢复：预期 **fail-closed 可见**（terminal 非 completed / lease_lost 可辨）；若出现静默无终态或丢写无痕 = FAIL。阴性对照 = 短暂停（< TTL−margin）仍正常完成。
- **B3** proxy 令 renew 连续失败 k=1,2,3,5（非 STALE 瞬时码）后放行：k 小应恢复续拍、turn 完成、lease span>30000；持续失败至过期后应 fail-closed 可见；不得静默停跳。记录 `lease.renew_failed`/`lease.lost` 探针（shard stderr 直采）。阴性对照 = 无注入正常完成。
- **B4** 租约到期瞬间 reclaim（acquire+写 idle）与在飞 turn 终写并发（n≥5 trials）：不得 idle 与 assistant 并存、不得重复 terminal、不得丢 terminal；给事件 seq 时序。阴性对照 = 无注入不触发 reclaim。
- **B5** 同核两会话（一 40s 阻塞 + 一普通）：普通会话不被饿死、两会话终态各自正确；`lease_heartbeat_lock_timeouts` 若外部不可观测 → 该子项 `UNDECIDABLE`（不得伪造）。
- **B6** dev 实机（offset21，full 隔离）：CDP 驱动长阻塞回合，判据以**核 truth** 为准（terminal completed + lease_expired=0）；渲染可见性单列，不与 G20/H1/H2 混判。dev 起不来 ⇒ `BLOCKED(理由)`，不得用核级冒充 dev。

## 写面

可写：`test_reports/f701a/lease_redteam_20261127T114213Z/phaseB/**`、`test_reports/instances/OFFSET_REGISTRY.md`（仅 lead 追加）。其它一律禁写。
