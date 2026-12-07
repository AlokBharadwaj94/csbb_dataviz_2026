/* dv.js: tiny plotting + UI helpers shared by the CSBB dataviz activity sheets.
   No external libraries, so every sheet works offline. */
const DV = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const COL = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)'];

  /* ---------- statistics ---------- */
  const sum = a => a.reduce((s, v) => s + v, 0);
  const mean = a => sum(a) / a.length;
  const sd = a => { const m = mean(a); return Math.sqrt(sum(a.map(v => (v - m) ** 2)) / (a.length - 1)); };
  const sem = a => sd(a) / Math.sqrt(a.length);
  const sorted = a => [...a].sort((x, y) => x - y);
  const quantile = (a, p) => { const s = sorted(a), i = (s.length - 1) * p, lo = Math.floor(i), hi = Math.ceil(i); return s[lo] + (s[hi] - s[lo]) * (i - lo); };
  const pearson = (x, y) => { const mx = mean(x), my = mean(y); let a = 0, b = 0, c = 0;
    for (let i = 0; i < x.length; i++) { a += (x[i] - mx) * (y[i] - my); b += (x[i] - mx) ** 2; c += (y[i] - my) ** 2; }
    return a / Math.sqrt(b * c); };
  const linreg = (x, y) => { const mx = mean(x), my = mean(y); let a = 0, b = 0;
    for (let i = 0; i < x.length; i++) { a += (x[i] - mx) * (y[i] - my); b += (x[i] - mx) ** 2; }
    const slope = a / b; return { slope, icpt: my - slope * mx }; };
  const scottBw = a => 1.06 * sd(a) * a.length ** -0.2;
  const kde = (a, grid, bw) => { bw = bw || scottBw(a); const k = 1 / (a.length * bw * Math.sqrt(2 * Math.PI));
    return grid.map(g => { let s = 0; for (const v of a) s += Math.exp(-0.5 * ((g - v) / bw) ** 2); return s * k; }); };
  const range = (lo, hi, n) => Array.from({ length: n }, (_, i) => lo + (hi - lo) * i / (n - 1));
  // seeded random numbers so every student sees the same jitter
  const rng = seed => () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
  const sample = (a, n, seed) => { const r = rng(seed), b = [...a];
    for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; }
    return b.slice(0, n); };
  const fmt = (v, d) => { if (d === undefined) { const a = Math.abs(v); d = a >= 100 ? 0 : a >= 10 ? 1 : a >= 1 ? 2 : 3; }
    return v.toFixed(d).replace('-', '−'); };

  /* ---------- axes ---------- */
  const niceTicks = (lo, hi, n = 5) => {
    const step0 = (hi - lo) / n, mag = 10 ** Math.floor(Math.log10(step0)), e = step0 / mag;
    const step = (e >= 7.5 ? 10 : e >= 3.5 ? 5 : e >= 1.5 ? 2 : 1) * mag, t = [];
    for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-9; v += step) t.push(+v.toFixed(10));
    return t; };
  const tickFmt = t => { const s = String(t); return s.length > 7 ? (+t).toPrecision(3) : s.replace('-', '−'); };
  let clipId = 0;
  const txt = (p, x, y, s, anchor = 'start', cls = '') => { const t = el('text', { x, y, 'text-anchor': anchor, class: cls }, p); t.textContent = s; return t; };

  /* frame(svg, opts) draws empty axes and returns scales.
     opts: w,h, x:[lo,hi] or cats:[...], y:[lo,hi], xlab, ylab, yn, xn, ml */
  function frame(svg, o) {
    svg.innerHTML = '';
    const W = o.w || 560, H = o.h || 360;
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    const m = { l: o.ml || 66, r: 14, t: 12, b: o.xlab ? 54 : 34 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const root = el('g', { transform: `translate(${m.l},${m.t})` }, svg);
    const y = v => ph - (v - o.y[0]) / (o.y[1] - o.y[0]) * ph;
    let x, band = 0;
    if (o.cats) { band = pw / o.cats.length; x = i => band * (i + 0.5); }
    else x = v => (v - o.x[0]) / (o.x[1] - o.x[0]) * pw;
    const ax = el('g', {}, root);
    for (const t of niceTicks(o.y[0], o.y[1], o.yn || 5)) {
      el('line', { x1: 0, x2: pw, y1: y(t), y2: y(t), class: 'grid' }, ax);
      txt(ax, -8, y(t) + 4, tickFmt(t), 'end', 'mut'); }
    if (o.cats) o.cats.forEach((c, i) => txt(ax, x(i), ph + 20, c, 'middle', 'lab'));
    else for (const t of niceTicks(o.x[0], o.x[1], o.xn || 6)) {
      el('line', { x1: x(t), x2: x(t), y1: ph, y2: ph + 5, class: 'tick' }, ax);
      txt(ax, x(t), ph + 19, tickFmt(t), 'middle', 'mut'); }
    el('line', { x1: 0, x2: pw, y1: ph, y2: ph, class: 'axis' }, ax);
    el('line', { x1: 0, x2: 0, y1: 0, y2: ph, class: 'axis' }, ax);
    if (o.xlab) txt(ax, pw / 2, ph + 44, o.xlab, 'middle', 'lab');
    if (o.ylab) { const t = txt(ax, 0, 0, o.ylab, 'middle', 'lab'); t.setAttribute('transform', `translate(${-m.l + 16},${ph / 2}) rotate(-90)`); }
    const id = 'clip' + (++clipId);
    const cp = el('clipPath', { id }, el('defs', {}, svg)); el('rect', { x: 0, y: -2, width: pw, height: ph + 2 }, cp);
    const g = el('g', { 'clip-path': `url(#${id})` }, root);
    const top = el('g', {}, root); // unclipped layer for labels
    return { svg, g, top, x, y, pw, ph, band, o };
  }

  /* ---------- marks ---------- */
  const style = (fill, stroke, extra = '') => `fill:${fill};stroke:${stroke};${extra}`;
  const tip = (e, s) => { if (s) el('title', {}, e).textContent = s; return e; };
  function bars(c, vals, { cols = COL, w = 0.55, tips = [] } = {}) {
    const base = c.y(Math.max(c.o.y[0], Math.min(0, c.o.y[1])));
    vals.forEach((v, i) => { const x0 = c.x(i) - c.band * w / 2, yv = c.y(v);
      tip(el('rect', { x: x0, y: Math.min(yv, base), width: c.band * w, height: Math.abs(base - yv), rx: 3, style: style(cols[i % cols.length], 'none') }, c.g), tips[i]); }); }
  function errbars(c, centers, lo, hi, { cap = 9, xs } = {}) {
    centers.forEach((_, i) => { const x = xs ? xs[i] : c.x(i), a = c.y(lo[i]), b = c.y(hi[i]);
      const s = 'stroke:var(--ink);stroke-width:1.6';
      el('line', { x1: x, x2: x, y1: a, y2: b, style: s }, c.g);
      el('line', { x1: x - cap, x2: x + cap, y1: a, y2: a, style: s }, c.g);
      el('line', { x1: x - cap, x2: x + cap, y1: b, y2: b, style: s }, c.g); }); }
  function strip(c, groups, { cols = COL, r = 2.6, jitter = 0.32, seed = 3, alpha = 0.85, fmtTip } = {}) {
    groups.forEach((g, i) => { const rand = rng(seed + i);
      for (const v of g) { const x = c.x(i) + (rand() - 0.5) * c.band * jitter;
        tip(el('circle', { cx: x, cy: c.y(v), r, style: style(cols[i % cols.length], 'none', `opacity:${alpha}`) }, c.g), fmtTip ? fmtTip(v) : null); } }); }
  function box(c, groups, { cols = COL, w = 0.4 } = {}) {
    groups.forEach((g, i) => {
      const q1 = quantile(g, .25), q2 = quantile(g, .5), q3 = quantile(g, .75), iqr = q3 - q1;
      const lo = Math.min(...g.filter(v => v >= q1 - 1.5 * iqr)), hi = Math.max(...g.filter(v => v <= q3 + 1.5 * iqr));
      const x = c.x(i), hw = c.band * w / 2, col = cols[i % cols.length], s = 'stroke:var(--ink);stroke-width:1.4';
      el('line', { x1: x, x2: x, y1: c.y(lo), y2: c.y(q1), style: s }, c.g);
      el('line', { x1: x, x2: x, y1: c.y(q3), y2: c.y(hi), style: s }, c.g);
      el('line', { x1: x - hw / 2, x2: x + hw / 2, y1: c.y(lo), y2: c.y(lo), style: s }, c.g);
      el('line', { x1: x - hw / 2, x2: x + hw / 2, y1: c.y(hi), y2: c.y(hi), style: s }, c.g);
      tip(el('rect', { x: x - hw, y: c.y(q3), width: 2 * hw, height: c.y(q1) - c.y(q3), style: style(col, 'var(--ink)', 'stroke-width:1.4;fill-opacity:.55') }, c.g),
        `median ${fmt(q2)}, middle 50%: ${fmt(q1)} to ${fmt(q3)}`);
      el('line', { x1: x - hw, x2: x + hw, y1: c.y(q2), y2: c.y(q2), style: 'stroke:var(--ink);stroke-width:2.4' }, c.g);
      for (const v of g) if (v < lo || v > hi) el('circle', { cx: x, cy: c.y(v), r: 3, style: style('none', 'var(--ink)', 'stroke-width:1.2') }, c.g); }); }
  function violin(c, groups, { cols = COL, w = 0.8, bw, alpha = 0.35 } = {}) {
    groups.forEach((g, i) => { const lo = Math.min(...g), hi = Math.max(...g), grid = range(lo, hi, 120), d = kde(g, grid, bw || scottBw(g));
      const mx = Math.max(...d), x = c.x(i), hw = c.band * w / 2;
      let p = grid.map((v, k) => `${k ? 'L' : 'M'}${x + d[k] / mx * hw},${c.y(v)}`).join('');
      p += grid.slice().reverse().map((v, k) => `L${x - d[grid.length - 1 - k] / mx * hw},${c.y(v)}`).join('') + 'Z';
      el('path', { d: p, style: style(cols[i % cols.length], 'var(--mut)', `fill-opacity:${alpha};stroke-width:1`) }, c.g); }); }
  function line(c, xs, ys, { col = COL[0], w = 2, dash = '', alpha = 1 } = {}) {
    const d = xs.map((v, i) => `${i ? 'L' : 'M'}${c.x(v)},${c.y(ys[i])}`).join('');
    return el('path', { d, style: `fill:none;stroke:${col};stroke-width:${w};stroke-dasharray:${dash};opacity:${alpha}` }, c.g); }
  function scatter(c, xs, ys, { col = COL[0], r = 3, alpha = 0.8, tips } = {}) {
    xs.forEach((v, i) => tip(el('circle', { cx: c.x(v), cy: c.y(ys[i]), r, style: style(Array.isArray(col) ? col[i] : col, 'none', `opacity:${alpha}`) }, c.g), tips ? tips[i] : null)); }
  function hist(c, vals, edges, { col = COL[0], alpha = 0.75, stackOn } = {}) {
    const counts = edges.slice(0, -1).map(() => 0);
    for (const v of vals) { let k = edges.findIndex((e, j) => j < edges.length - 1 && v >= e && (v < edges[j + 1] || (j === edges.length - 2 && v <= edges[j + 1]))); if (k >= 0) counts[k]++; }
    counts.forEach((n, k) => { const b = stackOn ? stackOn[k] : 0; if (!n) return;
      tip(el('rect', { x: c.x(edges[k]) + 0.5, y: c.y(b + n), width: Math.max(0, c.x(edges[k + 1]) - c.x(edges[k]) - 1), height: c.y(b) - c.y(b + n),
        style: style(col, 'none', `opacity:${alpha}`) }, c.g), `${fmt(edges[k])} to ${fmt(edges[k + 1])}: ${n}`); });
    return counts; }

  /* ---------- UI ---------- */
  // segmented control; returns {get, set}
  function seg(container, options, initial, onChange) {
    const box = typeof container === 'string' ? document.getElementById(container) : container;
    box.classList.add('seg'); box.setAttribute('role', 'group');
    let cur = initial; const btns = {};
    options.forEach(([val, label]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label;
      b.addEventListener('click', () => { set(val); onChange(val); }); box.appendChild(b); btns[val] = b; });
    function set(v) { cur = v; for (const k in btns) btns[k].setAttribute('aria-pressed', String(k === String(v))); }
    set(initial); return { get: () => cur, set, btns }; }
  // one-pick question; calls onPick(value)
  function choice(container, options, onPick) {
    const box = typeof container === 'string' ? document.getElementById(container) : container;
    box.classList.add('choices'); let picked = null;
    options.forEach(([val, label]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.setAttribute('aria-pressed', 'false');
      b.addEventListener('click', () => { picked = val; box.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); onPick && onPick(val); });
      box.appendChild(b); });
    return { get: () => picked }; }
  // buttons with data-reveal="id" un-hide that element
  function wireReveals() {
    document.querySelectorAll('[data-reveal]').forEach(b => b.addEventListener('click', () => {
      const t = document.getElementById(b.dataset.reveal); t.hidden = false; b.hidden = true;
      t.dispatchEvent(new Event('revealed')); })); }
  document.addEventListener('DOMContentLoaded', wireReveals);

  return { el, COL, mean, sd, sem, quantile, pearson, linreg, kde, scottBw, range, rng, sample, fmt, sorted,
    frame, bars, errbars, strip, box, violin, line, scatter, hist, txt, seg, choice };
})();
