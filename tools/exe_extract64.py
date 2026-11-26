"""List the UI strings of Geneforge Mutagen.exe (x64) with every place that refers to them.

usage:
    python -I exe_extract64.py EXE OUT_DIR

The exe refers to its strings with RIP-relative operands (lea rcx,[rip+disp32]) and with
64-bit pointers in data tables (base relocations). For each NUL-terminated string in the
game's part of .rdata that is referred to, writes
    OUT_DIR/exe_units.json   [{"id": "rva hex", "en", "kind", "near": [...], "code": [rva of disp32],
                               "ptr": [rva of pointer], "interior": bool}]
"kind": message (message log), ui (drawn in a box), fmt (sprintf format), float (floating text),
        internal (file names, cheat codes: never translated), text (other).
"""
import collections
import json
import os
import re
import struct
import sys

import capstone
import pefile

sys.stdout.reconfigure(encoding='utf-8')

# Steam build function addresses (callee -> kind)
CALL_KIND = {0x140093580: 'message', 0x140093a50: 'ui', 0x1400937c0: 'ui', 0x140001650: 'fmt',
             0x140094090: 'ui', 0x140094c30: 'ui', 0x140095760: 'ui'}
FLOAT_FUNCS = [(0x140048800, 0x140048c00)]
CHEATS = {'resetshop', 'ddraw', 'healmenow', 'rechargeme', 'shieldsup', 'backtostart', 'retrain', 'iamweak', 'iampoor',
          'showmeall', 'dontshowmeall', 'location', 'whereami', 'showwaypoint', 'clearthisarea', 'igotarock', 'forgiveme',
          'iloveserviles', 'ihateserviles', 'clearallsects', 'gsdf %d %d', 'chee %d', 'mobpet', 'mobbasic'}
INTERNAL_WORDS = ('Spiderweb Software', 'Geneforge Mutagen Files', 'Saved Games', 'Save%d', 'header', 'SDL_', 'GF1ScenData',
                  '.txt', '.dat', '.png', 'NullZone', 'Geneforge Files', 'Num = %d', 'Act = %d', 'Type = %d', 'Targ = %d', 'FPS')
SPEC = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?[hlL]?[diouxXeEfgGcsp%]')


def is_internal(s):
    t = s.strip()
    if not re.search('[A-Za-z]{2}', SPEC.sub('', s)):
        return True
    if t in CHEATS or any(w in s for w in INTERNAL_WORDS):
        return True
    if s == t and ' ' not in t and re.fullmatch(r'[a-z0-9_%]+', t):
        return True
    return False


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    exe, out = argv
    pe = pefile.PE(exe)
    base = pe.OPTIONAL_HEADER.ImageBase
    img = pe.get_memory_mapped_image()
    secs = {s.Name.rstrip(b'\0').decode(): s for s in pe.sections}
    rd = secs['.rdata']
    r0, r1 = rd.VirtualAddress, rd.VirtualAddress + rd.Misc_VirtualSize
    # game strings live between the CRT name strings and the import names; take all, filter later
    refs = collections.defaultdict(lambda: {'code': [], 'ptr': [], 'calls': [], 'fn': set()})
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    # functions from .pdata
    pd = secs['.pdata']
    funcs = []
    for k in range(pd.Misc_VirtualSize // 12):
        b, e, _ = struct.unpack_from('<III', img, pd.VirtualAddress + k * 12)
        if b:
            funcs.append((b, e))
    funcs.sort()
    # linear sweep of the whole .text (leaf functions have no .pdata entry)
    import bisect
    fstarts = [f[0] for f in funcs]
    tx = secs['.text']
    md.skipdata = True
    sweep = list(md.disasm(bytes(img[tx.VirtualAddress:tx.VirtualAddress + tx.Misc_VirtualSize]), base + tx.VirtualAddress))
    for _once in (0,):
        insns = sweep
        for i, ins in enumerate(insns):
            if ins.id == 0:
                continue
            fi = bisect.bisect_right(fstarts, ins.address - base) - 1
            b = fstarts[fi] if fi >= 0 and funcs[fi][1] > ins.address - base else (ins.address - base) & ~0xff
            if not ins.disp_size == 4:
                continue
            for op in ins.operands:
                if op.type != capstone.x86.X86_OP_MEM:
                    continue
                rip = op.mem.base == capstone.x86.X86_REG_RIP
                # [imagebase_reg + index + rva]: inlined copy loops address strings by their RVA
                tgt = ins.address + ins.size + op.mem.disp - base if rip else op.mem.disp
                if not rip and not (op.mem.base or op.mem.index):
                    continue
                if True:
                    if r0 <= tgt < r1:
                        r = refs[tgt]
                        r['code'].append((ins.address - base + ins.disp_offset, ins.size - ins.disp_offset - 4 if rip else -1))
                        r['lea'] = r.get('lea', False) or (ins.mnemonic == 'lea' and rip)
                        r.setdefault('mn', set()).add(ins.mnemonic)
                        r['fn'].add(b)
                        for nx in insns[i + 1:i + 9]:
                            if nx.mnemonic == 'call' and nx.op_str.startswith('0x'):
                                r['calls'].append(int(nx.op_str, 16))
                                break
                        a = ins.address
                        if any(lo <= a < hi for lo, hi in FLOAT_FUNCS):
                            r['calls'].append('float')
    for blk in pe.DIRECTORY_ENTRY_BASERELOC:
        for e in blk.entries:
            if e.type != 10:
                continue
            tgt = struct.unpack_from('<Q', img, e.rva)[0] - base
            if r0 <= tgt < r1:
                refs[tgt]['ptr'].append(e.rva)
    # strings: start right after a NUL, printable (MacRoman high bytes allowed), NUL-terminated
    units = []
    # a string starts where something takes its address (lea, pointer) or right after a NUL
    starts = sorted(t for t in refs if img[t - 1] == 0 or refs[t].get('lea') or refs[t]['ptr'])
    startset = set(starts)
    # loads of string bytes (inlined copies: movups xmm0,[s] / [s+16] ...) belong to the string they are in
    extra = collections.defaultdict(list)
    for t in sorted(refs):
        if t in startset:
            continue
        cands = [s0 for s0 in starts if s0 < t and img.find(b'\0', s0) >= t]
        if cands:
            extra[max(cands)] += [(c[0], t - max(cands), c[1]) for c in refs[t]['code']]
    for t in starts:
        end = img.find(b'\0', t)
        raw = bytes(img[t:end])
        if len(raw) < 2 or not all(32 <= c < 127 or c >= 0x80 or c in (9, 10, 13) for c in raw):
            continue
        en = raw.decode('mac_roman')
        if not re.search('[A-Za-z]', en):
            continue
        interior = any(x in startset for x in range(t + 1, end))
        r = refs[t]
        loads = extra.get(t, [])
        inline = bool(loads) or not r.get('lea', True) and not r['ptr']
        kinds = collections.Counter(CALL_KIND.get(c, 'float' if c == 'float' else None) for c in r['calls'])
        kinds.pop(None, None)
        kind = 'internal' if is_internal(en) else (kinds.most_common(1)[0][0] if kinds else 'text')
        units.append({'id': f'{t:x}', 'en': en, 'kind': kind, 'code': [[c[0], 0, c[1]] for c in r['code']] + [list(x) for x in loads],
                      'ptr': r['ptr'], 'interior': interior, 'inline': inline, 'fn': sorted(r['fn'])})
    # neighbours: other strings used by the same functions (context for translators)
    byfn = collections.defaultdict(list)
    for u in units:
        for f in u['fn']:
            byfn[f].append(u['en'])
    for u in units:
        near = []
        for f in u['fn']:
            for s in byfn[f]:
                if s != u['en'] and s not in near:
                    near.append(s)
        u['near'] = near[:6]
        del u['fn']
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'exe_units.json'), 'w', encoding='utf-8') as f:
        json.dump(units, f, ensure_ascii=False, indent=0)
    c = collections.Counter(u['kind'] for u in units)
    print(len(units), 'strings', dict(c), 'interior', sum(u['interior'] for u in units))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
