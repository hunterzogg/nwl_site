let managers = [];
let currentManager = null; // logged-in manager name, or null
let questions = [];
let myPicks = {};    // question_id -> choice, last saved to the server
let draftPicks = {};  // question_id -> choice, local working copy (may include unsaved edits)
let pageMode = 'editing'; // 'editing' (buttons live, Submit shown) | 'saved' (read-only, Edit shown)
let archivedWeeks = []; // week numbers whose questions are all locked, oldest-first - built once in buildTabs()

// Every batch of questions gets a `week` bucket - 0 is Draft Day, -1 is the original season-long
// "Season I" props (locks after the draft but before Week 1), -2 is "Season II" (a second
// season-long batch added once real Week 1-3 results existed to inform better lines - locks
// after Week 3, before Week 4), 1+ are real weekly props. Display order is fixed (Draft, Season I,
// Season II, then Week 1/2/3/...) rather than sorted by actual lock time - Season II locks well
// into the season but reads better grouped with Season I than interleaved into the weekly
// archive - so weekSortKey encodes that fixed order directly instead of the raw week number.
function weekLabel(week) {
  if (week === 0) return 'Draft';
  if (week === -1) return 'Season I';
  if (week === -2) return 'Season II';
  return `Week ${week}`;
}
function weekSortKey(week) {
  if (week === 0) return -3;
  if (week === -1) return -2;
  if (week === -2) return -1;
  return week;
}

// Stowe is a former manager (2013-2016), still kept in data/managers.json for the historical
// archive, but he doesn't draft/play in the live season - exclude him from every pick'em
// manager-choice surface (login, pick-a-manager options) without touching the shared data file.
const PICKEM_INACTIVE_MANAGERS = ['Stowe'];
function activeManagers() {
  return managers.filter(m => !PICKEM_INACTIVE_MANAGERS.includes(m.manager));
}

function emptyState(headline, sub) {
  return `<div class="empty-state"><div class="headline">${headline}</div><p style="margin:0;">${sub}</p></div>`;
}

async function api(path, opts) {
  const res = await fetch('/api/' + path, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || 'Request failed');
  return body;
}

function renderLogin() {
  const el = document.getElementById('loginArea');
  if (currentManager) {
    el.innerHTML = `
      <div class="login-card logged-in">
        <span>Logged in as ${managerTag(managers, currentManager)}</span>
        <button class="btn btn-ghost" id="logoutBtn">Log out</button>
      </div>
    `;
    document.getElementById('logoutBtn').onclick = async () => {
      await api('logout', { method: 'POST' });
      currentManager = null;
      myPicks = {};
      draftPicks = {};
      pageMode = 'editing';
      renderLogin();
      renderPicks();
    };
    return;
  }

  const options = activeManagers().map(m => `<option value="${m.manager}">${m.manager}</option>`).join('');
  el.innerHTML = `
    <div class="login-card">
      <div class="field">
        <label>Manager</label>
        <select id="loginManager">${options}</select>
      </div>
      <div class="field">
        <label>Password</label>
        <input type="password" id="loginPassword" placeholder="Password">
      </div>
      <button class="btn" id="loginBtn">Log In</button>
      <span class="login-error" id="loginError"></span>
    </div>
    <p class="login-hint">First time? Just pick your name and enter any password &mdash; that becomes your password going forward.</p>
  `;
  document.getElementById('loginBtn').onclick = async () => {
    const manager = document.getElementById('loginManager').value;
    const password = document.getElementById('loginPassword').value;
    const errEl = document.getElementById('loginError');
    errEl.textContent = '';
    try {
      const body = await api('login', { method: 'POST', body: JSON.stringify({ manager, password }) });
      currentManager = body.manager;
      renderLogin();
      await loadPicks();
      renderPicks();
    } catch (e) {
      errEl.textContent = e.message;
    }
  };
}

// pageMode only cares about the CURRENTLY OPEN batch ("This Week"), not a manager's picks
// history overall - a manager who already submitted the (now-archived) Draft questions but
// hasn't touched this week's new batch yet should land straight in the open, editable view, not
// a "saved" view with nothing actually saved for what's in front of them. Only submitting the
// current batch should flip it to 'saved' - that's what "only have to hit edit after your first
// submission" means in practice.
function computePageMode() {
  if (!currentManager) return 'editing';
  const now = new Date();
  const openIds = questions.filter(q => new Date(q.lock_at) > now).map(q => q.id);
  const hasSubmittedOpenBatch = openIds.some(id => myPicks[id] !== undefined);
  return hasSubmittedOpenBatch ? 'saved' : 'editing';
}

async function loadPicks() {
  myPicks = {};
  if (!currentManager) { draftPicks = {}; pageMode = 'editing'; return; }
  const rows = await api('picks').catch(() => []);
  rows.forEach(r => { myPicks[r.question_id] = r.choice; });
  draftPicks = { ...myPicks };
  // Managers who already submitted picks for the currently open batch land in a read-only
  // "saved" view by default - Edit Picks is what puts the buttons back into a clickable state.
  pageMode = computePageMode();
}

function selectDraft(questionId, choice) {
  draftPicks[questionId] = choice;
  renderPicks();
}

function editPicks() {
  pageMode = 'editing';
  renderPicks();
}

async function submitAllPicks() {
  const errEl = document.getElementById('submitError');
  if (errEl) errEl.textContent = '';
  const now = new Date();
  const toSubmit = questions.filter(q => new Date(q.lock_at) > now && draftPicks[q.id] !== undefined && draftPicks[q.id] !== '');
  try {
    for (const q of toSubmit) {
      await api('picks', { method: 'POST', body: JSON.stringify({ question_id: q.id, choice: draftPicks[q.id] }) });
      myPicks[q.id] = draftPicks[q.id];
    }
    pageMode = 'saved';
    renderPicks();
  } catch (e) {
    if (errEl) errEl.textContent = e.message;
  }
}

// number_guess picks count within +/-2 of the answer unless the question sets its own tolerance
const guessTolerance = q => (q.tolerance != null ? Number(q.tolerance) : 2);

function renderGuessBody(q, mine, graded, disabled) {
  const tol = guessTolerance(q);
  const miss = graded && mine !== undefined ? Math.abs(Number(mine) - Number(q.correct_option)) : null;
  const withinRange = miss !== null && miss <= tol;
  const closest = miss !== null && q.closest_diff != null && miss === Number(q.closest_diff);
  const earned = (withinRange ? q.points : 0) + (closest ? q.closest_bonus : 0);
  const why = [withinRange && `within ±${tol}`, closest && 'closest guess'].filter(Boolean).join(' + ');
  return `
    <div class="guess-row">
      <input type="number" class="guess-input" id="guess-${q.id}" data-qid="${q.id}" value="${mine !== undefined ? mine : ''}" placeholder="Your guess" ${disabled ? 'disabled' : ''}>
      <span class="guess-tol">within &plusmn;${tol} counts${q.closest_bonus ? ` &middot; closest guess +${q.closest_bonus}` : ''}</span>
    </div>
    ${graded ? `<div class="guess-result ${mine !== undefined ? (earned ? 'correct' : 'incorrect') : ''}">
        Actual: ${q.correct_option}${mine !== undefined ? ` &middot; Your guess: ${mine} (${earned ? `${why} — ${earned} point${earned === 1 ? '' : 's'}!` : 'no points'})` : ''}
      </div>` : ''}
  `;
}

function questionCardHTML(q, idx) {
  const now = new Date();
  const locked = new Date(q.lock_at) <= now;
  const graded = q.correct_option !== null;
  const mine = draftPicks[q.id];
  const disabled = !currentManager || locked || pageMode === 'saved';

  let body;
  if (q.type === 'number_guess') {
    body = renderGuessBody(q, mine, graded, disabled);
  } else {
    const optClass = (opt) => {
      let cls = 'option-btn';
      if (mine === opt) cls += ' selected';
      if (graded) cls += (q.correct_option === opt) ? ' correct' : (mine === opt ? ' incorrect' : '');
      return cls;
    };
    const options = q.type === 'pick_manager'
      ? activeManagers().map(m => `<button class="${optClass(m.manager)}" ${disabled ? 'disabled' : ''} data-qid="${q.id}" data-choice="${m.manager}">${m.manager}</button>`).join('')
      : `<button class="${optClass('a')}" ${disabled ? 'disabled' : ''} data-qid="${q.id}" data-choice="a">${q.option_a}</button>
         <button class="${optClass('b')}" ${disabled ? 'disabled' : ''} data-qid="${q.id}" data-choice="b">${q.option_b}</button>`;
    body = `<div class="option-row${q.type === 'pick_manager' ? ' manager-grid' : ''}">${options}</div>`;
  }

  const submittedClass = currentManager && pageMode === 'saved' && !graded ? ' submitted' : '';
  // Status pill: graded (right/wrong for the logged-in manager), locked, or open with its lock time
  let status;
  if (graded && mine !== undefined && mine !== '') {
    const miss = Math.abs(Number(mine) - Number(q.correct_option));
    const right = q.type === 'number_guess'
      ? miss <= guessTolerance(q) || (q.closest_diff != null && miss === Number(q.closest_diff))
      : mine === q.correct_option;
    status = `<span class="q-status ${right ? 'right' : 'wrong'}">${right ? '✓ Correct' : '✗ Missed'}</span>`;
  } else if (graded) status = '<span class="q-status locked">Graded</span>';
  else if (locked) status = '<span class="q-status locked">🔒 Locked</span>';
  else status = `<span class="q-status open">Open · locks ${new Date(q.lock_at).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' })}</span>`;
  return `
    <div class="question-card${submittedClass}">
      <div class="q-head"><div class="q-num">${(idx ?? 0) + 1}</div><div class="q-main">
        <div class="question-prompt">${q.prompt}</div>
        ${questionReferenceHTML(q.reference)}
        <div class="question-meta">${status}<span>${weekLabel(q.week)}</span><span>· ${q.points} pt${q.points === 1 ? '' : 's'}${q.closest_bonus ? ` +${q.closest_bonus} closest` : ''}</span></div>
      </div></div>
      ${body}
      ${!currentManager ? '<div class="locked-note">Log in above to submit a pick.</div>' : ''}
      ${currentManager && locked && !graded ? '<div class="locked-note">Picks are locked for this question.</div>' : ''}
    </div>
  `;
}

// A question's optional reference line, shown under the prompt so past numbers don't crowd the question:
// {label, values: [...], start_week?: 1, note?} renders as small "W1 68.5" chips plus a muted note.
function questionReferenceHTML(ref) {
  if (!ref || typeof ref !== 'object') return '';
  const start = Number(ref.start_week) || 1;
  const chips = Array.isArray(ref.values) && ref.values.length
    ? `<div class="q-ref-chips">${ref.values.map((v, i) => `<span class="q-ref-chip"><i>W${start + i}</i>${v}</span>`).join('')}</div>` : '';
  const label = ref.label ? `<div class="q-ref-label">${ref.label}</div>` : '';
  const note = ref.note ? `<div class="q-ref-note">${ref.note}</div>` : '';
  return label || chips || note ? `<div class="q-ref">${label}${chips}${note}</div>` : '';
}


// ---------------------------------------------------------------------------------------------------------------
// Bracket Challenge: a batch whose questions all carry `reference.bracket` (a slot key) renders as a clickable bracket
// instead of a list of cards. Picks are still saved per question, so grading and the leaderboard are unchanged.
// ---------------------------------------------------------------------------------------------------------------
let seedOf = {}, seedOrder = [];
async function loadSeeds() {
  try {
    const d = await fetch('../data/season_2026/standings.json').then(r => r.json());
    const st = d.standings || []; if (!st.length) return;
    const cmp = (a, b) => b.wins - a.wins || b.points_for - a.points_for;
    const divs = [...new Set(st.map(t => t.division))];
    const winners = divs.map(dv => st.filter(t => t.division === dv).sort(cmp)[0]).sort(cmp);
    const rest = st.filter(t => !winners.includes(t)).sort(cmp);
    seedOrder = [...winners, ...rest].map(t => t.manager);
    seedOrder.forEach((m, i) => { seedOf[m] = i + 1; });
  } catch (e) { /* bracket falls back to the card list */ }
}

const BRACKET_SLOTS = ['po_r1_a', 'po_r1_b', 'po_sf1', 'po_sf2', 'po_champ', 'po_runner', 'co_r1_a', 'co_r1_b', 'co_r2_12', 'co_r2_11', 'co_last'];
// Placement games (added after launch, so a bracket without them still renders).
// po_3rd: the two semifinal losers, Week 17. po_5th: the two playoff Round 1 losers, and co_7th: the two consolation
// Round 1 teams that score more (out of the last-place race); both are two-week games, Weeks 16-17 combined.
// co_9th: the two consolation Round 2 teams that score more, Week 17.
const PLACEMENT_SLOTS = ['po_3rd', 'po_5th', 'co_7th', 'co_9th'];
const slotsIn = Q => [...BRACKET_SLOTS, ...PLACEMENT_SLOTS.filter(k => Q[k])];
function isBracketBatch(list) {
  if (!list.length || seedOrder.length < 12) return false;
  const keys = new Set(list.map(q => q.reference && q.reference.bracket).filter(Boolean));
  return BRACKET_SLOTS.every(k => keys.has(k));
}

// Works out every game from the picks so far. A pick that no longer fits the bracket (an upstream pick changed) counts as unpicked.
function bracketModel(list, picks) {
  const Q = {}; list.forEach(q => { if (q.reference && q.reference.bracket) Q[q.reference.bracket] = q; });
  const by = n => seedOrder[n - 1];
  const worse = (x, y) => seedOf[x] > seedOf[y] ? x : y;
  const better = (x, y) => seedOf[x] < seedOf[y] ? x : y;
  const teamPick = q => picks[q.id] === 'a' ? q.option_a : picks[q.id] === 'b' ? q.option_b : null;
  const otherOf = (q, t) => t === q.option_a ? q.option_b : q.option_a;
  const mgr = (q, allowed) => { const c = picks[q.id]; return c && allowed.every(Boolean) && allowed.includes(c) ? c : null; };
  const m = { Q, valid: {} };
  // Playoffs: seeds 1-2 bye; #1 plays the lowest remaining seed (reseed)
  const wa = teamPick(Q.po_r1_a), wb = teamPick(Q.po_r1_b);
  m.wa = wa; m.wb = wb;
  m.sf1 = [by(1), wa && wb ? worse(wa, wb) : null];
  m.sf2 = [by(2), wa && wb ? better(wa, wb) : null];
  m.s1w = mgr(Q.po_sf1, m.sf1); m.s2w = mgr(Q.po_sf2, m.sf2);
  m.fin = [m.s1w, m.s2w];
  m.champ = mgr(Q.po_champ, m.fin);
  m.runner = m.champ ? (m.champ === m.s1w ? m.s2w : m.s1w) : null;
  // Consolation (reverse): the one who scores more is out of the race; the loser advances. #12 gets the better-seeded loser.
  const ca = teamPick(Q.co_r1_a), cb = teamPick(Q.co_r1_b);
  m.ca = ca; m.cb = cb;
  const la = ca ? otherOf(Q.co_r1_a, ca) : null, lb = cb ? otherOf(Q.co_r1_b, cb) : null;
  m.k1 = [by(12), la && lb ? better(la, lb) : null];
  m.k2 = [by(11), la && lb ? worse(la, lb) : null];
  m.k1w = mgr(Q.co_r2_12, m.k1); m.k2w = mgr(Q.co_r2_11, m.k2);
  m.cfin = [m.k1w ? (m.k1w === m.k1[0] ? m.k1[1] : m.k1[0]) : null, m.k2w ? (m.k2w === m.k2[0] ? m.k2[1] : m.k2[0]) : null];
  m.last = mgr(Q.co_last, m.cfin);
  m.p3 = [m.s1w && m.sf1[1] ? (m.s1w === m.sf1[0] ? m.sf1[1] : m.sf1[0]) : null, m.s2w && m.sf2[1] ? (m.s2w === m.sf2[0] ? m.sf2[1] : m.sf2[0]) : null];
  m.p3w = Q.po_3rd ? mgr(Q.po_3rd, m.p3) : null;
  m.p5 = [wa ? otherOf(Q.po_r1_a, wa) : null, wb ? otherOf(Q.po_r1_b, wb) : null];
  m.p5w = Q.po_5th ? mgr(Q.po_5th, m.p5) : null;
  m.c7 = [ca, cb];
  m.c7w = Q.co_7th ? mgr(Q.co_7th, m.c7) : null;
  m.c9 = [m.k1w, m.k2w];
  m.c9w = Q.co_9th ? mgr(Q.co_9th, m.c9) : null;
  m.valid = {
    po_3rd: m.p3w, po_5th: m.p5w, co_7th: m.c7w, co_9th: m.c9w,
    po_r1_a: wa, po_r1_b: wb, po_sf1: m.s1w, po_sf2: m.s2w, po_champ: m.champ, po_runner: m.runner,
    co_r1_a: ca, co_r1_b: cb, co_r2_12: m.k1w, co_r2_11: m.k2w, co_last: m.last,
  };
  return m;
}

// After a click, drop local picks that no longer fit and keep the runner-up in step with the champion pick.
function normalizeBracket(list) {
  const m = bracketModel(list, draftPicks);
  slotsIn(m.Q).forEach(k => {
    const q = m.Q[k];
    if (k === 'po_runner') { if (m.runner) draftPicks[q.id] = m.runner; else delete draftPicks[q.id]; }
    else if (!m.valid[k]) delete draftPicks[q.id];
  });
}

function renderBracketPanel(containerId, list, showActionBar) {
  const el = document.getElementById(containerId);
  const now = new Date();
  const m = bracketModel(list, draftPicks);
  const Q = m.Q;
  const locked = list.every(q => new Date(q.lock_at) <= now);
  const editable = !!currentManager && !locked && pageMode !== 'saved';
  const graded = q => q.correct_option !== null && q.correct_option !== undefined;
  // Consolation Round 1 is stored as "who scores more", but the bracket asks who ADVANCES (the loser), so those two slots are flipped for display.
  const flip = q => q.reference.bracket === 'co_r1_a' || q.reference.bracket === 'co_r1_b';
  const other = (q, t) => t === q.option_a ? q.option_b : q.option_a;
  const correctName = q => !graded(q) ? null : q.correct_option === 'a' ? (flip(q) ? q.option_b : q.option_a) : q.correct_option === 'b' ? (flip(q) ? q.option_a : q.option_b) : q.correct_option;
  const seedTag = t => t && seedOf[t] ? `#${seedOf[t]}` : '';
  const choiceFor = (q, t) => q.type === 'this_or_that' ? ((t === q.option_a) !== flip(q) ? 'a' : 'b') : t;

  // mode: 'adv' (click the winner), 'more' (click who scores more; the loser advances), 'lose' (click who loses)
  const game = (slot, teams, ph, hint, mode, selected) => {
    const q = Q[slot];
    const r2 = q.reference.bracket.startsWith('co_r2');   // stored as the winner of the game; the bracket asks who advances (the loser)
    const opp = t => teams[0] === t ? teams[1] : teams[0];
    if (flip(q) && selected) selected = other(q, selected);
    if (r2 && selected) selected = opp(selected);
    let cn = correctName(q);
    if (r2 && cn) cn = teams.includes(cn) ? opp(cn) : null;
    const body = teams.map((t, i) => {
      if (!t) return `<div class="bc-team tbd"><span class="bc-seed"></span><span class="bc-name">${ph[i]}</span></div>`;
      const sel = selected === t;
      let cls = 'bc-team' + (sel ? ' sel' : '');
      let mark = '';
      if (graded(q) && sel) { cls += cn === t ? ' ok' : ' bad'; mark = cn === t ? '✓' : '✗'; }
      else if (graded(q) && cn === t) { cls += ' actual'; mark = '✓'; }
      else if (sel && mode === 'lose') mark = 'loses';
      else if (sel) mark = 'advances';
      const loserTag = '';
      return `<button class="${cls}" ${editable ? '' : 'disabled'} data-qid="${q.id}" data-choice="${r2 ? opp(t) : choiceFor(q, t)}">
        <span class="bc-seed">${seedTag(t)}</span><span class="bc-name">${managerTag(managers, t)}</span>${mark ? `<span class="bc-mark">${mark}</span>` : loserTag}</button>`;
    }).join('');
    const foot = graded(q) && cn && selected !== cn ? `<div class="bc-foot">Actual: ${cn}</div>` : '';
    return `<div class="bc-game"><div class="bc-game-h"><span>${hint}</span><b>${q.points} pt${q.points === 1 ? '' : 's'}</b></div>${body}${foot}</div>`;
  };
  const by = n => seedOrder[n - 1];
  const byeBox = n => `<div class="bc-game"><div class="bc-team bye"><span class="bc-seed">${seedTag(by(n))}</span><span class="bc-name">${managerTag(managers, by(n))}</span><span class="bc-mark soft">BYE</span></div></div>`;
  const endBox = (label, t, cls, extra) => `<div class="bv-champ ${cls || ''}"><small>${label}</small>${t ? managerTag(managers, t) : '<span class="tbd">Your pick</span>'}${extra || ''}</div>`;
  const ra = Q.po_r1_a, rb = Q.po_r1_b, ca = Q.co_r1_a, cb = Q.co_r1_b;
  const runnerOk = graded(Q.po_runner) ? ` <span class="bc-res ${draftPicks[Q.po_runner.id] === Q.po_runner.correct_option ? 'ok' : 'bad'}">${draftPicks[Q.po_runner.id] === Q.po_runner.correct_option ? '✓' : '✗'}</span>` : '';
  const runnerLine = `<div class="bc-runner">Runner-up (${Q.po_runner.points} pts, from your champion pick): ${m.runner ? managerTag(managers, m.runner) + runnerOk : '—'}</div>`;

  const playoffs = `
    <div class="bc-title"><h3>Playoffs</h3><span>tap the team you think wins</span></div>
    ${bvRender([
      { title: 'Round 1 · Week 15', join: 'pair', slots: [byeBox(1), game('po_r1_a', [ra.option_a, ra.option_b], ['', ''], 'Round 1', 'adv', m.wa), byeBox(2), game('po_r1_b', [rb.option_a, rb.option_b], ['', ''], 'Round 1', 'adv', m.wb)] },
      { title: 'Semifinals · Week 16', join: 'pair', slots: [game('po_sf1', m.sf1, ['', 'Lowest remaining seed'], 'Semifinal', 'adv', m.s1w), game('po_sf2', m.sf2, ['', 'Other Round 1 winner'], 'Semifinal', 'adv', m.s2w)] },
      { title: 'Championship · Week 17', join: 'line', slots: [game('po_champ', m.fin, ['Winner of the #1 semifinal', 'Winner of the #2 semifinal'], 'Championship', 'adv', m.champ)] },
      { title: 'Champion', slots: [endBox('🏆 Champion', m.champ, '', runnerLine)] },
    ])}`;
  const consolation = `
    <div class="bc-title"><h3>Consolation</h3><span>reverse: tap the team that advances (the loser)</span></div>
    ${bvRender([
      { title: 'Round 1 · Week 15', join: 'pair', slots: [byeBox(12), game('co_r1_a', [ca.option_a, ca.option_b], ['', ''], 'Round 1', 'adv', m.ca), byeBox(11), game('co_r1_b', [cb.option_a, cb.option_b], ['', ''], 'Round 1', 'adv', m.cb)] },
      { title: 'Round 2 · Week 16', join: 'pair', slots: [game('co_r2_12', m.k1, ['', 'Better-seeded Round 1 loser'], 'Round 2', 'adv', m.k1w), game('co_r2_11', m.k2, ['', 'Other Round 1 loser'], 'Round 2', 'adv', m.k2w)] },
      { title: 'Final · Week 17', join: 'line', slots: [game('co_last', m.cfin, ['Loser of the #12 game', 'Loser of the #11 game'], 'Final: tap who loses', 'lose', m.last)] },
      { title: 'Last place', slots: [endBox('Finishes last', m.last, 'last')] },
    ])}`;

  const placement = !PLACEMENT_SLOTS.some(k => Q[k]) ? '' : `
    <div class="bc-title"><h3>Placement games</h3><span>tap the winner; 5th and 7th are two-week games, Weeks 16–17 combined</span></div>
    ${bvRender([
      { title: 'Game', join: 'line', slots: [
        Q.po_3rd ? game('po_3rd', m.p3, ['Semifinal 1 loser', 'Semifinal 2 loser'], '3rd place · Wk 17', 'adv', m.p3w) : '',
        Q.po_5th ? game('po_5th', m.p5, ['#3 v #6 loser', '#4 v #5 loser'], '5th place · Wks 16–17', 'adv', m.p5w) : '',
        Q.co_7th ? game('co_7th', m.c7, ['#7 v #10 top scorer', '#8 v #9 top scorer'], '7th place · Wks 16–17', 'adv', m.c7w) : '',
        Q.co_9th ? game('co_9th', m.c9, ['#12 game top scorer', '#11 game top scorer'], '9th place · Wk 17', 'adv', m.c9w) : ''].filter(Boolean) },
      { title: 'Finish', slots: [Q.po_3rd ? endBox('3rd place', m.p3w) : '', Q.po_5th ? endBox('5th place', m.p5w) : '', Q.co_7th ? endBox('7th place', m.c7w) : '', Q.co_9th ? endBox('9th place', m.c9w) : ''].filter(Boolean) },
    ], 165)}`;

  const ALL = slotsIn(Q);
  const answered = ALL.filter(k => m.valid[k]).length;
  let topBar = '', bottomBar = '';
  if (showActionBar && currentManager && !locked) {
    if (pageMode === 'saved') {
      topBar = `<div class="picks-actionbar saved"><span class="picks-confirm">&#10003; Your bracket is saved.</span><button class="btn btn-ghost" id="editPicksBtn">Edit Bracket</button></div>`;
    } else {
      bottomBar = `<div class="picks-actionbar sticky">
        <div class="picks-progress"><span>${answered} of ${ALL.length} picked</span><div class="bar"><span style="width:${(answered / ALL.length * 100).toFixed(0)}%"></span></div></div>
        <button class="btn" id="submitPicksBtn" ${answered === 0 ? 'disabled' : ''}>Submit Bracket</button>
        <span class="login-error" id="submitError"></span></div>`;
    }
  }
  const lockNote = locked ? '<p class="bc-note">Brackets are locked.</p>'
    : !currentManager ? '<p class="bc-note">Log in above to fill out your bracket.</p>'
    : `<p class="bc-note">Locks ${new Date(list[0].lock_at).toLocaleString([], { weekday: 'long', hour: 'numeric', minute: '2-digit' })}. Click a team to advance it; later rounds fill in from your picks. ${list.reduce((n, q) => n + q.points, 0)} points available.</p>`;
  el.innerHTML = `${topBar}${lockNote}${playoffs}${consolation}${placement}${bottomBar}`;

  el.querySelectorAll('.bc-team:not(:disabled):not(.tbd):not(.bye)').forEach(btn => btn.addEventListener('click', () => {
    // A pick re-renders the bracket; keep each tree's sideways scroll and the page's scroll exactly where they were.
    const lefts = [...el.querySelectorAll('.bv-scroll')].map(x => x.scrollLeft), top = window.scrollY;
    draftPicks[Number(btn.dataset.qid)] = btn.dataset.choice;
    normalizeBracket(list);
    renderBracketPanel(containerId, list, showActionBar);
    el.querySelectorAll('.bv-scroll').forEach((x, i) => { x.style.scrollSnapType = 'none'; x.scrollLeft = lefts[i] || 0; });
    window.scrollTo(window.scrollX, top);
    requestAnimationFrame(() => el.querySelectorAll('.bv-scroll').forEach((x, i) => { x.scrollLeft = lefts[i] || 0; x.style.scrollSnapType = ''; }));
  }));
  const submitBtn = el.querySelector('#submitPicksBtn'); if (submitBtn) submitBtn.addEventListener('click', submitAllPicks);
  const editBtn = el.querySelector('#editPicksBtn'); if (editBtn) editBtn.addEventListener('click', editPicks);
}

// Renders one panel's worth of question cards into containerId. showActionBar is only true for
// the "This Week" panel - archive panels are always fully locked already (every card in them
// disables itself via questionCardHTML's own locked check), so there's nothing to submit/edit.
function renderQuestionsPanel(containerId, questionsList, showActionBar) {
  const el = document.getElementById(containerId);
  if (isBracketBatch(questionsList)) { renderBracketPanel(containerId, questionsList, showActionBar); return; }
  if (!questionsList.length) {
    el.innerHTML = emptyState('No picks here yet', 'Check back once this batch of prop questions is published.');
    return;
  }
  const now = new Date();
  const cardsHtml = questionsList.map(questionCardHTML).join('');

  // The first-time Submit bar stays at the bottom (below the questions you're actively
  // answering), but once picks are saved, the Edit bar moves to the top - a returning manager
  // wants "am I already locked in, and how do I change that" before scrolling back through
  // every card, not after.
  let topBar = '';
  let bottomBar = '';
  if (showActionBar) {
    const anyUnlocked = questionsList.some(q => new Date(q.lock_at) > now);
    if (currentManager && anyUnlocked) {
      if (pageMode === 'saved') {
        topBar = `
          <div class="picks-actionbar saved">
            <span class="picks-confirm">&#10003; Your picks are saved.</span>
            <button class="btn btn-ghost" id="editPicksBtn">Edit Picks</button>
          </div>`;
      } else {
        const unlockedQs = questionsList.filter(q => new Date(q.lock_at) > now);
        const answered = unlockedQs.filter(q => draftPicks[q.id] !== undefined && draftPicks[q.id] !== '').length;
        bottomBar = `
          <div class="picks-actionbar sticky">
            <div class="picks-progress"><span>${answered} of ${unlockedQs.length} answered</span><div class="bar"><span style="width:${unlockedQs.length ? (answered / unlockedQs.length * 100).toFixed(0) : 0}%"></span></div></div>
            <button class="btn" id="submitPicksBtn" ${answered === 0 ? 'disabled' : ''}>Submit Picks</button>
            <span class="login-error" id="submitError"></span>
          </div>`;
      }
    }
  }

  el.innerHTML = topBar + cardsHtml + bottomBar;

  el.querySelectorAll('.option-btn:not(:disabled)').forEach(btn => {
    btn.addEventListener('click', () => selectDraft(Number(btn.dataset.qid), btn.dataset.choice));
  });
  el.querySelectorAll('.guess-input:not(:disabled)').forEach(input => {
    input.addEventListener('input', () => {
      draftPicks[Number(input.dataset.qid)] = input.value;
      const btn = document.getElementById('submitPicksBtn');
      if (btn) btn.disabled = false;
      const progress = el.querySelector('.picks-progress');
      if (progress) {
        const unlockedQs = questionsList.filter(q => new Date(q.lock_at) > new Date());
        const answered = unlockedQs.filter(q => draftPicks[q.id] !== undefined && draftPicks[q.id] !== '').length;
        progress.textContent = `${answered} of ${unlockedQs.length} answered`;
      }
    });
  });
  const submitBtn = document.getElementById('submitPicksBtn');
  if (submitBtn) submitBtn.addEventListener('click', submitAllPicks);
  const editBtn = document.getElementById('editPicksBtn');
  if (editBtn) editBtn.addEventListener('click', editPicks);
}

// Builds the tab row + one panel per tab (This Week, Leaderboard, then one archive tab per week
// that's fully locked) - called once at init, since which weeks exist/are locked doesn't change
// within a session. "This Week" pools every not-yet-locked question regardless of its week bucket
// (in practice there's only ever one open batch at a time, but nothing breaks if two overlap).
//
// Archived (fully-locked) batches render in a visually separate row from This Week/Leaderboard,
// under a small "Past Batches" label, per explicit request - they're historical, not part of the
// live/current pick'em the way the first two tabs are, and mixing them into one row implied they
// were all equally "current." Display order within that row is fixed (Draft, Season I, Season II,
// then Week 1/2/3/... - see weekSortKey), not sorted by actual lock time.
function buildTabs() {
  const now = new Date();
  const weeksPresent = [...new Set(questions.map(q => q.week))];
  archivedWeeks = weeksPresent
    .filter(week => questions.filter(q => q.week === week).every(q => new Date(q.lock_at) <= now))
    .sort((a, b) => weekSortKey(a) - weekSortKey(b));

  const tabButtons = [
    '<button class="tab-btn active" data-tab="this-week">This Week</button>',
    '<button class="tab-btn" data-tab="leaderboard">Leaderboard</button>',
  ];
  document.getElementById('tabRow').innerHTML = tabButtons.join('');

  const archiveSection = document.getElementById('archiveTabSection');
  if (archivedWeeks.length) {
    archiveSection.innerHTML = `
      <div class="tab-row-label">Past Batches</div>
      <div class="tab-row live">
        ${archivedWeeks.map(week => `<button class="tab-btn" data-tab="week-${week}">${weekLabel(week)}</button>`).join('')}
      </div>
    `;
  } else {
    archiveSection.innerHTML = '';
  }

  const panels = [
    '<div class="panel active" id="panel-this-week"><div id="picksContent"></div></div>',
    '<div class="panel" id="panel-leaderboard"><div id="leaderboardContent"></div></div>',
    ...archivedWeeks.map(week => `<div class="panel" id="panel-week-${week}"><div id="archiveContent-${week}"></div></div>`),
  ];
  document.getElementById('panelsContainer').innerHTML = panels.join('');

  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById('panel-' + btn.dataset.tab).classList.add('active');
    });
  });
}

function renderPicks() {
  const now = new Date();
  const archivedWeekSet = new Set(archivedWeeks);
  const openQuestions = questions.filter(q => !archivedWeekSet.has(q.week));
  renderQuestionsPanel('picksContent', openQuestions, true);
  archivedWeeks.forEach(week => {
    renderQuestionsPanel(`archiveContent-${week}`, questions.filter(q => q.week === week), false);
  });
}

async function renderLeaderboard() {
  const el = document.getElementById('leaderboardContent');
  const data = await api('leaderboard').catch(() => ({ season: [], this_week: [], latest_week: null }));
  if (!data.season.length) {
    el.innerHTML = emptyState('No graded picks yet', 'The leaderboard fills in once the first week is graded.');
    return;
  }
  const thisWeekMap = Object.fromEntries((data.this_week || []).map(r => [r.manager, r.points]));
  // Competition ranking: tied points share a rank (1, 2, 2, 4)
  const rows = data.season.map(r => ({ ...r, points: Number(r.points) }));
  rows.forEach((r, i) => { r.rank = i && r.points === rows[i - 1].points ? rows[i - 1].rank : i + 1; });
  const max = Math.max(1, ...rows.map(r => r.points));
  const color = m => managerColor(managers, m);
  const wk = m => Number(thisWeekMap[m]) || 0; // API returns SUMs as strings
  const pod = rows.slice(0, 3), order = pod.length === 3 ? [pod[1], pod[0], pod[2]] : pod;
  el.innerHTML = `
    ${data.latest_week ? `<p class="updated-note" style="color:var(--text-muted);font-size:0.78rem;margin-bottom:14px;">Season standings through week ${data.latest_week}</p>` : ''}
    <div class="hx-podium">${order.map(r => `<div class="hx-pod p${Math.min(r.rank, 3)}" style="--accent:${color(r.manager)}"><div class="medal">${['', '🥇 1st', '🥈 2nd', '🥉 3rd'][Math.min(r.rank, 3)]}${rows.filter(x => x.rank === r.rank).length > 1 ? ' (tie)' : ''}</div><div class="val">${r.points} pts</div><div class="who">${managerTag(managers, r.manager)}</div><div class="sub">+${wk(r.manager)} in week ${data.latest_week || '—'}</div></div>`).join('')}</div>
    <div class="hx-card lb-list">${rows.slice(3).map(r => `
      <div class="hx-bar-row" style="--accent:${color(r.manager)}"><span class="rk">${r.rank}</span>
        <div class="hx-bar-main"><div class="hx-bar-label">${managerTag(managers, r.manager)}${wk(r.manager) ? `<span class="hx-pill up">+${wk(r.manager)} this week</span>` : ''}</div>
          <div class="hx-bar-track"><div class="hx-bar-fill" style="width:${(r.points / max * 100).toFixed(1)}%"></div></div></div>
        <span class="hx-bar-val">${r.points}<small>pts</small></span></div>`).join('') || '<p class="hx-muted" style="margin:10px 0">Everyone is on the podium so far.</p>'}</div>
  `;
}

async function init() {
  managers = await getManagers();

  const me = await api('me').catch(() => ({ manager: null }));
  currentManager = me.manager;
  renderLogin();

  questions = await api('questions').catch(() => []);
  await loadSeeds();
  await loadPicks();
  buildTabs();
  renderPicks();
  renderLeaderboard();
}

renderNav('pick\'em');
init();
