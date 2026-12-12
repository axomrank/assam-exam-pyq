(function () {
'use strict';
var P = window.PYQ, D = P.dicts, PAPERS = P.papers, Q = P.q;
var PA = 0, SC = 1, SU = 2, TO = 3, ST = 4, SS = 5, TH = 6, CX = 7, FL = 8, AS = 9, QN = 10, QT = 11, OP = 12, AN = 13, KT = 14, EN = 15, YM = 16, QY = 17;
var LEVELS = [SU, TO, ST, SS], LNAMES = ['Subject', 'Topic', 'Subtopic', 'Sub-subtopic'], LDICT = ['subject', 'topic', 'subtopic', 'subsubtopic'];
var fmt = d3.format(','), f1 = d3.format('.1f');
var $ = function (id) { return document.getElementById(id); };
var COLORS = ['--c0', '--c1', '--c2', '--c3', '--c4', '--c5', '--c6', '--c7'].map(function (v) { return 'var(' + v + ')'; });
var yearOf = function (r) { return PAPERS[r[PA]][1]; }, famOf = function (r) { return PAPERS[r[PA]][3]; }, examOf = function (r) { return PAPERS[r[PA]][0]; };
var name = function (lvl, code) { return D[LDICT[lvl]][code]; };
var subjCode = function (s) { return D.subject.indexOf(s); };

// ---------- filters ----------
var S = {scope: '0', family: '', exam: '', y1: null, y2: null};
var years = Array.from(new Set(PAPERS.map(function (p) { return p[1]; }).filter(Boolean))).sort();
var Y0 = years[0], Y9 = years[years.length - 1];
function fillSelect(sel, vals) { vals.forEach(function (v) { sel.appendChild(new Option(v, v)); }); }
fillSelect($('f-family'), Array.from(new Set(PAPERS.map(function (p) { return p[3]; }))).sort());
function fillExams() {
  var sel = $('f-exam'), cur = sel.value; sel.length = 1;
  fillSelect(sel, Array.from(new Set(PAPERS.filter(function (p) { return !S.family || p[3] === S.family; }).map(function (p) { return p[0]; }))).sort());
  sel.value = Array.from(sel.options).some(function (o) { return o.value === cur; }) ? cur : '';
}
fillExams();
$('f-y1').value = Y0; $('f-y2').value = Y9;
var F = [];
function applyFilters() {
  S.scope = $('f-scope').value; S.family = $('f-family').value; fillExams(); S.exam = $('f-exam').value;
  S.y1 = +$('f-y1').value || Y0; S.y2 = +$('f-y2').value || Y9;
  F = Q.filter(function (r) {
    var p = PAPERS[r[PA]];
    if (S.scope !== '' && String(r[SC]) !== S.scope) return false;
    if (S.family && p[3] !== S.family) return false;
    if (S.exam && p[0] !== S.exam) return false;
    if (p[1] && (p[1] < S.y1 || p[1] > S.y2)) return false;
    return true;
  });
  $('f-count').textContent = fmt(F.length) + ' questions';
  ov.path = []; ex.path = []; deepState = {};
  render();
}
['f-scope', 'f-family', 'f-exam', 'f-y1', 'f-y2'].forEach(function (id) { $(id).addEventListener('change', applyFilters); });
$('f-reset').onclick = function () { $('f-scope').value = '0'; $('f-family').value = ''; $('f-exam').value = ''; $('f-y1').value = Y0; $('f-y2').value = Y9; applyFilters(); };

// ---------- metrics ----------
function base(rows) {
  var paper = new Map(), fam = new Map(), yrs = new Set(), rec = 0;
  rows.forEach(function (r) { paper.set(r[PA], (paper.get(r[PA]) || 0) + 1); var f = famOf(r); fam.set(f, (fam.get(f) || 0) + 1); var y = yearOf(r); if (y) yrs.add(y); if (y >= 2023) rec++; });
  return {paper: paper, fam: fam, years: yrs, rec: rec, n: rows.length};
}
function entropyEff(counts) { var t = 0, h = 0; counts.forEach(function (c) { t += c; }); if (!t) return 1; counts.forEach(function (c) { var p = c / t; h -= p * Math.log(p); }); return Math.exp(h); }
function metrics(rows, keyFn, conceptFn, B) {
  B = B || base(F); conceptFn = conceptFn || function (r) { return r[SS]; };
  var groups = d3.group(rows, keyFn), out = [];
  groups.forEach(function (g, key) {
    var pc = new Map(), fc = new Map(), yc = new Set(), cc = new Map(), rec = 0, cx = 0, st = 0, mt = 0, as = 0;
    g.forEach(function (r) {
      pc.set(r[PA], (pc.get(r[PA]) || 0) + 1); var f = famOf(r); fc.set(f, (fc.get(f) || 0) + 1);
      var y = yearOf(r); if (y) yc.add(y); if (y >= 2023) rec++;
      var c = conceptFn(r); cc.set(c, (cc.get(c) || 0) + 1);
      cx += r[CX]; st += r[FL] & 1; mt += (r[FL] >> 1) & 1; as += (r[FL] >> 4) & 1;
    });
    var share = 0; B.paper.forEach(function (n, p) { share += (pc.get(p) || 0) / n; });
    var famPresent = 0; fc.forEach(function (n, f) { if (n / B.fam.get(f) >= 0.01) famPresent++; });
    out.push({key: key, rows: g, questions: g.length,
      per100: 100 * share / Math.max(1, B.paper.size), papersPct: 100 * pc.size / Math.max(1, B.paper.size),
      famPct: 100 * famPresent / Math.max(1, B.fam.size), yearsN: yc.size, yearsPct: 100 * yc.size / Math.max(1, B.years.size),
      recent: B.rec ? (rec / B.rec) / (g.length / B.n) : 1, complexity: cx / g.length, concepts: entropyEff(cc),
      statementPct: 100 * st / g.length, matchPct: 100 * mt / g.length, assamPct: 100 * as / g.length});
  });
  var norm = function (k, tf) { var v = out.map(function (o) { return tf ? tf(o[k]) : o[k]; }), lo = d3.min(v), hi = d3.max(v); return function (o) { var x = tf ? tf(o[k]) : o[k]; return hi > lo ? (x - lo) / (hi - lo) : 0; }; };
  if (out.length) {
    var nP = norm('per100', Math.log1p), nR = norm('recent', function (x) { return Math.min(x, 2.5); }), nC = norm('complexity'), nE = norm('concepts', Math.log1p);
    out.forEach(function (o) {
      o.importance = Math.round(10 * 100 * (0.45 * nP(o) + 0.25 * o.papersPct / 100 + 0.15 * o.famPct / 100 + 0.10 * o.yearsPct / 100 + 0.05 * nR(o))) / 10;
      o.depth = Math.round(10 * 100 * (0.5 * nC(o) + 0.5 * nE(o))) / 10;
    });
  }
  return out.sort(function (a, b) { return b.importance - a.importance; });
}

// ---------- chart helpers ----------
var tip = $('tip');
function showTip(ev, lines) { tip.replaceChildren(); lines.forEach(function (l, i) { var d = document.createElement(i ? 'div' : 'b'); d.textContent = l; tip.appendChild(d); }); tip.hidden = false;
  var x = ev.clientX + 14, y = ev.clientY + 14; if (x + 300 > innerWidth) x = ev.clientX - 310; if (y + 120 > innerHeight) y = ev.clientY - 100; tip.style.left = Math.max(4, x) + 'px'; tip.style.top = y + 'px'; }
function hideTip() { tip.hidden = true; }
function svgIn(el, h, label) { el.replaceChildren(); var w = el.clientWidth || 600; return {svg: d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('height', h).attr('role', 'img').attr('aria-label', label), w: w}; }
function empty(el, msg) { el.replaceChildren(); var d = document.createElement('div'); d.className = 'empty'; d.textContent = msg || 'No questions match the filters.'; el.appendChild(d); }
function textWidth(svg, s) { var t = svg.append('text').text(s); var w = t.node().getComputedTextLength(); t.remove(); return w || s.length * 6; }

function scatter(el, items, label, onClick) {
  if (!items.length) return empty(el);
  var H = Math.max(340, Math.min(520, (el.clientWidth || 600) * 0.6)), o = svgIn(el, H, 'Importance against depth'), svg = o.svg, W = o.w, m = {t: 14, r: 20, b: 40, l: 44};
  var x = d3.scaleLinear().domain([0, 100]).range([m.l, W - m.r]), y = d3.scaleLinear().domain([0, 100]).range([H - m.b, m.t]);
  var r = d3.scaleSqrt().domain([0, d3.max(items, function (d) { return d.questions; })]).range([3, items.length > 40 ? 14 : 24]);
  svg.append('g').attr('class', 'axis').attr('transform', 'translate(0,' + (H - m.b) + ')').call(d3.axisBottom(x).ticks(5));
  svg.append('g').attr('class', 'axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5));
  svg.append('line').attr('x1', x(50)).attr('x2', x(50)).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--line)').attr('stroke-dasharray', '4 4');
  svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(50)).attr('y2', y(50)).style('stroke', 'var(--line)').attr('stroke-dasharray', '4 4');
  svg.append('text').attr('x', (W + m.l) / 2).attr('y', H - 6).attr('text-anchor', 'middle').text('Importance →');
  svg.append('text').attr('transform', 'rotate(-90)').attr('x', -(H - m.b + m.t) / 2).attr('y', 12).attr('text-anchor', 'middle').text('Depth →');
  svg.append('text').attr('x', W - m.r).attr('y', m.t + 10).attr('text-anchor', 'end').text('High weight, deep');
  svg.append('text').attr('x', W - m.r).attr('y', H - m.b - 6).attr('text-anchor', 'end').text('High weight, shallow');
  var showLabel = items.length <= 30 ? function () { return true; } : (function () { var top = new Set(items.slice().sort(function (a, b) { return b.questions - a.questions; }).slice(0, 18)); return function (d) { return top.has(d); }; })();
  var g = svg.append('g').selectAll('g').data(items).join('g').style('cursor', onClick ? 'pointer' : null);
  g.append('circle').attr('cx', function (d) { return x(d.importance); }).attr('cy', function (d) { return y(d.depth); }).attr('r', function (d) { return r(d.questions); })
    .style('fill', 'var(--accent)').style('fill-opacity', .45).style('stroke', 'var(--accent)')
    .on('mousemove', function (ev, d) { showTip(ev, [label(d), 'Importance ' + d.importance + ' · depth ' + d.depth, fmt(d.questions) + ' questions · ' + f1(d.per100) + ' per 100 in a paper', 'Asked in ' + f1(d.papersPct) + '% of papers, ' + d.yearsN + ' years']); })
    .on('mouseleave', hideTip).on('click', function (ev, d) { hideTip(); if (onClick) onClick(d); });
  g.filter(showLabel).append('text').attr('class', 'lbl').attr('y', function (d) { return y(d.depth) + 4; })
    .attr('x', function (d) { return x(d.importance) + (x(d.importance) > W - 140 ? -r(d.questions) - 4 : r(d.questions) + 4); })
    .attr('text-anchor', function (d) { return x(d.importance) > W - 140 ? 'end' : 'start'; }).style('pointer-events', 'none').text(function (d) { var s = label(d); return s.length > 28 ? s.slice(0, 27) + '…' : s; });
}

function hbars(el, items, opt) {
  if (!items.length) return empty(el);
  var bh = 18, gap = 6, H = items.length * (bh + gap) + 4, o = svgIn(el, H, opt.aria || 'Bar chart'), svg = o.svg, W = o.w;
  var labels = items.map(opt.label), lw = Math.min(W * 0.46, d3.max(labels, function (s) { return textWidth(svg, s); }) + 10);
  var x = d3.scaleLinear().domain([0, d3.max(items, opt.value) || 1]).range([0, Math.max(40, W - lw - (opt.right ? 110 : 56))]);
  var g = svg.selectAll('g').data(items).join('g').attr('transform', function (d, i) { return 'translate(0,' + i * (bh + gap) + ')'; }).style('cursor', opt.click ? 'pointer' : null);
  g.append('text').attr('class', 'lbl').attr('x', lw - 8).attr('y', bh * .72).attr('text-anchor', 'end').text(function (d, i) { return labels[i]; });
  g.append('rect').attr('x', lw).attr('height', bh).attr('rx', 3).attr('width', function (d) { return Math.max(1, x(opt.value(d))); })
    .style('fill', function (d) { return opt.color ? opt.color(d) : 'var(--accent)'; }).style('opacity', function (d) { return opt.dim && opt.dim(d) ? .3 : .85; });
  g.append('text').attr('x', function (d) { return lw + x(opt.value(d)) + 5; }).attr('y', bh * .72).text(function (d) { return opt.fmt(opt.value(d)) + (opt.right ? '  ' + opt.right(d) : ''); });
  g.on('mousemove', function (ev, d) { showTip(ev, opt.tip(d)); }).on('mouseleave', hideTip).on('click', function (ev, d) { hideTip(); if (opt.click) opt.click(d); });
}

function heat(el, rows, rowKey, colKey, rowOrder, colOrder, opt) {
  opt = opt || {};
  if (!rows.length || !rowOrder.length) return empty(el);
  var colTot = d3.rollup(rows, function (v) { return v.length; }, colKey), cell = d3.rollup(rows, function (v) { return v.length; }, rowKey, colKey);
  var W0 = el.clientWidth || 600, probe = svgIn(el, 10, ''), lw = Math.min(W0 * 0.42, d3.max(rowOrder, function (s) { return textWidth(probe.svg, opt.rowLabel ? opt.rowLabel(s) : String(s)); }) + 10);
  var th = opt.colRotate === false ? 22 : 96, cw = Math.max(opt.minCell || 22, (W0 - lw) / colOrder.length), ch = 20, W = Math.max(W0, lw + cw * colOrder.length), H = th + rowOrder.length * ch + 4;
  var o = svgIn(el, H, opt.aria || 'Heatmap'), svg = o.svg; svg.attr('viewBox', '0 0 ' + W + ' ' + H).style('min-width', W + 'px');
  el.style.overflowX = 'auto';
  var vals = []; rowOrder.forEach(function (r) { colOrder.forEach(function (c) { var n = (cell.get(r) || new Map()).get(c) || 0; vals.push(100 * n / (colTot.get(c) || 1)); }); });
  var mx = d3.max(vals) || 1;
  colOrder.forEach(function (c, j) { var t = svg.append('text').text(opt.colLabel ? opt.colLabel(c) : c); if (opt.colRotate === false) t.attr('x', lw + j * cw + cw / 2).attr('y', th - 6).attr('text-anchor', 'middle'); else t.attr('transform', 'translate(' + (lw + j * cw + cw / 2 + 3) + ',' + (th - 6) + ') rotate(-55)'); });
  rowOrder.forEach(function (r, i) {
    svg.append('text').attr('class', 'lbl').attr('x', lw - 6).attr('y', th + i * ch + ch * .7).attr('text-anchor', 'end').text(opt.rowLabel ? opt.rowLabel(r) : r);
    colOrder.forEach(function (c, j) {
      var n = (cell.get(r) || new Map()).get(c) || 0, pct = 100 * n / (colTot.get(c) || 1), t = pct / mx;
      svg.append('rect').attr('x', lw + j * cw + 1).attr('y', th + i * ch + 1).attr('width', cw - 2).attr('height', ch - 2).attr('rx', 2).style('fill', 'var(--accent)').style('fill-opacity', n ? 0.08 + 0.85 * t : 0.03)
        .on('mousemove', function (ev) { showTip(ev, [(opt.rowLabel ? opt.rowLabel(r) : r) + ' · ' + (opt.colLabel ? opt.colLabel(c) : c), f1(pct) + '% of ' + (opt.colWord || 'column') + ' questions', fmt(n) + ' questions']); }).on('mouseleave', hideTip);
      if (pct >= 1 && cw >= 22) svg.append('text').attr('x', lw + j * cw + cw / 2).attr('y', th + i * ch + ch * .7).attr('text-anchor', 'middle').style('pointer-events', 'none').style('fill', t > .55 ? '#fff' : 'var(--fg)').text(Math.round(pct));
    });
  });
}

function lines(el, series, opt) {
  if (!series.length) return empty(el);
  var H = 280, o = svgIn(el, H, opt.aria || 'Line chart'), svg = o.svg, W = o.w, m = {t: 10, r: 14, b: 28, l: 40};
  var xs = opt.x, x = d3.scalePoint().domain(xs).range([m.l, W - m.r]), y = d3.scaleLinear().domain([0, d3.max(series, function (s) { return d3.max(s.pts, function (p) { return p.v; }); }) || 1]).nice().range([H - m.b, m.t]);
  var step = Math.ceil(xs.length / Math.max(2, Math.floor(W / 56)));
  svg.append('g').attr('class', 'axis').attr('transform', 'translate(0,' + (H - m.b) + ')').call(d3.axisBottom(x).tickValues(xs.filter(function (d, i) { return i % step === 0; })));
  svg.append('g').attr('class', 'axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return v + '%'; }));
  series.forEach(function (s, i) {
    var c = COLORS[i % COLORS.length];
    svg.append('path').datum(s.pts).attr('fill', 'none').style('stroke', c).attr('stroke-width', 2).attr('d', d3.line().x(function (p) { return x(p.x); }).y(function (p) { return y(p.v); }));
    svg.append('g').selectAll('circle').data(s.pts).join('circle').attr('cx', function (p) { return x(p.x); }).attr('cy', function (p) { return y(p.v); }).attr('r', 3.5).style('fill', c)
      .on('mousemove', function (ev, p) { showTip(ev, [s.name + ', ' + p.x, f1(p.v) + '% of questions', p.n + ' of ' + p.t]); }).on('mouseleave', hideTip);
  });
  var lg = document.createElement('div'); lg.className = 'legend';
  series.forEach(function (s, i) { var sp = document.createElement('span'), b = document.createElement('i'); b.style.background = COLORS[i % COLORS.length]; sp.append(b, s.name); lg.appendChild(sp); });
  el.prepend(lg);
}
function shareByYear(rows, keyFn, keys, allRows) {
  var tot = d3.rollup(allRows, function (v) { return v.length; }, yearOf), xs = Array.from(tot.keys()).filter(Boolean).sort();
  var cnt = d3.rollup(rows, function (v) { return v.length; }, keyFn, yearOf);
  return {x: xs, series: keys.map(function (k) { var m = cnt.get(k) || new Map(); return {name: k, pts: xs.map(function (y) { var n = m.get(y) || 0; return {x: y, v: 100 * n / tot.get(y), n: n, t: tot.get(y)}; })}; })};
}

function stacked(el, items, parts, opt) {
  if (!items.length) return empty(el);
  var bh = 18, gap = 6, H = items.length * (bh + gap) + 30, o = svgIn(el, H, opt.aria || 'Stacked bars'), svg = o.svg, W = o.w;
  var lw = Math.min(W * 0.42, d3.max(items, function (d) { return textWidth(svg, d.label); }) + 10), x = d3.scaleLinear().domain([0, 100]).range([lw, W - 8]);
  items.forEach(function (d, i) {
    var g = svg.append('g').attr('transform', 'translate(0,' + i * (bh + gap) + ')'), acc = 0;
    g.append('text').attr('class', 'lbl').attr('x', lw - 8).attr('y', bh * .72).attr('text-anchor', 'end').text(d.label);
    parts.forEach(function (p, j) { var v = d.v[j]; g.append('rect').attr('x', x(acc)).attr('width', Math.max(0, x(acc + v) - x(acc))).attr('height', bh).style('fill', COLORS[j]).style('opacity', .85)
      .on('mousemove', function (ev) { showTip(ev, [d.label, p + ': ' + f1(v) + '%', fmt(d.n) + ' questions']); }).on('mouseleave', hideTip); acc += v; });
  });
  var lg = svg.append('g').attr('transform', 'translate(' + lw + ',' + (items.length * (bh + gap) + 12) + ')'), xo = 0;
  parts.forEach(function (p, j) { lg.append('rect').attr('x', xo).attr('y', -9).attr('width', 10).attr('height', 10).style('fill', COLORS[j]); var t = lg.append('text').attr('x', xo + 14).text(p); xo += 24 + t.node().getComputedTextLength(); });
}

function treemap(el, rows, state) {
  if (!rows.length) return empty(el);
  var W = el.clientWidth || 600, H = Math.max(320, Math.min(520, W * 0.55));
  var sub = state.subject, data;
  if (sub == null) data = {children: Array.from(d3.group(rows, function (r) { return r[SU]; }), function (e) { return {name: name(0, e[0]), code: e[0], children: Array.from(d3.rollup(e[1], function (v) { return v.length; }, function (r) { return r[TO]; }), function (t) { return {name: name(1, t[0]), value: t[1]}; })}; })};
  else data = {children: Array.from(d3.group(rows.filter(function (r) { return r[SU] === sub; }), function (r) { return r[TO]; }), function (e) { return {name: name(1, e[0]), children: Array.from(d3.rollup(e[1], function (v) { return v.length; }, function (r) { return r[ST]; }), function (t) { return {name: name(2, t[0]), value: t[1]}; })}; })};
  var root = d3.treemap().size([W, H]).paddingTop(18).paddingInner(2).round(true)(d3.hierarchy(data).sum(function (d) { return d.value || 0; }).sort(function (a, b) { return b.value - a.value; }));
  var o = svgIn(el, H, 'Treemap of the syllabus'), svg = o.svg;
  var tops = root.children || [];
  tops.forEach(function (t, i) {
    var c = COLORS[i % COLORS.length], g = svg.append('g').style('cursor', 'pointer').on('click', function () { hideTip(); state.subject = sub == null ? t.data.code : null; treemap(el, rows, state); });
    g.append('rect').attr('x', t.x0).attr('y', t.y0).attr('width', t.x1 - t.x0).attr('height', t.y1 - t.y0).style('fill', c).style('fill-opacity', .12).style('stroke', c);
    if (t.x1 - t.x0 > 40) g.append('text').attr('class', 'lbl').attr('x', t.x0 + 4).attr('y', t.y0 + 13).style('font-weight', 600).text(t.data.name + ' · ' + fmt(t.value)).each(function () { var n = this; while (n.getComputedTextLength() > t.x1 - t.x0 - 6 && n.textContent.length > 3) n.textContent = n.textContent.slice(0, -2) + '…'; });
    (t.children || []).forEach(function (l) {
      g.append('rect').attr('x', l.x0).attr('y', l.y0).attr('width', Math.max(0, l.x1 - l.x0)).attr('height', Math.max(0, l.y1 - l.y0)).style('fill', c).style('fill-opacity', .5)
        .on('mousemove', function (ev) { showTip(ev, [l.data.name, t.data.name, fmt(l.value) + ' questions (' + f1(100 * l.value / root.value) + '%)']); }).on('mouseleave', hideTip);
      if (l.x1 - l.x0 > 60 && l.y1 - l.y0 > 16) g.append('text').attr('x', l.x0 + 4).attr('y', l.y0 + 13).style('fill', 'var(--fg)').style('pointer-events', 'none').text(l.data.name).each(function () { var n = this; while (n.getComputedTextLength() > l.x1 - l.x0 - 6 && n.textContent.length > 3) n.textContent = n.textContent.slice(0, -2) + '…'; });
    });
  });
  if (sub != null) svg.append('text').attr('x', W - 4).attr('y', 12).attr('text-anchor', 'end').text('Click to go back');
}

// ---------- question list ----------
var ASL = function (s) { return {official_key: 'Official key', official: 'Official key', ai_answer: 'Answer by Claude', '': 'No answer'}[s] || s.replace(/_/g, ' '); };
function qCard(r, showAns) {
  var p = PAPERS[r[PA]], d = document.createElement('div'); d.className = 'q';
  var m = document.createElement('div'); m.className = 'meta';
  [p[0].replace(/-/g, ' ') + (p[1] ? ' ' + p[1] : ''), p[2], 'Q' + r[QN], name(0, r[SU]) + ' › ' + name(1, r[TO]) + ' › ' + name(2, r[ST])].forEach(function (t) { var s = document.createElement('span'); s.textContent = t; m.appendChild(s); });
  d.appendChild(m);
  var q = document.createElement('div'); q.textContent = r[QT]; d.appendChild(q);
  if (r[OP] && r[OP].length) {
    var ol = document.createElement('ol'); ol.type = 'A';
    r[OP].forEach(function (o, i) { var li = document.createElement('li'); li.textContent = o; if (showAns && r[AN] && r[AN].toUpperCase().indexOf('ABCD'[i]) === 0) li.className = 'ans'; ol.appendChild(li); });
    d.appendChild(ol);
  }
  if (showAns) { var a = document.createElement('div'); a.className = 'note'; a.textContent = (r[AN] ? 'Answer ' + r[AN] + ' · ' : '') + ASL(D.answer_source[r[AS]]); d.appendChild(a); }
  return d;
}
function qList(listEl, pagerEl, rows, showAns, page, rerender) {
  var per = 20, pages = Math.max(1, Math.ceil(rows.length / per)); page = Math.min(page, pages - 1);
  listEl.replaceChildren();
  if (!rows.length) return empty(listEl, 'No questions here.'), pagerEl.replaceChildren();
  rows.slice(page * per, page * per + per).forEach(function (r) { listEl.appendChild(qCard(r, showAns)); });
  pagerEl.replaceChildren();
  var prev = document.createElement('button'), next = document.createElement('button'), info = document.createElement('span');
  prev.textContent = '‹ Previous'; next.textContent = 'Next ›'; prev.disabled = page === 0; next.disabled = page >= pages - 1;
  info.textContent = 'Page ' + (page + 1) + ' of ' + pages + ' · ' + fmt(rows.length) + ' questions';
  prev.onclick = function () { rerender(page - 1); }; next.onclick = function () { rerender(page + 1); };
  pagerEl.append(prev, info, next);
}

// ---------- overview ----------
var ov = {path: [], tree: {subject: null}, trendPick: null};
function kpis(el, items) { el.replaceChildren(); items.forEach(function (k) { var d = document.createElement('div'); d.className = 'kpi'; var b = document.createElement('b'); b.textContent = k[0]; var s = document.createElement('span'); s.textContent = k[1]; d.append(b, s); el.appendChild(d); }); }
function pathRows(rows, path) { return rows.filter(function (r) { return path.every(function (c, i) { return r[LEVELS[i]] === c; }); }); }
function crumbs(el, path, onGo) {
  el.replaceChildren();
  var b = document.createElement('button'); b.textContent = 'All subjects'; b.onclick = function () { onGo(0); }; el.appendChild(b);
  path.forEach(function (c, i) { var s = document.createElement('span'); s.textContent = '›'; el.appendChild(s); var x = document.createElement('button'); x.textContent = name(i, c); x.disabled = i === path.length - 1; x.onclick = function () { onGo(i + 1); }; el.appendChild(x); });
}
function renderOverview() {
  var B = base(F), exams = new Set(F.map(examOf));
  var yr = Array.from(B.years).sort();
  kpis($('ov-kpis'), [[fmt(F.length), 'Questions'], [fmt(B.paper.size), 'Paper sets'], [fmt(exams.size), 'Exams and posts'], [yr.length ? yr[0] + '–' + yr[yr.length - 1] : '—', 'Years covered']]);
  var lvl = Math.min(ov.path.length, 3), rows = pathRows(F, ov.path);
  var items = metrics(rows, function (r) { return r[LEVELS[lvl]]; }, lvl === 3 ? function (r) { return r[KT] || r[QT].slice(0, 30); } : null, B);
  var drill = lvl < 3 ? function (d) { ov.path = ov.path.concat([d.key]); renderOverview(); } : null;
  crumbs($('ov-crumbs'), ov.path, function (n) { ov.path = ov.path.slice(0, n); renderOverview(); });
  scatter($('ov-scatter'), items.slice(0, 60), function (d) { return name(lvl, d.key); }, drill);
  hbars($('ov-bars'), items.slice().sort(function (a, b) { return b.per100 - a.per100; }).slice(0, 25), {label: function (d) { return name(lvl, d.key); }, value: function (d) { return d.per100; }, fmt: f1, click: drill,
    tip: function (d) { return [name(lvl, d.key), f1(d.per100) + ' per 100 questions in a paper', 'Asked in ' + f1(d.papersPct) + '% of papers', 'Importance ' + d.importance + ' · depth ' + d.depth]; }});
  var subs = metrics(F, function (r) { return r[SU]; }, null, B), subOrder = subs.slice().sort(function (a, b) { return b.questions - a.questions; }).map(function (d) { return d.key; }).slice(0, 18);
  var fams = Array.from(B.fam.keys()).sort();
  heat($('ov-heat'), F, function (r) { return r[SU]; }, famOf, subOrder, fams, {rowLabel: function (c) { return name(0, c); }, colWord: 'the group\'s', aria: 'Subject by exam group'});
  var top = subOrder.slice(0, 6).map(function (c) { return name(0, c); });
  if (!ov.trendPick || !ov.trendPick.every(function (s) { return subOrder.some(function (c) { return name(0, c) === s; }); })) ov.trendPick = top;
  var pick = $('ov-trend-pick'); pick.replaceChildren();
  subOrder.forEach(function (c) { var s = name(0, c), b = document.createElement('button'); b.className = 'chip' + (ov.trendPick.indexOf(s) >= 0 ? ' on' : ''); b.textContent = s;
    b.onclick = function () { var i = ov.trendPick.indexOf(s); if (i >= 0) ov.trendPick.splice(i, 1); else if (ov.trendPick.length < 8) ov.trendPick.push(s); renderOverview(); }; pick.appendChild(b); });
  var sy = shareByYear(F, function (r) { return name(0, r[SU]); }, ov.trendPick, F);
  lines($('ov-trend'), sy.series, {x: sy.x, aria: 'Subject share by year'});
  treemap($('ov-tree'), F, ov.tree);
  // question formats
  var qt = {}; F.forEach(function (r) { qt[r[QY]] = (qt[r[QY]] || 0) + 1; });
  var qitems = Object.keys(qt).map(function (k) { return {key: +k, n: qt[k], pct: 100 * qt[k] / F.length}; }).sort(function (a, b) { return b.n - a.n; });
  hbars($('ov-qtype'), qitems, {label: function (d) { return D.qtype[d.key]; }, value: function (d) { return d.pct; }, fmt: f1,
    click: function (d) { $('qs-type').value = String(d.key); $('qs-subject').value = ''; qs.page = 0; location.hash = 'questions'; },
    tip: function (d) { return [D.qtype[d.key], fmt(d.n) + ' questions', f1(d.pct) + '% of the filtered set']; }});
  var qOrder = qitems.map(function (d) { return d.key; });
  // rows are types, columns subjects, so each cell is a share of that subject's questions
  heat($('ov-qtype-heat'), F, function (r) { return D.qtype[r[QY]]; }, function (r) { return r[SU]; }, qOrder.map(function (k) { return D.qtype[k]; }), subOrder.slice(0, 12),
    {colLabel: function (c) { return name(0, c); }, colWord: 'the subject\'s', aria: 'Question type by subject'});
  var structured = ['Multiple statements', 'Match the following', 'Matched pairs', 'Assertion and reason', 'Chronology and sequence'].filter(function (t) { return D.qtype.indexOf(t) >= 0; });
  var qy = shareByYear(F, function (r) { return D.qtype[r[QY]]; }, structured, F);
  lines($('ov-qtype-trend'), qy.series, {x: qy.x, aria: 'Structured question types by year'});
}

// ---------- explore ----------
var ex = {path: [], sort: 'importance', dir: -1, page: 0};
function renderExplore() {
  var lvl = Math.min(ex.path.length, 3), rows = pathRows(F, ex.path), B = base(F);
  crumbs($('ex-crumbs'), ex.path, function (n) { ex.path = ex.path.slice(0, n); ex.page = 0; renderExplore(); });
  var items = metrics(rows, function (r) { return r[LEVELS[lvl]]; }, lvl === 3 ? function (r) { return r[KT] || r[QT].slice(0, 30); } : null, B);
  var cols = [['key', LNAMES[lvl], 0], ['questions', 'Questions', 1, fmt], ['per100', 'Per 100', 1, f1], ['papersPct', 'Papers %', 1, f1], ['yearsN', 'Years', 1, String], ['statementPct', 'Statement %', 1, f1], ['assamPct', 'Assam %', 1, f1], ['concepts', 'Concepts', 1, f1], ['importance', 'Importance', 1, String], ['depth', 'Depth', 1, String]];
  items.sort(function (a, b) { var k = ex.sort; var va = k === 'key' ? name(lvl, a.key) : a[k], vb = k === 'key' ? name(lvl, b.key) : b[k]; return (va > vb ? 1 : va < vb ? -1 : 0) * ex.dir; });
  var t = $('ex-table'); t.replaceChildren();
  var thead = t.createTHead().insertRow();
  cols.forEach(function (c) { var th = document.createElement('th'); th.textContent = c[1] + (ex.sort === c[0] ? (ex.dir < 0 ? ' ↓' : ' ↑') : ''); if (c[2]) th.className = 'n'; th.onclick = function () { if (ex.sort === c[0]) ex.dir *= -1; else { ex.sort = c[0]; ex.dir = c[0] === 'key' ? 1 : -1; } renderExplore(); }; thead.appendChild(th); });
  var tb = t.createTBody();
  items.forEach(function (d) { var tr = tb.insertRow(); if (lvl < 3) { tr.className = 'click'; tr.onclick = function () { ex.path = ex.path.concat([d.key]); ex.page = 0; renderExplore(); }; }
    cols.forEach(function (c) { var td = tr.insertCell(); if (c[0] === 'key') td.textContent = name(lvl, d.key); else { td.className = 'n'; td.textContent = c[3](d[c[0]]); if (c[0] === 'importance') { var s = document.createElement('span'); s.className = 'mini'; s.style.width = Math.round(d.importance * .45) + 'px'; td.appendChild(s); } } }); });
  if (!items.length) { var tr = tb.insertRow(), td = tr.insertCell(); td.colSpan = cols.length; td.className = 'empty'; td.textContent = 'No questions match the filters.'; }
  $('ex-qtitle').textContent = 'Questions in ' + (ex.path.length ? name(ex.path.length - 1, ex.path[ex.path.length - 1]) : 'the filtered set');
  qList($('ex-q'), $('ex-pager'), rows, true, ex.page, function (p) { ex.page = p; renderExplore(); $('ex-qtitle').scrollIntoView({block: 'start'}); });
}

// ---------- deep dives ----------
var deepState = {};
var SPECIAL = {
  History: {title: 'Which periods the questions point to', sub: 'Years written in History questions and options, grouped by century. Shows where on the timeline the examiners look.', draw: function (el, rows) {
    var ys = []; rows.forEach(function (r) { if (r[YM]) r[YM].split('; ').forEach(function (y) { ys.push(+y); }); });
    if (!ys.length) return empty(el, 'No years are written in these questions.');
    var c = d3.rollup(ys, function (v) { return v.length; }, function (y) { return Math.floor(y / 100) * 100; });
    var items = Array.from(c, function (e) { return {key: e[0], n: e[1]}; }).sort(function (a, b) { return a.key - b.key; });
    hbars(el, items, {label: function (d) { return d.key + 's'; }, value: function (d) { return d.n; }, fmt: fmt, tip: function (d) { return [d.key + '–' + (d.key + 99), d.n + ' year mentions']; }, aria: 'Year mentions by century'});
  }},
  Polity: {title: 'Articles, amendments and schedules asked', sub: 'Named constitutional provisions found in the questions and options.', draw: function (el, rows) {
    var c = new Map(); rows.forEach(function (r) { if (r[EN]) r[EN].split('; ').forEach(function (e) { c.set(e, (c.get(e) || 0) + 1); }); });
    var items = Array.from(c, function (e) { return {key: e[0], n: e[1]}; }).sort(function (a, b) { return b.n - a.n; }).slice(0, 30);
    if (!items.length) return empty(el, 'No named provisions in these questions.');
    hbars(el, items, {label: function (d) { return d.key; }, value: function (d) { return d.n; }, fmt: fmt, tip: function (d) { return [d.key, d.n + ' questions']; }, aria: 'Constitutional provisions',
      color: function (d) { return /Amendment/.test(d.key) ? 'var(--c1)' : /Schedule/.test(d.key) ? 'var(--c2)' : 'var(--accent)'; },
      click: function (d) { var st = deepState.Polity; st.term = d.key; st.theme = null; st.page = 0; renderDeep('Polity'); }});
  }},
  Geography: {title: 'Assam, North-East, India and world over time', sub: 'Share of Geography questions in each year by scale of the place asked about.', draw: function (el, rows) {
    var scale = function (r) { var t = D.theme[r[TH]]; if (/Assam/.test(t)) return 'Assam'; if (/North-East/.test(t)) return 'North-East'; if (/Indian/.test(t)) return 'India'; if (/World/.test(t)) return 'World'; if (/Earth|Landforms/.test(t)) return 'Physical'; return 'Unmatched'; };
    var sy = shareByYear(rows, scale, ['Assam', 'North-East', 'India', 'World', 'Physical'], rows);
    lines(el, sy.series, {x: sy.x, aria: 'Geography scale by year'});
  }}
};
function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function card(title, sub) { var c = el('div', 'card'); c.appendChild(el('h3', null, title)); if (sub) c.appendChild(el('p', 'sub', sub)); var ch = el('div', 'chart'); c.appendChild(ch); return {card: c, chart: ch}; }
function renderDeep(subject) {
  var root = document.querySelector('.deep[data-subject="' + subject + '"]'), sc = subjCode(subject);
  var st = deepState[subject] = deepState[subject] || {theme: null, term: null, page: 0, ans: false};
  var B = base(F), rows = F.filter(function (r) { return r[SU] === sc; });
  root.replaceChildren();
  var head = el('div'); head.appendChild(el('h2', null, subject + ' deep dive'));
  root.appendChild(head);
  if (!rows.length) { root.appendChild(el('div', 'empty', S.scope === '1' ? 'Specialist papers have no ' + subject + ' questions. Set Scope to General studies.' : 'No ' + subject + ' questions match the filters.')); return; }
  var themes = metrics(rows, function (r) { return r[TH]; }, function (r) { return (r[KT] || '').split('; ')[0] || r[ST]; }, B);
  var real = themes.filter(function (t) { return !/^Unmatched/.test(D.theme[t.key]); });
  var subjM = metrics(F, function (r) { return r[SU]; }, null, B).find(function (m) { return m.key === sc; }) || {per100: 0, papersPct: 0};
  var st1 = d3.mean(rows, function (r) { return r[FL] & 1; }) * 100, as1 = d3.mean(rows, function (r) { return (r[FL] >> 4) & 1; }) * 100;
  var top3 = real.slice(0, 3).map(function (t) { return D.theme[t.key]; });
  var deep1 = real.filter(function (t) { return t.questions >= 15; }).sort(function (a, b) { return b.depth - a.depth; })[0];
  var lead = el('p', 'lead');
  lead.textContent = subject + ' makes up ' + f1(subjM.per100) + ' of every 100 questions in a paper and appears in ' + f1(subjM.papersPct) + '% of papers. The heaviest themes are ' + top3.join(', ') + '. ' +
    f1(as1) + '% of its questions are about Assam' + (deep1 ? ', and ' + D.theme[deep1.key] + ' is the deepest well-asked theme' : '') + '. ' + f1(st1) + '% use the statement format.';
  head.appendChild(lead);
  var k = el('div', 'kpis'); root.appendChild(k);
  kpis(k, [[fmt(rows.length), 'Questions'], [f1(subjM.per100), 'Per 100 in a paper'], [f1(subjM.papersPct) + '%', 'Papers asking it'], [f1(as1) + '%', 'About Assam'], [f1(st1) + '%', 'Statement format'], [String(real.length), 'Themes']]);

  var groupOf = new Map(); rows.forEach(function (r) { groupOf.set(r[TH], D.theme[r[TH]]); });
  var groups = Array.from(new Set(rows.map(function (r) { return r[TO]; }))).map(function (c) { return name(1, c); });
  var topicColor = new Map(); groups.sort().forEach(function (g, i) { topicColor.set(g, COLORS[i % COLORS.length]); });
  var topicOfTheme = new Map(); rows.forEach(function (r) { var t = topicOfTheme.get(r[TH]) || new Map(); t.set(r[TO], (t.get(r[TO]) || 0) + 1); topicOfTheme.set(r[TH], t); });
  var mainTopic = function (th) { var m = topicOfTheme.get(th), best = null, bn = -1; m.forEach(function (n, k) { if (n > bn) { bn = n; best = k; } }); return name(1, best); };

  var g1 = el('div', 'grid2'); root.appendChild(g1);
  var c1 = card('Themes ranked by importance', 'Colour is the topic most of the theme\'s questions fall under. The number after the bar is depth. Click a theme to see its key terms and questions.');
  g1.appendChild(c1.card);
  var lg = el('div', 'legend'); groups.forEach(function (g) { var s = el('span'), b = el('i'); b.style.background = topicColor.get(g); s.append(b, g); lg.appendChild(s); }); c1.card.insertBefore(lg, c1.chart);
  hbars(c1.chart, real.concat(themes.filter(function (t) { return /^Unmatched/.test(D.theme[t.key]); })), {label: function (d) { return D.theme[d.key]; }, value: function (d) { return d.importance; }, fmt: String, right: function (d) { return 'depth ' + d.depth; },
    color: function (d) { return /^Unmatched/.test(D.theme[d.key]) ? 'var(--c7)' : topicColor.get(mainTopic(d.key)); }, dim: function (d) { return st.theme != null && st.theme !== d.key; },
    tip: function (d) { return [D.theme[d.key], fmt(d.questions) + ' questions · ' + f1(d.per100) + ' per 100 in a paper', 'Asked in ' + f1(d.papersPct) + '% of papers, ' + d.yearsN + ' years', 'Importance ' + d.importance + ' · depth ' + d.depth, 'Statement format ' + f1(d.statementPct) + '%']; },
    click: function (d) { st.theme = st.theme === d.key ? null : d.key; st.term = null; st.page = 0; renderDeep(subject); }, aria: subject + ' themes'});
  var c2 = card('Importance and depth of themes', 'Bubble size is questions. Click a bubble to select the theme.');
  g1.appendChild(c2.card);
  scatter(c2.chart, real, function (d) { return D.theme[d.key]; }, function (d) { st.theme = d.key; st.term = null; st.page = 0; renderDeep(subject); });

  var themeOrder = real.map(function (t) { return t.key; });
  var c3 = card('Themes by year', 'Percent of each year\'s ' + subject + ' questions. Shows which themes are steady and which come and go.');
  root.appendChild(c3.card);
  var yrs = Array.from(new Set(rows.map(yearOf).filter(Boolean))).sort();
  heat(c3.chart, rows, function (r) { return r[TH]; }, yearOf, themeOrder, yrs, {rowLabel: function (c) { return D.theme[c]; }, colRotate: false, colWord: 'that year\'s ' + subject, minCell: 30, aria: 'Themes by year'});
  var c4 = card('Themes by exam group', 'Percent of each group\'s ' + subject + ' questions.');
  root.appendChild(c4.card);
  heat(c4.chart, rows, function (r) { return r[TH]; }, famOf, themeOrder, Array.from(new Set(rows.map(famOf))).sort(), {rowLabel: function (c) { return D.theme[c]; }, colWord: 'the group\'s ' + subject, aria: 'Themes by exam group'});

  var g2 = el('div', 'grid2'); root.appendChild(g2);
  var c5 = card('How the questions are built', 'Share of each topic\'s questions by format.');
  g2.appendChild(c5.card);
  var byTopic = Array.from(d3.group(rows, function (r) { return r[TO]; }), function (e) { var g = e[1], n = g.length, s = 0, m = 0, ng = 0; g.forEach(function (r) { var f = r[FL]; if (f & 2) m++; else if (f & 1) s++; else if (f & 4) ng++; }); return {label: name(1, e[0]), n: n, v: [100 * s / n, 100 * m / n, 100 * ng / n, 100 * (n - s - m - ng) / n]}; }).sort(function (a, b) { return b.n - a.n; });
  stacked(c5.chart, byTopic, ['Statement', 'Match the list', 'Negative (NOT, except)', 'Direct'], {aria: 'Question formats by topic'});
  var sp = SPECIAL[subject], c6 = card(sp.title, sp.sub); g2.appendChild(c6.card); sp.draw(c6.chart, rows);

  var trows = st.theme != null ? rows.filter(function (r) { return r[TH] === st.theme; }) : rows;
  var terms = new Map(); trows.forEach(function (r) { if (r[KT]) r[KT].split('; ').forEach(function (t) { terms.set(t, (terms.get(t) || 0) + 1); }); });
  var titems = Array.from(terms, function (e) { return {key: e[0], n: e[1]}; }).sort(function (a, b) { return b.n - a.n; }).slice(0, 30);
  var c7 = card('Most asked names and terms' + (st.theme != null ? ' in ' + D.theme[st.theme] : ''), 'Kings, battles, rivers, parks, bodies and other named terms, by number of questions. Click one to list its questions.');
  root.appendChild(c7.card);
  hbars(c7.chart, titems, {label: function (d) { return d.key.replace(/\b\w/g, function (c) { return c.toUpperCase(); }); }, value: function (d) { return d.n; }, fmt: fmt, dim: function (d) { return st.term && st.term !== d.key; },
    tip: function (d) { return [d.key, d.n + ' questions']; }, click: function (d) { st.term = st.term === d.key ? null : d.key; st.page = 0; renderDeep(subject); }, aria: 'Key terms'});

  // repeated
  var rk = new Map(); rows.forEach(function (r) { var k = r[QT].toLowerCase().replace(/[^a-z ]/g, '').split(/\s+/).filter(Boolean).slice(0, 9).join(' '); if (k.length < 26) return; var e = rk.get(k) || {rows: [], papers: new Set()}; e.rows.push(r); e.papers.add(r[PA]); rk.set(k, e); });
  var reps = Array.from(rk.values()).filter(function (e) { return e.papers.size >= 2; }).sort(function (a, b) { return b.papers.size - a.papers.size; }).slice(0, 15);
  var c8 = el('div', 'card'); c8.appendChild(el('h3', null, 'Asked again in later papers')); c8.appendChild(el('p', 'sub', reps.length ? 'The same question in at least two papers: the surest facts to revise.' : 'No question repeats across papers under these filters.'));
  if (reps.length) { var tw = el('div', 'tw'), t = el('table'); tw.appendChild(t); c8.appendChild(tw);
    var h = t.createTHead().insertRow(); ['Question', 'Papers', 'Exams and years'].forEach(function (x, i) { var th = el('th', i === 1 ? 'n' : null, x); h.appendChild(th); });
    var tb = t.createTBody(); reps.forEach(function (e) { var tr = tb.insertRow(); tr.insertCell().textContent = e.rows[0][QT]; var c = tr.insertCell(); c.className = 'n'; c.textContent = e.papers.size;
      tr.insertCell().textContent = Array.from(new Set(e.rows.map(function (r) { var p = PAPERS[r[PA]]; return p[0].replace(/-/g, ' ') + ' ' + (p[1] || ''); }))).join(', '); }); }
  root.appendChild(c8);

  var qrows = trows.filter(function (r) { if (!st.term) return true; return (r[KT] && r[KT].split('; ').indexOf(st.term) >= 0) || (r[EN] && r[EN].split('; ').indexOf(st.term) >= 0); });
  var c9 = el('div', 'card'); root.appendChild(c9);
  var hdr = el('div', 'row'); c9.appendChild(hdr);
  hdr.appendChild(el('h3', null, 'Questions' + (st.theme != null ? ' · ' + D.theme[st.theme] : '') + (st.term ? ' · ' + st.term : '')));
  if (st.theme != null || st.term) { var clr = el('button', null, 'Clear selection'); clr.onclick = function () { st.theme = null; st.term = null; st.page = 0; renderDeep(subject); }; hdr.appendChild(clr); }
  var lab = el('label', 'note'), cb = el('input'); cb.type = 'checkbox'; cb.checked = st.ans; cb.onchange = function () { st.ans = cb.checked; draw(st.page); }; lab.append(cb, ' Show answers'); hdr.appendChild(lab);
  var ql = el('div', 'qlist'), pg = el('div', 'pager'); c9.append(ql, pg);
  var sorted = qrows.slice().sort(function (a, b) { return (yearOf(b) || 0) - (yearOf(a) || 0); });
  function draw(p) { st.page = p; qList(ql, pg, sorted, st.ans, p, function (np) { draw(np); c9.scrollIntoView({block: 'start'}); }); }
  draw(st.page);
}

// ---------- questions ----------
var qs = {page: 0};
fillSelect($('qs-subject'), D.subject.slice().sort());
D.qtype.forEach(function (t, i) { $('qs-type').appendChild(new Option(t, String(i))); });
function renderQuestions() {
  var t = $('qs-text').value.trim().toLowerCase(), s = $('qs-subject').value, ty = $('qs-type').value === '' ? -1 : +$('qs-type').value, as = $('qs-assam').checked, sc = s ? subjCode(s) : -1;
  var rows = F.filter(function (r) {
    if (sc >= 0 && r[SU] !== sc) return false;
    if (ty >= 0 && r[QY] !== ty) return false;
    if (as && !(r[FL] & 16)) return false;
    if (t && (r[QT] + ' ' + (r[OP] || []).join(' ')).toLowerCase().indexOf(t) < 0) return false;
    return true;
  });
  qList($('qs-list'), $('qs-pager'), rows, $('qs-ans').checked, qs.page, function (p) { qs.page = p; renderQuestions(); window.scrollTo(0, 0); });
}
var qtimer; $('qs-text').addEventListener('input', function () { clearTimeout(qtimer); qtimer = setTimeout(function () { qs.page = 0; renderQuestions(); }, 200); });
['qs-subject', 'qs-type', 'qs-ans', 'qs-assam'].forEach(function (id) { $(id).addEventListener('change', function () { qs.page = 0; renderQuestions(); }); });

// ---------- routing ----------
var VIEWS = ['overview', 'explore', 'history', 'geography', 'polity', 'questions', 'method'];
function current() { var h = location.hash.slice(1); return VIEWS.indexOf(h) >= 0 ? h : 'overview'; }
function render() {
  var v = current();
  VIEWS.forEach(function (x) { $('v-' + x).hidden = x !== v; });
  document.querySelectorAll('#nav a').forEach(function (a) { a.classList.toggle('on', a.getAttribute('href') === '#' + v); });
  if (v === 'overview') renderOverview();
  else if (v === 'explore') renderExplore();
  else if (v === 'history' || v === 'geography' || v === 'polity') renderDeep(v[0].toUpperCase() + v.slice(1));
  else if (v === 'questions') renderQuestions();
}
window.addEventListener('hashchange', function () { render(); window.scrollTo(0, 0); });
var rt; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(render, 200); });
applyFilters();
})();
