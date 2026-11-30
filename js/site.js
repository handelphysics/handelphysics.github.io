/* handelphysics.com — share basket + edit mode (edit mode only appears in a browser that was set up
   with the editor link). No external requests are made by this file. */
(function () {
  var base = (document.currentScript && document.currentScript.src || '').replace(/js\/site\.js.*$/, '');
  var SITE = 'https://handelphysics.com/';
  var EDITOR = 'studio-h1rzeyp9f4/';
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { return null; } }

  var css = document.createElement('style');
  css.textContent =
    '.pick{width:1.05rem;height:1.05rem;vertical-align:-2px;margin-right:.25rem;cursor:pointer;accent-color:#2c3e50}' +
    'a.ptitle{color:inherit;text-decoration:none}a.ptitle:hover{color:var(--secondary-color,#3498db);text-decoration:underline}' +
    '#sharebar{position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:999;background:#2c3e50;color:#fff;' +
    'border-radius:10px;padding:.6rem .8rem;box-shadow:0 6px 24px rgba(0,0,0,.25);display:none;gap:.5rem;align-items:center;' +
    'font:15px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;max-width:calc(100vw - 32px);flex-wrap:wrap}' +
    '#sharebar button{font:inherit;border:0;border-radius:6px;padding:.4rem .8rem;cursor:pointer;background:#fff;color:#2c3e50}' +
    '#sharebar button.x{background:transparent;color:#cfd6dd}' +
    '#editfab{position:fixed;right:16px;bottom:16px;z-index:998;background:#e8590c;color:#fff;border-radius:999px;padding:.7rem 1.1rem;' +
    'font:600 16px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;text-decoration:none;box-shadow:0 4px 16px rgba(0,0,0,.25)}' +
    'a.editlink{font-size:.8rem;margin-left:.5rem;color:#e8590c;font-weight:600;text-decoration:none;white-space:nowrap}' +
    '@media print{#sharebar,#editfab,.pick,.editlink{display:none!important}}';
  document.head.appendChild(css);

  /* ---------- share basket ---------- */
  var KEY = 'hp-share';
  function load() { try { return JSON.parse(store(KEY) || '{}') || {}; } catch (e) { return {}; } }
  var picked = load();
  var bar = document.createElement('div');
  bar.id = 'sharebar';
  bar.innerHTML = '<span id="sharecount"></span><button id="sharemail">Email these</button>' +
    '<button id="sharecopy">Copy links</button><button class="x" id="shareclear" title="Clear selection">Clear</button>';
  document.body.appendChild(bar);
  function lines() {
    return Object.keys(picked).map(function (n) {
      var p = picked[n];
      return '#' + n + ' ' + p.t + '\n' + (p.f ? SITE + encodeURI(p.f) : SITE + 'p/' + n + '.html');
    });
  }
  function render() {
    var n = Object.keys(picked).length;
    bar.style.display = n ? 'flex' : 'none';
    document.getElementById('sharecount').textContent = n + ' paper' + (n === 1 ? '' : 's') + ' selected';
    document.querySelectorAll('.pick').forEach(function (c) { c.checked = !!picked[c.dataset.n]; });
  }
  document.addEventListener('change', function (e) {
    var c = e.target;
    if (!c.classList || !c.classList.contains('pick')) return;
    if (c.checked) picked[c.dataset.n] = { t: c.dataset.t, f: c.dataset.f }; else delete picked[c.dataset.n];
    store(KEY, JSON.stringify(picked)); render();
  });
  document.addEventListener('click', function (e) { if (e.target.classList && e.target.classList.contains('pick')) e.stopPropagation(); }, true);
  document.getElementById('sharemail').onclick = function () {
    var body = 'Here are the papers:\n\n' + lines().join('\n\n') + '\n\nMore papers: ' + SITE;
    location.href = 'mailto:?subject=' + encodeURIComponent('Papers by P.H. Handel') + '&body=' + encodeURIComponent(body);
  };
  document.getElementById('sharecopy').onclick = function () {
    var t = lines().join('\n\n'), b = this;
    (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
      b.textContent = 'Copied ✓'; setTimeout(function () { b.textContent = 'Copy links'; }, 1500);
    }, function () { window.prompt('Copy these links:', t); });
  };
  document.getElementById('shareclear').onclick = function () { picked = {}; store(KEY, null); render(); };
  window.addEventListener('storage', function (e) { if (e.key === KEY) { picked = load(); render(); } });
  render();

  /* ---------- edit mode (only in a browser set up with the editor link) ---------- */
  if (!store('hp-editor-token')) return;
  var fab = document.createElement('a');
  fab.id = 'editfab'; fab.href = base + EDITOR; fab.textContent = '✏️ Edit site';
  document.body.appendChild(fab);
  var page = location.pathname.split('/').pop().replace('.html', '');
  if (page && page !== 'index' && page !== 'papers' && !/^\d/.test(page) && document.querySelector('.focus-header')) {
    var h = document.querySelector('.focus-header h2');
    if (h) { var a = document.createElement('a'); a.className = 'editlink'; a.href = base + EDITOR + '#section=' + page; a.textContent = '✏️ Edit section'; h.appendChild(a); }
  }
  document.querySelectorAll('.pick').forEach(function (c) {
    var host = c.closest('tr') ? c.closest('tr').querySelector('td:nth-child(2)') : (c.closest('.paper-item') || {}).querySelector && c.closest('.paper-item').querySelector('.paper-title');
    if (!host && document.querySelector('.pp h1')) host = document.querySelector('.pp h1');
    if (!host || host.querySelector('.editlink')) return;
    var a = document.createElement('a'); a.className = 'editlink'; a.href = base + EDITOR + '#paper=' + encodeURIComponent(c.dataset.n);
    a.textContent = '✏️ Edit'; host.appendChild(a);
  });
})();
