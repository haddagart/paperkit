// Runs inside every page, so layout and checks are the same in any browser, with or without the render script.
// Rules: nothing is ever hidden or cropped (overflow is visible and reported); layout is recomputed whenever fonts, load or print change it;
// the result of the checks is written into the page (data-pk-result) so any exporter can read it, not only Playwright.
(() => {
  const MM = 96 / 25.4, d = document.body.dataset, mode = d.mode;
  const all = (q, r = document) => [...r.querySelectorAll(q)];
  const flow = document.getElementById('flow');
  const source = flow ? [...flow.children].map(b => b.outerHTML) : [];
  if (flow) flow.remove();
  const posterSecs = mode === 'poster' ? all('.col section') : [];
  let sheets = [], result = { problems: [], info: {} };

  const setSize = css => {
    let s = document.getElementById('pk-size');
    if (!s) { s = document.createElement('style'); s.id = 'pk-size'; document.head.append(s); }
    s.textContent = `@page{size:${css};margin:0}`;
    result.info.size = css;
  };

  // ---- A4 flow: whole blocks first; a block taller than a page is split at its natural joints (rows, items, lines) ----
  const node = html => { const t = document.createElement('template'); t.innerHTML = html; return t.content.firstElementChild; };
  const open = () => {
    const s = document.createElement('div'); s.className = 'sheet';
    s.innerHTML = '<div class="content"></div><div class="folio"><span class="mark"></span><span class="n"></span></div>';
    document.body.append(s); sheets.push(s); return s.firstChild;
  };
  const fits = box => box.scrollHeight <= box.clientHeight + 1;
  const shell = el => { const c = el.cloneNode(false); c.removeAttribute('id'); return c; };

  // Move trailing children of `c` (inside `top`, which sits alone in `box`) into a continuation block; null if nothing can move.
  const splitAt = (top, c, box) => {
    if (c.tagName === 'PRE') {
      const lines = c.textContent.split('\n'); if (lines.length < 2) return null;
      let keep = lines.length;
      while (keep > 1 && !fits(box)) { keep--; c.textContent = lines.slice(0, keep).join('\n'); }
      if (keep === lines.length) return null;
      const tail = shell(c); tail.textContent = lines.slice(keep).join('\n');
      return wrap(top, c, [tail]);
    }
    const kids = [...c.children];
    if (kids.length < 2) return null;
    const head = c.tagName === 'TBODY' || c.tagName === 'TABLE' ? kids.filter(k => k.tagName === 'TR' && k.querySelector('th') && !k.querySelector('td')).slice(0, 1) : [];
    const moved = [];
    while (kids.length - moved.length > 1 + head.length && !fits(box)) moved.unshift(c.removeChild(kids[kids.length - 1 - moved.length])); // take them out one by one until the rest fits
    if (!moved.length) return null;
    return wrap(top, c, [...head.map(h => h.cloneNode(true)), ...moved]);
  };
  // Rebuild the chain of wrappers from `top` down to `c` around the moved pieces.
  const wrap = (top, c, pieces) => {
    const chain = []; for (let e = c.tagName === 'PRE' ? c.parentElement : c; e && e !== top; e = e.parentElement) chain.unshift(e); // a <pre> piece is itself the moved part
    const t0 = shell(top); let cur = t0;
    for (const e of chain) { const n = shell(e); cur.append(n); cur = n; }
    pieces.forEach(p => cur.append(p));
    t0.dataset.cont = '1';
    return t0;
  };
  const splittable = top => all('pre,ul,ol,dl,tbody,table,.calc,.chart,.module,.step,.block,div', top).concat([top])
    .filter(e => !e.closest('svg,math') && (e.tagName === 'PRE' ? e.textContent.includes('\n') : e.children.length > 1))
    .map(e => [e, /^(PRE|TBODY|UL|OL|DL)$/.test(e.tagName) || e.classList.contains('chart') ? 0 : 1, e.getBoundingClientRect().height])
    .sort((a, b) => a[1] - b[1] || b[2] - a[2]).map(x => x[0]);  // real joints (rows, items, lines) before generic wrappers

  const pack = () => {
    sheets.forEach(s => s.remove()); sheets = [];
    let box = open();
    const queue = source.map(node);
    while (queue.length) {
      const b = queue.shift();
      box.append(b);
      if (fits(box)) continue;
      if (box.children.length > 1) { b.remove(); box = open(); box.append(b); if (fits(box)) continue; }
      const tails = [];
      for (let guard = 0; guard < 400 && !fits(box); guard++) {
        let tail = null;
        for (const c of splittable(b)) if ((tail = splitAt(b, c, box))) break;
        if (!tail) break;
        tails.unshift(tail);
      }
      if (!fits(box)) result.problems.push('block taller than a page: ' + (b.dataset.section || b.className));
      if (tails.length) { queue.unshift(...tails); box = open(); }   // continuations start on a fresh sheet, in order
    }
    sheets.forEach((s, i) => s.querySelector('.n').textContent = `${i + 1} / ${sheets.length}`);
    result.info.pages = sheets.length; setSize('210mm 297mm');
    if (+d.maxpages && sheets.length > +d.maxpages) result.problems.push(`${sheets.length} pages, limit ${d.maxpages}`);
  };

  const onepager = () => {
    const page = document.querySelector('.page');
    document.documentElement.style.height = document.body.style.height = 'auto';
    const px = Math.max(page.getBoundingClientRect().height, page.scrollHeight);
    const mm = Math.ceil(px / MM) + 2; // whole millimetres plus a little slack; the paper colour fills any spare
    if (mm > 297 * 3.5) result.problems.push(`page is ${(mm / 297).toFixed(1)} A4 heights; the limit is 3.5`);
    setSize(`210mm ${mm}mm`); result.info.pages = 1; result.info.height = mm + ' mm';
    if (document.documentElement.scrollWidth > document.documentElement.clientWidth + 1 && document.documentElement.scrollWidth > 210 * MM + 2) result.problems.push('content is wider than 210 mm');
  };

  // Poster: sections keep their reading order and are cut into three columns so that the tallest column is as short as possible (measured, not guessed).
  const poster = () => {
    const cols = all('.col'); if (cols.length !== 3 || !posterSecs.length) return;
    const h = posterSecs.map(s => s.getBoundingClientRect().height + 9 * MM);
    let best = null;
    for (let i = 0; i <= h.length; i++) for (let j = i; j <= h.length; j++) {
      const m = Math.max(sum(h, 0, i), sum(h, i, j), sum(h, j, h.length));
      if (!best || m < best[0]) best = [m, i, j];
    }
    posterSecs.forEach((s, k) => cols[k < best[1] ? 0 : k < best[2] ? 1 : 2].append(s));
  };
  const sum = (a, i, j) => a.slice(i, j).reduce((x, y) => x + y, 0);

  const check = () => {
    const problems = result.problems;
    if (mode === 'map') {
      all('.sheet .content').forEach((e, i) => { if (e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2) problems.push('overflow on page ' + (i + 1)); });
      for (const t of all('svg text[data-w]')) if (t.getComputedTextLength() > +t.dataset.w) problems.push('figure label too long: ' + t.textContent);
    }
    if (source.length) all('.sheet .content').forEach((e, i) => { const r = e.getBoundingClientRect(); if (all('table,pre,figure,svg,.calc,.eq', e).some(x => x.getBoundingClientRect().right > r.right + 2)) problems.push('wider than the page on page ' + (i + 1)); });
    if (mode === 'poster') {
      result.info.pages = 1;
      for (const e of all('.poster, .col, .col section, header')) if (e.scrollHeight > e.clientHeight + 3 || e.scrollWidth > e.clientWidth + 3) problems.push('overflow: ' + (e.querySelector('h2')?.textContent ?? e.className));
    }
    const min = +d.minpt || 0;
    let words = 0;
    for (const root of all('.sheet, .page, .poster')) {
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let n; (n = walk.nextNode());) {
        const e = n.parentElement, t = n.textContent.trim();
        if (!t || e.closest('style,script,math')) continue;
        const pt = parseFloat(getComputedStyle(e).fontSize) * (e.closest('svg') ? e.getScreenCTM().a : 1) * 0.75;
        if (pt < min) problems.push(`text ${pt.toFixed(1)}pt: ${t.slice(0, 30)}`);
        if (!e.closest('.folio,footer,.meta,.sources,h1,.src')) words += t.split(/\s+/).filter(w => /\p{L}/u.test(w)).length;
      }
    }
    result.info.words = words || undefined;
    if (+d.maxwords && words > +d.maxwords) problems.push(`${words} words, limit ${d.maxwords}`);
    for (const svg of all('svg')) {
      const s = svg.getBoundingClientRect(), texts = all('text', svg).map(t => [t, t.getBoundingClientRect()]);
      texts.forEach(([t, a], i) => {
        if (a.left < s.left - 1 || a.right > s.right + 1) problems.push('figure text clipped: ' + t.textContent);
        for (const [u, b] of texts.slice(i + 1)) if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.4 * Math.min(a.height, b.height)) problems.push(`figure labels overlap: ${t.textContent} / ${u.textContent}`);
      });
    }
    for (const m of all('math')) {
      const a = m.getBoundingClientRect(), b = m.parentElement.closest('div,section').getBoundingClientRect();
      if (a.height < 5 || a.right > b.right + 1) problems.push('an equation is too wide or did not render');
    }
    result.problems = [...new Set(problems)];
  };

  const layout = () => {
    result = { problems: [], info: {} };
    if (source.length) pack();
    if (mode === 'onepager') onepager();
    if (mode === 'poster') poster();
    check();
    document.body.dataset.pkResult = JSON.stringify(result);
    window.__result = result;
  };

  layout();                                            // now, with whatever fonts are ready
  document.fonts.ready.then(() => { layout(); document.body.dataset.pkReady = '1'; for (const m of result.problems) console.warn(m); });
  window.addEventListener('load', layout);
  window.addEventListener('beforeprint', layout);
})();
