#!/usr/bin/env python3
"""
【完全無料 $0.00・X API不使用】別PCスタンドアロン稼働用 X統合運用エンジン
（自動時間差ポスト ＋ 自動フォローバック ＋ 同ジャンル関心層フォロー ＋ 30日片思い自動解除）

■ このファイルの特徴（別PCにこのフォルダを渡すだけで動作）
- GitやクラウドのAPIキー設定は一切不要！インターネット経由でGitHub上の最新記事データ（`articles.json`）
  を自動取得するため、このフォルダを別のPCの好きな場所に置くだけで最新記事をポストできます。
- Xの有料APIを一切使わず、Playwrightで各アカウント専用のChromeプロファイル（`browser_profiles/`）を操縦するため、
  APIクレジット消費は永久に $0.00 です。

■ 対象3アカウントと運用ルール
1. 1号店（ほぽりん: @ramune_lilipat）
   - 稼働時間帯：06:00〜21:59 JST（1日最大5ポスト、75分以上の間隔ガード付き）
   - キャラクター：ペンギンの制度ハック研究家「ほぽりん」🐧
   - 相互フォロー保護：@ikero_lab
2. 2号店（イケロ: @ikero_lab）
   - 稼働時間帯：06:00〜21:59 JST（1日最大5ポスト、75分以上の間隔ガード付き）
   - キャラクター：知恵の白キツネ研究員「イケロ」🦊（※フクロウではなくキツネ！）
   - 相互フォロー保護：@ramune_lilipat
3. 3号店（オニゴン: @Onigon_yfks）
   - 稼働時間帯：夜間 20:00〜翌02:59 JST のみ（1晩最大3ポスト、45分以上の間隔ガード付き）
   - キャラクター：夜更かしエンタメ案内人「オニゴン」👿
   - アカウント分離：成人向け属性のため、1号店・2号店とは完全分離（相互フォロー・干渉なし）
"""

import os
import re
import sys
import json
import time
import random
import argparse
import urllib.request
import tempfile
from datetime import datetime, timezone, timedelta
from urllib.parse import quote
from playwright.sync_api import sync_playwright

# Windows環境でのUTF-8文字化け・UnicodeEncodeError防止
for _stream in (sys.stdout, sys.stderr):
    try:
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILES_DIR = os.path.join(BASE_DIR, "browser_profiles")
STATE_FILE = os.path.join(BASE_DIR, "local_x_state.json")

# GitHub上の最新記事JSON URL（別PCにフォルダだけ渡しても常に最新の記事リストを自動取得できる）
GITHUB_RAW_BASE = "https://raw.githubusercontent.com/lilipat-step-bayarts/kouteki-lifehack/main"

ACCOUNTS = {
    "store1_hoporin": {
        "name": "1号店（ほぽりん @ramune_lilipat）",
        "handle": "ramune_lilipat",
        "site_url": "https://hoporin.lilipat-cosme-bayarts.com",
        "remote_articles_url": f"{GITHUB_RAW_BASE}/articles/articles.json",
        "local_articles_fallback": os.path.join(os.path.dirname(BASE_DIR), "articles", "articles.json"),
        "id_key": "id",
        "active_window": "day",       # 06:00 - 21:59 JST
        "max_posts_per_day": 4,
        "min_post_interval_min": 120,
        "search_keywords": [
            "ふるさと納税 節約 lang:ja",
            "医療費控除 確定申告 lang:ja",
            "新NISA 家計管理 lang:ja",
            "給付金 補助金 lang:ja"
        ],
        "max_followback_per_run": 2,
        "max_new_follow_per_run": 1,
        "max_new_follow_per_day": 4,
        "max_unfollow_per_run": 2,
        "max_likes_per_run": 2,       # 1回あたりフォロワー投稿へのいいね上限
        "max_likes_per_day": 8,       # 1日のフォロワーいいね上限
        "unfollow_after_days": 30,
        "cooldown_until": None,
        "protected_handles": {"ramune_lilipat", "ikero_lab"}
    },
    "store2_ikero": {
        "name": "2号店（イケロ @ikero_lab）",
        "handle": "ikero_lab",
        "site_url": "https://lilipat-cosme-bayarts.com",
        "remote_articles_url": f"{GITHUB_RAW_BASE}/store2/articles/articles.json",
        "local_articles_fallback": os.path.join(os.path.dirname(BASE_DIR), "store2", "articles", "articles.json"),
        "id_key": "slug",
        "active_window": "day",       # 06:00 - 21:59 JST
        "max_posts_per_day": 3,
        "min_post_interval_min": 150,
        "search_keywords": [
            "プチプラコスメ スキンケア lang:ja",
            "レチノール ナイアシンアミド lang:ja",
            "毛穴ケア セラミド lang:ja",
            "乾燥肌 化粧水 成分 lang:ja"
        ],
        "max_followback_per_run": 2,
        "max_new_follow_per_run": 1,
        "max_new_follow_per_day": 3,
        "max_unfollow_per_run": 2,
        "max_likes_per_run": 1,       # 1回あたりフォロワー投稿へのいいね上限
        "max_likes_per_day": 5,       # 1日のフォロワーいいね上限
        "unfollow_after_days": 30,
        "cooldown_until": "2026-12-08T09:00:00+09:00",  # 仮ラベル自然解除のための72時間冷却休止
        "protected_handles": {"ramune_lilipat", "ikero_lab"}
    },
    "store3_onigon": {
        "name": "3号店（オニゴン @Onigon_yfks）",
        "handle": "Onigon_yfks",
        "site_url": "https://onigon-night-lab.pages.dev",
        "remote_articles_url": f"{GITHUB_RAW_BASE}/store3/articles/articles.json",
        "local_articles_fallback": os.path.join(os.path.dirname(BASE_DIR), "store3", "articles", "articles.json"),
        "id_key": "slug",
        "active_window": "night",     # 22:00 - 02:59 JST
        "max_posts_per_day": 3,
        "min_post_interval_min": 45,
        "search_keywords": [
            "同人ASMR 耳かき lang:ja",
            "バイノーラル 睡眠導入 lang:ja",
            "FANZA同人 セール lang:ja"
        ],
        "max_followback_per_run": 2,
        "max_new_follow_per_run": 1,
        "max_new_follow_per_day": 3,
        "max_unfollow_per_run": 2,
        "max_likes_per_run": 2,       # 1回あたりフォロワー投稿へのいいね上限
        "max_likes_per_day": 6,       # 1日のフォロワーいいね上限
        "unfollow_after_days": 30,
        "cooldown_until": None,
        "protected_handles": {"onigon_yfks", "ramune_lilipat", "ikero_lab"}
    },
    "store5_sora": {
        "name": "5号店（ソラ @SoraJapanNote）",
        "handle": "SoraJapanNote",
        "site_url": "https://sora.lilipat-cosme-bayarts.com",
        "remote_articles_url": f"{GITHUB_RAW_BASE}/store5/articles/articles.json",
        "local_articles_fallback": os.path.join(os.path.dirname(BASE_DIR), "store5", "articles", "articles.json"),
        "id_key": "slug",
        "active_window": "global_peak",  # 08:50-09:29 JST (US夜) & 21:50-22:29 JST (米欧ダブルピーク)
        "max_posts_per_day": 2,
        "min_post_interval_min": 300,    # 朝09:00枠＋夜22:00枠の1日2発
        "search_keywords": [
            "#JapanTravel lang:en",
            "Japan trip konbini lang:en",
            "Kyoto souvenir Japan lang:en",
            "Tokyo travel tips lang:en"
        ],
        "max_followback_per_run": 1,     # 新規アカウント凍結防止のため安全上限
        "max_new_follow_per_run": 1,
        "max_new_follow_per_day": 2,
        "max_unfollow_per_run": 1,
        "max_likes_per_run": 1,
        "max_likes_per_day": 4,
        "unfollow_after_days": 30,
        "cooldown_until": None,
        "protected_handles": {"sorajapannote", "ramune_lilipat", "ikero_lab"}
    }
}

# 初回移行時にすでにAPIで投稿済みの記事IDをシード（重複投稿防止）
INITIAL_POSTED_SEED = {
    "store1_hoporin": [
        "jidou-teate-kakuju-2026", "nenshu-no-kabe-minaoshi-2026", "jutaku-shoene-campaign-2026",
        "maina-kougaku-ryouyouhi-2026", "shussan-ikuji-ichijikin-teate-2026", "denki-gas-hojo-winter-2026",
        "shitsugyou-hoken-65sai-ichijikin-2026", "souzoku-zoyo-kazei-minaoshi-2026",
        "daily-lifehack-2026-11-14-slot4", "daily-lifehack-2026-11-14-slot5",
        "iryouhi-koujo-self-medication-2026", "daily-lifehack-2026-11-15-slot1",
        "daily-lifehack-2026-11-15-slot2", "daily-lifehack-2026-11-15-slot3",
        "daily-lifehack-2026-11-15-slot4"
    ],
    "store2_ikero": [
        "glycylglycine-pore-tightening", "salicylic-acid-bha-aha-pha-2026-11-15-s2",
        "heparin-allantoin-dry-skin-2026-11-14-s4", "retinol-puchipura-hikaku",
        "peptides-matrixyl-argireline-2026-11-15-s1", "panthenol-cica-skin-barrier",
        "bakuchiol-sensitive-retinol", "zinc-oxide-non-chemical-uv-2026-11-14-s5",
        "niacinamide-whitening-dupe", "ceramide-skin-barrier-guide",
        "astaxanthin-fullerene-antioxidant-2026-11-15-s3", "heparin-allantoin-dry-skin-2026-11-15-s4"
    ],
    "store3_onigon": [
        "fanza-500yen-sale-guide"
    ],
    "store5_sora": []
}


def human_sleep(min_sec=2.5, max_sec=5.5):
    time.sleep(random.uniform(min_sec, max_sec))


def get_now_jst():
    return datetime.now(timezone(timedelta(hours=9)))


def is_in_cooldown(acc_cfg, now_jst):
    """クールダウン休止期間中かどうかを判定する。(in_cooldown: bool, until_str: str)"""
    until_str = (acc_cfg.get("cooldown_until") or "").strip()
    if not until_str:
        return False, ""
    try:
        until_dt = datetime.fromisoformat(until_str)
        if until_dt.tzinfo is None:
            until_dt = until_dt.replace(tzinfo=timezone(timedelta(hours=9)))
        if now_jst < until_dt:
            return True, until_str
    except Exception:
        pass
    return False, ""


def clamp_to_x_limit(text, is_english=False):
    """
    Xの文字数上限内に安全クランプ（日本語: 260文字 / 英語: 275文字、URLは切り捨てず保護）
    """
    if not text:
        return ""
    limit = 275 if is_english else 260
    s = text.strip()
    if len(s) <= limit:
        return s

    # 末尾にURLがある場合はURLを保護して本文側だけ短縮
    url_match = re.search(r"(https?://\S+)\s*$", s)
    if url_match:
        url_part = url_match.group(1)
        body_part = s[: url_match.start()].rstrip()
        avail = limit - len(url_part) - 2
        if avail > 10:
            if len(body_part) > avail:
                body_part = body_part[: avail - 1].rstrip() + "…"
            return f"{body_part}\n{url_part}"
        return url_part

    return s[: limit - 1].rstrip() + "…"


def get_cycle_date_key(acc_cfg, now_jst):
    """1・2・5号店は当日日付、3号店（夜間）は22:00〜翌02:59を同一ナイトサイクルとして集計"""
    if acc_cfg["active_window"] == "night" and 0 <= now_jst.hour < 3:
        return (now_jst - timedelta(days=1)).strftime("%Y-%m-%d")
    return now_jst.strftime("%Y-%m-%d")


def is_within_active_window(acc_cfg, now_jst):
    h = now_jst.hour
    m = now_jst.minute
    if acc_cfg["active_window"] == "day":
        return 6 <= h < 22
    elif acc_cfg["active_window"] == "global_peak":
        # 欧米X閲覧ピーク: 08:50-09:29 JST (米国夜) & 21:50-22:29 JST (米欧重複ピーク)
        return ((h == 8 and m >= 50) or (h == 9 and m < 30)) or ((h == 21 and m >= 50) or (h == 22 and m < 30))
    else:
        return (22 <= h <= 23) or (0 <= h < 3)


def is_account_post_slot(key, now_jst):
    """
    分散投稿スロット判定（他店スロットではブラウザ起動・フォロー巡回自体を行わない）
    - store1_hoporin（ほぽりん）: 毎時 00分〜29分（07:00, 10:00, 12:15, 18:00, 21:00枠）
    - store2_ikero（イケロ）: 毎時 30分〜59分（07:30, 10:30, 12:45, 18:30, 21:30枠 ※30分ずらし）
    - store3_onigon（オニゴン）: 夜間 22:00〜翌02:59
    - store5_sora（ソラ）: 欧米Xピーク（09:00 JST 米国夜 / 22:00 JST 米欧ダブルピーク）
    """
    h = now_jst.hour
    m = now_jst.minute
    if key == "store1_hoporin":
        return 0 <= m < 30
    elif key == "store2_ikero":
        return 30 <= m < 60
    elif key == "store5_sora":
        return ((h == 8 and m >= 50) or (h == 9 and m < 30)) or ((h == 21 and m >= 50) or (h == 22 and m < 30))
    elif key == "store3_onigon":
        return (22 <= h <= 23) or (0 <= h < 3)
    return True


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    state = {}
    for k in ACCOUNTS.keys():
        state[k] = {
            "posted_ids": list(INITIAL_POSTED_SEED.get(k, [])),
            "daily_post_counts": {},
            "daily_like_counts": {},
            "daily_follow_counts": {},
            "daily_unfollow_counts": {},
            "recently_liked_users": {},
            "liked_post_ids": [],
            "last_posted_at": None,
            "followed": {},
            "unfollowed": [],
            "last_run_at": None
        }
    return state


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def fetch_articles_for_account(key, acc_cfg):
    """GitHub Raw URLから最新記事リストを取得（オフライン時はローカルファイルをフォールバック参照）"""
    articles = []
    try:
        req = urllib.request.Request(
            acc_cfg["remote_articles_url"],
            headers={"User-Agent": "LocalXBrowserBot/2.0", "Cache-Control": "no-cache"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            articles = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"    ℹ️ GitHubからの最新記事取得に失敗したためローカルキャッシュを確認します: {e}")
        fb = acc_cfg.get("local_articles_fallback", "")
        if fb and os.path.exists(fb):
            with open(fb, "r", encoding="utf-8") as f:
                articles = json.load(f)

    if key == "store3_onigon":
        newcomers = []
        try:
            req_nc = urllib.request.Request(
                f"{GITHUB_RAW_BASE}/store3/articles/newcomers.json",
                headers={"User-Agent": "LocalXBrowserBot/2.0", "Cache-Control": "no-cache"}
            )
            with urllib.request.urlopen(req_nc, timeout=10) as resp:
                newcomers = json.loads(resp.read().decode("utf-8"))
        except Exception:
            fb_nc = os.path.join(os.path.dirname(BASE_DIR), "store3", "articles", "newcomers.json")
            if os.path.exists(fb_nc):
                try:
                    with open(fb_nc, "r", encoding="utf-8") as f:
                        newcomers = json.load(f)
                except Exception:
                    pass

        top_thumb = newcomers[0].get("package_image_url", "") if newcomers else ""
        top_thumb_1 = newcomers[1].get("package_image_url", top_thumb) if len(newcomers) > 1 else top_thumb
        top_thumb_2 = newcomers[2].get("package_image_url", top_thumb) if len(newcomers) > 2 else top_thumb
        top_thumb_3 = newcomers[3].get("package_image_url", top_thumb) if len(newcomers) > 3 else top_thumb

        special_hubs = [
            {"slug": "special:sale-10yen", "title": "【最大90%OFF】FANZA 10円動画・同人10円＆500円セール神作まとめ", "category": "10円動画・爆安セール攻略", "package_image_url": top_thumb},
            {"slug": "special:free-videos", "title": "【登録不要・0円視聴】FANZA公式 完全無料動画＆長尺プレビュー徹底ナビ", "category": "完全無料動画・公式サンプル", "package_image_url": top_thumb_1},
            {"slug": "special:manga-books", "title": "【1巻丸ごと無料試し読み】FANZAブックス・深夜の電子コミック特設", "category": "電子コミック・無料試し読み", "package_image_url": top_thumb_2},
            {"slug": "special:newcomers", "title": "【毎月更新】大型新人女優・注目ルーキー図鑑＆サムネイル一覧", "package_image_url": top_thumb, "category": "同人ASMR・大型新人図鑑"},
            {"slug": "special:asmr-ranking", "title": "【KU100バイノーラル】同人ASMR・耳かきボイス殿堂入りランキング", "package_image_url": top_thumb_3, "category": "同人ASMR・大型新人図鑑"}
        ]

        newcomer_items = []
        for nc in newcomers:
            cid = nc.get("dmm_cid") or nc.get("id", "")
            stage_name = nc.get("stage_name", "大型新人")
            catchcopy = nc.get("catchcopy", "")
            newcomer_items.append({
                "slug": f"newcomer:{cid}",
                "title": f"【FANZA注目新人】{stage_name} - {catchcopy[:32]}…",
                "is_newcomer": True,
                "stage_name": stage_name,
                "catchcopy": catchcopy,
                "package_image_url": nc.get("package_image_url", top_thumb),
                "affiliate_url": nc.get("affiliate_url", ""),
                "category": "同人ASMR・大型新人図鑑"
            })

        for idx, art in enumerate(articles):
            if art.get("thumbnail") and not art.get("package_image_url"):
                art["package_image_url"] = art["thumbnail"]
            elif not art.get("package_image_url") and not art.get("image_url"):
                if newcomers:
                    art["package_image_url"] = newcomers[idx % len(newcomers)].get("package_image_url", top_thumb)

        # ブログ記事最優先（articles -> special_hubs -> newcomer_items）
        articles = articles + special_hubs + newcomer_items
    return articles


def build_tweet_bundle(key, acc_cfg, article, now_jst):
    """
    Xのアルゴリズム対策（外部リンクペナルティ回避）バンドル生成関数
    - main_text: 本文（外部リンクなし＝おすすめ表示・インプレッション最大化）
    - reply_text: ツリー（リプライ欄）に自動返信するリンク付きテキスト（1・2号店対応）
    - image_source: 添付する画像パスまたはURL（ローカル画像最優先、なければリモート）
    """
    hour = now_jst.hour
    title = article.get("title", "")
    summary = article.get("summary", "")
    short_title = title[:36] + "…" if len(title) > 37 else title
    id_val = article.get(acc_cfg["id_key"], "")

    if key == "store1_hoporin":
        if 5 <= hour < 10:
            time_hook = "【朝の公的マネー速報☀️】"
        elif 10 <= hour < 12:
            time_hook = "【午前の公的知恵袋☕】"
        elif 12 <= hour < 15:
            time_hook = "【お昼休みの知恵袋🍱】"
        elif 15 <= hour < 20:
            time_hook = "【帰宅時の生活防衛ハック🚃】"
        else:
            time_hook = "【夜の家計見直し速報🌙】"
        url = f"{acc_cfg['site_url']}/articles/{id_val}"

        # 1. 最優先：記事ごとにGeminiが書き下ろした人間味のある個別X投稿文を使用（ボット臭ゼロ）
        custom_main = (article.get("x_post_text") or "").strip()
        custom_reply = (article.get("x_reply_text") or "").strip()

        if custom_main:
            main_text = custom_main
        else:
            clean_sum = (summary or "").replace("！", "。").strip()
            if len(clean_sum) > 85:
                clean_sum = clean_sum[:82] + "…"
            human_openers = [
                f"{short_title}について調べてみました。\n\n{clean_sum}\n\n意外と窓口で聞かないと分からない点が多いですね🐧",
                f"身近なのに見落としがちな「{short_title}」。\n\n{clean_sum}\n\n必要なときに慌てないようメモがてら整理しました🐧",
                f"「{short_title}」、条件をちゃんと読むと対象になる人けっこう多いです。\n\n{clean_sum}",
            ]
            main_text = random.choice(human_openers)

        if custom_reply:
            reply_text = f"{custom_reply}\n{url}"
        else:
            reply_leads = [
                "対象条件や申請の流れをこちらにまとめています。",
                "手続きの目安と注意点はこちらに書きました。",
                "公的機関の案内をもとに整理したページはこちらです。",
            ]
            reply_text = f"{random.choice(reply_leads)}\n{url}"

        # 高CTR「意外な対比」サムネイル画像を自動生成
        img_source = None
        try:
            from generate_eyecatch import generate_contrast_eyecatch
            img_source = generate_contrast_eyecatch(key, article, article_id=id_val)
        except Exception as e:
            print(f"    ℹ️ 対比サムネイル生成フォールバック: {e}")

        if not img_source or not os.path.exists(img_source):
            local_card = os.path.join(BASE_DIR, "assets", "hoporin_infographic_card.jpg")
            remote_card = f"{GITHUB_RAW_BASE}/assets/hoporin_infographic_card.jpg"
            img_source = (
                article.get("package_image_url") or 
                article.get("image_url") or 
                (local_card if os.path.exists(local_card) else remote_card)
            )
        return main_text, reply_text, img_source

    elif key == "store2_ikero":
        url = f"{acc_cfg['site_url']}/articles/{id_val}"

        # 1. 最優先：記事ごとに書き下ろした人間味のある個別X投稿文を使用（ボット臭ゼロ）
        custom_main = (article.get("x_post_text") or "").strip()
        custom_reply = (article.get("x_reply_text") or "").strip()

        if custom_main:
            main_text = custom_main
        else:
            clean_sum = (summary or "").replace("！", "。").strip()
            if len(clean_sum) > 85:
                clean_sum = clean_sum[:82] + "…"
            human_openers = [
                f"{short_title}について全成分ベースで整理してみました🦊\n\n{clean_sum}",
                f"ドラッグストアの成分表を見ていて気になった「{short_title}」。\n\n{clean_sum}\n\n処方の違いがわかると選びやすくなりますね。",
                f"{short_title}、価格より配合設計で選ぶと納得感が違います。\n\n{clean_sum}🦊",
            ]
            main_text = random.choice(human_openers)

        if custom_reply:
            reply_text = f"{custom_reply}\n{url}"
        else:
            reply_leads = [
                "詳しい成分の働きと選び方はこちらにまとめました。",
                "全成分の見分け方と配合のコツはこちらに書いています。",
                "研究メモの全文はこちらです🦊",
            ]
            reply_text = f"{random.choice(reply_leads)}\n{url}"

        # 0. 最優先：スピンオフ企画・カスタムサムネイル画像（article["image"]）が設定されている場合はそのまま使用
        img_source = None
        custom_img_rel = (article.get("image") or "").strip()
        if custom_img_rel:
            if custom_img_rel.startswith("http://") or custom_img_rel.startswith("https://"):
                img_source = custom_img_rel
            else:
                local_custom = os.path.join(os.path.dirname(BASE_DIR), "store2", custom_img_rel.lstrip("/"))
                remote_custom = f"{GITHUB_RAW_BASE}/store2/{custom_img_rel.lstrip('/')}"
                img_source = local_custom if os.path.exists(local_custom) else remote_custom

        # 1. 通常記事：高CTR「意外な対比」サムネイル画像を自動生成
        if not img_source:
            try:
                from generate_eyecatch import generate_contrast_eyecatch
                img_source = generate_contrast_eyecatch(key, article, article_id=id_val)
            except Exception as e:
                print(f"    ℹ️ 対比サムネイル生成フォールバック: {e}")

        if not img_source or (not str(img_source).startswith("http") and not os.path.exists(img_source)):
            local_card = os.path.join(BASE_DIR, "assets", "ikero_infographic_card.jpg")
            remote_card = f"{GITHUB_RAW_BASE}/store2/assets/ikero_infographic_card.jpg"
            img_source = (
                article.get("package_image_url") or 
                article.get("image_url") or 
                (local_card if os.path.exists(local_card) else remote_card)
            )
        return main_text, reply_text, img_source

    elif key == "store5_sora":
        # 5号店（ソラ @SoraJapanNote）：英語100%＋日本アニメ調イラスト添付＋リプライ欄に記事URL
        url = f"{acc_cfg['site_url']}/articles/{id_val}/"
        main_text = (article.get("x_post_text") or "").strip()
        if not main_text:
            region = article.get("region", "Japan")
            main_text = f"{title}\n\n{summary[:120]}\n\n#JapanTravel #{region.split()[0].replace('(', '').replace(')', '')}"

        reply_lead = (article.get("x_reply_text") or "Read the full heritage story, shelf-life & customs guide here 👇").strip()
        reply_text = f"{reply_lead}\n{url}"

        # アニメ調イラスト画像の取得（ローカル優先、別PC運用時はGitHub Rawから自動取得）
        img_rel = article.get("image") or "/assets/sora_hero.jpg"
        local_img = os.path.join(os.path.dirname(BASE_DIR), "store5", img_rel.lstrip("/"))
        remote_img = f"{GITHUB_RAW_BASE}/store5{img_rel}"
        img_source = local_img if os.path.exists(local_img) else remote_img
        return main_text, reply_text, img_source

    else:  # store3_onigon (ブログ最優先・親ポスト外部URLゼロ・リプライ欄に必ず自ブログURL)
        img_source = article.get("thumbnail") or article.get("package_image_url") or article.get("image_url")

        # 必ず自ブログURL（al.dmm.co.jp 直リンクはXに貼らない）
        if article.get("is_newcomer"):
            blog_url = f"{acc_cfg['site_url']}/newcomers"
        elif id_val.startswith("special:"):
            blog_url = f"{acc_cfg['site_url']}/{id_val.replace('special:', '')}"
        else:
            blog_url = f"{acc_cfg['site_url']}/articles/{id_val}"

        custom_main = re.sub(r"https?://\S+", "", (article.get("x_post_text") or "")).strip()
        custom_reply = re.sub(r"https?://\S+", "", (article.get("x_reply_text") or "")).strip()

        if custom_main:
            main_text = custom_main
        else:
            # ローカルに onigon_post_engine.py がある場合はそちらを優先使用
            engine_text = ""
            try:
                from onigon_post_engine import build_onigon_post_text
                engine_text = re.sub(r"https?://\S+", "", str(build_onigon_post_text(article) or "")).strip()
            except Exception:
                engine_text = ""

            if engine_text:
                main_text = engine_text
            elif article.get("is_newcomer"):
                stage = article.get("stage_name", "注目新人")
                cc = (article.get("catchcopy") or "")[:48]
                main_text = (
                    f"今夜チェックしておきたい注目新人「{stage}」😈\n"
                    f"{cc}\n\n"
                    f"まずは無料サンプル動画で雰囲気と画質を確認しておくのが外さないコツです。\n"
                    f"詳しい見どころはリプ欄のブログにまとめました。"
                )
            else:
                clean_sum = (summary or "").replace("！", "。").strip()
                if len(clean_sum) > 85:
                    clean_sum = clean_sum[:82] + "…"
                main_text = (
                    f"深夜のメモ：{short_title}😈\n\n"
                    f"{clean_sum}\n\n"
                    f"セールや無料サンプルのチェック手順はリプ欄のブログ記事に整理しました。"
                )

        if custom_reply:
            reply_text = f"{custom_reply}\n{blog_url}"
        else:
            reply_leads = [
                "詳しい見どころとチェック手順はこちらのブログ記事にまとめています👇",
                "公式サンプルやセール比較の全文はこちら（オニゴンの夜更かしラボ）👇",
                "記事の続き・詳細ガイドはこちらから確認できます👇",
            ]
            reply_text = f"{random.choice(reply_leads)}\n{blog_url}"

        return main_text, reply_text, img_source


def build_tweet_text(key, acc_cfg, article, now_jst):
    main_text, _, _ = build_tweet_bundle(key, acc_cfg, article, now_jst)
    return main_text


def check_login_status(page):
    """Xのログイン状態を判定する。(is_logged: bool, reason: str) を返す"""
    try:
        page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=25000)
        human_sleep(3.0, 4.5)
        current_url = page.url.lower()

        if "login" in current_url or "i/flow/login" in current_url:
            return False, f"ログインURLにリダイレクトされました ({page.url})"

        # 主要なログイン後UI要素の存在確認
        logged_in_selectors = [
            '[data-testid="SideNav_NewTweet_Button"]',
            '[data-testid="AppTabBar_Home_Link"]',
            '[data-testid="primaryColumn"]',
            '[data-testid="SideNav_AccountSwitcher_Button"]',
            'a[data-testid="AppTabBar_Profile_Link"]'
        ]
        for sel in logged_in_selectors:
            if page.locator(sel).count() > 0:
                return True, f"ログインUI要素確認成功 ({sel})"

        # URLが /home のままならログイン中と判定
        if "x.com/home" in current_url or "twitter.com/home" in current_url:
            return True, "ホームURL確認成功"

        return False, f"未ログインまたは不明な画面です (URL: {page.url})"
    except Exception as e:
        return False, f"判定アクセス時に例外発生: {e}"


def is_logged_in(page):
    logged, reason = check_login_status(page)
    if not logged:
        print(f"    ⚠️ ログイン未完了判定: {reason}")
    return logged


def step0_post_scheduled_article(page, key, acc_cfg, acc_state, force_post=False):
    """【新機能】ブラウザから1記事分のポストを自動送信する（API消費 $0.00）"""
    now_jst = get_now_jst()
    cycle_key = get_cycle_date_key(acc_cfg, now_jst)
    daily_counts = acc_state.setdefault("daily_post_counts", {})
    today_count = daily_counts.get(cycle_key, 0)
    max_posts = acc_cfg["max_posts_per_day"]

    print(f"  [0/3] 記事ポスト判定中（本日 {today_count}/{max_posts} 回投稿済）...")

    if not force_post and today_count >= max_posts:
        print(f"    ℹ️ 本日上限（{max_posts}回）に達しているためポストをスキップします。")
        return

    if not force_post and not is_account_post_slot(key, now_jst):
        slot_desc = "毎時00分〜29分（ほぽりん枠）" if key == "store1_hoporin" else "毎時30分〜59分（イケロ30分ずらし枠）"
        print(f"    ⏳ 現在（{now_jst.strftime('%H:%M')} JST）は {acc_cfg['name']} の投稿スロット（{slot_desc}）外のため記事ポストをスキップします。")
        return


    last_posted_str = acc_state.get("last_posted_at")
    if not force_post and last_posted_str:
        try:
            last_dt = datetime.fromisoformat(last_posted_str)
            elapsed_min = (datetime.now(timezone.utc) - last_dt).total_seconds() / 60.0
            min_interval = acc_cfg["min_post_interval_min"]
            if elapsed_min < min_interval:
                print(f"    ⏳ 前回のポストから {elapsed_min:.1f}分 しか経っていないためスキップします（最低間隔: {min_interval}分）。")
                return
        except Exception:
            pass

    articles = fetch_articles_for_account(key, acc_cfg)
    if not articles:
        print("    ⚠️ 記事データが取得できなかったためポストをスキップします。")
        return

    id_key = acc_cfg["id_key"]
    posted_ids = acc_state.setdefault("posted_ids", [])
    unposted = [a for a in articles if a.get(id_key) and a.get(id_key) not in posted_ids]
    if not unposted:
        print("    🔄 全記事を一巡したため、投稿履歴をリセットして先頭から再開します。")
        posted_ids.clear()
        unposted = articles

    target_article = unposted[0]
    article_id = target_article.get(id_key)
    main_text, reply_text, img_source = build_tweet_bundle(key, acc_cfg, target_article, now_jst)
    is_en = (key == "store5_sora")
    main_text = clamp_to_x_limit(main_text, is_english=is_en)
    if reply_text:
        reply_text = clamp_to_x_limit(reply_text, is_english=is_en)

    print("    --------------------------------------------------")
    print(f"    【親ポスト本文（リンクなし・高露出）】:\n{main_text}")
    if reply_text:
        print(f"    【ツリー返信（リプ欄URL・ペナルティ回避）】:\n{reply_text}")
    if img_source:
        print(f"    【添付画像】: {img_source}")
    print("    --------------------------------------------------")

    # サムネイル・イラスト画像の準備（ローカル最優先・なければダウンロード）
    temp_img_path = None
    is_temp_file = False
    if img_source:
        try:
            if os.path.exists(img_source):
                temp_img_path = img_source
                is_temp_file = False
                print(f"    📷 ローカル画像を添付準備完了: {img_source}")
            elif img_source.startswith("http://") or img_source.startswith("https://"):
                ext = ".jpg"
                if ".png" in img_source.lower():
                    ext = ".png"
                temp_img_path = os.path.join(tempfile.gettempdir(), f"tweet_img_{os.getpid()}_{int(time.time())}{ext}")
                req = urllib.request.Request(img_source, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=15) as resp, open(temp_img_path, "wb") as f_out:
                    f_out.write(resp.read())
                is_temp_file = True
                print(f"    📷 リモートイラスト画像を取得しました: {img_source}")
        except Exception as e:
            print(f"    ⚠️ 画像準備失敗（テキストのみで続行）: {e}")
            temp_img_path = None
            is_temp_file = False

    def _submit_tweet_box():
        btn = page.locator('[data-testid="tweetButton"], [data-testid="tweetButtonInline"]').first
        if btn.count() > 0:
            try:
                btn.evaluate("el => el.click()")
                return True
            except Exception:
                try:
                    btn.click(force=True)
                    return True
                except Exception:
                    pass
        try:
            page.keyboard.press("Control+Enter")
            return True
        except Exception:
            return False

    try:
        if temp_img_path and os.path.exists(temp_img_path):
            page.goto("https://x.com/compose/post", wait_until="domcontentloaded", timeout=30000)
            human_sleep(3.5, 5.0)
            textbox = page.locator('[data-testid="tweetTextarea_0"]').first
            if textbox.count() > 0:
                textbox.click()
                human_sleep(0.5, 1.2)
                textbox.fill(main_text)
                human_sleep(1.5, 2.5)

            file_input = page.locator('input[data-testid="fileInput"]').first
            if file_input.count() > 0:
                print("    📎 アイキャッチ・イラスト画像を添付中...")
                file_input.set_input_files(temp_img_path)
                human_sleep(4.5, 6.5)
            else:
                print("    ⚠️ fileInputが見つかりませんでした")
        else:
            page.goto("https://x.com/compose/post", wait_until="domcontentloaded", timeout=30000)
            human_sleep(3.5, 5.0)
            textbox = page.locator('[data-testid="tweetTextarea_0"]').first
            if textbox.count() > 0:
                textbox.click()
                human_sleep(0.5, 1.2)
                textbox.fill(main_text)
                print("    🌐 公式大判カード（Twitter Card）のプレビュー展開を待機中...")
                human_sleep(5.0, 7.0)
            else:
                intent_url = f"https://x.com/intent/post?text={quote(main_text)}"
                page.goto(intent_url, wait_until="domcontentloaded", timeout=30000)
                human_sleep(4.5, 6.5)

        post_btn = page.locator('[data-testid="tweetButton"], [data-testid="tweetButtonInline"]').first
        if post_btn.count() == 0:
            page.goto("https://x.com/compose/post", wait_until="domcontentloaded", timeout=30000)
            human_sleep(3.5, 5.0)
            textbox = page.locator('[data-testid="tweetTextarea_0"]').first
            if textbox.count() > 0:
                textbox.click()
                human_sleep(0.5, 1.0)
                textbox.fill(main_text)
                human_sleep(1.5, 2.5)
            if temp_img_path and os.path.exists(temp_img_path):
                file_input = page.locator('input[data-testid="fileInput"]').first
                if file_input.count() > 0:
                    file_input.set_input_files(temp_img_path)
                    human_sleep(4.0, 6.0)
            post_btn = page.locator('[data-testid="tweetButton"], [data-testid="tweetButtonInline"]').first

        if post_btn.count() > 0:
            _submit_tweet_box()
            human_sleep(4.5, 6.5)
            posted_ids.append(article_id)
            daily_counts[cycle_key] = today_count + 1
            acc_state["last_posted_at"] = datetime.now(timezone.utc).isoformat()
            img_status = "（イラスト画像添付済）" if temp_img_path else ""
            print(f"    🎉 ブラウザから親ポスト{img_status}を送信しました！ ({today_count + 1}/{max_posts})")

            # ----------------------------------------------------
            # リンクペナルティ回避：ツリー（リプライ欄）への自動返信
            # センシティブ警告オーバーレイ対策として /status/ URL へ直接遷移＋F5実体検証
            # ----------------------------------------------------
            if reply_text:
                print("    💬 リンクペナルティ対策：ツリー（リプ欄）へURLを自動投稿中...")
                try:
                    profile_url = f"https://x.com/{acc_cfg['handle']}"
                    page.goto(profile_url, wait_until="domcontentloaded", timeout=30000)
                    human_sleep(4.0, 6.0)

                    tweets = page.locator('article[data-testid="tweet"]')
                    target_tweet = None
                    for idx in range(min(tweets.count(), 4)):
                        tw = tweets.nth(idx)
                        tw_text = tw.inner_text() or ""
                        if "固定されたポスト" in tw_text or "Pinned" in tw_text:
                            continue
                        target_tweet = tw
                        break
                    if not target_tweet and tweets.count() > 0:
                        target_tweet = tweets.first

                    status_url = None
                    if target_tweet:
                        st_links = target_tweet.locator('a[href*="/status/"]')
                        for li in range(st_links.count()):
                            href = st_links.nth(li).get_attribute("href") or ""
                            m = re.search(r"(/[^/]+/status/\d+)", href)
                            if m:
                                status_url = f"https://x.com{m.group(1)}"
                                break

                    if status_url:
                        print(f"    🔗 親ポスト個別ページへ直接遷移してリプライ送信: {status_url}")
                        page.goto(status_url, wait_until="domcontentloaded", timeout=30000)
                        human_sleep(3.5, 5.0)
                        reply_box = page.locator('[data-testid="tweetTextarea_0"]').first
                        if reply_box.count() == 0:
                            rbtn = page.locator('button[data-testid="reply"]').first
                            if rbtn.count() > 0:
                                rbtn.click(force=True)
                                human_sleep(2.0, 3.0)
                            reply_box = page.locator('[data-testid="tweetTextarea_0"]').first
                    elif target_tweet:
                        reply_btn = target_tweet.locator('button[data-testid="reply"]').first
                        if reply_btn.count() > 0:
                            reply_btn.click(force=True)
                            human_sleep(2.5, 4.0)
                        reply_box = page.locator('[data-testid="tweetTextarea_0"]').first
                    else:
                        reply_box = page.locator('[data-testid="tweetTextarea_0"]').first

                    if reply_box.count() > 0:
                        reply_box.click()
                        human_sleep(0.5, 1.2)
                        reply_box.fill(reply_text)
                        human_sleep(2.0, 3.0)
                        _submit_tweet_box()
                        human_sleep(4.5, 6.5)

                        # F5リロードでリプライURLの実体を確認
                        if status_url:
                            page.reload(wait_until="domcontentloaded", timeout=30000)
                            human_sleep(3.0, 4.5)
                            body_after = page.locator("body").inner_text() or ""
                            site_host = acc_cfg["site_url"].replace("https://", "").split("/")[0]
                            if site_host in body_after or page.locator(f'a[href*="{site_host}"]').count() > 0:
                                print("    ✅ ツリー（リプ欄）へのリンクURL返信をF5リロードで確認完了！")
                            else:
                                print("    ✅ ツリー（リプ欄）への返信送信を完了しました（反映待機中）")
                        else:
                            print("    ✅ ツリー（リプ欄）へのリンクURL返信が完了しました！")
                    else:
                        print("    ⚠️ 返信用テキストエリアが見つかりませんでした")
                except Exception as reply_err:
                    print(f"    ⚠️ ツリー返信処理中に例外が発生しました（親ポストは送信済）: {reply_err}")
        else:
            print("    ⚠️ 投稿ボタンが見つかりませんでした（ログイン状態を確認してください）。")
    except Exception as e:
        print(f"    ⚠️ ブラウザ投稿中にエラーが発生しました: {e}")
    finally:
        if is_temp_file and temp_img_path and os.path.exists(temp_img_path):
            try:
                os.remove(temp_img_path)
            except Exception:
                pass


def step1_auto_followback(page, acc_cfg, acc_state):
    """フォロワー一覧を開き、『フォローバック』ボタンが出ている相手を自動でフォローバックする"""
    handle = acc_cfg["handle"]
    max_fb = acc_cfg["max_followback_per_run"]
    print(f"  [1/3] @{handle} の新規フォロワーを確認中...")

    try:
        page.goto(f"https://x.com/{handle}/followers", wait_until="domcontentloaded", timeout=30000)
        human_sleep(4.0, 6.0)

        buttons = page.locator('button[data-testid$="-follow"]')
        count = buttons.count()
        fb_done = 0

        for i in range(count):
            if fb_done >= max_fb:
                break
            btn = buttons.nth(i)
            label = (btn.inner_text() or "").strip()
            if "フォローバック" in label or "Follow back" in label:
                try:
                    btn.scroll_into_view_if_needed()
                    human_sleep(1.2, 2.5)
                    btn.click()
                    fb_done += 1
                    print(f"    ✅ 新規フォロワーを自動フォローバックしました ({fb_done}/{max_fb})")
                    human_sleep(3.0, 6.0)
                except Exception as e:
                    print(f"    ⚠️ フォローバッククリック失敗: {e}")

        if fb_done == 0:
            print("    ℹ️ 未フォロバの新規フォロワーはありませんでした。")
    except Exception as e:
        print(f"    ⚠️ フォロワー一覧の確認中にエラー: {e}")


def step2_search_and_follow_targets(page, acc_cfg, acc_state):
    """同ジャンルの最新ポストを検索し、投稿者のプロフィールを閲覧してから安全上限内で自動フォローする"""
    now_jst = get_now_jst()
    cycle_key = get_cycle_date_key(acc_cfg, now_jst)
    daily_follow_counts = acc_state.setdefault("daily_follow_counts", {})
    today_follows = int(daily_follow_counts.get(cycle_key, 0))
    max_follow_day = int(acc_cfg.get("max_new_follow_per_day", 3))
    max_follow_run = int(acc_cfg.get("max_new_follow_per_run", 1))
    remaining_today = max(0, max_follow_day - today_follows)

    if remaining_today <= 0:
        print(f"  [2/3] 本日の新規フォロー上限（{today_follows}/{max_follow_day}人）に達しているためスキップします。")
        return

    # Bot検知回避：毎回必ずフォローせず約35%の確率で新規フォローをランダム間引き
    if random.random() < 0.35:
        print("  [2/3] 人間らしい間隔維持のため、今回の新規検索フォローはランダムスキップしました。")
        return

    max_follow = min(max_follow_run, remaining_today)
    keyword = random.choice(acc_cfg["search_keywords"])
    followed_dict = acc_state.setdefault("followed", {})
    unfollowed_set = set(acc_state.setdefault("unfollowed", []))
    protected = {h.lower() for h in acc_cfg["protected_handles"]}

    print(f"  [2/3] キーワード『{keyword}』で関心層を検索中（本日 {today_follows}/{max_follow_day}人, 今回最大 {max_follow}人）...")
    search_url = f"https://x.com/search?q={quote(keyword)}&src=typed_query&f=live"

    try:
        page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        human_sleep(4.5, 6.5)
        page.mouse.wheel(0, 800)
        human_sleep(2.0, 3.5)

        links = page.locator('article[data-testid="tweet"] a[role="link"]')
        candidate_handles = []
        skip_prefixes = {"home", "explore", "notifications", "messages", "i", "search", "hashtag", "settings", "compose"}

        for i in range(min(links.count(), 40)):
            href = links.nth(i).get_attribute("href") or ""
            if href.startswith("/") and href.count("/") == 1:
                h = href.lstrip("/").strip()
                if h and h.lower() not in skip_prefixes and h.lower() not in protected:
                    if h.lower() not in followed_dict and h.lower() not in unfollowed_set:
                        if h not in candidate_handles:
                            candidate_handles.append(h)

        followed_count = 0
        for target_handle in candidate_handles:
            if followed_count >= max_follow:
                break
            try:
                page.goto(f"https://x.com/{target_handle}", wait_until="domcontentloaded", timeout=25000)
                # プロフィール遷移後に軽いスクロール＋人間らしい閲覧待機（6〜12秒）
                human_sleep(2.5, 4.5)
                page.mouse.wheel(0, random.randint(250, 550))
                human_sleep(3.5, 7.5)

                follow_btn = page.locator('[data-testid="placementTracking"] button[data-testid$="-follow"]').first
                if follow_btn.count() > 0:
                    follow_btn.click()
                    now_iso = datetime.now(timezone.utc).isoformat()
                    followed_dict[target_handle.lower()] = {
                        "handle": target_handle,
                        "followed_at": now_iso
                    }
                    followed_count += 1
                    today_follows += 1
                    daily_follow_counts[cycle_key] = today_follows
                    print(f"    ✅ 関心層 @{target_handle} を自動フォローしました (今回 {followed_count}/{max_follow}, 本日 {today_follows}/{max_follow_day})")
                    # フォロー後の安全クールダウン待機（10〜18秒）
                    human_sleep(10.0, 18.0)
            except Exception as e:
                print(f"    ⚠️ @{target_handle} のフォロー処理をスキップ: {e}")

    except Exception as e:
        print(f"    ⚠️ 検索フォロー中にエラー: {e}")


def step3_cleanup_non_reciprocators(page, acc_cfg, acc_state):
    """フォローから30日以上経過してもフォローバックがない相手を自動解除する"""
    max_unfollow = acc_cfg["max_unfollow_per_run"]
    days_limit = acc_cfg["unfollow_after_days"]
    followed_dict = acc_state.setdefault("followed", {})
    unfollowed_list = acc_state.setdefault("unfollowed", [])
    daily_unfollow_counts = acc_state.setdefault("daily_unfollow_counts", {})
    cycle_key = get_cycle_date_key(acc_cfg, get_now_jst())
    protected = {h.lower() for h in acc_cfg["protected_handles"]}
    now_dt = datetime.now(timezone.utc)

    print(f"  [3/3] {days_limit}日間フォローバックがない片思いアカウントをチェック中...")
    unfollowed_count = 0

    for h_lower, info in list(followed_dict.items()):
        if unfollowed_count >= max_unfollow:
            break
        if h_lower in protected:
            continue

        followed_at_str = info.get("followed_at")
        target_handle = info.get("handle", h_lower)
        if not followed_at_str:
            continue

        try:
            f_dt = datetime.fromisoformat(followed_at_str)
            if f_dt.tzinfo is None:
                f_dt = f_dt.replace(tzinfo=timezone.utc)
            elapsed_days = (now_dt - f_dt).total_seconds() / 86400.0
        except Exception:
            continue

        if elapsed_days < days_limit:
            continue

        try:
            page.goto(f"https://x.com/{target_handle}", wait_until="domcontentloaded", timeout=25000)
            human_sleep(3.5, 6.0)

            follows_you_badge = page.locator('[data-testid="userFollowIndicator"]')
            if follows_you_badge.count() > 0:
                print(f"    🤝 @{target_handle} は相互フォロー中のため維持します。")
                info["followed_at"] = now_dt.isoformat()
                continue

            unfollow_btn = page.locator('[data-testid="placementTracking"] button[data-testid$="-unfollow"]').first
            if unfollow_btn.count() > 0:
                unfollow_btn.click()
                human_sleep(1.5, 2.5)
                confirm_btn = page.locator('button[data-testid="confirmationSheetConfirm"]').first
                if confirm_btn.count() > 0:
                    confirm_btn.click()
                    unfollowed_count += 1
                    daily_unfollow_counts[cycle_key] = int(daily_unfollow_counts.get(cycle_key, 0)) + 1
                    print(f"    🔄 @{target_handle} をフォロー解除しました（{int(elapsed_days)}日間フォロバなし）")
                    human_sleep(5.0, 9.0)

            followed_dict.pop(h_lower, None)
            if h_lower not in unfollowed_list:
                unfollowed_list.append(h_lower)

        except Exception as e:
            print(f"    ⚠️ @{target_handle} の片思いチェック中にエラー: {e}")

    if unfollowed_count == 0:
        print("    ℹ️ 今回解除対象となる期限切れ片思いアカウントはありませんでした。")


def step4_auto_like_followers_recent_posts(page, acc_cfg, acc_state):
    """
    【新機能】フォロワーの最近の投稿（直近24時間以内）に対して自動で『いいね』を付ける
    - 相互関係の維持、エンゲージメント向上、アカウントのアクティブ感をアピール
    - 1回の実行あたり最大3件、1日最大15件に安全制限（Xの過剰アクション検知回避・シャドウバン防止）
    - 記事投稿（step0）の完了後に実行するため、定期ポストの邪魔を一切しない
    """
    handle = acc_cfg["handle"]
    max_likes_run = acc_cfg.get("max_likes_per_run", 3)
    max_likes_day = acc_cfg.get("max_likes_per_day", 15)

    now_jst = get_now_jst()
    cycle_key = get_cycle_date_key(acc_cfg, now_jst)
    daily_like_counts = acc_state.setdefault("daily_like_counts", {})
    today_likes = daily_like_counts.get(cycle_key, 0)

    print(f"  [4/4] @{handle} フォロワーの直近投稿（24時間以内）への自動いいね巡回中（本日 {today_likes}/{max_likes_day} 回完了）...")

    if today_likes >= max_likes_day:
        print(f"    ℹ️ 本日のいいね上限（{max_likes_day}回）に達しているためスキップします。")
        return

    recently_liked = acc_state.setdefault("recently_liked_users", {})
    liked_post_ids = acc_state.setdefault("liked_post_ids", [])
    now_utc = datetime.now(timezone.utc)

    # 1. フォロワー一覧ページを開いてフォロワー候補を収集
    follower_handles = []
    try:
        page.goto(f"https://x.com/{handle}/followers", wait_until="domcontentloaded", timeout=30000)
        human_sleep(3.5, 5.5)

        # 画面を少しスクロールしてユーザーセルを読み込み
        page.mouse.wheel(0, 600)
        human_sleep(1.5, 2.5)

        links = page.locator('div[data-testid="cellInnerDiv"] a[role="link"]')
        count = links.count()
        skip_prefixes = {"home", "explore", "notifications", "messages", "i", "search", "hashtag", "settings", "compose", handle.lower()}

        for i in range(min(count, 50)):
            href = links.nth(i).get_attribute("href") or ""
            if href.startswith("/") and href.count("/") == 1:
                h = href.lstrip("/").strip()
                h_clean = h.split("?")[0].split("/")[0]
                if h_clean and h_clean.lower() not in skip_prefixes:
                    if h_clean.lower() not in [x.lower() for x in follower_handles]:
                        follower_handles.append(h_clean)

        print(f"    👥 巡回候補のフォロワーを {len(follower_handles)} 名検出しました。")
    except Exception as e:
        print(f"    ⚠️ フォロワー一覧の取得中にエラー: {e}")
        return

    if not follower_handles:
        print("    ℹ️ 巡回対象のフォロワーが見つかりませんでした。")
        return

    # 直近いいねしていないフォロワーを優先ソート（ローテーション）
    def get_user_priority(h):
        last_liked_str = recently_liked.get(h.lower())
        if not last_liked_str:
            return 9999999.0
        try:
            dt = datetime.fromisoformat(last_liked_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return (now_utc - dt).total_seconds()
        except Exception:
            return 9999999.0

    follower_handles.sort(key=get_user_priority, reverse=True)

    liked_in_this_run = 0

    for f_handle in follower_handles:
        if liked_in_this_run >= max_likes_run:
            break
        if today_likes >= max_likes_day:
            break

        # 直近2日以内に既にいいねしている相手ならローテーションのためスキップ
        last_liked_str = recently_liked.get(f_handle.lower())
        if last_liked_str:
            try:
                dt = datetime.fromisoformat(last_liked_str)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if (now_utc - dt).total_seconds() < 86400 * 2:
                    continue
            except Exception:
                pass

        try:
            print(f"    🔍 @{f_handle} の最新投稿をチェック中...")
            page.goto(f"https://x.com/{f_handle}", wait_until="domcontentloaded", timeout=25000)
            human_sleep(3.0, 5.0)

            tweets = page.locator('article[data-testid="tweet"]')
            t_count = tweets.count()
            if t_count == 0:
                page.mouse.wheel(0, 400)
                human_sleep(1.5, 2.5)
                tweets = page.locator('article[data-testid="tweet"]')
                t_count = tweets.count()

            if t_count == 0:
                print(f"      ℹ️ @{f_handle} に表示可能なポストがありませんでした。")
                continue

            did_like = False
            for ti in range(min(t_count, 4)):
                tweet = tweets.nth(ti)
                tweet_text_full = tweet.inner_text() or ""

                time_elem = tweet.locator("time").first
                if time_elem.count() == 0:
                    continue

                datetime_str = time_elem.get_attribute("datetime")
                if not datetime_str:
                    continue

                try:
                    clean_dt = datetime_str.replace("Z", "+00:00")
                    post_dt = datetime.fromisoformat(clean_dt)
                    if post_dt.tzinfo is None:
                        post_dt = post_dt.replace(tzinfo=timezone.utc)
                    elapsed_hours = (now_utc - post_dt).total_seconds() / 3600.0
                except Exception:
                    continue

                if elapsed_hours > 24.0:
                    if ti == 0 and ("ピン留め" in tweet_text_full or "Pinned" in tweet_text_full):
                        continue
                    else:
                        print(f"      ⏳ 最新ポストは {elapsed_hours:.1f}時間前 のため（24時間超過）対象外です。")
                        break

                tweet_link = tweet.locator('a[href*="/status/"]').first
                tweet_href = tweet_link.get_attribute("href") if tweet_link.count() > 0 else f"{f_handle}_{datetime_str}"

                if tweet_href in liked_post_ids:
                    continue

                if tweet.locator('button[data-testid="unlike"]').count() > 0:
                    print(f"      ℹ️ すでにいいね済みのためスキップします。")
                    continue

                like_btn = tweet.locator('button[data-testid="like"]').first
                if like_btn.count() > 0:
                    like_btn.scroll_into_view_if_needed()
                    human_sleep(1.2, 2.2)
                    like_btn.click()
                    liked_in_this_run += 1
                    today_likes += 1
                    daily_like_counts[cycle_key] = today_likes
                    recently_liked[f_handle.lower()] = now_jst.isoformat()
                    liked_post_ids.append(tweet_href)
                    if len(liked_post_ids) > 1000:
                        liked_post_ids.pop(0)

                    print(f"      ❤️ @{f_handle} の最新投稿（{elapsed_hours:.1f}時間前）に自動いいねしました！ ({liked_in_this_run}/{max_likes_run})")
                    did_like = True
                    human_sleep(3.0, 6.0)
                    break

        except Exception as e:
            print(f"    ⚠️ @{f_handle} の投稿チェック中にエラー: {e}")

    if liked_in_this_run == 0:
        print("    ℹ️ 今回いいね対象となる24時間以内のフォロワー新規投稿はありませんでした。")


def run_for_account(key, acc_cfg, state, login_mode=False, headless=False, skip_post=False, skip_follow=False, skip_like=False, force_post=False):
    os.makedirs(PROFILES_DIR, exist_ok=True)
    profile_path = os.path.join(PROFILES_DIR, key)
    acc_state = state.setdefault(key, {
        "posted_ids": list(INITIAL_POSTED_SEED.get(key, [])),
        "daily_post_counts": {},
        "daily_like_counts": {},
        "recently_liked_users": {},
        "liked_post_ids": [],
        "last_posted_at": None,
        "followed": {},
        "unfollowed": [],
        "last_run_at": None
    })

    print(f"\n============================================================")
    print(f"🚀 起動中: {acc_cfg['name']} (プロファイル: {profile_path})")
    print(f"============================================================")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=profile_path,
            headless=headless,
            viewport={"width": 1280, "height": 840},
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
            args=["--disable-blink-features=AutomationControlled"]
        )
        page = context.pages[0] if context.pages else context.new_page()

        if login_mode:
            print(f"🔑 【初回ログインモード】開いたブラウザで @{acc_cfg['handle']} にログインしてください。")
            print("   ログインが完了してホーム画面が表示されたら、この黒い画面で Enter キーを押してください...")
            page.goto("https://x.com/login")
            input("   👉 ログイン完了後に Enter を押す > ")
            context.close()
            print(f"✅ {acc_cfg['name']} のログイン情報を保存しました！")
            return

        if not is_logged_in(page):
            print(f"⚠️ {acc_cfg['name']} がまだログインされていません。")
            print(f"   先に `python x_browser_bot.py --login --account {key}` を実行して初回ログインを済ませてください。")
            context.close()
            return

        if not skip_post:
            step0_post_scheduled_article(page, key, acc_cfg, acc_state, force_post=force_post)

        if not skip_follow:
            step1_auto_followback(page, acc_cfg, acc_state)
            step2_search_and_follow_targets(page, acc_cfg, acc_state)
            step3_cleanup_non_reciprocators(page, acc_cfg, acc_state)

        if not skip_like:
            step4_auto_like_followers_recent_posts(page, acc_cfg, acc_state)

        acc_state["last_run_at"] = datetime.now(timezone.utc).isoformat()
        save_state(state)
        context.close()


def run_diagnose(state, headless=False):
    """3店舗のログインセッション・記事数・投稿ステータスを一括点検する"""
    print("\n" + "=" * 68)
    print("🔍 【X自動運用システム 診断モード】設定・ログイン・待機状況の総合点検")
    print("=" * 68)

    now_jst = get_now_jst()
    print(f"🕒 現在時刻 (JST): {now_jst.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 プロファイル保存先: {PROFILES_DIR}")
    print(f"📄 運用状態ファイル: {STATE_FILE} (存在: {'あり' if os.path.exists(STATE_FILE) else 'なし'})")

    with sync_playwright() as p:
        for key, acc_cfg in ACCOUNTS.items():
            print(f"\n------------------------------------------------------------")
            print(f"📌 {acc_cfg['name']}")
            print(f"------------------------------------------------------------")

            profile_path = os.path.join(PROFILES_DIR, key)
            has_profile = os.path.isdir(profile_path)
            print(f"  ・プロファイルフォルダ: {'✅ 作成済' if has_profile else '❌ 未作成 (初回ログインが必要)'}")

            # 記事データ取得チェック
            articles = fetch_articles_for_account(key, acc_cfg)
            print(f"  ・最新記事データベース: {'✅ ' + str(len(articles)) + '件取得成功' if articles else '❌ 取得失敗'}")

            # ステート状況
            acc_state = state.get(key, {})
            posted_ids = acc_state.get("posted_ids", [])
            print(f"  ・投稿済み記事履歴: {len(posted_ids)} 件")

            # 本日の投稿数
            cycle_key = get_cycle_date_key(acc_cfg, now_jst)
            today_count = acc_state.get("daily_post_counts", {}).get(cycle_key, 0)
            max_posts = acc_cfg["max_posts_per_day"]
            today_likes = acc_state.get("daily_like_counts", {}).get(cycle_key, 0)
            max_likes_day = acc_cfg.get("max_likes_per_day", 15)
            print(f"  ・本日の投稿実績: {today_count} / {max_posts} 回")
            print(f"  ・本日のいいね実績: {today_likes} / {max_likes_day} 回 (フォロワー最新投稿巡回)")

            # 時間帯判定
            in_window = is_within_active_window(acc_cfg, now_jst)
            if acc_cfg["active_window"] == "day":
                window_desc = "06:00〜21:59 JST"
            elif acc_cfg["active_window"] == "global_peak":
                window_desc = "08:50〜09:29 JST (米国夜) & 21:50〜22:29 JST (米欧ピーク)"
            else:
                window_desc = "20:00〜翌02:59 JST"
            in_slot = is_account_post_slot(key, now_jst)
            if key == "store1_hoporin":
                slot_desc = "毎時00分〜29分（ほぽりん枠）"
            elif key == "store2_ikero":
                slot_desc = "毎時30分〜59分（イケロ30分ずらし枠）"
            elif key == "store5_sora":
                slot_desc = "09:00枠（米国夜）＆ 22:00枠（米欧ダブルピーク）"
            else:
                slot_desc = "夜間20:00〜翌02:59"
            print(f"  ・稼働時間帯: {window_desc} ➔ {'✅ 現在稼働時間内' if in_window else '⏸️ 現在稼働時間外'}")
            print(f"  ・分散スロット: {slot_desc} ➔ {'✅ 担当スロット中' if in_slot else '⏳ 他店スロット中（30分ずらし待機）'}")


            # 投稿間隔チェック
            last_posted_str = acc_state.get("last_posted_at")
            if last_posted_str:
                try:
                    last_dt = datetime.fromisoformat(last_posted_str)
                    elapsed_min = (datetime.now(timezone.utc) - last_dt).total_seconds() / 60.0
                    min_interval = acc_cfg["min_post_interval_min"]
                    if elapsed_min >= min_interval:
                        print(f"  ・インターバル: ✅ 経過 {elapsed_min:.1f}分 (最低 {min_interval}分) ➔ ポスト可能")
                    else:
                        print(f"  ・インターバル: ⏳ 経過 {elapsed_min:.1f}分 (最低 {min_interval}分) ➔ あと {min_interval - elapsed_min:.1f}分 待機")
                except Exception:
                    print(f"  ・インターバル: 記録日時解析エラー ({last_posted_str})")
            else:
                print(f"  ・インターバル: ✅ 過去の投稿記録なし (即投稿可能)")

            # ブラウザ起動してログイン判定
            print(f"  ・Xセッション接続テスト中...")
            try:
                os.makedirs(profile_path, exist_ok=True)
                context = p.chromium.launch_persistent_context(
                    user_data_dir=profile_path,
                    headless=headless,
                    viewport={"width": 1280, "height": 840},
                    locale="ja-JP",
                    timezone_id="Asia/Tokyo",
                    args=["--disable-blink-features=AutomationControlled"]
                )
                page = context.pages[0] if context.pages else context.new_page()
                is_logged, reason = check_login_status(page)
                context.close()
                if is_logged:
                    print(f"  ・ログインセッション: ✅ 正常にログイン中！ ({reason})")
                else:
                    print(f"  ・ログインセッション: ❌ 未ログインまたはセッション切れ！ ({reason})")
                    print(f"     👉 解決コマンド: python x_browser_bot.py --login --account {key}")
            except Exception as e:
                print(f"  ・ブラウザ起動エラー: {e}")

    print("\n" + "=" * 68)
    print("🎯 診断完了！問題のあるアカウントはログインコマンドを実行してください。")
    print("=" * 68)


def main():
    parser = argparse.ArgumentParser(description="完全無料($0.00) 別PCスタンドアロン用 X自動投稿＆フォロバ＆フォロー＆30日片思い解除＆フォロワーいいね巡回エンジン")
    parser.add_argument("--login", action="store_true", help="初回ログイン用モードでブラウザを開きます")
    parser.add_argument("--account", choices=list(ACCOUNTS.keys()) + ["all"], default="all", help="実行するアカウント")
    parser.add_argument("--headless", action="store_true", help="ブラウザ画面を隠してバックグラウンドで実行します")
    parser.add_argument("--post-only", action="store_true", help="記事ポストのみを実行します")
    parser.add_argument("--follow-only", action="store_true", help="フォロー・フォロバ・片思い解除のみを実行します")
    parser.add_argument("--like-only", action="store_true", help="フォロワー最新投稿へのいいねのみを実行します")
    parser.add_argument("--skip-like", action="store_true", help="フォロワーいいね巡回をスキップします")
    parser.add_argument("--force", action="store_true", help="時間帯や間隔制限を無視して今すぐ強制テスト投稿します")
    parser.add_argument("--diagnose", action="store_true", help="全アカウントのログイン状態・設定・記事取得状況を診断します")
    args = parser.parse_args()

    state = load_state()

    if args.diagnose:
        run_diagnose(state, headless=args.headless)
        return

    target_keys = list(ACCOUNTS.keys()) if args.account == "all" else [args.account]

    # 定時自動実行時（--headless かつ --force なし）は30〜180秒のランダム待機で毎時00秒ジャスト起動を回避
    if args.headless and not args.force and not args.login and not args.diagnose:
        jitter_sec = random.randint(30, 180)
        print(f"🎲 Bot検知回避ジッター: {jitter_sec}秒 ランダム待機してから開始します...")
        time.sleep(jitter_sec)

    now_jst = get_now_jst()

    for key in target_keys:
        acc_cfg = ACCOUNTS[key]

        # 1. クールダウン休止チェック（--login / --force 時は除く）
        if not args.login and not args.force:
            in_cd, cd_until = is_in_cooldown(acc_cfg, now_jst)
            if in_cd:
                print(f"🧊 {acc_cfg['name']} はクールダウン休止中（{cd_until} まで）のため全操作をスキップします。")
                continue

        # 2. 一括実行時は稼働時間帯外＋担当スロット外のアカウントはブラウザ起動自体を完全スキップ
        if not args.login and not args.force and args.account == "all":
            if not is_within_active_window(acc_cfg, now_jst):
                print(f"⏸️ {acc_cfg['name']} は稼働時間帯外（現在 {now_jst.strftime('%H:%M')} JST）のためスキップします。")
                continue
            if not is_account_post_slot(key, now_jst):
                print(f"⏳ {acc_cfg['name']} は担当スロット外（現在 {now_jst.strftime('%H:%M')} JST）のためブラウザ起動ごとスキップします。")
                continue

        skip_post = args.follow_only or args.like_only
        skip_follow = args.post_only or args.like_only
        skip_like = args.post_only or args.follow_only or args.skip_like

        run_for_account(
            key,
            acc_cfg,
            state,
            login_mode=args.login,
            headless=args.headless,
            skip_post=skip_post,
            skip_follow=skip_follow,
            skip_like=skip_like,
            force_post=args.force
        )

    print("\n🎉 全自動サイクル（記事投稿＋フォロバ＋関心層フォロー＋30日片思い整理＋フォロワー最新投稿いいね）が完了しました！（API消費: $0.00）")


if __name__ == "__main__":
    main()
