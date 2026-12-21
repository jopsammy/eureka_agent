## GN-004 聚集性专项审查

- 拉起方式：叶独立 task(subagent_type="GN-004")，完整审查 31 例 + 分布矩阵（1 轮）。
- GN-004 task_id：ses_e4db29ed3ffeDrTwP2TbGHnhpx
- 最终结论：SOFT（警示放行，无 HARD），可进入基线评测。
- 结构合规（实测）：16 trigger + 15 not；领域全 13 / trigger 7（≥6）；trigger 桶 short 5 / medium 9 / long 2；not 桶 short 10 / medium 4 / long 1；len/bucket 31/31 自洽；md↔json 零偏差；无错标。
- 遗留 SOFT（记录放行）：
  - t01/t11 近同模板（相似度 0.667，t11 冗余“源只读”）。
  - t04 早期版本无指代弱信号（后按用例缺陷补参照物）。
  - 长桶 t02/t16 同为六类全流程（相似度低但意图接近）。
  - t05/t15 同用 agents+config 分项（后 t15 保留选择面语义）。
  - 缺“同词异义”伪触发（n12 为同义异目标边界负例）。
  - 缺“禁区拒绝”场景（B2：public/、.eureka/rules、.anchors、archive）。
  - n11 破坏性操作类别标注粒度小瑕。
