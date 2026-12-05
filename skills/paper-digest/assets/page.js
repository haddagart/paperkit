// Runs inside every page, so the checks and layout work in any browser, with or without the render script.
(async () => {
  await document.fonts.ready;
  const d = document.body.dataset, mode = d.mode, problems = [], info = {};
  const all = (q, r = document) => [...r.querySelectorAll(q)];
  const size = css => { const s = document.createElement('style'); s.textContent = `@page{size:${css};margin:0}`; document.head.append(s); };
  const flow = document.getElementById('flow');
  if (flow) { // pack whole blocks into A4 sheets
    const blocks = [...flow.children], sheets = [];
    const open = () => { const s = document.createElement('div'); s.className = 'sheet'; s.innerHTML = '<div class="content"></div><div class="folio"><span class="mark"></span><span class="n"></span></div>'; document.body.append(s); sheets.push(s); return s.firstChild; };
    let box = open();
    const fits = () => box.scrollHeight <= box.clientHeight + 1;
    for (const b of blocks) {
      box.append(b);
      if (fits()) continue;
      if (box.children.length > 1) { box = open(); box.append(b); }
      if (!fits()) problems.push('block taller than a page: ' + b.dataset.section);
    }
    flow.remove();
    sheets.forEach((s, i) => s.querySelector('.n').textContent = `${i + 1} / ${sheets.length}`);
    info.pages = sheets.length; size('210mm 297mm');
    if (sheets.length > +d.maxpages) problems.push(`${sheets.length} pages, limit ${d.maxpages}`);
  }
  if (mode === 'onepager') {
    const h = Math.ceil(document.querySelector('.page').getBoundingClientRect().height) + 2;
    if (h > 1123 * 3.5) problems.push(`page is ${(h / 1123).toFixed(1)} A4 heights; the limit is 3.5`);
    size(`210mm ${h}px`); info.pages = 1; info.height = Math.round(h * 25.4 / 96) + ' mm';
  }
  if (mode === 'map') {
    info.pages = +d.pages;
    all('.sheet .content').forEach((e, i) => { if (e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2) problems.push('overflow on page ' + (i + 1)); });
    for (const t of all('svg text[data-w]')) if (t.getComputedTextLength() > +t.dataset.w) problems.push('figure label too long: ' + t.textContent);
  }
  if (mode === 'poster') {
    info.pages = 1;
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
  info.words = words || undefined;
  if (+d.maxwords && words > +d.maxwords) problems.push(`${words} words, limit ${d.maxwords}`);
  for (const svg of all('svg')) {
    const s = svg.getBoundingClientRect(), texts = all('text', svg).map(t => [t, t.getBoundingClientRect()]);
    texts.forEach(([t, a], i) => {
      if (a.left < s.left - 1 || a.right > s.right + 1) problems.push('figure text clipped: ' + t.textContent);
      for (const [u, b] of texts.slice(i + 1)) if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 3) problems.push(`figure labels overlap: ${t.textContent} / ${u.textContent}`);
    });
  }
  for (const m of all('math')) {
    const a = m.getBoundingClientRect(), b = m.parentElement.closest('div,section').getBoundingClientRect();
    if (a.height < 5 || a.right > b.right + 1) problems.push('an equation is too wide or did not render');
  }
  for (const m of problems) console.warn(m);
  window.__result = { problems, info };

})();
