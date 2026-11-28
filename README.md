# Geneforge 1 - Mutagen 日本語化パッチ

Spiderweb Software の RPG「Geneforge 1 - Mutagen」（Steam 版）を日本語で遊べるようにする非公式パッチです。会話・本・クエスト・アイテム・画面の文字・説明書・地名まで、ゲーム内のほぼすべての文章を日本語にします。

- **紹介ページ**: https://higesho.github.io/geneforge1-jp/
- **ダウンロード**: [Releases](https://github.com/higesho/geneforge1-jp/releases/latest) の `Geneforge1_JP_<版>.zip`
- **スパイダーウェブ作品の日本語化（作品一覧）**: https://higesho.github.io/spiderweb-ja/

![タイトル画面](docs/img/title.jpg)

## 使い方
1. ZIP の中身（`version.dll` と `geneforge_jp` フォルダ）をゲームのフォルダ（`Geneforge Mutagen.exe` のある場所）にコピーする
2. Steam からゲームを起動する

ゲームの元のファイルは書き換えません。元に戻すときは、コピーしたファイルとフォルダを削除します。詳しくは ZIP 内の `geneforge_jp/README.txt` か紹介ページを見てください。

Steam 版（Windows、v1.0.4）に対応しています。GOG 版と Epic 版には、今のところ対応していません（対応できない版では日本語化を自動で止め、英語のまま起動します）。

## 翻訳の規模
| 対象 | 件数 |
|---|---|
| 会話・本・イベント・説明の文 | 12,670 |
| 人物・創造体・アイテム・能力の名前 | 1,078 |
| 地名・地図の場所の名前 | 194 |
| 画面・メッセージ・メダルの文字 | 844 |
| 文字入りの画像 | 12 枚 |

## 中身
- `src/` — `version.dll`（SDL2.dll が読み込むプロキシ DLL）。日本語の描画、ファイルの差し替え、exe 内の文字列の置き換え。`build.bat` で配布版、`build.bat test` で試験用（配布しない）
- `tools/` — 翻訳の抽出・検査・組み立て、画像の描き直し、差分パッチ（`make_patch.py`）と配布 ZIP（`build_release.py`）の作成
- `trans/` — 本文の訳（`ja/`）、対訳表、文体の決まり（`STYLE.md`）
- `trans_exe/` — exe 内の画面の文字の訳

## 不具合・誤訳の報告
表示の崩れ、誤訳、不自然な言い回しなどは [Issues](https://github.com/higesho/geneforge1-jp/issues) にお寄せください。

## 免責
本パッチは非公式のファン翻訳であり、Spiderweb Software とは関係ありません。使用は自己責任でお願いします。Geneforge は Spiderweb Software の商標です。
