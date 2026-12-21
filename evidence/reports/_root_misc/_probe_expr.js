JSON.stringify((() => {
  const raw = JSON.parse(localStorage.getItem('persist:cherry-studio') || '{}');
  let s = {};
  try { s = JSON.parse(raw.settings || '{}'); } catch (e) { return { err: String(e) }; }
  const lsServer = (() => { try { return JSON.parse(raw.server || 'null'); } catch (e) { return String(e); } })();
  return {
    apiServerFromSettings: s.apiServer ?? null,
    navbarPosition: s.navbarPosition,
    serverSlice: lsServer,
    keysMentioningApi: Object.keys(raw).filter(k => /api|server/i.test(k))
  };
})(), null, 1)
