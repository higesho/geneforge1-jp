"""Write the Japanese zone names and automap labels into GF1ScenData.dat.

usage: python -I gf_scen.py ORIGINAL_DAT GLOSSARY_JSON OUTPUT_DAT

Layout (Geneforge 1 - Mutagen):
    0x0000  u16 zone count (0x51), u16 ?
    0x0004  zone headers, 0x34 bytes each: name (32-byte field, NUL terminated) + numbers
    later   per zone, arrays of 40-byte automap label fields (39 chars + NUL); a field may keep
            old bytes after its NUL ("Woodworkers\\0Hall"), so a field is a match only where it
            starts at a multiple of 40 from the other labels of its array.
Translations come from the glossary (cat "zone name" / "map label"), EUC-JP, zero filled.
"""
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
NORMALIZE = str.maketrans({'～': '〜', '－': '−'})


def euc(s):
    return s.translate(NORMALIZE).encode('euc_jp')


def label_slots(d, names):
    """File offsets of the 40-byte label fields holding one of names."""
    hits = []
    for en in names:
        b = en.encode('mac_roman') + b'\0'
        for m in re.finditer(re.escape(b), d):
            o = m.start()
            if o >= 0x1144 and d[o - 1] == 0:
                hits.append((o, en))
    hits.sort()
    good = []
    for i, (o, en) in enumerate(hits):
        # neighbours within 15 fields: some must be a whole number of fields away
        near = [p for p, _ in hits if p != o and abs(p - o) < 40 * 16]
        if near and not any((p - o) % 40 == 0 for p in near):
            continue
        good.append((o, en))
    return good


def main(argv):
    src, gpath, out = argv
    d = bytearray(open(src, 'rb').read())
    gl = json.load(open(gpath, encoding='utf-8'))
    # a name also used in the text may be listed under another category: any entry will do
    anyc = {g['en']: g['ja'] for g in gl if g.get('ja')}
    zone = dict(anyc)
    # the label list comes from the candidates (cat "map label"); the translation from any entry
    cand = json.load(open(gpath.replace('glossary.json', 'glossary_candidates.json'), encoding='utf-8'))
    label = {c['en']: anyc[c['en']] for c in cand if c.get('cat') == 'map label' and c['en'] in anyc}
    # labels the candidate list filed under another category (or with another meaning:
    # the map label "Pool" is a pool of water, not the scout Pool)
    xp = gpath.replace('glossary.json', 'scen_labels_extra.json')
    try:
        label.update(json.load(open(xp, encoding='utf-8')))
    except FileNotFoundError:
        pass
    n = d[0] | d[1] << 8
    errors = 0
    done_z = 0
    for i in range(n):
        o = 4 + i * 0x34
        en = bytes(d[o:o + 32]).split(b'\0')[0].decode('mac_roman')
        ja = zone.get(en)
        if not ja:
            if en != 'Zone Name':
                print('zone not translated:', en)
            continue
        b = euc(ja)
        if len(b) > 31:
            print('zone too long:', en, ja, len(b))
            errors += 1
            continue
        d[o:o + 32] = b + b'\0' * (32 - len(b))
        done_z += 1
    done_l = 0
    seen = set()
    for o, en in label_slots(bytes(d), list(label)):
        b = euc(label[en])
        if len(b) > 39:
            print('label too long:', en, label[en], len(b))
            errors += 1
            continue
        d[o:o + 40] = b + b'\0' * (40 - len(b))
        done_l += 1
        seen.add(en)
    for en in label:
        if en not in seen:
            print('label not found:', en)
    open(out, 'wb').write(d)
    print(f'{done_z} zone names, {done_l} labels ({len(seen)} distinct) -> {out}; {errors} errors')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
