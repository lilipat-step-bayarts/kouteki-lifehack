#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
4号店：バズハック速報 (神ゼウス ⚡) Gemini AI 記事自動生成スクリプト
・カルディ、ダイソー、無印良品、3COINS、ワークマン、ドンキ情熱価格、ニトリ、業務スーパー、Amazon等の
  実在する高コスパ・QOL向上アイテムを重複なしで毎日最大2記事自動生成
・--catchup / --force 対応（1日上限2記事を厳守）
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE4_DIR = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(STORE4_DIR, "articles", "articles.json")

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
  "content": "Markdown形式の本文（## 見出し、比較テーブル、箇条書き、ゼウスの神託まとめを含めて1,000〜1,600文字程度）"
}}
"""
    return call_gemini_api(prompt, api_key)


def main():
    force = "--force" in sys.argv
    print(f"⚡ Running Store 4 (BuzzHack Zeus) Auto-Generator | {NOW_JST.strftime('%Y-%m-%d %H:%M JST')}")

    articles = []
    if os.path.exists(ARTICLES_JSON):
        with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
            articles = json.load(f)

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
        articles.insert(0, new_item)
        with open(ARTICLES_JSON, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"🎉 Store 4 (ゼウス) 記事追加完了: {new_item['title'][:45]} (累計 {len(articles)}件)")
    else:
        print("ℹ️ Store 4 新規追加なし。")


if __name__ == "__main__":
    main()
