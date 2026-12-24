# manifest · r17add_dtotal_child_stop_n21 v1.0.0

```yaml
manifest:
  recipe_id: "r17add_dtotal_child_stop_n21"
  version: "1.0.0"
  applies_to: "F701-a add-on：真实 dev 栈上集群 CHILD 节点 terminate 的 D_total 串行采样（confirm 真实指针点击 -> 目标 child 终态 DOM flip），valid_n>=21 且 p50/p95<300ms；root-stop 严格排除，DOM .click() 仅对照不贡献 KPI"
  phases:
    P0:
      steps:
        - "目标身份三问：核 pid/实际 LISTEN 口 == 栈投影端口 == bridge kernelBaseUrl 端口（B-101）"
        - "端口族对账：runtime_ports_dev-<N>.json / 渲染层 / 主进程 / LISTEN owner（B-88）"
        - "核 /api/health == 200；bridge /healthz kernelChannel == up；agent API 可达"
        - "eureka 态：route 含 #/agents 且 madokaEnabled == true（真实 UI 读回）"
        - "provider/model 三级绑定：seed -> 运行期 agent.model 非空 -> probe（B-103）；model 固定 deepseek-flash"
        - "输入口：可见 textarea>0、send enabled>0、无 error toast；记录 free_mb 与 probe_rss_mb"
        - "墙体校验：--case-wall <=120s（>120 须 --approved-overrun 人类授权引用，否则脚本拒绝执行）；whole<=300s"
        - "任一项不成立 -> BLOCKED，不注入、不判产品红绿"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == PASS（若脚本输出该字段）或 preflight.json.ok == true"
        - "preflight.json.checks 中 page_url_ok/kernel_healthy/bridge_up/bridge_kernel_matches/provider_model_bound/model_is_deepseek_flash/textarea_present/textarea_enabled/eureka_state/avail_ge_6144/rss_lt_1024 全 true"
        - "free_mb >= 6144 且 probe_rss_mb < 1024"
        - "--case-wall <= 120 或 approved_overrun 非空（human-ref 可追溯）"
    P1:
      steps:
        - "同一 case 内循环采样；每 sample：复用仍含 busy child 的树，否则新建会话注入 3-child task 提示词并等 gate"
        - "树 gate：root 存在 + busy child >=1 + nodeCount >=2（root + 至少 1 子；gate 窗口截断该 sample 记 invalid，不凑数）"
        - "目标选择：排除 root/depth0；--target 必须命中一个仍 busy 的 child；否则样本无效（无重试凑数）"
        - "探针先行：click 前安装目标 child 的 MutationObserver（终态 flip）与主进程 terminal capture"
        - "四步真实指针逐项 live：(a) 目标节点点击 -> (b) [data-cluster-action=terminate] 点击 -> (c) terminateModalOpen==true -> (d) [data-terminate-confirm|entry] 确认点击"
        - "每动作后立即读回；任一步缺失即该 sample 无效并记录理由（不补跑同号）"
        - "每次动作/stall 由代码级墙约束：step<=30s / case<=--case-wall / stall==30s"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl", "samples.jsonl"]
      pass_criteria:
        - "samples.jsonl 至少含 1 条真实指针 sample（pointer_mode==real_pointer）"
        - "每条 sample 记录 flow 四步布尔与逐臂证据（ownRect / hit_in_anchor / trusted_n）"
        - "progress.txt 有持续推进行（含 sample.done 与 D_total 字段）"
        - "无静默长跑：stall 30s 即早停"
    P2:
      steps:
        - "器械自检：观测动作发生性 >=1 类（trusted pointer 事件 / DOM flip / 核侧 terminal 行 / 注入回读）"
        - "t_decide = confirm 可信 click 事件的页面时钟（performance.timeOrigin+now；非 wall-clock 代理）"
        - "t_ui = 目标 child 终态 DOM flip（MutationObserver 事件时刻，watch_id=target，不接受 root flip）"
        - "D_total = t_ui - t_decide；t_main 取主进程 terminal frame/record（child-stop 优先级），A_main/B_render 有则记录、无则 null"
        - "identity = |D_total-(A_main+B_render)| <= 2ms"
        - "第二证据源：目标 child 核 truth DB session.terminal count == 1（目标作用域；root count 仅上下文）"
        - "四值归并：前置缺失 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json（fixture-only，不作产品证据）"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.observation_occurred == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE, OBSERVED_ONLY}"
        - "每条 valid sample：flow 四步全 true + real_pointer.trusted_n>=1 + target_terminal_count==1 + t_decide/t_ui 有限 + identity.ok==true"
        - "red_first.json.pair_ok == true（RED >=1 且 error_type==AssertionError；GREEN 全 ok）"
        - "DOM 对照字段 counts_for_user_path==false 且不参与 KPI"
    P3:
      steps:
        - "统计：valid_n / invalid_n / invalid_by_reason / excluded_root_stop_n / excluded_other_n / p50 / p95 / max"
        - "判据：valid_n>=21 且 p50<300ms 且 p95<300ms = PASS；valid_n>=21 且任一超阈 = FAIL；valid_n<21 = UNDECIDABLE(insufficient_valid_samples)"
        - "valid 定义：四步齐 + real_pointer(trusted>=1) + 目标核 terminal==1 + t_decide/t_ui 有限 + identity.ok"
        - "root-stop 样本严格排除出分母并计数（excluded_root_stop_n）；不得重试同号凑 n"
        - "跨 case 聚合：append-only --samples-file；sample_id=batch#case#index 去重；累计到 valid_n>=21 才出 KPI"
        - "确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/）"
        - "写代码级墙实际值：step<=30 / case<=--case-wall / whole<=300 / stall==30"
        - "精确清理：不 spawn 子进程、不重启栈；不复用降级实例；落 orphans.json / resources.json"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json", "summary.json"]
      pass_criteria:
        - "valid_n >= 21"
        - "time_wall：step_s<=30 且 case_s<=120（或 approved 例外） 且 stall_s==30"
        - "orphans.json.orphans == []"
        - "summary.json 含 p50/p95 与逐字结论（未达即 UNDECIDABLE，不美化）"
        - "excluded_root_stop_n 已记录且该类样本不在分母"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 分字段 pointer 证据 + KPI 摘要引用"}
    preflight.json: {phase: "P0", purpose: "前置门 checks 与 provider/资源读数"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐 sample 进度"}
    samples.jsonl: {phase: "P1", purpose: "逐 sample 记录（append-only；D_total/t_decide/t_ui/A_main/B_render/identity/valid）"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数序列与资源门"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单（本 harness 不 spawn 子进程）"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED/GREEN 两跑（fixture-only）"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    summary.json: {phase: "P3", purpose: "this_case 与 batch 统计（valid_n/p50/p95/max/verdict）"}
```
