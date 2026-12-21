# F17 R5 B6 STATUS（对抗验证 + 消融 + 回归 + 双通道闸门；检查点 / 续接点）

> 更新：2026-10-07 01:20（**定稿**：全案判读完成 + s0402 三闸绿 + 证据归档）
> 变更档：`.trae/documents/20261006_模块0_F17R5B6对抗验证.md`
> 设计正本：`.trae/documents/20261006_模块0_F17R5断线自愈与断面续接设计.md` §4.1~§4.4
> 证据：`test_reports/f17_r5/xr/**`（逐案 run+devlog+case json+redfirst+Gates）

## 状态：B6 已完成（全案判读；两项候选缺陷/嫌疑回流主线程）

### (1) 工程过程（按序）

1. Skill `popper-sword-coding` / `s0401` / `s0402` 显式调用。
2. **seq 锚修复**（B2B3 发现③）：`_ps_pre` 快照移至 fire **之前** + 注入轮提交检测提速（1s，不重发 Enter）。
   实测 kill 落点：prompt 行 22:59:56.018 → kill 22:59:57.228（+1.2s，命中核运行期）；
   旧数据（`xr/_pre_fix/`）同锚 +27s（post-turn）——RED 区分力成立。
3. **器械加固**：inject-mode（kill/fakedrop）· second-kill（XR7）· stop-recovery 点击（XR9）· 长提示词轮（XR2/XR7）·
   rc_trace（协调器只读探针）· bar_trace（恢复条 DOM 采样）· console 观测钩子（渲染层 logger 取证）·
   `xr6_bridge_proxy.py`（XR6 故障注入代理：伪成功丢弃第 N 条 prompt + 下游 socket flap 控制面）。
4. **RED 先证**：`b6_analyze.py redfirst` → **6/6 全过**（`xr/_redfirst_final.json`）。
5. **live 逐案**（seq run_b6a~b6h）：XR1 → XR8（首跑跨支线污染作废 → 重跑）→ XR1OFF → XR2（三跑）→ XR7 → XR9 → XR6（三跑）。
6. **判定器校准**（逐案自捉缺陷）：核投影**新→旧序**按 created 归一；DOM textSample 500 字窗被长提示词占满 + 多会话污染 ⇒ 不可靠（降信息项，改 **store 级文本对账** reply_len vs 核记录）；`kill_in_run_window` 记录时机口径改为 dev 日志时间戳独立复算；`recovery_flag_on` 器械门；观测门（snap≥3 或 snap≥1+rc/console）。
7. **s0402 三闸（pnpm 权威）**：renderer R5 套件 56 passed/10 skipped（3 文件）· 浏览器 ConnectionRecoveryBar 3 passed · 主进程 M7 缝 4 passed。
8. **跨支线事件隔离**：共享 submission 账本被 F20 提交 `f20w3b-7b8m9u` 重复 sequence=6 污染（23:01）
   ⇒ 新桥启动即崩；自管桥按 E59 官方口 `EUREKA_SUBMISSION_LEDGER_PATH` 隔离私有账本（**未触碰共享账本**）。

### (2) 交接状态

- **B6 = 已完成**（全案已判）；**未闭合项** = ① XR2 P1 缺陷（修复属 R6 量级，待裁决）② XR6 重复嫌疑（待专案）③ 停止后条行为口径（待确认）。
- 器械就绪状态：seq 锚已修（证据在案）；新增 `recovery_flag_on` 门；XR6 代理（index 版 + 下游 flap 版）验证通过；
  `f17_r5_run_arm.py.b6pre.bak` = 改前快照（回退源）。

### (3) 最终结果（逐案三值 + 证据落点）

| 案 | 三值 | 证据（xr/…） |
|---|---|---|
| XR1 桥杀+核跑完 | **绿**（route=pull-resume；V1 边沿→恢复 0.58s；reply 128==核 128；无重发；帧 1043 有序） | `xr1/**` |
| XR2 桥杀+核 busy | **红（P1 缺陷：终态先行·内容缺口）**：短断窗（kill+0.62s / down 2.5s）核于断窗内完成（1381 字）、终态帧重连后先到 ⇒ success 且 `rl=0`；其余判据（interrupted/无重复/条/续帧轴）全过；另有长答拉回形态一次（1634==1634，`xr/_b6_XR2_longanswer_pullresume_*`） | `xr2_shortdown/**` |
| XR6 核未受理死窗 | **绿**（附嫌疑）：代理丢 r4（dropped=1/flaps=1/GES 断回实测）→ absent → **requeue issued（count=1）** → 第 5 条 prompt 放行（01:03:14）→ 受理 success；核 user==forwarded；**reply 176==2×核 88（重复文本块嫌疑）** | `xr6/**` |
| XR8 正常轮 | **绿**（6/6；无 interrupted/error/重投/恢复动作；条双零；attempts 恒 0） | `xr8/**` |
| XR1OFF 消融 off | **红=期望（R4 K-d 接管）**：D_div error @+42.9s（持久 90.2s）；协调器全旁路；B1/M7 兜底 success @+133.2s | `xr1off/**` |
| XR7 二次打断 | **绿**（两杀两奏；attempts [1,2,3,4] 单调；unreachable→done；有界收敛；第二杀落于已恢复后——时序如实登记） | `xr7/**` |
| XR9 人类停止 | **绿**（点击成功；paused 终态；点击后 0 tick（冻结）；无 adoption；条清除行为登记） | `xr9/**` |

**其他**：RED 6/6（`xr/_redfirst_final.json`）；s0402 三闸（`xr/gates/**`）；
作废/对照记录：`xr/_contaminated_*`（XR8 跨支线污染）、`xr/_b6_XR2_flagoff_*`（旗标残留器械缺陷）、
`xr/_pre_fix/*`（post-turn kill 旧数据）。

### 五行 V1~V5 机判表

| # | 三值 | 摘要 |
|---|---|---|
| V1 立刻重连+断面继续+不完整重发 | **绿** | 0.58s 边沿恢复；核 user==prompt；pull-resume 全文对账 |
| V2 独立状态+条锚点 | **绿** | interrupted 多拍 + bar_trace 命中（observing/停止钮） |
| V3 提示+可打断 | **绿** | XR9 点击→attempt 冻结→paused；条停止后清除（微偏离登记） |
| V4 归因+渲染自愈至一致 | **部分（当前不可判定）** | 归因全谱有案；「本地签名==核签名」级不可得 ⇒ 未机判 |
| V5 无空转+全谱覆盖 | **绿** | attempts 单调有界；XR7 无回卷；12 类 8 有案 4 登记 |

### 遗留与后续输入

- **待主线程裁决**：① XR2 P1 缺陷修复（建议 R6：success 后内容完整性复核触发状态拉平）；② XR6 重复嫌疑专案；
  ③ XR9 停止后条行为口径；④ 跨支线 submission 账本污染（F20 域，建议其修复；否则全机桥重启能力受损）。
- **当前不可判定清单**：V4 签名级对账；XR2 的 busy-续帧形态（模型速度波动未命中——若需补，建议固定慢模型或加长断窗标定）；
  核重启注入（C3）与 reload 保活（C7）延续设计 §4.4 登记。
- **续接入口**：`python b6_analyze.py all`（复判全案）/ `redfirst`；器械复用：`_launch_r5.py run_b6x <tags>`。

### 器械产物登记（全部 test_reports/f17_r5/**）

- 新增：`xr6_bridge_proxy.py`、`b6_analyze.py`、`f17_r5_run_arm.py.b6pre.bak`；改：`f17_r5_run_arm.py`、`f17_r5_seq.py`、`f17_r5_i7check.py`。
- 证据：`xr/xr1|xr8|xr1off|xr2_shortdown|xr6|xr7|xr9/**`、`xr/_redfirst_final.json`、`xr/gates/**`、
  `xr/_pre_fix/**`、`xr/_contaminated_*`、`xr/_b6_XR2_flagoff_*`。
- I7：`i7_checks.log`（pre-readiness / pre-seq2 / post）；共享栈零触碰复核在案；自有口全回收。
