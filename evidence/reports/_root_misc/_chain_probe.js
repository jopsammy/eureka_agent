JSON.stringify((() => {
  const c = document.querySelector('[data-blackbox="chain"]');
  const all = [...document.querySelectorAll('[data-blackbox]')].map(el => {
    const q = el.getBoundingClientRect();
    return {
      v: el.getAttribute('data-blackbox'),
      text: String(el.textContent || '').replace(/\s+/g, ' ').slice(0, 90),
      rect: [Math.round(q.width), Math.round(q.height), Math.round(q.left), Math.round(q.top)]
    };
  });
  if (!c) return { chain: null, all };
  const cs = getComputedStyle(c);
  const r = c.getBoundingClientRect();
  const kids = [...c.children].map(el => {
    const s = getComputedStyle(el);
    return { tag: el.tagName, w: s.width, h: s.height, bg: s.backgroundColor, op: s.opacity, pos: s.position };
  });
  return {
    chainStyle: { display: cs.display, opacity: cs.opacity, rect: [Math.round(r.width), Math.round(r.height), Math.round(r.left), Math.round(r.top)] },
    chainKids: kids,
    all
  };
})(), null, 1)
