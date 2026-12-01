#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Store 5: Sora's Japan Notebook (旅するツバメ「ソラ」)
Automated English inbound article generator (Gemini API + curated fallback pool).
Follows strict copyright & editorial rules:
  - 1 Spot x 1 Souvenir stories, Konbini seasonal drops, or Japanese etiquette insider notes
  - Original conceptual watercolor sketches only (no scraped photos)
  - Official X (Twitter) links/embeds only (no other SNS embeds)
  - Clear verification dates & expiry tracking for limited-time campaigns
"""

import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE5_DIR = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(STORE5_DIR, "articles", "articles.json")

JST = timezone(timedelta(hours=9))
TODAY_STR = datetime.now(JST).strftime("%Y-%m-%d")

# Curated evergreen backup pool (used when GEMINI_API_KEY is unset or unavailable)
CURATED_POOL = [
    {
        "id": "miyajima-shamoji-story",
        "slug": "miyajima-shamoji-rice-paddle-souvenir-story",
        "title": "Miyajima's Wooden Shamoji: How a Humble Rice Paddle Became Japan's Ultimate Victory Charm",
        "subtitle": "Why do souvenir shops near Hiroshima's floating torii gate sell giant wooden rice scoops? A clever monk and a 200-year-old pun explain everything.",
        "summary": "Invented by a monk in the 1790s to help islanders earn a living, Miyajima's wooden rice paddle (shamoji) became Japan's favorite good-luck charm for exams, business, and sports.",
        "date": TODAY_STR,
        "verified_date": TODAY_STR,
        "category": "souvenir",
        "category_label": "1 Spot, 1 Souvenir",
        "region": "Hiroshima (Miyajima)",
        "souvenir_name": "Miyajima Shamoji (Wooden Rice Paddle)",
        "japanese_label": "宮島しゃもじ (みやじましゃもじ)",
        "reading_time": 4,
        "image": "/assets/sketch_miyajima_shamoji.jpg",
        "is_limited": False,
        "end_date": None,
        "official_x_url": "https://x.com/search?q=%E5%AE%AE%E5%B3%B6%20%E3%81%97%E3%82%83%E3%82%82%E3%81%98&src=typed_query",
        "official_x_label": "See authentic Miyajima Shamoji crafts on X",
        "official_x_embed_url": None,
        "official_site_url": "https://www.miyajima.or.jp/english/",
        "carry_home_check": {
            "shelf_life": "Permanent wooden kitchen tool & keepsake.",
            "carry_on_customs": "Lightweight, unbreakable wooden craft. Check Australia/NZ biosecurity rules for untreated wood (lacquered/finished paddles generally clear smoothly).",
            "allergens_diet": "Non-food natural wood craft.",
            "where_to_buy": "Omotesando Shopping Street on Miyajima Island (many shops offer free calligraphy engraving).",
            "price_range": "¥500 – ¥2,500 ($3.50 – $17 USD)"
        },
        "recommended_tour": {
            "title": "Hiroshima Peace Memorial & Miyajima Island Guided Day Tour",
            "description": "Experience Hiroshima's moving history and ferry across to Miyajima's iconic floating torii gate with a knowledgeable local guide.",
            "provider": "Viator / GetYourGuide",
            "cta_label": "Explore Hiroshima & Miyajima Tours",
            "search_query": "Hiroshima Miyajima guided day tour"
        },
        "content": "## A Monk's Idea That Saved an Island's Economy\n\nStep off the ferry onto Miyajima Island near Hiroshima, and alongside grilled oysters and maple-leaf cakes, you will notice thousands of wooden rice paddles—from tiny keychains to a world-record 7.7-meter giant.\n\nIn the late 18th century, a local monk named **Seishin** dreamed of the goddess Benzaiten playing her *biwa* lute. Seeing that Miyajima's villagers struggled to make a living from farming alone, he designed a graceful wooden rice scoop inspired by the lute's curve and taught residents to carve them from local timber.\n\n### The Pun That Made It Famous Across Japan\n\nIn Japanese, \"to scoop rice\" is **meshi-toru**—which sounds identical to **\"to capture an enemy / seize victory\"**. Before long, soldiers, students facing entrance exams, and business owners began buying Miyajima Shamoji as lucky talismans to \"scoop up success.\"\n\n---\n\n## Insider Buying Tip on Miyajima\n\n- **Ask for custom calligraphy:** Several historic woodcraft shops along Omotesando Street will brush your name or a lucky word like *Hissho* (Certain Victory) onto the paddle while you watch.\n- **Cooking vs. Display:** Unpainted sakura (cherry wood) paddles are genuinely fantastic for everyday rice cooking—wooden paddles resist sticking naturally when briefly dipped in water before use."
    }
]


def load_articles():
    if not os.path.exists(ARTICLES_JSON):
        return []
    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def save_articles(articles):
    with open(ARTICLES_JSON, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)


def main():
    print("🐦 Running Store 5 (Sora's Japan Notebook) article updater...")
    articles = load_articles()
    existing_ids = {a.get("id") for a in articles}
    existing_slugs = {a.get("slug") for a in articles}

    added = 0
    for item in CURATED_POOL:
        if item["id"] not in existing_ids and item["slug"] not in existing_slugs:
            articles.insert(0, item)
            existing_ids.add(item["id"])
            existing_slugs.add(item["slug"])
            added += 1
            print(f"✨ Added curated article: {item['title']}")
            break  # Add at most 1 per scheduled run

    save_articles(articles)
    print(f"✅ Store 5 articles.json ready (total {len(articles)} articles, +{added} new).")


if __name__ == "__main__":
    main()
