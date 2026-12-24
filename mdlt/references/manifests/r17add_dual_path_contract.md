# manifest · r17add_dual_path_contract v1.0.0

```yaml
manifest:
  recipe_id: "r17add_dual_path_contract"
  version: "1.0.0"
  applies_to: "R17 双路径取证契约自检（无 CDP）：旧口径把 DOM click 结果当真实路径结论必须 RED；新口径 real_pointer / dom_click 分标签、各自 verdict、DOM 永不升级 case PASS"
  phases:
    P0:
      steps:
        - "确认本 recipe 为离线静态契约 case：不连 CDP、不读写产品/核/桥；前置即「契约定义可导入」"
        - "导入 r17add_lib（dual_click / case_verdict / check_collision）与 r17add_selftest，捕获导入错误"
        - "记录 free_mb / rss_mb 与环境（不具阻断性，仅登记）"
        - "任一项无法成立 -> BLOCKED（器械/路径问题），不得判产品红绿"
      evidence: ["cmd.json", "progress.txt", "phases.jsonl"]
      pass_criteria:
        - "r17add_lib 与 r17add_selftest 均可导入（无 ImportError/SyntaxError）"
        - "case 进程 RSS < 1024MB"
    P1:
      steps:
        - "执行 RED 组：legacy 把 DOM 臂的成功当作用户路径结论 -> 断言式守卫必须抛出 AssertionError"
        - "执行 RED 组：legacy 同控件双激活（无 collision guard）-> 不变量断言必须抛出 AssertionError"
        - "执行 GREEN 组：real PASS -> case verdict PASS 且 basis==real_pointer"
        - "执行 GREEN 组：dom-only PASS -> case verdict 不是 PASS（OBSERVED_ONLY）"
        - "执行 GREEN 组：dual 记录 real/dom 字段分离 + ownRect/hit.inAnchor 保留"
        - "执行 GREEN 组：check_collision 同控件 both 默认 BLOCKED、显式 allow 时放行"
        - "每个检查立即记录 name/ok/error_type，无观测即停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "RED 条数 >= 1 且每条 error_type == \"AssertionError\""
        - "GREEN 条数 >= 1 且全部 ok == true"
        - "无检查抛非 AssertionError 的意外异常"
    P2:
      steps:
        - "器械自检：确证断言确实执行（RED 的 error_type + GREEN 的显式返回），不得以 rc=0 代替"
        - "归并四值：gates 全真 -> PASS；自检成立但某不变量不满足 -> FAIL"
        - "记录 dom_never_passes_case / collision_guard_live 两个独立 check"
      evidence: ["result.json", "red_first.json", "selfcheck.json"]
      pass_criteria:
        - "selfcheck.json.observation_occurred == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "checks.red_all_assertionerror == true 且 checks.green_all_ok == true"
        - "checks.dom_never_passes_case == true 且 checks.collision_guard_live == true"
        - "red_first.json: RED >= 1（error_type=AssertionError）且 GREEN >= 1 且全 ok"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/），禁跨 run 覆盖"
        - "写代码级墙实际值：step<=30 / case<=120 / whole<=300 / stall==30"
        - "核对 phases.jsonl 含 P0/P1/P2/P3 四行且时间单调"
        - "无子进程/端口占用需清理，仍写 orphans 空清单"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 stall_s==30 且实际耗时 <= case_s"
        - "orphans.json.orphans == []"
        - "phases.jsonl 四阶段齐备"
  evidence:
    result.json: {phase: "P2", purpose: "四值 verdict / checks / basis"}
    preflight.json: {phase: "P0", purpose: "静态前置（导入/资源）记录"}
    red_first.json: {phase: "P2", purpose: "RED / GREEN 两跑明细"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（断言确已执行）"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单（应为空）"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    progress.txt: {phase: "P1", purpose: "逐检查进度"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
```
