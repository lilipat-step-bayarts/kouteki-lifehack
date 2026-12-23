#!/usr/bin/env python3
"""
公的情報・生活ハック記事の自動生成・蓄積スクリプト
【AdSense審査対策・完全重複排除エンジン搭載】
・過去に公開された全記事のタイトル・IDをチェックし、同一内容・同一タイトルの再生成を100%禁止
・厚労省、国税庁、こども家庭庁、経産省等の実在する公的制度データベースから未執筆テーマのみを追加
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


# 未執筆の公的制度・給付金・税制テーマプール（順次解放・重複絶対禁止）
STORE1_TOPIC_POOL = [
    {
        "id": "kaigo-kyuugyou-kyuufukin-2026",
        "category": "介護支援・休業給付金",
        "title": "【親の介護で離職するな】国から給料の67%が最大93日分支給される『介護休業給付金』と会社を辞めずに親を救う合法的ロードマップ",
        "summary": "親が突然倒れたり要介護になったとき、絶対にやってはいけないのが「会社を辞めて自分で介護すること」です。国から給料の67%が非課税・社保免除で最大93日分支給される『介護休業給付金』を使い、自分が介護するのではなく「プロの介護体制を整える」ための合法的申請手順を整理します。",
        "target_audience": [
            "親や配偶者、祖父母が要介護状態（要介護2以上目安）になり仕事を休む必要がある方",
            "雇用保険に加入しており、過去2年間に12ヶ月以上の被保険者期間がある方",
            "介護のために仕事を辞めようか悩んでいる会社員・公務員・パート"
        ],
        "benefit_amount": "休業前賃金の67%（非課税・社保免除で実質手取り約80%）。家族1人につき通算93日まで最大3回分割受給可能",
        "table_headers": ["休業前月収（額面）", "月額給付額（非課税）", "実質手取りカバー率", "93日間（約3ヶ月）支給総額"],
        "table_rows": [
            ["月収 25万円", "約 16.7万円", "通常手取りの約80%", "約 50.1万円"],
            ["月収 35万円", "約 23.4万円", "通常手取りの約80%", "約 70.2万円"],
            ["月収 45万円", "約 30.1万円", "通常手取りの約80%", "約 90.3万円"]
        ],
        "steps": [
            {"step": "Step 1", "title": "親の主治医や地域包括支援センターに相談し要介護認定を申請", "desc": "ケアマネジャーを選定し、デイサービスやショートステイ等のケアプラン策定を開始します。"},
            {"step": "Step 2", "title": "会社の人事・総務へ休業開始の2週間前までに『介護休業申出書』を提出", "desc": "体制を組むための期間として最大3回に分割して取得できます。"},
            {"step": "Step 3", "title": "ハローワークへ申請書類を提出し、指定口座へ非課税振込", "desc": "雇用保険から直接非課税で振り込まれ、社会保険料も免除されます。"}
        ],
        "faq": [
            {"q": "93日間をまとめて使わないといけませんか？", "a": "対象家族1人につき通算93日を最大3回まで分割して取得できます。"},
            {"q": "休業中に少しだけ出勤した場合は？", "a": "1ヶ月の就業日数が10日以下（または80時間以下）なら全額受給可能です。"}
        ],
        "hoporin_tip": "介護休業は『自分で介護するための休み』ではなく『仕事と介護を両立するプロの体制を組むための期間』です！絶対に離職せず給付金を活用してくださいね🐧！",
        "source_name": "厚生労働省「介護休業給付について」",
        "source_url": "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000158665.html",
        "date": "2026-11-23"
    },
    {
        "id": "kougaku-kaigo-gassan-2026",
        "category": "医療・介護費還付",
        "title": "【年間最大数十万円の還付】医療と介護の両方を払っている世帯は必見！『高額医療・高額介護合算制度』の申請漏れを防ぐ全手順",
        "summary": "1年間に支払った医療保険と介護保険の自己負担額を合算し、自己負担限度額を超えた分が口座に現金で戻ってくる公的制度。役所から自動通知が来ない自治体も多いため、世帯合算の要件と申請方法を解説します。",
        "target_audience": [
            "同じ世帯内に医療費と介護サービス費用の両方を支払っている家族がいる世帯",
            "親のデイサービスやショートステイ代、通院治療費の負担が重い現役世代",
            "自己負担割合が1割〜3割で年間合算額が56万円（所得区分による）を超える世帯"
        ],
        "benefit_amount": "所得区分に応じて年間合算限度額（年34万〜212万円等）を超えた額を全額現金還付（平均数万円〜数十万円）",
        "table_headers": ["所得区分（70歳以上例）", "医療＋介護 年間自己負担限度額", "申請窓口", "必要書類"],
        "table_rows": [
            ["現役並み所得者（年収約770万〜）", "年141万円（世帯合算）", "加入する健康保険組合 / 国保窓口", "支給申請書兼自己負担額証明書"],
            ["一般世帯（年収約370万〜770万）", "年56万円（世帯合算）", "市区町村の後期高齢者医療・国保窓口", "領収書・マイナンバー・振込口座"],
            ["低所得世帯（住民税非課税世帯）", "年31万円（世帯合算）", "市区町村の介護保険窓口", "介護保険自己負担額証明書"],
            ["低所得世帯（年金収入80万円以下）", "年19万円（世帯合算）", "市区町村の福祉・国保担当課", "年金振込通知書等の所得証明"]
        ],
        "steps": [
            {"step": "Step 1", "title": "毎年7月31日時点の医療保険窓口に『介護保険自己負担額証明書』を提出", "desc": "計算期間は毎年8月1日〜翌年7月31日の1年間。介護保険側で証明書の交付を受けます。"},
            {"step": "Step 2", "title": "健康保険（国保・協会けんぽ・健保組合）へ合算申請書を提出", "desc": "医療保険側で合算計算が行われ、支給決定通知書が届きます。"},
            {"step": "Step 3", "title": "指定口座へ医療保険・介護保険それぞれから現金が按分振込", "desc": "申請から約2〜3ヶ月でそれぞれの保険者から指定口座に還付金が直接振り込まれます。"}
        ],
        "faq": [
            {"q": "別居している親の介護費用も合算できますか？", "a": "住民票が別で健康保険の扶養に入っていない場合は合算できません。同一世帯で同じ医療保険に加入していることが条件です。"},
            {"q": "過去の分はさかのぼって請求できますか？", "a": "計算期間の翌日（8月1日）から2年以内であれば、過去2年分までさかのぼって請求が可能です。"}
        ],
        "hoporin_tip": "月ごとの『高額療養費』や『高額介護サービス費』を使っていても、さらに年単位で合算してダブルで戻ってくるのがこの制度の凄さです！申請しないと1円も戻らないので絶対チェックしてくださいね🐧！",
        "source_name": "厚生労働省「高額医療・高額介護合算制度について」",
        "source_url": "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/kenkou_iryou/iryouhoken/juuyou/kougakuiryou/index.html",
        "date": "2026-11-16"
    },
    {
        "id": "shougai-nenkin-seishin-tsuuin-2026",
        "category": "年金・健康支援",
        "title": "【うつ病・適応障害も対象】仕事を休職・退職した人が知るべき『障害年金』年70万円〜150万円以上の受給要件と初診日の壁",
        "summary": "身体の障害だけでなく、うつ病・双極性障害・パニック障害・がん治療・糖尿病合併症などでも受給できる『障害年金』。働きながらでも要件を満たせば受け取れる国の重要保障と、初診日証明のポイントを解説します。",
        "target_audience": [
            "うつ病やメンタル疾患、慢性疾患で日常生活や就労に著しい制限がある方",
            "傷病手当金の受給期間（1年6ヶ月）が終わりそうでその後の収入が不安な方",
            "障害手帳を持っていなくても障害年金が受け取れるか知りたい方"
        ],
        "benefit_amount": "障害基礎年金2級で年約81.6万円、障害厚生年金なら報酬比例部分が加算され年100万〜180万円超＋子の加算",
        "table_headers": ["年金の種類", "加入要件（初診日時点）", "対象等級", "年金額目安（単身）"],
        "table_rows": [
            ["障害基礎年金", "初診日に国民年金に加入（自営業・無職・主婦等）", "1級・2級", "1級: 約102万円/年、2級: 約81.6万円/年"],
            ["障害厚生年金", "初診日に厚生年金に加入（会社員・公務員）", "1級・2級・3級・手当金", "基礎年金＋報酬比例年金（3級最低保障約61万円/年）"],
            ["障害手当金（一時金）", "初診日に厚生年金加入で3級より軽度の後遺障害", "一時金のみ", "最低保障額 約122万円（一括支給）"],
            ["特別障害給付金", "国民年金任意加入の対象だった学生時代の初診", "1級・2級", "1級: 約5.3万円/月、2級: 約4.2万円/月"]
        ],
        "steps": [
            {"step": "Step 1", "title": "『初診日』を特定し、保険料納付要件を満たしているか年金事務所で確認", "desc": "初診日の前日において、直近1年間に未納がないか、または全期間の3分の2以上納付済である必要があります。"},
            {"step": "Step 2", "title": "初診の病院で『受診状況等証明書』を取得し、現在の主治医に診断書を依頼", "desc": "精神障害の場合は、就労不能状態や日常生活能力の判定（日常生活の困難度）が審査の核心になります。"},
            {"step": "Step 3", "title": "本人が記載する『病歴・就労状況等申立書』を作成して年金事務所へ提出", "desc": "発病から現在までの通院歴、仕事への支障、家族の支援状況を事実に基づき具体的に書き込みます。"}
        ],
        "faq": [
            {"q": "仕事を続けていたら受給できませんか？", "a": "障害厚生年金3級であれば、会社員として働きながら受給している方も多数います。2級以上でも就労形態や職場の配慮状況によって受給可能です。"},
            {"q": "障害者手帳がないと申請できませんか？", "a": "障害者手帳と障害年金は全く別の制度・基準です。手帳を持っていなくても年金の申請・受給は可能です。"}
        ],
        "hoporin_tip": "一番の落とし穴は『一番最初に心療内科やメンタルクリニックに行った日（初診日）』のカルテが廃棄されてしまうことです！病院のカルテ保存義務は5年なので、迷ったら今すぐ初診証明だけ取っておきましょう🐧！",
        "source_name": "日本年金機構「障害年金制度のご案内」",
        "source_url": "https://www.nenkin.go.jp/service/jukyu/shougainenkin/jukyu-yoken/20150401-01.html",
        "date": "2026-11-17"
    },
    {
        "id": "jiritsushien-iryou-seishin-1wari-2026",
        "category": "医療費軽減制度",
        "title": "【心療内科・精神科の通院費が1割負担に】処方薬やカウンセリング代が激減する『自立支援医療（精神通院医療）』の申請手順と所得制限",
        "summary": "不眠症、うつ病、適応障害、パニック障害などで定期的に心療内科・精神科に通院している方の自己負担が3割から『1割』に下がる国の公的支援。薬局での調剤代も1割になるため、毎月の医療費負担を大幅に削減できます。",
        "target_audience": [
            "心療内科や精神科に月1〜2回定期通院し、抗うつ薬や睡眠薬を処方されている方",
            "診察代と薬代で毎月数千円〜1万円以上の出費が続いている方",
            "自己負担上限額（月2,500円〜20,000円）が適用される条件を知りたい方"
        ],
        "benefit_amount": "通院医療費と処方薬代の窓口負担が3割→1割に軽減＋世帯所得に応じた月額自己負担上限額（年数万円〜十数万円節約）",
        "table_headers": ["世帯の課税状況", "世帯所得・年収目安", "月額自己負担上限額（一般）", "「重度かつ継続」の場合"],
        "table_rows": [
            ["生活保護世帯", "生活保護受給世帯", "0円（全額公費）", "0円"],
            ["低所得1（市町村民税非課税）", "障害年金等を含む年収80万円以下", "2,500円/月", "2,500円/月"],
            ["低所得2（市町村民税非課税）", "年収80万円超〜非課税世帯", "5,000円/月", "5,000円/月"],
            ["中間所得1（市町村民税課税）", "市町村民税（所得割）3.3万円未満", "医療保険の自己負担限度額", "5,000円/月"],
            ["中間所得2（市町村民税課税）", "市町村民税（所得割）23.5万円未満", "医療保険の自己負担限度額", "10,000円/月"]
        ],
        "steps": [
            {"step": "Step 1", "title": "通院中の主治医に『自立支援医療用の診断書』の作成を依頼", "desc": "病院窓口で「自立支援医療を申請したい」と伝えると、指定様式の診断書を発行してもらえます。"},
            {"step": "Step 2", "title": "市区町村の障害福祉窓口（保健福祉センター等）へ必要書類を提出", "desc": "診断書、健康保険証、世帯全員の住民票・課税証明書を持参して申請します。"},
            {"step": "Step 3", "title": "『受給者証』が交付されたら、指定の病院と薬局の窓口で提示", "desc": "申請日から即座に適用（控えの提示で1割負担精算）され、有効期間は1年間（毎年更新）です。"}
        ],
        "faq": [
            {"q": "会社にバレずに申請できますか？", "a": "役所の福祉窓口での手続きとなり、会社への通知は一切行きません。安心して個人で申請できます。"},
            {"q": "複数の病院や薬局で使えますか？", "a": "原則として受給者証に登録した指定医療機関（主たる病院1箇所＋薬局1〜2箇所）でのみ1割負担が適用されます。"}
        ],
        "hoporin_tip": "病院の先生や受付からは積極的に教えてくれないことが多いですが、申請した当日の診察代・薬代から1割になります！月々の医療費が半額以下になるので、通院中の方はすぐ先生に相談してくださいね🐧！",
        "source_name": "厚生労働省「自立支援医療（精神通院医療）の概要」",
        "source_url": "https://www.mhlw.go.jp/bunya/shougaihoken/jiritsu/seishin.html",
        "date": "2026-11-18"
    },
    {
        "id": "shoutotsugyou-kyuufukin-60sai-2026",
        "category": "シニア雇用・給付金",
        "title": "【60歳以降も働く人の特権】給料が下がっても国が最大15%補填する『高年齢雇用継続給付』と年金併給調整のリアル",
        "summary": "定年再雇用で60歳以降の給料が60歳到達時と比べて75%未満に激減した際、ハローワークから毎月給料の最大15%（2025年以降新規受給者は最大10%）が現金支給される雇用保険のセーフティネット制度を詳しく解説します。",
        "target_audience": [
            "60歳で定年を迎え、同じ会社で再雇用（嘱託・契約）として働く予定の会社員",
            "定年後に給料が30〜50%カットされ、手取りが大幅に減ってしまう方",
            "在職老齢年金とどちらが得か、併給時の支給停止ルールを知りたい方"
        ],
        "benefit_amount": "毎月の賃金の最大15%（新規受給者は最大10%・上限月額約40万円台まで）を65歳になるまで非課税で毎月支給",
        "table_headers": ["給与低下率（60歳時点比）", "支給率（〜2025年3月受給開始）", "新支給率（2025年4月〜受給開始）", "支給の有無"],
        "table_rows": [
            ["61%以下に低下", "各月の賃金の15%", "各月の賃金の10%", "満額支給"],
            ["65%程度に低下", "各月の賃金の約9.1%", "各月の賃金の約6.1%", "減額支給"],
            ["70%程度に低下", "各月の賃金の約3.4%", "各月の賃金の約2.3%", "減額支給"],
            ["75%以上に維持", "0%（不支給）", "0%（不支給）", "支給なし"]
        ],
        "steps": [
            {"step": "Step 1", "title": "会社の人事・総務を通じてハローワークへ『受給資格確認』手続き", "desc": "60歳到達時の賃金月額証明書を会社からハローワークへ提出してもらいます。"},
            {"step": "Step 2", "title": "2ヶ月に1回、会社経由（または本人）で支給申請書を提出", "desc": "実際の各月の賃金支払額に基づき、給付額が計算されます。"},
            {"step": "Step 3", "title": "ハローワークから指定の個人口座へ直接非課税で振込", "desc": "所得税・住民税は非課税で、社会保険料の対象にもならない純粋な手取り収入となります。"}
        ],
        "faq": [
            {"q": "給付金をもらうと厚生年金がカットされますか？", "a": "60〜64歳で特別支給の老齢厚生年金をもらっている場合、年金の一部（標準報酬月額の最大4.8〜6%相当）が併給調整で支給停止されます。"},
            {"q": "パートやアルバイトに雇用形態が変わっても対象になりますか？", "a": "週20時間以上勤務し、雇用保険の被保険者であればパートや契約社員でも対象になります。"}
        ],
        "hoporin_tip": "給与明細を見て『こんなに減ったのか…』と落ち込む前に、必ず会社にこの給付金の手続きを依頼してください！非課税で年数十万円単位の手取り補填になる超重要制度です🐧！",
        "source_name": "厚生労働省・ハローワーク「高年齢雇用継続給付について」",
        "source_url": "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000135090.html",
        "date": "2026-11-19"
    },
    {
        "id": "jutaku-kounyuu-subsidies-kodomo-2026",
        "category": "住まい・建築補助",
        "title": "【新築・リフォームで最大100万円超】子育て世帯・若者夫婦が住宅を買う・改修するなら必須！『子育てエコホーム支援事業』の交付条件と申請期限",
        "summary": "高い省エネ性能（長期優良住宅・ZEH住宅）を持つ新築住宅の購入で最大100万円、既存住宅のリフォーム改修で最大30万〜60万円の国費補助金が支給される支援策。予算消化状況と対象機器の選び方を整理します。",
        "target_audience": [
            "これから注文住宅の新築や新築分譲一戸建て・マンションの購入を予定している子育て・若者世帯",
            "キッチンや浴室、節水トイレ、高断熱浴槽、断熱窓へのリフォームを検討中の方",
            "補助金をハウスメーカーや工務店の値引きと併用して住宅購入コストを下げたい方"
        ],
        "benefit_amount": "新築購入で最大100万円/戸（長期優良住宅）、リフォームで最大20万〜60万円/戸の国費直接補助",
        "table_headers": ["事業区分", "住宅の性能レベル", "対象世帯", "補助金額（1戸あたり）"],
        "table_rows": [
            ["注文住宅の新築", "長期優良住宅（耐震・省エネ最高等級）", "子育て世帯または若者夫婦世帯", "100万円/戸"],
            ["新築分譲住宅の購入", "ZEH住宅（強化外皮基準＋再生可能エネ）", "子育て世帯または若者夫婦世帯", "80万円/戸"],
            ["既存住宅のリフォーム", "窓・ドアの断熱改修＋節水トイレ・高断熱浴槽", "全世帯（子育て世帯は上限引上げ）", "最大30万〜60万円/戸"],
            ["先進的窓リノベ事業併用", "既存住宅の内窓設置・外窓交換", "全世帯対象", "最大200万円（工事費の約50%補助）"]
        ],
        "steps": [
            {"step": "Step 1", "title": "登録事業者（ハウスメーカー・工務店・リフォーム会社）と工事請負契約", "desc": "施主個人が国に直接申請するのではなく、登録事業者が代理申請を行います。"},
            {"step": "Step 2", "title": "着工後に事業者が予算枠の『予約申請』を実施（予算上限到達防止）", "desc": "国の予算執行状況をリアルタイムで確認し、枠を確保します。"},
            {"step": "Step 3", "title": "工事完了後に完了報告を行い、補助金が施主へ還元（値引きまたは現金返還）", "desc": "国から事業者に振り込まれた補助金が、最終精算時に建築代金から相殺されます。"}
        ],
        "faq": [
            {"q": "『子育て世帯』『若者夫婦』の年齢条件は何歳までですか？", "a": "申請時点で18歳未満の子がいる世帯、または夫婦のいずれかが39歳以下の世帯が対象となります。リフォームは全年齢が対象です。"},
            {"q": "住宅ローン控除と併用できますか？", "a": "はい、併用可能です。ただし住宅ローン控除の借入限度額から補助金受取額が差し引かれて計算されます。"}
        ],
        "hoporin_tip": "この補助金は『国の予算が100%に達した瞬間に締め切られる』先着順です！秋〜冬にかけて毎年駆け込みで予算終了するので、着工前の予約登録を工務店に必ず急かしてくださいね🐧！",
        "source_name": "国土交通省「子育てエコホーム支援事業事務局」",
        "source_url": "https://kosodate-ecohome.mlit.go.jp",
        "date": "2026-11-20"
    },
    {
        "id": "shougai-teate-kyuushokusha-2026",
        "category": "雇用・再就職手当",
        "title": "【早期再就職で数十万円ゲット】失業保険を満額もらうより得をする『再就職手当』の支給要件と会社都合退職のボーナス",
        "summary": "失業手当（基本手当）をあえて最後までもらわずに早期就職すると、残日数の最大70%が一括で非課税支給される『再就職手当』。派遣や自営業開業でももらえる隠れたメリットを解説します。",
        "target_audience": [
            "現在失業手当を受給中、またはこれから受給する退職者",
            "早期に再就職が決まりそうで、失業保険を損したくない方",
            "再就職後に給料が下がった場合の『就業促進定着手当』も知りたい方"
        ],
        "benefit_amount": "基本手当の支給残日数の60%〜70%相当額（20万〜60万円以上）を一括現金支給（非課税）",
        "table_headers": ["支給残日数割合", "給付率（残日数に対する割合）", "支給要件", "支給形態"],
        "table_rows": [
            ["所定給付日数の3分の2以上残し", "残日数の70%を一括支給", "1年以上の雇用が見込まれること", "一括現金振込（非課税）"],
            ["所定給付日数の3分の1以上残し", "残日数の60%を一括支給", "離職前の事業主と資本関係がないこと", "一括現金振込（非課税）"],
            ["自営業・個人事業主として開業", "残日数の60〜70%を一括支給", "開業届＋税務署控などの事業開始証明", "一括現金振込（非課税）"],
            ["就職後6ヶ月で賃金低下", "低下額の半年分（上限あり）", "就業促進定着手当として追加支給", "半年後に追加振込"]
        ],
        "steps": [
            {"step": "Step 1", "title": "内定が決まったら入社前日までにハローワークへ報告し『採用証明書』を提出", "desc": "就職日の前日時点で支給残日数が3分の1以上あることが確定されます。"},
            {"step": "Step 2", "title": "就職後に会社から採用証明書・賃金台帳の証明をもらい再就職手当支給申請書を提出", "desc": "入社翌日から1ヶ月以内にハローワークへ申請書を提出します。"},
            {"step": "Step 3", "title": "ハローワークの審査を経て指定口座へ一括振込", "desc": "約1ヶ月でまとまった現金が振り込まれます。"}
        ],
        "faq": [
            {"q": "派遣社員や契約社員でももらえますか？", "a": "はい。契約期間が1年以上見込まれ、雇用保険に加入する条件であれば雇用形態に関わらず支給されます。"},
            {"q": "給付金に税金はかかりますか？", "a": "雇用保険からの給付金はすべて所得税・住民税が非課税です。翌年の税金や健康保険料も上がりません。"}
        ],
        "hoporin_tip": "『失業保険は最後までもらった方が得』というのは大誤解です！再就職手当をもらい、新しい会社からの給料もダブルで手に入るので、早く就職した人の方がトータル手取りは圧倒的に多くなりますよ🐧！",
        "source_name": "ハローワーク・厚生労働省「再就職手当のご案内」",
        "source_url": "https://www.hellowork.mhlw.go.jp/insurance/insurance_stepup.html",
        "date": "2026-11-21"
    },
    {
        "id": "hitorioya-jidou-fuyou-teate-2026",
        "category": "子育て・ひとり親支援",
        "title": "【ひとり親世帯に月最大4.5万円超】児童扶養手当の所得制限緩和と養育費の8割算入ルール！実家の親と同居する場合の注意点",
        "summary": "シングルマザー・シングルファザーの生活を支える国の基幹手当『児童扶養手当』。所得制限の最新引き上げ基準、養育費の算入ルール、実家の世帯分離で受給額を満額にする合法的な申請ノウハウを整理します。",
        "target_audience": [
            "離婚や未婚で子どもを一人で育てているシングルマザー・シングルファザー",
            "所得制限でこれまで一部支給や不支給になっていたひとり親世帯",
            "養育費をもらっている場合の減額計算や申告方法を知りたい方"
        ],
        "benefit_amount": "子ども1人の場合で月額最大45,500円（全部支給）、第2子・第3子加算あり。奇数月に2ヶ月分ずつ支給",
        "table_headers": ["子どもの人数", "全部支給（満額）", "一部支給（所得に応じる）", "支給月"],
        "table_rows": [
            ["第1子", "月額 45,500円", "月額 10,740円〜45,490円", "奇数月（年6回）振込"],
            ["第2子加算", "月額 10,750円加算", "月額 5,380円〜10,740円加算", "奇数月（年6回）振込"],
            ["第3子以降加算", "月額 6,450円加算/人", "月額 3,230円〜6,440円加算/人", "奇数月（年6回）振込"]
        ],
        "steps": [
            {"step": "Step 1", "title": "市区町村の子育て支援課窓口で『認定請求書』と必要書類を提出", "desc": "戸籍謄本、所得証明書、年金手帳、振込先口座、マイナンバーを準備します。"},
            {"step": "Step 2", "title": "養育費の受取額に関する申立書を記入（年間受取額の8割が所得算入）", "desc": "前年に元配偶者から受け取った養育費の額を正確に申告します。"},
            {"step": "Step 3", "title": "認定通知書が交付され、奇数月の11日頃に指定口座へ自動振込", "desc": "1月、3月、5月、7月、9月、11月にそれぞれ前月までの2ヶ月分が支払われます。"}
        ],
        "faq": [
            {"q": "実家の親と同居していると手当はもらえませんか？", "a": "同居している親（祖父母）の所得も審査対象（扶養義務者基準）になります。親の所得が高いと支給停止になる場合があります。"},
            {"q": "事実婚や同棲を始めたらどうなりますか？", "a": "法的な婚姻届を出していなくても、内縁関係や生計を同一にする同棲が始まった場合は受給資格を喪失します。"}
        ],
        "hoporin_tip": "手当をもらうだけでなく、児童扶養手当の受給者証があると『JR通勤定期券の3割引』や『粗大ごみ処理手数料免除』『水道料金減免』など自治体の独自優遇も雪だるま式に使えますよ🐧！",
        "source_name": "こども家庭庁「児童扶養手当について」",
        "source_url": "https://www.cfa.go.jp/policies/hitori-oya/fuyou-teate",
        "date": "2026-11-22"
    },
    {
        "id": "nenkin-seikatsusha-shien-kyuufukin-2026",
        "category": "年金・生活支援",
        "title": "【年金に月最大5,310円の非課税上乗せ】知らずにスルーしている高齢者・遺族・障害年金受給者多数！『年金生活者支援給付金』の支給要件と請求ハガキ提出手順",
        "summary": "年金収入やその他の所得が一定基準以下の年金受給者を支える国の恒久給付金『年金生活者支援給付金』。老齢年金なら月最大5,310円、障害基礎年金や遺族基礎年金なら定額が非課税で毎月上乗せされる重要制度の対象要件と簡易請求ハガキの書き方を解説します。",
        "target_audience": [
            "65歳以上の老齢基礎年金受給者で、前年の年金収入＋その他所得の合計が約88万円以下の方",
            "障害基礎年金（1級・2級）または遺族基礎年金を受給している方（所得要件約472万円以下）",
            "親の年金受給額が少なく、上乗せ支援を受けられるか確認したい家族"
        ],
        "benefit_amount": "老齢年金生活者支援給付金：月最大5,310円（保険料納付月数による）。障害支援給付金：2級月5,310円・1級月6,638円。全額非課税・年金と同日振込",
        "table_headers": ["給付金の種類", "対象となる年金", "主な支給要件（所得制限等）", "月額給付額（非課税）"],
        "table_rows": [
            ["老齢年金生活者支援給付金", "老齢基礎年金（65歳以上）", "同一世帯全員が住民税非課税＋前年所得約88万円以下", "月最大 5,310円（保険料納付月数に応じ算出）"],
            ["障害年金生活者支援給付金", "障害基礎年金（1級・2級）", "前年の所得額が472.1万円以下（単身の場合）", "2級: 月5,310円 / 1級: 月6,638円（定額支給）"],
            ["遺族年金生活者支援給付金", "遺族基礎年金", "前年の所得額が472.1万円以下（子どもの有無で加算）", "月 5,310円（子どもが複数いる場合は分割支給）"],
            ["補足的老齢年金生活者支援給付金", "老齢基礎年金（所得約78万〜88万円）", "所得の逆転現象を防ぐための段階的補正給付", "月数百円〜約5,000円の範囲で逓減支給"]
        ],
        "steps": [
            {"step": "Step 1", "title": "日本年金機構から届く緑色の封筒（簡易な請求ハガキ）を確認", "desc": "毎年9月頃、新たに受給対象となる方へ案内と請求ハガキが自動送付されます。"},
            {"step": "Step 2", "title": "ハローワークや年金事務所へ行く必要なし！ハガキに氏名・電話番号を記入してポスト投函", "desc": "目隠しシールを貼って切手不要のまま返送するだけで手続きが完了します。"},
            {"step": "Step 3", "title": "支給決定通知書が届き、偶数月の年金支払日に指定口座へ合算振込", "desc": "年金と同じ偶数月15日に、年金本体とは別枠名義で2ヶ月分が非課税入金されます。"}
        ],
        "faq": [
            {"q": "一度申請したら毎年手続きが必要ですか？", "a": "原則として毎年の再申請は不要です。日本年金機構が自治体と所得情報を自動照会し、要件を満たす限り自動継続されます。"},
            {"q": "請求ハガキを失くしてしまった場合はどうすればいいですか？", "a": "年金事務所またはねんきんダイヤルへ問い合わせれば再発行してもらえます。市役所の年金窓口でも申請書が備え付けられています。"}
        ],
        "contrast_top": "「親の年金が少なくて生活が苦しい…」",
        "contrast_bottom": "申請ハガキ1枚で生涯上乗せ！",
        "contrast_sub": "★ 月最大5,310円が基礎年金に非課税でプラスされる全手順",
        "hoporin_tip": "年金受給が始まっても日本年金機構から届く緑色の『簡易な請求書（ハガキ）』をポストに入れないと1円も上乗せされないよ！親御さんの郵便受けに眠っていないか今すぐ確認してあげてね🐧！",
        "source_name": "厚生労働省「年金生活者支援給付金制度について」",
        "source_url": "https://www.mhlw.go.jp/kyufukin/",
        "date": "2026-11-28",
        "slot": "slot5"
    },
    {
        "id": "tokutei-kyuushokusha-shien-teate-10man-2026",
        "category": "リスキリング・再就職給付金",
        "title": "【月10万円もらいながら無料で国家資格取得】雇用保険が切れた人・フリーランスも対象の『求職者支援制度（職業訓練受講給付金）』と審査突破の全手順",
        "summary": "失業保険の受給が終わった方や、自営業廃業・シフト激減の非正規雇用者が、月10万円の生活支援手当と通所交通費をもらいながら、ITプログラミング・WEBデザイン・簿記・介護などの国家資格・実務講習を無料で受けられる国の公的支援制度を完全図解。",
        "target_audience": [
            "雇用保険（失業保険）の受給資格がない、または受給期間が終了してしまった求職者",
            "月収8万円以下のシフト勤務・パートで、正社員へのステップアップを目指す方",
            "収入が激減した個人事業主・フリーランスで新たなスキルを習得したい方"
        ],
        "benefit_amount": "職業訓練受講手当：月10万円＋通所手当（交通費全額）＋寄宿手当（該当者月10,700円）。受講料は完全無料（テキスト代実費のみ）",
        "table_headers": ["支給項目", "支給額", "主な受給要件", "備考"],
        "table_rows": [
            ["職業訓練受講手当", "月額 100,000円（非課税）", "本人の月収8万円以下＋世帯月収40万円以下", "原則として訓練全日程への出席が必須"],
            ["通所手当（交通費）", "最も経済的な経路の定期代実費", "自宅から訓練実施施設までの運賃", "上限なし（実費支給）"],
            ["寄宿手当", "月額 10,700円", "通所のために家族と別居して寄宿する場合", "該当者のみ"],
            ["受講料免除", "全額無料（通常数十万円分）", "ハローワークの支援指示を受けた求職者", "IT・WEB・医療事務・介護など多彩"]
        ],
        "steps": [
            {"step": "Step 1", "title": "ハローワークで求職申込みを行い『職業訓練の相談・受講あっせん』を希望", "desc": "適性や希望職種に合わせた訓練コース（基礎コース・実践コース）を選定します。"},
            {"step": "Step 2", "title": "ハローワークで給付金の事前審査（世帯所得・資産証明の確認）を受ける", "desc": "世帯全員の住民票、直近の給与明細・確定申告書、預貯金通帳のコピーを提出します。"},
            {"step": "Step 3", "title": "訓練校の選考（面接・筆記）に合格後、毎月指定の指定来所日にハローワークで受給手続き", "desc": "訓練期間中は月1回のハローワーク来所日で出席状況が審査され、月10万円が振り込まれます。"}
        ],
        "faq": [
            {"q": "訓練を1日でも休んだら手当はもらえなくなりますか？", "a": "病気や天災など正当な理由がない欠席があると、その月の手当（10万円）が全額不支給となります。8割以上の出席が受講継続の条件です。"},
            {"q": "過去に受講したことがある場合、2回目も受けられますか？", "a": "過去の給付金受給から3年以上が経過していれば、再度受講して給付金を受け取ることが可能です。"}
        ],
        "contrast_top": "「雇用保険が切れてもう給付金はない…」",
        "contrast_bottom": "月10万円＋交通費を貰いながら受講！",
        "contrast_sub": "★ 厚労省公認・学費無料のIT・介護・国家資格スクール全手順",
        "hoporin_tip": "失業保険がもらえないパートや自営業、無職の方でも、世帯収入基準をクリアすれば月10万円の手当をもらいながら無料でプログラミングやWEBデザイン、医療事務が学べる国の神制度だよ🐧！",
        "source_name": "厚生労働省「求職者支援制度のご案内」",
        "source_url": "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/kyushokusha_shien/index.html",
        "date": "2026-11-29"
    }
]

def generate_markdown_article(item):
    """SEO対策済み・構造化Markdown記事を生成"""
    md = f"""---
title: "{item['title']}"
category: "{item['category']}"
date: "{item['date']}"
source: "{item['source_name']}"
source_url: "{item['source_url']}"
---

# {item['title']}

> **【3秒でわかる結論】**
> {item['summary']}

<!-- [AD_SLOT_TOP]: 記事上部 広告枠 (インプレッション/クリック) -->
<div class="ad-placeholder" data-slot="top"></div>

## 1. あなたは対象？対象者チェックリスト
以下の条件に当てはまる場合、今回の制度の対象となります。

"""
    for aud in item['target_audience']:
        md += f"- [ ] **{aud}**\n"
    
    md += f"""
### 💡 いくら得する？（目安受給・減税額）
**{item['benefit_amount']}**

---

## 2. 【一覧表】条件と具体的な控除・補助内容

| {' | '.join(item['table_headers'])} |
| {' | '.join(['---'] * len(item['table_headers']))} |
"""
    for row in item['table_rows']:
        md += f"| {' | '.join(row)} |\n"

    md += """
<!-- [AD_SLOT_MIDDLE]: 記事中間 広告枠 (クリック率最大化ゾーン) -->
<div class="ad-placeholder" data-slot="middle"></div>

## 3. 損しないための手続き 3ステップ

"""
    for s in item['steps']:
        md += f"### {s['step']}: {s['title']}\n{s['desc']}\n\n"

    md += """---

## 4. よくある疑問・トラブル回避Q&A

"""
    for f in item['faq']:
        md += f"**Q. {f['q']}**\n\n**A. {f['a']}**\n\n"

    md += f"""---

## 🐧 ほぽりんの生活防衛アドバイス

> {item['hoporin_tip']}

---

### 出典・公的参照元
- 出典：[{item['source_name']}]({item['source_url']})
"""
    return md

def get_available_gemini_models(api_key):
    """APIキーで利用可能なモデル一覧を動的に取得（バージョン移行に永久自動適応）"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "HoporinBot/2.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = []
            for m in data.get("models", []):
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods:
                    models.append(name)
            # Flashモデルを優先ソート（画像・音声・埋め込み等の非テキストモデルを完全除外）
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
                if ml == "gemini-2.5-flash": return 5
                return 6
            flash_models.sort(key=flash_priority)
            other_models = [m for m in text_models if "flash" not in m.lower()]
            if flash_models or other_models:
                return flash_models + other_models
    except Exception as e:
        print(f"ℹ️ 利用可能モデル一覧の動的取得スキップ: {e}")
    return [
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
        "gemini-3-flash-preview",
        "gemini-2.5-flash",
    ]


def call_gemini_api(prompt, api_key):
    """Gemini API を呼び出してJSONオブジェクトを取得"""
    models = get_available_gemini_models(api_key)
    print(f"📋 Gemini API 検出モデル候補: {models[:5]}")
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
            print(f"🤖 Gemini API ({model}) に記事生成をリクエスト中...")
            with urllib.request.urlopen(req, timeout=45) as resp:
                res_body = resp.read().decode("utf-8")
                res_json = json.loads(res_body)
                content_text = res_json["candidates"][0]["content"]["parts"][0]["text"].strip()
                if content_text.startswith("```"):
                    content_text = re.sub(r"^```[a-zA-Z]*\n?", "", content_text)
                    content_text = re.sub(r"\n?```$", "", content_text)
                parsed = json.loads(content_text.strip())
                print(f"✅ Gemini API ({model}) から記事データの生成に成功しました！")
                return parsed
        except urllib.error.HTTPError as e:
            err_msg = e.read().decode("utf-8", errors="ignore")
            print(f"⚠️ Gemini API ({model}) HTTPエラー {e.code}: {err_msg[:120]}")
        except Exception as e:
            print(f"⚠️ Gemini API ({model}) 呼び出し失敗: {e}")
        time.sleep(1)
    return None



def extract_system_key(text: str) -> str:
    """記事タイトル・ID・要約から公的制度のコアキーを抽出し、同一制度の重複量産を物理的に防ぐ"""
    t = (text or "").lower()
    mapping = [
        ("shoubyou_teatekin", ["傷病手当", "shoubyou"]),
        ("shussan_teatekin", ["出産手当金", "産休中の生活費", "syussan-zen"]),
        ("shussan_ichijikin", ["出産育児一時金", "直接支払制度", "出産費用が実質無料"]),
        ("kaigo_kyugyo", ["介護休業", "kaigo-kyu", "kaigo-kyugyo"]),
        ("ikuji_kyugyo", ["育児休業", "育休", "出生後休業支援", "育児時短", "ikuji"]),
        ("jiritsu_shien_iryou", ["自立支援医療", "精神通院", "jiritsu", "jiritushien"]),
        ("jidou_fuyou_teate", ["児童扶養手当", "ひとり親", "jidou-fuyou", "jidoufuyou", "hitorioya"]),
        ("jidou_teate", ["児童手当", "jidou-teate"]),
        ("kougaku_ryouyouhi", ["高額療養費", "限度額適用認定証", "kougaku-ryouyouhi"]),
        ("kougaku_kaigo_gassan", ["高額介護合算", "kougaku-kaigo"]),
        ("kyuushokusha_shien", ["求職者支援", "職業訓練受講給付金", "kyuushokusha", "kyuugyoku"]),
        ("kyouiku_kunren", ["教育訓練給付", "リスキリング", "kyouiku-kunren"]),
        ("juukyo_kakuho", ["住居確保給付金", "juukyo-kakuho"]),
        ("hikkoshi_hojo", ["転居補助", "引越し補助", "引っ越し補助", "hikkoshi-yachin"]),
        ("tokutei_shishutsu", ["特定支出控除", "tokutei-shishutsu"]),
        ("tokutei_riyuu_rishoku", ["特定理由離職", "特定受給資格者", "tokutei-riyuu"]),
        ("shugyou_sokushin", ["就業促進手当", "再就職手当", "shugyou-shien", "shugyou-kouzoku"]),
        ("shougai_nenkin", ["障害年金", "shougai-nenkin"]),
        ("izoku_nenkin", ["遺族年金", "izoku-nenkin"]),
        ("fuka_nenkin", ["付加年金", "fuka-nenkin"]),
        ("nenkin_seikatsusha", ["年金生活者支援給付金", "nenkin-seikatsusha"]),
        ("nenkin_kuriage", ["繰上げ", "繰下げ", "nenkin-kuriage"]),
        ("zaishoku_rourei", ["在職老齢年金", "zaishoku-nenkin"]),
        ("kokuho_genmen", ["国民健康保険料", "国保", "非自発的失業", "kokuho-genmen", "kokuhoshu"]),
        ("kokumin_nenkin_menjo", ["国民年金保険料", "法定免除", "申請免除", "学生納付特例"]),
        ("furusato_nozei", ["ふるさと納税", "ワンストップ特例", "furusato-nozei"]),
        ("self_medication", ["セルフメディケーション", "self-medication"]),
        ("iryouhi_koujo", ["医療費控除", "iryouhi-koujo"]),
        ("zasson_koujo", ["雑損控除", "災害減免"]),
        ("jutaku_loan", ["住宅ローン控除", "住宅ローン減税", "jutaku-kounyuu"]),
        ("jutaku_shoene", ["住宅省エネ", "窓リノベ", "給湯省エネ", "jutaku-shoene"]),
        ("nisa_tax", ["新nisa", "nisa-juminzei"]),
        ("nenshu_kabe", ["年収の壁", "nenshu-no-kabe"]),
        ("koutou_kyouiku", ["高等教育の修学支援", "大学無償化", "koutou-kyouiku"]),
        ("kekkon_shinkyu", ["結婚新生活支援", "kekkon-shinkyu"]),
        ("souzoku_zoyo", ["相続税", "贈与税", "souzoku-zoyo"]),
        ("65sai_ichijikin", ["高年齢求職者給付金", "65歳", "65sai-ichijikin"]),
        ("kounenrei_koyou", ["高年齢雇用継続", "60sai"]),
        ("rousai_tsuukin", ["労災保険", "通勤災害", "休業補償給付"]),
        ("koyou_hoken_shitsugyou", ["基本手当", "失業保険"]),
        ("shougai_fukushi", ["障害福祉サービス", "shougai-fukushi"]),
        ("shougakukin_henkan", ["奨学金", "返還支援", "減額返還"]),
        ("bohan_hojo", ["防犯カメラ", "防犯フィルム", "防犯対策", "bohan", "bouhan"]),
        ("helmet_hojo", ["ヘルメット", "helmet"]),
        ("takuhaibox_hojo", ["宅配ボックス", "置き配", "delivery-box", "takuhai", "taikaku-box"]),
        ("shouene_kaden", ["省エネ家電", "エアコン買替", "冷蔵庫買替", "shoene-kaden"]),
        ("ev_solar_hojo", ["太陽光発電", "蓄電池", "cev補助"]),
        ("pet_funin_hojo", ["不妊治療", "先進医療助成", "プレコンセプション"]),
        ("gan_kenshin", ["がん検診", "cancer-screening", "クーポン検診", "特定健診"]),
        ("nanbyou_iryou", ["指定難病", "小児慢性特定疾病", "nanbyo"]),
        ("shakai_hoken_ryou_koujo", ["社会保険料控除", "家族の年金"]),
        ("fuyou_koujo", ["扶養控除", "配偶者特別控除", "老人扶養"]),
        ("kifu_koujo", ["寄附金控除", "寄付金控除", "認定npo", "npo-kifu"]),
        ("kigyou_kyousai", ["小規模企業共済", "経営セーフティ共済"]),
        ("ideco_koujo", ["ideco", "個人型確定拠出年金"]),
        ("cooling_off", ["クーリングオフ", "消費生活センター"]),
        ("houterasu", ["法テラス", "無料法律相談"]),
        ("seikatsu_fukushi_shikin", ["生活福祉資金貸付", "緊急小口資金"]),
        ("kaigo_hoken_kaishu", ["住宅改修", "手すり設置", "段差解消", "福祉用具購入費", "kaigo-jutaku", "kaigo-hoken", "kaigo-juutaku", "house-renovation-subsidy-kaigo"]),
        ("hochouki_hojo", ["補聴器", "hearing-aid", "hotoku"]),
        ("namagomi_hojo", ["生ごみ処理機", "namagomi"]),
        ("block_hei_hojo", ["ブロック塀", "block-wall"]),
        ("taijou_houshin", ["帯状疱疹", "shingles"]),
        ("sango_care", ["産後ケア", "sango-care"]),
        ("sanzen_sango_menjo", ["産前産後免除", "sanzen-sango"]),
        ("ninpu_kenshin", ["妊婦健診", "ninpu-kenshin"]),
        ("shugaku_enjo", ["就学援助", "syuugaku-enjo"]),
        ("appearance_care", ["アピアランスケア", "appearance-care"]),
        ("youikuhi_hojo", ["養育費", "child-support-notarization"]),
        ("mibaraichingin", ["未払賃金", "unpaid-salary"]),
        ("sousaihi", ["葬祭費", "埋葬料", "funeral-expenses"]),
        ("menkyo_hennou", ["免許", "自主返納", "menkyo-hennou"]),
        ("dendo_jitensha", ["電動自転車", "幼児2人同乗", "electric-bicycle"]),
        ("zasson_koujo", ["雑損控除", "災害減免", "zasson"]),
        ("kosodate_baby_sitter", ["ベビーシッター", "病児保育", "ファミリーサポート"]),
        ("boshi_fushi_kashitsuke", ["母子父子寡婦福祉資金"]),
        ("toshokan_ebook", ["電子図書館", "denshi-toshokan"]),
        ("myna_nenkin", ["ねんきんネット", "マイナポータル"]),
        ("juminzei_hikazei", ["住民税非課税世帯"]),
        ("denki_gas_hojo", ["電気・ガス", "denki-gas"]),
        ("kyuuyou_shotoku_fukugyou", ["副業", "20万円ルール", "青色申告特別控除"]),
        ("kousei_seikyu", ["更正の請求", "還付申告", "5年間さかのぼり"]),
        ("bunkatsu_noufu", ["納税の猶予", "換価の猶予", "住民税の減免"]),
    ]
    for key, kws in mapping:
        if any(k in t for k in kws):
            return key
    return ""


UNEXPLORED_TOPIC_SEEDS = [
    ("zasson_koujo", "台風・地震・空き巣被害の確定申告「雑損控除」と災害減免法の違い"),
    ("rousai_tsuukin", "通勤途中のケガでも使える「労災保険（通勤災害）」の医療費ゼロと休業補償"),
    ("shougakukin_henkan", "自治体・企業の「奨学金返還支援制度」と返済が苦しい時の減額返還・猶予手続き"),
    ("kaigo_hoken_kaishu", "介護保険で手すり・段差解消が1割負担になる「住宅改修費支給（上限20万円）」"),
    ("kosodate_baby_sitter", "自治体の「ベビーシッター利用支援・病児保育補助」の賢い使い方"),
    ("kousei_seikyu", "過去5年分さかのぼって払いすぎた税金を取り戻す「還付申告・更正の請求」"),
    ("shakai_hoken_ryou_koujo", "子どもの国民年金や親の国保を代わりに払ったときの「社会保険料控除」"),
    ("nanbyou_iryou", "医療費の上限が大きく下がる「指定難病・小児慢性特定疾病の医療費助成」"),
    ("shouene_kaden", "自治体の「省エネ家電（エアコン・冷蔵庫）買替補助金」の探し方と申請の流れ"),
    ("takuhaibox_hojo", "再配達ストレス解消＋補助が出る自治体の「宅配ボックス設置補助金」"),
    ("bohan_hojo", "自宅の防犯対策に使える自治体の「防犯カメラ・防犯フィルム補助金」"),
    ("helmet_hojo", "大人も子どもも対象になることが多い自治体の「自転車ヘルメット購入補助」"),
    ("houterasu", "弁護士費用が心配なときの「法テラス（無料法律相談・民事法律扶助）」の使い方"),
    ("cooling_off", "定期購入や訪問販売で困ったときの「クーリングオフ」と消費者ホットライン188"),
    ("seikatsu_fukushi_shikin", "無利子・低利子で生活を立て直す社会福祉協議会の「生活福祉資金貸付制度」"),
    ("myna_nenkin", "将来の年金見込額と納付漏れを5分で確認できる「ねんきんネット・マイナポータル」"),
    ("kigyou_kyousai", "フリーランス・個人事業主の退職金づくり＆全額所得控除「小規模企業共済」"),
    ("ideco_koujo", "掛金が全額所得控除になる「iDeCo（個人型確定拠出年金）」の年末調整と注意点"),
    ("gan_kenshin", "自治体から届く「がん検診無料クーポン・ワンコイン検診」の上手な受け方"),
    ("bunkatsu_noufu", "税金が一括で払えないときに延滞税を抑える「納税の猶予・分割納付」相談"),
    ("kyuuyou_shotoku_fukugyou", "会社員の副業で知っておきたい「20万円ルール」の住民税申告と経費の整理"),
    ("fuyou_koujo", "別居の親へ仕送りしている人も対象になる「老人扶養控除」の条件と必要書類"),
    ("pet_funin_hojo", "保険適用外の検査や治療をカバーする自治体の「不妊治療・先進医療助成」"),
    ("kifu_koujo", "ふるさと納税以外にもある「認定NPO法人への寄附金控除（最大約40%税額控除）」"),
    ("toshokan_ebook", "スマホで無料読書できる自治体の「電子図書館サービス」登録方法と活用コツ"),
]


def generate_article_with_gemini(existing_titles, seen_system_keys, api_key):
    """Gemini APIを活用して、既存制度と一切重複しない人間味ある公的ライフハック記事＋個別X投稿文を生成"""
    today_str = datetime.now(JST).strftime("%Y-%m-%d")
    all_titles_str = "\n".join([f"- {t}" for t in existing_titles])

    # まだ一度も書いていない未開拓テーマ候補を抽出して提案
    fresh_candidates = [desc for k, desc in UNEXPLORED_TOPIC_SEEDS if k not in seen_system_keys]
    fresh_str = "\n".join([f"- {d}" for d in fresh_candidates[:10]]) if fresh_candidates else "- 既存一覧に一切載っていない実在の自治体補助・税制控除・社会保険手続き"

    strategy_block = ""
    try:
        import sys as _sys
        _repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if _repo_root not in _sys.path:
            _sys.path.insert(0, _repo_root)
        from analytics_strategy.strategy_loader import get_strategy_prompt_block
        strategy_block = get_strategy_prompt_block("store1_hoporin", lang="ja")
    except Exception:
        strategy_block = ""

    prompt = f"""あなたは公的制度・家計・手続きをわかりやすく紐解くキャラクター「ほぽりん」（ペンギン研究家 🐧）です。
日本の公的機関（厚労省・国税庁・経産省・自治体等）が実施している実在の制度について、**まるで親切な知人が「これ、知っておくとちょっと助かるよ」と丁寧に調べて教えてくれるような人間味のある解説記事**を1件作成してください。
{strategy_block}
【絶対厳守ルール（重複禁止＆人間味最優先）】
1. 【制度の重複を完全禁止】以下の「全既存記事一覧（{len(existing_titles)}件）」にすでに登場している制度（傷病手当金・介護休業・自立支援医療・児童扶養手当・求職者支援・教育訓練・高額療養費・住居確保・障害年金・遺族年金など）は、切り口を変えても絶対に書かないでください！
--- 全既存記事一覧（すべて除外対象） ---
{all_titles_str}
----------------------------------------
2. 今回の執筆候補（まだ未執筆の実在テーマ例・この中から1つ選ぶか、一覧にない別の実在制度を選ぶこと）：
{fresh_str}
3. 【ボット臭・煽り言葉の禁止】
   - 次の誇張ワードはタイトル・本文・X投稿文のすべてで使用禁止：「裏ワザ」「知らなきゃ大損」「完全死守」「最強防衛術」「情弱」「破滅」「タダ同然」「ガッツリ」「衝撃」。
   - 落ち着いた誠実な語り口で、「意外と見落としがちな手続きのポイント」「実際に窓口や書類でつまずきやすい点」を具体的に書いてください。
4. 【人間味のあるオリジナルX投稿文（脱テンプレ）】
   - `x_post_text`: テンプレ構文（`常識：〜/現実：〜`や`国は自動で振り込んでくれません！`）は一切使わず、**普通の人が日常の中で「あ、これ知らない人多いかも」とつぶやくような自然な日本語（95〜135文字、URLなし、ハッシュタグは0〜1個まで）**で1記事ごとに書き下ろしてください。
   - `x_reply_text`: 毎回同じ定型文（「ブックマーク推奨！」等）は禁止。記事の具体内容に触れた自然な1文（URLは自動で後ろに付くので書かない）。
5. 出力は必ず以下のJSONスキーマに従った単一のJSONオブジェクトのみで返してください。

【出力JSONフォーマット】
{{
  "id": "英数字ハイフンのみのユニークなID（例: zasson-koujo-saigai-tax-2026）",
  "category": "カテゴリ名（例: 医療・福祉支援, 子育て支援, 税金・控除, 雇用・働き方, 住まい・暮らし）",
  "title": "誠実で内容がすぐ伝わる見出し（32〜50文字・誇張禁止）",
  "summary": "要点がやさしく伝わる概要（100〜170文字）",
  "target_audience": [
    "対象となる条件1",
    "対象となる条件2",
    "対象となる条件3"
  ],
  "benefit_amount": "軽減額・補助額のリアルな目安",
  "table_headers": ["区分・条件", "支援内容・目安", "注意点・期限", "申請窓口"],
  "table_rows": [
    ["項目1", "内容1", "注意点1", "窓口1"],
    ["項目2", "内容2", "注意点2", "窓口2"],
    ["項目3", "内容3", "注意点3", "窓口3"]
  ],
  "steps": [
    {{"step": "Step 1", "title": "ステップ1の要点", "desc": "具体的な手続き説明"}},
    {{"step": "Step 2", "title": "ステップ2の要点", "desc": "具体的な手続き説明"}},
    {{"step": "Step 3", "title": "ステップ3の要点", "desc": "具体的な手続き説明"}}
  ],
  "faq": [
    {{"q": "読者が実際に迷いやすい疑問1", "a": "丁寧で具体的な回答1"}},
    {{"q": "読者が実際に迷いやすい疑問2", "a": "丁寧で具体的な回答2"}}
  ],
  "contrast_top": "サムネ上段：よくある素朴な疑問（12〜20文字）",
  "contrast_bottom": "サムネ下段：制度の核心ポイント（10〜18文字）",
  "contrast_sub": "サムネサブ帯：対象者や窓口の目安（18〜30文字）",
  "x_post_text": "ボット臭ゼロ・人間味のある自然なX投稿文（95〜135文字・URLなし・ハッシュタグ0〜1個）",
  "x_reply_text": "URLの前に添える自然なひとこと（25〜55文字・URLなし）",
  "hoporin_tip": "ほぽりんからのやさしい実用メモ（語尾に🐧）",
  "source_name": "公的機関の正式名称",
  "source_url": "実在する公的機関の公式ページURL",
  "date": "{today_str}"
}}
"""
    return call_gemini_api(prompt, api_key)


def get_current_slot_store1(now_jst):
    total_min = now_jst.hour * 60 + now_jst.minute
    if 360 <= total_min < 540:  # 06:00 - 09:00 JST (07:00枠)
        return "slot1", "朝枠（07:00投稿）"
    elif 540 <= total_min < 700: # 09:00 - 11:40 JST (10:00枠)
        return "slot2", "午前枠（10:00投稿）"
    elif 700 <= total_min < 960: # 11:40 - 16:00 JST (12:15枠)
        return "slot3", "昼枠（12:15投稿）"
    elif 960 <= total_min < 1200: # 16:00 - 20:00 JST (18:00枠)
        return "slot4", "夕方枠（18:00投稿）"
    elif 1200 <= total_min: # 20:00 - 24:00 JST (21:00枠)
        return "slot5", "夜枠（21:00投稿）"
    return None, "時間帯外（深夜・早朝）"


def main():
    os.makedirs(ARTICLES_DIR, exist_ok=True)

    # 1. 既存記事を読み込み（タイトル・ID・制度キーをすべて把握）
    existing_articles = []
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                existing_articles = json.load(f)
        except Exception:
            existing_articles = []

    seen_titles = set()
    seen_ids = set()
    seen_system_keys = set()
    cleaned_articles = []

    for art in existing_articles:
        title = art.get("title")
        art_id = art.get("id")
        if title not in seen_titles and art_id not in seen_ids:
            seen_titles.add(title)
            seen_ids.add(art_id)
            s_key = extract_system_key(f"{art_id} {title} {art.get('summary', '')}")
            if s_key:
                seen_system_keys.add(s_key)
            cleaned_articles.append(art)

    now_jst = datetime.now(JST)
    cur_slot, slot_desc = get_current_slot_store1(now_jst)
    is_catchup = "--catchup" in sys.argv

    if "--force" not in sys.argv:
        today_slots = {a.get("slot") for a in cleaned_articles if a.get("date") == TODAY_STR and a.get("slot")}
        all_slots = ["slot1", "slot3", "slot4"]  # 1日3枠（06:53 / 12:12 / 17:53 JST）
        if is_catchup:
            total_min = now_jst.hour * 60 + now_jst.minute
            elapsed_slots = []
            if total_min >= 410: elapsed_slots.append("slot1")   # 06:50+
            if total_min >= 730: elapsed_slots.append("slot3")   # 12:10+
            if total_min >= 1070: elapsed_slots.append("slot4")  # 17:50+
            missing = [s for s in elapsed_slots if s not in today_slots]
            if not missing:
                print(f"ℹ️ [Store 1] キャッチアップ不要：本日 {TODAY_STR} の経過済み枠（最大3枠）はすべて生成済みです。")
                return
            cur_slot = missing[0]
            slot_desc = f"残タスク消化枠 ({cur_slot})"
            print(f"🔄 [Store 1] 未消化スロット {cur_slot} を自動キャッチアップ生成します...")
        else:
            if not cur_slot:
                print(f"⏸️ [Store 1] 現在（{now_jst.strftime('%H:%M')} JST）は深夜・早朝のため生成をスキップします。")
                return
            if cur_slot not in all_slots:
                cur_slot = "slot1" if cur_slot == "slot2" else "slot4"
            if cur_slot in today_slots:
                idx = all_slots.index(cur_slot) if cur_slot in all_slots else 0
                earlier_missing = [s for s in all_slots[:idx] if s not in today_slots]
                if earlier_missing:
                    cur_slot = earlier_missing[0]
                    slot_desc = f"自動救済枠 ({cur_slot})"
                    print(f"🔄 [Store 1] 本日の未生成枠 {cur_slot} を自動救済します...")
                else:
                    print(f"ℹ️ [Store 1] 本日 {TODAY_STR} の {slot_desc} はすでに生成済みです。重複生成を防止するためスキップします。")
                    return

    added_count = 0

    # 2. Gemini API連携によるAI記事自動生成（同一制度キー重複ブロック＋最大3回リトライ）
    if GEMINI_API_KEY:
        print("🚀 [Store 1: ほぽりん] Gemini API連携による完全重複なし・人間味記事生成を開始します...")
        for attempt in range(3):
            try:
                ai_article = generate_article_with_gemini(list(seen_titles), seen_system_keys, GEMINI_API_KEY)
                if ai_article and isinstance(ai_article, dict):
                    art_id = ai_article.get("id") or f"lifehack-{TODAY_STR}-{int(time.time())}"
                    art_id = re.sub(r"[^a-zA-Z0-9\-]", "-", art_id).strip("-").lower()
                    ai_article["id"] = art_id
                    title = (ai_article.get("title") or "").strip()
                    new_sys_key = extract_system_key(f"{art_id} {title} {ai_article.get('summary', '')}")

                    if new_sys_key and new_sys_key in seen_system_keys:
                        print(f"🛡️ [Store 1] 重複制度ブロック (attempt {attempt + 1}): '{new_sys_key}' ({title[:36]}) は既出のためリトライします...")
                        continue

                    if title and title not in seen_titles and art_id not in seen_ids:
                        if "date" not in ai_article or not ai_article["date"]:
                            ai_article["date"] = TODAY_STR
                        ai_article["slot"] = cur_slot or "slot1"
                        # URLが混入しないようクリーン化
                        if ai_article.get("x_post_text"):
                            ai_article["x_post_text"] = re.sub(r"https?://\S+", "", str(ai_article["x_post_text"])).strip()

                        seen_titles.add(title)
                        seen_ids.add(art_id)
                        if new_sys_key:
                            seen_system_keys.add(new_sys_key)
                        cleaned_articles.append(ai_article)

                        md_path = os.path.join(ARTICLES_DIR, f"{art_id}.md")
                        with open(md_path, "w", encoding="utf-8") as f:
                            f.write(generate_markdown_article(ai_article))

                        added_count += 1
                        print(f"✨ [Store 1 Gemini AI新着記事生成成功] {title[:36]}... (ID: {art_id}, Slot: {ai_article['slot']})")
                        break
            except Exception as e:
                print(f"⚠️ [Store 1] Gemini API記事生成中に例外発生 (attempt {attempt + 1}): {e}")

    # 3. フォールバック（厳格な重複ブロック付き：既出制度は絶対に追加しない）
    if added_count == 0:
        if not GEMINI_API_KEY:
            print("ℹ️ GEMINI_API_KEY が未設定のため、未執筆テーマプールからのフォールバック追加を確認します。")
        for topic in STORE1_TOPIC_POOL:
            t_key = extract_system_key(f"{topic.get('id', '')} {topic.get('title', '')}")
            if t_key and t_key in seen_system_keys:
                continue
            if topic["title"] not in seen_titles and topic["id"] not in seen_ids:
                topic_date = topic.get("date", TODAY_STR)
                if topic_date > TODAY_STR:
                    continue
                new_item = dict(topic)
                if "date" not in new_item or not new_item["date"]:
                    new_item["date"] = TODAY_STR
                new_item["slot"] = cur_slot or "slot1"
                seen_titles.add(new_item["title"])
                seen_ids.add(new_item["id"])
                if t_key:
                    seen_system_keys.add(t_key)
                cleaned_articles.append(new_item)
                md_path = os.path.join(ARTICLES_DIR, f"{new_item['id']}.md")
                if not os.path.exists(md_path):
                    with open(md_path, "w", encoding="utf-8") as f:
                        f.write(generate_markdown_article(new_item))
                added_count += 1
                print(f"✨ [Store 1 フォールバック記事追加] {new_item['title'][:32]}...")
                break

    # 4. 日付降順・同日内はスロット昇順（slot1〜slot5）でソートして保存
    slot_order = {"slot1": 1, "slot2": 2, "slot3": 3, "slot4": 4, "slot5": 5}
    cleaned_articles = sorted(
        cleaned_articles,
        key=lambda x: (x.get("date", "2026-11-11"), -slot_order.get(x.get("slot"), 99)),
        reverse=True
    )

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(cleaned_articles, f, ensure_ascii=False, indent=2)

    print(f"🎉 Store 1 (ほぽりん) 記事更新完了: 全{len(cleaned_articles)}記事（新規追加: {added_count}件, 重複タイトル・ID: 0件）")

if __name__ == "__main__":
    main()

