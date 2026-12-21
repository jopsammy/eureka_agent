# 1.0.0-g X6 打包 skill 更新证据

- 角色：X6 打包 skill 维护叶（general 新会话）
- 约束：仅写 `.opencode/skills/X6-eureka-packaging-intent/SKILL.md`、`.trae/documents/20261215_模块0_打包意图skill.md` 与本证据目录；未运行构建/测试/打包/安装；未改其它文件。
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）已在节点显式加载。

## 变更落点

| 文件 | 变更 |
|---|---|
| `.opencode/skills/X6-eureka-packaging-intent/SKILL.md` | §1 新增 I-24；§2 新增 A38；§3 追加 2026-12-20 21:46 实况条；§4.4 新增 item 18；§5 新增 P-52；§6.2 追加 changelog 行 |
| `.trae/documents/20261215_模块0_打包意图skill.md` | 追加 2026-12-20 21:46 维护记录 |

## 自证

- SKILL.md 行数：497（≤500；LF 计数，Python 读取 497 个 `\n`，bytes 约 186KB）。
- 自证 grep 检查项：`1.0.0-g` / `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` / `instances` / `EUREKA_CACHE_DIR` / `366.46`。
- 结果：五项均命中（见下表）；六万六千余秒错误串已零命中（见更正记录）。

| 检查串 | SKILL.md 命中次数 |
|---|---|
| `1.0.0-g` | 13 |
| `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` | 10 |
| `instances` | 6 |
| `EUREKA_CACHE_DIR` | 6 |
| `366.46` | 6 |

## 1.0.0-g 事实摘要

- 实机点「拉起多开实例（浅隔离，新窗口并行）」报 `EUREKA_SPAWN_UNSUPPORTED_PACKAGED`：旧 H2 打包态 preview/spawn/awaitReady 全阻断（dev 用 `start_dev.py` + test_reports）。
- 1.0.0-g 打包 regular 多开：`EurekaInstanceLauncher` 用 `process.execPath` args[] 新窗口；child userData `<parentUserData>/instances/dev-<offset>`；child env 清全部 `EUREKA_*`/`XDG_*` 后设 `EUREKA_CACHE_DIR=child`、`EUREKA_SPECTRUM_OFFSET`、`EUREKA_INSTANCE_TAG=dev-N`、`EUREKA_API_PORT=23333+offset`、`EUREKA_IS_PACKAGED=1`；只恢复共享面 kernel/bridge/provider/anchors 路径+实际桥口/核口；其余由 child `packagedBootstrap` 在 child userData 派生；seed `<child>/eureka_config_seed.json`、log `<child>/instance_launch.log`、runtime_ports `<child>/eureka/runtime_ports.json`；awaitReady 轮询 child runtime_ports.api LISTENING；打包路径零 test_reports；self-iteration 打包仍拒绝；UI packaged 预览文案；dev 路径不变。
- 打包：`pnpm pack:win:x64` 本轮耗时 **366.46s**（约 6 分 6 秒；attempt1 mtime 21:40:46→21:46:57；rc0，无 7za 错误；不可套用通常 ~300s 估计；timeout 需覆盖）；preflight 332/0/0；setup 806,536,321B mtime 2026-12-20T21:46:57 sha256 `e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad`；旧 f 归档 `dist_1.0.0-f_archive`。
- 验证：main vitest 7 files/115 passed（需 `EUREKA_PROJECT_ROOT=D:\eureka_agent`；裸 cwd 缺 `start_dev.py`/`test_reports/lib` 仅 4 files/6 tests ENOENT，不是产品失败）；renderer 2 files/17；独立报告 `release_1_0_0_g/final_verify/REPORT.md`。
- FINDINGS：未真实启动打包 app 新窗口、env 继承非 EUREKA/XDG 变量（`ELECTRON_RUN_AS_NODE`/`NODE_OPTIONS`）、预览桥固定 base vs 实际口、awaitReady 无 pid/新鲜度绑定、in-flight exit 不清、madoka 门控、测试 root 前置；目标机安装/首启/多开实机未验。

## 更正记录（2026-12-20）

- 笔误更正：原文误写打包耗时为六万六千余秒级错误数字（原「异常长」表述一并去掉）。据 `pack_meta.json` 实测 attempt1 `elapsed_s=366.46`（mtime 21:40:46→21:46:57，约 6 分 6 秒），不是六万六千余秒。
- 更正落点与替换处数：
  - `.opencode/skills/X6-eureka-packaging-intent/SKILL.md`：6 处「本轮耗时异常长 **<错误数字>**」→「本轮耗时 **366.46s**（约 6 分 6 秒；attempt1 mtime 21:40:46→21:46:57）」；行数仍为 497（≤500）。
  - `.trae/documents/20261215_模块0_打包意图skill.md`：1 处耗时表述 + 1 处自检串改名（错误串 → `366.46`）+ 追加本更正条。
  - 本 REPORT.md：2 处耗时/自检表述更正 + 本更正记录。
- 核对结果：三文件 grep 六万六千余秒错误串均 0 命中。
