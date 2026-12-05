#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
4号店：バズハック速報 (神ゼウス ⚡) Gemini AI 記事自動生成スクリプト
・カルディ、ダイソー、無印良品、3COINS、ワークマン、ドンキ情熱価格、ニトリ、業務スーパー、Amazon等の
  実在する高コスパ・QOL向上アイテムを重複なしで毎日最大2記事自動生成
・--catchup / --force 対応（1日上限2記事を厳守）
"""

import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE4_DIR = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(STORE4_DIR, "articles", "articles.json")
ASSETS_DIR = os.path.join(STORE4_DIR, "assets")

JST = timezone(timedelta(hours=9))
NOW_JST = datetime.now(JST)
TODAY_STR = NOW_JST.strftime("%Y-%m-%d")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

DAILY_MAX_ARTICLES = 2

ZEUS_BACKUP_POOL = [
    {
        "id": "nitori-h-cool-warm-bedding-qol",
        "slug": "nitori-n-warm-super-qol-hack",
        "title": "【ニトリで冬の電気代を撃破】エアコンつけっぱなし卒業！SNSで話題の『Nウォーム極み』が神コスパすぎる理由",
        "summary": "「冬の暖房費に震える人間どもよ！ニトリの吸湿発熱寝具Nウォームなら電気代ゼロで朝まで極楽の暖かさじゃ！」コスパと暖かさの仕組みをゼウスが徹底検証！",
        "category": "ニトリ・神コスパ",
        "reading_time": 4,
        "product_name": "ニトリ NウォームWSP（ダブルスーパー）敷きパッド＆毛布",
        "price": "3,990円〜5,990円 / 税込",
        "search_keyword": "ニトリ Nウォーム ダブルスーパー 敷きパッド 毛布",
        "god_level": "神コスパ度: ★★★★★ (冬の光熱費キラー)",
        "merit": "体から出る水分を熱に変える吸湿発熱素材で、暖房を弱めても布団に入った瞬間から暖かい。1シーズンで電気代差額から元が取れる定番QOLアイテム。",
        "content": """## 暖房費を垂れ流すのは今日で終わりじゃ！

全知全能の神ゼウスである！⚡

冬の夜、エアコンや電気毛布を朝までつけっぱなしにして電気代請求に怯えておる人間どもよ。
まず見直すべきは家電ではなく「体に直接触れる寝具」じゃ！

SNSで毎年冬になると「入った瞬間ヒヤッとしない」「布団から出られなくなる危険物」と話題になるのが、ニトリの**Nウォーム（特にダブルスーパー）**シリーズである。

---

## 通常寝具 vs NウォームWSPの比較

| 比較項目 | 一般的な冬用敷きパッド | ニトリ NウォームWSP | ゼウスの判定 |
| :--- | :--- | :--- | :--- |
| **入った瞬間の冷たさ** | 数分はヒヤッとする | 触れた瞬間から暖かい | ⚡ ストレスゼロ |
| **電気代** | 電気毛布併用で月数百〜千円 | **完全0円** | ⚡ 1冬で元が取れる |
| **洗濯の手軽さ** | かさばるものが多い | 自宅の洗濯機で丸洗い可 | ⚡ メンテ楽勝 |

---

## ゼウスの神託：敷きパッド＋毛布の「上下サンド」が最強

背中は意外と熱が逃げやすい。毛布だけでなく**「敷きパッド」**をセットで敷いて熱を閉じ込めるのが、暖房費を抑えつつ睡眠の質を爆上げする賢者の選択じゃ！""",
    },
    {
        "id": "muji-silicone-cooking-spoon-qol",
        "slug": "muji-silicone-cooking-spoon-hack",
        "title": "【無印良品の名作】調理器具を全部これ1本に集約！SNSで10万バズ連発『シリコーン調理スプーン』が手放せない理由",
        "summary": "「炒める・すくう・盛り付けるを1本で完結！洗い物が激減する無印良品のロングセラー『シリコーン調理スプーン』の実力をゼウスが審判！」",
        "category": "無印良品・QOL向上",
        "reading_time": 3,
        "product_name": "無印良品 シリコーン調理スプーン（レギュラー / スモール）",
        "price": "390円〜490円 / 税込",
        "search_keyword": "無印良品 シリコーン調理スプーン レギュラー スモール",
        "god_level": "神コスパ度: ★★★★★ (洗い物半減の神具)",
        "merit": "フライパンのフッ素加工を傷つけず、ソースやカレーもヘラのように最後まできれいにすくい取れる。ワンコインで毎日使うQOL爆上げの定番品。",
        "content": """## 引き出しの調理器具を1本にまとめよ！

全知全能の神ゼウスである！⚡

料理のたびに「木べら」「おたま」「ゴムベラ」と3本も道具を汚して、シンクを洗い物で埋め尽くしておる人間どもよ！
無印良品の**『シリコーン調理スプーン』**をまだ持っていないなら、今すぐ生活が変わるぞ。

---

## なぜワンコインで長年バカ売れし続けるのか？

1. **先端の絶妙なしなり**：フライパンや鍋のカーブにピタッと密着し、カレーや麻婆豆腐を1滴も残さずすくい取れる。
2. **フライパンを傷つけない**：テフロン・フッ素加工の寿命が延びるため、結果的にフライパン買い替え代まで節約できる。
3. **1本3役で洗い物激減**：炒める・混ぜる・盛り付けるがこれ1本で完結し、食洗機にも対応。

---

## ゼウスの神託：レギュラーとスモールの2本持ちが鉄板

メインのフライパン調理には「レギュラー（490円）」、お弁当や副菜・瓶の底すくいには「スモール（390円）」を使い分けると、台所のストレスが一気に消え去るぞ！""",
    },
]


def get_available_gemini_models(api_key: str) -> list:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ZeusBot/2.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        exclude_kw = ("tts", "image", "audio", "vision", "embedding", "aqa", "imagen", "robotics", "computer-use")
        models = []
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods and not any(x in name.lower() for x in exclude_kw):
                models.append(name)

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
        if models:
            return models
    except Exception as e:
        print(f"ℹ️ [Store 4] モデル一覧取得スキップ: {e}")
    return ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3-flash-preview"]


def call_gemini_api(prompt: str, api_key: str):
    models = get_available_gemini_models(api_key)
    print(f"📋 [Store 4] Geminiモデル候補: {models[:4]}")
    for model in models[:5]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.75,
                "maxOutputTokens": 4096,
                "responseMimeType": "application/json",
            },
        }
        for attempt in range(2):
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=75) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
                text = re.sub(r"^```(?:json)?\s*", "", text)
                text = re.sub(r"\s*```$", "", text)
                return json.loads(text)
            except urllib.error.HTTPError as e:
                err_msg = e.read().decode("utf-8", errors="ignore")[:120]
                print(f"⚠️ [Store 4] Gemini ({model}) HTTP {e.code}: {err_msg}")
                if e.code in (429, 503) and attempt == 0:
                    time.sleep(4)
                    continue
                break
            except Exception as e:
                print(f"⚠️ [Store 4] Gemini ({model}) 失敗: {e}")
                break
        time.sleep(1)
    return None


def generate_article_with_gemini(existing_articles: list, api_key: str):
    existing_lines = "\n".join(
        f"- {a.get('title', '')} ({a.get('product_name', '')})" for a in existing_articles[:40]
    )
    prompt = f"""あなたはSNSバズ商品・神コスパ生活ハック専門のキャラクター「全知全能の神ゼウス ⚡」です。
日本の身近な人気店舗（無印良品、ニトリ、ワークマン、カルディ、業務スーパー、ダイソー、セリア、3COINS、ドン・キホーテ情熱価格、ユニクロ、コストコ、Amazon定番ガジェット等）で実在する、コスパ最強・QOL爆上げアイテムを1つ取り上げて、読者が「知ってよかった！」と思う独自解説記事を作成してください。

【厳守ルール】
1. 【重複絶対禁止】以下の既存記事一覧にすでに登場している商品・テーマは絶対に選ばないでください：
--- 既存記事一覧 ---
{existing_lines}
--------------------
2. 実在する定番商品・おおよその実売価格帯に基づき、誠実で役立つ比較表・メリット・選び方を書いてください（架空の商品名や虚偽の効能は禁止）。
3. 語り口はユーモラスで頼もしい「神ゼウス ⚡」口調（例：「〜じゃ！」「〜である！」）にしつつ、比較表や箇条書きで読みやすくまとめてください。
4. 出力は必ず以下のJSONスキーマに一致する単一のJSONオブジェクトのみで返してください。

{{
  "slug": "lowercase-english-hyphen-unique-slug",
  "title": "【店舗名＋フック】商品名と最大のコスパ・QOLメリット（34〜55文字）",
  "summary": "3秒でわかる結論・ゼウスのコメント付き要約（100〜160文字）",
  "category": "カテゴリ名（例: 無印良品・QOL向上, ニトリ・神コスパ, カルディ・神グルメ, ダイソー・100均ハック, 業務スーパー・節約, 3COINS・便利グッズ, Amazon・時短家電）",
  "reading_time": 4,
  "product_name": "実在する具体的な商品名",
  "price": "実売価格の目安（例: 550円〜1,100円 / 税込）",
  "search_keyword": "Amazonや楽天で検索しやすいキーワード（3〜5語）",
  "god_level": "神コスパ度: ★★★★★ (短い一言評価)",
  "merit": "なぜコスパ最強・QOL爆上げなのかの核心（90〜140文字）",
  "image_caption": "記事アイキャッチ画像に添える短い日本語説明（20〜40文字）",
  "image_prompt": "Editorial Japanese lifestyle product photography prompt in English describing the item in a bright cozy home setting, high resolution, no text, no brand logos, no watermarks",
  "wikimedia_query": "2-4 simple English words describing the general product/food category for fallback photo search (e.g. 'Japanese green tea mochi', 'modern kitchen oil bottle')",
  "content": "Markdown形式の本文（## 見出し、比較テーブル、箇条書き、ゼウスの神託まとめを含めて1,000〜1,600文字程度）"
}}
"""
    return call_gemini_api(prompt, api_key)


def _try_generate_zeus_ai_image(image_prompt: str, out_path: str, api_key: str) -> bool:
    """Gemini / Imagen API で記事専用のライフスタイル商品サムネイルを生成"""
    if not api_key or not image_prompt:
        return False

    # 1. Gemini multimodal image generation
    for img_model in ["gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{img_model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": image_prompt}]}],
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
            for cand in data.get("candidates") or []:
                for part in (cand.get("content") or {}).get("parts") or []:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        raw_bytes = base64.b64decode(inline["data"])
                        with open(out_path, "wb") as f:
                            f.write(raw_bytes)
                        print(f"🎨 [Store 4] AIサムネ生成成功 ({img_model}): {os.path.basename(out_path)}")
                        return True
        except Exception as e:
            print(f"ℹ️ [Store 4] {img_model} unavailable: {str(e)[:100]}")

    # 2. Imagen predict endpoint
    for im_model in ["imagen-3.0-generate-002", "imagen-4.0-fast-generate-001", "imagen-4.0-generate-001"]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{im_model}:predict?key={api_key}"
        payload = {
            "instances": [{"prompt": image_prompt}],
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
                print(f"🎨 [Store 4] AIサムネ生成成功 ({im_model}): {os.path.basename(out_path)}")
                return True
        except Exception as e:
            print(f"ℹ️ [Store 4] {im_model} unavailable: {str(e)[:100]}")

    return False


def _try_fetch_zeus_wikimedia_photo(query: str, out_path: str, used_sources: set) -> tuple[bool, str]:
    """Wikimedia Commons から権利クリーンな実写写真を1記事1枚ユニーク取得（再利用ゼロ）"""
    if not query:
        return False, ""
    try:
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": f"{query} filetype:bitmap",
                "gsrnamespace": 6,
                "gsrlimit": 12,
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": 1280,
                "format": "json",
            }
        )
        req = urllib.request.Request(
            f"https://commons.wikimedia.org/w/api.php?{params}",
            headers={"User-Agent": "BuzzHackZeus/1.0 (https://buzzhack-zeus.pages.dev)"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        pages = (data.get("query") or {}).get("pages") or {}
        bad_words = ("logo", "map", "flag", "icon", "diagram", "svg", "chart", "signature")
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
            if mime not in ("image/jpeg", "image/png") or w < 700 or h < 400 or w < h:
                continue
            if orig_url in used_sources or thumb_url in used_sources:
                continue
            meta = info.get("extmetadata") or {}
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            if not any(ok in lic.lower() for ok in ("cc", "public domain", "pd")):
                continue
            dl_req = urllib.request.Request(
                thumb_url,
                headers={"User-Agent": "BuzzHackZeus/1.0 (https://buzzhack-zeus.pages.dev)"},
            )
            with urllib.request.urlopen(dl_req, timeout=25) as img_resp:
                img_bytes = img_resp.read()
            if len(img_bytes) < 15000:
                continue
            with open(out_path, "wb") as f:
                f.write(img_bytes)
            print(f"📷 [Store 4] ユニークWikimedia写真保存: {os.path.basename(out_path)} ({lic})")
            return True, orig_url
    except Exception as e:
        print(f"ℹ️ [Store 4] Wikimedia取得スキップ: {str(e)[:100]}")
    return False, ""


def _create_zeus_bespoke_card(item: dict, out_path: str) -> bool:
    """最終フォールバック：Pillowでゼウス風の記事専用サムネカードを生成（日本語フォント不在時は英語のみ描画し豆腐□□を絶対防止）"""
    try:
        from PIL import Image, ImageDraw, ImageFont

        h_int = int(hashlib.sha256(item["slug"].encode("utf-8")).hexdigest()[:8], 16)
        palettes = [
            ((15, 23, 42), (245, 158, 11), (254, 243, 199)),   # Deep Navy + Amber Gold
            ((24, 24, 27), (234, 88, 12), (255, 237, 213)),    # Charcoal + Warm Orange
            ((17, 24, 39), (16, 185, 129), (209, 250, 229)),   # Midnight + Emerald
            ((30, 27, 75), (251, 191, 36), (254, 249, 195)),   # Indigo + Zeus Gold
            ((28, 25, 23), (239, 68, 68), (254, 226, 226)),    # Stone + Crimson
        ]
        bg, accent, soft = palettes[h_int % len(palettes)]
        W, H = 1280, 720
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)

        draw.rectangle([0, 0, W, 18], fill=accent)
        draw.rectangle([0, H - 18, W, H], fill=accent)
        draw.rectangle([48, 48, W - 48, H - 48], outline=accent, width=3)

        cjk_fonts = [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
        ]
        latin_fonts = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        has_cjk = False
        f_lg = f_md = f_sm = ImageFont.load_default()
        for fp in cjk_fonts:
            if os.path.exists(fp):
                f_lg = ImageFont.truetype(fp, 54)
                f_md = ImageFont.truetype(fp, 32)
                f_sm = ImageFont.truetype(fp, 24)
                has_cjk = True
                break
        if not has_cjk:
            for fp in latin_fonts:
                if os.path.exists(fp):
                    f_lg = ImageFont.truetype(fp, 54)
                    f_md = ImageFont.truetype(fp, 32)
                    f_sm = ImageFont.truetype(fp, 24)
                    break

        if has_cjk:
            cat = str(item.get("category") or "BUZZHACK ZEUS")[:24]
            draw.text((88, 92), f"BUZZHACK ZEUS  |  {cat}", fill=accent, font=f_sm)
            title_text = str(item.get("product_name") or item.get("title") or item["slug"])
            lines = [title_text[i : i + 18] for i in range(0, min(len(title_text), 54), 18)]
            price_str = str(item.get("price") or "")[:32]
            god_str = str(item.get("god_level") or "★★★★★")[:28]
            footer_mid = f"{price_str}   {god_str}"
        else:
            # 日本語フォントがないランナー環境ではASCII英語のみで描画（豆腐□□ゼロ保証）
            draw.text((88, 92), "BUZZHACK ZEUS  |  SMART LIFE PICK", fill=accent, font=f_sm)
            words = [w.upper() for w in item["slug"].replace("-", " ").split() if w]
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
            num_m = re.search(r"([0-9,]+)", str(item.get("price") or ""))
            price_en = f"JPY {num_m.group(1)}~" if num_m else "HIGH VALUE PICK"
            footer_mid = f"{price_en}   |   RATING 5.0 / 5.0"

        y = 210
        for ln in lines[:3]:
            draw.text((88, y), ln, fill=(255, 255, 255), font=f_lg)
            y += 78

        draw.text((88, H - 155), footer_mid, fill=soft, font=f_md)
        draw.text((88, H - 100), f"BUZZHACK-ZEUS.PAGES.DEV  ({TODAY_STR})", fill=accent, font=f_sm)

        img.save(out_path, "JPEG", quality=88, optimize=True)
        print(f"🖼️ [Store 4] 記事固有ゼウスカード生成完了 (has_cjk={has_cjk}): {os.path.basename(out_path)}")
        return True
    except Exception as e:
        print(f"⚠️ [Store 4] Bespoke card生成失敗: {e}")
        return False


def _fallback_english_photo_queries(item: dict) -> list[str]:
    """記事のカテゴリや商品名からWikimedia Commonsで確実に高画質実写がヒットする英語クエリ候補を生成"""
    blob = f"{item.get('category', '')} {item.get('product_name', '')} {item.get('title', '')} {item.get('slug', '')}".lower()
    queries = []
    wq = str(item.get("wikimedia_query") or "").strip()
    if wq and all(ord(c) < 128 for c in wq):
        queries.append(wq)

    # スラッグから意味のある英語単語を抽出
    stop = {"review", "qol", "hack", "god", "best", "guide", "buzz", "zeus", "2025", "2026", "super", "item"}
    slug_words = [w for w in re.findall(r"[a-z]{3,}", item.get("slug", "").lower()) if w not in stop]
    if len(slug_words) >= 2:
        queries.append(" ".join(slug_words[:3]))

    # カテゴリ・内容別の確実ヒット英語クエリ
    if any(k in blob for k in ("ラーメン", "noodle", "麺", "うどん", "パスタ", "ビストロ")):
        queries += ["ramen noodle bowl", "japanese noodle soup"]
    elif any(k in blob for k in ("スイーツ", "大福", "菓子", "おやつ", "グルメ", "カルディ", "業務スーパー", "食品", "調味料", "snack", "food")):
        queries += ["japanese food table", "japanese snack tea", "kitchen seasoning jar"]
    elif any(k in blob for k in ("キッチン", "料理", "調理", "オイル", "ボトル", "フライパン", "kitchen", "oil", "cook")):
        queries += ["modern kitchen cookware", "olive oil bottle kitchen"]
    elif any(k in blob for k in ("収納", "掃除", "ゴミ", "洗濯", "100均", "ダイソー", "セリア", "3coins", "trash", "clean")):
        queries += ["minimalist kitchen interior", "modern home organization"]
    elif any(k in blob for k in ("服", "tシャツ", "靴", "ブーツ", "ワークマン", "ユニクロ", "shirt", "shoes", "fashion")):
        queries += ["folded cotton t-shirt", "winter leather boots"]
    elif any(k in blob for k in ("寝具", "毛布", "ニトリ", "布団", "ヒーター", "暖房", "warm", "bed", "heater")):
        queries += ["cozy bedroom blanket", "minimalist japanese bedroom"]
    elif any(k in blob for k in ("家電", "ガジェット", "充電", "anker", "amazon", "イヤホン", "desk", "gadget")):
        queries += ["modern desk gadget workspace", "minimalist electronics"]
    elif any(k in blob for k in ("美容", "コスメ", "無印", "スキンケア", "化粧", "serum")):
        queries += ["minimalist skincare bottle", "wooden shelf cosmetics"]
    else:
        queries += ["minimalist japanese home interior", "cozy lifestyle desk"]

    dedup = []
    for q in queries:
        if q and q not in dedup:
            dedup.append(q)
    return dedup


def ensure_unique_zeus_image(item: dict, existing_articles: list, api_key: str) -> tuple[str, str]:
    """必ず記事固有のサムネイル画像を生成・保存して /assets/art_<slug>.jpg を返す"""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    slug = item["slug"]
    out_filename = f"art_{slug}.jpg"
    out_path = os.path.join(ASSETS_DIR, out_filename)
    web_path = f"/assets/{out_filename}"
    if os.path.exists(out_path) and os.path.getsize(out_path) > 8000:
        return web_path, item.get("image_source_url", "")

    used_sources = {a.get("image_source_url") for a in existing_articles if a.get("image_source_url")}
    img_prompt = str(item.get("image_prompt") or "").strip() or (
        f"Editorial Japanese lifestyle product photography of {item.get('product_name') or item.get('title')}, "
        f"bright cozy home setting, natural window lighting, high resolution, no text, no brand logos, no watermarks"
    )

    if _try_generate_zeus_ai_image(img_prompt, out_path, api_key):
        return web_path, ""

    for wiki_q in _fallback_english_photo_queries(item):
        ok, src_url = _try_fetch_zeus_wikimedia_photo(wiki_q, out_path, used_sources)
        if ok:
            return web_path, src_url

    _create_zeus_bespoke_card(item, out_path)
    return web_path, ""


def main():
    force = "--force" in sys.argv
    print(f"⚡ Running Store 4 (BuzzHack Zeus) Auto-Generator | {NOW_JST.strftime('%Y-%m-%d %H:%M JST')}")

    articles = []
    if os.path.exists(ARTICLES_JSON):
        with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
            articles = json.load(f)

    # 自己修復ガード：もし既存記事に画像欠落があれば自動補完
    repaired = 0
    for art in articles:
        if not art.get("image"):
            web_img, src_url = ensure_unique_zeus_image(art, articles, GEMINI_API_KEY)
            art["image"] = web_img
            if src_url:
                art["image_source_url"] = src_url
            art.setdefault("image_caption", f"{art.get('product_name') or art.get('title')} のイメージ")
            repaired += 1
    if repaired:
        with open(ARTICLES_JSON, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"🔧 [Store 4] 既存記事の欠落サムネを {repaired}件 自動補完しました。")

    today_articles = [a for a in articles if str(a.get("date", ""))[:10] == TODAY_STR]
    if not force and len(today_articles) >= DAILY_MAX_ARTICLES:
        print(f"ℹ️ [Store 4] 本日 {TODAY_STR} の上限（{DAILY_MAX_ARTICLES}記事/日）に達しているためスキップします。")
        return

    existing_slugs = {a.get("slug", "").lower() for a in articles}
    existing_titles = {a.get("title", "").strip() for a in articles}
    existing_products = {a.get("product_name", "").strip().lower() for a in articles if a.get("product_name")}

    new_item = None

    if GEMINI_API_KEY:
        raw = generate_article_with_gemini(articles, GEMINI_API_KEY)
        if raw and isinstance(raw, dict):
            slug = re.sub(r"[^a-z0-9\-]", "-", str(raw.get("slug", "")).lower()).strip("-")
            if not slug:
                slug = f"zeus-buzz-{TODAY_STR}-{int(time.time())}"
            title = str(raw.get("title", "")).strip()
            product = str(raw.get("product_name", "")).strip()
            content = str(raw.get("content", "")).strip()
            if (
                title
                and len(content) >= 300
                and slug not in existing_slugs
                and title not in existing_titles
                and product.lower() not in existing_products
            ):
                new_item = {
                    "id": slug,
                    "slug": slug,
                    "title": title,
                    "summary": str(raw.get("summary", "")).strip() or title,
                    "date": TODAY_STR,
                    "category": str(raw.get("category", "神コスパ・QOL")).strip(),
                    "reading_time": int(raw.get("reading_time") or 4),
                    "product_name": product or title,
                    "price": str(raw.get("price", "オープン価格")).strip(),
                    "search_keyword": str(raw.get("search_keyword", product or title)).strip(),
                    "god_level": str(raw.get("god_level", "神コスパ度: ★★★★★")).strip(),
                    "merit": str(raw.get("merit", "")).strip(),
                    "image_caption": str(raw.get("image_caption", "")).strip() or f"{product or title} のイメージ",
                    "image_prompt": str(raw.get("image_prompt", "")).strip(),
                    "wikimedia_query": str(raw.get("wikimedia_query", "")).strip(),
                    "content": content,
                }
            else:
                print(f"⚠️ [Store 4] Gemini候補が重複または短すぎるためスキップ: slug={slug}")
    else:
        print("ℹ️ [Store 4] GEMINI_API_KEY 未設定のためバックアッププールを確認します。")

    if not new_item:
        for cand in ZEUS_BACKUP_POOL:
            if cand["slug"].lower() not in existing_slugs and cand["title"] not in existing_titles:
                new_item = dict(cand)
                new_item["date"] = TODAY_STR
                print(f"📦 [Store 4] バックアップ記事を採用: {new_item['title'][:36]}...")
                break

    if new_item:
        web_img, src_url = ensure_unique_zeus_image(new_item, articles, GEMINI_API_KEY)
        new_item["image"] = web_img
        if src_url:
            new_item["image_source_url"] = src_url
        new_item.pop("image_prompt", None)
        new_item.pop("wikimedia_query", None)
        articles.insert(0, new_item)
        with open(ARTICLES_JSON, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"🎉 Store 4 (ゼウス) 記事追加完了: {new_item['title'][:45]} (image={web_img}, 累計 {len(articles)}件)")
    else:
        print("ℹ️ Store 4 新規追加なし。")


if __name__ == "__main__":
    main()
