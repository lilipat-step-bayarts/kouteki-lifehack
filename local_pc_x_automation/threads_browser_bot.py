#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
local_pc_x_automation/threads_browser_bot.py
【完全無料 $0.00・Facebookアカウント不要・Meta API不使用】
5号店ソラ（@sorajapannote）専用 ローカルPC Playwright Threads自動投稿エンジン

■ 特徴
- FacebookアカウントやMeta for Developers登録は一切不要！
  Instagram/Threadsアカウント（@sorajapannote）でChromeに1回ログインするだけで自動投稿できます。
- 専用Chromeプロファイル（browser_profiles/threads_store5_sora）を使用するため、
  X用プロファイル（store1〜store5）とは完全に分離され、干渉ゼロです。
- GitHub Rawから最新の store5/articles/articles.json を自動取得するため、
  新記事が増えるたびに自動で未投稿記事をピックアップします。
- 親投稿は「記事固有の画像＋会話調の自然な英語（URLなし・ハッシュタグなし）」、
  ツリー2投稿目（Add to thread / スレッドに追加）に「ブログ記事URL」を自然に添えます。
- 重複投稿防止・1日最大2投稿（09:15 JST / 22:15 JST）・画像ループゼロを厳守します。
"""

import argparse
import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILES_DIR = os.path.join(BASE_DIR, "browser_profiles")
PROFILE_PATH = os.path.join(PROFILES_DIR, "threads_store5_sora")
STATE_FILE = os.path.join(BASE_DIR, "local_threads_state.json")
IMAGE_CACHE_DIR = os.path.join(BASE_DIR, "cache", "threads_images")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
ANALYTICS_DIR = os.path.join(BASE_DIR, "analytics")
THREADS_ANALYTICS_JSON = os.path.join(ANALYTICS_DIR, "threads_analytics.json")
WEEKLY_CONFIG_PATH = os.path.join(BASE_DIR, "weekly_report_config.json")

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/lilipat-step-bayarts/kouteki-lifehack/main"
REMOTE_ARTICLES_URL = f"{GITHUB_RAW_BASE}/store5/articles/articles.json"
LOCAL_ARTICLES_FALLBACK = os.path.join(os.path.dirname(BASE_DIR), "store5", "articles", "articles.json")

SITE_URL = "https://sora.lilipat-cosme-bayarts.com"
THREADS_HANDLE = "sorajapannote"
THREADS_BASE_URL = "https://www.threads.com"

MAX_POSTS_PER_DAY = 2
MIN_POST_INTERVAL_MIN = 300  # 朝09:15枠と夜22:15枠の間隔ガード（5時間）

JST = timezone(timedelta(hours=9))

# 既存のx_post_textに疑問形が無い場合のみ添える自然な英語の問いかけバリエーション
CONVERSATIONAL_ENDINGS = {
    "souvenir": [
        "Have you ever spotted one of these in Japan, or would you pick one up as a keepsake?",
        "Which local Japanese craft or souvenir has caught your eye the most?",
        "Would you bring this home in your suitcase, or keep it as a memory from the trip?",
    ],
    "konbini": [
        "What is the very first Japanese konbini snack you always grab?",
        "Have you tried this at a Japanese convenience store yet?",
        "Team savory or team sweet when it comes to Japanese konbini runs?",
    ],
    "etiquette": [
        "Did you already know this little Japan travel detail before your trip?",
        "What Japanese local custom surprised you the most on your first visit?",
        "Is there any Japan etiquette rule you're still curious about?",
    ],
    "default": [
        "Have you noticed this in Japan before, or is it on your next trip list?",
        "Would you add this to your Japan itinerary?",
        "What small everyday detail in Japan made your trip unforgettable?",
    ],
}


def human_sleep(min_sec=1.5, max_sec=3.5):
    time.sleep(random.uniform(min_sec, max_sec))


def get_now_jst():
    return datetime.now(JST)


def is_within_active_window(now_jst):
    """
    欧米Threadsゴールデンタイム（Xの09:00/22:00枠から15分ずらし）:
    - 朝枠: 09:00〜09:59 JST（米国夜ピーク）
    - 夜枠: 22:00〜22:59 JST（欧州昼〜米国朝ダブルピーク）
    """
    h = now_jst.hour
    return h in (9, 22)


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                data.setdefault("posted_slugs", [])
                data.setdefault("daily_post_counts", {})
                data.setdefault("last_posted_at", None)
                data.setdefault("history", [])
                return data
        except Exception:
            pass
    return {
        "posted_slugs": [],
        "daily_post_counts": {},
        "last_posted_at": None,
        "history": [],
    }


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def fetch_store5_articles():
    """GitHub Rawから最新のStore 5記事一覧を取得（オフライン時はローカルをフォールバック参照）"""
    try:
        req = urllib.request.Request(
            REMOTE_ARTICLES_URL,
            headers={"User-Agent": "LocalThreadsBrowserBot/1.0", "Cache-Control": "no-cache"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  ℹ️ GitHub取得失敗のためローカルキャッシュを確認します: {e}")
        if os.path.exists(LOCAL_ARTICLES_FALLBACK):
            try:
                with open(LOCAL_ARTICLES_FALLBACK, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as le:
                print(f"  ⚠️ ローカル記事JSONの読み込み失敗: {le}")
    return []


def build_threads_copy(article):
    """
    Threads向けの人間味あふれる英語投稿文＆自動リプライ文を構築
    - 親投稿: URLなし・ハッシュタグなし・会話調の自然な英語（最大480文字）
    - リプライ: ブログ記事URLを自然に添える
    """
    slug = article["slug"]
    article_url = f"{SITE_URL}/articles/{slug}/"
    img_rel = (article.get("image") or "/assets/sora_hero.jpg").strip()
    image_url = img_rel if img_rel.startswith("http") else f"{SITE_URL}{img_rel}"
    cat = (article.get("category") or "default").strip().lower()

    raw_main = (article.get("threads_post_text") or "").strip()
    if not raw_main:
        base = (article.get("x_post_text") or "").strip()
        base = re.sub(r"#\S+", "", base)
        base = re.sub(r"https?://\S+", "", base)
        base = re.sub(r"\n{3,}", "\n\n", base).strip()
        if base:
            if "?" not in base[-120:]:
                endings = CONVERSATIONAL_ENDINGS.get(cat, CONVERSATIONAL_ENDINGS["default"])
                base = f"{base}\n\n{random.choice(endings)}"
            raw_main = base
        else:
            title = (article.get("title") or "").strip()
            subtitle = (article.get("subtitle") or article.get("summary") or "").strip()
            endings = CONVERSATIONAL_ENDINGS.get(cat, CONVERSATIONAL_ENDINGS["default"])
            raw_main = f"{title}\n\n{subtitle}\n\n{random.choice(endings)}"

    # URLと余計なハッシュタグを確実に除去
    main_text = re.sub(r"https?://\S+", "", raw_main)
    main_text = re.sub(r"(?<!\w)#\w+", "", main_text)
    main_text = re.sub(r"[ \t]+\n", "\n", main_text).strip()
    if len(main_text) > 480:
        main_text = main_text[:477].rstrip() + "..."

    reply_lead = (
        article.get("threads_reply_text")
        or article.get("x_reply_text")
        or "If you're planning a trip to Japan soon, I put the full local notes and practical tips here:"
    ).strip()
    reply_lead = re.sub(r"https?://\S+", "", reply_lead).strip()
    reply_text = f"{reply_lead}\n{article_url}"

    topic_tag = "Japanese Food" if cat == "konbini" else "Japan Travel"
    return main_text, reply_text, image_url, img_rel, topic_tag


def download_article_image(image_url, img_rel, slug):
    """記事固有の画像をローカルキャッシュへダウンロードしてパスを返す"""
    os.makedirs(IMAGE_CACHE_DIR, exist_ok=True)
    ext = os.path.splitext(img_rel.split("?")[0])[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]", "_", slug)[:60]
    local_path = os.path.join(IMAGE_CACHE_DIR, f"{safe_slug}{ext}")

    if os.path.exists(local_path) and os.path.getsize(local_path) > 4000:
        return local_path

    candidate_urls = [image_url]
    if img_rel.startswith("/assets/"):
        candidate_urls.append(f"{GITHUB_RAW_BASE}/store5{img_rel}")

    for url in candidate_urls:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = resp.read()
                if len(data) > 4000:
                    with open(local_path, "wb") as f:
                        f.write(data)
                    print(f"  🖼️ 記事固有画像をダウンロード完了: {os.path.basename(local_path)} ({len(data)//1024}KB)")
                    return local_path
        except Exception as e:
            print(f"  ⚠️ 画像取得試行失敗 ({url}): {e}")

    # ローカルリポジトリ直下フォールバック
    if img_rel.startswith("/assets/"):
        repo_local = os.path.join(os.path.dirname(BASE_DIR), "store5", img_rel.lstrip("/"))
        if os.path.exists(repo_local) and os.path.getsize(repo_local) > 4000:
            return repo_local

    return None


def save_debug_screenshot(page, prefix="threads_error"):
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        ts = get_now_jst().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(LOGS_DIR, f"{prefix}_{ts}.png")
        page.screenshot(path=path, full_page=False)
        print(f"  📸 診断スクリーンショットを保存しました: {path}")
    except Exception:
        pass


def check_threads_login_status(page):
    """Threads Webへのログイン状態をチェックする"""
    try:
        page.goto(THREADS_BASE_URL, wait_until="domcontentloaded", timeout=35000)
        human_sleep(3.5, 5.0)
        cur_url = page.url.lower()
        if "/login" in cur_url or "instagram.com/accounts/login" in cur_url:
            return False, f"ログイン画面へリダイレクト ({page.url})"

        # ログイン済みシグナル（日本語UI・英語UI両対応）
        logged_in_selectors = [
            f'a[href="/@{THREADS_HANDLE}"]',
            f'a[href*="/@{THREADS_HANDLE}"]',
            'svg[aria-label="Create"]',
            'svg[aria-label="作成"]',
            '[aria-label="Create"]',
            '[aria-label="作成"]',
            'svg[aria-label="Activity"]',
            'svg[aria-label="アクティビティ"]',
            'svg[aria-label="Profile"]',
            'svg[aria-label="プロフィール"]',
            'div[role="button"]:has-text("Post")',
            'div[role="button"]:has-text("投稿")',
        ]
        for sel in logged_in_selectors:
            try:
                if page.locator(sel).count() > 0:
                    return True, f"ログイン確認OK ({sel})"
            except Exception:
                pass

        # 未ログインボタンしか見えない場合
        login_btns = page.locator(
            'a[href*="/login"], button:has-text("Log in"), button:has-text("ログイン"), '
            'div[role="button"]:has-text("Log in"), div[role="button"]:has-text("ログイン")'
        )
        if login_btns.count() > 0:
            return False, "未ログイン状態（ログインボタンが表示されています）"

        return False, f"ログイン状態を確認できませんでした ({page.url})"
    except Exception as e:
        return False, f"接続エラー: {e}"


def open_threads_composer(page):
    """新規スレッド投稿モーダルを開く（英語UI・日本語UI両対応）"""
    # ホームへ移動
    if THREADS_BASE_URL not in page.url or "/@" in page.url:
        page.goto(THREADS_BASE_URL, wait_until="domcontentloaded", timeout=35000)
        human_sleep(3.0, 4.5)

    # すでにコンポーザーのテキスト欄が見えているか確認
    dialog_textbox = page.locator('div[role="dialog"] div[contenteditable="true"][role="textbox"]')
    if dialog_textbox.count() > 0:
        return True

    # 1. ナビバーの「作成 / Create」ボタンまたはホーム上部の「Post / 投稿 / What's new?」をクリック
    trigger_selectors = [
        'div[role="button"]:has(svg[aria-label="Create"])',
        'div[role="button"]:has(svg[aria-label="作成"])',
        'a[role="link"]:has(svg[aria-label="Create"])',
        'a[role="link"]:has(svg[aria-label="作成"])',
        'svg[aria-label="Create"]',
        'svg[aria-label="作成"]',
        'div[role="button"]:has-text("What\'s new?")',
        'div[role="button"]:has-text("Start a thread")',
        'div[role="button"]:has-text("新しいスレッド")',
        'div[role="button"]:has-text("今なにしてる")',
        'div[role="button"]:has-text("スレッドを開始")',
        'div[role="button"]:has-text("Post")',
        'div[role="button"]:has-text("投稿")',
    ]

    for sel in trigger_selectors:
        try:
            loc = page.locator(sel)
            if loc.count() > 0:
                target = loc.first
                if target.is_visible():
                    target.click()
                    human_sleep(1.8, 3.0)
                    if page.locator('div[contenteditable="true"][role="textbox"]').count() > 0:
                        return True
        except Exception:
            continue

    # フォールバック: ページ上の任意のtextboxが開いていればそれを使う
    return page.locator('div[contenteditable="true"][role="textbox"]').count() > 0


def attach_image_in_composer(page, scope, image_path):
    """コンポーザー内に記事固有画像を添付する"""
    if not image_path or not os.path.exists(image_path):
        print("  ⚠️ 添付用のローカル画像が見つからないためテキストのみで進行します。")
        return False

    # 方法1: 隠し input[type="file"] へ直接セット（最も確実）
    file_inputs = scope.locator('input[type="file"]')
    if file_inputs.count() == 0:
        file_inputs = page.locator('input[type="file"]')

    if file_inputs.count() > 0:
        try:
            file_inputs.first.set_input_files(image_path)
            human_sleep(3.5, 5.5)
            print("  🖼️ 画像の添付に成功しました（直接アップロード）")
            return True
        except Exception as e:
            print(f"  ℹ️ 直接アップロード失敗のためボタン経由で再試行します: {e}")

    # 方法2: メディア添付アイコン経由の file chooser
    media_btn_selectors = [
        'svg[aria-label="Attach media"]',
        'svg[aria-label="メディアを添付"]',
        '[aria-label="Attach media"]',
        '[aria-label="メディアを添付"]',
        'svg[aria-label="Add image"]',
        'svg[aria-label="画像を追加"]',
    ]
    for sel in media_btn_selectors:
        try:
            btn = scope.locator(sel)
            if btn.count() > 0 and btn.first.is_visible():
                with page.expect_file_chooser(timeout=8000) as fc_info:
                    btn.first.click()
                fc_info.value.set_files(image_path)
                human_sleep(3.5, 5.5)
                print(f"  🖼️ 画像の添付に成功しました（chooser: {sel}）")
                return True
        except Exception:
            continue

    print("  ⚠️ 画像添付UIが見つかりませんでした（テキストのみで続行します）")
    return False


def try_set_topic_tag(scope, topic_tag):
    """Threadsのトピックタグ入力欄があれば任意で入力する（失敗しても投稿を妨げない）"""
    if not topic_tag:
        return False
    topic_selectors = [
        'input[placeholder*="Add a topic"]',
        'input[placeholder*="トピックを追加"]',
        'input[aria-label*="topic"]',
        'input[aria-label*="トピック"]',
    ]
    for sel in topic_selectors:
        try:
            inp = scope.locator(sel)
            if inp.count() > 0 and inp.first.is_visible():
                inp.first.click()
                human_sleep(0.4, 0.8)
                inp.first.fill(topic_tag)
                human_sleep(0.8, 1.4)
                inp.first.press("Enter")
                human_sleep(0.6, 1.0)
                print(f"  🏷️ トピックタグを設定しました: {topic_tag}")
                return True
        except Exception:
            continue
    return False


def click_post_button(scope, page):
    """モーダル・返信欄内の「投稿 / Post」ボタンを探してクリックする"""
    patterns = [
        (scope, re.compile(r"^(Post|投稿)$")),
        (page, re.compile(r"^(Post|投稿)$")),
        (scope, re.compile(r"^(Reply|返信)$")),
    ]
    for container, pat in patterns:
        candidates = [
            container.locator('div[role="button"]').filter(has_text=pat),
            container.locator('button').filter(has_text=pat),
        ]
        for loc in candidates:
            cnt = loc.count()
            if cnt > 0:
                for idx in range(cnt - 1, -1, -1):
                    btn = loc.nth(idx)
                    try:
                        btn.scroll_into_view_if_needed()
                        if not btn.is_visible():
                            continue
                        aria_disabled = (btn.get_attribute("aria-disabled") or "").lower()
                        if aria_disabled == "true":
                            continue
                        btn.click()
                        return True
                    except Exception:
                        continue
    return False


def find_latest_post_url(page):
    """プロフィールページから最新投稿の個別URL (https://www.threads.com/@handle/post/XXXX) を取得"""
    profile_url = f"{THREADS_BASE_URL}/@{THREADS_HANDLE}"
    page.goto(profile_url, wait_until="domcontentloaded", timeout=35000)
    human_sleep(3.5, 5.0)

    # 下に少しスクロールして投稿カードが確実に描画されるようにする
    page.mouse.wheel(0, 350)
    human_sleep(1.0, 1.8)

    links = page.locator(f'a[href*="/@{THREADS_HANDLE}/post/"]')
    cnt = links.count()
    for i in range(cnt):
        href = (links.nth(i).get_attribute("href") or "").strip()
        m = re.search(rf"/@{re.escape(THREADS_HANDLE)}/post/([A-Za-z0-9_-]+)", href, re.IGNORECASE)
        if m:
            post_id = m.group(1)
            return f"{THREADS_BASE_URL}/@{THREADS_HANDLE}/post/{post_id}"
    return None


def _find_visible_editor(scope, page):
    """ThreadsのLexical/contenteditable入力欄を確実に検出する"""
    editor_selectors = [
        'div[role="dialog"] div[contenteditable="true"][role="textbox"]',
        'div[role="dialog"] div[data-lexical-editor="true"]',
        'div[role="dialog"] [contenteditable="true"]',
        'div[contenteditable="true"][role="textbox"]',
        'div[data-lexical-editor="true"]',
        '[contenteditable="true"]',
        'textarea',
    ]
    for container in (scope, page):
        for sel in editor_selectors:
            try:
                loc = container.locator(sel)
                cnt = loc.count()
                if cnt > 0:
                    for idx in range(cnt - 1, -1, -1):
                        el = loc.nth(idx)
                        if el.is_visible():
                            return el
            except Exception:
                continue
    return None


def _click_reply_trigger_via_dom(page):
    """SVGのaria-label・内包<title>・返信プレースホルダーをDOM横断検索してクリック"""
    try:
        return page.evaluate(
            """(handle) => {
                const keywords = [
                    handle + 'に返信',
                    'reply to ' + handle,
                    '返信',
                    'reply',
                    'comment',
                    'コメント'
                ].map(s => s.toLowerCase());

                // 1. まず下部の「sorajapannoteに返信...」バーを探す
                const allEls = Array.from(document.querySelectorAll('div, span, p, button, textarea, input'));
                for (const el of allEls) {
                    const txt = (el.innerText || el.textContent || '').trim().toLowerCase();
                    const ph = (el.getAttribute('placeholder') || el.getAttribute('aria-placeholder') || el.getAttribute('aria-label') || '').trim().toLowerCase();
                    if ((txt && (txt.includes(handle.toLowerCase() + 'に返信') || txt.includes('reply to ' + handle.toLowerCase()))) ||
                        (ph && (ph.includes(handle.toLowerCase() + 'に返信') || ph.includes('reply to ' + handle.toLowerCase())))) {
                        const rect = el.getBoundingClientRect();
                        if (rect.width > 0 && rect.height > 0) {
                            const clickable = el.closest('[role="button"], button') || el;
                            clickable.scrollIntoView({block: 'center'});
                            clickable.click();
                            return 'reply-bar:' + (txt || ph).slice(0, 40);
                        }
                    }
                }

                // 2. 次にSVGのaria-labelまたは子要素<title>が「返信 / Reply」のアイコンボタンを探す
                const svgs = Array.from(document.querySelectorAll('svg'));
                for (const svg of svgs) {
                    const aria = (svg.getAttribute('aria-label') || '').trim().toLowerCase();
                    const titleEl = svg.querySelector('title');
                    const titleTxt = titleEl ? (titleEl.textContent || '').trim().toLowerCase() : '';
                    const label = aria || titleTxt;
                    if (label === '返信' || label === 'reply' || label === 'コメント' || label === 'comment') {
                        const btn = svg.closest('[role="button"], button') || svg.parentElement;
                        if (btn) {
                            const rect = btn.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                btn.scrollIntoView({block: 'center'});
                                btn.click();
                                return 'svg-btn:' + label;
                            }
                        }
                    }
                }
                return null;
            }""",
            THREADS_HANDLE,
        )
    except Exception:
        return None


def _page_has_reply_url(page, expected_url_fragment="sora.lilipat-cosme-bayarts.com"):
    """返信エリアまでスクロールして、本文テキストまたはa[href]（Threadsリダイレクト含む）にブログURLがあるか確認"""
    try:
        page.mouse.wheel(0, 700)
        human_sleep(1.5, 2.2)
        found = page.evaluate(
            """(frag) => {
                const body = (document.body && document.body.innerText) ? document.body.innerText : '';
                if (body.includes(frag)) return true;
                const links = Array.from(document.querySelectorAll('a[href]'));
                for (const a of links) {
                    const href = a.getAttribute('href') || '';
                    const decoded = (() => { try { return decodeURIComponent(href); } catch (e) { return href; } })();
                    if (href.includes(frag) || decoded.includes(frag)) return true;
                }
                return false;
            }""",
            expected_url_fragment,
        )
        return bool(found)
    except Exception:
        return False


def verify_and_ensure_reply_on_latest_post(page, reply_text, expected_url_fragment="sora.lilipat-cosme-bayarts.com"):
    """
    公開済みの最新投稿ページを開き、ブログURLの返信が付いているか検証する。
    付いていなければ投稿ページの返信欄（『sorajapannoteに返信...』または吹き出しボタン）から自動で返信を追加・検証する。
    """
    try:
        post_url = find_latest_post_url(page)
        if not post_url:
            save_debug_screenshot(page, "threads_latest_post_not_found")
            print("  ⚠️ プロフィールから最新投稿URLを見つけられませんでした。")
            return False

        print(f"  🔎 最新投稿ページで返信有無を確認中: {post_url}")
        page.goto(post_url, wait_until="domcontentloaded", timeout=35000)
        human_sleep(3.5, 5.0)

        if _page_has_reply_url(page, expected_url_fragment):
            print("  ✅ 返信（ブログ記事URL）がすでに付いていることを確認しました！")
            return True

        print("  💬 返信がまだ付いていないため、投稿ページからブログURLリプライを追加します...")

        # 1. すでに編集欄が見えているか、または返信バー／吹き出しアイコンをクリックして開く
        editor = _find_visible_editor(page, page)
        if editor is None:
            dom_hit = _click_reply_trigger_via_dom(page)
            if dom_hit:
                print(f"  🖱️ 返信トリガーをクリックしました ({dom_hit})")
                human_sleep(2.0, 3.2)
                dialogs = page.locator('div[role="dialog"]')
                scope_try = dialogs.last if dialogs.count() > 0 else page
                editor = _find_visible_editor(scope_try, page)

        if editor is None:
            # Playwrightロケータでも再試行
            reply_triggers = [
                page.locator('svg:has(title:text-is("返信"))'),
                page.locator('svg:has(title:text-is("Reply"))'),
                page.locator('[aria-placeholder*="に返信"], [aria-placeholder*="Reply"]'),
                page.locator('[placeholder*="に返信"], [placeholder*="Reply"]'),
                page.locator('div[role="button"]:has(svg[aria-label="返信"])'),
                page.locator('div[role="button"]:has(svg[aria-label="Reply"])'),
            ]
            for loc in reply_triggers:
                try:
                    if loc.count() > 0:
                        target = loc.first
                        target.scroll_into_view_if_needed()
                        human_sleep(0.5, 1.0)
                        target.click(force=True)
                        human_sleep(2.0, 3.2)
                        dialogs = page.locator('div[role="dialog"]')
                        scope_try = dialogs.last if dialogs.count() > 0 else page
                        editor = _find_visible_editor(scope_try, page)
                        if editor is not None:
                            break
                except Exception:
                    continue

        if editor is None:
            save_debug_screenshot(page, "threads_reply_box_not_found")
            try:
                debug_labels = page.evaluate(
                    """() => {
                        const out = [];
                        document.querySelectorAll('svg').forEach(s => {
                            const a = s.getAttribute('aria-label');
                            const t = s.querySelector('title')?.textContent;
                            if (a || t) out.push((a || '') + '|' + (t || ''));
                        });
                        return out.slice(0, 20);
                    }"""
                )
                print(f"  ℹ️ ページ内SVGラベル一覧: {debug_labels}")
            except Exception:
                pass
            print("  ⚠️ 返信入力欄を開けませんでした。")
            return False

        # 2. 返信モーダルまたはインライン返信欄のテキストボックスに入力
        dialogs = page.locator('div[role="dialog"]')
        scope = dialogs.last if dialogs.count() > 0 else page
        editor.scroll_into_view_if_needed()
        editor.click()
        human_sleep(0.6, 1.2)
        page.keyboard.insert_text(reply_text)
        human_sleep(1.5, 2.5)
        print("  ✍️ リプライ本文（ブログURL）を入力しました。")

        # 3. 「投稿 / Post」ボタンをクリック
        if not click_post_button(scope, page):
            save_debug_screenshot(page, "threads_reply_post_btn_not_found")
            print("  ⚠️ 返信の「投稿 / Post」ボタンが見つかりませんでした。")
            return False

        print("  🚀 返信ボタンをクリックしました。反映を待機中...")
        human_sleep(5.0, 7.5)

        # 4. ページを再読み込み＆スクロールして実際にブログURLが返信に載ったか最終確認
        page.goto(post_url, wait_until="domcontentloaded", timeout=35000)
        human_sleep(3.5, 5.0)
        if _page_has_reply_url(page, expected_url_fragment):
            print("  🎉 返信（ブログ記事URL）の公開を画面上で確認しました！")
            return True

        save_debug_screenshot(page, "threads_reply_verify_failed")
        print("  ⚠️ 返信送信後の画面にURLが表示されませんでした（スクショを確認してください）。")
        return False
    except Exception as e:
        save_debug_screenshot(page, "threads_reply_exception")
        print(f"  ⚠️ 返信確認・追加処理でエラー: {e}")
        return False


def post_thread_with_image_and_reply(page, main_text, reply_text, image_path, topic_tag):
    """
    Threads Web上で親投稿（画像付き・URLなし）＋ツリー2投稿目（ブログ記事URL）を自動公開する
    - まずコンポーザー内で「スレッドに追加 / スレッドを追加 / Add to thread」を試行（画像添付前のコンパクト状態で押すため成功率高）
    - さらに公開後、最新投稿ページを必ず開き、ブログURL返信が付いていなければ自動補完する自己修復設計
    """
    if not open_threads_composer(page):
        save_debug_screenshot(page, "threads_composer_not_found")
        raise RuntimeError("Threadsの新規投稿モーダルを開けませんでした。")

    human_sleep(1.2, 2.2)
    dialogs = page.locator('div[role="dialog"]')
    scope = dialogs.last if dialogs.count() > 0 else page

    # 1. 親投稿テキスト入力
    textboxes = scope.locator('div[contenteditable="true"][role="textbox"]')
    if textboxes.count() == 0:
        save_debug_screenshot(page, "threads_textbox_not_found")
        raise RuntimeError("投稿テキスト欄が見つかりませんでした。")

    first_box = textboxes.first
    first_box.click()
    human_sleep(0.6, 1.2)
    page.keyboard.insert_text(main_text)
    human_sleep(1.5, 2.5)
    print("  ✍️ 親投稿テキストを入力しました。")

    # 2. トピックタグ設定（任意・失敗しても続行）
    try_set_topic_tag(scope, topic_tag)

    # 3. 画像を貼る前のコンパクトな状態で「スレッドに追加 / スレッドを追加 / Add to thread」を試行
    added_reply_inline = False
    add_thread_pattern = re.compile(r"(Add to thread|スレッド[にを]追加|返信を追加)", re.IGNORECASE)
    add_candidates = [
        scope.locator('div[role="button"]').filter(has_text=add_thread_pattern),
        scope.locator('button').filter(has_text=add_thread_pattern),
        scope.get_by_text(add_thread_pattern),
    ]
    for loc in add_candidates:
        try:
            if loc.count() > 0:
                btn = loc.first
                btn.scroll_into_view_if_needed()
                human_sleep(0.5, 1.0)
                btn.click()
                human_sleep(1.5, 2.5)
                new_boxes = scope.locator('div[contenteditable="true"][role="textbox"]')
                if new_boxes.count() >= 2:
                    second_box = new_boxes.nth(1)
                    second_box.scroll_into_view_if_needed()
                    second_box.click()
                    human_sleep(0.6, 1.2)
                    page.keyboard.insert_text(reply_text)
                    human_sleep(1.5, 2.5)
                    added_reply_inline = True
                    print("  💬 スレッド2投稿目（ブログ記事URL）を入力しました！")
                    break
        except Exception:
            continue

    # 4. 親投稿（1つ目の枠の input[type="file"]）へ記事固有画像を添付
    attach_image_in_composer(page, scope, image_path)

    # 5. 「投稿 / Post」ボタンをクリック
    human_sleep(2.0, 3.5)
    if not click_post_button(scope, page):
        save_debug_screenshot(page, "threads_post_btn_not_found")
        raise RuntimeError("「投稿 / Post」ボタンをクリックできませんでした。")

    print("  🚀 投稿ボタンをクリックしました。公開完了を待機中...")
    human_sleep(6.0, 9.0)

    # モーダルが閉じたか確認（最大15秒待機）
    for _ in range(5):
        if page.locator('div[role="dialog"] div[contenteditable="true"][role="textbox"]').count() == 0:
            break
        time.sleep(3)

    if page.locator('div[role="dialog"] div[contenteditable="true"][role="textbox"]').count() > 0:
        save_debug_screenshot(page, "threads_dialog_still_open")
        print("  ⚠️ 投稿モーダルがまだ開いている可能性があります（画像処理遅延または確認要）。")
    else:
        print("  🎉 Threads親投稿が正常に公開されました！")

    # 6. 【自己修復検証】最新投稿ページを開き、ブログURL返信が付いていなければ自動で追加
    reply_confirmed = verify_and_ensure_reply_on_latest_post(page, reply_text)
    return added_reply_inline or reply_confirmed


def select_next_article(articles, state, slug=""):
    posted_set = set(state.get("posted_slugs") or [])
    if slug:
        return next((a for a in articles if a.get("slug") == slug), None)
    # 最新の未投稿記事から順番に投稿（重複ゼロ）
    return next((a for a in articles if a.get("slug") not in posted_set), None)


def run_login():
    os.makedirs(PROFILE_PATH, exist_ok=True)
    print("============================================================")
    print(f"🔑 [Store 5 ソラ @{THREADS_HANDLE}] Threads 初回ログインモード")
    print("============================================================")
    print("※ Facebookアカウントは不要です！Instagram / Threadsのアカウントでログインしてください。")
    print(f"※ プロファイル保存先: {PROFILE_PATH}\n")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_PATH,
            headless=False,
            viewport={"width": 1280, "height": 860},
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(f"{THREADS_BASE_URL}/login", wait_until="domcontentloaded", timeout=45000)
        print("👉 開いたブラウザで @sorajapannote にログインしてください。")
        print("   ホーム画面（タイムライン）が表示されたら、この黒い画面で Enter キーを押してください...")
        input("   [ログイン完了後に Enter を押す] > ")
        ok, reason = check_threads_login_status(page)
        print(f"   接続確認結果: {'✅ OK' if ok else '⚠️ 要確認'} ({reason})")
        context.close()
    print("\n✅ ログインセッションを保存しました！")


def run_diagnose(headless=False):
    state = load_state()
    articles = fetch_store5_articles()
    now_jst = get_now_jst()
    today_key = now_jst.strftime("%Y-%m-%d")
    today_count = state.get("daily_post_counts", {}).get(today_key, 0)
    posted_set = set(state.get("posted_slugs") or [])
    unposted = [a for a in articles if a.get("slug") not in posted_set]

    print("============================================================")
    print(f"🔍 [Store 5 ソラ @{THREADS_HANDLE}] Threads 自動投稿 診断")
    print("============================================================")
    print(f"  ・現在時刻 (JST)      : {now_jst.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  ・プロファイルフォルダ: {'✅ 作成済' if os.path.isdir(PROFILE_PATH) else '❌ 未作成 (login_threads_sora.bat を実行)'}")
    print(f"  ・Store 5 記事総数    : {len(articles)} 件")
    print(f"  ・Threads投稿済 / 未投稿: {len(posted_set)} 件 / {len(unposted)} 件")
    print(f"  ・本日の投稿実績      : {today_count} / {MAX_POSTS_PER_DAY} 回")
    print(f"  ・稼働枠 (09時/22時)  : {'✅ 稼働時間内' if is_within_active_window(now_jst) else '⏸️ 時間外'}")

    if not os.path.isdir(PROFILE_PATH):
        return

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_PATH,
            headless=headless,
            viewport={"width": 1280, "height": 860},
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        ok, reason = check_threads_login_status(page)
        print(f"  ・Threadsログイン状態 : {'✅ ログイン中' if ok else '❌ 未ログイン'} ({reason})")
        context.close()


def run_post(headless=False, force=False, dry_run=False, slug=""):
    state = load_state()
    now_jst = get_now_jst()
    today_key = now_jst.strftime("%Y-%m-%d")
    today_count = state.get("daily_post_counts", {}).get(today_key, 0)

    print("============================================================")
    print(f"🧵 [Store 5 ソラ @{THREADS_HANDLE}] Threads 自動投稿エンジン")
    print(f"   現在時刻: {now_jst.strftime('%Y-%m-%d %H:%M:%S')} JST / force={force} / headless={headless}")
    print("============================================================")

    articles = fetch_store5_articles()
    if not articles:
        print("⚠️ Store 5 の記事リストを取得できませんでした。")
        return

    target = select_next_article(articles, state, slug=slug)
    if not target:
        print("ℹ️ 未投稿のソラ記事はありません（全記事Threads投稿済み）。")
        return

    main_text, reply_text, image_url, img_rel, topic_tag = build_threads_copy(target)

    if dry_run:
        print("\n--- [DRY-RUN PREVIEW] ---")
        print(f"Slug     : {target['slug']}")
        print(f"TopicTag : {topic_tag}")
        print(f"ImageURL : {image_url}")
        print(f"\n[1] Main Thread Post ({len(main_text)} chars):\n{main_text}")
        print(f"\n[2] Auto-Reply with URL:\n{reply_text}")
        print("-------------------------")
        return

    # 稼働時間帯・1日上限・インターバルチェック
    if not force:
        if not is_within_active_window(now_jst):
            print(f"⏸️ 稼働時間帯外（現在 {now_jst.strftime('%H:%M')} JST / 対象: 09時台・22時台）のためスキップします。")
            return
        if today_count >= MAX_POSTS_PER_DAY:
            print(f"ℹ️ 本日のThreads投稿上限（{today_count}/{MAX_POSTS_PER_DAY}回）に達しているためスキップします。")
            return
        last_str = state.get("last_posted_at")
        if last_str:
            try:
                last_dt = datetime.fromisoformat(last_str)
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=timezone.utc)
                elapsed_min = (datetime.now(timezone.utc) - last_dt).total_seconds() / 60.0
                if elapsed_min < MIN_POST_INTERVAL_MIN:
                    print(f"⏳ 前回投稿から {elapsed_min:.1f}分（最低 {MIN_POST_INTERVAL_MIN}分必要）のため待機します。")
                    return
            except Exception:
                pass

    if not os.path.isdir(PROFILE_PATH):
        print(f"❌ プロファイルが見つかりません: {PROFILE_PATH}")
        print("   先に `login_threads_sora.bat` を実行して @sorajapannote に初回ログインしてください。")
        return

    image_path = download_article_image(image_url, img_rel, target["slug"])
    print(f"📝 投稿予定記事: {target['slug']}")
    print(f"   タイトル    : {target.get('title', '')}")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_PATH,
            headless=headless,
            viewport={"width": 1280, "height": 860},
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        try:
            ok, reason = check_threads_login_status(page)
            if not ok:
                print(f"⚠️ Threadsにログインされていません: {reason}")
                print("   先に `login_threads_sora.bat` を実行してログインを済ませてください。")
                save_debug_screenshot(page, "threads_not_logged_in")
                return

            print(f"✅ ログイン確認OK ({reason})")
            inline_reply = post_thread_with_image_and_reply(
                page, main_text, reply_text, image_path, topic_tag
            )

            # 状態を保存（重複投稿を完全防止）
            if target["slug"] not in state["posted_slugs"]:
                state["posted_slugs"].append(target["slug"])
            state["daily_post_counts"][today_key] = today_count + 1
            state["last_posted_at"] = datetime.now(timezone.utc).isoformat()
            state["history"].insert(
                0,
                {
                    "slug": target["slug"],
                    "title": target.get("title", ""),
                    "image": img_rel,
                    "inline_reply": inline_reply,
                    "posted_at_jst": now_jst.isoformat(),
                },
            )
            state["history"] = state["history"][:100]
            save_state(state)
            print(f"💾 投稿履歴を保存しました: {STATE_FILE}")

            # 投稿完了後、最新のThreads実績を収集してオーナー専用ダッシュボードへ自動反映
            try:
                collect_and_sync_threads_metrics(page, state)
            except Exception as se:
                print(f"  ℹ️ ダッシュボード同期はスキップされました（投稿自体は成功済み）: {se}")
        finally:
            context.close()


def _parse_compact_number(raw_str) -> int:
    """'1.2K', '3.4万', '1,234', '56' などの数値文字列をintへ安全変換"""
    if raw_str is None:
        return 0
    s = str(raw_str).strip().replace(",", "").replace(" ", "")
    if not s:
        return 0
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*([KkMm万億]?)", s)
    if not m:
        return 0
    val = float(m.group(1))
    unit = m.group(2).lower()
    if unit == "k":
        val *= 1000
    elif unit == "m":
        val *= 1_000_000
    elif unit == "万":
        val *= 10_000
    elif unit == "億":
        val *= 100_000_000
    return int(round(val))


def collect_threads_metrics(page, state) -> dict:
    """Threadsプロフィール (@sorajapannote) からフォロワー数と直近投稿の反応（表示/いいね/返信/再投稿）を収集"""
    now_jst = get_now_jst()
    today_key = now_jst.strftime("%Y-%m-%d")
    profile_url = f"{THREADS_BASE_URL}/@{THREADS_HANDLE}"

    print(f"📊 Threads実績を収集中: {profile_url}")
    page.goto(profile_url, wait_until="domcontentloaded", timeout=35000)
    human_sleep(3.5, 5.0)
    for _ in range(2):
        page.mouse.wheel(0, 700)
        human_sleep(1.0, 1.8)

    scraped = page.evaluate(
        """(handle) => {
            const bodyText = (document.body && document.body.innerText) ? document.body.innerText : '';
            let followersRaw = null;
            const mJa = bodyText.match(/フォロワー\\s*([0-9.,]+\\s*[万億KkMm]?)/);
            const mEn = bodyText.match(/([0-9.,]+\\s*[KkMm]?)\\s+followers?/i);
            if (mJa) followersRaw = mJa[1];
            else if (mEn) followersRaw = mEn[1];

            // プロフィール上の各投稿リンクからカード単位の本文・リアクション数を抽出
            const seen = new Set();
            const posts = [];
            const links = Array.from(document.querySelectorAll('a[href*="/@' + handle + '/post/"]'));
            for (const a of links) {
                const href = a.getAttribute('href') || '';
                const m = href.match(new RegExp('/@' + handle + '/post/([A-Za-z0-9_-]+)', 'i'));
                if (!m) continue;
                const postId = m[1];
                if (seen.has(postId)) continue;
                seen.add(postId);

                // 投稿カードを親方向へ探索
                let card = a;
                for (let depth = 0; depth < 8 && card.parentElement; depth++) {
                    const p = card.parentElement;
                    const txt = (p.innerText || '').trim();
                    if (txt.length > 40 && p.querySelectorAll('svg').length >= 3) {
                        card = p;
                        if (txt.length > 100) break;
                    } else {
                        card = p;
                    }
                }

                const lines = (card.innerText || '')
                    .split('\\n')
                    .map(s => s.trim())
                    .filter(Boolean);
                const textLines = lines.filter(l =>
                    l.toLowerCase() !== handle.toLowerCase() &&
                    !/^\\d+(秒|分|時間|日|週間|s|m|h|d|w)$/.test(l) &&
                    !/^[0-9.,]+([KkMm万])?$/.test(l) &&
                    l !== '翻訳' && l !== 'Translate' && l !== '認証済み'
                );
                const textSnippet = textLines.join(' ').slice(0, 220);

                let likes = 0, replies = 0, reposts = 0;
                const svgs = Array.from(card.querySelectorAll('svg'));
                for (const svg of svgs) {
                    const aria = (svg.getAttribute('aria-label') || '').toLowerCase();
                    const titleTxt = (svg.querySelector('title')?.textContent || '').toLowerCase();
                    const lbl = aria || titleTxt;
                    const btn = svg.closest('[role="button"], button') || svg.parentElement;
                    const numTxt = btn ? (btn.innerText || '').trim() : '';
                    if (/いいね|like/.test(lbl) && numTxt) likes = numTxt;
                    else if (/返信|reply|コメント|comment/.test(lbl) && numTxt) replies = numTxt;
                    else if (/再投稿|repost/.test(lbl) && numTxt) reposts = numTxt;
                }

                posts.push({
                    post_id: postId,
                    url: 'https://www.threads.com/@' + handle + '/post/' + postId,
                    text: textSnippet,
                    likes_raw: likes,
                    replies_raw: replies,
                    reposts_raw: reposts,
                });
                if (posts.length >= 10) break;
            }
            return { followers_raw: followersRaw, posts };
        }""",
        THREADS_HANDLE,
    )

    followers = _parse_compact_number(scraped.get("followers_raw")) if scraped.get("followers_raw") is not None else None
    raw_posts = scraped.get("posts") or []

    # 上位5件は個別投稿ページで「表示件数 / views」も取得を試みる
    enriched_posts = []
    for idx, rp in enumerate(raw_posts):
        views = 0
        likes = _parse_compact_number(rp.get("likes_raw"))
        replies = _parse_compact_number(rp.get("replies_raw"))
        reposts = _parse_compact_number(rp.get("reposts_raw"))
        if idx < 5:
            try:
                page.goto(rp["url"], wait_until="domcontentloaded", timeout=25000)
                human_sleep(2.2, 3.2)
                detail = page.evaluate(
                    """() => {
                        const t = (document.body && document.body.innerText) ? document.body.innerText : '';
                        const mv1 = t.match(/([0-9.,]+\\s*[万億KkMm]?)\\s*(?:回の表示|表示|views?)/i);
                        const mv2 = t.match(/(?:表示件数|閲覧数|views?)\\s*[:：]?\\s*([0-9.,]+\\s*[万億KkMm]?)/i);
                        return { views_raw: (mv1 && mv1[1]) || (mv2 && mv2[1]) || null };
                    }"""
                )
                if detail.get("views_raw"):
                    views = _parse_compact_number(detail["views_raw"])
            except Exception:
                pass

        enriched_posts.append(
            {
                "post_id": rp["post_id"],
                "url": rp["url"],
                "text": rp.get("text") or "",
                "views": views,
                "likes": likes,
                "replies": replies,
                "reposts": reposts,
            }
        )

    # ローカルの投稿履歴と照合してタイトル/投稿日時を補完（プロフィールにまだ無い場合もフォールバック）
    history = state.get("history") or []
    if not enriched_posts and history:
        for h in history[:10]:
            enriched_posts.append(
                {
                    "post_id": h.get("slug", ""),
                    "url": profile_url,
                    "text": h.get("title") or h.get("slug") or "",
                    "slug": h.get("slug", ""),
                    "posted_at": h.get("posted_at_jst", ""),
                    "views": 0,
                    "likes": 0,
                    "replies": 0,
                    "reposts": 0,
                }
            )
    else:
        for idx, ep in enumerate(enriched_posts):
            if idx < len(history):
                ep.setdefault("posted_at", history[idx].get("posted_at_jst", ""))
                ep.setdefault("slug", history[idx].get("slug", ""))

    total_posted = max(len(state.get("posted_slugs") or []), len(enriched_posts))
    today_posted = int((state.get("daily_post_counts") or {}).get(today_key, 0))
    total_views = sum(p.get("views", 0) for p in enriched_posts)
    total_likes = sum(p.get("likes", 0) for p in enriched_posts)
    total_replies = sum(p.get("replies", 0) for p in enriched_posts)
    total_reposts = sum(p.get("reposts", 0) for p in enriched_posts)

    metrics = {
        "account_key": "store5_sora",
        "platform": "threads",
        "name": f"5号店：ソラ Threads (@{THREADS_HANDLE})",
        "handle": THREADS_HANDLE,
        "profile_url": profile_url,
        "updated_at": now_jst.isoformat(),
        "followers": followers,
        "total_posted": total_posted,
        "today_posted": today_posted,
        "total_views": total_views,
        "total_likes": total_likes,
        "total_replies": total_replies,
        "total_reposts": total_reposts,
        "recent_posts": enriched_posts,
    }

    os.makedirs(ANALYTICS_DIR, exist_ok=True)
    with open(THREADS_ANALYTICS_JSON, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(
        f"  ✅ Threads実績を保存しました: フォロワー={followers if followers is not None else '-'} / "
        f"累計={total_posted}投稿 / 直近いいね={total_likes} / 返信={total_replies} / 表示={total_views}"
    )
    return metrics


def push_threads_status_to_worker(metrics: dict) -> bool:
    """weekly_report_config.json を使ってオーナー専用ダッシュボードへThreads実績を送信"""
    if not os.path.exists(WEEKLY_CONFIG_PATH):
        print(f"  ℹ️ {WEEKLY_CONFIG_PATH} が未設定のためダッシュボード送信をスキップしました。")
        return False
    try:
        with open(WEEKLY_CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception as e:
        print(f"  ⚠️ weekly_report_config.json 読み込み失敗: {e}")
        return False

    worker_url = (cfg.get("worker_url") or "").rstrip("/")
    api_secret = (cfg.get("api_secret") or "").strip()
    if not worker_url or not api_secret:
        print("  ℹ️ weekly_report_config.json に worker_url または api_secret がないためスキップしました。")
        return False

    url = f"{worker_url}/api/threads-status"
    req = urllib.request.Request(
        url,
        data=json.dumps(metrics, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_secret}",
            "Content-Type": "application/json",
            "User-Agent": "SoraThreadsReportSync/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            print(f"☁️ オーナー専用ダッシュボードへThreads実績を反映しました: {res.get('dashboard_url')}")
            return True
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        print(f"⚠️ ダッシュボード同期 HTTP {e.code}: {body[:200]}")
        return False
    except Exception as e:
        print(f"⚠️ ダッシュボード同期エラー: {e}")
        return False


def collect_and_sync_threads_metrics(page, state) -> dict:
    metrics = collect_threads_metrics(page, state)
    push_threads_status_to_worker(metrics)
    return metrics


def run_sync_report(headless=False):
    """投稿せずに現在のThreads実績を収集してダッシュボードへ即時反映する"""
    state = load_state()
    print("============================================================")
    print(f"📊 [Store 5 ソラ @{THREADS_HANDLE}] Threads実績収集 → ダッシュボード同期")
    print("============================================================")

    if not os.path.isdir(PROFILE_PATH):
        print(f"❌ プロファイルが見つかりません: {PROFILE_PATH}")
        return

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_PATH,
            headless=headless,
            viewport={"width": 1280, "height": 860},
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        try:
            ok, reason = check_threads_login_status(page)
            if not ok:
                print(f"⚠️ Threadsにログインされていません: {reason}")
                return
            collect_and_sync_threads_metrics(page, state)
        finally:
            context.close()


def run_reply_latest(headless=False, slug=""):
    """直近の公開済み投稿に対して、ブログURL返信が無ければ自動で追加・検証する"""
    state = load_state()
    articles = fetch_store5_articles()
    if not articles:
        print("⚠️ Store 5 の記事リストを取得できませんでした。")
        return

    target_slug = slug
    if not target_slug:
        posted = state.get("posted_slugs") or []
        if posted:
            target_slug = posted[-1]
        else:
            target_slug = articles[0].get("slug", "")

    target = next((a for a in articles if a.get("slug") == target_slug), None)
    if not target:
        print(f"⚠️ 対象記事が見つかりません: {target_slug}")
        return

    _, reply_text, _, _, _ = build_threads_copy(target)
    print("============================================================")
    print(f"💬 [Store 5 ソラ @{THREADS_HANDLE}] 最新投稿へのブログURL返信チェック＆補完")
    print(f"   対象記事: {target['slug']}")
    print("============================================================")

    if not os.path.isdir(PROFILE_PATH):
        print(f"❌ プロファイルが見つかりません: {PROFILE_PATH}")
        return

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_PATH,
            headless=headless,
            viewport={"width": 1280, "height": 860},
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        try:
            ok, reason = check_threads_login_status(page)
            if not ok:
                print(f"⚠️ Threadsにログインされていません: {reason}")
                return
            verify_and_ensure_reply_on_latest_post(page, reply_text)
        finally:
            context.close()


def main():
    parser = argparse.ArgumentParser(
        description="Store 5 (Sora @sorajapannote) Local PC Playwright Threads Auto-Poster (No Facebook needed)"
    )
    parser.add_argument("--login", action="store_true", help="初回ログイン用モードでChromeを開く")
    parser.add_argument("--headless", action="store_true", help="バックグラウンド（画面非表示）で実行")
    parser.add_argument("--force", action="store_true", help="時間帯や間隔制限を無視して今すぐ1件投稿")
    parser.add_argument("--dry-run", action="store_true", help="投稿内容のプレビューのみ表示（投稿しない）")
    parser.add_argument("--diagnose", action="store_true", help="ログイン状態・未投稿記事数を診断")
    parser.add_argument("--reply-latest", action="store_true", help="最新投稿にブログURL返信が付いていなければ追加する")
    parser.add_argument("--sync-report", action="store_true", help="Threads実績を収集してオーナー専用ダッシュボードへ即時反映")
    parser.add_argument("--slug", default="", help="特定スラッグの記事を指定して投稿")
    args = parser.parse_args()

    if args.login:
        run_login()
    elif args.diagnose:
        run_diagnose(headless=args.headless)
    elif args.reply_latest:
        run_reply_latest(headless=args.headless, slug=args.slug)
    elif args.sync_report:
        run_sync_report(headless=args.headless)
    else:
        run_post(headless=args.headless, force=args.force, dry_run=args.dry_run, slug=args.slug)


if __name__ == "__main__":
    main()
