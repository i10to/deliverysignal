/* ---------- 7. Screen ---------- */
const $ = i => document.getElementById(i), KEY = 'deliverysignal-1';
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const nm = id => PEOPLE[id].name + (PEOPLE[id].client ? ' (client)' : '');
let S = sample(), ui = { tab: 'today', sel: 'ks2', slip: 0, form: 0 }, past = [];
const load = d => { if (d && d.S) { S = d.S; ui = d.ui; } };
try { load(JSON.parse(localStorage.getItem(KEY))); } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify({ S, ui })); } catch (e) {} };
const act = (msg, fn) => { past.push(JSON.stringify(S)); fn(); if (msg) S.log.unshift({ d: S.today, m: msg }); ui.slip = 0; draw(); };
const verdict = n => n < 0 ? `${days(-n)} late` : n === 0 ? 'No spare days' : `${days(n)} spare`;
const planFor = id => S.plans.find(p => (p.task === id || p.act === id) && (p.state === 'asking' || p.state === 'agreed'));

function strip(sp, base) {
  $('strip').innerHTML = Object.entries(S.projects).map(([p, x]) => {
    const n = sp[p], all = S.tasks.filter(t => t.p === p).every(t => t.st === 'done');
    return `<button data-p="${esc(p)}" class="${all ? '' : n < 0 ? 'bad' : n ? '' : 'zero'}"><b>${esc(x.name)}</b><small>${esc(x.kind)}, client date ${fmt(x.date)}</small>
      <strong>${all ? 'Delivered' : verdict(n)}</strong><small>${all ? 'Every handover accepted' : n !== base[p] ? 'Today: ' + verdict(base[p]).toLowerCase() : n < 0 ? 'Needs intervention now' : n === 0 ? 'Needs intervention: any slip breaks it' : n === 1 ? 'Watch closely' : 'On track'}</small></button>`; }).join('');
}
const views = {
  today() {
    const l = followUps(S), pl = S.plans.filter(p => p.state === 'asking');
    return (pl.length ? `<h2>Waiting for agreement</h2>` + pl.map(p => `<button class="row" data-sel="${esc(p.task)}"><span>Plan ${p.n}</span><span><b>${esc(p.title)}</b><small>${Object.values(p.agree).filter(x => !x).length} of ${Object.keys(p.agree).length} people still to agree</small></span><span></span></button>`).join('') + '<h3></h3>' : '') +
      `<h2>Follow up with these people today</h2><p class="dim">Shortest room to slip first. People who are blocked are not listed; the person blocking them is.</p>` +
      (l.map(x => `<button class="row ${x.t.id === ui.sel ? 'on' : ''}" data-sel="${esc(x.t.id)}"><span><b>${esc(PEOPLE[x.ask].name)}</b><small>${esc(PEOPLE[x.ask].role)}</small></span>
        <span><b>${esc(x.t.name)}</b><small>${esc(S.projects[x.t.p].name)}. ${esc(x.why)}.${x.wait.length ? ' Waiting: ' + esc([...new Set(x.wait.map(w => PEOPLE[w.who].name))].join(', ')) + '.' : ''}</small></span>
        <span class="num"><b class="${x.room ? '' : 'late'}">${x.room > 11 ? '12+' : x.room}</b>${x.room === 1 ? 'day' : 'days'} of room</span></button>`).join('') || '<div class="card">Nobody needs chasing today.</div>');
  },
  timeline(f, f0) {
    const a = S.today - 2, b = Math.max(...Object.values(f).map(x => x.e), ...Object.values(S.projects).map(p => p.date)) + 2, n = b - a;
    const at = d => (d - a) / n * 100;
    return `<div class="gantt"><div class="gin" style="--n:${n}"><div class="gr"><span class="nm dim">Forecast, by handover</span><div class="lane days">${Array.from({ length: n }, (_, i) => `<span style="left:${i / n * 100}%;width:${100 / n}%${a + i === S.today ? ';color:#fff;font-weight:700' : ''}">${fmt(a + i).split(' ')[1]}</span>`).join('')}</div></div>` +
      Object.entries(S.projects).map(([p, x]) => { const ts = S.tasks.filter(t => t.p === p && t.st !== 'done'), end = Math.max(0, ...ts.map(t => f[t.id].e)), l = end > x.date;
        const right = at(x.date + 1) > 72;
        return `<div class="gr hd"><span class="nm">${esc(x.name)}</span><div class="lane"><span class="flag ${l ? 'late' : ''}" style="${right ? `right:${100 - at(x.date + 1) + .6}%` : `left:${at(x.date + 1) + .6}%`}">Client date ${fmt(x.date)}</span><i class="end ${l ? 'l' : ''}" style="left:${at(x.date + 1)}%"></i></div></div>` +
          ts.map(t => { const g = f[t.id], o = f0[t.id];
            return `<div class="gr"><span class="nm">${esc(t.name)}</span><div class="lane">${o.e !== g.e || o.s !== g.s ? `<i class="was" style="left:${at(o.s)}%;width:${(o.e - o.s + 1) / n * 100}%"></i>` : ''}<button class="bar ${g.e > t.due ? 'l' : ''} ${t.id === ui.sel ? 'on' : ''}" data-sel="${esc(t.id)}" title="${esc(t.name)}: ${fmt(g.s)} to ${fmt(g.e)}, promised ${fmt(t.due)}" style="left:${at(g.s)}%;width:${(g.e - g.s + 1) / n * 100}%">${esc(PEOPLE[t.who].client ? 'Client' : PEOPLE[t.who].name)}</button><i class="end ${l ? 'l' : ''}" style="left:${at(x.date + 1)}%"></i></div></div>`; }).join(''); }).join('') +
      `</div></div><p class="dim" style="margin-top:10px">Red bars finish after the promised date. Dashed outlines show where the work sat before the slip you are testing.</p>`;
  },
  people(f) {
    return `<div class="pg">` + Object.keys(PEOPLE).filter(q => S.tasks.some(t => t.who === q && t.st !== 'done')).map(q => {
      const own = S.tasks.filter(t => t.who === q && t.st !== 'done').sort((a, b) => a.due - b.due);
      const need = [...new Set(own.flatMap(t => t.deps.map(d => get(S, d))).filter(d => d.st !== 'done' && d.who !== q).map(d => PEOPLE[d.who].name))];
      return `<div class="card"><h2>${esc(PEOPLE[q].name)}</h2><small>${esc(PEOPLE[q].role)}</small><table><tr><th>Committed to</th><th>Promised</th><th>Waiting</th></tr>${own.map(t => `<tr><td>${esc(t.name)}<br><small>${esc(S.projects[t.p].name)}</small></td><td class="d ${f[t.id].e > t.due ? 'late' : ''}">${fmt(t.due)}</td><td>${esc([...new Set(after(S, t.id).map(x => x.who === q ? 'Own next step' : PEOPLE[x.who].name))].join(', ') || 'Final delivery')}</td></tr>`).join('')}</table><p class="dim" style="margin-top:8px">${need.length ? 'Is waiting on ' + esc(need.join(', ')) : 'Is not waiting on anyone'}</p></div>`; }).join('') + '</div>';
  },
  log() { return `<h2>Decisions and deliveries</h2>` + (S.log.map(l => `<div class="card"><small>${fmt(l.d)}</small><br>${esc(l.m)}</div>`).join('') || '<div class="card">Nothing recorded yet. Every update, plan and confirmed delivery appears here.</div>'); }
};
function message(t) {
  const w = after(S, t.id), r = room(S, t.id), P = S.projects[t.p], ask = t.st === 'sent' && w[0] ? w[0].who : t.who;
  if (t.st === 'sent') return `Hi ${PEOPLE[ask].name}, "${t.name}" for ${P.name} has been sent to you.\n\nCan you open it today and tell me if it is complete enough to start "${w[0] ? w[0].name : 'the next step'}"? If anything is missing I will ask for it now.`;
  return `Hi ${PEOPLE[ask].name}, checking on "${t.name}" for ${P.name}, promised for ${fmt(t.due)}.\n\n${w.length ? `${[...new Set(w.map(x => x.who === ask ? 'You' : PEOPLE[x.who].name))].join(' and ')} cannot start "${w[0].name}" without it. ` : ''}${r ? `We have ${days(r)} of room before a client date is affected.` : 'There is no room left before a client date is affected.'}\n\n1. How many days of work are left?\n2. Is anything blocking you?\n3. Can you send a first part earlier?`;
}
function side() {
  if (ui.form) return formHtml();
  const t = get(S, ui.sel); if (!t) return '<p>Pick a handover to see what depends on it.</p>';
  const P = S.projects[t.p], w = after(S, t.id), pl = planFor(t.id), r = t.st === 'done' ? 0 : room(S, t.id);
  const f0 = forecast(S), f = forecast(S, { extra: { [t.id]: ui.slip } });
  let h = `<small>${esc(P.name)}</small><h2>${esc(t.name)}</h2><p>${esc(nm(t.who))} promised it for ${fmt(t.due)}. ${w.length ? esc([...new Set(w.map(x => nm(x.who)))].join(', ')) + (new Set(w.map(x => x.who)).size > 1 ? ' are' : ' is') + ' waiting on it.' : 'It is the last step before delivery.'}</p>`;
  if (t.st === 'done') return h + '<div class="card">Accepted. The next person confirmed it was usable.</div>';
  if (pl && pl.state === 'asking') return h + `<h3>Plan ${pl.n}: waiting for agreement</h3><div class="card"><p><b>${esc(pl.title)}</b></p><p>Next action: ${esc(nm(pl.owner))} delivers ${pl.changes.some(c => c.id === pl.act && c.half !== null) ? 'the first half of ' : ''}"${esc(get(S, pl.act).name)}" by ${fmt(pl.by)}.</p></div>
    <h3>Revised handovers</h3><table><tr><th>Handover</th><th>Owner</th><th>Was</th><th>Now</th></tr>${pl.changes.map(c => `<tr><td>${esc(get(S, c.id).name)}</td><td>${esc(PEOPLE[c.who].name)}</td><td class="d">${fmt(c.was)}</td><td class="d">${fmt(c.due)}</td></tr>`).join('')}${Object.entries(pl.dates).map(([p, d]) => `<tr><td>${esc(S.projects[p].name)} client date</td><td>Client</td><td>${fmt(S.projects[p].date)}</td><td>${fmt(d)}</td></tr>`).join('')}</table>
    <h3>Tick each person once they have said yes</h3><div class="btns ppl">${Object.entries(pl.agree).map(([q, y]) => `<button data-yes="${esc(q)}" class="${y ? 'yes' : ''}" aria-pressed="${!!y}">${esc(nm(q))}${y ? ' agreed' : ''}</button>`).join('')}</div>
    <p class="dim" style="margin-top:10px">Dates change only when everyone has agreed.</p><div class="btns"><button id="drop">Someone can't commit, drop plan</button></div>`;
  if (pl) h += `<div class="card">Plan ${pl.n} agreed: ${esc(pl.title)}. It closes when the work is accepted.</div>`;
  const rec = w[0] ? nm(w[0].who) : 'the client';
  if (t.st === 'sent') h += `<h3>Check the delivery</h3><p>Sent is not the same as usable. Ask ${esc(rec)}.</p><div class="btns"><button class="go" id="ok">${esc(rec)} can use it</button><button id="bad">Not usable, 1 more day</button></div>`;
  else if (canStart(S, t)) h += `<h3>Record an update</h3><div class="btns"><label>Days of work left<input id="left" type="number" min="1" max="20" value="${t.days}" style="width:120px"></label><button id="upd" style="align-self:end">Save</button></div><div class="btns">${t.partial && !t.half ? '<button id="half">First half received</button>' : ''}<button id="sent">Marked as sent</button></div>`;
  else h += `<p class="dim">Cannot start yet. Waiting on ${esc(t.deps.map(d => get(S, d)).filter(d => d.st !== 'done').map(d => nm(d.who) + ' for "' + d.name + '"').join(', '))}.</p>`;
  if (t.st === 'sent') return h + msgHtml(t);
  h += `<h3>What if it slips?</h3><div class="sim"><input id="slip" type="range" min="0" max="5" value="${ui.slip}" aria-label="Extra days late"><output>+${days(ui.slip)}</output></div>`;
  if (!ui.slip) h += `<p>${r ? `It can slip ${days(r)}${r > 11 ? ' or more' : ''} before a client date breaks.` : 'It has no room. One more day breaks a client date.'}</p>`;
  else {
    const s0 = spare(S, f0), s1 = spare(S, f), hit = S.tasks.filter(x => x.st !== 'done' && x.id !== t.id && f[x.id].e > f0[x.id].e), broke = Object.keys(s1).filter(p => s1[p] < 0 && s1[p] < s0[p]);
    const shared = hit.filter(x => x.p !== t.p).length;
    h += `<p><b class="${broke.length ? 'late' : ''}">${broke.length ? `${broke.length} client ${broke.length > 1 ? 'dates' : 'date'} missed: ${esc(broke.map(p => S.projects[p].name).join(', '))}.` : 'No client date is missed.'}</b> ${hit.length} later handovers move${shared ? `, ${shared} of them in other projects that share the same people` : ''}.</p>`;
  }
  const o = options(S, t.id, ui.slip);
  if (o.list.length && (ui.slip || o.base[t.p] < 1)) h += `<h3>What can still be done</h3>` + o.list.map((x, i) => `<div class="card"><b>${esc(x.title)}</b><p class="dim">${esc(x.note)}</p><p>${Object.entries(x.spare).filter(([p]) => x.spare[p] !== o.base[p] || x.spare[p] < 0).map(([p, n]) => `<span class="${n < 0 ? 'late' : ''}">${esc(S.projects[p].name)}: ${verdict(n).toLowerCase()}</span>`).join('<br>')}</p><button data-opt="${i}" class="${i ? '' : 'go'}">Plan this</button></div>`).join('');
  return h + msgHtml(t);
}
const msgHtml = t => `<h3>Message to send</h3><textarea id="msg" readonly>${esc(message(t))}</textarea><div class="btns"><button id="copy">Copy message</button></div>`;
const formHtml = () => `<h2>Add a handover</h2><form id="f"><label>Project<select id="f-p">${Object.entries(S.projects).map(([p, x]) => `<option value="${esc(p)}">${esc(x.name)}</option>`).join('')}<option value="+">New project</option></select></label>
  <label id="f-npw" hidden>New project name<input id="f-np" maxlength="40"></label><label id="f-cdw" hidden>Client date<input id="f-cd" type="date"></label>
  <label>What is handed over<input id="f-n" required maxlength="60"></label><label>Who promised it<select id="f-w">${Object.keys(PEOPLE).map(q => `<option value="${q}">${esc(nm(q))}</option>`).join('')}</select></label>
  <label>Days of work<input id="f-d" type="number" min="1" max="20" value="2" required></label><label>Promised for<input id="f-due" type="date" required value="${dateOf(S.today + 3).toISOString().slice(0, 10)}"></label>
  <label>Needs this first<select id="f-dep"></select></label><label>Who needs it next<select id="f-nx"></select></label><p id="f-err" class="late" role="alert"></p><div class="btns"><button class="go">Add</button><button type="button" id="f-x">Cancel</button></div></form>`;
const parseDay = v => { const [y, m, d] = v.split('-').map(Number), c = Math.round((Date.UTC(y, m - 1, d) - DAY0) / 864e5); return Math.floor(c / 7) * 5 + Math.min(c % 7, 4); };

function draw() {
  const f0 = forecast(S), sim = ui.slip && !ui.form ? { extra: { [ui.sel]: ui.slip } } : {}, f = forecast(S, sim);
  $('day').textContent = 'Today: ' + fmt(S.today);
  strip(spare(S, f), spare(S, f0));
  $('nav').innerHTML = [['today', 'Follow up today'], ['timeline', 'Timeline'], ['people', 'Commitments'], ['log', 'Log']].map(([k, l]) => `<button data-tab="${k}" aria-current="${ui.tab === k}">${l}</button>`).join('');
  $('view').innerHTML = views[ui.tab](f, f0);
  $('side').innerHTML = side();
  $('undo').disabled = !past.length;
  if (ui.form) links();
  save();
}
function links() {
  const p = $('f-p').value, o = S.tasks.filter(t => t.p === p && t.st !== 'done').map(t => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join('');
  $('f-dep').innerHTML = '<option value="">Nothing, it can start now</option>' + o; $('f-nx').innerHTML = '<option value="">Nobody, it is the last step</option>' + o;
  $('f-npw').hidden = $('f-cdw').hidden = p !== '+';
}
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const t = get(S, ui.sel), k = b.dataset;
  if (k.sel) { ui.sel = k.sel; ui.slip = 0; ui.form = 0; draw(); if (innerWidth < 1021) $('side').scrollIntoView(); }
  else if (k.tab) { ui.tab = k.tab; draw(); }
  else if (k.p) { ui.tab = 'timeline'; draw(); }
  else if (k.opt) { const o = options(S, t.id, ui.slip).list[+k.opt], sl = ui.slip; act(`Plan proposed for "${t.name}": ${o.title}.`, () => S.plans.push(makePlan(S, t.id, sl, o))); }
  else if (k.yes) { const pl = planFor(t.id), now = !pl.agree[k.yes], all = now && Object.entries(pl.agree).every(([q, y]) => y || q === k.yes);
    act(all ? `Plan ${pl.n} agreed by ${Object.keys(pl.agree).map(q => PEOPLE[q].name).join(', ')}. Dates updated.` : '', () => { pl.agree[k.yes] = now; if (all) { applyPlan(S, pl); ui.sel = pl.act; } }); }
  else if (b.id === 'drop') act(`Plan ${planFor(t.id).n} dropped because someone could not commit.`, () => { planFor(t.id).state = 'dropped'; });
  else if (b.id === 'upd') { const n = Math.min(20, Math.max(1, Math.round(+$('left').value) || 1)); act(`${PEOPLE[t.who].name}: ${days(n)} left on "${t.name}".`, () => { t.days = n; t.upd = S.today; }); }
  else if (b.id === 'half') act(`First half of "${t.name}" received.`, () => { t.half = 1; t.upd = S.today; });
  else if (b.id === 'sent') act(`${PEOPLE[t.who].name} sent "${t.name}". Not yet checked.`, () => { t.st = 'sent'; t.upd = S.today; });
  else if (b.id === 'ok') act(`"${t.name}" accepted. The next person can use it.`, () => { t.st = 'done'; S.plans.forEach(p => { if (p.act === t.id && p.state === 'agreed') p.state = 'closed'; }); });
  else if (b.id === 'bad') act(`"${t.name}" was not usable. Back to ${PEOPLE[t.who].name} for 1 more day.`, () => { t.st = 'open'; t.days = 1; t.upd = S.today; });
  else if (b.id === 'copy') navigator.clipboard.writeText($('msg').value).then(() => b.textContent = 'Copied', () => { $('msg').select(); b.textContent = 'Press Ctrl+C to copy'; });
  else if (b.id === 'nextday') act('', () => { S.today++; });
  else if (b.id === 'undo') { S = JSON.parse(past.pop()); ui.slip = 0; if (!get(S, ui.sel)) ui.sel = S.tasks[0].id; draw(); }
  else if (b.id === 'reset') { past.push(JSON.stringify(S)); S = sample(); ui = { tab: 'today', sel: 'ks2', slip: 0, form: 0 }; draw(); }
  else if (b.id === 'add') { ui.form = 1; draw(); if (innerWidth < 1021) $('side').scrollIntoView(); }
  else if (b.id === 'f-x') { ui.form = 0; draw(); }
});
document.addEventListener('input', e => { if (e.target.id === 'slip') { ui.slip = +e.target.value; draw(); $('slip').focus(); } });
document.addEventListener('change', e => { if (e.target.id === 'f-p') links(); });
document.addEventListener('submit', e => {
  e.preventDefault(); const v = i => $(i).value, fresh = v('f-p') === '+', due = parseDay(v('f-due')), dep = v('f-dep'), nx = v('f-nx');
  const err = m => { $('f-err').textContent = m; };
  if (fresh && (!v('f-np').trim() || !v('f-cd'))) return err('Give the new project a name and a client date.');
  if (dep && nx && (dep === nx || chain(S, nx).includes(dep))) return err('That order goes in a circle. Pick a later handover as the next one.');
  act(`Added "${v('f-n')}", promised by ${PEOPLE[v('f-w')].name} for ${fmt(due)}.`, () => {
    let p = v('f-p'); const id = 'u' + S.next++;
    if (fresh) { p = 'p' + id; S.projects[p] = { name: v('f-np').trim(), kind: 'New project', date: parseDay(v('f-cd')) }; }
    S.tasks.push({ id, p, name: v('f-n').trim(), who: v('f-w'), skill: PEOPLE[v('f-w')].skills[0] || '', days: Math.max(1, +v('f-d')), due, deps: dep ? [dep] : [], st: 'open', upd: S.today });
    if (nx) get(S, nx).deps.push(id);
    ui.sel = id; ui.form = 0;
  });
});
draw();
