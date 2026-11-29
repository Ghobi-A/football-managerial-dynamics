# Touchline Dynamics: research site

This is a static site with no build step. `index.html` reads `data/case_study.json`, which
`python -m touchline_dynamics.pipeline.export_site …` generates. That JSON holds aggregates
only, and git ignores it.

To preview locally:

```bash
python -m http.server -d site 8000
```

To deploy on Vercel, set the root directory to `site` and the framework to "Other". **Do not
deploy publicly until the data-permission position in `docs/source-register.md` is
resolved and the project owner signs off.**
