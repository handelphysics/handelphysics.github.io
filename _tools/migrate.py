#!/usr/bin/env python3 -I
"""One-time migration: current hand-written HTML -> data/papers.json + data/site.json.

Run:  python3 -I _tools/migrate.py [path/to/IntegralList-PFH.txt]
"""
import html, json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
if os.path.exists('data/papers.json') and '--i-really-mean-it' not in sys.argv:
    sys.exit('STOP: data/papers.json already exists. This one-time migration would overwrite every change made\n'
             'in the website editor since. Edit data/*.json directly instead.')
MASTER = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/Desktop/Personal/PapiPapers/IntegralList-PFH.txt')
TOPIC_PAGES = ['quantum-1f-noise', 'gan-devices', 'atmospheric-physics', 'sensors', 'oscillators',
               'nanotechnology', 'astrophysics-cosmology']


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()


def inner_html(s):
    """Keep simple inline formatting (em/strong/sub/sup/a), drop the rest."""
    s = re.sub(r'<(?!/?(?:em|strong|i|b|sub|sup|a)\b)[^>]+>', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def key(n):
    return n.strip().lstrip('#').rstrip('_')


def num_sort(n):
    m = re.match(r'(\d+)(.*)', n)
    return (int(m.group(1)), m.group(2)) if m else (10**9, n)


# ---------- master list (authors / venue / year) ----------
master = {}
if os.path.exists(MASTER):
    t = open(MASTER, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'^\s{2,}(\d+[a-z]?)\.\s+(.*?)(?=^\s{2,}\d+[a-z]?\.\s|\Z)', t, re.M | re.S):
        master[m.group(1)] = ' '.join(m.group(2).split())


def split_master(e):
    """'A, B and C: "Title", Venue...' -> (authors[], title, venue)."""
    m = re.match(r'(.{3,200}?)[:.,]\s*[“"](.+?)[”"],?\s*(.*)', e)
    if not m:
        return [], '', ''
    auth = re.split(r',\s*(?:and\s+)?|\s+and\s+|\s*&\s*', m.group(1).strip())
    auth = [a.strip() for a in auth if a.strip() and len(a.strip()) < 40]
    # "Handel, P. H., Morkoc, H." -> rejoin "Last" + "Initials" pairs
    out = []
    for a in auth:
        if out and re.fullmatch(r'(?:[A-Z][a-z]?\.?\s*-?){1,3}', a) and ' ' not in out[-1].strip():
            out[-1] = a.strip() + ' ' + out[-1].strip()
        else:
            out.append(a)
    return [a.rstrip(',').strip() for a in out], m.group(2).strip().rstrip(','), m.group(3).strip()


papers = {}


def P(n):
    k = key(n)
    if k not in papers:
        papers[k] = dict(n=k, folder='', title='', year=None, authors=[], venue='', doi='', url='',
                         summary='', files=[], topics=[], highlight=False, archive=False, hidden=False)
    return papers[k]


# ---------- papers.html ----------
src = open('papers.html', encoding='utf-8').read()
rows = re.findall(r'<tr class="hd" id="p\w+" data-n="\w+" data-y="(\d*)"><td class="n">#(\w+)</td>'
                  r'<td>(.*?)</td><td class="lk">(.*?)</td></tr>\s*'
                  r'<tr class="(sm[^"]*)"><td></td><td colspan="2">(.*?)</td></tr>', src, re.S)
for y, n, title, links, smcls, summ in rows:
    p = P(n)
    p['folder'] = n
    p['archive'] = True
    p['title'] = text(re.sub(r'<span class="yr">.*?</span>', '', title)).rstrip(',;:').strip()
    p['year'] = int(y) if y else None
    for href, label in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', links):
        p['files'].append(dict(label=text(label), path=urllib.parse.unquote(html.unescape(href))))
    if 'none' not in smcls and 'No PDF file available' not in summ:
        s = re.search(r'<div class="sum"[^>]*>(.*?)</div>', summ, re.S)
        p['summary'] = inner_html(s.group(1)) if s else ''

# ---------- topic pages ----------
site = dict(intro=[], areas=[])
idx = open('index.html', encoding='utf-8').read()
site['home_meta'] = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', idx).group(1))
intro = re.search(r'<h2>About This Archive</h2>(.*?)</section>', idx, re.S).group(1)
site['intro'] = [inner_html(x) for x in re.findall(r'<p[^>]*>(.*?)</p>', intro, re.S)]
cards = re.findall(r'<a href="([\w-]+)\.html" class="focus-card">.*?<span>(.*?)</span>.*?<h3>(.*?)</h3>\s*<p>(.*?)</p>\s*'
                   r'<span class="paper-count">(.*?)</span>', idx, re.S)
card_by_slug = {c[0]: c for c in cards}
notes = []
for order, slug in enumerate(TOPIC_PAGES):
    s = open(slug + '.html', encoding='utf-8').read()
    c = card_by_slug[slug]
    area = dict(slug=slug,
                title=text(re.search(r'<h1>(.*?)</h1>', s, re.S).group(1)),
                subtitle=text(re.search(r'<p class="subtitle">(.*?)</p>', s, re.S).group(1)),
                icon=c[1].strip(), card_title=text(c[2]), card_text=inner_html(c[3]), card_count=text(c[4]),
                description=[inner_html(x) for x in re.findall(
                    r'<p>(.*?)</p>', re.search(r'<div class="focus-description">(.*?)</div>\s*</section>', s, re.S).group(1), re.S)],
                order=order,
                meta=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1)),
                page_title=text(re.search(r'<title>(.*?)</title>', s, re.S).group(1)).replace(' - P.H. Handel Research Archive', ''),
                heading=text(re.search(r'<section class="focus-header">\s*<h2>(.*?)</h2>', s, re.S).group(1)),
                list_heading=text(re.search(r'<h3>(Key Publications[^<]*)</h3>', s).group(1)))
    site['areas'].append(area)
    for item in re.findall(r'<div class="paper-item"([^>]*)>(.*?)\n            </div>', s, re.S):
        attrs, body = item
        num = text(re.search(r'<span class="paper-number">(.*?)</span>', body).group(1))
        title = text(re.sub(r'<span class="yr">.*?</span>', '', re.search(r'<div class="paper-title">(.*?)</div>', body, re.S).group(1)))
        authors = text((re.search(r'<div class="paper-authors">(.*?)</div>', body, re.S) or [None, ''])[1])
        venue_html = (re.search(r'<div class="paper-venue">(.*?)</div>', body, re.S) or [None, ''])[1]
        summ = re.search(r'<div class="paper-summary"[^>]*>(.*?)</div>', body, re.S)
        links = re.findall(r'<a href="([^"]+)" class="paper-link"[^>]*>(.*?)</a>', body)
        rng = re.match(r'#?(\d+)\s*[-–]\s*(\d+)$', num)
        nums = [str(i) for i in range(int(rng.group(1)), int(rng.group(2)) + 1)] if rng else [num]
        if rng:
            notes.append(f'{slug}: card {num} split into {len(nums)} papers')
        for n in nums:
            if not re.match(r'#?\d', n):
                notes.append(f'{slug}: skipped card without number: {title}')
                continue
            p = P(n)
            if slug not in p['topics']:
                p['topics'].append(slug)
            if 'background-color' in attrs:
                p['highlight'] = True
            if not rng and not p.get('_curated'):
                p['title'] = title.replace(' [LATEST WORK]', '') or p['title']
                if summ and not text(summ.group(1)).startswith('No PDF file available'):
                    p['summary'] = inner_html(summ.group(1))
                if venue_html:
                    doi = re.search(r'doi\.org/([^"\s<]+)', venue_html)
                    if doi:
                        p['doi'] = doi.group(1)
                    p['venue'] = text(re.sub(r'&middot;\s*<a .*?</a>', '', venue_html)).rstrip(' ·')
                p['_curated'] = True
            elif not p['title']:
                p['title'] = title
            if not p['authors'] and authors:
                p['authors'] = [a.strip() for a in re.split(r',\s*(?:and\s+)?|\s+and\s+', authors) if a.strip()]
            if not p['venue'] and venue_html:
                doi = re.search(r'doi\.org/([^"\s<]+)', venue_html)
                if doi:
                    p['doi'] = doi.group(1)
                p['venue'] = text(re.sub(r'&middot;\s*<a .*?</a>', '', venue_html)).rstrip(' ·')
            if not p['summary'] and summ and not text(summ.group(1)).startswith('No PDF file available'):
                p['summary'] = inner_html(summ.group(1))
            if not rng:
                for href, label in links:
                    path = urllib.parse.unquote(html.unescape(href))
                    if path.startswith('http'):
                        if 'doi.org' not in path and 'scholar.google' not in path and not p['url']:
                            p['url'], p['url_label'] = path, text(label)
                    elif not any(f['path'] == path for f in p['files']):
                        p['files'].append(dict(label=text(label), path=path))
            yr = re.search(r'<span class="yr">\((\d{4})\)</span>', body)
            if p['year'] is None and yr and not rng:
                p['year'] = int(yr.group(1))

# ---------- fill from master list ----------
for k, p in papers.items():
    e = master.get(k) or master.get(re.match(r'\d+', k).group(0), '')
    if not e:
        continue
    a, t, v = split_master(e)
    if not p['authors'] and a:
        p['authors'] = a
    if not p['venue'] and v:
        p['venue'] = v[:300]
    if not p['title'] and t:
        p['title'] = t
    if not p['doi']:
        d = re.search(r'(?:doi[:\s]*|doi\.org/)(10\.\d{4,9}/[^\s,;]+)', e, re.I)
        if d:
            p['doi'] = d.group(1).rstrip('.')
    if not p['folder'] and os.path.isdir(f'Papers/{k}'):
        p['folder'] = k

for p in papers.values():
    p.pop('_curated', None)
    p.setdefault('url_label', '')
out = sorted(papers.values(), key=lambda p: num_sort(p['n']))
os.makedirs('data', exist_ok=True)
json.dump(out, open('data/papers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(site, open('data/site.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(out)} papers ({sum(p["archive"] for p in out)} in All Publications), {len(site["areas"])} areas')
print('\n'.join(notes))
print('no authors:', [p['n'] for p in out if not p['authors']])
print('no year:', [p['n'] for p in out if not p['year']])
print('no title:', [p['n'] for p in out if not p['title']])
