# ローカルPC引き継ぎ・セットアップ指示書：5号店「Sora's Japan Notebook」（@SoraJapanNote）

> このドキュメントは、自宅のローカルPC（またはローカルPC上のAIエージェント）へ現状の構成・変更内容・セットアップ手順を引き継ぐための完全ガイドです。

---

## 1. 現在のシステム全体構成（1〜5号店）

リポジトリ：`https://github.com/lilipat-step-bayarts/kouteki-lifehack`（ブランチ：`main`）

| 店舗 | キャラ | Xアカウント | 本番URL | 主な役割・ステータス |
| :--- | :--- | :--- | :--- | :--- |
| **1号店** | ほぽりん 🐧 | `@ramune_lilipat` | `https://hoporin.lilipat-cosme-bayarts.com` | 公的制度ハック（稼働中） |
| **2号店** | イケロ 🦊 | `@ikero_lab` | `https://lilipat-cosme-bayarts.com` | コスメ成分ラボ（AdSense審査中・重複27記事を301統合＆薬機法是正済み・1日1記事制御） |
| **3号店** | オニゴン 😈 | `@Onigon_yfks` | `https://onigon-night-lab.pages.dev` | 夜間エンタメ（稼働中） |
| **4号店** | ゼウス ⚡ | — | `https://buzzhack-zeus.pages.dev` | バズハック速報 |
| **5号店（新設）** | **ソラ（ツバメ）🐦** | **`@SoraJapanNote`** | **`https://sora.lilipat-cosme-bayarts.com`** | **英語圏インバウンド特化メディア（Cloudflare Pages: `sora-japan-notebook`・稼働開始！）** |

---

## 2. 5号店「Sora's Japan Notebook」の設計＆収益化状況

- **ターゲット**：米国・英国・欧州・豪州などの英語圏訪日旅行者（英語100%）
- **コンテンツ3本柱**：
  1. **1 Spot, 1 Souvenir**：1観光地×1お土産の歴史・裏話・日持ち/税関/アレルギー実用チェック
  2. **Konbini & Seasonal**：毎週火曜発売のコンビニ限定・季節お菓子・ご当地お菓子（※終了予定日を過ぎると自動で「Seasonal Archive」バナーに切替）
  3. **Etiquette & Insider**：日本のマナー＆裏事情（お通し、新幹線大型荷物ルール、ゴミ箱、神社と寺の参拝作法など）
- **著作権・SNSルール**：
  - 全記事オリジナルの **日本アニメ・マンガ調イラスト** のみ使用（既存ブランドロゴ・版権キャラなし）
  - SNS確認・埋め込みは **X（Twitter）のみに厳格限定**
- **マネタイズ設定（すべて本番反映済み）**：
  - **Travelpayouts Drive**：`<head>` にタグ（`https://emrld.ltd/NjA5NzI0.js?t=609724`）設置・所有権確認完了、`Switch Links` ON（Viator / GetYourGuide / Klook / Airalo の自動変換。初回プログラム審査待ち）
  - **Google AdSense**：`ca-pub-3133098627249534` および `ads.txt` 設置済み（親ドメイン `lilipat-cosme-bayarts.com` の審査通過待ち）
  - **Google Search Console**：ドメインプロパティ `lilipat-cosme-bayarts.com` 登録済み

---

## 3. クラウド自動生成 ⇄ ローカルPC X自動投稿のタイムテーブル

### クラウド側（GitHub Actions：`.github/workflows/daily.yml` ＋ `scripts/dispatch_generation.py`）
欧米のX閲覧ピークに合わせて、**1日2回** `store5/scripts/generate_articles.py`（Gemini API）が新記事＋英語X投稿文（`x_post_text` / `x_reply_text`）を自動生成し、`store5/dist` をビルド＆Cloudflare Pagesへ自動デプロイします（1〜3号店のcronと衝突ゼロ）。

| 枠 | クラウド自動生成 (JST) | ローカルPC X投稿 (JST) | 狙う欧米の現地ピーク時間 |
| :--- | :--- | :--- | :--- |
| **枠①：米国夜ピーク** | **08:45 JST** (`45 23 * * *`) | **09:00 JST** | 🇺🇸 NY **19:00** / LA **16:00** |
| **枠②：米欧ダブルピーク** | **21:45 JST** (`45 12 * * *`) | **22:00 JST** | 🇺🇸 NY **08:00** / 🇬🇧 ロンドン **13:00** / 🇪🇺 パリ **14:00** |

### ローカルPC側（`local_pc_x_automation/x_browser_bot.py`）の動作仕様
- `ACCOUNTS["store5_sora"]` として `@SoraJapanNote` を統合済み
- GitHub上の最新 `store5/articles/articles.json` と対応するアニメ調イラスト（`store5/assets/*.jpg`）を自動取得
- **1投稿目（親ポスト）**：アニメ調イラスト添付 ＋ 英語本文（`x_post_text`・外部URLなし・ハッシュタグ1〜2個）
- **自動ツリー返信（リプライ）**：`x_reply_text` ＋ `https://sora.lilipat-cosme-bayarts.com/articles/<slug>/`
- **稼働時間帯（`active_window: "global_peak"`）**：`08:50〜09:29 JST` および `21:50〜22:29 JST`（1日最大2投稿、最小間隔300分）
- **凍結防止の安全上限**：フォローバック2件/回・新規フォロー2件/回・いいね2件/回（1日上限6件）、検索キーワードは `#JapanTravel lang:en` 等の英語圏日本旅行クラスタに限定

---

## 4. ローカルPC側で同期すべきファイルと注意事項

### 更新・追加された5ファイル（`local_pc_x_automation/` 内）
1. `x_browser_bot.py`（`store5_sora` 対応済み）
2. `register_scheduler.ps1`（`09:00` と `22:00` トリガー追加済み）
3. `login_store5_only.bat`（新規・`@SoraJapanNote` 初回ログイン保存用）
4. `test_post_store5.bat`（新規・`@SoraJapanNote` 即時テスト投稿用）
5. `update_from_github.bat`（強化・Git未導入PCでもPowerShell経由で最新ファイルを直接取得可能）

### ⚠️ 絶対に削除・上書きしてはいけない既存ローカルデータ
- **`browser_profiles/`**（1〜3号店のXログインセッションが保存されている）
- **`local_x_state.json`**（各号店の投稿済み記事ID・フォロー履歴・いいね上限カウンタが保存されている）

### ⚠️ Windows `.bat` ファイルの注意点
- `.bat` ファイルは必ず **純ASCII（英語のみ）＋ Windows標準CRLF（`\r\n`）改行** を維持してください（LF＋日本語UTF-8だと `cmd.exe` が構文エラーで一瞬で終了します。リポジトリ直下の `.gitattributes` で `*.bat text eol=crlf` を設定済み）。

---

## 5. ローカルPCでのセットアップ＆動作確認手順

ローカルPC（Windows）の `local_pc_x_automation` フォルダ上で、以下を上から順に実行してください。

### Step 1：最新5ファイルの同期
- **Gitクローン済みの場合**：`git pull origin main`
- **非Gitフォルダの場合**：最新の `update_from_github.bat` を実行、またはGitHub（`https://github.com/lilipat-step-bayarts/kouteki-lifehack`）の `Download ZIP` から上記5ファイルだけを上書きコピー（`browser_profiles/` と `local_x_state.json` は保持）

### Step 2：`@SoraJapanNote` の初回ログインセッション保存
```bat
login_store5_only.bat
```
（または `python x_browser_bot.py --login --account store5_sora`）
- 開いたChromeで **`@SoraJapanNote`** にログインし、ホーム画面が表示されたらブラウザを閉じる。
- `browser_profiles/store5_sora/` にセッションが保存されます。

### Step 3：5号店ソラの初回テスト投稿（1件確認）
```bat
test_post_store5.bat
```
（または `python x_browser_bot.py --account store5_sora --force --post-only`）
- `@SoraJapanNote` に **アニメ調イラスト付き英語ポスト** と **リプライ欄の記事URL** が正常に投稿されることを確認。

### Step 4：Windowsタスクスケジューラの更新（09:00 & 22:00 追加）
- `setup_windows_scheduler.bat` を **右クリック →「管理者として実行」**
- `X_AutoPost_Bot` タスクのトリガー一覧に **`09:00`** と **`22:00`** が追加されていることを確認（全14トリガー：`07:00, 07:30, 09:00, 10:00, 10:30, 12:15, 12:45, 18:00, 18:30, 21:00, 21:30, 22:00, 22:30, 00:30`）。

### Step 5：全4アカウント（1・2・3・5号店）の一括診断
```bat
python x_browser_bot.py --diagnose --headless
```
- `store1_hoporin`, `store2_ikero`, `store3_onigon`, `store5_sora` のすべてが **「✅ 正常にログイン中！」** かつ記事取得OKになっていれば完全稼働準備完了です！

---

## 6. 全アカウント共通：PVが伸びた投稿の自動分析＆反響まとめ投稿（新機能）

全4アカウント（ほぽりん・イケロ・オニゴン・ソラ）の直近ポストから **PV（表示回数）・いいね・RT・返信** をPlaywrightで自動収集（`$0.00`）し、伸びた投稿の勝ちパターン分析＆振り返り分析ポストの作成・投稿ができます。

- **`run_analytics_report.bat`**（PV収集＆勝ちパターン分析レポート生成）
  - 実行すると `analytics\x_analytics.json` と見やすいレポート **`analytics\viral_report.md`** を自動作成して開きます。
  - 平均PV比（倍率）・エンゲージメント率・最強時間帯・伸びたフック要因（数字/疑問/画像/括弧）を自動算出します。
- **`post_viral_analysis.bat`**（伸びた投稿の深掘り・反響まとめ分析ポスト投稿）
  - まず全アカウントの分析投稿案を画面プレビュー表示 → **`Y` を入力した場合のみ** Xへ本番投稿します（誤爆防止・同一TOP投稿の重複投稿防止ガード付き）。
  - 親ポストには外部URLを入れず、リプライ欄に該当記事URL＆元バズポストURLを自動返信します。
  - 特定アカウントだけ実行したい場合：
    `python x_analytics_bot.py --account store5_sora --collect --post-recap --headless`

---

## 7. 毎週土曜 朝9:00 週次バズレポートメール＆本人専用「Yes / No」改善承認システム

毎週土曜の朝（`09:05 JST`、09:00のソラ投稿とChrome競合を避けるため5分ずらし）に全4アカウントを自動収集・分析し、**本人専用の非公開Cloudflareページ**（`https://viral-report-hub.store2-cosme.workers.dev`）へアップロードしてメールをお届けします。

### 仕組み
1. 毎週土曜 09:05 に `run_weekly_report_now.bat --auto` が自動実行され、メールが届きます。
2. メール内の専用リンクを開き、あなた専用のパスコードを入力すると週次レポートと改善案が表示されます。
3. ページ下部の **「✅ Yes（改善を実施する）」** または **「❌ No（今週は何もしない）」** のどちらかを押します。
   - **Yes の場合**：
     - ① GitHub側の `analytics_strategy/winning_strategy.json` が自動更新され、次週からのGemini記事＆X投稿生成に勝ちパターンが反映されます。
     - ② ローカルPCの `check_weekly_approval.bat`（毎時自動チェック）が承認を検知し、承認された週次バズ分析投稿をXへ自動投稿します。
   - **No の場合**：何も変更・投稿しません。

### 初回セットアップ（1回だけ）
1. GitHub リポジトリの **Settings → Secrets and variables → Actions** に以下を登録し、Actions から `Deploy Private Weekly Viral Report Worker` を1回手動実行（Run workflow）：
   - `WEEKLY_REPORT_API_SECRET`: 任意の長いランダム文字列（ローカルPCとWorkerの通信用秘密鍵）
   - `WEEKLY_REPORT_PASSCODE`: 専用レポートページを開くときのあなた専用パスコード（暗証番号など）
   - `WEEKLY_REPORT_GH_TOKEN`（推奨）: GitHub Fine-grained PAT（対象リポジトリの `Contents: Read and write` 権限。Yesクリック時に即座にGeminiプロンプト戦略を更新）
2. ローカルPCで `update_from_github.bat` を実行して最新ファイルを取得。
3. **`setup_weekly_report.bat`** をダブルクリックし、Worker URL（EnterでデフォルトOK）・`API_SECRET`・Gmailアドレス・Gmailアプリパスワードを入力してテストメール確認。
4. **`setup_windows_scheduler.bat`** を右クリック「管理者として実行」し、土曜09:05の週次レポート送信タスク＆毎時承認ウォッチャーを登録。
5. 今すぐ試したい場合は **`run_weekly_report_now.bat`** をダブルクリック！

