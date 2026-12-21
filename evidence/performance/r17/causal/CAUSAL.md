# R17-A · W3 因果（停止语义 → 终态可见性）

## 1. 主链（有证据）

| 环节 | 证据 | 结论 |
|---|---|---|
| root 无集群 terminate 动作 | `w3-p02-c2.root_terminate_affordance.count=0`；`w3-a02-child` 同 | root == 主会话，root 节点不提供 `[data-cluster-action="terminate"]` |
| root-stop（输入栏 pause）触发 stop-all | `pause_present_at_gate=true`、`pause{ok:true,t_stop}`；root `session.terminal{count=1,reason=interrupted,terminal_seq=12}` | 停止动作真实发生，终态事实 exactly-once |
| **root 节点无终态 DOM** | `dom_flip.root=false`；MO 建立（hits=1、mut>0）；12s 窗口内 root 从未进入 `cancelled/failed/terminated` | **根因：产品渲染语义不含 root 终态**（非器械假红） |
| 终态可见性落在子节点 | 子节点 `flips` 命中（+690.1ms），`flip_count=1` | root-stop 的「树终态可见」= 在跑子节点翻转 |
| child-stop 有完整终态链 | `w3-a02-child`：confirm → target `session.terminal{count=1,interrupted}` → MO flip（+436.2ms） | 节点级终止是**可测**语义（但非产品 KPI） |

## 2. 因果判断

1. **KPI 与产品语义不一致**：spec §3 把「点击停止 → 集群树终态 DOM」固定为 root-stop；但 root 不渲染终态 ⇒ 该口径在本产品上**结构性无值**。
   选择项（需人类裁决）：
   - (a) `t_ui` 改定义为「首个在跑子节点终态可见」（本轮派生值 690.1ms，n=1）；
   - (b) 改定义为「树收起/回合切换可见」；
   - (c) 产品给 root 节点增加终态标记（产品改动）。
2. **性能**：即便采用 (a) 或 child-stop 口径，样本均 >300ms（690.1 / 436.2ms）。当前主要构成 = ingress（185–411ms）+ render→DOM（251–279ms）。
3. **C2**：C2 影响的是订阅/通知路径（per-node vs 全局），本轮未取得 paired，**不得**断言其对 `D_total` 有/无增益。

## 3. 反例排除（红归因锚）

- 不是「观察动作未发生」：reload 自检、MO hits>0、terminal ingress=1、PID/端口 owner 一致。
- 不是「未点击」：`t_stop` 非 null，且 truth DB 有 1 条 `session.terminal`（子/根各自 1）。
- 不是「终态未到」：`eureka:cluster-terminal` 事件在 +411–412ms 已到渲染层。
- 唯一失败点 = **root 节点的 DOM 状态集合不含终态**（`data-cluster-state` 观测）。

## 4. 证据

`w3-p02-c2/paired_stop.json`（root_mapping、pause、terminal、flips、read.evt、root_terminate_affordance）；
`w3-a02-child/child_stop.json`（confirm、terminal_subject.is_child=true、flips、dom_flip.target=true）。
