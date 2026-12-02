/* The linked case sheets in the page are the single source for screen, print and
   JavaScript-free links. Only an explicit request saves or shares a case. */
(function () {
  'use strict';
  const main = document.querySelector('main.trb');
  const form = document.getElementById('case-form');
  const sheets = new Map(Array.from(main.querySelectorAll('.case-sheet'), sheet => [sheet.id, sheet]));
  const stateRadios = Array.from(main.querySelectorAll('input[name="trb-state"]'));
  const status = document.getElementById('trb-announce');
  const applied = document.getElementById('case-applied');
  const heading = document.getElementById('case-result');
  const next = document.getElementById('case-next');
  const remember = document.getElementById('case-remember');
  const restore = document.getElementById('case-restore');
  const fallback = document.getElementById('case-copy-fallback');
  const picker = main.querySelector('#case-choice details');
  const stateNames = {vic:'Victoria', nsw:'New South Wales', qld:'Queensland', wa:'Western Australia',
    sa:'South Australia', tas:'Tasmania', act:'Australian Capital Territory', nt:'Northern Territory'};
  const tribunalNames = {vic:'VCAT', nsw:'NCAT', qld:'QCAT', wa:'SAT', sa:'SACAT', tas:'TASCAT', act:'ACAT', nt:'NTCAT'};
  let current;
  let lastSearch = location.search;

  function sheetFor(state, topic = 'general', issue = '') {
    return sheets.get(['case', state, topic, issue].filter(Boolean).join('-'));
  }
  function saved(key) {
    try { return localStorage.getItem(key); } catch { return null; }
  }
  function store(key, value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
      return true;
    } catch { return false; }
  }
  function savedCase(state) {
    const sheet = sheets.get(saved('lightkey-tribunal-case-' + state));
    return sheet && sheet.dataset.state === state && sheet.dataset.case !== 'general' ? sheet : null;
  }
  function title(sheet) { return sheet.querySelector('.case-sheet-title').textContent; }
  function validState(value) { return stateRadios.some(radio => radio.value === value); }

  // Preserve ordinary section links. Remove an old shared case when the reader edits it.
  function address(state) {
    const url = new URL(location.href);
    url.searchParams.set('s', state);
    url.searchParams.delete('case');
    url.searchParams.delete('issue');
    const fragment = url.hash.slice(1);
    if (validState(fragment) || sheets.has(fragment) || (fragment.startsWith('case-') && !document.getElementById(fragment))) url.hash = '';
    if (url.href !== location.href) {
      try { history.replaceState(history.state, '', url); } catch { /* The on-page choice still works. */ }
    }
    lastSearch = location.search;
  }
  function shareURL(sheet) {
    const url = new URL(location.href);
    url.search = '';
    url.searchParams.set('s', sheet.dataset.state);
    url.searchParams.set('case', sheet.dataset.case);
    if (sheet.dataset.issue) url.searchParams.set('issue', sheet.dataset.issue);
    url.hash = sheet.id; // A plain HTML destination works with scripts off.
    return url;
  }
  function caseLabel(sheet) {
    return form.querySelector('input[value="' + sheet.dataset.case + '"]').parentElement.textContent.trim();
  }
  function show(sheet, announce = false) {
    current = sheet;
    const {state, case: topic} = sheet.dataset;
    const general = topic === 'general';
    const away = sheet.hasAttribute('data-handoff');
    const selectedTitle = title(sheet);
    const previouslySaved = savedCase(state);
    document.getElementById('st-' + state).checked = true;
    form.elements['trb-case'].value = topic;
    document.getElementById('case-state').textContent = 'Your state or territory: ' + stateNames[state];
    document.getElementById('case-link-message').hidden = true;
    document.getElementById('case-general-label').hidden = !general;
    document.getElementById('case-print-label').textContent = selectedTitle;
    main.dataset.printSearch = general ? '?s=' + state : shareURL(sheet).search;
    remember.checked = previouslySaved === sheet;
    restore.hidden = !general || !previouslySaved;
    if (!restore.hidden) restore.textContent = 'Use saved choice: ' + title(previouslySaved);
    main.classList.toggle('case-on', !general);
    main.classList.toggle('case-away', away);
    applied.hidden = general;
    heading.textContent = selectedTitle;
    fallback.hidden = true;
    next.replaceChildren();
    main.querySelectorAll('.trb-case-note').forEach(note => note.remove());

    const control = sheet.querySelector('.case-question, .case-destination');
    if (control) next.append(control.cloneNode(true));
    const changed = [];
    for (const fact of sheet.querySelectorAll('.case-fact')) {
      const step = fact.dataset.step;
      const card = document.getElementById('step-' + step).closest('.trb-step__card');
      const note = document.createElement('div');
      note.className = 'trb-case-note';
      const label = document.createElement('strong');
      label.textContent = 'For ' + caseLabel(sheet).toLowerCase();
      note.append(label, fact.querySelector('p').cloneNode(true));
      card.append(note);
      changed.push(step);
    }
    const changes = changed.length ? 'Notes in ' + (changed.length === 1 ? 'step ' : 'steps ') + changed.join(' and ') + '.' : '';
    document.getElementById('case-changes').textContent = changes;
    if (announce) status.textContent = (general ? tribunalNames[state] + ', ' : '') + selectedTitle + '. ' +
      (away ? control.querySelector('h3').textContent + '.' : changes);
  }
  function change(sheet, focus) {
    if (!sheet) return;
    address(sheet.dataset.state);
    const previous = savedCase(sheet.dataset.state);
    if (previous && previous !== sheet) store('lightkey-tribunal-case-' + sheet.dataset.state, null);
    show(sheet, true);
    if (focus) {
      if (sheet.dataset.case === 'general') picker.querySelector('summary').focus();
      else heading.focus();
    }
  }
  function pickState(state) {
    if (!validState(state)) return;
    store('lightkey-state', state);
    address(state);
    show(sheetFor(state), true);
  }
  function readLocation(announce = false) {
    const url = new URL(location.href);
    const hash = url.hash.slice(1);
    const linked = sheets.get(hash);
    const explicit = url.searchParams.get('s');
    const state = validState(hash) ? hash : validState(explicit) ? explicit :
      linked?.dataset.state || (validState(saved('lightkey-state')) ? saved('lightkey-state') : stateRadios[0].value);
    const topic = url.searchParams.get('case');
    const issue = url.searchParams.get('issue');
    const hasCase = topic !== null || issue !== null || hash.startsWith('case-') && (linked || !document.getElementById(hash));
    let sheet = linked;
    let invalid = false;
    if (hasCase) {
      if (topic !== null || issue !== null) {
        const candidate = topic && sheetFor(state, topic, issue || '');
        invalid = !candidate || !validState(explicit) || (!!linked && candidate !== linked) || (issue !== null && !issue);
        sheet = invalid ? null : candidate;
      } else invalid = !linked || linked.dataset.state !== state || (explicit !== null && !validState(explicit));
    } else if (!explicit && !validState(hash)) sheet = savedCase(state);
    if (invalid || !sheet) sheet = sheetFor(state);
    show(sheet, announce);
    lastSearch = url.search;
    if (!hasCase || invalid) address(state);
    if (invalid) {
      const message = 'This link does not match a case for ' + stateNames[state] + '. Showing the general pathway.';
      const explanation = document.getElementById('case-link-message');
      explanation.textContent = message;
      explanation.hidden = false;
    }
    if (linked && !invalid && sheet.dataset.case !== 'general') heading.scrollIntoView({block:'start', behavior:'instant'});
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    const topic = form.elements['trb-case'].value;
    // Reapplying an unchanged topic keeps a confirmed subroute.
    change(topic === current.dataset.case ? current : sheetFor(current.dataset.state, topic), false);
  });
  next.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#case-"]');
    if (!link || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    const sheet = sheets.get(link.hash.slice(1));
    if (sheet) { event.preventDefault(); change(sheet, true); }
  });
  document.getElementById('case-edit').addEventListener('click', () => {
    if (current.dataset.issue) {
      change(sheetFor(current.dataset.state, current.dataset.case), true);
    } else {
      picker.open = true;
      form.querySelector(':checked').focus();
    }
  });
  document.getElementById('case-reset').addEventListener('click', () => change(sheetFor(current.dataset.state), true));
  remember.addEventListener('change', () => {
    const ok = store('lightkey-tribunal-case-' + current.dataset.state, remember.checked ? current.id : null);
    if (ok && remember.checked) store('lightkey-state', current.dataset.state);
    if (!ok) remember.checked = false;
    status.textContent = !ok ? 'Your browser could not save this setting.' :
      remember.checked ? 'Case choice remembered on this device.' : 'Saved case choice removed.';
  });
  restore.addEventListener('click', () => change(savedCase(current.dataset.state), true));
  document.getElementById('case-share').addEventListener('click', async () => {
    const sheet = current;
    const url = shareURL(sheet).href;
    try {
      await navigator.clipboard.writeText(url);
      if (current === sheet) status.textContent = 'Link copied for ' + title(sheet) + '.';
    } catch {
      if (sheet !== current) return;
      fallback.hidden = false;
      const input = fallback.querySelector('input');
      input.value = url;
      input.focus();
      input.select();
      status.textContent = 'The link is selected. Copy it to share this choice.';
    }
  });
  stateRadios.forEach(radio => radio.addEventListener('change', () => {
    if (radio.checked) pickState(radio.value);
  }));
  const map = main.querySelector('.trb-map');
  map.classList.add('trb-map--live');
  map.addEventListener('click', event => {
    const target = event.target.closest('[data-st], [data-pick]');
    if (target) pickState(target.dataset.pick || target.dataset.st);
  });

  // A same-page step link keeps the applied case. History navigation to a
  // different state, shared case, or general entry re-reads those settings.
  let lastHandled = '';
  function navigate() {
    const here = location.href;
    if (here === lastHandled) return;
    lastHandled = here;
    const url = new URL(here);
    const hash = url.hash.slice(1);
    if (validState(hash)) pickState(hash);
    else if (sheets.has(hash) || url.search !== lastSearch || (hash.startsWith('case-') && !document.getElementById(hash))) readLocation(true);
  }
  window.addEventListener('hashchange', navigate);
  window.addEventListener('popstate', navigate);
  main.classList.add('case-ready');
  document.getElementById('case-fallback').hidden = true;
  form.hidden = false;
  readLocation();
})();
