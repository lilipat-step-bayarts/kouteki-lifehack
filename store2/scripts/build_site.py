#!/usr/bin/env python3
"""
コスメ成分ラボ・プチプラ速報 (2号店) 静的Webサイトビルダースクリプト
知恵のマスコット「イケロ」を前面に出したクリーンな美容サイエンスデザイン。
忍者AdMax（ビュー報酬）＋ A8.net・楽天・Amazon物販アフィリエイト（成約報酬）の二刀流構造。
"""

import os
import json
import re
import shutil
import urllib.parse
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))

def get_unlocked_slots_store2(now_jst):
    """
    2号店（イケロ）投稿時間（07:30, 10:30, 12:45, 18:30, 21:30 JST ※30分ずらし）に基づく公開解放スロット
    GitHub Actionsのcronは投稿目標時刻の10〜25分前に起動するため、
    ビルド時点で当枠の記事が即時トップページに掲載されるよう前倒しバッファを持たせる。
    """
    total_min = now_jst.hour * 60 + now_jst.minute
    if total_min < 390: # 06:30 JST 未満（深夜〜未明）
        return []
    elif total_min < 570: # 09:30 JST 未満（朝枠 07:30目標）
        return ["slot1"]
    elif total_min < 720: # 12:00 JST 未満（午前枠 10:30目標）
        return ["slot1", "slot2"]
    elif total_min < 1050: # 17:30 JST 未満（昼枠 12:45目標）
        return ["slot1", "slot2", "slot3"]
    elif total_min < 1230: # 20:30 JST 未満（夕枠 18:30目標）
        return ["slot1", "slot2", "slot3", "slot4"]
    else: # 20:30 JST 以降（夜枠 21:30目標）
        return ["slot1", "slot2", "slot3", "slot4", "slot5"]

def is_article_unlocked_store2(article, now_jst):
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
    return slot in get_unlocked_slots_store2(now_jst)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTICLES_DIR = os.path.join(PROJECT_ROOT, "articles")
ARTICLES_JSON = os.path.join(ARTICLES_DIR, "articles.json")
DIST_DIR = os.path.join(PROJECT_ROOT, "dist")
DIST_ARTICLES_DIR = os.path.join(DIST_DIR, "articles")
DIST_ASSETS_DIR = os.path.join(DIST_DIR, "assets")

GA4_MEASUREMENT_ID = "G-0FE5RR0XE2"
GA4_HEAD_TAG = f"""  <!-- Google tag (gtag.js) -->
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_MEASUREMENT_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA4_MEASUREMENT_ID}');
  </script>"""

SITE_TITLE = "コスメ成分ラボ・プチプラ速報 | 知恵の案内人イケロが忖度なし比較"
SITE_DESCRIPTION = "高いデパコスと何が違う？レチノール、ナイアシンアミド、ヒト型セラミド、ビタミンCなどの有効成分を、知恵のマスコット『イケロ』が科学的根拠に基づいて徹底比較・解説する美容情報メディア。"
SITE_URL = "https://lilipat-cosme-bayarts.com"

AMAZON_TAG = "ikerocosme-22"
RAKUTEN_AF_ID = "597f29ed.f305c9f6.597f29ee.8555f86c"

# Google AdSense 審査モード（True の間は競合他社広告・忍者AdMax枠を一時非表示にし、純粋なコンテンツ体験とAdSense審査通過を最優先）
ADSENSE_REVIEW_MODE = True

# スポンサー・公式特集ユニット（忍者AdMax＋公式スキンケア特集ガイド）
_NINJA_AD_SCRIPT_RAW = f"""
<!-- 成分ラボ・公式スキンケア特集＆忍者AdMax -->
<div class="my-6 p-4 bg-gradient-to-br from-emerald-50/50 via-white to-teal-50/40 rounded-2xl border border-emerald-100 shadow-2xs overflow-hidden">
  <div class="flex items-center justify-between mb-2 pb-1 border-b border-emerald-100 text-[10px] font-bold text-emerald-700 uppercase tracking-wider">
    <span class="flex items-center gap-1">🧪 スポンサーリンク ＆ 公式スキンケア特集ガイド</span>
    <span class="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full text-[9px] font-medium">PR / エビデンス重視</span>
  </div>

  <!-- 忍者AdMax：全端末（PC・スマホ）共通で確実に表示・インプレッション計測 -->
  <div class="my-3 flex justify-center items-center overflow-hidden">
    <!-- admax -->
    <script src="https://adm.shinobi.jp/s/b133ea03dc5417daa8dc029d6b6b4816"></script>
    <!-- admax -->
  </div>

  <div class="mt-2 flex flex-col md:flex-row items-center justify-between gap-3 p-3 bg-white/95 rounded-xl border border-emerald-100 text-left">
    <div class="space-y-1 flex-1">
      <div class="flex items-center gap-2">
        <span class="px-2 py-0.5 rounded bg-emerald-600 text-white font-extrabold text-[10px]">成分チェック</span>
        <h3 class="text-xs md:text-sm font-extrabold text-slate-800 leading-snug">
          科学的エビデンスで選ぶ！今月注目のプチプラ化粧水＆薬用美容液
        </h3>
      </div>
      <p class="text-[11px] text-slate-500 leading-relaxed">
        レチノール、ビタミンC、セラミド等、有効成分の全成分表示を徹底チェック。自分に合った処方設計を一覧で比較できます。
      </p>
    </div>
    <div class="shrink-0 flex items-center gap-2 w-full md:w-auto">
      <a href="/about" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-xl shadow-2xs transition flex items-center justify-center gap-1.5 whitespace-nowrap w-full md:w-auto">
        <span>イケロの成分解析基準 ↗</span>
      </a>
    </div>
  </div>
</div>
"""

_NINJA_AD_INLINE_UNIT_RAW = """
<!-- 忍者AdMax：記事導入直後・トップ上部 視認性最適化枠 -->
<div class="my-5 p-3 bg-slate-50/80 rounded-2xl border border-slate-200/80 text-center overflow-hidden">
  <div class="text-[10px] font-bold text-slate-400 tracking-wider mb-2">SPONSORED LINK</div>
  <div class="flex justify-center items-center overflow-hidden">
    <!-- admax -->
    <script src="https://adm.shinobi.jp/s/b133ea03dc5417daa8dc029d6b6b4816"></script>
    <!-- admax -->
  </div>
</div>
"""

NINJA_AD_SCRIPT = "" if ADSENSE_REVIEW_MODE else _NINJA_AD_SCRIPT_RAW
NINJA_AD_INLINE_UNIT = "" if ADSENSE_REVIEW_MODE else _NINJA_AD_INLINE_UNIT_RAW

# 執筆・監修者プロフィールカード（最高峰E-E-A-T対策）
IKERO_AUTHOR_CARD = """
      <!-- 執筆・監修者プロフィール（最高峰E-E-A-T対策） -->
      <div class="mt-8 p-5 bg-gradient-to-r from-emerald-50/90 via-teal-50/70 to-emerald-50/90 border border-emerald-200 rounded-2xl space-y-3.5 shadow-sm">
        <div class="flex items-start sm:items-center gap-3.5 flex-col sm:flex-row">
          <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-16 h-16 rounded-full border-2 border-emerald-500 shadow-md object-cover shrink-0">
          <div class="space-y-1 w-full">
            <div class="flex items-center justify-between flex-wrap gap-2">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-300">記事執筆・監修</span>
                <span class="font-black text-slate-900 text-base">知恵の白キツネ研究員「イケロ」</span>
              </div>
              <a href="https://x.com/ikero_lab" target="_blank" rel="noopener noreferrer" class="text-[11px] px-3 py-1 bg-slate-900 hover:bg-slate-800 text-white font-bold rounded-full transition flex items-center gap-1 shadow-sm">
                <svg class="w-3 h-3 fill-current" viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                @ikero_lab をフォロー
              </a>
            </div>
            <p class="text-xs font-bold text-emerald-900">化粧品業界長年勤務 × 薬機・景表法務＆成分最上位プロフェッショナル</p>
          </div>
        </div>

        <div class="bg-white/90 rounded-xl p-3.5 border border-emerald-100 space-y-2.5 text-xs">
          <div class="font-bold text-slate-800 flex items-center gap-1.5 text-xs">
            <span>🎓</span> 監修者保有資格＆専門領域
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px] text-slate-700">
            <div class="flex items-center gap-1.5 bg-emerald-50/50 px-2.5 py-1.5 rounded-lg border border-emerald-100">
              <span class="text-emerald-600 font-bold">✔</span>
              <span><strong>日本化粧品検定最上位</strong> コスメコンシェルジュインストラクター</span>
            </div>
            <div class="flex items-center gap-1.5 bg-emerald-50/50 px-2.5 py-1.5 rounded-lg border border-emerald-100">
              <span class="text-emerald-600 font-bold">✔</span>
              <span><strong>化粧品成分検定スペシャリスト</strong>（1級・全成分解析）</span>
            </div>
            <div class="flex items-center gap-1.5 bg-emerald-50/50 px-2.5 py-1.5 rounded-lg border border-emerald-100">
              <span class="text-emerald-600 font-bold">✔</span>
              <span><strong>コスメ薬機法管理者</strong>（医薬部外品・効能表現監修）</span>
            </div>
            <div class="flex items-center gap-1.5 bg-emerald-50/50 px-2.5 py-1.5 rounded-lg border border-emerald-100">
              <span class="text-emerald-600 font-bold">✔</span>
              <span><strong>消費者庁 景品表示法務検定資格者</strong>（適正広告評価）</span>
            </div>
          </div>
          <p class="text-[11px] text-slate-600 leading-relaxed pt-1.5 border-t border-emerald-100">
            化粧品業界で長年培った開発・処方の知見と、薬機法・景品表示法の徹底した法務コンプライアンスに基づき、ブランドの誇大広告やSNSのバズに惑わされない「全成分表示と科学的根拠（エビデンス）」に特化した忖度なしの比較情報をお届けしています。
          </p>
        </div>
      </div>
"""

AMAZON_TAG = "ikerocosme-22"
RAKUTEN_AF_ID = "597f29ed.f305c9f6.597f29ee.8555f86c"

# A8.net / 物販成約型アフィリエイト商品カードテンプレート（実稼働リンク＋Amazon＆楽天アソシエイトID搭載）
def get_affiliate_card(product_name, category, price, key_ingredients, merit, search_keyword=None, official_url="https://www.jcia.org/", official_name="メーカー公式製品ページ", badge_text="イケロ太鼓判・成分解析ピックアップ"):
    query = urllib.parse.quote(search_keyword or product_name)
    amazon_url = f"https://www.amazon.co.jp/s?k={query}&tag={AMAZON_TAG}"
    rakuten_search_url = f"https://search.rakuten.co.jp/search/mall/{query}/"
    rakuten_pc = urllib.parse.quote(rakuten_search_url, safe="")
    rakuten_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={rakuten_pc}&link_type=text"

    trial_query = urllib.parse.quote("オルビス ファンケル キュレル トライアルセット 医薬部外品")
    trial_amazon_url = f"https://www.amazon.co.jp/s?k={trial_query}&tag={AMAZON_TAG}"
    trial_rakuten_search = f"https://search.rakuten.co.jp/search/mall/{urllib.parse.quote('医薬部外品 スキンケア トライアルセット 公式')}/"
    trial_rakuten_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={urllib.parse.quote(trial_rakuten_search, safe='')}&link_type=text"

    return f"""
    <div class="my-6 p-5 bg-gradient-to-r from-emerald-50/70 to-teal-50/70 rounded-2xl border border-emerald-200/80 shadow-sm">
      <div class="flex items-center justify-between mb-2">
        <span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-600 text-white">{badge_text}</span>
        <span class="text-xs font-medium text-emerald-800 font-mono">参考価格: {price}</span>
      </div>
      <h4 class="text-base font-bold text-slate-800 mb-1">{product_name}</h4>
      <div class="flex flex-wrap gap-1.5 mb-3">
        {' '.join([f'<span class="text-[11px] px-2 py-0.5 bg-white text-emerald-700 border border-emerald-200 rounded-md font-medium">#{tag}</span>' for tag in key_ingredients])}
      </div>
      <p class="text-xs text-slate-600 leading-relaxed mb-4">{merit}</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        <a href="{amazon_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-2.5 px-4 bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>Amazonで成分詳細・価格を見る</span>
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
        </a>
        <a href="{rakuten_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-2.5 px-4 bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>楽天市場で最安値ショップを比較</span>
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
        </a>
      </div>
      <div class="mt-2.5 text-right">
        <a href="{official_url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-[11px] text-emerald-700 hover:text-emerald-900 hover:underline font-medium">
          <span>🏛️ {official_name}で全成分表示を確認する</span>
          <span>↗</span>
        </a>
      </div>
    </div>
    """

def get_cosmetic_info_url(ingredient_name):
    """Cosmetic-Info.jp の市販化粧品・全成分リスト検索URLを生成"""
    q = urllib.parse.quote((ingredient_name or "").strip())
    return (
        f"https://www.cosmetic-info.jp/prod/result.php?"
        f"type%5B0%5D=cosme&cmbRowData%5B0%5D%5Bname%5D={q}&cmbLop=and&_f=saledate&_d=desc&_r=20&_p=1"
    )

def get_dosage_products_card(ingredient_name, products):
    """着目成分が配合された実在市販化粧品を「剤型別」に2〜3品紹介するカード（整合性最優先・無理な物販なし）"""
    ci_url = get_cosmetic_info_url(ingredient_name)
    items_html = []
    for prod in (products or [])[:3]:
        dosage = (prod.get("dosage_form") or "スキンケア").strip()
        name = (prod.get("product_name") or "").strip()
        brand = (prod.get("brand") or "").strip()
        note = (prod.get("note") or "").strip()
        kw = (prod.get("search_keyword") or f"{brand} {name}".strip()).strip()
        show_aff = prod.get("show_affiliate", True)
        if not name:
            continue

        links_html = ""
        if show_aff and kw:
            q = urllib.parse.quote(kw)
            amz = f"https://www.amazon.co.jp/s?k={q}&tag={AMAZON_TAG}"
            rak_raw = f"https://search.rakuten.co.jp/search/mall/{q}/"
            rak = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={urllib.parse.quote(rak_raw, safe='')}&link_type=text"
            links_html = f"""
            <div class="flex flex-wrap gap-2 mt-2.5">
              <a href="{amz}" target="_blank" rel="noopener noreferrer sponsored" class="px-3 py-1.5 bg-amber-500 hover:bg-amber-400 text-white rounded-lg text-[11px] font-bold transition inline-flex items-center gap-1">
                <span>Amazonで探す</span><span>↗</span>
              </a>
              <a href="{rak}" target="_blank" rel="noopener noreferrer sponsored" class="px-3 py-1.5 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-[11px] font-bold transition inline-flex items-center gap-1">
                <span>楽天市場で探す</span><span>↗</span>
              </a>
            </div>"""

        items_html.append(f"""
        <div class="p-3.5 bg-white rounded-xl border border-emerald-100/90 shadow-2xs space-y-1">
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <span class="px-2 py-0.5 rounded-md bg-emerald-100 text-emerald-800 text-[11px] font-bold">剤型：{dosage}</span>
            {f'<span class="text-[11px] text-slate-500 font-medium">{brand}</span>' if brand else ''}
          </div>
          <div class="text-sm font-bold text-slate-900 leading-snug">{name}</div>
          {f'<p class="text-xs text-slate-600 leading-relaxed">{note}</p>' if note else ''}
          {links_html}
        </div>""")

    if not items_html:
        return get_ingredient_lookup_card(ingredient_name)

    return f"""
    <div class="my-6 p-5 bg-gradient-to-br from-emerald-50/80 via-white to-teal-50/50 rounded-2xl border border-emerald-200/80 shadow-sm space-y-3.5">
      <div class="flex items-center justify-between flex-wrap gap-2">
        <span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-700 text-white">🧴 「{ingredient_name}」配合の市販化粧品ピックアップ（剤型別）</span>
        <span class="text-[11px] text-emerald-800 font-medium">全成分表示ベースで紹介</span>
      </div>
      <p class="text-xs text-slate-600 leading-relaxed">
        同じ「<strong>{ingredient_name}</strong>」でも、化粧水・美容液・クリーム・シャンプーなど剤型によって使い心地や役割が変わります。実際に配合が確認できる市販品の例を剤型別にピックアップしました（※処方リニューアル等で全成分が変わる場合があるため、購入前にパッケージ裏面の表示をご確認ください）。
      </p>
      <div class="space-y-2.5">
        {''.join(items_html)}
      </div>
      <div class="pt-2 border-t border-emerald-100 flex items-center justify-between flex-wrap gap-2 text-[11px]">
        <span class="text-slate-500">他の剤型・最新発売の配合品も調べたい方へ</span>
        <a href="{ci_url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-emerald-700 hover:text-emerald-900 font-bold hover:underline">
          <span>🔍 Cosmetic-Info.jpで「{ingredient_name}」配合の市販化粧品一覧を見る</span>
          <span>↗</span>
        </a>
      </div>
    </div>
    """

def get_ingredient_lookup_card(ingredient_name):
    """記事テーマと整合する確かな商品情報が未登録の場合のクリーンな成分データベース案内（無関係な物販は一切出さない）"""
    ing = (ingredient_name or "注目成分").strip()
    ci_url = get_cosmetic_info_url(ing)
    return f"""
    <div class="my-6 p-5 bg-gradient-to-r from-slate-50 via-emerald-50/40 to-teal-50/40 rounded-2xl border border-emerald-200/70 shadow-sm space-y-2.5">
      <div class="flex items-center justify-between flex-wrap gap-2">
        <span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-800 text-emerald-200">🔍 全成分表示から配合コスメを探す</span>
        <span class="text-[11px] text-slate-500">化粧品技術者向けデータベース連携</span>
      </div>
      <h4 class="text-sm md:text-base font-bold text-slate-900">
        「{ing}」が実際に配合されている市販化粧品を調べる方法
      </h4>
      <p class="text-xs text-slate-600 leading-relaxed">
        特定の商品に偏らず客観的に探したいときは、化粧品表示名称データベース（Cosmetic-Info.jp）の「市販化粧品」検索から、化粧水・クリーム・美容液・シャンプーなど剤型ごとの配合製品を一覧でチェックできます。
      </p>
      <div class="pt-1">
        <a href="{ci_url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold shadow-2xs transition">
          <span>Cosmetic-Info.jpで「{ing}」配合の市販化粧品を見る</span>
          <span>↗</span>
        </a>
      </div>
    </div>
    """

def get_book_card(book_title, subtitle, price, tags, description, search_keyword=None, official_url="https://cosme-ken.org/textbook/", official_name="日本化粧品検定協会 公式教材ページ", badge_text="📚 イケロのおすすめ関連書籍"):
    """番外編・資格・コラム記事向けの書籍紹介カード（コスメ物販・トライアル枠を省いたクリーン設計）"""
    query = urllib.parse.quote(search_keyword or book_title)
    amazon_url = f"https://www.amazon.co.jp/s?k={query}&tag={AMAZON_TAG}"
    rakuten_search_url = f"https://search.rakuten.co.jp/search/mall/{query}/"
    rakuten_pc = urllib.parse.quote(rakuten_search_url, safe="")
    rakuten_url = f"https://hb.afl.rakuten.co.jp/hgc/{RAKUTEN_AF_ID}/?pc={rakuten_pc}&link_type=text"

    return f"""
    <div class="my-6 p-5 bg-gradient-to-br from-amber-50/80 via-orange-50/40 to-stone-50 rounded-2xl border border-amber-200/90 shadow-sm">
      <div class="flex items-center justify-between flex-wrap gap-2 mb-2">
        <span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-800 text-amber-200">{badge_text}</span>
        <span class="text-xs font-medium text-amber-900 font-mono">{price}</span>
      </div>
      <h4 class="text-base font-bold text-slate-900 mb-0.5">{book_title}</h4>
      <p class="text-[11px] font-semibold text-amber-800 mb-2.5">{subtitle}</p>
      <div class="flex flex-wrap gap-1.5 mb-3">
        {' '.join([f'<span class="text-[11px] px-2 py-0.5 bg-white text-amber-900 border border-amber-200 rounded-md font-medium">#{tag}</span>' for tag in tags])}
      </div>
      <p class="text-xs text-slate-600 leading-relaxed mb-4">{description}</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        <a href="{amazon_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-2.5 px-4 bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>Amazonで書籍の詳細を見る</span>
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
        </a>
        <a href="{rakuten_url}" target="_blank" rel="noopener noreferrer sponsored" class="py-2.5 px-4 bg-gradient-to-r from-rose-700 to-red-700 hover:from-rose-600 hover:to-red-600 text-white text-center rounded-xl font-bold text-xs shadow-sm transition-all flex items-center justify-center gap-1.5">
          <span>楽天市場で公式テキストを探す</span>
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
        </a>
      </div>
      <div class="mt-2.5 text-right">
        <a href="{official_url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-[11px] text-amber-900 hover:text-slate-900 hover:underline font-medium">
          <span>📖 {official_name}を確認する</span>
          <span>↗</span>
        </a>
      </div>
    </div>
    """

STORE2_CATEGORIES = [
    {
        "slug": "barrier",
        "label": "保湿・バリア",
        "title": "保湿・バリア機能ケアの成分解説一覧",
        "desc": "ヒト型セラミド・NMF・ヘパリン類似物質・発酵エキスなど、乾燥やインナードライから角層を守る保湿成分を科学的根拠で解説します。",
        "match": ["高保湿", "バリア", "水分保持", "発酵美容"],
    },
    {
        "slug": "whitening",
        "label": "美白・透明感",
        "title": "美白・透明感ケアの有効成分解説一覧",
        "desc": "トラネキサム酸・アルブチン・4MSK・ビタミンC誘導体・グルタチオンなど、メラニン生成やくすみ対策の仕組みを分かりやすく整理しています。",
        "match": ["美白", "透明感"],
    },
    {
        "slug": "aging",
        "label": "エイジングケア",
        "title": "エイジングケア・ハリ弾力成分の解説一覧",
        "desc": "レチノール・ナイアシンアミド・バクチオール・ペプチド・抗酸化成分など、年齢肌に向けた処方設計と安全な使い分けを解説します。",
        "match": ["エイジング", "再生医療"],
    },
    {
        "slug": "pores",
        "label": "毛穴・角質",
        "title": "毛穴・角質ケア成分の解説一覧",
        "desc": "AHA・BHA・PHA・アゼライン酸・グリシルグリシンなど、皮脂バランスや毛穴の黒ずみ・角質肥厚にアプローチする成分を徹底解説。",
        "match": ["毛穴", "角質", "ピーリング"],
    },
    {
        "slug": "soothing",
        "label": "肌荒れ・鎮静",
        "title": "肌荒れ予防・敏感肌向け成分の解説一覧",
        "desc": "CICA・グリチルリチン酸・アラントイン・パンテノール・ビサボロールなど、ゆらぎやすい肌を穏やかに整える成分の処方意図を紐解きます。",
        "match": ["肌荒れ", "鎮静", "成分検証", "スキンケア成分"],
    },
    {
        "slug": "column",
        "label": "検定・成分表コラム",
        "title": "日本化粧品検定・全成分表示の読み方コラム一覧",
        "desc": "コスメコンシェルジュインストラクターによる受験体験記や、1%以下ルールなど全成分表示の裏側を読み解く番外編コラム集です。",
        "match": ["検定", "成分表示", "コラム"],
    },
]


def get_article_category_info(article_meta):
    if article_meta.get("article_type") == "spinoff":
        return STORE2_CATEGORIES[-1]
    cat_str = str(article_meta.get("category") or "")
    for c in STORE2_CATEGORIES:
        if any(k in cat_str for k in c["match"]):
            return c
    return STORE2_CATEGORIES[0]


def get_header(current_page="home", current_cat=None):
    cat_links = [
        f'<a href="/" class="shrink-0 px-3 py-1 rounded-full text-[11px] font-bold transition {"bg-emerald-600 text-white" if current_page == "home" and not current_cat else "bg-slate-100 text-slate-600 hover:bg-emerald-50 hover:text-emerald-700"}">すべて</a>'
    ]
    for c in STORE2_CATEGORIES:
        is_active = (current_cat == c["slug"])
        cls = "bg-emerald-600 text-white" if is_active else "bg-slate-100 text-slate-600 hover:bg-emerald-50 hover:text-emerald-700"
        cat_links.append(f'<a href="/category/{c["slug"]}" class="shrink-0 px-3 py-1 rounded-full text-[11px] font-bold transition {cls}">{c["label"]}</a>')
    cat_bar = "\n        ".join(cat_links)
    return f"""
  <header class="sticky top-0 z-50 bg-white/95 backdrop-blur-md border-b border-rose-100 shadow-sm">
    <div class="max-w-4xl mx-auto px-4 h-16 flex items-center justify-between">
      <a href="/" class="flex items-center gap-2.5 group">
        <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-10 h-10 rounded-full border-2 border-emerald-400 shadow-sm object-cover group-hover:scale-105 transition-transform">
        <div>
          <span class="text-xs font-bold text-emerald-600 tracking-wider block">知恵のコスメ解析</span>
          <span class="text-base font-black text-slate-800 tracking-tight">イケロのコスメ成分ラボ</span>
        </div>
      </a>
      <nav class="flex items-center gap-3 md:gap-4 text-xs font-semibold text-slate-600">
        <a href="/" class="hover:text-emerald-600 transition {'text-emerald-600' if current_page == 'home' else ''}">新着記事</a>
        <a href="/about" class="hover:text-emerald-600 transition {'text-emerald-600' if current_page == 'about' else ''}">イケロとは？</a>
        <a href="/contact" class="hover:text-emerald-600 transition {'text-emerald-600' if current_page == 'contact' else ''}">お問い合わせ</a>
        <a href="/privacy" class="hover:text-emerald-600 transition {'text-emerald-600' if current_page == 'privacy' else ''}">プライバシー</a>
      </nav>
    </div>
    <div class="border-t border-slate-100 bg-white/90">
      <div class="max-w-4xl mx-auto px-4 py-2 flex items-center gap-2 overflow-x-auto no-scrollbar">
        {cat_bar}
      </div>
    </div>
  </header>
"""

def get_footer():
    return f"""
  <footer class="bg-slate-900 text-slate-400 py-12 mt-16 border-t border-slate-800">
    <div class="max-w-4xl mx-auto px-4 text-center space-y-4">
      <div class="flex items-center justify-center gap-2">
        <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-8 h-8 rounded-full border border-emerald-400 object-cover">
        <span class="font-bold text-white text-sm">イケロのコスメ成分ラボ・プチプラ速報</span>
      </div>
      <p class="text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
        当サイトは、知恵と科学の案内人「イケロ」が客観的な化粧品成分・医薬部外品データに基づいて比較情報を提供する専門メディアです。
      </p>
      <div class="text-[11px] text-slate-600 space-x-3 pt-2">
        <a href="/" class="hover:text-slate-300">トップ</a>
        <span>•</span>
        <a href="/about" class="hover:text-slate-300">サイトについて</a>
        <span>•</span>
        <a href="/contact" class="hover:text-slate-300">お問い合わせ</a>
        <span>•</span>
        <a href="/privacy" class="hover:text-slate-300">プライバシーポリシー・免責事項</a>
      </div>
      <div class="text-[11px] text-slate-600 font-mono">
        © 2026 Ikero Cosme Lab. All Rights Reserved.
      </div>
    </div>
  </footer>
"""

def _format_inline_md(text):
    text = re.sub(
        r'\[([^\]]+)\]\(([^)]+)\)',
        lambda m: (
            f'<a href="{m.group(2)}" class="text-emerald-700 hover:text-emerald-900 underline font-semibold">{m.group(1)}</a>'
            if m.group(2).startswith("/")
            else f'<a href="{m.group(2)}" target="_blank" rel="noopener noreferrer" class="text-emerald-700 hover:text-emerald-900 underline font-semibold">{m.group(1)} ↗</a>'
        ),
        text,
    )
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong class="text-slate-900 font-bold">\1</strong>', text)
    text = re.sub(r'`(.+?)`', r'<code class="px-1.5 py-0.5 bg-slate-100 rounded text-emerald-700 font-mono text-xs">\1</code>', text)
    return text

def markdown_to_html(md_text):
    lines = md_text.strip().split("\n")
    html_parts = []
    in_table = False
    table_rows = []

    for line in lines:
        if line.startswith("# "):
            continue  # タイトルは別で出力
        elif line.startswith("## "):
            heading = line[3:].strip()
            html_parts.append(f'<h2 class="text-lg md:text-xl font-bold text-slate-800 mt-8 mb-3 pb-2 border-b-2 border-emerald-400 flex items-center gap-2"><span class="text-emerald-500">🧪</span>{heading}</h2>')
        elif line.startswith("### "):
            heading = line[4:].strip()
            html_parts.append(f'<h3 class="text-base font-bold text-slate-800 mt-6 mb-2 flex items-center gap-1.5"><span class="w-2 h-2 rounded-full bg-emerald-500 inline-block"></span>{heading}</h3>')
        elif line.startswith("- "):
            item = _format_inline_md(line[2:].strip())
            html_parts.append(f'<li class="text-xs md:text-sm text-slate-600 leading-relaxed mb-1.5 ml-4 list-disc">{item}</li>')
        elif line.startswith("1. ") or line.startswith("2. ") or line.startswith("3. ") or line.startswith("4. "):
            item = _format_inline_md(line[3:].strip())
            html_parts.append(f'<li class="text-xs md:text-sm text-slate-600 leading-relaxed mb-1.5 ml-4 list-decimal">{item}</li>')
        elif line.startswith("|"):
            in_table = True
            table_rows.append(line)
        else:
            if in_table:
                # テーブルを終了して描画
                html_parts.append(render_table(table_rows))
                in_table = False
                table_rows = []

            if line.strip() == "---":
                html_parts.append('<hr class="my-6 border-rose-100">')
            elif re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', line.strip()):
                m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', line.strip())
                alt_text, img_src = m.group(1).strip(), m.group(2).strip()
                caption_html = (
                    f'<figcaption class="mt-2.5 text-[11px] text-slate-500 text-center font-medium">{alt_text}</figcaption>'
                    if alt_text else ""
                )
                html_parts.append(
                    f'<figure class="my-6 p-3 bg-slate-50/80 rounded-2xl border border-slate-200/80 shadow-xs text-center">'
                    f'<img src="{img_src}" alt="{alt_text}" loading="lazy" class="w-full max-w-md mx-auto rounded-xl border border-slate-200 shadow-sm">'
                    f'{caption_html}</figure>'
                )
            elif line.strip():
                p = _format_inline_md(line.strip())
                html_parts.append(f'<p class="text-xs md:text-sm text-slate-600 leading-relaxed mb-4">{p}</p>')

    if in_table:
        html_parts.append(render_table(table_rows))

    return "\n".join(html_parts)

def render_table(rows):
    if len(rows) < 2:
        return ""
    header_cols = [c.strip() for c in rows[0].split("|")[1:-1]]
    data_rows = rows[2:]

    th_html = "".join([f'<th class="py-2.5 px-3 text-left font-bold text-slate-700 border-b border-emerald-200">{col}</th>' for col in header_cols])
    tr_html = []
    for r in data_rows:
        cols = [c.strip() for c in r.split("|")[1:-1]]
        td_items = []
        for col in cols:
            formatted_col = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', col)
            td_items.append(f'<td class="py-2.5 px-3 text-slate-600 border-b border-slate-100 text-xs md:text-sm">{formatted_col}</td>')
        tds = "".join(td_items)
        tr_html.append(f'<tr class="hover:bg-emerald-50/40 transition">{tds}</tr>')

    return f"""
    <div class="my-6 overflow-x-auto rounded-xl border border-emerald-100 shadow-sm">
      <table class="w-full text-left text-xs md:text-sm bg-white">
        <thead class="bg-emerald-50/70 text-slate-700">{th_html}</thead>
        <tbody class="divide-y divide-slate-100">{''.join(tr_html)}</tbody>
      </table>
    </div>
    """

def build_article_page(article_meta):
    slug = article_meta["slug"]
    md_path = os.path.join(ARTICLES_DIR, f"{slug}.md")
    if not os.path.exists(md_path):
        return

    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    body_html = markdown_to_html(md_text)
    if "<h2 " in body_html:
        body_html = body_html.replace("<h2 ", f"{NINJA_AD_INLINE_UNIT}\n<h2 ", 1)

    # 記事ごとのアフィリエイト／関連書籍／剤型別市販品カードの選定（記事との整合性100%優先・無関係な物販を禁止）
    affiliate_mode = article_meta.get("affiliate_mode")
    is_spinoff = article_meta.get("article_type") == "spinoff"
    ingredient_display_name = (
        article_meta.get("ingredient_display_name")
        or (article_meta.get("tags") or [""])[0]
        or article_meta.get("category", "美容成分")
    )
    matched_products = article_meta.get("matched_products") or []
    affiliate_card = ""
    if affiliate_mode == "none":
        affiliate_card = ""
    elif affiliate_mode == "book" or article_meta.get("book_card") or "kentei" in slug or "cosme-ken" in slug:
        bc = article_meta.get("book_card") or {}
        affiliate_card = get_book_card(
            book_title=bc.get("title", "日本化粧品検定 1級・2級対策テキスト コスメの教科書（第3版）"),
            subtitle=bc.get("subtitle", "文部科学省後援・日本化粧品検定協会 公式テキスト（2024年11月 8年ぶり全面リニューアル版）"),
            price=bc.get("price", "各 ¥1,980〜¥2,200前後 (税込)"),
            tags=bc.get("tags", ["日本化粧品検定", "第3版テキスト", "1級・2級対策", "コスメの教科書"]),
            description=bc.get(
                "description",
                "2025年11月（第25回試験）より完全準拠となった最新の第3版公式テキスト。化粧品科学・皮膚構造・有効成分・薬機法まで図解入りで体系的に学べるため、これから検定を受ける方の学習はもちろん、日々のスキンケア選びのバイブルとしてもおすすめです。"
            ),
            search_keyword=bc.get("search_keyword", "日本化粧品検定 1級対策テキスト 第3版 コスメの教科書"),
            official_url=bc.get("official_url", "https://cosme-ken.org/textbook/"),
            official_name=bc.get("official_name", "日本化粧品検定協会 公式教材ページ"),
            badge_text=bc.get("badge_text", "📚 公式テキスト・関連書籍ピックアップ")
        )
    elif matched_products:
        affiliate_card = get_dosage_products_card(ingredient_display_name, matched_products)
    elif "retinol" in slug:
        affiliate_card = get_affiliate_card(
            product_name="なめらか本舗 リンクルアイクリーム N (ピュアレチノール配合)",
            category="アイケア・美容液",
            price="¥1,045 (税込)",
            key_ingredients=["ピュアレチノール", "豆乳発酵液", "ビタミンE誘導体"],
            merit="1,000円前後のプチプラとは思えないピュアレチノールのカプセル化技術を採用。目元やほうれい線のピンポイントケアに最適です。",
            search_keyword="なめらか本舗 リンクルアイクリーム N",
            official_url="https://nameraka.jp/",
            official_name="常盤薬品工業「なめらか本舗」公式サイト"
        )
    elif "niacinamide" in slug:
        affiliate_card = get_affiliate_card(
            product_name="肌ラボ 極潤薬用エイジングケア 化粧水 (医薬部外品)",
            category="薬用美白・シワ改善化粧水",
            price="¥1,100 (税込)",
            key_ingredients=["ナイアシンアミド", "3種のヒアルロン酸", "アセチルヒアルロン酸"],
            merit="厚生労働省承認の有効成分ナイアシンアミドを贅沢配合。顔だけでなく首・デコルテまでたっぷり使えるコスパ最強の美白・シワ改善化粧水。",
            search_keyword="肌ラボ 極潤 薬用エイジングケア 化粧水",
            official_url="https://jp.rohto.com/hadalabo/",
            official_name="ロート製薬「肌ラボ」公式ブランドサイト"
        )
    elif "ceramide" in slug:
        affiliate_card = get_affiliate_card(
            product_name="セザンヌ スキンコンディショナー高保湿 (500ml)",
            category="高保湿セラミド化粧水",
            price="¥715 (税込)",
            key_ingredients=["ヒト型セラミドNP", "ヒト型セラミドAP", "ヒト型セラミドEOP"],
            merit="なんと700円台で『3種類のヒト型セラミド』を網羅。インナードライに悩む全ての乾燥肌におすすめの神コスパ品。",
            search_keyword="セザンヌ スキンコンディショナー 高保湿",
            official_url="https://www.cezanne.co.jp/",
            official_name="セザンヌ化粧品 公式商品情報"
        )
    elif "tranexamic" in slug:
        affiliate_card = get_affiliate_card(
            product_name="肌ラボ 白潤プレミアム 薬用浸透美白化粧水 (医薬部外品)",
            category="薬用美白・抗炎症化粧水",
            price="¥990 (税込)",
            key_ingredients=["ホワイトトラネキサム酸", "グリチルリチン酸2K", "ビタミンC・E"],
            merit="美白有効成分トラネキサム酸と肌荒れ防止成分グリチルリチン酸2KのW有効成分を配合。デパコス級の処方骨格が1,000円以下で手に入る名品。",
            search_keyword="肌ラボ 白潤プレミアム 薬用浸透美白化粧水",
            official_url="https://jp.rohto.com/hadalabo/",
            official_name="ロート製薬「肌ラボ 白潤プレミアム」公式"
        )
    elif "glutathione" in slug:
        affiliate_card = get_affiliate_card(
            product_name="ナンバーズイン(numbuzin) 5番 白玉グルタチオンC美容液",
            category="高濃度グルタチオン・ビタミンC美容液",
            price="¥2,400 (税込)",
            key_ingredients=["リポソームグルタチオン", "ナイアシンアミド5%", "ビタミンC誘導体"],
            merit="抗酸化ネットワークを形成するグルタチオン×ビタミンC×ナイアシンアミドの黄金比率。くすみや色ムラに多角的にアプローチ。",
            search_keyword="ナンバーズイン 5番 白玉グルタチオンC美容液",
            official_url="https://www.cosme.net/",
            official_name="アットコスメ（@cosme）公式製品データベース"
        )
    elif "glycylglycine" in slug:
        affiliate_card = get_affiliate_card(
            product_name="トゥヴェール バランシングGAローション (グリシルグリシン6%配合)",
            category="開き毛穴・キメ整肌プレ化粧水",
            price="¥2,000 (税込)",
            key_ingredients=["グリシルグリシン6%", "アゼライン酸誘導体", "アロエベラ葉エキス"],
            merit="すり鉢毛穴の原因にアプローチするグリシルグリシンを高濃度6%配合。さらに皮脂トラブルを防ぐアゼライン酸誘導体も同時配合した本格派。",
            search_keyword="トゥヴェール バランシングGAローション",
            official_url="https://www.tvert.jp/",
            official_name="トゥヴェール（TOUT VERT）公式オンラインストア"
        )
    elif "azelaic" in slug:
        affiliate_card = get_affiliate_card(
            product_name="コスデバハ(Cos De BAHA) AZアゼライン酸10%美容液 / トゥヴェール ケアナノパック",
            category="皮脂・毛穴ケア美容液",
            price="¥1,890 (税込)",
            key_ingredients=["アゼライン酸", "ナイアシンアミド", "パンテノール"],
            merit="皮脂トラブルやTゾーンのテカリ・毛穴詰まりを穏やかに整えるアゼライン酸配合セラム。ナイアシンアミドやヒアルロン酸との相乗効果でなめらかな肌へ。",
            search_keyword="アゼライン酸 美容液 スキンケア",
            official_url="https://www.tvert.jp/",
            official_name="トゥヴェール 成分解析・公式ページ"
        )
    elif "bakuchiol" in slug:
        affiliate_card = get_affiliate_card(
            product_name="コスアールエックス(COSRX) RXザ・レチノール / バクチオールセラム",
            category="敏感肌向け次世代エイジングケア",
            price="¥2,180 (税込)",
            key_ingredients=["バクチオール", "パンテノール", "トコトリエノール(スーパービタミンE)"],
            merit="A反応（皮剥け・赤み）が起きにくい植物由来バクチオールを採用。朝晩使えて敏感肌のハリ・弾力ケアに最適。",
            search_keyword="バクチオール 美容液 レチノール",
            official_url="https://www.cosme.net/",
            official_name="アットコスメ（@cosme）公式製品データベース"
        )
    elif "panthenol" in slug:
        affiliate_card = get_affiliate_card(
            product_name="ラ ロッシュ ポゼ シカプラスト リペアクリーム B5+ (パンテノール配合)",
            category="肌荒れ・バリア機能サポートクリーム",
            price="¥2,970 (税込)",
            key_ingredients=["パンテノール(プロビタミンB5)", "マデカッソシド(CICA)", "シアバター"],
            merit="乾燥や摩擦でゆらいだ角質バリアを素早くサポートするパンテノール高配合バーム。敏感肌の常備レスキュー保湿に最適。",
            search_keyword="ラロッシュポゼ シカプラスト リペアクリーム B5",
            official_url="https://www.laroche-posay.jp/",
            official_name="ラ ロッシュ ポゼ 公式ブランドサイト"
        )
    elif "idebenone" in slug or "ubiquinone" in slug:
        affiliate_card = get_affiliate_card(
            product_name="【イデベノン代替・高濃度抗酸化】DHC 薬用Qフェースクリーム / イデベノン配合アンプル",
            category="高濃度ユビキノン(CoQ10)・イデベノン誘導体 濃厚クリーム/美容液",
            price="¥1,900〜¥4,000台 (高濃度本格処方)",
            key_ingredients=["コエンザイムQ10(ユビキノン0.3%配合)", "ヒドロキシデシルユビキノン(イデベノン)", "水溶性プラセンタ", "甘草誘導体"],
            merit="💡【イケロの成分回避策】：純粋なイデベノン高配合品は国内ドラッグストアでは入手が難しいため、イデベノンの母体成分であり日本国内で高濃度認可（0.3%）されている「コエンザイムQ10」の医薬部外品を国内準拠アイテムとして推奨！本格的なイデベノン原液・アンプル（韓国コスメ等）と並べて、Amazon・楽天で比較検討できます。",
            search_keyword="イデベノン 美容液 DHC 薬用Q",
            official_url="https://www.dhc.co.jp/",
            official_name="DHC公式 薬用Qシリーズ成分詳細ページ",
            badge_text="純粋イデベノン希少時の【代替・準拠アイテム】案内"
        )
    elif "copper-peptide" in slug:
        affiliate_card = get_affiliate_card(
            product_name="The Ordinary(ジオーディナリー) マルチペプチド + 銅ペプチド 1% 美容液",
            category="高濃度ブルー銅ペプチド(GHK-Cu)美容液",
            price="¥4,500前後 (税込)",
            key_ingredients=["銅トリペプチド-1(GHK-Cu 1%)", "マトリキシル3000", "アルジルリン"],
            merit="青色の本格銅ペプチドを高濃度1%配合。コラーゲン産生と肌の修復シグナルをサポートする次世代エイジングケアの決定版。",
            search_keyword="The Ordinary 銅ペプチド 美容液",
            official_url="https://theordinary.com/",
            official_name="The Ordinary 公式ブランドページ"
        )
    elif "astaxanthin" in slug or "fullerene" in slug:
        affiliate_card = get_affiliate_card(
            product_name="KISO(キソ) フラーレン10%原液美容液 / アスタキサンチン配合美容液",
            category="高濃度抗酸化原液・フラーレン美容液",
            price="¥1,980 (税込)",
            key_ingredients=["水溶性フラーレン(RSマーク10%)", "アスタキサンチン", "ヒアルロン酸"],
            merit="ビタミンCの250倍の抗酸化持続力を持つフラーレンを高濃度配合。紫外線による皮脂酸化と毛穴の黒ずみを長時間ブロック。",
            search_keyword="KISO フラーレン 美容液 原液",
            official_url="https://kiso-official.jp/",
            official_name="KISO（キソ）公式オンラインショップ"
        )
    elif "vitamin-c" in slug or "apps-" in slug or "ascorb" in slug:
        affiliate_card = get_affiliate_card(
            product_name="メラノCC 薬用しみ集中対策プレミアム美容液 (医薬部外品)",
            category="高浸透ビタミンC美容液",
            price="¥1,628 (税込)",
            key_ingredients=["活性型ビタミンC", "3種のビタミンC誘導体", "ビタミンB6"],
            merit="独自の酸化防止容器で新鮮なビタミンCが角質奥まで浸透。毛穴の引き締めと紫外線ダメージケアの王道アイテム。",
            search_keyword="メラノCC 薬用しみ集中対策 プレミアム美容液",
            official_url="https://jp.rohto.com/melanocc/",
            official_name="ロート製薬「メラノCC」公式ブランドサイト"
        )
    else:
        affiliate_card = get_ingredient_lookup_card(ingredient_display_name)

    # 関連記事（自記事以外から最大4件）
    all_articles = []
    if os.path.exists(ARTICLES_JSON):
        try:
            with open(ARTICLES_JSON, "r", encoding="utf-8") as af:
                all_articles = json.load(af)
        except Exception:
            all_articles = []

    related = [a for a in all_articles if a.get("slug") != slug][:4]
    related_html = ""
    for r_art in related:
        related_html += f"""
        <a href="/articles/{r_art['slug']}" class="block p-4 bg-rose-50/40 hover:bg-emerald-50/60 border border-rose-100 hover:border-emerald-300 rounded-2xl transition group">
          <div class="flex items-center justify-between text-[11px] text-slate-400 mb-1">
            <span class="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold">{r_art.get('category', '成分解析')}</span>
            <span>{r_art['date']}</span>
          </div>
          <div class="text-xs md:text-sm font-bold text-slate-900 group-hover:text-emerald-700 leading-snug">{r_art['title']}</div>
        </a>
        """
    next_art = related[0] if related else article_meta

    article_url = f"{SITE_URL}/articles/{slug}"
    encoded_title = urllib.parse.quote(f"{article_meta['title']} #コスメ成分 #プチプラコスメ #イケロ")
    encoded_share_url = urllib.parse.quote(article_url)

    custom_image_rel = (article_meta.get("image") or "").strip()
    og_image_url = f"{SITE_URL}{custom_image_rel}" if custom_image_rel.startswith("/") else (custom_image_rel or f"{SITE_URL}/assets/ikero_banner.jpg")

    hero_image_html = ""
    if custom_image_rel:
        hero_image_html = f"""
      <!-- 記事アイキャッチ（スピンオフ・カスタムサムネ） -->
      <figure class="overflow-hidden rounded-2xl border border-amber-200/80 shadow-sm bg-amber-50/40">
        <img src="{custom_image_rel}" alt="{article_meta['title']}" class="w-full h-auto object-cover">
      </figure>"""

    cat_badge_html = (
        f'<div class="flex items-center gap-2 flex-wrap">'
        f'<span class="px-2.5 py-1 rounded-full bg-slate-800 text-amber-200 font-bold tracking-wide text-[11px]">✦ SIDE STORY・番外編</span>'
        f'<span class="px-2.5 py-1 rounded-full bg-amber-50 text-amber-900 border border-amber-200 font-semibold">{article_meta.get("category", "美容コラム")}</span>'
        f'</div>'
        if is_spinoff else
        f'<span class="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">{article_meta.get("category", "スキンケア")}</span>'
    )

    intro_box_html = (
        f"""      <!-- イケロの番外編ノートBOX -->
      <div class="p-4 bg-gradient-to-r from-amber-50/90 to-orange-50/50 rounded-2xl border border-amber-200 flex items-start gap-3">
        <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-12 h-12 rounded-full border-2 border-amber-400 shrink-0 shadow-sm object-cover">
        <div class="text-xs space-y-1">
          <div class="font-bold text-amber-950 flex items-center gap-1.5 flex-wrap">
            <span>知恵の案内人 イケロの番外編ノート</span>
            <span class="text-[10px] px-1.5 py-0.5 bg-amber-200/80 text-amber-900 rounded font-bold">リアル体験レポ</span>
          </div>
          <p class="text-slate-700 leading-relaxed">
            {article_meta['summary']}
          </p>
        </div>
      </div>"""
        if is_spinoff else
        f"""      <!-- イケロの忖度なしチェックBOX -->
      <div class="p-4 bg-gradient-to-r from-emerald-50 to-teal-50 rounded-2xl border border-emerald-200 flex items-start gap-3">
        <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-12 h-12 rounded-full border-2 border-emerald-400 shrink-0 shadow-sm object-cover">
        <div class="text-xs space-y-1">
          <div class="font-bold text-emerald-900 flex items-center gap-1 flex-wrap">
            <span>知恵の案内人 イケロの忖度なし成分チェック</span>
            <span class="text-[10px] px-1.5 py-0.2 bg-emerald-200 text-emerald-800 rounded">科学的視点</span>
          </div>
          <p class="text-slate-700 leading-relaxed">
            {article_meta['summary']}
          </p>
        </div>
      </div>"""
    )

    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": article_meta['title'],
        "description": article_meta['summary'],
        "image": [og_image_url],
        "datePublished": article_meta['date'],
        "dateModified": article_meta['date'],
        "author": [{"@type": "Person", "name": "イケロ (コスメ成分ラボ)", "url": f"{SITE_URL}/about"}]
    }, ensure_ascii=False)

    page_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{article_meta['title']} | イケロのコスメ成分ラボ</title>
  <meta name="description" content="{article_meta['summary']}">
  <link rel="canonical" href="{article_url}">
  <link rel="alternate" type="application/rss+xml" title="イケロのコスメ成分ラボ RSS" href="/rss.xml">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="イケロのコスメ成分ラボ">
  <meta property="og:title" content="{article_meta['title']}">
  <meta property="og:description" content="{article_meta['summary']}">
  <meta property="og:url" content="{article_url}">
  <meta property="og:image" content="{og_image_url}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@ikero_lab">
  <meta name="twitter:title" content="{article_meta['title']}">
  <meta name="twitter:description" content="{article_meta['summary']}">
  <meta name="twitter:image" content="{og_image_url}">
  <script type="application/ld+json">{json_ld}</script>
  <!-- Google AdSense -->
{GA4_HEAD_TAG}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    (function() {{
      var ua = navigator.userAgent || '';
      var isTwitter = /Twitter/i.test(ua) || /FBAN|FBAV|Instagram/i.test(ua);
      if (isTwitter) {{
        document.addEventListener('DOMContentLoaded', function() {{
          var guide = document.createElement('div');
          guide.id = 'x-inapp-guide';
          guide.className = 'bg-gradient-to-r from-rose-700 via-pink-700 to-rose-800 text-white text-xs px-3 py-2.5 flex items-center justify-between shadow-md sticky top-0 z-50';
          guide.innerHTML = '<div class="flex items-center gap-1.5 font-medium leading-tight"><span>📱</span><span><b>全画面で開く</b>：中央の「⁝」から「Safariで開く」または画面を上にスワイプ</span></div><button onclick="this.parentElement.remove()" class="ml-2 font-bold px-2 py-0.5 bg-white/20 hover:bg-white/30 rounded text-[11px] shrink-0">閉じる ✕</button>';
          document.body.insertBefore(guide, document.body.firstChild);
        }});
      }}
    }})();
  </script>
</head>
<body class="bg-[#fafafa] text-slate-800 antialiased font-sans pb-16 md:pb-0">
  {get_header("article", current_cat=get_article_category_info(article_meta)["slug"])}

  <main class="max-w-3xl mx-auto px-4 py-6 md:py-8">
    <!-- パンくずリスト -->
    <nav aria-label="Breadcrumb" class="mb-4 flex items-center gap-1.5 text-[11px] text-slate-500 flex-wrap">
      <a href="/" class="hover:text-emerald-700 transition">ホーム</a>
      <span class="text-slate-300">›</span>
      <a href="/category/{get_article_category_info(article_meta)['slug']}" class="hover:text-emerald-700 font-semibold transition">{get_article_category_info(article_meta)['label']}</a>
      <span class="text-slate-300">›</span>
      <span class="text-slate-700 truncate max-w-[240px] sm:max-w-sm">{article_meta['title']}</span>
    </nav>
    <article class="bg-white rounded-3xl p-6 md:p-10 border {'border-amber-200/80' if is_spinoff else 'border-rose-100'} shadow-sm space-y-6">
      
      <!-- カテゴリ & 日付 -->
      <div class="flex items-center justify-between text-xs text-slate-400 pb-2 border-b border-slate-100 gap-2 flex-wrap">
        {cat_badge_html}
        <time datetime="{article_meta['date']}">{article_meta['date']}</time>
      </div>

      <!-- タイトル -->
      <h1 class="text-xl md:text-2xl font-black text-slate-900 leading-snug">
        {article_meta['title']}
      </h1>
{hero_image_html}

{intro_box_html}

      <!-- 本文 -->
      <div class="prose max-w-none text-slate-700">
        {body_html}
      </div>

      <!-- 👑 特設ハブ導線：成分スペシャリスト厳選・神プチプラ特集 -->
      <div class="my-6 p-4 md:p-5 bg-gradient-to-r from-emerald-600 via-teal-600 to-cyan-700 text-white rounded-2xl shadow-md flex flex-col sm:flex-row items-center justify-between gap-4">
        <div class="space-y-1 text-center sm:text-left">
          <div class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-white/20 text-emerald-100 text-[11px] font-black">
            <span>🔬 イケロのガチ厳選</span>
          </div>
          <h3 class="text-sm md:text-base font-black leading-snug">
            デパコスに1万円払う前に！1,000円台の神プチプラ成分比較ランキング
          </h3>
          <p class="text-[11px] text-emerald-100">
            レチノール・ナイアシンアミド・ヒト型セラミド配合の科学的根拠ある名品だけをピックアップ
          </p>
        </div>
        <a href="/articles/retinol-puchipura-hikaku" class="shrink-0 px-4 py-2.5 bg-white hover:bg-emerald-50 text-emerald-700 font-black text-xs rounded-xl shadow transition transform hover:scale-105 flex items-center gap-1.5">
          <span>殿堂入り比較を見る →</span>
        </a>
      </div>

      {NINJA_AD_SCRIPT}

      <!-- 物販アフィリエイトカード（高成約導線） -->
      {affiliate_card}

      <!-- 一次情報・公的/業界データベース引用元＆薬機法免責（E-E-A-T対策） -->
      <div class="p-4 bg-slate-50 border border-slate-200 rounded-2xl text-xs space-y-1.5">
        <div class="font-bold text-slate-800">🔬 一次情報・化粧品成分リファレンスおよび免責事項</div>
        <p class="text-slate-500 leading-relaxed">当ラボの記事は、薬機法および化粧品全成分表示ルールに基づき、公的機関・業界団体の公開情報を参照して作成しています。本記事は一般的な化粧品成分の科学的知見を解説するものであり、特定の疾患の診断・治療を目的とするものではありません。化粧品の作用範囲は角質層までとなります。お肌に異常が生じた場合や肌トラブルが続く場合は、皮膚科専門医にご相談ください。</p>
        <div class="flex flex-wrap gap-3 pt-1">
          <a href="https://www.jcia.org/" target="_blank" rel="noopener noreferrer" class="text-emerald-700 hover:underline font-medium">
            日本化粧品工業連合会（JCIA）成分表示名称 ↗
          </a>
          <a href="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/kenkou_iryou/iyakuhin/keshouhin/index.html" target="_blank" rel="noopener noreferrer" class="text-emerald-700 hover:underline font-medium">
            厚生労働省「化粧品・医薬部外品情報」 ↗
          </a>
        </div>
      </div>

      {IKERO_AUTHOR_CARD}

      <!-- シェア & フォロー & 戻る -->
      <div class="pt-6 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-4">
        <a href="/" class="text-xs font-bold text-emerald-700 hover:text-emerald-800 flex items-center gap-1">
          ← 記事一覧に戻る
        </a>
        <div class="flex items-center gap-2">
          <a href="https://twitter.com/intent/tweet?text={encoded_title}&url={encoded_share_url}" target="_blank" rel="noopener noreferrer" class="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 shadow-sm transition">
            <svg class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
            Xでシェア
          </a>
          <a href="https://x.com/ikero_lab" target="_blank" rel="noopener noreferrer" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-semibold shadow-sm transition">
            🦊 @ikero_lab をフォロー
          </a>
        </div>
      </div>

      <!-- 🔥 サイト内回遊（PV倍増用・関連成分記事レコメンド） -->
      <section class="pt-6 border-t border-rose-100 space-y-3">
        <h3 class="text-sm md:text-base font-black text-slate-900 flex items-center gap-1.5">
          <span>🔥</span> あわせて読みたい！今もっとも読まれている成分解析
        </h3>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {related_html}
        </div>
      </section>

      <!-- 🐧 姉妹サイト相互送客カード -->
      <div class="p-4 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-3">
        <div class="text-xs space-y-1">
          <span class="px-2 py-0.5 rounded bg-blue-600 text-white font-bold text-[10px]">姉妹メディア人気記事</span>
          <div class="font-bold text-slate-900 text-sm">🐧 公的ライフハック速報 by ほぽりん</div>
          <div class="text-slate-600">ドラッグストアの市販薬レシートで税金が戻る「セルフメディケーション税制」や給付金まとめ！</div>
        </div>
        <a href="https://hoporin.lilipat-cosme-bayarts.com" target="_blank" rel="noopener" class="shrink-0 px-3.5 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-xl text-xs font-bold transition">
          お得制度を見る →
        </a>
      </div>

    </article>
  </main>

  {get_footer()}
</body>
</html>"""

    out_file = os.path.join(DIST_ARTICLES_DIR, f"{slug}.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(page_html)
    print(f"Built article: dist/articles/{slug}")

def build_home_page(articles):
    cards_html = []
    for art in articles:
        is_spinoff = art.get("article_type") == "spinoff"
        img_rel = (art.get("image") or "").strip()
        thumb_html = (
            f'<div class="mb-3 -mx-5 -mt-5 overflow-hidden rounded-t-2xl border-b border-amber-200/70">'
            f'<img src="{img_rel}" alt="{art["title"]}" class="w-full aspect-[1280/670] object-cover group-hover:scale-[1.02] transition-transform duration-300">'
            f'</div>'
            if img_rel else ""
        )
        card_border = "border-amber-200/90 hover:border-amber-400 bg-gradient-to-b from-amber-50/35 to-white" if is_spinoff else "border-rose-100 hover:border-emerald-300 bg-white"
        badge_html = (
            f'<div class="flex items-center gap-1.5 flex-wrap">'
            f'<span class="px-2 py-0.5 rounded-full bg-slate-800 text-amber-200 text-[10px] font-bold">✦ 番外編</span>'
            f'<span class="px-2 py-0.5 rounded-full bg-amber-50 text-amber-900 border border-amber-200 font-medium">{art.get("category", "美容コラム")}</span>'
            f'</div>'
            if is_spinoff else
            f'<span class="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">{art.get("category", "成分解説")}</span>'
        )
        cta_label = "番外編エッセイを読む →" if is_spinoff else "成分解析を読む →"
        cta_color = "text-amber-800" if is_spinoff else "text-emerald-700"
        title_hover = "group-hover:text-amber-800" if is_spinoff else "group-hover:text-emerald-700"
        cards_html.append(f"""
        <a href="/articles/{art['slug']}" class="group rounded-2xl p-5 border {card_border} shadow-sm hover:shadow-md transition-all flex flex-col justify-between">
          <div>
            {thumb_html}
            <div class="space-y-2">
              <div class="flex items-center justify-between text-xs text-slate-400 gap-2">
                {badge_html}
                <time datetime="{art['date']}" class="shrink-0">{art['date']}</time>
              </div>
              <h3 class="text-base font-bold text-slate-900 {title_hover} transition leading-snug">
                {art['title']}
              </h3>
              <p class="text-xs text-slate-600 line-clamp-2 leading-relaxed">
                {art['summary']}
              </p>
            </div>
          </div>
          <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px] {cta_color} font-semibold">
            <span>{cta_label}</span>
            <span class="text-slate-400 font-normal">{art.get('reading_time', 3)}分で読める</span>
          </div>
        </a>
        """)

    home_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{SITE_TITLE}</title>
  <meta name="description" content="{SITE_DESCRIPTION}">
  <link rel="canonical" href="{SITE_URL}/">
  <link rel="alternate" type="application/rss+xml" title="イケロのコスメ成分ラボ RSS" href="/rss.xml">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="イケロのコスメ成分ラボ">
  <meta property="og:title" content="{SITE_TITLE}">
  <meta property="og:description" content="{SITE_DESCRIPTION}">
  <meta property="og:url" content="{SITE_URL}/">
  <meta property="og:image" content="{SITE_URL}/assets/ikero_banner.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@ikero_lab">
  <meta name="twitter:title" content="{SITE_TITLE}">
  <meta name="twitter:description" content="{SITE_DESCRIPTION}">
  <meta name="twitter:image" content="{SITE_URL}/assets/ikero_banner.jpg">
  <!-- Google AdSense -->
{GA4_HEAD_TAG}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#fafafa] text-slate-800 antialiased font-sans">
  {get_header("home")}

  <!-- ヒーローセクション -->
  <section class="relative bg-gradient-to-b from-rose-50/60 to-transparent py-10 border-b border-rose-100">
    <div class="max-w-4xl mx-auto px-4 flex flex-col md:flex-row items-center justify-between gap-6">
      <div class="space-y-3 max-w-xl text-center md:text-left">
        <div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 text-xs font-bold border border-emerald-300">
          <span>🔬</span> コスメコンシェルジュインストラクター＆成分スペシャリスト監修
        </div>
        <h1 class="text-2xl md:text-3xl font-black text-slate-900 leading-tight">
          高いデパコスと何が違う？<br>
          <span class="text-emerald-600">成分で選ぶ、本当に効くプチプラ。</span>
        </h1>
        <p class="text-xs md:text-sm text-slate-600 leading-relaxed font-medium">
          化粧品業界で長年勤務する現役専門家が、レチノール・ナイアシンアミド・セラミド等の注目成分を全成分表示と科学的根拠に基づいてガチ解説。広告に騙されないコスメ選びをサポートします。
        </p>
        <div class="flex flex-wrap gap-1.5 justify-center md:justify-start pt-1 text-[11px] font-semibold text-slate-700">
          <span class="px-2.5 py-1 rounded-full bg-white border border-emerald-200 shadow-2xs">🎓 コスメコンシェルジュインストラクター</span>
          <span class="px-2.5 py-1 rounded-full bg-white border border-emerald-200 shadow-2xs">🔬 化粧品成分検定スペシャリスト</span>
          <span class="px-2.5 py-1 rounded-full bg-white border border-emerald-200 shadow-2xs">⚖️ コスメ薬機法管理者</span>
          <span class="px-2.5 py-1 rounded-full bg-white border border-emerald-200 shadow-2xs">📜 景品表示法務検定</span>
        </div>
      </div>
      <div class="shrink-0 relative">
        <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-28 h-28 md:w-36 md:h-36 rounded-3xl border-4 border-white shadow-xl object-cover">
        <span class="absolute -bottom-2 -right-2 px-2.5 py-1 bg-emerald-600 text-white rounded-full text-[11px] font-bold shadow">
          イケロ研究員 🦊
        </span>
      </div>
    </div>
  </section>

  <!-- メインコンテンツ -->
  <main class="max-w-4xl mx-auto px-4 py-8 space-y-6">
    <!-- 👑 イケロの殿堂入り・成分別プチプラ比較特設バナー -->
    <section class="p-6 bg-gradient-to-r from-emerald-600 via-teal-600 to-cyan-700 text-white rounded-3xl shadow-lg relative overflow-hidden">
      <div class="space-y-4">
        <div class="flex items-center justify-between flex-wrap gap-2">
          <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 text-emerald-100 text-xs font-black shadow-2xs">
            <span>👑 専門家ガチ厳選</span> 殿堂入りコスメ成分特集
          </span>
          <span class="text-xs text-emerald-100 font-bold">デパコス級プチプラ比較</span>
        </div>
        <div class="space-y-1">
          <h2 class="text-xl md:text-2xl font-black text-white leading-tight">
            1個3万円のデパコスと同成分？！<br class="hidden sm:inline">
            1,000円台で肌が変わる神プチプラ徹底比較BEST3
          </h2>
          <p class="text-xs md:text-sm text-emerald-50 leading-relaxed max-w-2xl">
            「高い化粧品ほど効果がある」は本当か？成分スペシャリストが全成分表示を解剖し、本当に買う価値のある1,000円台の医薬部外品・薬用プチプラだけを厳選。
          </p>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
          <a href="/articles/retinol-puchipura-hikaku" class="p-3.5 bg-white/10 hover:bg-white/20 backdrop-blur border border-white/20 rounded-2xl transition flex flex-col justify-between group">
            <div class="space-y-1">
              <span class="text-[10px] font-black px-2 py-0.5 rounded bg-emerald-400 text-slate-950">ハリ・シワ改善</span>
              <h3 class="text-xs font-bold text-white group-hover:text-emerald-200">ピュアレチノール神プチプラ比較</h3>
              <p class="text-[10px] text-emerald-100 line-clamp-2">無印 vs なめらか本舗の純粋レチノール配合率をガチ検証</p>
            </div>
            <span class="text-[11px] font-bold text-yellow-300 mt-2">比較を読む →</span>
          </a>
          <a href="/articles/niacinamide-wrinkle-whitening-science" class="p-3.5 bg-white/10 hover:bg-white/20 backdrop-blur border border-white/20 rounded-2xl transition flex flex-col justify-between group">
            <div class="space-y-1">
              <span class="text-[10px] font-black px-2 py-0.5 rounded bg-teal-300 text-slate-950">美白・くすみ</span>
              <h3 class="text-xs font-bold text-white group-hover:text-teal-200">ナイアシンアミドの科学解説</h3>
              <p class="text-[10px] text-emerald-100 line-clamp-2">シワ改善と美白の二刀流メカニズムとプチプラ医薬部外品の選び方</p>
            </div>
            <span class="text-[11px] font-bold text-yellow-300 mt-2">解説を読む →</span>
          </a>
          <a href="/articles/human-type-ceramide-barrier-lamellar-structure" class="p-3.5 bg-white/10 hover:bg-white/20 backdrop-blur border border-white/20 rounded-2xl transition flex flex-col justify-between group">
            <div class="space-y-1">
              <span class="text-[10px] font-black px-2 py-0.5 rounded bg-cyan-300 text-slate-950">冬の重度乾燥</span>
              <h3 class="text-xs font-bold text-white group-hover:text-cyan-200">ヒト型セラミド名品化粧水</h3>
              <p class="text-[10px] text-emerald-100 line-clamp-2">角質バリアを立て直すドラッグストアで買える名品</p>
            </div>
            <span class="text-[11px] font-bold text-yellow-300 mt-2">比較を読む →</span>
          </a>
        </div>
      </div>
    </section>

    {NINJA_AD_INLINE_UNIT}

    <div class="flex items-center justify-between">
      <h2 class="text-lg font-bold text-slate-900 flex items-center gap-2">
        <span>✨</span> 最新の成分解析・プチプラ比較速報
      </h2>
      <span class="text-xs text-slate-500 font-medium">{len(articles)}件の記事</span>
    </div>

    <!-- 記事グリッド -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      {''.join(cards_html)}
    </div>

    <!-- 姉妹店クロス送客バナー -->
    <section class="p-5 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-4">
      <div class="space-y-1">
        <span class="text-[11px] font-bold px-2 py-0.5 rounded bg-blue-600 text-white">姉妹メディアのご案内</span>
        <h3 class="text-sm md:text-base font-bold text-slate-900">🐧 公的ライフハック速報 by ほぽりん</h3>
        <p class="text-xs text-slate-600">申請しないと損する国の給付金・補助金・医療費控除を3秒図解で解説！</p>
      </div>
      <a href="https://hoporin.lilipat-cosme-bayarts.com" target="_blank" rel="noopener" class="shrink-0 px-4 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl shadow-sm transition">
        公的ライフハック速報を見る →
      </a>
    </section>

    {NINJA_AD_SCRIPT}
  </main>

  {get_footer()}
</body>
</html>"""

    out_file = os.path.join(DIST_DIR, "index.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(home_html)
    print("Built index: dist/index.html")

def build_about_page():
    about_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>イケロについて・監修者プロフィール | イケロのコスメ成分ラボ</title>
  <meta name="description" content="知恵の白キツネ研究員「イケロ」の運営方針と監修者プロフィール。化粧品業界で長年勤務し、コスメコンシェルジュインストラクター・化粧品成分検定スペシャリスト・コスメ薬機法管理者・景品表示法務検定資格者が科学的エビデンスに基づいて忖度なし監修。">
  <!-- Google AdSense -->
{GA4_HEAD_TAG}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#fafafa] text-slate-800 antialiased font-sans">
  {get_header("about")}

  <main class="max-w-3xl mx-auto px-4 py-8">
    <div class="bg-white rounded-3xl p-6 md:p-10 border border-rose-100 shadow-sm space-y-8">
      
      <!-- メインヘッダー -->
      <div class="text-center space-y-3 pb-6 border-b border-slate-100">
        <img src="/assets/ikero_avatar.jpg" alt="イケロ" class="w-28 h-28 rounded-full border-4 border-emerald-400 mx-auto shadow-md object-cover">
        <h1 class="text-2xl font-black text-slate-900">知恵の白キツネ研究員「イケロ」</h1>
        <p class="text-xs md:text-sm text-emerald-800 font-bold">コスメ成分アナリスト / 科学的スキンケアアドバイザー / 薬機法・景表法コンプライアンス監修</p>
        <div class="pt-2">
          <a href="https://x.com/ikero_lab" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1.5 px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-full text-xs font-bold shadow transition">
            <svg class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
            X (@ikero_lab) をフォロー
          </a>
        </div>
      </div>

      <!-- 監修者・運営者の専門資格・経歴（最高峰の箔・E-E-A-T） -->
      <section class="space-y-4">
        <div class="flex items-center gap-2 border-b-2 border-emerald-400 pb-2">
          <span class="text-lg">🎓</span>
          <h2 class="text-lg font-black text-slate-900">監修者プロフィール＆保有専門資格</h2>
        </div>
        
        <div class="bg-gradient-to-r from-emerald-50 via-teal-50 to-emerald-50 border border-emerald-200 rounded-2xl p-5 space-y-4">
          <div>
            <div class="text-xs font-bold text-emerald-900 uppercase tracking-wider mb-1">実務経歴</div>
            <p class="text-xs md:text-sm text-slate-700 leading-relaxed font-medium">
              化粧品業界で長年にわたり勤務。化粧品の処方開発現場、商品企画、マーケティング、そして広告法務コンプライアンスの最前線に深く携わってまいりました。現場で培った「全成分表示の裏にある処方意図」「原価とブランド価格の構造」「医薬品・医薬部外品・化粧品の境界線」に関する生きた知見をベースに情報発信を行っています。
            </p>
          </div>

          <div>
            <div class="text-xs font-bold text-emerald-900 uppercase tracking-wider mb-2">保有資格・認定（公的・業界最高峰資格）</div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              
              <div class="p-3.5 bg-white rounded-xl border border-emerald-200 shadow-2xs space-y-1">
                <div class="flex items-center gap-1.5 text-emerald-800 font-bold text-xs">
                  <span>🥇</span>
                  <span>コスメコンシェルジュインストラクター</span>
                </div>
                <div class="text-[11px] text-slate-500 font-medium leading-relaxed">
                  日本化粧品検定協会認定の最上位指導者資格。化粧品の成分・効能・安全性に関する高度な専門知識を有し、指導を行うスペシャリスト。
                </div>
              </div>

              <div class="p-3.5 bg-white rounded-xl border border-emerald-200 shadow-2xs space-y-1">
                <div class="flex items-center gap-1.5 text-emerald-800 font-bold text-xs">
                  <span>🔬</span>
                  <span>化粧品成分検定スペシャリスト</span>
                </div>
                <div class="text-[11px] text-slate-500 font-medium leading-relaxed">
                  化粧品成分検定協会認定（1級合格者）。パッケージの全成分表示を読み解き、個々の成分の配合目的・効果・科学的エビデンスを客観分析。
                </div>
              </div>

              <div class="p-3.5 bg-white rounded-xl border border-emerald-200 shadow-2xs space-y-1">
                <div class="flex items-center gap-1.5 text-emerald-800 font-bold text-xs">
                  <span>⚖️</span>
                  <span>コスメ薬機法管理者</span>
                </div>
                <div class="text-[11px] text-slate-500 font-medium leading-relaxed">
                  医薬品医療機器等法（薬機法）に基づく化粧品・医薬部外品の効能効果表現および適正広告基準を熟知・管理する法務資格。
                </div>
              </div>

              <div class="p-3.5 bg-white rounded-xl border border-emerald-200 shadow-2xs space-y-1">
                <div class="flex items-center gap-1.5 text-emerald-800 font-bold text-xs">
                  <span>📜</span>
                  <span>景品表示法務検定資格者</span>
                </div>
                <div class="text-[11px] text-slate-500 font-medium leading-relaxed">
                  消費者庁所管の不当景品類及び不当表示防止法（景表法）の法務知識を有し、優良誤認・有利誤認等の不当表示を排除する専門資格。
                </div>
              </div>

            </div>
          </div>
        </div>
      </section>

      <!-- サイト理念・なぜイケロなのか -->
      <section class="space-y-3">
        <div class="flex items-center gap-2 border-b-2 border-emerald-400 pb-2">
          <span class="text-lg">🦊</span>
          <h2 class="text-lg font-black text-slate-900">「イケロのコスメ成分ラボ」立ち上げの背景</h2>
        </div>
        <div class="text-xs md:text-sm text-slate-600 leading-relaxed space-y-3">
          <p>
            世の中には「高いから効きそう」「SNSで有名人が紹介していたから」という理由だけで、高額な化粧品を買い続けている方が大勢います。<br>
            しかし、化粧品の真実は<strong>「パッケージ裏の全成分表示」</strong>にすべて書かれています。
          </p>
          <p>
            「イケロ」という名前は、知恵と知力を象徴する神秘の「白狐（キツネ）」と、古代ギリシャの知恵と医学の賢者「ケイロン」に由来します。<br>
            ブランドの過剰な宣伝広告やインフルエンサーのステマに惑わされることなく、<strong>「科学的根拠（エビデンス）と成分濃度に基づいて、本当に肌を変える価値のあるプチプラ名品」</strong>を発掘し、生活者の皆様の美容代を賢く最適化することをお約束します。
          </p>
        </div>
      </section>

      <!-- 執筆・比較・コンプライアンス方針 -->
      <section class="space-y-3">
        <div class="flex items-center gap-2 border-b-2 border-emerald-400 pb-2">
          <span class="text-lg">🛡️</span>
          <h2 class="text-lg font-black text-slate-900">成分解析＆広告コンプライアンス方針</h2>
        </div>
        <div class="bg-slate-50 rounded-2xl p-5 space-y-3 text-xs md:text-sm text-slate-700">
          <div>
            <div class="font-bold text-slate-900 mb-0.5">1. 一次情報・学術エビデンスの徹底</div>
            <p class="text-slate-600 text-xs leading-relaxed">
              厚生労働省、日本化粧品工業連合会（JCIA）、PubChem、各種皮膚科学論文等の客観的データに基づき、成分の作用機序を正しく解説します。
            </p>
          </div>
          <div>
            <div class="font-bold text-slate-900 mb-0.5">2. 薬機法・景品表示法の徹底遵守</div>
            <p class="text-slate-600 text-xs leading-relaxed">
              コスメ薬機法管理者および景品表示法務検定資格者の知見に基づき、誇大広告・虚偽表現・ステマを一切排除し、消費者の誤認を招かない誠実な表記を徹底します。
            </p>
          </div>
          <div>
            <div class="font-bold text-slate-900 mb-0.5">3. 広告主への忖度なし・中立な成分比較</div>
            <p class="text-slate-600 text-xs leading-relaxed">
              アフィリエイト報酬の多寡によって評価を曲げることは一切ありません。「有効成分の配合濃度」「基剤の処方設計」「コスパ」の3軸で真に優秀な製品のみを推奨します。
            </p>
          </div>
        </div>
      </section>

    </div>
  </main>

  {get_footer()}
</body>
</html>"""
    with open(os.path.join(DIST_DIR, "about.html"), "w", encoding="utf-8") as f:
        f.write(about_html)
    print("Built about: dist/about")

def build_privacy_page():
    privacy_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>プライバシーポリシー・免責事項 | イケロのコスメ成分ラボ</title>
  <!-- Google AdSense -->
{GA4_HEAD_TAG}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#fafafa] text-slate-800 antialiased font-sans">
  {get_header("privacy")}

  <main class="max-w-3xl mx-auto px-4 py-8">
    <div class="bg-white rounded-3xl p-6 md:p-10 border border-rose-100 shadow-sm space-y-8">
      <div class="border-b border-rose-100 pb-4">
        <span class="text-xs font-bold text-emerald-600 tracking-wider uppercase block">Compliance & Policy</span>
        <h1 class="text-xl md:text-2xl font-black text-slate-900 mt-1">プライバシーポリシー・免責事項</h1>
        <p class="text-xs text-slate-500 mt-1">最終改定日: 2026年11月30日</p>
      </div>
      
      <div class="text-xs md:text-sm text-slate-600 space-y-6 leading-relaxed">
        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">1. 個人情報の利用目的</h2>
          <p>当サイト「イケロのコスメ成分ラボ・プチプラ速報」（以下、「当サイト」）では、お問い合わせやご意見をいただく際に、氏名（ハンドルネーム）、メールアドレス等の個人情報をご入力いただく場合がございます。</p>
          <p>取得した個人情報は、お問い合わせに対する回答や必要な情報を電子メールなどでご連絡する場合にのみ利用させていただくものであり、これらの目的以外では利用いたしません。</p>
        </section>

        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">2. 個人情報の第三者開示について</h2>
          <p>当サイトでは、取得した個人情報は適切に管理し、以下に該当する場合を除いて第三者に開示することはありません。</p>
          <ul class="list-disc list-inside space-y-1 text-slate-600 pl-2">
            <li>ご本人の同意がある場合</li>
            <li>法令等に基づき、裁判所・警察等の公的機関から開示を求められた場合</li>
          </ul>
        </section>

        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">3. 広告の配信（Google AdSense等）について</h2>
          <p>当サイトでは、第三者配信事業者であるGoogle（Google AdSense）やアフィリエイトプログラム等の広告配信サービスを利用しています。</p>
          <p>Googleなどの第三者広告配信事業者は、Cookie（クッキー）を使用して、ユーザーが当サイトや他のウェブサイトに過去にアクセスした際の情報に基づいてパーソナライズ広告を配信することがあります。</p>
          <p>ユーザーは、Googleの<a href="https://adssettings.google.com/authenticated" target="_blank" rel="noopener noreferrer" class="text-emerald-600 underline font-medium">広告設定</a>にアクセスして、パーソナライズ広告に使われるCookieを無効にできます。また、<a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener noreferrer" class="text-emerald-600 underline font-medium">www.aboutads.info</a>にアクセスすることで、第三者配信事業者がパーソナライズ広告の掲載で使用するCookieを無効にすることができます。</p>
          <p>Cookieを使用することで、ユーザーのブラウザを識別できるようになりますが、個人を特定するものではありません。Cookieを無効化（オプトアウト）したい場合は、ご利用のブラウザ設定よりCookieを無効に設定してください。</p>
          <p class="pt-1"><strong>【Amazonアソシエイトに関する開示】</strong><br>当サイトは、Amazon.co.jpを宣伝しリンクすることによってサイトが紹介料を獲得できる手段を提供することを目的に設定されたアフィリエイトプログラムである、Amazonアソシエイト・プログラムの参加者です。</p>
        </section>

        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">4. アクセス解析ツールについて</h2>
          <p>当サイトでは、サイトの利用状況を把握しコンテンツの品質向上を図るため、Googleによるアクセス解析ツール「Googleアナリティクス」を利用しています。</p>
          <p>Googleアナリティクスはトラフィックデータの収集のためにCookieを使用しています。トラフィックデータは匿名で収集されており、個人を特定するものではありません。ブラウザの設定でCookieを無効にすることで、トラフィックデータの収集を拒否することが可能です。</p>
        </section>

        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">5. 免責事項</h2>
          <p>当サイトに掲載している化粧品成分、効能効果、製品価格、使用感などの情報は、厚生労働省の公開資料、日本化粧品工業連合会（JCIA）基準、各種学術文献等の客観的データに基づき、細心の注意を払って作成しておりますが、その正確性や安全性を完全に保証するものではありません。</p>
          <p>化粧品・スキンケア製品の効果や肌への適合性には個人差があります。お肌に合わないと感じた場合は直ちに使用を中止し、皮膚科専門医等にご相談ください。</p>
          <p>当サイトで紹介している製品の購入やご利用に関する最終的なご判断は、閲覧者様ご自身の責任において行っていただきますようお願い申し上げます。当サイトに掲載された内容によって生じた損害等の一切の責任を負いかねますのでご了承ください。</p>
        </section>

        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">6. 著作権・肖像権について</h2>
          <p>当サイトで掲載している文章やオリジナル画像等の著作権・肖像権等は、各権利所有者に帰属します。無断転載・複製・引用を超えた利用は固く禁止いたします。</p>
          <p>記事の内容や掲載画像等に問題がございましたら、権利所有者様ご本人よりお問い合わせ窓口へご連絡いただきますようお願い申し上げます。内容を確認後、速やかに対応いたします。</p>
        </section>

        <section class="space-y-2">
          <h2 class="font-bold text-slate-900 text-sm md:text-base border-l-4 border-emerald-500 pl-2.5">7. お問い合わせ窓口</h2>
          <p>当サイトのプライバシーポリシーやコンテンツに関するお問い合わせは、<a href="/contact" class="text-emerald-600 underline font-bold">お問い合わせページ</a>よりお寄せください。</p>
        </section>
      </div>
    </div>
  </main>

  {get_footer()}
</body>
</html>"""
    with open(os.path.join(DIST_DIR, "privacy.html"), "w", encoding="utf-8") as f:
        f.write(privacy_html)
    print("Built privacy: dist/privacy")

def build_contact_page():
    contact_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>お問い合わせ | イケロのコスメ成分ラボ</title>
  <!-- Google AdSense -->
{GA4_HEAD_TAG}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#fafafa] text-slate-800 antialiased font-sans">
  {get_header("contact")}

  <main class="max-w-3xl mx-auto px-4 py-8">
    <div class="bg-white rounded-3xl p-6 md:p-10 border border-rose-100 shadow-sm space-y-6">
      <div class="border-b border-rose-100 pb-4">
        <span class="text-xs font-bold text-emerald-600 tracking-wider uppercase block">Contact Form</span>
        <h1 class="text-xl md:text-2xl font-black text-slate-900 mt-1">お問い合わせ窓口</h1>
        <p class="text-xs text-slate-500 mt-1 leading-relaxed">
          当サイトへのご意見・ご感想、成分解析のご要望、記事内容に関するご指摘、取材・広告掲載のご相談等は以下のフォームより承っております。
        </p>
      </div>

      <!-- 運営・監修体制 -->
      <div class="bg-emerald-50/60 rounded-2xl p-4 border border-emerald-100 text-xs text-slate-700 space-y-1.5">
        <div class="font-bold text-emerald-900 flex items-center gap-1.5 text-xs">
          <span>🏛️</span> 運営・監修体制
        </div>
        <div><strong>サイト名：</strong>イケロのコスメ成分ラボ・プチプラ速報</div>
        <div><strong>運営統括：</strong>イケロコスメ成分ラボ運営事務局（監修：知恵の白キツネ研究員イケロ）</div>
        <div><strong>連絡先メール：</strong><a href="mailto:lilipat.step.bayarts@gmail.com" class="text-emerald-700 underline font-bold">lilipat.step.bayarts@gmail.com</a></div>
        <div><strong>公式SNS：</strong><a href="https://x.com/ikero_lab" target="_blank" rel="noopener noreferrer" class="text-emerald-700 underline font-bold">@ikero_lab (X/Twitter)</a></div>
      </div>

      <!-- お問い合わせフォーム（lilipat.step.bayarts@gmail.com 宛に実送信） -->
      <form id="contactForm" action="https://formsubmit.co/lilipat.step.bayarts@gmail.com" method="POST" class="space-y-4 pt-2">
        <input type="hidden" name="_subject" value="【イケロのコスメ成分ラボ】お問い合わせ">
        <input type="hidden" name="_template" value="table">
        <input type="hidden" name="_next" value="{SITE_URL}/contact?sent=1">
        <div class="space-y-1">
          <label class="block text-xs font-bold text-slate-700">お名前（ハンドルネーム可） <span class="text-rose-500">*</span></label>
          <input type="text" name="name" required placeholder="例: コスメ愛好家" class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 bg-slate-50/50">
        </div>

        <div class="space-y-1">
          <label class="block text-xs font-bold text-slate-700">メールアドレス <span class="text-rose-500">*</span></label>
          <input type="email" name="email" required placeholder="name@example.com" class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 bg-slate-50/50">
        </div>

        <div class="space-y-1">
          <label class="block text-xs font-bold text-slate-700">お問い合わせ項目 <span class="text-rose-500">*</span></label>
          <select name="category" required class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 bg-slate-50/50 text-slate-700">
            <option value="">選択してください</option>
            <option value="成分解析・比較記事のリクエスト">成分解析・比較記事のリクエスト</option>
            <option value="記事内容に関するご指摘・修正依頼">記事内容に関するご指摘・修正依頼</option>
            <option value="取材・メディア掲載・広告に関するご相談">取材・メディア掲載・広告に関するご相談</option>
            <option value="その他のお問い合わせ">その他のお問い合わせ</option>
          </select>
        </div>

        <div class="space-y-1">
          <label class="block text-xs font-bold text-slate-700">メッセージ内容 <span class="text-rose-500">*</span></label>
          <textarea name="message" required rows="5" placeholder="お問い合わせ内容を具体的にご記入ください。" class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 bg-slate-50/50"></textarea>
        </div>

        <div class="text-[11px] text-slate-500 leading-relaxed">
          送信いただく前に、当サイトの<a href="/privacy" class="text-emerald-600 underline font-medium">プライバシーポリシー</a>をご確認ください。ご入力いただいた情報は、お問い合わせ対応のみに使用いたします。直接メールでのご連絡は <a href="mailto:lilipat.step.bayarts@gmail.com" class="text-emerald-700 underline font-medium">lilipat.step.bayarts@gmail.com</a> までお送りいただけます。
        </div>

        <button type="submit" class="w-full sm:w-auto px-6 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl shadow transition cursor-pointer">
          メッセージを送信する
        </button>

        <div id="sentAlert" class="hidden p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 font-medium">
          ✔ お問い合わせを送信しました。内容を確認の上、通常3営業日以内にご返信いたします。
        </div>
      </form>
      <script>
        if (window.location.search.indexOf('sent=1') !== -1) {{
          document.getElementById('sentAlert').classList.remove('hidden');
        }}
      </script>

      <!-- 注意事項 -->
      <div class="pt-4 border-t border-slate-100 text-[11px] text-slate-400 leading-relaxed space-y-1">
        <p>※ 個別のお肌の病気や治療方針に関するご相談は、医療法・医師法に抵触するためお答えできません。専門の皮膚科医にご相談ください。</p>
        <p>※ 広告営業や宣伝スパムメッセージについては、内容によりご返信を差し控えさせていただく場合がございます。</p>
      </div>
    </div>
  </main>

  {get_footer()}
</body>
</html>"""
    with open(os.path.join(DIST_DIR, "contact.html"), "w", encoding="utf-8") as f:
        f.write(contact_html)
    print("Built contact: dist/contact")

def build_category_pages(articles):
    """カテゴリー別アーカイブページ (/category/<slug>) を生成してサイトナビゲーションと回遊性を強化"""
    cat_dir = os.path.join(DIST_DIR, "category")
    os.makedirs(cat_dir, exist_ok=True)
    for cat in STORE2_CATEGORIES:
        slug = cat["slug"]
        matched = [a for a in articles if get_article_category_info(a)["slug"] == slug]
        cards = []
        for art in matched:
            is_spinoff = art.get("article_type") == "spinoff"
            img_rel = (art.get("image") or "").strip()
            thumb_html = (
                f'<div class="mb-3 -mx-5 -mt-5 overflow-hidden rounded-t-2xl border-b border-slate-100">'
                f'<img src="{img_rel}" alt="{art["title"]}" loading="lazy" class="w-full aspect-[1280/670] object-cover group-hover:scale-[1.02] transition-transform duration-300">'
                f'</div>'
                if img_rel else ""
            )
            badge = (
                f'<span class="px-2 py-0.5 rounded-full bg-slate-800 text-amber-200 text-[10px] font-bold">✦ 番外編</span>'
                if is_spinoff else
                f'<span class="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">{art.get("category", cat["label"])}</span>'
            )
            cards.append(f"""
        <a href="/articles/{art['slug']}" class="group rounded-2xl p-5 border border-slate-200/80 hover:border-emerald-300 bg-white shadow-sm hover:shadow-md transition-all flex flex-col justify-between">
          <div>
            {thumb_html}
            <div class="space-y-2">
              <div class="flex items-center justify-between text-xs text-slate-400 gap-2">
                {badge}
                <time datetime="{art['date']}" class="shrink-0">{art['date']}</time>
              </div>
              <h2 class="text-base font-bold text-slate-900 group-hover:text-emerald-700 transition leading-snug">{art['title']}</h2>
              <p class="text-xs text-slate-600 line-clamp-2 leading-relaxed">{art['summary']}</p>
            </div>
          </div>
          <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px] text-emerald-700 font-semibold">
            <span>記事を読む →</span>
            <span class="text-slate-400 font-normal">{art.get('reading_time', 4)}分で読める</span>
          </div>
        </a>""")

        cat_url = f"{SITE_URL}/category/{slug}"
        page_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{cat['title']} | イケロのコスメ成分ラボ</title>
  <meta name="description" content="{cat['desc']}">
  <link rel="canonical" href="{cat_url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{cat['title']} | イケロのコスメ成分ラボ">
  <meta property="og:description" content="{cat['desc']}">
  <meta property="og:url" content="{cat_url}">
  <meta property="og:image" content="{SITE_URL}/assets/ikero_banner.jpg">
  <!-- Google AdSense -->
{GA4_HEAD_TAG}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3133098627249534" crossorigin="anonymous"></script>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#fafafa] text-slate-800 antialiased font-sans">
  {get_header("category", current_cat=slug)}
  <main class="max-w-4xl mx-auto px-4 py-8 space-y-6">
    <nav aria-label="Breadcrumb" class="flex items-center gap-1.5 text-[11px] text-slate-500">
      <a href="/" class="hover:text-emerald-700 transition">ホーム</a>
      <span class="text-slate-300">›</span>
      <span class="text-slate-800 font-semibold">{cat['label']}</span>
    </nav>
    <section class="bg-white rounded-3xl p-6 md:p-8 border border-emerald-100 shadow-sm space-y-2">
      <div class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-bold">カテゴリー特集・全{len(matched)}記事</div>
      <h1 class="text-xl md:text-2xl font-black text-slate-900">{cat['title']}</h1>
      <p class="text-xs md:text-sm text-slate-600 leading-relaxed">{cat['desc']}</p>
    </section>
    <section class="grid grid-cols-1 md:grid-cols-2 gap-5">
      {''.join(cards) if cards else '<p class="text-sm text-slate-500 col-span-2 text-center py-8">このカテゴリーの記事は準備中です。</p>'}
    </section>
  </main>
  {get_footer()}
</body>
</html>"""
        with open(os.path.join(cat_dir, f"{slug}.html"), "w", encoding="utf-8") as cf:
            cf.write(page_html)
    print(f"Built {len(STORE2_CATEGORIES)} category pages in dist/category/")


def build_seo_files(articles):
    today_str = datetime.now(JST).strftime("%Y-%m-%d")
    urls = [
        f"  <url><loc>{SITE_URL}/</loc><lastmod>{today_str}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>",
        f"  <url><loc>{SITE_URL}/about</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.5</priority></url>",
        f"  <url><loc>{SITE_URL}/contact</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.5</priority></url>",
        f"  <url><loc>{SITE_URL}/privacy</loc><lastmod>{today_str}</lastmod><changefreq>monthly</changefreq><priority>0.5</priority></url>",
    ]
    for cat in STORE2_CATEGORIES:
        urls.append(f"  <url><loc>{SITE_URL}/category/{cat['slug']}</loc><lastmod>{today_str}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>")
    for art in articles:
        urls.append(f"  <url><loc>{SITE_URL}/articles/{art['slug']}</loc><lastmod>{art['date']}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>")
    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    with open(os.path.join(DIST_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    robots_txt = f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"
    with open(os.path.join(DIST_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots_txt)

    items = []
    for art in articles[:15]:
        items.append(f"    <item><title>{art['title']}</title><link>{SITE_URL}/articles/{art['slug']}</link><description>{art['summary']}</description><pubDate>{art['date']}</pubDate></item>")
    rss_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{SITE_TITLE}</title><link>{SITE_URL}/</link><description>{SITE_DESCRIPTION}</description>\n' + "\n".join(items) + "\n</channel></rss>\n"
    with open(os.path.join(DIST_DIR, "rss.xml"), "w", encoding="utf-8") as f:
        f.write(rss_xml)

    # Google Search Console 所有権確認ファイル
    gsc_file = "google38f9457e5c7ef474.html"
    with open(os.path.join(DIST_DIR, gsc_file), "w", encoding="utf-8") as f:
        f.write(f"google-site-verification: {gsc_file}")

    # Cloudflare Pages リダイレクト（ikeroサブドメイン→ルートドメイン統合＋/latest 302＋重複URL転送）
    redirect_rules = [
        "https://ikero.lilipat-cosme-bayarts.com/* https://lilipat-cosme-bayarts.com/:splat 301!",
    ]

    # /latest -> 最新公開記事への一時リダイレクト（HTTP 302・キャッシュ防止）
    slot_rank = {"slot1": 1, "slot2": 2, "slot3": 3, "slot4": 4, "slot5": 5}
    latest_art = None
    best_key = None
    for art in articles:
        if not art.get("slug"):
            continue
        key = (str(art.get("date") or ""), slot_rank.get(art.get("slot"), 0))
        if best_key is None or key > best_key:
            latest_art = art
            best_key = key
    if latest_art:
        latest_target = f"/articles/{latest_art['slug']}"
        redirect_rules.append("# Auto-generated /latest redirect (HTTP 302 temporary redirect)")
        redirect_rules.append(f"/latest {latest_target} 302")
        redirect_rules.append(f"/latest/ {latest_target} 302")
        print(f"🔗 [Store 2] /latest -> {latest_target} (302)")

    live_slugs = {a.get("slug") for a in articles if a.get("slug")}

    redirect_rules.extend([
        # 重複削除された旧URL群を最終的な正規スラッグへ直接転送（1ホップ）
        "/articles/astaxanthin-fullerene-antioxidant-* /articles/fullerene-radical-sponge-mark-science 301",
        "/articles/heparin-allantoin-dry-skin-* /articles/stearyl-glycyrrhetinate-barrier-balm-science 301",
        "/articles/peptides-matrixyl-argireline-* /articles/copper-peptide-collagen-advanced-science 301",
        "/articles/salicylic-acid-bha-aha-pha-* /articles/succinic-acid-pore-sebum-clear 301",
        "/articles/zinc-oxide-non-chemical-uv-* /articles/zinc-pca-pore-balance-science 301",
    ])
    dedup_map_path = os.path.join(ARTICLES_DIR, "dedup_redirects.json")
    if os.path.exists(dedup_map_path):
        try:
            with open(dedup_map_path, "r", encoding="utf-8") as df:
                dedup_pairs = json.load(df)
            dedup_dict = {old_s: new_s for old_s, new_s in dedup_pairs}
            for old_slug, new_slug in dedup_pairs:
                # 公開中の記事スラッグは絶対に301リダイレクトで上書きしない
                if old_slug in live_slugs:
                    continue
                # 多段リダイレクト（チェーン）を最終到達先へ1ホップ化
                final_slug = new_slug
                visited = {old_slug}
                while final_slug in dedup_dict and final_slug not in live_slugs and final_slug not in visited:
                    visited.add(final_slug)
                    final_slug = dedup_dict[final_slug]
                if final_slug not in live_slugs:
                    continue
                redirect_rules.append(f"/articles/{old_slug} /articles/{final_slug} 301")
                redirect_rules.append(f"/articles/{old_slug}.html /articles/{final_slug} 301")
        except Exception as e:
            print(f"⚠️ dedup_redirects.json load warning: {e}")
    with open(os.path.join(DIST_DIR, "_redirects"), "w", encoding="utf-8") as f:
        f.write("\n".join(redirect_rules) + "\n")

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
    print("Building Store 2: イケロのコスメ成分ラボ...")
    os.makedirs(DIST_ARTICLES_DIR, exist_ok=True)
    os.makedirs(DIST_ASSETS_DIR, exist_ok=True)
    src_assets_dir = os.path.join(PROJECT_ROOT, "assets")
    if os.path.isdir(src_assets_dir):
        for fname in os.listdir(src_assets_dir):
            src_path = os.path.join(src_assets_dir, fname)
            if os.path.isfile(src_path):
                shutil.copy2(src_path, os.path.join(DIST_ASSETS_DIR, fname))

    with open(ARTICLES_JSON, "r", encoding="utf-8") as f:
        articles = json.load(f)

    now_jst = datetime.now(JST)
    unlocked_slots = get_unlocked_slots_store2(now_jst)
    published_articles = [a for a in articles if is_article_unlocked_store2(a, now_jst)]
    print(f"🕒 [Store 2] 現在JST: {now_jst.strftime('%H:%M')} | 解放スロット: {unlocked_slots} | 公開記事数: {len(published_articles)}/{len(articles)}")

    # 1. 各記事ページ生成（全記事HTML）
    for art in articles:
        build_article_page(art)

    # 孤児HTMLファイル（articles.jsonに存在しない古い重複ファイル）の自動クリーンアップ
    valid_slugs = set(a["slug"] for a in articles)
    if os.path.exists(DIST_ARTICLES_DIR):
        for fname in os.listdir(DIST_ARTICLES_DIR):
            if fname.endswith(".html"):
                slug = fname[:-5]
                if slug not in valid_slugs:
                    os.remove(os.path.join(DIST_ARTICLES_DIR, fname))
                    print(f"🧹 Cleaned up orphan article file: {fname}")

    # 2. トップページ＆カテゴリーアーカイブページ生成（解放済み記事のみ掲載）
    build_home_page(published_articles)
    build_category_pages(published_articles)

    # 3. 固定ページ＆SEOファイル生成
    build_about_page()
    build_contact_page()
    build_privacy_page()
    build_seo_files(published_articles)

    print("✨ Successfully built Store 2 static site with OGP cards and SEO sitemaps in dist/!")

if __name__ == "__main__":
    main()
