#!/usr/bin/env python3
"""
2号店・イケロ（store2）記事別マルチテーマ・サムネイル自動生成エンジン (1280x670)
- 毎回同じ暗い対比サムネになるマンネリを解消するため、6種のエディトリアル配色＆レイアウトを自動ローテーション
- Pure Pillow 実装（GitHub Actions Ubuntu / ローカル両対応・外部APIクォータ不要）
"""

import hashlib
import os
import re
from PIL import Image, ImageDraw, ImageFont, ImageOps

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")
AVATAR_PATH = os.path.join(ASSETS_DIR, "ikero_avatar.jpg")

THEMES = [
    {
        "id": "botanical_sage",
        "label": "BOTANICAL LAB NOTE",
        "bg_top": (244, 249, 244),
        "bg_bottom": (224, 238, 227),
        "card_bg": (255, 255, 255),
        "accent": (36, 114, 82),
        "accent_soft": (220, 242, 231),
        "title_color": (20, 44, 34),
        "sub_color": (68, 92, 80),
        "pill_bg": (24, 78, 56),
        "pill_text": (236, 252, 243),
        "border": (172, 208, 188),
        "serif": True,
        "layout": "polaroid_right",
    },
    {
        "id": "pure_aqua",
        "label": "SCIENCE & FORMULA",
        "bg_top": (240, 248, 253),
        "bg_bottom": (218, 236, 248),
        "card_bg": (255, 255, 255),
        "accent": (18, 112, 148),
        "accent_soft": (219, 240, 250),
        "title_color": (18, 38, 56),
        "sub_color": (64, 88, 108),
        "pill_bg": (16, 86, 118),
        "pill_text": (235, 249, 255),
        "border": (168, 206, 228),
        "serif": False,
        "layout": "circle_right",
    },
    {
        "id": "warm_amber",
        "label": "COSME ESSAY & PICK",
        "bg_top": (253, 248, 238),
        "bg_bottom": (242, 229, 206),
        "card_bg": (255, 253, 248),
        "accent": (180, 92, 54),
        "accent_soft": (249, 234, 214),
        "title_color": (42, 30, 22),
        "sub_color": (102, 78, 60),
        "pill_bg": (146, 68, 38),
        "pill_text": (255, 246, 234),
        "border": (218, 188, 146),
        "serif": True,
        "layout": "polaroid_right",
    },
    {
        "id": "rose_editorial",
        "label": "DAILY SKINCARE FILE",
        "bg_top": (253, 244, 246),
        "bg_bottom": (244, 224, 231),
        "card_bg": (255, 252, 253),
        "accent": (176, 62, 102),
        "accent_soft": (250, 228, 236),
        "title_color": (52, 24, 36),
        "sub_color": (106, 68, 82),
        "pill_bg": (144, 44, 82),
        "pill_text": (255, 242, 247),
        "border": (224, 182, 198),
        "serif": False,
        "layout": "circle_right",
    },
    {
        "id": "navy_journal",
        "label": "IKERO RESEARCH JOURNAL",
        "bg_top": (24, 36, 54),
        "bg_bottom": (16, 24, 38),
        "card_bg": (34, 49, 72),
        "accent": (232, 194, 114),
        "accent_soft": (46, 65, 94),
        "title_color": (248, 245, 238),
        "sub_color": (198, 210, 226),
        "pill_bg": (232, 194, 114),
        "pill_text": (22, 32, 48),
        "border": (92, 112, 142),
        "serif": True,
        "layout": "circle_right",
    },
    {
        "id": "sand_olive",
        "label": "INGREDIENT FIELD NOTE",
        "bg_top": (248, 245, 236),
        "bg_bottom": (232, 228, 210),
        "card_bg": (255, 254, 250),
        "accent": (96, 116, 58),
        "accent_soft": (234, 240, 220),
        "title_color": (38, 44, 28),
        "sub_color": (88, 96, 72),
        "pill_bg": (72, 90, 44),
        "pill_text": (246, 250, 238),
        "border": (192, 198, 166),
        "serif": False,
        "layout": "polaroid_right",
    },
]


def load_jp_font(size: int, serif: bool = False):
    serif_paths = [
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSerifCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    ]
    sans_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
        "C:/Windows/Fonts/meiryob.ttc",
        "C:/Windows/Fonts/YuGothB.ttc",
    ]
    candidates = (serif_paths + sans_paths) if serif else (sans_paths + serif_paths)
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def wrap_japanese_text(draw, text, font, max_width, max_lines=3):
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return []
    lines = []
    cur = ""
    for ch in text:
        trial = cur + ch
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = ch
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    elif cur and len(lines) == max_lines:
        last = lines[-1]
        while last and draw.textbbox((0, 0), last + "…", font=font)[2] > max_width:
            last = last[:-1]
        lines[-1] = last + "…"
    return lines


def pick_theme(slug: str, category: str = "", explicit_index=None):
    if explicit_index is not None:
        return THEMES[int(explicit_index) % len(THEMES)]
    digest = int(hashlib.md5(f"{slug}:{category}".encode("utf-8")).hexdigest()[:8], 16)
    return THEMES[digest % len(THEMES)]


def _draw_gradient_bg(w, h, top_rgb, bottom_rgb):
    img = Image.new("RGB", (w, h), top_rgb)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        ratio = y / max(1, h - 1)
        r = int(top_rgb[0] * (1 - ratio) + bottom_rgb[0] * ratio)
        g = int(top_rgb[1] * (1 - ratio) + bottom_rgb[1] * ratio)
        b = int(top_rgb[2] * (1 - ratio) + bottom_rgb[2] * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return img


def _clean_display_title(title: str) -> str:
    # 先頭の【〜】を分離しやすいように整形しつつ本文用見出しを返す
    t = (title or "").strip()
    return t


def generate_article_thumbnail(article: dict, output_path: str = None, theme_index=None) -> str:
    """記事メタデータから 1280x670 のエディトリアル調サムネイルを生成"""
    W, H = 1280, 670
    slug = article.get("slug", "article")
    title = _clean_display_title(article.get("title", "コスメ成分ラボ"))
    category = article.get("category", "成分解析")
    ingredient = (
        article.get("ingredient_display_name")
        or (article.get("tags") or [""])[0]
        or category
    )
    matched_products = article.get("matched_products") or []
    sub_text = (article.get("contrast_sub") or article.get("summary") or "").strip()
    date_str = article.get("date", "")

    theme = pick_theme(slug, category, explicit_index=theme_index)
    if not output_path:
        os.makedirs(ASSETS_DIR, exist_ok=True)
        output_path = os.path.join(ASSETS_DIR, f"thumb_{slug}.jpg")

    canvas = _draw_gradient_bg(W, H, theme["bg_top"], theme["bg_bottom"]).convert("RGBA")
    draw = ImageDraw.Draw(canvas)

    # 背景ドット装飾（控えめで紙面風）
    dot_color = (*theme["border"], 75)
    for x in range(28, W, 34):
        for y in range(28, H, 34):
            draw.ellipse([x - 1, y - 1, x + 1, y + 1], fill=dot_color)

    # 外枠フレーム（雑誌カード調）
    margin = 30
    draw.rounded_rectangle(
        [margin, margin, W - margin, H - margin],
        radius=20,
        fill=(*theme["card_bg"], 232),
        outline=(*theme["border"], 220),
        width=2,
    )
    # 左サイドアクセントライン
    draw.rounded_rectangle(
        [margin + 18, margin + 22, margin + 27, H - margin - 22],
        radius=5,
        fill=(*theme["accent"], 255),
    )

    # 左カラム領域 (x: 82 .. 820)
    left_x = 84
    max_text_w = 720

    # 1. 上段メタピル（カテゴリ + テーマラベル）
    f_pill = load_jp_font(22, serif=False)
    f_meta = load_jp_font(18, serif=False)
    pill_text = f"  {category}  "
    pb = draw.textbbox((0, 0), pill_text, font=f_pill)
    pw = (pb[2] - pb[0]) + 18
    ph = (pb[3] - pb[1]) + 18
    draw.rounded_rectangle([left_x, 66, left_x + pw, 66 + ph], radius=999, fill=(*theme["pill_bg"], 255))
    draw.text((left_x + 9, 66 + 6), pill_text, font=f_pill, fill=(*theme["pill_text"], 255))

    label_x = left_x + pw + 18
    draw.text((label_x, 76), f"{theme['label']}  |  {date_str}", font=f_meta, fill=(*theme["sub_color"], 210))

    # 2. 注目成分キッカー
    f_kicker = load_jp_font(24, serif=False)
    kicker_y = 132
    draw.rectangle([left_x, kicker_y + 13, left_x + 28, kicker_y + 17], fill=(*theme["accent"], 255))
    draw.text((left_x + 38, kicker_y), f"注目成分：{ingredient}", font=f_kicker, fill=(*theme["accent"], 255))

    # 3. メイン見出し（自動折り返し・最大3行・末尾1〜3文字の孤立行を自動回避）
    clean_title = re.sub(r"^【([^】]+)】\s*", r"\1｜", title)
    chosen_font_size = 44
    f_title = load_jp_font(chosen_font_size, serif=theme["serif"])
    title_lines = wrap_japanese_text(draw, clean_title, f_title, max_text_w, max_lines=3)
    if len(title_lines) <= 2:
        f_big = load_jp_font(48, serif=theme["serif"])
        big_lines = wrap_japanese_text(draw, clean_title, f_big, max_text_w, max_lines=3)
        if len(big_lines) <= 2:
            chosen_font_size = 48
            f_title = f_big
            title_lines = big_lines
    elif len(title_lines) == 3 and len(title_lines[-1].rstrip("…")) <= 3:
        for try_sz in (41, 39, 37):
            f_try = load_jp_font(try_sz, serif=theme["serif"])
            try_lines = wrap_japanese_text(draw, clean_title, f_try, max_text_w, max_lines=3)
            if len(try_lines) <= 2 or len(try_lines[-1].rstrip("…")) > 3:
                chosen_font_size = try_sz
                f_title = f_try
                title_lines = try_lines
                break

    ty = 182
    line_h = int(chosen_font_size * 1.34)
    for line in title_lines:
        draw.text((left_x, ty), line, font=f_title, fill=(*theme["title_color"], 255))
        ty += line_h

    # 4. サブコピーボックス
    sub_y = max(ty + 18, 376)
    f_sub = load_jp_font(22, serif=False)
    sub_lines = wrap_japanese_text(draw, sub_text, f_sub, max_text_w - 40, max_lines=2)
    box_h = max(62, 22 + len(sub_lines) * 32)
    draw.rounded_rectangle(
        [left_x, sub_y, left_x + max_text_w, sub_y + box_h],
        radius=12,
        fill=(*theme["accent_soft"], 220),
    )
    draw.rectangle([left_x, sub_y, left_x + 6, sub_y + box_h], fill=(*theme["accent"], 255))
    sy = sub_y + 12
    for sl in sub_lines:
        draw.text((left_x + 22, sy), sl, font=f_sub, fill=(*theme["title_color"], 235))
        sy += 32

    # 5. 下部チップ（配合剤型 or タグを最大3個）
    chips = []
    if matched_products:
        for p in matched_products[:3]:
            df = (p.get("dosage_form") or "").strip()
            if df and df not in chips:
                chips.append(f"配合例：{df}")
    if not chips:
        for tg in (article.get("tags") or [])[:3]:
            chips.append(f"#{tg}")

    chip_y = sub_y + box_h + 22
    if chip_y < H - 108:
        f_chip = load_jp_font(19, serif=False)
        cx = left_x
        for ch_text in chips[:3]:
            cb = draw.textbbox((0, 0), ch_text, font=f_chip)
            cw = (cb[2] - cb[0]) + 28
            ch_h = (cb[3] - cb[1]) + 14
            if cx + cw > left_x + max_text_w:
                break
            draw.rounded_rectangle(
                [cx, chip_y, cx + cw, chip_y + ch_h],
                radius=8,
                fill=(*theme["card_bg"], 255),
                outline=(*theme["border"], 255),
                width=2,
            )
            draw.text((cx + 14, chip_y + 5), ch_text, font=f_chip, fill=(*theme["title_color"], 225))
            cx += cw + 12

    # 6. フッター署名
    f_foot = load_jp_font(18, serif=False)
    draw.line([(left_x, H - 78), (left_x + max_text_w, H - 78)], fill=(*theme["border"], 180), width=1)
    draw.text((left_x, H - 64), "IKERO COSME LAB  —  知恵の白キツネ研究員 イケロの成分ノート", font=f_foot, fill=(*theme["sub_color"], 210))

    # 7. 右カラム：イケロの肖像（テーマごとにポラロイド調 or 円形エンブレム調を切替）
    if os.path.exists(AVATAR_PATH):
        avatar = Image.open(AVATAR_PATH).convert("RGBA")
        if theme["layout"] == "polaroid_right":
            # ポラロイドカード風
            img_size = 286
            avatar_sq = ImageOps.fit(avatar, (img_size, img_size), method=Image.Resampling.LANCZOS)
            card_w, card_h = img_size + 32, img_size + 78
            pol = Image.new("RGBA", (card_w, card_h), (255, 255, 255, 255))
            pd = ImageDraw.Draw(pol)
            pd.rectangle([0, 0, card_w - 1, card_h - 1], outline=(*theme["border"], 220), width=2)
            pol.paste(avatar_sq, (16, 16), avatar_sq)
            f_cap = load_jp_font(19, serif=True)
            cap_text = "Ikero Lab Note"
            cb = pd.textbbox((0, 0), cap_text, font=f_cap)
            pd.text(((card_w - (cb[2] - cb[0])) // 2, img_size + 30), cap_text, font=f_cap, fill=(75, 65, 58, 255))

            # 軽く傾けて貼り付け
            rotated = pol.rotate(-3, resample=Image.Resampling.BICUBIC, expand=True)
            px = 865
            py = (H - rotated.height) // 2 - 4
            # 影
            shadow = Image.new("RGBA", rotated.size, (0, 0, 0, 0))
            s_alpha = rotated.split()[3].point(lambda p: int(p * 0.16))
            shadow.putalpha(s_alpha)
            canvas.alpha_composite(shadow, (px + 10, py + 12))
            canvas.alpha_composite(rotated, (px, py))
        else:
            # クリーン円形メダリオン＋リング装飾
            dia = 304
            avatar_sq = ImageOps.fit(avatar, (dia, dia), method=Image.Resampling.LANCZOS)
            mask = Image.new("L", (dia, dia), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, dia - 1, dia - 1], fill=255)

            cx, cy = 1030, H // 2 - 12
            # 外周装飾リング
            draw.ellipse(
                [cx - dia // 2 - 18, cy - dia // 2 - 18, cx + dia // 2 + 18, cy + dia // 2 + 18],
                fill=(*theme["accent_soft"], 180),
                outline=(*theme["accent"], 220),
                width=3,
            )
            draw.ellipse(
                [cx - dia // 2 - 6, cy - dia // 2 - 6, cx + dia // 2 + 6, cy + dia // 2 + 6],
                fill=(255, 255, 255, 255),
            )
            canvas.paste(avatar_sq, (cx - dia // 2, cy - dia // 2), mask)

            # 下部ラベルバッジ
            f_badge = load_jp_font(20, serif=False)
            b_txt = f"成分解析｜{ingredient[:10]}"
            bb = draw.textbbox((0, 0), b_txt, font=f_badge)
            bw = (bb[2] - bb[0]) + 34
            bh = (bb[3] - bb[1]) + 16
            bx = cx - bw // 2
            by = cy + dia // 2 + 26
            draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=999, fill=(*theme["pill_bg"], 255))
            draw.text((bx + 17, by + 6), b_txt, font=f_badge, fill=(*theme["pill_text"], 255))

    final_rgb = canvas.convert("RGB")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    final_rgb.save(output_path, "JPEG", quality=92, optimize=True)
    print(f"🎨 [Store 2 Thumbnail] Generated ({theme['id']}): {output_path}")
    return output_path


if __name__ == "__main__":
    import json
    articles_json = os.path.join(PROJECT_ROOT, "articles", "articles.json")
    with open(articles_json, "r", encoding="utf-8") as f:
        arts = json.load(f)
    for idx, a in enumerate(arts[:3]):
        if not a.get("image"):
            generate_article_thumbnail(a, theme_index=idx)
