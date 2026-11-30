#!/usr/bin/env python3 -I
"""Describe what changed in data/*.json between two commits, as Markdown (for the change-log issue).

    python3 -I _tools/changelog.py BEFORE_SHA AFTER_SHA
Prints nothing if the data files did not change.
"""
import json, subprocess, sys

SITE = 'https://handelphysics.com/'
FIELDS = {'n': 'number', 'title': 'title', 'year': 'year', 'authors': 'authors', 'venue': 'journal', 'doi': 'DOI',
          'url': 'link', 'summary': 'summary', 'files': 'files', 'topics': 'sections', 'highlight': 'highlight',
          'archive': 'All Publications', 'hidden': 'removed'}


def at(ref, path, default):
    r = subprocess.run(['git', 'show', f'{ref}:{path}'], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else default


def short(s, n=140):
    s = ' '.join(str(s or '').split())
    return s if len(s) <= n else s[:n] + '…'


def main(before, after):
    out = []
    bp = {p['n']: p for p in at(before, 'data/papers.json', [])}
    ap = {p['n']: p for p in at(after, 'data/papers.json', [])}
    for n in sorted(set(bp) | set(ap), key=lambda k: (len(k), k)):
        b, a = bp.get(n), ap.get(n)
        if b == a:
            continue
        if not b:
            out.append(f'- **Added** paper #{n}: [{a["title"]}]({SITE}p/{n}.html)')
        elif not a:
            out.append(f'- **Deleted** paper #{n}: {b["title"]}')
        elif a.get('hidden') != b.get('hidden'):
            out.append(f'- **{"Removed" if a.get("hidden") else "Put back"}** paper #{n}: {a["title"]}')
        else:
            out.append(f'- **Edited** paper #{n} ([view]({SITE}p/{n}.html)):')
            for k, label in FIELDS.items():
                if b.get(k) != a.get(k):
                    if k in ('title', 'summary', 'venue', 'year', 'doi', 'url'):
                        out.append(f'  - {label}: ~~{short(b.get(k))}~~ → {short(a.get(k))}')
                    else:
                        out.append(f'  - {label} changed')
    bs, as_ = at(before, 'data/site.json', {}), at(after, 'data/site.json', {})
    if bs.get('intro') != as_.get('intro'):
        out.append('- **Edited** the home page text')
    ba = {x['slug']: x for x in bs.get('areas', [])}
    aa = {x['slug']: x for x in as_.get('areas', [])}
    for s in sorted(set(ba) | set(aa)):
        if ba.get(s) == aa.get(s):
            continue
        t = (aa.get(s) or ba.get(s)).get('title')
        verb = 'Added' if s not in ba else 'Removed' if s not in aa else 'Edited'
        out.append(f'- **{verb}** section [{t}]({SITE}{s}.html)')
    if out:
        msg = subprocess.run(['git', 'log', '-1', '--format=%s', after], capture_output=True, text=True).stdout.strip()
        print(f'**{msg}**\n\n' + '\n'.join(out) + f'\n\n[See this change on GitHub](https://github.com/handelphysics/handelphysics.github.io/commit/{after})')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
