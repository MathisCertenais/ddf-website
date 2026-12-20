# ddf-website

Mintlify documentation and showcase site for the DDF Pipeline, DDFacet and killMS
repositories, intended to be served at <https://ddf.mathiscertenais.com>.

## Layout

| Path | Content |
| --- | --- |
| `docs.json` | Mintlify configuration, navigation, theme and MCP/llms surfaces |
| `index.mdx`, `fr/index.mdx` | English and French showcase landing pages |
| `reports/lotss-big.md`, `fr/reports/lotss-big.md` | LoTSS run report (bilingual) and monitoring figures |
| `ddf-pipeline/`, `ddfacet/`, `killms/`, `foundations/`, `glossary.md` | Generated from the official documentation trees |
| `images/`, `files/`, `logo/` | Assets copied or authored for the site |
| `style.css` | Brand styling (palette and typography from mathiscertenais.com) |
| `scripts/sync_docs.py` | Copies the three official docs trees and rewrites links |
| `scripts/make_report_chart.py` | Generates the comparison SVG for the LoTSS report |
| `scripts/check_site.py` | Checks links, assets and Mintlify navigation |
| `README.md` | This file |

## Refresh the documentation

From this repository, with the sibling checkouts in `../ddf-pipeline`,
`../DDFacet` and `../killMS`:

```bash
python3 scripts/sync_docs.py
python3 scripts/check_site.py
```

`sync_docs.py` reads only tracked files (`git ls-files docs`) from the three
official repositories, so untracked local notes in `ddf-pipeline` are never
published.

## Mintlify

The site is a standard Mintlify project: connect this repository to a Mintlify
project on the `main` branch, then add `ddf.mathiscertenais.com` as a custom
domain in the Mintlify dashboard (a CNAME record, target given by Mintlify)
and publish. Mintlify serves the docs MCP server at `/mcp`, `llms.txt` at
`/llms.txt`, `llms-full.txt` at `/llms-full.txt`, Markdown page versions by
appending `.md` to page URLs, and `skill.md` at `/skill.md`.

The `docs.json` configuration validates with the Mintlify CLI; preview locally
with Mintlify's local development command if installed. No credentials or DNS
records are stored in this repository.

## Provenance

The technical pages in `ddf-pipeline/`, `ddfacet/`, `killms/`,
`foundations/` and `glossary.md` are synchronised from the official
repositories and are not hand-edited here. The showcase pages, reports, theme
and sync tooling are maintained in this repository. All content follows the
licences of the corresponding upstream repositories.
