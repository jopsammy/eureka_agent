JSON.stringify((() => {
  const b = document.querySelector('[data-blackbox="bringup"]');
  if (!b) return { found: false, href: location.href };
  const r = b.getBoundingClientRect();
  const cs = getComputedStyle(b);
  const items = [...b.children].map(el => {
    const q = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return {
      cls: String(el.className).slice(0, 48),
      rect: [Math.round(q.width), Math.round(q.height), Math.round(q.left), Math.round(q.top)],
      color: s.color, bg: s.backgroundColor, op: s.opacity, disp: s.display, ovf: s.overflow,
      text: String(el.textContent || '').replace(/\s+/g, ' ').slice(0, 46)
    };
  });
  // 逐级向上找是否有隐藏/裁切的祖先
  const ancestors = [];
  let p = b.parentElement;
  for (let i = 0; i < 8 && p; i++) {
    const s = getComputedStyle(p);
    const q = p.getBoundingClientRect();
    ancestors.push({
      i, tag: p.tagName, cls: String(p.className).slice(0, 60),
      rect: [Math.round(q.width), Math.round(q.height), Math.round(q.left), Math.round(q.top)],
      overflow: s.overflow, display: s.display, visibility: s.visibility, opacity: s.opacity, position: s.position
    });
    p = p.parentElement;
  }
  return {
    found: true, href: location.href, winW: innerWidth, winH: innerHeight,
    rect: [Math.round(r.width), Math.round(r.height), Math.round(r.left), Math.round(r.top)],
    style: { display: cs.display, position: cs.position, color: cs.color, bg: cs.backgroundColor, op: cs.opacity, zIndex: cs.zIndex, vis: cs.visibility, transform: cs.transform, overflow: cs.overflow },
    itemCount: items.length, items, ancestors
  };
})(), null, 1)
