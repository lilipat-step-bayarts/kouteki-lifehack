#!/usr/bin/env python3
"""
コスメ成分ラボ・プチプラ速報 (2号店：イケロ) 記事自動生成・蓄積スクリプト
【AdSense審査対策・完全重複排除エンジン搭載】
・過去に公開された全記事のタイトル・スラグをチェックし、重複記事の再生成を100%禁止
・厚労省医薬部外品有効成分・日本化粧品技術者会のエビデンスに基づく未執筆の専門成分を順次追加
・Markdown記事ファイルを自動生成し、静的サイトビルダーと連動
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
ARTICLES_DIR = os.path.join(PROJECT_ROOT, "articles")
JSON_PATH = os.path.join(ARTICLES_DIR, "articles.json")

JST = timezone(timedelta(hours=9))
TODAY_STR = datetime.now(JST).strftime("%Y-%m-%d")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()


# 未執筆の専門成分・エビデンス比較プール（順次解放・重複絶対禁止）
STORE2_TOPIC_POOL = [
    {
        "slug": "apps-vitamin-c-derivative-pore-truth",
        "title": "【APPSの衝撃】通常のビタミンC誘導体の100倍浸透？！毛穴とくすみに効く『両親媒性ビタミンC（パルミチン酸アスコルビルリン酸3Na）』の科学",
        "category": "毛穴・くすみ対策",
        "tags": ["APPS", "ビタミンC誘導体", "両親媒性", "開き毛穴", "くすみ改善"],
        "summary": "水にも油にも溶ける両親媒性ビタミンC誘導体APPS。従来のピュアビタミンCや水溶性誘導体の100倍の浸透力で角質深部へ到達し、皮脂トラブルとくすみを根本ケアする科学的メカニズムを解説。",
        "reading_time": 4,
        "featured": True,
        "icon": "🍊",
        "date": "2026-11-23"
    },
    {
        "slug": "spicule-needle-cosmetics-dermatology-risk",
        "title": "【天然微細針スピキュールの罠】チクチク美容液は本当に効果があるのか？皮膚科学が警告する角質層微細断裂と色素沈着リスク",
        "category": "美容科学・成分検証",
        "tags": ["スピキュール", "マイクロニードル", "チクチク美容液", "角質層保護"],
        "summary": "海綿由来の微細針（スピキュール）を配合したバズコスメ。針刺激によるコラーゲン活性化の真偽と、敏感肌が絶対に知っておくべきバリア破壊・色素沈着リスクを忖度なしで検証します。",
        "reading_time": 4,
        "featured": True,
        "icon": "🪡",
        "date": "2026-11-24"
    },
    {
        "slug": "galactomyces-bifida-ferment-pitera-truth",
        "title": "【ガラクトミセスとビフィズス菌】発酵系スキンケアはなぜ毛穴のキメを整えるのか？某デパコス高級化粧水と韓国プチプラの培養エビデンス比較",
        "category": "発酵美容・キメ改善",
        "tags": ["ガラクトミセス", "ビフィズス菌培養溶解質", "発酵酵母", "キメ肌", "プチプラ比較"],
        "summary": "有名デパコスの代名詞『発酵培養液』。酵母が糖やアミノ酸を分解する過程で生み出すペプチド・ミネラルの力と、2,000円台で同等濃度を手に入れられる発酵プチプラの選び方を白キツネが指南。",
        "reading_time": 4,
        "featured": True,
        "icon": "🍶",
        "date": "2026-11-25"
    },
    {
        "slug": "copper-tripeptide-1-ghk-cu-collagen",
        "title": "【青い美容液の正体】銅ペプチド（GHK-Cu）はレチノールを超えるハリ肌成分か？真皮コラーゲン産生と創傷治癒の科学",
        "category": "エイジング・再生医療",
        "tags": ["銅ペプチド", "GHK-Cu", "真皮コラーゲン", "エイジングケア", "青色セラム"],
        "summary": "鮮やかな青色をしたペプチド成分GHK-Cu。皮膚科領域の創傷治癒研究から生まれた強力なコラーゲン・エラスチン再構築作用と、レチノールのようなA反応を起こさない次世代リフトケアの秘密を解説。",
        "reading_time": 4,
        "featured": True,
        "icon": "💧",
        "date": "2026-11-26"
    },
    {
        "slug": "polyglutamic-acid-vs-hyaluronic-acid-hydration",
        "title": "【ヒアルロン酸の5倍保水】納豆のネバネバ成分『ポリグルタミン酸』がインナードライを根本解決するメカニズム",
        "category": "高保湿・水分保持",
        "tags": ["ポリグルタミン酸", "γ-PGA", "ヒアルロン酸比較", "インナードライ", "超保水"],
        "summary": "ヒアルロン酸の約5倍の保水力を誇るアミノ酸高分子『ポリグルタミン酸』。肌表面に潤いの通気膜を形成し、天然保湿因子（NMF）の自給力を高めるエビデンスを科学的に整理。",
        "reading_time": 4,
        "featured": False,
        "icon": "🌊",
        "date": "2026-11-27"
    },
    {
        "slug": "ectoin-extremolyte-skinbarrier-uv",
        "title": "【砂漠の極限微生物から発見】細胞保護成分『エクトイン』の驚異的バリア補修力！乾燥と紫外線刺激に負けない次世代保水",
        "category": "肌バリア・極限保水",
        "tags": ["エクトイン", "細胞保護アミノ酸", "紫外線ストレス", "敏感肌バリア"],
        "summary": "高塩分・強紫外線という砂漠の過酷環境を生き抜く好塩菌から発見された環状アミノ酸『エクトイン』。細胞を取り巻く水分子を強固に結束させるハイドロコンプレックス作用を解明。",
        "reading_time": 4,
        "featured": True,
        "icon": "🏜️",
        "date": "2026-11-28"
    },
    {
        "slug": "zinc-pca-sebum-pore-minimizer",
        "title": "【イチゴ鼻・過剰皮脂を根本抑制】亜鉛PCA（ピロリドンカルボン酸亜鉛）が開き毛穴の酸化アブラを食い止める理由",
        "category": "皮脂抑制・毛穴",
        "tags": ["亜鉛PCA", "皮脂抑制", "酸化皮脂ケア", "すり鉢毛穴", "アブラ浮き"],
        "summary": "5αリダクターゼを阻害して皮脂の過剰分泌をストップさせる亜鉛PCA。テカリを抑えながらNMF成分PCAで肌を乾燥させない、脂性肌・インナードライ両対応の神成分を解説。",
        "reading_time": 4,
        "featured": False,
        "icon": "🧪",
        "date": "2026-11-29"
    },
    {
        "slug": "kojic-acid-melanin-tyrosinase",
        "title": "【酒蔵の杜氏の手はなぜ白い？】伝統の美白有効成分『コウジ酸』の恐るべき糖化抑制力とデパコス級プチプラの真実",
        "category": "美白・透明感",
        "tags": ["コウジ酸", "美白有効成分", "糖化くすみ", "チロシナーゼ阻害"],
        "summary": "酒造りの職人の手が白く美しいことから発見された厚労省承認成分『コウジ酸』。メラニン生成の黒化酵素チロシナーゼから銅イオンを奪い取って無力化する独自のキレート作用と黄ぐすみ予防をイケロが解説します。",
        "reading_time": 4,
        "featured": True,
        "icon": "🍶"
    },
    {
        "slug": "arbutin-alpha-beta-whitening-truth",
        "title": "【アルブチンの落とし穴】α（アルファ）とβ（ベタ）で効果が10倍違う？！美白プチプラ化粧品で失敗しない選び方を科学解説",
        "category": "美白・くすみ対策",
        "tags": ["アルブチン", "α-アルブチン", "ハイドロキノン誘導体", "プチプラ美白"],
        "summary": "コケモモや梨に含まれる美白成分アルブチン。実はパッケージの表記で『α-アルブチン』と一般的な『アルブチン（β型）』ではチロシナーゼ阻害活性に約10倍の差があります。科学的に賢い選び方を白キツネが指南します。",
        "reading_time": 4,
        "featured": False,
        "icon": "🍇"
    },
    {
        "slug": "ceramide-eop-np-ap-skinbarrier",
        "title": "【セラミドの数字・英語で騙されるな】EOP・NP・AP・ヒト型セラミドの違いを全解剖！乾燥肌が1回で潤う処方バランス",
        "category": "高保湿・バリア機能",
        "tags": ["ヒト型セラミド", "セラミドNP", "セラミドEOP", "ラメラ構造修復"],
        "summary": "『セラミド配合』と書いてあっても、植物性・疑似・ヒト型で保湿力は天と地ほど違います。人間の肌と完全に同じ立体構造を持つヒト型セラミド（EOP, NP, AP）の役割分担と、最もバリア機能が高まる黄金比をイケロが解説。",
        "reading_time": 4,
        "featured": True,
        "icon": "🛡️"
    },
    {
        "slug": "rice-power-no11-moisture-barrier",
        "title": "【唯一の水分保持能改善】ライスパワーNo.11はなぜ化粧品で唯一『肌の水分を増やす』と言えるのか？医薬部外品の真実",
        "category": "水分保持能改善",
        "tags": ["ライスパワーNo.11", "水分保持能改善", "自活保水", "医薬部外品認可"],
        "summary": "日本の薬事法（薬機法）において、唯一『皮膚水分保持能の改善』という効能表現が認可された成分ライスパワーNo.11。外から水分を与えるのではなく、肌自らがセラミドを産生する画期的な仕組みを白キツネが解き明かします。",
        "reading_time": 4,
        "featured": True,
        "icon": "🌾"
    },
    {
        "slug": "glycolic-acid-vs-salicylic-acid-peeling",
        "title": "【AHA vs BHA】グリコール酸とサリチル酸はどっちを選ぶべき？毛穴の黒ずみと角質肥厚を分ける『脂溶性・水溶性』の壁",
        "category": "角質ケア・毛穴",
        "tags": ["グリコール酸", "サリチル酸", "AHA", "BHA", "角質ピーリング"],
        "summary": "肌のゴワつきやくすみを一掃するピーリング成分。水溶性のAHA（グリコール酸・乳酸）と脂溶性のBHA（サリチル酸）の浸透ルートの違い、肌質別の最適な選び方をイケロが科学的に整理します。",
        "reading_time": 4,
        "featured": False,
        "icon": "🧪"
    },
    {
        "slug": "centella-asiatica-cica-madecassoside",
        "title": "【CICAの真実】トラの傷を癒した薬草『ツボクサエキス』はなぜ赤み鎮静に効くのか？マデカッソシド高純度処方の見極め方",
        "category": "肌荒れ鎮静",
        "tags": ["CICA", "ツボクサエキス", "マデカッソシド", "赤み鎮静", "敏感肌"],
        "summary": "韓国コスメから世界中で定番化した『CICA（シカ）』。全成分表示にただツボクサエキスと書かれただけの薄い商品と、有効純分（マデカッソシド・アシアチコシド）が定量配合された本物を見抜く方法をイケロが伝授します。",
        "reading_time": 4,
        "featured": True,
        "icon": "🌿"
    },
    {
        "slug": "idebenone-ubiquinone-coq10-antioxidant",
        "title": "【コエンザイムQ10の4倍】米国皮膚科学会が認めた最強の抗酸化成分『イデベノン』！オレンジの美容液がたるみを食い止める理由",
        "category": "抗酸化・エイジング",
        "tags": ["イデベノン", "抗酸化最高峰", "たるみ毛穴", "コエンザイムQ10誘導体"],
        "summary": "酸化ストレスから肌細胞を守る抗酸化スコア（EPF）において、ビタミンC・E、コエンザイムQ10、αリポ酸を抜き去り世界最高評価を獲得した『イデベノン』。鮮やかな濃黄色セラムの科学的効果を解説。",
        "reading_time": 4,
        "featured": True,
        "icon": "⚡"
    },
    {
        "slug": "pdrn-salmon-dna-skin-regeneration",
        "title": "【サーモン注射の成分PDRN】韓国皮膚科の肌再生DNA『ポリデオキシリボヌクレオチド』は塗るだけで毛穴とハリに効くのか？",
        "category": "肌再生・エイジングケア",
        "tags": ["PDRN", "サーモン注射", "リジュラン成分", "肌再生", "ハリ毛穴"],
        "summary": "美容医療のサーモン注射（リジュラン）の主成分として知られるPDRN。魚類のDNA断片が線維芽細胞のアデノシンA2A受容体を刺激し、真皮コラーゲンやエラスチンの自己産生を促す科学的エビデンスを白キツネが解説します。",
        "reading_time": 4,
        "featured": True,
        "icon": "🧬",
        "date": "2026-11-29"
    },
    {
        "slug": "exosome-stem-cell-cellular-repair",
        "title": "【次世代エクソソームの真実】幹細胞が分泌する情報伝達カプセル『エクソソーム』の細胞修復力とプチプラコスメの見極め方",
        "category": "幹細胞サイエンス・細胞修復",
        "tags": ["エクソソーム", "幹細胞培養液", "細胞修復", "エイジングケア", "科学解説"],
        "summary": "細胞間のメッセージ伝達物質として皮膚科学界で注目を集めるエクソソーム。ナノサイズの小胞が角質深部へ成長因子やマイクロRNAを届ける仕組みと、失活させない抽出・安定化技術をクリアした本物の選び方を解説。",
        "reading_time": 4,
        "featured": True,
        "icon": "🧪",
        "date": "2026-11-29"
    }
]


def generate_default_markdown(item):
    tags_str = ", ".join(item.get("tags", ["スキンケア", "成分解析"]))
    cat = item.get("category", "成分解析")
    return f"""# {item['title']}

{item['summary']}

---

## 1. 科学的根拠（エビデンス）と成分メカニズム

美容成分の真の実力は、広告コピーではなく分子構造と作用機序で決まります。
当ラボの専門調査に基づき、{cat}における従来の一般的なスキンケア処方とイケロが厳選する名品の違いを比較検証します。

| 比較項目 | 一般的な市販品・旧処方 | イケロ推奨・最新サイエンス処方 | 科学的な判定 |
| :--- | :--- | :--- | :--- |
| **主成分の純度・配合設計** | 微量配合または安定化不十分 | 高純度・最適pH・浸透設計（{tags_str}） | **成分本来の力を最大化** |
| **肌への刺激と相性** | 合成香料・着色料で肌負担 | 敏感肌パッチテスト済み・無添加処方 | **毎日の継続使用に安心** |
| **コストパフォーマンス** | ブランド広告費が価格の大半 | 原料・処方に費用を集中 | **圧倒的な費用対効果** |

---

## 2. 知恵の白キツネ・イケロが教える「失敗しない活用ルール」3選

1. **裏面（全成分表示）の有効成分記載位置を確認する:**
   化粧品は配合量が多い順に記載されます（医薬部外品は有効成分欄をチェック）。主役成分（{tags_str}）が上位にある本物を選びましょう。
2. **肌のターンオーバー（28日〜45日）を見据えて継続する:**
   皮膚細胞が生まれ変わる前に次々と化粧品を変えても効果は実感できません。最低1ヶ月は同処方をじっくりテストしてください。
3. **ライン使いにこだわらず、必要な成分をピンポイントで補う:**
   すべてのアイテムを同一高級ブランドで揃える必要はありません。美容液や化粧水など、重要ステップだけ高品質プチプラを取り入れるのが賢い選択です🦊✨
"""


def get_available_gemini_models(api_key):
    """APIキーで利用可能なモデル一覧を動的に取得（バージョン移行に永久自動適応）"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "IkeroBot/2.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = []
            for m in data.get("models", []):
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods:
                    models.append(name)
            # Flashモデルを優先ソート（非テキストモデル除外＋現行最新モデル優先）
            exclude_kw = ("tts", "image", "audio", "vision", "embedding", "aqa", "imagen", "robotics", "computer-use")
            text_models = [m for m in models if not any(x in m.lower() for x in exclude_kw)]
            flash_models = [m for m in text_models if "flash" in m.lower()]
            def flash_priority(m_name):
                ml = m_name.lower()
                if ml == "gemini-flash-latest": return 0
                if ml == "gemini-flash-lite-latest": return 1
                if "3" in ml and "flash" in ml and "lite" not in ml: return 2
                if "3" in ml and "flash" in ml: return 3
                if "flash" in ml and "2.5" not in ml and "2.0" not in ml and "1.5" not in ml: return 4
                return 5
            flash_models.sort(key=flash_priority)
            other_models = [m for m in text_models if "flash" not in m.lower()]
            if flash_models or other_models:
                return flash_models + other_models
    except Exception as e:
        print(f"ℹ️ [Store 2] 利用可能モデル一覧の動的取得スキップ: {e}")
    return [
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
        "gemini-3-flash-preview",
    ]


def call_gemini_api(prompt, api_key):
    """Gemini API を呼び出してJSONオブジェクトを取得"""
    models = get_available_gemini_models(api_key)
    print(f"📋 [Store 2: イケロ] Gemini API 検出モデル候補: {models[:5]}")
    for model in models[:6]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.7
            }
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            print(f"🤖 [Store 2: イケロ] Gemini API ({model}) にコスメ専門記事の生成をリクエスト中...")
            with urllib.request.urlopen(req, timeout=45) as resp:
                res_body = resp.read().decode("utf-8")
                res_json = json.loads(res_body)
                content_text = res_json["candidates"][0]["content"]["parts"][0]["text"].strip()
                if content_text.startswith("```"):
                    content_text = re.sub(r"^```[a-zA-Z]*\n?", "", content_text)
                    content_text = re.sub(r"\n?```$", "", content_text)
                parsed = json.loads(content_text.strip())
                print(f"✅ [Store 2: イケロ] Gemini API ({model}) から高品質コスメ記事の生成に成功しました！")
                return parsed
        except urllib.error.HTTPError as e:
            err_msg = e.read().decode("utf-8", errors="ignore")
            print(f"⚠️ [Store 2: イケロ] Gemini API ({model}) HTTPエラー {e.code}: {err_msg[:120]}")
        except Exception as e:
            print(f"⚠️ [Store 2: イケロ] Gemini API ({model}) 呼び出し失敗: {e}")
        time.sleep(1)
    return None



def extract_ingredient_key(text: str) -> str:
    """記事タイトル・スラッグから主要成分キーを抽出し、同一成分の重複量産を防止する"""
    t = (text or "").lower()
    mapping = [
        ("azelaic", ["azelaic", "アゼライン酸"]),
        ("ectoin", ["ectoin", "エクトイン"]),
        ("ceramide", ["ceramide", "セラミド"]),
        ("fulvic", ["fulvic", "フルボ酸"]),
        ("ferulic", ["ferulic", "フェルラ酸"]),
        ("copper-peptide", ["copper", "ghk-cu", "銅ペプチド", "トリペプチド-1銅"]),
        ("resveratrol", ["resveratrol", "レスベラトロール"]),
        ("idebenone", ["idebenone", "イデベノン"]),
        ("glutathione", ["glutathione", "グルタチオン"]),
        ("glycylglycine", ["glycylglycine", "グリシルグリシン"]),
        ("cica", ["cica", "centella", "madecassoside", "マデカッソシド", "ツボクサ"]),
        ("bakuchiol", ["bakuchiol", "バクチオール"]),
        ("carnosine", ["carnosine", "カルノシン"]),
        ("exosome", ["exosome", "エクソソーム"]),
        ("niacinamide", ["niacinamide", "ナイアシンアミド"]),
        ("tranexamic", ["tranexamic", "トラネキサム酸"]),
        ("kojic", ["kojic", "コウジ酸"]),
        ("pdrn", ["pdrn", "サーモン"]),
        ("retinol", ["retinol", "レチノール"]),
        ("arbutin", ["arbutin", "アルブチン"]),
        ("panthenol", ["panthenol", "パンテノール"]),
        ("heparin", ["heparin", "ヘパリン"]),
        ("astaxanthin", ["astaxanthin", "アスタキサンチン"]),
        ("polyglutamic", ["polyglutamic", "ポリグルタミン酸"]),
        ("silymarin", ["silymarin", "シリマリン"]),
        ("melatonin", ["melatonin", "メラトニン"]),
        ("proxylane", ["proxylane", "プロキシレン"]),
        ("placenta", ["placenta", "プラセンタ"]),
        ("ubiquinone", ["ubiquinone", "coq10", "コエンザイム"]),
        ("succinic", ["succinic", "コハク酸"]),
        ("gluconolactone", ["gluconolactone", "グルコノラクトン"]),
        ("glycyrrhizic", ["glycyrrhizic", "グリチルリチン酸"]),
        ("squalane", ["squalane", "スクワラン"]),
        ("caffeine", ["caffeine", "カフェイン"]),
        ("tocopherol", ["tocopherol", "ビタミンe", "トコフェロール"]),
        ("fullerene", ["fullerene", "フラーレン"]),
        ("urea", ["urea", "尿素"]),
        ("amino-acid", ["amino", "pca-na", "アミノ酸", "nmf"]),
        ("chamomilla", ["chamomilla", "カモミラet"]),
        ("4msk", ["4msk", "メトキシサリチル酸"]),
        ("rucinol", ["rucinol", "ルシノール"]),
        ("ellagic", ["ellagic", "エラグ酸"]),
        ("vitamin-k", ["vitamin-k", "ビタミンk"]),
        ("mandelic", ["mandelic", "マンデル酸"]),
        ("lactic", ["lactic", "乳酸"]),
        ("adenosine", ["adenosine", "アデノシン"]),
        ("beta-glucan", ["beta-glucan", "β-グルカン", "ベータグルカン"]),
        ("tremella", ["tremella", "シロキクラゲ"]),
        ("allantoin", ["allantoin", "アラントイン"]),
        ("bisabolol", ["bisabolol", "ビサボロール"]),
        ("ectoine", ["ectoine", "エクトイン"]),
        ("hyaluronic", ["hyaluronic", "ヒアルロン酸"]),
        ("uv-filter", ["紫外線吸収剤", "散乱剤", "uv-filter", "酸化亜鉛", "酸化チタン"]),
        ("salicylic", ["salicylic", "サリチル酸", "bha"]),
        ("glycolic", ["glycolic", "グリコール酸", "aha"]),
        ("azelaic", ["azelaic", "アゼライン酸"]),
        ("ceramide", ["ceramide", "セラミド", "スフィンゴ脂質"]),
        ("vitc", ["vitamin-c", "ビタミンc", "アスコルビル", "apps"]),
        ("egf", ["egf", "fgf", "成長因子"]),
        ("sulfur", ["sulfur", "イオウ", "硫黄"]),
        ("zinc", ["zinc", "亜鉛", "pca亜鉛"]),
        ("rice-power", ["ライスパワー", "rice-power"]),
        ("shea-butter", ["シア脂", "シアバター", "shea-butter"]),
        ("jojoba", ["ホホバ", "jojoba"]),
        ("petrolatum", ["ワセリン", "petrolatum"]),
        ("glycerin", ["グリセリン", "glycerin"]),
    ]
    for key, kws in mapping:
        if any(k in t for k in kws):
            return key
    return ""


FRESH_COSME_SEEDS = [
    ("tocopherol", "ビタミンE誘導体（トコフェロール）の酸化ケアと肌荒れ予防処方"),
    ("fullerene", "フラーレンのラジカルスポンジ特性と高配合マークの見分け方"),
    ("urea", "尿素（10%・20%配合）の角質柔軟メカニズムと顔・ボディの使い分け"),
    ("amino-acid", "天然保湿因子（NMF・アミノ酸・PCA-Na）が角質層の水分保持を支える仕組み"),
    ("chamomilla", "医薬部外品有効成分「カモミラET」のメラニン生成抑制アプローチ"),
    ("4msk", "資生堂系で知られる美白有効成分「4MSK」の角層ターンオーバー着目設計"),
    ("rucinol", "美白有効成分「ルシノール」とチロシナーゼへのアプローチ解説"),
    ("ellagic", "ポリフェノール由来成分「エラグ酸」の処方上の特徴と選び方"),
    ("mandelic", "分子が大きく穏やかに働く角質ケア成分「マンデル酸」の使い方"),
    ("lactic", "保湿とマイルドな角質ケアを両立する「乳酸（AHA）」の濃度目安"),
    ("adenosine", "肌ハリ・キメケアで注目される「アデノシン」の処方と併用相性"),
    ("beta-glucan", "乾燥敏感肌に寄り添う多糖体「β-グルカン」のうるおい保持力"),
    ("tremella", "ヒアルロン酸と比較される植物由来保湿成分「シロキクラゲ多糖体」"),
    ("allantoin", "ゆらぎ肌の肌荒れ予防で定番の「アラントイン」とグリチルリチン酸の違い"),
    ("bisabolol", "カモミール由来の整肌成分「ビサボロール」が敏感肌コスメに選ばれる理由"),
    ("ectoine", "乾燥・外気ストレスから角質層を守るアミノ酸誘導体「エクトイン」"),
    ("uv-filter", "紫外線吸収剤と紫外線散乱剤（ノンケミカル）の処方バランスと落としやすさ"),
    ("rice-power", "水分保持能の改善で承認される「ライスパワーNo.11」の仕組みと選び方"),
    ("jojoba", "皮脂に近いワックスエステル構造を持つ「ホホバオイル」の酸化しにくさ"),
    ("petrolatum", "白色ワセリンとサンホワイトの精製度の違いと保湿の蓋としての使い方"),
    ("glycerin", "グリセリンフリーが注目される背景と、グリセリンの本来の高保湿力"),
    ("zinc", "皮脂テカリ・毛穴バランスを整える「PCA亜鉛」配合化粧水の選び方"),
]


ARTICLE_STYLES = [
    {
        "id": "drugstore_patrol",
        "name": "ドラッグストア裏面パトロール雑談型",
        "opening": "最近ドラッグストアやバラエティショップの棚を見ていて、成分表示の裏面からふと気づいた雑談から自然に切り出す（『こんにちは！コスメ成分ラボ研究員のイケロです』の定型挨拶は禁止）。",
        "structure": "見出しは3つ前後、自由な会話調タイトルにする（例：『棚の前で立ち止まったワケ』『実は剤型で役割がガラッと変わる』『手持ちのコスメにどう足す？』）。比較表は入れても入れなくてもよい。",
    },
    {
        "id": "dosage_form_watch",
        "name": "剤型別・市販品の配合傾向ウォッチ型",
        "opening": "『同じ成分でも、化粧水に入っているときとシャンプーやクリームに入っているときで狙いが違うんです』という化粧品処方オタクならではの視点から導入する。",
        "structure": "化粧水・美容液・クリーム・シャンプーなど剤型ごとの使われ方と実在市販品の例を軸に構成し、見出しも剤型ベースで自由に組み立てる。",
    },
    {
        "id": "reader_qa",
        "name": "読者の素朴な疑問Q&A対話型",
        "opening": "読者からよく寄せられる素朴な疑問（例：『〇〇って敏感肌でも使えるの？』『他の定番成分と何が違うの？』）を冒頭に置き、それに優しく答える会話調で始める。",
        "structure": "Q1・Q2・Q3のような疑問解消スタイル、または見出しを問いかけ形式（『〜って本当？』『どこを見ればいい？』）にして読みやすく展開する。",
    },
    {
        "id": "myth_busting_essay",
        "name": "思い込みほどき＆処方エッセイ型",
        "opening": "SNSや広告でよく見かけるイメージと、実際の処方現場での立ち位置のギャップを、穏やかなエッセイ調でほどいていく導入にする。",
        "structure": "体験談・コラム風の自然な段落を中心に構成し、箇条書き3選テンプレは使わずストーリーの流れで解説する。",
    },
    {
        "id": "scene_routine",
        "name": "季節・肌悩みシーン別の使い分け実践型",
        "opening": "朝のメイク前・夜の保湿・季節の変わり目など、読者の具体的な生活シーンを描写してから、その場面で光る成分として紹介する。",
        "structure": "『こんな日に選びたい』『避けたい組み合わせや注意点』『市販品で見かける代表アイテム』など実用的な見出し構成にする。",
    },
    {
        "id": "ingredient_deep_dive",
        "name": "成分の成り立ち＆相性マッピング型",
        "opening": "この成分がどんな由来・歴史で化粧品に使われるようになったのか、ちょっとした豆知識（トリビア）から知的好奇心をくすぐる書き出しにする。",
        "structure": "成分のプロフィール・相性の良い組み合わせ・市販化粧品でのリアルな採用例をわかりやすく整理する。",
    },
]


def call_gemini_grounded_search(prompt, api_key):
    """Gemini API（Google検索グラウンディング有効）で実在する市販化粧品を調査"""
    models = get_available_gemini_models(api_key)
    for model in models[:4]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.2},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                res_json = json.loads(resp.read().decode("utf-8"))
                parts = res_json["candidates"][0]["content"].get("parts", [])
                text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
                if text:
                    return text
        except Exception as e:
            print(f"ℹ️ [Store 2 Grounded Search] {model} スキップ: {e}")
        time.sleep(0.5)
    return ""


def research_dosage_products(ingredient_topic, api_key):
    """Google検索グラウンディングを用いて、着目成分が実際に配合された市販化粧品を剤型別に2〜3品調査"""
    search_prompt = f"""あなたは化粧品処方・全成分表示のリサーチャーです。
次のテーマ・成分について、Google検索（Cosmetic-Info.jp、メーカー公式の全成分表示ページ、@cosme等）を使って調査し、
**その成分（化粧品表示名称または医薬部外品有効成分）が実際に全成分表示へ配合されている実在の市販化粧品**を、できるだけ**異なる剤型**（例：化粧水、美容液、クリーム・乳液、シャンプー、ハンドクリーム、シートマスク等）から2〜3品見つけてください。

対象テーマ: {ingredient_topic}

【厳守ルール】
- 架空の商品名や、その成分が入っている確証のない商品は絶対に挙げないでください。
- 確かな実在市販品が1〜3品見つかった場合のみリストに含め、見つからなければ空配列 `[]` にしてください。
- 出力は必ず以下のJSONブロックのみを返してください：
```json
{{
  "ingredient_display_name": "日本の化粧品全成分表示名称（例: シロキクラゲ多糖体, ビサボロール, PCA亜鉛）",
  "matched_products": [
    {{
      "dosage_form": "剤型（例: 化粧水 / 美容液 / クリーム / シャンプー / ハンドクリーム）",
      "product_name": "実在する正確な商品名",
      "brand": "メーカー・ブランド名",
      "note": "この剤型・商品でその成分がどう活かされているか（35〜70文字）",
      "search_keyword": "Amazonや楽天で検索しやすいブランド名＋商品名",
      "show_affiliate": true
    }}
  ]
}}
```
"""
    raw = call_gemini_grounded_search(search_prompt, api_key)
    if not raw:
        return "", []
    try:
        m = re.search(r"```json\s*(\{.*?\})\s*```", raw, re.DOTALL)
        json_str = m.group(1) if m else raw[raw.find("{"):raw.rfind("}") + 1]
        data = json.loads(json_str)
        disp = (data.get("ingredient_display_name") or "").strip()
        prods = data.get("matched_products") or []
        clean_prods = []
        for p in prods[:3]:
            if isinstance(p, dict) and (p.get("product_name") or "").strip():
                clean_prods.append({
                    "dosage_form": (p.get("dosage_form") or "スキンケア").strip(),
                    "product_name": (p.get("product_name") or "").strip(),
                    "brand": (p.get("brand") or "").strip(),
                    "note": (p.get("note") or "").strip(),
                    "search_keyword": (p.get("search_keyword") or f"{p.get('brand', '')} {p.get('product_name', '')}").strip(),
                    "show_affiliate": bool(p.get("show_affiliate", True)),
                })
        print(f"🔎 [Store 2 実在市販品リサーチ] 表示名称='{disp}' / 剤型別ヒット={len(clean_prods)}件")
        return disp, clean_prods
    except Exception as e:
        print(f"ℹ️ [Store 2 実在市販品リサーチ] JSON解析スキップ: {e}")
        return "", []


def generate_article_with_gemini(existing_titles, existing_slugs, seen_ingredients, api_key, style_index=0):
    """Gemini APIを活用して、脱定型＆人間味のあるコスメ科学記事＋剤型別の実在市販品紹介＋個別X投稿文を生成"""
    all_titles_str = "\n".join([f"- {t}" for t in existing_titles])
    fresh_list = [desc for k, desc in FRESH_COSME_SEEDS if k not in seen_ingredients]
    target_seed = fresh_list[0] if fresh_list else "既存一覧に一度も登場していない実在の化粧品成分・処方設計"
    fresh_str = "\n".join([f"- {d}" for d in fresh_list[:8]]) if fresh_list else f"- {target_seed}"

    # 1. 執筆スタイルを毎回ローテーション（脱テンプレ・人間味アップ）
    style = ARTICLE_STYLES[style_index % len(ARTICLE_STYLES)]

    # 2. 実在する市販化粧品（剤型別2〜3品）をGoogle検索グラウンディングで事前リサーチ
    ingredient_display_name, matched_products = research_dosage_products(target_seed, api_key)
    if matched_products:
        products_brief = "\n".join([
            f"- 【{p['dosage_form']}】{p['product_name']}（{p['brand']}）: {p['note']}"
            for p in matched_products
        ])
        products_instruction = f"""以下の実在する市販化粧品（全成分表示ベースで調査済み・剤型別）を記事本文の中で自然に2〜3品紹介してください。
（「化粧水では〇〇、シャンプーでは△△、クリームでは□□のように、実はいろんな剤型で使われているんです」という自然な語り口がベストです）
--- 実在市販品の配合例（表示名称: {ingredient_display_name}） ---
{products_brief}
--------------------
※ここに載っていない架空の商品名は絶対に創作しないでください。"""
    else:
        products_instruction = """実在する市販品の確かな一致が未確認のため、無理に特定の商品名やアフィリエイト商品を挙げないでください。
代わりに「化粧水・クリーム・美容液・シャンプーなど、どんな剤型に配合されやすいか」と「パッケージ裏面の全成分表示や Cosmetic-Info.jp での探し方」を誠実に解説してください。"""

    strategy_block = ""
    try:
        import sys as _sys
        _repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if _repo_root not in _sys.path:
            _sys.path.insert(0, _repo_root)
        from analytics_strategy.strategy_loader import get_strategy_prompt_block
        strategy_block = get_strategy_prompt_block("store2_ikero", lang="ja")
    except Exception:
        strategy_block = ""

    prompt = f"""あなたはコスメ成分ラボのメインキャラクター「知恵の白キツネ研究員・イケロ」🦊です。
【重要注意】あなたは「白キツネ（白狐）」です。絶対にフクロウや鳥にしないでください。語尾や口調は穏やかで知性的、まるでコスメ成分オタクの友人が楽しく語ってくれるような**人間味のあるスタイル**にしてください（🦊✨は記事全体で1〜2回まで、多用しない）。

今回は以下の**指定スタイル**で、毎回同じテンプレにならない生きたオリジナル記事を1件書いてください。

【今回の執筆スタイル（厳守・脱テンプレ）】
- スタイル名: {style['name']}
- 書き出しの方針: {style['opening']}
- 記事構成の方針: {style['structure']}
- 🚫 以下の使い古した定型文・定型見出しは**使用禁止**：
  - 「こんにちは！コスメ成分ラボ研究員のイケロです」
  - 「## 1. 科学的根拠（エビデンス）と成分メカニズム」
  - 「## 2. 知恵の白キツネ・イケロが教える『失敗しない選び方』3選」

【今回の主役テーマ（最優先候補）】
- {target_seed}
（もし既存記事と被る場合は、以下の未執筆候補または一覧にない別の実在成分から1つ選んでください）
{fresh_str}

【市販化粧品の紹介ルール（整合性100%重視）】
{products_instruction}
{strategy_block}
【絶対厳守ルール（重複完全禁止・薬機法＆AdSense準拠）】
1. 【成分重複の絶対禁止】以下の「全既存記事一覧（{len(existing_titles)}件）」にすでに登場している主成分は絶対に選ばないでください！切り口を変えた再執筆も禁止です。
--- 全既存記事一覧（すべて除外対象） ---
{all_titles_str}
--------------------
2. 【薬機法・YMYL安全表現＆ボット臭排除】
   - 以下のNG表現はタイトル・本文・X投稿文のすべてで使用禁止：「治る」「根絶」「特効薬」「皮膚科不要」「若返り」「細胞を修復・強制生成・強制起動」「騙されるな」「捨てろ」「闇」「絶対」「知らなきゃ一生損」「衝撃」。
   - 化粧品の作用範囲は「角質層まで」「保湿」「キメを整える」「乾燥による小じわを目立たなくする」「年齢に応じたエイジングケア」など誠実な表現にしてください。
3. 【人間味のあるオリジナルX投稿文（脱テンプレ）】
   - `x_post_text`: 固定テンプレは一切禁止。コスメ好きの人間がふと気づいたことを語る自然な日本語（95〜135文字、URLなし、ハッシュタグは0〜1個まで）。
   - `x_reply_text`: 記事の内容に合わせた自然な1文（25〜55文字、URLなし）。
4. 本文（markdown_content）は **1,800〜2,600文字程度** の読み応えあるオリジナル構成にしてください。
5. 出力は必ず以下のJSONスキーマに従った単一のJSONオブジェクトのみで返してください。

【出力JSONフォーマット】
{{
  "slug": "英数字ハイフンのみのユニークなスラッグ（例: tocopherol-vitamin-e-barrier-science）",
  "ingredient_display_name": "日本の化粧品表示名称（例: {ingredient_display_name or 'トコフェロール'}）",
  "title": "誠実で読みたくなる見出し（30〜48文字・誇張禁止）",
  "category": "カテゴリ名（例: 美白・透明感, 毛穴・くすみ対策, エイジングケア, 高保湿・バリア機能, 肌荒れ予防, 角質ケア）",
  "tags": ["表示名称成分名", "悩みタグ", "スキンケア", "成分解析", "剤型チェック"],
  "summary": "要約（100〜170文字程度。記事のトーンに合わせた自然な紹介文）",
  "reading_time": 4,
  "featured": true,
  "icon": "成分に合った絵文字（例: 🍊, 💧, 🌿, 🛡️, 🧪, 🍶, ✨）",
  "contrast_top": "サムネ用フック（12〜20文字）",
  "contrast_bottom": "サムネ用要点（10〜18文字）",
  "contrast_sub": "サムネ用サブコピー（18〜32文字）",
  "x_post_text": "ボット臭ゼロ・人間味のある自然なX投稿文（95〜135文字・URLなし・ハッシュタグ0〜1個）",
  "x_reply_text": "URLの前に添える自然なひとこと（25〜55文字・URLなし）",
  "markdown_content": "# タイトル\\n\\n（指定スタイルに沿った自然な書き出し・独自の見出し構成・剤型別の実在商品紹介を含む本文）"
}}
"""
    res = call_gemini_api(prompt, api_key)
    if res and isinstance(res, dict):
        res["article_style"] = style["id"]
        if ingredient_display_name and not res.get("ingredient_display_name"):
            res["ingredient_display_name"] = ingredient_display_name
        if matched_products:
            res["matched_products"] = matched_products
    return res


def get_current_slot_store2(now_jst):
    total_min = now_jst.hour * 60 + now_jst.minute
    if 360 <= total_min < 570:  # 06:00 - 09:30 JST (07:30枠)
        return "slot1", "朝枠（07:30投稿）"
    elif 570 <= total_min < 720: # 09:30 - 12:00 JST (10:30枠)
        return "slot2", "午前枠（10:30投稿）"
    elif 720 <= total_min < 990: # 12:00 - 16:30 JST (12:45枠)
        return "slot3", "昼枠（12:45投稿）"
    elif 990 <= total_min < 1230: # 16:30 - 20:30 JST (18:30枠)
        return "slot4", "夕方枠（18:30投稿）"
    elif 1230 <= total_min: # 20:30 - 24:00 JST (21:30枠)
        return "slot5", "夜枠（21:30投稿）"
    return None, "時間帯外（深夜・早朝）"


def main():
    os.makedirs(ARTICLES_DIR, exist_ok=True)

    # 1. 既存記事を読み込み（重複を排除）
    existing_articles = []
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                existing_articles = json.load(f)
        except Exception:
            existing_articles = []

    seen_titles = set()
    seen_slugs = set()
    seen_ingredients = set()
    cleaned_articles = []

    for art in existing_articles:
        title = art.get("title")
        slug = art.get("slug")
        if title not in seen_titles and slug not in seen_slugs:
            seen_titles.add(title)
            seen_slugs.add(slug)
            ing_key = extract_ingredient_key(f"{slug} {title}")
            if ing_key:
                seen_ingredients.add(ing_key)
            cleaned_articles.append(art)

    now_jst = datetime.now(JST)
    cur_slot, slot_desc = get_current_slot_store2(now_jst)
    is_catchup = "--catchup" in sys.argv

    if "--force" not in sys.argv:
        today_articles = [a for a in cleaned_articles if a.get("date") == TODAY_STR]
        today_count = len(today_articles)
        if today_count >= 3:
            print(f"ℹ️ [Store 2] 本日 {TODAY_STR} の上限（3記事/日）に達しているためスキップします。")
            return
        today_slots = {a.get("slot") for a in today_articles if a.get("slot")}
        all_slots = ["slot1", "slot3", "slot4"]  # 朝(07:23)・昼(12:42)・夜(20:00) の1日3枠
        if is_catchup:
            total_min = now_jst.hour * 60 + now_jst.minute
            elapsed_slots = []
            if total_min >= 440: elapsed_slots.append("slot1")   # 07:20+
            if total_min >= 760: elapsed_slots.append("slot3")   # 12:40+
            if total_min >= 1195: elapsed_slots.append("slot4")  # 19:55+
            missing = [s for s in elapsed_slots if s not in today_slots]
            if not missing:
                print(f"ℹ️ [Store 2] キャッチアップ不要：本日 {TODAY_STR} の経過済み枠はすべて生成済みです。")
                return
            cur_slot = missing[0]
            slot_desc = f"残タスク消化枠 ({cur_slot})"
            print(f"🔄 [Store 2] 未消化スロット {cur_slot} を自動キャッチアップ生成します...")
        else:
            if not cur_slot:
                print(f"⏸️ [Store 2] 現在（{now_jst.strftime('%H:%M')} JST）は深夜・早朝のため生成をスキップします。")
                return
            if cur_slot not in all_slots:
                cur_slot = "slot1" if cur_slot == "slot2" else "slot4"
            if cur_slot in today_slots:
                idx = all_slots.index(cur_slot)
                earlier_missing = [s for s in all_slots[:idx] if s not in today_slots]
                if earlier_missing:
                    cur_slot = earlier_missing[0]
                    slot_desc = f"自動救済枠 ({cur_slot})"
                    print(f"🔄 [Store 2] 本日の未生成枠 {cur_slot} を自動救済します...")
                else:
                    print(f"ℹ️ [Store 2] 本日 {TODAY_STR} の {slot_desc} はすでに生成済みです。スキップします。")
                    return

    added_count = 0

    # 2. Gemini API連携によるAI新着記事生成（重複成分ブロック＋最大3回リトライ＋脱定型＋個別サムネ生成）
    if GEMINI_API_KEY:
        print("🚀 [Store 2: イケロ] Gemini API連携による脱定型・剤型別市販品リサーチ付きコスメ記事生成を開始します...")
        for attempt in range(3):
            try:
                style_idx = len(cleaned_articles) + attempt
                ai_article = generate_article_with_gemini(
                    list(seen_titles), list(seen_slugs), seen_ingredients, GEMINI_API_KEY, style_index=style_idx
                )
                if ai_article and isinstance(ai_article, dict):
                    slug = ai_article.get("slug") or f"cosme-science-{TODAY_STR}-{int(time.time())}"
                    slug = re.sub(r"[^a-zA-Z0-9\-]", "-", slug).strip("-").lower()
                    ai_article["slug"] = slug
                    title = (ai_article.get("title") or "").strip()
                    new_ing_key = extract_ingredient_key(f"{slug} {title}")

                    if new_ing_key and new_ing_key in seen_ingredients:
                        print(f"🛡️ [Store 2 重複成分ブロック attempt {attempt + 1}] '{new_ing_key}' は既存記事と重複するためリトライします: {title}")
                        continue
                    if title and title not in seen_titles and slug not in seen_slugs:
                        if "date" not in ai_article or not ai_article["date"]:
                            ai_article["date"] = TODAY_STR
                        ai_article["slot"] = cur_slot or "slot1"
                        if "reading_time" not in ai_article:
                            ai_article["reading_time"] = 4
                        if "featured" not in ai_article:
                            ai_article["featured"] = True
                        if "icon" not in ai_article:
                            ai_article["icon"] = "🧪"
                        if ai_article.get("x_post_text"):
                            ai_article["x_post_text"] = re.sub(r"https?://\S+", "", str(ai_article["x_post_text"])).strip()

                        md_content = ai_article.pop("markdown_content", None)
                        if not md_content or len(md_content.strip()) < 50:
                            md_content = generate_default_markdown(ai_article)

                        md_path = os.path.join(ARTICLES_DIR, f"{slug}.md")
                        with open(md_path, "w", encoding="utf-8") as mf:
                            mf.write(md_content)

                        # 記事ごとにトーンが異なるマルチテーマ・サムネイルを自動生成
                        try:
                            if SCRIPT_DIR not in sys.path:
                                sys.path.insert(0, SCRIPT_DIR)
                            from generate_thumbnail import generate_article_thumbnail
                            thumb_out = os.path.join(PROJECT_ROOT, "assets", f"thumb_{slug}.jpg")
                            generate_article_thumbnail(ai_article, output_path=thumb_out, theme_index=len(cleaned_articles))
                            ai_article["image"] = f"/assets/thumb_{slug}.jpg"
                        except Exception as te:
                            print(f"⚠️ [Store 2] 個別サムネイル自動生成スキップ: {te}")

                        seen_titles.add(title)
                        seen_slugs.add(slug)
                        if new_ing_key:
                            seen_ingredients.add(new_ing_key)
                        cleaned_articles.insert(0, ai_article)
                        added_count += 1
                        print(f"✨ [Store 2 Gemini AI新着記事生成成功] {title[:36]}... (Slug: {slug}, Slot: {ai_article['slot']})")
                        break
            except Exception as e:
                print(f"⚠️ [Store 2] Gemini API記事生成中に例外発生 (attempt {attempt + 1}): {e}")

    # 3. フォールバック（厳格な重複成分ブロック付き）
    if added_count == 0:
        if not GEMINI_API_KEY:
            print("ℹ️ GEMINI_API_KEY が未設定のため、未執筆テーマプールからのフォールバック追加を確認します。")
        for topic in STORE2_TOPIC_POOL:
            t_ing = extract_ingredient_key(f"{topic.get('slug', '')} {topic.get('title', '')}")
            if t_ing and t_ing in seen_ingredients:
                continue
            if topic["title"] not in seen_titles and topic["slug"] not in seen_slugs:
                topic_date = topic.get("date", TODAY_STR)
                if topic_date > TODAY_STR:
                    continue

                new_item = dict(topic)
                if "date" not in new_item or not new_item["date"]:
                    new_item["date"] = TODAY_STR
                new_item["slot"] = cur_slot or "slot1"

                # Markdownファイルの存在確認・作成
                md_path = os.path.join(ARTICLES_DIR, f"{new_item['slug']}.md")
                if not os.path.exists(md_path):
                    with open(md_path, "w", encoding="utf-8") as mf:
                        mf.write(generate_default_markdown(new_item))

                seen_titles.add(new_item["title"])
                seen_slugs.add(new_item["slug"])
                cleaned_articles.append(new_item)
                added_count += 1
                print(f"✨ [Store 2 フォールバック記事追加] ({new_item['date']}) {new_item['title'][:32]}...")
                break

    # 4. 日付降順・同日内はスロット昇順（slot1〜slot5）でソートして保存
    slot_order = {"slot1": 1, "slot2": 2, "slot3": 3, "slot4": 4, "slot5": 5}
    cleaned_articles = sorted(
        cleaned_articles,
        key=lambda x: (x.get("date", "2026-11-09"), -slot_order.get(x.get("slot"), 99)),
        reverse=True
    )

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(cleaned_articles, f, ensure_ascii=False, indent=2)

    print(f"🎉 Store 2 (イケロ) 記事更新完了: 全{len(cleaned_articles)}記事（新規追加: {added_count}件, 重複タイトル・スラッグ: 0件）")


if __name__ == "__main__":
    main()

