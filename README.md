# handelphysics.com — P.H. Handel Research Archive

The site is **generated**: content lives in `data/`, page layouts in `_templates/`,
and a GitHub Action (`.github/workflows/build.yml`) builds and publishes on every push to `main`.

| What | Where |
|---|---|
| Papers (title, year, authors, summary, files, sections) | `data/papers.json` |
| Sections / home page text | `data/site.json` |
| Paper files | `Papers/<number>/` |
| Cached full text for search | `data/text/` |
| Hand-made pages copied as-is | `cv.htm`, `QuantumBib.html`, `handelp.html`, `research.htm`, `synopsis.htm`, `search.html` |
| Website editor (unlisted) | `studio-h1rzeyp9f4/` |

**Build locally:** `python3 -I _tools/build_site.py --check` → serve `_site/` (`python3 -m http.server -d _site`).
On macOS, compile the PDF text extractor once: `swiftc -O _tools/pdf2txt.swift -o _tools/pdf2txt`.

**Editor:** works from the browser via the GitHub API using a fine-grained token (Contents read/write on this repo only),
set up once per browser with `https://handelphysics.com/studio-h1rzeyp9f4/#k=<token>`.
Add `?branch=<name>` to edit a test branch instead of the live site. Every save is a commit; "Recent changes" can undo.

**Change log:** each published change is posted to the "Site change log" issue (subscribe to get emails).
