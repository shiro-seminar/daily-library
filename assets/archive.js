/* Search stays in the browser; no tracking, accounts, or remote API. */
(function () {
  'use strict';
  const normalize = value => String(value).normalize('NFKC').toLocaleLowerCase('ja').trim();
  function matches(entry, query, category, availability) {
    const haystack = normalize([entry.title, entry.field, entry.category, ...entry.keywords, entry.text, `第${entry.id}回`, entry.id].join(' '));
    return (!category || entry.category === category) &&
      (!availability || entry.available === (availability === 'available')) &&
      normalize(query).split(/\s+/).filter(Boolean).every(word => haystack.includes(word));
  }
  if (typeof module !== 'undefined') module.exports = { normalize, matches };
  if (typeof document === 'undefined') return;
  const form = document.querySelector('#filters');
  const list = document.querySelector('#lecture-list');
  const count = document.querySelector('#result-count');
  const controls = ['search', 'category', 'availability', 'sort'].map(id => document.getElementById(id));
  const cards = new Map([...list.children].map(card => [Number(card.dataset.id), card]));
  let entries = null;
  function update() {
    if (!entries) return;
    const [search, category, availability, sort] = controls.map(control => control.value);
    const ordered = [...entries].sort((a,b) => sort === 'asc' ? a.id-b.id : b.id-a.id);
    let found = 0;
    for (const entry of ordered) {
      const card = cards.get(entry.id);
      card.hidden = !matches(entry, search, category, availability);
      if (!card.hidden) found++;
      list.append(card);
    }
    count.textContent = `${found} 件の講義`;
    document.querySelector('#no-results').hidden = found !== 0;
    const params = new URLSearchParams();
    controls.forEach(control => { if (control.value && !(control.name === 'sort' && control.value === 'desc')) params.set(control.name, control.value); });
    history.replaceState(null, '', location.pathname + (params.size ? '?' + params : '') + location.hash);
  }
  const params = new URLSearchParams(location.search);
  for (const control of controls) if (params.has(control.name)) control.value = params.get(control.name);
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('input', update);
  form.addEventListener('change', update);
  form.addEventListener('reset', () => setTimeout(update, 0));
  fetch('search.json').then(response => {
    if (!response.ok) throw new Error('Search unavailable');
    return response.json();
  }).then(data => { entries = data; update(); }).catch(() => {
    const error = document.querySelector('#search-error');
    error.textContent = '検索データを読み込めませんでした。ページを再読み込みしてください。講義は下の一覧から読めます。';
    error.hidden = false;
    controls.forEach(control => control.disabled = true);
  });
})();
