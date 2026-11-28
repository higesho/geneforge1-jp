"""Make translation chunks for the Geneforge-only text calls that extract.py (from Avernum) missed.

usage:
    python -I extract_extra.py ORIG_SCRIPTS_DIR TRANS_DIR [--chunk-chars 7000]

Writes TRANS_DIR/chunks/<file>__xNN.json in the same format as make_chunks.py ("id" is the
literal index in the file, so build_scripts.py puts the translations back unchanged) and
prints the chunk names. Kinds: see EXTRA.
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract  # noqa: E402

EXTRA = {
    'create_text_bubble', 'shop_arg', 'set_top_string', 'dlog_set_text', 'dlog_set_num_text',
    'basic_ok_big_dialog', 'basic_ok_dialog', 'print_big_str_color', 'show_object_disarm_window',
}
# byte limits (EUC-JP) given to the translators as full-width characters
MAX_BYTES = {'create_text_bubble': 39}


def main(argv):
    chunk_chars = 7000
    if '--chunk-chars' in argv:
        i = argv.index('--chunk-chars')
        chunk_chars = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2:
        print(__doc__)
        return 2
    src, tdir = argv
    cdir = os.path.join(tdir, 'chunks')
    names = []
    for fn in sorted(os.listdir(src)):
        if not fn.lower().endswith('.txt'):
            continue
        data = open(os.path.join(src, fn), 'rb').read()
        units = []
        for idx, (s, e, b, kind, comment, stmt) in enumerate(extract.literals(data)):
            en = extract.decode(b)
            if kind not in EXTRA or extract.NO_LETTERS.match(en):
                continue
            u = {'id': idx, 'kind': kind, 'en': en}
            if comment:
                u['ctx'] = comment
            if stmt.count('"') > 2:
                u['code'] = stmt
            if kind in MAX_BYTES:
                u['max'] = MAX_BYTES[kind] // 2
            units.append(u)
        parts, cur, size = [], [], 0
        for u in units:
            if cur and size + len(u['en']) > chunk_chars:
                parts.append(cur)
                cur, size = [], 0
            cur.append(u)
            size += len(u['en'])
        if cur:
            parts.append(cur)
        base = fn[:-4]
        for k, p in enumerate(parts, 1):
            name = f'{base}__x{k:02d}'
            with open(os.path.join(cdir, name + '.json'), 'w', encoding='utf-8') as f:
                json.dump({'file': base, 'part': k, 'of': len(parts), 'units': p}, f, ensure_ascii=False, indent=0)
            names.append((name, sum(len(u['en']) for u in p), len(p)))
    for n, c, k in names:
        print(n, c, k)
    print(len(names), 'chunks', sum(c for _, c, _ in names), 'chars', sum(k for _, _, k in names), 'units')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
