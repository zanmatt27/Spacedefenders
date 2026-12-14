"""
Tells you which Python and which pygame Space Defenders will use.

    python tools/check_setup.py

Run this when the game says pygame is missing but pip claims it is already
installed: it shows the interpreter that is actually running the game.
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    problems = []
    print("Python     :", sys.version.split()[0])
    print("Executable :", sys.executable)

    try:
        import pygame
        print("pygame     :", pygame.version.ver, "(ok)")
    except ImportError:
        print("pygame     : MISSING for this Python")
        problems.append(
            '"{exe}" -m pip install -r requirements.txt'.format(
                exe=sys.executable))

    pip = subprocess.run(
        [sys.executable, "-m", "pip", "--version"],
        capture_output=True, text=True)
    print("pip        :", pip.stdout.strip()
          or "not installed here (fine as long as pygame imported above)")

    version = sys.version_info
    if version < (3, 10):
        problems.append("Install Python 3.10 or newer.")

    missing = [name for name in ("nebula.png", "player_ship.png", "music.wav")
               if not os.path.exists(os.path.join(ROOT, "assets", name))]
    if missing:
        problems.append("Run: python make_assets.py")
    else:
        print("assets     : ok")

    music = os.path.join(ROOT, "assets", "music")
    songs = []
    if os.path.isdir(music):
        songs = [n for n in os.listdir(music)
                 if n.lower().endswith((".mp3", ".ogg", ".wav", ".flac", ".mod"))]
    print("your songs :", ", ".join(songs) if songs else
          "none (using the generated soundtrack)")

    print()
    if problems:
        print("Fix this first:")
        for line in problems:
            print("  " + line)
        return 1
    print("Everything looks ready. Start the game with:")
    print("  \"{}\" main.py".format(sys.executable))
    return 0


if __name__ == "__main__":
    sys.exit(main())
