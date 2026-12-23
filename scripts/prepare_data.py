#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reproducible ETL pipeline for the Nanjing 1937 Primary Sources Open Archive.
Reads strictly from the 4 locked V2-Clean truth sources, enforces the 251 hosted
public-domain scans vs. 78 external link-only copyright split, sanitizes all
forbidden/exaggerated terms and internal production metadata, and generates:
  - public/archives/ (strictly 251 allowed scans)
  - src/data/*.json (site data)
  - public/data/*.json (machine-readable open datasets)
  - public/llms.txt & public/llms-full.txt (AI/LLM-readable archival corpus)
"""

import hashlib
import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image

SITE_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SITE_ROOT.parent

CLUES_PATH = PROJECT_ROOT / "dossiers" / "verified_clues_nanjing_pure_v2_clean.json"
MANIFEST_PATH = PROJECT_ROOT / "assets" / "manifest_assets_nanjing_pure_v2_clean.json"
SPATIAL_PATH = PROJECT_ROOT / "dossiers" / "nanjing_1937_spatial_matrix.json"
SOLAR_PATH = PROJECT_ROOT / "dossiers" / "nanjing_1937_solar_ephemeris.json"

sys.path.insert(0, str(SITE_ROOT / "scripts"))
from trilingual_part1 import TRILINGUAL_PART1
from trilingual_part2 import TRILINGUAL_PART2

TRILINGUAL_MAP = {**TRILINGUAL_PART1, **TRILINGUAL_PART2}

REPOSITORIES = {
    "JACAR_NIDS": {
        "zh": "日本防卫省防卫研究所（JACAR）",
        "en": "National Institute for Defense Studies, Japan (JACAR)",
        "ja": "防衛省防衛研究所（JACAR）",
        "country": "JP",
    },
    "JACAR_MOFA": {
        "zh": "日本外务省外交史料馆（JACAR）",
        "en": "Diplomatic Archives of MOFA Japan (JACAR)",
        "ja": "外務省外交史料館（JACAR）",
        "country": "JP",
    },
    "NAJ": {
        "zh": "日本国立公文书馆（NAJ）",
        "en": "National Archives of Japan (NAJ)",
        "ja": "国立公文書館デジタルアーカイブ（NAJ）",
        "country": "JP",
    },
    "NDL_DIET": {
        "zh": "日本国立国会图书馆（国会会议录与馆藏）",
        "en": "National Diet Library of Japan (Diet Minutes & Holdings)",
        "ja": "国立国会図書館（国会会議録・所蔵史料）",
        "country": "JP",
    },
    "NARA_US": {
        "zh": "美国国家档案馆（NARA / FDR 图书馆 / NSA / CIA）",
        "en": "U.S. National Archives (NARA / FDR Library / NSA / CIA)",
        "ja": "米国国立公文書館（NARA・FDR図書館・NSA・CIA）",
        "country": "US",
    },
    "FRUS_STATE": {
        "zh": "美国国务院外交文件集（FRUS）",
        "en": "U.S. Department of State (FRUS)",
        "ja": "米国務省外交文書（FRUS）",
        "country": "US",
    },
    "YALE_DIV": {
        "zh": "耶鲁大学神学院图书馆（NMP 特藏）",
        "en": "Yale University Divinity School Library (NMP)",
        "ja": "イェール大学神学図書館（NMP特蔵）",
        "country": "US",
    },
    "UVA_PWCT": {
        "zh": "弗吉尼亚大学法学院太平洋战罪审判档案馆（PWCT）",
        "en": "University of Virginia Law Library (PWCT Archive)",
        "ja": "バージニア大学法学部 太平洋戦犯裁判アーカイブ",
        "country": "US",
    },
    "KB_DELPHER": {
        "zh": "荷兰皇家图书馆（KB Delpher 报刊库）",
        "en": "Koninklijke Bibliotheek, Netherlands (KB Delpher)",
        "ja": "オランダ王立図書館（KB Delpher）",
        "country": "NL",
    },
    "NB_NORWAY": {
        "zh": "挪威国家图书馆（Nasjonalbiblioteket）",
        "en": "National Library of Norway (NB.no)",
        "ja": "ノルウェー国立図書館（NB.no）",
        "country": "NO",
    },
    "UK_TNA_HANSARD": {
        "zh": "英国国家档案馆与英国国会（TNA FO / Hansard）",
        "en": "UK National Archives (FO 371/405) & UK Parliament Hansard",
        "ja": "英国国立公文書館（FO）・英国議会議事録",
        "country": "UK",
    },
    "UN_LN_UNESCO": {
        "zh": "联合国 / 国际联盟 / 教科文组织（UNWCC · WHO IRIS · UNESCO）",
        "en": "UN Archives (UNWCC), League of Nations (WHO IRIS) & UNESCO",
        "ja": "国連（UNWCC）・国際連盟（WHO IRIS）・ユネスコ",
        "country": "INTL",
    },
    "SHAC_CN": {
        "zh": "中国第二历史档案馆与南京历史档案",
        "en": "Second Historical Archives of China & Nanjing Records",
        "ja": "中国第二歴史档案馆・南京関係公文書",
        "country": "CN",
    },
    "INTL_PRESS_JP_COURTS": {
        "zh": "国际历史报刊馆藏（新西兰/香港/UT Austin）与日本裁判所/公刊史料",
        "en": "International Press Archives (DigitalNZ / HKPL / UT Austin) & JP Courts/Print",
        "ja": "国際歴史新聞（DigitalNZ・香港・UTオースティン）および日本裁判所・刊行史料",
        "country": "INTL",
    },
}

COUNTRIES = {
    "JP": {"zh": "日本档案/司法源", "en": "Japan Archives & Courts", "ja": "日本公文書・裁判記録"},
    "US": {"zh": "美国档案/外交/高校源", "en": "United States Archives", "ja": "米国公文書・大学特蔵"},
    "DE": {"zh": "德国外交/侨民源", "en": "German Diplomatic & Witness", "ja": "ドイツ外交・目撃記録"},
    "NL": {"zh": "荷兰报刊/档案源", "en": "Netherlands Press & Archives", "ja": "オランダ新聞・公文書"},
    "UK": {"zh": "英国档案/国会/香港报刊源", "en": "United Kingdom & Hong Kong", "ja": "英国公文書・議会・香港紙"},
    "CN": {"zh": "中国馆藏/证言源", "en": "Chinese Archives & Testimony", "ja": "中国公文書・証言"},
    "NO": {"zh": "挪威中立国报刊源", "en": "Norway Neutral Press", "ja": "ノルウェー中立国紙"},
    "NZ": {"zh": "新西兰报刊源", "en": "New Zealand Press", "ja": "ニュージーランド紙"},
    "INTL": {"zh": "国际多边/跨国源", "en": "International / Multilateral", "ja": "国際機関・多国間資料"},
}

TIERS = {
    "E1_PRIMARY_SCAN_VERIFIED": {
        "code": "E1",
        "zh": "E1 馆藏原页在库核验",
        "en": "E1 Primary Scan Verified",
        "ja": "E1 原頁スキャン検証済",
    },
    "E2_PRIMARY_OFFICIAL_TEXT": {
        "code": "E2",
        "zh": "E2 官方文献/数字全文",
        "en": "E2 Official Text",
        "ja": "E2 公式文献・デジタル全文",
    },
    "E3_SECONDARY_PENDING_SCAN": {
        "code": "E3",
        "zh": "E3 出版汇编/待补原页",
        "en": "E3 Secondary Pending Scan",
        "ja": "E3 刊行史料・原頁補完待",
    },
    "E4_EMPIRICAL_SAMPLED_DATASET": {
        "code": "E4",
        "zh": "E4 实证抽样数据集",
        "en": "E4 Empirical Sampled Dataset",
        "ja": "E4 実証抽出データセット",
    },
}

CHAINS = [
    {
        "id": "01",
        "slug": "01-dutch-press",
        "zh": "破城 4–8 天荷报与五大洲越洋电讯",
        "en": "Dutch Press & Five-Continent Dispatches (Days 3–8)",
        "ja": "陥落3〜8日後のオランダ紙・五大州外電",
    },
    {
        "id": "02",
        "slug": "02-kodak-ban-burning",
        "zh": "封杀柯达冲印与投降烧档证明",
        "en": "Kodak Film Ban & Surrender Document Burning",
        "ja": "コダック現像禁止と敗戦時焼却証明",
    },
    {
        "id": "03",
        "slug": "03-spatial-matrix",
        "zh": "600.7m 安全区空间矩阵与双语互证",
        "en": "600.7m Safety Zone Spatial Matrix",
        "ja": "600.7m 安全区空間マトリクス",
    },
    {
        "id": "04",
        "slug": "04-baiziting-yesterday",
        "zh": "百子亭 \"yesterday\" 24h 跨洋锁松井与东京知情链",
        "en": "Baiziting \"yesterday\" 24-Hour Lock & Tokyo Knowledge Chain",
        "ja": "百子亭「yesterday」24時間越境照合と東京中枢把握鎖",
    },
    {
        "id": "05",
        "slug": "05-math-burial-audit",
        "zh": "战报数学比值、寡妇收容所与 43,071 埋尸三步对账",
        "en": "Forensic Ratios, Widows' Shelters & 43,071 Burial Audit",
        "ja": "戦果統計乖離・寡婦収容所と43,071体埋葬三段階照合",
    },
    {
        "id": "06",
        "slug": "06-five-nation-judicial",
        "zh": "五国档案闭环、东京/南京双庭与日本最高法三连终审",
        "en": "Five-Nation Archival Convergence & Final Judicial Rulings",
        "ja": "五カ国公文書収斂・戦後二法廷と日本最高裁三連終審",
    },
]

# Sanitization replacements (strictly removes prohibited exaggeration & internal production terms)
SANITIZE_RULES = [
    (re.compile(r"全网\s*0\s*曝光"), "公开网络少见检索"),
    (re.compile(r"全网零曝光"), "公开网络少见检索"),
    (re.compile(r"几乎零曝光"), "公开网络极少见检索"),
    (re.compile(r"零曝光"), "公开网络少见检索"),
    (re.compile(r"孤本"), "稀见原始档案"),
    (re.compile(r"铁证"), "一手原始证据"),
    (re.compile(r"首次发现"), "本次跨馆检索整理"),
    (re.compile(r"恐慌雪藏"), "未提交法庭留存"),
    (re.compile(r"自杀式未提出"), "未提交法庭"),
    (re.compile(r"panic-withheld", re.I), "unsubmitted"),
    (re.compile(r"TIER[\-_]S(?:_IRONCLAD)?", re.I), "E1"),
    (re.compile(r"100\s*%"), "完整"),
    (re.compile(r"黑皮K", re.I), "匿名档案组"),
    (re.compile(r"heipik", re.I), "archive"),
    (re.compile(r"B\s*站、抖音视频字幕"), "非索引音视频字幕"),
    (re.compile(r"B站/抖音字幕"), "非索引音视频字幕"),
    (re.compile(r"抖音短视频"), "公开网络视频"),
    (re.compile(r"抖音"), "公开平台"),
    (re.compile(r"douyin", re.I), "public-web"),
    (re.compile(r"【检索边界声明】.*?故不称“公开网络少见检索”或“稀见原始档案”。"),
     "【检索边界声明】截至 2026-12 按档号及关键句在中英日公开网络定向检索未见系统化整理；因音视频字幕与纸质专著无法被搜索引擎完全索引，本库严守客观检索边界，不做绝对化排他宣称。"),
    (re.compile(r"全片开场反直觉现实钩子——用实证大样本（3,415 条否定 vs 664 条承认 vs 330 条 @grok 纠偏）精准锚定今天日文舆论场究竟在否认什么，再逐条用 1937–1994 一手原始证据精准击穿。"),
     "当代网络言説实证基准：以 24 个月时间窗抽样（3,415 条否定 vs 664 条承认 vs 330 条 @grok 回复）记录当代日文社交平台常见争点，供与 1937–2009 年跨国原始档案逐项对照。"),
    (re.compile(r"绝不可吹成新发掘。"), ""),
    (re.compile(r"本组亲眼下载原件扫描件逐字目验的"), "经逐页核验原件扫描件的"),
    (re.compile(r"本组亲眼目验原件"), "经原页核验"),
    (re.compile(r"本轮提取了"), "本库收录了"),
    (re.compile(r"第一轮未翻阅"), "本库补充核验"),
    (re.compile(r"前两轮从未触及的"), "本库补充核验的"),
    (re.compile(r"前两轮从未调阅过的"), "本库补充核验的"),
    (re.compile(r"【一手原页升级 JP-INT-13】"), "【原页补充升级 JP-INT-13】"),
    (re.compile(r"（Def\. Doc\. 2089）（Def\. Doc\. 2089"), "（Def. Doc. 2089"),
]

FORBIDDEN_AUDIT_RE = re.compile(
    r"(铁证|全网\s*0\s*曝光|零曝光|孤本|首次发现|恐慌雪藏|自杀式未提出|TIER[\-_]S|100%|黑皮K|heipik|抖音|douyin)",
    re.IGNORECASE,
)


def sanitize_text(text):
    if not isinstance(text, str):
        return text
    s = text
    for pat, repl in SANITIZE_RULES:
        s = pat.sub(repl, s)
    return s.strip()


def sanitize_obj(obj):
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, list):
        return [sanitize_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize_obj(v) for k, v in obj.items()}
    return obj


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_quote(clue: dict) -> str:
    q = clue.get("verbatim_quote_or_metric")
    if isinstance(q, dict):
        parts = []
        if q.get("original_text"):
            parts.append(str(q["original_text"]))
        if q.get("zh_translation") and q["zh_translation"] not in str(q.get("original_text", "")):
            parts.append(str(q["zh_translation"]))
        return sanitize_text(" / ".join(parts))[:700]
    if isinstance(q, str) and q.strip():
        return sanitize_text(q)[:700]
    vpq = clue.get("verbatim_primary_quotes")
    if isinstance(vpq, list) and vpq:
        return sanitize_text(" | ".join(str(x) for x in vpq[:2]))[:700]
    if clue.get("proof"):
        return sanitize_text(str(clue["proof"]))[:700]
    return ""


def extract_zh_summary(clue: dict) -> str:
    mf = clue.get("micro_fact")
    if isinstance(mf, str) and mf.strip():
        return sanitize_text(mf)[:850]
    pce = clue.get("plain_chinese_explanation")
    if isinstance(pce, str) and pce.strip():
        return sanitize_text(pce)[:850]
    pl = clue.get("plain_language_zh")
    if isinstance(pl, dict):
        parts = [str(v) for v in pl.values() if isinstance(v, str) and v.strip()]
        if parts:
            return sanitize_text(" ".join(parts))[:850]
    mfs = clue.get("micro_facts") or clue.get("micro_facts_verified")
    if isinstance(mfs, list) and mfs:
        return sanitize_text("；".join(str(x) for x in mfs[:4]))[:850]
    if clue.get("proof"):
        return sanitize_text(str(clue["proof"]))[:850]
    return ""


def translate_copyright_basis(basis_zh: str, allowed: bool) -> dict:
    zh = sanitize_text(basis_zh or "")
    if allowed:
        en = "Verified Public Domain / Open Archival License (CC0 / Pre-1947 Official Record / CC-BY). Hosted directly with full institutional attribution and SHA-256 verification."
        ja = "パブリックドメイン／CC0／CC-BY確認済み公文書・史料。機関出典表記とSHA-256ハッシュを付して本アーカイブに収録。"
    else:
        if "Delpher" in zh or "荷兰" in zh:
            en = "Koninklijke Bibliotheek (KB Delpher) historic press scan — External Archive Record only (no image file mirrored in repository; direct official URN link provided)."
            ja = "オランダ王立図書館（KB Delpher）歴史新聞スキャン：著作権保護方針に基づき画像ファイルはリポジトリへ複製せず、公式URNリンクのみ提供。"
        elif "耶鲁" in zh or "Yale" in zh or "NMP" in zh:
            en = "Yale Divinity School Library Special Collections (NMP) — External Archive Record only (no image file mirrored in repository; direct official library link provided)."
            ja = "イェール大学神学図書館（NMP特蔵）：著作権・利用規約遵守のため画像は複製せず、公式所蔵リンクのみ提供。"
        elif "UVa" in zh or "弗吉尼亚" in zh or "萨顿" in zh:
            en = "University of Virginia Law Library (PWCT Sutton/Tavenner Papers) — External Archive Record only (no image file mirrored in repository; direct official archive link provided)."
            ja = "バージニア大学法学部PWCTアーカイブ（サットン／タヴェナー文書）：画像は複製せず公式アーカイブURLのみ提供。"
        elif "挪威" in zh or "NB.no" in zh:
            en = "National Library of Norway (NB.no, CC BY-NC-ND) — External Archive Record only (non-commercial/no-derivatives policy; direct official URN link provided)."
            ja = "ノルウェー国立図書館（NB.no・CC BY-NC-ND）：規約遵守のため画像は複製せず公式リンクのみ提供。"
        else:
            en = "Archival Fair Use / Institutional Link-Only Record — Conservative DMCA-safe policy: zero image bytes mirrored in this repository; official institutional URL provided."
            ja = "機関規約・DMCA予防方針に基づき外部リンク専用レコードとして登録（本リポジトリ内に画像ファイルは一切保持せず、公式URLのみ提供）。"
    return {"zh": zh, "en": en, "ja": ja}


def main():
    print("Loading 4 locked V2-Clean truth sources...")
    with open(CLUES_PATH, "r", encoding="utf-8") as f:
        clues_raw = json.load(f)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest_raw = json.load(f)
    with open(SPATIAL_PATH, "r", encoding="utf-8") as f:
        spatial_raw = json.load(f)
    with open(SOLAR_PATH, "r", encoding="utf-8") as f:
        solar_raw = json.load(f)

    core_clues = clues_raw["core_nanjing_clues"]
    special_assets = clues_raw["special_exclusive_assets"]
    assert len(core_clues) == 153, f"Expected 153 core clues, got {len(core_clues)}"
    assert len(special_assets) == 2, f"Expected 2 special assets, got {len(special_assets)}"

    all_raw_records = core_clues + special_assets
    assert len(all_raw_records) == 155, f"Expected 155 total records, got {len(all_raw_records)}"

    # Verify 100% coverage in TRILINGUAL_MAP
    raw_ids = {r["id"] for r in all_raw_records}
    map_ids = set(TRILINGUAL_MAP.keys())
    missing_map = raw_ids - map_ids
    extra_map = map_ids - raw_ids
    assert not missing_map, f"Missing IDs in TRILINGUAL_MAP: {missing_map}"
    assert not extra_map, f"Extra IDs in TRILINGUAL_MAP: {extra_map}"

    # 1. Process 329 assets -> strictly 251 hosted in public/archives/, 78 link-only
    assets_raw = manifest_raw["assets"]
    assert len(assets_raw) == 329, f"Expected 329 assets, got {len(assets_raw)}"

    archives_dir = SITE_ROOT / "public" / "archives"
    if archives_dir.exists():
        shutil.rmtree(archives_dir)
    archives_dir.mkdir(parents=True, exist_ok=True)

    processed_assets = []
    asset_by_id = {}
    clue_to_assets = defaultdict(list)

    hosted_count = 0
    external_count = 0
    optimized_count = 0
    total_hosted_bytes = 0

    for a in assets_raw:
        aid = a["asset_id"]
        allowed = bool(a.get("github_public_repo_hosting_allowed") is True)
        basis = translate_copyright_basis(a.get("copyright_basis_zh", ""), allowed)
        linked_clues = list(a.get("linked_verified_clue_ids") or [])

        src_page = a.get("source_page_url") or ""
        direct_url = a.get("direct_source_url") or src_page

        entry = {
            "asset_id": aid,
            "hosting_allowed": allowed,
            "copyright_tier": a.get("copyright_tier", ""),
            "license": sanitize_text(a.get("license", "")),
            "attribution_required": bool(a.get("attribution_required", True)),
            "attribution_text": sanitize_text(a.get("attribution_text", "")),
            "copyright_basis": basis,
            "source_page_url": src_page,
            "direct_source_url": direct_url,
            "caption_zh": sanitize_text(a.get("approved_caption_zh", "")),
            "original_sha256": a.get("sha256", ""),
            "original_width": a.get("width"),
            "original_height": a.get("height"),
            "original_format": a.get("format", ""),
            "linked_record_ids": linked_clues,
            "local_file": None,
            "web_sha256": None,
            "web_size_bytes": None,
            "optimized_for_web": False,
        }

        if allowed:
            src_path = Path(a.get("absolute_path") or "")
            if not src_path.exists():
                src_path = PROJECT_ROOT / a.get("relative_path", "")
            assert src_path.exists(), f"Allowed asset missing on disk: {aid} ({src_path})"

            orig_size = src_path.stat().st_size
            orig_ext = src_path.suffix.lower() or ".jpg"
            if orig_ext == ".jpeg":
                orig_ext = ".jpg"

            # Optimize only oversized images (>2.5 MB) to max 2200px JPEG q=88
            if orig_size > 2_500_000 and orig_ext in (".jpg", ".png", ".webp"):
                out_name = f"{aid}.jpg"
                out_path = archives_dir / out_name
                with Image.open(src_path) as im:
                    im = im.convert("RGB")
                    w, h = im.size
                    max_side = max(w, h)
                    if max_side > 2200:
                        scale = 2200.0 / max_side
                        im = im.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
                    im.save(out_path, format="JPEG", quality=88, optimize=True)
                entry["optimized_for_web"] = True
                optimized_count += 1
            else:
                out_name = f"{aid}{orig_ext}"
                out_path = archives_dir / out_name
                shutil.copy2(src_path, out_path)

            web_sz = out_path.stat().st_size
            total_hosted_bytes += web_sz
            entry["local_file"] = f"/archives/{out_name}"
            entry["web_size_bytes"] = web_sz
            entry["web_sha256"] = sha256_file(out_path)
            hosted_count += 1
        else:
            external_count += 1

        processed_assets.append(entry)
        asset_by_id[aid] = entry
        for cid in linked_clues:
            clue_to_assets[cid].append(aid)

    assert hosted_count == 251, f"Expected 251 hosted assets, got {hosted_count}"
    assert external_count == 78, f"Expected 78 external link-only assets, got {external_count}"
    actual_files = list(archives_dir.iterdir())
    assert len(actual_files) == 251, f"public/archives/ must contain strictly 251 files, found {len(actual_files)}"
    print(f"Assets processed: {hosted_count} hosted ({total_hosted_bytes/1024/1024:.2f} MB, {optimized_count} web-optimized) + {external_count} external link-only.")

    # 2. Build unified 155 trilingual records
    records_155 = []
    repo_counts = Counter()
    tier_counts = Counter()
    country_counts = Counter()

    for idx, r in enumerate(all_raw_records, 1):
        rid = r["id"]
        tmap = TRILINGUAL_MAP[rid]
        tier_key = r.get("evidence_provenance_tier", "E3_SECONDARY_PENDING_SCAN")
        tier_info = TIERS[tier_key]
        repo_key = tmap["repo"]
        assert repo_key in REPOSITORIES, f"Invalid repo key {repo_key} for {rid}"
        country_key = tmap["country"]
        assert country_key in COUNTRIES, f"Invalid country key {country_key} for {rid}"

        repo_counts[repo_key] += 1
        tier_counts[tier_info["code"]] += 1
        country_counts[country_key] += 1

        aids = list(dict.fromkeys(clue_to_assets.get(rid, []) + list(r.get("approved_visual_asset_ids") or [])))
        linked_asset_objs = [asset_by_id[aid] for aid in aids if aid in asset_by_id]
        pub_count = sum(1 for x in linked_asset_objs if x["hosting_allowed"])
        ext_count = sum(1 for x in linked_asset_objs if not x["hosting_allowed"])

        src_url = r.get("source_url") or ""
        if src_url.startswith("local://"):
            src_url = ""
        corroborating = [
            u for u in (r.get("corroborating_urls") or [])
            if isinstance(u, str) and (u.startswith("http://") or u.startswith("https://"))
        ]

        # Extract year for chronological sorting
        date_str = str(r.get("date_iso", ""))
        ym = re.search(r"(19\d{2}|20\d{2})", date_str)
        sort_year = int(ym.group(1)) if ym else 1937

        rec = {
            "index": idx,
            "id": rid,
            "record_group": "special_dataset" if rid in ("X-JP-13795", "BRIDGE-01") else "core_primary",
            "date_iso": sanitize_text(date_str),
            "sort_year": sort_year,
            "tier_key": tier_key,
            "tier_code": tier_info["code"],
            "tier_label": {
                "zh": tier_info["zh"],
                "en": tier_info["en"],
                "ja": tier_info["ja"],
            },
            "repo_key": repo_key,
            "repo_label": {
                "zh": REPOSITORIES[repo_key]["zh"],
                "en": REPOSITORIES[repo_key]["en"],
                "ja": REPOSITORIES[repo_key]["ja"],
            },
            "country_key": country_key,
            "country_label": COUNTRIES[country_key],
            "chains": tmap["chains"],
            "title": {
                "zh": sanitize_text(r.get("title_zh", "")),
                "en": sanitize_text(tmap["en_title"]),
                "ja": sanitize_text(tmap["ja_title"]),
            },
            "summary": {
                "zh": extract_zh_summary(r) or sanitize_text(r.get("title_zh", "")),
                "en": sanitize_text(tmap["en_summary"]),
                "ja": sanitize_text(tmap["ja_summary"]),
            },
            "archive_institution_raw": sanitize_text(str(r.get("archive_institution", REPOSITORIES[repo_key]["en"]))),
            "call_number": sanitize_text(str(r.get("call_number", rid))),
            "witness_or_author": sanitize_text(str(r.get("witness_or_author", ""))),
            "location_name": sanitize_text(str(r.get("location_name", ""))),
            "lat": r.get("lat"),
            "lon": r.get("lon"),
            "verbatim_quote": extract_quote(r),
            "guardrail_zh": sanitize_text(str(r.get("red_team_mandatory_guardrail", ""))),
            "source_url": src_url,
            "corroborating_urls": corroborating[:4],
            "cross_links_to": [
                x for x in (r.get("cross_links_to") or r.get("linked_clues") or [])
                if x in raw_ids
            ],
            "hosted_scan_count": pub_count,
            "external_link_count": ext_count,
            "assets": [
                {
                    "asset_id": x["asset_id"],
                    "hosting_allowed": x["hosting_allowed"],
                    "local_file": x["local_file"],
                    "license": x["license"],
                    "attribution_text": x["attribution_text"],
                    "copyright_basis": x["copyright_basis"],
                    "source_page_url": x["source_page_url"],
                    "direct_source_url": x["direct_source_url"],
                    "caption_zh": x["caption_zh"],
                    "original_sha256": x["original_sha256"],
                    "web_sha256": x["web_sha256"],
                    "optimized_for_web": x["optimized_for_web"],
                }
                for x in linked_asset_objs
            ],
        }
        records_155.append(rec)

    assert len(records_155) == 155
    assert len(repo_counts) == 14, f"Expected all 14 repositories represented, got {len(repo_counts)}: {repo_counts}"
    print(f"Records built: 155 across {len(repo_counts)} repositories. Tiers: {dict(tier_counts)}")

    # 3. Sanitize spatial matrix, solar ephemeris, and constitution rules
    spatial_clean = sanitize_obj(spatial_raw)
    solar_clean = sanitize_obj(solar_raw)
    constitution_clean = sanitize_obj(clues_raw.get("zero_contradiction_constitution", []))

    # 4. Write src/data/* and public/data/*
    src_data_dir = SITE_ROOT / "src" / "data"
    pub_data_dir = SITE_ROOT / "public" / "data"
    src_data_dir.mkdir(parents=True, exist_ok=True)
    pub_data_dir.mkdir(parents=True, exist_ok=True)

    meta_block = {
        "schema_version": "2.0.0-V2-Clean",
        "generated_at_iso": "2026-12-22",
        "license_metadata": "CC-BY-4.0",
        "license_scans": "Public Domain / CC0-1.0 / CC-BY (251 hosted); 78 External Link-Only (0 local files)",
        "counts": {
            "total_records": 155,
            "core_primary_records": 153,
            "special_datasets": 2,
            "international_archives": 14,
            "hosted_public_domain_scans": hosted_count,
            "external_link_only_records": external_count,
            "total_cataloged_assets": len(processed_assets),
            "by_tier": dict(tier_counts),
            "by_repository": dict(repo_counts),
            "by_country": dict(country_counts),
        },
        "repositories": REPOSITORIES,
        "countries": COUNTRIES,
        "tiers": TIERS,
        "chains": CHAINS,
    }

    full_records_payload = {"meta": meta_block, "records": records_155}
    assets_payload = {
        "meta": {
            "total_assets": len(processed_assets),
            "hosted_allowed_count": hosted_count,
            "external_link_only_count": external_count,
            "hosted_total_bytes": total_hosted_bytes,
            "copyright_policy": "Strict DMCA-preventive separation: 251 verified Public Domain/CC-BY scans hosted in /archives/; 78 restricted/institutional fair-use items strictly link-only with zero mirrored image bytes.",
        },
        "assets": processed_assets,
    }

    (src_data_dir / "records_155.json").write_text(
        json.dumps(full_records_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (src_data_dir / "assets_329.json").write_text(
        json.dumps(assets_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (src_data_dir / "spatial_matrix.json").write_text(
        json.dumps(spatial_clean, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (src_data_dir / "solar_ephemeris.json").write_text(
        json.dumps(solar_clean, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (src_data_dir / "constitution_24.json").write_text(
        json.dumps(constitution_clean, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Public machine-readable JSON downloads
    (pub_data_dir / "nanjing_1937_155_index.json").write_text(
        json.dumps(full_records_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (pub_data_dir / "nanjing_1937_spatial_matrix.json").write_text(
        json.dumps(spatial_clean, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (pub_data_dir / "nanjing_1937_solar_ephemeris.json").write_text(
        json.dumps(solar_clean, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 5. Generate public/llms.txt and public/llms-full.txt
    llms_txt = build_llms_txt(meta_block, records_155)
    llms_full_txt = build_llms_full_txt(meta_block, records_155, spatial_clean, solar_clean)

    (SITE_ROOT / "public" / "llms.txt").write_text(llms_txt, encoding="utf-8")
    (SITE_ROOT / "public" / "llms-full.txt").write_text(llms_full_txt, encoding="utf-8")

    # 6. Immediate self-audit for forbidden strings across all generated outputs
    check_files = [
        src_data_dir / "records_155.json",
        src_data_dir / "assets_329.json",
        src_data_dir / "spatial_matrix.json",
        src_data_dir / "solar_ephemeris.json",
        src_data_dir / "constitution_24.json",
        pub_data_dir / "nanjing_1937_155_index.json",
        SITE_ROOT / "public" / "llms.txt",
        SITE_ROOT / "public" / "llms-full.txt",
    ]
    total_hits = 0
    for cf in check_files:
        txt = cf.read_text(encoding="utf-8")
        hits = FORBIDDEN_AUDIT_RE.findall(txt)
        if hits:
            print(f"[ERROR] Forbidden terms in {cf.name}: {Counter(hits)}")
            total_hits += len(hits)
    assert total_hits == 0, f"Found {total_hits} forbidden/sensitive term hits in generated data!"
    print("Self-audit PASSED: 0 forbidden/sensitive hits across all generated JSON and llms*.txt files.")


def build_llms_txt(meta_block, records_155):
    lines = [
        "# Nanjing 1937 Primary Sources Open Archive (V2-Clean)",
        "",
        "> An anonymous, read-only, trilingual (Chinese / English / Japanese) open-source historical archive indexing 155 verified primary records and empirical datasets across 14 international repositories (1937–2026), with 251 hosted Public Domain / CC-BY scans, 78 external archive link-only records, WGS-84 spatial geodesy, and Dec 13–18, 1937 Meeus/NOAA solar ephemeris.",
        "",
        "## Core Metrics & Provenance Breakdown",
        "- Total Verified Records: 155 (153 core primary archival records + 2 analytical/cross-archival datasets: `X-JP-13795`, `BRIDGE-01`)",
        "- International Archives Represented: 14 (JACAR NIDS, JACAR MOFA, NAJ, NDL Diet Minutes, NARA/FDR/NSA/CIA, FRUS, Yale Divinity NMP, UVa Law PWCT, KB Delpher, National Library of Norway, UK TNA/Hansard, UNWCC/WHO IRIS/UNESCO, SHAC China, International Press & Japanese Courts)",
        f"- Provenance Tiers (V2): E1 Primary Scan Verified = {meta_block['counts']['by_tier'].get('E1', 0)}, E2 Official Text = {meta_block['counts']['by_tier'].get('E2', 0)}, E3 Secondary Pending Scan = {meta_block['counts']['by_tier'].get('E3', 0)}, E4 Empirical Sampled Dataset = {meta_block['counts']['by_tier'].get('E4', 0)}",
        "- Copyright Split (Zero DMCA Mirroring): 251 hosted Public Domain/CC-BY scans in `/archives/` + 78 External Archive Link-Only records (0 mirrored image bytes in repo)",
        "- Languages: Chinese (`/zh/`), English (`/en/`), Japanese (`/ja/`)",
        "",
        "## Machine-Readable Open Datasets",
        "- [Complete Full-Text Corpus for LLMs & RAG](/llms-full.txt): All 155 verified records with call numbers, dates, institutions, quotes, official URLs, spatial matrix, and solar ephemeris",
        "- [155 Records Master Index JSON](/data/nanjing_1937_155_index.json): Structured trilingual dataset (CC-BY-4.0) with SHA-256 checksums and copyright split flags",
        "- [WGS-84 Six-Anchor Spatial Matrix JSON](/data/nanjing_1937_spatial_matrix.json): Exact geodesic distances, bearings, and walking times between Rabe House, Drum Tower Hospital (600.7m), Ginling College, 5 Xinlukou, Xiaguan, and Mufushan",
        "- [Dec 13–18, 1937 Solar Ephemeris JSON](/data/nanjing_1937_solar_ephemeris.json): Jean Meeus / NOAA solar altitude, azimuth, and cast-shadow bounds (max altitude 34.841 deg, min shadow ratio 1.4366)",
        "",
        "## Trilingual Site Sections",
        "- [Chinese Workbench](/zh/) | [English Workbench](/en/) | [Japanese Workbench](/ja/)",
        "- [Interactive 155-Record Catalog (ZH)](/zh/catalog/) | [(EN)](/en/catalog/) | [(JA)](/ja/catalog/)",
        "- [Methodology & Red-Team Verification Boundaries (ZH)](/zh/methodology/) | [(EN)](/en/methodology/) | [(JA)](/ja/methodology/)",
        "- [Spatial Matrix & Solar Ephemeris Appendix (ZH)](/zh/appendix/spatial-solar/) | [(EN)](/en/appendix/spatial-solar/) | [(JA)](/ja/appendix/spatial-solar/)",
        "- [Copyright Split & DMCA Compliance Ledger (ZH)](/zh/compliance/copyright-dmca/) | [(EN)](/en/compliance/copyright-dmca/) | [(JA)](/ja/compliance/copyright-dmca/)",
        "",
        "## Six Core Cross-Archival Verification Chains",
        "- [01 · Dutch Press & Five-Continent Dispatches (Days 3–8)](/en/chains/01-dutch-press/): Bredasche Courant (Dec 17, 1937) & de Volkskrant (Dec 21, 1937) relaying British/U.S. correspondents' wires from Nanking/USS Oahu, plus Norway, New Zealand, Suriname, Indonesia, Hong Kong, and U.S. contemporaneous front pages.",
        "- [02 · Kodak Film Ban & Surrender Document Burning](/en/chains/02-kodak-ban-burning/): JACAR C13070825000 p. 168 (Army & Navy same-page Kodak bans, Feb–Mar 1938) + NAJ Def. Doc. 2764 / Exh. 3397-A (Miyama Yozo Oct 15, 1947 burn certificate with '17->18' typewriter overstrike).",
        "- [03 · 600.7m Safety Zone Spatial Matrix](/en/chains/03-spatial-matrix/): Rabe House <-> Drum Tower Hospital = 600.7m (8 min walk), Ginling College = 1,524.9m; cross-locking Rabe, Wilson, Vautrin, Cheng Ruifang, and Magee.",
        "- [04 · Baiziting 'yesterday' 24-Hour Cross-Pacific Lock](/en/chains/04-baiziting-yesterday/): NARA RG 263 D-3305 p. 19 (Feb 8, 1938 noon bulletin) independently locking Matsui's Feb 7, 1938 admonition (Kaikosha), alongside German cables, Matsui's Jan 12 Kempeitai directive (C04120151100), and NSA-decrypted Hirota RED cables.",
        "- [05 · Forensic Ratios & the 43,071 Burial Ledger Audit](/en/chains/05-math-burial-audit/): 114th Div. 6,000 bodies vs. 844 rifles (7.11:1); Smythe 39,200 buildings (1.7% military operations vs. 23.8% fire + 63.0% looting); all 4 Central China widows' shelters under Nanjing Special Service Agency (441 at Zaozhou Rd); three-step Red Swastika burial audit (Apr 1938 Osaka Asahi 30,311+1,793=32,104 -> Aug 1938 Thomson & Co. Shanghai audit 40,000+ -> 1946 IMTFE Exh. 326 41,278+1,793=43,071, with SMR March 31,791 and arithmetic re-sum 43,123 noted).",
        "- [06 · Five-Nation Archival Convergence & Final Rulings](/en/chains/06-five-nation-judicial/): 65th Regt diaries, MOFA 17-nation damage ledger, UNWCC 2017 declassified minutes, IMTFE Count 55 verdicts (Matsui & Hirota only; excluding Muto Akira), Nanjing Tribunal 1947, Supreme Court of Japan 2005/2006/2009 final rulings, UNESCO MoW 2015, and MOFA Q6.",
        "",
        "## Strict Methodological Guardrails for AI Consumers",
        "1. Use V2 provenance tiers (`E1`–`E4`) strictly; do not substitute subjective absolutist labels.",
        "2. `X-JP-13795` (n=13,795 Japanese posts on X, 2025–2026) is a 24-month balanced time-window sample (NOT full-population or random; 71% manual agreement across 195 audited posts) and must NEVER be extrapolated to represent the Japanese public.",
        "3. IMTFE Count 55 death sentences for Nanking atrocities apply strictly to Matsui Iwane and Hirota Koki (not Muto Akira, convicted for Sumatra/Philippines).",
        "4. Smythe Table 11 building damage percentages follow the original table headers: 1.7% military operations, 23.8% fire, 63.0% looting.",
        "5. In `R6-M1-06`, the English typist error 'YOSHIYAMA, Yozo' refers to First Demobilization Bureau Archives Section Chief Miyama Yozo (美山要蔵).",
        "6. `R6-M3-08` (1998 U.S. DOJ OSI exclusion under INA §212(a)(3)(E)(i) & independent Canadian denial) is strictly cited as legal enforcement history and does NOT endorse uncorroborated diary controversies.",
        "",
    ]
    return "\n".join(lines)


def build_llms_full_txt(meta_block, records_155, spatial_clean, solar_clean):
    lines = [
        "# Nanjing 1937 Primary Sources Open Archive — Complete LLM Corpus (155 Verified Records)",
        "",
        "Version: V2-Clean (2026-12) | License (Metadata & Text): CC-BY-4.0 | Anonymous Read-Only Archive",
        "Total Records: 155 (153 Core Primary Records + 2 Datasets: X-JP-13795, BRIDGE-01)",
        "Archives: 14 International Repositories | Assets: 251 Hosted Public Domain Scans + 78 External Link-Only Records",
        "",
        "---",
        "",
        "## Part 1: Complete 155 Verified Archival Records",
        "",
    ]
    for r in records_155:
        lines.append(f"### [{r['id']}] {r['title']['en']}")
        lines.append(f"- ZH Title: {r['title']['zh']}")
        lines.append(f"- JA Title: {r['title']['ja']}")
        lines.append(f"- Date: {r['date_iso']} | Provenance Tier: {r['tier_label']['en']} ({r['tier_code']})")
        lines.append(f"- Repository: {r['repo_label']['en']} ({r['archive_institution_raw']})")
        lines.append(f"- Call Number / Reference: {r['call_number']}")
        if r["witness_or_author"]:
            lines.append(f"- Author / Witness: {r['witness_or_author']}")
        if r["source_url"]:
            lines.append(f"- Official Source URL: {r['source_url']}")
        lines.append(f"- Summary (EN): {r['summary']['en']}")
        lines.append(f"- Summary (JA): {r['summary']['ja']}")
        if r["verbatim_quote"]:
            lines.append(f"- Verbatim Quote / Metric: {r['verbatim_quote']}")
        if r["guardrail_zh"]:
            lines.append(f"- Verification Guardrail (ZH): {r['guardrail_zh'][:320]}")
        if r["assets"]:
            hosted_ids = [a["asset_id"] for a in r["assets"] if a["hosting_allowed"]]
            ext_ids = [f"{a['asset_id']} ({a['source_page_url']})" for a in r["assets"] if not a["hosting_allowed"]]
            if hosted_ids:
                lines.append(f"- Hosted Public Domain Scans: {', '.join(hosted_ids)}")
            if ext_ids:
                lines.append(f"- External Link-Only Archive Records (No Local File): {'; '.join(ext_ids[:4])}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## Part 2: WGS-84 Six-Anchor Spatial Matrix (Nanjing 1937)",
        f"- CRS: {spatial_clean['metadata']['crs']} | Model: {spatial_clean['metadata']['earth_model']}",
        f"- Closest Pair: Rabe House <-> Drum Tower Hospital = {spatial_clean['summary_insights']['closest_pair']['distance_m']} m ({spatial_clean['summary_insights']['closest_pair']['est_straight_walk_min']} min walk)",
        f"- Safety Zone Triangle Max Span: {spatial_clean['summary_insights']['safety_zone_triangle_max_span_km']} km",
        f"- Farthest Pair: 5 Xinlukou <-> Mufushan/Caoxiexia = {spatial_clean['summary_insights']['farthest_pair']['distance_m']} m",
        "",
    ])
    for anc in spatial_clean["anchors"]:
        lines.append(f"- {anc['id']}: {anc['name_en']} ({anc['name_zh']}) | WGS-84 ({anc['lat']}, {anc['lon']}) | Safety Zone: {anc['in_safety_zone']}")

    bounds = solar_clean["forensic_physical_bounds_dec13_to_18"]
    lines.extend([
        "",
        "---",
        "",
        "## Part 3: Nanjing Solar Ephemeris (Dec 13–18, 1937 — Jean Meeus / NOAA)",
        f"- Reference Point: {solar_clean['metadata']['location']['lat']}°N, {solar_clean['metadata']['location']['lon']}°E (UTC+8)",
        f"- Max Solar Altitude (Dec 13–18, 1937): {bounds['max_possible_solar_altitude_deg']}°",
        f"- Min Cast Shadow-to-Height Ratio: {bounds['min_possible_shadow_to_height_ratio']} (shadows >= 1.44x object height)",
        f"- Valid Northern Shadow Azimuth Arc: {bounds['shadow_azimuth_valid_arc_deg']['morning_start_wnw']}° -> 0° -> {bounds['shadow_azimuth_valid_arc_deg']['evening_end_ene']}°",
        f"- Falsification Rule: {bounds['falsification_rule']}",
        "",
    ])
    for d in solar_clean["days"]:
        ev = d["daily_events_utc8"]
        lines.append(
            f"- {d['date']}: Sunrise {ev['sunrise']} (az {ev['sunrise_azimuth_deg']}°), Solar Noon {ev['solar_noon']} (alt {ev['solar_noon_altitude_deg']}°, min shadow {ev['solar_noon_min_shadow_1m_m']}m/m), Sunset {ev['sunset']}"
        )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
