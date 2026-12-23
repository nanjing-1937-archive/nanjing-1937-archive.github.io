#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated integrity, copyright-isolation, anonymity, and prohibition-term audit
for the Nanjing 1937 Primary Sources Open Archive.

Checks:
  1. All 155 records present (153 core + X-JP-13795 + BRIDGE-01) across data & trilingual HTML.
  2. Strict copyright isolation: public/archives/ AND dist/archives/ contain strictly 251
     allowed files; 0 files from the 78 github_public_repo_hosting_allowed=false assets.
  3. Zero hits of prohibited exaggeration terms across dist/ and public/data/ and llms*.txt.
  4. Zero PII / personal / social-account leaks across dist/ and repository files.
  5. Presence & non-emptiness of dist/llms.txt, dist/llms-full.txt, dist/zh/, dist/en/,
     dist/ja/, CITATION.cff, LICENSE, .github/workflows/deploy.yml, site.config.mjs.
  6. Internal link & asset integrity across dist/ HTML (0 broken internal links or missing images).
"""

import argparse
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote

SITE_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SITE_ROOT.parent
MANIFEST_PATH = PROJECT_ROOT / "assets" / "manifest_assets_nanjing_pure_v2_clean.json"
CLUES_PATH = PROJECT_ROOT / "dossiers" / "verified_clues_nanjing_pure_v2_clean.json"

FORBIDDEN_TERMS_RE = re.compile(
    r"(铁证|全网\s*0\s*曝光|零曝光|孤本|首次发现|恐慌雪藏|自杀式未提出|TIER[\-_]S)",
    re.IGNORECASE,
)

PII_LEAK_RE = re.compile(
    r"(黑皮K|heipik|抖音|douyin|/Users/cc)",
    re.IGNORECASE,
)


class LinkExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.imgs = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href"):
            self.links.append(d["href"])
        if tag == "img" and d.get("src"):
            self.imgs.append(d["src"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist-only", action="store_true", help="Skip parent workspace truth-source comparison (for CI).")
    args = parser.parse_args()

    errors = []
    report = {}

    dist_dir = SITE_ROOT / "dist"
    pub_archives = SITE_ROOT / "public" / "archives"
    dist_archives = dist_dir / "archives"

    # 1. Verify required repository & build artifacts exist and are non-empty
    required_paths = [
        SITE_ROOT / "site.config.mjs",
        SITE_ROOT / "CITATION.cff",
        SITE_ROOT / "LICENSE",
        SITE_ROOT / ".github" / "workflows" / "deploy.yml",
        dist_dir / "llms.txt",
        dist_dir / "llms-full.txt",
        dist_dir / "data" / "nanjing_1937_155_index.json",
        dist_dir / "data" / "nanjing_1937_spatial_matrix.json",
        dist_dir / "data" / "nanjing_1937_solar_ephemeris.json",
        dist_dir / "zh" / "index.html",
        dist_dir / "en" / "index.html",
        dist_dir / "ja" / "index.html",
        dist_dir / "zh" / "catalog" / "index.html",
        dist_dir / "en" / "catalog" / "index.html",
        dist_dir / "ja" / "catalog" / "index.html",
    ]
    missing_req = []
    for p in required_paths:
        if not p.exists() or p.stat().st_size == 0:
            missing_req.append(str(p.relative_to(SITE_ROOT)))
    if missing_req:
        errors.append(f"Missing or empty required deliverables: {missing_req}")
    report["required_files_checked"] = len(required_paths)
    report["missing_required_files"] = len(missing_req)

    # 2. Verify 155 records completeness (153 core + 2 special)
    idx_json = json.loads((dist_dir / "data" / "nanjing_1937_155_index.json").read_text(encoding="utf-8"))
    rec_ids = [r["id"] for r in idx_json["records"]]
    report["total_records_in_index"] = len(rec_ids)
    report["has_X_JP_13795"] = "X-JP-13795" in rec_ids
    report["has_BRIDGE_01"] = "BRIDGE-01" in rec_ids
    if len(rec_ids) != 155 or len(set(rec_ids)) != 155:
        errors.append(f"Expected 155 unique records in index JSON, got {len(rec_ids)}")
    if not ("X-JP-13795" in rec_ids and "BRIDGE-01" in rec_ids):
        errors.append("Missing X-JP-13795 or BRIDGE-01 in index JSON")

    # Verify all 155 IDs appear in zh/en/ja catalog HTML
    for lang in ("zh", "en", "ja"):
        html_txt = (dist_dir / lang / "catalog" / "index.html").read_text(encoding="utf-8")
        missing_in_html = [rid for rid in rec_ids if f'id="{rid}"' not in html_txt]
        report[f"catalog_{lang}_records_present"] = 155 - len(missing_in_html)
        if missing_in_html:
            errors.append(f"Missing {len(missing_in_html)} record IDs in dist/{lang}/catalog/index.html: {missing_in_html[:5]}")

    # 3. Verify strict 251 hosted scans vs. 0 disallowed images
    assets_json = json.loads((SITE_ROOT / "src" / "data" / "assets_329.json").read_text(encoding="utf-8"))
    allowed_ids = {a["asset_id"] for a in assets_json["assets"] if a["hosting_allowed"]}
    disallowed_ids = {a["asset_id"] for a in assets_json["assets"] if not a["hosting_allowed"]}

    if not args.dist_only and MANIFEST_PATH.exists():
        raw_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        truth_allowed = {a["asset_id"] for a in raw_manifest["assets"] if a.get("github_public_repo_hosting_allowed") is True}
        truth_disallowed = {a["asset_id"] for a in raw_manifest["assets"] if a.get("github_public_repo_hosting_allowed") is not True}
        assert len(truth_allowed) == 251 and len(truth_disallowed) == 78
        if allowed_ids != truth_allowed or disallowed_ids != truth_disallowed:
            errors.append("Asset allow/disallow sets diverge from locked V2-Clean manifest!")

    for label, adir in [("public_archives", pub_archives), ("dist_archives", dist_archives)]:
        files = [f for f in adir.iterdir() if f.is_file() and not f.name.startswith(".")] if adir.exists() else []
        stems = {f.stem for f in files}
        disallowed_leaks = stems & disallowed_ids
        unexpected = stems - allowed_ids
        missing_allowed = allowed_ids - stems
        max_mb = max((f.stat().st_size for f in files), default=0) / (1024 * 1024)
        report[f"{label}_file_count"] = len(files)
        report[f"{label}_disallowed_78_leaks"] = len(disallowed_leaks)
        report[f"{label}_max_file_mb"] = round(max_mb, 2)
        if len(files) != 251:
            errors.append(f"{label} must have strictly 251 files, found {len(files)}")
        if disallowed_leaks:
            errors.append(f"CRITICAL DMCA LEAK in {label}: {sorted(disallowed_leaks)}")
        if unexpected or missing_allowed:
            errors.append(f"{label} mismatch: unexpected={len(unexpected)}, missing={len(missing_allowed)}")
        if max_mb > 95.0:
            errors.append(f"{label} exceeds GitHub 100MB single-file limit: {max_mb:.2f}MB")

    # Also verify zero disallowed filenames appear anywhere in public/ or dist/ as image files
    all_img_exts = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".tif", ".tiff", ".pdf"}
    disallowed_img_anywhere = []
    for root_scan in (SITE_ROOT / "public", dist_dir):
        for p in root_scan.rglob("*"):
            if p.is_file() and p.suffix.lower() in all_img_exts and p.stem in disallowed_ids:
                disallowed_img_anywhere.append(str(p.relative_to(SITE_ROOT)))
    report["disallowed_78_image_files_anywhere"] = len(disallowed_img_anywhere)
    if disallowed_img_anywhere:
        errors.append(f"CRITICAL: disallowed asset files found: {disallowed_img_anywhere[:5]}")

    # 4. Scan dist/ text outputs for forbidden exaggeration terms & PII leaks
    forbidden_hits = Counter()
    pii_hits = Counter()
    text_exts = {".html", ".txt", ".json", ".xml", ".cff", ".yml", ".yaml", ".md", ".mdx", ".mjs"}
    scanned_files = 0
    for p in dist_dir.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in text_exts:
            continue
        if "pagefind" in p.parts:
            continue
        scanned_files += 1
        content = p.read_text(encoding="utf-8", errors="ignore")
        for m in FORBIDDEN_TERMS_RE.finditer(content):
            forbidden_hits[m.group(0)] += 1
            errors.append(f"Forbidden term '{m.group(0)}' in {p.relative_to(SITE_ROOT)}")
        # Check '100%' strictly in visible text / JSON / txt (excluding CSS style/SVG attributes)
        if p.suffix.lower() in {".txt", ".json"}:
            for m in re.finditer(r"100\s*%", content):
                forbidden_hits["100%"] += 1
                errors.append(f"Forbidden term '100%' in {p.relative_to(SITE_ROOT)}")
        elif p.suffix.lower() == ".html":
            visible_txt = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", content, flags=re.S | re.I)
            visible_txt = re.sub(r"<[^>]+>", " ", visible_txt)
            for m in re.finditer(r"100\s*%", visible_txt):
                forbidden_hits["100%"] += 1
                errors.append(f"Forbidden term '100%' in visible text of {p.relative_to(SITE_ROOT)}")
        for m in PII_LEAK_RE.finditer(content):
            pii_hits[m.group(0)] += 1
            errors.append(f"PII/platform leak '{m.group(0)}' in {p.relative_to(SITE_ROOT)}")

    # Also scan repo root config/citation/license/workflow/README for PII
    for root_f in (
        SITE_ROOT / "site.config.mjs",
        SITE_ROOT / "CITATION.cff",
        SITE_ROOT / "LICENSE",
        SITE_ROOT / "README.md",
        SITE_ROOT / ".zenodo.json",
        SITE_ROOT / ".github" / "workflows" / "deploy.yml",
    ):
        if root_f.exists():
            content = root_f.read_text(encoding="utf-8", errors="ignore")
            for m in PII_LEAK_RE.finditer(content):
                pii_hits[m.group(0)] += 1
                errors.append(f"PII leak '{m.group(0)}' in {root_f.name}")

    report["dist_text_files_scanned"] = scanned_files
    report["forbidden_term_hits"] = sum(forbidden_hits.values())
    report["pii_leak_hits"] = sum(pii_hits.values())

    # 5. Internal link & image integrity check across all dist/*.html
    # Detect configured base path from site.config.mjs or dist/index.html
    index_html = (dist_dir / "index.html").read_text(encoding="utf-8")
    m_base = re.search(r'url=([^"\']+)/zh/', index_html)
    base_prefix = m_base.group(1) if m_base else ""
    if base_prefix == ".":
        base_prefix = ""

    broken_links = []
    broken_imgs = []
    html_files = list(dist_dir.rglob("*.html"))
    for hf in html_files:
        parser_html = LinkExtractor()
        parser_html.feed(hf.read_text(encoding="utf-8", errors="ignore"))
        rel_dir = hf.parent.relative_to(dist_dir)

        for href in parser_html.links:
            if href.startswith(("http://", "https://", "mailto:", "tel:", "#", "javascript:")):
                continue
            parsed = urlparse(href)
            path_part = unquote(parsed.path)
            if not path_part:
                continue
            if path_part.startswith("/"):
                if base_prefix and path_part.startswith(base_prefix + "/"):
                    target_rel = path_part[len(base_prefix) + 1:]
                elif base_prefix and path_part == base_prefix:
                    target_rel = ""
                else:
                    target_rel = path_part.lstrip("/")
                cand = dist_dir / target_rel
            else:
                cand = (dist_dir / rel_dir / path_part).resolve()
            if not (cand.is_file() or (cand / "index.html").is_file()):
                broken_links.append((str(hf.relative_to(dist_dir)), href))

        for src in parser_html.imgs:
            if src.startswith(("http://", "https://", "data:")):
                continue
            path_part = unquote(urlparse(src).path)
            if path_part.startswith("/"):
                if base_prefix and path_part.startswith(base_prefix + "/"):
                    target_rel = path_part[len(base_prefix) + 1:]
                else:
                    target_rel = path_part.lstrip("/")
                cand = dist_dir / target_rel
            else:
                cand = (dist_dir / rel_dir / path_part).resolve()
            if not cand.is_file():
                broken_imgs.append((str(hf.relative_to(dist_dir)), src))

    report["html_pages_audited"] = len(html_files)
    report["broken_internal_links"] = len(broken_links)
    report["broken_local_images"] = len(broken_imgs)
    if broken_links:
        errors.append(f"Broken internal links ({len(broken_links)}): {broken_links[:8]}")
    if broken_imgs:
        errors.append(f"Broken local images ({len(broken_imgs)}): {broken_imgs[:8]}")

    # Print JSON summary
    print("=" * 72)
    print("NANJING 1937 OPEN ARCHIVE — AUTOMATED INTEGRITY & COMPLIANCE AUDIT")
    print("=" * 72)
    for k, v in report.items():
        print(f"  {k:40s}: {v}")
    print("=" * 72)

    if errors:
        print(f"AUDIT FAILED ({len(errors)} issues):")
        for e in errors[:25]:
            print(f"  [FAIL] {e}")
        sys.exit(1)
    else:
        print("AUDIT RESULT: 100% PASS (0 errors, 0 broken links, 0 DMCA leaks, 0 forbidden terms, 0 PII leaks)")
        sys.exit(0)


if __name__ == "__main__":
    main()
