#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ほぽりん（1号店）・イケロ（2号店）用 Buffer GraphQL API 自動投稿スクリプト
=============================================================================
- Buffer 公式 GraphQL API (https://api.buffer.com) + 公式メディアアップロード API
  (https://uploads.buffer.com) による月額 $0・正規API クラウド完結運用。
- ブラウザ自動操作・自動フォロー・自動いいねは一切行わず、1日1記事（厳選）の
  クリーンなコンテンツ配信に特化。

【環境変数 / GitHub Secrets】
  BUFFER_API_KEY              : Buffer Personal API Key (Settings -> API)
  BUFFER_CHANNEL_ID_HOPORIN   : 1号店 ほぽりん (@ramune_lilipat) の Buffer Channel ID
  BUFFER_CHANNEL_ID_IKERO     : 2号店 イケロ (@ikero_lab) の Buffer Channel ID
  BUFFER_ORG_ID               : (任意) Organization ID。未指定時はAPIから自動取得。

【主な使い方】
  # 1. 初回セットアップ：連携済みチャンネルID一覧を確認
  python3 scripts/post_to_buffer.py --list-channels

  # 2. ドライラン（送信せず文面・文字数・画像を確認）
  python3 scripts/post_to_buffer.py --store all --dry-run

  # 3. 本番キュー投入（各アカウント1日1記事）
  python3 scripts/post_to_buffer.py --store hoporin --mode addToQueue
  python3 scripts/post_to_buffer.py --store ikero --mode addToQueue

  # 4. 番外編記事を直URLまたはスレッド返信で投稿
  python3 scripts/post_to_buffer.py --store ikero --slug cosme-kentei-27th-result-and-study-app --spinoff-mode url
"""

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FILE = os.path.join(BASE_DIR, "data", "buffer_posted_state.json")

BUFFER_GRAPHQL_URL = "https://api.buffer.com"
BUFFER_UPLOAD_URL = "https://uploads.buffer.com/uploads"
BUFFER_UPLOAD_FROM_URL = "https://uploads.buffer.com/uploads/url"

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/lilipat-step-bayarts/kouteki-lifehack/main"
JST = timezone(timedelta(hours=9))
X_WEIGHT_LIMIT = 274  # X公式上限280に対する安全マージン込み上限
URL_WEIGHT = 23       # X(t.co)のURL一律カウント
SLOT_RANK = {"slot1": 1, "slot2": 2, "slot3": 3, "slot4": 4, "slot5": 5}

STORES = {
    "hoporin": {
        "name": "ほぽりん (@ramune_lilipat)",
        "channel_env": "BUFFER_CHANNEL_ID_HOPORIN",
        "default_buffer_mode": "customScheduled",
        "golden_time_jst": (19, 0),
        "articles_json": os.path.join(BASE_DIR, "articles", "articles.json"),
        "id_key": "id",
        "site_url": "https://hoporin.lilipat-cosme-bayarts.com",
        "asset_roots": [
            os.path.join(BASE_DIR, "dist"),
            BASE_DIR,
        ],
        "raw_prefix": f"{GITHUB_RAW_BASE}/dist",
        "icon_path": os.path.join(BASE_DIR, "dist", "assets", "hoporin_icon.jpg"),
        "fallback_image": os.path.join(BASE_DIR, "dist", "assets", "hoporin_infographic_card.jpg"),
        "profile_ctas": [
            "続きはプロフの最新記事から🐧",
            "くわしい対象条件や手続きはプロフの最新記事にまとめています🐧",
            "申請のポイントや注意点はプロフの最新記事からどうぞ🐧",
            "チェック表や具体例はプロフの最新記事に置いてあります🐧",
        ],
        "spinoff_reply_prefix": "くわしい対象条件・申請手順のまとめはこちら🐧",
    },
    "ikero": {
        "name": "イケロ (@ikero_lab)",
        "channel_env": "BUFFER_CHANNEL_ID_IKERO",
        "default_buffer_mode": "customScheduled",
        "golden_time_jst": (21, 0),
        "articles_json": os.path.join(BASE_DIR, "store2", "articles", "articles.json"),
        "id_key": "slug",
        "site_url": "https://lilipat-cosme-bayarts.com",
        "asset_roots": [
            os.path.join(BASE_DIR, "store2"),
            os.path.join(BASE_DIR, "store2", "dist"),
        ],
        "raw_prefix": f"{GITHUB_RAW_BASE}/store2",
        "icon_path": os.path.join(BASE_DIR, "store2", "assets", "ikero_avatar.jpg"),
        "fallback_image": None,
        "profile_ctas": [
            "続きはプロフの最新記事から🦊",
            "成分のくわしい見方やまとめはプロフの最新記事からどうぞ🦊",
            "全成分チェックのポイントはプロフの最新記事にまとめました🦊",
            "気になる続きはプロフの最新記事リンクから読めます🦊",
        ],
        "spinoff_reply_prefix": "全成分の詳しい解説・まとめ記事はこちら🦊",
    },
    "onigon": {
        "name": "おにごん (@Onigon_yfks)",
        "channel_env": "BUFFER_CHANNEL_ID_ONIGON",
        "default_buffer_mode": "customScheduled",
        "golden_time_jst": (22, 30),
        "articles_json": os.path.join(BASE_DIR, "store3", "articles", "articles.json"),
        "id_key": "slug",
        "site_url": "https://onigon-night-lab.pages.dev",
        "asset_roots": [
            os.path.join(BASE_DIR, "store3"),
            os.path.join(BASE_DIR, "store3", "dist"),
        ],
        "raw_prefix": f"{GITHUB_RAW_BASE}/store3",
        "icon_path": os.path.join(BASE_DIR, "store3", "dist", "assets", "onigon_banner.jpg"),
        "fallback_image": None,
        "profile_ctas": [
            "くわしい見どころと無料サンプル情報はプロフの最新記事から😈",
            "続きはプロフの最新記事にまとめてるよー😈",
            "お得なクーポンや見どころはプロフの最新記事からチェックしてね😈",
        ],
        "spinoff_reply_prefix": "記事の詳細はこちらからどうぞ😈",
    },
}


# ---------------------------------------------------------------------------
# JSTスロット公開判定（各ストアの build_site.py と完全一致）
# ---------------------------------------------------------------------------
def get_unlocked_slots(store_key: str, now_jst: datetime) -> list:
    if store_key == "onigon":
        return ["slot1", "slot2", "slot3", "slot4", "slot5"]
    total_min = now_jst.hour * 60 + now_jst.minute
    if store_key == "hoporin":
        if total_min < 360:
            return []
        if total_min < 540:
            return ["slot1"]
        if total_min < 690:
            return ["slot1", "slot2"]
        if total_min < 1020:
            return ["slot1", "slot2", "slot3"]
        if total_min < 1200:
            return ["slot1", "slot2", "slot3", "slot4"]
        return ["slot1", "slot2", "slot3", "slot4", "slot5"]
    else:
        if total_min < 390:
            return []
        if total_min < 570:
            return ["slot1"]
        if total_min < 720:
            return ["slot1", "slot2"]
        if total_min < 1050:
            return ["slot1", "slot2", "slot3"]
        if total_min < 1230:
            return ["slot1", "slot2", "slot3", "slot4"]
        return ["slot1", "slot2", "slot3", "slot4", "slot5"]


def is_article_unlocked(store_key: str, article: dict, now_jst: datetime) -> bool:
    art_date = str(article.get("date") or "")[:10]
    today_str = now_jst.strftime("%Y-%m-%d")
    if not art_date or art_date < today_str:
        return True
    if art_date > today_str:
        return False
    slot = article.get("slot")
    if not slot:
        return True
    return slot in get_unlocked_slots(store_key, now_jst)


def article_sort_key(article: dict) -> tuple:
    return (
        str(article.get("date") or ""),
        SLOT_RANK.get(article.get("slot"), 0),
    )


# ---------------------------------------------------------------------------
# X 文字数重み計算 & 句点区切り安全クランプ（上限274）
# ---------------------------------------------------------------------------
URL_PATTERN = re.compile(r"https?://\S+")


def calc_x_weight(text: str) -> int:
    """X公式ルール準拠の重み付き文字数を算出（URL=23、ASCII=1、日本語/絵文字等=2）"""
    if not text:
        return 0
    weight = 0
    pos = 0
    for m in URL_PATTERN.finditer(text):
        segment = text[pos:m.start()]
        weight += _calc_segment_weight(segment)
        weight += URL_WEIGHT
        pos = m.end()
    weight += _calc_segment_weight(text[pos:])
    return weight


def _calc_segment_weight(segment: str) -> int:
    w = 0
    for ch in segment:
        code = ord(ch)
        if code <= 0x00FF:
            w += 1
        else:
            w += 2
    return w


def clamp_body_to_weight(body: str, max_weight: int) -> str:
    """本文を X 重み max_weight 以内に句点・感嘆符区切り優先で安全クランプする"""
    s = re.sub(r"\s+\n", "\n", (body or "").strip())
    if calc_x_weight(s) <= max_weight:
        return s
    if max_weight <= 4:
        return ""

    # まずは句点・感嘆符・疑問符・改行で文を分割し、収まる分だけ採用
    sentences = [p.strip() for p in re.split(r"(?<=[。！？\n])", s) if p.strip()]
    acc = ""
    for sent in sentences:
        candidate = (acc + sent) if acc else sent
        if calc_x_weight(candidate) <= max_weight:
            acc = candidate
        else:
            break
    if acc and calc_x_weight(acc) >= int(max_weight * 0.40):
        return acc.strip()

    # 1文自体が長い場合は文字単位で安全カットして「…」を付与
    out = []
    cur = 0
    target = max_weight - 2  # 「…」= 2
    for ch in s:
        cw = 1 if ord(ch) <= 0x00FF else 2
        if cur + cw > target:
            break
        out.append(ch)
        cur += cw
    return "".join(out).rstrip("、。・, \n") + "…"


def strip_urls(text: str) -> str:
    return re.sub(r"\s*https?://\S+", "", text or "").strip()


def pick_profile_cta(store_cfg: dict, article_id: str, body_weight: int = 0) -> str:
    ctas = store_cfg["profile_ctas"]
    fitting = [c for c in ctas if body_weight + calc_x_weight(f"\n\n{c}") <= X_WEIGHT_LIMIT]
    pool = fitting if fitting else sorted(ctas, key=calc_x_weight)[:2]
    idx = int(hashlib.md5(article_id.encode("utf-8")).hexdigest()[:8], 16) % len(pool)
    return pool[idx]


def build_post_payload_texts(store_key: str, article: dict, url_mode: str, spinoff_mode: str) -> dict:
    """
    記事からX投稿用テキスト（およびスレッドモード時の返信テキスト）を組み立てる。
    戻り値: {"mode_resolved": "profile"|"url"|"thread", "text": str, "reply_text": str|None, "article_url": str}
    """
    cfg = STORES[store_key]
    art_id = article[cfg["id_key"]]
    article_url = f"{cfg['site_url']}/articles/{art_id}"
    is_spinoff = (article.get("article_type") == "spinoff")

    if url_mode == "auto":
        resolved = spinoff_mode if is_spinoff else "thread"
    else:
        resolved = url_mode

    raw_body = (article.get("x_post_text") or "").strip()
    if not raw_body:
        title = (article.get("title") or "").strip()
        summary = (article.get("summary") or "").strip()
        raw_body = f"{title}\n{summary}" if summary else title

    # 既存テキストに含まれるURLは一旦除去（モードに応じて制御するため）
    clean_body = strip_urls(raw_body)

    if resolved == "profile":
        cta = pick_profile_cta(cfg, art_id, calc_x_weight(clean_body))
        # すでにプロフ誘導表現が含まれている場合は重複追加しない
        if any(k in clean_body for k in ("プロフ", "プロフィール")):
            final_text = clamp_body_to_weight(clean_body, X_WEIGHT_LIMIT)
        else:
            suffix = f"\n\n{cta}"
            avail = X_WEIGHT_LIMIT - calc_x_weight(suffix)
            clamped = clamp_body_to_weight(clean_body, avail)
            final_text = f"{clamped}{suffix}"
        return {
            "mode_resolved": "profile",
            "text": final_text,
            "reply_text": None,
            "article_url": article_url,
        }

    if resolved == "url":
        suffix = f"\n\n{article_url}"
        avail = X_WEIGHT_LIMIT - calc_x_weight(suffix)
        clamped = clamp_body_to_weight(clean_body, avail)
        final_text = f"{clamped}{suffix}"
        return {
            "mode_resolved": "url",
            "text": final_text,
            "reply_text": None,
            "article_url": article_url,
        }

    # resolved == "thread" (1投稿目: 本文+画像・URLなし / 2投稿目: 返信+直URL)
    main_text = clamp_body_to_weight(clean_body, X_WEIGHT_LIMIT)
    raw_reply = strip_urls(article.get("x_reply_text") or cfg["spinoff_reply_prefix"])
    reply_suffix = f"\n{article_url}"
    reply_avail = X_WEIGHT_LIMIT - calc_x_weight(reply_suffix)
    reply_text = f"{clamp_body_to_weight(raw_reply, reply_avail)}{reply_suffix}"
    return {
        "mode_resolved": "thread",
        "text": main_text,
        "reply_text": reply_text,
        "article_url": article_url,
    }


# ---------------------------------------------------------------------------
# 画像解決（Store 2 既存サムネ優先 / Store 1 記事別マルチパレットPillow生成）
# ---------------------------------------------------------------------------
HOPORIN_THEMES = [
    {
        "overlay": (10, 22, 46),
        "badge_bg": (0, 155, 235, 255),
        "top_color": (205, 28, 36, 255),
        "vs_color": (255, 225, 45, 255),
        "bottom_color": (255, 238, 55, 255),
        "sub_border": (110, 220, 255, 255),
    },
    {
        "overlay": (12, 36, 34),
        "badge_bg": (16, 158, 128, 255),
        "top_color": (190, 35, 40, 255),
        "vs_color": (255, 215, 70, 255),
        "bottom_color": (255, 235, 65, 255),
        "sub_border": (110, 231, 183, 255),
    },
    {
        "overlay": (26, 20, 56),
        "badge_bg": (225, 65, 115, 255),
        "top_color": (195, 25, 55, 255),
        "vs_color": (255, 218, 65, 255),
        "bottom_color": (255, 238, 70, 255),
        "sub_border": (253, 186, 116, 255),
    },
    {
        "overlay": (32, 24, 18),
        "badge_bg": (217, 119, 6, 255),
        "top_color": (195, 30, 30, 255),
        "vs_color": (255, 225, 65, 255),
        "bottom_color": (255, 240, 75, 255),
        "sub_border": (253, 224, 71, 255),
    },
]


def _find_jp_font(bold: bool = True) -> str:
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return ""


def _wrap_jp_lines(draw, text: str, font, max_width: int, max_lines: int) -> list:
    lines = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            if len(lines) >= max_lines:
                break
            continue
        test = cur + ch
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = ch
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and "".join(lines) != text.replace("\n", ""):
        lines[-1] = lines[-1][:-1] + "…"
    return lines


def _draw_outlined_text(draw, pos, text, font, fill_color, outline_color=(0, 0, 0, 255), outline_width=5):
    x, y = pos
    for dx in range(-outline_width, outline_width + 1):
        for dy in range(-outline_width, outline_width + 1):
            if dx * dx + dy * dy <= outline_width * outline_width:
                draw.text((x + dx, y + dy), text, font=font, fill=outline_color)
    draw.text((x, y), text, font=font, fill=fill_color)


def _fit_single_or_two_lines(draw, text: str, font_path: str, max_width: int, start_size: int, min_size: int, max_lines: int = 2):
    from PIL import ImageFont
    for sz in range(start_size, min_size - 1, -2):
        font = ImageFont.truetype(font_path, sz)
        bbox = draw.textbbox((0, 0), text, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            return font, [text], sz
    font = ImageFont.truetype(font_path, min_size)
    lines = _wrap_jp_lines(draw, text, font, max_width, max_lines)
    return font, lines, min_size


def _cover_resize(img, target_w: int, target_h: int):
    from PIL import Image
    iw, ih = img.size
    tr = target_w / target_h
    cr = iw / ih
    if cr > tr:
        nw = int(ih * tr)
        left = (iw - nw) // 2
        img = img.crop((left, 0, left + nw, ih))
    else:
        nh = int(iw / tr)
        top = (ih - nh) // 2
        img = img.crop((0, top, iw, top + nh))
    return img.resize((target_w, target_h), Image.Resampling.LANCZOS)


def generate_hoporin_card_image(article: dict) -> str:
    """
    Store 1 ほぽりん記事向け・高CTRイラスト背景付き『意外な対比』アイキャッチ（1280x670）を生成。
    - 既存のイラスト資産（hoporin_banner.jpg / hoporin_infographic_card.jpg）を交互活用し、
      極太袋文字・白座布団・高コントラスト配色で視認性とキャラクター性を両立。
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return ""

    font_bold = _find_jp_font(bold=True)
    if not font_bold:
        return ""

    art_id = article.get("id", "hoporin")
    hval = int(hashlib.md5(art_id.encode("utf-8")).hexdigest()[:8], 16)
    theme = HOPORIN_THEMES[hval % len(HOPORIN_THEMES)]

    banner_path = os.path.join(BASE_DIR, "dist", "assets", "hoporin_banner.jpg")
    chalkboard_path = os.path.join(BASE_DIR, "assets", "hoporin_infographic_card.jpg")
    if not os.path.exists(chalkboard_path):
        chalkboard_path = os.path.join(BASE_DIR, "dist", "assets", "hoporin_infographic_card.jpg")

    # バナー版（右にほぽりん鮮明配置）と黒板イラスト版（従来ヒロデザ流）を記事ごとに交互採用
    use_banner = (hval % 2 == 0) and os.path.exists(banner_path)
    bg_path = banner_path if use_banner else (chalkboard_path if os.path.exists(chalkboard_path) else banner_path)

    W, H = 1280, 670
    if bg_path and os.path.exists(bg_path):
        base_img = Image.open(bg_path).convert("RGBA")
        canvas = _cover_resize(base_img, W, H)
    else:
        canvas = Image.new("RGBA", (W, H), (*theme["overlay"], 255))

    # 左側テキスト可読性を確保しつつ、イラスト背景（特にバナー版右側のほぽりん）を鮮明に残すグラデーション
    ov_r, ov_g, ov_b = theme["overlay"]
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_grad = ImageDraw.Draw(grad)
    if use_banner:
        # 左 0..720px は完全不透明で元バナー文字を完全に消し、720..785px で滑らかに透明化して右側ほぽりんを100%鮮明に維持
        for x in range(W):
            if x < 720:
                alpha = 255
            elif x < 785:
                alpha = int(255 * (1.0 - (x - 720) / 65.0))
            else:
                alpha = 0
            if alpha > 0:
                d_grad.line([(x, 0), (x, H)], fill=(ov_r, ov_g, ov_b, alpha))
    else:
        for x in range(W):
            alpha = int(225 - (x / W) * 155)
            d_grad.line([(x, 0), (x, H)], fill=(ov_r, ov_g, ov_b, alpha))
    canvas = Image.alpha_composite(canvas, grad)
    draw = ImageDraw.Draw(canvas)

    safe_w = 695 if use_banner else 1120
    left_x = 48 if use_banner else 60

    # A. カテゴリバッジ（左上）
    cat = (article.get("category") or "公的制度・給付金").strip()
    badge_text = f"【知らなきゃ損！{cat}】"
    f_badge = ImageFont.truetype(font_bold, 26)
    bb = draw.textbbox((0, 0), badge_text, font=f_badge)
    bw = min(bb[2] - bb[0] + 34, safe_w)
    bh = bb[3] - bb[1] + 18
    draw.rounded_rectangle([left_x, 42, left_x + bw, 42 + bh], radius=10, fill=theme["badge_bg"])
    draw.text((left_x + 17, 49), badge_text, font=f_badge, fill=(255, 255, 255, 255))

    # フレーズ取得
    top_text = (article.get("contrast_top") or "").strip()
    bottom_text = (article.get("contrast_bottom") or "").strip()
    sub_text = (article.get("contrast_sub") or article.get("benefit_amount") or "申請しないと貰えない公的支援のチェック手順").strip()
    if not (top_text and bottom_text):
        clean_title = re.sub(r"【.*?】", "", (article.get("title") or "").strip()).strip()
        top_text = "「知らずにスルーしていませんか？」"
        bottom_text = clean_title[:24]

    # B. 上段【よくある疑問・常識】（白座布団＋赤文字）
    f_top, top_lines, top_sz = _fit_single_or_two_lines(
        draw, top_text, font_bold, safe_w - 36, start_size=40 if use_banner else 46, min_size=30, max_lines=2
    )
    top_y = 118
    max_tw = max((draw.textbbox((0, 0), ln, font=f_top)[2] - draw.textbbox((0, 0), ln, font=f_top)[0]) for ln in top_lines)
    line_h_top = int(top_sz * 1.28)
    pill_h = line_h_top * len(top_lines) + 20
    draw.rounded_rectangle([left_x, top_y, left_x + max_tw + 38, top_y + pill_h], radius=12, fill=(255, 255, 255, 255))
    for i, ln in enumerate(top_lines):
        draw.text((left_x + 19, top_y + 10 + i * line_h_top), ln, font=f_top, fill=theme["top_color"])

    # C. 対比フック帯
    vs_y = top_y + pill_h + 16
    f_vs = ImageFont.truetype(font_bold, 30 if use_banner else 34)
    _draw_outlined_text(draw, (left_x + 8, vs_y), "▼ 実は…【知っておきたい公的支援】", f_vs, theme["vs_color"], (0, 0, 0, 255), outline_width=4)

    # D. 下段【結論・パンチライン】（極太・ネオンイエロー袋文字）
    bottom_y = vs_y + 52
    f_bot, bot_lines, bot_sz = _fit_single_or_two_lines(
        draw, bottom_text, font_bold, safe_w, start_size=62 if use_banner else 72, min_size=44, max_lines=2
    )
    line_h_bot = int(bot_sz * 1.24)
    for i, ln in enumerate(bot_lines):
        _draw_outlined_text(draw, (left_x, bottom_y + i * line_h_bot), ln, f_bot, theme["bottom_color"], (0, 0, 0, 255), outline_width=6)

    # E. サブ帯（具体的メリット・注意点）
    sub_y = max(bottom_y + line_h_bot * len(bot_lines) + 24, 485)
    sub_y = min(sub_y, 520)
    sub_label = f"★ {sub_text}" if not sub_text.startswith("★") else sub_text
    f_sub, sub_lines, sub_sz = _fit_single_or_two_lines(
        draw, sub_label, font_bold, safe_w - 32, start_size=26 if use_banner else 30, min_size=22, max_lines=2
    )
    max_sw = max((draw.textbbox((0, 0), ln, font=f_sub)[2] - draw.textbbox((0, 0), ln, font=f_sub)[0]) for ln in sub_lines)
    line_h_sub = int(sub_sz * 1.32)
    sh = line_h_sub * len(sub_lines) + 16
    draw.rounded_rectangle(
        [left_x, sub_y, left_x + max_sw + 32, sub_y + sh],
        radius=10,
        fill=(0, 0, 0, 205),
        outline=theme["sub_border"],
        width=2,
    )
    for i, ln in enumerate(sub_lines):
        draw.text((left_x + 16, sub_y + 8 + i * line_h_sub), ln, font=f_sub, fill=(255, 255, 255, 255))

    # F. フッター署名
    f_foot = ImageFont.truetype(font_bold, 22)
    _draw_outlined_text(
        draw,
        (left_x, H - 46),
        "【公式】ほぽりん 公的ライフハック速報 (@ramune_lilipat)",
        f_foot,
        (215, 238, 255, 255),
        (0, 0, 0, 255),
        outline_width=3,
    )

    out_path = os.path.join(tempfile.gettempdir(), f"hoporin_buffer_{art_id}.jpg")
    canvas.convert("RGB").save(out_path, "JPEG", quality=94, optimize=True)
    return out_path


def resolve_article_image(store_key: str, article: dict) -> dict:
    """
    記事に添付する画像を解決する。
    戻り値: {"local_path": str|None, "public_url": str|None, "filename": str|None, "source": str}
    """
    cfg = STORES[store_key]
    img_field = (article.get("image") or article.get("thumbnail") or "").strip()

    if img_field:
        if img_field.startswith("http://") or img_field.startswith("https://"):
            fname = os.path.basename(img_field.split("?")[0]) or "image.jpg"
            return {"local_path": None, "public_url": img_field, "filename": fname, "source": "remote_url"}

        rel = img_field.lstrip("/")
        for root in cfg["asset_roots"]:
            cand = os.path.join(root, rel)
            if os.path.isfile(cand):
                public_url = f"{cfg['site_url']}/{rel}"
                return {
                    "local_path": cand,
                    "public_url": public_url,
                    "filename": os.path.basename(cand),
                    "source": "article_image",
                }
        # ローカルになくても公開URL/GitHub Rawとして渡せる
        return {
            "local_path": None,
            "public_url": f"{cfg['raw_prefix']}/{rel}",
            "filename": os.path.basename(rel),
            "source": "github_raw_fallback",
        }

    # Store 1 など article["image"] が未設定の場合：記事固有のPillowカードを生成
    if store_key == "hoporin":
        gen_path = generate_hoporin_card_image(article)
        if gen_path and os.path.isfile(gen_path):
            return {
                "local_path": gen_path,
                "public_url": None,
                "filename": os.path.basename(gen_path),
                "source": "generated_hoporin_card",
            }
        fb = cfg.get("fallback_image")
        if fb and os.path.isfile(fb):
            return {
                "local_path": fb,
                "public_url": f"{cfg['site_url']}/assets/{os.path.basename(fb)}",
                "filename": os.path.basename(fb),
                "source": "store1_fallback_card",
            }

    return {"local_path": None, "public_url": None, "filename": None, "source": "none"}


# ---------------------------------------------------------------------------
# Buffer GraphQL API & Media Upload クライアント
# ---------------------------------------------------------------------------
class BufferClient:
    def __init__(self, api_key: str):
        self.api_key = api_key.strip()

    def graphql(self, query: str) -> dict:
        payload = json.dumps({"query": query}).encode("utf-8")
        req = urllib.request.Request(
            BUFFER_GRAPHQL_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "kouteki-lifehack-buffer-bot/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Buffer GraphQL HTTP {e.code}: {err_body}") from e
        except Exception as e:
            raise RuntimeError(f"Buffer GraphQL request failed: {e}") from e

        if data.get("errors"):
            raise RuntimeError(f"Buffer GraphQL errors: {json.dumps(data['errors'], ensure_ascii=False)}")
        return data.get("data") or {}

    def get_organizations(self) -> list:
        q = "query GetOrganizations { account { organizations { id name } } }"
        data = self.graphql(q)
        return ((data.get("account") or {}).get("organizations")) or []

    def get_channels(self, org_id: str) -> list:
        q = (
            "query GetChannels { "
            f"channels(input: {{ organizationId: {json.dumps(org_id)} }}) "
            "{ id name service } }"
        )
        data = self.graphql(q)
        return data.get("channels") or []

    def get_scheduled_queue_count(self, org_id: str, channel_id: str) -> int:
        q = (
            "query GetQueuedPosts { "
            f"posts(first: 20, input: {{ "
            f"organizationId: {json.dumps(org_id)}, "
            f"filter: {{ status: [scheduled], channelIds: [{json.dumps(channel_id)}] }}, "
            "sort: [{ field: dueAt, direction: asc }] "
            "}) { edges { node { id status dueAt } } pageInfo { hasNextPage } } }"
        )
        data = self.graphql(q)
        edges = ((data.get("posts") or {}).get("edges")) or []
        return len(edges)

    def upload_image_file(self, file_path: str, org_id: str) -> str:
        """ローカル画像を Buffer Upload Service (tus 1-request POST) へアップロードして asset ID を返す"""
        with open(file_path, "rb") as f:
            raw_bytes = f.read()
        filename = os.path.basename(file_path)
        meta_fn = base64.b64encode(filename.encode("utf-8")).decode("ascii")
        meta_org = base64.b64encode(org_id.encode("utf-8")).decode("ascii")
        upload_metadata = f"filename {meta_fn},organizationId {meta_org}"

        req = urllib.request.Request(
            BUFFER_UPLOAD_URL,
            data=raw_bytes,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Tus-Resumable": "1.0.0",
                "Content-Type": "application/offset+octet-stream",
                "Upload-Length": str(len(raw_bytes)),
                "Upload-Metadata": upload_metadata,
                "User-Agent": "kouteki-lifehack-buffer-bot/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read().decode("utf-8")
                res = json.loads(body)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            hint = ""
            if e.code == 403:
                hint = " (ヒント: Buffer APIキー作成時に assets:write / assets:read スコープを有効にしてください)"
            raise RuntimeError(f"Buffer media upload HTTP {e.code}: {err_body}{hint}") from e

        asset_id = res.get("id")
        status = res.get("status")
        if not asset_id:
            raise RuntimeError(f"Buffer media upload returned no asset id: {res}")
        if status == "processing":
            self._wait_asset_ready(org_id, asset_id)
        elif status and status != "ready":
            raise RuntimeError(f"Buffer media upload failed with status={status}: {res}")
        return asset_id

    def upload_image_from_url(self, image_url: str, filename: str, org_id: str) -> str:
        """公開画像URLを Buffer Upload Service に取り込ませて asset ID を返す"""
        body = json.dumps({
            "url": image_url,
            "metadata": {
                "name": filename or "image.jpg",
                "organizationId": org_id,
            },
        }).encode("utf-8")
        req = urllib.request.Request(
            BUFFER_UPLOAD_FROM_URL,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Prefer": "wait=30",
                "User-Agent": "kouteki-lifehack-buffer-bot/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                res = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Buffer URL upload HTTP {e.code}: {err_body}") from e

        asset_id = res.get("id")
        status = res.get("status")
        if not asset_id:
            raise RuntimeError(f"Buffer URL upload returned no asset id: {res}")
        if status == "processing":
            self._wait_asset_ready(org_id, asset_id)
        elif status and status != "ready":
            raise RuntimeError(f"Buffer URL upload failed with status={status}: {res}")
        return asset_id

    def _wait_asset_ready(self, org_id: str, asset_id: str, max_attempts: int = 5):
        delay = 5
        for _ in range(max_attempts):
            time.sleep(delay)
            q = (
                "query GetAssetStatus { "
                f"assets(input: {{ organizationId: {json.dumps(org_id)}, ids: [{json.dumps(asset_id)}] }}) "
                "{ edges { node { id status type } } } }"
            )
            data = self.graphql(q)
            edges = ((data.get("assets") or {}).get("edges")) or []
            if edges:
                st = (edges[0].get("node") or {}).get("status")
                if st == "ready":
                    return
                if st == "failed":
                    raise RuntimeError(f"Buffer asset processing failed for id={asset_id}")
            delay = min(delay * 2, 30)
        raise RuntimeError(f"Buffer asset timed out while processing id={asset_id}")

    def create_post(
        self,
        channel_id: str,
        text: str,
        mode: str = "addToQueue",
        asset_id: str = None,
        reply_text: str = None,
        due_at: str = None,
    ) -> dict:
        """Buffer GraphQL createPost ミューテーションを実行（単発・画像付き・スレッド・時刻指定対応）"""
        input_fields = [
            f"text: {json.dumps(text, ensure_ascii=False)}",
            f"channelId: {json.dumps(channel_id)}",
            "schedulingType: automatic",
            f"mode: {mode}",
        ]
        if due_at and mode == "customScheduled":
            input_fields.append(f"dueAt: {json.dumps(due_at)}")

        if reply_text:
            first_item = [f"text: {json.dumps(text, ensure_ascii=False)}"]
            if asset_id:
                first_item.append(f"assets: [{{ image: {{ id: {json.dumps(asset_id)} }} }}]")
            second_item = [f"text: {json.dumps(reply_text, ensure_ascii=False)}"]
            thread_gql = (
                "metadata: { twitter: { thread: [ "
                "{ " + ", ".join(first_item) + " }, "
                "{ " + ", ".join(second_item) + " } "
                "] } }"
            )
            input_fields.append(thread_gql)
        elif asset_id:
            input_fields.append(f"assets: [{{ image: {{ id: {json.dumps(asset_id)} }} }}]")

        mutation = (
            "mutation CreateBufferPost { "
            "createPost(input: { " + ", ".join(input_fields) + " }) { "
            "... on PostActionSuccess { post { id text status dueAt } } "
            "... on MutationError { message } "
            "} }"
        )
        data = self.graphql(mutation)
        result = data.get("createPost") or {}
        if result.get("post"):
            return result["post"]
        err_msg = result.get("message") or json.dumps(result, ensure_ascii=False)
        raise RuntimeError(f"Buffer createPost MutationError: {err_msg}")


# ---------------------------------------------------------------------------
# 状態管理 & 記事選定
# ---------------------------------------------------------------------------
def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "stores" in data:
                return data
        except Exception as e:
            print(f"⚠️ 状態ファイル読み込み警告: {e}")
    return {"stores": {}}


def save_state(state: dict):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")


def select_article_for_store(
    store_key: str,
    posted_ids: set,
    now_jst: datetime,
    target_slug: str = None,
    force_repost: bool = False,
) -> dict:
    cfg = STORES[store_key]
    with open(cfg["articles_json"], "r", encoding="utf-8") as f:
        articles = json.load(f)

    id_key = cfg["id_key"]
    if target_slug:
        for art in articles:
            if art.get(id_key) == target_slug:
                if (not force_repost) and target_slug in posted_ids:
                    print(f"ℹ️ [{store_key}] 指定記事 '{target_slug}' は投稿済みです（--force-repost で再送可能）。")
                    return None
                return art
        raise ValueError(f"[{store_key}] 指定記事 '{target_slug}' が {cfg['articles_json']} に見つかりません。")

    unlocked = [a for a in articles if is_article_unlocked(store_key, a, now_jst)]
    if not unlocked:
        return None

    # 時系列で新しい順（同日内は遅いスロット＝/latestと一致する記事を先頭に）
    ranked = sorted(
        enumerate(unlocked),
        key=lambda pair: (article_sort_key(pair[1]), -pair[0]),
        reverse=True,
    )
    ranked_articles = [pair[1] for pair in ranked]

    # 直近3日以内の未投稿番外編（spinoff）があれば優先検討（直URL付きで独立配信可能）
    three_days_ago = (now_jst - timedelta(days=3)).strftime("%Y-%m-%d")
    for art in ranked_articles:
        aid = art.get(id_key)
        if not aid or aid in posted_ids:
            continue
        if art.get("article_type") == "spinoff" and str(art.get("date") or "") >= three_days_ago:
            return art

    # 通常記事：最新記事（/latest と完全一致）を最優先で1記事選定
    for art in ranked_articles:
        aid = art.get(id_key)
        if aid and aid not in posted_ids:
            return art

    return None


# ---------------------------------------------------------------------------
# メイン処理
# ---------------------------------------------------------------------------
def cmd_list_channels(api_key: str):
    if not api_key:
        print("❌ BUFFER_API_KEY が未設定です。環境変数にセットしてから実行してください。", file=sys.stderr)
        sys.exit(1)

    client = BufferClient(api_key)
    orgs = client.get_organizations()
    if not orgs:
        print("⚠️ Buffer アカウントに Organization が見つかりませんでした。")
        return

    print("=== Buffer 連携済みチャンネル一覧 ===")
    for org in orgs:
        org_id = org["id"]
        org_name = org.get("name", "(no name)")
        print(f"\n[Organization] {org_name}  (organizationId: {org_id})")
        channels = client.get_channels(org_id)
        if not channels:
            print("  (連携済みチャンネルなし)")
            continue
        for ch in channels:
            print(f"  - channelId: {ch['id']} | service: {ch.get('service')} | name: {ch.get('name')}")

    print("\n--- GitHub Secrets 設定メモ ---")
    print("  BUFFER_API_KEY              = <Buffer Personal API Key>")
    print("  BUFFER_CHANNEL_ID_HOPORIN   = <ほぽりん (@ramune_lilipat) の channelId>")
    print("  BUFFER_CHANNEL_ID_IKERO     = <イケロ (@ikero_lab) の channelId>")
    print("  BUFFER_CHANNEL_ID_ONIGON    = <おにごん (@Onigon_yfks) の channelId>")


def resolve_org_id(client: BufferClient) -> str:
    env_org = (os.environ.get("BUFFER_ORG_ID") or "").strip()
    if env_org:
        return env_org
    orgs = client.get_organizations()
    if not orgs:
        raise RuntimeError("Buffer Organization ID を取得できませんでした。")
    return orgs[0]["id"]


def _download_remote_image_to_tmp(url: str, filename: str) -> str:
    """外部URLの画像を一時ファイルへダウンロードしてtus直接アップロード用に返す"""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
        method="GET",
    )
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename or "remote_image.jpg")
    if "." not in safe_name:
        safe_name += ".jpg"
    tmp_path = os.path.join(tempfile.gettempdir(), f"buffer_dl_{safe_name}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    with open(tmp_path, "wb") as f:
        f.write(data)
    return tmp_path


def compute_golden_due_at_utc(now_jst: datetime, target_hour: int, target_min: int) -> tuple:
    """
    指定JSTゴールデンタイムの次回実行時刻（最低10分以上未来）を (utc_iso_str, jst_dt) で返す。
    GitHub Actions の cron が3〜4時間遅延しても、必ず狙ったゴールデンタイムに予約される。
    """
    target_jst = now_jst.replace(hour=target_hour, minute=target_min, second=0, microsecond=0)
    if target_jst <= now_jst + timedelta(minutes=10):
        target_jst = target_jst + timedelta(days=1)
    target_utc = target_jst.astimezone(timezone.utc)
    return target_utc.strftime("%Y-%m-%dT%H:%M:%S.000Z"), target_jst


def process_store(store_key: str, args, state: dict, now_jst: datetime, client: BufferClient = None, org_id: str = None) -> bool:
    cfg = STORES[store_key]
    store_state = state["stores"].setdefault(store_key, {"posted_ids": [], "history": [], "last_posted_date": ""})
    today_str = now_jst.strftime("%Y-%m-%d")
    effective_mode = cfg["default_buffer_mode"] if args.mode == "auto" else args.mode

    due_at_utc = None
    due_at_jst = None
    if effective_mode == "customScheduled":
        gh, gm = cfg.get("golden_time_jst", (20, 0))
        due_at_utc, due_at_jst = compute_golden_due_at_utc(now_jst, gh, gm)

    print(f"\n============================================================")
    print(f"📮 対象アカウント: {cfg['name']} ({store_key})")
    print(f"============================================================")

    if (not args.dry_run) and (not args.force_today) and (not args.slug):
        if store_state.get("last_posted_date") == today_str:
            print(f"ℹ️ 本日 ({today_str}) はすでに1件投稿済みのためスキップします（1日1記事ルール）。")
            return False

    posted_set = set(store_state.get("posted_ids") or [])
    article = select_article_for_store(
        store_key=store_key,
        posted_ids=posted_set,
        now_jst=now_jst,
        target_slug=args.slug,
        force_repost=args.force_repost,
    )
    if not article:
        print(f"ℹ️ [{store_key}] 投稿対象となる未投稿の公開済み記事はありません。")
        return False

    art_id = article[cfg["id_key"]]
    payload = build_post_payload_texts(store_key, article, args.url_mode, args.spinoff_mode)
    img_info = {"local_path": None, "public_url": None, "filename": None, "source": "disabled"}
    if not args.no_image:
        img_info = resolve_article_image(store_key, article)

    w_main = calc_x_weight(payload["text"])
    print(f"📰 選定記事 : [{article.get('date')} / {article.get('slot') or '-'}] {art_id}")
    print(f"   タイトル : {article.get('title')}")
    sched_info = f" (予約: {due_at_jst.strftime('%Y-%m-%d %H:%M JST')} / {due_at_utc})" if due_at_jst else ""
    print(f"   種別     : {article.get('article_type') or 'normal'} -> 投稿モード: {payload['mode_resolved']} / Buffer mode: {effective_mode}{sched_info}")
    print(f"   記事URL  : {payload['article_url']}")
    print(f"   画像     : source={img_info['source']} | local={img_info['local_path']} | url={img_info['public_url']}")
    print(f"--- 投稿本文 (X重み: {w_main}/{X_WEIGHT_LIMIT}) ---")
    print(payload["text"])
    if payload["reply_text"]:
        w_rep = calc_x_weight(payload["reply_text"])
        print(f"--- スレッド2投稿目 (X重み: {w_rep}/{X_WEIGHT_LIMIT}) ---")
        print(payload["reply_text"])
    print("--------------------------------------------------")

    if w_main > X_WEIGHT_LIMIT:
        raise RuntimeError(f"X文字数重み上限超過: {w_main} > {X_WEIGHT_LIMIT}")

    if args.dry_run:
        print("🧪 [DRY-RUN] 実送信と状態ファイル更新をスキップしました。")
        return False

    channel_id = (os.environ.get(cfg["channel_env"]) or "").strip()
    if not channel_id:
        print(f"⚠️ 環境変数 {cfg['channel_env']} が未設定のため [{store_key}] をスキップします。")
        return False

    # 無料プランキュー上限（10件/チャンネル）の事前セーフティチェック
    if effective_mode in ("addToQueue", "shareNext", "customScheduled"):
        queued = client.get_scheduled_queue_count(org_id, channel_id)
        print(f"📊 現在のBuffer予約キュー件数: {queued}/{args.max_queue}")
        if queued >= args.max_queue:
            print(f"⚠️ [{store_key}] Bufferキュー上限 ({queued}/{args.max_queue}) に達しているためスキップします。")
            return False

    # 画像アップロード（ローカル優先 → 公開URL取込 → 拒否時は一時DLしてtus直接アップロード）
    asset_id = None
    if not args.no_image and (img_info["local_path"] or img_info["public_url"]):
        try:
            if img_info["local_path"] and os.path.isfile(img_info["local_path"]):
                print(f"🖼️ Bufferへ画像を直接アップロード中: {img_info['filename']} ...")
                asset_id = client.upload_image_file(img_info["local_path"], org_id)
            elif img_info["public_url"]:
                try:
                    print(f"🖼️ Bufferへ公開URLから画像取込中: {img_info['public_url']} ...")
                    asset_id = client.upload_image_from_url(img_info["public_url"], img_info["filename"], org_id)
                except Exception as url_err:
                    print(f"⚠️ URL直接取込失敗のため一時ダウンロード→直接アップロードへ切替: {url_err}")
                    dl_path = _download_remote_image_to_tmp(img_info["public_url"], img_info["filename"])
                    asset_id = client.upload_image_file(dl_path, org_id)
            print(f"✅ 画像アセット準備完了 (asset_id={asset_id})")
        except Exception as ue:
            if args.allow_text_fallback:
                print(f"⚠️ 画像アップロード失敗のためテキストのみで続行します: {ue}")
                asset_id = None
            else:
                raise

    # Buffer createPost 実行
    post_res = client.create_post(
        channel_id=channel_id,
        text=payload["text"],
        mode=effective_mode,
        asset_id=asset_id,
        reply_text=payload["reply_text"],
        due_at=due_at_utc,
    )
    print(f"🚀 Buffer 投入成功! post_id={post_res.get('id')} | status={post_res.get('status')} | dueAt={post_res.get('dueAt')}")

    # 投稿済み状態へ記録
    if art_id not in store_state["posted_ids"]:
        store_state["posted_ids"].append(art_id)
    store_state["last_posted_date"] = today_str
    store_state["history"].append({
        "id": art_id,
        "title": article.get("title", ""),
        "buffer_post_id": post_res.get("id", ""),
        "buffer_status": post_res.get("status", ""),
        "buffer_mode": effective_mode,
        "due_at": post_res.get("dueAt", "") or (due_at_utc or ""),
        "url_mode": payload["mode_resolved"],
        "asset_id": asset_id or "",
        "posted_at_jst": now_jst.isoformat(),
    })
    # 履歴は直近100件を保持
    store_state["history"] = store_state["history"][-100:]
    return True


def main():
    parser = argparse.ArgumentParser(description="ほぽりん・イケロ・おにごん Buffer GraphQL API 自動投稿ツール")
    parser.add_argument("--list-channels", action="store_true", help="連携済みBufferチャンネルID一覧を表示")
    parser.add_argument("--store", choices=["hoporin", "ikero", "onigon", "all"], default="all", help="対象ストア (default: all)")
    parser.add_argument("--dry-run", action="store_true", help="APIへ送信せず投稿予定内容・文字数・画像を確認")
    parser.add_argument("--mode", choices=["auto", "customScheduled", "addToQueue", "shareNow", "shareNext"], default="auto", help="Buffer投入モード (auto: 各店舗ゴールデンタイム customScheduled 固定予約)")
    parser.add_argument("--url-mode", choices=["auto", "profile", "url", "thread"], default="auto", help="URL運用モード (auto: スレッド返信で直URL)")
    parser.add_argument("--spinoff-mode", choices=["thread", "url", "profile"], default="thread", help="番外編(spinoff)記事の投稿方式")
    parser.add_argument("--slug", default=None, help="特定記事のID/slugを指定して投稿")
    parser.add_argument("--max-queue", type=int, default=10, help="Bufferキュー上限安全ガード (Freeプラン=10)")
    parser.add_argument("--force-today", action="store_true", help="当日すでに1件投稿済みでも強制実行")
    parser.add_argument("--force-repost", action="store_true", help="投稿済みIDでも再投入を許可")
    parser.add_argument("--no-image", action="store_true", help="画像添付を無効化")
    parser.add_argument("--allow-text-fallback", action="store_true", help="画像アップロード失敗時にテキストのみで続行")
    args = parser.parse_args()

    api_key = (os.environ.get("BUFFER_API_KEY") or "").strip()

    if args.list_channels:
        cmd_list_channels(api_key)
        return

    now_jst = datetime.now(JST)
    print(f"🕒 実行時刻 (JST): {now_jst.strftime('%Y-%m-%d %H:%M:%S')} | store={args.store} | dry_run={args.dry_run}")

    client = None
    org_id = None
    if not args.dry_run:
        if not api_key:
            print("❌ BUFFER_API_KEY が未設定です（ドライランには --dry-run を使用してください）。", file=sys.stderr)
            sys.exit(1)
        client = BufferClient(api_key)
        org_id = resolve_org_id(client)
        print(f"🏢 Buffer Organization ID: {org_id}")

    state = load_state()
    targets = ["hoporin", "ikero", "onigon"] if args.store == "all" else [args.store]
    any_updated = False
    had_error = False

    for store_key in targets:
        try:
            updated = process_store(store_key, args, state, now_jst, client=client, org_id=org_id)
            if updated:
                any_updated = True
        except Exception as e:
            had_error = True
            print(f"❌ [{store_key}] 投稿処理でエラーが発生しました: {e}", file=sys.stderr)

    if any_updated and not args.dry_run:
        save_state(state)
        print(f"\n💾 投稿状態を保存しました: {STATE_FILE}")

    if had_error:
        sys.exit(1)


if __name__ == "__main__":
    main()
