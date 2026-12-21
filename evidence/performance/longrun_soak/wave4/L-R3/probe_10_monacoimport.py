# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

base = "http://127.0.0.1:5516/@fs/D:/eureka_agent/cherry-studio-v1.9/node_modules/.vite-offset-343/deps/"
cands = [
    "editor.api-DWtF97eh.js",
    "editor.api-DWtF97eh.js?v=88ffb36f",
    "monaco-editor_editor_editor__api__js.js",
    "monaco-editor_editor_editor__api__js.js?v=88ffb36f",
]
expr = r"""(async(base, cands)=>{
  const out=[];
  for(const c of cands){
    try{
      const m=await import(base+c);
      const ed=m&&m.editor;
      out.push({c, hasEditor:!!(ed&&typeof ed.getModels==='function'),
                models: ed&&typeof ed.getModels==='function'?ed.getModels().length:null});
    }catch(e){ out.push({c, err:String(e).slice(0,120)}); }
  }
  return out;
})(%s, %s)""" % (json.dumps(base), json.dumps(cands))
r = drive.ev(expr, await_promise=True, timeout=25.0)
print(json.dumps(r, ensure_ascii=False, indent=1))
