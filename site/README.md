# Touchline Dynamics: research site

This is a static site with no build step and no third-party JavaScript. `index.html` reads
`data/case_study.json`. That file holds aggregate statistics only and is committed to git so
Vercel can serve it. `make site` regenerates it, and a test checks that it contains no match,
player or shot rows.

| File | Purpose |
|---|---|
| `index.html`, `styles.css` | Page and design tokens (light and dark) |
| `app.js` | Renders every chart from the JSON |
| `theme.js` | Stored light/dark preference |
| `vercel.json` | Security headers (CSP, nosniff, referrer and permissions policies) |
| `check_site.js` | Playwright checks: chart labels against the JSON, mobile overflow, theme toggle, error state |
| `serve_with_csp.py` | Local preview that sends the production headers |

## Preview and check

```bash
python site/serve_with_csp.py   # http://127.0.0.1:8766 with production headers
make check-site                 # serves on 8765 and runs check_site.js
```

## Live copy

The portfolio serves a copy at `https://ghobi-a.github.io/Portfolio/projects/touchline-dynamics/index.html` (GitHub Pages). That copy uses the portfolio's bundled fonts, so it loads nothing remote. To update it, copy `site/` into `Portfolio/projects/touchline-dynamics/` and keep its font changes.

## Deploy (Vercel)

1. In Vercel, import the GitHub repository.
2. Set **Root Directory** to `site`, **Framework Preset** to Other, and leave the build command empty.
3. Deploy. Pushes to the production branch redeploy automatically.

Publication decision: the owner chose to publish aggregates derived from FotMob data without
written permission (`docs/decisions.md`, 2026-11-30). Raw data stay private.
