(async () => {
  const t0 = Date.now();
  const out = { api: typeof (window.api && window.api.kernel) };
  try {
    const r = await window.api.kernel.ensureReady();
    out.ok = true;
    out.ms = Date.now() - t0;
    out.result = r === undefined ? null : r;
  } catch (e) {
    out.ok = false;
    out.ms = Date.now() - t0;
    out.err = String(e && e.message ? e.message : e);
  }
  return JSON.stringify(out, null, 1);
})()
