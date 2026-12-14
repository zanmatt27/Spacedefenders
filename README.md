# Space Defenders

A small arcade space shooter built with **Python + Pygame**. Fly a
20-mission campaign across four worlds, shoot down waves of alien ships and a
capital ship boss, beat the one minute clock, collect streak prizes, earn
stars, and spend credits on ship upgrades, wingman drones, hull paint and a
10-tier battle pass.

![Campaign map](screenshots/map.png)
![Gameplay](screenshots/gameplay.png)

## What is in the game

- **20 missions** (`levels.py`) in 4 worlds: Outer Rim, Debris Field, Ion
  Storm and Void Gate. Each world has five missions and the fifth one ends in
  a **boss fight** (Dreadnought Zero, Scrap Titan, Storm Herald, Hive Queen).
  Every mission has three score targets, so each one is worth 1, 2 or 3
  stars, Angry Birds style.
- **One minute missions**: every level starts with a 60 second clock. Run out
  of time and the mission fails, so clear the waves and the boss before the
  buzzer. The clock turns orange at 25 seconds and flashes red under 10.
- **Wingman drones**: pick a model in the **DRONES** screen before you fly.
  *Swift* fires quick light shots, *Gunner* lobs slow heavy plasma that does
  double damage, and *Tank* shoots enemy bolts out of the air around you.
  Wingman prizes and hangar upgrades spawn the drone you picked.
- **Hull paint**: the **PAINT SHOP** has a hue/saturation colour wheel, a
  brightness slider and six presets — and you can type an exact six digit hex
  code. Your ship is repainted everywhere, including the title screen, and
  the choice is saved.
- **Campaign map**: clearing a mission with at least one star unlocks the
  next one. Your best score and star count are saved per mission.
- **Credits + Hangar**: five permanent upgrades (hull, fire rate, damage,
  wingmen, shields). Upgrades apply to every future mission.
- **Battle pass**: 10 tiers of credits and upgrade rewards, earned with XP
  from missions. Rewards are added automatically.
- **True fullscreen**: press `F11` (or start with
  `python main.py --fullscreen`). The window switches to your monitor's own
  native resolution, not SDL's default mode, and the fixed 900x640 canvas is
  scaled up with letterbox bars, so the aspect ratio never stretches. The
  windowed mode is resizable.
- **Exit button**: the title menu has an **EXIT** button next to the other
  options, so you can close the game with the mouse or a controller.
- **Your own music**: drop songs into `assets/music/` and they replace the
  generated soundtrack. `N` skips, `M` mutes.

## Play it

You need Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

On Windows you can also just run `py main.py` after installing the
requirements.

The requirements install **pygame-ce**, the maintained edition of pygame. It
imports as plain `pygame`, so nothing in the game code changes.

### Windows / Anaconda install errors

If `pip install` starts printing lines like `Skipping Cython compilation` and
ends with `ModuleNotFoundError: No module named 'distutils.msvccompiler'`, pip
is trying to **compile pygame from source** because your Python is newer than
the wheels of that release. That happens often with Anaconda's very new Python.
That build script is old and fails on modern Python, so installing compiler
tools will not fix it — use a prebuilt wheel instead:

```bash
# check what you are running (3.13 and 3.14 are fine with pygame-ce)
python -c "import sys; print(sys.platform, sys.version)"

# remove the half-installed copies, then install the wheels again
pip uninstall -y pygame pygame-ce
pip install -r requirements.txt
```

### "pygame is not installed" but pip says it is

This means the `py` launcher and `pip` belong to **two different Pythons**.
`pip` installed pygame-ce into Anaconda, but `py main.py` started another
interpreter (often the one from python.org or the Microsoft Store), and that
one has no pygame.

Check which interpreter each command uses:

```bash
py -c "import sys; print(sys.executable)"
pip -V
```

If the two paths differ, install into the interpreter you actually run:

```bash
py -m pip install -r requirements.txt
py main.py
```

Or simply use the Python that already has pygame:

```bash
python main.py
```

`python tools/check_setup.py` prints the interpreter, the pygame version and
the exact install command to use, so you can see what is going on at a glance.

If a wheel is still missing, make pip say so clearly instead of compiling:

```bash
pip install --only-binary=:all: -r requirements.txt
```

Or run the game in a slightly older environment, where wheels are guaranteed:

```bash
conda create -n defenders python=3.12
conda activate defenders
pip install -r requirements.txt
python main.py
```

Never keep classic `pygame` and `pygame-ce` installed together: both provide
the same `pygame` module and pip will warn about conflicting files.

## Controls

| Key | Controller | Action |
| --- | --- | --- |
| WASD or arrow keys | Left stick or D-pad | Move your ship |
| Space | A, right bumper or trigger | Fire |
| P or Esc | Start | Pause / resume, back a screen |
| Enter | A | Choose the highlighted menu item |
| Left / Right | Bumpers or D-pad | Move around menus and the map |
| Up / Down | Bumpers or D-pad | Move around menus and the map |
| F11 | — | Fullscreen at your screen's native resolution, on / off |
| N | — | Next song |
| M | Back | Mute / unmute the music |
| R | A | Replay the mission after a game over |
| Esc on the title screen | B | Back to the title |

Any standard USB or Bluetooth controller works: Xbox, PlayStation, Switch Pro
and most clones. Plug it in before or during a game — the title screen and the
HUD show `GAMEPAD CONNECTED` when it is found. No extra library is needed.

## The reward pop-up

Finishing a mission pops up a "MISSION COMPLETE" card with your stars, score and
credits; losing a run shows a "MISSION REPORT" card. Both show your photo. It is meant for laughs and it is easy to swap:

- The first time you finish a run you see a pink placeholder card.
- To use your own picture, either drop it into `assets/` named
  `reward_photo.jpg` (PNG also works), or simply **drag any picture onto the
  game window** — it is copied to `reward_photo.json` and used from then on.
- Any key, A, or a click on a controller button closes the card and shows the
  final score screen.

## How to play

- **Waves** — each wave sends more enemies. Raiders are fast and fragile,
  interceptors zig-zag, and juggernauts take a lot of hits.
- **Streaks** — every kill without getting hit adds to your streak. Every
  5 kills you earn a glowing **streak prize**.
- **Multiplier** — at 10 kills your streak doubles your score, at 20 it
  triples it, and so on.
- You have three lives. A hit costs a life and resets your streak, so keep
  moving.

### Power-ups are permanent

Nothing is on a timer any more. Each prize changes how you play until
something specific takes it away:

| Prize | What it does | How you lose it |
| --- | --- | --- |
| Blue **shield** | Absorbs one hit (carry up to 2) | Breaks on the hit it absorbs |
| Orange **triple shot** | Three bullets per shot | Losing a life |
| Yellow **rapid fire** | Much faster cannon | Losing a life |
| Teal **wingman** | A drone flies beside you and shoots (up to 2) | Only when the run ends |
| Green **repair** | +1 life (or +150 points at full hull) | Used up immediately |

So a shield is a spare hit that lasts all game, the weapon upgrades are lost
the moment your hull is breached (Brick Breaker style), and wingmen are a
permanent escort that survives every hit and every wave. The HUD in the bottom
left always shows exactly what you are carrying.

Your best score is saved in `best_score.json` (delete that file to reset it).

## Project files

```
main.py              the game loop, screens and rules
levels.py            the 20 missions, waves, bosses and star targets
progress.py          saved credits, stars, upgrades and battle pass
make_assets.py       draws the art and synthesises all the sounds
capture_screens.py   renders the preview screenshots
test_game.py         headless checks for the game rules
assets/              sprites, bolts, prizes, nebula, sfx, generated music
assets/music/        put your own .mp3 / .ogg / .wav songs here
screenshots/         title, map, hangar, battle pass, gameplay, results
```

Your save lives in `progress.json` next to the game (plus `best_score.json`
and `reward_photo.json`). Delete `progress.json` to wipe stars, credits,
upgrades and battle pass progress and start the campaign again.

All artwork and audio is generated by `make_assets.py`, so the game has no
external downloads. The pictures are PNG sprites drawn in code; the sound
effects and the looping synth soundtrack are written as WAV files.

Want a different look? Drop your own PNG files into `assets/` using the same
filenames (player_ship.png, enemy_raider.png, and so on). The game loads and
scales them automatically at startup.

## Regenerate the art and sound

`requirements.txt` also installs Pillow; it is only used by this step:

```bash
python make_assets.py
```

If you installed pygame by hand instead of using the requirements file,
`pip install Pillow` first.

## Run the checks

```bash
python tools/run_tests.py
```

That runs the headless suite and writes a readable report to
`test-results/unittest.txt` plus `test-results/junit.xml`. You can also run
`python -m unittest -v test_game.py` directly. The tests need no window and no
speakers: they use SDL's dummy drivers.

## Downloadable ZIP

`tools/make_zip.py` packs the tracked project files into `dist/`:

```bash
python tools/make_zip.py
```

It writes `space-defenders-<commit>.zip` and refreshes
`space-defenders-latest.zip`. The archive unpacks to a single
`space-defenders/` folder and leaves out `.venv`, `__pycache__`, saved scores
and test output, so it is ready to run after `pip install -r requirements.txt`.

## Sharing it on GitHub

This folder is already a Git repository with commits on `main`. To put it on
your own GitHub account:

```bash
# create an empty repository on github.com (no README, no .gitignore)
git remote add origin https://github.com/YOUR-NAME/space-defenders.git
git push -u origin main
```

The `.gitignore` keeps the virtual environment, bytecode, saved scores and
test output out of the repository.

