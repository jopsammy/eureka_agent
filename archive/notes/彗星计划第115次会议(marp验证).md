---
marp: true
theme: default
style: |
  /* 全局背景和蒙版设置 */
  /* 
   * 背景设置说明：
   * 1. background: 使用线性渐变叠加背景图片
   *    - linear-gradient(rgba(255, 255, 255, 0.7), rgba(255, 255, 255, 0.7)): 白色半透明蒙版，透明度70%
   *    - url('background.jpeg'): 背景图片文件路径
   * 2. background-size: cover - 背景图片覆盖整个容器，保持宽高比
   * 3. background-position: center - 背景图片居中显示
   * 4. background-repeat: no-repeat - 背景图片不重复
   * 5. color: white - 文字颜色设为白色，确保在深色背景上可读
   * 6. padding: 40px - 内容区域内边距，提供舒适的留白空间
   */
  section {
    background: linear-gradient(rgba(255, 255, 255, 0.7), rgba(255, 255, 255, 0.7)), 
                url('background.jpeg');
    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
    padding: 40px;
  }
  
  /* 内容容器 */
  .content-container {
    position: relative;
    z-index: 1;
    font-size: 25px;
    line-height: 1.4;
    max-height: 85vh;
    overflow-y: auto;
  }
---

<!-- 第一页 -->

<div class="content-container">

# 彗星计划第115t次会议

- 愿我们一起跨越时代，终抵群星
- 2026-12-05

</div>

***

<div class="content-container">

# 议程

1. 自由联络时间
2. 简要开场-检查AI
3. 演讲1-内部分享
4. 圆桌时间
5. 介绍来宾
6. 演讲2-每周前沿
7. 共同项目讨论

</div>

***

<div class="content-container">

# 02 朋友和嘉宾介绍

</div>

***

<div class="content-container">

# 彗星计划 初衷

- 我们正处于一个历史性的转折点，从旧世界过渡到以AI和生成内容（AIGC）为核心的新时代。我们的目标是共同适应并成功过渡到这个新世界。在这个过程中，每个人都是这个转变的关键参与者。我们的组织不仅仅是一个交流平台，更是一个共同成长的社区。我们相信，通过积极参与和分享，每个人都能加速自我学习，适应这个快速变化的时代。
- 在这个平台上，我们鼓励开放和平衡的对话。我们希望每个人都能分享自己的知识和经验，同时也要积极倾听他人的观点。通过这样的交流，我们可以相互启发，破除信息茧房以及避免自噬障碍，共同进步。
- 我们将设立共同项目，为大家提供实践机会。这些项目不仅是我们的共同话题，也是我们实践想法的场所。通过实际操作，我们可以更好地理解和应用所学知识，在实践中不断成长。
- 最后，我们会定期邀请行业专家和嘉宾来分享他们的见解和经验。这不仅是为了拓宽我们的视野，更是为了激发我们的思考和讨论，帮助我们更好地适应这个新时代。

</div>

***

<div class="content-container">

# 02.5 邀约合适的朋友加入!

</div>

***

<div class="content-container">

# 主题演讲1

</div>

***

<div class="content-container">

# 每周前沿

## 前沿输出范式:

1. 3\~6个最新前沿，常规5个
2. 一个月内的前沿信息均可以；或有巨大联系的更早前沿
3. 整理者需要简单总结前沿内容
4. 按照以下范式进行输出解读:
   - 这是啥前沿?
   - 通俗地翻译一下这个前沿
   - 这个前沿有什么意义/为什么值得关注/跟我们如何相关（三选一）

</div>

***

<div class="content-container">

# 前沿1: 黄仁勋听证：一场扣帽子大会

- 通俗解析:
  1. 12/3 黄仁勋出席参议院银行委员会听证，主题是AI出口管制，3 小时、200 多问
  2. 大半火力在他的私情和"芯片是否经新加坡客户流向中国"；他承认有整机被走私，否认自家直接转移
  3. 比喻：查仓库后门，大半时间在问"你昨晚跟谁吃饭"
- 意义/相关性:
  1. **锐评**：全程就是扣帽子会，各议员各怀鬼胎——有人问"亲热时问没问芯片禁售"，有人问"你信猫王还活着吗"，里基茨直接说"一个字都不信你"
  2. 只有俄亥俄州议员莫雷诺（Moreno）在正常问事：让老黄别念律师稿，直问"你做的不是三明治，是能被武器化的技术，接不接受战争部逐案审查"
  3. 会后委员会通过动议：卢特尼克缺席 12/17 听证就发传票；舒默称"今天只是开始"
- 来源: [听证会实录·视频](https://www.youtube.com/watch?v=Nn3pegOW9Zk) | [参议院听证页·官方](https://www.banking.senate.gov/hearings/protecting-americas-ai-advantage-oversight-of-us-export-controls) | [黄仁勋证词 PDF·官方](https://www.banking.senate.gov/imo/media/doc/huang_testimony_12-3-26.pdf)

</div>

***

<div class="content-container">

# 前沿2: MiniMax M4：2.74 万亿参数，即将开源

- 通俗解析:
  1. 12/3 发 M4：2.74 万亿总参、单 Token 激活 660 亿、百万上下文、原生多模态，权重后续开放
  2. 绕开 HBM：68 层全用稀疏注意力 MSA2，KV 降到 1/4；MFlashKV 把历史缓存放进 SSD，吞吐提升 4.48/8 倍
  3. 比喻：3 万人的专家库每次只叫 660 人，装不下的记忆挪进抽屉
- 意义/相关性:
  1. **锐评**：算力受限下的作品——昇腾 950DT 单芯解码 1589 Token/s，HBM 只有 GB300 一半、算力 13%，吞吐却是 3 倍
  2. 价格：国内输入 5 元/输出 20 元每百万 Token，海外 $0.8 / $3.1
  3. 官方自认"离最顶尖还有不小差距"；破密码等能力公开版已限制
- 来源: [MiniMax 官方博客](https://www.minimax.io/blog/m4) | [MiniMax 投资者关系·官方](https://ir.minimax.io/zh-HK)

</div>

***

<div class="content-container">

# 前沿3: Gemini 4 Live：0.39 秒开口

- 通俗解析:
  1. 12/2 发 Gemini 4 Live / Live Translate：首段音频 0.39 秒，快过 GPT-Live-1 的 1.24 秒
  2. 翻译 70+ 语言，首句等待从 3 秒压到 1.83 秒；主动视频能自己判断何时开口
  3. 比喻：从对讲机变成坐旁边的搭子
- 意义/相关性:
  1. **锐评**：分水岭不是"听得懂"，是"知道什么时候闭嘴"
  2. 翻译质量 0.64 略输 Qwen 3.8 LiveTranslate 的 0.66，但延迟第一、原声还原第一
  3. 两款模型将装进 12/10 上市的谷歌智能眼镜
- 来源: [Google 官方博客](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/) | [36氪·实测补充](https://36kr.com/p/4095866956710656)

</div>

***

<div class="content-container">

# 前沿4: AWS 发开放权重 Ergo，预告 Trainium4

- 通俗解析:
  1. 12/1 re:Invent 发 Ergo：1.1 万亿参数开放权重，主打长程 Agent，1M 上下文，$1/$3 每百万 Token
  2. Trainium3SR：Trainium3 管 Prefill、新 SRAM 芯片管 Decode；Trainium4 目标 10 倍算力、5 倍带宽，2027 下半年
  3. 奥尔特曼站台，OpenAI 与 AWS 扩大合作，GPT-6 Cyber 上 Bedrock
- 意义/相关性:
  1. **锐评**：AWS 不是发模型，是给自家芯片找个招牌菜
  2. 内部 SWE 完成率 65.4%，高于 Kimi K3.1 Pro 的 58.6%，低于 Opus 5.5 的 85.3%
  3. 云厂商与模型公司从"接 API"变成"合伙驻场"
- 来源: [Amazon 官方·Ergo](https://www.aboutamazon.com/amazon-ergo) | [Amazon 官方·Trainium3SR/4](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)

</div>

***

<div class="content-container">

# 前沿5: MiniCPM5：15B 端侧模型拿 IMO 金牌

- 通俗解析:
  1. 12/4 面壁开源 MiniCPM5-15B-A2.5B：15B 总参、激活 2.5B，手机/PC 本地跑
  2. 官方称 20B 以下第一；CMO 2026 决赛 123/126 拿金牌，IMO 自测 32 分
  3. 速度：iPhone 实测 52 tokens/s，3GB 内存下 30 tokens/s
- 意义/相关性:
  1. **锐评**：奖牌开始按内存算——能塞进手机的金牌，和榜上的金牌不是同一门生意
  2. 可直接接 Codex、Claude Code 等框架做端侧 Agent
  3. 成绩为官方自测口径，第三方复现未出
- 来源: [OpenBMB 官方更新日志](https://openbmb.cn/docs/changelog) | [Hugging Face 模型卡·官方](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B)

</div>

***

<!-- 其余页面类似，只需添加 content-container div -->

<div class="content-container">

# 圆桌时间

</div>

***

<div class="content-container">

# 合照时间

</div>

***

<div class="content-container">

# 感谢聆听

</div>
