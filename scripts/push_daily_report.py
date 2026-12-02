#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/push_daily_report.py
GitHub Actions (.github/workflows/daily.yml) の末尾から自動実行され、
1〜5号店の本日の新着記事・累計記事数を「オーナー専用 統合レポートサイト」
(https://viral-report-hub.store2-cosme.workers.dev/dashboard) の日次タブへ自動同期する。
"""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_WORKER_URL = "https://viral-report-hub.store2-cosme.workers.dev"

STORES = [
    {
        "key": "store1",
        "name": "1号店：ほぽりん（公的ライフハック）",
        "json_path": "articles/articles.json",
        "site_url": "https://hoporin.lilipat-cosme-bayarts.com",
        "url_pattern": "https://hoporin.lilipat-cosme-bayarts.com/articles/{slug}.html",
        "x_handle": "ramune_lilipat",
    },
    {
        "key": "store2",
        "name": "2号店：イケロ（コスメ成分ラボ）",
        "json_path": "store2/articles/articles.json",
        "site_url": "https://lilipat-cosme-bayarts.com",
        "url_pattern": "https://lilipat-cosme-bayarts.com/articles/{slug}.html",
        "x_handle": "ikero_lab",
    },
    {
        "key": "store3",
        "name": "3号店：オニゴン（深夜エンタメ）",
        "json_path": "store3/articles/articles.json",
        "site_url": "https://onigon-night-lab.pages.dev",
        "url_pattern": "https://onigon-night-lab.pages.dev/articles/{slug}.html",
        "x_handle": "Onigon_yfks",
    },
    {
        "key": "store4",
        "name": "4号店：ゼウス（バズハック）",
        "json_path": "store4/articles/articles.json",
        "site_url": "https://buzzhack-zeus.pages.dev",
        "url_pattern": "https://buzzhack-zeus.pages.dev/articles/{slug}.html",
        "x_handle": "",
    },
    {
        "key": "store5",
        "name": "5号店：ソラ（Sora's Japan Notebook）",
        "json_path": "store5/articles/articles.json",
        "site_url": "https://sora.lilipat-cosme-bayarts.com",
        "url_pattern": "https://sora.lilipat-cosme-bayarts.com/articles/{slug}/",
        "x_handle": "SoraJapanNote",
    },
]


def build_daily_payload() -> dict:
    now_jst = datetime.now(JST)
    today_str = now_jst.strftime("%Y-%m-%d")

    stores_out = []
    total_articles = 0
    today_new_count = 0

    for st in STORES:
        full_path = os.path.join(REPO_ROOT, st["json_path"])
        articles = []
        if os.path.exists(full_path):
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                articles = data if isinstance(data, list) else (data.get("articles") or [])
            except Exception as e:
                print(f"WARN: failed to read {st['json_path']}: {e}")

        total_articles += len(articles)

        def fmt_article(a: dict) -> dict:
            slug = a.get("slug") or a.get("id") or ""
            date_val = str(a.get("date") or a.get("published_at") or "")[:10]
            return {
                "slug": slug,
                "title": a.get("title") or slug,
                "date": date_val,
                "category": a.get("category_label") or a.get("category") or "",
                "url": st["url_pattern"].format(slug=slug) if slug else st["site_url"],
            }

        formatted = [fmt_article(a) for a in articles if isinstance(a, dict)]
        today_arts = [a for a in formatted if a["date"] == today_str]
        today_new_count += len(today_arts)

        stores_out.append(
            {
                "key": st["key"],
                "name": st["name"],
                "site_url": st["site_url"],
                "x_handle": st["x_handle"],
                "total_articles": len(formatted),
                "updated_today": len(today_arts) > 0,
                "today_articles": today_arts[:10],
                "recent_articles": formatted[:3],
            }
        )

    updated_flags = [
        f"Store{i}"
        for i in (1, 2, 3, 4, 5)
        if os.environ.get(f"STORE{i}_UPDATED", "").lower() == "true"
    ]
    run_note = f"直近デプロイ: {', '.join(updated_flags)}" if updated_flags else "定期チェック同期"

    return {
        "date_jst": today_str,
        "updated_at": now_jst.isoformat(),
        "total_articles": total_articles,
        "today_new_count": today_new_count,
        "run_note": run_note,
        "stores": stores_out,
    }


def main():
    api_secret = (os.environ.get("WEEKLY_REPORT_API_SECRET") or "").strip()
    worker_url = (os.environ.get("WEEKLY_REPORT_WORKER_URL") or DEFAULT_WORKER_URL).rstrip("/")

    payload = build_daily_payload()
    print(
        f"📰 日次レポート集計完了 ({payload['date_jst']}): "
        f"累計 {payload['total_articles']}件 / 本日新着 +{payload['today_new_count']}件"
    )

    if not api_secret:
        print("INFO: WEEKLY_REPORT_API_SECRET が未設定のため、専用レポートサイト同期をスキップしました。")
        return

    url = f"{worker_url}/api/daily-report"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_secret}",
            "Content-Type": "application/json",
            "User-Agent": "kouteki-daily-report-sync/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            print(f"✅ 統合オーナーレポートサイト（日次タブ）へ同期しました: {res.get('dashboard_url')}")
    except urllib.error.HTTPError as e:
        print(f"⚠️ 日次レポート同期HTTPエラー {e.code}: {e.read().decode('utf-8', errors='ignore')[:200]}")
    except Exception as e:
        print(f"⚠️ 日次レポート同期エラー（記事公開自体は成功済み）: {e}")


if __name__ == "__main__":
    main()
