/* Going to a Tribunal: the state and case-topic choices.
   CSS shows the chosen state's details and the chosen topic's notes, so both
   choices work without JavaScript. This script adds the rest:
   - the state goes into the address (?s=) and is remembered on this device;
   - the topic is never saved or put in the address, because it can be sensitive;
   - each change is announced to screen readers, with where the notes are. */
(function () {
  'use strict';
  var main = document.querySelector('main.trb');
  if (!main) return;
  var live = document.getElementById('trb-announce');
  var names = {vic: 'VCAT, Victoria', nsw: 'NCAT, New South Wales', qld: 'QCAT, Queensland',
    wa: 'SAT, Western Australia', sa: 'SACAT, South Australia', tas: 'TASCAT, Tasmania',
    act: 'ACAT, Australian Capital Territory', nt: 'NTCAT, Northern Territory'};

  function checked(name) {
    var r = main.querySelector('input[name="' + name + '"]:checked');
    return r ? r.value : '';
  }
  function text(selector) {
    var el = main.querySelector(selector);
    return el ? el.textContent.replace(/\s+/g, ' ').trim() : '';
  }
  // What the chosen topic adds for the chosen state, in words
  function topicSummary() {
    var s = checked('trb-state'), c = checked('trb-case');
    if (!c || c === 'general') return '';
    var label = text('label[for="c-' + c + '"]');
    var where = text('.trb-routes [data-s="' + s + '"] [data-c="' + c + '"] .trb-route__title');
    var steps = text('.trb-case-sum [data-s="' + s + '"] [data-c="' + c + '"]');
    return [label + '.', where ? where + '.' : '', steps].filter(Boolean).join(' ');
  }
  function say(message) {
    if (!live) return;
    live.textContent = '';
    // A fresh message each time, so the same words are read again
    setTimeout(function () { live.textContent = message; }, 50);
  }

  // Keep the state in the address as ?s=, so a shared link or a printout opens on it.
  // A case link (#case-…, or the older ?case= and ?issue=) is tidied away: the topic stays off the address.
  function keep(v) {
    if (!history.replaceState) return;
    try {
      var u = new URL(location.href);
      u.searchParams.set('s', v);
      u.searchParams.delete('case');
      u.searchParams.delete('issue');
      var h = u.hash.slice(1);
      if (names[h] || /^case-/.test(h)) u.hash = '';
      if (u.href !== location.href) history.replaceState(history.state, '', u.href);
    } catch (e) { /* The choice still works on the page */ }
  }
  function pickState(v, announce) {
    var r = document.getElementById('st-' + v);
    if (!r) return;
    r.checked = true;
    try { localStorage.setItem('lightkey-state', v); } catch (e) {}
    keep(v);
    if (announce) say(['Showing ' + names[v] + '.', topicSummary()].filter(Boolean).join(' '));
  }

  // Case choices were once saved on request. Remove any that are left.
  try {
    for (var i = localStorage.length - 1; i >= 0; i--) {
      var k = localStorage.key(i);
      if (k && k.indexOf('lightkey-tribunal-case-') === 0) localStorage.removeItem(k);
    }
  } catch (e) {}

  // Where to start: a state in the hash or the address, else the last one picked
  var url = new URL(location.href);
  var hash = url.hash.slice(1);
  // A link can open the page on a kind of case: #case-privacy, or the older #case-vic-privacy.
  // A browser never sends the part after # to a server, so the topic is in no request.
  // Our own links must use this form, never ?case=, which is sent (scripts/check-tribunal-cases.js).
  var link = /^case-(?:([a-z]+)-)?([a-z]+)/.exec(hash);
  var linkState = link && names[link[1]] ? link[1] : '';
  var linkTopic = link ? (linkState || !link[1] ? link[2] : link[1]) : '';
  var start = names[hash] ? hash : url.searchParams.get('s');
  if (!names[start] && linkState) start = linkState;
  if (!names[start]) { try { start = localStorage.getItem('lightkey-state'); } catch (e) { start = ''; } }
  if (names[start]) document.getElementById('st-' + start).checked = true;
  // A case link opens on its topic. ?case= is read so links shared before 21 December 2026 still work.
  var topic = linkTopic || url.searchParams.get('case');
  var topicRadio = topic && document.getElementById('c-' + topic);
  if (topicRadio) topicRadio.checked = true;
  // A fresh visit keeps the clean address. A state that was asked for, or a case link, is kept as ?s=.
  var cur = checked('trb-state');
  if (cur && (names[start] || link || url.searchParams.has('case') || url.searchParams.has('issue'))) keep(cur);

  main.querySelectorAll('input[name="trb-state"]').forEach(function (r) {
    r.addEventListener('change', function () { if (r.checked) pickState(r.value, true); });
  });
  main.querySelectorAll('input[name="trb-case"]').forEach(function (r) {
    r.addEventListener('change', function () {
      if (r.checked) say(topicSummary() || 'General steps.');
    });
  });
  var map = main.querySelector('.trb-map');
  if (map) {
    map.classList.add('trb-map--live');
    map.addEventListener('click', function (e) {
      var el = e.target.closest('[data-st], [data-pick]');
      if (el) pickState(el.getAttribute('data-pick') || el.getAttribute('data-st'), true);
    });
  }
  window.addEventListener('hashchange', function () {
    var h = location.hash.slice(1);
    if (names[h]) pickState(h, true);
  });
})();
