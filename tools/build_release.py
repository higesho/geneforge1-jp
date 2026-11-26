"""Assemble the release ZIP (drop-in layout: copy the contents into the game folder).

usage:
    python -I build_release.py ORIGINAL_ROOT GAME_ROOT OUT_DIR VERSION PAGE_URL HISTORY_TXT

ORIGINAL_ROOT: a game-folder-shaped tree of the untouched files ("Geneforge Mutagen Files/...").
GAME_ROOT:     a game-folder-shaped tree with the Japanese files built in.
HISTORY_TXT:   the update history lines for the README (UTF-8).
The DLL (src/build/release), ini and exe-string table are taken from this mod folder.
Writes OUT_DIR/Geneforge1_JP_<VERSION>.zip with
    version.dll, geneforge_jp/jp_patch.bin, geneforge_jp/exe_strings.tsv,
    geneforge_jp/geneforge_jp.ini, geneforge_jp/README.txt
"""
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
SRC = os.path.join(MOD, 'dist_src')


def main(argv):
    if len(argv) != 6:
        print(__doc__)
        return 2
    orig, game, out, version, page, hist = argv
    name = 'Geneforge1_JP_' + version
    stage = os.path.join(out, name)
    shutil.rmtree(stage, ignore_errors=True)
    data = os.path.join(stage, 'geneforge_jp')
    os.makedirs(data)
    subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'make_patch.py'), orig, game,
                           os.path.join(data, 'jp_patch.bin')])
    dll = os.path.join(MOD, 'src', 'build', 'release', 'version.dll')
    if b'cmd.txt' in open(dll, 'rb').read():
        raise SystemExit('the release DLL contains the test harness')
    shutil.copy2(dll, os.path.join(stage, 'version.dll'))
    shutil.copy2(os.path.join(SRC, 'geneforge_jp.ini'), os.path.join(data, 'geneforge_jp.ini'))
    shutil.copy2(os.path.join(MOD, 'exe_strings.tsv'), os.path.join(data, 'exe_strings.tsv'))
    t = open(os.path.join(SRC, 'README.txt'), encoding='utf-8').read()
    h = open(hist, encoding='utf-8-sig').read().rstrip('\n')
    t = t.replace('__VERSION__', version).replace('__PAGE_URL__', page).replace('__HISTORY__', h)
    t = t.replace('\r\n', '\n').replace('\n', '\r\n')
    with open(os.path.join(data, 'README.txt'), 'w', encoding='utf-8-sig', newline='') as fh:
        fh.write(t)

    zpath = os.path.join(out, name + '.zip')
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dirpath, _, files in os.walk(stage):
            for fn in sorted(files):
                p = os.path.join(dirpath, fn)
                z.write(p, os.path.relpath(p, stage).replace('\\', '/'))   # contents at the ZIP root
    print('wrote', zpath, os.path.getsize(zpath), 'bytes')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
