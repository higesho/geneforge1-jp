# 対訳表（固有名詞・用語）の翻訳手順

PC用RPG「Geneforge 1 - Mutagen」の固有名詞・用語を日本語にします。
作業フォルダ: `L:\SteamLibrary\steamapps\common\Geneforge 1 - Mutagen\_jp_mod`（以下 `_jp_mod`）

## 読むもの
1. `_jp_mod\trans\STYLE.md` — 翻訳方針。特に「0. あらすじと世界」「4. 長さの制限」「5. 固有名詞と用語」「6. 基本用語」。
   **6 の基本用語は必ずその訳を使い、複合語の部品としても同じ訳にする**（例: "Shaper Waypoint" →「シェイパーの道標」、"Servile Outpost" →「サーヴァイルの前哨地」）。
2. `_jp_mod\trans\gloss_in\<担当>.json` — 訳す語の一覧。各要素:
   - `en`: 原語
   - `cat`: 種類（creature=怪物・創造体の名前、person=人名、creature/person=人物か怪物の名前、item=アイテム名、object=物の名前、
     ability=能力名、skill=技能名・技能の説明の見出し、shop=店名、quest title=クエスト名、achievement=実績名、special item=特別なアイテム、
     codex=図鑑の項目名、status=状態名、zone name=地域名（画面上部や地図に出る）、map label=自動地図に出る場所の名前、term in text=本文中の固有名詞、など）
   - `max_bytes`（あれば）: 訳の上限バイト数。**全角1文字=2バイト、半角1文字=1バイト。** 19なら全角9文字まで、25なら全角12文字まで。
   - `example`: 原文での使用例
3. 原文の文脈を確かめたいときは、`_jp_mod\orig\Scripts\` のスクリプト（英語原文）を Grep ツールで検索してよい。

## 訳し方
- 人名・地名: 英語読みのカタカナ。V は「ヴ」。
- 意味のある名前（Thorny Fen、Hills of Jars、Servant Mind、Watchhill など）は意訳する（「いばらの沼地」「壺の丘」「奉仕の頭脳」「見張りの丘」など）。
- 創造体（シェイパーが作る生き物）の種類名は、STYLE.md 6 のとおりカタカナ。その派生（Pyro-Roamer など）も部品を合わせる。
- 同じ部品は同じ訳に（"Kazg" と "Kazg Ruins"、"Pentil" と "Pentil Plains" など）。所有格 "X's Hall" は「Xの広間」。
- アイテム名・能力名は短く自然な日本語に。
- クエスト名・実績名は体言止めで短く。
- `max_bytes` を必ず守る。超えるなら意味を保ったまま縮める。
- 訳に `"`、`\`、`_` を使わない。全角の英数字は使わず、英数字は半角にする。
- `keep`: 本文の翻訳者に対訳表として渡すかどうか。固有名詞・ゲーム用語は `true`。
  ありふれた一般語（"Door"、"Stairs"、"Pool"、"Body"、"Level" など、文脈で訳が変わる普通の単語）は `false`。
- 候補の中には、文頭の単語が誤って拾われたもの（"Blade" が人名でないなど）もある。example を見て判断し、一般語なら普通に訳して `keep: false` にする。

## 出力
`_jp_mod\trans\gloss_out\<担当>.json` に UTF-8 の JSON 配列で書く（Write ツール）。入力のすべての語を含めること:
```json
[
{"en": "Trajkov", "ja": "トラジコフ", "keep": true},
{"en": "Stairs", "ja": "階段", "keep": false}
]
```

## 検査
書き終えたら次を実行し、自分の担当の語について出た問題（「長すぎる」「使えない文字」「表記ゆれ」「EUC-JPにない文字」）を直す。
他の担当の「未訳」は無視してよい。
```
cd "/l/SteamLibrary/steamapps/common/Geneforge 1 - Mutagen/_jp_mod" && PYTHONIOENCODING=utf-8 python -I tools/merge_glossary.py trans
```

## 最後に
処理した語数、残った問題、判断に迷った語（最大10件）を短く報告する。
