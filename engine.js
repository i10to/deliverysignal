/* ---------- 1. Calendar: everything is counted in working days (Mon-Fri). Day 0 is Mon 4 Jan 2027. ---------- */
const DAY0 = Date.UTC(2027, 0, 4);
const dateOf = n => new Date(DAY0 + (Math.floor(n / 5) * 7 + ((n % 5) + 5) % 5) * 864e5);
const D = (day, month = 1) => {                       // D(22) = 22 Jan 2027, D(2, 2) = 2 Feb 2027
  const c = Math.round((Date.UTC(2027, month - 1, day) - DAY0) / 864e5);
  return Math.floor(c / 7) * 5 + Math.min(c % 7, 4);
};
const fmt = n => { const p = dateOf(n).toUTCString().split(' '); return p[0].slice(0, 3) + ' ' + +p[1] + ' ' + p[2]; };
const days = n => n + (Math.abs(n) === 1 ? ' day' : ' days');

/* ---------- 2. Sample studio (invented) ---------- */
const PEOPLE = {
  sari:  { name: 'Sari',  role: 'Copywriter',         skills: ['copy'] },
  dimas: { name: 'Dimas', role: 'Packaging designer', skills: ['layout', 'brand'] },
  rani:  { name: 'Rani',  role: 'Brand designer',     skills: ['brand', 'layout', 'ui'] },
  putri: { name: 'Putri', role: 'UI/UX designer',     skills: ['ui', 'copy'] },
  andre: { name: 'Andre', role: '3D and motion artist', skills: ['3d'] },
  bayu:  { name: 'Bayu',  role: 'Web developer',      skills: ['web'] },
  cks: { name: 'Kopi Senja', role: 'Client', client: 1, skills: [] },
  clb: { name: 'Lumbung',    role: 'Client', client: 1, skills: [] },
  car: { name: 'Arunika',    role: 'Client', client: 1, skills: [] },
  cna: { name: 'Nara',       role: 'Client', client: 1, skills: [] }
};
const sample = () => ({
  today: D(12), log: [], plans: [], next: 1,
  projects: {
    ks: { name: 'Kopi Senja', kind: 'Coffee packaging',        date: D(22) },
    lb: { name: 'Lumbung',    kind: 'Grocery brand identity',  date: D(28) },
    ar: { name: 'Arunika',    kind: 'Hotel website',           date: D(1, 2) },
    na: { name: 'Nara',       kind: 'Skincare campaign site',  date: D(5, 2) }
  },
  // days = working days of work left, due = the date the owner promised, upd = last time the PM heard from them
  tasks: [
    ['ks1', 'ks', 'Design direction approval', 'cks', '',      0, D(8),  [],             'done', D(8)],
    ['ks2', 'ks', 'Label copy',                'sari', 'copy', 1, D(11), ['ks1'],        'open', D(8)],
    ['ks3', 'ks', 'Label layout, 3 flavours',  'dimas', 'layout', 3, D(14), ['ks2'],     'open', D(11)],
    ['ks4', 'ks', '3D pouch mockups',          'andre', '3d',  2, D(18), ['ks3'],        'open', D(11)],
    ['ks5', 'ks', 'Client sign-off',           'cks', '',      2, D(20), ['ks4'],        'open', D(8)],
    ['ks6', 'ks', 'Print-ready files',         'dimas', 'layout', 1, D(21), ['ks5'],     'open', D(11)],
    ['lb1', 'lb', 'Logo routes',               'rani', 'brand', 0, D(7), [],             'done', D(7)],
    ['lb2', 'lb', 'Logo feedback',             'clb', '',      1, D(12), ['lb1'],        'open', D(7)],
    ['lb3', 'lb', 'Final logo and colours',    'rani', 'brand', 3, D(15), ['lb2'],       'open', D(11)],
    ['lb4', 'lb', 'Tagline and voice guide',   'sari', 'copy', 2, D(19), ['lb1'],        'open', D(8)],
    ['lb5', 'lb', 'Brand guidelines',          'rani', 'brand', 3, D(22), ['lb3', 'lb4'], 'open', D(11)],
    ['lb6', 'lb', 'Client sign-off',           'clb', '',      2, D(26), ['lb5'],        'open', D(7)],
    ['lb7', 'lb', 'Final asset pack',          'rani', 'brand', 1, D(27), ['lb6'],       'open', D(11)],
    ['ar1', 'ar', 'Sitemap',                   'putri', 'ui',  0, D(8),  [],             'done', D(8)],
    ['ar2', 'ar', 'Homepage and room pages',   'putri', 'ui',  2, D(13), ['ar1'],        'open', D(11)],
    ['ar3', 'ar', 'Website copy',              'sari', 'copy', 3, D(15), ['ar1'],        'open', D(8)],
    ['ar4', 'ar', 'Front-end build',           'bayu', 'web',  5, D(22), ['ar2', 'ar3'], 'open', D(11)],
    ['ar5', 'ar', 'Client review',             'car', '',      2, D(26), ['ar4'],        'open', D(8)],
    ['ar6', 'ar', 'Fixes and launch',          'bayu', 'web',  2, D(29), ['ar5'],        'open', D(11)],
    ['na1', 'na', 'Product photos',            'cna', '',      0, D(12), [],             'sent', D(12)],
    ['na2', 'na', 'Product animation',         'andre', '3d',  4, D(21), ['na1'],        'open', D(11)],
    ['na3', 'na', 'Campaign page design',      'putri', 'ui',  3, D(20), ['na1'],        'open', D(11)],
    ['na4', 'na', 'Campaign copy',             'sari', 'copy', 2, D(22), ['na1'],        'open', D(8)],
    ['na5', 'na', 'Page build',                'bayu', 'web',  3, D(28), ['na2', 'na3', 'na4'], 'open', D(11)],
    ['na6', 'na', 'Client sign-off',           'cna', '',      1, D(1, 2), ['na5'],      'open', D(12)],
    ['na7', 'na', 'Launch',                    'bayu', 'web',  1, D(3, 2), ['na6'],      'open', D(11)]
  ].map(([id, p, name, who, skill, days, due, deps, st, upd]) => ({ id, p, name, who, skill, days, due, deps, st, upd }))
});

/* ---------- 3. Forecast: when will each handover really land? ----------
   Work is placed in order of promised date. A handover can start once everything it needs has arrived,
   and it uses the first free working days of its owner. So one late item delays its own project
   AND every other project that is waiting for the same person.
   `what` holds a "what if": extra days, a different owner, a project to put first, or an early part-handover. */
function forecast(S, what = {}) {
  const { extra = {}, who = {}, partial = {}, addDays = {} } = what, first = what.first || S.first;
  const out = {}, busy = {}, left = S.tasks.filter(t => t.st !== 'done');
  S.tasks.filter(t => t.st === 'done').forEach(t => out[t.id] = { s: t.due, e: Math.min(t.due, S.today - 1), done: 1 });
  const rank = t => (first === t.p ? -1000 : 0) + t.due;
  while (left.length) {
    const ready = left.filter(t => t.deps.every(d => out[d])).sort((a, b) => rank(a) - rank(b));
    if (!ready.length) break;                                  // a loop in the links: stop instead of hanging
    const t = ready[0], own = who[t.id] || t.who;
    left.splice(left.indexOf(t), 1);
    let need = t.days + (extra[t.id] || 0) + (addDays[t.id] || 0);
    if (t.st === 'sent' && !extra[t.id]) { out[t.id] = { s: S.today, e: S.today }; continue; }  // today = checking it
    need = Math.max(1, need);
    let d = S.today, floor = 0;
    for (const id of t.deps) {
      const p = out[id];
      const src = get(S, id);
      if (src.half && !p.done) floor = Math.max(floor, p.e + 1);          // first half already received: start now
      else if ((partial[id] || src.partial) && !p.done) { d = Math.max(d, p.s + Math.ceil((p.e - p.s + 1) / 2)); floor = Math.max(floor, p.e + 1); }
      else d = Math.max(d, p.e + 1);
    }
    const cal = PEOPLE[own].client ? {} : (busy[own] = busy[own] || {});
    let s = null, e = d;
    for (; need > 0; d++) if (!cal[d]) { cal[d] = 1; if (s === null) s = d; e = d; need--; }
    out[t.id] = { s, e: Math.max(e, floor) };
  }
  return out;
}
/* Spare days = client date minus the day the last handover lands. Below 0 the client date is missed. */
function spare(S, f = forecast(S), dates = {}) {
  const r = {};
  for (const p in S.projects) {
    const ends = S.tasks.filter(t => t.p === p && f[t.id]).map(t => f[t.id].e);
    r[p] = (dates[p] ?? S.projects[p].date) - Math.max(...ends);
  }
  return r;
}
const get = (S, id) => S.tasks.find(t => t.id === id);
const after = (S, id) => S.tasks.filter(t => t.deps.includes(id) && t.st !== 'done');
const chain = (S, id, seen = new Set()) => { after(S, id).forEach(t => { if (!seen.has(t.id)) { seen.add(t.id); chain(S, t.id, seen); } }); return [...seen]; };
const canStart = (S, t) => t.deps.every(d => { const x = get(S, d); return x.st === 'done' || x.half; });

/* How many more days can this one handover slip before a client date breaks? Found by trying 1, 2, 3... */
function room(S, id) {
  const base = spare(S);
  for (let n = 1; n <= 12; n++) {
    const now = spare(S, forecast(S, { extra: { [id]: n } }));
    if (Object.keys(now).some(p => now[p] < 0 && now[p] < base[p])) return n - 1;
  }
  return 12;
}

/* ---------- 4. Who to follow up with today ----------
   Only people who can act now are listed. If someone is blocked, the person blocking them is listed instead. */
function followUps(S) {
  const f = forecast(S), list = [];
  for (const t of S.tasks) {
    if (t.st === 'done' || !canStart(S, t)) continue;
    const late = S.today - t.due, quiet = S.today - t.upd, wait = after(S, t.id);
    let why = null, ask = t.who;
    if (t.st === 'sent') { why = 'Sent, but nobody has confirmed it is usable'; ask = wait[0] ? wait[0].who : t.who; }
    else if (t.partial && !t.half && t.halfDue <= S.today) why = `First half promised for ${fmt(t.halfDue)}`;
    else if (late > 0) why = `Promised ${fmt(t.due)}, now ${days(late)} late`;
    else if (late === 0) why = 'Promised for today';
    else if (f[t.id].e > t.due) why = `Promised ${fmt(t.due)}, but the forecast says ${fmt(f[t.id].e)}`;
    else if (t.due - S.today <= 3 && quiet >= 2) why = `Due ${fmt(t.due)}, no update for ${days(quiet)}`;
    if (why) list.push({ t, why, ask, wait, room: room(S, t.id) });
  }
  return list.sort((a, b) => a.room - b.room || a.t.due - b.t.due);
}

/* ---------- 5. What can still be done? ----------
   Every move is run through the same forecast, so its cost to other projects shows too.
   If no single move protects every client date, pairs of moves are tried. */
function options(S, id, slip = 0) {
  const p = get(S, id).p, plain = forecast(S), hit = slip ? { [id]: slip } : {};
  const f0 = forecast(S, { extra: hit }), base = spare(S, f0), moves = [];
  const missed = sp => Object.values(sp).reduce((a, v) => a + Math.min(v, 0), 0);
  const line = [id, ...chain(S, id)];
  const touched = S.tasks.filter(x => x.st === 'open' && (line.includes(x.id) || f0[x.id].e !== plain[x.id].e));
  const P = x => S.projects[x.p].name;
  for (const x of touched) {
    if (x.skill) for (const q in PEOPLE) if (q !== x.who && PEOPLE[q].skills.includes(x.skill))
      moves.push({ kind: 'swap', x: x.id, who: { [x.id]: q }, addDays: { [x.id]: 1 },
        title: `Give ${P(x)} "${x.name}" to ${PEOPLE[q].name}`,
        note: `${PEOPLE[q].name} has the skill for it. One extra day is added for the briefing.` });
    const n = after(S, x.id)[0];
    if (n && x.days + (hit[x.id] || 0) >= 2) moves.push({ kind: 'part', x: x.id, partial: { [x.id]: 1 },
      title: `Hand over the first half of ${P(x)} "${x.name}" early`,
      note: `${PEOPLE[n.who].name} starts "${n.name}" on the finished half and completes it once the rest arrives.` });
  }
  moves.push({ kind: 'first', first: p, title: `Put ${S.projects[p].name} first for everyone`,
    note: 'Shared people finish this project before their other work.' });
  const run = (...m) => {
    const what = { extra: { ...hit }, who: {}, addDays: {}, partial: {}, first: null };
    for (const o of m) { Object.assign(what.who, o.who); Object.assign(what.addDays, o.addDays); Object.assign(what.partial, o.partial); what.first = o.first || what.first; }
    if (what.who[id]) delete what.extra[id];                 // the slip belongs to the old owner, not the new one
    const sp = spare(S, forecast(S, what));
    return { kind: m.length > 1 ? 'pair' : m[0].kind, title: m.map(o => o.title).join(', and ').replace(/, and (Give|Hand|Put)/, (a, w) => ', and ' + w.toLowerCase()),
      note: m.map(o => o.note).join(' '), what, spare: sp, total: missed(sp), gain: sp[p] - base[p], hurt: Object.keys(sp).filter(k => sp[k] < base[k]) };
  };
  const sort = l => l.sort((a, b) => b.total - a.total || b.gain - a.gain || a.hurt.length - b.hurt.length);
  const ok = o => o.total > missed(base) || (o.total === missed(base) && o.gain > 0);
  const one = sort(moves.map(m => run(m)).filter(ok)), out = [];
  if (missed(base) < 0 && !(one[0] && one[0].total === 0)) {
    const two = [];
    moves.forEach((a, i) => moves.slice(i + 1).forEach(b => { if (a.x !== b.x || a.kind !== b.kind) two.push(run(a, b)); }));
    const top = sort(two.filter(ok))[0];
    if (top && (!one[0] || top.total > one[0].total)) out.push(top);
  }
  for (const k of ['swap', 'part', 'first']) { const b = one.find(o => o.kind === k); if (b) out.push(b); }
  for (const q in base) if (base[q] < 0 || (q === p && base[q] < 1)) {
    const date = S.projects[q].date - Math.min(base[q], 0) + 1, sp = { ...base, [q]: 1 };
    out.push({ kind: 'date', q, dates: { [q]: date }, what: { extra: hit }, spare: sp, total: missed(sp), gain: q === p ? 1 - base[p] : 0, hurt: [],
      title: `Agree a new ${S.projects[q].name} date: ${fmt(date)}`, note: 'Forecast finish plus one spare day. Ask the client now, while they can still plan around it.' });
  }
  const last = o => o.kind === 'date' ? 1 : 0;               // moving the client date is always the last resort
  return { base, list: out.sort((a, b) => last(a) - last(b) || b.total - a.total || a.hurt.length - b.hurt.length || b.gain - a.gain) };
}

/* ---------- 6. Turning a choice into a plan people agree to ---------- */
function makePlan(S, id, slip, o) {
  const f = forecast(S, o.what), changes = [];
  const moved = new Set([id, ...Object.keys(o.what.who || {}), ...Object.keys(o.what.partial || {})]);
  for (const t of S.tasks) {
    if (t.st !== 'open') continue;
    const to = (o.what.who || {})[t.id];
    if (moved.has(t.id) || f[t.id].e > t.due) changes.push({ id: t.id, was: t.due, due: f[t.id].e, who: to || t.who, old: to ? t.who : null,
      half: (o.what.partial || {})[t.id] ? f[t.id].s + Math.ceil((f[t.id].e - f[t.id].s + 1) / 2) - 1 : null });
  }
  const agree = {};
  changes.forEach(c => { agree[c.who] = false; if (c.old) agree[c.old] = false; });
  after(S, id).forEach(t => agree[t.who] = false);
  for (const p in o.dates || {}) { const c = S.tasks.find(t => t.p === p && PEOPLE[t.who].client); if (c) agree[c.who] = false; }
  const x = Object.keys(o.what.who || {})[0] || Object.keys(o.what.partial || {})[0] || id;
  const c = changes.find(c => c.id === x);
  return { n: S.next++, task: id, act: x, slip, title: o.title, what: o.what, dates: o.dates || {}, changes, agree, state: 'asking',
    owner: c ? c.who : get(S, x).who, by: c ? (c.half ?? c.due) : get(S, x).due };
}
function applyPlan(S, pl) {
  for (const c of pl.changes) {
    const t = get(S, c.id);
    t.days += (pl.what.extra || {})[t.id] || 0;
    t.days += (pl.what.addDays || {})[t.id] || 0;
    t.who = c.who; t.due = c.due; t.upd = S.today;
    if (c.half !== null) { t.partial = 1; t.halfDue = c.half; }
  }
  if (pl.what.first) S.first = pl.what.first;
  for (const p in pl.dates) S.projects[p].date = pl.dates[p];
  pl.state = 'agreed';
}
