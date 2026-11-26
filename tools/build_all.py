"""Build every translated file and the patch from the translations.

usage: python -I build_all.py [--install]

1. trans/term_fixes.json applied to trans/ja and trans_exe/ja
2. build_data/root/Geneforge Mutagen Files/Scripts   (build_scripts.py)
3. build_data/root/Geneforge Mutagen Files/GF1ScenData.dat (gf_scen.py)
4. build_data/root/Geneforge Mutagen Files/Graphics Core/<img_out files>
5. exe_strings.tsv (exe_build.py) and build_data/jp_patch.bin (make_patch.py)
--install: copies jp_patch.bin and exe_strings.tsv into <game>/geneforge_jp for testing.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
GAME = os.path.dirname(MOD)
ROOT = os.path.join(MOD, 'build_data', 'root')
FILES = os.path.join(ROOT, 'Geneforge Mutagen Files')


def run(*args):
    print('>', ' '.join(os.path.basename(a) if a.endswith('.py') else a for a in args))
    subprocess.check_call([sys.executable, '-I'] + list(args), cwd=MOD)


def main(argv):
    t = os.path.join(HERE, '{}.py')
    if '--no-fix' not in argv:   # skip while translators are still writing trans/ja
        run(t.format('term_fix'), 'trans/term_fixes.json', 'trans/ja', 'trans_exe/ja')
    shutil.rmtree(ROOT, ignore_errors=True)
    os.makedirs(os.path.join(FILES, 'Scripts'))
    os.makedirs(os.path.join(FILES, 'Graphics Core'))
    run(t.format('build_scripts'), 'orig/Scripts', 'trans', os.path.join(FILES, 'Scripts'))
    run(t.format('gf_scen'), 'orig/GF1ScenData.dat', 'trans/glossary.json', os.path.join(FILES, 'GF1ScenData.dat'))
    for fn in sorted(os.listdir(os.path.join(MOD, 'img_out'))):
        shutil.copy2(os.path.join(MOD, 'img_out', fn), os.path.join(FILES, 'Graphics Core', fn))
    run(t.format('exe_build'), 'trans_exe', 'exe_strings.tsv')
    run(t.format('make_patch'), GAME, ROOT, os.path.join(MOD, 'build_data', 'jp_patch.bin'))
    if '--install' in argv:
        d = os.path.join(GAME, 'geneforge_jp')
        os.makedirs(d, exist_ok=True)
        shutil.copy2(os.path.join(MOD, 'build_data', 'jp_patch.bin'), d)
        shutil.copy2(os.path.join(MOD, 'exe_strings.tsv'), d)
        print('installed into', d)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
