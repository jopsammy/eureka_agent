# Wave 4 组级整合报告（前端专项：Monaco / 治理卡 / 集群树·黑盒·xterm）

- 断面：2026-12-05（Wave 4，部署后补测）
- 角色：中层语义层 / group lead
- 性质：组级整合报告。**不宣称全局闭合，不是上线**；最终验收归主线程 / 人类。
- 前置：部署已完成——新核 23336=**17016**、新桥 8770=**26520**、app healthy；PACK-HR 已修；模块12 dist 已重建。本波隔离栈从源码加载同版新码，共享栈只读。

## 1. 一句话结论

Wave 4 完成（1 叶 L-R3，单隔离全栈）。**Monaco PASS**（30/30 切换 model=1、关闭 dispose→0、重开=1）；**三族治理面板 PASS**（20/20 打开/关闭无泄漏）；**集群树/黑盒/xterm PASS**（new dist 正常）；**U6 治理请示卡 UNDECIDABLE**（隔离环境无真实 EC-7 治理信号，未伪造）；**长跑结构 PASS**（DOM/listener/model/heap 全平），但 **renderer native RSS 残差 UNDECIDABLE**（受全机级外部内存塌陷干扰）。**未发现前端代码缺陷，无代码修改**；无孤儿，共享栈/外部栈零触碰。

## 2. 逐项判定

| 项 | 判定 | 关键数字 | 证据 |
|---|---|---|---|
| **Monaco** | **PASS** | 4 文件切换 **30/30 model=1**（无累积）；关闭面板 models=0 / `.monaco-editor`=0（dispose）；重开=1；DOM ~2290–2297、docL/winL=0；`window.monaco` undefined（预打包），经 dev deps shim 命中同一 live 实例、`editor.getModels()` 直读 | `wave4/L-R3/run_monaco30/*` |
| **治理卡·三族** | **PASS（面板+开关）/ U6 请示卡 UNDECIDABLE** | 三族面板 **20/20 打开**（geass/homura/gn004/unknown 四族渲染）、**20/20 关闭卸载**（nodes 2298↔2258 回落）、docL/winL=0；U6 `u6Cards=0` 未触发（无 EC-7 信号，未伪造） | `run_gov20/*` |
| **集群树·黑盒·xterm** | **PASS** | cluster panel=3/root=1、`[data-blackbox]`=1、`.xterm`=1、ideTree=69（new dist 正常） | `evidence_dom.json`、`evidence_panels.png` |
| **长跑（面板常开闲置）** | **结构 PASS / native RSS UNDECIDABLE** | 38 采样/186s：nodes/msgLike 斜率 **0.0**、doc/win listeners **0**、Monaco/xterm/cluster **0**、JS heap 平（~355MB）；pre-reload Monaco 段 renderer RSS 904→909MB（≈+12.6MB/min 近平） | `run_idle240/*`、`analysis.json` |

## 3. 缺陷 / 修复

- **无前端代码缺陷，无代码修改**（无 RED/GREEN、无 `.orig`、无变更档）。
- 已确认部署后 new dist 加载正常（模块8 从 `dist/index.js`，本次触发重建）。

## 4. 残差（不假绿）

1. **U6 治理请示卡 UNDECIDABLE**：隔离环境无真实治理 EC-7 信号；stub 仅驱动文本；**未注入合成治理事件**（避免活动会话内伪造治理请求的误判/回路风险）。建议以**专门 recipe** 经隔离桥/内核既有治理端点注入受控 EC-7 信号后再测。
2. **renderer native RSS 残差**：idle 段 native RSS +~82MB/min（带 GC 锯齿），但 JS heap/DOM/listener/model 全平；起点已被一次页面 reload 抬到 ~1.5GB；窗口期恰逢**全机级外部内存塌陷**（avail 7.8GB→1.6GB，外部 dev 栈 churn）。归因为原生/图形内存 + reload 膨胀，**非 UI 对象泄漏**；需在稳定宿主上做 IDE-only vs cluster-only **分域 bisect** 定论。
3. **资源事件（如实登记）**：运行期外部并行负载致 avail 剧烈震荡、多次瞬态 <6144MB；`run_idle240` 在连续 2 采样 <6144（最低 **1686MB**）时按 §4.16 护栏**立即停手落 partial**（未越门）。L-R3 自身栈 RSS 稳定（main~0.41G + renderer~0.9–1.5G + kernel40M + bridge61M + hsg44M + stub24M）。

## 5. 资源 / 清理 / 边界

- spawn 前 avail 9224MB（≥8192）；收尾 avail 11378MB。
- offset 343（vite 5516 / cdp 9676 / api 23676/23677 / kernel 23679 / bridge 9113 / hsg 9122 / stub 26995）已释放，端口全 FREE；`start_dev --stop` rc0 + stub 精确终止；**孤儿=0**。
- 共享栈 owner 前后一致：23336=17016 / 8770=26520 / 8779=39180（**零触碰 PASS**）；外部 dev 栈（3004/23732）未触碰（现已退出）。
- 写面：仅 `test_reports/longrun_soak/wave4/L-R3/`；未改 `public/`；未写共享 DB。

## 6. 部署确认（Wave 4 旁证）

- 部署后新栈（核 17016 / 桥 26520）与 new dist 下：Monaco、三族面板、集群树/黑盒/xterm 均正常渲染与 dispose → **新 dist + 部署有效性得旁证**。
- D-LR-1/L-MSG/D1 等后端修复的**部署后复算**仍应由独立 verifier 按 `DEPLOYMENT_PLAN.md §3` 完成（本轮聚焦前端）。

## 7. 下一步 / 待授权

- **U6 治理卡专项**：专门 recipe 注入受控 EC-7（隔离桥/内核治理端点）→ 补测请示卡开关/长挂泄漏。
- **native RSS 分域 bisect**：稳定宿主上 IDE-only vs cluster-only，定论 +12.6MB/min 属图形原生还是泄漏。
- 部署后后端复算（DEPLOYMENT_PLAN §3）+ 末端独立 verifier 盲复算 Wave 3/4。
- 仍待授权：U3/U5p/U1 设计级治理（人类裁决）。

## 8. 边界声明

- 组级整合结论；Monaco/三族面板/集群树·黑盒·xterm PASS，U6 卡与 native RSS 为 UNDECIDABLE 残差。
- 未改产品代码、未写 `public/`/共享 DB、未重启/停止共享栈或外部 dev 栈。
