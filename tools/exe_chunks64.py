"""Make translation chunks of the exe UI strings.
usage: python -I exe_chunks64.py TRANS_EXE_DIR [N_PARTS]
Writes TRANS_EXE_DIR/chunks/exeNN.json: [{"id","kind","en","near"?,"max_bytes"?}]
"""
import json, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
DEBUG = re.compile(r'\b(?:Error|error|Debug|debug|out of range|non-existant|nonexistent|Tried to|script failure|too int|bad header|'
                   r'Couldn.t|Undefined|not set for|called|Accessed|Attempted|TOO LONG|hot-shot|Invalid|Unknown command)\b')

def main(argv):
    tdir = argv[0]; parts = int(argv[1]) if len(argv) > 1 else 3
    units = json.load(open(os.path.join(tdir, 'exe_units.json'), encoding='utf-8'))
    sel = []
    for u in units:
        r = int(u['id'], 16)
        if not (0xc2000 <= r < 0xd4000) or u['kind'] == 'internal':
            continue
        en = u['en']
        if not re.search(r'[A-Za-z]{2}', en) or sum(c.isascii() for c in en) < len(en) * 0.9:
            continue
        if DEBUG.search(en) and not en.startswith(('Save Error', 'Load Error')):
            continue
        v = {'id': u['id'], 'kind': u['kind'], 'en': en}
        near = [n for n in u.get('near', []) if n != en][:5]
        if near:
            v['near'] = near
        if u.get('inline'):
            v['max_bytes'] = len(en.encode('mac_roman'))
        elif u['kind'] == 'float':
            v['max_bytes'] = 39
        sel.append(v)
    total = sum(len(v['en']) for v in sel)
    os.makedirs(os.path.join(tdir, 'chunks'), exist_ok=True)
    per = total / parts; cur = []; size = 0; k = 1
    for v in sel:
        cur.append(v); size += len(v['en'])
        if size >= per and k < parts:
            json.dump({'units': cur}, open(os.path.join(tdir, 'chunks', f'exe{k:02d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
            k += 1; cur = []; size = 0
    json.dump({'units': cur}, open(os.path.join(tdir, 'chunks', f'exe{k:02d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(sel), 'strings', total, 'chars in', k, 'parts')

if __name__ == '__main__':
    main(sys.argv[1:])
