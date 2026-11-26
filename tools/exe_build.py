"""Write geneforge_jp/exe_strings.tsv from trans_exe/exe_units.json and translations.

usage: python -I exe_build.py TRANS_EXE_DIR OUT_TSV [extra.json ...]
Translations: TRANS_EXE_DIR/ja/*.json ({"<id>": "訳"}) and any extra json given.
"""
import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
BS = chr(92)
# cea70: the window title goes to SDL_CreateWindow, which wants UTF-8 (not EUC-JP)
SKIP = {'cea70'}
ESC = {BS: BS + BS, '\t': BS + 't', '\n': BS + 'n', '\r': BS + 'r'}


def esc(s):
    return ''.join(ESC.get(ch, ch) for ch in s)


def esc_raw(b):
    return ''.join(ESC.get(chr(c), chr(c)) if c < 0x80 else f'{BS}x{c:02x}' for c in b)


def main(argv):
    tdir, out = argv[0], argv[1]
    units = {u['id']: u for u in json.load(open(os.path.join(tdir, 'exe_units.json'), encoding='utf-8'))}
    tr = {}
    for f in sorted(glob.glob(os.path.join(tdir, 'ja', '*.json'))) + argv[2:]:
        for k, v in json.load(open(f, encoding='utf-8')).items():
            if not k.startswith('_') and isinstance(v, str) and v:
                tr[k] = v
    rows = ['# rva\tenglish\tjapanese\tcode refs\tpointer refs']
    n = 0
    for k, ja in sorted(tr.items(), key=lambda x: int(x[0], 16)):
        u = units.get(k)
        if not u or u['kind'] == 'internal' or k in SKIP:
            continue
        code = ','.join(f'{c[0]:x}' + (f'+{c[1]:x}' if c[1] else '') + (':r' if c[2] < 0 else f':{c[2]:x}' if c[2] else '') for c in u['code'])
        ptr = ','.join(f'{p:x}' for p in u['ptr'])
        rows.append(f"{k}\t{esc_raw(u['en'].encode('mac_roman'))}\t{esc(ja)}\t{code}\t{ptr}")
        n += 1
    # strings kept in char arrays of .data: written in place ("=field size" in the code column)
    dp = os.path.join(tdir, 'data_strings.json')
    if os.path.exists(dp):
        for r in json.load(open(dp, encoding='utf-8')):
            rows.append(f"{r['rva']}\t{esc_raw(r['en'].encode('mac_roman'))}\t{esc(r['ja'])}\t={r['size']:x}\t")
            n += 1
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')
    print(n, 'strings ->', out)


if __name__ == '__main__':
    main(sys.argv[1:])
