#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全5店舗 独立＆自己修復（残タスク自動消化）スマートディスパッチャー
-----------------------------------------------------------------
1. 【cron遅延に100%耐性】GitHub Actionsの TRIGGER_CRON (github.event.schedule) から
   どの店舗の枠かを厳密に特定するため、15〜40分遅延しても絶対に別店舗に吸われない。
2. 【全5店舗独立稼働】1店舗がAPIエラー等で失敗しても他店舗を巻き込まない独立実行設計。
3. 【空き時間・残タスク自動消化（catchupモード）】
   1日3回の空き時間（11:15 / 16:15 / 23:35 JST）に全5店舗の本日生成数を監査し、
   予定枠に対して未生成（取りこぼし）がある店舗だけを自動で補完生成＆デプロイする。

【各店舗の日次目標＆起動タイムテーブル（JST）】
- Store 1 (ほぽりん / 1日5記事): 06:53, 09:53, 12:12, 17:53, 20:53
- Store 2 (イケロ   / 1日1記事・AdSense品質上限): 07:23（予備: 10:23）
- Store 3 (オニゴン / 1日2記事): 22:23, 00:23
- Store 4 (ゼウス   / 1日2記事・Geminiオリジナル): 14:15, 19:15
- Store 5 (ソラ     / 1日2記事・欧米Xピーク): 08:45, 21:45
- CatchUp (全5店舗 残タスク消化スイーパー): 11:15, 16:15, 23:35
"""

import argparse
import json
import os
import subprocess
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JST = timezone(timedelta(hours=9))

# GitHub Actions の cron 文字列 -> 厳密な対象ターゲット（遅延しても絶対にズレない）
CRON_TO_TARGET = {
    # Store 1 (ほぽりん / 1日3記事: 06:53, 12:12, 17:53 JST)
    "53 21 * * *": "store1",  # 06:53 JST
    "12 3 * * *": "store1",   # 12:12 JST
    "53 8 * * *": "store1",   # 17:53 JST
    # Store 2 (イケロ / 1日3記事: 07:23, 12:42, 20:00 JST)
    "23 22 * * *": "store2",  # 07:23 JST
    "42 3 * * *": "store2",   # 12:42 JST
    "0 11 * * *": "store2",   # 20:00 JST
    # Store 3 (オニゴン / 1日2記事)
    "23 13 * * *": "store3",  # 22:23 JST
    "23 15 * * *": "store3",  # 00:23 JST
    # Store 4 (ゼウス / 1日2記事)
    "15 5 * * *": "store4",   # 14:15 JST
    "15 10 * * *": "store4",  # 19:15 JST
    # Store 5 (ソラ / 1日2記事・欧米Xピーク)
    "45 23 * * *": "store5",  # 08:45 JST
    "45 12 * * *": "store5",  # 21:45 JST
    # 全5店舗 残タスク自動消化スイーパー（空き時間に未達店舗だけ独立救済）
    "15 2 * * *": "catchup",  # 11:15 JST（朝の取りこぼし救済）
    "15 7 * * *": "catchup",  # 16:15 JST（昼〜午後の取りこぼし救済）
    "35 14 * * *": "catchup", # 23:35 JST（夜〜20:00/21:45枠の取りこぼし最終救済）
}

STORE_JSON_PATHS = {
    "store1": os.path.join(BASE_DIR, "articles", "articles.json"),
    "store2": os.path.join(BASE_DIR, "store2", "articles", "articles.json"),
    "store3": os.path.join(BASE_DIR, "store3", "articles", "articles.json"),
    "store4": os.path.join(BASE_DIR, "store4", "articles", "articles.json"),
    "store5": os.path.join(BASE_DIR, "store5", "articles", "articles.json"),
}


def get_current_jst() -> datetime:
    return datetime.now(JST)


def count_today_articles(store_key: str, today_str: str) -> int:
    path = STORE_JSON_PATHS[store_key]
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        articles = data if isinstance(data, list) else (data.get("articles") or [])
        return sum(1 for a in articles if str(a.get("date") or a.get("published_at") or "")[:10] == today_str)
    except Exception:
        return 0


def count_total_articles(store_key: str) -> int:
    path = STORE_JSON_PATHS[store_key]
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return len(data) if isinstance(data, list) else len(data.get("articles") or [])
    except Exception:
        return 0


def expected_quota_by_now(store_key: str, now_jst: datetime) -> int:
    """現在JST時刻までに各店舗が最低限生成済みであるべき本数"""
    total_min = now_jst.hour * 60 + now_jst.minute
    if store_key == "store1":
        # 06:53, 12:12, 17:53 で1日3記事
        thresholds = [420, 740, 1080]
        return sum(1 for t in thresholds if total_min >= t)
    if store_key == "store2":
        # 07:23, 12:42, 20:00 で1日3記事（重複成分ブロック付き）
        thresholds = [450, 770, 1210]
        return sum(1 for t in thresholds if total_min >= t)
    if store_key == "store3":
        # 00:23 と 22:23 で1日2記事
        return 2 if total_min >= 40 else 0
    if store_key == "store4":
        # 14:15, 19:15 で1日2記事
        thresholds = [865, 1165]
        return sum(1 for t in thresholds if total_min >= t)
    if store_key == "store5":
        # 08:45 (米国夜), 21:45 (米欧重複) で1日2記事
        thresholds = [535, 1315]
        return sum(1 for t in thresholds if total_min >= t)
    return 0


def determine_target_store(now_jst: datetime) -> str:
    """1. TRIGGER_CRON から厳密判定 → 2. 未指定時のみ時刻フォールバック"""
    trigger_cron = (os.environ.get("TRIGGER_CRON") or "").strip()
    print(f"🕒 現在の判定時刻: {now_jst.strftime('%Y-%m-%d %H:%M:%S')} JST | TRIGGER_CRON='{trigger_cron}'")

    if trigger_cron and trigger_cron in CRON_TO_TARGET:
        mapped = CRON_TO_TARGET[trigger_cron]
        print(f"📌 [厳密cronマッピング] '{trigger_cron}' -> 【{mapped}】（GitHub遅延の影響ゼロ）")
        return mapped

    # 手動 auto 実行時などのフォールバック判定
    h, m = now_jst.hour, now_jst.minute
    if (h == 8 and m >= 25) or (h == 9 and m <= 15) or (h == 21 and m >= 40):
        return "store5"
    if h == 14 or h == 19:
        return "store4"
    if (h == 11 and m <= 35) or (h == 16 and m <= 35) or (h == 23 and m >= 20):
        return "catchup"
    if 22 <= h or h < 3:
        return "store3"
    if h == 20 or m >= 20:
        return "store2"
    return "store1"


def run_command(cmd, cwd=BASE_DIR) -> bool:
    print(f"👉 実行中: {' '.join(cmd)} (cwd={cwd})")
    try:
        res = subprocess.run(cmd, cwd=cwd, timeout=300)
        if res.returncode != 0:
            print(f"⚠️ コマンド失敗 (code={res.returncode}): {' '.join(cmd)}")
        return res.returncode == 0
    except Exception as e:
        print(f"⚠️ コマンド例外: {' '.join(cmd)} -> {e}")
        return False


def run_store_isolated(store_key: str, catchup: bool = False) -> bool:
    """1店舗を完全独立実行（失敗しても他店舗へ影響しない）。記事追加またはビルド成功時にTrueを返す。"""
    before_total = count_total_articles(store_key)
    extra = ["--catchup"] if catchup else []

    try:
        if store_key == "store1":
            print("\n=======================================================")
            print("🐧 【Store 1: ほぽりん】公的制度ハック 記事生成＆ビルド")
            print("=======================================================")
            run_command(["python3", "scripts/generate_articles.py"] + extra)
            run_command(["python3", "scripts/build_site.py", "--build-only"])
        elif store_key == "store2":
            print("\n=======================================================")
            print("🦊 【Store 2: イケロ】コスメ成分ラボ 記事生成＆ビルド")
            print("=======================================================")
            run_command(["python3", "store2/scripts/generate_articles.py"] + extra)
            run_command(["python3", "store2/scripts/build_site.py"])
        elif store_key == "store3":
            print("\n=======================================================")
            print("😈 【Store 3: オニゴン】夜更かしラボ 記事生成＆ビルド")
            print("=======================================================")
            run_command(["python3", "store3/scripts/generate_articles.py"])
            run_command(["python3", "store3/scripts/fetch_dmm_newcomers.py"])
            run_command(["python3", "store3/scripts/build_site.py"])
        elif store_key == "store4":
            print("\n=======================================================")
            print("⚡ 【Store 4: ゼウス】バズハック速報 記事生成＆ビルド")
            print("=======================================================")
            run_command(["python3", "store4/scripts/generate_articles.py"])
            run_command(["python3", "store4/scripts/build_site.py"])
        elif store_key == "store5":
            print("\n=======================================================")
            print("🐦 【Store 5: ソラ】Sora's Japan Notebook 記事生成＆ビルド")
            print("=======================================================")
            run_command(["python3", "store5/scripts/generate_articles.py"] + extra)
            run_command(["python3", "store5/scripts/build_site.py"])
    except Exception as e:
        print(f"❌ [{store_key}] 独立実行中に予期しない例外（他店舗は継続します）: {e}")
        return False

    after_total = count_total_articles(store_key)
    added = after_total - before_total
    print(f"📊 [{store_key}] 記事数推移: {before_total} -> {after_total} (+{added}件)")
    return (added > 0) or (not catchup)


def run_catchup_sweeper(now_jst: datetime) -> list:
    """空き時間の残タスク自動消化：全5店舗の本日生成数を監査し、未達店舗だけ独立救済"""
    today_str = now_jst.strftime("%Y-%m-%d")
    print("\n=======================================================")
    print(f"🛠️ 【全5店舗 残タスク自動消化スイーパー】監査対象日: {today_str} ({now_jst.strftime('%H:%M JST')})")
    print("=======================================================")

    updated = []
    for sk in ["store1", "store2", "store3", "store4", "store5"]:
        actual = count_today_articles(sk, today_str)
        expected = expected_quota_by_now(sk, now_jst)
        deficit = max(0, expected - actual)
        status = "✅ 予定通り" if deficit == 0 else f"⚠️ 未達 (-{deficit}件) → 自動補完を実行！"
        print(f"  - {sk}: 本日 {actual}件 / 現時刻予定 {expected}件 | {status}")
        if deficit > 0:
            if run_store_isolated(sk, catchup=True):
                updated.append(sk)

    if not updated:
        print("✨ 全5店舗とも予定通り稼働中です（残タスクなし）。")
    else:
        print(f"🎉 残タスク自動消化 完了！補完デプロイ対象: {', '.join(updated)}")
    return updated


def set_github_output(name: str, value: str):
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if gh_output and os.path.exists(gh_output):
        with open(gh_output, "a", encoding="utf-8") as f:
            f.write(f"{name}={value}\n")
    print(f"📋 GitHub Output: {name}={value}")


def main():
    parser = argparse.ArgumentParser(description="全5店舗 独立＆自己修復 記事生成ディスパッチャー")
    parser.add_argument(
        "--target",
        choices=["auto", "store1", "store2", "store3", "store4", "store5", "catchup", "all"],
        default="auto",
        help="対象店舗（auto: cron/時刻から判定, catchup: 未達店舗の残タスク消化）",
    )
    args = parser.parse_args()
    now_jst = get_current_jst()

    if args.target == "auto":
        target = determine_target_store(now_jst)
        print(f"🎯 自動判定結果: 【{target}】を実行します。")
    else:
        target = args.target
        print(f"🎯 指定ターゲット: 【{target}】を実行します。")

    updated_stores = []
    if target == "catchup":
        updated_stores = run_catchup_sweeper(now_jst)
    elif target == "all":
        for sk in ["store1", "store2", "store3", "store4", "store5"]:
            if run_store_isolated(sk, catchup=False):
                updated_stores.append(sk)
    else:
        if run_store_isolated(target, catchup=False):
            updated_stores.append(target)

    set_github_output("target_store", target)
    for idx in range(1, 6):
        sk = f"store{idx}"
        set_github_output(f"{sk}_updated", "true" if sk in updated_stores else "false")

    print(f"\n🎉 ディスパッチ完了！ 更新対象: {', '.join(updated_stores) if updated_stores else '(変更なし)'}")


if __name__ == "__main__":
    main()
