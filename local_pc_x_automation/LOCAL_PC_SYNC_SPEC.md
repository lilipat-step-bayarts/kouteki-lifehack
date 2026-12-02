# ローカルPC連携 変更仕様書・実装指示書（X自動投稿・note自動転記・週次レポート）

- **対象リポジトリ**: `lilipat-step-bayarts/kouteki-lifehack`（最新基準コミット: `8ce3252`）
- **対象ローカルフォルダ**: `C:\affi-cite\local_pc_x_automation\`
- **目的**: クラウド側（GitHub Actions）で刷新された **「全5店舗バランス型スケジュール（3/3/2/2/2）＋残タスク自動消化（catchup）」** に合わせて、ローカルPC側の **X自動投稿・note自動転記・Windowsタスクスケジューラ** を漏れなく・衝突なく連携させるための仕様書兼作業指示書。

> **ローカルPC作業時の絶対厳守ルール**
> 1. **`browser_profiles/`**（ログイン済みChromeプロファイル）と **`local_x_state.json` / `local_note_state.json` / `weekly_report_config.json`** は **絶対に削除・上書きしないこと**。
> 2. Windows向けの **`.bat` および `.ps1` ファイルはすべて「100%純ASCII（日本語・絵文字ゼロ）＋ Windows CRLF（`\r\n`）」** で作成すること（Shift-JIS誤読による文字化け・PowerShell構文エラーを物理的に防ぐため）。
> 3. `.bat` ファイルの `echo` 行に未エスケープの `&` を書かないこと（`and` を使う）。

---

## 1. クラウド側（GitHub Actions）最新仕様（確定済み）

クラウド側の記事自動生成（`.github/workflows/daily.yml` ＋ `scripts/dispatch_generation.py`）は以下の通り再設計・稼働済み。

### 1-1. 全5店舗 記事生成タイムテーブル（合計12記事/日）

| 店舗 | 役割・サイト | 1日の生成本数 | 生成時刻（JST） | データ取得元（GitHub Raw JSON） |
|---|---|---:|---|---|
| **1号店 ほぽりん** | 公的制度ハック (`hoporin.lilipat-cosme-bayarts.com`) | **3件/日** | `06:53` / `12:12` / `17:53` | `/main/articles/articles.json` (`id_key: id`) |
| **2号店 イケロ** | コスメ成分ラボ (`lilipat-cosme-bayarts.com`) | **3件/日** | `07:23` / `12:42` / `20:00` | `/main/store2/articles/articles.json` (`id_key: slug`) |
| **3号店 オニゴン** | 深夜エンタメ (`onigon-night-lab.pages.dev`) | **2件/日** | `22:23` / `00:23` | `/main/store3/articles/articles.json` (`id_key: slug`) |
| **4号店 ゼウス** | バズハック速報 (`buzzhack-zeus.pages.dev`) | **2件/日** | `14:15` / `19:15` | `/main/store4/articles/articles.json` (`id_key: slug`) |
| **5号店 ソラ** | 英語インバウンド (`sora.lilipat-cosme-bayarts.com`) | **2件/日** | `08:45` / `21:45` | `/main/store5/articles/articles.json` (`id_key: slug`) |
| **残タスク消化** | 全5店舗 未達分の自動補完 (`catchup`) | 自動監査 | `11:15` / `16:15` / `23:35` | API障害や取りこぼし時に未達店舗のみ補完生成 |

### 1-2. 変更前からの差分（ローカルPC側で対応が必要な箇所）
- **1号店 ほぽりん**: 5件/日 → **3件/日**（`09:53` と `20:53` の生成を廃止）
- **2号店 イケロ**: 1件/日 → **3件/日**（**昼 `12:42`** と **夜 `20:00`** の生成枠を新設）
- **4号店 ゼウス**: 停止状態から **2件/日（`14:15` / `19:15`）** のGeminiオリジナル生成へ復活
- **残タスク消化（`catchup`）**: `11:15` / `16:15` / `23:35` JST に取りこぼし記事が遅れて追加される可能性があるため、ローカルPC側も空き時間の「拾い枠」があると記事とSNS投稿が100%同期する。

---

## 2. ローカルPCプログラム変更仕様（詳細指示）

ローカルPC側のエージェント／開発者は、以下の **4箇所** を順番に改修すること。

### 指示①：`x_browser_bot.py` の投稿スロット＆オニゴン誤爆防止の修正

**現状の課題（要修正）：**
1. 2号店イケロに **20:00生成 → `20:30` 投稿枠** が新設されたが、現在の `store3_onigon` の `active_window` が `20:00〜02:59` になっているため、**`20:30` のイケロ枠でオニゴンも同時に起動・投稿してしまう衝突リスク**がある。
2. 1号店ほぽりんの `10:00` / `21:00` 枠、2号店イケロの `10:30` / `18:30` / `21:30` 枠は記事生成がなくなったため整理が必要。
3. クラウドの `catchup`（`11:15` / `16:15` / `23:35`）で遅れて生成された未投稿記事を確実に拾えるよう、日次投稿上限とスロット整合性を合わせる。

**変更仕様：**
- **`is_within_active_window(acc_cfg, now_jst)`**
  - `day`（ほぽりん・イケロ）：`6 <= h < 22`（維持）
  - `global_peak`（ソラ）：`08:50〜09:29` および `21:50〜22:29`（維持）
  - `night`（オニゴン）：**`22 <= h <= 23` または `0 <= h < 3` に変更**（`20:00〜21:59` を除外し、`20:30` イケロ枠および `22:00` ソラ枠との衝突を完全回避）
- **`is_account_post_slot(key, now_jst)`**
  - `store1_hoporin`: `0 <= m < 30`（`07:05`, `12:20`, `18:05` および `16:20` キャッチアップ枠が担当）
  - `store2_ikero`: `30 <= m < 60`（`07:35`, `12:50`, `20:30` および `11:35` キャッチアップ枠が担当）
  - `store3_onigon`: `22 <= h or h < 3`（`22:35`, `00:35`, `23:45` 枠が担当）
  - `store5_sora`: `08:50〜09:29` または `21:50〜22:29`（維持）
- **各アカウントの1日投稿上限（`daily_post_limit` 相当の確認）**
  - `store1_hoporin`: 最大 **3記事/日**（`07:05`, `12:20`, `18:05`）
  - `store2_ikero`: 最大 **3記事/日**（`07:35`, `12:50`, `20:30`）
  - `store3_onigon`: 最大 **2記事/日**（`22:35`, `00:35`）
  - `store5_sora`: 最大 **2記事/日**（`09:00`, `22:00`）
- **（任意拡張）4号店ゼウス（`store4`）のXアカウントを作る場合**
  - 現時点で `ACCOUNTS` に未登録。Xアカウント開設後に `store4_zeus` を追加し、`14:30` / `19:30` 枠（`remote_articles_url: .../store4/articles/articles.json`）で独立稼働可能。開設までは追加不要。

---

### 指示②：`note_browser_bot.py` の自動連携対応＆専用バッチ作成

**現状の課題（要修正）：**
1. `note_browser_bot.py` は Store 1（ほぽりん）と Store 2（イケロ）の最新未転記記事を GitHub Raw (`articles.json`) から取得できる設計だが、**定期自動実行用の純ASCIIバッチとタスクスケジューラ登録が存在しない**。
2. 既存の `run_note_poster.bat` は対話式（`set /p MODE`）かつ日本語UTF-8のため、タスクスケジューラで自動実行できない。
3. 1回の実行で未転記記事を一気に全件投稿してしまうとnote側のスパム判定リスクがあるため、**1アカウントあたり1回の実行で最大1記事（1日最大3記事）** の安全なレート制御を入れること。

**変更仕様：**
- **`note_browser_bot.py` に追加する安全オプション・制御**：
  - `--headless` オプション対応（タスクスケジューラ実行時に画面を邪魔しない）
  - `--max-per-account 1`（デフォルト `1`：1回の起動で各アカウント最新未転記を1記事だけ転記し、連投スパムを完全防止）
  - 転記済み管理は既存の `local_note_state.json`（`posted_ids`）をそのまま維持
  - 運用モードは引数で切替可能にする：
    - デフォルト（引数なし）：**安全下書き保存モード**（note下書きに保存）
    - `--publish` 指定時：**即時一般公開モード**
- **新規バッチ `run_note_auto.bat`（純ASCII + CRLF）を作成**：
  - 引数 `--auto` 時は `pause` なしで終了（タスクスケジューラ向け）
  - Python自動検出ロジック（`python` → `py -3` → 標準パス）を他バッチと統一
  - 実行例（下書きモード）：`!PYTHON_CMD! note_browser_bot.py --account all --max-per-account 1 --headless`
  - 自動公開にしたい場合は `--publish` を付与（ユーザー方針に合わせて切替）

> **セキュリティ改善推奨（note認証情報）**
> 現在 `note_browser_bot.py` 内の `NOTE_ACCOUNTS` にログイン用認証情報が直書きされている箇所がある。Chromeプロファイル（`browser_profiles/note_store1_hoporin` 等）にログイン済みであればコード直書きは不要なため、可能であればローカル専用の `.gitignore` 対象ファイル（例：`note_config.json`）へ退避し、公開GitHubへ秘密情報を置かない運用へ移行すること。

---

### 指示③：`register_scheduler.ps1` および `setup_windows_scheduler.bat` の新タイムテーブル反映

クラウドの新生成時刻（12記事/日＋catchup 3回）に合わせ、ローカルPCのWindowsタスクスケジューラを以下の **4タスク構成** へ統一する（**必ず純ASCII＋CRLFで記述**）。

| タスク名 | 実行バッチ | 実行スケジュール（JST） | 役割 |
|---|---|---|---|
| **`X_AutoPost_Bot`** | `run_auto_follow.bat --headless` | 毎日 13回：<br>`07:05`, `07:35`, `09:00`, `11:35`, `12:20`, `12:50`, `16:20`, `18:05`, `20:30`, `22:00`, `22:35`, `23:45`, `00:35` | 全店舗のX分散投稿<br>・ほぽりん：`07:05`, `12:20`, `18:05`（＋補完 `16:20`）<br>・イケロ：`07:35`, `12:50`, `20:30`（＋補完 `11:35`）<br>・ソラ：`09:00`, `22:00`<br>・オニゴン：`22:35`, `00:35`（＋補完 `23:45`） |
| **`Note_AutoPost_Bot`** *(新規)* | `run_note_auto.bat --auto` | 毎日 3回：<br>`08:15`, `13:30`, `20:55` | ほぽりん・イケロの新着記事をnoteへ自動転記（各回1記事ずつ、X投稿・Chrome競合を避けたオフピーク時刻） |
| **`X_WeeklyViralReport`** | `run_weekly_report_now.bat --auto` | 毎週土曜 `09:05` | 全4アカウントPV分析→専用ページ公開→週次レポートメール送信（既存維持） |
| **`X_WeeklyApprovalWatcher`** | `check_weekly_approval.bat --auto` | 毎時 `:15` | 専用ページの「Yes」承認を検知してX分析投稿を自動実行（既存維持） |

---

### 指示④：`update_from_github.bat` の同期リスト更新

新規作成する `run_note_auto.bat` および更新した `note_browser_bot.py`・`LOCAL_PC_SYNC_SPEC.md` を `update_from_github.bat` の `call :download` リストへ追加すること。

---

## 3. 変更適用後の検証チェックリスト（ローカルPC側）

改修完了後、ローカルPCで以下を順に確認して完了とする：

1. **文字コード＆改行検査（必須）**
   - すべての `.bat` / `.ps1` ファイルが **純ASCII・CRLF (`bare_LF=0`)・`echo` 行に未エスケープ `&` なし** であることを確認。
2. **Xボット診断チェック**
   - `python x_browser_bot.py --diagnose --headless` を実行し、4アカウントすべてログイン正常＆最新 `articles.json` 取得OKを確認。
   - `20:30` 時点で `is_within_active_window` が **イケロ=True / オニゴン=False** になることを単体テスト確認。
3. **noteボット単体テスト**
   - `python note_browser_bot.py --account all --max-per-account 1` で、ほぽりん・イケロそれぞれ1記事ずつ重複なく下書き保存（または公開）されることを確認。
4. **タスクスケジューラ再登録**
   - `setup_windows_scheduler.bat` を右クリック **「管理者として実行」** し、4タスク（`X_AutoPost_Bot` / `Note_AutoPost_Bot` / `X_WeeklyViralReport` / `X_WeeklyApprovalWatcher`）すべてが `Ready` になることを確認。

---

## 4. ローカルPC側エージェントへそのまま渡せる指示プロンプト（コピペ用）

```text
C:\affi-cite\local_pc_x_automation\LOCAL_PC_SYNC_SPEC.md を読み込み、セクション2（指示①〜④）およびセクション3（検証チェックリスト）の通りにローカルPC側のプログラムを改修してください。

厳守事項：
- browser_profiles/、local_x_state.json、local_note_state.json、weekly_report_config.json は絶対に削除・初期化しないこと。
- .bat および .ps1 ファイルはすべて 100% 純ASCII（日本語・絵文字ゼロ）＋ Windows CRLF で保存すること。
- noteの自動転記モードはまず「安全下書き保存モード（--publish なし）」で設定し、動作確認後に公開モードへ切り替えられる設計にすること。
- 改修後、セクション3の検証チェックリストをすべて実行して結果を報告すること。
```
