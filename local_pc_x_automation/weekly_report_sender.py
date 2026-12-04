#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
週次Xバズ分析レポート送信＆Yes/No承認連動エンジン
- 毎週土曜 09:00 JST（タスクスケジューラ）または手動で実行
- 全4アカウントのPV収集・勝ちパターン分析 → 非公開Cloudflare Workerへアップロード → メール送信
- メールから本人専用ページで「Yes」が押された場合、ローカルPCが自動検知してX分析投稿を実行＆完了報告
"""

import argparse
import html
import json
import os
import smtplib
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from x_analytics_bot import (
    ANALYTICS_DIR,
    ANALYTICS_JSON,
    analyze_account_posts,
    build_viral_analysis_post,
    load_json,
)
from x_browser_bot import ACCOUNTS, BASE_DIR

JST = timezone(timedelta(hours=9))
CONFIG_PATH = os.path.join(BASE_DIR, "weekly_report_config.json")


def load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(
            f"設定ファイルが見つかりません: {CONFIG_PATH}\n"
            "先に setup_weekly_report.bat を実行してメール・Worker設定を行ってください。"
        )
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def worker_request(cfg: dict, method: str, path: str, body: dict = None) -> dict:
    base = (cfg.get("worker_url") or "").rstrip("/")
    secret = (cfg.get("api_secret") or "").strip()
    if not base or not secret:
        raise ValueError("weekly_report_config.json の worker_url または api_secret が未設定です。")

    url = f"{base}{path}"
    headers = {
        "Authorization": f"Bearer {secret}",
        "Content-Type": "application/json",
        "User-Agent": "kouteki-weekly-report-bot/1.0",
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Worker API HTTP {e.code}: {err_body[:300]}") from e


def compute_detailed_features(posts: list) -> tuple:
    """特徴別の平均PV比較と最適時間帯(JST)を計算"""
    feature_defs = [
        ("has_media", "画像・イラスト付き"),
        ("has_number", "具体的な数字・金額入り"),
        ("has_question", "疑問形フック（? / ？）"),
        ("has_brackets", "隅付き括弧【】強調"),
    ]
    feature_insights = {}
    winning_hooks = []

    for fkey, label in feature_defs:
        with_v = [p.get("views", 0) for p in posts if p.get("features", {}).get(fkey)]
        without_v = [p.get("views", 0) for p in posts if not p.get("features", {}).get(fkey)]
        avg_w = round(sum(with_v) / len(with_v), 1) if with_v else 0.0
        avg_wo = round(sum(without_v) / len(without_v), 1) if without_v else 0.0
        feature_insights[fkey] = {
            "label": label,
            "count_with": len(with_v),
            "avg_with": avg_w,
            "avg_without": avg_wo,
        }
        if with_v and without_v and avg_wo > 0 and avg_w >= avg_wo * 1.1:
            winning_hooks.append(label)

    hour_buckets = {}
    for p in posts:
        h = p.get("features", {}).get("hour_jst")
        if h is not None:
            hour_buckets.setdefault(h, []).append(p.get("views", 0))
    best_hour_jst = "-"
    if hour_buckets:
        best_h, _ = max(hour_buckets.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
        best_hour_jst = f"{best_h:02d}時台"

    return feature_insights, winning_hooks, best_hour_jst


def build_account_directive(acc_key: str, acc_cfg: dict, analysis: dict, winning_hooks: list, best_hour_jst: str) -> dict:
    """Yes承認時に次週のGeminiプロンプトへ反映する具体的改善方針を生成"""
    top_posts = analysis.get("top_posts") or []
    top_topics = []
    for p in top_posts[:3]:
        first_line = (p.get("text") or "").strip().splitlines()[0] if p.get("text") else ""
        if first_line:
            top_topics.append(first_line[:60])

    hooks_text = "・".join(winning_hooks) if winning_hooks else "読者の疑問に即答する具体フック"

    if acc_key == "store5_sora":
        directive = (
            f"Prioritize high-performing hook patterns ({hooks_text}) and focus on angles similar to recent top posts. "
            f"Keep X launch copy punchy with concrete Japan insider details (peak window: {best_hour_jst} JST)."
        )
    else:
        directive = (
            f"今週伸びた要素（{hooks_text}）を記事タイトルおよびX投稿文（x_post_text）の冒頭に積極採用し、"
            f"TOP投稿に近い切り口を深掘りする（特に伸びた時間帯: {best_hour_jst} JST）。"
        )

    return {
        "name": acc_cfg.get("name", acc_key),
        "handle": acc_cfg.get("handle", ""),
        "directive": directive,
        "winning_hooks": winning_hooks,
        "top_topics": top_topics,
        "best_hour_jst": best_hour_jst,
        "avg_views": analysis.get("avg_views", 0),
        "max_views": analysis.get("max_views", 0),
    }


def build_weekly_payload(all_data: dict) -> dict:
    """全4アカウントの収集データから週次レポート＆改善提案ペイロードを作成"""
    now_jst = datetime.now(JST)
    week_start = (now_jst - timedelta(days=7)).strftime("%Y/%m/%d")
    week_end = now_jst.strftime("%Y/%m/%d")
    week_label = f"{week_start} 〜 {week_end}"
    report_id = f"wk_{now_jst.strftime('%Y%m%d_%H%M')}"

    accounts_payload = {}
    proposed_accounts = {}
    recap_drafts = {}

    total_views = 0
    total_posts = 0
    mvp_account = "-"
    mvp_views = -1

    for acc_key, acc_cfg in ACCOUNTS.items():
        acc_data = (all_data.get("accounts") or {}).get(acc_key, {})
        posts = acc_data.get("posts") or []
        analysis = analyze_account_posts(posts)
        feature_insights, winning_hooks, best_hour_jst = compute_detailed_features(posts)

        analysis["feature_insights"] = feature_insights
        analysis["best_hour_jst"] = best_hour_jst

        acc_sum_views = sum(p.get("views", 0) for p in posts)
        total_views += acc_sum_views
        total_posts += len(posts)
        if analysis.get("max_views", 0) > mvp_views and posts:
            mvp_views = analysis.get("max_views", 0)
            mvp_account = f"@{acc_cfg['handle']} ({mvp_views:,} PV)"

        accounts_payload[acc_key] = {
            "name": acc_cfg["name"],
            "handle": acc_cfg["handle"],
            "collected_at": acc_data.get("collected_at"),
            "analysis": analysis,
        }

        if posts:
            proposed_accounts[acc_key] = build_account_directive(
                acc_key, acc_cfg, analysis, winning_hooks, best_hour_jst
            )
            main_text, reply_text, source_tweet_id = build_viral_analysis_post(acc_key, acc_cfg, analysis)
            if main_text:
                top_post = (analysis.get("top_posts") or [{}])[0]
                recap_drafts[acc_key] = {
                    "main_text": main_text,
                    "reply_text": reply_text or "",
                    "source_tweet_id": source_tweet_id or "",
                    "source_views": top_post.get("views", 0),
                }

    # 5号店ソラ Threads (@sorajapannote) の結果があれば週次レポートにも自動同梱
    threads_json = os.path.join(ANALYTICS_DIR, "threads_analytics.json")
    t_data = load_json(threads_json, {})
    if t_data and (t_data.get("recent_posts") or t_data.get("total_posted")):
        t_posts = t_data.get("recent_posts") or []
        scored = []
        for p in t_posts:
            views_v = int(p.get("views") or 0)
            likes_v = int(p.get("likes") or 0)
            replies_v = int(p.get("replies") or 0)
            reposts_v = int(p.get("reposts") or 0)
            score = views_v if views_v > 0 else (likes_v * 10 + replies_v * 20 + reposts_v * 15)
            scored.append(
                {
                    "id": p.get("post_id") or "",
                    "url": p.get("url") or t_data.get("profile_url", ""),
                    "text": p.get("text") or "",
                    "views": views_v,
                    "likes": likes_v,
                    "retweets": reposts_v,
                    "replies": replies_v,
                    "_score": score,
                }
            )
        scored.sort(key=lambda x: x["_score"], reverse=True)
        t_views_list = [p["views"] for p in scored]
        avg_v = round(sum(t_views_list) / len(t_views_list), 1) if t_views_list else 0.0
        max_v = max(t_views_list) if t_views_list else 0
        for p in scored:
            p["pv_ratio"] = round(p["views"] / avg_v, 1) if avg_v > 0 else 1.0
            p.pop("_score", None)

        total_views += sum(t_views_list)
        total_posts += len(scored)

        accounts_payload["store5_sora_threads"] = {
            "name": "🧵 5号店ソラ Threads（@sorajapannote）",
            "handle": t_data.get("handle") or "sorajapannote",
            "platform": "threads",
            "collected_at": t_data.get("updated_at"),
            "analysis": {
                "total_posts": len(scored),
                "avg_views": avg_v,
                "max_views": max_v,
                "best_hour_jst": "09時 / 22時",
                "top_posts": scored[:3],
                "feature_insights": {},
            },
        }
        proposed_accounts["store5_sora_threads"] = {
            "name": "5号店ソラ Threads (@sorajapannote)",
            "handle": t_data.get("handle") or "sorajapannote",
            "directive": (
                "Keep Sora's Threads posts conversational with a unique Japan image and an open-ended question, "
                "placing the blog link naturally in the auto-reply."
            ),
            "winning_hooks": ["会話調の英語質問フック", "固有イラスト＋自動リプライURL"],
            "top_topics": [(p.get("text") or "")[:60] for p in scored[:3] if p.get("text")],
            "best_hour_jst": "09時 / 22時",
            "avg_views": avg_v,
            "max_views": max_v,
        }

    return {
        "report_id": report_id,
        "week_label": week_label,
        "created_at": now_jst.isoformat(),
        "summary": {
            "total_views": total_views,
            "total_posts": total_posts,
            "mvp_account": mvp_account,
        },
        "accounts": accounts_payload,
        "proposed_strategy": {
            "week_label": week_label,
            "accounts": proposed_accounts,
        },
        "recap_drafts": recap_drafts,
    }


def send_weekly_email(cfg: dict, payload: dict, report_url: str):
    """週次バズレポート要約＋専用Yes/No判定ページへのリンク付きメールを送信"""
    gmail_user = (cfg.get("gmail_user") or "").strip()
    gmail_pw = (cfg.get("gmail_app_password") or "").replace(" ", "").strip()
    to_email = (cfg.get("to_email") or gmail_user).strip()
    smtp_host = cfg.get("smtp_host") or "smtp.gmail.com"
    smtp_port = int(cfg.get("smtp_port") or 587)

    if not gmail_user or not gmail_pw:
        raise ValueError("Gmail送信設定（gmail_user / gmail_app_password）が未入力です。")

    week_label = payload.get("week_label", "")
    summary = payload.get("summary", {})
    subject = f"【週次Xバズレポート】全4アカウント分析＆改善案 ({week_label}) [Yes/No判定]"

    # テキスト版
    text_lines = [
        f"週次Xバズ分析レポート ({week_label})",
        "=" * 48,
        f"全アカウント合計PV: {summary.get('total_views', 0):,} PV / 分析投稿数: {summary.get('total_posts', 0)}件",
        f"今週の最高PVアカウント: {summary.get('mvp_account', '-')}",
        "",
    ]
    rows_html = []
    for acc_key, acc in (payload.get("accounts") or {}).items():
        a = acc.get("analysis") or {}
        top = (a.get("top_posts") or [None])[0]
        top_views = top.get("views", 0) if top else 0
        top_ratio = top.get("pv_ratio", "-") if top else "-"
        top_snippet = ((top.get("text") or "").replace("\n", " ")[:55] + "…") if top else "データなし"
        text_lines.append(f"■ {acc['name']} (@{acc['handle']})")
        text_lines.append(f"  平均: {a.get('avg_views', 0):,} PV / 最高: {top_views:,} PV (平均比 {top_ratio}倍)")
        text_lines.append(f"  TOP投稿: {top_snippet}")
        text_lines.append("")

        rows_html.append(f"""
        <tr>
          <td style="padding:10px;border-bottom:1px solid #e2e8f0;">
            <strong>{html.escape(acc['name'])}</strong><br>
            <span style="color:#0284c7;font-size:12px;">@{html.escape(acc['handle'])}</span>
          </td>
          <td style="padding:10px;border-bottom:1px solid #e2e8f0;text-align:right;white-space:nowrap;">
            <strong>{top_views:,} PV</strong><br>
            <span style="color:#16a34a;font-size:12px;">平均比 {html.escape(str(top_ratio))}倍</span>
          </td>
          <td style="padding:10px;border-bottom:1px solid #e2e8f0;font-size:12px;color:#334155;">
            {html.escape(top_snippet)}
          </td>
        </tr>""")

    text_lines += [
        "------------------------------------------------",
        "▼ あなた専用の非公開レポートページで「Yes / No」を判定してください：",
        report_url,
        "",
        "・Yes を押すと：勝ちパターンを次週のGemini記事生成へ自動反映＋X分析投稿を実施",
        "・No  を押すと：何も変更・投稿せず今週は見送り",
        "※パスコード保護付きの本人専用ページです。",
    ]

    html_body = f"""<!DOCTYPE html>
<html lang="ja">
<body style="margin:0;padding:20px;background:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Hiragino Sans',sans-serif;color:#0f172a;">
  <div style="max-width:640px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;">
    <div style="background:#0f172a;color:#ffffff;padding:22px 24px;">
      <div style="font-size:12px;color:#38bdf8;font-weight:700;">WEEKLY X VIRAL REPORT</div>
      <h1 style="margin:4px 0 0;font-size:20px;">📊 週次Xバズ分析＆改善提案</h1>
      <div style="font-size:13px;color:#94a3b8;margin-top:4px;">対象期間: {html.escape(week_label)}</div>
    </div>

    <div style="padding:22px 24px;">
      <div style="display:flex;gap:12px;margin-bottom:18px;">
        <div style="flex:1;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:12px;text-align:center;">
          <div style="font-size:11px;color:#64748b;">合計PV</div>
          <div style="font-size:20px;font-weight:800;color:#0284c7;">{summary.get('total_views', 0):,}</div>
        </div>
        <div style="flex:1;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:12px;text-align:center;">
          <div style="font-size:11px;color:#64748b;">今週の最注目</div>
          <div style="font-size:14px;font-weight:700;color:#0f172a;margin-top:4px;">{html.escape(str(summary.get('mvp_account', '-')))}</div>
        </div>
      </div>

      <table style="width:100%;border-collapse:collapse;margin-bottom:22px;">
        <thead>
          <tr style="background:#f8fafc;font-size:12px;color:#64748b;">
            <th style="padding:8px 10px;text-align:left;">アカウント</th>
            <th style="padding:8px 10px;text-align:right;">今週TOP</th>
            <th style="padding:8px 10px;text-align:left;">伸びた投稿</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows_html)}
        </tbody>
      </table>

      <div style="background:#f0fdf4;border:1px solid #86efac;border-radius:12px;padding:16px;text-align:center;margin-bottom:16px;">
        <div style="font-size:14px;font-weight:700;color:#14532d;margin-bottom:8px;">
          改善を実施するかどうか、専用ページで Yes / No を押してください
        </div>
        <a href="{html.escape(report_url)}" style="display:inline-block;background:#16a34a;color:#ffffff;text-decoration:none;font-weight:800;font-size:15px;padding:14px 26px;border-radius:10px;">
          🔒 専用レポートを開いて Yes / No を判定する ↗
        </a>
        <div style="font-size:12px;color:#475569;margin-top:10px;">
          <strong>Yes</strong>＝勝ちパターンを記事生成へ反映＋X分析投稿を実施 ／ <strong>No</strong>＝何もしない
        </div>
      </div>

      <p style="font-size:11px;color:#94a3b8;margin:0;line-height:1.6;">
        ※このリンクはあなた専用の非公開URL（パスコード保護・検索エンジン非公開）です。メールを開いただけでは何も変更・投稿されません。
      </p>
    </div>
  </div>
</body>
</html>"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = to_email
    msg.attach(MIMEText("\n".join(text_lines), "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(gmail_user, gmail_pw)
        server.sendmail(gmail_user, [to_email], msg.as_string())

    print(f"📧 週次バズレポートメールを送信しました → {to_email}")


def send_test_email(cfg: dict):
    gmail_user = (cfg.get("gmail_user") or "").strip()
    gmail_pw = (cfg.get("gmail_app_password") or "").replace(" ", "").strip()
    to_email = (cfg.get("to_email") or gmail_user).strip()
    smtp_host = cfg.get("smtp_host") or "smtp.gmail.com"
    smtp_port = int(cfg.get("smtp_port") or 587)

    msg = MIMEText(
        "週次Xバズレポートのメール送信テストです！\n"
        "このメールが届いていれば、毎週土曜 09:00 JST の自動レポート送信の準備は完了です。",
        "plain",
        "utf-8",
    )
    msg["Subject"] = "【テスト】週次Xバズレポート メール送信確認OK"
    msg["From"] = gmail_user
    msg["To"] = to_email

    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(gmail_user, gmail_pw)
        server.sendmail(gmail_user, [to_email], msg.as_string())
    print(f"✅ テストメール送信成功 → {to_email}")


def run_setup_wizard():
    print("=" * 60)
    print(" 週次Xバズレポート メール＆専用ページ 初期設定ウィザード")
    print("=" * 60)
    existing = {}
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = {}

    def ask(label, key, default=""):
        cur = existing.get(key) or default
        prompt = f"{label} [{cur}]: " if cur else f"{label}: "
        val = input(prompt).strip()
        return val if val else cur

    cfg = {
        "worker_url": ask("1. Cloudflare Worker URL", "worker_url", "https://viral-report-hub.store2-cosme.workers.dev"),
        "api_secret": ask("2. API_SECRET (GitHub Secretsに設定したものと同じ秘密鍵)", "api_secret"),
        "smtp_host": existing.get("smtp_host") or "smtp.gmail.com",
        "smtp_port": int(existing.get("smtp_port") or 587),
        "gmail_user": ask("3. 送信元Gmailアドレス", "gmail_user"),
        "gmail_app_password": ask("4. Gmailアプリパスワード (16桁)", "gmail_app_password"),
        "to_email": ask("5. レポート受信先メールアドレス (空欄なら送信元と同じ)", "to_email"),
    }
    if not cfg["to_email"]:
        cfg["to_email"] = cfg["gmail_user"]

    save_config(cfg)
    print(f"\n✅ 設定を保存しました: {CONFIG_PATH}")

    ans = input("\n今すぐテストメールを送信しますか？ (Y/N): ").strip().lower()
    if ans == "y":
        send_test_email(cfg)


def cmd_send_weekly(skip_collect: bool = False):
    cfg = load_config()
    if not skip_collect:
        print("🔍 全4アカウントの最新PVを収集＆分析中...")
        script = os.path.join(BASE_DIR, "x_analytics_bot.py")
        subprocess.run(
            [sys.executable, script, "--account", "all", "--collect", "--analyze", "--headless"],
            check=False,
        )
        threads_script = os.path.join(BASE_DIR, "threads_browser_bot.py")
        if os.path.exists(threads_script):
            print("🧵 5号店ソラ Threads (@sorajapannote) の最新実績も収集中...")
            subprocess.run(
                [sys.executable, threads_script, "--sync-report", "--headless"],
                check=False,
            )

    all_data = load_json(ANALYTICS_JSON, {"accounts": {}})
    payload = build_weekly_payload(all_data)

    print("☁️ 非公開レポートページへアップロード中...")
    res = worker_request(cfg, "POST", "/api/report", payload)
    report_url = res.get("url")
    if not report_url:
        raise RuntimeError(f"WorkerからのURL取得に失敗しました: {res}")
    print(f"🔗 専用レポートURL発行完了: {report_url}")

    send_weekly_email(cfg, payload, report_url)
    print("🎉 週次レポート送信プロセス完了！")


def cmd_check_approval():
    if not os.path.exists(CONFIG_PATH):
        print("INFO: weekly_report_config.json 未設定のためスキップします。")
        return

    cfg = load_config()
    status_res = worker_request(cfg, "GET", "/api/pending-approval")
    if not status_res.get("has_pending_execution"):
        st = status_res.get("status") or status_res.get("reason") or "none"
        print(f"INFO: 実行待ちの承認済みレポートはありません (status={st})")
        return

    report_id = status_res["report_id"]
    print(f"✅ ユーザー承認(Yes)を検知しました！ (report_id={report_id})")

    # 1. ローカルにも承認済み戦略を保存
    os.makedirs(ANALYTICS_DIR, exist_ok=True)
    approved_file = os.path.join(ANALYTICS_DIR, "approved_winning_strategy.json")
    with open(approved_file, "w", encoding="utf-8") as f:
        json.dump(
            {
                "approved": True,
                "report_id": report_id,
                "week_label": status_res.get("week_label", ""),
                "approved_at": status_res.get("decided_at"),
                "accounts": (status_res.get("proposed_strategy") or {}).get("accounts") or {},
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # 2. 承認された週次バズ分析・振り返り投稿をXへ自動投稿
    print("🚀 承認済みのXバズ分析投稿を実行します...")
    script = os.path.join(BASE_DIR, "x_analytics_bot.py")
    proc = subprocess.run(
        [sys.executable, script, "--account", "all", "--post-recap", "--headless"],
        check=False,
    )

    # 3. Worker側へ完了報告
    summary_msg = f"x_analytics_bot exit={proc.returncode}"
    worker_request(
        cfg,
        "POST",
        "/api/mark-executed",
        {"report_id": report_id, "summary": summary_msg},
    )
    print(f"🎉 承認済み改善＆X分析投稿の実行が完了しました ({summary_msg})")


def main():
    parser = argparse.ArgumentParser(description="週次Xバズレポート送信＆Yes/No承認実行ツール")
    parser.add_argument("--setup", action="store_true", help="初期設定ウィザードを実行")
    parser.add_argument("--test-email", action="store_true", help="テストメール送信")
    parser.add_argument("--send-weekly", action="store_true", help="PV収集→専用ページ作成→メール送信")
    parser.add_argument("--skip-collect", action="store_true", help="収集を省略し既存x_analytics.jsonから送信")
    parser.add_argument("--check-approval", action="store_true", help="Yes承認を検知してX分析投稿を自動実行")
    args = parser.parse_args()

    if args.setup:
        run_setup_wizard()
    elif args.test_email:
        send_test_email(load_config())
    elif args.send_weekly:
        cmd_send_weekly(skip_collect=args.skip_collect)
    elif args.check_approval:
        cmd_check_approval()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
