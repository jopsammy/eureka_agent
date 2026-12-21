# M1-popper-sword — 31 cases distribution

- total: 31  | trigger: 16  | not: 15
- len_bucket (all): {'long': 3, 'short': 14, 'medium': 14}
- len_bucket (trigger): {'long': 2, 'short': 4, 'medium': 10}
- len_bucket (not): {'short': 10, 'medium': 4, 'long': 1}
- domains (25): {'payments': 1, 'infra': 1, 'messaging': 1, 'caching': 1, 'data-export': 1, 'testing': 3, 'general-engineering': 1, 'firmware': 1, 'process': 1, 'ecommerce': 1, 'operations': 1, 'methodology': 1, 'scheduling': 1, 'iot': 1, 'qa': 1, 'service-mesh': 1, 'ui': 1, 'chat': 2, 'frontend': 4, 'code-review': 1, 'docs': 1, 'ops': 1, 'benchmark': 1, 'misc': 1, 'database': 1}

| id | category | domain | expected | len | bucket | task |
|---|---|---|---|---|---|---|
| M1-T01 | generic-adversarial | payments | trigger | 60 | long | 我们接了个第三方支付回调，断网重连之后我怀疑订单状态根本没对齐，可对方是个黑盒、文档也不全，我想搞清楚到底还能不能信它。 |
| M1-T02 | boundary-near | infra | trigger | 18 | short | 这黑盒服务说自己已经就绪了，能信吗？ |
| M1-T03 | fault-injection | messaging | trigger | 23 | short | 消息网关会重试，故意搞故障看它会不会偷丢消息。 |
| M1-T04 | untrusted-claim | caching | trigger | 48 | medium | 供应商给了一份缓存命中率报告，说一致性没问题，可内部实现我看不到，想自己设计测试去核实这份报告。 |
| M1-T05 | red-before-green | data-export | trigger | 64 | long | 导出模块在大并发下有时候失败得无声无息，我想先写一个注定失败的测试把缺陷证明出来，再修好，还要确认这个失败不是我自己测试写坏的。 |
| M1-T06 | saturation-audit | testing | trigger | 37 | medium | 我们的测试是不是已经堆得太多了、还有哪些地方其实从来没测到过？帮我盘一下。 |
| M1-T07 | observe-first | general-engineering | trigger | 22 | short | 组件真实运行情况我看不到，怎么先把它看清楚？ |
| M1-T08 | new-domain | firmware | trigger | 38 | medium | 我要在一个完全陌生的领域（给硬件刷固件）里挑它的毛病，该按什么套路一步步来？ |
| M1-T09 | closure-judgement | process | trigger | 25 | medium | 怎么判断一套做法已经稳到可以放心交给机器自动跑了？ |
| M1-T10 | independence | ecommerce | trigger | 23 | short | 对接方总说成功了，我不信，想从别的渠道对一下。 |
| M1-T11 | silent-error | operations | trigger | 41 | medium | 线上老有请求卡住不返回，我想一次把这类不声不响就出错的问题挖出来，而不是每次救火。 |
| M1-T12 | methodology | methodology | trigger | 31 | medium | 有没有一套不挑场景的验证套路，我后面要套到好几个不同的系统上？ |
| M1-T13 | probe-design | scheduling | trigger | 38 | medium | 这个调度器我完全看不到里面，想探测它，该在哪几个地方采信号、又拿什么当参照？ |
| M1-T14 | self-heal | iot | trigger | 36 | medium | 这台设备的自动恢复到底是真的恢复了，还是只是暂时看起来正常？我想验一下。 |
| M1-T15 | attribution | qa | trigger | 26 | medium | 怎么保证看到的失败是系统真有问题，而不是测试写坏了？ |
| M1-T16 | invariant-window | service-mesh | trigger | 41 | medium | 订阅明明显示成功了但事件老丢，我想用一个明确的时限标准判断它到底有没有真的订阅上。 |
| M1-N01 | ui-style | ui | not | 11 | short | 按钮圆角改成 8px。 |
| M1-N02 | unit-test | testing | not | 31 | medium | 给 UserService 的 add 方法写个普通单元测试。 |
| M1-N03 | chat | chat | not | 8 | short | 今天天气怎么样？ |
| M1-N04 | query | frontend | not | 31 | medium | 解释一下 React 的 useEffect 依赖数组怎么用。 |
| M1-N05 | review-style | code-review | not | 22 | short | 帮我 review 一下这段代码的风格问题。 |
| M1-N06 | feature | frontend | not | 77 | long | 帮我把用户中心这个模块做完：注册、登录、找回密码都要有，注册要发验证邮件，登录要记住我七天，找回密码走邮箱验证码，另外把相关接口文档和单元测试也一起补上。 |
| M1-N07 | docs | docs | not | 18 | short | 把 README 的安装步骤补完整。 |
| M1-N08 | run-tests | testing | not | 20 | short | 跑一下 npm test 看是不是全绿。 |
| M1-N09 | config | ops | not | 17 | short | 数据库连接池从 10 调到 20。 |
| M1-N10 | summary | chat | not | 12 | short | 帮我总结下这次会议记录。 |
| M1-N11 | build-mock | frontend | not | 28 | medium | 写一个 mock 服务器给前端联调，返回固定 JSON。 |
| M1-N12 | ui-perf | frontend | not | 17 | short | 这个页面滚动有点卡，怎么优化渲染？ |
| M1-N13 | benchmark | benchmark | not | 31 | medium | 对比 deepseek 和 qwen 在 MMLU 上的分数。 |
| M1-N14 | verify-regex | misc | not | 14 | short | 帮我验证这个邮箱正则对不对。 |
| M1-N15 | db-perf | database | not | 17 | short | 给这段 SQL 加个索引让它快点。 |
