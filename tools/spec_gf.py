"""Boxes, texts and styles of the Geneforge 1 - Mutagen UI images (used by make_images.py).

Coordinates were measured on the original images in
"Geneforge Mutagen Files/Graphics Core" (boxes are (x0, y0, x1, y1), x1/y1 exclusive).
Terms follow trans/STYLE.md section 6, trans/glossary.json and the exe UI strings
(trans_exe/ja): 名簿/訓練, 技能, 能力, 移動, 記録, 持ち物, がらくた袋, 創造体を吸収, 購入,
アクティブ能力/パッシブ能力 (textdocs), ニューゲーム/ロード/説明書/設定/メダル (textdocs 43-47).

The sprite sheets G128/G130/G133 have 1-pixel black grid lines between the cells; the
'clear' boxes stay inside them.
"""

FONTS = 'C:/Windows/Fonts/'
POP = (FONTS + 'HGRPP1.TTC', 1)          # HGP創英角ポップ体: rounded heavy display face like the English one
GOTHIC_UB = (FONTS + 'HGRSGU.TTC', 1)    # HGP創英角ゴシックUB
UD_B = (FONTS + 'BIZ-UDGothicB.ttc', 0)  # BIZ UDゴシック Bold (small captions)
YU_GOTHIC_B = (FONTS + 'YuGothB.ttc', 0)
MINCHO_B = (FONTS + 'yumindb.ttf', 0)    # Yu Mincho Demibold

TUT_INK = (12, 42, 10)                   # dark green-black of the tutorial pictures
SHEET_GREEN = (36, 52, 2)                # "Creation Upgrades" labels on G128

STYLES = {
    # G158 title menu: cream letters, light upper-left / brown lower-right bevel,
    # thin black edge, soft black halo
    'title': {
        'glow': {'colour': (0, 0, 0), 'grow': 5, 'blur': 1.6, 'alpha': 0.85, 'offset': (1, 1)},
        'edge': {'colour': (8, 6, 2), 'width': 3},
        'fill_top': (236, 240, 228), 'fill_bottom': (206, 210, 190),
        'lo': {'colour': (146, 116, 78), 'width': 2},
        'hi': {'colour': (252, 252, 246)},
    },
    # G203 in-game menu: embossed dark green
    'menu': {
        'edge': {'colour': (14, 30, 2), 'width': 3},
        'fill': (64, 94, 32),
        'lo': {'colour': (30, 48, 12), 'width': 1},
        'hi': {'colour': (136, 156, 104)},
    },
    # G220 heading: very dark green, highlight, black drop shadow
    'continues': {
        'glow': {'colour': (0, 0, 0), 'grow': 3, 'blur': 1.2, 'alpha': 0.8, 'offset': (2, 2)},
        'edge': {'colour': (0, 18, 0), 'width': 3},
        'fill': (4, 50, 14),
        'lo': {'colour': (0, 24, 0), 'width': 1},
        'hi': {'colour': (70, 116, 84)},
    },
    # tutorial pictures G169-G172
    'tut': {'fill': TUT_INK},
    # G128 green labels of the creation sheet
    'sheet_green': {'fill': SHEET_GREEN},
    # white labels with a soft dark shadow (G128 tabs, G133 tabs and buttons)
    'white': {
        'shadow': {'colour': (0, 0, 0), 'offsets': [(1, 1), (1, 2), (2, 2)], 'blur': 0.5, 'alpha': 0.4},
        'fill': (244, 250, 244),
    },
    'white_btn': {
        'shadow': {'colour': (0, 20, 0), 'offsets': [(1, 1)], 'alpha': 0.7},
        'fill': (240, 244, 236),
    },
    # ROSTER / TRAIN on G128: cream with yellow-green shading
    'roster': {
        'fill': (248, 248, 236),
        'lo': {'colour': (172, 202, 138), 'width': 1},
    },
    # G130: dark green-black letters in a pale glow
    'pack': {
        'glow': {'colour': (240, 240, 180), 'grow': 5, 'blur': 1.2, 'alpha': 0.95},
        'fill': (22, 30, 2),
        'hi': {'colour': (70, 96, 40)},
    },
    # G133 Travel: orange gradient with a dark red outline
    'travel': {
        'edge': {'colour': (110, 22, 0), 'width': 3},
        'fill_top': (255, 214, 150), 'fill_bottom': (226, 92, 36),
    },
    # G133 RECORD on the green button
    'record': {
        'shadow': {'colour': (8, 40, 16), 'offsets': [(1, 1), (2, 2)], 'alpha': 0.8},
        'fill': (228, 230, 226),
    },
    # G133 Expand / Close: beige serif with a dark shadow
    'beige': {
        'shadow': {'colour': (30, 26, 12), 'offsets': [(1, 1)], 'alpha': 0.8},
        'fill': (216, 202, 168),
    },
    # G142 plaque: green letters on parchment
    'plaque': {'fill_top': (86, 148, 58), 'fill_bottom': (58, 114, 30)},
}


def T(box, lines, font, size, style, **kw):
    if isinstance(lines, str):
        lines = [lines]
    d = dict(box=box, lines=lines, font=font, size=size, style=style)
    d.update(kw)
    return d


def tut_caption(box, lines, **kw):
    kw.setdefault('align', 'left')
    kw.setdefault('lead', 1)
    kw.setdefault('min', 11)
    return T(box, lines, GOTHIC_UB, 14, 'tut', **kw)


def tut_heading(text):
    return T((5, 1, 300, 28), text, POP, 25, 'tut', align='left', dx=1)


# G158 rows: 7 items, 43 px apart
G158_ROWS = [(2, 'ニューゲーム'), (45, 'ロード'), (88, '説明書'), (131, '設定'),
             (174, 'クレジット'), (217, 'メダル'), (260, '終了')]

# G203 rows between the black lines (every 28 px); rows 2 and 5 are empty
G203_ROWS = [(1, 'ゲームに戻る'), (57, 'セーブ'), (85, 'ロード'), (141, '設定'),
             (169, 'ショートカットキー'), (197, 'チートコード入力'),
             (225, 'タイトル画面に戻る'), (253, '終了')]

SPEC = {
    'G158.png': {
        'erase': [('clear', (0, 0, 315, 350))],
        'texts': [T((6, y + 1, 309, y + 41), s, POP, 36, 'title') for y, s in G158_ROWS],
        'preview_bg': (60, 80, 120),
    },
    'G203.png': {
        'erase': [('clear', (1, y, 289, y + 27)) for y, _ in G203_ROWS],
        'texts': [T((6, y + 1, 284, y + 27), s, POP, 22, 'menu', dy=0) for y, s in G203_ROWS],
        'preview_bg': (226, 214, 180),
    },
    'G142.png': {
        'erase': [('inpaint', (50, 50, 260, 79), 'all', 0, 0),
                  ('inpaint', (72, 88, 238, 143), 'all', 0, 0),
                  ('grain', (50, 50, 260, 79), (28, 60, 56, 140), 1.0),
                  ('grain', (72, 88, 238, 143), (28, 60, 56, 140), 1.0)],
        'texts': [T((40, 56, 268, 140), 'スーシア島', POP, 50, 'plaque')],
        'preview_bg': (255, 0, 255),
    },
    'G220.png': {
        'erase': [('clear', (6, 3, 396, 39))],
        'texts': [T((12, 2, 396, 36), '冒険は続く…', POP, 31, 'continues', align='left')],
        'preview_bg': (255, 0, 255),
        'preview_scale': 1,
    },
    'G169.png': {
        'erase': [('clear', (2, 2, 160, 28)),
                  ('clear', (13, 28, 214, 70)), ('clear', (13, 69, 79, 74)), ('clear', (91, 69, 214, 74)),
                  ('clear', (166, 86, 319, 136))],
        'texts': [tut_heading('戦い方'),
                  tut_caption((15, 28, 222, 70), ['1. 近接武器か飛び道具か、', '攻撃の種類をこのボタンで', '選びます。']),
                  tut_caption((169, 87, 320, 135), ['2. 敵が立っている', 'マスを選ぶと', '攻撃します。'])],
    },
    'G170.png': {
        'erase': [('clear', (2, 2, 230, 28)), ('clear', (13, 28, 222, 58)), ('clear', (226, 28, 420, 58)),
                  # the inventory tabs inside the picture (On Ground / Junk Bag)
                  ('inpaint', (240, 72, 316, 92), 'light', 150, 1),
                  ('inpaint', (319, 72, 395, 92), 'light', 175, 1)],
        'texts': [tut_heading('アイテムを拾う'),
                  tut_caption((15, 28, 224, 58), ['1. アイテムの隣に立ち、', '持ち物ボタンを押します。']),
                  tut_caption((228, 28, 466, 58), ['2. 地面にある拾いたい', 'アイテムを選びます。']),
                  T((242, 73, 280, 92), '地面', POP, 13, 'white'),
                  T((319, 73, 395, 92), 'がらくた袋', POP, 13, 'white')],
        # the black-outlined arrow that crosses the On Ground tab
        'restore': [('poly', [(319, 59), (316, 55), (278, 87), (281, 90)]),
                    ('poly', [(261, 103), (273, 82), (286, 93)])],
    },
    'G171.png': {
        'erase': [('clear', (2, 2, 230, 28)), ('clear', (13, 28, 222, 58)), ('clear', (226, 28, 420, 58))],
        'texts': [tut_heading('扉とキャニスター'),
                  tut_caption((15, 28, 224, 58), ['1. 扉の隣に立つと', '扉が開きます。']),
                  tut_caption((228, 28, 466, 58), ['2. キャニスターを選ぶと、', 'その力を吸収します。'])],
    },
    'G172.png': {
        'erase': [('clear', (2, 2, 190, 28)), ('clear', (13, 28, 445, 58)),
                  # the dialog inside the picture: title bar and the two lines of text
                  ('inpaint', (272, 75, 408, 92), 'light', 140, 1),
                  ('inpaint', (238, 121, 398, 143), 'dark', 120, 1)],
        'texts': [tut_heading('能力を使う'),
                  tut_caption((15, 28, 226, 58), ['1. 能力やアイテムを使うには', '「能力を使う」ボタンを押します。']),
                  tut_caption((228, 28, 466, 58), ['2. 使いたい能力か', 'アイテムを選びます。']),
                  T((272, 76, 408, 92), '使う能力・アイテム', POP, 12, 'white'),
                  T((240, 122, 400, 143), ['使う能力かアイテムを選んでください。', '能力は精神力とエッセンスを消費します。'],
                    UD_B, 9, 'tut', align='left', lead=1, min=8)],
    },
    'G128.png': {
        'erase': [('clear', (393, 253, 710, 297)), ('clear', (393, 298, 710, 342)),
                  ('clear', (90, 333, 163, 351)), ('clear', (90, 352, 163, 370)),
                  ('clear', (915, 390, 990, 435)), ('clear', (915, 436, 990, 481)),
                  ('clear', (699, 585, 955, 630)), ('clear', (699, 681, 955, 709)),
                  ('clear', (699, 760, 955, 788))],
        'texts': [T((395, 258, 708, 295), '技能と訓練', POP, 23, 'white'),
                  T((395, 303, 708, 340), '能力', POP, 23, 'white'),
                  T((91, 333, 162, 351), '名簿', POP, 17, 'roster', bold=1),
                  T((91, 352, 162, 370), '訓練', POP, 17, 'roster', bold=1),
                  T((916, 392, 988, 433), '移動', POP, 23, 'white'),
                  T((916, 438, 988, 479), '完了', POP, 23, 'white'),
                  T((702, 585, 953, 609), '創造体の強化', POP, 22, 'sheet_green'),
                  T((702, 609, 953, 629), 'レベルと能力値', POP, 17, 'sheet_green'),
                  T((702, 685, 953, 708), 'アクティブ能力', POP, 18, 'sheet_green'),
                  T((702, 764, 953, 787), 'パッシブ能力', POP, 18, 'sheet_green')],
        'preview_scale': 1,
    },
    'G130.png': {
        'erase': [('inpaint', (108, 24, 244, 57), 'all', 0, 0),
                  ('clear', (398, 4, 575, 44))],
        'texts': [T((112, 25, 240, 56), '装備中', POP, 26, 'pack'),
                  T((410, 9, 560, 40), '持ち物', POP, 27, 'pack')],
        'preview_scale': 1,
    },
    'G133.png': {
        'erase': [('inpaint', (352, 9, 434, 37), 'light', 150, 1),
                  ('clear', (381, 129, 503, 155)),
                  ('clear', (188, 164, 445, 208)),
                  ('clear', (188, 299, 445, 343)),
                  ('clear', (1, 297, 95, 326)), ('clear', (1, 327, 95, 356)),
                  ('inpaint', (191, 346, 308, 366), 'light', 150, 1),
                  ('inpaint', (316, 348, 362, 373), 'light', 150, 1),
                  ('inpaint', (370, 348, 416, 373), 'light', 150, 1)],
        'texts': [T((352, 10, 434, 36), '記録', POP, 22, 'record'),
                  T((383, 129, 500, 154), '移動', POP, 24, 'travel', align='left'),
                  T((190, 167, 314, 205), '地面', POP, 20, 'white'),
                  T((319, 167, 443, 205), '容器', POP, 20, 'white'),
                  T((190, 302, 314, 340), 'がらくた袋', POP, 16, 'white'),
                  T((319, 302, 443, 340), 'がらくた袋を売る', POP, 16, 'white'),
                  T((4, 300, 92, 324), '拡大', MINCHO_B, 17, 'beige', align='left', bold=1),
                  T((4, 330, 92, 354), '閉じる', MINCHO_B, 17, 'beige', align='left', bold=1),
                  T((191, 345, 307, 366), '創造体を吸収', POP, 16, 'white_btn'),
                  T((314, 347, 364, 372), '購入', POP, 19, 'white_btn'),
                  T((368, 347, 418, 372), '購入', POP, 19, 'white_btn')],
        'preview_scale': 1,
    },
}
