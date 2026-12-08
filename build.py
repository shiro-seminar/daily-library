"""Build the lecture-only static archive: python build.py."""
import html
import json
import re
import shutil
from pathlib import Path
import mistune

ROOT = Path(__file__).resolve().parent
render_markdown = mistune.create_markdown(escape=True, plugins=['table', 'strikethrough', 'url'])
esc = html.escape

def load_entries(root):
    entries = json.loads((root/'catalog.json').read_text('utf-8'))
    for e in entries:
        e.update(available=False, body='')
    for path in sorted((root/'lectures').glob('*.md')):
        parts = path.read_text('utf-8').split('---', 2)
        if len(parts)!=3 or parts[0].strip():
            raise ValueError(f'Invalid front matter: {path.name}')
        e = json.loads(parts[1])
        e.update(available=True, body=parts[2].strip())
        if not e['body']:
            raise ValueError(f'Empty lecture: {path.name}')
        entries.append(e)
    ids=set()
    for e in entries:
        if not isinstance(e['id'],int) or isinstance(e['id'],bool) or e['id']<1:
            raise ValueError('Invalid lecture ID')
        if e['id'] in ids:
            raise ValueError(f'Duplicate lecture ID: {e["id"]}')
        ids.add(e['id'])
        if 'minutes' in e and (type(e['minutes']) is not int or e['minutes'] <= 0):
            raise ValueError('minutes must be a positive integer')
        for field in ('title','field','category'):
            if not isinstance(e.get(field),str) or not e[field].strip():
                raise ValueError(f'Missing {field}: {e["id"]}')
        if not isinstance(e.get('keywords'),list) or not all(isinstance(k,str) for k in e['keywords']):
            raise ValueError('keywords must be a list of strings')
        e['url']=f'lectures/{e["id"]:03d}.html'
    return sorted(entries,key=lambda e:e['id'])

def shell(title, content, prefix='', script=False):
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="毎日ひとつ、未知の世界へ。人文・社会・自然科学を横断する教養講義アーカイブ。">
<title>{esc(title)} | The Daily Library</title><link rel="stylesheet" href="{prefix}assets/site.css">
{'<script defer src="assets/archive.js"></script>' if script else ''}</head>
<body><a class="skip" href="#main">本文へ移動</a><header class="site-header"><a class="brand" href="{prefix}index.html"><span class="brand-mark" aria-hidden="true">DL</span>The Daily Library</a><nav aria-label="メイン"><a href="{prefix}index.html#archive">講義一覧</a><a href="{prefix}index.html#search">検索</a></nav></header>
{content}<footer><span>The Daily Library</span><p>毎日ひとつ、未知の世界へ。</p><a href="{prefix}index.html#archive">講義一覧に戻る</a></footer></body></html>'''

def card(e):
    state='本文を読む' if e['available'] else '索引のみ'
    date=esc(e.get('date') or '日付未確認')
    return f'''<li class="lecture-card" data-id="{e['id']}"><div class="card-top"><span>第{e['id']:02d}回</span><span class="status {'ready' if e['available'] else ''}">{state}</span></div><p class="field">{esc(e['field'])}</p><h3><a href="{e['url']}">{esc(e['title'])}</a></h3><p class="keywords">{' · '.join(esc(k) for k in e['keywords'][:4])}</p><p class="card-date">{date}</p></li>'''

def article(e, entries, position):
    prefix='../'
    body=render_markdown(e['body']) if e['available'] else '<div class="empty-article"><h2>本文は未収録です</h2><p>この回は配信履歴の索引のみを掲載しています。本文を取得・確認してから追加します。</p></div>'
    toc=[]
    def heading(m):
        number=len(toc)+1
        label=re.sub('<[^>]+>','',m[2])
        toc.append(f'<li><a href="#section-{number}">{label}</a></li>')
        return f'<h{m[1]} id="section-{number}">{m[2]}</h{m[1]}>'
    body=re.sub(r'<h([23])>(.*?)</h\1>',heading,body)
    body=body.replace('<table>','<div class="table-scroll" role="region" aria-label="講義の表" tabindex="0"><table>').replace('</table>','</table></div>')
    body=body.replace('<img ', '<img loading="lazy" decoding="async" ')
    nav=[]
    for label,index in [('前の講義',position-1),('次の講義',position+1)]:
        if 0<=index<len(entries):
            neighbor=entries[index]
            suffix='（索引のみ）' if not neighbor['available'] else ''
            nav.append(f'<a href="{neighbor["id"]:03d}.html"><span>{label} · 第{neighbor["id"]}回{suffix}</span><strong>{esc(neighbor["title"])}</strong></a>')
        else:
            nav.append(f'<div class="nav-end">{"最初の講義です" if index<0 else "最新の講義です"}</div>')
    note=f'<details class="migration-note"><summary>収録範囲について</summary><p>{esc(e["note"])}</p></details>' if e.get('note') else ''
    content=f'''<main id="main" class="article-layout"><a class="back-link" href="../index.html#archive">すべての講義</a><header class="article-header"><p class="eyebrow">第{e['id']:02d}回 · {esc(e['category'])}</p><h1>{esc(e['title'])}</h1><p class="article-meta">{esc(e['field'])} <span>／</span> {esc(e.get('date') or '配信日未確認')}{' ／ 約'+str(e['minutes'])+'分' if e.get('minutes') else ''}</p></header>{note}<div class="reading-layout"><aside class="toc"><details open><summary>この講義の内容</summary><ol>{''.join(toc) if toc else '<li>配信履歴の索引</li>'}</ol></details></aside><div><article class="prose">{body}</article><section class="tags" aria-label="キーワード">{''.join('<span>'+esc(k)+'</span>' for k in e['keywords'])}</section><nav class="article-nav" aria-label="前後の講義">{''.join(nav)}</nav></div></div></main>'''
    return shell(e['title'],content,prefix)

def build_site(root=ROOT, out=None):
    root=Path(root);out=Path(out) if out else root/'dist'
    entries=load_entries(root)
    if not entries: raise ValueError('No lectures')
    available=[e for e in entries if e['available']]
    out.mkdir(parents=True,exist_ok=True)
    (out/'lectures').mkdir(exist_ok=True)
    # Only this generated directory is cleared; removed articles must not remain public.
    for old in (out/'lectures').glob('*.html'):old.unlink()
    shutil.copytree(root/'assets',out/'assets',dirs_exist_ok=True)
    latest=available[-1] if available else entries[-1]
    hero=f'''<section class="hero"><div class="hero-intro"><p class="eyebrow">THE DAILY LIBRARY / 教養講義アーカイブ</p><h1>毎日ひとつ、<br>未知の世界へ。</h1><p>ひとつの問いから、学問の奥へ。<br>歴史も、科学も、まだ知らない世界も。</p><div class="stats"><span><strong>{len(entries)}</strong> 回の記録</span><span><strong>{len(available)}</strong> 回の本文を収録</span></div></div><div class="featured"><div class="featured-top"><span>最新の講義</span><span>第{latest['id']:02d}回</span></div><p>{esc(latest['field'])}</p><h2><a href="{latest['url']}">{esc(latest['title'])}</a></h2><p class="paper">{esc(latest.get('paper',''))}</p><a class="read-button" href="{latest['url']}">{'講義を読む' if latest['available'] else '索引を見る'}</a><p class="featured-date">{esc(latest.get('date') or '')}</p></div></section>'''
    categories=sorted(set(e['category'] for e in entries))
    options=''.join(f'<option>{esc(c)}</option>' for c in categories)
    content=f'''<main id="main">{hero}<section id="archive" class="archive"><div class="section-title"><div><p class="eyebrow">EXPLORE THE ARCHIVE</p><h2>知識の本棚</h2></div><p>気になる問いから、読み始める。</p></div><form id="filters" role="search"><div class="search-box"><label for="search">キーワードで探す</label><input id="search" name="q" type="search" placeholder="タイトル・分野・用語・回数" autocomplete="off"></div><div><label for="category">分野</label><select id="category" name="category"><option value="">すべての分野</option>{options}</select></div><div><label for="availability">収録状況</label><select id="availability" name="availability"><option value="">すべて</option><option value="available">本文あり</option><option value="index">索引のみ</option></select></div><div><label for="sort">並び順</label><select id="sort" name="sort"><option value="desc">新しい回から</option><option value="asc">古い回から</option></select></div><button type="reset" class="reset">クリア</button></form><div class="results-meta"><p id="result-count" role="status" aria-live="polite">{len(entries)} 件の講義</p><p>本文未収録の回は、索引のみ掲載しています。</p></div><p id="search-error" hidden role="alert"></p><noscript><p>検索には JavaScript が必要です。以下の一覧からすべての講義を選べます。</p></noscript><ul id="lecture-list" class="lecture-grid">{''.join(card(e) for e in reversed(entries))}</ul><div id="no-results" hidden><h3>一致する講義がありません</h3><p>別の言葉で検索するか、条件をクリアしてください。</p></div></section></main>'''
    (out/'index.html').write_text(shell('教養講義アーカイブ',content,script=True),'utf-8')
    for position,e in enumerate(entries):
        (out/e['url']).write_text(article(e,entries,position),'utf-8')
    search=[]
    for e in entries:
        search.append({**{k:v for k,v in e.items() if k not in ('body','note')},'text':re.sub(r'<[^>]+>',' ',render_markdown(e['body']))})
    (out/'search.json').write_text(json.dumps(search,ensure_ascii=False),'utf-8')
    (out/'.nojekyll').touch()
    return entries

if __name__=='__main__':
    result=build_site()
    print(f'Built {len(result)} lectures ({sum(e["available"] for e in result)} with body) into dist/')
