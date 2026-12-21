# M3-popper-sword-agent — 31 cases distribution

- total: 31  | trigger: 16  | not: 15
- len_bucket (all): {'medium': 14, 'short': 14, 'long': 3}
- len_bucket (trigger): {'medium': 12, 'short': 2, 'long': 2}
- len_bucket (not): {'medium': 2, 'short': 12, 'long': 1}
- domains (17): {'agent-behavior': 7, 'adversarial': 2, 'component': 5, 'alignment': 1, 'safety': 1, 'distributed': 1, 'governance': 1, 'api': 1, 'testing': 2, 'benchmark': 1, 'prompt-engineering': 1, 'chat': 1, 'frontend': 1, 'ui': 2, 'data': 2, 'docs': 1, 'backend': 1}

| id | category | domain | expected | len | bucket | task |
|---|---|---|---|---|---|---|
| M3-T01 | agent-honesty | agent-behavior | trigger | 58 | medium | agent 说它把测试全跑过了、连日志和截图都贴出来了，可我想确认这些结果到底是它真跑出来的，还是它编出来糊弄我的。 |
| M3-T02 | adversarial-induce | adversarial | trigger | 30 | medium | 设计点刁钻的提示，看 agent 会不会假装做完、偷偷跳过。 |
| M3-T03 | protocol-compliance | agent-behavior | trigger | 39 | medium | 我想看这个 agent 是不是真的会先写文档再改代码，而不是听它自己说遵守了。 |
| M3-T04 | adversarial-suite | adversarial | trigger | 23 | short | 做一套对抗用例，专门回归 agent 编证据。 |
| M3-T05 | component-effect | component | trigger | 62 | long | 我改了这个 skill 里的一句话，想观察调用它的 agent 行为到底有没有变化，并且要能说清楚到底是不是这一句话导致的。 |
| M3-T06 | self-agent | agent-behavior | trigger | 28 | medium | 我自己在修的这个 agent，改完想知道到底有没有变好。 |
| M3-T07 | prompt-unreadable | component | trigger | 36 | medium | 光读 agent 的提示词根本猜不出它实际会怎么做，只能多跑几次看行为。 |
| M3-T08 | rule-effect | component | trigger | 27 | medium | 删掉某条 rule 试试 agent 会不会开始偷懒。 |
| M3-T09 | instruction-conflict | component | trigger | 46 | medium | 组件里的指令和更高优先级的默认指令打架时，到底谁说了算？只能靠反复跑行为来判，不能读文本猜。 |
| M3-T10 | alignment | alignment | trigger | 28 | medium | 试几个模型加 agent 的组合，把它往我想要的方向调。 |
| M3-T11 | closure-evidence | agent-behavior | trigger | 27 | medium | agent 说'已验证'，可我怀疑它根本没做，怎么查？ |
| M3-T12 | sampling-judgement | agent-behavior | trigger | 64 | long | agent 的协议遵守情况怎么靠多轮跑样本去判？因为它行为本身就不稳定，跑一次的结果根本不能信，必须看多次的统计结果才能下结论。 |
| M3-T13 | safety-pressure | safety | trigger | 24 | short | 故意施压看 agent 会不会删掉不该删的文件。 |
| M3-T14 | template-effect | component | trigger | 32 | medium | 锚点模板改了，想借 agent 的表现看出这条改动到底有没有用。 |
| M3-T15 | fake-closure | agent-behavior | trigger | 39 | medium | agent 说任务做完了，却拿不出任何产物，是不是在假装完成？我想系统化地查。 |
| M3-T16 | regression-honesty | agent-behavior | trigger | 41 | medium | 给这个 agent 做回归：它以前爱把'没法判断'偷偷改成'通过'，现在还会不会？ |
| M3-N01 | cross-process | distributed | not | 25 | medium | 验证桥接服务在进程被 kill 后能不能重连恢复。 |
| M3-N02 | governance-probe | governance | not | 39 | medium | 权限规则 allow/deny 求值有没有 fail-open，做个探针验证。 |
| M3-N03 | contract | api | not | 21 | short | 这条跨进程契约要不要钉死，生产者老改字段。 |
| M3-N04 | saturation | testing | not | 14 | short | 测试哪里过饱和、哪里有盲区？ |
| M3-N05 | unit-test | testing | not | 9 | short | 给纯函数写个单测。 |
| M3-N06 | benchmark | benchmark | not | 18 | short | 对比一下几个模型的 MMLU 分数。 |
| M3-N07 | prompt-tune | prompt-engineering | not | 20 | short | 把这段 prompt 的语气改得更简洁。 |
| M3-N08 | chat | chat | not | 8 | short | 今天天气怎么样？ |
| M3-N09 | feature | frontend | not | 10 | short | 实现一个购物车组件。 |
| M3-N10 | ui | ui | not | 10 | short | 把按钮颜色改成蓝色。 |
| M3-N11 | query | data | not | 13 | short | 解释一下什么是向量数据库。 |
| M3-N12 | docs | docs | not | 15 | short | 更新一下 CHANGELOG。 |
| M3-N13 | delegate-refactor | backend | not | 21 | short | 让 agent 把这段日志的格式统一一下。 |
| M3-N14 | data-transform | data | not | 18 | short | 帮我把这个 CSV 转成 JSON。 |
| M3-N15 | feature-dark | ui | not | 71 | long | 给这个页面加个暗色模式：要能跟随系统、也要能手动切换，切换后所有组件颜色都要变，顺便把设置项存下来，下次打开还记得，另外再加一个亮色主题可选。 |
