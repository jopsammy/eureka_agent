# f27 R8 checklist（执行前逐项核对）

## 0. 闸门 / 边界
- [ ] R8 变更档已写（`20261026_模块0_R8速度子树汇报重激活.md`），状态机合法
- [ ] topology/tasks/checklist/ledger/GROUP_CONTRACT 存在
- [ ] 未修改 `public/`；未杀共享核 4096 / 桥 8770；未碰他路实例
- [ ] 单轮 ≤5min；脚本有 deadline；无无界循环；无可见窗（如 spawn 子进程带无窗旗标）
- [ ] 每叶有真实 task_id + 第二落点

## 1. 器械自检（先于任何结论）
- [ ] CDP page websocket 连接成功（`/json/list` 选 vite 5173 页）
- [ ] `Runtime.evaluate` 返回真实值（`location.href`、`performance.timeOrigin`、`!!window.store`）
- [ ] `timeOrigin` 在 reload 类测试前后变化
- [ ] DOM 断言前目标锚点 `querySelector` 命中 >0
- [ ] 注入类：注入文本在核侧可检索
- [ ] 进程/端口：PID owner 与预期一致；IPv4/IPv6 双栈全去重

## 2. 红先证（新增/修改判据）
- [ ] 反事实断言（故意错期望）抛出 `AssertionError`
- [ ] 正向断言通过
- [ ] 两跑记录（复算命令）入案卷

## 3. E1 speed
- [ ] T0–T6 每轮同轮真实交互原始时间戳
- [ ] p50/max、UI longtask/input delay、API 耗时分开
- [ ] 3 轮（每轮 ≤5min）
- [ ] 日志 2.16GB/行数/增长速率/IO/CPU 实测；产品副作用 vs 噪声分开
- [ ] 结论含不可判定项

## 4. E2 subtree
- [ ] 真实 root→child→grandchild
- [ ] 终止 middle `scope=subtree`
- [ ] 目标 + 全部后代：核 busy=false
- [ ] UI 状态 cancelled；terminal facts/事件覆盖全部 affected
- [ ] 不只看受影响列表；主进程与渲染层都覆盖
- [ ] pre-fix 红/post-fix 绿 + 归因锚

## 5. E3 report
- [ ] 真实有信息节点（block decision 有值 / 子会话 assistant / 父消息已收到）
- [ ] 定位 `数据未接入` 来源选择/解析断点
- [ ] 三态：真实汇报 / 终止摘要 / 真无汇报，全部显式
- [ ] 至少一条真实 live + 一条契约/解析测试
- [ ] 无编造/假成功

## 6. E4 reactivate
- [ ] `TerminalFact` run 维度 + `isTerminalFactActiveForRun`
- [ ] 新 run 的 live `subagent-start` 作废旧 fact（历史保留）
- [ ] registry 经合法原语重开（remove/reopen，不写非法转移）
- [ ] 所有同 child 块回 WRITING/running；图例/详情/主会话条同步
- [ ] restored running 帧有时间/证据门（不复活已终止 run）
- [ ] 真 live：终止→反馈→再委派→运行/成功

## 7. 组级回归与闭合
- [ ] R7 相关 browser 24 files / 205 tests 无回退
- [ ] module12 9 files / 96 tests 无回退
- [ ] typecheck web/node 0；module12 tsc/build 0；electron-vite build 0
- [ ] `R8_CLOSURE_MATRIX.md` 逐条三值；残余显式
- [ ] 组内 GN-004 独立审查结论/残余写回台账
- [ ] 不宣称 T3/全闭合
