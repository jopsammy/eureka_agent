# -*- coding: utf-8 -*-
# F17 R3 —— 兜底对抗注入驱动器（基座 = f17_r1_run_arm.py，R3 改造见 f17 spec §4.4 + Task 4.2/U-3）。
"""F17 R4 Batch C 对抗注入活测驱动器（R3 基座 + 收敛/仪器/消融扩展；探针只落 test_reports/f17_r4/c/）。

R3 主未知量：四兜底候选（K-a/K-b/K-c/K-d）哪个使注入场景收敛（spec §五 R3 行）。
本驱动器承载两类注入 run：
  X 臂「通道断连」（U-3 兑现）= A 臂对话 + 注入轮（默认 r4）fire 后 kill-delay 秒杀自管桥
      → down 秒后 respawn 桥恢复。预期复现 A5-r4/mt4 强形态：核无活动或已终态、
      渲染 processing 悬挂至 300s 轮超时（渲染侧无超时收敛 = R2 判定的共性病灶）。
      注入手法 = popper-sword 手法 3（真进程 kill），结构性复现通道断连时序。
  Y 臂「翻涌饱和」= B 臂 + 多轮连发委派（--sub-rounds 3,4,5），检验 K-c 帧预算哨兵判据
      在持续翻涌下的区分力。
R3 改造（相对 f17_r1 基座）：
  ① snap_hist：轮询 SNAP 逐次落 {t,n,st,ld,wr,sb}（K-d 检出器在线口径的渲染侧状态时序）。
  ② 桥注入钩子：kill_bridge/respawn_bridge（自管桥钉口 F17R3_BRIDGE_PORT=8775 + 独立 sidecar，
     零触碰共享桥 8770；实例侧寻址由 seq 注入 EUREKA_BRIDGE_BASE_URL 重定向）。
  ③ N_ROUNDS 默认 6（X 臂：r1-r3 正常 + r4 注入 + r5-r6 自愈验证）；--sub-rounds 支持多轮委派。

R1 改造（相对 e51b 基座；spec §5.3）：
  ① 送显帧探针接入：复用 F16 e1_cdp_lib / e1_tracing_frames（import，不复制实现）——
     基座自有 Cdp 保留走 SNAP/导出；Tracing 通道走 e1_cdp_lib.connect_page（独立连接）。
     逐轮 Tracing（categories = CATEGORIES + ",blink.user_timing"，即 e3 的 E3_CATEGORIES 加法），
     轮内 FIRE/mark→mutation mark→DrawAndSwap 帧全在 trace 时钟域 ⇒ T4' 事件级 t_first_present 无分箱。
     采集用「事件名过滤收集器」（帧候选 + user_timing 保留，其余仅计数）——防 300s 长窗事件量爆内存
     与浏览器侧 trace 环形缓冲溢出（陷阱⑩：本实例 dataCollected 为结束后批量回传）。
  ② refresh_budget_ms = 8.33（120Hz 实测，e1_refreshrate.json 2026-10-05）；每 run 开跑前用
     e1_refreshrate 的 RAF_SAMPLE_JS + analyze 复跑确认（兼陷阱⑰ rAF 健康检查：最小化 ⇒ 帧数据器械性失真）。
  ③ 口径三修：
     T4' = 事件级 t_first_present_ms（fire mark → #messages 首次 mutation mark → 首个 ≥ mut mark 的送显帧，
           全 trace 时钟域）；SNAP_JS 扩展记录末条 assistant reply_len（T5 修）；
           页内 longtask PerformanceObserver 逐轮 Σ/max（T5 阻塞毫秒 + T1 主线程 850ms 旁证线）；
     T1' = visible_jank_ratio（帧间隔 > refresh_budget_ms 占比）+ frame_gap_p99（送显口径）。
  ④ 记录字段按 spec §5.4；I7 四项（包存在 / rendererProbe 键 / 送显帧序列非空且有序 / stored==recalc）。
环境纪律：EUREKA_INSTANCE_TAG=f17 ⇒ 端口谱 runtime_ports 自动发现本实例 cdp/vite（多开浅隔离，
CDP 单点规避）；窗口须非最小化（ensure_window_visible，陷阱⑰）。
用法：python f17_r3_run_arm.py --arm A --run 1 --tag X1 [--inject-round 4 --kill-delay-s 6 --down-s 30]
      python f17_r3_run_arm.py --arm B --run 1 --tag Y1 [--sub-rounds 3,4,5]
"""
import argparse
import asyncio
import ctypes
import json
import os
import statistics
import subprocess
import sys
import time
import traceback
from collections import Counter
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

import requests
import websockets

# E59：CDP/端口经端口谱 runtime_ports 自动发现（env 由 f17_r1_seq 注入：EUREKA_INSTANCE_TAG=f17）。
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from lib import runtime_ports as rp  # noqa: E402

# F16 探针（import 复用，不改 F16 文件；spec §5.3 函数级落名）
sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live")
import e1_cdp_lib  # noqa: E402
from e1_cdp_lib import FRAME_EVENT_CANDIDATES, connect_page  # noqa: E402
from e1_tracing_frames import CATEGORIES as E1_CATEGORIES, extract_frames, pick_presented_frames  # noqa: E402
from e1_perception_window import aggregate as perception_aggregate  # noqa: E402
from e1_refreshrate import RAF_SAMPLE_JS, analyze as rr_analyze  # noqa: E402

# F17 clump 复现刺探轮（2026-10-06）：自 c/f17_r4c_run_arm.py 逐字复制 + 三处最小增强（探针只落 d/）：
#   ① fire 锚改由 window.__f17fire 直记（红证：页面 user timing 缓冲被高频 measure 挤占 ⇒ 历史 fire_pnow 恒 None）；
#   ② instrument.disp 增补 messageBlocks/updateOneBlock 时刻序列（st.uob）——「内容提交簇」与 SSE 到达簇/送显帧
#      三者同钟域，供判「SSE 簇 → 提交簇 → 送显帧」差在哪一层；
#   ③ INSTRUMENT_DUMP 输出 uob。其余（轮序/委派/消融 flag/判定字段）与 c/ 完全一致。
OUT_DIR = Path(r"d:\eureka_agent\test_reports\f17_r4\d")
ST1_DIR = OUT_DIR / "r6" / "st1"   # F17 R6-St1a：插桩归因证据落点（dumps/ 等）

# ---- R3 桥注入基建：自管桥钉口 + 独立 sidecar（零触碰共享桥 8770） ----
BRIDGE_PORT = int(os.environ.get("F17R4C_BRIDGE_PORT", "8776"))
BRIDGE_SIDECAR = OUT_DIR / "bridge_sidecar.json"
BRIDGE_LOG = OUT_DIR / "bridge_f17r4c.log"
BRIDGE_HEALTHZ = f"http://127.0.0.1:{BRIDGE_PORT}/healthz"


def resolve_my_cdp_port(tag, timeout_s=90):
    """本实例 CDP 口解析 + 归属校验（CDP 单点纪律的守门员）。

    红证（A0' pilot 2026-10-05）：runtime_ports_f17.json 可携 cdp:null 落盘
    （主进程早写 + merge 不覆写既有键）⇒ rp.port('cdp') 静默回退谱 base 9333
    ⇒ run_arm 会 attach 到**共享实例**的渲染层（跨实例驱动事故）。
    解析链：runtime 文件 cdp 非空 → dev_{tag}.log 的 DevTools listening 行兜底；
    候选须经 owner PID ∈ {runtime.pid}（electron main = CDP socket owner）校验，拒不归属者。
    """
    import re as _re
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            data = json.loads(Path(rp.runtime_ports_path()).read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            data = {}
        ports = (data or {}).get("ports") or {}
        cand = ports.get("cdp")
        src = "runtime"
        if not cand:
            src = "devlog"
            try:
                txt = (OUT_DIR / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
                m = _re.findall(r"DevTools listening on ws://[\d.]+:(\d+)", txt)
                cand = int(m[-1]) if m else None
            except Exception:  # noqa: BLE001
                cand = None
        inst_pid = (data or {}).get("pid")
        if cand:
            if inst_pid:
                if str(inst_pid) in port_owner_pids(int(cand)):
                    return int(cand), {"src": src, "cand": cand, "inst_pid": inst_pid,
                                       "verified": True}
            elif int(cand) != 9333:
                # 无 pid 可校验 ⇒ 保守拒收共享默认 9333，其余接受并登记未校验
                return int(cand), {"src": src, "cand": cand, "verified": False}
        time.sleep(3)
    raise RuntimeError(f"本实例 CDP 口 {timeout_s}s 内未解析/未过归属校验（tag={tag}）")

# 类别取 lean（去 disabled-by-default-cc.debug）：消融实证（trace_probe.json，2026-10-05）
# Display::DrawAndSwap 在 lean 下存活（49/178 帧 @6s），冲刷 1-2s；而 cc.debug 长活跃窗
# 体积超线性 ⇒ tracingComplete 60s 不达（run A0 首试红证）。偏差登记于 verdict。
F17_CATEGORIES = "devtools.timeline,cc,viz,gpu,blink.user_timing"
E3_CATEGORIES = E1_CATEGORIES + ",blink.user_timing"   # spec 原案（留档对照）
KEEP_NAMES = set(FRAME_EVENT_CANDIDATES)                # 帧候选 + user_timing 保留，其余仅计数
REFRESH_BUDGET_MS_DEFAULT = 8.33                        # 120Hz 实测（e1_refreshrate.json 2026-10-05）

STABLE_S = float(os.environ.get("E51B_STABLE_S", "75"))  # reload 后稳定窗（勘察 §2.5）
SETTLE_S = 3.0
N_ROUNDS = int(os.environ.get("F17R3_ROUNDS", "6"))      # R3：6 轮（r4 注入 + r5/r6 自愈验证）
SUBAGENT_ROUND = 3     # B 臂默认委派轮（1-based）；R3 可用 --sub-rounds 覆盖为多轮
POLL_S = 0.6
ROUND_TIMEOUT_S = 300.0
GAP_S = 4.0
BASELINE_TRACE_S = 6.0     # 稳定窗末尾的空闲基线短 trace
TRACE_COMPLETE_TIMEOUT_S = 180.0  # 活跃轮冲刷随事件量走（A0 红证 60s 不足）；超时降级不炸 run
REPLY_GUARD = "（请只用一到两句话回应本段内容，不要展开论述，不要调用任何工具，不要写文件。）"

SUBAGENT_TASK_TAIL = (
    "\n\n以上是背景阅读，无需回应。请执行以下任务：用 task 工具拉起恰好 1 个 explore 类型的子代理，"
    "任务内容：统计 d:/eureka_agent/modules 目录（仅此目录，不含子目录递归）下 .py 文件的总数，只回报一个数字。"
    "等该子代理返回后，你用一句话汇总结果。除此之外不要做任何别的事，不要写任何文件。"
)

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


# ---------------- 窗口可见性（陷阱⑰：最小化 ⇒ rAF/送显器械性失真） ----------------

def port_owner_pids(port):
    """端口全部 owner PID 去重（C-2-1 进程类：禁 Select -First 1，双栈可双 LISTEN）。"""
    try:
        r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20)
    except Exception:  # noqa: BLE001
        return []
    pids = set()
    for line in (r.stdout or "").splitlines():
        parts = line.split()
        if len(parts) >= 5 and f":{port}" in parts[1] and parts[3] == "LISTENING":
            pids.add(parts[4])
    return sorted(pids)


def ensure_window_visible(port):
    """按本实例 CDP 口 owner PID 定位 dev 窗口：最小化则 SW_RESTORE；离屏/零尺寸则移回屏内
    （DWM 无 vsync ⇒ BeginFrame 1Hz 兜底 ⇒ rAF 1000ms 众数——pilot_A0 器械性失真红证）；
    SetForegroundWindow（AttachThreadInput 兜底）+ 置顶再撤销防遮挡节流（陷阱⑰）。"""
    try:
        pids = {int(p) for p in port_owner_pids(port)}
    except ValueError:
        pids = set()
    if not pids:
        return {"ok": False, "why": "no-owner-pid", "port": port}
    user32 = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    hits, restored, raised, moved, foregrounded = [], 0, 0, 0, 0
    rects = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def on_win(hwnd, _):
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(hwnd):
            hits.append(hwnd)
        return True

    user32.EnumWindows(on_win, 0)
    for hwnd in hits:
        rc = wintypes.RECT()
        if user32.GetWindowRect(hwnd, ctypes.byref(rc)):
            rects.append([rc.left, rc.top, rc.right, rc.bottom])
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            restored += 1
        # 离屏/过小 ⇒ 移回屏内（无屏内区域 ⇒ 合成器无 vsync ⇒ rAF 1Hz 兜底）
        if rc.right - rc.left < 400 or rc.bottom - rc.top < 300 \
                or rc.left < -1000 or rc.top < -1000 or rc.left > 3000 or rc.top > 2000:
            user32.SetWindowPos(hwnd, 0, 60, 60, 1320, 860, 0x0040)  # SWP_SHOWWINDOW
            moved += 1
        # 前台化（AttachThreadInput 绕过前景锁；SWP_NOACTIVATE 抬窗之外的补足）
        try:
            fg = user32.GetForegroundWindow()
            cur_tid = k32.GetCurrentThreadId()
            fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
            if fg_tid:
                user32.AttachThreadInput(cur_tid, fg_tid, True)
            user32.SetForegroundWindow(hwnd)
            user32.BringWindowToTop(hwnd)
            if fg_tid:
                user32.AttachThreadInput(cur_tid, fg_tid, False)
            foregrounded += 1
        except Exception:  # noqa: BLE001
            pass
        # 置顶再撤销 topmost（抬窗不抢焦点；防全遮挡 ⇒ Chromium 原生遮挡节流）
        SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010
        HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
        if user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                               SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE):
            user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0,
                                SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)
            raised += 1
    return {"ok": True, "pids": sorted(pids), "windows": len(hits), "rects": rects,
            "restored": restored, "moved": moved, "foregrounded": foregrounded,
            "raised_top": raised}


# ---------------- R3 桥注入（popper-sword 手法 3：真进程 kill + respawn） ----------------

def _bridge_env():
    """自管桥 spawn 环境：钉口 8775 + 独立 sidecar（防覆写共享桥 8770 的缺省 sidecar 串扰）。"""
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(BRIDGE_PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(BRIDGE_SIDECAR)
    # F17 R6：账本隔离（同 seq 侧——共享账本被跨支线污染 ⇒ 新桥启动崩）
    if not env.get("EUREKA_SUBMISSION_LEDGER_PATH"):
        env["EUREKA_SUBMISSION_LEDGER_PATH"] = str(OUT_DIR / "submission_ledger_r6.jsonl")
    return env


def bridge_owner_pids():
    """自管桥口的全部 LISTENING owner PID 去重（进程类 I7：禁 Select -First 1）。"""
    try:
        r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20)
    except Exception:  # noqa: BLE001
        return []
    pids = set()
    for line in (r.stdout or "").splitlines():
        parts = line.split()
        if len(parts) >= 5 and f":{BRIDGE_PORT}" in parts[1] and parts[3] == "LISTENING":
            pids.add(parts[4])
    return sorted(pids)


def bridge_healthz(timeout=3):
    import requests as _rq
    try:
        return _rq.get(BRIDGE_HEALTHZ, timeout=timeout).status_code == 200
    except Exception:  # noqa: BLE001
        return False


def kill_bridge():
    """杀自管桥进程树（只杀 BRIDGE_PORT 的 owner；共享桥 8770 不在口上，物理不可误杀）。"""
    pids = bridge_owner_pids()
    for pid in pids:
        subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)
    # 等口释放（owner 归零或 10s 上限）
    t0 = time.time()
    while time.time() - t0 < 10:
        if not bridge_owner_pids():
            break
        time.sleep(0.5)
    still = bridge_owner_pids()
    return {"killed_pids": pids, "port_clear": not still,
            "t_clear_s": round(time.time() - t0, 2)}


def spawn_bridge(healthz_timeout_s=60):
    """respawn 自管桥（seq ensure_bridge 同配方 + 钉口/sidecar env），阻塞至 healthz。"""
    logf = open(BRIDGE_LOG, "ab")
    proc = subprocess.Popen(
        [sys.executable, "-m", "modules.模块0_核适配层.u0_http_bridge"],
        cwd=r"d:\eureka_agent", env=_bridge_env(),
        stdout=logf, stderr=subprocess.STDOUT)
    t0 = time.time()
    while time.time() - t0 < healthz_timeout_s:
        if proc.poll() is not None:
            return {"pid": proc.pid, "healthz": False,
                    "why": f"early-exit rc={proc.returncode}", "wait_s": round(time.time() - t0, 1)}
        if bridge_healthz():
            return {"pid": proc.pid, "healthz": True, "wait_s": round(time.time() - t0, 1)}
        time.sleep(1.0)
    return {"pid": proc.pid, "healthz": False, "why": f"healthz {healthz_timeout_s}s 超时",
            "wait_s": round(time.time() - t0, 1)}


# ---------------- CDP 基建（基座保留：SNAP/导出/FILL/FIRE 走此连接） ----------------

def get_page_ws(cdp_http):
    # 本实例 CDP 口（free_scan + 归属校验）独占 ⇒ 端点上全部 target 均属本实例；
    # vite sequential 只记谱期望口（实际可顺延 5173→5174），故按 51x 前缀匹配 + 兜底任意非空 page。
    resp = requests.get(f"{cdp_http}/json/list", timeout=5)
    try:
        targets = resp.json()
    except Exception as e:  # noqa: BLE001
        # 非 JSON 响应：把原始报文带回（A0'' 红证：同端点 seq 侧 200、run_arm 侧空响应 100 连发——
        # 只带异常类型不带报文，归因只能猜）
        raise RuntimeError(f"CDP /json/list 非 JSON（HTTP {resp.status_code}）："
                           f"{resp.text[:200]!r} [{type(e).__name__}]")
    pages = [t for t in targets if t.get("type") == "page" and t.get("url")]
    pref = [t for t in pages if "127.0.0.1:51" in t["url"]]
    tgt = (pref or pages)[0] if (pref or pages) else None
    if not tgt:
        raise RuntimeError("渲染页 target 未找到")
    return tgt["webSocketDebuggerUrl"], tgt["url"]


class Cdp:
    def __init__(self, cdp_http):
        self._id = 0
        self.cdp_http = cdp_http

    async def __aenter__(self):
        ws_url, page_url = get_page_ws(self.cdp_http)
        self.page_url = page_url
        self.ws = await websockets.connect(ws_url, max_size=80 * 1024 * 1024)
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

# T4'：FIRE 前打 user_timing mark（落 trace ⇒ fire→mut→首帧全在 trace 时钟域，无 0.6s 分箱）
FIRE_MARK_JS = r"""
((mk) => {
  try { performance.mark(mk); } catch (e) {}
  try { window.__f17fire = window.__f17fire || {}; window.__f17fire[mk] = Math.round(performance.now() * 10) / 10; } catch (e) {}
  if (window.__f17mut) { window.__f17mut.gated = true; }  // A0x10：开启 mut 观察门（fire 后突变才计）
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return { ok: true, marked: mk };
})
"""

# 轻量轮询：基座字段 + T5 修（末条 assistant reply_len）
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
    let lastReplyLen = null, lastTextBlocks = 0;
    if (last && last.role === 'assistant') {
      let sum = 0, n = 0;
      for (const b of lastBlocks) {
        // A0x10：Cherry 文本块 type='main_text'（types/newMessage.ts:25 MAIN_TEXT='main_text'）
        if ((b.type === 'main_text' || b.type === 'text') && typeof b.content === 'string') {
          sum += b.content.length; n++;
        }
      }
      if (n > 0) { lastReplyLen = sum; lastTextBlocks = n; }
    }
    return {
      topic, n: ids.length,
      lastRole: last ? last.role : null,
      lastStatus: last ? (last.status || null) : null,
      lastNBlocks: lastBlocks.length,
      lastReplyLen: lastReplyLen, lastTextBlocks: lastTextBlocks,
      lastWriting: lastBlocks.some(b => b.type === 'subagent' && b.status === 'writing'),
      lastErrText: (() => {
        if (!last || last.role !== 'assistant') return null;
        for (const b of lastBlocks) {
          if (b && b.type === 'error' && b.error && b.error.message) return String(b.error.message);
        }
        return null;
      })(),
      pnow: Math.round(performance.now() * 10) / 10,
      loading: !!(nm.loadingByTopic || {})[topic],
      subBlocks: allSub.length,
      subWriting: allSub.filter(b => b.status === 'writing').length,
      ta: document.querySelectorAll('textarea').length,
      vis: document.visibilityState
    };
  } catch (e) { return { __err__: String(e) }; }
})()
"""

# ---- R4C 仪器（零产品码；运行时注装）-------------------------------------------

# 仪器注装：SSE 到达计数（fetch tee，U-1 同法）+ dispatch 计数 + 动画 1Hz 采样。
# St1a v2（2026-10-07）：+ muts（#messages 文本突变全序列：时刻/类型/新增字符/目标类）
# + raf（连续帧拍序列）+ origin（timeOrigin/nav 观测自检锚）；arr delta 长度提取扩展 data.delta。
INSTRUMENT_JS = r"""
(() => {
  if (window.__f17r4c && window.__f17r4c.v >= 2) return JSON.stringify({ already: true });
  const st = window.__f17r4c = {
    v: 2, t0: Math.round(performance.now() * 10) / 10,
    arr: [], disp: {}, anim: [], errs: [], hooks: {}, uob: [], reads: [], muts: [], raf: []
  };
  const dec = new TextDecoder();
  const now = () => Math.round(performance.now() * 10) / 10;
  function clsOf(node) {
    try {
      const el = (node && node.nodeType === 3) ? node.parentElement : node;
      return el ? String(el.className || '').slice(0, 60) : '';
    } catch (e) { return ''; }
  }
  // ---- St1a：可见更新观测（#messages 内文本真实变化全序列）----
  try {
    st.mo = new MutationObserver((muts) => {
      const t = now();
      for (const m of muts) {
        const tg = m.target;
        // 红证修复②：characterData 的 target 是 Text 节点（无 .closest）——须取其 parentElement
        const el = (tg && tg.nodeType === 3) ? tg.parentElement : tg;
        let inMsg = false;
        try { inMsg = !!(el && el.closest && el.closest('#messages')); } catch (e) {}
        if (!inMsg) continue;
        if (m.type === 'characterData') {
          const nl = (tg.data || '').length; const ol = (m.oldValue || '').length;
          st.muts.push([t, 'cd', nl - ol, clsOf(tg)]);
        } else {
          let add = 0;
          for (const n of (m.addedNodes || [])) { try { add += (n.textContent || '').length; } catch (e) {} }
          if (add > 0) st.muts.push([t, 'cl', add, clsOf(m.target)]);
        }
      }
      if (st.muts.length > 30000) st.muts.splice(0, 15000);
    });
    st.mo.observe(document.body || document.documentElement,
                  { childList: true, subtree: true, characterData: true, characterDataOldValue: true });
    st.hooks.muts = true;
  } catch (e) { st.errs.push('muts:' + String(e).slice(0, 120)); }
  // ---- St1a：rAF 帧拍序列（送显节拍代理；连续记录）----
  try {
    const tick = () => {
      st.raf.push([now()]);   // 红证修复：统一数组形（旧素数形致窗口过滤恒空）
      if (st.raf.length > 60000) st.raf.splice(0, 30000);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    st.hooks.raf = true;
  } catch (e) { st.errs.push('raf:' + String(e).slice(0, 120)); }
  // ---- St1a：观测自检锚（reload 类：timeOrigin/nav/visibility）----
  try {
    const nav = performance.getEntriesByType('navigation')[0];
    st.origin = { tO: performance.timeOrigin, nav: (nav && nav.type) || null,
                  href: location.href, vis: document.visibilityState, installed: st.t0 };
  } catch (e) { st.errs.push('origin:' + String(e).slice(0, 120)); }
  function tapSSE(stream, tag) {
    const reader = stream.getReader();
    let buf = '';
    (async () => {
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          try {
            st.reads.push([now(), (value && (value.byteLength || value.length)) || 0]);
            if (st.reads.length > 60000) st.reads.splice(0, 30000);
          } catch (e) {}
          buf += dec.decode(value, { stream: true });
          let idx;
          while ((idx = buf.indexOf('\n\n')) >= 0) {
            const frame = buf.slice(0, idx);
            buf = buf.slice(idx + 2);
            const lines = frame.split('\n');
            for (const ln of lines) {
              if (ln.indexOf('data:') !== 0) continue;
              const payload = ln.slice(5).trim();
              if (payload === '[DONE]') continue;
              try {
                const obj = JSON.parse(payload);
                const ct = (obj && obj.type) || 'unknown';
                let len = null;
                if (typeof obj.text === 'string') len = obj.text.length;
                else if (obj.data && typeof obj.data.delta === 'string') len = obj.data.delta.length;
                else if (obj.data && typeof obj.data.text === 'string') len = obj.data.text.length;
                st.arr.push([now(), 'sse:' + ct, len, tag]);
                if (st.arr.length > 400000) st.arr.splice(0, 200000);
              } catch (e) { st.errs.push('parse:' + String(e).slice(0, 80)); }
            }
          }
        }
      } catch (e) { st.errs.push('sseTee:' + String(e).slice(0, 120)); }
    })();
  }
  const origFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    const url = typeof input === 'string' ? input : ((input && input.url) || '');
    if (!(url.indexOf('/v1/agents/') >= 0 && url.indexOf('/messages') >= 0)) return origFetch(input, init);
    return origFetch(input, init).then((resp) => {
      try {
        if (resp && resp.body && resp.headers &&
            (resp.headers.get('content-type') || '').indexOf('text/event-stream') >= 0) {
          const parts = resp.body.tee();
          let tag = '';
          const si = url.indexOf('/sessions/');
          if (si >= 0) tag = url.slice(si + 10, si + 22);
          tapSSE(parts[1], tag);
          return new Response(parts[0], { status: resp.status, statusText: resp.statusText, headers: resp.headers });
        }
      } catch (e) { st.errs.push('fetchWrap:' + String(e).slice(0, 120)); }
      return resp;
    });
  };
  st.hooks.sse = true;
  try {
    const origDispatch = window.store.dispatch;
    window.store.dispatch = function (action) {
      try {
        const t = (action && action.type) || '?';
        st.disp[t] = (st.disp[t] || 0) + 1;
        if (t === 'messageBlocks/updateOneBlock') {
          st.uob.push([now()]);
          if (st.uob.length > 40000) st.uob.splice(0, 20000);
        }
      } catch (e) {}
      return origDispatch.apply(this, arguments);
    };
    st.hooks.dispatch = true;
  } catch (e) { st.errs.push('dispatchWrap:' + String(e).slice(0, 120)); }
  const KNOWN = ['react-spinners-BeatLoader-beat', 'animation-rotate', 'antSpinMove', 'antRotate'];
  st.anim_timer = setInterval(() => {
    try {
      const anims = (typeof document.getAnimations === 'function') ? document.getAnimations() : [];
      let runK = 0, pauK = 0, runO = 0, pauO = 0;
      const names = {};
      for (const a of anims) {
        let it = null;
        try { it = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming().iterations : null; } catch (e) {}
        const nm = a.animationName || '';
        const isDeco = (KNOWN.indexOf(nm) >= 0) || (it === Infinity);
        if (isDeco) {
          if (a.playState === 'running') runK++;
          else if (a.playState === 'paused') pauK++;
          if (nm) names[nm] = (names[nm] || 0) + 1;
        } else {
          if (a.playState === 'running') runO++;
          else if (a.playState === 'paused') pauO++;
        }
      }
      st.anim.push([Math.round(performance.now()), runK, pauK, runO, pauO, names]);
      if (st.anim.length > 20000) st.anim.splice(0, 10000);
    } catch (e) { st.errs.push('anim:' + String(e).slice(0, 100)); }
  }, 1000);
  st.hooks.anim = true;
  st.installed_at = now();
  return JSON.stringify({ ok: true, hooks: st.hooks, t: st.installed_at });
})()
"""

# 仪器读取（窗口过滤；p0/p1 = 页时钟 ms；lim = 返回 deltas 上限）。JS 内禁用其它 %。
INSTRUMENT_READ_JS = r"""
((p0, p1, lim) => {
  const st = window.__f17r4c;
  if (!st) return { __missing__: true };
  const inW = st.arr.filter((x) => x[0] >= p0 && x[0] <= p1);
  const byType = {};
  const deltas = [];
  for (const x of inW) {
    const t = x[1];
    byType[t] = (byType[t] || 0) + 1;
    if ((t === 'sse:text-delta' || t === 'sse:reasoning-delta') && deltas.length < lim) {
      deltas.push([x[0], t, x[2]]);
    }
  }
  const anim = st.anim.filter((x) => x[0] >= p0 && x[0] <= p1);
  return { disp: Object.assign({}, st.disp), arr_n: inW.length, arr_all: st.arr.length,
           byType, deltas, anim, errs: st.errs.slice(-20), t0: st.t0,
           now: Math.round(performance.now()) };
})(%d, %d, %d)
"""

# 消融开关置位（reload 前调用；跨 reload 持久）。
FLAG_SET_JS = r"""
((flags) => {
  const out = { applied: [], readback: {} };
  for (const f of flags) {
    const key = 'featureFlag.' + f.k;
    if (f.v === 'off') { localStorage.setItem(key, 'off'); out.applied.push([key, 'off']); }
    else if (f.v === 'on') { localStorage.setItem(key, 'on'); out.applied.push([key, 'on']); }
    else { localStorage.removeItem(key); out.applied.push([key, 'clear']); }
  }
  for (const k of ['turnSentinel', 'frameBudgetSentinel', 'deltaForceCommit']) {
    out.readback[k] = localStorage.getItem('featureFlag.' + k);
  }
  return JSON.stringify(out);
})
"""

# 模块在场自检（Batch B 代码加载证明）+ flag 读回。
MODULE_SELFCHECK_JS = r"""
(async () => {
  const out = { ls: {} };
  try {
    out.ts = !!localStorage.getItem('featureFlag.turnSentinel');
  } catch (e) { out.lsErr = String(e).slice(0, 120); }
  for (const k of ['turnSentinel', 'frameBudgetSentinel', 'deltaForceCommit', 'burstReveal']) {
    try { out.ls[k] = localStorage.getItem('featureFlag.' + k); } catch (e) {}
  }
  try {
    const m = await import('/src/utils/featureFlags.ts');
    out.flagsModule = true;
    out.turnSentinelEnabled = m.isTurnSentinelEnabled();
    out.frameBudgetEnabled = m.isFrameBudgetSentinelEnabled();
    out.deltaForceCommitEnabled = m.isDeltaForceCommitEnabled();
    // F17 R6：分帧揭示旗标实证（YR6 消融臂判定门）
    out.burstRevealEnabled = m.isBurstRevealEnabled ? m.isBurstRevealEnabled() : null;
  } catch (e) { out.flagsModuleErr = String(e).slice(0, 200); }
  try {
    const sm = await import('/src/services/messageStreaming/turnConvergenceSentinel.ts');
    out.sentinelModule = true;
    out.T_DIV_MS = sm.TURN_SENTINEL_CONSTANTS && sm.TURN_SENTINEL_CONSTANTS.T_DIV_MS;
    out.T_ACK_MS = sm.TURN_SENTINEL_CONSTANTS && sm.TURN_SENTINEL_CONSTANTS.T_ACK_MS;
  } catch (e) { out.sentinelModuleErr = String(e).slice(0, 200); }
  try {
    // F17 R6：揭示调度件在场自检（器械就绪门）
    const br = await import('/src/services/messageStreaming/burstRevealScheduler.ts');
    out.burstRevealModule = !!br.withBurstReveal;
    out.burstRevealConstants = br.BURST_REVEAL_CONSTANTS
      ? { seg: br.BURST_REVEAL_CONSTANTS.SEGMENTS_PER_REVEAL,
          queuedMs: br.BURST_REVEAL_CONSTANTS.QUEUED_ARRIVAL_MS } : null;
  } catch (e) { out.burstRevealModuleErr = String(e).slice(0, 200); }
  return out;
})()
"""

# bridgeBaseURL 就绪检查（D_div/D_self 前提）。
BRIDGE_URL_JS = r"""
(() => {
  try {
    const st = window.store.getState();
    return JSON.stringify({
      bridgeBaseURL: (st.runtime || {}).bridgeBaseURL || null,
      apiActualPort: st.runtime.apiServerActualPort || null
    });
  } catch (e) { return JSON.stringify({ err: String(e).slice(0, 200) }); }
})()
"""

# DOM 级收敛断言（收敛文案在场 + 重试入口在场）。
# 口径（源码勘察）：单条 assistant 消息不构成 multi-model 组 ⇒ 无 .group-menu-bar；
# 重试入口 = MessageMenubar（.menubar，hover 显影但恒在 DOM）中的 lucide RefreshCw 图标
# （MessageMenubar.tsx:747-784 assistant-regenerate ⇒ <RefreshIcon> = lucide RefreshCw）。
DOM_CHECKS_JS = r"""
(() => {
  try {
    const main = document.querySelector('#messages');
    const txt = main ? (main.innerText || '') : '';
    const hasConvText = /按中断结算|回合中断|回合受理超时/.test(txt);
    const retryBtns = document.querySelectorAll('.group-menu-bar .anticon-reload').length;
    const refreshLike = document.querySelectorAll(
      '#messages .lucide-refresh-cw, #messages .anticon-reload').length;
    const menubarN = document.querySelectorAll('#messages .menubar').length;
    const menubarBtns = document.querySelectorAll('#messages .menubar .message-action-button').length;
    return { hasConvText, retryBtns, refreshLike, menubarN, menubarBtns, textSample: txt.slice(-500) };
  } catch (e) { return { err: String(e).slice(0, 200) }; }
})()
"""

# 全量仪器读取（end-of-run 落盘；per-round 读因历史 fire_pnow 缺失不可靠——离线按 snap 锚切片）。
INSTRUMENT_DUMP_JS = r"""
(() => {
  const st = window.__f17r4c;
  if (!st) return { __missing__: true };
  return {
    t0: st.t0, now: Math.round(performance.now()),
    arr: st.arr.slice(-30000), anim: st.anim.slice(-30000), uob: (st.uob || []).slice(-30000),
    reads: (st.reads || []).slice(-20000),
    muts: (st.muts || []).slice(-40000), raf: (st.raf || []).slice(-40000),
    origin: st.origin || null,
    disp: Object.assign({}, st.disp), errs: st.errs.slice(-40)
  };
})()
"""

# ---- St1a：轮内窗口全量序列 dump（reads/arr/uob/muts/raf + 观测自检锚）----------------
ST1_DUMP_JS = r"""
((p0, p1) => {
  const st = window.__f17r4c;
  if (!st) return { __missing__: true };
  const r2 = (x) => Math.round(x * 10) / 10;
  const tv = (x) => (Array.isArray(x) ? x[0] : x);   // raf 兼容素数形（旧缺陷遗留）
  const w = (arr, lim) => (arr || []).filter((x) => tv(x) >= p0 && tv(x) <= p1).slice(0, lim);
  let nav = null;
  try { const n0 = performance.getEntriesByType('navigation')[0]; nav = (n0 && n0.type) || null; } catch (e) {}
  return {
    v: st.v, t0: st.t0, now: r2(performance.now()),
    time_origin: performance.timeOrigin, nav_type: nav,
    origin: st.origin || null,
    reads: w(st.reads, 20000).map((x) => [r2(x[0]), x[1]]),
    arr: w(st.arr, 40000).map((x) => [r2(x[0]), x[1], x[2]]),
    uob: w(st.uob, 40000).map((x) => [r2(x[0])]),
    muts: w(st.muts, 40000).map((x) => [r2(x[0]), x[1], x[2], x[3]]),
    raf: w(st.raf, 40000).map((x) => [r2(tv(x))]),
    errs: (st.errs || []).slice(-30),
    counts_all: { arr: st.arr.length, reads: st.reads.length, uob: (st.uob || []).length,
                  muts: (st.muts || []).length, raf: (st.raf || []).length }
  };
})(%d, %d)
"""

# ---- St1b：React DevTools hook 探针（须在 app JS 前注入；Page.addScriptToEvaluateOnNewDocument）----
# 每 commit 遍历 fiber（flags&1=PerformedWork）采「组件名 × 次数 + actualDuration(DEV)」——
# 组件级重渲染清单 + 渲染耗时。walk 恒开（本 run 为刺探专用）；walk_ms 随行记录可扣除。
ST1B_HOOK_JS = r"""
(() => {
  if (window.__st1b) return;
  const st = window.__st1b = { commits: [], commits_n: 0, walk: true, errs: [], t0: Math.round(performance.now() * 10) / 10 };
  st.objGen = new WeakMap();
  st.genN = 0;
  function genOf(o) {
    if (!o || typeof o !== 'object') return 0;
    let g = st.objGen.get(o);
    if (!g) { g = ++st.genN; st.objGen.set(o, g); }
    return g;
  }
  function nameOf(f) {
    try {
      let t = f.type || f.elementType;
      for (let i = 0; i < 5 && t; i++) {
        if (typeof t === 'string') return t;
        if (typeof t === 'function') return t.displayName || t.name || 'fn';
        const nm = t.displayName || t.name;
        if (nm) return nm;
        const nx = t.type || t.render || (t._payload && t._payload.value) || null;
        if (!nx || nx === t) break;
        t = nx;
      }
      const tagNames = { 3: 'HostRoot', 7: 'Fragment', 11: 'ForwardRef', 15: 'MemoComponent' };
      return tagNames[f.tag] || ('tag' + f.tag);
    } catch (e) { return 'unknown'; }
  }
  function walkCommit(root) {
    st.commits_n++;
    st.lastRoot = root;
    if (!st.walk) return;
    const t0 = performance.now();
    const rec = { t: Math.round(t0 * 10) / 10, comps: {}, dur: {}, total: 0, n: st.commits_n, mb: [], mb_info: [], chain_info: [], self: {}, seeds: [], seed_chains: [] };
    // 浅层渲染种子（深度升序）+ 祖先链（St2d：骑乘源定源）
    let minDepth = 99;
    // 递归：self-time = actualDuration − Σ(直接子)actualDuration（子树累计即约 self+children）
    function visit(f, depth) {
      let childSum = 0;
      let c = f.child;
      while (c) { childSum += visit(c, depth + 1); c = c.sibling; }
      const ad = (typeof f.actualDuration === 'number' && f.actualDuration > 0) ? f.actualDuration : 0;
      const alt = f.alternate;
      let rendered = false;
      try {
        rendered = alt === null || alt.memoizedProps !== f.memoizedProps || alt.memoizedState !== f.memoizedState;
      } catch (e) {}
      if (rendered) {
        const nm = nameOf(f);
        const self = Math.max(0, ad - childSum);
        rec.comps[nm] = (rec.comps[nm] || 0) + 1;
        if (ad > 0) rec.dur[nm] = Math.round(((rec.dur[nm] || 0) + ad) * 100) / 100;
        if (self > 0) rec.self[nm] = Math.round(((rec.self[nm] || 0) + self) * 100) / 100;
        if (depth <= minDepth + 1 && rec.seed_chains.length < 8) {
          minDepth = Math.min(minDepth, depth);
          const chain = [];
          let pf = f.return;
          while (pf && chain.length < 12) { chain.push(nameOf(pf)); pf = pf.return; }
          rec.seed_chains.push([nm, depth, Math.round(self * 100) / 100, chain]);
        }
        if (rec.seeds.length < 40) rec.seeds.push([nm, depth, Math.round(self * 100) / 100]);
        if (nm === 'MessageBlockRenderer' || nm === 'MessageContent' || nm === 'MessageItem' || nm === 'MessageGroup') {
          try {
            const mp = f.memoizedProps || {};
            const ap = (alt && alt.memoizedProps) || {};
            const tag = nm === 'MessageBlockRenderer' ? 'MB' : nm === 'MessageContent' ? 'MC' : nm === 'MessageItem' ? 'MI' : 'MG';
            if (rec.chain_info.length < 48) {
              rec.chain_info.push({
                n: tag,
                mid: mp.message && mp.message.id ? String(mp.message.id).slice(0, 12) : null,
                msgSame: ap.message === mp.message ? 1 : 0,
                blocksSame: ap.blocks === mp.blocks ? 1 : 0,
                idxInMsg: mp.message && Object.prototype.hasOwnProperty.call(mp.message, 'index') ? 1 : 0,
                topicSame: ap.topic === mp.topic ? 1 : 0,
                pchg: alt !== null && ap !== mp ? 1 : 0,
                schg: alt !== null && alt.memoizedState !== f.memoizedState ? 1 : 0,
                msgGen: mp.message ? genOf(mp.message) : 0,
                idxVal: mp.message && typeof mp.message.index === 'number' ? mp.message.index : null,
                upd: mp.message && mp.message.updatedAt ? String(mp.message.updatedAt).slice(-6) : null
              });
            }
            if (nm === 'MessageBlockRenderer') {
              const mid = mp.message && mp.message.id;
              if (mid) {
                const s = String(mid).slice(0, 14);
                if (rec.mb.indexOf(s) < 0 && rec.mb.length < 24) rec.mb.push(s);
              }
              if (rec.mb_info.length < 24) {
                rec.mb_info.push([
                  mid ? String(mid).slice(0, 12) : null,
                  alt !== null && ap !== mp ? 1 : 0,
                  alt !== null && alt.memoizedState !== f.memoizedState ? 1 : 0
                ]);
              }
            }
          } catch (e3) {}
        }
        return ad;
      }
      return ad;
    }
    let total = 0;
    try { total = visit(root.current, 0); } catch (e) {}
    rec.total = Math.round(total * 100) / 100;
    const selfEntries = Object.entries(rec.self).sort((a, b) => b[1] - a[1]).slice(0, 12);
    rec.self_top = selfEntries;
    try { rec.root_ms = (root && root.current && typeof root.current.actualDuration === 'number') ? Math.round(root.current.actualDuration * 100) / 100 : null; } catch (e) { rec.root_ms = null; }
    rec.walk_ms = Math.round((performance.now() - t0) * 100) / 100;
    if (st.commits.length > 1500) st.commits.splice(0, 750);
    st.commits.push(rec);
  }
  const hook = {
    renderers: new Map(), _id: 0, supportsFiber: true,
    inject(renderer) { hook._id += 1; hook.renderers.set(hook._id, renderer); return hook._id; },
    onCommitFiberRoot(id, root, prio, err) { try { walkCommit(root); } catch (e) { st.errs.push('w:' + String(e).slice(0, 120)); } },
    onCommitFiberUnmount() {},
    onPostCommitFiberRoot() {},
    checkDCE() {}
  };
  try {
    Object.defineProperty(window, '__REACT_DEVTOOLS_GLOBAL_HOOK__', { value: hook, writable: false, configurable: true });
  } catch (e) {
    try { window.__REACT_DEVTOOLS_GLOBAL_HOOK__ = hook; } catch (e2) {}
  }
})();
"""

# 轮内 hook 摘要（窗口过滤；top 组件按出现次数/耗时）
ST1B_ROUND_SUM_JS = r"""
((p0, p1) => {
  const st = window.__st1b;
  if (!st) return { __missing__: true };
  const cs = (st.commits || []).filter((c) => c.t >= p0 && c.t <= p1);
  const byCount = {}, byDur = {}, mbSeen = {};
  let totalDur = 0, walk = 0;
  for (const c of cs) {
    totalDur += c.total || 0; walk += c.walk_ms || 0;
    for (const k in c.comps) byCount[k] = (byCount[k] || 0) + c.comps[k];
    for (const k in (c.dur || {})) byDur[k] = Math.round(((byDur[k] || 0) + c.dur[k]) * 100) / 100;
    for (const id of (c.mb || [])) mbSeen[id] = (mbSeen[id] || 0) + 1;
  }
  const top = (o) => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 18);
  return { n_commits: cs.length, commits_n_total: st.commits_n,
           walk_ms_total: Math.round(walk * 100) / 100, total_dur_ms: Math.round(totalDur * 100) / 100,
           mb_seen: Object.entries(mbSeen).sort((a, b) => b[1] - a[1]).slice(0, 14),
           fasttail: window.__f17_fasttail ? { hits: window.__f17_fasttail.hits, syncs: window.__f17_fasttail.syncs } : null,
           fastlane: window.__f17_fastlane ? { publishes: window.__f17_fastlane.publishes, deliveries: window.__f17_fastlane.deliveries,
             coalesced: window.__f17_fastlane.coalesced, budgetExceeded: window.__f17_fastlane.budgetExceeded,
             degradedFrames: window.__f17_fastlane.degradedFrames, maxDeliveryMs: window.__f17_fastlane.maxDeliveryMs,
             laneJumps: window.__f17_fastlane.laneJumps, lastJumpLagMs: window.__f17_fastlane.lastJumpLagMs } : null,
           fastlane_view: window.__f17_fastlane_view ? { deliveries: window.__f17_fastlane_view.deliveries,
             staleSkips: window.__f17_fastlane_view.staleSkips } : null,
           top_by_count: top(byCount), top_by_dur: top(byDur), errs: (st.errs || []).slice(-5) };
})(%d, %d)
"""

# ---- St1b 纤维普查（存在性直证 + Markdown 纤维 props 内容回读）----
ST1B_FIBER_CENSUS_JS = r"""
((bid) => {
  const st = window.__st1b;
  const root = st && st.lastRoot;
  if (!root || !root.current) return { __missing__: true };
  function nm(f) {
    try {
      let t = f.type || f.elementType;
      for (let i = 0; i < 5 && t; i++) {
        if (typeof t === 'string') return t;
        if (typeof t === 'function') return t.displayName || t.name || 'fn';
        if (t.displayName || t.name) return t.displayName || t.name;
        const nx = t.type || t.render || (t._payload && t._payload.value) || null;
        if (!nx || nx === t) break;
        t = nx;
      }
      return 'tag' + f.tag;
    } catch (e) { return '?'; }
  }
  const counts = {};
  let md_bid_len = null;
  const md_sample = [];
  const stack = [root.current];
  while (stack.length) {
    const f = stack.pop();
    if (!f) continue;
    const n = nm(f);
    counts[n] = (counts[n] || 0) + 1;
    if (n === 'Markdown') {
      try {
        const blk = f.memoizedProps && f.memoizedProps.block;
        if (blk && blk.id === bid) md_bid_len = (blk.content || '').length;
        md_sample.push({ id: blk && blk.id ? String(blk.id).slice(0, 16) : null,
                         len: blk && typeof blk.content === 'string' ? blk.content.length : null });
      } catch (e) {}
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const top = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 25);
  return { mb_total: counts['MessageBlockRenderer'] || 0, md_total: counts['Markdown'] || 0,
           msg_content_total: counts['MessageContent'] || 0, msg_item_total: counts['MessageItem'] || 0,
           md_for_bid_len: md_bid_len, total_fibers: total, counts_top: top, md_sample: md_sample.slice(0, 8) };
})(%s)
"""

# ---- St1b 收尾套件：census / 成本矩阵 / markdown 消融 / 窄化原型开关实验 ----
ST1B_SUITE_JS = r"""
(async () => {
  const out = { ok: false, steps: {} };
  try {
    const st = window.__st1b;
    const store = window.store;
    if (!st || !store || !store.getState) { out.why = 'no-hook-or-store'; return JSON.stringify(out); }
    const nextRaf = () => new Promise((r) => requestAnimationFrame((t) => r(t)));
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const now = () => Math.round(performance.now() * 100) / 100;
    const r2 = (x) => Math.round(x * 100) / 100;
    const s = store.getState();
    const ents = (s.messageBlocks || {}).entities || {};
    const msgs = s.messages || {};
    const topic = msgs.currentTopicId;
    const ids = (msgs.messageIdsByTopic || {})[topic] || [];
    let mounted = null;
    for (let k = ids.length - 1; k >= 0; k--) {
      const m = (msgs.entities || {})[ids[k]];
      if (!m || m.role !== 'assistant' || !Array.isArray(m.blocks)) continue;
      for (const bid of m.blocks) {
        const b = ents[bid];
        if (b && (b.type === 'main_text' || b.type === 'text') && typeof b.content === 'string' && b.content.length > 0) {
          mounted = b; break;
        }
      }
      if (mounted) break;
    }
    if (!mounted) { out.why = 'no-mounted-block'; return JSON.stringify(out); }
    const bid = mounted.id;
    const base = mounted.content;
    out.base_len = base.length;
    out.bid = bid;
    let targetMsg = null;
    for (let k = 0; k < ids.length; k++) {
      const m = (msgs.entities || {})[ids[k]];
      if (m && Array.isArray(m.blocks) && m.blocks.indexOf(bid) >= 0) { targetMsg = String(m.id).slice(0, 14); break; }
    }
    if (!targetMsg) targetMsg = mounted.messageId ? String(mounted.messageId).slice(0, 14) : null;
    out.target_msg = targetMsg;
    out.dom = { nodes: (document.querySelector('#messages') || document).querySelectorAll('*').length,
                msg_items: document.querySelectorAll('#messages [class*="message-"]').length };
    const measure = async (content) => {
      let muts = 0, mut_dt = null;
      const mo = new MutationObserver((ms) => { muts += ms.length; if (mut_dt === null) mut_dt = now(); });
      mo.observe(document.body || document.documentElement, { childList: true, subtree: true, characterData: true });
      const t0 = now();
      store.dispatch({ type: 'messageBlocks/updateOneBlock', payload: { id: bid, changes: { content: content } } });
      const t1 = now();
      const r1 = await nextRaf(); const r2f = await nextRaf();
      await sleep(60);
      mo.disconnect();
      let len_after = null;
      try { len_after = (((store.getState().messageBlocks || {}).entities || {})[bid] || {}).content || ''; len_after = len_after.length; } catch (e) {}
      return { t: [r2(t1 - t0), r2(r1 - t0), r2(r2f - t0)], muts: muts,
               mut_dt: mut_dt === null ? null : r2(mut_dt - t0), len_after: len_after };
    };
    const sumCommit = (t0) => {
      const cs = (st.commits || []).filter((c) => c.t >= t0 && c.t <= t0 + 1500);
      let dur = 0, walk = 0;
      let main = null, mainKind = null, fallback = null, fallbackScore = -1;
      for (const c of cs) {
        dur += c.total || 0; walk += c.walk_ms || 0;
        let score = 0;
        for (const k in (c.comps || {})) score += c.comps[k];
        if (score > fallbackScore) { fallbackScore = score; fallback = c; }
        if (!main && targetMsg && (c.mb || []).indexOf(targetMsg) >= 0) { main = c; mainKind = 'dispatch(target-mb)'; }
      }
      if (!main) {
        for (const c of cs) { if ((c.comps || {})['MessageBlockRenderer'] > 0) { main = c; mainKind = 'MB-any'; break; } }
      }
      if (!main) { main = fallback; mainKind = 'fallback(NO-MB!)'; }
      const picked = main;
      const compsTop = picked ? Object.entries(picked.comps).sort((a, b) => b[1] - a[1]).slice(0, 22) : null;
      const durTop = picked ? Object.entries(picked.dur || {}).sort((a, b) => b[1] - a[1]).slice(0, 16) : null;
      const recent = cs.slice(-8).map((c) => {
        let score = 0;
        for (const k in (c.comps || {})) score += c.comps[k];
        return { fibers: score, mb: c.mb || [], mb_n: (c.comps || {})['MessageBlockRenderer'] || 0 };
      });
      return { n_commits: cs.length, sum_dur: r2(dur), walk_ms: r2(walk),
               picked_kind: mainKind, dispatch_n: (picked && picked.comps['MessageBlockRenderer']) || 0,
               main_mb: picked ? (picked.mb || []) : null,
               main_mb_info: picked ? (picked.mb_info || []) : null,
               main_chain: picked ? (picked.chain_info || []) : null,
               main_self_top: picked ? (picked.self_top || []) : null,
               main_seeds: picked ? (picked.seeds || []) : null,
               main_seed_chains: picked ? (picked.seed_chains || []) : null,
               main_total: picked ? picked.total : null, main_root_ms: picked ? picked.root_ms : null,
               main_fibers: picked ? (function () { let s = 0; for (const k in (picked.comps || {})) s += picked.comps[k]; return s; })() : null,
               main_comps: compsTop, main_dur: durTop, recent: recent };
    };
    // A. census（ctrl 同内容）——组件级重渲染清单
    {
      const t0 = now();
      const m = await measure(base);
      out.steps.census = { m: m, c: sumCommit(t0) };
    }
    // B. 成本矩阵（L×S；含 per-commit 组件/耗时）
    out.steps.cost = [];
    for (const g of [[500, 5], [8000, 5], [50000, 5]]) {
      const content = 'a'.repeat(g[0]) + 'x'.repeat(g[1]);
      const t0 = now();
      const m = await measure(content);
      out.steps.cost.push({ L: g[0], S: g[1], m: m, c: sumCommit(t0) });
      await sleep(80);
    }
    // C. markdown 消融（纯文本 vs 重 markdown vs 真实内容）
    const mdHeavy = ('# H\n\n- item\n\n').repeat(40) + '```js\n' + 'const x = 1;\n'.repeat(120) + '```\n';
    const plain = 'a'.repeat(6000);
    out.steps.md = [];
    for (const [name, content] of [['plain6000', plain], ['mdheavy', mdHeavy], ['base', base]]) {
      const t0 = now();
      const m = await measure(content);
      out.steps.md.push({ name: name, m: m, c: sumCommit(t0) });
      await sleep(80);
    }
    // C2. 分段 markdown 消融对照（St2b，mdheavy）：ON（默认）vs OFF（localStorage 门控）
    out.steps.seg_ablation = [];
    for (const mode of ['on', 'off']) {
      try {
        if (mode === 'off') localStorage.setItem('featureFlag.segmentedMarkdown', 'off');
        else localStorage.removeItem('featureFlag.segmentedMarkdown');
      } catch (e) {}
      const t0 = now();
      const m = await measure(mdHeavy);
      out.steps.seg_ablation.push({ mode: mode, m: m, c: sumCommit(t0) });
      await sleep(120);
    }
    try { localStorage.removeItem('featureFlag.segmentedMarkdown'); } catch (e) {}
    // E0. 空闲 churn 探针（St2b，8s）：dispatch 序列 × 提交序列（root_ms/self_top/seeds）对照——
    // 定位「空闲期 5~8 commits/s 风暴」的来源（有 dispatch 无提交 = 计时器类；无 dispatch 有提交 = 组件内部 state 节拍）。
    {
      const idleStart = now();
      const actions = [];
      const origDispatch = store.dispatch;
      store.dispatch = function (a) {
        try {
          if (actions.length < 300) actions.push([Math.round(now()), (a && a.type) || '?']);
        } catch (e) {}
        return origDispatch.apply(this, arguments);
      };
      await new Promise((r) => setTimeout(r, 8000));
      store.dispatch = origDispatch;
      const idleCommits = (st.commits || [])
        .filter((c) => c.t >= idleStart)
        .map((c) => ({ t: Math.round(c.t), root: c.root_ms, self_top: (c.self_top || []).slice(0, 5), seeds: c.seeds, chains: c.seed_chains }));
      out.steps.idle_churn = {
        window_ms: Math.round(now() - idleStart),
        n_actions: actions.length,
        actions: actions.slice(0, 80),
        n_commits: idleCommits.length,
        commits: idleCommits.slice(-30)
      };
    }
    // D. 消融矩阵（St2）：修复态基线 → ablate_a1（订阅窄化旁路）→ ablate_a2（克隆链旁路）→ 复原
    const updateContent = (k) => base + '\nst2-probe-' + k;
    out.steps.ablation = { fixed: [], a1_off: [], a2_off: [] };
    const runPhase = async (arr, tag) => {
      for (let k = 1; k <= 3; k++) {
        const t0 = now();
        const m = await measure(updateContent(tag + k));
        arr.push({ m: m, c: sumCommit(t0) });
        await sleep(80);
      }
    };
    await runPhase(out.steps.ablation.fixed, 'f');
    window.__st2_ablate_a1 = true;
    { const t0 = now(); await measure(base); await sleep(80); }   // 预热：旧订阅 equality 生效
    await runPhase(out.steps.ablation.a1_off, 'x');
    window.__st2_ablate_a1 = false;
    { const t0 = now(); await measure(base); await sleep(80); }   // 预热：恢复窄化
    window.__st2_ablate_a2 = true;
    { const t0 = now(); await measure(base); await sleep(80); }   // 预热：克隆旁路/无对账生效
    await runPhase(out.steps.ablation.a2_off, 'y');
    // E. 超密洪峰渲染容量探针（St2 通道 A 合成：60 连发 paced 派发；测可见更新间隔分布）
    // paced = 每 delta 让出宏任务（模拟揭示臂逐批交付）；间隔 ≈ 单 commit 成本（渲染容量上界）。
    out.steps.burst_capacity = {};
    const burstProbe = async (label) => {
      const times = [];
      const mo = new MutationObserver((ms) => {
        const t = now();
        for (let i = 0; i < ms.length; i++) times.push(t);
      });
      mo.observe(document.body || document.documentElement, { childList: true, subtree: true, characterData: true });
      const t0 = now();
      const tick = () => new Promise((r) => setTimeout(r, 0));
      for (let k = 0; k < 60; k++) {
        store.dispatch({ type: 'messageBlocks/updateOneBlock', payload: { id: bid, changes: { content: base + '\n' + 'x'.repeat(k + 1) } } });
        await tick();
      }
      await new Promise((r) => setTimeout(r, 400));
      mo.disconnect();
      const gaps = [];
      for (let i = 1; i < times.length; i++) gaps.push(Math.round((times[i] - times[i - 1]) * 100) / 100);
      gaps.sort((a, b) => a - b);
      const pct = (p) => (gaps.length ? gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * p))] : null);
      out.steps.burst_capacity[label] = {
        n_muts: times.length,
        span_ms: times.length ? Math.round((times[times.length - 1] - times[0]) * 100) / 100 : null,
        gap_p50: pct(0.5), gap_p95: pct(0.95), gap_max: gaps.length ? gaps[gaps.length - 1] : null,
        wall_ms: Math.round((now() - t0) * 100) / 100
      };
      await measure(base);
      await sleep(150);
    };
    await burstProbe('fixed');
    window.__st2_ablate_a2 = true;
    { const t0 = now(); await measure(base); await sleep(80); }
    await burstProbe('a2_off');
    window.__st2_ablate_a2 = false;
    // St2c：fastTailWrite 消融对照（localStorage 门控；变因唯一——同页同内容序列）
    try { localStorage.setItem('featureFlag.fastTailWrite', 'off'); } catch (e) {}
    { const t0 = now(); await measure(base); await sleep(80); }
    const ftBefore = (window.__f17_fasttail || { hits: 0 }).hits;
    await burstProbe('fasttail_off');
    try { localStorage.removeItem('featureFlag.fastTailWrite'); } catch (e) {}
    { const t0 = now(); await measure(base); await sleep(80); }
    const ftAfter = (window.__f17_fasttail || { hits: 0 }).hits;
    out.steps.fasttail_probe = { hits_before: ftBefore, hits_after: ftAfter, delta: ftAfter - ftBefore };
    { const t0 = now(); const m = await measure(base); await sleep(80); }
    out.restore = await measure(base);
    out.ok = true;
    return JSON.stringify(out);
  } catch (e) { out.err = String(e).slice(0, 400); return JSON.stringify(out); }
})()
"""
# v2（S5+）：双块对比（最大块〔可能未挂载〕vs 当前末条消息文本块〔挂载〕）+ 逐次突变计数
# （挂载证明：dispatch 后 DOM 无突变 = 块未挂载）+ raf3。用于分解「全局重渲染 vs 内容渲染」。
ST1_REPLAY_JS = r"""
(async () => {
  const out = { ok: false };
  try {
    const st = window.__f17r4c;
    const store = window.store;
    if (!st || !store || !store.getState) { out.why = 'no-store-or-instrument'; return JSON.stringify(out); }
    const s = store.getState();
    const ents = (s.messageBlocks || {}).entities || {};
    const msgs = s.messages || {};
    const topic = msgs.currentTopicId;
    const ids = (msgs.messageIdsByTopic || {})[topic] || [];
    // 当前末条 assistant 消息的文本块（挂载候选）
    let mounted = null;
    for (let k = ids.length - 1; k >= 0; k--) {
      const m = (msgs.entities || {})[ids[k]];
      if (!m || m.role !== 'assistant' || !Array.isArray(m.blocks)) continue;
      for (const bid of m.blocks) {
        const b = ents[bid];
        if (b && (b.type === 'main_text' || b.type === 'text') && typeof b.content === 'string' && b.content.length > 0) {
          mounted = b; break;
        }
      }
      if (mounted) break;
    }
    // 全 store 最大文本块（可能未挂载）
    let biggest = null;
    for (const id in ents) {
      const b = ents[id];
      if (b && (b.type === 'main_text' || b.type === 'text')
          && typeof b.content === 'string' && b.content.length > 0) {
        if (!biggest || b.content.length > biggest.content.length) biggest = b;
      }
    }
    const domInfo = {
      dom_nodes: (document.querySelector('#messages') || document).querySelectorAll('*').length,
      msg_items: document.querySelectorAll('#messages [class*="message-"]').length,
      mounted_block_id: mounted ? mounted.id : null, biggest_block_id: biggest ? biggest.id : null
    };
    const nextRaf = () => new Promise((r) => requestAnimationFrame((t) => r(t)));
    const measure = async (blockId, base, content) => {
      let muts = 0;
      let t_first_mut = null;
      const mo = new MutationObserver((ms) => {
        muts += ms.length;
        if (t_first_mut === null) t_first_mut = performance.now();
      });
      mo.observe(document.body || document.documentElement, { childList: true, subtree: true, characterData: true });
      const t0 = performance.now();
      store.dispatch({ type: 'messageBlocks/updateOneBlock', payload: { id: blockId, changes: { content: content } } });
      const t1 = performance.now();
      const r1 = await nextRaf();
      const r2 = await nextRaf();
      const r3 = await nextRaf();
      mo.disconnect();
      const r2v = (x) => Math.round(x * 100) / 100;
      return { t: [r2v(t1 - t0), r2v(r1 - t0), r2v(r2 - t0), r2v(r3 - t0)],
               muts: muts, mut_dt: t_first_mut === null ? null : r2v(t_first_mut - t0) };
    };
    const rows = [];
    const cases = [];
    if (mounted) cases.push({ which: 'mounted', b: mounted });
    if (biggest && (!mounted || biggest.id !== mounted.id)) cases.push({ which: 'biggest', b: biggest });
    const grid = [[500, 5], [8000, 5], [50000, 5]];
    for (const c of cases) {
      const base = c.b.content;
      rows.push({ which: c.which, ctrl: true, L: base.length, S: 0, r: await measure(c.b.id, base, base) });
      for (const g of grid) {
        const L = g[0], S = g[1];
        const content = 'a'.repeat(L) + 'x'.repeat(S);
        rows.push({ which: c.which, L: L, S: S, r: await measure(c.b.id, base, content) });
        await new Promise((r) => setTimeout(r, 80));
      }
      rows.push({ which: c.which, restore: true, L: base.length, r: await measure(c.b.id, base, base) });
    }
    out.ok = true; out.dom = domInfo; out.rows = rows;
    out.selfcheck = { rows_n: rows.length, cases_n: cases.length };
    return JSON.stringify(out);
  } catch (e) { out.err = String(e).slice(0, 300); return JSON.stringify(out); }
})()
"""


def count_in_log(tag, pat):
    try:
        s_ = (OUT_DIR / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
        return s_.count(pat)
    except OSError:
        return 0


def grep_main_log(tag):
    """C6：主进程 watchdog / 回合收口 / POST 完成时序抽取（时间戳 + 摘要）。"""
    out = {"watchdog_fired": [], "watchdog_reconciled": [], "stream_finished": [],
           "post_completed": []}
    try:
        s_ = (OUT_DIR / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    import re as _re
    s_ = _re.sub(r"\x1b\[[0-9;]*m", "", s_)
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(Eureka turn watchdog fired[^\n]*)", s_, _re.M):
        out["watchdog_fired"].append([m.group(1), m.group(2)[:170]])
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(Eureka turn watchdog reconciled[^\n]*)", s_, _re.M):
        out["watchdog_reconciled"].append([m.group(1), m.group(2)[:200]])
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(Eureka stream finished)", s_, _re.M):
        out["stream_finished"].append(m.group(1))
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(API request completed[^\n]*)", s_, _re.M):
        if "durationMs" in m.group(2):
            out["post_completed"].append([m.group(1), m.group(2)[:190]])
    return out


def grep_bridge_log():
    """桥日志 status 探针抽取（渲染层哨兵 5s 节拍证据；收敛时延分解）。"""
    out = []
    try:
        s_ = (OUT_DIR / "bridge_f17r4c.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    import re as _re
    for m in _re.finditer(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d{3}).*?\"GET /api/session/status HTTP/1\.1\" (\d+)", s_, _re.M):
        out.append([m.group(1) + "." + m.group(2), int(m.group(3))])
    return out


# T4' 观测器（一次性注册，跨轮复用；mark 名逐轮唯一——陷阱⑬）+ T5 longtask 观测器
OBS_SETUP_JS = r"""
(() => {
  const out = {};
  if (!window.__f17mo) {
    let root = null, sel = null;
    for (const s of ['#messages', '.messages-container']) {
      const el = document.querySelector(s);
      if (el) { root = el; sel = s; break; }
    }
    if (!root) { root = document.body; sel = 'body(fallback)'; }
    window.__f17mut_selector = sel;
    window.__f17mo = new MutationObserver(() => {
      const st = window.__f17mut;
      if (st && st.round > 0 && !st.mutated) {
        st.mutated = true;
        try { performance.mark(st.markName); } catch (e) {}
      }
    });
    window.__f17mo.observe(root, { childList: true, subtree: true, characterData: true });
    out.selector = sel;
  } else { out.selector = window.__f17mut_selector || null; }
  if (!window.__f17lt) {
    window.__f17lt = [];
    try {
      new PerformanceObserver((l) => {
        for (const e of l.getEntries()) window.__f17lt.push([e.startTime, e.duration]);
      }).observe({ entryTypes: ['longtask'] });
      out.lt_observer = true;
    } catch (e) { window.__f17lt_err = String(e); out.lt_observer = false; }
  }
  return out;
})()
"""

OBS_ARM_JS = r"""
((i, mk) => {
  // A0x10 红证：本段曾为空壳（只设 state 不装观察器）⇒ mut_mark 恒 null ⇒ T4' 断链。
  // 实现 = document 级 MutationObserver（fresh-auto-create 下 arm 时刻 #messages 未挂载，
  // 挂 #messages 必落空；改挂 body subtree + closest 过滤）+ FIRE 门控（防 pre-fire 杂散突变
  // 提前打点污染 t_fire_to_mut）。每轮重装（断开旧观察器）。
  const prev = window.__f17mut;
  if (prev && prev.obs) { try { prev.obs.disconnect(); } catch (e) {} }
  const st = { round: i, markName: mk, mutated: false, gated: false };
  window.__f17mut = st;
  st.obs = new MutationObserver((muts) => {
    if (!st.gated || st.mutated) return;
    for (const m of muts) {
      let t = m.target;
      let inMsg = false;
      try { inMsg = !!(t && t.closest && t.closest('#messages')); } catch (e) {}
      if (inMsg) {
        st.mutated = true;
        try { performance.mark(st.markName); } catch (e) {}
        return;
      }
    }
  });
  st.obs.observe(document.body || document.documentElement,
                 { childList: true, subtree: true, characterData: true });
  return { round: i, mark: mk, installed: true, selector: '#messages(via document subtree, gated-by-fire)' };
})
"""

LT_READ_JS = r"""
((mk) => {
  const wf = (window.__f17fire || {})[mk];
  const m = (wf == null) ? performance.getEntriesByName(mk)[0] : null;
  const t0 = (wf != null) ? wf : (m ? m.startTime : null);
  const now = performance.now();
  const all = (window.__f17lt || []).map(x => [Math.round(x[0] * 10) / 10, Math.round(x[1] * 10) / 10]);
  const sel = t0 === null ? [] : all.filter(x => x[0] >= t0 - 50 && x[0] <= now);
  return { fire_pnow: t0 === null ? null : Math.round(t0 * 10) / 10,
           now: Math.round(now * 10) / 10, total: all.length, round: sel,
           mutState: window.__f17mut ? { round: window.__f17mut.round, mutated: window.__f17mut.mutated } : null,
           ltErr: window.__f17lt_err || null };
})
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
    """导出 blackbox 包到 target_dir，返回 (exportPath, rendererProbe)。"""
    target_dir.mkdir(parents=True, exist_ok=True)
    r = json.loads(await cdp.ev(DO_EXPORT % json.dumps(str(target_dir))))
    if not r.get("ok"):
        return None, r
    p = Path(r["exportPath"])
    snap_file = p / "snapshot.json"
    if not snap_file.exists():
        return str(p), {"__missing__": "snapshot.json"}
    rp_ = (json.loads(snap_file.read_text(encoding="utf-8")).get("rendererProbe")) or {}
    return str(p), rp_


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

# ---- F17 器械补丁：早口对齐（多开顺延场景，零产品码改动）----
# 红证（f17_r1_diag/diag2，2026-10-05）：本实例 api 顺延 23333→23335（人工生产服占 23333、
# 共享 dev 占 23334），但主进程 ConfigManager.get() 的 fallback 自愈重载（config.ts:150-153 →
# loadInternal 读 store 持久口 23333）会**覆写** server.ts:58 syncRuntimePort 已同步的实际口
# ⇒ ApiServer_GetStatus 报假口 23333 ⇒ 渲染层 resolveAgentBaseURL 覆盖层打错口 ⇒
#「Failed to list agents」⇒ textarea 永不挂载（wait_page_ready 240s 超时）。
# 绕行 = 以 runtime_ports_f17.json（server.ts:111 bind 时写，权威）为准：
#   渲染侧 dispatch setApiServerPort(实际口)（ReduxService = 经 webContents 读同一 store，main 可见）
#   → apiServer.restart() → 主进程 config.load() 以 store 真口重载并重绑 ⇒ 口径一致。
ENSURE_EARLY_JS = r"""
(async (actual) => {
  const out = { actual };
  try {
    const st0 = await window.api.apiServer.getStatus();
    out.before = { running: st0.running, port: st0.config && st0.config.port };
    if (!st0.running) { await window.api.apiServer.start(); out.started = true; await new Promise(r => setTimeout(r, 500)); }
    const s = window.store.getState();
    out.store_port_before = s.settings && s.settings.apiServer && s.settings.apiServer.port;
    if (out.store_port_before !== actual) {
      window.store.dispatch({ type: 'settings/setApiServerPort', payload: actual });
      out.dispatched = true;
      await new Promise(r => setTimeout(r, 1200));
    }
    const needRestart = out.before.port !== actual || out.dispatched;
    if (needRestart) {
      await window.api.apiServer.restart();
      out.restarted = true;
      await new Promise(r => setTimeout(r, 800));
    }
    const st1 = await window.api.apiServer.getStatus();
    out.after = { running: st1.running, port: st1.config && st1.config.port };
    out.ok = !!(st1.running && st1.config && st1.config.port === actual);
  } catch (e) { out.err = String(e).slice(0, 300); out.ok = false; }
  return JSON.stringify(out);
})
"""

# ---- F17 器械补丁：provider 启用门（A0x7 红证：种子库 deepseek 未启用 ⇒
#      "Eureka model provider not found among enabled Cherry providers" ⇒
#      kernel session.error（retry→busy→error，18:11:47 实录）⇒ 渲染侧
#      lastStatus=processing 悬挂 428s）。修复 = 启动期 llm/updateProvider 派发
#      （Partial<Provider>&{id}，store/llm.ts:155）：enabled=true + apiKey 补全。----
DEEPSEEK_KEY = os.environ.get("E51B_DEEPSEEK_KEY", "sk-REDACTED")
PROVIDER_ENSURE_JS = r"""
((key) => {
  try {
    const st = window.store.getState();
    const pvs = (st.llm || {}).providers || [];
    const d = pvs.filter(p => p.id === 'deepseek')[0];
    if (!d) return JSON.stringify({ ok: false, why: 'no-deepseek-entry' });
    const fix = {};
    if (!d.enabled) fix.enabled = true;
    if ((!d.apiKey || !d.apiKey.length) && key) fix.apiKey = key;
    if (!Object.keys(fix).length)
      return JSON.stringify({ ok: true, already: true,
                              enabled: d.enabled, keyLen: (d.apiKey || '').length });
    fix.id = 'deepseek';
    window.store.dispatch({ type: 'llm/updateProvider', payload: fix });
    const d2 = window.store.getState().llm.providers.filter(p => p.id === 'deepseek')[0] || {};
    return JSON.stringify({ ok: true, dispatched: fix,
                            after: { enabled: d2.enabled, keyLen: (d2.apiKey || '').length } });
  } catch (e) { return JSON.stringify({ ok: false, err: String(e).slice(0, 200) }); }
})
"""


def read_runtime_api_port(timeout_s=150):
    """本实例 api 实际口：先读 runtime_ports 文件（bind 时写，权威）；文件 api 键为 null
    （merge 部分写不覆写既有键——A0 红证）时按实例 PID netstat 兜底（23333+ 谱段内 LISTEN 口）。"""
    path = os.environ.get("EUREKA_RUNTIME_PORTS_FILE") or r"d:\eureka_agent\test_reports\runtime_ports_f17.json"
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            p = (data.get("ports") or {}).get("api")
            if p:
                return int(p)
            # netstat 兜底：实例 pid 在 23333~23353 段的 LISTEN 口
            inst_pid = data.get("pid")
            if inst_pid:
                for line in subprocess.run(
                        ["netstat", "-ano"], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=20).stdout.splitlines():
                    parts = line.split()
                    if len(parts) >= 5 and parts[3] == "LISTENING" and parts[4] == str(inst_pid):
                        addr = parts[1]
                        if ":" in addr:
                            port_n = int(addr.rsplit(":", 1)[1])
                            if 23333 <= port_n <= 23353:
                                return port_n
        except Exception:  # noqa: BLE001
            pass
        time.sleep(3)
    return None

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


async def wait_store(cdp, timeout_s=180, rec=None):
    """exc（eval 异常/超时 = 渲染层无响应）与 falsy（eval 成功但 store 未挂载）分计数——
    A0 红证：两类失败外观相同但根因迥异（渲染层 wedge vs 页面未就绪），必须可分。"""
    t0 = time.time()
    exc, falsy = 0, 0
    while time.time() - t0 < timeout_s:
        try:
            v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState)}))()", timeout=8)
        except Exception:  # noqa: BLE001
            v = None
            exc += 1
        if isinstance(v, dict) and v.get("ok"):
            if rec is not None:
                rec["wait_store"] = {"ok": True, "wait_s": round(time.time() - t0, 1),
                                     "exc": exc, "falsy": falsy}
            return True
        falsy += 1
        await asyncio.sleep(3)
    if rec is not None:
        rec["wait_store"] = {"ok": False, "timeout_s": timeout_s, "exc": exc, "falsy": falsy}
    return False


async def ensure_onboarded(cdp, rec):
    ok = await wait_store(cdp, rec=rec)
    if not ok:
        rec["anomalies"].append("ensure_onboarded: store 180s 未就绪")
        return False
    ob = await cdp.ev(ONBOARD_JS)
    rec["onboarding_fix"] = ob
    reloaded = isinstance(ob, dict) and bool(ob.get("reloading"))
    if reloaded:
        if not await wait_store(cdp, rec=rec):
            rec["anomalies"].append("ensure_onboarded: reload 后 store 180s 未就绪")
            return False
        await asyncio.sleep(3)
    return True


async def wait_page_ready(cdp, timeout_s=240, need_textarea=True):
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


async def ensure_renderer_responsive(cdp, rec, timeout_s=150):
    """渲染层响应性预门（A0 红证：CDP target 在 ≠ JS 可执行——渲染层可 wedge，eval 全超时
    ⇒ wait_store 180s 假失败）。持续超时 ⇒ Page.reload 自愈一次；仍超时 ⇒ 记 anomaly 放行
    （由 wait_store 兜底）。"""
    t0 = time.time()
    exc = 0
    reloaded = False
    while time.time() - t0 < timeout_s:
        try:
            v = await cdp.call("Runtime.evaluate",
                               {"expression": "1+1", "returnByValue": True}, timeout=10)
            if (v.get("result") or {}).get("value") == 2:
                rec["renderer_gate"] = {"ok": True, "wait_s": round(time.time() - t0, 1),
                                        "exc_before_ok": exc, "reloaded": reloaded}
                return True
            exc += 1
        except Exception:  # noqa: BLE001
            exc += 1
            if not reloaded and exc >= 6:
                try:
                    await cdp.call("Page.reload")
                    reloaded = True
                except Exception:  # noqa: BLE001
                    pass
        await asyncio.sleep(3)
    rec["renderer_gate"] = {"ok": False, "timeout_s": timeout_s, "exc": exc, "reloaded": reloaded}
    rec["anomalies"].append(f"渲染层响应门超时（{timeout_s}s, exc={exc}, reloaded={reloaded}）")
    return False


TA_DIAG_JS = r"""
(() => {
  const tas = [...document.querySelectorAll('textarea')].map(t =>
    ({ ph: t.placeholder || '', vis: t.offsetParent !== null }));
  const txt = (document.body && document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 300);
  let aid = null;
  try { aid = (window.store.getState().runtime || {}).chat.activeAgentId || null; } catch (e) {}
  return { hash: location.hash, tas, inputs: document.querySelectorAll('input').length,
           btns: document.querySelectorAll('button').length, aid, txt };
})()
"""


async def wait_textarea(cdp, rec, timeout_s=90, tag=""):
    """② 修：新会话建立后显式等待会话输入态（textarea 渲染出现）再进轮循环。
    超时 ⇒ 抓 DOM 诊断（hash/输入元素/按钮数/activeAgentId/正文摘录）落 textarea_diag。"""
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        s = await cdp.ev(SNAP_JS)
        if isinstance(s, dict) and s.get("ta"):
            rec[f"textarea_wait{tag}"] = {"ok": True, "wait_s": round(time.time() - t0, 1)}
            return True
        await asyncio.sleep(3)
    diag = await cdp.ev(TA_DIAG_JS)
    rec[f"textarea_diag{tag}"] = diag
    rec["anomalies"].append(f"textarea{tag} {timeout_s}s 未出现（diag 已抓）")
    return False


def beat(rec, phase, **kw):
    """进度心跳（中断韧性：run 中途状态对外可见，批跑健康观察/继任 subagent 接手用）。"""
    try:
        (OUT_DIR / f"_progress_{rec['tag']}.json").write_text(json.dumps(
            {"tag": rec["tag"], "phase": phase, "t": datetime.now().isoformat(timespec="seconds"),
             **kw}, ensure_ascii=False), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


async def new_session(cdp):
    agent_ready = False
    for _ in range(20):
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
        await asyncio.sleep(2.0 if attempt == 0 else 6.0)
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
            break
    # 迟到收敛兜底（A0''''' 红证：click=true×3 但 topic 滞后落位）——再等 8s 复探
    await asyncio.sleep(8.0)
    after = await cdp.ev(SNAP_JS)
    if (after or {}).get("topic"):
        rec["topic_after"] = after.get("topic")
        rec["click"] = {"clicked": True, "how": "add-button-late"}
        return rec
    after = await cdp.ev(SNAP_JS)
    rec["topic_after"] = (after or {}).get("topic")
    rec["click"] = {"clicked": False, "why": "topic-still-null"}
    return rec


# ---------------- Tracing 通道（e1 连接；过滤收集器防长窗事件量/缓冲溢出） ----------------

async def _collect_filtered(q, kept, counters):
    """帧候选 + user_timing 事件保留原文；其余按 cat|name 计数（防 300s 窗事件量爆内存）。"""
    while True:
        params = await q.get()
        for ev in params.get("value", []):
            name = ev.get("name", "")
            if name in KEEP_NAMES or "user_timing" in (ev.get("cat") or ""):
                kept.append(ev)
            else:
                key = f"{(ev.get('cat') or '?')[:40]}|{name[:60]}"
                counters[key] += 1


async def trace_start(tcdp):
    q = tcdp.listen("Tracing.dataCollected")
    await tcdp.send("Tracing.start", {
        "categories": F17_CATEGORIES, "transferMode": "ReportEvents",
        "options": "sampling-frequency=10000"}, timeout=15)
    kept, counters = [], Counter()
    collector = asyncio.ensure_future(_collect_filtered(q, kept, counters))
    return q, kept, counters, collector


async def trace_end(tcdp, q, kept, counters, collector, tagr):
    """结束 trace 并收流。tracingComplete 超时 ⇒ 降级（drain 已收事件，标 timeout），不炸 run。"""
    qc = tcdp.listen("Tracing.tracingComplete")
    t_end = time.monotonic()
    await tcdp.send("Tracing.end", timeout=15)
    tracing_complete, timed_out = None, False
    try:
        tracing_complete = await tcdp.wait_event(
            qc, timeout=TRACE_COMPLETE_TIMEOUT_S, heartbeat_msg=f"waiting tracingComplete ({tagr})")
    except TimeoutError:
        timed_out = True
    finally:
        tcdp.unlisten("Tracing.tracingComplete", qc)
    collector.cancel()
    try:
        await collector
    except asyncio.CancelledError:
        pass
    tcdp.unlisten("Tracing.dataCollected", q)
    while not q.empty():
        params = q.get_nowait()
        for ev in params.get("value", []):
            name = ev.get("name", "")
            if name in KEEP_NAMES or "user_timing" in (ev.get("cat") or ""):
                kept.append(ev)
            else:
                counters[f"{(ev.get('cat') or '?')[:40]}|{name[:60]}"] += 1
    return {
        "kept_events": len(kept),
        "other_events_total": int(sum(counters.values())),
        "counters_top12": dict(counters.most_common(12)),
        "dataLossOccurred": (tracing_complete or {}).get("dataLossOccurred"),
        "flush_wait_s": round(time.monotonic() - t_end, 1),
        "tracingComplete_timeout": timed_out,
    }


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 3)
    k = (len(sorted_vals) - 1) * p
    f, c = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    v = sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)
    return round(v, 3)


def analyze_round_trace(kept, fire_mark, mut_mark, budget_ms, all_events_total):
    """轮内送显分析：fire/mut marks（trace 时钟域）→ 帧 → gaps/jank/p99/感知窗 p95。"""
    marks = {}
    for ev in kept:
        if "user_timing" in (ev.get("cat") or "") and ev.get("name") in (fire_mark, mut_mark):
            marks[ev["name"]] = round(ev.get("ts", 0) / 1000.0, 3)
    buckets, _ = extract_frames(kept)
    presented = pick_presented_frames({"frames_by_type": {k: v for k, v in buckets.items() if v}})
    seq_all = presented["sequence_ts_ms"]
    fire_ts = marks.get(fire_mark)
    mut_ts = marks.get(mut_mark)
    seq = [t for t in seq_all if fire_ts is not None and t >= fire_ts - 0.5]
    gaps = [round(seq[i + 1] - seq[i], 3) for i in range(len(seq) - 1)]
    jank = round(sum(1 for g in gaps if g > budget_ms) / len(gaps), 4) if gaps else None
    gap_p99 = percentile(sorted(gaps), 0.99) if gaps else None
    vp95 = None
    win_coverage = None
    if seq:
        agg = perception_aggregate(seq, 200)
        wins = [w["win_max_gap_ms"] for w in agg["windows"] if w["win_max_gap_ms"] is not None]
        vp95 = percentile(sorted(wins), 0.95) if wins else None
        win_coverage = agg["coverage"]
    t_mut_to_present = None
    t_first_present = None
    if mut_ts is not None:
        cand = [t for t in seq if t >= mut_ts]
        if cand:
            t_mut_to_present = round(cand[0] - mut_ts, 3)
            t_first_present = round(cand[0] - fire_ts, 3) if fire_ts is not None else None
    return {
        "fire_mark_ts": fire_ts, "mut_mark_ts": mut_ts,
        "t_fire_to_mut_ms": round(mut_ts - fire_ts, 3) if (mut_ts is not None and fire_ts is not None) else None,
        "t_mut_to_present_ms": t_mut_to_present,
        "t_first_present_ms": t_first_present,          # T4'：fire→(≥mut 的首帧)，事件级
        "frames_n": len(seq), "source_event": presented["source_event"],
        "sequence_ts_ms": [round(t, 3) for t in seq],
        "gap_ms": gaps, "jank_ratio": jank,             # T1'
        "frame_gap_p99_ms": gap_p99,
        "visible_progress_p95_ms": vp95, "win_coverage_200ms": win_coverage,
        "trace_total_events": all_events_total,
    }


def recompute_stored(present_rec, budget_ms):
    """stored==recalc 独立复算：从 stored 序列重推 gaps/jank/p99。"""
    seq = present_rec.get("sequence_ts_ms") or []
    gaps = [round(seq[i + 1] - seq[i], 3) for i in range(len(seq) - 1)]
    jank = round(sum(1 for g in gaps if g > budget_ms) / len(gaps), 4) if gaps else None
    p99 = percentile(sorted(gaps), 0.99) if gaps else None
    return {"gaps": gaps, "jank_ratio": jank, "frame_gap_p99_ms": p99}


async def refresh_probe(tcdp, rounds=2, dur_ms=2000):
    """② 刷新率复跑确认 + ⑰ rAF 健康检查（p10/众数双证，禁中位数）。"""
    per_round = []
    for _ in range(rounds):
        try:
            data = await tcdp.eval_js(RAF_SAMPLE_JS.replace("%DUR%", str(dur_ms)), timeout=dur_ms / 1000 + 15)
        except Exception as e:  # noqa: BLE001
            per_round.append({"err": str(e)[:200]})
            continue
        a = rr_analyze(data["intervals"])
        a["samples"] = data["samples"]
        a["visibility"] = data["visibility"]
        per_round.append(a)
    hzs = [r.get("inferred_hz") for r in per_round if isinstance(r, dict) and r.get("inferred_hz")]
    hz = hzs[0] if len(set(hzs)) == 1 and hzs else None
    # ⑰ 健康检查：rAF 平均间隔 > 50ms（<20fps）⇒ 疑似最小化/遮挡节流
    means = [r.get("mean_ms") for r in per_round if isinstance(r, dict) and r.get("mean_ms")]
    raf_healthy = bool(means) and min(means) < 50.0 and min(
        [r.get("samples") or 0 for r in per_round if isinstance(r, dict)]) >= 60
    budget = round(1000.0 / hz, 2) if hz else None
    return {"rounds": per_round, "inferred_hz": hz, "refresh_budget_ms": budget,
            "raf_healthy": raf_healthy}


# ---------------- 主流程 ----------------

async def run(args):
    tag = args.tag
    tag_safe = "".join(ch for ch in tag if ch.isalnum())
    # 本实例 CDP 口：解析 + 归属校验（runtime cdp:null ⇒ devlog 兜底；拒 attach 共享实例）
    MY_CDP_PORT, cdp_resolve = resolve_my_cdp_port(tag)
    MY_VITE_PORT = rp.port("vite")   # 谱期望值（仅记录；寻址按 51x 前缀匹配实际顺延口）
    e1_cdp_lib.CDP_HTTP = f"http://127.0.0.1:{MY_CDP_PORT}/json"
    out_json = OUT_DIR / f"{'pilot_' if args.pilot else 'run_'}{tag}.json"
    rec = {
        "tag": tag, "arm": args.arm, "run_no": args.run, "pilot": bool(args.pilot),
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "design": {"rounds": N_ROUNDS, "subagent_round": SUBAGENT_ROUND if args.arm == "B" else None,
                   "stable_s": STABLE_S, "poll_s": POLL_S, "round_timeout_s": ROUND_TIMEOUT_S,
                   "tracing": {"mode": "per-round", "categories": F17_CATEGORIES,
                               "categories_spec_original": E3_CATEGORIES,
                               "categories_deviation": "去 disabled-by-default-cc.debug（trace_probe.json 消融实证：DrawAndSwap 存活 + 冲刷可行）",
                               "keep_names": sorted(KEEP_NAMES), "collect_filter": True,
                               "trace_complete_timeout_s": TRACE_COMPLETE_TIMEOUT_S},
                   "ports": {"cdp": MY_CDP_PORT, "vite": MY_VITE_PORT}},
        "asserts": {}, "rounds": [], "packs": {}, "anomalies": [],
    }
    globals()["_LAST_REC"] = rec   # 崩溃落盘钩子（__main__ except 兜底写 out_json）
    rec["cdp_resolve"] = cdp_resolve
    t0 = time.time()
    rec["started_at_epoch"] = t0   # St1a：桥 trace 时间对齐锚（epoch 秒）
    beat(rec, "start", cdp=MY_CDP_PORT)

    # 陷阱⑰ 前置门：窗口非最小化
    rec["window_visible_fix"] = ensure_window_visible(MY_CDP_PORT)

    page_probe_errs = []
    page_ok = False
    for _i in range(60):
        try:
            get_page_ws(f"http://127.0.0.1:{MY_CDP_PORT}")
            page_ok = True
            break
        except Exception as e:  # noqa: BLE001
            if _i < 3 or _i % 10 == 9:
                page_probe_errs.append(f"#{_i}: {type(e).__name__} {str(e)[:220]}")
            await asyncio.sleep(3)
    if not page_ok:
        rec["page_probe_errs"] = page_probe_errs
        raise RuntimeError(f"CDP 渲染页 180s 未就绪（{len(page_probe_errs)} 条采样已录）："
                           f"{page_probe_errs[-1] if page_probe_errs else '?'}")
    if page_probe_errs:
        rec["page_probe_errs"] = page_probe_errs

    async with Cdp(f"http://127.0.0.1:{MY_CDP_PORT}") as cdp:
        rec["page_url"] = getattr(cdp, "page_url", None)
        await cdp.call("Page.enable")
        await cdp.call("Page.bringToFront")
        # F17 R6-St1b：React DevTools hook 探针（须在 app JS 前——本调用后 reload 生效）
        if getattr(args, "st1b", False):
            try:
                rec["st1b_hook_inject"] = await cdp.call(
                    "Page.addScriptToEvaluateOnNewDocument", {"source": ST1B_HOOK_JS})
            except Exception as _hie:  # noqa: BLE001
                rec["st1b_hook_inject"] = {"err": str(_hie)[:200]}
                rec["anomalies"].append(f"st1b hook 注入失败：{_hie}")
        # 渲染层响应性预门（A0 红证：CDP target 在 ≠ JS 可执行；wedge 自愈 = reload）
        await ensure_renderer_responsive(cdp, rec)
        await cdp.ev("(() => { if (!location.hash.includes('/agents')) location.hash = '#/agents'; return location.hash; })()")
        await asyncio.sleep(SETTLE_S)
        if not await ensure_onboarded(cdp, rec):
            raise RuntimeError("引导页修复失败（见 anomalies/onboarding_fix）")

        # ---- F17 器械补丁：provider 启用门（A0x7 红证：种子库 deepseek 未启用 ⇒
        #      "Eureka model provider not found among enabled Cherry providers" ⇒
        #      kernel session.error ⇒ 渲染侧 processing 悬挂）。零产品码，store 派发。----
        pe = await cdp.ev(PROVIDER_ENSURE_JS + f"({json.dumps(DEEPSEEK_KEY)})")
        rec["provider_ensure"] = json.loads(pe) if isinstance(pe, str) else {"raw": pe}
        if not (rec["provider_ensure"].get("ok")
                or rec["provider_ensure"].get("already")):
            rec["anomalies"].append(
                f"provider 启用门异常：{json.dumps(rec['provider_ensure'], ensure_ascii=False)[:200]}")
        beat(rec, "onboarded")

        # ---- F17 器械补丁：早口对齐（多开顺延 + fallback 假口；详见 ENSURE_EARLY_JS 注释）----
        actual_api = read_runtime_api_port(timeout_s=30)
        if actual_api is None:
            actual_api = read_runtime_api_port(timeout_s=150)
        if actual_api is None:
            rec["anomalies"].append("runtime_ports_f17.json 无 api 实际口（180s）——早口对齐跳过")
        else:
            align0 = await cdp.ev(ENSURE_EARLY_JS + f"({actual_api})", timeout=90)
            try:
                rec["early_port_align"] = json.loads(align0) if isinstance(align0, str) else {"raw": align0}
            except ValueError:
                rec["early_port_align"] = {"raw": align0}
            if not (rec["early_port_align"] or {}).get("ok"):
                rec["anomalies"].append(f"早口对齐未过：{rec['early_port_align']}")

        # ---- 核幂等拉起（KernelManager.isHealthy 则 attach；冷环境确定性起核，
        # 避免首轮 fill 才懒拉起叠加 GlobalEventStream 'terminated' 噪声）----
        kern = await cdp.ev(r"""
(async () => {
  try {
    const r = await window.api.kernel.ensureReady();
    return { ok: true, restarted: !!(r && r.restarted), providers: (r && r.providers) ?? null };
  } catch (e) { return { ok: false, err: String(e).slice(0, 300) }; }
})()""", timeout=120)
        rec["kernel_ensure"] = kern
        if not isinstance(kern, dict) or not kern.get("ok"):
            rec["anomalies"].append(f"kernel ensureReady 未过：{kern}")
        beat(rec, "kernel", kern=kern)

        await wait_page_ready(cdp)

        # ---- R4C：消融/清位开关（reload 前；localStorage 跨 reload 持久）----
        if flag_specs:
            fr = await cdp.ev(FLAG_SET_JS + f"({json.dumps(flag_specs)})")
            try:
                rec["flags_set"] = json.loads(fr) if isinstance(fr, str) else {"raw": fr}
            except ValueError:
                rec["flags_set"] = {"raw": fr}
        else:
            rec["flags_set"] = {"skipped": True}

        # ---- reload 开窗（longTaskCount 归零；记 t_reload）----
        rec["t_reload"] = datetime.now().isoformat(timespec="milliseconds")
        await cdp.call("Page.reload")
        await wait_page_ready(cdp)

        # ---- clump 刺探补丁①：reload 后 provider 再确保 ----
        # 红证（YD1 2026-10-06）：localStorage 按 origin 隔离（vite 口变 ⇒ 全新 state），
        # pre-reload 的 enable 在 reload 后不存续 ⇒ 全轮 "Eureka model provider not found
        # among enabled Cherry providers" ⇒ 模型零响应（D_ack×4 + r6 空回复）。reload 后补打（幂等）。
        try:
            pe2 = await cdp.ev(PROVIDER_ENSURE_JS + f"({json.dumps(DEEPSEEK_KEY)})")
            rec["provider_ensure_post_reload"] = json.loads(pe2) if isinstance(pe2, str) else {"raw": pe2}
        except Exception as e:  # noqa: BLE001
            rec["provider_ensure_post_reload"] = {"err": str(e)[:200]}

        ns = await new_session(cdp)
        rec["new_session"] = ns
        await asyncio.sleep(2.0)
        s_ns = await cdp.ev(SNAP_JS)
        if not (s_ns or {}).get("ta"):
            rec["anomalies"].append(f"新建会话后 textarea 缺席（snap={s_ns}）——进入显式等待")
            # ② 修：显式等待会话输入态就绪；仍缺席 ⇒ 重建会话一次再候
            if not await wait_textarea(cdp, rec, timeout_s=90):
                ns3 = await new_session(cdp)
                rec["new_session_retry_ta"] = ns3
                await wait_textarea(cdp, rec, timeout_s=60, tag="_retry")
                s_ns = await cdp.ev(SNAP_JS)
        rec["ta_ready"] = bool((s_ns or {}).get("ta"))
        beat(rec, "session", ta=rec["ta_ready"], topic=(s_ns or {}).get("topic"))
        if not ((ns or {}).get("click") or {}).get("clicked"):
            rec["anomalies"].append(f"新建会话未成功（沿用种子会话，kernel 历史回灌污染风险）：{ns}")

        align = await cdp.ev(ENSURE_API_JS)
        try:
            rec["probe_alignment"] = json.loads(align) if isinstance(align, str) else {"raw": align}
        except ValueError:
            rec["probe_alignment"] = {"raw": align}
        if not (rec["probe_alignment"] or {}).get("running"):
            rec["anomalies"].append(f"探针级 API Server 未就绪：{rec['probe_alignment']}")

        # ---- R4C：仪器注装（SSE 到达/dispatch/动画）+ 模块在场自检 + bridgeBaseURL 就绪 ----
        inst_r = await cdp.ev(INSTRUMENT_JS)
        try:
            rec["instrument_install"] = json.loads(inst_r) if isinstance(inst_r, str) else {"raw": inst_r}
        except ValueError:
            rec["instrument_install"] = {"raw": inst_r}
        sc = await cdp.ev(MODULE_SELFCHECK_JS, timeout=60)
        rec["module_selfcheck"] = sc if isinstance(sc, dict) else {"raw": sc}
        rec["asserts"]["batch_b_code_loaded"] = bool(
            isinstance(sc, dict) and sc.get("sentinelModule") and sc.get("T_DIV_MS") == 15000)
        if not rec["asserts"]["batch_b_code_loaded"]:
            rec["anomalies"].append(f"Batch B 代码在场自检未过：{str(sc)[:200]}")
        br = await cdp.ev(BRIDGE_URL_JS)
        try:
            rec["bridge_url_state"] = json.loads(br) if isinstance(br, str) else {"raw": br}
        except ValueError:
            rec["bridge_url_state"] = {"raw": br}
        _bbu = (rec["bridge_url_state"] or {}).get("bridgeBaseURL")
        rec["asserts"]["bridge_base_url_ok"] = bool(_bbu and str(_bbu).find(f":{BRIDGE_PORT}") >= 0)
        if not rec["asserts"]["bridge_base_url_ok"]:
            rec["anomalies"].append(f"bridgeBaseURL 未就绪/非本桥：{rec['bridge_url_state']}（D_div/D_self 不启用）")

        # ---- clump 刺探补丁②：轮前二道 provider 确保（防竞态；落 rec 取证）----
        try:
            pe3 = await cdp.ev(PROVIDER_ENSURE_JS + f"({json.dumps(DEEPSEEK_KEY)})")
            rec["provider_ensure_pre_rounds"] = json.loads(pe3) if isinstance(pe3, str) else {"raw": pe3}
        except Exception as e:  # noqa: BLE001
            rec["provider_ensure_pre_rounds"] = {"err": str(e)[:200]}

        # ---- ① Tracing 通道（e1 连接；独立于基座 Cdp）+ ② 刷新率标定 + ⑰ 窗口健康 ----
        async with connect_page(url_hint="517") as tcdp:
            await tcdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
            rec["refresh"] = await refresh_probe(tcdp)
            if not rec["refresh"]["raf_healthy"]:
                # ⑰ 复治：置顶/恢复后再测一轮（遮挡节流 ⇒ rAF~1fps ⇒ 送显数据器械性失真）
                rec["window_refix"] = ensure_window_visible(MY_CDP_PORT)
                await asyncio.sleep(2.0)
                retry = await refresh_probe(tcdp, rounds=1, dur_ms=3000)
                rec["refresh_retry"] = retry
                if retry.get("raf_healthy"):
                    rec["refresh"].update({"raf_healthy": True, "retry_healed": True})
            budget = rec["refresh"]["refresh_budget_ms"] or REFRESH_BUDGET_MS_DEFAULT
            if rec["refresh"]["refresh_budget_ms"] is None:
                rec["anomalies"].append(
                    f"刷新率复跑未收敛（rounds={rec['refresh']['rounds']}）——沿用标定值 {REFRESH_BUDGET_MS_DEFAULT}ms")
            if not rec["refresh"]["raf_healthy"]:
                rec["anomalies"].append(
                    f"rAF 健康检查未过（遮挡/最小化节流未治愈，陷阱⑰——本 run 送显判据置信降级）："
                    f"first={rec['refresh'].get('raf_healthy')} retry={rec['refresh_retry'].get('raf_healthy')}")
            beat(rec, "refresh", raf=rec["refresh"]["raf_healthy"],
                 hz=rec["refresh"].get("inferred_hz"))

            await asyncio.sleep(max(0.0, STABLE_S - BASELINE_TRACE_S - 6))

            # 观测器注册（须在轮循环前；trace 通道就绪后）
            obs = await cdp.ev(OBS_SETUP_JS)
            rec["observers"] = obs
            if not obs.get("lt_observer", False):
                rec["anomalies"].append(f"longtask observer 注册失败：{obs}")

            # ---- 空闲基线短 trace（稳定窗末尾；页面近静态 ⇒ 帧可近 0，如实记录）----
            q, kept, counters, collector = await trace_start(tcdp)
            await asyncio.sleep(BASELINE_TRACE_S)
            bl_meta = await trace_end(tcdp, q, kept, counters, collector, "baseline")
            buckets, _ = extract_frames(kept)
            bl_present = pick_presented_frames({"frames_by_type": {k: v for k, v in buckets.items() if v}})
            rec["baseline_trace"] = {
                "meta": bl_meta,
                # R6 器械修：pick_presented_frames 在 fps 不可得（被节流/零帧窗）时缺键——
                # 改 .get() 容错（红证：YR6A run2 fatal KeyError 'fps_effective' @窗口 1008ms 节流）
                "presented": {k: bl_present.get(k) for k in ("source_event", "count", "fps_effective",
                                                             "gap_ms_median", "gap_ms_max")},
            }

            # ---- baseline 导出 ----
            pdir, rp_ = await export_pack(cdp, OUT_DIR / f"pack_{tag}_baseline")
            rec["packs"]["baseline"] = {"exportPath": pdir, "rendererProbe": rp_}
            rec["asserts"]["baseline_pack_ok"] = bool(pdir) and isinstance(rp_.get("longTaskCount"), int)
            rec["baseline_lt"] = {"count": rp_.get("longTaskCount"), "max": rp_.get("longTaskMaxMs"),
                                  "p50": rp_.get("elDelayP50Ms"), "p99": rp_.get("elDelayP99Ms")}

            s0 = await cdp.ev(SNAP_JS)
            if not isinstance(s0, dict) or "__err__" in s0 or not s0.get("ta"):
                # churn 自愈（A0 红证：vite 迟到全量 reload 砸掉会话态）——重等页面 + 重建会话一次
                rec["anomalies"].append(f"s0 页面态破损（{json.dumps(s0, ensure_ascii=False)[:160]}）——自愈重等")
                try:
                    await wait_page_ready(cdp, timeout_s=180)
                    ns2 = await new_session(cdp)
                    rec["new_session_heal"] = ns2
                    if ((ns2 or {}).get("click") or {}).get("clicked"):
                        ns = ns2
                        rec["session_mode"] = "new-session(healed)"
                    await asyncio.sleep(2.0)
                    s0 = await cdp.ev(SNAP_JS)
                except Exception as e:  # noqa: BLE001
                    rec["anomalies"].append(f"s0 自愈失败：{e}")
            rec["session_mode"] = rec.get("session_mode") or (
                "new-session" if ((ns or {}).get("click") or {}).get("clicked")
                else "seeded-session(FALLBACK-污染风险)")
            n0 = (s0 or {}).get("n") or 0
            topic0 = (s0 or {}).get("topic")   # A0'''' 红证：topic 维度提交证据锚点
            rec["topic"] = (s0 or {}).get("topic")
            rec["n_before"] = n0
            sub0 = (s0 or {}).get("subBlocks") or 0
            rec["sub_blocks_baseline"] = sub0
            if (s0 or {}).get("subWriting", 0) > 0:
                rec["anomalies"].append(
                    f"启动即有 writing 残留块 x{s0['subWriting']}（delegatedRunning 恒真风险）")
            if not (s0 or {}).get("ta"):
                rec["anomalies"].append("实验开始时 textarea 缺席（页面非会话输入态）")

            # ---- 轮循环（每轮独立 Tracing 窗）----
            aborted = None
            if not ((ns or {}).get("click") or {}).get("clicked"):
                # 新建失败自愈一次（A0''''' 红证：瞬态吞点击）——页面就绪重等 + 重建一次
                rec["anomalies"].append("new_session 首试失败——进入 heal（页面重等 + 重建一次）")
                try:
                    await wait_page_ready(cdp, timeout_s=120)
                    ns2 = await new_session(cdp)
                    rec["new_session_heal"] = ns2
                    if ((ns2 or {}).get("click") or {}).get("clicked"):
                        ns = ns2
                        rec["session_mode"] = "new-session(healed)"
                except Exception as e:  # noqa: BLE001
                    rec["anomalies"].append(f"new-session 自愈失败：{e}")
            if not ((ns or {}).get("click") or {}).get("clicked"):
                # A0x6 红证：空库启动（topic=null ∧ n=0）为合法净态——产品在首次发送时自动
                # 建会话（17:25 run 实证：fire 时刻创建 session_1791192481785）；历史「成功」
                # 实为种子残留会话假成功（topic=陈旧 id）。空库无历史可回灌 ⇒ 污染风险=0。
                s0v = s0 if isinstance(s0, dict) else {}
                if s0v.get("ta") and n0 == 0 and not topic0:
                    rec["session_mode"] = "fresh-auto-create"
                else:
                    aborted = "new-session-failed"
            sub_rounds = ({SUBAGENT_ROUND} if args.arm == "B" else set())
            if args.sub_rounds:
                sub_rounds = {int(x) for x in args.sub_rounds.split(",") if x.strip()}
            rec["design"]["sub_rounds"] = sorted(sub_rounds)
            rec["design"]["inject"] = {
                "round": args.inject_round, "kill_delay_s": args.kill_delay_s,
                "down_s": args.down_s, "bridge_port": BRIDGE_PORT}
            for i in ([] if aborted else range(1, N_ROUNDS + 1)):
                is_sub = (args.arm == "B" and i in sub_rounds)
                fire_mark = f"f17{tag_safe}r{i}fire"
                mut_mark = f"f17{tag_safe}r{i}mut"
                arm = await cdp.ev(OBS_ARM_JS + f"({i}, {json.dumps(mut_mark)})")
                if is_sub:
                    prompt = CORPUS[i - 1][:700] + SUBAGENT_TASK_TAIL
                else:
                    prompt = CORPUS[i - 1] + REPLY_GUARD
                try:
                    inst0 = await cdp.ev(INSTRUMENT_READ_JS % (-1, -1, 1))
                except Exception:  # noqa: BLE001
                    inst0 = None
                q, kept, counters, collector = await trace_start(tcdp)
                fill = await cdp.ev(FILL_JS + "(" + json.dumps(prompt) + ")")
                if not (fill or {}).get("ok"):
                    rec["anomalies"].append(f"r{i}: fill 失败 {fill}")
                    aborted = f"r{i}-fill"
                    beat(rec, "round-abort", i=i, why="fill")
                    await trace_end(tcdp, q, kept, counters, collector, f"r{i}-abort")
                    break
                beat(rec, "round-fill", i=i)
                await asyncio.sleep(0.8)
                t_submit = time.time()
                fire = await cdp.ev(FIRE_MARK_JS + f"({json.dumps(fire_mark)})")
                r_rec = {"i": i, "is_subagent_round": is_sub, "prompt_len": len(prompt),
                         "fill_len": fill.get("len"), "fire": fire,
                         "t_submit": t_submit - t0, "observer_arm": arm,
                         "t_submit_epoch": t_submit}
                fc_round_pre = count_in_log(tag, "Eureka stream finished")
                sent = False
                for attempt in range(3):
                    await asyncio.sleep(5)
                    s = await cdp.ev(SNAP_JS)
                    s_topic = (s or {}).get("topic")
                    if (s_topic and topic0 and s_topic != topic0
                            and (s or {}).get("n", 0) >= 2
                            and (s or {}).get("lastRole") == "assistant"):
                        # A0'''' 红证：发送触发「新会话自动创建」⇒ topic 切换 + n 重计 ⇒
                        # 全局 n>n0 恒假（假红 locked）；topic 维度提交证据 = n>=2 且
                        # lastRole=assistant；n0 归零重锚（否则完成判 n>=n0+2 亦假超时）
                        rec["anomalies"].append(
                            f"r{i}: topic 切换（发送触发新会话创建）——n0 {n0}→0 重锚，"
                            f"topic {topic0} → {s_topic}")
                        topic0 = s_topic
                        n0 = 0
                        sent = True
                        break
                    if (s or {}).get("n", 0) > n0:
                        sent = True
                        break
                    if attempt < 2:
                        await cdp.ev(FIRE_MARK_JS + f"({json.dumps(fire_mark + '_retry' + str(attempt))})")
                if not sent:
                    r_rec["submit_locked"] = True
                    r_rec["snap_when_locked"] = s
                    rec["anomalies"].append(f"r{i}: 提交被锁（isSendDisabled 分量见 snap_when_locked）")
                    aborted = f"r{i}-locked"
                    rec["rounds"].append(r_rec)
                    await trace_end(tcdp, q, kept, counters, collector, f"r{i}-locked")
                    break

                # ---- R3 注入（X 臂）：fire+kill_delay 杀自管桥 → down 秒 → respawn（手法 3）----
                if args.inject_round == i:
                    inj = {"round": i, "kill_delay_s": args.kill_delay_s, "down_s": args.down_s}
                    await asyncio.sleep(args.kill_delay_s)
                    t_kill = time.time()
                    inj.update(kill_bridge())
                    await asyncio.sleep(args.down_s)
                    inj["respawn"] = spawn_bridge()
                    t_rec = time.time()
                    inj["t_kill_rel_s"] = round(t_kill - t_submit, 2)
                    inj["down_actual_s"] = round(t_rec - t_kill, 2)
                    inj["healthz_after"] = bridge_healthz()
                    r_rec["inject"] = inj
                    if not (inj["respawn"].get("healthz") and inj["healthz_after"]):
                        rec["anomalies"].append(
                            f"r{i}: 注入后桥未恢复健康（respawn={inj['respawn']}）——后续轮次将连锁失败")

                t_fb = t_done = t_converge = None
                converge_reason = None
                polls = 0
                sub_seen = False
                reply_len = None
                snap_hist = []
                cdp_poll_log = []
                while time.time() - t_submit < ROUND_TIMEOUT_S:
                    await asyncio.sleep(POLL_S)
                    _pc0 = time.time()
                    try:
                        s = await cdp.ev(SNAP_JS)
                        _pcd = time.time() - _pc0
                        if _pcd > 1.0:
                            cdp_poll_log.append([round(_pc0 - t_submit, 2), round(_pcd, 2)])
                    except Exception as _pe:  # noqa: BLE001
                        # V-2 观测：CDP 层异常记录不炸轮（负时延 = 异常）
                        cdp_poll_log.append([round(_pc0 - t_submit, 2), -1.0, type(_pe).__name__])
                        s = {"__err__": f"cdp:{type(_pe).__name__}"}
                    polls += 1
                    if isinstance(s, dict) and "__err__" not in s:
                        snap_hist.append({
                            "t": round(time.time() - t_submit, 2),
                            "n": s.get("n"), "st": s.get("lastStatus"),
                            "ld": s.get("loading"), "wr": s.get("lastWriting"),
                            "sb": s.get("subBlocks"), "pn": s.get("pnow"),
                            "err": (s.get("lastErrText") or "")[:160]})
                    if not isinstance(s, dict) or "__err__" in s:
                        continue
                    if s.get("subBlocks", 0) > sub0:
                        sub_seen = True
                    if t_fb is None and s.get("n", 0) >= n0 + 2 and s.get("lastRole") == "assistant":
                        t_fb = time.time()
                    if s.get("lastReplyLen") is not None:
                        reply_len = s.get("lastReplyLen")
                    if (t_fb is not None and s.get("n", 0) >= n0 + 2
                            and s.get("lastRole") == "assistant"
                            and s.get("lastStatus") == "success"
                            and not s.get("loading") and not s.get("lastWriting")):
                        t_done = time.time()
                        break
                    if s.get("lastStatus") == "error":
                        _txt = s.get("lastErrText") or ""
                        t_converge = time.time()
                        if "受理超时" in _txt:
                            converge_reason = "D_ack"
                        elif "内核已收口" in _txt:
                            converge_reason = "D_div"
                        elif "通道重连后" in _txt:
                            converge_reason = "D_self"
                        elif "响应流已结束" in _txt:
                            converge_reason = "D_end"
                        else:
                            converge_reason = "UNKNOWN:" + _txt[:120]
                        break
                await asyncio.sleep(2.0)  # 尾帧冲刷
                lt = await cdp.ev(LT_READ_JS + f"({json.dumps(fire_mark)})")
                if isinstance(lt, dict) and "__js_exception__" in lt:
                    # St1a 红证修复：LT_READ 曾因 IIFE 尾参拼接缺陷静默抛错 ⇒ fire_pnow 恒 None。
                    # 现显式登记（器械自检：观测动作发生性）。
                    rec["anomalies"].append(
                        f"r{i}: LT_READ 求值异常——{lt['__js_exception__'][:160]}")
                tr_meta = await trace_end(tcdp, q, kept, counters, collector, f"r{i}")
                if tr_meta.get("tracingComplete_timeout"):
                    rec["anomalies"].append(
                        f"r{i}: tracingComplete {TRACE_COMPLETE_TIMEOUT_S}s 超时——降级保全已收事件 "
                        f"(kept={tr_meta['kept_events']})，该轮送显判读置信降级")
                present = analyze_round_trace(kept, fire_mark, mut_mark, budget,
                                              tr_meta["kept_events"] + tr_meta["other_events_total"])
                # R4C：仪器读取（本轮窗：fire_pnow → 末拍 pnow）+ DOM 断言
                fire_pnow = (lt or {}).get("fire_pnow")
                pnow_end = None
                for h in reversed(snap_hist):
                    if h.get("pn"):
                        pnow_end = h["pn"]
                        break
                try:
                    if fire_pnow is not None:
                        inst1 = await cdp.ev(INSTRUMENT_READ_JS % (
                            int(fire_pnow - 500),
                            int((pnow_end or (fire_pnow + ROUND_TIMEOUT_S * 1000)) + 1500), 12000))
                    else:
                        inst1 = {"__no_fire_pnow__": True}
                except Exception as _ie:  # noqa: BLE001
                    inst1 = {"__err__": str(_ie)[:200]}
                # ---- St1a：轮内全量序列 dump（窗口 = fire-500ms → 末拍+1.5s）----
                st1d = None
                try:
                    _p0 = int(fire_pnow - 500) if fire_pnow is not None else -1
                    _p1 = int((pnow_end or (fire_pnow + ROUND_TIMEOUT_S * 1000)) + 1500) \
                        if fire_pnow is not None else -1
                    st1d = await cdp.ev(ST1_DUMP_JS % (_p0, _p1), timeout=180)
                except Exception as _se:  # noqa: BLE001
                    st1d = {"__err__": str(_se)[:200]}
                if isinstance(st1d, dict) and not st1d.get("__missing__") \
                        and "__err__" not in st1d and "__js_exception__" not in st1d:
                    try:
                        (ST1_DIR / "dumps").mkdir(parents=True, exist_ok=True)
                        (ST1_DIR / "dumps" / f"run_{tag}_r{i}.json").write_text(
                            json.dumps(st1d, ensure_ascii=False), encoding="utf-8")
                    except OSError as _oe:
                        rec["anomalies"].append(f"r{i}: st1 dump 落盘失败 {_oe}")
                else:
                    rec["anomalies"].append(
                        f"r{i}: st1 dump 不可用——{str(st1d)[:160]}")
                r_rec["st1_counts"] = ({k: len(st1d.get(k) or [])
                                        for k in ("reads", "arr", "uob", "muts", "raf")}
                                       if isinstance(st1d, dict) else {"raw": str(st1d)[:200]})
                # ---- St1b：轮内 hook 摘要（组件级重渲染 top 表）----
                if getattr(args, "st1b", False):
                    try:
                        _s0 = int(fire_pnow - 500) if fire_pnow is not None else -1
                        _s1 = int((pnow_end or (fire_pnow + ROUND_TIMEOUT_S * 1000)) + 1500) \
                            if fire_pnow is not None else -1
                        r_rec["st1b_round"] = await cdp.ev(ST1B_ROUND_SUM_JS % (_s0, _s1), timeout=120)
                    except Exception as _be:  # noqa: BLE001
                        r_rec["st1b_round"] = {"__err__": str(_be)[:200]}
                try:
                    dom = await cdp.ev(DOM_CHECKS_JS)
                except Exception as _de:  # noqa: BLE001
                    dom = {"__err__": str(_de)[:200]}
                disp_diff = {}
                if isinstance(inst0, dict) and isinstance(inst1, dict):
                    _d0 = inst0.get("disp") or {}
                    _d1 = inst1.get("disp") or {}
                    for _k in set(_d0) | set(_d1):
                        disp_diff[_k] = (_d1.get(_k) or 0) - (_d0.get(_k) or 0)
                r_rec.update({
                    "t_first_byte_s": round(t_fb - t_submit, 2) if t_fb else None,
                    "t_done_s": round(t_done - t_submit, 2) if t_done else None,
                    "t_converge_s": round(t_converge - t_submit, 2) if t_converge else None,
                    "converge_reason": converge_reason,
                    "converged": bool(t_converge),
                    "wall_s": round(time.time() - t_submit, 1),
                    "polls": polls, "sub_seen": sub_seen,
                    "timeout": t_done is None and t_converge is None,
                    "reply_len": reply_len,                       # T5 修
                    "lt": {                                      # T5 修 + T1 850ms 旁证线
                        "round_count": len(lt.get("round") or []),
                        "round_sum_ms": round(sum(x[1] for x in (lt.get("round") or [])), 1),
                        "round_max_ms": round(max([x[1] for x in (lt.get("round") or [])], default=0), 1),
                        "fire_pnow": (lt or {}).get("fire_pnow"),
                        "mut_marked_in_page": ((lt or {}).get("mutState") or {}).get("mutated"),
                    },
                    "present": present,
                    "trace_meta": tr_meta,
                    "snap_hist": snap_hist,   # R3：K-d 检出器在线口径数据源
                    "cdp_poll_log": cdp_poll_log,
                    "instrument": {
                        "byType": (inst1 or {}).get("byType"),
                        "deltas": (inst1 or {}).get("deltas"),
                        "anim": (inst1 or {}).get("anim"),
                        "disp_diff": disp_diff,
                        "errs": (inst1 or {}).get("errs"),
                    } if isinstance(inst1, dict) else {"raw": inst1},
                    "dom_checks": dom,
                    "end_snap": {k: s.get(k) for k in
                                 ("n", "lastRole", "lastStatus", "subBlocks", "subWriting", "loading")},
                })
                rec["rounds"].append(r_rec)
                beat(rec, "round-done", i=i, t_done_s=r_rec.get("t_done_s"),
                     converge=r_rec.get("converge_reason"),
                     frames=(present or {}).get("frames_n"))
                # R4C：异常收口轮（收敛/超时）——等主进程回合收口（watchdog → stream finished）
                # 防与下一轮并发混入；C6 证据同点采集。
                if r_rec.get("converged") or r_rec.get("timeout"):
                    _fc0 = fc_round_pre
                    _w0 = time.time()
                    while time.time() - _w0 < 240:
                        if count_in_log(tag, "Eureka stream finished") > _fc0:
                            break
                        await asyncio.sleep(3)
                    r_rec["t_stream_close_wait_s"] = round(time.time() - _w0, 1)
                s_nr = await cdp.ev(SNAP_JS)
                n0 = (s_nr or {}).get("n") or n0
                pdir, rp_ = await export_pack(cdp, OUT_DIR / f"pack_{tag}_r{i}")
                rec["packs"][f"r{i}"] = {"longTaskCount": rp_.get("longTaskCount"),
                                         "max": rp_.get("longTaskMaxMs"), "p50": rp_.get("elDelayP50Ms"),
                                         "p99": rp_.get("elDelayP99Ms")}
                if t_done is None and t_converge is None:
                    rec["anomalies"].append(f"r{i}: 轮超时（writing 悬挂或流未闭合）end_snap={r_rec['end_snap']}")
                await asyncio.sleep(GAP_S)

        # ---- final 导出 ----
        pdir, rp_ = await export_pack(cdp, OUT_DIR / f"pack_{tag}_final")
        rec["packs"]["final"] = {"exportPath": pdir, "rendererProbe": rp_}
        rec["final_lt"] = {"count": rp_.get("longTaskCount"), "max": rp_.get("longTaskMaxMs"),
                           "p50": rp_.get("elDelayP50Ms"), "p99": rp_.get("elDelayP99Ms"),
                           "messageCount": rp_.get("messageCount"),
                           "activeSessionId": rp_.get("activeSessionId")}
        rec["wall_total_s"] = round(time.time() - t0, 1)
        rec["end_snap"] = await cdp.ev(SNAP_JS)
        try:
            rec["instrument_dump"] = await cdp.ev(INSTRUMENT_DUMP_JS)
        except Exception as _de2:  # noqa: BLE001
            rec["instrument_dump"] = {"__err__": str(_de2)[:200]}
        # ---- St1a：Q3 受控复放（轮后静默页；L×S 矩阵 + 观测器灵敏度自检）----
        try:
            _rp = await cdp.ev(ST1_REPLAY_JS, timeout=180)
            rec["st1_replay"] = json.loads(_rp) if isinstance(_rp, str) else {"raw": _rp}
        except Exception as _re2:  # noqa: BLE001
            rec["st1_replay"] = {"__err__": str(_re2)[:300]}
        # ---- St1b：收尾套件（census / 成本矩阵 / markdown 消融 / 窄化原型实验）----
        if getattr(args, "st1b", False):
            try:
                _bs = await cdp.ev(ST1B_SUITE_JS, timeout=300)
                rec["st1b_suite"] = json.loads(_bs) if isinstance(_bs, str) else {"raw": _bs}
            except Exception as _bse:  # noqa: BLE001
                rec["st1b_suite"] = {"__err__": str(_bse)[:300]}
            # 纤维普查（存在性直证；用套件回报的 bid）
            try:
                _bid = ((rec.get("st1b_suite") or {}).get("bid")) if isinstance(rec.get("st1b_suite"), dict) else None
                if _bid:
                    rec["st1b_fiber_census"] = await cdp.ev(
                        ST1B_FIBER_CENSUS_JS % json.dumps(_bid), timeout=120)
            except Exception as _fce:  # noqa: BLE001
                rec["st1b_fiber_census"] = {"__err__": str(_fce)[:200]}

    # ---- I7 断言（spec §5.3 ⑤：前置硬判据）----
    a = rec["asserts"]
    done_rounds = [r for r in rec["rounds"] if r.get("t_done_s") is not None]
    a["final_pack_ok"] = bool(rec["packs"]["final"].get("exportPath")) and \
        isinstance(rec["packs"]["final"]["rendererProbe"].get("longTaskCount"), int)
    a["all_done_rounds_have_timing"] = all(
        r.get("t_first_byte_s") is not None and r.get("t_done_s") is not None for r in done_rounds)
    a["polls_nonzero"] = all((r.get("polls") or 0) > 0 for r in rec["rounds"] if r.get("fire"))
    a["rounds_completed"] = f"{len(done_rounds)}/{N_ROUNDS}" + (f" (aborted: {aborted})" if aborted else "")
    # 送显帧序列非空且有序 + stored==recalc
    pres_ok, ordered_ok, recalc_ok = True, True, True
    for r in rec["rounds"]:
        p = r.get("present")
        if not p:
            continue
        seq = p.get("sequence_ts_ms") or []
        if r.get("t_done_s") is not None and len(seq) == 0:
            pres_ok = False
        if seq != sorted(seq):
            ordered_ok = False
        rc = recompute_stored(p, budget)
        if rc["jank_ratio"] != p.get("jank_ratio") or rc["frame_gap_p99_ms"] != p.get("frame_gap_p99_ms") \
                or rc["gaps"] != p.get("gap_ms"):
            recalc_ok = False
    a["presented_nonempty_done_rounds"] = pres_ok
    a["presented_ordered"] = ordered_ok
    a["stored_eq_recalc"] = recalc_ok
    a["raf_health_ok"] = bool(rec.get("refresh", {}).get("raf_healthy"))
    if args.arm == "B":
        a["subagent_block_seen"] = any(r.get("sub_seen") for r in rec["rounds"])
    a["window_s"] = round(time.time() - t0, 1)
    a["window_since_reload_s"] = round(time.time() - t0, 1)  # wall 全程（reload 近起点）

    rec["main_log"] = grep_main_log(tag)
    # clump 刺探补丁③：provider 解析失败硬计数（YD1 红根因 = origin 隔离致 provider 未启用；
    # 该 WARN 出现 ⇒ 本轮模型必然零响应，须显式登记为异常）
    _pnf = count_in_log(tag, "not found among enabled Cherry providers")
    rec["provider_not_found_warns"] = _pnf
    if _pnf > 0:
        rec["anomalies"].append(f"provider 未启用告警 x{_pnf}（模型零响应风险；见刺探补丁①）")
    rec["bridge_status_probes"] = grep_bridge_log()
    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    out_json.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    beat(rec, "final", rounds=len(rec["rounds"]))

    summary = json.dumps({
        "tag": tag, "arm": args.arm, "aborted": aborted,
        "rounds_done": len(done_rounds),
        "refresh": {k: rec["refresh"].get(k) for k in ("inferred_hz", "refresh_budget_ms", "raf_healthy")},
        "baseline": rec.get("baseline_lt"), "final": rec.get("final_lt"),
        "rounds": [{"i": r["i"], "fb": r.get("t_first_byte_s"), "done": r.get("t_done_s"),
                    "wall": r.get("wall_s"), "reply_len": r.get("reply_len"),
                    "lt_sum": (r.get("lt") or {}).get("round_sum_ms"),
                    "frames": (r.get("present") or {}).get("frames_n"),
                    "jank": (r.get("present") or {}).get("jank_ratio"),
                    "p99": (r.get("present") or {}).get("frame_gap_p99_ms"),
                    "tfp": (r.get("present") or {}).get("t_first_present_ms"),
                    "sub": r.get("sub_seen"), "conv": r.get("converge_reason"), "conv_s": r.get("t_converge_s")} for r in rec["rounds"]],
        "anomalies": rec["anomalies"], "asserts": a,
    }, ensure_ascii=False, indent=1)
    try:
        print(summary)
    except UnicodeEncodeError:
        sys.stdout.buffer.write(summary.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["A", "B"], required=True)
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--pilot", action="store_true")
    # ---- R3 注入参数 ----
    ap.add_argument("--inject-round", type=int, default=0,
                    help="注入轮号（0=不注入）；X 臂默认 4：fire 后杀自管桥再恢复")
    ap.add_argument("--kill-delay-s", type=float, default=6.0,
                    help="fire 后到 kill 桥的延迟秒（标定：> fire→核受理 p90 4.3s ⇒ 终态事件丢失型为主）")
    ap.add_argument("--down-s", type=float, default=30.0,
                    help="桥宕机时长秒（> 正常轮 lag p90 1.1s ×27；期间 GES 断/prompt 或终态事件丢失）")
    ap.add_argument("--flags", default="",
                    help="逗号分隔 flag 控制（turnSentinel=off|clear / deltaForceCommit=off 等）")
    ap.add_argument("--sub-rounds", default="",
                    help="委派轮列表（逗号分隔，如 3,4,5）；空 = 默认单轮 {3}")
    ap.add_argument("--st1b", action="store_true",
                    help="F17 R6-St1b：注入 React hook 探针 + 收尾套件（默认关）")
    args = ap.parse_args()
    flag_specs = []
    for _part in (args.flags or "").split(","):
        _part = _part.strip()
        if _part and "=" in _part:
            _k, _v = _part.split("=", 1)
            flag_specs.append({"k": _k.strip(), "v": _v.strip()})
    try:
        sys.exit(asyncio.run(run(args)))
    except Exception:
        # 崩溃落盘（A0 红证：RuntimeError 抛出 ⇒ rec 全丢，失败现场零证据）。
        # rec 各字段（anomalies/wait_store/renderer_gate/onboarding_fix...）即归因锚。
        rec = globals().get("_LAST_REC")
        if isinstance(rec, dict):
            rec["fatal"] = traceback.format_exc()[-1500:]
            rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
            try:
                p = OUT_DIR / f"{'pilot_' if args.pilot else 'run_'}{args.tag}.json"
                p.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
                beat(rec, "fatal")
            except Exception:  # noqa: BLE001
                pass
        raise
