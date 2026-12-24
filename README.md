# Marathon UE5

A from-scratch, **automation-first** re-creation of Bungie's *Marathon* (1994) in
**Unreal Engine 5**: a modern FPS that keeps Marathon's world, weapons, enemies,
terminals, and spatial design while rebuilding every system from the ground up.

> **This project ships no Bungie game data.** It is a free, open-source fan project,
> not affiliated with or endorsed by Bungie. You bring your **own** copy of the
> Marathon 1 data (for example the freeware *Classic Marathon* on Steam, or the
> Aleph One Marathon data download). The tools convert it **on your machine**. See
> [LICENSE](LICENSE), [NOTICE](NOTICE), and
> [`M1UE5/docs/INSTALLER_DESIGN.md`](M1UE5/docs/INSTALLER_DESIGN.md).

## Project status: pre-release, no playable download yet

| | |
|---|---|
| **Playable game download** | **Not available.** You have to build it from source (see [For developers](#for-developers--build-from-source)). |
| **On the [Releases](https://github.com/dmang-dev/m1-ue5/releases) page** | Only the **Asset Setup converter** (`M1AssetSetup`): a command-line tool that converts your Marathon data for the game. It is **not** the game. |
| **Game installer (`M1UE5-Setup.exe`)** | Authored and tested privately, **not published**. See [Why there's no game installer yet](#why-theres-no-game-installer-yet). |

### What works today (in a source build)

A near-complete single-player campaign plus multiplayer, built entirely from the
original data by the pipeline:

- **All 37 levels.** Procedural sector geometry, faithful wall texturing, per-surface
  baked lighting, all built **at runtime** from converted data (no per-level cook).
- **Player & weapons.** First-person movement tuned to Marathon; all 7 weapons with
  canonical `Physics.phys` stats and secondary triggers.
- **Enemies.** Pfhor sprite billboards (8-direction views, melee + ranged AI, attack
  animations) from `Shapes.shps`.
- **HUD.** The original bezel, shield/oxygen meters, motion-sensor radar, weapon
  viewmodels.
- **Terminals.** Paged lore screens; exit-terminal level progression.
- **Audio.** All 104 M1 sounds and 16 looping music tracks.
- **Save.** Checkpoints and save-anywhere (pattern buffer).
- **Multiplayer.** Co-op, record/replay, and deathmatch modes (Carnage / KOTH / Tag /
  Team), all UE-native. Networked gameplay is not fully playtested yet.

See **[CHANGELOG.md](M1UE5/CHANGELOG.md)** for the full development history and
**[HANDOFF.md](M1UE5/docs/HANDOFF.md)** for the detailed current state.

### Why there's no game installer yet

The game can load levels, sounds, and textures from your converted data at runtime.
But a packaged build still **cooks some assets that are generated from Bungie data**
into the game itself: the enemy/weapon sprites, the sound effects and music, and
the HUD/menu/terminal art (`/Game/Sprites`, `/Game/Audio`, `/Game/UI`). Under the
project's distribution policy ([NOTICE](NOTICE), and the "License / distribution
policy" section of [`M1UE5/CLAUDE.md`](M1UE5/CLAUDE.md)), a public build must
contain only original content. So `M1UE5-Setup.exe` can be built locally for your
own testing, but it is not published.

Getting to a downloadable game means one of these:

1. Load **all** of those assets at runtime from the user's converted data. Sounds
   already partly do this (`AM1RuntimeLevel::LoadRuntimeSound`), or
2. Replace them with original art, audio, and music (the Phase 4 "original-content
   track" in [INSTALLER_DESIGN.md](M1UE5/docs/INSTALLER_DESIGN.md)).

## The Asset Setup converter (`M1AssetSetup`)

`M1AssetSetup.exe` is a frozen (no Python needed) build of
[`M1UE5/Tools/m1_asset_setup.py`](M1UE5/Tools/m1_asset_setup.py). It:

1. finds your Marathon 1 data (it never downloads anything),
2. checks the SHA-256 of `Map.scen`, `Shapes.shps`, `Sounds.sndz`, and `Physics.phys`,
3. converts maps, geometry, textures, sounds, and music into
   `%LOCALAPPDATA%\M1UE5\Data`, which the game reads at runtime.

**Use it:**

1. From [Releases](https://github.com/dmang-dev/m1-ue5/releases), download
   `M1AssetSetup-<version>-win64.zip` and **extract the whole zip**. The `.exe` needs
   the `_internal\` folder next to it.
2. Run it from a terminal, pointing it at the folder with your Marathon data:

   ```powershell
   .\M1AssetSetup\M1AssetSetup.exe --source "C:\path\to\Classic Marathon"
   ```

   Options: `--cache <dir>` writes somewhere other than `%LOCALAPPDATA%\M1UE5\Data`;
   `--force` reconverts even if the cache is already current.

> **Known issue with v0.1.0:** that release has only a bare `M1AssetSetup.exe`, without
> its `_internal\` folder, so it fails to start. Use a later release (the build
> workflow now publishes the whole folder as a zip), or build it yourself (below).

Windows SmartScreen may warn because the build is unsigned. Each release includes a
`.sha256` file so you can check the download.

## For developers — build from source

### Prerequisites

- **Windows 10/11** (the only supported platform)
- **Unreal Engine 5.7** and **Visual Studio 2022** with the C++ game-development workload
- **Python 3.11+**
- Your own **Marathon 1 data**: `Map.scen`, `Shapes.shps`, `Sounds.sndz`,
  `Physics.phys`, and optionally a `Music/` folder of `NN.ogg`

### 1. Set up the tools

```powershell
git clone https://github.com/dmang-dev/m1-ue5.git
cd m1-ue5
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r M1UE5\Tools\requirements.txt
```

Put your Marathon data in `M1SOURCE\Marathon-20250829\` (gitignored, never committed),
or point the tools at it elsewhere. Tool paths come from
[`M1UE5/Tools/m1_paths.py`](M1UE5/Tools/m1_paths.py), which resolves them in this order:
environment variable (`M1_SOURCE`, `M1_UE`, `M1_VENV_PYTHON`), then
`M1UE5\Tools\m1_paths.local.json` (copy
[`m1_paths.example.json`](M1UE5/Tools/m1_paths.example.json)), then auto-discovery.
Check what it found:

```powershell
python M1UE5\Tools\m1_paths.py
```

### 2. Convert the data and import it into the project

Most of `M1UE5/Content/` is gitignored, because it is generated from your data. A
fresh clone has to regenerate it:

```powershell
cd M1UE5
python Tools\extract_reference.py --shapes
python Tools\scen_to_obj.py --all Reference\Maps --out Reference\Geometry
python Tools\gen_monster_assets.py      # then the other gen_*.py generators, see TOOLS.md
python Tools\render_sprites.py
python Tools\ue.py ue5_import_sprites.py  # then the other editor import stages, see TOOLS.md
```

The full ordered list of generators and editor-import stages is in
**[`M1UE5/docs/TOOLS.md`](M1UE5/docs/TOOLS.md)** ("End-to-end (from scratch)").
`Tools\ue.py` runs each editor stage headless through `UnrealEditor-Cmd`.

### 3. Build and run

```powershell
& "<UE>\Engine\Build\BatchFiles\Build.bat" M1UE5Editor Win64 Development -project="$PWD\M1UE5.uproject"
```

Then open `M1UE5.uproject` in the editor and play, or make a packaged build with
`python Tools\package.py` (result: `Build\Windows\M1UE5.exe`; it cooks every imported
`L_NN` level, so it is for local use only). The installer uses a leaner cook, described in
the installer README. Levels build at runtime
from your converted data. The game looks for it in `%LOCALAPPDATA%\M1UE5\Data` first,
then in the dev tree's `Reference\`.

### 4. (Optional) Build the converter and installer locally

```powershell
cd M1UE5\Tools
pip install pyinstaller
pyinstaller m1_asset_setup.spec --noconfirm --distpath ..\Build\AssetSetup\dist --workpath ..\Build\AssetSetup\work
.\installer\build_installer.ps1   # needs Inno Setup 6 and a cooked Build\Windows
```

This gives `M1UE5\Build\Installer\M1UE5-Setup.exe`. It contains Bungie-derived cooked
assets (see [above](#why-theres-no-game-installer-yet)), so it is **for local testing
only. Do not redistribute it.** Details:
[`M1UE5/Tools/installer/README.md`](M1UE5/Tools/installer/README.md).

### Gotchas

The full list is in [HANDOFF.md](M1UE5/docs/HANDOFF.md). The ones that bite most often:

- Run editor Python with `-ExecutePythonScript=` or `-ExecCmds="py ..."`, never
  `-run=pythonscript` (it crashes with no Slate app).
- Exit code 5 / `-1073741819` when a headless editor run shuts down is a harmless
  teardown crash.
- Build the cook `-map=` list with PowerShell-native paths. An empty `-map` silently
  prunes the cook.

## Releasing

[`.github/workflows/build-m1-asset-setup.yml`](.github/workflows/build-m1-asset-setup.yml)
builds the Asset Setup converter on GitHub-hosted Windows runners:

- **Pull requests** that touch `M1UE5/Tools/`, and **manual runs** (Actions tab →
  *Build M1AssetSetup* → *Run workflow*), upload `M1AssetSetup-win64.zip` as a workflow
  artifact.
- **Pushing a `v*` tag** (`git tag v0.1.1; git push origin v0.1.1`) also creates the
  GitHub Release, or updates it if it exists, and attaches
  `M1AssetSetup-<tag>-win64.zip` plus a `.sha256` file.

The game itself can't be built in CI: hosted runners have no Unreal Engine, and the
build needs Bungie data.

Before publishing anything, run the public-tree check:

```powershell
python Tools\check_public_tree.py
```

It scans for personal info and tracked Bungie-derived files. Put personal patterns
(name, handle, machine name) in the gitignored `Tools\pii_patterns.local.txt`, one
regex per line.

## Documentation map

| Doc | What it covers |
|---|---|
| [`M1UE5/CLAUDE.md`](M1UE5/CLAUDE.md) | Project conventions, naming, distribution policy |
| [`M1UE5/docs/HANDOFF.md`](M1UE5/docs/HANDOFF.md) | Developer handoff: current state, environment, gotchas |
| [`M1UE5/docs/TOOLS.md`](M1UE5/docs/TOOLS.md) | Every pipeline tool and the from-scratch build order |
| [`M1UE5/docs/INSTALLER_DESIGN.md`](M1UE5/docs/INSTALLER_DESIGN.md) | Bring-your-own-data design, phases, legal posture |
| [`M1UE5/Tools/installer/README.md`](M1UE5/Tools/installer/README.md) | Building the Inno Setup installer |
| [`M1UE5/docs/PROJECT_STATUS.md`](M1UE5/docs/PROJECT_STATUS.md) | Headless import/render loop internals (older snapshot) |
| [`M1UE5/docs/MIGRATION.md`](M1UE5/docs/MIGRATION.md) | Moving the project to a new machine |
| [`M1UE5/CHANGELOG.md`](M1UE5/CHANGELOG.md) | History by system |

## Repository layout

```
m1-ue5/
├── .github/workflows/     # CI: builds the M1AssetSetup converter
├── M1UE5/                 # the UE5 project (active work)
│   ├── Source/M1UE5/      # C++ gameplay (pawn, weapons, enemies, HUD, net, runtime loader)
│   ├── Tools/             # Python pipeline + headless-editor scripts (see TOOLS.md)
│   │   └── installer/     # Inno Setup installer (.iss, EULA, build script)
│   ├── Content/           # UE assets; most are gitignored (regenerated from your data)
│   ├── docs/              # HANDOFF, TOOLS, INSTALLER_DESIGN, ...
│   ├── CLAUDE.md          # project conventions
│   └── CHANGELOG.md
├── Tools/                 # repo maintenance (check_public_tree.py)
├── M1SOURCE/              # YOUR Marathon 1 data: gitignored, never committed (Bungie IP)
├── LICENSE / NOTICE       # MIT (code) + the Bungie IP boundary
└── README.md              # this file
```

## License

Code and tools: MIT (see [LICENSE](LICENSE)). Marathon game data belongs to Bungie and
is **not** included or redistributed. See [NOTICE](NOTICE) and the EULA in
[`M1UE5/Tools/installer/EULA.txt`](M1UE5/Tools/installer/EULA.txt).
