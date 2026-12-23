#!/usr/bin/env python3
"""
Cloudflare Pages公開用の静的HTMLサイトジェネレーター（忍者AdMax実稼働タグ埋め込み版）
"""

import json
import os
import urllib.parse
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))

def get_unlocked_slots_store1(now_jst):
    """
    1号店（ほぽりん）投稿時間（07:00, 10:00, 12:15, 18:00, 21:00 JST）に基づく公開解放スロット
    GitHub Actionsのcronは投稿目標時刻の10〜25分前に起動するため、
    ビルド時点で当枠の記事が即時トップページに掲載されるよう前倒しバッファを持たせる。
    """
    total_min = now_jst.hour * 60 + now_jst.minute
    if total_min < 360: # 06:00 JST 未満（深夜〜未明）
        return []
    elif total_min < 540: # 09:00 JST 未満（朝枠 07:00目標）
        return ["slot1"]
    elif total_min < 690: # 11:30 JST 未満（午前枠 10:00目標）
        return ["slot1", "slot2"]
    elif total_min < 1020: # 17:00 JST 未満（昼枠 12:15目標）
        return ["slot1", "slot2", "slot3"]
    elif total_min < 1200: # 20:00 JST 未満（夕枠 18:00目標）
        return ["slot1", "slot2", "slot3", "slot4"]
    else: # 20:00 JST 以降（夜枠 21:00目標）
        return ["slot1", "slot2", "slot3", "slot4", "slot5"]

def is_article_unlocked_store1(article, now_jst):
    art_date = article.get("date", "")
    today_str = now_jst.strftime("%Y-%m-%d")
    if not art_date or art_date < today_str:
        return True # 過去の記事は全公開
    if art_date > today_str:
        return False # 未来日付は非公開
    # 当日記事の場合
    slot = article.get("slot")
    if not slot:
        return True
    return slot in get_unlocked_slots_store1(now_jst)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
ARTICLES_JSON = os.path.join(PROJECT_ROOT, "articles", "articles.json")
DIST_DIR = os.path.join(PROJECT_ROOT, "dist")

# Google AdSense 審査モード（True の間はサブドメイン側の競合他社広告・忍者AdMaxを一時非表示にし、ルートドメイン全体の審査品質を最優先）
ADSENSE_REVIEW_MODE = True

# ユーザー様から提供された実稼働 忍者AdMax タグ
_NINJA_AD_TAG_RAW = """
<!-- admax -->
<script src="https://adm.shinobi.jp/s/b133ea03dc5417daa8dc029d6b6b4816"></script>
<!-- admax -->
"""
NINJA_AD_TAG = "" if ADSENSE_REVIEW_MODE else _NINJA_AD_TAG_RAW

SITE_URL = "https://hoporin.lilipat-cosme-bayarts.com"

BASE_HTML_HEAD = """
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/jpeg" href="/assets/hoporin_icon.jpg">
  <link rel="alternate" type="application/rss+xml" title="公的ライフハック速報 RSS" href="/rss.xml">
  <!-- Google AdSense -->
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet">
  <style>
    body { font-family: 'Noto Sans JP', sans-serif; }
    .table-container { position: relative; }
  </style>
  <script>
    (function() {
      var ua = navigator.userAgent || '';
      var isTwitter = /Twitter/i.test(ua) || /FBAN|FBAV|Instagram/i.test(ua);
      if (isTwitter) {
        document.addEventListener('DOMContentLoaded', function() {
          var guide = document.createElement('div');
          guide.id = 'x-inapp-guide';
          guide.className = 'bg-gradient-to-r from-blue-700 via-indigo-700 to-blue-800 text-white text-xs px-3 py-2.5 flex items-center justify-between shadow-md sticky top-0 z-50';
          guide.innerHTML = '<div class="flex items-center gap-1.5 font-medium leading-tight"><span>📱</span><span><b>全画面で開く</b>：中央の「⁝」から「Safariで開く」または画面を上にスワイプ</span></div><button onclick="this.parentElement.remove()" class="ml-2 font-bold px-2 py-0.5 bg-white/20 hover:bg-white/30 rounded text-[11px] shrink-0">閉じる ✕</button>';
          document.body.insertBefore(guide, document.body.firstChild);
        });
      }
    })();
  </script>
"""

HEADER_NAV = """
  <header class="bg-white border-b border-slate-200 sticky top-0 z-50 shadow-sm">
    <div class="max-w-4xl mx-auto px-4 h-16 flex items-center justify-between">
      <a href="/" class="flex items-center gap-2.5">
        <img src="/assets/hoporin_icon.jpg" alt="ほぽりん" class="w-9 h-9 rounded-full object-cover shadow-sm border border-slate-200">
        <div class="flex flex-col">
          <span class="font-extrabold text-slate-900 text-base tracking-tight leading-tight">公的ライフハック速報</span>
          <span class="text-[10px] text-slate-500 font-medium">制度とお金の知恵袋 by ほぽりん</span>
        </div>
      </a>
      <nav class="flex items-center gap-3 md:gap-4 text-xs font-semibold text-slate-600">
        <a href="/" class="hover:text-blue-600">最新記事</a>
        <a href="https://lilipat-cosme-bayarts.com" target="_blank" rel="noopener" class="hidden sm:inline-flex items-center gap-1 text-emerald-700 hover:text-emerald-800 bg-emerald-50 px-2.5 py-1 rounded-full border border-emerald-200">🦊 姉妹店:コスメ成分ラボ</a>
        <a href="/about" class="hover:text-blue-600">運営者:ほぽりん</a>
        <a href="/privacy" class="hover:text-blue-600">プライバシー</a>
      </nav>
    </div>
  </header>
"""

FOOTER = """
  <footer class="bg-slate-900 text-slate-400 py-12 mt-16 text-xs pb-28 md:pb-16">
    <div class="max-w-4xl mx-auto px-4 space-y-6 text-center">
      <div class="flex flex-wrap justify-center gap-6">
        <a href="/" class="hover:text-white">トップページ</a>
        <a href="/about" class="hover:text-white">運営者情報・編集方針（ほぽりん）</a>
        <a href="/privacy" class="hover:text-white">プライバシーポリシー・免責事項</a>
        <a href="/sitemap.xml" class="hover:text-white">サイトマップ</a>
        <a href="https://lilipat-cosme-bayarts.com" target="_blank" rel="noopener" class="text-emerald-400 hover:text-emerald-300">姉妹サイト：イケロのコスメ成分ラボ</a>
      </div>
      <div class="max-w-lg mx-auto text-slate-500 leading-relaxed text-[11px]">
        当サイトは編集長「ほぽりん」が各省庁・自治体等の公的発表（一次情報）を収集し、生活者視点で分かりやすく図解・要約してお届けする個人メディアです。
      </div>
      <p class="text-slate-600">© 2024-2026 公的ライフハック速報 All Rights Reserved.</p>
    </div>
  </footer>
"""

AUTHOR_CARD = """
  <div class="mt-8 p-5 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100 rounded-2xl flex items-center gap-4">
    <img src="/assets/hoporin_icon.jpg" alt="ほぽりん" class="w-16 h-16 rounded-full object-cover shadow-md border-2 border-white flex-shrink-0">
    <div class="space-y-1">
      <div class="flex items-center gap-2 flex-wrap">
        <span class="text-xs font-bold text-blue-800">この記事の編集・監修</span>
        <span class="font-extrabold text-sm text-slate-900">ほぽりん</span>
        <span class="text-[10px] px-2 py-0.5 rounded-full bg-blue-200 text-blue-800 font-medium">制度ハック研究家</span>
        <a href="https://x.com/ramune_lilipat" target="_blank" rel="noopener noreferrer" class="ml-auto text-[11px] px-2.5 py-1 rounded-full bg-slate-900 text-white hover:bg-slate-700 font-bold transition">𝕏 @ramune_lilipat をフォロー</a>
      </div>
      <p class="text-xs text-slate-600 leading-relaxed">
        「難解な官公庁の発表を、3秒でわかる結論にする」をモットーに公的情報・補助金・税制改正を毎日チェック＆発信中。損をしない生活防衛術をお届けします。
      </p>
    </div>
  </div>
"""

AMAZON_TAG = "ikerocosme-22"
RAKUTEN_AF_ID = "597f29ed.f305c9f6.597f29ee.8555f86c"

def live_ad_box(label):
    rakuten_sim_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={urllib.parse.quote('https://event.rakuten.co.jp/furusato/guide/simulation/', safe='')}&link_type=text"
    amazon_guide_url = f"https://www.amazon.co.jp/s?k={urllib.parse.quote('控除 節税 確定申告 本')}&tag={AMAZON_TAG}"

    return f"""
    <div class="my-6 border border-indigo-200/90 bg-gradient-to-br from-slate-50 via-indigo-50/30 to-blue-50/40 rounded-2xl p-3 md:p-4 text-center overflow-hidden shadow-2xs">
      <div class="flex items-center justify-between mb-2 pb-1.5 border-b border-indigo-100/70 text-[10px] font-bold text-slate-500 uppercase tracking-wider">
        <span class="text-indigo-600 flex items-center gap-1 font-bold">📢 スポンサーリンク（家計防衛・節税診断）</span>
        <span class="bg-indigo-100 text-indigo-800 px-2 py-0.5 rounded-full text-[9px] font-medium">公式シミュレーター</span>
      </div>

      <!-- 忍者AdMax：全端末（PC・スマホ）共通で確実に表示・インプレッション計測 -->
      <div class="my-3 flex justify-center items-center overflow-hidden">
        {NINJA_AD_TAG}
      </div>

      <!-- 公的制度連動・高還元スポンサーカード -->
      <div class="mt-3 flex flex-col md:flex-row items-center justify-between gap-4 p-4 bg-white/95 rounded-xl border border-indigo-200 shadow-2xs text-left">
        <div class="space-y-1.5 flex-1">
          <div class="flex items-center gap-2">
            <span class="px-2 py-0.5 rounded bg-rose-600 text-white font-extrabold text-[11px]">楽天公式</span>
            <h3 class="text-sm md:text-base font-extrabold text-slate-900 leading-snug">
              【自己負担2,000円】あなたの控除限度額はいくら？楽天ふるさと納税 3秒無料診断
            </h3>
          </div>
          <p class="text-xs text-slate-600 leading-relaxed">
            年収と家族構成を入力するだけで今年の減税上限枠が丸わかり。高級肉・お米・日用品をもらいながら翌年の住民税・所得税をまるごと控除！
          </p>
        </div>
        <div class="shrink-0 flex flex-col gap-2 w-full md:w-auto">
          <a href="{rakuten_sim_url}" target="_blank" rel="noopener noreferrer sponsored" class="px-5 py-3 bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white font-black text-xs rounded-xl shadow-sm hover:shadow transition flex items-center justify-center gap-2 whitespace-nowrap">
            <span>🎁 無料で控除上限額を今すぐ診断 ↗</span>
          </a>
          <a href="{amazon_guide_url}" target="_blank" rel="noopener noreferrer sponsored" class="text-[11px] text-indigo-700 hover:underline font-bold text-center">
            Amazonで最新の節税・申請ガイド本を見る ↗
          </a>
        </div>
      </div>
    </div>
    """

def get_furusato_hub_callout():
    """全記事に挿入する年末駆け込みふるさと納税の成約導線バナー"""
    return """
    <!-- 🚨 2026年末駆け込み・特設ふるさと納税コールアウト -->
    <div class="my-6 p-4 md:p-5 bg-gradient-to-r from-amber-500 via-orange-500 to-rose-500 text-white rounded-2xl shadow-md flex flex-col sm:flex-row items-center justify-between gap-4">
      <div class="space-y-1 text-center sm:text-left">
        <div class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/20 text-yellow-100 text-[11px] font-black">
          <span>🚨 2026年末 駆け込み生活防衛</span>
          <span class="bg-rose-600 text-white px-1.5 py-0.2 rounded text-[10px]">12/31締切</span>
        </div>
        <h3 class="text-sm md:text-base font-black leading-snug">
          実質2,000円で生活費を数万円浮かす！楽天ふるさと納税完全攻略
        </h3>
        <p class="text-[11px] text-orange-100">
          あなたの控除限度額はいくら？3秒診断表＆絶対損しない還元率最強返礼品BEST10
        </p>
      </div>
      <a href="/articles/furusato-nozei-killer-ranking-2026" class="shrink-0 px-4 py-2.5 bg-white hover:bg-yellow-50 text-orange-600 font-black text-xs rounded-xl shadow transition transform hover:scale-105 flex items-center gap-1.5">
        <span>特設攻略を見る →</span>
      </a>
    </div>
    """

def get_furusato_killer_ranking_cards():
    """ふるさと納税キラー記事専用：超高還元・生活費防衛返礼品BEST10カード一覧"""
    rakuten_sim_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={urllib.parse.quote('https://event.rakuten.co.jp/furusato/guide/simulation/', safe='')}&link_type=text"
    
    items = [
        {
            "rank": "第1位",
            "tag": "生活費直撃・食費防衛",
            "title": "山形県産はえぬき 無洗米 20kg (10kg×2袋)",
            "city": "山形県新庄市・酒田市ほか",
            "desc": "米価高騰の今、最も家計を助ける圧倒的人気No.1返礼品！冷めても美味しく無洗米で水道代と手間もカット。寄付するだけで約2〜3ヶ月分の主食代が浮きます。",
            "donation": "12,000円〜15,000円前後",
            "keyword": "ふるさと納税 はえぬき 20kg 無洗米"
        },
        {
            "rank": "第2位",
            "tag": "メガ盛り・冷凍ストック",
            "title": "都城産豚「高城の里」わくわく3.6kgセット",
            "city": "宮崎県都城市",
            "desc": "楽天ふるさと納税で何年も殿堂入りを続ける伝説の返礼品。ロース・バラ・肩ロース・切り落としが小分け冷凍で届くため、普段の夕食の肉代がゼロに。",
            "donation": "17,000円",
            "keyword": "ふるさと納税 都城市 高城の里 豚肉 3.6kg"
        },
        {
            "rank": "第3位",
            "tag": "贅沢海鮮・高還元",
            "title": "オホーツク産ホタテ玉冷大 1kg (北海道)",
            "city": "北海道紋別市",
            "desc": "大粒で肉厚、お刺身・バター焼きに最高。中国禁輸措置支援で増量やポイントアップが続いており、還元率と満足度が飛び抜けて高い定番ギフトです。",
            "donation": "14,000円前後",
            "keyword": "ふるさと納税 紋別市 ホタテ 1kg"
        },
        {
            "rank": "第4位",
            "tag": "日用品消耗品・ストック",
            "title": "エリエール消臭+ トイレットティシュー 72ロール",
            "city": "静岡県富士市",
            "desc": "「重くてかさばる日用品はふるさと納税で自宅に届けてもらう」が現代の賢い生活防衛。1回の寄付で半年〜1年分の日用品代が丸ごと浮きます。",
            "donation": "15,000円",
            "keyword": "ふるさと納税 エリエール トイレットペーパー 72ロール"
        },
        {
            "rank": "第5位",
            "tag": "リピート率No.1海鮮",
            "title": "訳あり プレミアム エンペラーサーモン 900g",
            "city": "北海道白糠町",
            "desc": "SNSや口コミで爆発的ヒット。小分けブロックで届くのでカルパッチョ・レアステーキ・丼ぶりと自由自在。脂の乗りがデパ地下の高級魚以上と話題。",
            "donation": "15,000円",
            "keyword": "ふるさと納税 エンペラーサーモン 白糠町"
        },
        {
            "rank": "第6位",
            "tag": "冬のビタミン補給",
            "title": "和歌山県有田市 有田みかん 10kg (糖度厳選)",
            "city": "和歌山県有田市",
            "desc": "年末年始のこたつのお供に最適！甘みとコクが凝縮された本場有田みかん。家族みんなで楽しめて年末の駆け込み寄付に最も選ばれている果物枠です。",
            "donation": "10,000円",
            "keyword": "ふるさと納税 有田みかん 10kg"
        },
        {
            "rank": "第7位",
            "tag": "晩酌代カット",
            "title": "アサヒスーパードライ 350ml 24本 (1ケース)",
            "city": "茨城県守谷市・神奈川県南足柄市ほか",
            "desc": "ビール好きなら絶対これ。重いケースを玄関まで配達してもらえて、毎月のビール代（約5,000円）を実質2,000円の負担枠で節約できます。",
            "donation": "16,000円前後",
            "keyword": "ふるさと納税 アサヒスーパードライ 24本"
        },
        {
            "rank": "第8位",
            "tag": "高還元家電",
            "title": "アラジン グラファイトトースター (2枚焼き)",
            "city": "兵庫県加西市",
            "desc": "0.2秒で発熱する憧れの高級トースターがふるさと納税でもらえる！毎朝の食パンが劇的に美味しくなり、日々の生活満足度が上がる大人気家電です。",
            "donation": "30,000円",
            "keyword": "ふるさと納税 アラジン トースター 加西市"
        },
        {
            "rank": "第9位",
            "tag": "極上ごちそう",
            "title": "宮崎県産 うなぎ蒲焼 特大サイズ 2〜3尾セット",
            "city": "宮崎県都農町",
            "desc": "職人が香ばしく焼き上げた国産うなぎ。外はカリッと中はふっくら。年末年始の家族の集まりや自分へのご褒美ディナーにぴったりです。",
            "donation": "12,000円〜15,000円",
            "keyword": "ふるさと納税 うなぎ 蒲焼 特大 宮崎"
        },
        {
            "rank": "第10位",
            "tag": "消耗品ストック",
            "title": "花王 アタック抗菌EX 洗濯洗剤 詰め替え 超特大セット",
            "city": "和歌山県和歌山市",
            "desc": "毎日使う洗剤だからこそ絶対に無駄にならない。部屋干し臭を消臭する大人気アタックが超特大容量で届き、日々の買い出しの手間から解放されます。",
            "donation": "10,000円",
            "keyword": "ふるさと納税 アタック抗菌EX 洗剤 詰め替え"
        }
    ]

    cards = []
    for it in items:
        kw = it["keyword"]
        target_search = f"https://search.rakuten.co.jp/search/mall/{kw}/"
        rakuten_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={urllib.parse.quote(target_search, safe='')}&link_type=text"
        amazon_url = f"https://www.amazon.co.jp/s?k={urllib.parse.quote(kw)}&tag={AMAZON_TAG}"
        
        cards.append(f"""
        <div class="p-5 bg-white border-2 border-amber-200/90 rounded-2xl shadow-sm hover:shadow-md transition space-y-3">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <div class="flex items-center gap-2">
              <span class="px-2.5 py-1 bg-gradient-to-r from-amber-500 to-orange-500 text-white font-black text-xs rounded-lg shadow-2xs">
                {it['rank']}
              </span>
              <span class="text-xs font-bold text-slate-500">{it['city']}</span>
            </div>
            <span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
              {it['tag']}
            </span>
          </div>

          <h3 class="text-base font-black text-slate-900 leading-snug">
            {it['title']}
          </h3>

          <p class="text-xs text-slate-600 leading-relaxed">
            {it['desc']}
          </p>

          <div class="pt-2 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div class="text-xs">
              <span class="text-slate-400">寄付額目安:</span>
              <span class="text-rose-600 font-extrabold text-sm ml-1">{it['donation']}</span>
              <span class="text-[10px] text-slate-500 ml-1">（実質自己負担2,000円枠）</span>
            </div>
            <div class="flex items-center gap-2">
              <a href="{rakuten_url}" target="_blank" rel="noopener noreferrer sponsored" class="px-4 py-2 bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white text-xs font-black rounded-xl shadow-sm transition flex items-center gap-1">
                <span>🛍️ 楽天市場で返礼品を見る・ポイント還元比較 ↗</span>
              </a>
            </div>
          </div>
        </div>
        """)

    all_cards = "\\n".join(cards)
    return f"""
    <!-- 👑 楽天ふるさと納税 還元率最強BEST10 特集セクション -->
    <section class="space-y-4 my-8">
      <div class="p-5 bg-gradient-to-r from-rose-50 via-amber-50 to-orange-50 border-2 border-rose-300 rounded-3xl space-y-2">
        <div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-rose-600 text-white text-xs font-black shadow-2xs">
          <span>👑 2026年最新</span> ほぽりん厳選・生活費防衛返礼品ランキング
        </div>
        <h2 class="text-lg md:text-xl font-black text-slate-900">
          【還元率最強BEST10】生活費を直接浮かす実用特化型返礼品
        </h2>
        <p class="text-xs text-slate-700 leading-relaxed">
          贅沢品よりも日々の食費・日用品を節約して家計を守りたい方へ。リピート率・還元率・生活費削減効果の3軸で厳選した絶対失敗しない神返礼品一覧です。（※12月は品切れが相次ぐためお早めの寄付を推奨します）
        </p>
      </div>

      <div class="space-y-4">
        {all_cards}
      </div>

      <!-- 下部シミュレーター誘導 -->
      <div class="p-5 bg-gradient-to-br from-indigo-900 to-blue-900 text-white rounded-3xl shadow-lg flex flex-col sm:flex-row items-center justify-between gap-4">
        <div class="space-y-1 text-center sm:text-left">
          <span class="text-xs font-bold text-yellow-300">💡 まだ寄付上限額を調べていない方へ</span>
          <h3 class="text-base font-extrabold">年収と家族構成を入れるだけ！楽天公式3秒シミュレーター</h3>
          <p class="text-xs text-indigo-200">自己負担2,000円を超えないための正確な上限金額を今すぐ無料で確認できます。</p>
        </div>
        <a href="{rakuten_sim_url}" target="_blank" rel="noopener noreferrer sponsored" class="shrink-0 px-5 py-3 bg-gradient-to-r from-yellow-400 to-amber-500 hover:from-yellow-300 hover:to-amber-400 text-slate-950 font-black text-xs md:text-sm rounded-xl shadow-md transition transform hover:scale-105 flex items-center gap-2">
          <span>🎁 上限額を今すぐ無料診断 ↗</span>
        </a>
      </div>
    </section>
    """

def get_store1_amazon_card(art):
    cat = art.get("category", "")
    title = art.get("title", "")
    if "ふるさと納税" in title or "マイナ" in title or "スマホ" in title or "e-Tax" in title or "確定申告" in title or "税金" in cat or "NISA" in title:
        item_title = "マイナポータル・e-Tax確定申告の必須アイテム＆ふるさと納税返礼品"
        keyword = "マイナンバーカード ICカードリーダー 確定申告 本"
        desc = "スマホやPCでのe-Tax・マイナポータル申請をスムーズにする公的個人認証対応ICカードリーダーや、最新の税金・控除ハック本をAmazon・楽天でチェックできます。"
        high_ticket_badge = "💰 節税・控除枠の無料最大化"
        high_ticket_title = "【楽天ふるさと納税】年収・家族構成を入れるだけ！控除上限額3秒シミュレーター"
        high_ticket_desc = "自己負担2,000円で黒毛和牛・海鮮・日用品がもらえる「ふるさと納税」の自分の上限額を無料で診断。楽天ポイントも同時に貯まってダブルでお得です。"
        high_ticket_target = "https://event.rakuten.co.jp/furusato/guide/simulation/"
        high_ticket_btn = "🎁 楽天ふるさと納税で無料控除シミュレーション＆人気返礼品を見る"
        amazon_sub_keyword = "ふるさと納税 確定申告 節税 本"
    elif "省エネ" in title or "電気" in title or "エアコン" in title or "断熱" in title or "補助金" in cat or "住宅" in title:
        item_title = "電気代・光熱費を即効カットする省エネ・断熱対策グッズ"
        keyword = "省エネ 断熱シート スマートプラグ 節電グッズ"
        desc = "補助金と併用してさらに光熱費を抑える窓用断熱シート、消費電力が見えるスマートプラグ、最新省エネ家電の売れ筋ランキングをチェック！"
        high_ticket_badge = "⚡ 固定費・光熱費の無料診断"
        high_ticket_title = "【固定費削減】省エネ家電・断熱リフォーム＆節電アイテム徹底比較ランキング"
        high_ticket_desc = "国の補助金対象にもなる最新省エネエアコン・給湯器・内窓断熱グッズの価格とポイント還元率を一括比較。毎月の電気・ガス代を根本から引き下げます。"
        high_ticket_target = "https://search.rakuten.co.jp/search/mall/%E7%9C%81%E3%82%A8%E3%83%8D%E5%AE%B6%E9%9B%BB+%E7%AF%80%E9%9B%BB/"
        high_ticket_btn = "⚡ 楽天市場で省エネ・節電ランキング＆還元率をチェックする"
        amazon_sub_keyword = "省エネ家電 節電タップ スマートリモコン"
    elif "教育" in title or "失業" in title or "雇用" in title or "年収" in title or "キャリア" in title:
        item_title = "給付金対象講座にも対応！資格取得・リスキリング実用書ランキング"
        keyword = "資格 勉強 リスキリング 補助金 税金 本"
        desc = "教育訓練給付金（最大70%〜80%還付）の対象となるIT・簿記・FP・医療事務などの人気資格テキストやキャリアアップ実用書。"
        high_ticket_badge = "🎓 給付金対象・キャリア支援"
        high_ticket_title = "【最大70%還付】教育訓練給付金で取れる人気資格・通信講座テキスト特集"
        high_ticket_desc = "ハローワークの給付金制度を使って実質負担を大幅に抑えられる国家資格・ITスキル・FP講座の定番テキスト＆問題集を今すぐチェック！"
        high_ticket_target = "https://search.rakuten.co.jp/search/mall/%E8%B3%87%E6%A0%BC+%E9%80%9A%E4%BF%A1%E8%AC%9B%E5%BA%A7+%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88/"
        high_ticket_btn = "📚 給付金で狙える人気資格テキスト・講座を楽天で見る"
        amazon_sub_keyword = "FP 簿記 ITパスポート 資格 テキスト"
    else:
        item_title = "知らないと損する「お金・補助金・税金」のベストセラー実用書＆家計管理グッズ"
        keyword = "補助金 税金 届出 だけでお金がもらえる本"
        desc = "申請だけで貰える給付金・手当・減税制度を1冊で網羅できる人気の制度ハック本や、領収書・公的書類の整理に便利なドキュメントファイル。"
        high_ticket_badge = "📊 家計防衛・無料診断特集"
        high_ticket_title = "【申請漏れゼロへ】届出だけでもらえるお金・ふるさと納税・節税バイブル特集"
        high_ticket_desc = "年金・医療費・子育て・住宅など、役所や税務署が教えてくれない「申請主義」の給付金を網羅したベストセラーガイドとふるさと納税の特設会場。"
        high_ticket_target = "https://event.rakuten.co.jp/furusato/"
        high_ticket_btn = "🏆 楽天ふるさと納税 特設会場＆控除シミュレーターを見る"
        amazon_sub_keyword = "届出だけでもらえるお金 税金 補助金 本"

    query = urllib.parse.quote(keyword)
    amazon_url = f"https://www.amazon.co.jp/s?k={query}&tag={AMAZON_TAG}"
    rakuten_search_url = f"https://search.rakuten.co.jp/search/mall/{query}/"
    rakuten_pc = urllib.parse.quote(rakuten_search_url, safe="")
    rakuten_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={rakuten_pc}&link_type=text"

    ht_pc = urllib.parse.quote(high_ticket_target, safe="")
    ht_rakuten_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={ht_pc}&link_type=text"
    ht_amazon_url = f"https://www.amazon.co.jp/s?k={urllib.parse.quote(amazon_sub_keyword)}&tag={AMAZON_TAG}"

    return f"""
    <!-- 特大単価・高成約枠：カテゴリ連動シミュレーション＆特設診断 -->
    <div class="my-6 p-5 bg-gradient-to-br from-indigo-50 via-blue-50 to-emerald-50 border-2 border-indigo-200 rounded-2xl shadow-sm space-y-3">
      <div class="flex items-center justify-between flex-wrap gap-2">
        <span class="px-2.5 py-0.5 rounded-full text-[11px] font-extrabold bg-indigo-600 text-white">{high_ticket_badge}</span>
        <span class="text-[10px] text-indigo-700 font-bold">PR・公式シミュレーション＆特設ガイド</span>
      </div>
      <h3 class="text-sm md:text-base font-extrabold text-slate-900 leading-snug">{high_ticket_title}</h3>
      <p class="text-xs text-slate-700 leading-relaxed">{high_ticket_desc}</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
        <a href="{ht_rakuten_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-3 px-4 bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-500 hover:to-blue-500 text-white text-center rounded-xl font-bold text-xs shadow-md transition-all flex items-center justify-center gap-1.5">
          <span>{high_ticket_btn}</span>
          <span>↗</span>
        </a>
        <a href="{ht_amazon_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-3 px-4 bg-slate-900 hover:bg-slate-800 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>📘 Amazonでベストセラー解説書・30日間無料読み放題を見る</span>
          <span>↗</span>
        </a>
      </div>
    </div>

    <!-- 物販アフィリエイト枠：記事テーマ別 家計防衛アイテム -->
    <div class="my-6 p-5 bg-gradient-to-r from-amber-50/90 to-orange-50/90 border border-amber-200 rounded-2xl shadow-sm space-y-3">
      <div class="flex items-center justify-between">
        <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-600 text-white">🐧 ほぽりん厳選・家計防衛アイテム</span>
        <span class="text-[10px] text-amber-700 font-bold">PR・Amazon / 楽天アフィリエイト</span>
      </div>
      <h3 class="text-sm md:text-base font-extrabold text-slate-900">{item_title}</h3>
      <p class="text-xs text-slate-600 leading-relaxed">{desc}</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
        <a href="{amazon_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-2.5 px-4 bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>🛒 Amazonで人気の関連アイテムを見る</span>
          <span>↗</span>
        </a>
        <a href="{rakuten_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-2.5 px-4 bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>🛍️ 楽天市場でポイント還元を比較する</span>
          <span>↗</span>
        </a>
      </div>
    </div>
    """

def build_index(articles):
    cards_html = ""
    for art in articles:
        cards_html += f"""
        <article class="bg-white border border-slate-200 rounded-2xl p-5 md:p-6 shadow-sm hover:shadow-md transition-all flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold px-2.5 py-0.5 rounded bg-blue-100 text-blue-800">{art['category']}</span>
              <time class="text-xs text-slate-400">{art['date']}</time>
            </div>
            <h2 class="text-base md:text-lg font-bold text-slate-900 hover:text-blue-600 transition-colors leading-snug">
              <a href="/articles/{art['id']}">{art['title']}</a>
            </h2>
            <p class="text-xs text-slate-600 mt-2.5 leading-relaxed line-clamp-3">{art['summary']}</p>
          </div>
          <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
            <span class="text-[11px] text-slate-400 flex items-center gap-1">
              <span>✍ ほぽりん要約</span>
            </span>
            <a href="/articles/{art['id']}" class="text-xs font-bold text-blue-600 hover:underline flex items-center gap-1">
              詳しく見る →
            </a>
          </div>
        </article>
        """

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  {BASE_HTML_HEAD}
  <title>公的ライフハック速報 - 制度・給付金・生活マネーまとめ by ほぽりん</title>
  <meta name="description" content="難解な公的制度・補助金・減税手続きを、3秒でわかる結論・チェックリスト・比較表で解説する生活応援メディアです。運営：ほぽりん">
  <link rel="canonical" href="{SITE_URL}/">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="公的ライフハック速報 by ほぽりん">
  <meta property="og:title" content="公的ライフハック速報 - 制度・給付金・生活マネーまとめ by ほぽりん">
  <meta property="og:description" content="難解な公的制度・補助金・減税手続きを、3秒でわかる結論・チェックリスト・比較表で解説する生活応援メディアです。">
  <meta property="og:url" content="{SITE_URL}/">
  <meta property="og:image" content="{SITE_URL}/assets/hoporin_banner.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@ramune_lilipat">
  <meta name="twitter:title" content="公的ライフハック速報 - 制度・給付金・生活マネーまとめ by ほぽりん">
  <meta name="twitter:description" content="難解な公的制度・補助金・減税手続きを、3秒でわかる結論・チェックリスト・比較表で解説する生活応援メディアです。">
  <meta name="twitter:image" content="{SITE_URL}/assets/hoporin_banner.jpg">
</head>
<body class="bg-slate-50 text-slate-800 antialiased min-h-screen flex flex-col justify-between">
  <div>
    {HEADER_NAV}
    
    <main class="max-w-4xl mx-auto px-4 py-6 md:py-8 space-y-6">
      
      <!-- Hero -->
      <section class="bg-gradient-to-r from-blue-700 via-indigo-700 to-blue-800 text-white rounded-3xl p-6 md:p-8 shadow-md">
        <div class="flex items-center gap-2 mb-2 flex-wrap">
          <span class="px-3 py-1 rounded-full text-xs font-semibold bg-white/20 text-white">
            公的情報・補助金速報
          </span>
          <span class="text-xs text-blue-200">編集長：ほぽりん (@ramune_lilipat)</span>
        </div>
        <h1 class="text-2xl md:text-3xl font-extrabold tracking-tight">「知らないと損する」公的制度を<br class="hidden sm:inline">3秒でわかる結論に。</h1>
        <p class="text-xs md:text-sm text-blue-100 mt-2 max-w-xl leading-relaxed">
          難しいお役所発表を、生活者が今すぐ得する具体的なアクションに要約してお届けします。
        </p>
      </section>

      <!-- 🚨 2026年末駆け込み・特設ふるさと納税ゴールドバナー -->
      <section class="bg-gradient-to-r from-amber-500 via-orange-500 to-rose-500 text-white rounded-3xl p-6 md:p-7 shadow-lg relative overflow-hidden">
        <div class="relative z-10 flex flex-col md:flex-row items-center justify-between gap-5">
          <div class="space-y-2 text-center md:text-left">
            <div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 text-yellow-100 text-xs font-black shadow-2xs">
              <span>🚨 2026年末 駆け込み生活防衛</span>
              <span class="bg-rose-600 text-white px-2 py-0.2 rounded-full text-[10px]">12/31締切</span>
            </div>
            <h2 class="text-xl md:text-2xl font-black leading-tight text-white drop-shadow-sm">
              自己負担2,000円で生活費を数万円浮かす！<br class="hidden sm:inline">
              楽天ふるさと納税『控除限度額3秒チェック＆還元率最強BEST10』
            </h2>
            <p class="text-xs md:text-sm text-orange-100 leading-relaxed max-w-xl">
              年末調整・確定申告する会社員・公務員必見！お米20kg・メガ盛り豚肉・日用品が実質タダ同然で届く神返礼品と、あなたの控除限度額シミュレーションを完全図解。
            </p>
          </div>
          <div class="shrink-0 flex flex-col sm:flex-row md:flex-col gap-2 w-full md:w-auto">
            <a href="/articles/furusato-nozei-killer-ranking-2026" class="px-6 py-3.5 bg-white hover:bg-yellow-50 text-orange-600 font-black text-xs md:text-sm rounded-2xl shadow-md transition transform hover:scale-105 text-center flex items-center justify-center gap-2">
              <span>🎁 特設攻略＆神返礼品BEST10を見る</span>
              <span>→</span>
            </a>
            <a href="https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={urllib.parse.quote('https://event.rakuten.co.jp/furusato/guide/simulation/', safe='')}&link_type=text" target="_blank" rel="noopener noreferrer sponsored" class="px-5 py-2.5 bg-orange-950/40 hover:bg-orange-950/60 text-yellow-200 border border-yellow-300/40 font-bold text-xs rounded-xl transition text-center flex items-center justify-center gap-1.5">
              <span>⏱️ 楽天公式 3秒限度額診断 ↗</span>
            </a>
          </div>
        </div>
      </section>

      {live_ad_box("トップ上部")}

      <!-- Article Grid -->
      <section class="space-y-4">
        <div class="flex items-center justify-between border-b border-slate-200 pb-2">
          <h2 class="text-base font-bold text-slate-800 flex items-center gap-2">
            <span class="w-2.5 h-2.5 rounded-full bg-blue-600"></span>
            注目の制度・給付金解説（全{len(articles)}記事）
          </h2>
          <span class="text-xs text-slate-400">毎日定時更新中</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cards_html}
        </div>
      </section>

      <!-- 姉妹店クロス送客バナー -->
      <section class="p-5 bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-200 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-4">
        <div class="space-y-1">
          <span class="text-[11px] font-bold px-2 py-0.5 rounded bg-emerald-600 text-white">姉妹メディアのご案内</span>
          <h3 class="text-sm md:text-base font-bold text-slate-900">🦊 イケロのコスメ成分ラボ・プチプラ速報</h3>
          <p class="text-xs text-slate-600">1万円のデパコスと同じ有効成分が入った1,000円台の神プチプラを科学的根拠で徹底比較！</p>
        </div>
        <a href="https://lilipat-cosme-bayarts.com" target="_blank" rel="noopener" class="shrink-0 px-4 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-xl shadow-sm transition">
          コスメ成分ラボを見る →
        </a>
      </section>

      {live_ad_box("トップ下部")}

    </main>
  </div>
  {FOOTER}
</body>
</html>
"""

def build_article_page(art, all_articles=None):
    import urllib.parse
    all_articles = all_articles or []
    audience_li = "".join([f'<li class="flex items-start gap-2 text-sm text-slate-700"><span class="text-blue-500 font-bold mt-0.5">✅</span><span class="leading-relaxed">{a}</span></li>' for a in art['target_audience']])
    
    table_headers = "".join([f'<th class="px-3 py-2.5 font-bold bg-slate-100 whitespace-nowrap">{h}</th>' for h in art['table_headers']])
    table_rows = ""
    for r in art['table_rows']:
        table_rows += '<tr class="border-b border-slate-100 hover:bg-slate-50/50">' + "".join([f'<td class="px-3 py-2.5 text-slate-700 whitespace-nowrap sm:whitespace-normal">{c}</td>' for c in r]) + '</tr>'

    steps_html = ""
    for s in art['steps']:
        steps_html += f"""
        <div class="p-4 bg-slate-50 border border-slate-200 rounded-2xl space-y-1.5">
          <div class="font-bold text-xs text-blue-600 flex items-center gap-1.5">
            <span class="px-2 py-0.5 rounded bg-blue-100 text-blue-800 font-mono font-bold">{s['step']}</span>
            <span class="text-slate-900 text-sm">{s['title']}</span>
          </div>
          <p class="text-xs md:text-sm text-slate-600 leading-relaxed pl-1">{s['desc']}</p>
        </div>
        """

    faq_html = ""
    faq_entities = []
    for f in art['faq']:
        faq_html += f"""
        <div class="space-y-1 p-3 bg-slate-50 rounded-xl border border-slate-100">
          <div class="font-bold text-xs md:text-sm text-slate-900 flex items-start gap-1.5">
            <span class="text-blue-600 font-bold">Q.</span>
            <span>{f['q']}</span>
          </div>
          <div class="text-xs md:text-sm text-slate-600 pl-4 border-l-2 border-emerald-500 mt-1 leading-relaxed">
            {f['a']}
          </div>
        </div>
        """
        faq_entities.append({
            "@type": "Question",
            "name": f['q'],
            "acceptedAnswer": {"@type": "Answer", "text": f['a']}
        })

    # 関連人気記事（自記事以外から最大4件）
    related = [a for a in all_articles if a['id'] != art['id']][:4]
    related_html = ""
    for r_art in related:
        related_html += f"""
        <a href="/articles/{r_art['id']}" class="block p-4 bg-slate-50 hover:bg-blue-50/60 border border-slate-200 hover:border-blue-300 rounded-2xl transition group">
          <div class="flex items-center justify-between text-[11px] text-slate-400 mb-1">
            <span class="px-2 py-0.5 rounded bg-blue-100 text-blue-800 font-bold">{r_art['category']}</span>
            <span>{r_art['date']}</span>
          </div>
          <div class="text-xs md:text-sm font-bold text-slate-900 group-hover:text-blue-600 leading-snug">{r_art['title']}</div>
        </a>
        """
    next_art = related[0] if related else art
    article_url = f"{SITE_URL}/articles/{art['id']}"
    encoded_title = urllib.parse.quote(f"【保存版】{art['title']} #公的ライフハック #給付金 #ほぽりん")
    encoded_url = urllib.parse.quote(article_url)

    json_ld = json.dumps([
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": art['title'],
            "description": art['summary'],
            "image": [f"{SITE_URL}/assets/hoporin_banner.jpg"],
            "datePublished": art['date'],
            "dateModified": art['date'],
            "author": [{"@type": "Person", "name": "ほぽりん", "url": f"{SITE_URL}/about"}]
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": faq_entities
        }
    ], ensure_ascii=False)

    if art['id'] == 'furusato-nozei-killer-ranking-2026':
        furusato_feature_html = get_furusato_killer_ranking_cards()
    else:
        furusato_feature_html = get_furusato_hub_callout()

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  {BASE_HTML_HEAD}
  <title>{art['title']} - 公的ライフハック速報 by ほぽりん</title>
  <meta name="description" content="{art['summary']}">
  <link rel="canonical" href="{article_url}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="公的ライフハック速報 by ほぽりん">
  <meta property="og:title" content="{art['title']}">
  <meta property="og:description" content="{art['summary']}">
  <meta property="og:url" content="{article_url}">
  <meta property="og:image" content="{SITE_URL}/assets/hoporin_banner.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@ramune_lilipat">
  <meta name="twitter:title" content="{art['title']}">
  <meta name="twitter:description" content="{art['summary']}">
  <meta name="twitter:image" content="{SITE_URL}/assets/hoporin_banner.jpg">
  <script type="application/ld+json">{json_ld}</script>
</head>
<body class="bg-slate-50 text-slate-800 antialiased min-h-screen flex flex-col justify-between">
  <div>
    {HEADER_NAV}

    <main class="max-w-3xl mx-auto px-4 py-6 md:py-8">
      
      <div class="bg-white border border-slate-200 rounded-3xl p-5 md:p-8 shadow-sm space-y-6">
        
        <!-- Breadcrumbs -->
        <nav class="text-xs text-slate-400 flex items-center gap-1.5">
          <a href="/" class="hover:underline">ホーム</a>
          <span>›</span>
          <span>{art['category']}</span>
        </nav>

        <div>
          <div class="flex items-center gap-2 mb-2 flex-wrap">
            <span class="text-xs font-bold px-2.5 py-0.5 rounded bg-blue-100 text-blue-800">{art['category']}</span>
            <time class="text-xs text-slate-400">{art['date']} 更新</time>
            <span class="text-xs text-slate-400">・ 編集: ほぽりん</span>
          </div>
          <h1 class="text-xl md:text-2xl font-bold text-slate-900 leading-snug">
            {art['title']}
          </h1>
        </div>

        <!-- 3-sec summary -->
        <div class="bg-blue-50 border-l-4 border-blue-600 p-4 md:p-5 rounded-r-2xl">
          <div class="text-xs font-bold text-blue-800 mb-1 flex items-center gap-1">
            <span>⏱️</span> 【3秒でわかる結論】
          </div>
          <p class="text-sm md:text-base text-slate-700 leading-relaxed font-medium">
            {art['summary']}
          </p>
        </div>

        <!-- Section 1 -->
        <section class="space-y-3">
          <h2 class="text-base md:text-lg font-bold text-slate-900 flex items-center gap-2 border-b border-slate-200 pb-2">
            <span class="w-6 h-6 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">1</span>
            あなたは対象？対象者チェックリスト
          </h2>
          <ul class="space-y-2.5 pl-1">
            {audience_li}
          </ul>
          <div class="mt-4 p-4 bg-emerald-50 border border-emerald-200 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-xs md:text-sm">
            <span class="text-emerald-800 font-semibold">💡 いくら得する？（目安受給・減税額）</span>
            <span class="font-bold text-emerald-700 text-sm md:text-base">{art['benefit_amount']}</span>
          </div>
        </section>

        <!-- Section 2 -->
        <section class="space-y-3">
          <div class="flex items-center justify-between border-b border-slate-200 pb-2">
            <h2 class="text-base md:text-lg font-bold text-slate-900 flex items-center gap-2">
              <span class="w-6 h-6 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">2</span>
              【一覧表】条件と具体的な控除・補助内容
            </h2>
          </div>
          <div class="text-[11px] text-slate-400 block sm:hidden">← 指で左右にスクロールできます →</div>
          <div class="overflow-x-auto rounded-2xl border border-slate-200">
            <table class="w-full text-xs md:text-sm text-left">
              <thead><tr>{table_headers}</tr></thead>
              <tbody>{table_rows}</tbody>
            </table>
          </div>
        </section>

        {furusato_feature_html}

        {live_ad_box("記事中間・高クリック率枠")}

        <!-- Section 3 -->
        <section class="space-y-3">
          <h2 class="text-base md:text-lg font-bold text-slate-900 flex items-center gap-2 border-b border-slate-200 pb-2">
            <span class="w-6 h-6 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">3</span>
            損しないための手続き 3ステップ
          </h2>
          <div class="space-y-3">
            {steps_html}
          </div>
        </section>

        <!-- Section 4 -->
        <section class="space-y-3">
          <h2 class="text-base md:text-lg font-bold text-slate-900 flex items-center gap-2 border-b border-slate-200 pb-2">
            <span class="w-6 h-6 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">4</span>
            よくある疑問・Q&A
          </h2>
          <div class="space-y-3">
            {faq_html}
          </div>
        </section>

        <!-- ほぽりんの生活者リアルアドバイス -->
        <div class="p-5 bg-amber-50/80 border-2 border-amber-200/90 rounded-2xl space-y-2 shadow-sm">
          <div class="flex items-center gap-2">
            <span class="w-7 h-7 rounded-full bg-amber-500 text-white flex items-center justify-center font-bold text-xs shadow">ほ</span>
            <span class="font-extrabold text-sm text-amber-900">ほぽりんの生活者リアルアドバイス（編集後記）</span>
          </div>
          <p class="text-xs md:text-sm text-amber-950/90 leading-relaxed pl-1 font-medium">
            {art.get('hoporin_tip', '申請窓口は混雑することが多いので、オンライン手続きが可能なものはスマホから済ませるのが一番おすすめです！')}
          </p>
        </div>

        <!-- Amazonアソシエイト連動（ikerocosme-22）：記事テーマ別 節税・家計防衛おすすめアイテム枠 -->
        {get_store1_amazon_card(art)}

        <!-- SNSシェア＆フォロー促しボタン -->
        <div class="flex flex-wrap items-center justify-between gap-3 p-4 bg-slate-900 text-white rounded-2xl">
          <div class="text-xs">
            <div class="font-bold">📢 家族や友人にもこの制度をシェアしませんか？</div>
            <div class="text-slate-300 text-[11px]">申請漏れを防ぐため、Xでのブックマーク・共有がおすすめです🐧</div>
          </div>
          <div class="flex items-center gap-2">
            <a href="https://twitter.com/intent/tweet?text={encoded_title}&url={encoded_url}" target="_blank" rel="noopener noreferrer" class="px-3.5 py-2 bg-blue-500 hover:bg-blue-400 text-white rounded-xl text-xs font-bold transition">
              𝕏 ポストして保存
            </a>
            <a href="https://x.com/ramune_lilipat" target="_blank" rel="noopener noreferrer" class="px-3.5 py-2 bg-white/10 hover:bg-white/20 text-white rounded-xl text-xs font-bold transition">
              フォローする
            </a>
          </div>
        </div>

        <!-- Official source -->
        <div class="p-4 bg-slate-50 border border-slate-200 rounded-2xl text-xs space-y-1">
          <div class="font-bold text-slate-800">🏛️ 一次情報・公式発表引用元</div>
          <p class="text-slate-500">本記事は正確な制度理解のため、以下の公的機関の発表情報を基に要約・作成しています。</p>
          <a href="{art['source_url']}" target="_blank" rel="noopener noreferrer" class="text-blue-600 hover:underline flex items-center gap-1 font-medium mt-1">
            <span>{art['source_name']}</span> ↗
          </a>
        </div>

        <!-- 著者プロフィールカード（E-E-A-T対策） -->
        {AUTHOR_CARD}

        {live_ad_box("記事末尾・読了後レコメンド枠")}

        <!-- 🔥 サイト内回遊（PV倍増用・関連記事レコメンド） -->
        <section class="pt-4 border-t border-slate-200 space-y-3">
          <h3 class="text-sm md:text-base font-extrabold text-slate-900 flex items-center gap-1.5">
            <span>🔥</span> あわせて読みたい！今もっとも多く読まれている制度ハック
          </h3>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {related_html}
          </div>
        </section>

        <!-- 🦊 姉妹サイト相互送客カード -->
        <div class="p-4 bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-200 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-3">
          <div class="text-xs space-y-1">
            <span class="px-2 py-0.5 rounded bg-emerald-600 text-white font-bold text-[10px]">姉妹メディア人気記事</span>
            <div class="font-bold text-slate-900 text-sm">🦊 デパコス級なのに1,000円台！イケロのコスメ成分ラボ</div>
            <div class="text-slate-600">レチノール・ナイアシンアミド・セラミドなど科学的根拠で日用品・美容費を賢く節約！</div>
          </div>
          <a href="https://lilipat-cosme-bayarts.com" target="_blank" rel="noopener" class="shrink-0 px-3.5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-bold transition">
            成分比較を見る →
          </a>
        </div>

      </div>

    </main>
  </div>
  {FOOTER}
</body>
</html>
"""

def build_static_pages():
    about_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  {BASE_HTML_HEAD}
  <title>運営者情報・編集方針 - 公的ライフハック速報 (ほぽりん)</title>
</head>
<body class="bg-slate-50 text-slate-800 antialiased min-h-screen flex flex-col justify-between">
  <div>
    {HEADER_NAV}
    <main class="max-w-3xl mx-auto px-4 py-8">
      <div class="bg-white border border-slate-200 rounded-3xl p-6 md:p-8 shadow-sm space-y-6">
        <h1 class="text-xl font-bold text-slate-900 border-b border-slate-200 pb-3">運営者情報・編集方針</h1>
        
        <div class="flex items-center gap-4 p-4 bg-blue-50 rounded-2xl">
          <div class="w-16 h-16 rounded-full bg-blue-600 text-white flex-shrink-0 flex items-center justify-center font-bold text-2xl shadow">
            ほ
          </div>
          <div>
            <div class="text-base font-bold text-slate-900">ほぽりん（編集長・運営者）</div>
            <div class="text-xs text-slate-600 mt-1">
              生活情報ハック・公的給付金・税制リサーチャー。
            </div>
          </div>
        </div>

        <div class="space-y-4 text-xs md:text-sm text-slate-700 leading-relaxed">
          <h2 class="text-sm md:text-base font-bold text-slate-900">サイトの目的と理念</h2>
          <p>
            「公的ライフハック速報」は、省庁や各自治体などが発表する難解な公的制度・補助金・減税・給付金等の公式情報を、生活者が直感的に理解し活用できるよう分かりやすく整理・要約して発信する情報メディアです。
          </p>

          <h2 class="text-sm md:text-base font-bold text-slate-900">情報の正確性と一次情報（一次ソース）へのこだわり</h2>
          <p>
            記事の作成にあたっては、官公庁のプレスリリース、公式Webサイト、各自治体の手引きなどの「一次情報」を必ず精査・引用しています。制度の最新情報や個別具体的な申請方法については、必ず記事末尾に記載の公式リンク先をご確認ください。
          </p>

          <h2 class="text-sm md:text-base font-bold text-slate-900">お問い合わせ</h2>
          <p>
            掲載内容に関するお問い合わせや修正のご要望は、サイト管理者（ほぽりん）宛てにご連絡ください。
          </p>
        </div>
      </div>
    </main>
  </div>
  {FOOTER}
</body>
</html>"""

    privacy_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  {BASE_HTML_HEAD}
  <title>プライバシーポリシー・広告について - 公的ライフハック速報</title>
</head>
<body class="bg-slate-50 text-slate-800 antialiased min-h-screen flex flex-col justify-between">
  <div>
    {HEADER_NAV}
    <main class="max-w-3xl mx-auto px-4 py-8">
      <div class="bg-white border border-slate-200 rounded-3xl p-6 md:p-8 shadow-sm space-y-6">
        <h1 class="text-xl font-bold text-slate-900 border-b border-slate-200 pb-3">プライバシーポリシー・広告配信について</h1>
        <div class="space-y-4 text-xs md:text-sm text-slate-700 leading-relaxed">
          <h2 class="text-sm md:text-base font-bold text-slate-900">広告の配信について</h2>
          <p>
            当サイトでは、第三者配信の広告サービス（Google AdSense、忍者AdMax、各種アフィリエイトプログラム等）を利用しています。広告配信事業者は、利用者の興味に応じた広告を表示するためにCookie（クッキー）を使用することがあります。
          </p>
          <p>
            Amazonのアソシエイトとして、公的ライフハック速報は適格販売により収入を得ています。また、楽天アフィリエイト等のアフィリエイトプログラムに参加しています。
          </p>
          <h2 class="text-sm md:text-base font-bold text-slate-900">免責事項</h2>
          <p>
            当サイトに掲載されている情報については、可能な限り正確を期しておりますが、内容の正確性や安全性を完全に保証するものではありません。当サイトの情報を利用したことにより生じた損害等について、運営者（ほぽりん）は一切の責任を負いかねます。
          </p>
        </div>
      </div>
    </main>
  </div>
  {FOOTER}
</body>
</html>"""

    return about_html, privacy_html

def build_seo_files(articles):
    # sitemap.xml
    urls = [f"  <url><loc>{SITE_URL}/</loc><changefreq>daily</changefreq><priority>1.0</priority></url>"]
    for art in articles:
        urls.append(f"  <url><loc>{SITE_URL}/articles/{art['id']}</loc><lastmod>{art['date']}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>")
    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    with open(os.path.join(DIST_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    # robots.txt
    robots_txt = f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"
    with open(os.path.join(DIST_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots_txt)

    # rss.xml
    items = []
    for art in articles[:15]:
        items.append(f"    <item><title>{art['title']}</title><link>{SITE_URL}/articles/{art['id']}</link><description>{art['summary']}</description><pubDate>{art['date']}</pubDate></item>")
    rss_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>公的ライフハック速報 by ほぽりん</title><link>{SITE_URL}/</link><description>知らないと損する公的制度・給付金・減税まとめ</description>\n' + "\n".join(items) + "\n</channel></rss>\n"
    with open(os.path.join(DIST_DIR, "rss.xml"), "w", encoding="utf-8") as f:
        f.write(rss_xml)

    # Google Search Console 所有権確認ファイル
    gsc_file = "google38f9457e5c7ef474.html"
    with open(os.path.join(DIST_DIR, gsc_file), "w", encoding="utf-8") as f:
        f.write(f"google-site-verification: {gsc_file}")

    # /latest -> 最新公開記事への一時リダイレクト（HTTP 302・キャッシュ防止）
    slot_rank = {"slot1": 1, "slot2": 2, "slot3": 3, "slot4": 4, "slot5": 5}
    latest_art = None
    best_key = None
    for art in articles:
        if not art.get("id"):
            continue
        key = (str(art.get("date") or ""), slot_rank.get(art.get("slot"), 0))
        if best_key is None or key > best_key:
            latest_art = art
            best_key = key

    redirects_path = os.path.join(DIST_DIR, "_redirects")
    existing_rules = []
    if os.path.exists(redirects_path):
        with open(redirects_path, "r", encoding="utf-8") as rf:
            for line in rf:
                stripped = line.strip()
                if not stripped:
                    continue
                if stripped.startswith("# Auto-generated /latest"):
                    continue
                if stripped.startswith("/latest ") or stripped.startswith("/latest/ "):
                    continue
                if "//articles/" in stripped or ".html.html" in stripped:
                    continue
                existing_rules.append(stripped)

    redirect_lines = []
    if latest_art:
        latest_target = f"/articles/{latest_art['id']}"
        redirect_lines.append("# Auto-generated /latest redirect (HTTP 302 temporary redirect)")
        redirect_lines.append(f"/latest {latest_target} 302")
        redirect_lines.append(f"/latest/ {latest_target} 302")
        print(f"🔗 [Store 1] /latest -> {latest_target} (302)")

    seen_rule_keys = set()
    for r in existing_rules:
        key = r.split()[0] if r.split() else r
        if key not in seen_rule_keys:
            seen_rule_keys.add(key)
            redirect_lines.append(r)

    dedup_map_path = os.path.join(PROJECT_ROOT, "articles", "dedup_redirects.json")
    if os.path.exists(dedup_map_path):
        try:
            with open(dedup_map_path, "r", encoding="utf-8") as df:
                for raw_old, raw_new in json.load(df):
                    old_p = raw_old if raw_old.startswith("/") else f"/articles/{raw_old}"
                    new_p = raw_new if raw_new.startswith("/") else f"/articles/{raw_new}"
                    candidates = [old_p]
                    if not old_p.endswith(".html") and "*" not in old_p:
                        candidates.append(f"{old_p}.html")
                    for src_path in candidates:
                        if src_path not in seen_rule_keys:
                            seen_rule_keys.add(src_path)
                            redirect_lines.append(f"{src_path} {new_p} 301")
        except Exception as e:
            print(f"⚠️ Store 1 dedup_redirects.json load warning: {e}")

    with open(redirects_path, "w", encoding="utf-8") as rf:
        rf.write("\n".join(redirect_lines) + "\n")

    # Cloudflare Pages _headers（/latest のブラウザ・エッジキャッシュ完全無効化）
    headers_txt = (
        "/latest\n"
        "  Cache-Control: no-store, no-cache, must-revalidate, max-age=0\n"
        "/latest/\n"
        "  Cache-Control: no-store, no-cache, must-revalidate, max-age=0\n"
    )
    with open(os.path.join(DIST_DIR, "_headers"), "w", encoding="utf-8") as hf:
        hf.write(headers_txt)

def main():
    os.makedirs(DIST_DIR, exist_ok=True)
    os.makedirs(os.path.join(DIST_DIR, "articles"), exist_ok=True)

    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        articles = json.load(f)

    now_jst = datetime.now(JST)
    unlocked_slots = get_unlocked_slots_store1(now_jst)
    published_articles = [a for a in articles if is_article_unlocked_store1(a, now_jst)]
    print(f"🕒 [Store 1] 現在JST: {now_jst.strftime('%H:%M')} | 解放スロット: {unlocked_slots} | 公開記事数: {len(published_articles)}/{len(articles)}")

    # 1. index.html (解放済み記事のみ掲載)
    with open(os.path.join(DIST_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index(published_articles))

    # 2. article pages (全記事HTMLを生成 + 孤児重複HTMLのクリーンアップ)
    valid_ids = set(a["id"] for a in articles)
    dist_articles_dir = os.path.join(DIST_DIR, "articles")
    for art in articles:
        p = os.path.join(dist_articles_dir, f"{art['id']}.html")
        with open(p, "w", encoding="utf-8") as f:
            f.write(build_article_page(art, published_articles))
    for fname in os.listdir(dist_articles_dir):
        if fname.endswith(".html") and fname[:-5] not in valid_ids:
            os.remove(os.path.join(dist_articles_dir, fname))
            print(f"🧹 [Store 1] Cleaned up orphan article file: {fname}")

    # 3. about & privacy & SEO files (sitemap.xml, robots.txt, rss.xml)
    about_html, privacy_html = build_static_pages()
    with open(os.path.join(DIST_DIR, "about.html"), "w", encoding="utf-8") as f:
        f.write(about_html)
    with open(os.path.join(DIST_DIR, "privacy.html"), "w", encoding="utf-8") as f:
        f.write(privacy_html)
    build_seo_files(published_articles)

    print("Site generated with real Ninja AdMax tags, OGP cards, and SEO sitemaps at:", DIST_DIR)

if __name__ == "__main__":
    main()
