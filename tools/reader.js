'use strict';
const byId = id => document.getElementById(id);
const data = JSON.parse(byId('book-data').textContent);
const files = JSON.parse(byId('files').textContent);
const route = [...byId('route').querySelectorAll('a')].map(link => link.hash.slice(1));
const all = data.map(page => page.id);
const titles = new Map(data.map(page => [page.id, page.title]));
const side = document.querySelector('.sidebar');
const results = byId('search-results');
const search = byId('search');
const evidence = byId('evidence');
let guided = true;
let current = route[0];

for (const table of document.querySelectorAll('table')) {
  const wrap = document.createElement('div');
  wrap.className = 'table-scroll';
  table.replaceWith(wrap);
  wrap.append(table);
}

function setMenu(open) {
  side.classList.toggle('open', open);
  byId('overlay').classList.toggle('show', open);
  byId('menu').setAttribute('aria-expanded', String(open));
}

function navigation() {
  const ids = guided ? route : all;
  const position = ids.indexOf(current);
  byId('route').hidden = !guided;
  byId('all').hidden = guided;
  byId('guided').setAttribute('aria-pressed', String(guided));
  byId('full').setAttribute('aria-pressed', String(!guided));
  for (const link of document.querySelectorAll('.toc-link')) {
    const active = link.hash === '#' + current;
    link.classList.toggle('active', active);
    if (active) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  for (const [key, target] of [['prev', ids[position - 1]], ['next', ids[position + 1]]]) {
    const link = byId(key);
    link.style.visibility = target ? 'visible' : 'hidden';
    if (!target) {
      link.removeAttribute('href');
      continue;
    }
    link.href = '#' + target;
    link.textContent = key === 'prev' ? '← ' + titles.get(target) : titles.get(target) + ' →';
  }
  byId('progress').textContent = (guided ? '主线 ' : '全书 ') + (position + 1) + ' / ' + ids.length;
  const active = side.querySelector('nav:not([hidden]) .active');
  if (active) active.scrollIntoView({block: 'nearest'});
}

function show() {
  let id = location.hash.slice(1);
  try { id = decodeURIComponent(id); } catch { id = ''; }
  const target = byId(id)?.closest('.chapter') ? byId(id) : byId(route[0]);
  const page = target.closest('.chapter');
  current = page.id;
  if (!route.includes(current)) guided = false;
  for (const item of document.querySelectorAll('.chapter')) item.hidden = item !== page;
  results.hidden = true;
  search.value = '';
  document.querySelector('.reader-footer').hidden = false;
  document.title = current === route[0] ? titles.get(current) : titles.get(current) + ' · 大模型部署知识体系';
  setMenu(false);
  navigation();
  requestAnimationFrame(() => {
    if (target === page) window.scrollTo(0, 0);
    else target.scrollIntoView({block: 'start'});
  });
}

byId('menu').onclick = () => setMenu(!side.classList.contains('open'));
byId('overlay').onclick = () => setMenu(false);
byId('full').onclick = () => { guided = false; navigation(); };
byId('guided').onclick = () => {
  guided = true;
  if (!route.includes(current)) location.hash = route[0];
  else navigation();
};
window.addEventListener('hashchange', show);
document.addEventListener('click', event => {
  const link = event.target.closest('a');
  if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const key = link.dataset.evidence;
  if (key && Object.hasOwn(files, key)) {
    event.preventDefault();
    byId('file-title').textContent = key.replace('practice/first-service/', '');
    const raw = files[key];
    byId('file-content').textContent = key.endsWith('.jsonl')
      ? raw.trim().split('\n').map(line => JSON.stringify(JSON.parse(line), null, 2)).join('\n\n')
      : raw;
    evidence.showModal();
    byId('file-content').scrollTop = 0;
  } else if (link.getAttribute('href')?.startsWith('#') && link.hash === location.hash) {
    event.preventDefault();
    show();
  }
});
byId('dismiss').onclick = () => evidence.close();
evidence.addEventListener('click', event => {
  if (event.target === evidence) evidence.close();
});
search.addEventListener('input', () => {
  const query = search.value.trim().toLowerCase();
  if (!query) { show(); search.focus(); return; }
  byId(current).hidden = true;
  document.querySelector('.reader-footer').hidden = true;
  results.hidden = false;
  results.replaceChildren();
  const matches = data.filter(d => d.text.toLowerCase().includes(query));
  const title = document.createElement('h1');
  title.textContent = '全文搜索 · ' + matches.length + ' 章';
  results.append(title);
  for (const page of matches) {
    const link = document.createElement('a');
    link.className = 'search-card';
    link.href = '#' + page.id;
    const heading = document.createElement('strong');
    heading.textContent = page.title;
    const excerpt = document.createElement('p');
    const at = page.text.toLowerCase().indexOf(query);
    const start = Math.max(0, at - 38);
    const mark = document.createElement('mark');
    mark.textContent = page.text.slice(at, at + query.length);
    excerpt.append(page.text.slice(start, at), mark, page.text.slice(at + query.length, at + query.length + 98));
    link.append(heading, excerpt);
    results.append(link);
  }
  window.scrollTo(0, 0);
});
search.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.isComposing) {
    setMenu(false);
    results.querySelector('a')?.focus();
  }
});
document.addEventListener('keydown', event => {
  if (evidence.open || event.isComposing || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === 'Escape') { setMenu(false); if (!results.hidden) show(); return; }
  if (event.target.matches('input,textarea,button') || !results.hidden) return;
  if (event.target.closest('pre,.table-scroll')) return;
  const key = {ArrowLeft: 'prev', ArrowRight: 'next'}[event.key];
  if (key && byId(key).hash) location.hash = byId(key).hash;
});
show();
