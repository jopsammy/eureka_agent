# -*- coding: utf-8 -*-
"""E51-b 活测对照实验驱动器（零产品代码改动；探针只落 test_reports/e51b_live/）。

两臂对照（照 00_勘察报告.md §2.5 设计执行，人类 2026-10-01 裁定「必然以 dev 实测为准」）：
  A 臂 = 8 轮长文本对话（不拉 subagent）
  B 臂 = 等长对话（同语料）+ 第 3 轮真实拉起 1 个 explore subagent（task 工具）
口径：
  - reload 开窗（longTaskCount 归零）+ 记录 t_reload（修 124505 包口径缺陷）
  - 稳定窗 75s → baseline 导出 → 逐轮导出（轮级 longTask 增量曲线）→ final 导出
  - 时序：t_submit(FIRE) → t_first_byte(新增 assistant 实体出现) → t_done(status=success
    且 topic 无 loading 且无 writing subagent 块)；轮询 0.6s（两臂同频，对照内部有效）
  - rendererProbe 读数全部来自 blackbox 导出包 snapshot.json（产品自有观测面）
  - I7 器械自检：每包存在性 + rendererProbe 键在场 + 每轮采样点计数 + B 臂 subagent 块在场断言
用法：python e51b_run_arm.py --arm A --run 1 --tag A1
"""
import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import websockets

# E59：CDP 地址经端口谱/runtime_ports.json 自动发现（不再硬编码端口）。
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

CDP = rp.cdp_url()
OUT_DIR = Path(r"d:\eureka_agent\test_reports\e51b_live")

STABLE_S = float(os.environ.get("E51B_STABLE_S", "75"))  # reload 后稳定窗（勘察 §2.5）
SETTLE_S = 3.0
N_ROUNDS = int(os.environ.get("E51B_ROUNDS", "8"))       # 冒烟可降至 1
SUBAGENT_ROUND = 3     # B 臂第 3 轮（1-based）
POLL_S = 0.6
ROUND_TIMEOUT_S = 300.0
GAP_S = 4.0
REPLY_GUARD = "（请只用一到两句话回应本段内容，不要展开论述，不要调用任何工具，不要写文件。）"

# 语料：8 段中性技术散文，两臂同文（严格同长度）；每段 ~900 中文字符
CORPUS = [
    "分布式系统的一致性模型讨论。强一致要求所有节点在同一时刻看到相同的数据视图，这在网络分区时必然牺牲可用性。最终一致则允许短暂的不一致窗口，依靠版本向量与反熵协议逐步收敛。工程实践中最常见的折中是读己之写一致，即客户端总能读到自己刚刚写入的值，这需要会话粘性或者客户端缓存写入时间戳。共识算法方面，两阶段提交在协调者崩溃时会阻塞，三阶段提交降低了阻塞窗口但增加了延迟，而Raft与Paxos则通过多数派投票在崩溃与网络抖动下维持安全性。Raft将共识分解为领导者选举、日志复制与安全性三个子问题，使得工程实现与验证都更加可控。日志压缩与快照机制防止日志无限增长，领导者转移使得维护窗口不再中断服务。跨数据中心部署时还要考虑时钟偏移对租约与超时的影响，通常将租约设为最大时钟漂移的数倍以上。观察者节点可以横向扩展读吞吐而不参与投票，从而将写延迟与读扩展解耦。这套权衡体系是理解一切分布式存储的底层语言。",
    "渲染管线的各个阶段职责划分。从布局树生成到合成帧上屏，中间经历样式计算、布局、绘制记录、分层与光栅化。样式计算阶段的主要成本在于选择器匹配与级联解析，深层DOM配合复杂选择器会显著放大这一阶段的耗时。布局阶段的痛点是强制同步布局，即在读写几何属性之间交替访问，导致同一帧内多次回流。绘制记录本身并不昂贵，昂贵的是随后光栅化与解码，特别是大尺寸图片与阴影效果。合成器线程可以独立于主线程滚动已光栅化的层，这也是为何对滚动性能敏感的属性应当只使用transform与opacity。当主线程被长任务阻塞时，合成器仍能维持滚动响应，但输入事件派发与命中测试会被推迟。长任务观察器以五十毫秒为阈值，它揭示的是主线程对交互响应的延迟风险而不是直接的掉帧数。分层策略与内存占用互相制约，过多的层会抬高显存与上传带宽，过少的层又会让重绘范围扩大。工程上的惯例是把高频变化的内容独立成层，并避免在滚动回调中读取布局属性。",
    "时序数据库的存储引擎设计思路。时序负载的特点是写入吞吐高、按时间范围查询为主、旧数据可以降采样归档。写入路径上普遍采用先写预写日志再写内存表，内存表按大小或时间滚动成不可变的段文件，段文件在后台合并压缩。列式布局对时序数据尤为有利，因为同一测度的值往往相邻且同类型，压缩比与扫描吞吐都显著优于行式存储。乱序写入是工程难点，常见做法是在内存表中预留乱序窗口，合并阶段再按时间戳全局排序。查询路径依赖时间分区裁剪与标签倒排索引，前者跳过无关时间块，后者快速定位目标序列集合。降采样策略在保留趋势的同时削减存储，通常按数据用途分层保留原始值、五分钟聚合与小时聚合。保留策略与删除代价相关，按时间分段的布局使得整段删除几乎零成本，这也是时序引擎普遍采用时间分区的原因之一。高基数问题是运维焦点，标签组合爆炸会拖垮倒排索引与查询计划器，需要在建模阶段就约束标签基数。缓存最近热区间则是普遍优化，因为时序查询天然偏重最新数据。",
    "编译器优化的阶段划分与常见变换。前端将源码解析成抽象语法树并做语义检查，中端在中间表示上执行与目标机无关的优化，后端做指令选择、寄存器分配与指令调度。经典的局部优化包括常量折叠、代数化简与死代码消除，它们依赖基本块内的数据流分析。全局优化跨越基本块边界，比如到达定值分析支撑的公共子表达式消除，以及基于支配关系的循环不变量外提。过程间分析成本高但收益大，内联是最重要的过程间变换，它以代码体积换取后续优化的机会。寄存器分配经典解法是图着色，把同时活跃的变量连边后用有限寄存器着色，溢出的变量进入栈帧。指令调度重排指令以填充流水线空隙，但必须保持数据依赖与控制依赖的正确性。别名分析贯穿始终，若无法证明两个指针不指向同一对象，许多优化都必须保守放弃。现代编译器大量使用迭代合并的通道结构，每个通道做一件小事并保持中间表示可验证，这让回归定位与新增优化都更容易。优化正确性的验证依赖差分测试与形式化验证的双轨。",
    "网络拥塞控制的演进脉络。早期的慢启动与拥塞避免以丢包作为拥塞信号，发送窗口按往返时延节奏指数然后线性增长。快速重传与快速恢复避免了每次丢包都退回慢启动，显著提升了有背景丢包链路上的吞吐。往返时延抖动会干扰基于延迟的探测，因此出现了同时估计排队时延与丢包率混合信号的设计。基于带宽与往返时延积的模型把拥塞窗口拆成带宽与时延两个独立变量，在深缓冲与浅缓冲网络中都更稳健。多路径场景下各子流的拥塞控制需要耦合，避免多条子流叠加压垮共享瓶颈。无线网络的随机丢包曾长期被误判为拥塞，显式拥塞通知让路由器有机会在丢包前标注流量。数据中心内部要求极低排队延迟，及时传输的思路是在交换机浅队列处标记并让发送端立刻降速。用户态协议栈绕过内核收包路径，配合零拷贝与多队列网卡把每秒百万级包处理变为可能。公平性与收敛速度始终是一对矛盾，部署在异构网络中的算法还要面对竞争流之间的交互。",
    "内存分配器的分层设计与权衡。操作系统提供按页的虚拟内存抽象，分配器在其上构建小块对象的快速路径。线程缓存让大多数分配与释放完全在用户态完成，避免锁竞争，尺寸类别把碎片约束在预设比例内。中央缓存按尺寸类别批量供给线程缓存，批量大小的选择在锁开销与空闲内存滞留之间权衡。页级分配器管理跨度对象，把连续页切分成同尺寸槽位，回收时若整跨度空闲则归还页级。碎片化是长期运行服务的核心风险，外部碎片让总空闲内存充足却无法满足大块请求。压缩式垃圾回收通过移动对象消除碎片，但需要暂停或并发屏障配合。引用计数与追踪回收各有拥塞点，前者释放及时但循环引用无解，后者根扫描与标记阶段有停顿风险。分配速率本身也是性能变量，年轻代对象朝生夕灭的假设使得分区回收可以只扫描小块区域。写入屏障记录跨代引用，保证回收年轻代时不必扫描整个堆。预取友好的布局与缓存行对齐影响实际吞吐，机械同情式设计在高性能库里随处可见。",
    "日志系统的结构性设计原则。日志的价值在于顺序性与不可变性，一切复制状态机与事件溯源都建立在这两条性质上。写入路径通常先落本地磁盘再确认，顺序追加使得机械盘与固态盘都能获得稳定吞吐。副本协议保证多数派持久后才向客户端确认，配合水位线机制暴露已安全复制的位置。消费端采用拉取模型，消费者组把分区静态分配给成员，再平衡协议处理成员增减。偏移量的提交语义决定交付保证，至多一次与至少一次之间隔着一个幂等消费的话题。事务日志把跨分区的原子写入变为可能，代价是两阶段提交引入的协调开销。保留策略按时间或大小截断旧数据，日志压缩则保留每个键的最新值以支撑状态重建。索引结构多为稀疏的每段首偏移索引，配合二分查找定位粗粒度位置后顺序扫描。尾部延迟是日志系统的核心服务指标，预写日志的刷盘策略与副本确认深度直接决定它。监控上普遍追踪生产滞后与消费滞后两个方向，前者反映写入健康度后者反映下游处理能力。",
    "任务调度器的公平性与实时性权衡。长程调度决定哪些任务进入内存，中程调度管理换页与挂起，短程调度在每个时钟中断里挑选下一个运行者。公平份额调度把CPU时间划分为可继承的券，持有者按比例兑换执行时间，天然支持层级化的资源划分。完全公平调度器用红黑树按虚拟运行时间组织运行队列，权重越高的任务虚拟时间增长越慢从而获得更多实机时间。实时调度类要求截止期保证，最早截止期优先在抢占式前提下可证明最优，但需要任务先验声明其执行时间。优先级反转曾导致著名的事故，优先级继承与优先级天花板是两种主流解法。多核环境下负载均衡与缓存亲和互相冲突，把任务迁移到空闲核可能损失整个缓存栈的热度。能耗感知调度在性能与功耗之间调节运行频率，把唤醒任务集中到少数核心让其余核心进入深睡。带宽控制给每组任务设置CPU配额，防止失控组拖垮整机交互延迟。调度延迟的尾部分布往往比均值更能反映用户体验。",
]

SUBAGENT_PROMPT_HEAD = CORPUS[SUBAGENT_ROUND - 1][:700]
SUBAGENT_PROMPT = (
    SUBAGENT_PROMPT_HEAD
    + "\n\n以上是背景阅读，无需回应。请执行以下任务：用 task 工具拉起恰好 1 个 explore 类型的子代理，"
    "任务内容：统计 d:/eureka_agent/modules 目录（仅此目录，不含子目录递归）下 .py 文件的总数，只回报一个数字。"
    "等该子代理返回后，你用一句话汇总结果。除此之外不要做任何别的事，不要写任何文件。"
)

# ---------------- CDP 基建（复用 SA0 f13_sa_repro2 手法） ----------------

def get_page_ws():
    for t in requests.get(f"{CDP}/json/list", timeout=5).json():
        if t.get("type") == "page" and "127.0.0.1:517" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=60):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def ev(self, expr, timeout=45):
        # 修复②：onboarding reload 等导航瞬间，Runtime.evaluate 会报
        # -32000 'Inspected target navigated or closed'——幂等重试（读操作与
        # ONBOARD_JS 均幂等；FILL/FIRE 与导航无交叠——本探针唯一导航源在轮循环前）。
        for attempt in range(4):
            try:
                res = await self.call("Runtime.evaluate",
                                      {"expression": expr, "awaitPromise": True, "returnByValue": True},
                                      timeout=timeout + 15)
            except RuntimeError as e:
                if "Inspected target navigated" in str(e) and attempt < 3:
                    await asyncio.sleep(1.5)
                    continue
                raise
            if res.get("exceptionDetails"):
                return {"__js_exception__": json.dumps(res["exceptionDetails"], ensure_ascii=False)[:400]}
            return res.get("result", {}).get("value")


FILL_JS = r"""
((t) => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, t);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, len: String(ta.value).length };
})
"""

FIRE_JS = r"""
(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return { ok: true };
})()
"""

# 轻量轮询：当前 topic 消息计数 / 末条消息形态 / loading / writing 块 / textarea 在场
SNAP_JS = r"""
(() => {
  try {
    const s = window.store.getState();
    const nm = s.messages || {};
    const topic = nm.currentTopicId;
    const ids = (nm.messageIdsByTopic || {})[topic] || [];
    const last = ids.length ? (nm.entities || {})[ids[ids.length - 1]] : null;
    const ents = (s.messageBlocks || {}).entities || {};
    const lastBlocks = last && Array.isArray(last.blocks)
      ? last.blocks.map(b => ents[b]).filter(Boolean) : [];
    const allSub = Object.values(ents).filter(b => b && b.type === 'subagent');
    return {
      topic, n: ids.length,
      lastRole: last ? last.role : null,
      lastStatus: last ? (last.status || null) : null,
      lastNBlocks: lastBlocks.length,
      lastWriting: lastBlocks.some(b => b.type === 'subagent' && b.status === 'writing'),
      loading: !!(nm.loadingByTopic || {})[topic],
      subBlocks: allSub.length,
      subWriting: allSub.filter(b => b.status === 'writing').length,
      ta: document.querySelectorAll('textarea').length,
      vis: document.visibilityState
    };
  } catch (e) { return { __err__: String(e) }; }
})()
"""

DO_EXPORT = r"""
(async () => {
  try {
    if (!window.api || !window.api.blackbox || !window.api.blackbox.exportDiagnostics) {
      return JSON.stringify({ok: false, stage: 'preload_missing'});
    }
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ok: true, exportPath: r && r.exportPath});
  } catch (e) {
    return JSON.stringify({ok: false, stage: 'invoke_error', err: String(e).slice(0, 200)});
  }
})()
"""

VIS_FIX = "(() => ({ vis: document.visibilityState }))()"

# 探针级端口自对齐（SB-2 第二重 / T-12 option (i)）：零产品代码改动。
# 启动本实例 API Server（经 preload IPC），取其**运行时实际口**（顺延后），
# 再经 store dispatch 把 settings.apiServer.port 对齐到实际口（渲染寻址按期望口 → 实际口）。
ENSURE_API_JS = r"""
(async () => {
  try {
    let st = await window.api.apiServer.getStatus();
    let started = false;
    if (!st.running) { started = true; await window.api.apiServer.start(); }
    for (let i = 0; i < 25; i++) {
      st = await window.api.apiServer.getStatus();
      if (st.running) break;
      await new Promise(r => setTimeout(r, 1000));
    }
    const actual = (st.running && st.config) ? st.config.port : null;
    const before = JSON.parse(JSON.stringify(window.store.getState().settings.apiServer));
    let dispatched = false;
    if (actual && before.port !== actual) {
      window.store.dispatch({ type: 'settings/setApiServerPort', payload: actual });
      dispatched = true;
    }
    await new Promise(r => setTimeout(r, 300));
    const after = JSON.parse(JSON.stringify(window.store.getState().settings.apiServer));
    return JSON.stringify({ started, running: st.running, actual, before_port: before.port,
                            after_port: after.port, dispatched });
  } catch (e) { return JSON.stringify({ err: String(e) }); }
})()
"""


async def export_pack(cdp, target_dir: Path):
    """导出 blackbox 包到 target_dir（其下生成 blackbox_* 子目录），返回 (exportPath, rendererProbe)。"""
    target_dir.mkdir(parents=True, exist_ok=True)
    r = json.loads(await cdp.ev(DO_EXPORT % json.dumps(str(target_dir))))
    if not r.get("ok"):
        return None, r
    p = Path(r["exportPath"])
    snap_file = p / "snapshot.json"
    if not snap_file.exists():
        return str(p), {"__missing__": "snapshot.json"}
    rp = (json.loads(snap_file.read_text(encoding="utf-8")).get("rendererProbe")) or {}
    return str(p), rp


# 引导：AgentPage 在 apiServer.enabled=false 时整页替换为 AgentServerDisabled（无 textarea）。
# 探针经 preload IPC 启用并启动本实例 API Server（零产品代码改动），使 AgentChat 渲染。
# 会话由 Sessions.tsx 自动选中 sessions[0]（受控种子含 agents+会话）。
BOOTSTRAP_JS = r"""
(async () => {
  const out = {};
  try {
    const s = window.store.getState();
    if (!s.settings.apiServer.enabled) {
      window.store.dispatch({ type: 'settings/setApiServerEnabled', payload: true });
      out.enabled_dispatched = true;
    }
  } catch (e) { out.dispatch_err = String(e); }
  try {
    const st = await window.api.apiServer.getStatus();
    if (!st.running) { await window.api.apiServer.start(); out.started = true; }
    out.running = (await window.api.apiServer.getStatus()).running;
  } catch (e) { out.start_err = String(e); }
  return JSON.stringify(out);
})()
"""


# ---- E51-b 修复①（2026-10-02，diag_DIAG1 红证）：首跑引导页拦截 ----
# 根因：e51_userdata 谱系 localStorage 从未置 onboarding-completed=true；
# Router.tsx:78 在未完成引导时以 <OnboardingPage> 替换整棵路由树（HashRouter
# 不挂载）⇒ location.hash='#/agents' 无效 ⇒ AgentPage 永不挂载 ⇒ 无 textarea
# （wait_page_ready 240s 超时的真实根因；A0/A1/T12 同因，T12 只要 store 故未暴露）。
# 修法：探针级 localStorage.setItem + location.reload（零产品代码改动）。
ONBOARD_JS = r"""
(() => {
  const k = 'onboarding-completed';
  try {
    if (localStorage.getItem(k) !== 'true') {
      localStorage.setItem(k, 'true');
      setTimeout(() => location.reload(), 200);
      return { set: true, reloading: true };
    }
    return { set: false, reloading: false };
  } catch (e) { return { err: String(e) }; }
})()
"""


async def wait_store(cdp, timeout_s=180):
    """只等 window.store 就绪（引导页上 store 也在场——diag_DIAG1 实测）。"""
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState)}))()")
        except Exception:  # noqa: BLE001  reload 期间执行上下文销毁属正常
            v = None
        if isinstance(v, dict) and v.get("ok"):
            return True
        await asyncio.sleep(3)
    return False


async def ensure_onboarded(cdp, rec):
    """置 onboarding-completed 并 reload；返回是否发生了 reload。"""
    ok = await wait_store(cdp)
    if not ok:
        rec["anomalies"].append("ensure_onboarded: store 180s 未就绪")
        return False
    ob = await cdp.ev(ONBOARD_JS)
    rec["onboarding_fix"] = ob
    reloaded = isinstance(ob, dict) and bool(ob.get("reloading"))
    if reloaded:
        # reload 后 hash 保留 #/agents；重新等 store（Router 此时才真正挂载）
        if not await wait_store(cdp):
            rec["anomalies"].append("ensure_onboarded: reload 后 store 180s 未就绪")
            return False
        await asyncio.sleep(3)
    return True


async def wait_page_ready(cdp, timeout_s=240, need_textarea=True):
    """等 store 就绪；need_textarea 时若 textarea 缺席先引导（启用+启动 API Server）再等。"""
    t0 = time.time()
    boot = None
    while time.time() - t0 < timeout_s:
        v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState), "
                         "rs: document.readyState, ta: document.querySelectorAll('textarea').length}))()")
        if isinstance(v, dict) and v.get("ok"):
            if v.get("ta", 0) > 0 or not need_textarea:
                if boot is not None:
                    v["bootstrap"] = boot
                return v
            if boot is None and time.time() - t0 > 15:
                boot = await cdp.ev(BOOTSTRAP_JS)
        await asyncio.sleep(3)
    raise RuntimeError("页面在超时内未就绪（store/textarea 缺席）")


async def new_session(cdp):
    """新建空会话（设计 §2.1）。

    修复⑤（A1/B2 run json + DIAG2 交叉定谳）：
    - topic_before 恒为 null——messages.currentTopicId 由历史加载设置，而历史加载经
      kernel/桥（此时未起）必失败（DIAG2 bodyText「历史加载失败」横幅 + A1/B2 的
      topic_before=null），**不可作等待条件**（修复④的 30s 等待因此恒超时，B4/A4 误_abort）。
    - Ctrl+N 在 A1/B2 中 topic_after 同为 null（未生效），真正成功路径 = 兜底的
      右侧 Sessions 面板「添加会话」按钮（how: add-button）。
    - B3/A3 失败真因 = 点按钮时 activeAgentId 未选出（agents SWR 拉取慢）→
      showRightSessions=false → 面板未渲染（页仅 4 钮）→ 无候选。
    故：先等 runtime.chat.activeAgentId 非 null（≤40s），再 Ctrl+N（仍试，便宜），
    再面板+按钮；成功判据 = topic_after 非 null。"""
    agent_ready = False
    for _ in range(20):  # 20 × 2s = 40s
        v = await cdp.ev("(() => { const c = (window.store.getState().runtime || {}).chat || {};"
                         " return { aid: c.activeAgentId || null }; })()")
        if isinstance(v, dict) and v.get("aid"):
            agent_ready = True
            break
        await asyncio.sleep(2)
    rec = {"agent_ready": agent_ready}
    if not agent_ready:
        rec["click"] = {"clicked": False, "why": "agent-not-selected-40s"}
        return rec
    # 便宜先试 Ctrl+N（历史上未生效但无害）
    try:
        await cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "modifiers": 2,
                                                  "key": "n", "code": "KeyN",
                                                  "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78})
        await cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": 2,
                                                  "key": "n", "code": "KeyN",
                                                  "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78})
        rec["ctrl_n"] = True
    except Exception as e:  # noqa: BLE001
        rec["ctrl_n_err"] = str(e)
    await asyncio.sleep(SETTLE_S)
    mid = await cdp.ev(SNAP_JS)
    rec["topic_after_ctrl_n"] = (mid or {}).get("topic")
    if (mid or {}).get("topic"):
        rec["click"] = {"clicked": True, "how": "ctrl-n"}
        return rec
    # 主路：右侧面板渲染 Sessions → 点「添加会话」（A1/B1/A2/B2 实证成功路径）
    panel = await cdp.ev(r"""
(() => {
  const s = window.store.getState().settings;
  window.store.dispatch({ type: 'settings/setTopicPosition', payload: 'right' });
  window.store.dispatch({ type: 'settings/setShowTopics', payload: true });
  return { topicPosition: window.store.getState().settings.topicPosition,
           showTopics: window.store.getState().settings.showTopics };
})()""")
    rec["panel"] = panel
    for attempt in range(3):
        await asyncio.sleep(2.0)
        clicked = await cdp.ev(r"""
(() => {
  const cands = [...document.querySelectorAll('button')].filter(b => {
    const s = ((b.getAttribute('title') || '') + ' ' + (b.getAttribute('aria-label') || '') + ' '
               + (b.textContent || '') + ' ' + (b.getAttribute('data-testid') || '')).toLowerCase();
    return /添加会话|新建会话|新会话|add session|new session/.test(s)
      && !/导出|export|删除|delete|重命名|rename/.test(s);
  });
  if (!cands.length) return { clicked: false, why: 'no-candidate',
                              nbtn: document.querySelectorAll('button').length };
  cands[0].click();
  return { clicked: true, how: 'add-button', text: (cands[0].textContent || '').trim().slice(0, 24) };
})()""")
        rec[f"click_try{attempt}"] = clicked
        await asyncio.sleep(SETTLE_S)
        after = await cdp.ev(SNAP_JS)
        topic_after = (after or {}).get("topic")
        if (clicked or {}).get("clicked") and topic_after:
            rec["topic_after"] = topic_after
            rec["click"] = {"clicked": True, "how": "add-button"}
            return rec
        if not (clicked or {}).get("clicked"):
            break  # 面板仍未渲染，重试无益（agent_ready 已等过）
    after = await cdp.ev(SNAP_JS)
    rec["topic_after"] = (after or {}).get("topic")
    rec["click"] = {"clicked": False, "why": "topic-still-null"}
    return rec


async def run(args):
    tag = args.tag
    out_json = OUT_DIR / f"run_{tag}.json"
    rec = {
        "tag": tag, "arm": args.arm, "run_no": args.run,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "design": {"rounds": N_ROUNDS, "subagent_round": SUBAGENT_ROUND if args.arm == "B" else None,
                   "stable_s": STABLE_S, "poll_s": POLL_S, "round_timeout_s": ROUND_TIMEOUT_S},
        "asserts": {}, "rounds": [], "packs": {}, "anomalies": [],
    }
    t0 = time.time()

    # 等待 CDP target（等待窗口期由外部 wait_ports 控制；此处兜底 300s）
    for _ in range(100):
        try:
            get_page_ws()
            break
        except Exception:  # noqa: BLE001
            await asyncio.sleep(3)
    async with Cdp() as cdp:
        await cdp.call("Page.enable")
        await cdp.call("Page.bringToFront")
        await cdp.ev("(() => { if (!location.hash.includes('/agents')) location.hash = '#/agents'; return location.hash; })()")
        await asyncio.sleep(SETTLE_S)
        # ---- 修复①：跳过首跑引导页（先于 wait_page_ready；详见 ONBOARD_JS 注释）----
        if not await ensure_onboarded(cdp, rec):
            raise RuntimeError("引导页修复失败（见 anomalies/onboarding_fix）")
        await wait_page_ready(cdp)

        # ---- reload 开窗（longTaskCount 归零；记录 t_reload 修口径缺陷）----
        rec["t_reload"] = datetime.now().isoformat(timespec="milliseconds")
        await cdp.call("Page.reload")
        await wait_page_ready(cdp)

        # ---- 修复③：新建空会话（设计 §2.1 本意；A9 红证：种子会话带 kernel 会话映射，
        #      首条消息复用旧 kernel 会话 → 共享 opencode 数据的历史 subagent 呈现被
        #      回灌为 8-9 个永久 WRITING 块（lastNBlocks=9/lastWriting 恒真 → t_done
        #      永不满足 + delegatedRunning 锁风险，E51-a §1.4 机制活现））----
        ns = await new_session(cdp)
        rec["new_session"] = ns
        await asyncio.sleep(2.0)
        s_ns = await cdp.ev(SNAP_JS)
        if not (s_ns or {}).get("ta"):
            rec["anomalies"].append(f"新建会话后 textarea 缺席（snap={s_ns}）")
        if not ((ns or {}).get("click") or {}).get("clicked"):
            rec["anomalies"].append(f"新建会话未成功（沿用种子会话，kernel 历史回灌污染风险）：{ns}")

        # ---- 探针级端口自对齐（T-12 option (i)；reload 后、稳定窗前）----
        align = await cdp.ev(ENSURE_API_JS)
        try:
            rec["probe_alignment"] = json.loads(align) if isinstance(align, str) else {"raw": align}
        except ValueError:
            rec["probe_alignment"] = {"raw": align}
        if not (rec["probe_alignment"] or {}).get("running"):
            rec["anomalies"].append(f"探针级 API Server 未就绪：{rec['probe_alignment']}")
        await asyncio.sleep(STABLE_S)

        # ---- baseline 导出 ----
        pdir, rp = await export_pack(cdp, OUT_DIR / f"pack_{tag}_baseline")
        rec["packs"]["baseline"] = {"exportPath": pdir, "rendererProbe": rp}
        rec["asserts"]["baseline_pack_ok"] = bool(pdir) and isinstance(rp.get("longTaskCount"), int)
        rec["baseline_lt"] = {"count": rp.get("longTaskCount"), "max": rp.get("longTaskMaxMs"),
                              "p50": rp.get("elDelayP50Ms"), "p99": rp.get("elDelayP99Ms")}

        # ---- 会话基线（新建会话成功时 = 新空会话；Sessions.tsx 自动选中兜底）----
        s0 = await cdp.ev(SNAP_JS)
        rec["session_mode"] = "new-session" if ((ns or {}).get("click") or {}).get("clicked") \
            else "seeded-session(FALLBACK-污染风险)"
        n0 = (s0 or {}).get("n") or 0
        rec["topic"] = (s0 or {}).get("topic")
        rec["n_before"] = n0
        sub0 = (s0 or {}).get("subBlocks") or 0       # 全局 subagent 块基线（残留污染防护）
        rec["sub_blocks_baseline"] = sub0
        if (s0 or {}).get("subWriting", 0) > 0:
            rec["anomalies"].append(
                f"启动即有 writing 残留块 x{s0['subWriting']}（delegatedRunning 恒真风险，E51-a §1.4）")
        if not (s0 or {}).get("ta"):
            rec["anomalies"].append("实验开始时 textarea 缺席（页面非会话输入态）")

        # ---- 轮循环（修复④b：新建会话未确认 → 快速中止，防止污染 run 继续跑）----
        aborted = None
        if not ((ns or {}).get("click") or {}).get("clicked"):
            aborted = "new-session-failed"
        for i in ([] if aborted else range(1, N_ROUNDS + 1)):
            is_sub = (args.arm == "B" and i == SUBAGENT_ROUND)
            prompt = SUBAGENT_PROMPT if is_sub else (CORPUS[i - 1] + REPLY_GUARD)
            fill = await cdp.ev(FILL_JS + "(" + json.dumps(prompt) + ")")
            if not (fill or {}).get("ok"):
                rec["anomalies"].append(f"r{i}: fill 失败 {fill}")
                aborted = f"r{i}-fill"
                break
            await asyncio.sleep(0.8)
            t_submit = time.time()
            fire = await cdp.ev(FIRE_JS)
            r_rec = {"i": i, "is_subagent_round": is_sub, "prompt_len": len(prompt),
                     "fill_len": fill.get("len"), "fire": fire, "t_submit": t_submit - t0}
            # 提交验证 + 重试
            sent = False
            for attempt in range(3):
                await asyncio.sleep(5)
                s = await cdp.ev(SNAP_JS)
                if (s or {}).get("n", 0) > n0:
                    sent = True
                    break
                if attempt < 2:
                    await cdp.ev(FIRE_JS)
            if not sent:
                r_rec["submit_locked"] = True
                r_rec["snap_when_locked"] = s
                rec["anomalies"].append(f"r{i}: 提交被锁（isSendDisabled 分量见 snap_when_locked）")
                aborted = f"r{i}-locked"
                rec["rounds"].append(r_rec)
                break

            # 时序轮询
            t_fb = t_done = None
            polls = 0
            sub_seen = False
            while time.time() - t_submit < ROUND_TIMEOUT_S:
                await asyncio.sleep(POLL_S)
                s = await cdp.ev(SNAP_JS)
                polls += 1
                if not isinstance(s, dict) or "__err__" in s:
                    continue
                if s.get("subBlocks", 0) > sub0:
                    sub_seen = True
                if t_fb is None and s.get("n", 0) >= n0 + 2 and s.get("lastRole") == "assistant":
                    t_fb = time.time()
                if (t_fb is not None and s.get("n", 0) >= n0 + 2
                        and s.get("lastRole") == "assistant"
                        and s.get("lastStatus") == "success"
                        and not s.get("loading") and not s.get("lastWriting")):
                    t_done = time.time()
                    break
            r_rec.update({
                "t_first_byte_s": round(t_fb - t_submit, 2) if t_fb else None,
                "t_done_s": round(t_done - t_submit, 2) if t_done else None,
                "wall_s": round(time.time() - t_submit, 1),
                "polls": polls, "sub_seen": sub_seen,
                "timeout": t_done is None,
                "end_snap": {k: s.get(k) for k in
                             ("n", "lastRole", "lastStatus", "subBlocks", "subWriting", "loading")},
            })
            rec["rounds"].append(r_rec)
            s_nr = await cdp.ev(SNAP_JS)              # 下一轮 n0 以实际读数为准（防 timeout 轮错位）
            n0 = (s_nr or {}).get("n") or n0
            # 轮级导出（longTask 累计增量曲线）
            pdir, rp = await export_pack(cdp, OUT_DIR / f"pack_{tag}_r{i}")
            rec["packs"][f"r{i}"] = {"longTaskCount": rp.get("longTaskCount"),
                                     "max": rp.get("longTaskMaxMs"), "p50": rp.get("elDelayP50Ms"),
                                     "p99": rp.get("elDelayP99Ms")}
            if t_done is None:
                rec["anomalies"].append(f"r{i}: 轮超时（writing 悬挂或流未闭合）end_snap={r_rec['end_snap']}")
            await asyncio.sleep(GAP_S)

        # ---- final 导出 ----
        pdir, rp = await export_pack(cdp, OUT_DIR / f"pack_{tag}_final")
        rec["packs"]["final"] = {"exportPath": pdir, "rendererProbe": rp}
        rec["final_lt"] = {"count": rp.get("longTaskCount"), "max": rp.get("longTaskMaxMs"),
                           "p50": rp.get("elDelayP50Ms"), "p99": rp.get("elDelayP99Ms"),
                           "messageCount": rp.get("messageCount"),
                           "activeSessionId": rp.get("activeSessionId")}
        rec["wall_total_s"] = round(time.time() - t0, 1)
        s_end = await cdp.ev(SNAP_JS)
        rec["end_snap"] = s_end

    # ---- I7 断言 ----
    a = rec["asserts"]
    done_rounds = [r for r in rec["rounds"] if r.get("t_done_s") is not None]
    a["final_pack_ok"] = bool(rec["packs"]["final"].get("exportPath")) and \
        isinstance(rec["packs"]["final"]["rendererProbe"].get("longTaskCount"), int)
    a["all_done_rounds_have_timing"] = all(
        r.get("t_first_byte_s") is not None and r.get("t_done_s") is not None for r in done_rounds)
    a["polls_nonzero"] = all((r.get("polls") or 0) > 0 for r in rec["rounds"] if r.get("fire"))
    a["rounds_completed"] = f"{len(done_rounds)}/{N_ROUNDS}" + (f" (aborted: {aborted})" if aborted else "")
    if args.arm == "B":
        a["subagent_block_seen"] = any(r.get("sub_seen") for r in rec["rounds"])
    a["window_s"] = round(time.time() - t0, 1)

    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    out_json.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

    # 控制台摘要
    print(json.dumps({
        "tag": tag, "arm": args.arm, "aborted": aborted,
        "rounds_done": len(done_rounds),
        "baseline": rec.get("baseline_lt"), "final": rec.get("final_lt"),
        "round_lt_counts": {k: v.get("longTaskCount") for k, v in rec["packs"].items()
                            if k.startswith("r")},
        "timing": [{"i": r["i"], "fb": r.get("t_first_byte_s"), "done": r.get("t_done_s"),
                    "sub": r.get("sub_seen")} for r in rec["rounds"]],
        "anomalies": rec["anomalies"], "asserts": a,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["A", "B"], required=True)
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--tag", required=True)
    sys.exit(asyncio.run(run(ap.parse_args())))
