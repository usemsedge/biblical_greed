# biblical_greed — Polytopia RE assets & tools

Extracted game assets, il2cpp dump, native binary, and reverse-engineering tooling
for [The Battle of Polytopia](https://polytopia.io/).

The Python board renderer, replay extractor, and map generator live in
[PolytopiaBoardRenderer](https://github.com/usemsedge/PolytopiaBoardRenderer)
(`pyrender_UPDATED/`). Clone both repos to work on a new machine.

## New machine setup

```bash
# 1. Assets + RE material (this repo)
git clone https://github.com/usemsedge/biblical_greed.git
cd biblical_greed
./reassemble_large_files.sh
unzip -q Polytopia.app.zip          # optional — only needed to re-run extractors

# 2. Renderer / replay / mapgen code
git clone https://github.com/usemsedge/PolytopiaBoardRenderer.git
cd PolytopiaBoardRenderer
python3 -m venv .venv && source .venv/bin/activate
pip install -r ../biblical_greed/requirements.txt

# 3. Wire assets into the renderer tree (symlinks keep one copy)
ln -sf ../biblical_greed/polytopia_extracted .
ln -sf ../biblical_greed/il2cpp_dump .
ln -sf ../biblical_greed/GameAssembly_arm64.dylib .

# 4. Render
python3 pyrender_UPDATED/scenes.py
```

Layout after setup:

```
workspace/
├── biblical_greed/
│   ├── polytopia_extracted/   sprites, audio, textures, gamelogic JSON
│   ├── il2cpp_dump/           dump.cs, script.json, stringliteral.json
│   ├── GameAssembly_arm64.dylib
│   ├── tools/                 extractors + re_tools.py (capstone via .pydeps)
│   └── recon/                 render-pipeline RE specs
└── PolytopiaBoardRenderer/
    ├── pyrender_UPDATED/      renderer, replayextractor, mapgenerator
    ├── polytopia_extracted -> ../biblical_greed/polytopia_extracted
    ├── il2cpp_dump -> ../biblical_greed/il2cpp_dump
    └── GameAssembly_arm64.dylib -> ../biblical_greed/GameAssembly_arm64.dylib
```

## What's here

| Path | Contents |
|------|----------|
| `polytopia_extracted/sprites/` | ~2180 board PNGs |
| `polytopia_extracted/gamelogic/` | GameLogicData1–28.json (balance tables) |
| `polytopia_extracted/audio/` | SFX WAV files |
| `polytopia_extracted/textures/` | Font atlases, UI textures |
| `il2cpp_dump/` | Il2CppDumper output (`dump.cs`, `script.json`, …) |
| `GameAssembly_arm64.dylib` | macOS ARM64 game logic binary |
| `Polytopia.app.zip.parts/` | Split Polytopia.app — reassemble then unzip |
| `tools/` | Sprite/catalog extractors, `re_tools.py` disassembler helpers |
| `recon/` | Per-layer render pipeline specs |
| `.pydeps/` | Bundled capstone for ARM64 disassembly |

Large files (`script.json`, `il2cpp.h`, `Polytopia.app.zip`) are stored as split
parts; run `./reassemble_large_files.sh` after cloning.

See also `CONVERSATION_MAP_AND_RENDERING.md`, `GHIDRA.md`.
