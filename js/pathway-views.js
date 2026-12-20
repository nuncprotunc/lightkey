/* Tiles / Step-by-step views for pathway pages.
   Builds an at-a-glance tile map from the steps already on the page
   (ol[data-pv]), so there is only one set of content to maintain.
   Without JavaScript the full step list shows as before. */
(function () {
  'use strict';
  var list = document.querySelector('ol[data-pv]');
  if (!list) return;
  var root = list.closest('[data-pv-root]') || list.parentNode;
  var KEY = 'lk-pathway-view';
  var steps = Array.prototype.slice.call(list.children).filter(function (li) {
    return li.querySelector('h3[id]');
  });
  if (!steps.length) return;

  function strandOf(li) {
    var m = (li.className || '').match(/\bs-(right|timeline|decision|keystone|process)\b/);
    return m ? m[1] : '';
  }
  // First sentence, or two when the first is very short ("Still disagree?")
  function firstSentence(t) {
    t = (t || '').replace(/\s+/g, ' ').trim();
    var parts = t.match(/[^.?!]+[.?!]+(\s|$)/g) || [t];
    var out = parts[0].trim();
    if (out.length < 45 && parts[1]) out += ' ' + parts[1].trim();
    return out;
  }

  // The switch (styled in css/pathway.css)
  var wrap = document.createElement('div');
  wrap.className = 'pv-switch-wrap';
  wrap.innerHTML =
    '<span class="pv-switch-label" id="pv-switch-label">View as</span>' +
    '<div class="pv-switch" role="radiogroup" aria-labelledby="pv-switch-label">' +
    '<input type="radio" name="pv-view" id="pv-v-tiles" value="tiles"><label for="pv-v-tiles">Tiles</label>' +
    '<input type="radio" name="pv-view" id="pv-v-steps" value="steps"><label for="pv-v-steps">Step-by-step</label>' +
    '</div>';

  // The tiles
  var tiles = document.createElement('ol');
  tiles.className = 'pv-tiles';
  tiles.setAttribute('aria-label', 'Steps at a glance. Choose a step to read it in full.');
  // The words of a heading or sentence as shown now. A place can word a step its
  // own way (spans marked data-s / data-xs, shown and hidden by CSS for the place
  // chosen), so read only what is displayed, and leave out screen-reader-only text.
  function shownText(el) {
    if (!el) return '';
    var out = '';
    Array.prototype.forEach.call(el.childNodes, function (n) {
      if (n.nodeType === 3) { out += n.textContent; return; }
      if (n.nodeType !== 1 || n.classList.contains('visually-hidden')) return;
      if (getComputedStyle(n).display === 'none') return;
      out += n.textContent;
    });
    return out.replace(/\s+/g, ' ').trim();
  }
  var retitle = [];
  steps.forEach(function (li, i) {
    var h3 = li.querySelector('h3[id]');
    var text = li.querySelector('[class$="step__text"]');
    var tag = li.querySelector('[class$="-tag"]');
    var icon = li.querySelector('svg');
    var s = strandOf(li);
    var item = document.createElement('li');
    var a = document.createElement('a');
    a.className = 'pv-tile' + (s ? ' s-' + s : '');
    a.href = '#' + h3.id;
    a.innerHTML =
      '<span class="pv-tile__num"><span class="visually-hidden">Step </span>' + (i + 1) + '</span>' +
      '<span class="pv-tile__icon" aria-hidden="true"></span>' +
      '<span class="pv-tile__title"></span>' +
      '<span class="pv-tile__text"></span>' +
      (tag ? '<span class="pv-tile__tag"></span>' : '');
    var setWords = function () {
      a.querySelector('.pv-tile__title').textContent = shownText(h3);
      a.querySelector('.pv-tile__text').textContent = firstSentence(shownText(text));
    };
    setWords();
    retitle.push(setWords);
    if (tag) a.querySelector('.pv-tile__tag').textContent = tag.textContent.trim();
    if (icon) {
      var ic = icon.cloneNode(true);
      // keep only the marker that says which grid the icon was drawn on
      if (/\brv-icon--64\b/.test(ic.getAttribute('class') || '')) ic.setAttribute('class', 'pv-icon--64'); else ic.removeAttribute('class');
      a.querySelector('.pv-tile__icon').appendChild(ic);
    }
    a.addEventListener('click', function (e) {
      e.preventDefault();
      setView('steps', true);
      h3.setAttribute('tabindex', '-1');
      h3.scrollIntoView({ block: 'start' });
      h3.focus({ preventScroll: true });
      try { history.replaceState(null, '', '#' + h3.id); } catch (err) {}
    });
    var skip = document.createElement('span');
    skip.className = 'pv-tile__skip';
    skip.hidden = true;
    a.insertBefore(skip, a.querySelector('.pv-tile__tag'));
    item.appendChild(a);
    tiles.appendChild(item);
  });

  var legend = root.querySelector('[class$="-legend"]');
  (legend || list).parentNode.insertBefore(wrap, legend || list);
  // One row of controls: the print button joins the view switch (it stays where it was without JavaScript)
  var printBtn = document.querySelector('.lk-print-row > [data-lk-print]');
  if (printBtn) {
    var printRow = printBtn.parentNode;
    wrap.appendChild(printBtn);
    if (!printRow.children.length && printRow.parentNode) printRow.parentNode.removeChild(printRow);
  }
  list.parentNode.insertBefore(tiles, list);

  // Steps that don't happen in the chosen state or territory are dimmed and say where to go
  function markSkips() {
    var on = document.querySelector('input[name="jx"]:checked');
    var st = on ? on.value : '';
    steps.forEach(function (li, i) {
      var note = st ? li.querySelector('[data-s="' + st + '"][data-pv-skip]') : null;
      var a = tiles.children[i].firstChild;
      var tag = a.querySelector('.pv-tile__skip');
      a.classList.toggle('is-skipped', !!note);
      tag.hidden = !note;
      tag.textContent = note ? note.getAttribute('data-pv-skip') : '';
    });
  }
  document.addEventListener('change', function (e) {
    if (e.target && e.target.name === 'jx') { markSkips(); retitle.forEach(function (f) { f(); }); }
  });
  markSkips();

  function setView(v, remember) {
    root.setAttribute('data-pv-view', v);
    var r = document.getElementById(v === 'tiles' ? 'pv-v-tiles' : 'pv-v-steps');
    if (r) r.checked = true;
    if (remember) { try { sessionStorage.setItem(KEY, v); } catch (e) {} }
  }
  wrap.addEventListener('change', function (e) {
    if (e.target && e.target.name === 'pv-view') setView(e.target.value, true);
  });

  var start = 'tiles';
  try { start = sessionStorage.getItem(KEY) || 'tiles'; } catch (e) {}
  if (location.hash && list.querySelector(location.hash.replace(/[^#\w-]/g, ''))) start = 'steps';
  setView(start, false);
})();
