"""Test driver for the test build of version.dll.
usage: gt.py start | stop | run "cmd1; cmd2; ..." [timeout] | shot NAME | log"""
import os, sys, time, subprocess
GAME = r"L:\SteamLibrary\steamapps\common\Geneforge 1 - Mutagen"
DATA = os.path.join(GAME, "geneforge_jp")
OUT = os.path.join(GAME, "_jp_mod", "shots")

def run(cmds, timeout=60):
    os.makedirs(DATA, exist_ok=True)
    done = os.path.join(DATA, "done.txt")
    b = int(time.time() * 1000) % 1000000000
    if os.path.exists(done): os.remove(done)
    tmp = os.path.join(DATA, "cmd.tmp")
    out = []
    for c in cmds:
        c = c.strip()
        if c.startswith("click ") and " r" not in c:
            x, y = c.split()[1:3]
            out += [f"down {x} {y}", "wait 3", f"up {x} {y}"]
        elif c:
            out.append(c)
    cmds = out
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(f"{b}\n" + "\n".join(c.strip() for c in cmds if c.strip()) + "\n")
    os.replace(tmp, os.path.join(DATA, "cmd.txt"))
    t = time.time()
    while time.time() - t < timeout:
        if os.path.exists(done):
            try:
                if open(done).read().strip() == str(b): return True
            except OSError: pass
        time.sleep(0.1)
    print("TIMEOUT"); return False

def png(name):
    from PIL import Image
    src = os.path.join(DATA, name + ".bmp")
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, name + ".png")
    Image.open(src).convert("RGB").save(dst); os.remove(src)
    print(dst)

if __name__ == "__main__":
    a = sys.argv[1]
    if a == "start":
        subprocess.run(["powershell", "-NoProfile", "-Command", "$env:SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS='0'; Start-Process -WorkingDirectory '%s' -FilePath '%s'" % (GAME, os.path.join(GAME, "Geneforge Mutagen.exe"))])  # a foreground launch (else the window can stay 640x480)
    elif a == "stop":
        subprocess.run(["taskkill", "/f", "/im", "Geneforge Mutagen.exe"], capture_output=True)
    elif a == "run":
        run(sys.argv[2].split(";"), int(sys.argv[3]) if len(sys.argv) > 3 else 60)
    elif a == "shot":
        if run([f"shot {sys.argv[2]}.bmp"]): png(sys.argv[2])
    elif a == "log":
        print(open(os.path.join(DATA, "geneforge_jp.log"), encoding="utf-8", errors="replace").read()[-3000:])
