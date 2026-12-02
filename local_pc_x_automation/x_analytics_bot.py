#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【完全無料 $0.00】全Xアカウント対応 PV収集・勝ちパターン分析・反響まとめ分析投稿エンジン
対象アカウント:
  - store1_hoporin (1号店 ほぽりん @ramune_lilipat)
  - store2_ikero   (2号店 イケロ   @ikero_lab)
  - store3_onigon  (3号店 オニゴン @Onigon_yfks)
  - store5_sora    (5号店 ソラ     @SoraJapanNote / 英語)

主な機能:
  1. --collect      : 各アカウントのプロフィールから直近投稿のPV(Views)・いいね・RT・返信をPlaywrightで自動収集
  2. --analyze      : 平均PV比(倍率)・エンゲージメント率・時間帯・フック要素(数字/疑問/画像/文字数)を分析し
                      analytics/viral_report.md にわかりやすいレポートを自動出力
  3. --post-recap   : PVが伸びたTOP投稿をもとに、各キャラの自然な口調で「反響まとめ／深掘り分析ポスト」を
                      自動生成し、Xへ投稿（元記事URLはリプライ欄へ自動返信して露出低下を回避）
  4. --dry-run      : 投稿せずに、生成される分析ポスト文案とリプライ文案だけをプレビュー確認
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone, timedelta

from x_browser_bot import (
    ACCOUNTS,
    BASE_DIR,
    PROFILES_DIR,
    check_login_status,
    fetch_articles_for_account,
    human_sleep,
)

ANALYTICS_DIR = os.path.join(BASE_DIR, "analytics")
ANALYTICS_JSON = os.path.join(ANALYTICS_DIR, "x_analytics.json")
REPORT_MD = os.path.join(ANALYTICS_DIR, "viral_report.md")
RECAP_STATE_JSON = os.path.join(ANALYTICS_DIR, "recap_post_history.json")

JST = timezone(timedelta(hours=9))


def parse_metric_number(raw: str) -> int:
    """
    Xの日本語・英語のメトリクス表記を正確に整数へ変換
    例: "1,234 views" -> 1234 / "1.2K" -> 1200 / "3.4万" -> 34000 / "542 件の表示" -> 542
    """
    if not raw:
        return 0
    s = str(raw).strip().replace(",", "")
    # 「1.2万」「3万」
    m_man = re.search(r"(\d+(?:\.\d+)?)\s*万", s)
    if m_man:
        return int(float(m_man.group(1)) * 10000)
    # 「1.2M」「2.5K」
    m_m = re.search(r"(\d+(?:\.\d+)?)\s*[Mm]\b", s)
    if m_m:
        return int(float(m_m.group(1)) * 1_000_000)
    m_k = re.search(r"(\d+(?:\.\d+)?)\s*[Kk]\b", s)
    if m_k:
        return int(float(m_k.group(1)) * 1000)
    # 通常整数
    m_int = re.search(r"(\d+)", s)
    if m_int:
        return int(m_int.group(1))
    return 0


def extract_features(post: dict) -> dict:
    """伸びた投稿の勝ちパターンを分析するための特徴量を抽出"""
    text = post.get("text", "")
    dt_str = post.get("posted_at", "")
    hour_jst = None
    if dt_str:
        try:
            dt_utc = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            hour_jst = dt_utc.astimezone(JST).hour
        except Exception:
            pass

    return {
        "char_len": len(text),
        "has_number": bool(re.search(r"[0-9０-９]+|万円|円|%|％|\$", text)),
        "has_question": ("?" in text) or ("？" in text),
        "has_brackets": any(b in text for b in ["【", "『", "「"]),
        "has_hashtag": "#" in text,
        "has_media": bool(post.get("has_media")),
        "hour_jst": hour_jst,
    }


def load_json(path: str, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def collect_account_posts(page, acc_key: str, acc_cfg: dict, max_posts: int = 20) -> list:
    """Playwrightで自分のXプロフィールを開き、直近ポストのPV・エンゲージメントを取得"""
    handle = acc_cfg["handle"]
    profile_url = f"https://x.com/{handle}"
    print(f"  🔎 プロフィールを開いてPV・エンゲージメント収集中: {profile_url}")
    page.goto(profile_url, wait_until="domcontentloaded", timeout=30000)
    human_sleep(3.5, 5.0)

    collected = {}
    for scroll_i in range(6):
        tweets = page.locator('article[data-testid="tweet"]')
        count = tweets.count()
        for idx in range(count):
            try:
                tw = tweets.nth(idx)
                # リポスト（他人の投稿）を除外し、自分の投稿のみ取得
                status_links = tw.locator(f'a[href*="/{handle}/status/"]')
                if status_links.count() == 0:
                    # 大文字小文字の揺れにも対応
                    all_status = tw.locator('a[href*="/status/"]')
                    matched_href = None
                    for j in range(all_status.count()):
                        href = all_status.nth(j).get_attribute("href") or ""
                        if f"/{handle.lower()}/status/" in href.lower() and "/analytics" not in href.lower():
                            matched_href = href
                            break
                    if not matched_href:
                        continue
                else:
                    matched_href = status_links.first.get_attribute("href") or ""

                m_id = re.search(r"/status/(\d+)", matched_href)
                if not m_id:
                    continue
                tweet_id = m_id.group(1)

                # 本文
                text_el = tw.locator('[data-testid="tweetText"]')
                text = text_el.first.inner_text().strip() if text_el.count() > 0 else ""
                if not text:
                    continue

                # 投稿日時
                time_el = tw.locator("time")
                posted_at = time_el.first.get_attribute("datetime") if time_el.count() > 0 else ""

                # PV (Views / アナリティクスリンク)
                views = 0
                analytics_el = tw.locator('a[href*="/analytics"]')
                if analytics_el.count() > 0:
                    aria = analytics_el.first.get_attribute("aria-label") or ""
                    inner = analytics_el.first.inner_text() or ""
                    views = parse_metric_number(aria) or parse_metric_number(inner)

                # いいね / RT / 返信
                def get_btn_metric(testids):
                    for tid in testids:
                        el = tw.locator(f'button[data-testid="{tid}"]')
                        if el.count() > 0:
                            aria = el.first.get_attribute("aria-label") or ""
                            inner = el.first.inner_text() or ""
                            val = parse_metric_number(inner) or parse_metric_number(aria)
                            return val
                    return 0

                likes = get_btn_metric(["like", "unlike"])
                retweets = get_btn_metric(["retweet", "unretweet"])
                replies = get_btn_metric(["reply"])

                has_media = (
                    tw.locator('[data-testid="tweetPhoto"]').count() > 0
                    or tw.locator('[data-testid="videoPlayer"]').count() > 0
                )

                post_obj = {
                    "tweet_id": tweet_id,
                    "url": f"https://x.com/{handle}/status/{tweet_id}",
                    "text": text,
                    "posted_at": posted_at,
                    "views": views,
                    "likes": likes,
                    "retweets": retweets,
                    "replies": replies,
                    "has_media": has_media,
                    "collected_at": datetime.now(JST).isoformat(),
                }
                post_obj["features"] = extract_features(post_obj)

                # より高い最新メトリクスで上書き
                if tweet_id not in collected or views >= collected[tweet_id]["views"]:
                    collected[tweet_id] = post_obj
            except Exception:
                continue

        if len(collected) >= max_posts:
            break
        page.mouse.wheel(0, 1400)
        human_sleep(1.8, 3.0)

    posts = sorted(collected.values(), key=lambda x: x.get("views", 0), reverse=True)
    print(f"  ✅ {acc_cfg['name']}: {len(posts)} 件の投稿メトリクスを収集しました。")
    return posts


def analyze_account_posts(posts: list) -> dict:
    """アカウントの投稿群から平均PV・伸びたTOP投稿・勝ちパターンを分析"""
    if not posts:
        return {"count": 0, "avg_views": 0, "top_posts": [], "insights": []}

    views_list = [p.get("views", 0) for p in posts]
    avg_views = round(sum(views_list) / max(len(views_list), 1), 1)

    enriched = []
    for p in posts:
        v = p.get("views", 0)
        eng = p.get("likes", 0) + p.get("retweets", 0) * 2 + p.get("replies", 0) * 2
        p_copy = dict(p)
        p_copy["pv_ratio"] = round(v / avg_views, 2) if avg_views > 0 else 1.0
        p_copy["engagement_rate"] = round((eng / v) * 100, 2) if v > 0 else 0.0
        enriched.append(p_copy)

    enriched.sort(key=lambda x: (x.get("views", 0), x.get("likes", 0)), reverse=True)
    top_posts = enriched[:5]

    # 勝ちパターン集計（特徴ごとの平均PV比較）
    insights = []
    feature_labels = [
        ("has_media", "画像・イラスト添付あり", "テキストのみ"),
        ("has_number", "数字・金額・%フックあり", "数字なし"),
        ("has_question", "疑問形フック（? / ？）あり", "断定・説明調"),
        ("has_brackets", "隅付き括弧【】『』フックあり", "括弧なし"),
    ]
    for fkey, label_yes, label_no in feature_labels:
        yes_v = [p["views"] for p in enriched if p.get("features", {}).get(fkey)]
        no_v = [p["views"] for p in enriched if not p.get("features", {}).get(fkey)]
        if yes_v and no_v:
            avg_y = sum(yes_v) / len(yes_v)
            avg_n = sum(no_v) / len(no_v)
            if avg_n > 0 and avg_y >= avg_n * 1.15:
                insights.append(f"{label_yes}が平均 {avg_y:.0f} PV（{label_no}比 {avg_y/avg_n:.1f}倍）")
            elif avg_y > 0 and avg_n >= avg_y * 1.15:
                insights.append(f"{label_no}が平均 {avg_n:.0f} PV（{label_yes}比 {avg_n/avg_y:.1f}倍）")

    # 最もPVが伸びた時間帯
    hour_buckets = {}
    for p in enriched:
        h = p.get("features", {}).get("hour_jst")
        if h is not None:
            hour_buckets.setdefault(h, []).append(p["views"])
    if hour_buckets:
        best_h, best_vals = max(hour_buckets.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
        insights.append(f"最強の投稿時間帯: {best_h:02d}時台 JST（平均 {sum(best_vals)/len(best_vals):.0f} PV）")

    return {
        "count": len(enriched),
        "avg_views": avg_views,
        "max_views": max(views_list) if views_list else 0,
        "top_posts": top_posts,
        "insights": insights,
    }


def match_related_article_url(acc_key: str, acc_cfg: dict, post_text: str) -> str:
    """伸びた投稿の内容に最も近い自サイト記事URLを自動特定（見つからなければトップURL）"""
    try:
        articles = fetch_articles_for_account(acc_key, acc_cfg)
    except Exception:
        articles = []

    if not articles:
        return acc_cfg["site_url"]

    id_key = acc_cfg["id_key"]
    pt_lower = post_text.lower()
    best_art = None
    best_score = 0

    for art in articles:
        title = str(art.get("title", "")).lower()
        slug = str(art.get(id_key, "")).lower()
        # タイトルやスラッグの単語一致数をスコア化
        tokens = [t for t in re.split(r"[\s\-_/【】『』「」・、。!?！？]+", f"{title} {slug}") if len(t) >= 3]
        score = sum(1 for tok in set(tokens) if tok in pt_lower)
        if score > best_score:
            best_score = score
            best_art = art

    if best_art and best_score >= 2:
        slug_val = best_art.get(id_key)
        if acc_key == "store5_sora":
            return f"{acc_cfg['site_url']}/articles/{slug_val}/"
        return f"{acc_cfg['site_url']}/articles/{slug_val}"
    return acc_cfg["site_url"]


def build_viral_analysis_post(acc_key: str, acc_cfg: dict, analysis: dict) -> tuple:
    """
    PVが伸びたTOP投稿を分析・振り返りして、各アカウントのキャラ口調で
    「反響まとめ／深掘り分析ポスト（親ポスト）」と「誘導リンク（リプライ）」を生成。
    """
    top_posts = analysis.get("top_posts", [])
    if not top_posts:
        return None, None, None

    best = top_posts[0]
    views = best.get("views", 0)
    likes = best.get("likes", 0)
    ratio = best.get("pv_ratio", 1.0)
    raw_first_line = best.get("text", "").splitlines()[0].strip()
    snippet = raw_first_line[:52] + ("…" if len(raw_first_line) > 52 else "")
    top_url = best.get("url", "")
    article_url = match_related_article_url(acc_key, acc_cfg, best.get("text", ""))

    if acc_key == "store5_sora":
        # 英語100%・ソラの人気投稿振り返り＆深掘り分析ポスト
        en_snippet = raw_first_line[:75] + ("..." if len(raw_first_line) > 75 else "")
        main_text = (
            f"🐦 Most-read Japan note this week ({views:,} views!)\n\n"
            f"Travelers couldn't stop reading:\n"
            f"\"{en_snippet}\"\n\n"
            f"Why it resonated: real local context beats generic guidebooks every time. "
            f"Planning a Japan trip soon? Save this thread! ✨ #JapanTravel"
        )
        reply_text = (
            f"Read the full deep-dive guide (with shelf-life, etiquette & customs checks) in Sora's Japan Notebook 👇\n"
            f"{article_url}\n\n"
            f"Original viral post: {top_url}"
        )
    elif acc_key == "store1_hoporin":
        main_text = (
            f"🐧【今週もっとも反響が大きかった制度ハック分析】\n\n"
            f"表示 {views:,}回（通常の{ratio:.1f}倍！）で特に注目されたのがこちら👇\n"
            f"『{snippet}』\n\n"
            f"やはり「申請しないともらえない・知っている人だけ得をする」テーマへの関心が高いですね。\n"
            f"見落としていた方はリプ欄のまとめからチェック推奨です🔖 #節約 #公的制度"
        )
        reply_text = (
            f"🐧 対象条件・申請手順の完全ガイドはこちら👇\n"
            f"{article_url}\n\n"
            f"元の反響ポスト: {top_url}"
        )
    elif acc_key == "store2_ikero":
        main_text = (
            f"🦊✨【今週もっとも読まれた成分解析まとめ】\n\n"
            f"表示 {views:,}回（平均比 {ratio:.1f}倍）と大反響だった成分トピックはこちら👇\n"
            f"『{snippet}』\n\n"
            f"成分の働きと処方の違いを冷静に見極める読者さんが増えています。\n"
            f"詳しい選び方と注意点はリプ欄のラボ記事へまとめました🔖 #成分解析 #スキンケア"
        )
        reply_text = (
            f"🦊 科学的メカニズム＆失敗しない選び方の全文はこちら👇\n"
            f"{article_url}\n\n"
            f"元の反響ポスト: {top_url}"
        )
    else:  # store3_onigon
        main_text = (
            f"今週いちばん見られた夜更かしトピック（{views:,}表示・いいね{likes}件）👇\n"
            f"『{snippet}』\n\n"
            f"見逃してた人はリプ欄からチェックどうぞ😈"
        )
        reply_text = (
            f"詳細まとめはこちら👇\n{article_url}\n\n"
            f"元ポスト: {top_url}"
        )

    return main_text, reply_text, best["tweet_id"]


def write_markdown_report(all_data: dict):
    """全アカウント横断の見やすいPV分析レポート（analytics/viral_report.md）を出力"""
    now_str = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
    lines = [
        f"# X（旧Twitter）全アカウント PV・バズ投稿分析レポート",
        f"",
        f"更新日時: **{now_str}**",
        f"",
        "---",
        "",
    ]

    for key, acc_cfg in ACCOUNTS.items():
        acc_entry = all_data.get(key, {})
        analysis = acc_entry.get("analysis", {})
        lines.append(f"## {acc_cfg['name']}")
        if not analysis or analysis.get("count", 0) == 0:
            lines.append("- データ未収集（初回ログインまたは `--collect` を実行してください）\n")
            continue

        lines.append(
            f"- 収集ポスト数: **{analysis['count']}件** / 平均PV: **{analysis['avg_views']}** / 最高PV: **{analysis['max_views']:,}**"
        )
        if analysis.get("insights"):
            lines.append("- **勝ちパターン分析:**")
            for ins in analysis["insights"]:
                lines.append(f"  - {ins}")

        lines.append("\n### 🏆 PV上位ポスト TOP 5")
        lines.append("| 順位 | PV (Views) | 平均比 | いいね | RT | エンゲ率 | 本文冒頭 | URL |")
        lines.append("| :---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |")
        for rank, p in enumerate(analysis.get("top_posts", []), 1):
            head = p.get("text", "").replace("\n", " ")[:40].replace("|", "｜")
            lines.append(
                f"| {rank} | {p.get('views', 0):,} | {p.get('pv_ratio', 1.0):.2f}x | "
                f"{p.get('likes', 0)} | {p.get('retweets', 0)} | {p.get('engagement_rate', 0):.2f}% | "
                f"{head} | [Link]({p.get('url', '')}) |"
            )

        main_text, reply_text, _ = build_viral_analysis_post(key, acc_cfg, analysis)
        if main_text:
            lines.append("\n### 📣 自動生成された分析・反響まとめ投稿案")
            lines.append("```text")
            lines.append(main_text)
            lines.append("```")
            lines.append("**リプライ欄（URL誘導）:**")
            lines.append("```text")
            lines.append(reply_text)
            lines.append("```")
        lines.append("\n---\n")

    os.makedirs(ANALYTICS_DIR, exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"📊 分析レポートを出力しました: {REPORT_MD}")


def post_recap_to_x(page, acc_key: str, acc_cfg: dict, main_text: str, reply_text: str) -> bool:
    """分析まとめポスト（親ポスト＋リプライURL）をPlaywright経由で安全に投稿"""
    try:
        page.goto("https://x.com/compose/post", wait_until="domcontentloaded", timeout=30000)
        human_sleep(3.0, 4.5)
        textbox = page.locator('[data-testid="tweetTextarea_0"]').first
        if textbox.count() == 0:
            print("    ❌ 投稿入力欄が見つかりませんでした。")
            return False
        textbox.click()
        human_sleep(0.5, 1.0)
        textbox.fill(main_text)
        human_sleep(1.5, 2.5)

        post_btn = page.locator('[data-testid="tweetButton"], [data-testid="tweetButtonInline"]').first
        if post_btn.count() == 0 or not post_btn.is_enabled():
            print("    ❌ 投稿ボタンが有効になりませんでした。")
            return False
        post_btn.click()
        print("    ✅ 分析まとめ親ポストを送信しました！")
        human_sleep(5.0, 7.0)

        # リプライ欄へURLを自動追記
        if reply_text:
            page.goto(f"https://x.com/{acc_cfg['handle']}", wait_until="domcontentloaded", timeout=30000)
            human_sleep(4.0, 5.5)
            first_tweet = page.locator('article[data-testid="tweet"]').first
            if first_tweet.count() > 0:
                reply_btn = first_tweet.locator('button[data-testid="reply"]').first
                if reply_btn.count() > 0:
                    reply_btn.click()
                    human_sleep(2.0, 3.0)
                    rbox = page.locator('[data-testid="tweetTextarea_0"]').first
                    if rbox.count() > 0:
                        rbox.click()
                        rbox.fill(reply_text)
                        human_sleep(1.5, 2.5)
                        rsubmit = page.locator('[data-testid="tweetButton"], [data-testid="tweetButtonInline"]').first
                        if rsubmit.count() > 0 and rsubmit.is_enabled():
                            rsubmit.click()
                            print("    ✅ リプライ欄に記事URL・元ポストを追記しました！")
                            human_sleep(4.0, 5.5)
        return True
    except Exception as e:
        print(f"    ⚠️ 分析まとめ投稿エラー: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="全Xアカウント PV収集・勝ちパターン分析・反響まとめ投稿ツール")
    parser.add_argument("--account", choices=list(ACCOUNTS.keys()) + ["all"], default="all")
    parser.add_argument("--collect", action="store_true", help="各アカウントの直近投稿PV・エンゲージメントを収集")
    parser.add_argument("--analyze", action="store_true", help="収集データから勝ちパターン分析＆レポート出力")
    parser.add_argument("--post-recap", action="store_true", help="PV上位ポストの反響まとめ・分析投稿をXへ実行")
    parser.add_argument("--dry-run", action="store_true", help="Xへ実際には投稿せず、生成される分析ポスト文案のみ表示")
    parser.add_argument("--headless", action="store_true", help="ブラウザを非表示で実行")
    parser.add_argument("--min-views", type=int, default=30, help="分析投稿の対象とする最低PV数（デフォルト: 30）")
    parser.add_argument("--force", action="store_true", help="過去7日以内の重複分析投稿ガードを無視して実行")
    args = parser.parse_args()

    # デフォルトは収集＋分析
    if not (args.collect or args.analyze or args.post_recap or args.dry_run):
        args.collect = True
        args.analyze = True

    targets = list(ACCOUNTS.keys()) if args.account == "all" else [args.account]
    all_data = load_json(ANALYTICS_JSON, {})
    recap_history = load_json(RECAP_STATE_JSON, {})

    need_browser = args.collect or (args.post_recap and not args.dry_run)

    if need_browser:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            for key in targets:
                acc_cfg = ACCOUNTS[key]
                profile_path = os.path.join(PROFILES_DIR, key)
                if not os.path.exists(profile_path):
                    print(f"⏭️ [{acc_cfg['name']}] ログインプロファイル未作成のためスキップ")
                    continue

                print(f"\n============================================================")
                print(f"📊 [{acc_cfg['name']}] PV分析処理を開始")
                print(f"============================================================")
                os.makedirs(profile_path, exist_ok=True)
                context = p.chromium.launch_persistent_context(
                    user_data_dir=profile_path,
                    headless=args.headless,
                    viewport={"width": 1280, "height": 860},
                    locale="ja-JP",
                    timezone_id="Asia/Tokyo",
                    args=["--disable-blink-features=AutomationControlled"],
                )
                page = context.pages[0] if context.pages else context.new_page()

                try:
                    logged_in, reason = check_login_status(page)
                    if not logged_in:
                        print(f"  ❌ 未ログイン ({reason}) → スキップします。")
                        continue

                    if args.collect:
                        posts = collect_account_posts(page, key, acc_cfg)
                        analysis = analyze_account_posts(posts)
                        all_data[key] = {
                            "updated_at": datetime.now(JST).isoformat(),
                            "posts": posts,
                            "analysis": analysis,
                        }
                        save_json(ANALYTICS_JSON, all_data)

                    if args.post_recap and not args.dry_run:
                        analysis = all_data.get(key, {}).get("analysis") or analyze_account_posts(
                            all_data.get(key, {}).get("posts", [])
                        )
                        top_posts = analysis.get("top_posts", [])
                        if not top_posts or top_posts[0].get("views", 0) < args.min_views:
                            print(f"  ℹ️ 最低PV条件（{args.min_views}PV）を満たす投稿がないため分析投稿をスキップします。")
                            continue

                        main_text, reply_text, best_tid = build_viral_analysis_post(key, acc_cfg, analysis)
                        past_ids = recap_history.get(key, {}).get("recapped_tweet_ids", [])
                        if best_tid in past_ids and not args.force:
                            print(f"  ℹ️ TOP投稿({best_tid})は既に分析投稿済みのためスキップします（強制実行は --force）。")
                            continue

                        print(f"  📣 分析まとめ投稿を実行します:\n{main_text}\n")
                        if post_recap_to_x(page, key, acc_cfg, main_text, reply_text):
                            recap_history.setdefault(key, {"recapped_tweet_ids": [], "last_recap_at": None})
                            if best_tid not in recap_history[key]["recapped_tweet_ids"]:
                                recap_history[key]["recapped_tweet_ids"].append(best_tid)
                            recap_history[key]["last_recap_at"] = datetime.now(JST).isoformat()
                            save_json(RECAP_STATE_JSON, recap_history)
                finally:
                    context.close()

    # 分析・レポート出力（および dry-run プレビュー）
    for key in targets:
        if key in all_data and all_data[key].get("posts"):
            all_data[key]["analysis"] = analyze_account_posts(all_data[key]["posts"])
    save_json(ANALYTICS_JSON, all_data)
    write_markdown_report(all_data)

    if args.dry_run:
        print("\n================ [DRY-RUN 分析投稿プレビュー] ================")
        for key in targets:
            acc_cfg = ACCOUNTS[key]
            analysis = all_data.get(key, {}).get("analysis", {})
            main_text, reply_text, _ = build_viral_analysis_post(key, acc_cfg, analysis)
            print(f"\n--- {acc_cfg['name']} ---")
            if main_text:
                print("[親ポスト]\n" + main_text)
                print("\n[リプライ]\n" + reply_text)
            else:
                print("(収集データなし。先に run_analytics_report.bat を実行してください)")


if __name__ == "__main__":
    main()
