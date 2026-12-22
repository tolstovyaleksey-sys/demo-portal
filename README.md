# Demo portal

A self-maintaining catalog of public slot demo links, embeddable on any site.

- `site/index.html` - player portal (Spanish): search, provider and type filters, games open in a dialog
- `site/catalog.html` - technical catalog with link status and CSV download
- `site/play.html?g=<id>` or `?sl=<Slots Launch id>` - launch wrapper; embed it as an iframe on a client site
- `site/data/lobby.json`, `g/`, `sl/` - small files behind the two pages above, built by `scripts/lobby.py`
- `data/sl_map.csv` - Slots Launch id to game id; `data/featured.csv` - games shown first
- `site/data/games.json`, `games.csv`, `providers.json` - public API, rebuilt daily
- `data/raw/` - collected links, one CSV per provider
- `data/report.md` - daily health report
- `docs/AGENTS.md` - how the agents work

## Embed

```html
<iframe src="https://<owner>.github.io/demo-portal/play.html?g=<id>" allow="fullscreen; autoplay" allowfullscreen style="width:100%;aspect-ratio:16/9;border:0"></iframe>
```

If a game cannot open, the parent page receives `postMessage({type: 'demo-unavailable', g, sl})`. `data/sl/<last two digits>.json` tells in advance which Slots Launch ids the portal serves.

## Setup (once)

1. Settings - Pages - Source: GitHub Actions.
2. Settings - Secrets and variables - Actions - add `ANTHROPIC_API_KEY` (only the repair and collector agents use it).
3. Actions - daily - Run workflow.
