#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Store 5: Sora's Japan Notebook (旅するツバメ「ソラ」)
Automated English Inbound Article Generator (Gemini API + Curated Backup Pool)
- Optimized for US & Europe X (Twitter) peak hours:
    * slot_us_evening    (08:45 JST -> 09:00 JST X post = NY 19:00 / LA 16:00)
    * slot_eu_us_overlap (21:45 JST -> 22:00 JST X post = NY 08:00 / London 13:00 / Paris 14:00)
- Strict Editorial & Copyright Compliance:
    * 1 Spot x 1 Souvenir stories, Tuesday Konbini & Seasonal Snacks, or Real Japanese Etiquette
    * Original anime-style illustrations only (zero scraped brand photos)
    * Official X (Twitter) check links only (zero Instagram or non-X embeds)
    * Automatic verification date & expiry tracking for seasonal items
    * Pre-generates `x_post_text` (no URL, high engagement) and `x_reply_text` (with URL)
      for seamless local PC X automation (`local_pc_x_automation/`).
"""

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE5_DIR = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(STORE5_DIR, "articles", "articles.json")

JST = timezone(timedelta(hours=9))
NOW_JST = datetime.now(JST)
TODAY_STR = NOW_JST.strftime("%Y-%m-%d")

SITE_URL = os.environ.get("STORE5_SITE_URL", "https://sora.lilipat-cosme-bayarts.com").rstrip("/")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

# Available anime-style original illustrations in store5/assets/
AVAILABLE_IMAGES = {
    "souvenir_kyoto": "/assets/sketch_kyoto_yatsuhashi.jpg",
    "souvenir_tokyo": "/assets/sketch_asakusa_okoshi.jpg",
    "souvenir_mountain": "/assets/sketch_takayama_sarubobo.jpg",
    "souvenir_coast": "/assets/sketch_kamakura_hato.jpg",
    "souvenir_island_shrine": "/assets/sketch_miyajima_shamoji.jpg",
    "souvenir_craft": "/assets/sketch_kanazawa_goldleaf.jpg",
    "souvenir_tropical": "/assets/sketch_okinawa_chinsuko.jpg",
    "souvenir_winter_sweet": "/assets/sketch_hokkaido_sweets.jpg",
    "konbini_winter": "/assets/sketch_konbini_winter.jpg",
    "konbini_regional": "/assets/sketch_regional_snacks.jpg",
    "etiquette_dining": "/assets/sketch_etiquette_izakaya.jpg",
    "etiquette_street": "/assets/sora_hero.jpg",
    "etiquette_train": "/assets/sketch_regional_snacks.jpg",
}

# Rich curated fallback pool (used only if GEMINI_API_KEY is missing or API fails)
CURATED_BACKUP_POOL = [
    {
        "id": "nagoya-uiro-souvenir-story",
        "slug": "nagoya-uiro-steamed-mochi-souvenir-story",
        "title": "Nagoya's Uiro: The 600-Year-Old Medicine-Maker's Sweet That Locals Still Debate",
        "subtitle": "Lighter than yokan and less sticky than mochi—discover why Nagoya's signature steamed sweet shares its name with a medieval samurai throat medicine.",
        "summary": "Why does Nagoya's iconic rice-flour sweet Uiro share its name with a historic herbal medicine? Uncover the 14th-century backstory, modern bite-sized flavors, and carry-home shelf-life tips.",
        "category": "souvenir",
        "category_label": "1 Spot, 1 Souvenir",
        "region": "Aichi (Nagoya)",
        "souvenir_name": "Nagoya Uiro (Steamed Rice-Flour Sweet)",
        "japanese_label": "名古屋ういろう (なごやういろう)",
        "reading_time": 4,
        "image": "/assets/sketch_kyoto_yatsuhashi.jpg",
        "is_limited": False,
        "end_date": None,
        "official_x_url": "https://x.com/search?q=%E5%90%8D%E5%8F%A4%E5%B1%8B%20%E3%81%86%E3%81%84%E3%82%8D%E3%81%86&src=typed_query",
        "official_x_label": "See real Nagoya Uiro posts on X",
        "official_x_embed_url": None,
        "official_site_url": "https://www.nagoya-info.jp/en/",
        "carry_home_check": {
            "shelf_life": "Vacuum-sealed bar/bite packs: 20–30 days. Fresh steamed loaves: 2–3 days.",
            "carry_on_customs": "Solid sweet, carry-on & checked bag OK. Vacuum packs travel effortlessly.",
            "allergens_diet": "Classic rice-flour Uiro is naturally gluten-free and vegan-friendly (verify seasonal chestnut/milk flavors).",
            "where_to_buy": "Nagoya Station JR Takashimaya & Esca Underground Mall, Osu Shopping District.",
            "price_range": "¥600 – ¥1,300 ($4 – $8.80 USD)"
        },
        "recommended_tour": {
            "title": "Nagoya Castle, Osu Shopping Street & Local Gourmet Walking Tour",
            "description": "Explore samurai history and Nagoya's famously bold local food culture (miso katsu, hitsumabushi, and historic tea sweets) with a local guide.",
            "provider": "Viator / GetYourGuide",
            "cta_label": "Explore Nagoya Food & History Tours",
            "search_query": "Nagoya food history walking tour"
        },
        "x_post_text": "Ever wondered why Nagoya's famous chewy rice sweet 'Uiro' shares its name with a 600-year-old samurai throat medicine? 🍵✨\n\nIt's lighter than mochi, mostly vegan, and vacuum packs survive international flights easily.\n\n#JapanTravel #Nagoya",
        "content": "## A Sweet Named After a 14th-Century Herbal Medicine\n\nStop at Nagoya Station on the Shinkansen between Tokyo and Kyoto, and you will see sleek boxes of **Uiro**—a translucent, softly chewy steamed confection made from rice flour and sugar.\n\nIts strange backstory goes back to the 1300s, when a Chinese court physician with the title *Uiro* settled in Japan and became famous for a dark herbal pill. Because the glossy brown steamed sweet served alongside tea resembled the color and sheen of the famous medicine, the name **Uiro** stuck—and Nagoya perfected it into a beloved everyday treat.\n\n---\n\n## How to Buy Uiro That Travels Well\n\n- **Skip the giant fresh loaf on Day 1:** Freshly steamed Uiro hardens within 2–3 days.\n- **Grab modern mini-bar packs (*Hitokuchi Uiro*):** Individually sealed bite-sized bars stay soft for **3 to 4 weeks** and come in matcha, yuzu, cherry blossom, and roasted green tea.\n- **Enjoy it slightly chilled:** Locals love chilling Uiro for 30 minutes before slicing—it turns refreshingly bouncy alongside hot green tea."
    },
    {
        "id": "fukuoka-mentaiko-senbei-story",
        "slug": "fukuoka-hakata-spicy-cod-roe-crackers-souvenir-story",
        "title": "Fukuoka's Spicy Mentaiko Crackers: How a Post-War Port Dish Conquered Japan's Snack Aisle",
        "subtitle": "Fresh spicy cod roe can't survive a 12-hour flight—so Hakata locals invented an ultra-crisp savory cracker that packs all the umami.",
        "summary": "Love Fukuoka's famous spicy mentaiko? Learn how Hakata turned chilled spicy pollock roe into Japan's most addictive flight-friendly savory cracker—plus strict customs tips.",
        "category": "souvenir",
        "category_label": "1 Spot, 1 Souvenir",
        "region": "Fukuoka (Hakata)",
        "souvenir_name": "Hakata Mentaiko Rice Crackers (Menbei)",
        "japanese_label": "博多めんべい・明太子せんべい",
        "reading_time": 4,
        "image": "/assets/sketch_regional_snacks.jpg",
        "is_limited": False,
        "end_date": None,
        "official_x_url": "https://x.com/search?q=%E5%8D%9A%E5%A4%9A%20%E3%82%81%E3%82%93%E3%81%B9%E3%81%84&src=typed_query",
        "official_x_label": "See real Fukuoka mentaiko crackers on X",
        "official_x_embed_url": None,
        "official_site_url": "https://www.crossroadfukuoka.jp/en/",
        "carry_home_check": {
            "shelf_life": "120–180 days (sealed foil pairs).",
            "carry_on_customs": "Fully baked dry seafood cracker (far easier than fresh refrigerated roe). Always declare seafood snacks if returning to Australia/NZ.",
            "allergens_diet": "Contains FISH (pollock roe), SQUID, OCTOPUS, WHEAT, and SOY. Not vegetarian.",
            "where_to_buy": "Hakata Station Ming / Deitos souvenir halls and Fukuoka Airport.",
            "price_range": "¥600 – ¥1,400 ($4 – $9.50 USD)"
        },
        "recommended_tour": {
            "title": "Fukuoka Hakata Yatai Street Food Stall Evening Tour",
            "description": "Experience Fukuoka's legendary open-air yatai food stalls, tonkotsu ramen, and spicy mentaiko dishes with a bilingual local host.",
            "provider": "Klook / Viator",
            "cta_label": "Explore Fukuoka Yatai Food Tours",
            "search_query": "Fukuoka Hakata yatai street food tour"
        },
        "x_post_text": "Fresh spicy Mentaiko in Fukuoka won't survive a 12-hour flight home—so Hakata locals baked it with squid & octopus into Japan's most addictive savory cracker! 🌶️🍘\n\nLasts 6 months & pairs unreal with cold beer.\n\n#JapanTravel #Fukuoka",
        "content": "## Turning a Refrigerated Delicacy Into a Suitcase-Safe Icon\n\nFukuoka is Japan's undisputed street-food capital, famed for steaming open-air *yatai* stalls, rich ramen, and **Karashi Mentaiko** (spicy seasoned pollock roe). Originally adapted in Hakata in the late 1940s from Korean *myeongnan-jeot* to match Kyushu's dashi-rich palate, fresh mentaiko has one fatal flaw for tourists: **it must stay refrigerated**.\n\nHakata's clever solution? Pressing real mentaiko, squid, and octopus directly into razor-thin potato-starch crackers baked to a fiery, savory crunch.\n\n---\n\n## Insider Buying Tips in Hakata\n\n- **Watch the spice level:** Classic Plain has a gentle chili kick, while **Spicy (*Karaguchi*)** packs real habanero heat, and **Mayonnaise** is milder and wildly popular with kids.\n- **Look for Kyushu-only flavors:** Negi (green onion) and Katsuo (smoky bonito) boxes are favorites among Japanese business travelers flying out of Fukuoka Airport."
    },
    {
        "id": "shrine-temple-etiquette-insider",
        "slug": "japan-shrine-vs-temple-etiquette-insider-guide",
        "title": "Shrine vs. Temple in Japan: The 3-Second Visual Clue & Etiquette Mistakes Locals Notice",
        "subtitle": "Should you clap your hands or stay silent? Here is the effortless way to tell Shinto shrines from Buddhist temples—and respect both like a local.",
        "summary": "Clapping at a Buddhist temple is one of the most common tourist mix-ups in Japan. Learn the instant visual clue to tell shrines and temples apart, plus purifying fountain manners.",
        "category": "etiquette",
        "category_label": "Etiquette & Insider",
        "region": "Nationwide (Japan)",
        "souvenir_name": "Shrine & Temple Etiquette + Goshuin Stamps",
        "japanese_label": "神社と寺の参拝マナー・御朱印",
        "reading_time": 5,
        "image": "/assets/sketch_miyajima_shamoji.jpg",
        "is_limited": False,
        "end_date": None,
        "official_x_url": "https://x.com/search?q=japan%20shrine%20temple%20etiquette&src=typed_query",
        "official_x_label": "See Japan shrine etiquette tips on X",
        "official_x_embed_url": None,
        "official_site_url": "https://www.japan.travel/en/guide/",
        "carry_home_check": {
            "shelf_life": "Cultural etiquette + collectible Goshuin calligraphy stamps (¥300–¥500).",
            "carry_on_customs": "Keep ¥5 coins (go-en = 'good fate') and ¥100/¥500 coins handy for offerings & stamps.",
            "allergens_diet": "Never drink directly from the wooden ladle at purifying water fountains (temizuya)!",
            "where_to_buy": "Applies nationwide at Kyoto, Tokyo, Kamakura, Nara, and Miyajima.",
            "price_range": "Free entry at most shrines; Goshuin calligraphy stamp ¥300–¥500"
        },
        "recommended_tour": {
            "title": "Kyoto Hidden Shrines, Zen Temples & Local Etiquette Walking Tour",
            "description": "Visit peaceful neighborhood shrines and historic Buddhist temples with a local guide who explains the symbolism, architecture, and rituals.",
            "provider": "Viator / GetYourGuide",
            "cta_label": "Explore Kyoto Shrine & Temple Tours",
            "search_query": "Kyoto hidden shrines temples walking tour"
        },
        "x_post_text": "Quick Japan travel check: Should you clap your hands when praying? ⛩️🙏\n\n✅ Shinto Shrine (Torii gate): Bow twice, clap twice, bow once\n❌ Buddhist Temple (Incense burner): Bow silently—NO clapping!\n\nOne tiny detail locals deeply respect.\n\n#JapanTravel",
        "content": "## The 3-Second Visual Test: Shrine vs. Temple\n\nEven seasoned travelers mix up Japan's **Shinto Shrines (*Jinja*)** and **Buddhist Temples (*Otera*)**. Look at the entrance for three seconds and you will always know:\n\n- **Shinto Shrine (*Jinja*):** Marked by a **Torii gate** (often vermilion red or stone) and thick twisted ropes (*shimenawa*) with zigzag white paper.\n- **Buddhist Temple (*Otera*):** Marked by a grand wooden roofed gate (*Sanmon*), a large **incense burner** in the courtyard, and Buddha statues.\n\n---\n\n## The Prayer Rule: Clap Only at Shrines!\n\n- **At a Shinto Shrine:** Gently toss a coin (a ¥5 coin is lucky because *go-en* means \"good connection\"), **bow deeply twice, clap twice, make your quiet wish, and bow once more**.\n- **At a Buddhist Temple:** Toss a coin, place your palms together quietly in front of your chest, bow respectfully, and **do NOT clap**.\n\n---\n\n## 2 Bonus Etiquette Wins Locals Love\n\n1. **Walk along the edges of the shrine path:** The very center of the path (*seichu*) is considered the pathway of the gods (*kami*). Walking slightly left or right shows quiet awareness.\n2. **Water purification (*Temizuya*):** Pour water from the ladle into your cupped left hand to rinse your mouth—**never touch the wooden ladle directly to your lips!**"
    }
]


def get_current_slot_store5(now_jst: datetime):
    """
    US & Europe X peak hours schedule (JST):
      - slot_us_evening    : 08:20 - 09:20 JST (Target cron 08:45 JST -> 09:00 JST X post = NY 19:00 / LA 16:00)
      - slot_eu_us_overlap : 21:30 - 22:15 JST (Target cron 21:45 JST -> 22:00 JST X post = NY 08:00 / London 13:00 / Paris 14:00)
    """
    total_min = now_jst.hour * 60 + now_jst.minute
    if 500 <= total_min <= 560:      # 08:20 - 09:20 JST
        return "slot_us_evening", "米国夜ピーク枠 (09:00 JST投稿 / NY 19:00・LA 16:00)"
    if 1290 <= total_min <= 1335:    # 21:30 - 22:15 JST
        return "slot_eu_us_overlap", "米欧ダブルピーク枠 (22:00 JST投稿 / NY 08:00・欧州13-14:00)"
    return "slot_manual", "手動・臨時点火枠"


def choose_next_category(articles: list, now_jst: datetime) -> str:
    """
    Strategic editorial mix:
      - Tuesday JST: prioritize Konbini & Seasonal Snacks (Japan's weekly konbini launch day!)
      - Otherwise balance ~60% souvenir, ~20% konbini, ~20% etiquette
    """
    if now_jst.weekday() == 1:  # Tuesday
        recent_konbini = any(
            a.get("category") == "konbini" and a.get("date") == TODAY_STR
            for a in articles
        )
        if not recent_konbini:
            return "konbini"

    counts = {"souvenir": 0, "konbini": 0, "etiquette": 0}
    for a in articles:
        c = a.get("category", "souvenir")
        if c in counts:
            counts[c] += 1
    total = max(sum(counts.values()), 1)

    if counts["konbini"] / total < 0.18:
        return "konbini"
    if counts["etiquette"] / total < 0.22:
        return "etiquette"
    return "souvenir"


def get_available_gemini_models(api_key: str) -> list:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = []
        for m in data.get("models", []):
            name = m.get("name", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods and "gemini" in name.lower():
                clean = name.replace("models/", "")
                if not any(x in clean.lower() for x in ["vision", "embedding", "aqa", "imagen", "image", "tts", "audio", "robotics", "computer-use"]):
                    models.append(clean)

        def priority(m_name: str):
            ml = m_name.lower()
            if ml == "gemini-flash-latest":
                return 0
            if ml == "gemini-flash-lite-latest":
                return 1
            if "3" in ml and "flash" in ml and "lite" not in ml:
                return 2
            if "3" in ml and "flash" in ml:
                return 3
            if "flash" in ml and "2.5" not in ml and "2.0" not in ml:
                return 4
            return 5

        models.sort(key=priority)
        return models[:5]
    except Exception as e:
        print(f"⚠️ [Store 5] Gemini model list lookup failed: {e}")
        return ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3-flash-preview"]


def call_gemini_json(prompt: str, api_key: str) -> dict | None:
    models = get_available_gemini_models(api_key)
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.75,
                "responseMimeType": "application/json",
            },
        }
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
            parsed = json.loads(text)
            if isinstance(parsed, dict) and parsed.get("title") and parsed.get("content"):
                print(f"✨ [Store 5] Gemini ({model}) generated article successfully.")
                return parsed
        except Exception as e:
            print(f"⚠️ [Store 5] Gemini ({model}) failed: {e}")
            time.sleep(1)
    return None


def generate_article_with_gemini(existing_articles: list, target_category: str, api_key: str) -> dict | None:
    month_name = NOW_JST.strftime("%B %Y")
    existing_summary = "\n".join(
        f"- [{a.get('category')}] {a.get('region')} | {a.get('souvenir_name')} | {a.get('title')}"
        for a in existing_articles
    )
    image_keys = ", ".join(AVAILABLE_IMAGES.keys())

    cat_instruction = {
        "souvenir": (
            "Write a '1 Spot, 1 Souvenir' cultural heritage article focusing on ONE specific Japanese sightseeing destination "
            "(not already covered below—e.g. Uji, Nara, Nagasaki, Matsuyama, Kurashiki, Sendai, Kobe, Kawagoe, Nikko, Hakone, Kinosaki, Kumamoto, Kagoshima, Sapporo/Otaru, Aomori, Matsumoto, Ise, etc.) "
            "and ONE authentic carry-home local souvenir/craft/sweet from that exact spot, highlighting its fascinating history, local legend, or insider story."
        ),
        "konbini": (
            f"Write a fresh '{month_name}' Japanese convenience store (konbini) seasonal snack, regional confectioner drop, or limited-edition Japanese snack-maker guide "
            "(distinct from existing articles below—e.g. regional KitKat/Pocky/Calbee flavors, winter/spring matcha or citrus/hojicha seasonal drops, konbini hot counter snacks like oden/karaage/karaage-kun style culture without trademark abuse, or supermarket vs konbini souvenir snacks). "
            "Set is_limited=true and end_date to about 75 days from today."
        ),
        "etiquette": (
            "Write a super engaging, empathetic 'Real Japanese Etiquette & Insider Culture' article answering a real pain point foreign travelers face in Japan "
            "(not already covered below—e.g. onsen tattoo & bathing rules, cashless vs cash-only ramen ticket machines, bowing & tipping myths, taxi automatic doors & luggage, quiet restaurant reservations, tax-free shopping sealed-bag rules, coin lockers & luggage forwarding)."
        ),
    }[target_category]

    cat_label_map = {
        "souvenir": "1 Spot, 1 Souvenir",
        "konbini": "Konbini & Seasonal",
        "etiquette": "Etiquette & Insider",
    }

    strategy_block = ""
    try:
        import sys as _sys
        _repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if _repo_root not in _sys.path:
            _sys.path.insert(0, _repo_root)
        from analytics_strategy.strategy_loader import get_strategy_prompt_block
        strategy_block = get_strategy_prompt_block("store5_sora", lang="en")
    except Exception:
        strategy_block = ""

    prompt = f"""You are Sora the Traveling Swallow, editor of "Sora's Japan Notebook" (https://sora.lilipat-cosme-bayarts.com),
an acclaimed English-language Japan travel publication written for US, UK, European, and Australian travelers.

TODAY (JST): {TODAY_STR} ({month_name})
TARGET CATEGORY: {target_category} ({cat_label_map[target_category]})

TASK:
{cat_instruction}
{strategy_block}
STRICT EDITORIAL & LEGAL RULES:
1. ZERO DUPLICATION: Never repeat any destination+souvenir or core topic already listed below:
{existing_summary}
2. AUTHENTIC INSIDER VALUE: Go far beyond generic travel clichés. Include real historical context, local habits, practical flight/customs/allergen/dietary warnings, and specific Japanese characters travelers can look for in stores.
3. COPYRIGHT & X-ONLY RULE:
   - Never scrape or reference Instagram/TikTok embeds.
   - Provide `official_x_url` pointing ONLY to `https://x.com/...` (either an official Japanese brand/tourism X account or a clean Japanese X search URL like `https://x.com/search?q=...&src=typed_query` so readers can view real current product photos safely).
   - Set `official_x_embed_url` to null unless you are 100% certain of a real official X status URL.
4. NATURAL ENGAGING ENGLISH: Warm, vivid, magazine-grade English (550–800 words in `content` using Markdown `##`, `###`, bullet lists, and one `> **Sora's Insider Note:**` callout).
5. X (TWITTER) LAUNCH COPY:
   - `x_post_text`: Punchy, curiosity-driven English post for US/EU readers (MAX 220 characters, NO URLs inside, 1–2 relevant hashtags like `#JapanTravel`).
   - `x_reply_text`: Short friendly reply inviting readers to read the full shelf-life/customs/insider guide (NO URL needed—our bot appends the exact article URL automatically).

Return ONLY a single valid JSON object matching this schema:
{{
  "slug": "lowercase-english-hyphen-slug-unique",
  "title": "Compelling Editorial Headline (55–85 chars)",
  "subtitle": "Intriguing 1-sentence deck (90–145 chars)",
  "summary": "SEO meta description (120–160 chars)",
  "category": "{target_category}",
  "category_label": "{cat_label_map[target_category]}",
  "region": "Prefecture or City (e.g. Nara, Nagasaki, Uji (Kyoto), Nationwide (Japan))",
  "souvenir_name": "Short clear name of the souvenir / topic",
  "japanese_label": "Japanese characters + hiragana reading (e.g. 柿の葉寿司 (かきのはずし))",
  "reading_time": 5,
  "image_key": "Pick the single best key from: {image_keys}",
  "is_limited": {str(target_category == 'konbini').lower()},
  "end_date": "{(NOW_JST + timedelta(days=75)).strftime('%Y-%m-%d') if target_category == 'konbini' else ''}",
  "official_x_url": "https://x.com/search?q=...",
  "official_x_label": "See real [Topic] photos & posts on X",
  "official_site_url": "https://www.japan.travel/en/",
  "carry_home_check": {{
    "shelf_life": "Exact realistic shelf life or travel note",
    "carry_on_customs": "Carry-on/checked luggage & US/EU/AU customs guidance",
    "allergens_diet": "Key allergens (wheat/dairy/egg/nuts/lard/gelatin/alcohol) & vegan/halal notes",
    "where_to_buy": "Specific real districts, stations, or shop types",
    "price_range": "Realistic yen & USD range (e.g. ¥700 – ¥1,500 ($4.70 – $10 USD))"
  }},
  "recommended_tour": {{
    "title": "Relevant guided local experience title for this region/topic",
    "description": "1–2 sentences explaining why a local English guide elevates this experience",
    "provider": "Viator / GetYourGuide / Klook",
    "cta_label": "Short CTA button text",
    "search_query": "Clean English search query for Viator/GYG/Klook (e.g. Nara deer park cultural walking tour)"
  }},
  "x_post_text": "Hooky English X post without URL (<= 220 chars, 1-2 hashtags)",
  "x_reply_text": "Short English reply text before URL (e.g. Full heritage story, shelf-life & customs guide here 👇)",
  "content": "## First Heading\\n\\nRich markdown article body (550–800 words)..."
}}
"""
    return call_gemini_json(prompt, api_key)


def sanitize_article(raw: dict, slot: str) -> dict:
    slug = re.sub(r"[^a-z0-9\-]", "-", str(raw.get("slug", "")).lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    if not slug:
        slug = f"japan-story-{TODAY_STR}-{int(time.time())}"

    img_key = raw.get("image_key", "")
    image = raw.get("image") or AVAILABLE_IMAGES.get(img_key)
    if not image or not image.startswith("/assets/"):
        cat = raw.get("category", "souvenir")
        if cat == "konbini":
            image = "/assets/sketch_konbini_winter.jpg"
        elif cat == "etiquette":
            image = "/assets/sora_hero.jpg"
        else:
            image = "/assets/sketch_kyoto_yatsuhashi.jpg"

    # Enforce X-only rule strictly
    x_url = str(raw.get("official_x_url") or "")
    if not x_url.startswith("https://x.com/"):
        q = urllib.parse.quote(raw.get("japanese_label") or raw.get("souvenir_name") or "Japan souvenir")
        x_url = f"https://x.com/search?q={q}&src=typed_query"

    end_date = raw.get("end_date") or None
    is_limited = bool(raw.get("is_limited"))
    if not is_limited:
        end_date = None

    x_post = str(raw.get("x_post_text") or "").strip()
    if not x_post:
        x_post = f"{raw.get('title', '')}\n\n{raw.get('subtitle', '')}\n\n#JapanTravel"
    # Ensure no raw URL leaked into main X post
    x_post = re.sub(r"https?://\S+", "", x_post).strip()

    x_reply = str(raw.get("x_reply_text") or "").strip()
    if not x_reply:
        x_reply = "Read the full story, shelf-life & customs check in Sora's Japan Notebook 👇"

    return {
        "id": raw.get("id") or slug,
        "slug": slug,
        "title": str(raw.get("title", "")).strip(),
        "subtitle": str(raw.get("subtitle") or raw.get("summary", "")).strip(),
        "summary": str(raw.get("summary", "")).strip(),
        "date": TODAY_STR,
        "verified_date": TODAY_STR,
        "slot": slot,
        "category": raw.get("category", "souvenir"),
        "category_label": raw.get("category_label", "1 Spot, 1 Souvenir"),
        "region": str(raw.get("region", "Japan")).strip(),
        "souvenir_name": str(raw.get("souvenir_name", "")).strip(),
        "japanese_label": str(raw.get("japanese_label", "")).strip(),
        "reading_time": int(raw.get("reading_time") or 5),
        "image": image,
        "is_limited": is_limited,
        "end_date": end_date,
        "official_x_url": x_url,
        "official_x_label": str(raw.get("official_x_label") or "See real photos & updates on X").strip(),
        "official_x_embed_url": None,
        "official_site_url": str(raw.get("official_site_url") or "https://www.japan.travel/en/").strip(),
        "carry_home_check": raw.get("carry_home_check") or {},
        "recommended_tour": raw.get("recommended_tour") or {},
        "x_post_text": x_post,
        "x_reply_text": x_reply,
        "content": str(raw.get("content", "")).strip(),
    }


def is_duplicate_article(candidate: dict, existing: list) -> bool:
    c_slug = candidate["slug"].lower()
    c_title = candidate["title"].lower()
    c_souvenir = candidate.get("souvenir_name", "").lower()
    for a in existing:
        if a.get("slug", "").lower() == c_slug:
            return True
        if a.get("title", "").lower() == c_title:
            return True
        ex_souv = a.get("souvenir_name", "").lower()
        if c_souvenir and ex_souv and (c_souvenir == ex_souv):
            return True
    return False


def load_articles() -> list:
    if not os.path.exists(ARTICLES_JSON):
        return []
    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def save_articles(articles: list):
    with open(ARTICLES_JSON, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)


def main():
    force = "--force" in sys.argv
    slot, slot_desc = get_current_slot_store5(NOW_JST)
    print(f"🐦 Running Store 5 (Sora's Japan Notebook) Auto-Generator | {NOW_JST.strftime('%Y-%m-%d %H:%M JST')} | {slot_desc}")

    articles = load_articles()

    # Daily & slot cap: max 2 new articles per day (1 for US evening peak, 1 for EU/US overlap peak)
    is_catchup = "--catchup" in sys.argv
    if not force:
        today_articles = [a for a in articles if a.get("date") == TODAY_STR]
        if len(today_articles) >= 2:
            print(f"ℹ️ [Store 5] Daily cap (2 articles/day) reached for {TODAY_STR}. Skipping.")
            return
        today_slots = {a.get("slot") for a in today_articles if a.get("slot")}
        if is_catchup or slot == "slot_manual" or slot in today_slots:
            # まだ埋まっていない欧米ピーク枠を自動で補完する
            elapsed_peaks = ["slot_us_evening"]
            if NOW_JST.hour >= 21 and NOW_JST.minute >= 30:
                elapsed_peaks.append("slot_eu_us_overlap")
            elif NOW_JST.hour >= 22:
                elapsed_peaks.append("slot_eu_us_overlap")
            missing_peaks = [s for s in elapsed_peaks if s not in today_slots]
            if not missing_peaks:
                if slot in today_slots:
                    print(f"ℹ️ [Store 5] Slot '{slot}' already generated for {TODAY_STR}. Skipping to avoid duplicates.")
                    return
                if is_catchup:
                    print(f"ℹ️ [Store 5] Catch-up not needed for {TODAY_STR} (elapsed peak slots already covered).")
                    return
            else:
                slot = missing_peaks[0]
                print(f"🔄 [Store 5] Assigning missing peak slot: {slot}")

    target_category = choose_next_category(articles, NOW_JST)
    print(f"🎯 Target editorial category: {target_category}")

    added_article = None

    # 1. Primary path: Gemini API generation
    if GEMINI_API_KEY:
        raw = generate_article_with_gemini(articles, target_category, GEMINI_API_KEY)
        if raw:
            cand = sanitize_article(raw, slot)
            if not is_duplicate_article(cand, articles) and len(cand["content"]) >= 400:
                added_article = cand
            else:
                print(f"⚠️ [Store 5] Gemini candidate skipped (duplicate or too short): {cand.get('slug')}")
    else:
        print("ℹ️ [Store 5] GEMINI_API_KEY not set; checking curated backup pool...")

    # 2. Fallback path: Curated backup pool
    if not added_article:
        for item in CURATED_BACKUP_POOL:
            cand = sanitize_article(item, slot)
            if not is_duplicate_article(cand, articles):
                added_article = cand
                print(f"📦 [Store 5] Using curated backup article: {cand['title']}")
                break

    if added_article:
        articles.insert(0, added_article)
        save_articles(articles)
        print(f"✅ Added Store 5 article [{added_article['category']}]: {added_article['title']} (slug={added_article['slug']})")
        print(f"📣 Ready for local X post: {added_article['x_post_text'][:90]}...")
    else:
        print("ℹ️ No new Store 5 article added in this run.")


if __name__ == "__main__":
    main()
