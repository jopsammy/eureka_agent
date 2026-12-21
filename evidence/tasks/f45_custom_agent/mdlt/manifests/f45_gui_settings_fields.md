# manifest · f45_gui_settings_fields v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。`--mdlt-gate hard` 结构可解析（recipe_id/version/applies_to/phases{P0..P3}/evidence 齐备）。
> 未执行：本 recipe 尚未在任何真实 dev 实例上跑过；结论 = `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。
> 逐项覆盖清单模板见 `../coverage/settings_page_coverage.md`。

```yaml
manifest:
  recipe_id: "f45_gui_settings_fields"
  version: "1.0.0"
  applies_to: "验证 GUI /settings/agents 自定义代理设置页每个字段/选项/按钮可用（新建/编辑/删除、name/description/prompt、锁模型+思考档位、工具多选、mode、空态/错误/确认/i18n/aria），oracle = save_status + GET 回读 + 文件内容 + 重进持久化"
  phases:
    P0:
      steps:
        - "目标身份：kernel_instance.json pid/actualPort == LISTEN owner == bridge kernelBaseUrl 端口（B-101）"
        - "端口对账：runtime_ports_dev-N.json(ports.cdp/ports.vite) / 渲染层 apiServerActualPort / 主进程 getStatus / 实际 LISTEN owner（B-88）"
        - "CDP 端口注入：F45_CDP_PORT/F45_VITE_PORT 或 EUREKA_SPECTRUM_OFFSET（禁硬编码 9413/5253）"
        - "GET /health 与 /v1/agents 均 200（带 x-api-key）；provider apiKey present 且 eureka agent 存在（B-103）"
        - "route 进入 /settings/agents；确认页面根锚点命中 > 0；记录空态（无自定义 agent）"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024"
      evidence: ["preflight.json", "settings_fields.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "cdp/vite 端口来源可复算（env 或 runtime_ports_dev-N.json），非硬编码"
        - "route==/settings/agents 且页面根锚点命中 > 0"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "逐控件按覆盖清单驱动：新建（+各类必填/可选字段）→ 编辑 → 删除（含确认/取消）"
        - "每个字段跑正常/非法/边界三态；每个下拉列出实际选项并逐一选择；工具多选勾选/取消"
        - "每次动作后立即读回 DOM/store/save_status；无预期变化记 step_timeout 并早停（B-86）"
        - "保存后 GET 回读 + 读 .eureka/agents/<id>.md 文件内容 + 重进页面验证持久化"
        - "真实指针路径：Input.dispatchMouseEvent + elementFromPoint 遮挡检查（B-95）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "覆盖清单每个控件至少执行一次且 readback 成功"
        - "step_timeout 计数 == 0"
        - "progress.txt 持续输出（时间戳 + elapsed）"
    P2:
      steps:
        - "器械自检：真实指针事件 trusted + elementFromPoint 命中 self + 读回变化（至少一类成立）"
        - "逐控件四值：save_status / GET 回读 / 磁盘 md 内容 / 重进持久化 四联一致"
        - "空态/错误/确认/i18n/aria 逐项判定；非法输入须被拒且有可行动错误"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "settings_fields.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "每控件 oracle 四联一致（不一致 => FAIL 带差分）"
        - "red_first.json：RED>=1（AssertionError）且 GREEN>=1 且全 ok"
    P3:
      steps:
        - "证据目录 run-scoped 唯一（<evidence_root>/<stamp>_<pid>__f45_gui_settings_fields/），无跨 run 覆盖"
        - "写代码级墙实际值 step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：按本实例 PID/端口 owner；不按名、不树杀他路、不碰共享核/桥（B-87）"
        - "落 orphans.json / resources.json 收尾读数"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
        - "phases.jsonl 四行齐且 t1 >= t0"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门与端口来源"}
    settings_fields.json: {phase: "P1/P2", purpose: "逐控件四联 oracle 原始读数"}
    result.json: {phase: "P2", purpose: "四值 verdict/checks"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED/GREEN 两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    progress.txt: {phase: "P1", purpose: "心跳"}
    stdout.log: {phase: "P1", purpose: "stdout"}
    stderr.log: {phase: "P1", purpose: "stderr"}
    time_wall.json: {phase: "P3", purpose: "代码级墙"}
    orphans.json: {phase: "P3", purpose: "孤儿清单"}
    resources.json: {phase: "P3", purpose: "RSS/avail"}
```
