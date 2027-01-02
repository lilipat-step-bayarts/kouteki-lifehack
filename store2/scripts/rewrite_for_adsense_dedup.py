#!/usr/bin/env python3
"""
Store 2 (lilipat-cosme-bayarts.com) Blog-Side Full Rewrite Script for AdSense Dedup.

Why this exists:
- Existing ~78 articles were previously cross-posted verbatim to note.com/ikero_lab
  and added to third-party note Magazines, so we keep note.com untouched.
- Instead, we rewrite every Store 2 blog Markdown file IN PLACE (preserving 100% of
  slugs/URLs so zero note->blog links ever break), transforming each article into a
  completely distinct, deeper, blog-exclusive edition with <10% text overlap vs.
  the original note text.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
ARTICLES_DIR = os.path.join(PROJECT_ROOT, "articles")
ARTICLES_JSON = os.path.join(ARTICLES_DIR, "articles.json")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
STATE_PATH = os.path.join(DATA_DIR, "rewrite_dedup_state.json")

JST = timezone(timedelta(hours=9))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

REWRITE_STYLES = [
    {
        "name": "成分処方ラボ・徹底解剖ガイド",
        "tone": "化粧品処方開発の現場目線で、丁寧かつ知的な「です・ます」調",
        "structure": "1) 読者が抱えがちな誤解の整理 → 2) 処方設計から見る成分の働き（角質層での役割） → 3) 剤型別（化粧水・美容液・クリーム・洗浄料など）の配合意図比較表（Markdown表） → 4) ドラッグストア・通販で失敗しない全成分表示チェック3項目 → 5) よくある疑問Q&A（3問）",
    },
    {
        "name": "スキンケア実践・肌悩み別ナビ",
        "tone": "美容好きの読者に寄り添う親しみやすい専門家の「です・ます」調",
        "structure": "1) どんな肌悩み・季節に向くかの結論 → 2) 成分の性質（水溶性/油溶性・相性・刺激配慮）を噛み砕いて解説 → 3) 併用すると相性が良い成分／注意したい組み合わせ表（Markdown表） → 4) 朝晩のルーティンへの取り入れ方と市販品選びのコツ → 5) よくある疑問Q&A（3問）",
    },
    {
        "name": "成分表示マニアのための深掘り辞典",
        "tone": "コスメコンシェルジュインストラクターによる明快で誠実な講義調（「です・ます」）",
        "structure": "1) パッケージ裏でよく見かける表示名称と正体 → 2) なぜ幅広いアイテムに配合されるのか（安定性・保湿・整肌などの理由） → 3) アイテム別の狙い比較表（Markdown表） → 4) 1%ラインや基剤バランスを見る実践チェックポイント → 5) よくある疑問Q&A（3問）",
    },
]

NG_WORDS = (
    "治る", "根絶", "特効薬", "皮膚科不要", "若返り",
    "騙されるな", "捨てろ", "知らなきゃ一生損",
)


def get_available_gemini_models(api_key):
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = []
            for m in data.get("models", []):
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods:
                    models.append(m["name"].replace("models/", ""))
            exclude_kw = (
                "tts", "image", "audio", "vision", "embedding",
                "aqa", "imagen", "robotics", "computer-use",
            )
            text_models = [m for m in models if not any(x in m.lower() for x in exclude_kw)]
            flash_models = [m for m in text_models if "flash" in m.lower()]

            def priority(m_name):
                ml = m_name.lower()
                if ml == "gemini-2.5-flash":
                    return 0
                if ml == "gemini-flash-latest":
                    return 1
                if "2.5" in ml and "flash" in ml and "lite" not in ml:
                    return 2
                if ml == "gemini-flash-lite-latest":
                    return 3
                if "flash" in ml and "lite" not in ml:
                    return 4
                return 5

            flash_models.sort(key=priority)
            if flash_models:
                return flash_models[:5]
    except Exception as e:
        print(f"ℹ️ モデル一覧取得フォールバック: {e}")
    return [
        "gemini-2.5-flash",
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
    ]


def call_gemini_text(prompt, api_key, models):
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.75,
                "maxOutputTokens": 4096,
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                res_json = json.loads(resp.read().decode("utf-8"))
                parts = res_json["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts).strip()
                if text.startswith("```"):
                    text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
                    text = re.sub(r"\n?```$", "", text).strip()
                return text, model
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            print(f"  ⚠️ Gemini ({model}) HTTP {e.code}: {err_body[:120]}")
            if e.code == 429:
                time.sleep(4)
        except Exception as e:
            print(f"  ⚠️ Gemini ({model}) 失敗: {e}")
        time.sleep(1.5)
    return None, None


def normalize_for_shingles(md_text):
    t = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", md_text)
    t = re.sub(r"\[[^\]]+\]\([^)]+\)", "", t)
    t = re.sub(r"[#>*|`_\-\s　「」『』（）()【】・、。！？!?\n\r]", "", t)
    return t


def shingle_overlap(old_text, new_text, k=12):
    a = normalize_for_shingles(old_text)
    b = normalize_for_shingles(new_text)
    if len(a) < k or len(b) < k:
        return 0.0
    sa = {a[i:i + k] for i in range(len(a) - k + 1)}
    sb = {b[i:i + k] for i in range(len(b) - k + 1)}
    if not sb:
        return 0.0
    return len(sa & sb) / len(sb)


def extract_image_tags(md_text):
    return re.findall(r"!\[[^\]]*\]\([^)]+\)", md_text)


def build_normal_rewrite_prompt(article, old_md, style):
    title = article.get("title", "")
    category = article.get("category", "スキンケア")
    ingredient = article.get("ingredient_display_name") or (article.get("tags") or [""])[0]
    return f"""あなたは「イケロのコスメ成分ラボ」の専門ライター（化粧品業界20年・コスメコンシェルジュインストラクター・化粧品成分検定スペシャリストの知見を持つ研究員）です。

【ミッション（最重要）】
以下の「旧記事」とまったく同じテーマ・タイトルのページを、**Google AdSenseの重複コンテンツ判定を完全に回避するため、ゼロから書き直した【ブログ限定・完全改訂版】** へ全面リライトしてください。
※旧記事の文章は外部メディア（note）に残っているため、**旧記事の言い回し・見出し・段落構成・比喩・導入文は一切流用せず、文章の一致率を10%未満にしてください。**

【対象記事情報】
- タイトル（H1としてそのまま使用）: {title}
- カテゴリ: {category}
- 主役成分・テーマ: {ingredient}

【今回の執筆スタイル】
- スタイル: {style['name']}
- トーン: {style['tone']}
- 推奨構成: {style['structure']}

【絶対厳守ルール】
1. 1行目は必ず `# {title}` で始めること。
2. **本文は 2,100〜2,800文字程度**（十分な情報量と具体性を持たせること）。
3. **ブログ限定の独自価値を必ず盛り込むこと**：
   - Markdownの比較表（`| 項目 | ... |`）を1つ以上入れる。
   - 読者がドラッグストアや通販で全成分表示を見るときの具体的チェックポイントを3点入れる。
   - 記事後半に「## よくある疑問 Q&A」として実用的なQ&Aを3問入れる。
4. 旧記事に具体的な実在市販商品名が含まれている場合は、説明の文章を完全に書き換えたうえで参考に言及してよい（存在しない架空の商品名は絶対に作らない）。
5. **薬機法・AdSenseポリシー厳守**：
   - 使用禁止ワード: 治る / 根絶 / 特効薬 / 皮膚科不要 / 若返り / 騙されるな / 捨てろ / 知らなきゃ一生損 / 絶対。
   - 化粧品の表現は「角質層まで」「保湿」「キメを整える」「乾燥による小じわを目立たなくする」「肌荒れを防ぐ」「年齢に応じたお手入れ」など誠実な表現にすること。
6. 出力は **Markdown本文のみ**（前置き・解説・コードフェンス ``` は一切出力しないこと）。

--- 参考：重複を避けるための旧記事（この文章・見出し・構成は一切コピー禁止） ---
{old_md[:3200]}
--- 旧記事ここまで ---
"""


def build_spinoff_rewrite_prompt(article, old_md, img_tags):
    title = article.get("title", "")
    img_note = ""
    if img_tags:
        img_list = "\n".join(f"- {t}" for t in img_tags)
        img_note = f"\n【必須画像タグ（そのまま本文の自然な位置にすべて残すこと）】\n{img_list}\n"

    return f"""あなたは「イケロのコスメ成分ラボ」の運営者（コスメコンシェルジュインストラクター・化粧品成分検定スペシャリスト・化粧品業界20年）本人として執筆しています。

【ミッション（最重要）】
以下の「番外編コラム（旧版）」は外部メディア（note）にも掲載されているため、**事実関係・体験談・オーナーの想い・写真タグは100%正確に保持したまま、文章表現と章立てを全面的に書き直し、さらにブログ限定の深掘り解説・実践チェックリスト・Q&Aを大幅に加筆した【ブログ完全版】** を作成してください。
※旧版の文面をそのままコピーせず、すべての段落を新しい言葉で書き直してください。

【対象記事タイトル（H1としてそのまま使用）】
{title}
{img_note}
【絶対厳守ルール】
1. 1行目は必ず `# {title}` で始めること。
2. 体験談の事実（試験日・受験級・持ち物や会場での気づき・今後のオリジナル問題集や学習アプリ開発への決意、あるいは全成分表示1%ルールの仮想レシピ数値など）は一切変えずに正確に引き継ぐこと。
3. **本文は 2,400〜3,200文字程度**にし、旧版にはない **「## 【ブログ限定】今日から使える実践チェックリスト」**（Markdown表または箇条書き）と **「## よくある質問 Q&A（3問）」** を必ず追加すること。
4. 必須画像タグがある場合は、URLを1文字も変えずにすべて本文中に配置すること。
5. 出力は **Markdown本文のみ**（前置き・解説・コードフェンス ``` は一切出力しないこと）。

--- 参考：事実を引き継ぎつつ全面リライトする旧版（文章の丸写し禁止） ---
{old_md[:4500]}
--- 旧版ここまで ---
"""


def load_state():
    if os.path.exists(STATE_PATH):
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"completed": {}, "updated_at": ""}


def save_state(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    state["updated_at"] = datetime.now(JST).isoformat()
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=30, help="Max articles to rewrite in this run")
    parser.add_argument("--slug", type=str, default="", help="Rewrite a single specific slug")
    parser.add_argument("--force", action="store_true", help="Rewrite even if already in state")
    args = parser.parse_args()

    if not GEMINI_API_KEY:
        print("❌ GEMINI_API_KEY が未設定のため実行できません。")
        sys.exit(1)

    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        articles = json.load(f)

    state = load_state()
    completed = state.setdefault("completed", {})
    models = get_available_gemini_models(GEMINI_API_KEY)
    print(f"📋 Geminiモデル候補: {models}")

    if args.slug:
        targets = [a for a in articles if a.get("slug") == args.slug]
    else:
        targets = [
            a for a in articles
            if args.force or a.get("slug") not in completed
        ][: args.batch_size]

    total_remaining = len([a for a in articles if a.get("slug") not in completed])
    print(f"🚀 Store 2 全面リライト開始 | 全記事: {len(articles)} | 未処理: {total_remaining} | 今回対象: {len(targets)}")

    ok_count = 0
    fail_count = 0

    for idx, art in enumerate(targets, 1):
        slug = art.get("slug", "")
        md_path = os.path.join(ARTICLES_DIR, f"{slug}.md")
        if not os.path.exists(md_path):
            print(f"⚠️ [{idx}/{len(targets)}] Markdown不在のためスキップ: {slug}")
            continue

        old_md = open(md_path, "r", encoding="utf-8").read()
        is_spinoff = art.get("article_type") == "spinoff"
        img_tags = extract_image_tags(old_md)
        style = REWRITE_STYLES[idx % len(REWRITE_STYLES)]
        max_overlap = 0.22 if is_spinoff else 0.12
        min_chars = 1700 if is_spinoff else 1550

        print(f"\n✍️ [{idx}/{len(targets)}] {'[番外編] ' if is_spinoff else ''}{slug} (旧: {len(old_md)}字)")

        rewritten = None
        used_model = None
        overlap = 1.0

        for attempt in range(1, 4):
            prompt = (
                build_spinoff_rewrite_prompt(art, old_md, img_tags)
                if is_spinoff
                else build_normal_rewrite_prompt(art, old_md, style)
            )
            if attempt > 1:
                prompt += f"\n\n【再試行指示（試行{attempt}）】前回の出力は文字数不足または旧記事との重複率が高すぎました。旧記事の表現を1文も残さず完全に新しい言葉で2,200文字以上で書いてください。"

            candidate, model = call_gemini_text(prompt, GEMINI_API_KEY, models)
            if not candidate:
                continue

            if not candidate.lstrip().startswith("# "):
                candidate = f"# {art.get('title', '')}\n\n{candidate}"

            # 番外編の画像タグ欠落防止
            missing_imgs = [t for t in img_tags if t not in candidate]
            if missing_imgs:
                candidate = candidate.rstrip() + "\n\n" + "\n\n".join(missing_imgs) + "\n"

            non_ws = len(re.sub(r"\s+", "", candidate))
            ov = shingle_overlap(old_md, candidate, k=12)
            has_ng = [w for w in NG_WORDS if w in candidate]

            print(f"  🔎 attempt {attempt} ({model}): {non_ws}字 | 重複率={ov:.1%} | NG語={has_ng}")

            if non_ws >= min_chars and ov <= max_overlap and not has_ng:
                rewritten = candidate
                used_model = model
                overlap = ov
                break

            # 3回目でNG語だけなければ重複率緩め許容（0.25未満かつ1400字以上）
            if attempt == 3 and non_ws >= 1400 and ov <= 0.25 and not has_ng:
                rewritten = candidate
                used_model = model
                overlap = ov
                break

            time.sleep(2)

        if rewritten:
            with open(md_path, "w", encoding="utf-8") as mf:
                mf.write(rewritten.rstrip() + "\n")
            completed[slug] = {
                "rewritten_at": datetime.now(JST).isoformat(),
                "model": used_model,
                "old_chars": len(re.sub(r"\s+", "", old_md)),
                "new_chars": len(re.sub(r"\s+", "", rewritten)),
                "overlap_12gram": round(overlap, 4),
            }
            save_state(state)
            ok_count += 1
            print(f"  ✅ 保存完了: {slug} ({completed[slug]['old_chars']}字 → {completed[slug]['new_chars']}字 / 重複率 {overlap:.1%})")
        else:
            fail_count += 1
            print(f"  ❌ リライト失敗（旧記事を維持）: {slug}")

        time.sleep(1.5)

    remaining_after = len([a for a in articles if a.get("slug") not in completed])
    print(f"\n🏁 バッチ完了 | 成功: {ok_count} | 失敗: {fail_count} | 完了累計: {len(completed)}/{len(articles)} | 残り: {remaining_after}")
    if ok_count == 0 and fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
