#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
store5/scripts/post_to_threads.py
5号店ソラ（@sorajapannote）向け Meta公式 Threads API（完全無料）自動投稿スクリプト
- 親投稿: 固有アニメ絵／実写写真付き＋会話調の自然な英語（URLなし・ハッシュタグなし・topic_tag='Japan Travel'）
- 自動リプライ: 親投稿への返信（reply_to_id）としてブログ記事URLを自然に添える
- 投稿済み管理: store5/articles/threads_posted.json で二重投稿を完全防止
- 必要なGitHub Secretは基本 `THREADS_ACCESS_TOKEN` のみ（USER IDは /v1.0/me から自動取得！）
"""

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE5_DIR = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(STORE5_DIR, "articles", "articles.json")
POSTED_JSON = os.path.join(STORE5_DIR, "articles", "threads_posted.json")

SITE_URL = "https://sora.lilipat-cosme-bayarts.com"
API_BASE = "https://graph.threads.net/v1.0"
JST = timezone(timedelta(hours=9))


def api_request(method: str, url: str, form_data: dict = None) -> dict:
    data = None
    headers = {"User-Agent": "SorasJapanNotebook/1.0"}
    if form_data is not None:
        data = urllib.parse.urlencode(form_data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Threads API HTTP {e.code}: {body[:400]}") from e


def get_me(token: str) -> dict:
    qs = urllib.parse.urlencode({"fields": "id,username,name", "access_token": token})
    return api_request("GET", f"{API_BASE}/me?{qs}")


def wait_container_finished(container_id: str, token: str, max_wait_sec: int = 40) -> bool:
    deadline = time.time() + max_wait_sec
    while time.time() < deadline:
        qs = urllib.parse.urlencode({"fields": "status,error_message", "access_token": token})
        res = api_request("GET", f"{API_BASE}/{container_id}?{qs}")
        st = (res.get("status") or "").upper()
        if st == "FINISHED":
            return True
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {container_id} failed: {res}")
        time.sleep(3)
    return True


def publish_container(user_id: str, container_id: str, token: str) -> str:
    last_err = None
    for attempt in range(3):
        try:
            res = api_request(
                "POST",
                f"{API_BASE}/{user_id}/threads_publish",
                {"creation_id": container_id, "access_token": token},
            )
            if res.get("id"):
                return str(res["id"])
        except Exception as e:
            last_err = e
            time.sleep(4 * (attempt + 1))
    raise RuntimeError(f"threads_publish failed: {last_err}")


def build_threads_copy(article: dict) -> tuple[str, str, str, str]:
    slug = article["slug"]
    article_url = f"{SITE_URL}/articles/{slug}/"
    img_rel = article.get("image") or "/assets/sora_hero.jpg"
    image_url = img_rel if img_rel.startswith("http") else f"{SITE_URL}{img_rel}"

    # 1. Threads専用テキスト優先（URLと#ハッシュタグを除去して自然な会話調に）
    raw_main = (article.get("threads_post_text") or "").strip()
    if not raw_main:
        base = (article.get("x_post_text") or "").strip()
        base = re.sub(r"#\S+", "", base)
        base = re.sub(r"https?://\S+", "", base).strip()
        if base:
            if not base.endswith("?"):
                base += "\n\nHave you ever noticed this in Japan, or is it on your next trip list?"
            raw_main = base
        else:
            title = article.get("title", "")
            subtitle = article.get("subtitle") or article.get("summary", "")
            raw_main = f"{title}\n\n{subtitle}\n\nWould you try this on a trip to Japan?"

    main_text = re.sub(r"https?://\S+", "", raw_main).strip()[:480]

    reply_lead = (
        article.get("threads_reply_text")
        or article.get("x_reply_text")
        or "If you're planning a trip soon, I jotted down the full local notes and practical details here:"
    ).strip()
    reply_lead = re.sub(r"https?://\S+", "", reply_lead).strip()
    reply_text = f"{reply_lead}\n{article_url}"

    cat = article.get("category", "souvenir")
    topic_tag = "Japan Travel" if cat != "konbini" else "Japanese Food"
    return main_text, reply_text, image_url, topic_tag


def load_posted() -> dict:
    if os.path.exists(POSTED_JSON):
        try:
            with open(POSTED_JSON, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"posted_slugs": [], "history": []}


def save_posted(state: dict):
    with open(POSTED_JSON, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def refresh_long_lived_token(token: str) -> dict:
    qs = urllib.parse.urlencode({"grant_type": "th_refresh_token", "access_token": token})
    return api_request("GET", f"https://graph.threads.net/refresh_access_token?{qs}")


def main():
    parser = argparse.ArgumentParser(description="Store 5 (Sora) Official Meta Threads API Poster")
    parser.add_argument("--check", action="store_true", help="トークン疎通チェックのみ（投稿しない）")
    parser.add_argument("--dry-run", action="store_true", help="投稿予定内容のプレビューのみ（投稿しない）")
    parser.add_argument("--refresh-token", action="store_true", help="長期トークンのリフレッシュ確認")
    parser.add_argument("--slug", default="", help="特定スラッグの記事を指定して投稿")
    args = parser.parse_args()

    token = (os.environ.get("THREADS_ACCESS_TOKEN") or "").strip()
    user_id = (os.environ.get("THREADS_USER_ID") or "").strip()

    if not os.path.exists(ARTICLES_JSON):
        print("⚠️ store5/articles/articles.json が見つかりません。")
        return

    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        articles = json.load(f)

    state = load_posted()
    posted_set = set(state.get("posted_slugs") or [])

    if args.slug:
        target = next((a for a in articles if a.get("slug") == args.slug), None)
    else:
        target = next((a for a in articles if a.get("slug") not in posted_set), None)

    if args.dry_run:
        if not target:
            print("ℹ️ 未投稿のソラ記事はありません。")
            return
        main_t, reply_t, img_u, tag = build_threads_copy(target)
        print("=== [DRY-RUN] Threads Post Preview ===")
        print("Slug     :", target["slug"])
        print("TopicTag :", tag)
        print("ImageURL :", img_u)
        print("MAIN     :\n" + main_t)
        print("REPLY    :\n" + reply_t)
        return

    if not token:
        print("INFO: THREADS_ACCESS_TOKEN が未設定のため、Threads自動投稿をスキップしました。")
        return

    if args.refresh_token:
        res = refresh_long_lived_token(token)
        days = round(int(res.get("expires_in", 0)) / 86400, 1)
        print(f"✅ Threads token refresh check OK! New validity: ~{days} days")
        return

    me = get_me(token)
    resolved_uid = user_id or str(me.get("id") or "")
    username = me.get("username") or "sorajapannote"
    print(f"✅ Threads API 認証OK: @{username} (user_id={resolved_uid})")

    if args.check:
        return

    if not target:
        print("ℹ️ すべてのソラ記事はすでにThreadsへ投稿済みです。")
        return

    main_t, reply_t, img_u, tag = build_threads_copy(target)
    print(f"🧵 Threadsへ投稿中: {target['slug']} (topic_tag={tag})")

    # Step 1: 親投稿コンテナ作成（画像付き・URLなし）
    container_params = {
        "media_type": "IMAGE",
        "image_url": img_u,
        "text": main_t,
        "topic_tag": tag,
        "access_token": token,
    }
    try:
        c_res = api_request("POST", f"{API_BASE}/{resolved_uid}/threads", container_params)
    except Exception as e:
        # topic_tag非対応エラー時の安全フォールバック
        print(f"ℹ️ Retrying without topic_tag ({str(e)[:120]})")
        container_params.pop("topic_tag", None)
        c_res = api_request("POST", f"{API_BASE}/{resolved_uid}/threads", container_params)

    container_id = str(c_res["id"])
    wait_container_finished(container_id, token)
    root_id = publish_container(resolved_uid, container_id, token)
    print(f"🎉 Threads親投稿を公開しました！ (post_id={root_id})")

    # Step 2: 自動リプライで記事URLを返信
    reply_id = None
    try:
        time.sleep(3)
        r_res = api_request(
            "POST",
            f"{API_BASE}/{resolved_uid}/threads",
            {
                "media_type": "TEXT",
                "text": reply_t,
                "reply_to_id": root_id,
                "access_token": token,
            },
        )
        r_cid = str(r_res["id"])
        wait_container_finished(r_cid, token, max_wait_sec=25)
        reply_id = publish_container(resolved_uid, r_cid, token)
        print(f"💬 Threads自動リプライ（記事URL）を公開しました！ (reply_id={reply_id})")
    except Exception as e:
        print(f"⚠️ リプライ投稿はスキップされました（親投稿は公開済み）: {e}")

    # 履歴保存
    state.setdefault("posted_slugs", []).append(target["slug"])
    state.setdefault("history", []).insert(
        0,
        {
            "slug": target["slug"],
            "title": target.get("title", ""),
            "post_id": root_id,
            "reply_id": reply_id,
            "posted_at": datetime.now(JST).isoformat(),
        },
    )
    state["history"] = state["history"][:100]
    save_posted(state)
    print(f"💾 投稿履歴を保存しました: {POSTED_JSON}")


if __name__ == "__main__":
    main()
