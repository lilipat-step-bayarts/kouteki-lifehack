#!/usr/bin/env python3
"""
オニゴンの夜更かしラボ (3号店) 記事自動生成・蓄積スクリプト
・既存の初期5記事＋新人デビュー特集・VR特集を維持しつつ、日次新着記事を自動追加
・DMM / FANZA アフィリエイト審査基準および著作権・薬機法・公序良俗を遵守した健全なレビュー構成
"""

import json
import os
import urllib.parse
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
ARTICLES_DIR = os.path.join(PROJECT_ROOT, "articles")
JSON_PATH = os.path.join(ARTICLES_DIR, "articles.json")

JST = timezone(timedelta(hours=9))
TODAY_STR = datetime.now(JST).strftime("%Y-%m-%d")

INITIAL_ARTICLES_DATA = [
    {
        "meta": {
            "slug": "newcomer-debut-spotlight-2026",
            "title": "【2026年最新】大型新人デビュー＆注目ルーキー徹底解剖！失敗しない予約特典・4K/VR版の見極め方",
            "date": "2026-11-14",
            "category": "新人デビュー特集",
            "tags": ["大型新人", "専属デビュー", "初回限定特典", "4K高画質"],
            "summary": "毎月続々と登場する専属ルーキーや同人新星クリエイターの中から、本当にチェックすべき『本物の大型新人』を見抜く3つの基準と、予約・初回限定版でお得に手に入れるコツをオニゴンが徹底解説します。",
            "reading_time": 4,
            "featured": True,
            "icon": "🌟"
        },
        "markdown": """# 【2026年最新】大型新人デビュー＆注目ルーキー徹底解剖！失敗しない予約特典・4K/VR版の見極め方

「今月の新人デビュー作が多すぎて、どれが本当に当たりなのか分からない…」
「ティザー映像は良かったのに、本編を買ったらイメージと違った…」

そんな夜更かし研究員たちのために、深夜の案内人**オニゴン**が毎月100本以上の新作ティザー・予約ランキング・制作レーベルの傾向を徹底分析し、**「本当にチェックすべき大型新人を見極める黄金法則」**をまとめました！

---

## 1. 「本物の大型新人」を見抜く3つのチェック指標

メーカーが本気で予算と撮影スタッフを投入している「特A級ルーキー」には、発売前の段階で明確なサインが出ています。

| チェック項目 | 本命大型ルーキーの特徴 | 注意が必要なケース |
| :--- | :--- | :--- |
| **① 配信フォーマット** | 初回から**「4K60fps版」や「8K VR同時収録」**が用意されている | HD画質のみでサンプル動画が30秒未満 |
| **② 予約段階のお気に入り数** | 配信開始1週間前の時点で**お気に入り登録数が3,000〜5,000件超え** | ランキング上位でもお気に入り数が極端に少ない |
| **③ 初回限定特典の有無** | オフショット写真集やメイキング映像付きの**限定版**が設定されている | 特典なし・単品通常配信のみ |

---

## 2. 新人デビュー作を120%お得に楽しむ「オニゴン流・購入ハック」

### ① 配信開始直後の「新作30%OFFキャンペーン」＋クーポンを狙う
専属デビュー作は定価が高めに設定されていますが、FANZAでは毎月開催される「新作・準新作セール」や週末限定クーポンを組み合わせることで、配信初月でも大幅に安くコレクションできます。

### ② まずは「無料サンプル動画（高画質モード）」でライティングと声質を確認
静止画パッケージやサムネイルだけでなく、必ずサンプル動画の再生画質を一番上に上げて**「肌の質感（ライティングの丁寧さ）」**と**「声のトーン・話し方」**をチェックしましょう。ここが自分の好みに合っていれば、本編の満足度は99%保証されたようなものです！

### ③ 当サイトの「新人図鑑ページ」で毎月のS+ランク枠をチェック！
当ラボの特設ページ（[新人女優・注目ルーキー図鑑](/newcomers.html)）では、オニゴンが厳選した今月のSSR・S+ランクルーキーのステータス評価と注目ポイントをリアルタイム更新しています。

---

## まとめ：大型新人のデビュー作は「サンプル動画×お気に入り数」で選ぶべし！

話題の大型ルーキーは初回限定特典が終了する前に、まずはお気に入り登録＆無料サンプルチェックから始めてみてください👿✨
"""
    },
    {
        "meta": {
            "slug": "fanza-500yen-sale-guide",
            "title": "【最大70%OFF】FANZA「500円セール＆週末クーポン」完全攻略！最安値で名作を揃える深夜の立ち回り術",
            "date": "2026-11-13",
            "category": "セール・最安値攻略",
            "tags": ["FANZAセール", "500円キャンペーン", "クーポン併用", "コスパ術"],
            "summary": "定価で買うのはもったいない！定期的に開催されるFANZAの『500円均一セール』『70%OFFキャンペーン』『DMMポイント還元』を組み合わせて、名作タイトルを実質ワンコイン以下で楽しむ方法を解説します。",
            "reading_time": 4,
            "featured": True,
            "icon": "🔥"
        },
        "markdown": """# 【最大70%OFF】FANZA「500円セール＆週末クーポン」完全攻略！最安値で名作を揃える深夜の立ち回り術

「気になっていたあの名作、気づいたらセールが終わって定価に戻っていた…」
そんな悔しい思いをしないために、深夜のキュレーター**オニゴン**が、年間を通して最も安く作品をゲットできる**「セール周期とクーポン重ね掛けの鉄則」**を伝授します！

---

## 1. FANZAの4大セール周期と割引率まとめ

| セール名称 | 開催タイミング目安 | 割引率・特徴 | おすすめの狙い目ジャンル |
| :--- | :--- | :--- | :--- |
| **500円均一（ワンコイン）** | 月1〜2回（週末・月末） | 対象作品が**一律500円** | 歴代ベストセラー・長尺ベスト盤 |
| **大型70%OFFキャンペーン** | 季節の変わり目・GW・年末年始 | 準新作〜名作まで**50〜70%OFF** | 単体専属女優の話題作・VR作品 |
| **同人10円〜半額セール** | 毎週金曜〜月曜・大型連休 | 人気サークルの過去作が**最大90%OFF** | ASMR音声・CG集・長編コミック |
| **まとめ買いクーポン** | 随時（3本・5本購入時） | セール価格から**さらに10〜20%OFF** | シリーズ作品の一気見 |

---

## 2. オニゴン流「お気に入りリスト（ほしい物リスト）」活用術

1. **普段から気になる作品はすべて「お気に入り」に入れておく:**
   FANZAのマイページにある「お気に入りリスト」に入れておくと、**リスト内の作品がセール対象になった瞬間に割引バッジが表示**されます。
2. **「単体ベスト（総集編）」を500円セールで狙うのが最強コスパ:**
   4時間〜8時間収録の単体ベスト盤が500円セール対象になった時は、1分あたりの単価が1円以下になるバグ級のコストパフォーマンスを誇ります。
3. **DMMポイントチャージの還元デーを見逃さない:**
   PayPayやクレジットカードでのポイントチャージキャンペーン時を狙えば、実質負担をさらに下げられます。

---

## まとめ：定価で買わずに「お気に入り登録→週末セール待ち」が鉄則！

今夜チェックした気になる作品は、まずお気に入りリストにストックして、最安値のタイミングを賢く狙い撃ちしましょう👿🔥
"""
    },
    {
        "meta": {
            "slug": "asmr-sleep-doujin-ranking",
            "title": "【深夜の脳とろ体験】同人ASMR・バイノーラル音声おすすめ厳選！KU100マイク収録の神サークル比較",
            "date": "2026-11-13",
            "category": "同人・ASMR音声",
            "tags": ["ASMR", "バイノーラル音声", "KU100", "睡眠導入"],
            "summary": "イヤホン・ヘッドホン着用必須！100万円超のスタジオ用ダミーヘッドマイク『NEUMANN KU100』で収録された超高音質な同人ASMR・耳かき・添い寝ボイス作品の選び方をオニゴンが徹底解説します。",
            "reading_time": 4,
            "featured": True,
            "icon": "🎧"
        },
        "markdown": """# 【深夜の脳とろ体験】同人ASMR・バイノーラル音声おすすめ厳選！KU100マイク収録の神サークル比較

深夜2時、スマホの画面を見るのにも疲れた時に最高の癒やしをくれるのが**「バイノーラル（立体音響）同人ボイス・ASMR」**の世界です。
最近はプロの声優顔負けの演技力と、スタジオ級の超高額マイクを導入した神サークルが急増しています！

---

## 1. 失敗しないASMR音声選びは「収録マイク表記」を見る！

作品詳細ページのスペック欄に書かれている「使用マイク」を見るだけで、音響のリアルさが一発で分かります。

| 収録機材名 | 特徴・音質の傾向 | おすすめのシチュエーション |
| :--- | :--- | :--- |
| **NEUMANN KU100** | 100万円超の業界最高峰ダミーヘッド。定位感と吐息のリアルさが異次元 | ゼロ距離の囁き・添い寝・睡眠導入 |
| **3Dio Free Space Pro II** | 耳かきやタッピングの「カリカリ・ふわふわ感」が最も心地よく響く名機 | 本格耳かき・梵天・オイルマッサージ音 |
| **バイノーラル＋環境音ミックス** | 雨音や焚き火の音と囁き声を立体配置した没入型トラック | 深夜の作業用BGM・深いリラックス |

---

## 2. 同人ASMRを10倍気持ちよく聴くための3つのコツ

1. **必ず「有線イヤホン」または「密閉型ヘッドホン」で聴く:**
   Bluetoothイヤホンでも十分楽しめますが、有線のカナル型イヤホンを使うと微細な吐息や衣擦れの音まで脳内に直接響きます。
2. **「WAVファイル（非圧縮）」同梱版をダウンロードする:**
   FANZA同人ではMP3だけでなく高音質なWAV形式や専用プレイヤー再生に対応している作品が多いため、自宅Wi-Fi環境では高音質版を選びましょう。
3. **無料体験版（試聴ファイル）で声優さんの声質相性を確認する:**
   声のトーンの好みは人それぞれです。まずは10分〜30分用意されている無料試聴データを聴いて、「この声ならすぐ眠れそう！」と感じた作品を選ぶのが失敗ゼロの秘訣です。

---

## まとめ：今夜はスマホの画面を閉じて「極上の立体音響」で寝落ちしよう🌙

初回購入クーポンや半額セールを使えば、一生モノの癒やしボイスが数百円で手に入ります。ぜひ今夜のお供を見つけてみてください！
"""
    },
    {
        "meta": {
            "slug": "fanza-tv-dmm-premium-cost",
            "title": "【月額550円の衝撃】DMMプレミアム（FANZA TV）は本当にお得？単品購入との損益分岐点をガチ計算",
            "date": "2026-11-12",
            "category": "見放題サブスク検証",
            "tags": ["DMMプレミアム", "FANZA TV", "月額550円", "見放題コスパ"],
            "summary": "アニメ・エンタメ見放題の『DMM TV』にプラスして、追加料金なしの月額550円（税込）で『FANZA TV』の2,000作品以上が見放題になる神サブスク。単品レンタルとどちらがお得か徹底検証しました。",
            "reading_time": 4,
            "featured": False,
            "icon": "💎"
        },
        "markdown": """# 【月額550円の衝撃】DMMプレミアム（FANZA TV）は本当にお得？単品購入との損益分岐点をガチ計算

「毎月何本も単品で買うと出費がかさむ…」
「まずは色んなジャンルや女優さんを幅広くチェックしたい！」

そんな方に圧倒的な支持を集めているのが、月額わずか**550円（税込）**でDMM TV（新作アニメ・バラエティ）と**FANZA TV（厳選2,000本以上＋見放題chライト）**の両方が楽しめる**「DMMプレミアム」**です。

---

## 1. DMMプレミアム（FANZA TV）vs 単品購入 コスパ比較表

| 比較項目 | DMMプレミアム（FANZA TV） | 単品ダウンロード・ストリーミング |
| :--- | :--- | :--- |
| **月額料金** | **月額550円（税込）** | 1本あたり 500円〜2,980円 |
| **対象作品数** | 厳選された人気作・名作 **2,000本以上** | 全ラインナップ（最新作含む） |
| **付帯特典** | DMMポイント付与＋**DMM TV（アニメ等）も見放題** | 購入した作品を無期限コレクション可能 |
| **損益分岐点** | **月に1本見るだけで完全に元が取れる** | 特定の推しの最新作だけを集めたい人向け |

---

## 2. オニゴン推奨！「サブスク＋セール単品買い」のハイブリッド運用

1. **普段の夜更かしは「FANZA TV（月額550円）」で名作・人気女優を開拓:**
   まずは見放題ラインナップの中で、自分の好みのレーベルや推しの新人女優さんを見つけます。
2. **「この人の最新作だけは絶対に見たい！」という1本だけをセールで単品購入:**
   見放題で好みを見極めてから単品購入するため、「買ったけど合わなかった…」という失敗がゼロになります！

---

## まとめ：月1本でも見るなら月額550円のDMMプレミアムは入らないと損！

カフェのコーヒー1杯分の価格で、アニメも深夜の厳選ラインナップも見放題になる最強サブスクです👿✨
"""
    },
    {
        "meta": {
            "slug": "popular-doujin-comic-masterpiece",
            "title": "【割引クーポン重ね掛け】FANZA同人コミック・CG集の名作を最安で読む方法と神サークル発掘ガイド",
            "date": "2026-11-12",
            "category": "同人コミック・CG",
            "tags": ["FANZA同人", "同人コミック", "割引クーポン", "名作発掘"],
            "summary": "商業誌を超える圧倒的画力とボリュームで話題のFANZA同人コミック。100円セールや初回クーポン、ブラウザビューア機能を使ってスマホで快適に読むための完全ガイドです。",
            "reading_time": 3,
            "featured": False,
            "icon": "📚"
        },
        "markdown": """# 【割引クーポン重ね掛け】FANZA同人コミック・CG集の名作を最安で読む方法と神サークル発掘ガイド

近年の「FANZA同人（コミック・CG・ゲーム）」は、商業単行本を凌駕する圧倒的な画力とページ数を誇る名作が毎月のように生まれています。
しかも、公式のブラウザビューアが進化したことで、**スマホの容量を一切圧迫せずにサクサク読める**ようになりました！

---

## 1. 同人コミックで「大当たり作品」を引くための3つの検索フィルタ

| 検索・並び替え機能 | 具体的な活用テクニック |
| :--- | :--- |
| **「累計ランキング」×「ジャンル絞り込み」** | デイリーだけでなく「月間・年間ランキング」を見ることで、読後の満足度が高い殿堂入り名作がすぐ分かります |
| **「ブラウザ対応」アイコンの確認** | ZIP解凍不要で、購入後1秒でスマホのSafari/Chrome上で高画質ビューア閲覧が可能です |
| **「シリーズまとめ（総集編）」を狙う** | 1〜3巻が1冊にまとまった総集編が50%OFFセールになった時が最大の買い時です |

---

## 2. 無料サンプルページ（試し読み）は必ず最後までめくる！

FANZA同人の人気サークルは、20ページ〜40ページもの大ボリュームな「無料試し読み」を公開しています。
作画の丁寧さやストーリーの導入をじっくり確認してから購入できるので、まずはランキング上位の試し読みからチェックしてみましょう！
"""
    },
    {
        "meta": {
            "slug": "night-review-selection-hack",
            "title": "【パッケージ詐欺を完全回避】深夜の作品選びで絶対に失敗しない「星4.5以上レビュー＆サンプル」分析ハック",
            "date": "2026-11-11",
            "category": "作品選びハック",
            "tags": ["レビュー分析", "失敗しない選び方", "高評価作品", "検索テクニック"],
            "summary": "ジャケット写真だけで選んで後悔していませんか？熟練のレビュアーたちが書き込む『タイムスタンプ付き神レビュー』の読み解き方と、ハズレを100%回避する3秒チェック法を公開します。",
            "reading_time": 4,
            "featured": False,
            "icon": "🔍"
        },
        "markdown": """# 【パッケージ詐欺を完全回避】深夜の作品選びで絶対に失敗しない「星4.5以上レビュー＆サンプル」分析ハック

「ジャケット写真は最高だったのに、実際の映像のライティングが暗かった…」
そんな失敗をゼロにするために、深夜の案内人**オニゴン**が実践している**「購入前の30秒チェックルーティン」**を公開します！

---

## 1. 購入前に必ず見るべき3つのポイント

| チェック順序 | 確認する場所 | 見極めの合格ライン |
| :--- | :--- | :--- |
| **STEP 1** | **サンプル動画の後半パート** | オープニングだけでなく、本編中盤のカメラアングルと照明の明るさが入っているか |
| **STEP 2** | **星4・星3の「長文レビュー」** | 星5の短文よりも、「〇〇分頃のシーンが最高、ただし△△は好みが分かれる」という具体的な長文レビューが最も信頼できる |
| **STEP 3** | **同一監督・同一レーベルの過去作評価** | 当たり作品の「監督名」や「レーベル名」をクリックすると、同じカメラワークの良作が芋づる式に見つかる |

---

## まとめ：「監督名・レーベル買い」を覚えると作品選びの勝率が劇的に上がる！

お気に入りの1本が見つかったら、出演者だけでなくぜひ「レーベル」や「シリーズ名」にも注目してみてください👿💡
"""
    },
    {
        "meta": {
            "slug": "vr-high-spec-immersion-guide",
            "title": "【没入感ヤバすぎ】8K VR作品の選び方とMeta Quest・スマホゴーグルで120%楽しむ夜更かし環境構築術",
            "date": "2026-11-14",
            "category": "VR・高画質ガイド",
            "tags": ["8K VR", "Meta Quest", "スマホVR", "没入体験"],
            "summary": "一度体験すると平面動画には戻れない『8K VR』の世界。1,000円台のスマホVRゴーグルから始める手軽な方法と、至近距離のピントがくっきり合う神VR作品の見分け方をオニゴンが解説します。",
            "reading_time": 4,
            "featured": True,
            "icon": "🥽"
        },
        "markdown": """# 【没入感ヤバすぎ】8K VR作品の選び方とMeta Quest・スマホゴーグルで120%楽しむ夜更かし環境構築術

「VRって専用の高い機材がないと見られないんでしょ？」と思っていませんか？
実はFANZAのVR作品は、**手持ちのスマートフォン＋1,000円台のスマホ用VRゴーグル**だけでも体験でき、さらに**『DMM VR動画プレイヤー』アプリ**を使えば驚くほど簡単に立体視再生が可能です！

---

## 1. デバイス別・VR夜更かし環境と画質比較

| 再生デバイス | 初期コスト目安 | 体感クオリティ・特徴 |
| :--- | :--- | :--- |
| **スマホ ＋ スマホ用VRゴーグル** | 約1,500円〜 | まずはVRの立体感を体験したい初心者に最適。1本100円〜の体験版VRでお試し可能 |
| **Meta Quest 3 / 3S** | 約48,000円〜 | **8K VR（超高精細）**対応。まつ毛の1本1本や肌の質感まで目の前に実在するレベルの究極体験 |

---

## 2. 失敗しないVR作品の選び方3原則

1. **「8K VR対応」または「高ビットレート HQ版」を選ぶ:**
   VRは画面が目の前に広がるため、解像度が命です。2025〜2026年以降の最新作は8K収録が主流になっており、至近距離でもボヤけません。
2. **「天井アングル・添い寝アングル」が多い作品は寝転がったまま見られて最高:**
   DMM VRプレイヤーの「視点リセット（寝転びモード）」を使えば、ベッドで仰向けに寝たままゼロ距離の視界を楽しめます。

---

## まとめ：まずは「VRおためし100円〜セール作品」で異次元の距離感を体感しよう🥽✨
"""
    }
]

DAILY_POOL = [
    {
        "meta": {
            "slug": "dmm-point-campaign-maximizer",
            "title": "【実質30%以上還元も】DMMポイントクラブ＆週末ポイントバックをフル活用する賢いチャージ・決済術",
            "category": "セール・最安値攻略",
            "tags": ["DMMポイント", "還元キャンペーン", "ポイ活", "決済ハック"],
            "summary": "同じ作品を買うならDMMポイント還元キャンペーン時が圧倒的に有利！毎月のチャージ特典やランクアップ制度を使って実質負担を最小化するテクニックをオニゴンが解説します。",
            "reading_time": 3,
            "featured": False,
            "icon": "💰"
        },
        "markdown": """# 【実質30%以上還元も】DMMポイントクラブ＆週末ポイントバックをフル活用する賢いチャージ・決済術

FANZAやDMMで作品を購入する際、毎回そのままクレジットカード決済をしていませんか？
実は**「DMMポイントへの事前チャージ」**と**「週末のポイントバックキャンペーン」**を経由するだけで、年間で何本分もの無料ポイントが貯まります！

---

## 1. 最も還元率が高くなる3ステップ

1. **キャンペーンへの「エントリーボタン」を購入前に必ず押す**
2. **PayPayや対象クレカのチャージ還元デーにDMMポイントをチャージする**
3. **500円セールやまとめ買いクーポンと併用してポイント決済する**

この3ステップを守るだけで、定価購入と比べて実質半額以下のコストでコレクションを充実させられます👿✨
"""
    },
    {
        "meta": {
            "slug": "binaural-earphone-recommendation-night",
            "title": "【寝ホン決定版】深夜のASMR・ボイス視聴が劇的に変わる！耳が痛くならない高音質イヤホン選び",
            "category": "同人・ASMR音声",
            "tags": ["寝ホン", "ASMRイヤホン", "バイノーラル", "音響環境"],
            "summary": "横向きに寝転がっても耳が痛くならず、KU100マイクの吐息や耳かき音をリアルに再現してくれる『寝ホン（睡眠用イヤホン）』の選び方を価格帯別にまとめました。",
            "reading_time": 4,
            "featured": False,
            "icon": "🎧"
        },
        "markdown": """# 【寝ホン決定版】深夜のASMR・ボイス視聴が劇的に変わる！耳が痛くならない高音質イヤホン選び

同人ASMRやバイノーラル作品をベッドの中で聴くとき、普通のワイヤレスイヤホンだと「枕に当たって耳が痛い」「途中でバッテリー切れの警告音で目が覚める」という悩みがつきものです。

そこでオニゴンが激推しするのが、ハウジングが極薄に設計された**「ASMR特化型・有線寝ホン」**です！

---

## 1. ASMR・寝落ち用イヤホンの選び方比較

| タイプ | メリット | デメリット |
| :--- | :--- | :--- |
| **極薄シリコン筐体の有線寝ホン** | 枕に耳を押し付けても全く痛くない・充電切れゼロ | スマホ側に変換アダプタが必要な場合あり |
| **ASMR専用チューニング有線イヤホン** | 声の帯域（中音域）と吐息の定位感が抜群にリアル | 3,000円〜8,000円前後の予算が必要 |

数千円の投資で手持ちのASMR音声ライブラリの臨場感が別物に進化するので、ぜひ一度試してみてください🌙
"""
    }
]


def get_cycle_day(date_str):
    """
    4日周期のローテーション（1 -> 2 -> 3 -> 4 -> 1 ...）
    Day 1: 10円動画＆爆安セール（10円同人・ワンコイン500円均一）
    Day 2: 完全無料動画＆公式サンプル（登録不要・0円視聴）
    Day 3: FANZAブックス・電子コミック（1巻無料試し読み・90%OFF）
    Day 4: 同人ASMR ＆ 大型新人図鑑（KU100寝落ち音声・注目ルーキー）
    """
    base = datetime(2026, 11, 18).date()
    try:
        cur = datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        cur = base
    delta = (cur - base).days
    return (delta % 4) + 1


ROTATING_GENRES = {
    1: {
        "name": "10円動画・爆安セール攻略",
        "icon": "💰",
        "badge": "Day 1 爆安セール",
        "hub_url": "/sale-10yen",
        "themes": [
            {
                "slug_prefix": "fanza-10yen-video-god-sale",
                "title": "【10円で買える奇跡】FANZA「10円動画＆10円同人セール」で名作を根こそぎ確保する深夜の爆安ハック",
                "tags": ["10円動画", "10円セール", "FANZAセール", "爆安ハック", "ワンコイン"],
                "summary": "缶コーヒーの10分の1の価格！FANZAの看板キャンペーン「10円動画」と「同人10円セール」をオニゴンが緊急発掘。見つけたら即買いすべき歴代名作と、定価で買って後悔しないための立ち回り術を解説します。",
                "lead": "「動画1本がたったの10円？！そんな美味い話があるわけない…」と疑っていませんか？実はFANZA公式では、期間限定の特設キャンペーンで過去の大ヒット作や人気同人が『10円』で放出される奇跡のセールが存在します。",
                "point_1": "自販機の缶コーヒー1本の値段で、なんと12〜13本の名作動画がコレクションできる異常なコスパ！",
                "point_2": "同人コーナーでもCG集や音声作品が10円均一になる突発セールを定期開催。まずは10円からライブラリを肥やすべし！",
                "table_label": "10円セール vs 定価購入の圧倒的格差",
                "table_row1": ("定価購入（通常時）", "2,500円〜3,500円", "1本分だけでお財布が大打撃"),
                "table_row2": ("10円セール（特設）", "10円（税込）", "缶コーヒー1本で10本以上まとめ買い可能！"),
                "cta_label": "【公式】FANZA 10円〜爆安セール特設会場を見る ↗",
                "cta_url": "https://video.dmm.co.jp/"
            },
            {
                "slug_prefix": "fanza-500yen-onecoin-vs-teika",
                "title": "【定価買いは情弱？！】ワンコインで元が取れる…FANZA「500円セール×週末クーポン」で名作を底値で買い漁る深夜の防衛術",
                "tags": ["500円セール", "ワンコイン", "FANZAセール", "クーポン重ね掛け", "節約術"],
                "summary": "通常3,000円超の単体専属女優作品がたったの500円！FANZAの『500円均一セール』に隠しクーポンを重ね掛けして、年間数万円のエンタメ代を浮かせる裏ワザをオニゴンが暴露。",
                "lead": "「定価で買ってから翌週に500円セールになっているのを見て絶望した…」そんな大損を繰り返していませんか？深夜の案内人オニゴンが、年間のセール周期・隠しクーポン・DMMポイント三重取りで名作を底値で手に入れる緊急防衛術を暴露します。",
                "point_1": "定価3,000円前後の準新作や名作ベスト盤が、月1〜2回の週末に『一律500円』まで大暴落！",
                "point_2": "まとめ買いクーポンを重ね掛けすることで実質300円台〜400円台まで圧縮可能。浮いたお金で寝ホンやVRが買える！",
                "table_label": "500円均一を活用した年間防衛シミュレーション",
                "table_row1": ("定価で年10本購入", "約30,000円", "定価でそのまま買うと年間2万円以上の損失"),
                "table_row2": ("500円セール×クーポン", "約4,500円", "年間25,000円以上の現金を節約成功！"),
                "cta_label": "【公式】FANZA 500円均一セール特設ページを見る ↗",
                "cta_url": "https://video.dmm.co.jp/"
            }
        ]
    },
    2: {
        "name": "完全無料動画・公式サンプル",
        "icon": "🎬",
        "badge": "Day 2 無料動画",
        "hub_url": "/free-videos",
        "themes": [
            {
                "slug_prefix": "fanza-free-video-complete-guide",
                "title": "【1円も払わずに今すぐ視聴】FANZA公式「完全無料動画」を登録不要・高画質ブラウザで楽しむ合法裏ワザ",
                "tags": ["無料動画", "FANZA無料", "公式サンプル", "0円視聴", "長尺プレビュー"],
                "summary": "「今夜はお金を使いたくない」「まず0円で楽しみたい」夜更かし勢必見！クレジットカード登録不要・完全無料で観られるFANZA公式の無料動画コーナーと長尺プレビューの探し方をオニゴンが伝授。",
                "lead": "「FANZAは有料会員じゃないと動画が見られない」と思い込んでいませんか？実は公式トップから少し潜ったところに、クレカ登録ゼロ・完全無料で本編級の長尺映像が流れる『公式無料動画コーナー』が常設されています！",
                "point_1": "面倒な会員登録やクレジットカード番号の入力は一切不要！スマホのSafariやChromeからタップするだけで即再生。",
                "point_2": "画質も公式プレイヤーならではのHD高画質。怪しい海外海賊版サイトでウイルス感染するリスクを完全に回避できる安全な0円視聴法！",
                "table_label": "安全な公式無料動画 vs 怪しい海外動画サイト",
                "table_row1": ("海外海賊版サイト", "画質最悪・広告だらけ", "ウイルス感染や詐欺請求の危険大！"),
                "table_row2": ("FANZA公式無料動画", "HD高画質・安全無害", "公式の合法配信で1円も払わずに安心視聴可能"),
                "cta_label": "【公式】FANZA 完全無料動画コーナーを今すぐ視聴 ↗",
                "cta_url": "https://video.dmm.co.jp/free/"
            },
            {
                "slug_prefix": "fanza-long-sample-preview-hack",
                "title": "【買う前に3分以上見極める】パッケージ詐欺を100%回避！FANZA公式「長尺無料サンプル」のフル活用術",
                "tags": ["無料サンプル", "動画プレビュー", "パッケージ詐欺回避", "無料視聴", "失敗ゼロ"],
                "summary": "静止画のジャケット写真に騙されて後悔したくない人へ。公式が提供する高画質な長尺無料プレビュー動画を使って、出演者の声質・ライティング・演技力を購入前に完全チェックする極意。",
                "lead": "「ジャケット写真の奇跡の1枚に釣られて買ったのに、本編のクオリティが全然違った…」そんな深夜の後悔を二度と味わいたくないなら、公式の『長尺無料サンプル』を徹底的に活用するしかありません。",
                "point_1": "近年のFANZAは無料サンプル動画が大幅に長尺化！3分〜5分以上のプレビューで声のトーンや肌の質感を無料で確認可能。",
                "point_2": "ストリーミング再生の画質設定を最高に引き上げてチェックするのがオニゴン流。無料サンプルで納得した作品だけを買うのが賢者の鉄則！",
                "table_label": "サンプルチェックの有無による満足度格差",
                "table_row1": ("サムネイル静止画買い", "失敗確率 45%", "「思ってたのと違う…」と深夜に絶望"),
                "table_row2": ("長尺サンプル動画確認", "満足度 98%", "声質・アングルまで事前に納得して購入"),
                "cta_label": "【公式】FANZA 無料サンプル・プレビュー一覧を見る ↗",
                "cta_url": "https://video.dmm.co.jp/"
            }
        ]
    },
    3: {
        "name": "電子コミック・無料試し読み",
        "icon": "📚",
        "badge": "Day 3 電子コミック",
        "hub_url": "/manga-books",
        "themes": [
            {
                "slug_prefix": "fanza-books-free-trial-manga",
                "title": "【1巻丸ごと無料試し読み】深夜ベッドの中で即読破！FANZAブックスで話題沸騰の神作コミック＆90%OFFクーポン術",
                "tags": ["FANZAブックス", "電子コミック", "1巻無料", "試し読み", "深夜漫画"],
                "summary": "深夜の布団の中でスマホ1台で楽しめる！FANZAブックスの「1巻まるごと無料試し読み」と、初回購入限定の破格クーポンを組み合わせて、超人気成人コミックを最安で読み耽る方法をオニゴンが解説。",
                "lead": "夜更かしの相棒といえば、ベッドの中で誰にも邪魔されずに没頭できる成人コミック。FANZAブックスでは、商業単行本や話題のフルカラー作品が『1巻まるごと無料』で読めるキャンペーンが毎月大量に投下されています！",
                "point_1": "アプリのインストール不要！ブラウザの専用高画質ビューアで、ページめくりもサクサク快適に試し読み可能。",
                "point_2": "初回限定の70%〜90%OFFクーポンを使えば、続きの巻も駄菓子感覚の小銭で一気読みできる神仕様！",
                "table_label": "FANZAブックス試し読み vs 単行本紙の購入",
                "table_row1": ("紙の単行本", "置き場所に困る・家族バレ", "1冊700円〜1,000円と出費がかさむ"),
                "table_row2": ("FANZAブックス", "1巻無料・容量ゼロ", "初回クーポンで実質数十円〜数百円で読破可能"),
                "cta_label": "【公式】FANZAブックス 無料試し読みコミック一覧へ ↗",
                "cta_url": "https://book.dmm.co.jp/"
            },
            {
                "slug_prefix": "doujin-comic-browser-zero-storage",
                "title": "【スマホ容量を1MBも減らさない】大容量DLは今すぐやめろ！ブラウザ即読み＆同人コミックの10円〜半額セール発掘ガイド",
                "tags": ["FANZA同人", "同人コミック", "ブラウザ閲覧", "容量節約", "同人セール"],
                "summary": "「大容量ZIPを落としすぎてスマホのストレージが警告だらけ…」そんな失敗は今すぐやめてください！公式の高画質ブラウザビューアを使えば容量消費ゼロで即読破可能。毎週金曜の10円・半額セール情報も網羅。",
                "lead": "高画質なフルカラー同人誌や長編CG集は、1冊で数百MB〜1GBを超えることも珍しくありません。「ダウンロードしたらスマホの空き容量がなくなった…」という悲劇を避けるためのブラウザ即読みテクニックを伝授します。",
                "point_1": "購入後「ブラウザで読む」ボタンを押すだけで即起動。スマホの端末保存容量を一切消費せず、家族や友人に端末を見られてもバレない！",
                "point_2": "FANZA同人の累計ランキング上位作品は、週末限定で10円〜半額セールになる確率大。セール通知を見逃すな！",
                "table_label": "ブラウザ即読み vs 端末ダウンロード保存",
                "table_row1": ("端末ダウンロード保存", "スマホ容量圧迫（数GB消費）", "写真が撮れなくなったり家族バレのリスクあり"),
                "table_row2": ("ブラウザビューア即読み", "端末容量消費 ゼロ", "高画質のままスマホ1台で即読破可能"),
                "cta_label": "【公式】FANZA同人 コミック・CG集セール会場へ ↗",
                "cta_url": "https://www.dmm.co.jp/dc/doujin/"
            }
        ]
    },
    4: {
        "name": "同人ASMR・大型新人図鑑",
        "icon": "🎧",
        "badge": "Day 4 ASMR・新人",
        "hub_url": "/asmr-ranking",
        "themes": [
            {
                "slug_prefix": "asmr-sleep-earphone-ku100-guide",
                "title": "【KU100バイノーラル完全密着】普通のイヤホンで聴いて大後悔！耳元吐息＆脳がとろける神ASMR音声と専用寝ホン",
                "tags": ["同人ASMR", "KU100", "寝ホン", "バイノーラル", "睡眠導入"],
                "summary": "「横向きに寝ると耳が痛い」「普通のイヤホンだと臨場感が足りない…」そんな人へ。100万円級ダミーヘッド『KU100』で収録された殿堂入り耳かき・囁きボイスと、耳が痛くならない超薄型寝ホンの組み合わせをオニゴンが熱弁！",
                "lead": "「ASMRなんてどれも同じでしょ？」と思っているなら大間違いです！100万円超えの最高峰ダミーヘッドマイク『NEUMANN KU100』で収録された神作は、耳の中に温かい吐息が直接吹き込まれるような錯覚に陥るほどの異次元リアリティを誇ります。",
                "point_1": "最初の15分の竹耳かき＋梵天パートだけで9割のリスナーが寝落ちする殿堂入りサークルの神作品！",
                "point_2": "普通の硬いイヤホンではなく、シリコン製の極薄『寝ホン』を使うことで、横向き寝でも耳への圧迫感ゼロで朝まで爆睡できる！",
                "table_label": "一般イヤホン vs ASMR特化寝ホン",
                "table_row1": ("一般のワイヤレスイヤホン", "横向き寝で耳が痛い", "バッテリー切れのアラーム音で目が覚める"),
                "table_row2": ("極薄シリコン有線寝ホン", "圧迫感ゼロ・朝まで爆睡", "耳元ゼロ距離の囁きが頭の中に直接響く"),
                "cta_label": "【公式】FANZA同人 ASMR・ボイス殿堂入り一覧へ ↗",
                "cta_url": "https://www.dmm.co.jp/dc/doujin/"
            },
            {
                "slug_prefix": "newcomer-debut-4k-check-rule",
                "title": "【専属大型新人デビュー速報】今月の注目ルーキーを徹底解剖！失敗しない「4K公式サンプル×お気に入り数」の黄金法則",
                "tags": ["大型新人", "専属デビュー", "公式サンプル", "4K高画質", "新人図鑑"],
                "summary": "毎月続々と登場する専属ルーキーの中から、本当にチェックすべき『本物の大型新人』を見抜く3つの基準と、予約特典・無料サンプル動画でお得に手に入れるコツをオニゴンが徹底解説します。",
                "lead": "メーカーが社運を賭けて特大プロモーションを打つ『大型新人』。しかし、ティザー写真だけで判断すると好みの不一致が起きることも。失敗しないためのチェックポイントをオニゴンが厳選しました。",
                "point_1": "配信開始前の段階でお気に入り登録数が3,000〜5,000件を超えている作品は、ファンの期待を裏切らない特A級ルーキーの証！",
                "point_2": "当ラボの特設『新人図鑑・サムネ一覧』で、オニゴンが厳選した今月のSSRランクルーキーの公式パッケージ・サンプルを今すぐ確認せよ！",
                "table_label": "大型新人の本気度を見抜くサイン",
                "table_row1": ("通常リリース作品", "HD画質のみ・サンプル短尺", "特典なし・単品配信のみ"),
                "table_row2": ("特A級専属ルーキー", "4K60fps/VR同時収録", "予約段階でお気に入り3,000超・限定特典付"),
                "cta_label": "【特設】オニゴンの大型新人図鑑・サムネ一覧を見る ↗",
                "cta_url": "https://onigon-night-lab.pages.dev/newcomers"
            }
        ]
    }
}


def create_dynamic_fallback_article(date_str, seq_num):
    """4日周期ローテーション（Day 1: 10円/セール -> Day 2: 無料動画 -> Day 3: 電子コミック -> Day 4: ASMR/新人）"""
    cycle_day = get_cycle_day(date_str)
    genre_info = ROTATING_GENRES[cycle_day]
    theme_idx = (seq_num - 1) % len(genre_info["themes"])
    t = genre_info["themes"][theme_idx]

    slug = f"{t['slug_prefix']}-{date_str}-s{seq_num}"
    title = t["title"]
    cat = genre_info["name"]
    tags = t["tags"]
    summary = t["summary"]
    icon = genre_info["icon"]

    # DMM公式アフィリエイトURLの生成
    raw_cta_url = t["cta_url"]
    aff_id = "Onigon-001"
    encoded_lurl = urllib.parse.quote(raw_cta_url, safe="")
    aff_cta_url = f"https://al.dmm.co.jp/?lurl={encoded_lurl}&af_id={aff_id}&ch=link_tool&ch_id=link"

    meta = {
        "slug": slug,
        "title": title,
        "date": date_str,
        "category": cat,
        "tags": tags,
        "summary": summary,
        "reading_time": 4,
        "featured": (seq_num == 1),
        "icon": icon,
        "cycle_day": cycle_day,
        "cycle_badge": genre_info["badge"]
    }

    md = f"""# {title}

{t['lead']}

---

## 1. オニゴンが暴露する！深夜エンタメの最重要比較

深夜の夜更かしで後悔したくないなら、まずはこの違いを知っておく必要があります。

| 比較項目 | 従来の買い方・一般的な選択 | オニゴン推奨の賢い立ち回り |
| :--- | :--- | :--- |
| **{t['table_label']}** | {t['table_row1'][0]}（{t['table_row1'][1]}） | **{t['table_row2'][0]}（{t['table_row2'][1]}）** |
| **満足度・リスク** | {t['table_row1'][2]} | **{t['table_row2'][2]}** |

---

## 2. 知らないと損する！オニゴン流・2大攻略ポイント

1. **{t['point_1']}**
2. **{t['point_2']}**

夜更かしの時間を最高のものにするために、定価でそのまま買ったり、怪しい海賊版に手を出すのは今すぐやめましょう。
公式の正規キャンペーンや無料コーナーを上手に使うのが、大人の賢い知恵です👿✨

---

## 3. 【公式直通】今夜すぐチェックすべき公式リンク

以下の公式特設ページから、開催中のキャンペーンや無料コンテンツを今すぐ確認できます！

👉 **[{t['cta_label']}]({aff_cta_url})**
"""
    return meta, md


def _build_fanza_aff_url(raw_url: str, aff_id: str = "Onigon-001") -> str:
    if "al.dmm.co.jp" in (raw_url or ""):
        return raw_url
    encoded = urllib.parse.quote(raw_url or "https://video.dmm.co.jp/", safe="")
    return f"https://al.dmm.co.jp/?lurl={encoded}&af_id={aff_id}&ch=link_tool&ch_id=link"


def _pick_onigon_topic_brief(existing_titles: list, existing_slugs: set) -> dict:
    """
    オニゴン本来の目的（FANZA新人セクシー女優紹介・動画セール/キャンペーン攻略・同人ASMR/コミック・VR・見放題）
    に100%合致し、かつ既存記事と一切被らない執筆トピックを自動選定する。
    """
    joined_existing = " ".join(existing_titles).lower()

    # 1. 最優先: newcomers.json に載っている実在の大型新人女優で、まだ個別特集になっていない女優を選ぶ
    newcomers_path = os.path.join(ARTICLES_DIR, "newcomers.json")
    if os.path.exists(newcomers_path):
        try:
            with open(newcomers_path, "r", encoding="utf-8") as f:
                newcomers = json.load(f)
            for nc in newcomers:
                name = (nc.get("stage_name") or "").strip()
                if not name:
                    continue
                if name.lower() not in joined_existing:
                    aff_url = _build_fanza_aff_url(
                        nc.get("affiliate_url") or nc.get("raw_url") or "https://video.dmm.co.jp/"
                    )
                    return {
                        "kind": "newcomer_actress",
                        "topic_title_hint": f"大型新人セクシー女優『{name}』（{nc.get('label_genre', '専属')}）のデビュー作見どころ・注目ポイント＆お得に見る方法",
                        "category": "新人女優特集",
                        "icon": "🌟",
                        "thumbnail": nc.get("package_image_url") or "",
                        "cta_label": f"【FANZA公式】{name}のデビュー作品・無料サンプルを見る ↗",
                        "cta_url": aff_url,
                        "context": (
                            f"【実在の新人女優データ（newcomers.jsonより）】\n"
                            f"- 女優名: {name}\n"
                            f"- レーベル: {nc.get('label_genre', '')}\n"
                            f"- 配信日: {nc.get('debut_month', '')}\n"
                            f"- 公式キャッチコピー: {nc.get('catchcopy', '')}\n"
                            f"- 特徴タグ: {', '.join(nc.get('tags') or [])}\n"
                            f"- ランキング/評価: {nc.get('badge_text', '')} / 星{nc.get('rating', 4.8)}\n"
                            f"- オニゴンコメント素材: {nc.get('onigon_comment', '')}\n"
                            f"- 公式アフィリエイトURL: {aff_url}\n"
                            f"※露骨な性的描写や規約違反ワードは避けつつ、女優の魅力・レーベルの強み・4K画質や無料サンプル動画の見どころ・セールやクーポンでお得に視聴するコツを熱量高く紹介すること。"
                        ),
                    }
        except Exception:
            pass

    # 2. 次点: campaign_intel.json の開催中FANZA/DMMキャンペーンで未執筆のものをピックアップ
    campaign_path = os.path.join(ARTICLES_DIR, "campaign_intel.json")
    if os.path.exists(campaign_path):
        try:
            with open(campaign_path, "r", encoding="utf-8") as f:
                ci = json.load(f)
            for camp in ci.get("all_active_campaigns") or []:
                service = (camp.get("service") or "").strip()
                ctitle = (camp.get("title") or "").strip()
                if not ctitle or "━" in ctitle or service == "DMMスクラッチ":
                    continue
                if any(k in service for k in ("FANZA", "DMMブックス", "アダルト")) and ctitle[:10].lower() not in joined_existing:
                    target_raw = "https://video.dmm.co.jp/"
                    if "ブックス" in service:
                        target_raw = "https://book.dmm.co.jp/"
                    elif "同人" in service:
                        target_raw = "https://www.dmm.co.jp/dc/doujin/"
                    aff_url = _build_fanza_aff_url(target_raw)
                    pts = " / ".join((camp.get("points") or [])[:3])
                    return {
                        "kind": "campaign",
                        "topic_title_hint": f"【{service}開催中】{ctitle}の狙い目・割引率＆賢い買い方まとめ",
                        "category": "セール・キャンペーン速報",
                        "icon": "🔥",
                        "thumbnail": "",
                        "cta_label": f"【公式】{service} {ctitle} 特設会場を見る ↗",
                        "cta_url": aff_url,
                        "context": (
                            f"【実在の開催中キャンペーン情報】\n"
                            f"- サービス: {service}\n"
                            f"- キャンペーン名: {ctitle}\n"
                            f"- 要点: {pts}\n"
                            f"- 公式アフィリエイトURL: {aff_url}\n"
                        ),
                    }
        except Exception:
            pass

    # 3. 固有テーマバンク（FANZA動画・メーカー別特集・セクシー女優選び・セール攻略・同人ASMR・電子コミック・VR・深夜マッチング）
    topic_bank = [
        {
            "key": "s1-moodyz-label-compare",
            "category": "メーカー・女優特集",
            "icon": "🎬",
            "cta_label": "【FANZA公式】S1・MOODYZ人気専属作品セール会場を見る ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "FANZA二大巨頭『S1 NO.1 STYLE』vs『MOODYZ』徹底比較！専属女優の傾向と半額セールで狙うべき名作の選び方",
            "context": "S1（高画質・王道アイドル系専属）とMOODYZ（企画力・大型新人・25周年セール等）の違い、初心者でも外さないチェック方法、セール時の買い方を解説。",
        },
        {
            "key": "ideapocket-kawaii-prestige-guide",
            "category": "メーカー・女優特集",
            "icon": "💎",
            "cta_label": "【FANZA公式】人気メーカー専属デビュー・話題作一覧を見る ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "アイデアポケット・kawaii*・プレステージの違いとは？好みのセクシー女優に最短で出会うメーカー別ガイド",
            "context": "人気3大レーベルの映像美・キャスティング傾向・新人発掘の楽しみ方と、無料サンプル動画と週末セールを組み合わせた失敗しない買い方を解説。",
        },
        {
            "key": "madonna-monroe-mature-label-guide",
            "category": "メーカー・女優特集",
            "icon": "🌹",
            "cta_label": "【FANZA公式】Madonna・MONROE人気作品＆セール一覧へ ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "ドラマ性と演技力で選ぶ大人向け王道レーベル『Madonna』『MONROE』攻略！高評価名作をセールで安く楽しむ方法",
            "context": "ストーリー重視派に支持されるMadonnaやMONROEの特徴、お気に入り登録で30%〜50%OFFセールを待つコツ、DMMプレミアム見放題との使い分けを解説。",
        },
        {
            "key": "fanza-video-30pct-50pct-sale-calendar",
            "category": "セール・キャンペーン速報",
            "icon": "🔥",
            "cta_label": "【FANZA公式】開催中の動画30%〜70%OFFセール会場を見る ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "FANZA動画の大型セール（30%OFF・半額・10円動画）を逃さない年間カレンダーと「お気に入り通知」活用術",
            "context": "週末セール・月末セール・季節の大型キャンペーンの傾向、まとめ買いクーポンの重ね掛け、DMMポイントチャージ還元を併用して実質最安値で買う具体手順。",
        },
        {
            "key": "fanza-streaming-vs-download-4k",
            "category": "動画・視聴ガイド",
            "icon": "📱",
            "cta_label": "【FANZA公式】4K高画質・ストリーミング対応作品をチェック ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "FANZA動画は「ストリーミング」と「ダウンロード」どっちがお得？4K画質の差・スマホ容量・バレない視聴術を徹底比較",
            "context": "HD版・4K版の価格差、DMM TVアプリ/ブラウザ視聴の違い、シークレットモード活用や端末ストレージを消費しない楽しみ方を具体的に解説。",
        },
        {
            "key": "fanza-vr-actress-distance-guide",
            "category": "VR・高画質ガイド",
            "icon": "🥽",
            "cta_label": "【FANZA公式】8K VR人気作品＆100円お試しVR一覧を見る ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "推しのセクシー女優が目の前に！FANZA「8K VR」でハズレを引かないカメラ距離・視点チェック＆セール買いの極意",
            "context": "VR作品ならではの注目ポイント（8K解像度・天井アングル・バイノーラル音声）、初回限定VRセールやワンコインVRから始める失敗しない選び方。",
        },
        {
            "key": "fanza-doujin-10yen-weekend-hunt",
            "category": "同人・ASMR音声",
            "icon": "🎧",
            "cta_label": "【FANZA同人公式】週末10円〜半額セール・音声ランキングへ ↗",
            "cta_url": _build_fanza_aff_url("https://www.dmm.co.jp/dc/doujin/"),
            "topic_title_hint": "FANZA同人の金曜〜月曜セールが熱すぎる！バイノーラルASMR・CG集・同人ゲームを10円〜半額で発掘する検索テク",
            "context": "FANZA同人の絞り込み検索（割引率順・累計ランキング・無料体験版あり・ブラウザ対応）、KU100音声や人気同人ゲームを最安で集める立ち回り。",
        },
        {
            "key": "fanza-books-coupon-manga-guide",
            "category": "電子コミック・無料試し読み",
            "icon": "📚",
            "cta_label": "【FANZAブックス公式】初回クーポン＆1巻無料コーナーを見る ↗",
            "cta_url": _build_fanza_aff_url("https://book.dmm.co.jp/"),
            "topic_title_hint": "FANZAブックスの初回90%OFFクーポン＆スーパーセールで大人向け電子コミックを爆安まとめ買いする手順",
            "context": "初回クーポンの割引上限を最大限に活かすカート調整テク、1巻無料キャンペーンから名作単行本を見つけるコツ、ブラウザ即読みの快適さ。",
        },
        {
            "key": "fanza-tv-plus-vs-standard-guide",
            "category": "見放題サブスク検証",
            "icon": "💎",
            "cta_label": "【DMM公式】DMMプレミアム（FANZA TV見放題）詳細を見る ↗",
            "cta_url": _build_fanza_aff_url("https://premium.dmm.com/"),
            "topic_title_hint": "FANZA TV（月額550円）とFANZA TV Plusの違いを徹底整理！見放題で人気女優の過去名作を漁る最強ルート",
            "context": "月額550円のDMMプレミアムに含まれるFANZA TVと上位プランの違い、無料トライアル/ポイント活用、見放題で推し女優を見つけて新作だけセールで買う戦略。",
        },
        {
            "key": "fanza-best-omnibus-costperf-hack",
            "category": "セール・キャンペーン速報",
            "icon": "💰",
            "cta_label": "【FANZA公式】ベスト・総集編500円セール対象作品を見る ↗",
            "cta_url": _build_fanza_aff_url("https://video.dmm.co.jp/"),
            "topic_title_hint": "収録8時間超えがワンコイン？FANZA「単体ベスト・総集編」を500円セールで狙うとコスパ最強な理由と注意点",
            "context": "単体ベスト盤とメーカー総集編の違い、1分あたり1円以下の異常コスパ、購入前に収録チャプター一覧とサンプル動画を確認すべき理由。",
        },
    ]

    for item in topic_bank:
        if item["key"] not in existing_slugs and item["topic_title_hint"][:14].lower() not in joined_existing:
            return {
                "kind": "fanza_guide",
                "topic_title_hint": item["topic_title_hint"],
                "category": item["category"],
                "icon": item["icon"],
                "thumbnail": "",
                "cta_label": item["cta_label"],
                "cta_url": item["cta_url"],
                "context": item["context"] + f"\n- 公式アフィリエイトURL: {item['cta_url']}",
            }

    # 全バンク消費後は開催日付きの最新FANZA週末セール・注目作まとめを生成
    aff_url = _build_fanza_aff_url("https://video.dmm.co.jp/")
    return {
        "kind": "fanza_latest_roundup",
        "topic_title_hint": f"【{TODAY_STR}最新】今夜チェックすべきFANZA動画セール・注目新人・同人ASMRの賢い選び方",
        "category": "セール・キャンペーン速報",
        "icon": "🔥",
        "thumbnail": "",
        "cta_label": "【FANZA公式】本日のセール・話題の新作ランキングを見る ↗",
        "cta_url": aff_url,
        "context": f"FANZA動画のセール・新人デビュー作・同人ASMR・電子コミックを、無料サンプルとクーポン活用で失敗なく楽しむための最新チェックポイント。\n- 公式アフィリエイトURL: {aff_url}",
    }


def _generate_store3_gemini_article(existing_titles: list, existing_slugs: set, api_key: str):
    """Store 3（オニゴン）向けに、FANZA新人女優・動画キャンペーン・セール攻略・同人ASMR等の本来目的100%の記事をGeminiで重複ゼロ生成"""
    import re as _re
    import time as _time
    import urllib.error as _uerr
    import urllib.request as _ureq

    brief = _pick_onigon_topic_brief(existing_titles, existing_slugs)

    # アクティブな最新Flashモデルを取得
    models = ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3-flash-preview"]
    try:
        req = _ureq.Request(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")
        with _ureq.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        excl = ("tts", "image", "audio", "vision", "embedding", "aqa", "imagen", "robotics", "computer-use")
        found = []
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            if "generateContent" in m.get("supportedGenerationMethods", []) and not any(x in name.lower() for x in excl):
                found.append(name)
        def _prio(n):
            nl = n.lower()
            if nl == "gemini-flash-latest": return 0
            if nl == "gemini-flash-lite-latest": return 1
            if "3" in nl and "flash" in nl and "lite" not in nl: return 2
            if "3" in nl and "flash" in nl: return 3
            return 4
        found.sort(key=_prio)
        if found:
            models = found[:5]
    except Exception:
        pass

    titles_block = "\n".join(f"- {t}" for t in existing_titles[-25:])
    prompt = f"""あなたはFANZA動画・新人セクシー女優特集・10円/500円セール攻略・同人ASMR・電子コミックを案内する深夜のキュレーター「オニゴン」😈です。

【今回の執筆テーマ（必ずこのテーマに沿って書くこと！）】
- テーマ方針: {brief['topic_title_hint']}
- カテゴリ: {brief['category']}
- 素材・公式リンク情報:
{brief['context']}

【絶対厳守ルール】
1. 記事のテーマは必ず **FANZA / DMM の新人セクシー女優・動画キャンペーン・セール攻略・同人ASMR・電子コミック・VR・見放題サブスク** のいずれかに直結させること。
2. **禁止ジャンル（絶対に書いてはいけない）**: 間接照明、アンビエントライト、オーディオブック、一般小説、カフェ、インテリア、ただの睡眠グッズ・一般家電など、FANZA/DMMエンタメと無関係な話題は一切書かないこと！
3. 露骨・過激な性的描写や公序良俗違反の表現は避け、DMMアフィリエイト規約を遵守した「健全でわかりやすい作品レビュー・セール攻略・楽しみ方ガイド」として書くこと。
4. 以下の既存記事タイトルと内容が被らない独自の切り口にすること：
--- 既存記事一覧 ---
{titles_block}
--------------------
5. 過度な煽り（「情弱」「完全詐欺」など）は避け、詳しい友達が本音で教えてくれるような自然で親しみやすいトーンにすること。
6. 記事の最後には必ず、提供された公式アフィリエイトURL（{brief['cta_url']}）への自然な案内リンクを含めること。
7. 出力は必ず以下のJSONスキーマに一致する単一のJSONオブジェクトのみで返してください。

{{
  "slug": "lowercase-english-hyphen-unique-slug",
  "title": "クリックしたくなる自然な見出し（32〜50文字）",
  "category": "{brief['category']}",
  "tags": ["FANZA", "テーマタグ1", "テーマタグ2", "テーマタグ3"],
  "summary": "要点が3秒で伝わる自然な要約（100〜160文字）",
  "reading_time": 4,
  "icon": "{brief['icon']}",
  "x_post_text": "深夜に普通のファンがボソッとつぶやくような自然なX投稿文（60〜110文字・URLなし・テンプレ禁止・テーマの女優名やセール名に触れる）",
  "markdown_content": "# 見出し\\n\\n自然な導入...\\n\\n## 1. ここが注目ポイント\\n\\n具体的な解説・比較表・チェックポイント（1,200〜1,800文字）...\\n\\n## まとめ\\n\\n👉 **[{brief['cta_label']}]({brief['cta_url']})**\\n"
}}
"""
    off_topic_ng = ("間接照明", "アンビエントライト", "オーディオブック", "アロマディフューザー", "観葉植物")
    required_domain_words = ("fanza", "dmm", "女優", "新人", "デビュー", "セール", "動画", "同人", "asmr", "vr", "コミック", "ブックス", "ハッピーメール")

    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.75, "maxOutputTokens": 4096, "responseMimeType": "application/json"},
        }
        for attempt in range(2):
            req = _ureq.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            try:
                with _ureq.urlopen(req, timeout=60) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                txt = body["candidates"][0]["content"]["parts"][0]["text"].strip()
                txt = _re.sub(r"^```(?:json)?\s*", "", txt)
                txt = _re.sub(r"\s*```$", "", txt)
                parsed = json.loads(txt)
                # ドメイン逸脱チェック
                check_blob = (str(parsed.get("title", "")) + " " + str(parsed.get("markdown_content", ""))).lower()
                if any(ng in check_blob for ng in off_topic_ng):
                    print(f"🛡️ [Store 3] 無関係ジャンルをブロック: {parsed.get('title', '')[:40]}")
                    continue
                if not any(w in check_blob for w in required_domain_words):
                    print(f"🛡️ [Store 3] FANZA/DMM関連語不足のためブロック: {parsed.get('title', '')[:40]}")
                    continue
                # 公式アフィリエイトリンクが含まれていなければ末尾に確実に補完
                md_text = str(parsed.get("markdown_content", "")).strip()
                if "al.dmm.co.jp" not in md_text:
                    md_text += f"\n\n---\n\n### 公式チェックリンク\n\n👉 **[{brief['cta_label']}]({brief['cta_url']})**\n"
                    parsed["markdown_content"] = md_text
                if brief.get("thumbnail"):
                    parsed["thumbnail"] = brief["thumbnail"]
                return parsed
            except _uerr.HTTPError as e:
                if e.code in (429, 503) and attempt == 0:
                    _time.sleep(4)
                    continue
                break
            except Exception:
                break
        _time.sleep(1)
    return None


def main():
    import re as _re
    os.makedirs(ARTICLES_DIR, exist_ok=True)

    existing_articles = []
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                existing_articles = json.load(f)
        except Exception:
            existing_articles = []

    existing_slugs = {a["slug"]: a for a in existing_articles}
    existing_titles = {a.get("title", "").strip() for a in existing_articles}

    # 1. 初期記事データ（未存在のみ追加、既存の上書きループはしない）
    for item in INITIAL_ARTICLES_DATA:
        meta = item["meta"]
        slug = meta["slug"]
        if slug not in existing_slugs and meta.get("title", "").strip() not in existing_titles:
            md_path = os.path.join(ARTICLES_DIR, f"{slug}.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(item["markdown"].strip() + "\n")
            existing_slugs[slug] = meta
            existing_titles.add(meta.get("title", "").strip())

    # 2. 日次ストックから未追加（かつタイトル未重複）があれば追加
    today_count = sum(1 for a in existing_slugs.values() if a.get("date") == TODAY_STR)
    added = 0
    if today_count < 2:
        for pool_item in DAILY_POOL:
            slug = pool_item["meta"]["slug"]
            title = pool_item["meta"].get("title", "").strip()
            if slug not in existing_slugs and title not in existing_titles:
                meta = dict(pool_item["meta"])
                meta["date"] = TODAY_STR
                md_path = os.path.join(ARTICLES_DIR, f"{slug}.md")
                with open(md_path, "w", encoding="utf-8") as f:
                    f.write(pool_item["markdown"].strip() + "\n")
                existing_slugs[slug] = meta
                existing_titles.add(title)
                added += 1
                today_count += 1
                print(f"Added unique daily pool article for Store 3: {slug}")
                break

    # 3. Gemini AIでオニゴン本来路線（FANZA新人女優・動画キャンペーン・セール・同人ASMR等）の重複ゼロ新規記事を1本生成
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if added == 0 and today_count < 2 and gemini_key:
        for attempt in range(2):
            raw = _generate_store3_gemini_article(list(existing_titles), set(existing_slugs.keys()), gemini_key)
            if not raw or not isinstance(raw, dict):
                continue
            slug = _re.sub(r"[^a-z0-9\-]", "-", str(raw.get("slug", "")).lower()).strip("-")
            title = str(raw.get("title", "")).strip()
            md = str(raw.get("markdown_content", "")).strip()
            if not slug or not title or len(md) < 300:
                continue
            if slug in existing_slugs or title in existing_titles:
                print(f"🛡️ [Store 3] 重複記事ブロック (attempt {attempt + 1}): {title[:40]}")
                continue
            meta = {
                "slug": slug,
                "title": title,
                "date": TODAY_STR,
                "category": str(raw.get("category", "新人女優特集")).strip(),
                "tags": raw.get("tags") or ["FANZA", "深夜エンタメ"],
                "summary": str(raw.get("summary", title)).strip(),
                "reading_time": int(raw.get("reading_time") or 4),
                "featured": True,
                "icon": str(raw.get("icon", "😈")).strip(),
                "x_post_text": _re.sub(r"https?://\S+", "", str(raw.get("x_post_text", ""))).strip(),
            }
            if raw.get("thumbnail"):
                meta["thumbnail"] = str(raw["thumbnail"]).strip()
            md_path = os.path.join(ARTICLES_DIR, f"{slug}.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md + "\n")
            existing_slugs[slug] = meta
            existing_titles.add(title)
            added += 1
            print(f"✨ [Store 3 Gemini新着記事生成成功] {title[:40]} (slug={slug})")
            break

    # 日付降順でソートして保存
    all_list = sorted(existing_slugs.values(), key=lambda x: x.get("date", ""), reverse=True)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(all_list, f, ensure_ascii=False, indent=2)

    print(f"✅ Store 3 articles updated ({len(all_list)} unique articles total, +{added} new).")


if __name__ == "__main__":
    main()
