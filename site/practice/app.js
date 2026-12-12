'use strict';
(function () {
  var C = window.PYQ_CATALOG || [], app = document.getElementById('app'), titleEl = document.getElementById('title'),
    right = document.getElementById('right'), back = document.getElementById('back'), papers = {}, tick = null;
  window.PYQ_PAPER = function (id, d) { papers[id] = d; };
  // topic practice sets behave like papers; they are listed under #/t, not under exams
  var T = window.PYQ_TOPICS || [];
  T.forEach(function (s) { s.topics.forEach(function (t) { t.sets.forEach(function (x) { C.push(x); }); }); });
  function label(p) { return p.topicSet ? p.subject : nice(p.exam); }

  function store(k, v) {
    try {
      if (v === undefined) return JSON.parse(localStorage.getItem('pyq:' + k) || 'null');
      if (v === null) localStorage.removeItem('pyq:' + k); else localStorage.setItem('pyq:' + k, JSON.stringify(v));
    } catch (e) { /* private mode: keep going without saving */ }
    return null;
  }
  function h(tag, at) {
    var e = document.createElement(tag), i, k;
    for (k in at || {}) {
      if (k === 'on') e.addEventListener('click', at.on);
      else if (k in e && k !== 'list') e[k] = at[k]; else e.setAttribute(k, at[k]);
    }
    for (i = 2; i < arguments.length; i++) if (arguments[i] != null && arguments[i] !== false) e.append(arguments[i]);
    return e;
  }
  function screen(title, up, nodes) {
    clearInterval(tick); tick = null; right.textContent = '';
    titleEl.textContent = title; back.hidden = !up; back.onclick = function () { location.hash = up; };
    app.replaceChildren.apply(app, nodes); window.scrollTo(0, 0);
  }
  // formulas are stored as LaTeX between \( and \); KaTeX renders them when it has loaded
  var mathPending = false;
  function renderMath() {
    mathPending = false;
    if (window.renderMathInElement) renderMathInElement(app, { delimiters: [{ left: '\\(', right: '\\)', display: false }, { left: '\\[', right: '\\]', display: true }], throwOnError: false });
  }
  new MutationObserver(function () { if (!mathPending) { mathPending = true; requestAnimationFrame(renderMath); } }).observe(app, { childList: true, subtree: true });
  window.addEventListener('load', renderMath);
  function nice(s) { return s.replace(/-/g, ' '); }
  function load(id, cb) {
    if (papers[id]) return cb(papers[id]);
    var s = document.createElement('script'); s.src = 'data/papers/' + id + '.js';
    s.onload = function () { papers[id] ? cb(papers[id]) : fail(); }; s.onerror = fail; document.body.append(s);
    function fail() { screen('Not found', '#/', [h('p', {}, 'This paper could not be loaded.')]); }
  }
  function keyTag(p) {
    if (!p.answered) return h('span', { className: 'tag warn' }, 'No answers');
    return h('span', { className: 'tag' + (p.key === 'official' ? ' ok' : '') }, p.answered < p.n ? p.answered + ' answers' : p.key === 'official' ? 'Official key' : p.key === 'mixed' ? 'Mixed answers' : p.key === 'ai' ? 'Answers by Claude' : 'Unofficial answers');
  }

  function home() {
    var by = {}, list = h('ul', { className: 'list' }), inp = h('input', { type: 'search', placeholder: 'Search exam or year', 'aria-label': 'Search exam or year' }), cont = store('last');
    C.forEach(function (p) { if (!p.topicSet) (by[p.exam] = by[p.exam] || []).push(p); });
    function paperRow(p) { return h('li', {}, h('a', { className: 'row', href: '#/p/' + p.id }, h('span', { className: 'grow' }, h('b', {}, p.topicSet ? p.title : nice(p.exam) + ' ' + p.cycle), h('span', { className: 'muted small' }, (p.topicSet ? p.subject + ' · ' + p.topic : p.title) + ' · ' + p.n + ' questions')), keyTag(p))); }
    function draw() {
      var q = inp.value.trim().toLowerCase().split(/\s+/).filter(Boolean), items = [];
      if (q.length) {
        items = C.filter(function (p) { var t = (p.exam + ' ' + p.cycle + ' ' + p.title + ' ' + (p.subject || '') + ' ' + (p.topic || '')).toLowerCase().replace(/-/g, ' '); return q.every(function (w) { return t.indexOf(w) >= 0; }); }).slice(0, 60).map(paperRow);
      } else {
        items = Object.keys(by).sort(function (a, b) { return by[a][0].rank - by[b][0].rank || a.localeCompare(b); }).map(function (e) {
          var n = by[e].reduce(function (s, p) { return s + p.n; }, 0), cyc = Array.from(new Set(by[e].map(function (p) { return p.cycle; }))).sort().join(', ');
          return h('li', {}, h('a', { className: 'row', href: '#/e/' + encodeURIComponent(e) }, h('span', { className: 'grow' }, h('b', {}, nice(e)), h('span', { className: 'muted small' }, cyc)), h('span', { className: 'muted small' }, n + ' Q')));
        });
      }
      list.replaceChildren.apply(list, items.length ? items : [h('li', { className: 'muted' }, 'Nothing matches.')]);
    }
    inp.addEventListener('input', draw); draw();
    var lastP = cont && C.find(function (p) { return p.id === cont; });
    var nPapers = C.filter(function (p) { return !p.topicSet; }).length, nTopic = T.reduce(function (s, x) { return s + x.n; }, 0);
    var byTopic = T.length ? h('ul', { className: 'list' }, h('li', {}, h('a', { className: 'row', href: '#/t' }, h('span', { className: 'grow' }, h('b', {}, 'Practise by topic'), h('span', { className: 'muted small' }, nTopic.toLocaleString() + ' questions in ' + T.length + ' subjects, sorted by topic')), h('span', { className: 'muted' }, '→')))) : '';
    inp.placeholder = 'Search exam, year or topic';
    screen('Practice', null, [inp, lastP ? h('h2', {}, 'Continue') : '', lastP ? h('ul', { className: 'list' }, paperRow(lastP)) : '', byTopic, h('h2', {}, nPapers + ' papers by exam'), list]);
  }

  function exam(e) {
    var ps = C.filter(function (p) { return p.exam === e; }), out = [], cyc = Array.from(new Set(ps.map(function (p) { return p.cycle; }))).sort().reverse();
    if (!ps.length) return home();
    cyc.forEach(function (c) {
      out.push(h('h2', {}, c));
      var ul = h('ul', { className: 'list' });
      ps.filter(function (p) { return p.cycle === c; }).forEach(function (p) {
        ul.append(h('li', {}, h('a', { className: 'row', href: '#/p/' + p.id }, h('span', { className: 'grow' }, h('b', {}, p.title), h('span', { className: 'muted small' }, p.n + ' questions')), keyTag(p))));
      });
      out.push(ul);
    });
    screen(nice(e), '#/', out);
  }

  function topics(subj) {
    if (!subj) {
      var ul = h('ul', { className: 'list' }), gen = null;
      T.forEach(function (s) {
        if (s.scope !== gen) { gen = s.scope; ul.append(h('li', {}, h('h2', {}, s.scope === 'General' ? 'General papers' : 'Specialist papers'))); }
        ul.append(h('li', {}, h('a', { className: 'row', href: '#/t/' + encodeURIComponent(s.subject) }, h('span', { className: 'grow' }, h('b', {}, s.subject), h('span', { className: 'muted small' }, s.topics.length + ' topics')), h('span', { className: 'muted small' }, s.n + ' Q'))));
      });
      return screen('Practise by topic', '#/', [ul]);
    }
    var s = T.find(function (x) { return x.subject === subj; });
    if (!s) return topics();
    var out = [];
    s.topics.forEach(function (t) {
      out.push(h('h2', {}, t.name + ' · ' + t.n));
      var ul = h('ul', { className: 'list' });
      t.sets.forEach(function (x) {
        var st = store('a:' + x.id), done = st && st.done ? h('span', { className: 'tag ok' }, 'Done') : st ? h('span', { className: 'tag' }, Object.keys(st.ans).length + '/' + x.n) : h('span', { className: 'muted small' }, x.n + ' Q');
        ul.append(h('li', {}, h('a', { className: 'row', href: '#/p/' + x.id }, h('span', { className: 'grow' }, h('b', {}, x.title)), done)));
      });
      out.push(ul);
    });
    screen(s.subject, '#/t', out);
  }

  function intro(id) {
    var p = C.find(function (x) { return x.id === id; });
    if (!p) return home();
    var st = store('a:' + id), up = p.topicSet ? '#/t/' + encodeURIComponent(p.subject) : '#/e/' + encodeURIComponent(p.exam), mins = Math.max(10, Math.round(p.n * 1.2));
    function start(mode) { store('a:' + id, { mode: mode, ans: {}, i: 0, t0: Date.now(), limit: mode === 'test' ? mins * 60 : 0, done: false }); go(); }
    function go() { store('last', id); load(id, function () { location.hash = '#/q/' + id; }); }
    var btns = h('div', { className: 'btns' });
    if (st && !st.done) btns.append(h('button', { className: 'btn pri', on: go }, 'Continue (' + Object.keys(st.ans).length + '/' + p.n + ')'));
    if (st && st.done) btns.append(h('button', { className: 'btn', on: function () { load(id, function () { location.hash = '#/r/' + id; }); } }, 'See last result'));
    btns.append(h('button', { className: 'btn' + (st && !st.done ? '' : ' pri'), on: function () { start('practice'); } }, 'Practice: answer shown at once'));
    btns.append(h('button', { className: 'btn', on: function () { start('test'); } }, 'Timed test: ' + mins + ' minutes'));
    var sub = p.topicSet ? p.subject + ' · ' + p.topic + ' · ' + p.n + ' questions from different papers' : nice(p.exam) + ' · ' + p.cycle + ' · ' + p.n + ' questions';
    screen(label(p), up, [h('div', { className: 'card' }, h('p', { className: 'score', style: 'font-size:22px' }, p.title), h('p', { className: 'muted' }, sub), p.topicSet ? '' : keyTag(p), p.note ? h('div', { className: 'note' }, p.note) : '', p.topicSet ? h('div', { className: 'note plain' }, 'Each answer shows its source: an official key or a worked solution.') : '', btns)]);
  }

  // structured layouts: match as two columns, statements as a list, assertion and reason
  var QTYPE = { match: 'Match the following', assertion_reason: 'Assertion and reason', pairs: 'Matched pairs', statements: 'Multiple statements', sequence: 'Chronology and sequence' };
  function layout(q) {
    var t = q.st, out = [];
    if (!t) return [h('div', { className: 'q' }, q.q)];
    if (QTYPE[q.y]) out.push(h('div', { className: 'qtype' }, QTYPE[q.y]));
    if (t.stem) out.push(h('div', { className: 'q' }, t.stem));
    if (t.t === 'match') {
      var tb = h('table', { className: 'mt' }), n = Math.max(t.l.length, t.r.length), i;
      tb.append(h('thead', {}, h('tr', {}, h('th', {}, t.h[0]), h('th', {}, t.h[1]))));
      var bd = h('tbody', {});
      for (i = 0; i < n; i++) {
        var L = t.l[i], R = t.r[i];
        bd.append(h('tr', {}, h('td', {}, L ? h('b', {}, L[0] + '. ') : '', L ? L[1] : ''), h('td', {}, R ? h('b', {}, R[0] + '. ') : '', R ? R[1] : '')));
      }
      tb.append(bd); out.push(h('div', { className: 'scroll' }, tb));
    } else if (t.t === 'pairs') {
      var pb = h('tbody', {});
      t.items.forEach(function (x, i) { pb.append(h('tr', {}, h('td', { className: 'n' }, String(i + 1) + '.'), h('td', {}, x[0]), h('td', {}, x[1]))); });
      out.push(h('div', { className: 'scroll' }, h('table', { className: 'mt pairs' }, pb)));
    } else if (t.t === 'list') {
      var ul = h('ul', { className: 'stl' });
      t.items.forEach(function (x) { ul.append(h('li', {}, h('b', {}, x[0] + '.'), h('span', {}, x[1]))); });
      out.push(ul);
    } else if (t.t === 'ar') {
      out.push(h('div', { className: 'ar' }, h('p', {}, h('b', {}, 'Assertion (A): '), t.a), h('p', {}, h('b', {}, 'Reason (R): '), t.r)));
    }
    if (t.ask) out.push(h('div', { className: 'q ask' }, t.ask));
    return out;
  }

  function correct(q, a) { return q.a && (q.a === 'ALL' || q.a.split(',').indexOf(a) >= 0); }
  function body(q, st, reveal, pick) {
    var out = [];
    if (q.src) out.push(h('div', { className: 'muted small' }, q.src));
    if (q.c) out.push(h('div', { className: 'ctx' }, q.c));
    if (q.g) q.g.forEach(function (g) { out.push(h('img', { className: 'qi', src: g, alt: 'Printed question ' + q.n, loading: 'lazy' })); });
    if (q.q && !(q.g && q.r)) out = out.concat(layout(q));
    if (q.r) out.push(h('div', { className: 'note' }, q.g ? 'Use the printed image; the scanned text may contain errors.' : 'Read from a scan; the text may contain errors.'));
    var mine = st.ans[q.k];
    'ABCD'.split('').forEach(function (l) {
      var t = (q.r && q.g) ? '' : (q.o && q.o[l]) || '', cls = 'opt';
      if (!t && !q.g) return;
      if (mine === l) cls += ' sel';
      if (reveal && q.a) { if (correct(q, l)) cls += ' ok'; else if (mine === l) cls += ' bad'; }
      out.push(h('button', { className: cls, disabled: !!reveal, 'aria-pressed': mine === l, on: function () { pick(l); } }, h('i', {}, l), h('span', {}, t || 'Option ' + l)));
    });
    if (reveal) {
      if (!q.a && q.t) out.push(h('div', { className: 'note ok' }, 'Answer: ' + q.t));
      else if (!q.a) out.push(h('div', { className: 'note' }, 'No answer available for this question.'));
      else if (q.a === 'ALL') out.push(h('div', { className: 'note ok' }, 'All options accepted by the key.'));
      if (q.x) out.push(h('div', { className: 'note plain' }, q.x));
      if (q.s) out.push(h('div', { className: 'muted small' }, 'Answer source: ' + q.s));
    }
    return out;
  }

  function attempt(id) {
    var p = C.find(function (x) { return x.id === id; }), st = store('a:' + id);
    if (!p) return home();
    if (!st || st.done) { location.replace('#/p/' + id); return; }
    load(id, function (d) {
      var Q = d.questions;
      function save() { store('a:' + id, st); }
      function finish() { st.done = true; st.t1 = Date.now(); save(); location.hash = '#/r/' + id; }
      function palette() {
        var g = h('div', { className: 'pal' });
        Q.forEach(function (q, i) {
          var m = st.ans[q.k], c = m ? (st.mode === 'practice' && q.a ? (correct(q, m) ? 'ok' : 'bad') : 'done') : '';
          g.append(h('button', { className: c + (i === st.i ? ' cur' : ''), on: function () { st.i = i; save(); show(); } }, String(q.n)));
        });
        screen('Questions', '#/p/' + id, [g, h('div', { className: 'btns' }, h('button', { className: 'btn', on: show }, 'Back to question'), h('button', { className: 'btn pri', on: function () { if (confirm('Finish and see the result?')) finish(); } }, 'Finish'))]);
        clock();
      }
      function clock() {
        if (!st.limit) { right.textContent = Object.keys(st.ans).length + '/' + Q.length; return; }
        function t() { var s = Math.max(0, Math.round(st.limit - (Date.now() - st.t0) / 1000)); right.textContent = Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2); if (!s) { clearInterval(tick); finish(); } }
        t(); if (!st.done) tick = setInterval(t, 1000);
      }
      function show() {
        st.i = Math.min(Math.max(st.i || 0, 0), Q.length - 1);
        var q = Q[st.i], openOnly = !q.o || !Object.keys(q.o).length, reveal = st.mode === 'practice' && st.ans[q.k];
        var nodes = [h('div', { className: 'muted small' }, 'Question ' + q.n + ' · ' + (st.i + 1) + ' of ' + Q.length)].concat(body(q, st, reveal, function (l) {
          if (st.mode === 'test' && st.ans[q.k] === l) delete st.ans[q.k]; else st.ans[q.k] = l;
          save(); show();
        }));
        if (openOnly && !q.g && !reveal && st.mode === 'practice') nodes.push(h('button', { className: 'btn', on: function () { st.ans[q.k] = '-'; save(); show(); } }, 'Show answer'));
        nodes.push(h('nav', { className: 'bar' },
          h('button', { className: 'btn', disabled: !st.i, on: function () { st.i--; save(); show(); } }, 'Previous'),
          h('button', { className: 'btn', 'aria-label': 'All questions', on: palette }, '☰'),
          st.i < Q.length - 1 ? h('button', { className: 'btn pri', on: function () { st.i++; save(); show(); } }, 'Next') : h('button', { className: 'btn pri', on: function () { if (confirm('Finish and see the result?')) finish(); } }, 'Finish')));
        screen(p.title, '#/p/' + id, nodes); clock();
      }
      show();
    });
  }

  function result(id) {
    var p = C.find(function (x) { return x.id === id; }), st = store('a:' + id);
    if (!p || !st) { location.replace('#/'); return; }
    load(id, function (d) {
      var Q = d.questions, ok = 0, bad = 0, ungraded = 0, pal = h('div', { className: 'pal' }), view = h('div', {});
      Q.forEach(function (q) {
        var m = st.ans[q.k], c = '';
        if (m && m !== '-' && q.a) { if (correct(q, m)) { ok++; c = 'ok'; } else { bad++; c = 'bad'; } } else if (m) { ungraded++; c = 'done'; }
        pal.append(h('button', { className: c, on: function () { view.replaceChildren.apply(view, [h('h2', {}, 'Question ' + q.n)].concat(body(q, st, true, function () {}))); view.scrollIntoView({ behavior: 'smooth' }); } }, String(q.n)));
      });
      var mins = Math.max(1, Math.round(((st.t1 || Date.now()) - st.t0) / 60000));
      screen('Result', '#/p/' + id, [h('div', { className: 'card' }, h('p', { className: 'score' }, ok + ' / ' + p.answered), h('p', { className: 'muted' }, bad + ' wrong · ' + (Q.length - ok - bad - ungraded) + ' not answered' + (ungraded ? ' · ' + ungraded + ' not scored' : '') + ' · ' + mins + ' min'), p.answered < Q.length ? h('p', { className: 'muted small' }, 'Only the ' + p.answered + ' questions with an answer are scored.') : '', h('a', { className: 'btn pri', href: '#/p/' + id, style: 'text-decoration:none' }, 'Try again')), h('h2', {}, 'Tap a number to review'), pal, view]);
    });
  }

  function route() {
    if (/^#\/t\/?$/.test(location.hash)) return topics();
    var m = location.hash.match(/^#\/(e|p|q|r|t)\/(.+)$/);
    if (!m) return home();
    var a = decodeURIComponent(m[2]);
    ({ e: exam, p: intro, q: attempt, r: result, t: topics })[m[1]](a);
  }
  window.addEventListener('hashchange', route); route();
})();
