(async () => {
  const wait = (ms) => new Promise(r => setTimeout(r, ms));
  location.hash = '#/';
  await wait(1500);
  const t0 = performance.now();
  // 先挂监听再触发导航，避免遗漏首次出现
  const seen = [];
  let last = false;
  const iv = setInterval(() => {
    const b = document.querySelector('[data-blackbox="bringup"]');
    const now = !!b;
    if (now !== last) {
      seen.push({ t: Math.round(performance.now() - t0), exists: now, text: now ? String(b.textContent).replace(/\s+/g, ' ').slice(0, 40) : null });
      last = now;
    }
  }, 25);
  location.hash = '#/agents';
  await wait(4000);
  clearInterval(iv);
  const appear = seen.find(s => s.exists);
  const disappear = seen.find(s => !s.exists && appear && s.t > appear.t);
  return JSON.stringify({
    transitions: seen,
    appearedAt: appear ? appear.t : null,
    disappearedAt: disappear ? disappear.t : null,
    visibleForMs: appear && disappear ? disappear.t - appear.t : (appear ? 4000 - appear.t : 0)
  }, null, 1);
})()
