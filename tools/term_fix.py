"""Apply trans/term_fixes.json ([[from, to], ...]) to the values of translation JSON files.

usage: python -I term_fix.py FIXES_JSON FILE_OR_DIR ...
"""
import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')


def main(argv):
    fixes = json.load(open(argv[0], encoding='utf-8'))
    files = []
    for a in argv[1:]:
        files += sorted(glob.glob(os.path.join(a, '*.json'))) if os.path.isdir(a) else [a]
    total = 0
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        n = 0
        for k, v in d.items():
            if k.startswith('_') or not isinstance(v, str):
                continue
            w = v
            for a, b in fixes:
                w = w.replace(a, b)
            if w != v:
                d[k] = w
                n += 1
        if n:
            json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
            print(f, n)
            total += n
    print(total, 'strings changed')


if __name__ == '__main__':
    main(sys.argv[1:])
