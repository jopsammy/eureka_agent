# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

urls = drive.ev(r"""(()=>performance.getEntriesByType('resource').map(e=>e.name).filter(n=>/monaco/i.test(n)))()""", await_promise=True)
print("MONACO_URLS", json.dumps(urls, ensure_ascii=False))

expr = r"""(async()=>{
  const urls = performance.getEntriesByType('resource').map(e=>e.name).filter(n=>/monaco/i.test(n));
  const res=[];
  for(const u of urls){
    try{
      const m = await import(u);
      const hasEd = !!(m && m.editor && typeof m.editor.getModels==='function');
      res.push({url:u.slice(-80), hasEditor:hasEd, models: hasEd?m.editor.getModels().length:null});
      if(hasEd) return {found:true, url:u, models:m.editor.getModels().length, all:res};
    }catch(e){ res.push({url:u.slice(-80), err:String(e).slice(0,80)}); }
  }
  return {found:false, all:res};
})()"""
r = drive.ev(expr, await_promise=True, timeout=20.0)
print("MODELS", json.dumps(r, ensure_ascii=False))
