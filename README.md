# LightKey

**Making Law Accessible.** A GlassCase® initiative.

LightKey breaks legal processes into colour-coded steps you can follow. Built for everyone — especially people who process information differently. This repository contains the source for [lightkey.org](https://lightkey.org).

## What's here

- `/pathways/` — Legal pathway pages:
  - Making an FOI Request, Alpha 0.2.5
  - Challenging an FOI Decision, Alpha 0.1.5
  - After a Data Breach, Alpha 0.1.2
  - Making a Privacy Complaint, Alpha 0.1
  - Someone Owes You Money or Broke an Agreement, Alpha 0.1.2
  - Going to a Tribunal, Alpha 0.2.4
- `/position/` — The position paper, with its light and dark PDFs
- `/print/` — Printable PDFs of each pathway, one per choice (built by `scripts/build-print.js`)
- `/legal/` — Use, Privacy & Legal
- `/corrections/` — Corrections policy and dated list of corrections
- `/glossary/` — Glossary of terms and abbreviations
- `/css/`, `/js/` — Stylesheets and scripts
- `/fonts/`, `/badges/` — Self-hosted fonts and DOI badges
- `/scripts/` — Build and check scripts (see WORKFLOW.md)
- `versions.json` — Current versions and DOIs (see below)
- `index.html`, `404.html` — Site entry points
- `favicon.svg`, the PNG favicons, `og-image.png` and `new-logos/` — the mark (see WORKFLOW.md, The mark)
- `WORKFLOW.md` — Internal build notes
- `sitemap.xml`, `robots.txt`, `_layouts/` — Site infrastructure

## Status

Alpha: these are early versions. Wording, structure and design are open to feedback at research@glasscase.org.

## Versions and DOIs

`versions.json` lists the current version and Zenodo DOI of every GlassCase and LightKey tool, paper and pathway. The master copy is [glasscase.org/versions.json](https://glasscase.org/versions.json), and each of the three sites keeps an identical copy. `python3 scripts/check-versions.py` checks every page, PDF and DOI on the site against it. Every DOI on the site is the Zenodo "all versions" DOI, which always opens the latest deposit.

## Author

Jay Spudvilas (Jayden Spudvilas-Powell) — ORCID [0009-0000-0945-0380](https://orcid.org/0009-0000-0945-0380)

Jay decides what work is done, approves what goes live and is responsible for what this site says. AI tools, including Claude by Anthropic, help build, check and update the site at Jay's direction. See [How we use AI](https://lightkey.org/legal/#ai).

Commits that Claude pushed between 30 November and 24 December 2026 list Claude as the author. That was the default setting of the workspace they were pushed from. It shows which tool made the commit, not who directed or approved the work. Since then the author is Jay and the commit says "Assisted-by: Claude".

## License

Code: MIT (see [LICENSE](LICENSE)). Content: CC BY 4.0 (see [LICENSE-CONTENT.md](LICENSE-CONTENT.md)).

## Citation

Spudvilas-Powell, J. (2026). *Making an FOI request: A LightKey legal pathway* (Alpha 0.2.5). Zenodo. https://doi.org/10.5281/zenodo.20302674

Spudvilas-Powell, J. (2026). *Challenging an FOI decision: A LightKey legal pathway* (Alpha 0.1.5). Zenodo. https://doi.org/10.5281/zenodo.24931008

Spudvilas-Powell, J. (2026). *After a data breach: A LightKey legal pathway* (Alpha 0.1.2). Zenodo. https://doi.org/10.5281/zenodo.25470805

Spudvilas-Powell, J. (2026). *Making a privacy complaint: A LightKey legal pathway* (Alpha 0.1). Zenodo. https://doi.org/10.5281/zenodo.25470809

Spudvilas-Powell, J. (2026). *Someone owes you money or broke an agreement: A LightKey legal pathway* (Alpha 0.1.2). Zenodo. https://doi.org/10.5281/zenodo.25593893

Spudvilas-Powell, J. (2026). *Going to a tribunal: A LightKey legal pathway* (Alpha 0.2.4). Zenodo. https://doi.org/10.5281/zenodo.24929564
