#!/usr/bin/env python3 -I
"""Build the public site from data/*.json + _templates/ into _site/.

    python3 -I _tools/build_site.py            # build into _site/
    python3 -I _tools/build_site.py --check    # build and report problems (missing files, etc.)

Full text for search is cached in data/text/<n>.txt (first line records the source file and size);
it's re-extracted only when a paper's main file changes. Extraction uses macOS PDFKit/textutil when
available, otherwise pdftotext / catdoc / docx-XML (GitHub Actions on Ubuntu).
"""
import datetime, html, json, os, re, shutil, subprocess, sys, urllib.parse, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_site')
SITE_URL = 'https://handelphysics.com/'
SKIP = {'.git', '.github', '_site', '_tools', '_templates', 'data', '.gitignore', 'README.md', 'CLAUDE.md', '.DS_Store'}
GENERATED = {'index.html', 'papers.html', 'sitemap.xml', 'js/search-index.json'}
STATIC_PAGES = ['search.html', 'QuantumBib.html', 'cv.htm', 'research.htm', 'synopsis.htm', 'handelp.html']
os.chdir(ROOT)

esc = lambda s: html.escape(str(s or ''), quote=True)
ALLOWED = r'(?:em|strong|i|b|sub|sup|br)'


def rich(s):
    """Escape everything, then re-allow a few harmless inline tags and plain <a href="http...">."""
    s = html.escape(html.unescape(str(s or '')), quote=False)
    s = re.sub(r'&lt;(/?' + ALLOWED + r')\s*/?&gt;', r'<\1>', s)
    s = re.sub(r'&lt;a href=(?:&quot;|")(https?://[^"&<>\s]+|[\w./%-]+)(?:&quot;|")(?: [^&]*)?&gt;(.*?)&lt;/a&gt;',
               r'<a href="\1" target="_blank" rel="noopener">\2</a>', s)
    return s


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', str(s or '')))).strip()


def href(path, prefix=''):
    if re.match(r'https?://', path):
        return esc(path)
    return esc(prefix + urllib.parse.quote(path))


def num_sort(p):
    m = re.match(r'(\d+)(.*)', p['n'])
    return (int(m.group(1)), m.group(2)) if m else (10**9, p['n'])


def fill(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace('{{' + k + '}}', v)
    left = re.findall(r'\{\{\w+\}\}', tpl)
    assert not left, left
    return tpl


def year_span(p):
    return f' <span class="yr">({p["year"]})</span>' if p.get('year') else ''


def authors_str(p):
    return ', '.join(p.get('authors') or [])


SUM_JS = ("var r=this.closest('tr');r.classList.toggle('open');var b=r.querySelector('.more');"
          "if(b)b.textContent=r.classList.contains('open')?'Show less':'Show more';")
ITEM_JS = ("var it=this.closest('.paper-item');it.classList.toggle('open');var b=it.querySelector('.paper-more');"
           "if(b)b.textContent=it.classList.contains('open')?'Show less':'Show more';")


def pick(p):
    first = p['files'][0]['path'] if p['files'] else ''
    return (f'<input type="checkbox" class="pick" aria-label="Select paper #{esc(p["n"])}" data-n="{esc(p["n"])}" '
            f'data-t="{esc(p["title"])}" data-f="{esc(first)}">')


# ---------------------------------------------------------------- full text cache
def extract(path):
    ext = path.lower().rsplit('.', 1)[-1]
    mac_pdf = os.path.join(ROOT, '_tools', 'pdf2txt')
    try:
        if ext == 'pdf':
            cmd = [mac_pdf, path] if os.path.exists(mac_pdf) else ['pdftotext', '-q', '-enc', 'UTF-8', path, '-']
            return subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
        if ext in ('doc', 'docx', 'rtf') and shutil.which('textutil'):
            return subprocess.run(['textutil', '-convert', 'txt', '-stdout', path], capture_output=True, text=True, timeout=120).stdout
        if ext == 'docx':
            with zipfile.ZipFile(path) as z:
                x = z.read('word/document.xml').decode('utf-8', 'replace')
            return html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'</w:p>', '\n', x)))
        if ext == 'doc' and shutil.which('catdoc'):
            return subprocess.run(['catdoc', '-w', path], capture_output=True, text=True, timeout=120).stdout
    except Exception as e:
        print('  ! could not read', path, e, file=sys.stderr)
    return ''


def clean(t, cap):
    t = ''.join(c if c.isprintable() else ' ' for c in t)
    toks = [w for w in t.split() if len(w) < 40 and sum(ch.isalnum() for ch in w) >= max(1, len(w) * 0.6)]
    return ' '.join(toks)[:cap]


def full_text(p):
    os.makedirs('data/text', exist_ok=True)
    cache = f'data/text/{p["n"]}.txt'
    for f in p['files']:
        path = f['path']
        if path.startswith('http') or not os.path.exists(path):
            continue
        sig = f'#src {path} {os.path.getsize(path)}'
        if os.path.exists(cache):
            head, _, body = open(cache, encoding='utf-8').read().partition('\n')
            if head == sig:
                return body
        body = clean(extract(path), 40000)
        if body:
            print(f'  extracted #{p["n"]}: {len(body)} chars')
            open(cache, 'w', encoding='utf-8').write(sig + '\n' + body)
            return body
    return ''


# ---------------------------------------------------------------- renderers
def scripts(prefix=''):
    return f'<script src="{prefix}js/site.js" defer></script>'


def paper_row(p):
    links = ' &middot; '.join(f'<a href="{href(f["path"])}" target="_blank" rel="noopener">{esc(f["label"])}</a>'
                              for f in p['files'])
    head = (f'      <tr class="hd" id="p{esc(p["n"])}" data-n="{esc(re.match(r"[0-9]*", p["n"]).group(0))}" '
            f'data-y="{p.get("year") or ""}"><td class="n">{pick(p)} #{esc(p["n"])}</td>'
            f'<td><a class="ptitle" href="p/{esc(p["n"])}.html">{esc(p["title"])}</a>{year_span(p)}</td>'
            f'<td class="lk">{links}</td></tr>\n')
    if p.get('summary'):
        sm = (f'      <tr class="sm"><td></td><td colspan="2"><div class="sum" onclick="{SUM_JS}">{rich(p["summary"])}</div>'
              f'<button class="more" onclick="{SUM_JS.replace("this.closest", "this.closest")}">Show more</button></td></tr>\n')
    else:
        sm = '      <tr class="sm none"><td></td><td colspan="2">No summary on file.</td></tr>\n'
    return head + sm


def area_item(p, prefix=''):
    style = ' style="background-color: #fff3cd;"' if p.get('highlight') else ''
    venue = esc(p.get('venue'))
    if p.get('doi'):
        venue += f' &middot; <a href="https://doi.org/{esc(p["doi"])}" target="_blank" rel="noopener">doi:{esc(p["doi"])}</a>'
    out = [f'            <div class="paper-item"{style}>',
           f'                <span class="paper-number">{pick(p)} #{esc(p["n"])}</span>',
           f'                <div class="paper-title"><a class="ptitle" href="p/{esc(p["n"])}.html">{esc(p["title"])}</a>{year_span(p)}</div>']
    if p.get('authors'):
        out.append(f'                <div class="paper-authors">{esc(authors_str(p))}</div>')
    if venue:
        out.append(f'                <div class="paper-venue">{venue}</div>')
    if p.get('summary'):
        out.append(f'                <div class="paper-summary" onclick="{ITEM_JS}">{rich(p["summary"])}</div>')
        out.append(f'                <button class="paper-more" onclick="{ITEM_JS}">Show more</button>')
    links = [(f['path'], f['label']) for f in p['files']] + ([(p['url'], p.get('url_label') or 'Publisher')] if p.get('url') else [])
    if not links:
        out += ['                <div class="paper-links">',
                f'                    <a href="https://scholar.google.com/scholar?q={urllib.parse.quote(p["title"])}" class="summary-link" target="_blank" rel="noopener">Find paper →</a>',
                '                </div>']
    if links:
        out.append('                <div class="paper-links">')
        out += [f'                    <a href="{href(u)}" class="paper-link" target="_blank" rel="noopener">{esc(l)}</a>' for u, l in links]
        out.append('                </div>')
    out.append('            </div>\n')
    return '\n'.join(out)


def paper_page(p, areas):
    a = authors_str(p)
    metas = [f'<meta name="citation_title" content="{esc(p["title"])}">']
    metas += [f'<meta name="citation_author" content="{esc(x)}">' for x in p.get('authors') or []]
    if p.get('year'):
        metas.append(f'<meta name="citation_publication_date" content="{p["year"]}">')
    if p.get('venue'):
        metas.append(f'<meta name="citation_journal_title" content="{esc(plain(p["venue"])[:200])}">')
    if p.get('doi'):
        metas.append(f'<meta name="citation_doi" content="{esc(p["doi"])}">')
    pdf = next((f['path'] for f in p['files'] if f['path'].lower().endswith('.pdf') and not f['path'].startswith('http')), '')
    if pdf:
        metas.append(f'<meta name="citation_pdf_url" content="{SITE_URL}{urllib.parse.quote(pdf)}">')
    desc = plain(p.get('summary'))[:300] or f'{p["title"]} by {a}'
    files = ''.join(f'<a href="{href(f["path"], "../")}" class="paper-link" target="_blank" rel="noopener">{esc(f["label"])}</a>'
                    for f in p['files'])
    if p.get('url'):
        files += f'<a href="{esc(p["url"])}" class="paper-link" target="_blank" rel="noopener">{esc(p.get("url_label") or "Publisher")}</a>'
    topics = ', '.join(f'<a href="../{esc(x["slug"])}.html">{esc(x["title"])}</a>' for x in areas if x['slug'] in p.get('topics', []))
    first = a.split(',')[0].split()[-1] if a else 'Handel'
    key = re.sub(r'\W', '', first) + str(p.get('year') or '') + re.sub(r'\W', '', p['n'])
    bib = (f'@article{{{key},\n  title = {{{p["title"]}}},\n  author = {{{" and ".join(p.get("authors") or [])}}},\n'
           f'  year = {{{p.get("year") or ""}}},\n  journal = {{{plain(p.get("venue"))}}},\n'
           + (f'  doi = {{{p["doi"]}}},\n' if p.get('doi') else '') + f'  url = {{{SITE_URL}p/{p["n"]}.html}}\n}}')
    cite = f'{a} ({p.get("year") or "n.d."}). {p["title"]}. {plain(p.get("venue"))}' + (f' https://doi.org/{p["doi"]}' if p.get('doi') else '')
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(p["title"])} - P.H. Handel Research Archive</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE_URL}p/{esc(p["n"])}.html">
{chr(10).join(metas)}
<link rel="stylesheet" href="../css/styles.css">
<style>
 .pp{{max-width:860px;margin:2rem auto;padding:0 1.25rem 3rem}} .pp h1{{color:var(--primary-color);font-size:1.6rem;line-height:1.3;margin:.5rem 0}}
 .pp .meta{{color:#555;margin:.2rem 0}} .pp .sum{{line-height:1.7;margin:1.2rem 0;color:#333}} .pp .files{{margin:1rem 0}}
 .pp details{{margin-top:1.5rem}} .pp pre{{white-space:pre-wrap;background:#f6f8fa;padding:.8rem;border-radius:6px;font-size:.85rem}}
 .pp .tools button{{font:inherit;font-size:.85rem;padding:.35rem .7rem;margin-right:.4rem;cursor:pointer;border:1px solid #cfd6dd;background:#fff;border-radius:5px}}
</style>
</head>
<body>
<div class="pp">
  <a class="backlink" href="../papers.html">&larr; All publications</a>
  <div class="meta">Paper #{esc(p["n"])}{(" &middot; " + str(p["year"])) if p.get("year") else ""}</div>
  <h1>{esc(p["title"])}</h1>
  <div class="meta">{esc(a)}</div>
  <div class="meta"><em>{esc(p.get("venue"))}</em>{(' &middot; <a href="https://doi.org/' + esc(p["doi"]) + '" target="_blank" rel="noopener">doi:' + esc(p["doi"]) + '</a>') if p.get("doi") else ""}</div>
  <div class="files">{files}</div>
  {('<div class="sum">' + rich(p["summary"]) + '</div>') if p.get("summary") else ""}
  {('<div class="meta">Research area: ' + topics + '</div>') if topics else ""}
  <div class="tools" style="margin-top:1rem">{pick(p)} <label style="font-size:.9rem">Add to share list</label></div>
  <details><summary>Cite this paper</summary>
    <p class="meta">Plain text</p><pre>{esc(cite)}</pre>
    <p class="meta">BibTeX</p><pre>{esc(bib)}</pre>
  </details>
</div>
{scripts("../")}
</body>
</html>
'''


# ---------------------------------------------------------------- build
def main():
    check = '--check' in sys.argv
    papers = json.load(open('data/papers.json', encoding='utf-8'))
    site = json.load(open('data/site.json', encoding='utf-8'))
    vis = sorted([p for p in papers if not p.get('hidden')], key=num_sort)
    areas = sorted(site['areas'], key=lambda a: a.get('order', 0))
    problems = []
    for p in vis:
        for f in p['files']:
            if not f['path'].startswith('http') and not os.path.exists(f['path']):
                problems.append(f'#{p["n"]}: missing file {f["path"]}')
        for t in p.get('topics', []):
            if t not in {a['slug'] for a in areas}:
                problems.append(f'#{p["n"]}: unknown section {t}')
    if len({p['n'] for p in papers}) != len(papers):
        problems.append('duplicate paper numbers')

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    area_slugs = {a['slug'] + '.html' for a in areas}
    for dirpath, dirnames, filenames in os.walk('.'):
        rel = os.path.relpath(dirpath, '.')
        top = rel.split(os.sep)[0]
        if top in SKIP or (rel == '.' and False):
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d not in SKIP and not (rel == '.' and d == 'p')]
        for fn in filenames:
            r = os.path.normpath(os.path.join(rel, fn))
            if fn in SKIP or r in GENERATED or r in area_slugs or fn.startswith('.!'):
                continue
            os.makedirs(os.path.join(OUT, os.path.dirname(r)), exist_ok=True)
            shutil.copy2(r, os.path.join(OUT, r))

    T = lambda n: open(f'_templates/{n}', encoding='utf-8').read()
    write = lambda r, s: (os.makedirs(os.path.dirname(os.path.join(OUT, r)) or OUT, exist_ok=True),
                          open(os.path.join(OUT, r), 'w', encoding='utf-8').write(s))
    # home
    cards = []
    for a in areas:
        count = a.get('card_count') or f'{sum(a["slug"] in p.get("topics", []) for p in vis)} Papers'
        cards.append(f'''
                <a href="{esc(a["slug"])}.html" class="focus-card">
                    <div class="focus-image">
                        <span>{esc(a.get("icon") or "📄")}</span>
                    </div>
                    <div class="focus-content">
                        <h3>{esc(a.get("card_title") or a["title"])}</h3>
                        <p>{rich(a.get("card_text"))}</p>
                        <span class="paper-count">{esc(count)}</span>
                    </div>
                </a>''')
    gap = ' style="margin-top: 1rem;"'
    intro = '\n'.join(f'            <p{gap if i else ""}>{rich(x)}</p>' for i, x in enumerate(site['intro']))
    write('index.html', fill(T('index.html'), META=esc(site.get('home_meta')), INTRO=intro, CARDS=''.join(cards), SCRIPTS=scripts()))
    # all publications
    arch = [p for p in vis if p.get('archive', True)]
    lead = (f'{sum(bool(p["files"]) for p in arch)} of {len(arch)} entries have a file, and '
            f'{sum(bool(p.get("summary")) for p in arch)}')
    write('papers.html', fill(T('papers.html'), LEAD=lead, ROWS=''.join(paper_row(p) for p in arch).rstrip('\n'), SCRIPTS=scripts()))
    # sections
    for a in areas:
        items = '\n'.join(area_item(p) for p in vis if a['slug'] in p.get('topics', []))
        desc = '\n\n'.join(f'                <p>{rich(x)}</p>' for x in a.get('description', []))
        write(a['slug'] + '.html', fill(T('area.html'), TITLE=esc(a['title']), PAGETITLE=esc(a.get('page_title') or a['title']),
                                        HEADING=esc(a.get('heading') or a['title']), LISTHEAD=esc(a.get('list_heading') or 'Key Publications'), META=esc(a.get('meta') or plain(' '.join(a.get('description', [])))[:250]),
                                        SLUG=esc(a['slug']), SUBTITLE=esc(a.get('subtitle')), DESCRIPTION=desc, ITEMS=items, SCRIPTS=scripts()))
    # paper pages
    for p in vis:
        write(f'p/{p["n"]}.html', paper_page(p, areas))
    # search index
    docs = []
    for p in arch:
        if not p['files']:
            continue
        docs.append(dict(k='paper', n=p['n'], t=p['title'], u=p['files'][0]['path'], s=plain(p.get('summary')),
                         x=full_text(p), y=p.get('year')))
    for r in ['index.html'] + [a['slug'] + '.html' for a in areas] + STATIC_PAGES[1:]:
        s = open(os.path.join(OUT, r), encoding='utf-8', errors='replace').read()
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        body = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', '', s)
        docs.append(dict(k='page', t=html.unescape(m.group(1)).strip() if m else r, u=r, s='',
                         x=clean(html.unescape(re.sub(r'<[^>]+>', ' ', body)), 60000)))
    write('js/search-index.json', json.dumps(docs, ensure_ascii=False, separators=(',', ':')))
    # sitemap
    today = datetime.date.today().isoformat()
    urls = [''] + ['papers.html'] + [a['slug'] + '.html' for a in areas] + STATIC_PAGES + [f'p/{p["n"]}.html' for p in vis]
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + ''.join(f'  <url><loc>{SITE_URL}{esc(u)}</loc><lastmod>{today}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    write('build.json', json.dumps({'commit': os.environ.get('GITHUB_SHA', 'local'), 'built': datetime.datetime.utcnow().isoformat() + 'Z'}))
    print(f'built {len(vis)} papers, {len(areas)} sections, {len(docs)} search docs -> _site/')
    for x in problems:
        print('PROBLEM:', x)
    if check and problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
