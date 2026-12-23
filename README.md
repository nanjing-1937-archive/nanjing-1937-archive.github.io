# Nanjing 1937 Primary Sources Open Archive (V2-Clean)

**155 Verified Primary Records · 14 International Archives · 251 Public Domain Scans + 78 Official External Links · 3 Languages (中文 / English / 日本語)**

An anonymous, read-only, static archival index built with [Astro](https://astro.build) and [Starlight](https://starlight.astro.build), engineered for GitHub Pages deployment, Zenodo DOI archival minting, and direct AI / LLM machine readability (`/llms.txt`, `/llms-full.txt`, JSON-LD `Dataset` schema, and structured JSON exports).

## Key Features

- **155 Verified Records (153 Core Primary Archival Records + 2 Analytical/Cross-Archival Datasets)**: Every record carries its archival repository, exact call number / reference code, date, V2 provenance tier (`E1`–`E4`), verbatim excerpt or quantitative metric, red-team verification boundaries, and official institutional URL.
- **Strict Copyright Isolation (Zero DMCA Risk)**:
  - **251 Public Domain / CC-BY Scans** (`github_public_repo_hosting_allowed: true`) hosted in `public/archives/` with full institutional attribution and SHA-256 checksums.
  - **78 External Link-Only Records** (`github_public_repo_hosting_allowed: false` — including KB Delpher, Yale NMP, UVa PWCT Sutton Papers, National Library of Norway, WHO IRIS) displayed exclusively as structured External Archive Record cards linking directly to official repositories, with **zero** mirrored image files in this repository.
- **Trilingual Academic Architecture**: Full symmetric documentation and interactive catalog in **中文 (`/zh/`)**, **English (`/en/`)**, and **日本語 (`/ja/`)**.
- **Scientific Appendices**: WGS-84 six-anchor Nanjing spatial matrix (`nanjing_1937_spatial_matrix.json`) and Dec 13–18, 1937 Jean Meeus / NOAA solar ephemeris (`nanjing_1937_solar_ephemeris.json`).
- **AI / LLM Open Knowledge Layer**: Static `/llms.txt`, `/llms-full.txt`, `/data/nanjing_1937_155_index.json`, `CITATION.cff`, and `.zenodo.json`.

## Quick Start (Local Preview)

```bash
pnpm install
pnpm build
pnpm preview
```

Then open `http://localhost:4321/nanjing-1937-primary-sources/zh/` (or `/en/`, `/ja/`, `/llms.txt`).

## One-Click Deployment to GitHub Pages

1. Update placeholder repository identifiers in `site.config.mjs` (optional — `.github/workflows/deploy.yml` also auto-detects `GITHUB_REPOSITORY` on push).
2. Create a public GitHub repository, push `main`, and enable **Settings → Pages → Source: GitHub Actions**.
3. (Optional) Connect the repository to [Zenodo](https://zenodo.org) and publish a GitHub Release to mint a permanent DOI, then paste the DOI into `site.config.mjs` and `CITATION.cff`.

## Automated Integrity & Compliance Audit

```bash
python3 scripts/audit_site.py
```

Verifies: 155 records completeness, strict 251-file count in `public/archives/`, 0 mirrored files from the 78 link-only records, 0 exaggerated/prohibited terms across `dist/`, trilingual & `llms.txt` completeness, and strict anonymity.
