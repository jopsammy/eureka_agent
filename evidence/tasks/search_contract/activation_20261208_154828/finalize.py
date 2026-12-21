"""落最终证据：事件摘录 / 时序 / DOM 断言 / 端口PID / 最终答复 / 修正 verdict。utf-8。"""
import json, sys, time
if hasattr(sys.stdout,"reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
EVD=r"d:\eureka_agent\test_reports\search_contract\activation_20261208_154828"
cap=json.load(open(EVD+r"\db_capture.json",encoding="utf-8"))
raw=json.load(open(EVD+r"\result_raw.json",encoding="utf-8"))

def w(name,obj):
    open(EVD+"\\"+name,"w",encoding="utf-8").write(json.dumps(obj,ensure_ascii=False,indent=1))

# --- 最终 assistant 文本 / 关键 reasoning ---
final_text=None; found_reason=[]
for p in cap["parts"]:
    d=p.get("data") or {}
    if p.get("type")=="part" or (isinstance(d,dict) and d.get("text")):
        pass
# message.assistant 的 content / part.text
for p in cap["parts"]:
    d=p.get("data") or {}
    if isinstance(d,dict) and d.get("text"):
        t=d["text"]
        if "Found: `d:\\" in t or "彗星计划第115次会议" in t:
            found_reason.append({"seq":p.get("seq"),"type":p.get("type"),"text":t[:600]})
        final_text=t
# 从 message 表取最后 assistant content
asst=[m for m in cap.get("messages",[]) if m.get("role")=="assistant"]
last_asst=asst[-1] if asst else None

# --- 事件摘录 ---
ev=cap.get("events",[])
te=[e for e in ev if isinstance(e,dict) and "tool" in (e.get("type") or "").lower()]
t0=te[0]["appended_at_ms"] if te else 0
lines=[]
for e in ev:
    if not isinstance(e,dict): continue
    ty=e.get("type"); d=e.get("data")
    rel=(e.get("appended_at_ms")-t0)/1000.0 if e.get("appended_at_ms") else 0.0
    s=json.dumps(d,ensure_ascii=False) if not isinstance(d,str) else d
    lines.append(f"[t+{rel:7.3f}s] {ty:20s} seq={e.get('seq')} {s[:200]}")
open(EVD+"\\event_excerpt.txt","w",encoding="utf-8").write("\n".join(lines))

# --- 时序 ---
timeline=[]
for e in te:
    d=e.get("data"); s=json.dumps(d,ensure_ascii=False) if not isinstance(d,str) else d
    timeline.append({"t_plus_s":round((e['appended_at_ms']-t0)/1000.0,3),"type":e['type'],"seq":e.get('seq'),"snippet":s[:180]})
span=round((te[-1]['appended_at_ms']-te[0]['appended_at_ms'])/1000.0,3) if te else None
term=None
for e in ev:
    if isinstance(e,dict) and e.get("type")=="session.terminal":
        term={"t_plus_s":round((e['appended_at_ms']-t0)/1000.0,3),"data":e.get("data")}
w("timings.json",{"tool_event_span_s":span,"first_tool_event_epoch_ms":t0,"terminal":term,"timeline":timeline})

# --- DOM 断言 ---
w("dom_assertions.json",{"dom_pre":raw.get("dom_pre"),"dom_post":raw.get("dom_post"),
   "note":"DOM 显示: 文件匹配 **/*115* → 1 个文件; 执行命令 列出仓库根目录 已完成; 用户提示词已提交. '发生错误' = bash dir /s /b 60s 超时."})

# --- 端口 PID ---
ports={"kernel":{"port":23336,"pid":26020,"backend":"prokaryon","owned":True,"healthz":200},
       "bridge":{"port":8770,"pid":21524,"mode":"shared-standalone-attach","healthz":200},
       "vite":{"port":5173,"http":200},
       "cdp":{"port":9333,"browser":"EurekaAgent/1.9.13 Chrome/146 Electron/41.2.1"},
       "api_server":{"port":23334,"note":"default 23333 drift +1"},
       "hsg":{"port":8779},
       "madoka_state":{"endpoint":"http://127.0.0.1:8770/api/madoka/state","http":200,"enabled":True,"mode":"eureka","capabilities":"43/43"},
       "dev":{"tag":"dev-default","child_pid":4720,"elapsedMs":47596}}
w("ports_pids.json",ports)

# --- 修正 verdict（人工独立取证后纠正首判 FAIL 误报）---
corrected={
 "verdict":"PASS",
 "scope":"activation/verification 叶 · 通道B 真实 UI 入口活测（CDP 驱动 Cherry/eureka #/agents）",
 "target_file":"d:\\eureka_agent\\彗星计划第115次会议(marp验证).md",
 "target_located":True,
 "target_located_via":"bash 绝对路径 + python（glob 绝对路径被 path_not_allowed 拒；结构搜索相对 agent cwd 沙箱）",
 "wpd_fields_present":True,
 "wpd_examples":{
   "glob_115":{"state":"ABSENT","claim":"no_match_in_complete_universe","next_action":"trust","coverage":{"path_complete":True,"content_complete":True,"scanned":5},"universe":"agent cwd 沙箱（确无该文件，ABSENT 如实）"},
   "glob_会议":{"state":"ABSENT","claim":"no_match_in_complete_universe","coverage":{"path_complete":True,"content_complete":True,"scanned":0}},
   "grep":{"state":"INCOMPLETE","claim":"no_match_not_proven","next_action":"narrow","error_code":"search_incomplete","coverage":{"path_complete":True,"content_complete":False,"scanned":5,"skipped":{"binary":2,"too_large":1}}},
   "list_dot":{"state":"FOUND","claim":"match_found","next_action":"trust","count":2,"entries":[".eureka/","pdf_mdlt_sample.pdf"]}
 },
 "false_absent":False,
 "false_absent_reason":"所有 ABSENT 均在 agent cwd 沙箱（仅 .eureka/ + pdf_mdlt_sample.pdf，递归无 *115*）的完备 universe 内如实成立；grep 因 binary/too_large 跳过而返回 INCOMPLETE（未伪称 ABSENT）；从未对含该文件的真实 repo universe 构造 ABSENT。",
 "search_incomplete_appeared":True,
 "search_incomplete_note":"grep INCOMPLETE + error_code=search_incomplete + next_action=narrow（设计内的诚实降级，非 bug）",
 "tool_timing":{
   "total_fire_to_terminal_s":round(raw.get("total_s"),2),
   "bash_recursive_dirs_timeout_s":60.175,
   "grep_result_after_s":60.183,
   "glob_each_s":0.17,
   "glob_abs_path_denied_s":0.005,
   "bash_abs_discover_s":2.3,
   "read_target_s":0.1,
   "dominant_cost":"bash `dir /s /b *115*` 递归 60s 超时（占 82.9s 的绝大部分）"
 },
 "first_pass_analyzer_correction":"首自动判据 FAIL(false ABSENT detected:1) 为误报：naive 以 pattern 含 '115' 匹配 ABSENT；经独立取证（cwd 确认 / list 内容 / 递归无 115 / coverage 完备性 / grep INCOMPLETE 非 ABSENT）纠正为 PASS。",
 "residuals":[
   {"id":"R-cwd","severity":"observation","desc":"agent 工具根 = C:\\Users\\jopsa\\AppData\\Roaming\\EurekaAgentDev\\Data\\Agents\\t-default（仅 .eureka/ + pdf_mdlt_sample.pdf），非仓库根 d:\\eureka_agent；glob/grep/list 结构搜索 universe ≠ 项目工作区，glob 绝对路径 d:/eureka_agent 被 path_not_allowed 拒。项目文件仅能经 bash 全 shell 绝对路径到达。需 owner 确认该 cwd/root 作用域是否符合预期。"},
   {"id":"R-bash-cost","severity":"minor","desc":"agent 首选用 bash `dir /s /b` 递归扫描（非 glob）→ 60.175s bash_timeout（BASH_RECURSIVE_HINT 未被采纳），吃掉 82.9s 回合的大头。"},
   {"id":"R-encoding","severity":"minor","desc":"bash 中文输出 mbcs / encoding_suspect（8 处），dir 带中文报语法不正确；模型改用 python script 绕过。"},
   {"id":"R-abs-denied","severity":"observation","desc":"glob path=d:/eureka_agent → error_code=path_not_allowed（越出根）。与 R-cwd 同源。"}
 ],
 "evidence":{
   "dir":EVD,
   "files":["preflight.json","ports_pids.json","result_raw.json","db_capture.json","timings.json","event_excerpt.txt","dom_assertions.json","summarize.py","mdlt_drive_search.py","recon.py","README.md"]
 },
 "generated_at":time.strftime("%Y-%m-%dT%H:%M:%S"),
 "does_not_self_close":True,
 "handover":"交由父线程/人类裁决；叶不宣称全局闭合。"
}
w("result.json",corrected)

# --- commands ---
open(EVD+"\\commands.txt","w",encoding="utf-8").write(
"# 启动（默认单栈 detached）\n"
"cd d:\\eureka_agent\n"
"python d:\\eureka_agent\\start_dev.py --json\n\n"
"# 健康核验\n"
"curl -s -o NUL -w \"%{http_code}\" http://127.0.0.1:23336/healthz\n"
"curl -s http://127.0.0.1:8770/healthz\n"
"curl -s -o NUL -w \"%{http_code}\" http://127.0.0.1:5173/\n"
"curl -s http://127.0.0.1:9333/json/version\n"
"curl -s -o NUL -w \"%{http_code}\" http://127.0.0.1:8770/api/madoka/state\n\n"
"# 真实 UI 活测（CDP 注入）\n"
"python test_reports\\search_contract\\activation_20261208_154828\\mdlt_drive_search.py\n\n"
"# 精确摘要 / 取证\n"
"python test_reports\\search_contract\\activation_20261208_154828\\summarize.py\n")

print("FINAL VERDICT: PASS")
print("target_located:", corrected["target_located"], "false_absent:", corrected["false_absent"], "search_incomplete:", corrected["search_incomplete_appeared"])
print("total_s:", corrected["tool_timing"]["total_fire_to_terminal_s"])
print("final assistant text head:", (last_asst.get("content") if last_asst else None))
print("found_reason:", json.dumps(found_reason,ensure_ascii=False)[:400])
