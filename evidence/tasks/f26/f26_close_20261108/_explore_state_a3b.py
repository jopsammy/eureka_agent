# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.path.insert(0, r"D:\eureka_agent\test_reports\f26\w5_c5")
import c5lib as L

EXPR = r"""(() => {
  const s = (window.store && window.store.getState) ? window.store.getState() : {};
  const asst = s.assistants || {};
  const tabs = s.tabs || {};
  const msgs = s.messages || {};
  const ents = msgs.entities || {};
  const ids = msgs.ids || [];
  const sample = ids.slice(-8).map(id => { const e=ents[id]||{}; return {id, role:e.role, topic:e.topicId, createdAt:e.createdAt, text: String((e.content&&JSON.stringify(e.content))||'').slice(0,80)}; });
  const assList = (asst.assistants||[]).map(a=>({id:a.id,type:a.type,name:a.name,model:a.model}));
  const asstKeys = Object.keys(asst);
  const active = asst.activeAssistantId || asst.activeId || null;
  return {
    asstKeys,
    assList,
    active,
    defaultAssistantId: asst.defaultAssistantId,
    tabsKeys: Object.keys(tabs),
    tabs: tabs.tabs || null,
    activeTab: tabs.activeTab || null,
    currentTopicId: msgs.currentTopicId,
    idsLen: ids.length,
    entitiesLen: Object.keys(ents).length,
    sample,
  };
})()"""


async def main():
    c, ws = await L.connect()
    try:
        print(json.dumps(await c.js(EXPR), ensure_ascii=False, indent=2)[:8000])
    finally:
        await c.close()
        try:
            await ws.close()
        except Exception:
            pass

asyncio.run(main())
