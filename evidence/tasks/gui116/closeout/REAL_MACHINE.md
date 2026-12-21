# GUI-116 真机复验证据（dev-96 · 2026-11-27）

## 判定

**PASS** —— 真机 CDP 点击 `[data-testid="ide-panel-session-diff"]`，有改动时弹层出现且 `diffNodes>0`：

| 场景 | diffPath | diffNodes | insertions/deletions/changes | Monaco diff lines |
|---|---|---|---|---|
| 深层 added（`modules/模块i_EurekaProkaryon/modules/模块8_IDE协同面/gui116_probe.txt`） | 命中该路径 | 22 | 2 / 1 / 1 | 3 |
| 深层 modified（`modules/模块8_IDE协同面/gui116_probe.txt` V1→V2） | 命中该路径 | 24 | 1 / 1 / 1 | 3 |

## 前置（器械自检）

- 实例：offset 96（tag=dev-96），vite 5269 / cdp 9429 / api 23429-23430；共享 kernel 23336 / bridge 8770；`start_dev --json` status=ready。
- 会话：新建 eureka 会话 `session_1795792647482_wa7c62rfk`。
- 基线 manifest（prompt #1 后）：
  - `files=12000`、`truncated=true`、`root=D:/eureka_agent`
  - `modules entries=1952`
  - 探针条目：`D:/eureka_agent/modules/模块8_IDE协同面/gui116_probe.txt`（size=18, hash=ded31e…）
  - 内容快照：`<baselineId>/D/eureka_agent/modules/模块8_IDE协同面/gui116_probe.txt` = `GUI116-PROBE-V1`
- 改动来源：prompt #2 由真实 agent bash 工具产生深层新增文件；modified 场景为 V1→V2 工作区改动。

## 原始证据

- `run-20261127T152037Z/measure.json`：首次点击（listCount=10、可对比 3、diffNodes=22、diffPath=kernel_instance.json）
- `run-20261127T152037Z/measure_probe.json` + `diff_probe_open.png`：点击深层 added 条目 → diffPath 命中、2/1/1
- `run-20261127T152331Z/measure_modified_probe.json` + `diff_modified_probe.png`：点击深层 modified 条目 → diffPath 命中、1/1/1、listCount=12
- 截图：`diff_click.png` / `diff_probe_open.png` / `diff_modified_probe.png`

## 清理

- 探针文件（原始 + agent cwd 侧新增）已删除；
- `start_dev --stop --offset 96`：killed child 19388 / dev 40700；本实例 5269/9429/23429/23430 全部 FREE；
- 共享 5173/9333/23333/23336/8770/8779 未触碰。
