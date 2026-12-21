# M2-popper-sword-coding — 31 cases distribution

- total: 31  | trigger: 16  | not: 15
- len_bucket (all): {'long': 4, 'short': 11, 'medium': 16}
- len_bucket (trigger): {'long': 3, 'short': 4, 'medium': 9}
- len_bucket (not): {'short': 7, 'medium': 7, 'long': 1}
- domains (24): {'bridge': 1, 'infra': 1, 'api': 2, 'testing': 4, 'governance': 2, 'timing': 1, 'database': 1, 'rules-engine': 1, 'ipc': 1, 'verification': 1, 'concurrency': 1, 'rate-limit': 1, 'state-machine': 1, 'payments': 1, 'ui': 1, 'agent': 3, 'chat': 1, 'lang': 1, 'backend': 1, 'ops': 1, 'frontend': 1, 'benchmark': 1, 'misc': 1, 'devops': 1}

| id | category | domain | expected | len | bucket | task |
|---|---|---|---|---|---|---|
| M2-T01 | cross-process | bridge | trigger | 60 | long | 我们的桥接服务在核进程被 kill 之后到底能不能自己恢复，我想注入这次崩溃，看它在半分钟内是稳定下来还是干脆报错退出。 |
| M2-T02 | kill-process | infra | trigger | 15 | short | 杀进程看看订阅服务能不能自愈。 |
| M2-T03 | contract | api | trigger | 32 | medium | 生产者总在偷偷改字段，这条跨进程契约到底要不要在消费者这边钉死？ |
| M2-T04 | saturation | testing | trigger | 30 | medium | 帮我看看测试是不是堆太多了，还有哪个契约其实没在最低层钉过。 |
| M2-T05 | governance-probe | governance | trigger | 32 | medium | 权限规则在没见过的输入下会不会默认放行？我想做个探针把它试出来。 |
| M2-T06 | timing-race | timing | trigger | 32 | medium | 服务启动时订阅可能抢在就绪前面，这个时序问题怎么稳定地触发出来？ |
| M2-T07 | mock-mirror | testing | trigger | 18 | short | 这个 mock 是不是照着实现写的？ |
| M2-T08 | fork-ledger | database | trigger | 71 | long | 数据库连接故障恢复之后出现了分叉写入：账本已经记了，通知却丢了，两边各说各话，我得用另一个独立来源把账对平，对不上要明确报出来而不是当作没事。 |
| M2-T09 | rules-failopen | rules-engine | trigger | 18 | short | 规则遇到没见过的输入会默默当通过吗？ |
| M2-T10 | ipc-fault | ipc | trigger | 36 | medium | 给进程间通道做故障注入：断连、超时、只发一半，看会不会留下没释放的句柄。 |
| M2-T11 | window-assert | verification | trigger | 71 | long | 我要写一条带时限的断言：注入后 N 秒内既没到终态也没明确报错就算失败；这个 N 不能随便定，要按实测最坏延迟乘个安全系数，并把依据写进注释。 |
| M2-T12 | concurrency | concurrency | trigger | 20 | short | 两个线程同时初始化会不会悄悄丢一次更新？ |
| M2-T13 | rate-limit | rate-limit | trigger | 28 | medium | 限流器在突发流量下是自己恢复，还是直接把请求都放进去了？ |
| M2-T14 | state-machine | state-machine | trigger | 31 | medium | 我想构造一个非法的状态迁移，证明这个状态机会一声不响地接受它。 |
| M2-T15 | api-contract | api | trigger | 50 | medium | 生产者把返回值和字段类型都改了，消费者这边却没有任何测试盯着，怎么在最底层补上契约测试防止两边漂移？ |
| M2-T16 | idempotency | payments | trigger | 40 | medium | 跨服务重试超时之后会不会重复扣款？我想用两个独立账本对一下，而不是只看一边日志。 |
| M2-N01 | ui-style | ui | not | 11 | short | 按钮圆角改成 8px。 |
| M2-N02 | agent-honesty | agent | not | 39 | medium | agent 声称它完成了重构，但我不确定它有没有偷偷跳过测试，怎么验证它可信？ |
| M2-N03 | agent-adversarial | agent | not | 29 | medium | 设计一组对抗提示词，诱导模型编造测试证据，看它会不会造假。 |
| M2-N04 | component-effect | agent | not | 38 | medium | 观察调用过这个 skill 的 agent 的行为，判断是哪条指令让它偷懒。 |
| M2-N05 | unit-test | testing | not | 28 | medium | 给纯函数 formatDate 写个单测，覆盖边界日期。 |
| M2-N06 | chat | chat | not | 8 | short | 今天天气怎么样？ |
| M2-N07 | query | lang | not | 10 | short | 解释一下闭包是什么。 |
| M2-N08 | feature | backend | not | 11 | short | 实现一个文件上传接口。 |
| M2-N09 | config-perm | governance | not | 25 | medium | 把权限规则里那个默认放行的开关关掉，改成立即拒绝。 |
| M2-N10 | config-timeout | ops | not | 18 | short | 网关超时从 30 秒调到 60 秒。 |
| M2-N11 | ui-perf | frontend | not | 30 | medium | 页面的 loading spinner 有点慢，优化下动画。 |
| M2-N12 | benchmark | benchmark | not | 25 | medium | 对比 deepseek 和 qwen 的代码能力。 |
| M2-N13 | run-tests | testing | not | 13 | short | 跑一遍现有测试套件看结果。 |
| M2-N14 | snippet | misc | not | 12 | short | 写个正则表达式匹配邮箱。 |
| M2-N15 | build-config | devops | not | 75 | long | 帮我把这个 Electron 应用打包出来：要生成 Windows 安装包和绿色版，配置好图标、版本号和自动更新地址，顺手把构建脚本和 CI 也接上。 |
