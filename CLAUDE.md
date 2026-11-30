# handelphysics.com: rules for working on this repo

P.H. Handel edits this site himself through the browser editor (`studio-h1rzeyp9f4/`), which commits
straight to `main` on GitHub. **His edits must never be overwritten.**

## Before changing anything
1. `git pull --rebase` first, every time. The pre-commit hook (`_tools/hooks/pre-commit`, enabled via
   `git config core.hooksPath _tools/hooks`) refuses to commit while GitHub has newer commits.
2. Never `git push --force`, never `git reset --hard origin/...` over local work without looking, and never
   resolve a conflict in `data/` by taking "ours" wholesale. Merge per paper.

## Content vs. code
- Content (title, summary, files, sections, home text) lives in `data/papers.json` and `data/site.json`.
  Change it **record by record** (load JSON → change the one paper/section → write back with
  `json.dump(..., ensure_ascii=False, indent=1)` + trailing newline, the same format the editor writes).
- Never regenerate `data/` from HTML: `_tools/migrate.py` was one-time and refuses to run.
- Layout/tools live in `_templates/`, `_tools/`, `css/`, `js/`. The site is built by
  `.github/workflows/build.yml` → `_tools/build_site.py`. Generated pages are not committed.
- Preview: `python3 -I _tools/build_site.py --check`, then serve `_site/`.
