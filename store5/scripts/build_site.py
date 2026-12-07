#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Store 5: Sora's Japan Notebook
English Inbound Travel, 1-Spot-1-Souvenir Stories, Konbini Seasonal Finds & Insider Etiquette
Static HTML generator for Cloudflare Pages (lilipatstep custom domain ready).
"""

import html
import json
import os
import re
import shutil
import urllib.parse
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE5_DIR = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(STORE5_DIR, "articles", "articles.json")
ASSETS_DIR = os.path.join(STORE5_DIR, "assets")
DIST_DIR = os.path.join(STORE5_DIR, "dist")
DIST_ARTICLES_DIR = os.path.join(DIST_DIR, "articles")
DIST_ASSETS_DIR = os.path.join(DIST_DIR, "assets")

JST = timezone(timedelta(hours=9))

# ==============================================================================
# Site & Monetization Config (Update SITE_URL & Affiliate IDs here anytime)
# ==============================================================================
SITE_NAME = "Sora's Japan Notebook"
SITE_TAGLINE = "Hidden Souvenir Stories, Real Etiquette & Konbini Finds"
SITE_TITLE = f"{SITE_NAME} | {SITE_TAGLINE}"
SITE_DESCRIPTION = (
    "Discover Japan beyond generic tourist lists. Follow Sora the Traveling Swallow for "
    "1-spot-1-souvenir cultural stories, real local etiquette, and Tuesday konbini seasonal finds."
)
# Can be overridden via env var STORE5_SITE_URL when attaching any lilipatstep custom domain
SITE_URL = os.environ.get("STORE5_SITE_URL", "https://sora.lilipat-cosme-bayarts.com").rstrip("/")

# Approved Travelpayouts Partner Brands (auto-monetized via Travelpayouts Drive Switch Links)
KLOOK_AID = os.environ.get("STORE5_KLOOK_AID", "")
AIRALO_URL = os.environ.get("STORE5_AIRALO_URL", "https://www.airalo.com/japan-esim")
YESIM_URL = os.environ.get("STORE5_YESIM_URL", "https://yesim.app/country/japan/")
WELCOME_PICKUPS_URL = os.environ.get("STORE5_WELCOME_PICKUPS_URL", "https://www.welcomepickups.com/tokyo/")

# View Ads (Google AdSense / Mediavine ready)
ADSENSE_CLIENT_ID = os.environ.get("STORE5_ADSENSE_CLIENT_ID", "ca-pub-3133098627249534")
X_HANDLE = os.environ.get("STORE5_X_HANDLE", "@SoraJapanNote")
THREADS_URL = os.environ.get("STORE5_THREADS_URL", "https://www.threads.com/@sorajapannote")

# Travelpayouts Drive (Auto-monetizes approved Klook, Airalo, Yesim, Tiqets, Welcome Pickups, etc. across every page)
TRAVELPAYOUTS_DRIVE_SCRIPT = """<script nowprocket data-noptimize="1" data-cfasync="false" data-wpfc-render="false" seraph-accel-crit="1" data-no-defer="1" data-cmp-ab="2">
  (function () {
      var script = document.createElement("script");
      script.async = 1;
      script.setAttribute("data-cmp-ab","2");
      script.src = 'https://emrld.ltd/NjA5NzI0.js?t=609724';
      document.head.appendChild(script);
  })();
</script>"""


def build_tour_links(search_query: str) -> dict:
    """Build approved Travelpayouts tour/ticket links (Klook primary + Tiqets secondary)."""
    q = urllib.parse.quote_plus(search_query)
    klook = f"https://www.klook.com/en-US/search/result/?query={q}"
    if KLOOK_AID:
        klook += f"&aid={urllib.parse.quote_plus(KLOOK_AID)}"

    tiqets = f"https://www.tiqets.com/en/search/?q={q}"
    return {"klook": klook, "tiqets": tiqets}


ADSENSE_SLOT_ID = os.environ.get("STORE5_ADSENSE_SLOT_ID", "")


def render_ad_slot(slot_label: str) -> str:
    """Render manual AdSense unit only when slot ID is configured; otherwise Auto Ads via <head> handles placement cleanly."""
    if ADSENSE_CLIENT_ID and ADSENSE_SLOT_ID:
        return f"""
        <div class="ad-slot" aria-label="Advertisement">
          <div class="ad-slot-label">Advertisement</div>
          <ins class="adsbygoogle"
               style="display:block"
               data-ad-client="{html.escape(ADSENSE_CLIENT_ID)}"
               data-ad-slot="{html.escape(ADSENSE_SLOT_ID)}"
               data-ad-format="auto"
               data-full-width-responsive="true"></ins>
          <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
        </div>
        """
    return f"<!-- Google AdSense Auto Ads active via <head>; set STORE5_ADSENSE_SLOT_ID for manual slot ({html.escape(slot_label)}) -->"


def render_adsense_head() -> str:
    if ADSENSE_CLIENT_ID:
        return (
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
            f'?client={html.escape(ADSENSE_CLIENT_ID)}" crossorigin="anonymous"></script>'
        )
    return ""


def parse_inline_md(text: str) -> str:
    """Convert inline markdown (bold, italic, inline code, links) safely to HTML."""
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        escaped,
    )
    return escaped


def markdown_to_html(md_text: str) -> str:
    """Lightweight, clean Markdown-to-HTML converter tailored for editorial articles."""
    lines = md_text.strip().splitlines()
    out = []
    in_ul = False
    in_ol = False
    in_blockquote = False

    def close_blocks():
        nonlocal in_ul, in_ol, in_blockquote
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if in_blockquote:
            out.append("</blockquote>")
            in_blockquote = False

    for raw in lines:
        line = raw.strip()
        if not line:
            close_blocks()
            continue

        if line == "---":
            close_blocks()
            out.append('<hr class="editorial-divider">')
            continue

        if line.startswith("### "):
            close_blocks()
            out.append(f"<h3>{parse_inline_md(line[4:])}</h3>")
            continue

        if line.startswith("## "):
            close_blocks()
            out.append(f"<h2>{parse_inline_md(line[3:])}</h2>")
            continue

        if line.startswith("> "):
            if not in_blockquote:
                close_blocks()
                out.append('<blockquote class="sora-note">')
                in_blockquote = True
            out.append(f"<p>{parse_inline_md(line[2:])}</p>")
            continue

        if line.startswith("- "):
            if not in_ul:
                close_blocks()
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{parse_inline_md(line[2:])}</li>")
            continue

        ol_match = re.match(r"^\d+\.\s+(.*)$", line)
        if ol_match:
            if not in_ol:
                close_blocks()
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{parse_inline_md(ol_match.group(1))}</li>")
            continue

        close_blocks()
        out.append(f"<p>{parse_inline_md(line)}</p>")

    close_blocks()
    return "\n".join(out)


def get_campaign_status(article: dict, today_str: str) -> str:
    """
    Returns:
      - 'expired' if is_limited and end_date < today_str
      - 'limited' if is_limited and (no end_date or end_date >= today_str)
      - 'evergreen' otherwise
    """
    if not article.get("is_limited"):
        return "evergreen"
    end_date = article.get("end_date")
    if end_date and end_date < today_str:
        return "expired"
    return "limited"


def render_x_only_official_box(article: dict, status: str) -> str:
    """
    Copyright-safe official confirmation box.
    Rule: Embedded SNS is strictly limited to official X (Twitter) posts only.
    When no direct embed URL is provided, renders clean button links to X / official site.
    """
    x_url = article.get("official_x_url")
    x_label = article.get("official_x_label") or "View real photos & updates on X"
    x_embed_url = article.get("official_x_embed_url")
    site_url = article.get("official_site_url")
    verified_date = article.get("verified_date") or article.get("date", "")

    embed_html = ""
    # Strictly allow X / Twitter URLs only for SNS embeds
    if x_embed_url and re.match(r"^https://(x\.com|twitter\.com)/[^/]+/status/\d+", x_embed_url):
        safe_embed = html.escape(x_embed_url)
        embed_html = f"""
        <div class="x-embed-wrap">
          <blockquote class="twitter-tweet" data-dnt="true">
            <a href="{safe_embed}">View Official Post on X</a>
          </blockquote>
          <script async src="https://platform.twitter.com/widgets.js" charset="utf-8"></script>
        </div>
        """

    buttons = []
    if x_url:
        buttons.append(
            f'<a class="btn-x" href="{html.escape(x_url)}" target="_blank" rel="noopener noreferrer">'
            f'<svg class="icon-x" viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>'
            f'<span>{html.escape(x_label)} ↗</span></a>'
        )
    if site_url:
        buttons.append(
            f'<a class="btn-outline" href="{html.escape(site_url)}" target="_blank" rel="noopener noreferrer">'
            f'Official Local / Brand Info ↗</a>'
        )

    excuse_note = (
        f"Information verified as of <strong>{html.escape(verified_date)}</strong>. "
        "Japanese seasonal snacks, store collaborations, and packaging change rapidly and may sell out or conclude without notice. "
        "Please check the official X link above for real-time product photos and current availability."
    )
    if status == "expired":
        excuse_note = (
            f"<strong>Archive Notice:</strong> This seasonal campaign period (ended {html.escape(article.get('end_date', ''))}) "
            "has likely concluded. Keep this guide as a reference for Japan's recurring seasonal trends, and check X above for the newest drops."
        )

    return f"""
    <section class="official-check-box" aria-labelledby="official-check-heading">
      <div class="official-check-header">
        <span class="official-badge">OFFICIAL CHECK &amp; REAL PHOTOS</span>
        <h3 id="official-check-heading">Want to See the Real Packaging &amp; Current Status?</h3>
      </div>
      <p class="official-check-desc">
        To respect brand copyrights, Sora's Japan Notebook uses original hand-drawn watercolor sketches rather than scraped product photos. Use the official links below to see current packaging and live availability.
      </p>
      {embed_html}
      <div class="official-btn-row">
        {''.join(buttons)}
      </div>
      <p class="official-excuse">{excuse_note}</p>
    </section>
    """


STYLES_CSS = """
:root {
  --washi-bg: #FAF7F2;
  --washi-alt: #F3EDE2;
  --surface: #FFFFFF;
  --indigo: #1B365D;
  --indigo-deep: #112440;
  --indigo-soft: #2D4E7E;
  --vermilion: #C84B31;
  --vermilion-hover: #AD3B23;
  --matcha: #3F6E51;
  --matcha-soft: #ECF4EE;
  --gold-soft: #FDF6E7;
  --gold-border: #E5C98B;
  --ink: #22252A;
  --ink-muted: #58606E;
  --line: #E5DDD0;
  --radius-sm: 8px;
  --radius-md: 14px;
  --radius-lg: 20px;
  --shadow-card: 0 4px 18px rgba(27, 54, 93, 0.06);
  --shadow-hover: 0 12px 28px rgba(27, 54, 93, 0.11);
  --font-serif: 'Fraunces', Georgia, serif;
  --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-jp: 'Noto Serif JP', serif;
}

*, *::before, *::after { box-sizing: border-box; }

html { scroll-behavior: smooth; }

body {
  margin: 0;
  font-family: var(--font-sans);
  color: var(--ink);
  background-color: var(--washi-bg);
  background-image: radial-gradient(rgba(27, 54, 93, 0.03) 1px, transparent 0);
  background-size: 24px 24px;
  line-height: 1.72;
  -webkit-font-smoothing: antialiased;
}

img { max-width: 100%; height: auto; display: block; }
a { color: var(--indigo); text-decoration: none; transition: color 0.2s ease; }
a:hover { color: var(--vermilion); }

.container {
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 20px;
}

.container-narrow {
  width: 100%;
  max-width: 820px;
  margin: 0 auto;
  padding: 0 20px;
}

/* Header */
.site-header {
  position: sticky;
  top: 0;
  z-index: 50;
  background: rgba(250, 247, 242, 0.94);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
}

.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 70px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--indigo-deep);
}

.brand-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  object-fit: cover;
  border: 2px solid var(--indigo);
  background: var(--washi-alt);
}

.brand-text { display: flex; flex-direction: column; line-height: 1.15; }
.brand-name {
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 1.18rem;
  letter-spacing: -0.02em;
  color: var(--indigo-deep);
}
.brand-sub {
  font-size: 0.72rem;
  color: var(--ink-muted);
  letter-spacing: 0.03em;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 18px;
  font-size: 0.85rem;
  font-weight: 600;
}

.nav-links a { color: var(--ink); white-space: nowrap; }
.nav-links a:hover { color: var(--vermilion); }

.nav-toggle {
  display: none;
  background: none;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  padding: 6px 10px;
  font-size: 1.1rem;
  color: var(--indigo);
  cursor: pointer;
}

/* Hero Section */
.hero {
  padding: 46px 0 36px;
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, rgba(255,255,255,0.65) 0%, rgba(250,247,242,0) 100%);
}

.hero-grid {
  display: grid;
  grid-template-columns: 1.05fr 1.15fr;
  gap: 36px;
  align-items: center;
}

.hero-kicker {
  display: inline-block;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--vermilion);
  margin-bottom: 12px;
}

.hero h1 {
  font-family: var(--font-serif);
  font-size: clamp(2rem, 3.6vw, 2.95rem);
  line-height: 1.14;
  letter-spacing: -0.025em;
  color: var(--indigo-deep);
  margin: 0 0 16px;
}

.hero-lead {
  font-size: 1.02rem;
  color: var(--ink-muted);
  margin: 0 0 24px;
  max-width: 52ch;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--indigo);
  color: #fff;
  padding: 12px 22px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.9rem;
  border: 1px solid var(--indigo);
  transition: transform 0.15s ease, background 0.2s ease;
}
.btn-primary:hover {
  background: var(--vermilion);
  border-color: var(--vermilion);
  color: #fff;
  transform: translateY(-1px);
}

.btn-secondary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--surface);
  color: var(--indigo);
  padding: 12px 20px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.9rem;
  border: 1px solid var(--line);
  transition: border-color 0.2s ease, transform 0.15s ease;
}
.btn-secondary:hover {
  border-color: var(--indigo);
  color: var(--indigo-deep);
  transform: translateY(-1px);
}

.hero-frame {
  position: relative;
  background: var(--surface);
  padding: 10px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-card);
}

.hero-frame img {
  width: 100%;
  border-radius: 12px;
  aspect-ratio: 16 / 9;
  object-fit: cover;
}

.hero-caption {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px 6px 2px;
  font-size: 0.76rem;
  color: var(--ink-muted);
}

/* Filter & Search Bar */
.catalog-controls {
  padding: 34px 0 22px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.filter-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.filter-tab {
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink);
  padding: 8px 16px;
  border-radius: 999px;
  font-family: var(--font-sans);
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.18s ease;
}

.filter-tab:hover { border-color: var(--indigo); color: var(--indigo); }
.filter-tab.active {
  background: var(--indigo);
  border-color: var(--indigo);
  color: #fff;
}

.search-box {
  position: relative;
  min-width: 240px;
  flex: 0 1 300px;
}

.search-box input {
  width: 100%;
  padding: 10px 14px 10px 38px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--surface);
  font-family: var(--font-sans);
  font-size: 0.88rem;
  color: var(--ink);
  outline: none;
  transition: border-color 0.2s ease;
}

.search-box input:focus { border-color: var(--indigo); }

.search-icon {
  position: absolute;
  left: 13px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--ink-muted);
  font-size: 0.9rem;
  pointer-events: none;
}

/* Article Grid */
.article-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 26px;
  padding-bottom: 48px;
}

.article-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: var(--shadow-card);
  transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
}

.article-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-hover);
  border-color: #CFC4B2;
}

.card-thumb-wrap {
  position: relative;
  overflow: hidden;
  background: var(--washi-alt);
  aspect-ratio: 16 / 9;
}

.card-thumb-wrap img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.35s ease;
}

.article-card:hover .card-thumb-wrap img { transform: scale(1.03); }

.card-region-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  background: rgba(17, 36, 64, 0.88);
  color: #fff;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 999px;
  letter-spacing: 0.02em;
}

.card-limited-badge {
  position: absolute;
  top: 12px;
  right: 12px;
  background: var(--vermilion);
  color: #fff;
  font-size: 0.7rem;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 999px;
}

.card-limited-badge.expired {
  background: #6B7280;
}

.card-body {
  padding: 18px 20px 20px;
  display: flex;
  flex-direction: column;
  flex: 1;
}

.card-meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--vermilion);
  margin-bottom: 8px;
}

.card-meta-row.cat-konbini { color: var(--matcha); }
.card-meta-row.cat-etiquette { color: var(--indigo-soft); }

.card-title {
  font-family: var(--font-serif);
  font-size: 1.18rem;
  line-height: 1.32;
  color: var(--indigo-deep);
  margin: 0 0 10px;
}

.card-title a { color: inherit; }
.card-title a:hover { color: var(--vermilion); }

.card-summary {
  font-size: 0.88rem;
  color: var(--ink-muted);
  margin: 0 0 16px;
  flex: 1;
}

.card-jp-tag {
  font-family: var(--font-jp);
  font-size: 0.78rem;
  color: var(--indigo);
  background: var(--washi-bg);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  padding: 6px 10px;
  margin-bottom: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.78rem;
  color: var(--ink-muted);
  border-top: 1px solid var(--washi-alt);
  padding-top: 12px;
}

.card-read-more {
  font-weight: 700;
  color: var(--indigo);
}

/* Travel Essentials Banner (Affiliate Hub) */
.essentials-section {
  padding: 44px 0;
  background: var(--washi-alt);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 24px;
}

.section-head h2 {
  font-family: var(--font-serif);
  font-size: 1.65rem;
  color: var(--indigo-deep);
  margin: 0;
}

.section-head p {
  margin: 4px 0 0;
  font-size: 0.92rem;
  color: var(--ink-muted);
}

.essentials-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

.essential-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: var(--shadow-card);
}

.essential-label {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--matcha);
}

.essential-card h3 {
  font-family: var(--font-serif);
  font-size: 1.15rem;
  color: var(--indigo-deep);
  margin: 0;
}

.essential-card p {
  font-size: 0.87rem;
  color: var(--ink-muted);
  margin: 0 0 8px;
  flex: 1;
}

/* Sora Intro Section */
.sora-section {
  padding: 48px 0;
}

.sora-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  padding: 28px 32px;
  display: grid;
  grid-template-columns: 110px 1fr;
  gap: 24px;
  align-items: center;
  box-shadow: var(--shadow-card);
}

.sora-card img {
  width: 110px;
  height: 110px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid var(--indigo);
}

.sora-card h2 {
  font-family: var(--font-serif);
  font-size: 1.45rem;
  color: var(--indigo-deep);
  margin: 0 0 8px;
}

.sora-card p {
  margin: 0 0 12px;
  font-size: 0.93rem;
  color: var(--ink-muted);
}

/* Article Detail Page */
.article-wrap { padding: 30px 0 60px; }

.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 0.82rem;
  color: var(--ink-muted);
  margin-bottom: 18px;
}

.ftc-notice {
  font-size: 0.78rem;
  color: var(--ink-muted);
  background: var(--washi-alt);
  padding: 8px 14px;
  border-radius: var(--radius-sm);
  margin-bottom: 20px;
}

.campaign-banner {
  padding: 14px 18px;
  border-radius: var(--radius-md);
  margin-bottom: 22px;
  font-size: 0.88rem;
  border: 1px solid var(--gold-border);
  background: var(--gold-soft);
  color: #5C4310;
}

.campaign-banner.expired {
  background: #F4F1EC;
  border-color: #C9C0B3;
  color: #4A4A4A;
}

.article-header h1 {
  font-family: var(--font-serif);
  font-size: clamp(1.85rem, 3.4vw, 2.55rem);
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--indigo-deep);
  margin: 10px 0 12px;
}

.article-subtitle {
  font-size: 1.08rem;
  color: var(--ink-muted);
  margin: 0 0 18px;
}

.article-byline {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  font-size: 0.84rem;
  color: var(--ink-muted);
  padding-bottom: 20px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 24px;
}

.byline-author {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  color: var(--indigo-deep);
}

.byline-author img {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid var(--indigo);
}

.sketch-figure {
  margin: 0 0 28px;
  background: var(--surface);
  padding: 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
}

.sketch-figure img {
  width: 100%;
  border-radius: 12px;
  aspect-ratio: 16 / 9;
  object-fit: cover;
}

.sketch-figure figcaption {
  padding: 10px 8px 2px;
  font-size: 0.78rem;
  color: var(--ink-muted);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

/* Practical Carry-Home Check Box */
.check-box {
  background: var(--surface);
  border: 1px solid var(--line);
  border-left: 4px solid var(--matcha);
  border-radius: var(--radius-md);
  padding: 20px 22px;
  margin-bottom: 30px;
  box-shadow: var(--shadow-card);
}

.check-box-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 14px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--washi-alt);
}

.check-box-head h2 {
  font-family: var(--font-serif);
  font-size: 1.15rem;
  color: var(--indigo-deep);
  margin: 0;
}

.jp-pill {
  font-family: var(--font-jp);
  background: var(--matcha-soft);
  color: var(--matcha);
  font-size: 0.84rem;
  font-weight: 700;
  padding: 4px 12px;
  border-radius: 999px;
}

.check-grid {
  display: grid;
  grid-template-columns: 155px 1fr;
  gap: 10px 16px;
  font-size: 0.9rem;
}

.check-key { font-weight: 700; color: var(--indigo); }
.check-val { color: var(--ink); }

/* Article Prose */
.article-prose {
  font-size: 1.03rem;
  line-height: 1.82;
  color: var(--ink);
}

.article-prose h2 {
  font-family: var(--font-serif);
  font-size: 1.55rem;
  color: var(--indigo-deep);
  margin: 34px 0 14px;
  line-height: 1.28;
}

.article-prose h3 {
  font-family: var(--font-serif);
  font-size: 1.2rem;
  color: var(--indigo);
  margin: 26px 0 10px;
}

.article-prose p { margin: 0 0 18px; }
.article-prose ul, .article-prose ol { margin: 0 0 20px; padding-left: 22px; }
.article-prose li { margin-bottom: 8px; }

.editorial-divider {
  border: none;
  border-top: 1px solid var(--line);
  margin: 30px 0;
}

.sora-note {
  margin: 24px 0;
  padding: 16px 20px;
  background: var(--washi-alt);
  border-left: 4px solid var(--vermilion);
  border-radius: 0 var(--radius-md) var(--radius-md) 0;
  font-size: 0.95rem;
}
.sora-note p:last-child { margin-bottom: 0; }

/* Official X Check Box */
.official-check-box {
  margin: 34px 0;
  padding: 22px 24px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
}

.official-badge {
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  color: var(--indigo);
  background: var(--washi-alt);
  padding: 4px 10px;
  border-radius: 999px;
  margin-bottom: 8px;
}

.official-check-box h3 {
  font-family: var(--font-serif);
  font-size: 1.2rem;
  color: var(--indigo-deep);
  margin: 0 0 8px;
}

.official-check-desc {
  font-size: 0.88rem;
  color: var(--ink-muted);
  margin: 0 0 16px;
}

.official-btn-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 14px;
}

.btn-x {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #111317;
  color: #fff;
  padding: 10px 18px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.86rem;
}
.btn-x:hover { background: #2A2F3A; color: #fff; }
.icon-x { width: 14px; height: 14px; fill: currentColor; }

.btn-outline {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--line);
  background: var(--washi-bg);
  color: var(--indigo);
  padding: 10px 16px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.86rem;
}
.btn-outline:hover { border-color: var(--indigo); color: var(--indigo-deep); }

.official-excuse {
  font-size: 0.79rem;
  color: var(--ink-muted);
  margin: 0;
  padding-top: 12px;
  border-top: 1px dashed var(--line);
}

.x-embed-wrap {
  margin: 14px 0 18px;
  display: flex;
  justify-content: center;
}

/* Affiliate Tour & eSIM Cards inside Article */
.affiliate-stack {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 18px;
  margin: 34px 0;
}

.aff-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  padding: 20px 22px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: var(--shadow-card);
}

.aff-card.tour { border-top: 4px solid var(--vermilion); }
.aff-card.esim { border-top: 4px solid var(--indigo); }

.aff-kicker {
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--vermilion);
}

.aff-card.esim .aff-kicker { color: var(--indigo); }

.aff-card h3 {
  font-family: var(--font-serif);
  font-size: 1.12rem;
  color: var(--indigo-deep);
  margin: 0;
}

.aff-card p {
  font-size: 0.86rem;
  color: var(--ink-muted);
  margin: 0;
  flex: 1;
}

.aff-links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 6px;
}

.btn-aff {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 9px 14px;
  border-radius: var(--radius-sm);
  font-weight: 700;
  font-size: 0.82rem;
  background: var(--vermilion);
  color: #fff;
}
.btn-aff:hover { background: var(--vermilion-hover); color: #fff; }

.btn-aff-alt {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 9px 14px;
  border-radius: var(--radius-sm);
  font-weight: 700;
  font-size: 0.82rem;
  background: var(--indigo);
  color: #fff;
}
.btn-aff-alt:hover { background: var(--indigo-deep); color: #fff; }

.ad-slot {
  margin: 28px 0;
  padding: 14px;
  background: var(--washi-alt);
  border-radius: var(--radius-sm);
  text-align: center;
}
.ad-slot-label {
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--ink-muted);
  margin-bottom: 6px;
}

/* Related Articles */
.related-section {
  margin-top: 48px;
  padding-top: 32px;
  border-top: 1px solid var(--line);
}

.related-section h2 {
  font-family: var(--font-serif);
  font-size: 1.45rem;
  color: var(--indigo-deep);
  margin: 0 0 20px;
}

.related-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

/* Footer */
.site-footer {
  background: var(--indigo-deep);
  color: #DCE4F0;
  padding: 46px 0 32px;
  margin-top: 40px;
}

.footer-grid {
  display: grid;
  grid-template-columns: 1.5fr 1fr 1fr;
  gap: 32px;
  padding-bottom: 28px;
  border-bottom: 1px solid rgba(255,255,255,0.12);
}

.footer-brand {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  font-weight: 700;
  color: #fff;
  margin: 0 0 10px;
}

.footer-col h4 {
  font-size: 0.8rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #A7B8D1;
  margin: 0 0 12px;
}

.footer-col ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 0.88rem;
}

.footer-col a { color: #DCE4F0; }
.footer-col a:hover { color: #fff; text-decoration: underline; }

.footer-bottom {
  padding-top: 20px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px;
  font-size: 0.78rem;
  color: #9FB0C8;
}

/* Static Info Pages */
.static-page {
  padding: 42px 0 64px;
}

.static-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  padding: 34px 36px;
  box-shadow: var(--shadow-card);
}

.static-card h1 {
  font-family: var(--font-serif);
  font-size: 2rem;
  color: var(--indigo-deep);
  margin: 0 0 16px;
}

.static-card h2 {
  font-family: var(--font-serif);
  font-size: 1.3rem;
  color: var(--indigo);
  margin: 26px 0 10px;
}

/* Responsive */
@media (max-width: 960px) {
  .hero-grid { grid-template-columns: 1fr; gap: 26px; }
  .article-grid, .essentials-grid, .related-grid { grid-template-columns: repeat(2, 1fr); }
  .affiliate-stack { grid-template-columns: 1fr; }
  .footer-grid { grid-template-columns: 1fr 1fr; }
}

@media (max-width: 640px) {
  .nav-toggle { display: inline-block; }
  .nav-links {
    display: none;
    position: absolute;
    top: 70px;
    left: 0;
    right: 0;
    background: var(--washi-bg);
    border-bottom: 1px solid var(--line);
    flex-direction: column;
    padding: 16px 20px;
    gap: 14px;
    align-items: flex-start;
  }
  .nav-links.open { display: flex; }
  .article-grid, .essentials-grid, .related-grid, .footer-grid { grid-template-columns: 1fr; }
  .sora-card { grid-template-columns: 1fr; text-align: center; justify-items: center; padding: 24px 20px; }
  .check-grid { grid-template-columns: 1fr; gap: 4px; }
  .check-key { margin-top: 8px; }
  .static-card { padding: 24px 20px; }
}
"""


def render_layout(
    page_title: str,
    meta_desc: str,
    canonical_path: str,
    body_html: str,
    og_image: str = "/assets/sora_hero.jpg",
    og_type: str = "website",
    json_ld: dict | None = None,
) -> str:
    canonical_url = f"{SITE_URL}{canonical_path}"
    full_og_image = f"{SITE_URL}{og_image}" if og_image.startswith("/") else og_image
    ld_script = ""
    if json_ld:
        ld_script = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
    twitter_site = f'<meta name="twitter:site" content="{html.escape(X_HANDLE)}">' if X_HANDLE else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}">
  <link rel="canonical" href="{html.escape(canonical_url)}">
  <meta property="og:type" content="{html.escape(og_type)}">
  <meta property="og:title" content="{html.escape(page_title)}">
  <meta property="og:description" content="{html.escape(meta_desc)}">
  <meta property="og:url" content="{html.escape(canonical_url)}">
  <meta property="og:image" content="{html.escape(full_og_image)}">
  <meta property="og:site_name" content="{html.escape(SITE_NAME)}">
  <meta name="twitter:card" content="summary_large_image">
  {twitter_site}
  <meta name="twitter:title" content="{html.escape(page_title)}">
  <meta name="twitter:description" content="{html.escape(meta_desc)}">
  <meta name="twitter:image" content="{html.escape(full_og_image)}">
  <link rel="alternate" type="application/rss+xml" title="{html.escape(SITE_NAME)} RSS" href="/rss.xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Noto+Serif+JP:wght@500;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/assets/styles.css">
  {TRAVELPAYOUTS_DRIVE_SCRIPT}
  {render_adsense_head()}
  {ld_script}
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a href="/" class="brand">
        <img src="/assets/sora_avatar.jpg" alt="Sora the Traveling Swallow" class="brand-avatar">
        <span class="brand-text">
          <span class="brand-name">{html.escape(SITE_NAME)}</span>
          <span class="brand-sub">Stories, Etiquette &amp; Konbini Finds</span>
        </span>
      </a>
      <button class="nav-toggle" id="nav-toggle" aria-label="Toggle Menu" aria-expanded="false">☰</button>
      <nav class="nav-links" id="nav-links" aria-label="Primary Navigation">
        <a href="/#articles" data-nav-cat="souvenir">1 Spot, 1 Souvenir</a>
        <a href="/#articles" data-nav-cat="konbini">Konbini &amp; Seasonal</a>
        <a href="/#articles" data-nav-cat="etiquette">Etiquette &amp; Insider</a>
        <a href="/about/">About Sora</a>
      </nav>
    </div>
  </header>

  <main>
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <div class="footer-brand">{html.escape(SITE_NAME)}</div>
          <p style="font-size:0.86rem; color:#B7C6DC; margin:0; max-width:44ch;">
            An independent Japan travel journal guided by Sora the Traveling Swallow—a traditional symbol of safe journeys and good fortune across both Japan and the West.
          </p>
        </div>
        <div class="footer-col">
          <h4>Explore</h4>
          <ul>
            <li><a href="/">All Field Notes</a></li>
            <li><a href="/#articles">1 Spot, 1 Souvenir</a></li>
            <li><a href="/#articles">Konbini &amp; Seasonal</a></li>
            <li><a href="/#essentials">Japan Travel Essentials</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Transparency</h4>
          <ul>
            <li><a href="/about/">About Sora &amp; Sketch Policy</a></li>
            <li><a href="/disclosure/">Affiliate Disclosure (FTC)</a></li>
            <li><a href="/privacy/">Privacy Policy</a></li>
            <li><a href="/contact/">Contact &amp; Corrections</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>&copy; {datetime.now(JST).year} {html.escape(SITE_NAME)}. All watercolor sketches are original conceptual illustrations.</span>
        <span>Disclosure: Some tour &amp; eSIM links are affiliate links at no extra cost to you.</span>
      </div>
    </div>
  </footer>

  <script>
    (function() {{
      const toggle = document.getElementById('nav-toggle');
      const nav = document.getElementById('nav-links');
      if (toggle && nav) {{
        toggle.addEventListener('click', function() {{
          const open = nav.classList.toggle('open');
          toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        }});
      }}
    }})();
  </script>
</body>
</html>
"""


def render_article_card(art: dict, today_str: str) -> str:
    status = get_campaign_status(art, today_str)
    cat = art.get("category", "souvenir")
    badge_html = ""
    if status == "limited":
        badge_html = '<span class="card-limited-badge">Limited Season</span>'
    elif status == "expired":
        badge_html = '<span class="card-limited-badge expired">Seasonal Archive</span>'

    return f"""
    <article class="article-card" data-category="{html.escape(cat)}" data-search="{html.escape((art['title'] + ' ' + art['region'] + ' ' + art.get('souvenir_name', '') + ' ' + art['summary']).lower())}">
      <a href="/articles/{html.escape(art['slug'])}/" class="card-thumb-wrap">
        <img src="{html.escape(art['image'])}" alt="{html.escape(art['title'])}" loading="lazy">
        <span class="card-region-badge">{html.escape(art['region'])}</span>
        {badge_html}
      </a>
      <div class="card-body">
        <div class="card-meta-row cat-{html.escape(cat)}">
          <span>{html.escape(art['category_label'])}</span>
          <span style="color:var(--ink-muted); font-weight:600;">{art.get('reading_time', 4)} min read</span>
        </div>
        <h3 class="card-title">
          <a href="/articles/{html.escape(art['slug'])}/">{html.escape(art['title'])}</a>
        </h3>
        <p class="card-summary">{html.escape(art['summary'])}</p>
        <div class="card-jp-tag">
          <span style="font-family:var(--font-sans); font-size:0.7rem; text-transform:uppercase; color:var(--ink-muted); font-weight:700;">Look for</span>
          <span>{html.escape(art.get('japanese_label', ''))}</span>
        </div>
        <div class="card-footer">
          <span>Verified {html.escape(art.get('verified_date', art['date']))}</span>
          <a href="/articles/{html.escape(art['slug'])}/" class="card-read-more">Read Note &rarr;</a>
        </div>
      </div>
    </article>
    """


def build_index(articles: list, today_str: str):
    cards_html = "\n".join(render_article_card(a, today_str) for a in articles)
    tour_links = build_tour_links("Japan cultural walking food tour")

    body_html = f"""
    <section class="hero">
      <div class="container hero-grid">
        <div>
          <span class="hero-kicker">Field Notes From Japan</span>
          <h1>Skip the Airport KitKats. Bring Home Real Japanese Stories.</h1>
          <p class="hero-lead">
            Follow <strong>Sora the Traveling Swallow</strong> for one-spot, one-souvenir heritage guides,
            unspoken local etiquette, and Tuesday konbini limited-edition finds—illustrated in original hand-drawn travel sketches.
          </p>
          <div class="hero-actions">
            <a href="#articles" class="btn-primary">Browse Field Notes &darr;</a>
            <a href="#essentials" class="btn-secondary">Tours &amp; eSIM Picks</a>
          </div>
        </div>
        <div class="hero-frame">
          <img src="/assets/sora_hero.jpg" alt="Sora the Traveling Swallow overlooking a golden-hour Kyoto street with a travel notebook and matcha">
          <div class="hero-caption">
            <span>Sora's Sketchbook &mdash; Kyoto, Tokyo, Takayama &amp; Beyond</span>
            <span>Original Watercolor Editions</span>
          </div>
        </div>
      </div>
    </section>

    <section class="container" id="articles">
      <div class="catalog-controls">
        <div class="filter-tabs" role="tablist" aria-label="Filter articles by category">
          <button class="filter-tab active" data-filter="all" role="tab" aria-selected="true">All Notes ({len(articles)})</button>
          <button class="filter-tab" data-filter="souvenir" role="tab" aria-selected="false">1 Spot, 1 Souvenir</button>
          <button class="filter-tab" data-filter="konbini" role="tab" aria-selected="false">Konbini &amp; Seasonal</button>
          <button class="filter-tab" data-filter="etiquette" role="tab" aria-selected="false">Etiquette &amp; Insider</button>
        </div>
        <div class="search-box">
          <span class="search-icon" aria-hidden="true">⌕</span>
          <input type="search" id="article-search" placeholder="Search Kyoto, konbini, otoshi..." aria-label="Search articles">
        </div>
      </div>

      <div class="article-grid" id="article-grid">
        {cards_html}
      </div>
      <p id="no-results-msg" style="display:none; text-align:center; padding:32px; color:var(--ink-muted);">
        No notes match that search yet. Try searching "Kyoto", "konbini", or "Asakusa".
      </p>
    </section>

    <section class="essentials-section" id="essentials">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>Sora's Japan Trip Essentials</h2>
            <p>Souvenir stories are 100% editorial—these vetted travel bookings help keep our sketchbook running.</p>
          </div>
        </div>
        <div class="essentials-grid">
          <div class="essential-card">
            <span class="essential-label">Experiences &amp; Guided Tours</span>
            <h3>Book Local Food &amp; Craft Alley Tours</h3>
            <p>Skip tourist traps in Kyoto, Asakusa, and Shinjuku with English-speaking local guides, attraction tickets, and regional passes.</p>
            <div class="aff-links">
              <a href="{html.escape(tour_links['klook'])}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff">Explore Klook Japan ↗</a>
              <a href="{html.escape(tour_links['tiqets'])}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff-alt">Tiqets Museums &amp; Tickets ↗</a>
            </div>
          </div>
          <div class="essential-card">
            <span class="essential-label">Stay Connected Instantly</span>
            <h3>Japan Travel eSIM (No Pocket Wi-Fi)</h3>
            <p>You'll need reliable data to translate konbini ingredient labels, navigate backstreet flagship shops, and check train platforms the moment you land.</p>
            <div class="aff-links">
              <a href="{html.escape(AIRALO_URL)}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff">Airalo Japan eSIM ↗</a>
              <a href="{html.escape(YESIM_URL)}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff-alt">Yesim Japan eSIM ↗</a>
            </div>
          </div>
          <div class="essential-card">
            <span class="essential-label">Airport Transfers &amp; Rail</span>
            <h3>Smooth Arrivals &amp; Shinkansen Passes</h3>
            <p>Landing at Haneda, Narita, or Kansai with luggage? Pre-book private English-speaking airport pickups or regional rail passes ahead of time.</p>
            <div class="aff-links">
              <a href="{html.escape(WELCOME_PICKUPS_URL)}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff">Welcome Pickups Transfer ↗</a>
              <a href="{html.escape(tour_links['klook'])}" target="_blank" rel="noopener noreferrer sponsored" class="btn-outline">Klook Rail &amp; Passes ↗</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="sora-section">
      <div class="container">
        <div class="sora-card">
          <img src="/assets/sora_avatar.jpg" alt="Sora the Traveling Swallow">
          <div>
            <h2>Meet Sora, Your Traveling Swallow Guide</h2>
            <p>
              Across both Japan and Western maritime tradition, the barn swallow (<em>tsubame</em>) is cherished as a symbol of
              <strong>good luck, safe voyages, and always finding your way home</strong>. Every guide in this notebook pairs
              original watercolor sketches with authentic local context—and links directly to official X accounts so you can verify real packaging and live seasonal drops.
            </p>
            <div style="display:flex; flex-wrap:wrap; align-items:center; gap:14px;">
              <a href="https://x.com/SoraJapanNote" target="_blank" rel="noopener noreferrer" class="btn-x">𝕏 Follow @SoraJapanNote ↗</a>
              <a href="{html.escape(THREADS_URL)}" target="_blank" rel="noopener noreferrer" class="btn-outline">🧵 Follow on Threads ↗</a>
              <a href="/about/" class="card-read-more">Read our Editorial &amp; Sketch Policy &rarr;</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <script>
      (function() {{
        const tabs = document.querySelectorAll('.filter-tab');
        const cards = document.querySelectorAll('#article-grid .article-card');
        const searchInput = document.getElementById('article-search');
        const noResults = document.getElementById('no-results-msg');
        let currentCat = 'all';

        function applyFilters() {{
          const q = (searchInput ? searchInput.value : '').trim().toLowerCase();
          let visible = 0;
          cards.forEach(card => {{
            const catMatch = currentCat === 'all' || card.dataset.category === currentCat;
            const textMatch = !q || card.dataset.search.includes(q);
            const show = catMatch && textMatch;
            card.style.display = show ? 'flex' : 'none';
            if (show) visible++;
          }});
          if (noResults) noResults.style.display = visible === 0 ? 'block' : 'none';
        }}

        tabs.forEach(tab => {{
          tab.addEventListener('click', () => {{
            tabs.forEach(t => {{ t.classList.remove('active'); t.setAttribute('aria-selected', 'false'); }});
            tab.classList.add('active');
            tab.setAttribute('aria-selected', 'true');
            currentCat = tab.dataset.filter;
            applyFilters();
          }});
        }});

        document.querySelectorAll('[data-nav-cat]').forEach(link => {{
          link.addEventListener('click', () => {{
            const targetCat = link.getAttribute('data-nav-cat');
            const targetTab = document.querySelector('.filter-tab[data-filter="' + targetCat + '"]');
            if (targetTab) targetTab.click();
          }});
        }});

        if (searchInput) {{
          searchInput.addEventListener('input', applyFilters);
        }}
      }})();
    </script>
    """

    ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": f"{SITE_URL}/",
        "description": SITE_DESCRIPTION,
    }
    html_out = render_layout(SITE_TITLE, SITE_DESCRIPTION, "/", body_html, json_ld=ld)
    with open(os.path.join(DIST_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_out)


def build_article_page(art: dict, all_articles: list, today_str: str):
    status = get_campaign_status(art, today_str)
    slug = art["slug"]
    article_dir = os.path.join(DIST_ARTICLES_DIR, slug)
    os.makedirs(article_dir, exist_ok=True)

    campaign_banner = ""
    if status == "expired":
        campaign_banner = f"""
        <div class="campaign-banner expired" role="note">
          <strong>Seasonal Archive Notice:</strong> This limited-time Japanese release or campaign (estimated end: {html.escape(art.get('end_date', ''))})
          has likely concluded. Use this note to understand Japan's recurring seasonal snack culture, and check the official X link below for current drops.
        </div>
        """
    elif status == "limited":
        campaign_banner = f"""
        <div class="campaign-banner" role="note">
          <strong>Limited-Time / Seasonal Note:</strong> Japanese convenience store fairs and seasonal snacks sell out quickly and may vary by region
          (confirmed as of {html.escape(art.get('verified_date', art['date']))}). Always verify live availability via the official X link below.
        </div>
        """

    check = art.get("carry_home_check", {})
    tour = art.get("recommended_tour", {})
    tour_links = build_tour_links(tour.get("search_query", f"{art['region']} Japan guided tour"))
    prose_html = markdown_to_html(art["content"])

    # Related articles (pick up to 3 other articles)
    related = [a for a in all_articles if a["slug"] != slug][:3]
    related_html = "\n".join(render_article_card(r, today_str) for r in related)

    body_html = f"""
    <article class="article-wrap">
      <div class="container-narrow">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="/">Home</a>
          <span>/</span>
          <span>{html.escape(art['category_label'])}</span>
          <span>/</span>
          <span>{html.escape(art['region'])}</span>
        </nav>

        <div class="ftc-notice">
          <strong>Reader Disclosure:</strong> Our souvenir stories and etiquette notes are 100% independent. Some tour booking and eSIM links on this page are affiliate links—if you book through them, Sora's Japan Notebook may earn a small commission at no extra cost to you.
        </div>

        {campaign_banner}

        <header class="article-header">
          <div class="card-meta-row cat-{html.escape(art.get('category', 'souvenir'))}">
            <span>{html.escape(art['category_label'])} &middot; {html.escape(art['region'])}</span>
            <span style="color:var(--ink-muted);">{art.get('reading_time', 4)} min read</span>
          </div>
          <h1>{html.escape(art['title'])}</h1>
          <p class="article-subtitle">{html.escape(art.get('subtitle', art['summary']))}</p>
          <div class="article-byline">
            <span class="byline-author">
              <img src="/assets/sora_avatar.jpg" alt="Sora">
              By Sora the Traveling Swallow
            </span>
            <span>Published: {html.escape(art['date'])}</span>
            <span>Verified: {html.escape(art.get('verified_date', art['date']))}</span>
          </div>
        </header>

        <figure class="sketch-figure">
          <img src="{html.escape(art['image'])}" alt="{html.escape(art['title'])} watercolor travel sketch">
          <figcaption>
            <span>Original watercolor travel sketch &mdash; {html.escape(art.get('souvenir_name', art['region']))}</span>
            <span>*Conceptual illustration. See official X link below for actual packaging.</span>
          </figcaption>
        </figure>

        <section class="check-box" aria-labelledby="carry-check-title">
          <div class="check-box-head">
            <h2 id="carry-check-title">Practical Traveler &amp; Carry-Home Check</h2>
            <span class="jp-pill">{html.escape(art.get('japanese_label', ''))}</span>
          </div>
          <div class="check-grid">
            <div class="check-key">Shelf Life</div>
            <div class="check-val">{html.escape(check.get('shelf_life', 'Varies by maker'))}</div>
            <div class="check-key">Flight &amp; Customs</div>
            <div class="check-val">{html.escape(check.get('carry_on_customs', 'Check local customs regulations'))}</div>
            <div class="check-key">Allergens / Diet</div>
            <div class="check-val">{html.escape(check.get('allergens_diet', 'Verify package label in store'))}</div>
            <div class="check-key">Where to Find</div>
            <div class="check-val">{html.escape(check.get('where_to_buy', art['region']))}</div>
            <div class="check-key">Typical Price</div>
            <div class="check-val">{html.escape(check.get('price_range', 'Varies by size'))}</div>
          </div>
        </section>

        {render_ad_slot("article_top")}

        <div class="article-prose">
          {prose_html}
        </div>

        {render_ad_slot("article_mid")}

        {render_x_only_official_box(art, status)}

        <section class="affiliate-stack" aria-label="Recommended Travel Bookings">
          <div class="aff-card tour">
            <span class="aff-kicker">Recommended {html.escape(art['region'])} Experience</span>
            <h3>{html.escape(tour.get('title', 'Explore Guided Local Tours'))}</h3>
            <p>{html.escape(tour.get('description', 'Discover hidden local shops and cultural insights with an English-speaking guide.'))}</p>
            <div class="aff-links">
              <a href="{html.escape(tour_links['klook'])}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff">{html.escape(tour.get('cta_label', 'Check Experiences & Tickets'))} (Klook) ↗</a>
              <a href="{html.escape(tour_links['tiqets'])}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff-alt">Tiqets Tickets ↗</a>
            </div>
          </div>

          <div class="aff-card esim">
            <span class="aff-kicker">Stay Online in Japan</span>
            <h3>Find Flagship Shops &amp; Translate Labels</h3>
            <p>Install a Japan eSIM before you board so Google Maps and camera translation work the second you step off the plane.</p>
            <div class="aff-links">
              <a href="{html.escape(AIRALO_URL)}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff">Airalo Japan eSIM ↗</a>
              <a href="{html.escape(YESIM_URL)}" target="_blank" rel="noopener noreferrer sponsored" class="btn-aff-alt">Yesim Japan eSIM ↗</a>
            </div>
          </div>
        </section>

        <div class="sora-card" style="margin-top:34px;">
          <img src="/assets/sora_avatar.jpg" alt="Sora the Traveling Swallow">
          <div>
            <h2>Written by Sora (The Traveling Swallow)</h2>
            <p>
              Sharing honest, ground-level Japanese souvenir stories, konbini discoveries, and respectful travel habits so your Japan journey feels deeper than a checklist.
            </p>
            <div style="display:flex; flex-wrap:wrap; align-items:center; gap:14px;">
              <a href="https://x.com/SoraJapanNote" target="_blank" rel="noopener noreferrer" class="btn-x">𝕏 Follow @SoraJapanNote ↗</a>
              <a href="{html.escape(THREADS_URL)}" target="_blank" rel="noopener noreferrer" class="btn-outline">🧵 Threads ↗</a>
              <a href="/about/" class="card-read-more">About Sora's Editorial Rules &rarr;</a>
            </div>
          </div>
        </div>
      </div>

      <div class="container">
        <section class="related-section">
          <h2>More From Sora's Notebook</h2>
          <div class="related-grid">
            {related_html}
          </div>
        </section>
      </div>
    </article>
    """

    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": art["title"],
        "description": art["summary"],
        "image": [f"{SITE_URL}{art['image']}"],
        "datePublished": art["date"],
        "dateModified": art.get("verified_date", art["date"]),
        "author": {"@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/about/"},
        "publisher": {"@type": "Organization", "name": SITE_NAME},
        "mainEntityOfPage": f"{SITE_URL}/articles/{slug}/",
    }

    page_html = render_layout(
        f"{art['title']} | {SITE_NAME}",
        art["summary"],
        f"/articles/{slug}/",
        body_html,
        og_image=art["image"],
        og_type="article",
        json_ld=ld,
    )
    with open(os.path.join(article_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_html)


def build_static_pages():
    pages = {
        "about": (
            f"About Sora & Editorial Policy | {SITE_NAME}",
            "Learn why Sora the Traveling Swallow guides our independent Japan souvenir and culture notebook, plus our original sketch and X verification policy.",
            """
            <h1>About Sora's Japan Notebook</h1>
            <p><strong>Sora's Japan Notebook</strong> is an independent English-language travel journal dedicated to the hidden stories behind Japan's regional souvenirs, real-world dining etiquette, and Tuesday convenience store (<em>konbini</em>) seasonal releases.</p>
            <h2>Why a Swallow Named Sora?</h2>
            <p>Across Japanese folklore and Western maritime heritage alike, the barn swallow (<em>tsubame</em>) represents <strong>safe passage, good fortune, and a joyful return home</strong>. Sora carries a small canvas backpack and sketchbook to document the cultural meaning behind everyday Japanese treasures.</p>
            <h2>Our Original Sketch &amp; Copyright Policy</h2>
            <p>Rather than scraping brand photos or copying packaging images without permission, every article features an original conceptual watercolor sketch created specifically for this journal. Whenever you want to verify exact current packaging or live convenience store campaign status, we link directly to official X (Twitter) accounts and official brand pages.</p>
            <h2>How We Handle Seasonal &amp; Limited Campaigns</h2>
            <p>Japan's seasonal snacks and konbini collaborations move fast. We clearly display verification dates and automatically mark past campaign windows as archives so travelers are never misled.</p>
            """,
        ),
        "disclosure": (
            f"Affiliate Disclosure (FTC) | {SITE_NAME}",
            "Full transparency regarding affiliate links and display advertising on Sora's Japan Notebook.",
            """
            <h1>Affiliate &amp; Advertising Disclosure</h1>
            <p>In accordance with U.S. Federal Trade Commission (FTC) guidelines and international transparency standards, please note the following:</p>
            <h2>Independent Souvenir Coverage</h2>
            <p>Our <em>1 Spot, 1 Souvenir</em> stories, etiquette guides, and konbini reviews are written independently for traveler value. Confectioners and convenience store chains do not pay to be featured.</p>
            <h2>Affiliate Links</h2>
            <p>To keep this site free and maintain our original travel illustrations, Sora's Japan Notebook participates in travel affiliate programs including tour platforms (such as Viator, GetYourGuide, and Klook) and travel connectivity providers (such as Airalo and Ubigi). If you click an affiliate link and make a booking or purchase, we may earn a small commission at <strong>no additional cost to you</strong>.</p>
            <h2>Display Advertising</h2>
            <p>This site may also display third-party advertisements (such as Google AdSense) to support ongoing editorial updates.</p>
            """,
        ),
        "privacy": (
            f"Privacy Policy | {SITE_NAME}",
            "Privacy Policy covering cookies, analytics, third-party advertising, and external X embeds on Sora's Japan Notebook.",
            """
            <h1>Privacy Policy</h1>
            <p>Sora's Japan Notebook respects your privacy. This policy explains what information may be processed when you visit our static website.</p>
            <h2>Cookies &amp; Third-Party Advertising</h2>
            <p>We may use third-party advertising partners (including Google AdSense) and affiliate tracking cookies when you click outbound booking links. Third-party vendors, including Google, use cookies to serve ads based on prior visits to this or other websites. You may opt out of personalized advertising by visiting Google Ads Settings.</p>
            <h2>Embedded X (Twitter) Content</h2>
            <p>Selected articles may include official X (Twitter) post embeds using privacy-enhanced <code>data-dnt="true"</code> settings. Interacting with embedded X content is governed by X Corp.'s privacy policy.</p>
            <h2>External Links</h2>
            <p>Our articles link to official Japanese brand websites, tourism portals, X accounts, and travel booking platforms. We are not responsible for the privacy practices of external websites.</p>
            """,
        ),
        "contact": (
            f"Contact & Corrections | {SITE_NAME}",
            "Report outdated seasonal information, suggest a local Japanese souvenir story, or contact the editorial desk.",
            """
            <h1>Contact &amp; Corrections</h1>
            <p>Spotted a seasonal konbini item that already sold out, a price update at a local shop, or a regional Japanese souvenir story you think travelers should know about?</p>
            <h2>Editorial Inquiries</h2>
            <p>We welcome factual corrections, local craft tips, and reader feedback. You can reach our editorial network via our project portal or official social channels as we expand Sora's Japan Notebook.</p>
            <p><strong>Editorial Network:</strong> Lilipat Step Media Group (Japan-based independent travel &amp; lifestyle publications).</p>
            """,
        ),
    }

    for slug, (title, desc, inner_html) in pages.items():
        page_dir = os.path.join(DIST_DIR, slug)
        os.makedirs(page_dir, exist_ok=True)
        body = f"""
        <section class="static-page">
          <div class="container-narrow">
            <div class="static-card">
              {inner_html}
              <p style="margin-top:28px;"><a href="/" class="card-read-more">&larr; Back to Sora's Japan Notebook</a></p>
            </div>
          </div>
        </section>
        """
        out_html = render_layout(title, desc, f"/{slug}/", body)
        with open(os.path.join(page_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(out_html)


def build_seo_files(articles: list, today_str: str):
    urls = [
        f"  <url><loc>{SITE_URL}/</loc><lastmod>{today_str}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>",
        f"  <url><loc>{SITE_URL}/about/</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.5</priority></url>",
        f"  <url><loc>{SITE_URL}/disclosure/</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.4</priority></url>",
        f"  <url><loc>{SITE_URL}/privacy/</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.4</priority></url>",
        f"  <url><loc>{SITE_URL}/contact/</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.4</priority></url>",
    ]
    for art in articles:
        urls.append(
            f"  <url><loc>{SITE_URL}/articles/{art['slug']}/</loc>"
            f"<lastmod>{art.get('verified_date', art['date'])}</lastmod>"
            f"<changefreq>weekly</changefreq><priority>0.8</priority></url>"
        )

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    with open(os.path.join(DIST_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap)

    robots = f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"
    with open(os.path.join(DIST_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots)

    if ADSENSE_CLIENT_ID:
        pub_id = ADSENSE_CLIENT_ID.replace("ca-", "")
        ads_txt = f"google.com, {pub_id}, DIRECT, f08c47fec0942fa0\n"
        with open(os.path.join(DIST_DIR, "ads.txt"), "w", encoding="utf-8") as f:
            f.write(ads_txt)

    rss_items = []
    for art in articles[:20]:
        rss_items.append(
            f"    <item>"
            f"<title>{html.escape(art['title'])}</title>"
            f"<link>{SITE_URL}/articles/{art['slug']}/</link>"
            f"<description>{html.escape(art['summary'])}</description>"
            f"<pubDate>{html.escape(art['date'])}</pubDate>"
            f"</item>"
        )
    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<rss version="2.0"><channel><title>{html.escape(SITE_NAME)}</title>'
        f'<link>{SITE_URL}/</link><description>{html.escape(SITE_DESCRIPTION)}</description>\n'
        + "\n".join(rss_items)
        + "\n</channel></rss>\n"
    )
    with open(os.path.join(DIST_DIR, "rss.xml"), "w", encoding="utf-8") as f:
        f.write(rss)


def main():
    today_str = datetime.now(JST).strftime("%Y-%m-%d")
    print(f"🐦 Building Store 5 ({SITE_NAME})... [SITE_URL={SITE_URL}]")

    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_ARTICLES_DIR, exist_ok=True)
    os.makedirs(DIST_ASSETS_DIR, exist_ok=True)

    # Copy all images & write stylesheet
    if os.path.exists(ASSETS_DIR):
        for fname in os.listdir(ASSETS_DIR):
            src = os.path.join(ASSETS_DIR, fname)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(DIST_ASSETS_DIR, fname))

    with open(os.path.join(DIST_ASSETS_DIR, "styles.css"), "w", encoding="utf-8") as f:
        f.write(STYLES_CSS.strip() + "\n")

    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        articles = json.load(f)

    # Sort newest first
    articles.sort(key=lambda a: a.get("date", ""), reverse=True)

    build_index(articles, today_str)
    for art in articles:
        build_article_page(art, articles, today_str)
    build_static_pages()
    build_seo_files(articles, today_str)

    print(f"✅ Store 5 built successfully: {len(articles)} articles + 4 static pages -> {DIST_DIR}")


if __name__ == "__main__":
    main()
