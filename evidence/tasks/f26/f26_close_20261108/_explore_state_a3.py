# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.path.insert(0, r"D:\eureka_agent\test_reports\f26\w5_c5")
import c5lib as L

EXPR = r"""(() => {
  const s = (window.store && window.store.getState) ? window.store.getState() : {};
  const m = s.messages || {};
  const a = s.assistant || {};
  const ag = s.agents || {};
  const pick = (o, ks) => { const r={}; for (const k of ks) if (o && o[k]!==undefined) r[k]=o[k]; return r; };
  const topics = m.topics || {};
  const topicIds = Object.keys(topics);
  return {
    topKeys: Object.keys(s),
    msgKeys: Object.keys(m),
    currentTopicId: m.currentTopicId,
    topicCount: topicIds.length,
    topicsSample: topicIds.slice(0,6).map(id => ({id, name: (topics[id]||{}).name, agentId: (topics[id]||{}).agentId, createdAt:(topics[id]||{}).createdAt})),
    messageIdsByTopic: Object.keys(m.messageIdsByTopic||{}).slice(0,6),
    entitiesCount: Object.keys(m.entities||{}).length,
    assistant: pick(a, ['activeAssistantId','activeTopicId','assistants','activeAgentId']),
    assistantIds: Object.keys(a.assistants||{}).slice(0,8),
    agents: pick(ag, ['activeAgentId','activeSessionId','activeTopicId']),
    agentsList: (ag.agents||[]).slice(0,8).map(x=>({id:x.id,type:x.type,name:x.name,model:x.model})),
    agentKeys: Object.keys(ag),
    runtime: s.runtime || null,
    madokaEnabled: (s.settings||{}).madokaEnabled,
    hash: location.hash,
  };
})()"""


async def main():
    c, ws = await L.connect()
    try:
        print(json.dumps(await c.js(EXPR), ensure_ascii=False, indent=2)[:6000])
    finally:
        await c.close()
        try:
            await ws.close()
        except Exception:
            pass

asyncio.run(main())
