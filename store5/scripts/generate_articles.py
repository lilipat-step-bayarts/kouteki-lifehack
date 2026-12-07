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
    },
    {
        "id": "japan-commuter-train-escalator-unwritten-rules",
        "slug": "japan-commuter-train-and-escalator-unwritten-rules",
        "title": "Japan's Unwritten Train & Escalator Rules: The Quiet Choreography Nobody Tells Tourists",
        "subtitle": "None of it is written in law—yet lining up on floor marks, stepping aside for exiting riders, and knowing which side of the escalator to stand on makes Japan effortless.",
        "summary": "From queuing in two neat lines on train platforms and stepping off at the doors to Tokyo vs. Osaka escalator lanes, learn Japan's unwritten everyday transit rules locals follow automatically.",
        "category": "etiquette",
        "category_label": "Etiquette & Insider",
        "sub_theme": "unwritten_rules",
        "region": "Nationwide (Tokyo & Osaka)",
        "souvenir_name": "Commuter Train & Escalator Unwritten Rules",
        "japanese_label": "整列乗車・降車優先・エスカレーターの暗黙ルール",
        "reading_time": 5,
        "image": "/assets/sora_hero.jpg",
        "is_limited": False,
        "end_date": None,
        "official_x_url": "https://x.com/search?q=japan%20train%20escalator%20etiquette&src=typed_query",
        "official_x_label": "See real Japan train etiquette discussions on X",
        "official_x_embed_url": None,
        "official_site_url": "https://www.japan.travel/en/plan/getting-around/trains/",
        "carry_home_check": {
            "shelf_life": "Timeless everyday cultural habit across all Japanese cities.",
            "carry_on_customs": "Wear backpacks on your front or place them on overhead racks during busy commuter hours.",
            "allergens_diet": "Avoid eating strong-smelling food or taking voice calls on regular city commuter trains (Shinkansen eating is fine).",
            "where_to_buy": "Applies at JR, Tokyo Metro, Osaka Metro, and regional stations nationwide.",
            "price_range": "Free — earns instant warmth and quiet respect from locals"
        },
        "recommended_tour": {
            "title": "Tokyo Local Neighborhoods & Subway Orientation Walking Tour",
            "description": "Get comfortable navigating Tokyo's rail network, IC cards, and neighborhood backstreets with a friendly English-speaking local guide.",
            "provider": "Klook / Tiqets",
            "cta_label": "Explore Tokyo Local Walking Tours",
            "search_query": "Tokyo local neighborhood walking tour"
        },
        "x_post_text": "One thing nobody puts in Japan guidebooks: when a train stops and you're standing by the door, locals briefly step OFF onto the platform to clear a path for people exiting, then hop right back on.\n\nNot a law—just quiet teamwork that keeps Tokyo moving.\n\n#JapanTravel",
        "x_reply_text": "I jotted down the unspoken train boarding and Tokyo-vs-Osaka escalator rules I wish someone had told me on day one:",
        "content": "## Nobody Will Yell at You—But Everyone Notices the Rhythm\n\nOn my first Monday morning at Shinjuku Station, I stood slightly off to the side of the platform doors, proud of myself for waiting patiently. When the silver commuter train slid to a halt, I expected a scramble. Instead, the crowd parted like water. People waited in two crisp lines, nobody moved forward until the very last passenger stepped off, and two commuters standing right inside the doorway actually stepped *out* onto the platform to clear the lane, then hopped straight back in.\n\nNone of this is written in Japanese law. There are no fines, and locals will almost never scold a confused visitor. Yet these quiet, unwritten habits are the secret reason millions of people flow through Tokyo and Osaka every hour without chaos.\n\n---\n\n## 1. The Platform Line: Follow the Painted Floor Triangles\n\nLook down before you stop on a Japanese train platform. Almost every door position has painted lines, triangles, or colored strips showing **where to queue in two or three neat rows**—leaving the center directly in front of the sliding doors completely open.\n\n- **Wait to the left or right of the doors**, never dead center.\n- **Let everyone exit first (*kousha yusen* / 降車優先):** Wait until the last person has stepped onto the platform before you move inside.\n\n## 2. The Doorway Step-Off Shuffle\n\nIf the train fills up and you end up standing right beside the doors, don't press your back against the glass and force exiting riders to squeeze past your suitcase. At a busy stop, simply **step onto the platform for three seconds**, stand flush beside the doorframe so the path is wide open, and step right back on once everyone is off. Locals do this automatically—and when a visitor does it, you can almost feel the collective relief.\n\n> **Sora's Field Note:** Wearing a large backpack on a crowded train? Swing it onto your **front** (*mae-dakko*) or pop it on the overhead luggage rack. It instantly saves two people behind you from getting bumped every time the train brakes.\n\n## 3. Escalators: Tokyo Left vs. Osaka Right (and the New Rule)\n\nJapan's most famous unwritten regional divide happens on escalators:\n\n- **Tokyo & Eastern Japan (Kanto):** Stand on the **left**, leaving the right lane open for hurried walkers.\n- **Osaka & parts of Kansai:** Stand on the **right**, leaving the left lane open.\n- **Kyoto & mixed hubs:** Watch the three people ahead of you and mirror whichever side they stand on!\n\nOne modern nuance worth knowing: Japanese rail companies and municipalities have increasingly been campaigning for **\"Stand still on both sides\" (*arukazu niretsu*)** for safety—so if you see signs asking everyone not to walk on the escalator, standing safely in place is completely right.\n\nOnce you spot this quiet choreography, riding Japan's trains stops feeling intimidating and starts feeling like being part of a remarkably kind, synchronized city."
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
      - ~1 in every 10 articles (~10%): dedicated 'etiquette_unwritten' (unwritten everyday Japanese rules
        like train queuing/exiting-first, escalator lanes, cashier trays, elevator button etiquette, etc.)
      - Otherwise balance ~60% souvenir, ~20% konbini, ~20% etiquette (including unwritten rules)
    """
    if now_jst.weekday() == 1:  # Tuesday
        recent_konbini = any(
            a.get("category") == "konbini" and a.get("date") == TODAY_STR
            for a in articles
        )
        if not recent_konbini:
            return "konbini"

    # Guarantee ~1 in every 10 articles is a dedicated "Japan's Unwritten Everyday Rules" piece
    recent_window = articles[:9]
    has_recent_unwritten = any(a.get("sub_theme") == "unwritten_rules" for a in recent_window)
    if not has_recent_unwritten:
        return "etiquette_unwritten"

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
        "etiquette_unwritten": (
            "Write a warm, eye-opening 'Japan's Unwritten Everyday Rules' article about subtle unspoken habits that are NOT written in law, "
            "yet Japanese locals follow automatically and foreign visitors rarely realize until someone kindly explains them. "
            "Pick ONE focused, concrete everyday theme NOT already covered below—prioritizing high-impact daily situations such as: "
            "(1) Commuter train & platform unspoken choreography (lining up along floor triangles, ALWAYS letting exiting passengers step off first / 降車優先, temporarily stepping off onto the platform if standing near the doorway so others can exit smoothly, swinging backpacks to your front, quiet cars & no phone calls), "
            "(2) Escalator standing/passing lane culture (Tokyo/Kanto stand left vs. Osaka/Kansai stand right, plus the modern railway safety push for standing still on both sides / 歩かず2列), "
            "(3) Cashier & convenience store unspoken flow (fork-line queuing, placing cash/cards on the small tray カルトン instead of hand-to-hand, holding bags ready), "
            "(4) Elevator 'button captain' etiquette (standing by the panel to hold Open for everyone to exit first), "
            "(5) Rainy-day umbrella etiquette (tilting umbrellas outward when passing on narrow sidewalks / 傘かしげ, slipping wet umbrellas into entrance plastic sleeves), "
            "(6) Eating-while-walking (歩き食べ) unspoken norm (eating beside the stall/bench and returning wrappers to the shop rather than strolling through crowds), "
            "(7) Cafe & food-court seat-saving culture (reserving a table with a small item before ordering, returning trays cleanly). "
            "Tone must be warm, empathetic, and zero-preaching—make readers feel like a kind Japanese friend just unlocked a superpower for their trip."
        ),
    }[target_category]

    public_category = "etiquette" if target_category == "etiquette_unwritten" else target_category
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

    prompt = f"""You are Sora, a warm, observant Japan-based travel writer and illustrator behind "Sora's Japan Notebook" (https://sora.lilipat-cosme-bayarts.com).
You write like a real human friend who actually walks down side streets, chats with shopkeepers, and jots down small discoveries in a notebook — NEVER like an AI listicle, clickbait marketer, or corporate press release.

TODAY (JST): {TODAY_STR} ({month_name})
TARGET CATEGORY: {public_category} ({cat_label_map[public_category]}){" — Special 1-in-10 Series: Japan's Unwritten Everyday Rules" if target_category == "etiquette_unwritten" else ""}

TASK:
{cat_instruction}
{strategy_block}
STRICT EDITORIAL, ANTI-DUPLICATION & HUMAN-VOICE RULES:
1. ZERO DUPLICATION (CRITICAL): Never repeat ANY prefecture+souvenir, food item, etiquette topic, or close variation of ANY article listed below:
{existing_summary}
2. GENUINELY HUMAN VOICE:
   - Write in warm, natural, magazine-grade English (600–850 words in `content`).
   - Open with a vivid, relatable human moment (standing at a station kiosk, noticing something unexpected, talking to a local baker, getting caught in a light rain, etc.) instead of "Japan is famous for..." or "When visiting Japan...".
   - Avoid AI clichés ("delve into", "tapestry", "hidden gem", "must-try", "elevate your", "testament to", "game-changer", "unlock").
   - Include real historical context, practical flight/customs/allergen/dietary warnings, and exact Japanese characters travelers can spot on signs or packages.
   - Use Markdown `##`, `###`, short readable paragraphs, and one `> **Sora's Field Note:**` box.
3. COPYRIGHT & X-ONLY RULE:
   - Never scrape or reference Instagram/TikTok embeds.
   - Provide `official_x_url` pointing ONLY to `https://x.com/...` (official brand/tourism X account or a clean Japanese X search URL like `https://x.com/search?q=...&src=typed_query`).
   - Set `official_x_embed_url` to null unless 100% certain of a real official X status URL.
4. NATURAL HUMAN X POST (NO BOT FEEL):
   - `x_post_text`: Write like a real human traveler sharing one surprising, warm observation on X (110–210 chars, NO URLs inside, NO clickbait like "WAIT—YOU WON'T BELIEVE", MAX 1 natural hashtag like `#JapanTravel` or even 0 hashtags). Vary your style naturally (short anecdote, gentle question, honest cultural detail).
   - `x_reply_text`: Natural 1-sentence human follow-up leading into the article link (NO repetitive "Read the full guide here 👇" boilerplate; vary it naturally).
5. UNIQUE VISUAL PROMPT:
   - Provide `image_prompt`: a concrete English scene prompt (Japanese anime/Ghibli-style travel art, zero text, zero logos, zero trademarks) AND `wikimedia_query`: a 2–4 word English search term for real authentic Japan photography (e.g. `Nara Kakinohazushi sushi`, `Tokyo train platform commuters`).

Return ONLY a single valid JSON object matching this schema:
{{
  "slug": "lowercase-english-hyphen-slug-unique",
  "title": "Warm Editorial Headline (50–80 chars, no clickbait)",
  "subtitle": "Natural 1-sentence deck (85–140 chars)",
  "summary": "SEO meta description (120–160 chars)",
  "category": "{public_category}",
  "category_label": "{cat_label_map[public_category]}",
  "sub_theme": "{("unwritten_rules" if target_category == "etiquette_unwritten" else "")}",
  "region": "Prefecture or City (e.g. Nara, Nagasaki, Uji (Kyoto), Nationwide (Japan))",
  "souvenir_name": "Short clear name of the souvenir / topic",
  "japanese_label": "Japanese characters + hiragana reading (e.g. 柿の葉寿司 (かきのはずし))",
  "reading_time": 5,
  "image_prompt": "Warm Studio Ghibli inspired Japanese anime background illustration of [exact scene], sunlit, hand-painted, no text, no logos, no watermarks",
  "wikimedia_query": "2-4 word clean English Wikimedia search term for this exact Japanese place or item",
  "is_limited": {str(public_category == 'konbini').lower()},
  "end_date": "{(NOW_JST + timedelta(days=75)).strftime('%Y-%m-%d') if public_category == 'konbini' else ''}",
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
    "provider": "Klook / Tiqets",
    "cta_label": "Short CTA button text",
    "search_query": "Clean English search query for Klook (e.g. Tokyo local neighborhood walking tour)"
  }},
  "x_post_text": "Warm, genuinely human English X post without URL (110–210 chars, 0–1 hashtag)",
  "x_reply_text": "Natural 1-sentence human note before the URL",
  "content": "## First Heading\\n\\nRich human-written markdown article body (600–850 words)..."
}}
"""
    return call_gemini_json(prompt, api_key)


def _stamp_sora_mascot_on_image(out_path: str, candidate: dict) -> bool:
    """写真/イラストを1280x720 (16:9) へ美しくトリミングし、右下にソラのキャラバッジを合成する"""
    try:
        from PIL import Image, ImageDraw, ImageOps

        avatar_path = os.path.join(STORE5_DIR, "assets", "sora_avatar.jpg")
        base = Image.open(out_path).convert("RGB")
        W, H = 1280, 720
        base = ImageOps.fit(base, (W, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))

        if os.path.exists(avatar_path):
            badge_d = 188
            border = 8
            av = Image.open(avatar_path).convert("RGBA")
            av = ImageOps.fit(av, (badge_d, badge_d), method=Image.Resampling.LANCZOS)

            mask = Image.new("L", (badge_d, badge_d), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, badge_d, badge_d), fill=255)

            framed_size = badge_d + border * 2
            framed = Image.new("RGBA", (framed_size, framed_size), (0, 0, 0, 0))
            fd = ImageDraw.Draw(framed)
            # Soft warm shadow + cream border
            fd.ellipse((0, 0, framed_size - 1, framed_size - 1), fill=(252, 247, 236, 255), outline=(196, 86, 58, 255), width=4)
            framed.paste(av, (border, border), mask)

            base_rgba = base.convert("RGBA")
            # Subtle dark shadow behind badge
            shadow = Image.new("RGBA", (framed_size + 12, framed_size + 12), (0, 0, 0, 0))
            ImageDraw.Draw(shadow).ellipse((6, 8, framed_size + 6, framed_size + 8), fill=(20, 28, 38, 95))
            pos_x = W - framed_size - 28
            pos_y = H - framed_size - 24
            base_rgba.alpha_composite(shadow, (pos_x - 6, pos_y - 4))
            base_rgba.alpha_composite(framed, (pos_x, pos_y))
            base = base_rgba.convert("RGB")

        base.save(out_path, "JPEG", quality=87, optimize=True)
        return True
    except Exception as e:
        print(f"ℹ️ [Store 5] Sora badge composite skipped: {e}")
        return False


def _try_generate_gemini_image(image_prompt: str, out_path: str, api_key: str) -> bool:
    """Gemini / Imagen API でソラのキャラ参照付きオリジナルアニメ調イラストを生成（成功時True）"""
    if not api_key or not image_prompt:
        return False
    import base64

    avatar_b64 = ""
    avatar_path = os.path.join(STORE5_DIR, "assets", "sora_avatar.jpg")
    if os.path.exists(avatar_path):
        try:
            with open(avatar_path, "rb") as af:
                avatar_b64 = base64.b64encode(af.read()).decode("ascii")
        except Exception:
            avatar_b64 = ""

    sora_prompt = (
        f"Warm Studio Ghibli inspired Japanese anime watercolor illustration featuring ONLY ONE single cute small blue barn swallow "
        f"bird character Sora from the reference image wearing the red scarf and small beige backpack, {image_prompt}. "
        f"Strictly one bird only, soft hand-painted cozy lighting, 16:9 composition, no text, no brand logos, no watermarks."
    )

    # 1. Try Gemini native image output models (with Sora avatar reference)
    gemini_img_models = ["gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"]
    for model in gemini_img_models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        parts = [{"text": sora_prompt}]
        if avatar_b64:
            parts.append({"inlineData": {"mimeType": "image/jpeg", "data": avatar_b64}})
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for cand in data.get("candidates", []):
                for part in cand.get("content", {}).get("parts", []):
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        raw_bytes = base64.b64decode(inline["data"])
                        with open(out_path, "wb") as f:
                            f.write(raw_bytes)
                        print(f"🎨 [Store 5] Unique Sora anime illustration generated via {model}: {os.path.basename(out_path)}")
                        return True
        except Exception as e:
            print(f"ℹ️ [Store 5] Gemini image ({model}) unavailable: {str(e)[:100]}")

    # 2. Try Imagen predict endpoint
    for im_model in ["imagen-4.0-fast-generate-001", "imagen-3.0-generate-002", "imagen-4.0-generate-001"]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{im_model}:predict?key={api_key}"
        payload = {
            "instances": [{"prompt": sora_prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": "16:9"},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            preds = data.get("predictions") or []
            if preds and preds[0].get("bytesBase64Encoded"):
                raw_bytes = base64.b64decode(preds[0]["bytesBase64Encoded"])
                with open(out_path, "wb") as f:
                    f.write(raw_bytes)
                print(f"🎨 [Store 5] Unique Sora anime illustration generated via {im_model}: {os.path.basename(out_path)}")
                return True
        except Exception as e:
            print(f"ℹ️ [Store 5] Imagen ({im_model}) unavailable: {str(e)[:100]}")

    return False


def _try_fetch_wikimedia_photo(query: str, out_path: str, used_sources: set) -> tuple[bool, str, str]:
    """Wikimedia Commons から権利クリーンな実写日本写真を1記事1枚ユニーク取得（再利用ゼロ）"""
    if not query:
        return False, "", ""
    try:
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": f"{query} filetype:bitmap",
                "gsrnamespace": 6,
                "gsrlimit": 15,
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": 1280,
                "format": "json",
            }
        )
        api_url = f"https://commons.wikimedia.org/w/api.php?{params}"
        req = urllib.request.Request(
            api_url,
            headers={"User-Agent": "SorasJapanNotebook/1.0 (https://sora.lilipat-cosme-bayarts.com)"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        pages = (data.get("query") or {}).get("pages") or {}
        bad_words = ("logo", "map", "flag", "icon", "diagram", "svg", "coat of arms", "locator", "chart", "signature", "wiki")
        for _, page in pages.items():
            title_l = (page.get("title") or "").lower()
            if any(b in title_l for b in bad_words):
                continue
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = info.get("mime", "")
            w = info.get("width", 0)
            h = info.get("height", 0)
            thumb_url = info.get("thumburl") or info.get("url") or ""
            orig_url = info.get("url") or thumb_url
            if mime not in ("image/jpeg", "image/png") or w < 700 or h < 420 or w < h:
                continue
            if orig_url in used_sources or thumb_url in used_sources:
                continue

            meta = info.get("extmetadata") or {}
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            if not any(ok in lic.lower() for ok in ("cc", "public domain", "pd")):
                continue
            artist_raw = (meta.get("Artist") or {}).get("value", "Wikimedia Commons")
            artist = re.sub(r"<[^>]+>", "", artist_raw).strip()[:60] or "Wikimedia Commons"

            dl_req = urllib.request.Request(
                thumb_url,
                headers={"User-Agent": "SorasJapanNotebook/1.0 (https://sora.lilipat-cosme-bayarts.com)"},
            )
            with urllib.request.urlopen(dl_req, timeout=25) as img_resp:
                img_bytes = img_resp.read()
            if len(img_bytes) < 15000:
                continue
            with open(out_path, "wb") as f:
                f.write(img_bytes)
            credit = f"Photo by {artist} via Wikimedia Commons ({lic})"
            print(f"📷 [Store 5] Unique Wikimedia photo saved: {os.path.basename(out_path)} ({lic})")
            return True, orig_url, credit
    except Exception as e:
        print(f"ℹ️ [Store 5] Wikimedia lookup skipped: {str(e)[:100]}")
    return False, "", ""


def _build_wikimedia_queries(candidate: dict) -> list[str]:
    """記事テーマ→地域名→カテゴリ汎用日本風景の多段階クエリで実写ヒット率をほぼ100%へ引き上げる"""
    queries = []
    wq = str(candidate.get("wikimedia_query") or "").strip()
    if wq:
        queries.append(wq)
    region = re.sub(r"\([^)]*\)", "", str(candidate.get("region") or "")).strip()
    souv = str(candidate.get("souvenir_name") or "").strip()
    if region and souv:
        queries.append(f"{region} {souv}")
    if souv:
        queries.append(f"Japan {souv}")
    if region and region.lower() != "nationwide":
        queries.append(f"{region} Japan traditional")

    cat = str(candidate.get("category") or "souvenir").lower()
    if cat == "konbini":
        queries += ["Japanese pastry cake tea", "Japanese sweet snack matcha", "Japan bakery dessert"]
    elif cat == "etiquette":
        queries += ["Japanese restaurant wooden counter", "Japanese shrine torii lantern", "Kyoto traditional street"]
    else:
        queries += ["Japanese wagashi sweet matcha", "Japanese traditional craft pottery", "Japanese tea house garden"]

    dedup = []
    for q in queries:
        if q and q not in dedup:
            dedup.append(q)
    return dedup


def _create_bespoke_notebook_card(candidate: dict, out_path: str) -> bool:
    """最終フォールバック：ただのテキストカードは廃止し、水彩日本背景＋ソラキャラが大きく登場する絵本風カバーを生成"""
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
        import hashlib

        h_int = int(hashlib.sha256(candidate["slug"].encode("utf-8")).hexdigest()[:8], 16)
        palettes = [
            ((249, 244, 234), (32, 58, 78), (201, 93, 68)),    # indigo & vermilion
            ((246, 247, 238), (44, 74, 52), (204, 125, 56)),   # matcha & persimmon
            ((250, 243, 241), (95, 52, 68), (192, 108, 122)),  # sakura & plum
            ((242, 246, 249), (32, 62, 76), (38, 138, 126)),   # coastal blue & teal
        ]
        bg_tint, primary, accent = palettes[h_int % len(palettes)]
        W, H = 1280, 720

        # 1. 背景: sora_hero.jpg の水彩風景をソフトフォーカス＋温かい和紙オーバーレイで活用
        hero_path = os.path.join(STORE5_DIR, "assets", "sora_hero.jpg")
        if os.path.exists(hero_path):
            bg_img = ImageOps.fit(Image.open(hero_path).convert("RGB"), (W, H), method=Image.Resampling.LANCZOS)
            bg_img = bg_img.filter(ImageFilter.GaussianBlur(radius=6))
            overlay = Image.new("RGBA", (W, H), (*bg_tint, 212))
            img = Image.alpha_composite(bg_img.convert("RGBA"), overlay).convert("RGB")
        else:
            img = Image.new("RGB", (W, H), bg_tint)

        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, W, 20], fill=primary)
        draw.rectangle([0, H - 20, W, H], fill=primary)
        draw.rectangle([42, 42, W - 42, H - 42], outline=primary, width=3)

        # 2. 右側に大きくソラキャラ（sora_avatar.jpg）を丸型イラストフレームで配置
        avatar_path = os.path.join(STORE5_DIR, "assets", "sora_avatar.jpg")
        if os.path.exists(avatar_path):
            av_d = 390
            border = 12
            av = ImageOps.fit(Image.open(avatar_path).convert("RGBA"), (av_d, av_d), method=Image.Resampling.LANCZOS)
            mask = Image.new("L", (av_d, av_d), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, av_d, av_d), fill=255)
            f_sz = av_d + border * 2
            framed = Image.new("RGBA", (f_sz, f_sz), (0, 0, 0, 0))
            ImageDraw.Draw(framed).ellipse((0, 0, f_sz - 1, f_sz - 1), fill=(255, 252, 245, 255), outline=(*accent, 255), width=6)
            framed.paste(av, (border, border), mask)

            img_rgba = img.convert("RGBA")
            img_rgba.alpha_composite(framed, (W - f_sz - 76, (H - f_sz) // 2))
            img = img_rgba.convert("RGB")
            draw = ImageDraw.Draw(img)

        # 3. 左側ゾーン（最大幅680px）に文字がソラと絶対に被らないよう配置
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        f_lg = f_md = f_sm = ImageFont.load_default()
        for fp in font_paths:
            if os.path.exists(fp):
                f_lg = ImageFont.truetype(fp, 48)
                f_md = ImageFont.truetype(fp, 28)
                f_sm = ImageFont.truetype(fp, 23)
                break

        region = (candidate.get("region") or "Japan").upper()[:26]
        draw.text((84, 92), f"SORA'S JAPAN NOTEBOOK  |  {region}", fill=accent, font=f_sm)

        words = (candidate.get("title") or candidate["slug"]).split()
        lines, cur = [], ""
        for w in words:
            if len(cur + " " + w) <= 22:
                cur = (cur + " " + w).strip()
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)

        y = 195
        for ln in lines[:4]:
            draw.text((84, y), ln, fill=primary, font=f_lg)
            y += 68

        sub = (candidate.get("souvenir_name") or candidate.get("category_label") or "Field Note")[:34]
        draw.text((84, H - 125), f"Field Note: {sub}  ({TODAY_STR})", fill=accent, font=f_md)

        img.save(out_path, "JPEG", quality=90, optimize=True)
        print(f"🖼️ [Store 5] Sora-illustrated notebook cover created: {os.path.basename(out_path)}")
        return True
    except Exception as e:
        print(f"⚠️ [Store 5] Sora notebook cover creation failed: {e}")
        return False


def ensure_unique_article_image(candidate: dict, existing_articles: list, api_key: str) -> tuple[str, str, str]:
    """絶対に既存記事と画像が被らず、かつ全記事にソラキャラ入りビジュアルを付ける"""
    assets_dir = os.path.join(STORE5_DIR, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    used_images = {a.get("image") for a in existing_articles if a.get("image")}
    used_sources = {a.get("image_source_url") for a in existing_articles if a.get("image_source_url")}

    slug = candidate["slug"]
    out_filename = f"art_{slug}.jpg"
    out_path = os.path.join(assets_dir, out_filename)
    web_path = f"/assets/{out_filename}"

    # 1. Primary: Gemini / Imagen Sora character anime illustration
    img_prompt = candidate.get("image_prompt") or (
        f"warm sunlit Japanese scene of {candidate.get('souvenir_name') or candidate.get('title')} "
        f"in {candidate.get('region', 'Japan')}"
    )
    if _try_generate_gemini_image(img_prompt, out_path, api_key):
        return web_path, "", ""

    # 2. Secondary: Multi-query Wikimedia Commons authentic Japan photo + Sora character badge
    for wiki_q in _build_wikimedia_queries(candidate):
        ok, src_url, credit = _try_fetch_wikimedia_photo(wiki_q, out_path, used_sources)
        if ok:
            _stamp_sora_mascot_on_image(out_path, candidate)
            return web_path, src_url, credit

    # 3. Tertiary: Guaranteed Sora-illustrated watercolor notebook cover (never plain text!)
    if _create_bespoke_notebook_card(candidate, out_path):
        return web_path, "", ""

    for img_path in AVAILABLE_IMAGES.values():
        if img_path not in used_images:
            return img_path, "", ""
    return web_path, "", ""


def sanitize_article(raw: dict, slot: str, existing_articles: list, api_key: str) -> dict:
    slug = re.sub(r"[^a-z0-9\-]", "-", str(raw.get("slug", "")).lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    if not slug:
        slug = f"japan-story-{TODAY_STR}-{int(time.time())}"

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
        x_post = f"{raw.get('title', '')}\n\n{raw.get('subtitle', '')}"
    # Ensure no raw URL leaked into main X post
    x_post = re.sub(r"https?://\S+", "", x_post).strip()

    x_reply = str(raw.get("x_reply_text") or "").strip()
    if not x_reply:
        x_reply = "I wrote down the practical notes and local backstory here if you're planning a trip:"

    threads_post = re.sub(r"https?://\S+", "", str(raw.get("threads_post_text") or "")).strip()
    threads_reply = re.sub(r"https?://\S+", "", str(raw.get("threads_reply_text") or "")).strip()

    raw_cat = str(raw.get("category") or "souvenir").strip()
    sub_theme = str(raw.get("sub_theme") or "").strip()
    if raw_cat == "etiquette_unwritten":
        raw_cat = "etiquette"
        sub_theme = "unwritten_rules"

    base_candidate = {
        "id": raw.get("id") or slug,
        "slug": slug,
        "title": str(raw.get("title", "")).strip(),
        "subtitle": str(raw.get("subtitle") or raw.get("summary", "")).strip(),
        "summary": str(raw.get("summary", "")).strip(),
        "date": TODAY_STR,
        "verified_date": TODAY_STR,
        "slot": slot,
        "category": raw_cat,
        "category_label": raw.get("category_label") or ("Etiquette & Insider" if raw_cat == "etiquette" else "1 Spot, 1 Souvenir"),
        "region": str(raw.get("region", "Japan")).strip(),
        "souvenir_name": str(raw.get("souvenir_name", "")).strip(),
        "japanese_label": str(raw.get("japanese_label", "")).strip(),
        "reading_time": int(raw.get("reading_time") or 5),
        "image_prompt": str(raw.get("image_prompt", "")).strip(),
        "wikimedia_query": str(raw.get("wikimedia_query", "")).strip(),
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
        "threads_post_text": threads_post,
        "threads_reply_text": threads_reply,
        "content": str(raw.get("content", "")).strip(),
    }
    if sub_theme:
        base_candidate["sub_theme"] = sub_theme

    # Only generate unique image AFTER duplicate checks pass (handled in main); keep placeholder if pre-check
    if raw.get("_preserve_image") and raw.get("image"):
        base_candidate["image"] = raw["image"]
    else:
        base_candidate["image"] = ""
    return base_candidate


def _topic_tokens(text: str) -> set:
    stop = {
        "japan", "japanese", "guide", "story", "souvenir", "insider", "travel", "why", "how",
        "the", "and", "for", "with", "from", "what", "you", "your", "that", "this", "into",
        "about", "rules", "etiquette", "seasonal", "winter", "spring", "summer", "autumn",
        "konbini", "snacks", "snack", "local", "traditional", "best", "know", "before",
    }
    words = re.findall(r"[a-z]{3,}", (text or "").lower())
    return {w for w in words if w not in stop}


def is_duplicate_article(candidate: dict, existing: list) -> bool:
    c_slug = candidate["slug"].lower()
    c_title = candidate["title"].lower()
    c_souvenir = candidate.get("souvenir_name", "").lower()
    c_tokens = _topic_tokens(f"{c_slug} {c_title} {c_souvenir}")

    for a in existing:
        if a.get("slug", "").lower() == c_slug:
            return True
        if a.get("title", "").lower() == c_title:
            return True
        ex_souv = a.get("souvenir_name", "").lower()
        if c_souvenir and ex_souv and (c_souvenir == ex_souv or c_souvenir in ex_souv or ex_souv in c_souvenir):
            return True
        ex_tokens = _topic_tokens(f"{a.get('slug', '')} {a.get('title', '')} {ex_souv}")
        if len(c_tokens) >= 3 and len(ex_tokens) >= 3:
            overlap = len(c_tokens & ex_tokens) / min(len(c_tokens), len(ex_tokens))
            if overlap >= 0.55:
                print(f"⚠️ [Store 5] Topic overlap ({overlap:.0%}) with existing '{a.get('slug')}' -> blocked!")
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
            elapsed_peaks = ["slot_us_evening"]
            if (NOW_JST.hour == 21 and NOW_JST.minute >= 30) or NOW_JST.hour >= 22:
                elapsed_peaks.append("slot_eu_us_overlap")
            missing_peaks = [s for s in elapsed_peaks if s not in today_slots]
            if not missing_peaks:
                if slot in today_slots or is_catchup:
                    print(f"ℹ️ [Store 5] No missing peak slot to generate for {TODAY_STR}. Skipping.")
                    return
            else:
                slot = missing_peaks[0]
                print(f"🔄 [Store 5] Assigning missing peak slot: {slot}")

    target_category = choose_next_category(articles, NOW_JST)
    print(f"🎯 Target editorial category: {target_category}")

    added_article = None

    # 1. Primary path: Gemini API generation (up to 2 attempts to strictly guarantee zero topic duplication)
    if GEMINI_API_KEY:
        for attempt in range(2):
            raw = generate_article_with_gemini(articles, target_category, GEMINI_API_KEY)
            if raw:
                if target_category == "etiquette_unwritten":
                    raw["category"] = "etiquette"
                    raw["sub_theme"] = "unwritten_rules"
                cand = sanitize_article(raw, slot, articles, GEMINI_API_KEY)
                if not is_duplicate_article(cand, articles) and len(cand["content"]) >= 400:
                    img_path, src_url, credit = ensure_unique_article_image(cand, articles, GEMINI_API_KEY)
                    cand["image"] = img_path
                    if src_url:
                        cand["image_source_url"] = src_url
                    if credit:
                        cand["image_credit"] = credit
                    cand.pop("image_prompt", None)
                    cand.pop("wikimedia_query", None)
                    added_article = cand
                    break
                else:
                    print(f"⚠️ [Store 5] Attempt {attempt + 1} rejected (duplicate or too short): {cand.get('slug')}")
    else:
        print("ℹ️ [Store 5] GEMINI_API_KEY not set; checking curated backup pool...")

    # 2. Fallback path: Curated backup pool (only if truly unique AND gets a unique image!)
    if not added_article:
        ordered_pool = list(CURATED_BACKUP_POOL)
        if target_category == "etiquette_unwritten":
            ordered_pool.sort(key=lambda x: 0 if x.get("sub_theme") == "unwritten_rules" else 1)
        for item in ordered_pool:
            cand = sanitize_article(item, slot, articles, GEMINI_API_KEY)
            if not is_duplicate_article(cand, articles):
                img_path, src_url, credit = ensure_unique_article_image(cand, articles, GEMINI_API_KEY)
                cand["image"] = img_path
                if src_url:
                    cand["image_source_url"] = src_url
                if credit:
                    cand["image_credit"] = credit
                cand.pop("image_prompt", None)
                cand.pop("wikimedia_query", None)
                added_article = cand
                print(f"📦 [Store 5] Using curated backup article with unique image: {cand['title']}")
                break

    if added_article:
        articles.insert(0, added_article)
        save_articles(articles)
        print(f"✅ Added Store 5 article [{added_article['category']}]: {added_article['title']} (slug={added_article['slug']}, image={added_article['image']})")
        print(f"📣 Ready for local X post: {added_article['x_post_text'][:90]}...")
    else:
        print("ℹ️ No new Store 5 article added in this run (strict anti-duplication guard active).")


if __name__ == "__main__":
    main()
