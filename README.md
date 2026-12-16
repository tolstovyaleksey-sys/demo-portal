# Demo portal

A self-maintaining catalog of public slot demo links, embeddable on any site.

- `site/index.html` - catalog with search, provider filter and CSV download
- `site/play.html?g=<id>` - launch wrapper; embed it as an iframe on a client site
- `site/data/games.json`, `games.csv`, `providers.json` - public API, rebuilt daily
- `data/raw/` - collected links, one CSV per provider
- `data/report.md` - daily health report
- `docs/AGENTS.md` - how the agents work

## Embed

```html
<iframe src="https://<owner>.github.io/demo-portal/play.html?g=<id>" allow="fullscreen; autoplay" allowfullscreen style="width:100%;aspect-ratio:16/9;border:0"></iframe>
```

## Setup (once)

1. Settings - Pages - Source: GitHub Actions.
2. Settings - Secrets and variables - Actions - add `ANTHROPIC_API_KEY` (only the repair and collector agents use it).
3. Actions - daily - Run workflow.
