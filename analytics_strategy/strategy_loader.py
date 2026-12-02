"""
analytics_strategy/strategy_loader.py
週次バズレポートでユーザーが「Yes（改善を実施）」を承認した場合のみ、
winning_strategy.json に保存された勝ちパターンを各店舗のGemini記事・X投稿プロンプトへ注入するヘルパー。
"""
import json
import os

STRATEGY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "winning_strategy.json")


def load_winning_strategy() -> dict:
    if not os.path.exists(STRATEGY_FILE):
        return {}
    try:
        with open(STRATEGY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not data.get("approved"):
            return {}
        return data
    except Exception:
        return {}


def get_strategy_prompt_block(account_key: str, lang: str = "ja") -> str:
    """承認済みの勝ちパターンがある場合のみ、プロンプト追記ブロックを返す。"""
    data = load_winning_strategy()
    if not data:
        return ""
    acc = (data.get("accounts") or {}).get(account_key)
    if not isinstance(acc, dict):
        return ""

    directive = (acc.get("directive") or "").strip()
    winning_hooks = acc.get("winning_hooks") or []
    top_topics = acc.get("top_topics") or []
    best_hour = acc.get("best_hour_jst") or ""
    week_label = data.get("week_label") or ""

    if not directive and not winning_hooks and not top_topics:
        return ""

    if lang == "en":
        lines = [
            "",
            f"[APPROVED WEEKLY X VIRAL OPTIMIZATION ({week_label})]",
            "Apply these proven audience engagement patterns to the article title, structure, and especially `x_post_text`:",
        ]
        if directive:
            lines.append(f"- Core optimization focus: {directive}")
        if winning_hooks:
            lines.append(f"- Winning hook patterns: {', '.join(winning_hooks)}")
        if top_topics:
            lines.append(f"- Recent high-PV topic angles: {' / '.join(top_topics[:3])}")
        if best_hour:
            lines.append(f"- Peak engagement window: {best_hour} JST")
        lines.append("- Keep all editorial, copyright, and accuracy rules strictly intact.")
        return "\n".join(lines) + "\n"

    lines = [
        "",
        f"【承認済み・直近Xバズ勝ちパターン最適化（対象週: {week_label}）】",
        "以下の直近実績でPVが伸びた勝ちパターンを、記事タイトル・導入文・特に `x_post_text`（X投稿文）に自然に反映してください：",
    ]
    if directive:
        lines.append(f"- 改善方針: {directive}")
    if winning_hooks:
        lines.append(f"- 反応が強かったフック要素: {' / '.join(winning_hooks)}")
    if top_topics:
        lines.append(f"- 直近で高PVだった話題・切り口: {' / '.join(top_topics[:3])}")
    if best_hour:
        lines.append(f"- 最も伸びた時間帯: {best_hour} (JST)")
    lines.append("- ※既存の正確性・薬機法/YMYL・著作権・キャラ口調ルールは最優先で厳守すること。")
    return "\n".join(lines) + "\n"
