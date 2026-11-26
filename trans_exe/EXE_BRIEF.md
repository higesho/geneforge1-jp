# exe 内 UI 文字列の翻訳手順

PC用RPG「Geneforge 1 - Mutagen」の、プログラム（exe）に埋め込まれた UI 文字列を日本語にします。
作業フォルダ: `L:\SteamLibrary\steamapps\common\Geneforge 1 - Mutagen\_jp_mod`（以下 `_jp_mod`）

## 最初に読むもの
1. `_jp_mod\trans\STYLE.md` — 翻訳方針（特に 0章の世界、3章の記号、5章の固有名詞、6章の基本用語）
2. `_jp_mod\trans_exe\jobs\<担当名>.json` — `glossary`（対訳表。必ずこの訳を使う）
3. `_jp_mod\trans_exe\chunks\<担当名>.json` — 翻訳する文字列（`units`）。各要素:
   - `id`: 文字列のアドレス（出力のキー）
   - `kind`: 使われ方（下表）
   - `en`: 原文
   - `near`（あれば）: 同じ処理の中で使われているほかの文字列（文脈の手がかり。部品がつながる相手であることが多い）
   - `max_bytes`（あれば）: 上限バイト数（全角1文字＝2バイト、半角1文字＝1バイト）。**必ず守る**

## 種類ごとの文体
| kind | 使われ方 | 文体 |
|---|---|---|
| message | 画面下のメッセージ欄 | 常体の短い文（「扉を開けた。」）。「Get Item: 〜」のようなラベルは「アイテム取得: 〜」と半角コロン＋半角スペース |
| fmt | 書式付き文字列（%d、%s が値に置き換わる）、またはつなぎ合わせる部品 | 内容と `near` を見て決める |
| float | キャラクターの頭上に浮かぶ文字 | 全角19文字以内の短い語（「回避！」「会心！」） |
| ui | 画面のラベル・見出し・ボタン | 体言止めで短く |
| text | 自動判定できなかったもの | 内容で判断する。短いラベルなら体言止め、文ならメッセージと同じ常体、操作の説明（チュートリアル、ヘルプ）はです・ます調 |

チュートリアルのメッセージ（"Welcome to Geneforge! These messages will pop up..." のような、遊び方を教える文）と、画面の使い方の説明は**です・ます調**。

## 書式指定子（必ず守る）
- `%d` `%s` `%%` などは、**原文と同じ種類・同じ個数**を残す。`%%` は「%」記号の表示。
- 日本語の語順のために順番を入れ替えたいときは、**すべて**を `%1$s` `%2$d` のような順番指定にする（番号は原文での出現順）。通常の `%s` と混ぜない。
  例: 原文 `"%s takes %d points of fire damage."` → `"%sは%dの炎のダメージを受けた。"`（入れ替え不要）。
- `|` は改行の印。原文と同じ数を残す。

## つなぎ合わせる部品
- 英語では「名前 + " overwhelms " + 名前 + " with terror."」のように部品をつないで文を作っています。**並び順は変えられない**ので、日本語として自然に読めるよう部品を訳す。
  - `[名前] + ' is wounded by spines.'` → 「はトゲで傷ついた。」
  - `[名前] + ' overwhelms ' + [名前] + ' with terror.'` → `' overwhelms '`=「が」、`' with terror.'`=「を恐怖で圧倒した。」
- 名前のすぐ後ろにつながる部品（先頭が半角スペースの英文）は、先頭のスペースを**取り除いて**助詞から始める。
  名前・数値の前に来る部品（末尾が半角スペース）は、末尾のスペースを取り除いてよい（「: 」の後のスペースは残す）。
- 行頭の字下げ（先頭の2スペースなど）は残す。

## 決まっている UI 用語（本文の翻訳と統一）
難易度: カジュアル / ノーマル / ベテラン / トーメント。
Health: 体力。Energy / Spell Energy: 精神力。Essence: エッセンス。Level: レベル。Experience: 経験値。Skill Points: 技能ポイント。
Inventory: 持ち物。Junk Bag: ガラクタ袋。Quick Use: クイック使用。Journal: 日誌。Codex: 図鑑。Quests: クエスト。Special Items: 特別なアイテム。
Settings: 設定。Save / Load: セーブ / ロード。Character Editor: キャラクターエディター。Roster: 仲間一覧。Medals: メダル。
Make Creation: 創造体を作る。Absorb Creation: 創造体を吸収。Default Attack: 既定の攻撃。Melee Weapon: 近接武器。Missile Weapon: 飛び道具。
Armor: 防具（防御率の意味のときは「防御」）。Resistances: 耐性。Start Combat / End Combat: 戦闘開始 / 戦闘終了。coins: コイン。

## 出力と検査
1. `_jp_mod\trans_exe\ja\<担当名>.json` に UTF-8 の JSON で書く（Write ツール）: `{"cbb88": "訳", ...}`。キーは `id`。全 `id` を含める。
2. Bash で検査する:
   `cd "/l/SteamLibrary/steamapps/common/Geneforge 1 - Mutagen/_jp_mod" && PYTHONIOENCODING=utf-8 python -I tools/check_exe_chunk.py trans_exe <担当名>`
   エラー（E）が0になるまで直す。警告（W）も、訳し忘れや対訳表の不使用なら直す。
3. 最後に、処理件数、残った警告、自分で決めた訳語、判断に迷った箇所（最大5件）を短く報告する。
